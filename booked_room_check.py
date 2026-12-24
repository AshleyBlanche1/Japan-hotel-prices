"""Price of one particular room, for the options in booked_rooms.json (booking_check.py saves each hotel's cheapest room).

Same endpoint, same rules as booking_check.py: no cookies, honest User-Agent, a robot check ends the run. Booking.com's
search gives one rate per hotel, the cheapest. The website's own price filter, set just above that rate, gives the next
one up, so this walks up from the cheapest free-cancellation rate until it reaches the room, at most MAX_STEPS searches.

A rate is accepted only if it is the right room (Booking.com's room id), room only and free to cancel. If the id is no
longer sold, a room under another id is accepted when its name has every one of "words", it sleeps "guests", and it is
room only and free to cancel: that is the same room renamed. The name Booking.com gives is saved as it is.
Anything else is a day with no price and the reason, never another room's price.

It runs after booking_check.py, only once that has an answer for the hotel today, so it never adds requests while
Booking.com is showing robot checks. Up to 3 tries a day, 3 hours apart, and only after an error or a robot check.

  python booked_room_check.py            check and print
  python booked_room_check.py --write    also save data/booked_room_latest.json and add to data/booked_room_prices.jsonl
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

import booking_check as bc
from hotels import OPTIONS, nights

ROOMS = "booked_rooms.json"
LATEST = "data/booked_room_latest.json"
HISTORY = "data/booked_room_prices.jsonl"
MAX_STEPS = 6
MAX_TRIES = 3
SAVED = ("price_gbp", "price_jpy", "before_discount_gbp", "discounts", "members_price", "room", "taxes_included",
         "refundable", "free_cancellation_until")


def block(data, hid):
    """(room id, meal plan, guests) of the rate the search returned for our hotel."""
    results = (((data.get("data") or {}).get("searchQueries") or {}).get("search") or {}).get("results") or []
    me = next((x for x in results if (x.get("basicPropertyData") or {}).get("id") == hid), None) or {}
    b = ((me.get("blocks") or [{}])[0].get("blockId")) or {}
    return str(b.get("roomId")), b.get("mealPlanId"), b.get("occupancy")


def find_room(client, hid, ci, co, n, want):
    """(offer with matched_by, "ok"), or (None, why not)."""
    floor, renamed, id_on_sale = None, None, False
    for _ in range(MAX_STEPS):
        chosen = "fc=2" + (f";price=JPY-{floor}-max-1" if floor else "")
        data = bc.search(client, hid, ci, co, {"selectedFilters": chosen}, label=f"HotelPrice {chosen}")
        o, status = bc.offer(data, hid)
        if o is None:
            if floor is None:
                return None, status
            break  # nothing dearer: every rate has been seen
        room_id, meal, guests = block(data, hid)
        terms = o["refundable"] and o["free_cancellation_until"] and meal in want["room_only_meal_plans"] and o["fits_party"]
        if room_id == want["room_id"]:
            id_on_sale = True
            if terms:
                return dict(o, matched_by="id"), "ok"
        elif terms and renamed is None and guests == want["guests"] and all(w in (o["room"] or "").lower() for w in want["words"]):
            renamed = dict(o, matched_by="terms")
        if o["price_jpy"] is None:
            return None, "error: no yen price to search above"
        up = int(o["price_jpy"] // n) + 1  # the filter is yen per night
        floor = up if floor is None or up > floor else floor + 1
    if renamed and not id_on_sale:  # with the old id still on sale, another id is another room
        return renamed, "ok"
    return None, "booked room not offered"


def settled(r):
    return r is not None and r["status"] != "robot check" and not r["status"].startswith("error")


def run(now=None, client=None):
    """Today's document, or None if there is nothing to ask."""
    now = now or datetime.now(timezone.utc)
    today = now.astimezone(bc.LONDON).date().isoformat()
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    rooms, options = json.load(open(ROOMS)), {o["option_id"]: o for o in OPTIONS}
    main = json.load(open(bc.LATEST))
    answered = {r["option_id"] for r in main["results"] if not bc.needs_asking(r)} if main["date"] == today else set()
    prev = json.load(open(LATEST)) if os.path.exists(LATEST) else {}
    if prev.get("date") != today:
        prev = {}
    before, tries = {r["option_id"]: r for r in prev.get("results", [])}, prev.get("tries", 0)
    todo = [oid for oid in rooms if oid in answered and not settled(before.get(oid))]
    if not todo:
        print("booked rooms: nothing to ask")
        return None
    if tries >= MAX_TRIES or (tries and now - bc.parse_utc(prev["checked_at"]) < timedelta(hours=3)):
        print(f"booked rooms: {tries} tries today, last at {prev['checked_at']}; not asking now")
        return None
    ids, client, where, blocked = json.load(open(bc.IDS_FILE)), client or bc.Client(), "GitHub" if os.environ.get("GITHUB_ACTIONS") == "true" else "Mac", False
    for oid in todo:
        o, got = options[oid], None
        if blocked:
            status = "robot check"
        else:
            try:
                got, status = find_room(client, ids[o["booking_slug"]], o["checkin"], o["checkout"], nights(o), rooms[oid])
            except bc.RobotCheck:
                blocked, status = True, "robot check"
            except Exception as e:
                status = f"error: {type(e).__name__}: {str(e)[:100]}"
        fields = dict(got, price_gbp=got["price"]) if got else {}
        before[oid] = {"date": today, "option_id": oid, "site": bc.SITE, "checked_at": stamp, **{k: fields.get(k) for k in SAVED},
                       "matched_by": fields.get("matched_by"), "source": f"Booked room check via {where} (2 adults, 1 child aged 10)", "status": status}
        r = before[oid]
        print(f"{oid}: {status}  £{r['price_gbp']}  ¥{r['price_jpy']}  {r['room']!r}  matched by {r['matched_by']}")
    return {"date": today, "checked_at": stamp, "tries": tries + 1, "results": [before[oid] for oid in rooms if oid in before]}


def main(argv):
    doc = run()
    if doc and "--write" in argv:
        with open(LATEST, "w") as f:
            f.write(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
        new = [r for r in doc["results"] if r["checked_at"] == doc["checked_at"] and r["price_gbp"] is not None]
        with open(HISTORY, "a") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in new)
        print(f"wrote {LATEST}; {len(new)} price(s) added to {HISTORY}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
