"""Writes data/dashboard_rows.json: today's Booking.com prices exactly as the dashboard's price log should hold them.

  python dashboard_rows.py                    write the file (daily-prices.yml, after the checks)
  python dashboard_rows.py --merge LOG OUT    put its rows into a copy of the dashboard's price log (the cloud task
                                              "Japan 2027 full price rows")

The older sync and the morning task copy only some fields of booking_latest.json, and always as site "Booking.com".
--merge then replaces each of those rows with the full one, and moves a cheapest-room price out of "Booking.com" for
the options in booked_rooms.json. Rows of any other day, hotel or site are never touched.

Site "Booking.com" is the price that counts for a hotel. For an option in booked_rooms.json that is the booked room
(data/booked_room_latest.json), and on a day without it there is no row; the hotel's cheapest room is kept apart as
"Booking.com (cheapest room)". For every other option it is the cheapest free-cancellation room.
"""
import json
import os
import sys

OUT = "data/dashboard_rows.json"
CHEAPEST = "Booking.com (cheapest room)"
FIELDS = ("date", "option_id", "site", "price_gbp", "price_jpy", "price_any_gbp", "genius_gbp", "before_discount_gbp",
          "discounts", "members_price", "room", "booked_room", "taxes_included", "refundable", "free_cancellation_until",
          "source", "checked_at")


def rows(main, room_doc, rooms):
    out = []
    for r in main["results"]:
        if r.get("price_gbp") is None and r.get("price_any_gbp") is None:
            continue
        r = dict(r, booked_room=False, site=CHEAPEST) if r["option_id"] in rooms else r
        out.append({k: r.get(k) for k in FIELDS})
    if room_doc and room_doc["date"] == main["date"]:
        out += [{k: dict(r, booked_room=True).get(k) for k in FIELDS} for r in room_doc["results"]
                if r["option_id"] in rooms and r["price_gbp"] is not None]
    return out


def merge(log, doc, rooms):
    """(new log, rows added, rows replaced or moved). A row already there with a later check time is kept."""
    key = lambda r: (r["date"], r["option_id"], r["site"])
    new, there = {key(r): r for r in doc["results"]}, {key(r): r for r in log}
    for k in [k for k, r in there.items() if k in new and str(r.get("checked_at") or "") > str(new[k]["checked_at"])]:
        if k[1] not in rooms or there[k].get("booked_room") or k[2] == CHEAPEST:
            del new[k]
    out, replaced, used = [], 0, set()
    for r in log:
        k = key(r)
        if k in new:
            if k in used:  # a second row for the same hotel, site and day
                replaced += 1
                continue
            used.add(k)
            replaced += r != new[k]
            out.append(new[k])
        elif r["date"] == doc["date"] and r["option_id"] in rooms and r["site"] == "Booking.com" and not r.get("booked_room"):
            replaced += 1  # no booked-room price today: the cheapest room is kept under its own site
        else:
            out.append(r)
    added = [r for k, r in new.items() if k not in used]
    return out + added, len(added), replaced


def main(argv=()):
    load = lambda p: json.load(open(p)) if os.path.exists(p) else None
    if len(argv) == 3 and argv[0] == "--merge":
        log, added, replaced = merge(load(argv[1]), load(OUT), load("booked_rooms.json"))
        with open(argv[2], "w") as f:
            json.dump(log, f, ensure_ascii=False)
        print(f"added={added} replaced={replaced} rows={len(log)} date={load(OUT)['date']}")
        return 0
    booking, room = load("data/booking_latest.json"), load("data/booked_room_latest.json")
    found = rows(booking, room, load("booked_rooms.json"))
    with open(OUT, "w") as f:
        f.write(json.dumps({"date": booking["date"], "checked_at": max([booking["checked_at"]] + [r["checked_at"] for r in found]),
                            "results": found}, indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {OUT}: {len(found)} rows for {booking['date']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
