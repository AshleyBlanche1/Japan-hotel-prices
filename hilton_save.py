"""Check and save the prices Hilton's own connector for Claude gave (cloud task "Japan 2027 Hilton prices").

Hilton's connector answers Claude but not a script, so a Claude cloud task asks it and writes each reply,
unchanged, to one file: {"<option_id>": <the get_pricing reply>, ...}. This script does everything else.

  python3 hilton_save.py --list            the stays to ask about, as JSON
  python3 hilton_save.py replies.json      check the replies; save data/hilton_latest.json and data/hilton_prices.jsonl

A reply is refused if it is for another hotel, other dates, another party or another currency, or if its
figures don't agree: Hilton sends each amount twice, in yen and in a second currency, so a digit copied
wrongly shows up as two different exchange rates.

Prices are yen for the whole stay after tax. The connector gives only the lowest rate and not its
cancellation terms, so nothing here says a rate can be cancelled.
"""
import json
import pathlib
import re
import sys
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent
LATEST = ROOT / "data/hilton_latest.json"
HISTORY = ROOT / "data/hilton_prices.jsonl"
STAYS = [b for b in json.loads((ROOT / "direct_hotels.json").read_text())["bookings"] if b["method"] == "connector"]


def yen(text):
    if not re.fullmatch(r"[\u00a5\uffe5]\d{1,3}(,\d{3})+", text):
        raise ValueError(f"not a yen amount: {text[:20]!r}")
    return int(text[1:].replace(",", ""))


def read(reply, stay):
    """(price, rate name, status) from one reply, or ValueError."""
    results = reply["results"]
    asked = results["searchMetadata"]
    if (asked["arrivalDate"], asked["departureDate"]) != (stay["checkin"], stay["checkout"]):
        raise ValueError("other dates")
    if asked["rooms"] != [{"adults": 2, "children": 1}]:
        raise ValueError("another party")
    p = results["pricing"][stay["site_code"]]
    nights = (date.fromisoformat(stay["checkout"]) - date.fromisoformat(stay["checkin"])).days
    if p["ctyhocn"] != stay["site_code"] or p["currencyCode"] != "JPY" or p["lengthOfStay"] != nights:
        raise ValueError("another hotel, currency or length of stay")
    low = p["summary"].get("lowest")
    if p["summary"]["status"]["type"] != "AVAILABLE" or not low:
        return None, None, "no rate"
    total, night = yen(low["amountAfterTaxFmt"]), yen(low["rateAmountFmt"])
    if abs((total / low["amountAfterTax"]) / (night / low["rateAmount"]) - 1) > 0.002:
        raise ValueError("the figures don't agree with each other")
    if not night * nights * 0.98 <= total <= night * nights * 1.5:
        raise ValueError("the total doesn't fit the nightly rate")
    return total, low["ratePlan"]["ratePlanName"], "ok"


def rows(replies, now):
    today, stamp = now.astimezone(ZoneInfo("Europe/London")).date().isoformat(), now.strftime("%Y-%m-%dT%H:%M:%SZ")
    out = []
    for s in STAYS:
        try:
            price, rate, status = read(replies[s["option_id"]], s)
        except (KeyError, ValueError, TypeError, IndexError, ZeroDivisionError) as e:
            price, rate, status = None, None, f"error: {type(e).__name__}: {str(e)[:80]}"
        out.append({"date": today, "option_id": s["option_id"], "site": "Hilton", "checked_at": stamp, "price_any_jpy": price, "rate_any": rate,
                    "taxes_included": True if price else None, "status": status, "source": "Hilton's connector for Claude (2 adults, 1 child)"})
    return out


def save(new, latest=LATEST, history=HISTORY):
    """One priced row per stay per day in the history; a second run the same day only fills gaps."""
    old = [json.loads(x) for x in history.read_text().splitlines() if x.strip()] if history.exists() else []
    have = {(r["date"], r["option_id"]) for r in old}
    add = [r for r in new if r["price_any_jpy"] and (r["date"], r["option_id"]) not in have]
    latest.write_text(json.dumps({"date": new[0]["date"], "checked_at": new[0]["checked_at"], "results": new}, ensure_ascii=False, indent=1) + "\n")
    if add:
        with history.open("a") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in add)
    return len(add)


def main(argv):
    if argv == ["--list"]:
        names = {"Gajoen Tokyo": "Gajoen Tokyo, LXR Hotels & Resorts"}  # the name Hilton's connector finds
        print(json.dumps([{"option_id": s["option_id"], "hotelName": names.get(s["hotel"], s["hotel"]), "arrivalDate": s["checkin"], "departureDate": s["checkout"],
                           "room1NumAdults": 2, "room1NumChildren": 1, "displayCurrency": "JPY"} for s in STAYS], indent=1))
        return 0
    if len(argv) != 1:
        sys.exit(__doc__)
    new = rows(json.loads(pathlib.Path(argv[0]).read_text()), datetime.now(timezone.utc))
    print(f"{save(new)} new price(s) saved")
    for r in new:
        print(f"  {r['option_id']}: {r['price_any_jpy'] or '-'} {r['rate_any'] or ''} [{r['status']}]")
    return 0 if any(r["price_any_jpy"] for r in new) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
