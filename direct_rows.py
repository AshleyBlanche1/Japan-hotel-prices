"""One tidy list of the hotels' own prices, for the dashboard's dataset "direct".

  python3 direct_rows.py OUT.json                 from this folder's data/
  python3 direct_rows.py OUT.json --from FOLDER   from a folder holding the three files (the sync task downloads them)

Reads direct_prices.jsonl (1 Hotels), hilton_prices.jsonl (Hilton's connector) and page_prices.jsonl (IHG, Hyatt and
Marriott page reader). One row per hotel per day, the last check of that day. Prices are copied exactly, in yen for the
whole stay after tax; nothing is converted or worked out.

Two prices are kept apart in every row:
  cancel_jpy   the cheapest rate that can be cancelled free of charge
  lowest_jpy   the cheapest rate of any kind, with lowest_terms saying what is known about cancelling it
Hilton's connector gives only the lowest rate. Its price reply has no terms, but Hilton's own offers list says the
"Honors Discount Advance Purchase" rate needs full non-refundable prepayment, so that rate is marked non-refundable.
"""
import json
import pathlib
import sys

FILES = ("direct_prices.jsonl", "hilton_prices.jsonl", "page_prices.jsonl")
CANCEL, PREPAID, UNKNOWN = "can be cancelled", "non-refundable", "terms not given"


def lowest_terms(r):
    if r["site"] == "Hilton":
        return PREPAID if "Advance Purchase" in (r.get("rate_any") or "") else UNKNOWN
    if r.get("price_jpy") is not None and r["price_jpy"] == r["price_any_jpy"]:
        return CANCEL
    return UNKNOWN if r["site"] == "Marriott" else PREPAID  # Marriott only leaves the cancel-by date out; the others say it


def tidy(r):
    return {"date": r["date"], "option_id": r["option_id"], "site": r["site"], "checked_at": r["checked_at"],
            "cancel_jpy": r.get("price_jpy"), "cancel_room": r.get("room"), "cancel_rate": r.get("rate"),
            "cancel_until": r.get("free_cancellation_until"), "cancel_words": r.get("cancellation_terms"),
            "lowest_jpy": r["price_any_jpy"], "lowest_room": r.get("room_any"), "lowest_rate": r.get("rate_any"), "lowest_terms": lowest_terms(r)}


def merge(texts):
    rows = {}
    for text in texts:
        for line in text.splitlines():
            if line.strip():
                r = json.loads(line)
                key = (r["date"], r["option_id"])
                if r.get("price_any_jpy") is not None and (key not in rows or r["checked_at"] >= rows[key]["checked_at"]):
                    rows[key] = tidy(r)
    return [rows[k] for k in sorted(rows)]


def main(argv):
    if len(argv) not in (1, 3) or (len(argv) == 3 and argv[1] != "--from"):
        sys.exit(__doc__)
    folder = pathlib.Path(argv[2]) if len(argv) == 3 else pathlib.Path(__file__).resolve().parent / "data"
    rows = merge((folder / f).read_text() for f in FILES)
    pathlib.Path(argv[0]).write_text(json.dumps(rows, ensure_ascii=False, indent=0) + "\n")
    print(f"{len(rows)} rows, {len({r['option_id'] for r in rows})} hotels, latest {max(r['checked_at'] for r in rows)}")


if __name__ == "__main__":
    main(sys.argv[1:])
