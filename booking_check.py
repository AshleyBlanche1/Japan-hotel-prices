"""Booking.com price check for the Japan 2027 trip, with no browser and no laptop.

Uses the JSON endpoint Booking.com's own search page calls (POST /dml/graphql, see
docs/booking-endpoints.md). It is a plain HTTPS request with an honest User-Agent: no
cookies (none are sent or kept, even within a run), no login, no challenge solving, no
proxies, no browser impersonation. If Booking.com answers with a challenge, the hotel and
every remaining one is recorded as "robot check", no further requests are made, and the
file is still written so the failure is visible.

Every run asks only about what today (UK date) still needs, so it does not matter which
trigger started it or how late GitHub started it. At most five attempts a day, at least three
hours apart, so they spread across the day: robot checks come in spells, and a retry minutes later
usually meets the same one. --force ignores both limits. If every attempt is blocked,
serpapi_check.py fills the day in. Requests are 10-20 s apart, so a run is light.

Every attempt also adds one line to data/booking_requests.jsonl (time, outcome, which request was
challenged, HTTP status, AWS WAF action and CloudFront location), so the retry timing can be
tuned from evidence: python booking_check.py --block-report.

Party: 2 adults + 1 child aged 10, 1 room, prices in GBP for the whole stay.

Usage
  python booking_check.py                   every option in hotels.json, print results
  python booking_check.py --hotels 3        three test options only (Tokyo, Osaka, Kyoto)
  python booking_check.py --diagnose        also print the first 500 characters of every response
  python booking_check.py --write           write data/booking_latest.json and add priced rows to
                                            data/booking_prices.jsonl (every option only)
  python booking_check.py --write --force   ask even if today's five attempts are used up, or
                                            the last attempt was under three hours ago
  python booking_check.py --block-report    robot checks by hour (UTC) and CloudFront location
  python booking_check.py --out FILE        write results to FILE instead (any subset; for tests)

Every request is logged on one line: HTTP status, server/via/x-amzn-waf-action headers,
set-cookie names (never values), response length and whether the body was JSON.

Prices are saved in pounds, and in yen where Booking.com gives the hotel's own currency in the same reply
(price_jpy), with the price before discounts and each discount. members_price is true when a Genius
discount is already inside the price: signed out, the website asks you to sign in for it.

Never estimates, converts or carries forward a price: a hotel with no readable price is
saved with null price fields and a status.
"""
import argparse
import json
import os
import random
import sys
import time
from datetime import datetime, timedelta, timezone
from http.cookiejar import DefaultCookiePolicy
from zoneinfo import ZoneInfo

import requests

from hotels import OPTIONS

URL = "https://www.booking.com/dml/graphql?lang=en-gb&selected_currency=GBP"
SITE = "Booking.com"
SOURCE = "Booking.com check via {where} (2 adults, 1 child aged 10)"
USER_AGENT = "Japan-hotel-prices/1.0 (personal price tracker, 33 hotel options once a day; +https://github.com/AshleyBlanche1/Japan-hotel-prices)"
IDS_FILE = "data/booking_hotel_ids.json"  # slug -> Booking.com hotel id (never changes, saves lookups)
LATEST = "data/booking_latest.json"
HISTORY = "data/booking_prices.jsonl"  # every priced row ever checked, one JSON object per line
ATTEMPT_LOG = "data/booking_requests.jsonl"  # one line per attempt: outcome and where a challenge came from
PARTY = {"nbAdults": 2, "nbChildren": 1, "childrenAges": [10], "nbRooms": 1}
PAUSE = (10, 20)  # seconds between requests: light on Booking.com, about 5-7 minutes a run
LONDON, TOKYO = ZoneInfo("Europe/London"), ZoneInfo("Asia/Tokyo")

# option_id, Booking.com slug, check-in, check-out (from hotels.json)
HOTELS = [(o["option_id"], o["booking_slug"], o["checkin"], o["checkout"]) for o in OPTIONS]
TEST_HOTELS = [HOTELS[1], HOTELS[7], HOTELS[14]]  # one each in Tokyo, Osaka, Kyoto

ID_QUERY = """query HotelId($input: RoomTableQueryInput!) {
  roomTable(input: $input) { ... on RoomTableQueryResult { hotelId propertyName } }
}"""

SEARCH_QUERY = """query HotelPrice($input: SearchQueryInput!) {
  searchQueries { search(input: $input) { ... on SearchQueryOutput { results {
    displayName { text }
    basicPropertyData { id pageName }
    policies { showFreeCancellation }
    soldOutInfo { isSoldOut }
    priceDisplayInfoIrene {
      chargesInfo { translation }
      displayPrice { amountPerStay { amountUnformatted currency } }
    }
    blocks { blockId { roomId occupancy } finalPrice { amount currency } freeCancellationUntil }
    matchingUnitConfigurations { unitConfigurations { name unitId } }
  } } } }
}"""
# The same request, also asking for the price in the hotel's own currency (yen) and what has been taken off it.
# search() goes back to SEARCH_QUERY, word for word the request used until 24 Dec 2026, if Booking.com refuses this one.
DETAIL_QUERY = (SEARCH_QUERY
    .replace("displayPrice { amountPerStay { amountUnformatted currency } }",
             "displayPrice { amountPerStay { amountUnformatted currency } amountPerStayHotelCurr { amountUnformatted currency } }\n"
             "      priceBeforeDiscount { amountPerStay { amountUnformatted currency } }\n"
             "      discounts { name { translation } amount { amountUnformatted currency } }")
    .replace("blockId { roomId occupancy }", "blockId { roomId occupancy mealPlanId }"))
FREE_CANCELLATION = {"selectedFilters": "fc=2"}  # the website's "Free cancellation" filter (nflt=fc%3D2)

CHALLENGE_MARKERS = ("AwsWafIntegration", "challenge.js", "captcha", "challenge-platform", "px-captcha")
PRICED = ("ok", "non-refundable only")
# Booking's search for the hotel did not list it (Dusit Thani Kyoto, 18 Nov - 2 Dec 2026). Asking
# again the same day does not help and the hotel page itself is behind a challenge (see
# docs/booking-endpoints.md), so it is not re-asked that day. The daily report e-mails once, on the
# first day (unpriced_since), then shows it as a warning while it lasts.
NOT_LISTED = "not listed in search results"
MAX_ATTEMPTS = 8  # Booking.com attempts per day (UK date), 3 h apart, so tries cover the whole day; --force ignores it
MIN_GAP = timedelta(hours=3)  # between attempts on the same day; --force ignores it


class RobotCheck(Exception):
    pass


class Client:
    def __init__(self, diagnose=False):
        self.s = requests.Session()
        self.s.cookies.set_policy(DefaultCookiePolicy(allowed_domains=[]))  # never store or send cookies
        self.s.headers.update({"User-Agent": USER_AGENT, "Content-Type": "application/json", "Accept": "application/json"})
        self.diagnose = diagnose
        self.calls = 0
        self.last = {}  # HTTP status and edge headers of the latest response, for the attempt log

    def _send(self, body, label):
        if self.calls:
            time.sleep(random.uniform(*PAUSE))
        self.calls += 1
        self.s.cookies.clear()  # belt and braces: never send a cookie
        try:
            r = self.s.post(URL, json=body, timeout=30)
        except (requests.ConnectionError, requests.Timeout) as e:
            print(f"  [{label}] request {self.calls}: {type(e).__name__}: {str(e)[:150]}")
            raise
        log_response(label, r, self.calls, self.diagnose)
        self.last = {"http": r.status_code, "waf": r.headers.get("x-amzn-waf-action"), "pop": r.headers.get("x-amz-cf-pop")}
        return r

    def post(self, op, query, variables, label=None):
        """op must equal the operation name inside query; label is only for the log."""
        body = {"operationName": op, "query": query, "variables": variables}
        label = label or op
        try:
            r = self._send(body, label)
            retry = r.status_code >= 500 or r.status_code == 429
        except (requests.ConnectionError, requests.Timeout):
            retry = True
        if retry:  # one polite retry after a pause, then give up (a second failure raises)
            r = self._send(body, label + " retry")
        return classify(r)


def log_response(label, r, n, diagnose):
    """One line per request, as the rollout brief asks. Cookie values are never printed."""
    headers = {k: r.headers.get(k) for k in ("server", "via", "x-amzn-waf-action", "cf-mitigated", "x-amz-cf-pop")
               if r.headers.get(k)}
    cookies = sorted({c.name for c in r.cookies})
    text = r.text or ""
    print(f"  [{label}] request {n}: HTTP {r.status_code} length={len(r.content)} json={text.lstrip().startswith('{')} "
          f"headers={headers} set-cookie-names={cookies}")
    if diagnose:
        print(f"  [{label}] body[:500]={text[:500]!r}")


def classify(r):
    """Return the parsed JSON body, or raise RobotCheck / RuntimeError with what came back."""
    text = r.text or ""
    is_json = text.lstrip().startswith("{")
    if r.status_code == 202 or r.headers.get("x-amzn-waf-action") or (not is_json and any(m in text for m in CHALLENGE_MARKERS)):
        raise RobotCheck(f"HTTP {r.status_code}, {len(text)} bytes, waf={r.headers.get('x-amzn-waf-action')}")
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}")
    if not is_json:
        raise RuntimeError(f"non-JSON body ({len(text)} bytes)")
    data = r.json()
    if data.get("errors"):
        raise RuntimeError("GraphQL: " + "; ".join(e.get("message", "")[:100] for e in data["errors"][:2]))
    return data


def hotel_id(client, slug, ci, co):
    data = client.post("HotelId", ID_QUERY, {"input": {
        "highlightedBlocks": [],
        "pagenameDetails": {"countryCode": "jp", "pagename": slug},
        "searchConfig": dict(PARTY, searchConfigDate={"checkin": ci, "checkout": co}),
    }})
    rt = (data.get("data") or {}).get("roomTable") or {}
    if not rt.get("hotelId"):
        raise RuntimeError(f"no hotel id for slug {slug}")
    return int(rt["hotelId"])


def search_input(hid, ci, co, filters=None):
    return dict(PARTY,
                location={"destType": "HOTEL", "destId": hid},
                dates={"checkin": ci, "checkout": co},
                pagination={"offset": 0, "rowsPerPage": 10},
                filters=filters or {},
                doAvailabilityCheck=False)


def search(client, hid, ci, co, filters=None, label=None):
    """The search reply for one hotel. Asks for yen and discounts too; if Booking.com refuses that request but
    answers the plain one, the rest of the run uses the plain one, so pound prices never depend on the extras."""
    variables = {"input": search_input(hid, ci, co, filters)}
    if not getattr(client, "plain", False):
        try:
            return client.post("HotelPrice", DETAIL_QUERY, variables, label=label)
        except RuntimeError as e:
            if not str(e).startswith(("GraphQL:", "HTTP 400")):
                raise
            print(f"  yen and discounts refused ({str(e)[:120]}); asking for the pound price only")
        data = client.post("HotelPrice", SEARCH_QUERY, variables, label=label)
        client.plain = True
        return data
    return client.post("HotelPrice", SEARCH_QUERY, variables, label=label)


def extras(pdi):
    """Yen price, price before discounts and each discount, copied from the reply. None = not given. Never raises:
    a change in these fields must not cost the pound price."""
    out = {"price_jpy": None, "before_discount_gbp": None, "discounts": None, "members_price": None}

    def money(x, currency):
        x = x if isinstance(x, dict) else {}
        v = x.get("amountUnformatted")
        ok = isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 and x.get("currency") == currency
        return round(v, 2) if ok else None

    try:
        out["price_jpy"] = money((pdi.get("displayPrice") or {}).get("amountPerStayHotelCurr"), "JPY")
        out["before_discount_gbp"] = money((pdi.get("priceBeforeDiscount") or {}).get("amountPerStay"), "GBP")
        if isinstance(pdi.get("discounts"), list):
            found = [{"name": (d.get("name") or {}).get("translation"), "gbp": money(d.get("amount"), "GBP")} for d in pdi["discounts"]]
            out["discounts"] = found
            # Booking.com shows a Genius rate signed out as "Sign in for this members-only price"
            out["members_price"] = any("genius" in (d["name"] or "").lower() for d in found)
    except (AttributeError, TypeError):
        pass
    return out


def last_free_cancellation_day(ts):
    """'2027-07-24T15:00:00Z' (= 25 Jul 00:00 in Japan; the website says 'before 25 July') -> '2027-07-24'."""
    if not ts:
        return None
    try:
        t = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return (t.astimezone(TOKYO) - timedelta(seconds=1)).date().isoformat()
    except ValueError:
        return None


def offer(data, hid):
    """Booking's headline offer for our hotel (nearby hotels are listed after it).
    Returns (offer dict or None, status)."""
    results = (((data.get("data") or {}).get("searchQueries") or {}).get("search") or {}).get("results") or []
    me = next((x for x in results if (x.get("basicPropertyData") or {}).get("id") == hid), None)
    if me is None:
        return None, NOT_LISTED
    if (me.get("soldOutInfo") or {}).get("isSoldOut"):
        return None, "sold out"
    pdi = me.get("priceDisplayInfoIrene") or {}
    stay = ((pdi.get("displayPrice") or {}).get("amountPerStay") or {})
    amount, currency = stay.get("amountUnformatted"), stay.get("currency")
    if not isinstance(amount, (int, float)) or amount <= 0:
        return None, "error: no rate for 2 adults + 1 child"
    if currency != "GBP":
        return None, f"error: price in {currency}, not GBP"
    charges = ((pdi.get("chargesInfo") or {}).get("translation") or "").lower()
    blocks = me.get("blocks") or []
    units = ((me.get("matchingUnitConfigurations") or {}).get("unitConfigurations") or [])
    names = {str(u.get("unitId")): u.get("name") for u in units if u.get("name")}
    room_ids = [str((b.get("blockId") or {}).get("roomId")) for b in blocks]
    room = next((names[r] for r in room_ids if r in names), None) or next(iter(names.values()), None)
    occupancy = [(b.get("blockId") or {}).get("occupancy") for b in blocks]
    return {
        "price": round(amount, 2),
        "refundable": bool((me.get("policies") or {}).get("showFreeCancellation")),
        # True only for "Includes taxes and charges"; False for "Additional charges may apply"
        "taxes_included": True if "includes taxes" in charges else (False if charges else None),
        "room": room,
        "free_cancellation_until": last_free_cancellation_day(
            next((b.get("freeCancellationUntil") for b in blocks if b.get("freeCancellationUntil")), None)),
        # blockId.occupancy is unreliable: JW Marriott's 2 adults + 1 child room shows 2, Hilton's
        # family room 3, Prince hotels 0 (not given). The search already matches rooms to the party
        # ("Recommended for your group"), so only reject a rate explicitly for one guest.
        "fits_party": False if any(o == 1 for o in occupancy) else True,
        **extras(pdi),
    }, "ok"


EMPTY = {"price_gbp": None, "price_any_gbp": None, "genius_gbp": None, "before_discount_gbp": None,
         "price_jpy": None, "room": None, "taxes_included": None, "refundable": False,
         "free_cancellation_until": None, "discounts": None, "members_price": None}
EXTRAS = ("price_jpy", "before_discount_gbp", "discounts", "members_price")  # these go with price_gbp


def combine(any_offer, any_status, fc_offer=None, fc_status=None):
    """Build the result fields from the unfiltered search and, if needed, the free-cancellation one."""
    if any_offer is None:
        return dict(EMPTY, status=any_status)
    if any_offer["fits_party"] is False:
        return dict(EMPTY, status="error: no rate for 2 adults + 1 child")
    out = dict(EMPTY, price_any_gbp=any_offer["price"], room=any_offer["room"],
               taxes_included=any_offer["taxes_included"])
    if any_offer["refundable"]:
        return dict(out, price_gbp=any_offer["price"], refundable=True,
                    free_cancellation_until=any_offer["free_cancellation_until"], status="ok",
                    **{k: any_offer.get(k) for k in EXTRAS})
    # The cheapest rate is non-refundable: use the free-cancellation search for price_gbp.
    if fc_offer is not None and fc_offer["refundable"] and fc_offer["fits_party"] is not False:
        return dict(out, price_gbp=fc_offer["price"], room=fc_offer["room"],
                    taxes_included=fc_offer["taxes_included"], refundable=True,
                    free_cancellation_until=fc_offer["free_cancellation_until"], status="ok",
                    **{k: fc_offer.get(k) for k in EXTRAS})
    # fc_status "failed: ..." = the request itself failed. Any other outcome (no rate, or the hotel
    # dropped out of the filtered results) means Booking has no free-cancellation rate for the party.
    if fc_status and fc_status.startswith("failed: "):
        return dict(out, status=f"error: free-cancellation search failed ({fc_status[8:][:80]})")
    return dict(out, status="non-refundable only")


def check(client, slug, ci, co, ids):
    hid = ids.get(slug)
    if hid is None:
        hid = ids[slug] = hotel_id(client, slug, ci, co)
    any_offer, any_status = offer(search(client, hid, ci, co), hid)
    fc_offer = fc_status = None
    if any_offer is not None and not any_offer["refundable"]:
        try:
            fc_offer, fc_status = offer(search(client, hid, ci, co, FREE_CANCELLATION, label="HotelPrice fc=2"), hid)
        except RobotCheck:
            raise
        except Exception as e:
            fc_status = f"failed: {type(e).__name__}: {str(e)[:100]}"
    return combine(any_offer, any_status, fc_offer, fc_status)


def row(today, oid, checked_at, fields, where):
    r = {"date": today, "option_id": oid, "site": SITE, "checked_at": checked_at}
    r.update({k: fields[k] for k in ("price_gbp", "price_any_gbp", "genius_gbp", "before_discount_gbp", "price_jpy",
                                     "room", "taxes_included", "refundable", "free_cancellation_until", "discounts", "members_price")})
    r["refundable"] = r["price_gbp"] is not None
    r["source"] = SOURCE.format(where=where)
    r["status"] = fields["status"]
    return r


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_utc(ts):
    """'2026-12-15T06:31:02Z' -> aware datetime, or None if missing or unreadable."""
    try:
        return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def needs_asking(r):
    """True if this option has no settled answer for today: never asked, robot check or error."""
    return r is None or r.get("status") == "robot check" or str(r.get("status", "")).startswith("error")


def today_status(hotels, out_path, force=False):
    """What today (UK date) still needs, from today's file at out_path, without asking Booking.com.
    due is False when today is complete, today's MAX_ATTEMPTS attempts are used up, or the last
    attempt was under MIN_GAP ago (force ignores the last two). Used by run() and by --due, which
    the watchdogs call to decide whether to start a run."""
    today = datetime.now(LONDON).date().isoformat()
    prev = json.load(open(out_path)) if out_path and os.path.exists(out_path) else {}
    previous, attempts = {}, 0
    if prev.get("date") == today:  # never carry yesterday's prices into a file dated today
        previous = {r["option_id"]: r for r in prev.get("results", [])}
        # files written before attempts were counted: a robot check means one attempt is used
        attempts = prev.get("attempts", 1 if previous else 0)
    todo = [h for h in hotels if needs_asking(previous.get(h[0]))]
    priced = sum(1 for r in previous.values() if r.get("status") in PRICED)
    last = parse_utc(prev.get("checked_at")) if previous else None
    due, reason = True, f"{len(todo)} option(s) still to ask (attempt {attempts + 1} today)"
    if not todo:
        due, reason = False, "Today's check is already complete; nothing to ask."
    elif attempts >= MAX_ATTEMPTS and not force:
        due, reason = False, f"Already made {attempts} attempts today; not asking Booking.com again until tomorrow."
    elif last and not force and datetime.now(timezone.utc) - last < MIN_GAP:
        due, reason = False, (f"Last attempt at {last:%H:%M} UTC; next attempt from {last + MIN_GAP:%H:%M} UTC "
                              f"(attempts are spaced {MIN_GAP.seconds // 3600} hours apart).")
    return {"today": today, "prev": prev, "previous": previous, "attempts": attempts, "todo": todo,
            "priced": priced, "complete": not todo, "due": due, "reason": reason}


def run(hotels, out_path, diagnose=False, state=None, force=False):
    """Check whatever today still needs, merge with today's file at out_path (if any) and return
    the document, or None if nothing was asked.

    Every run works the same way, whatever started it and whenever GitHub got round to it:
    options already priced (or settled: sold out, non-refundable only, not listed) today are
    kept, and only the rest are asked about. It asks nothing if today has nothing left to ask,
    today's MAX_ATTEMPTS attempts are used up, or the last attempt was under MIN_GAP ago
    (force ignores both limits).

    state, if given, gets: acted (asked Booking.com), blocked (this run was challenged),
    attempts (today's attempts so far) and new (rows checked by this run)."""
    on_github = os.environ.get("GITHUB_ACTIONS") == "true"
    runner, where = ("github-actions", "GitHub") if on_github else ("mac", "Mac")
    today = datetime.now(LONDON).date().isoformat()
    state = state if state is not None else {}
    state.update(acted=False, blocked=False, attempts=0, new=[])

    st = today_status(hotels, out_path, force)
    prev, previous, attempts, todo = st["prev"], st["previous"], st["attempts"], st["todo"]
    state["attempts"] = attempts
    if not st["due"]:
        print(st["reason"])
        return None

    ids = json.load(open(IDS_FILE)) if os.path.exists(IDS_FILE) else {}
    client = Client(diagnose=diagnose)
    results, blocked, blocked_at = [], False, None
    for oid, slug, ci, co in hotels:
        kept = previous.get(oid)
        if not needs_asking(kept):
            print(f"{oid}: already answered today ({kept['status']}, {kept['checked_at']}), kept")
            results.append(kept)
            continue
        print(f"{oid} ({slug}, {ci} to {co})")
        if blocked:  # once challenged, stop asking: that is the answer
            fields = dict(EMPTY, status="robot check")
        else:
            try:
                fields = check(client, slug, ci, co, ids)
            except RobotCheck as e:
                blocked, blocked_at = True, dict(getattr(client, "last", {}), request=getattr(client, "calls", None))
                print(f"  robot check: {e}")
                fields = dict(EMPTY, status="robot check")
            except Exception as e:
                fields = dict(EMPTY, status=f"error: {type(e).__name__}: {str(e)[:100]}")
        r = row(today, oid, utc_now(), fields, where)
        results.append(r)
        state["new"].append(r)
        print(f"  -> {r['status']}  price_gbp={r['price_gbp']}  price_any_gbp={r['price_any_gbp']}  "
              f"room={r['room']!r}  taxes_included={r['taxes_included']}  fc_until={r['free_cancellation_until']}")

    attempts += 1
    state.update(acted=True, blocked=blocked, attempts=attempts)
    json.dump(ids, open(IDS_FILE, "w"), indent=1, sort_keys=True)
    priced = sum(1 for r in results if r["status"] in PRICED)
    print(f"{priced} of {len(results)} priced; {client.calls} requests; attempt {attempts} today; runner={runner}")
    state["log"] = {"date": today, "at": utc_now(), "runner": runner, "attempt": attempts,
                    "outcome": "blocked" if blocked else "ok", "asked": len(todo),
                    "priced": sum(1 for r in state["new"] if r["status"] in PRICED),
                    "requests": getattr(client, "calls", None), "blocked_at": blocked_at,
                    "pop": (blocked_at or getattr(client, "last", {})).get("pop")}
    return {"date": today, "checked_at": utc_now(), "runner": runner, "attempts": attempts, "max_attempts": MAX_ATTEMPTS,
            "unpriced_since": unpriced_since(results, prev, today), "results": results}


def unpriced_since(results, prev, today):
    """option_id -> {status, since} for each option with no price and a status other than robot
    check, carrying 'since' over from the previous file while the status stays the same. The daily
    report alerts only on the first day of a status, so a standing problem sends one notice."""
    before = prev.get("unpriced_since")
    if before is None:  # older files: work it out from their rows
        before = {r["option_id"]: {"status": r["status"], "since": r.get("date") or prev.get("date")}
                  for r in prev.get("results", []) if r.get("status") not in PRICED + ("robot check",)}
    out = {}
    for r in results:
        if r["status"] in PRICED or r["status"] == "robot check":
            continue
        b = before.get(r["option_id"])
        out[r["option_id"]] = {"status": r["status"],
                               "since": b["since"] if b and b.get("status") == r["status"] else today}
    return out


def append_attempt(entry, path=ATTEMPT_LOG):
    """Add one attempt's outcome to the attempt log."""
    with open(path, "a") as f:
        f.write(json.dumps(entry) + "\n")


def block_report(path=ATTEMPT_LOG):
    """Print how often attempts were blocked, by hour (UTC) and by CloudFront location."""
    rows = [json.loads(x) for x in open(path)] if os.path.exists(path) else []
    if not rows:
        print("No attempts logged yet."); return
    for title, key in (("hour (UTC)", lambda e: e["at"][11:13]), ("CloudFront location", lambda e: (e.get("pop") or "?")[:5])):
        groups = {}
        for e in rows:
            groups.setdefault(key(e), []).append(e["outcome"] == "blocked")
        print(f"\nBy {title}:")
        for k in sorted(groups):
            g = groups[k]
            print(f"  {k:8} {len(g):3} attempts, {sum(g):3} blocked ({100 * sum(g) // len(g)}%)")


def append_history(rows, path=HISTORY):
    """Add this run's priced rows to the price history (one JSON object per line)."""
    priced = [r for r in rows if r["status"] in PRICED]
    if priced:
        with open(path, "a") as f:
            for r in priced:
                f.write(json.dumps(r) + "\n")
    return len(priced)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--hotels", type=int, choices=[1, 2, 3], help="check only this many test options")
    ap.add_argument("--diagnose", action="store_true")
    ap.add_argument("--write", action="store_true", help=f"write {LATEST} and add to {HISTORY} (every option)")
    ap.add_argument("--out", help="write results to this file instead")
    ap.add_argument("--force", action="store_true",
                    help=f"ask even if today's {MAX_ATTEMPTS} attempts are used up or the last was under 3 hours ago")
    ap.add_argument("--block-report", action="store_true", help=f"summarise {ATTEMPT_LOG} and exit")
    ap.add_argument("--due", action="store_true",
                    help=f"say whether an attempt is due now (reads {LATEST}, asks Booking.com nothing) and exit")
    a = ap.parse_args(argv)
    if a.block_report:
        block_report()
        return 0
    if a.due:
        st = today_status(HOTELS, a.out or LATEST, a.force)
        print(f"due={str(st['due']).lower()}: {st['reason']} ({st['priced']} of {len(HOTELS)} priced today)")
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"due={str(st['due']).lower()}\ncomplete={str(st['complete']).lower()}\n"
                        f"priced={st['priced']}\nattempts={st['attempts']}\ntotal={len(HOTELS)}\n")
        return 0
    if a.write and a.hotels:
        ap.error(f"--write produces {LATEST}, which must hold every option; use --out for a subset")

    hotels = TEST_HOTELS[: a.hotels] if a.hotels else HOTELS
    out_path = a.out or (LATEST if a.write else None)
    state = {}
    doc = run(hotels, out_path, a.diagnose, state, a.force)
    if os.environ.get("GITHUB_OUTPUT"):  # tells the workflow what happened
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"acted={str(state['acted']).lower()}\nblocked={str(state['blocked']).lower()}\n"
                    f"attempts={state['attempts']}\n")
    if doc is not None and out_path:
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        with open(out_path, "w") as f:
            json.dump(doc, f, indent=1)
            f.write("\n")
        print(f"wrote {out_path}")
        if a.write:
            print(f"added {append_history(state['new'])} priced rows to {HISTORY}")
            append_attempt(state["log"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
