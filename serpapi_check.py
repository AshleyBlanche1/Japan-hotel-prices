"""Daily accurate price check for the Japan 2027 trip using SerpApi's Google Hotels API.

Official API, no scraping. Runs on GitHub Actions with the key stored as the repository
secret SERPAPI_KEY (never written to any file). Checks the 21 original hotel options together
(those with a google_name in hotels.json; the 12 added on 21 Dec 2026 are Booking.com only),
at most once a day:
  - four days after the last check (7-8 days, 147-168 searches a month, inside SerpApi's free
    250). Counting from the last check, not by calendar day, means a routine check never lands the
    day after a rescue and overwrites serpapi_latest.json before the 07:00 task has saved it;
  - as a rescue on any day Booking.com showed a robot check on all of the day's attempts
    (the spare searches cover three such days a month; Booking.com was blocked all day on
    one day in Nov-Dec 2026);
  - on any day with SERPAPI_FORCE=true (the workflow's "serpapi" tick box).
Party: 2 adults + 1 child aged 10, prices in GBP.

Writes data/serpapi_latest.json (today's results) and appends priced rows to
data/serpapi_prices.jsonl. Never estimates: a hotel with no price is saved with a status.
"""
import json
import os
import re
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import requests

from hotels import OPTIONS, nights

API = "https://serpapi.com/search.json"
SITE = "Booking.com via Google Hotels"
CHECK_EVERY = 4  # days from the last check (routine or rescue) to the next routine check
LATEST = "data/serpapi_latest.json"
BOOKING_LATEST = "data/booking_latest.json"

# option_id, search name, check-in, check-out, nights (from hotels.json)
# Only options with a google_name: 33 options would need about 363 searches a month, over the free 250.
HOTELS = [(o["option_id"], o["google_name"], o["checkin"], o["checkout"], nights(o)) for o in OPTIONS if o.get("google_name")]

TOKENS_FILE = "data/serpapi_tokens.json"  # remembers each hotel's Google property id, saving searches


def words(s):
    return set(re.findall(r"[a-z0-9]+", (s or "").lower())) - {"hotel", "the", "tokyo", "osaka", "kyoto", "by", "collection"}


def same_hotel(wanted, found):
    w, f = words(wanted), words(found)
    return bool(w) and len(w & f) / len(w) >= 0.6


def num(v):
    return v if isinstance(v, (int, float)) else None


def extract(detail, nights):
    """Prices from one Google Hotels property: Booking.com's stay price and the cheapest site."""
    offers = []
    for item in (detail.get("featured_prices") or []) + (detail.get("prices") or []):
        nightly = num((item.get("rate_per_night") or {}).get("extracted_lowest"))
        total = num((item.get("total_rate") or {}).get("extracted_lowest"))
        if total is None and nightly is not None:
            total = round(nightly * nights, 2)
        if total is not None and item.get("source"):
            offers.append({"site": item["source"], "nightly": nightly, "total": total})
    booking = [o for o in offers if o["site"].strip().lower() == "booking.com"]
    b = min(booking, key=lambda o: o["total"]) if booking else None
    c = min(offers, key=lambda o: o["total"]) if offers else None
    return {
        "price_gbp": b["total"] if b else None,
        "nightly_gbp": b["nightly"] if b else None,
        "cheapest_site": c["site"] if c else None,
        "cheapest_stay_gbp": c["total"] if c else None,
        "status": "ok" if b else ("no Booking.com price" if offers else "no prices"),
    }


def search(params):
    r = requests.get(API, params=params, timeout=60)
    r.raise_for_status()
    data = r.json()
    if data.get("error"):
        raise RuntimeError(data["error"])
    return data


def check(key, name, ci, co, nights, tokens):
    base = {"engine": "google_hotels", "check_in_date": ci, "check_out_date": co, "adults": 2, "children": 1,
            "children_ages": "10", "currency": "GBP", "gl": "uk", "hl": "en", "api_key": key}
    token = tokens.get(name)
    if token:
        detail = search(dict(base, property_token=token))
    else:
        data = search(dict(base, q=name))
        if data.get("prices") or data.get("featured_prices") or data.get("type") == "hotel":
            detail = data  # Google went straight to the hotel's own page
        else:
            match = next((p for p in data.get("properties", []) if same_hotel(name, p.get("name"))), None)
            if not match or not match.get("property_token"):
                return {"status": "hotel not found in Google Hotels"}
            tokens[name] = match["property_token"]
            detail = search(dict(base, property_token=match["property_token"]))
        if detail.get("property_token"):
            tokens[name] = detail["property_token"]
    if detail.get("name") and not same_hotel(name, detail["name"]):
        return {"status": f"different hotel returned: {detail['name'][:60]}"}
    return extract(detail, nights)


def load(path):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return {}


def booking_blocked_all_day(booking, today):
    """True if today's Booking.com file used every attempt and still has robot checks."""
    from booking_check import MAX_ATTEMPTS
    return (booking.get("date") == today.isoformat() and booking.get("attempts", 0) >= MAX_ATTEMPTS
            and any(r.get("status") == "robot check" for r in booking.get("results", [])))


def plan(today, force, serp, booking):
    """Why to check the Google Hotels options today, or None (printing why not). At most once a day; a
    forced check may run again only if today's results are incomplete."""
    try:
        last = date.fromisoformat(serp.get("date", ""))
    except ValueError:
        last = None
    if last == today:
        priced = sum(1 for r in serp.get("results", []) if r.get("price_gbp") is not None)
        if not force or priced >= len(HOTELS):
            print("Already checked today; skipping to save free searches.")
            return None
    if force:
        return "forced"
    if booking_blocked_all_day(booking, today):
        return "rescue: Booking.com showed a robot check on all of today's attempts"
    if last is None or (today - last).days >= CHECK_EVERY:
        return f"routine check ({CHECK_EVERY} days after the last)"
    print(f"Last checked {last}; next routine check on {last + timedelta(days=CHECK_EVERY)} "
          "(or sooner if Booking.com is blocked all day); nothing to do.")
    return None


def main():
    key = os.environ.get("SERPAPI_KEY")
    if not key:
        raise SystemExit("SERPAPI_KEY secret is missing")
    today = datetime.now(ZoneInfo("Europe/London")).date()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    reason = plan(today, os.environ.get("SERPAPI_FORCE") == "true", load(LATEST), load(BOOKING_LATEST))
    if reason is None:
        return
    print(f"Checking {len(HOTELS)} hotels:", reason)
    todays = HOTELS
    os.makedirs("data", exist_ok=True)
    tokens = json.load(open(TOKENS_FILE)) if os.path.exists(TOKENS_FILE) else {}
    results = []
    for oid, name, ci, co, n_nights in todays:
        try:
            res = check(key, name, ci, co, n_nights, tokens)
        except Exception as e:  # error text never includes the key
            res = {"status": f"error: {type(e).__name__}: {str(e).replace(key, '***')[:120]}"}
        row = {"date": today.isoformat(), "option_id": oid, "site": SITE, "checked_at": now}
        row.update(res)
        results.append(row)
        print(oid, row["status"], row.get("price_gbp"))
    json.dump(tokens, open(TOKENS_FILE, "w"), indent=1)
    json.dump({"date": today.isoformat(), "checked_at": now, "reason": reason, "results": results},
              open(LATEST, "w"), indent=1)
    with open("data/serpapi_prices.jsonl", "a") as f:
        for r in results:
            if r.get("price_gbp") is not None:
                f.write(json.dumps(r) + "\n")
    print(sum(1 for r in results if r.get("price_gbp") is not None), "of", len(results), "priced")


if __name__ == "__main__":
    main()
