"""Alert when Booking.com's price for a direct booking drops below what was booked.

Reads data/booking_latest.json, which the Booking.com check has already saved: it asks no website
anything. The booked prices come from the secret BOOKED_PRICES ({option_id: {"gbp": 1234.50}}),
because this repo is public; no booked amount is ever printed or saved. The repo keeps only which
options have been alerted, in data/booking_alerts.json.

One alert per drop: an option alerts again only after its price has gone back to or above the booked price,
or if it falls at least AGAIN pounds below the price last alerted.

It compares Booking.com's cheapest free-cancellation room, which may not be the room booked.

  python booking_alert.py            say what would alert, save nothing
  python booking_alert.py --write    also save data/booking_alerts.json
"""
import json
import os
import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent
LATEST = ROOT / "data/booking_latest.json"
STATE = ROOT / "data/booking_alerts.json"
AGAIN = 10


def booked_prices(raw):
    """option_id -> pounds, for the options in direct_hotels.json."""
    known = {b["option_id"] for b in json.loads((ROOT / "direct_hotels.json").read_text())["bookings"]}
    prices = {k: float(v["gbp"]) for k, v in json.loads(raw).items()}
    unknown = sorted(set(prices) - known)
    if unknown:
        raise ValueError(f"not in direct_hotels.json: {', '.join(unknown)}")
    return prices


def compare(results, booked, state):
    """(rows to alert, new state). state: option_id -> the Booking.com price last alerted."""
    alerts, new = [], dict(state)
    for r in results:
        oid, price = r["option_id"], r.get("price_gbp")
        if oid not in booked or price is None:
            continue  # no price today: keep what was alerted before
        if price >= booked[oid]:
            new.pop(oid, None)
        elif oid not in state or price <= state[oid] - AGAIN:
            alerts.append(r)
            new[oid] = price
    return alerts, new


def message(r, name):
    text = f"{name}, {r['stay']}: Booking.com is now below your booking, at £{r['price_gbp']:,.2f} ({r.get('room')})"
    if not r.get("taxes_included"):
        text += ". Some taxes are not in this price, so check the total"
    return text


def main(argv):
    raw = os.environ.get("BOOKED_PRICES", "").strip()
    if not raw:
        print("::warning::BOOKED_PRICES is not set, so nothing was compared")
        return 0
    try:
        booked = booked_prices(raw)
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        # never print the secret's text: only what kind of mistake it is
        print(f"::error::BOOKED_PRICES can't be read ({type(e).__name__}); set it again")
        return 1
    latest = json.loads(LATEST.read_text())
    if latest["date"] != datetime.now(ZoneInfo("Europe/London")).date().isoformat():
        print(f"No Booking.com prices for today yet (latest {latest['date']}); nothing compared")
        return 0
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    alerts, new = compare(latest["results"], booked, state)
    info = {b["option_id"]: b for b in json.loads((ROOT / "direct_hotels.json").read_text())["bookings"]}
    print(f"{sum(r['option_id'] in booked and r.get('price_gbp') is not None for r in latest['results'])} of {len(booked)} direct bookings compared; {len(alerts)} new alert(s)")
    for r in alerts:
        b = info[r["option_id"]]
        print("::error title=Cheaper on Booking.com::" + message({**r, "stay": f"{b['checkin']} to {b['checkout']}"}, b["hotel"]))
    if "--write" in argv:
        if new != state:
            STATE.write_text(json.dumps(new, indent=1, sort_keys=True) + "\n")
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"alerts={len(alerts)}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
