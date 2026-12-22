"""Prices from a hotel's own website, for the direct bookings a plain script may ask about.

Today that is 1 Hotel Tokyo only. It uses the two calls 1hotels.com's own booking page makes:
  1. POST /api/tokens             a guest token, given to any visitor (48 hours, no login)
  2. GET  /api/hotel/room-stays   every room and rate for the stay
Plain HTTPS with an honest User-Agent: no cookies, no browser, no challenge solving, no proxies.
The token is asked for on each run, used once and never saved or printed.

Separate from the Booking.com check: it reads and writes only its own files. A refusal (HTTP 401,
403, 429, or a page instead of data) is recorded as "blocked" and nothing more is asked until tomorrow.

Party: 2 adults and 1 child (the site asks for the number of children, not ages). Prices are in
yen for the whole stay, after tax, exactly as the site gives them.

Usage
  python direct_check.py                    ask and print, save nothing
  python direct_check.py --write            save data/direct_latest.json, add priced rows to data/direct_prices.jsonl
  python direct_check.py --write --force    ask even if today is already done
"""
import argparse
import json
import os
import pathlib
import sys
import time
from datetime import datetime, timezone
from decimal import Decimal
from http.cookiejar import DefaultCookiePolicy
from zoneinfo import ZoneInfo

import requests

ROOT = pathlib.Path(__file__).resolve().parent
BOOKINGS = json.loads((ROOT / "direct_hotels.json").read_text())["bookings"]
SCRIPTED = [b for b in BOOKINGS if b["method"] == "script"]
LATEST = ROOT / "data/direct_latest.json"
HISTORY = ROOT / "data/direct_prices.jsonl"
API = "https://1hotels.dolli.cloud/api"
USER_AGENT = "Japan-hotel-prices/1.0 (personal price tracker, once a day; +https://github.com/AshleyBlanche1/Japan-hotel-prices)"
PARTY = 3
PAUSE = 5  # seconds between requests
DONE = ("ok", "non-refundable only", "sold out", "blocked")  # an error is tried again at the next slot


class Blocked(Exception):
    pass


def yen(money):
    """The site sends 48238194 with decimals 2 for 482,381.94 yen."""
    if money["currencyCode"] != "JPY":
        raise ValueError(f"expected JPY, got {money['currencyCode']}")
    value = Decimal(money["amountAfterTax"]).scaleb(-int(money["decimals"]))
    return int(value) if value == value.to_integral() else float(value)


def deadline(rate, plan):
    """The free-cancellation deadline (as the site gives it), or None if there is none."""
    for rule in (rate.get("cancelPolicies") or []) + (plan.get("cancelPenalties") or []):
        when = (rule.get("deadline") or {}).get("absoluteDeadline")
        if when:
            return when
    return None


def extract(stay, now):
    """Cheapest free-cancellation rate and cheapest rate of any kind, among rooms that fit the party."""
    rooms = {r["roomTypeCode"]: r for r in stay["roomTypes"]}
    plans = {p["ratePlanCode"]: p for p in stay["ratePlans"]}
    offers = []
    for rr in stay["roomRates"]:
        room, plan = rooms.get(rr["roomTypeCode"]), plans.get(rr["ratePlanCode"])
        if not room or not plan or room["occupancy"]["maxOccupancy"] < PARTY or not rr.get("rates"):
            continue
        rate = rr["rates"][0]
        until = deadline(rate, plan)
        if until and datetime.fromisoformat(until) <= now:
            until = None
        offers.append({"price": yen(rate["total"]), "room": room["roomDescription"]["name"], "rate": plan["ratePlanName"], "until": until})
    cheapest = min(offers, key=lambda o: o["price"], default=None)
    free = min((o for o in offers if o["until"]), key=lambda o: o["price"], default=None)
    pick = lambda o, k: o[k] if o else None
    return {
        "price_jpy": pick(free, "price"), "room": pick(free, "room"), "rate": pick(free, "rate"),
        "free_cancellation_until": pick(free, "until"),
        "price_any_jpy": pick(cheapest, "price"), "room_any": pick(cheapest, "room"), "rate_any": pick(cheapest, "rate"),
        "taxes_included": True if cheapest else None,
        "status": "ok" if free else "non-refundable only" if cheapest else "sold out",
    }


EMPTY = dict.fromkeys(("price_jpy", "room", "rate", "free_cancellation_until", "price_any_jpy", "room_any", "rate_any", "taxes_included"))


def read(r, label):
    print(f"  [{label}] HTTP {r.status_code}, {len(r.content)} bytes")
    if r.status_code in (401, 403, 429) or (r.ok and "json" not in r.headers.get("content-type", "")):
        raise Blocked(f"HTTP {r.status_code}")
    r.raise_for_status()
    return r.json()


def ask(session, b):
    """The site's answer for one booking."""
    token = read(session.post(f"{API}/tokens", params={"dolliversion": "v2"}, json={}, timeout=40), "token")["accessToken"]
    time.sleep(PAUSE)
    params = {"dolliversion": "v2", "hotelCode": b["site_code"], "start": b["checkin"], "end": b["checkout"],
              "adult": 2, "child": 1, "primaryLangId": "en", "exactMatchOnly": "false"}
    data = read(session.get(f"{API}/hotel/room-stays", params=params, headers={"Authorization": f"Bearer {token}"}, timeout=60), "rates")
    stay = data[0]
    span = stay["timeSpan"]
    if stay["basicPropertyInfo"]["hotelCode"] != b["site_code"] or (span["start"], span["end"]) != (b["checkin"], b["checkout"]):
        raise ValueError("the answer is for another hotel or other dates")
    return stay


def new_session():
    s = requests.Session()
    s.cookies.set_policy(DefaultCookiePolicy(allowed_domains=[]))  # never store or send cookies
    s.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
    return s


def run(session, now):
    today, stamp = now.astimezone(ZoneInfo("Europe/London")).date().isoformat(), now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    results = []
    for b in SCRIPTED:
        print(b["option_id"])
        try:
            fields = extract(ask(session, b), now)
        except Blocked as e:
            print(f"  refused: {e}")
            fields = {**EMPTY, "status": "blocked"}
        except (requests.RequestException, ValueError, KeyError, IndexError, TypeError, ArithmeticError) as e:
            print(f"  {type(e).__name__}: {str(e)[:150]}")
            fields = {**EMPTY, "status": f"error: {type(e).__name__}"}
        results.append({"date": today, "option_id": b["option_id"], "site": b["chain"], "checked_at": stamp, **fields})
    return {"date": today, "checked_at": stamp, "results": results}


def load(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def finished(latest, today):
    rows = latest.get("results", [])
    return latest.get("date") == today and len(rows) == len(SCRIPTED) and all(r["status"] in DONE for r in rows)


def new_problems(results, before):
    """Blocked or error now, and not already so in the last file: one notice, not one a day."""
    bad = lambda s: s == "blocked" or str(s).startswith("error")
    old = {r["option_id"]: r["status"] for r in before.get("results", [])}
    return [r["option_id"] for r in results if bad(r["status"]) and not bad(old.get(r["option_id"]))]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    now = datetime.now(timezone.utc)
    before = load(LATEST)
    if a.write and not a.force and finished(before, now.astimezone(ZoneInfo("Europe/London")).date().isoformat()):
        print("Already done today; nothing asked.")
        return 0
    out = run(new_session(), now)
    for r in out["results"]:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    if a.write:
        LATEST.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
        with HISTORY.open("a") as f:
            for r in out["results"]:
                if r["price_any_jpy"] is not None:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
        problems = new_problems(out["results"], before)
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"problems={' '.join(problems)}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
