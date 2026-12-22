import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import direct_rows as d

BASE = {"date": "2027-01-05", "option_id": "a", "site": "IHG", "checked_at": "2027-01-05T09:00:00Z", "price_jpy": 200000.5, "price_any_jpy": 150000, "room": "King", "rate": "Flexible",
        "free_cancellation_until": "2027-07-13T18:00:00+09:00", "cancellation_terms": None, "room_any": "King", "rate_any": "Prepaid", "status": "ok"}
HILTON = {"date": "2027-01-05", "option_id": "h", "site": "Hilton", "checked_at": "2027-01-05T08:20:00Z", "price_any_jpy": 90000, "rate_any": "Honors Discount Advance Purchase", "status": "ok"}
text = lambda *rows: "\n".join(json.dumps(r) for r in rows) + "\n"


def test_kept_exactly_and_apart():
    r = d.merge([text(BASE)])[0]
    assert (r["cancel_jpy"], r["lowest_jpy"], r["lowest_terms"]) == (200000.5, 150000, d.PREPAID)
    assert d.merge([text({**BASE, "price_jpy": 150000})])[0]["lowest_terms"] == d.CANCEL
    assert d.merge([text({**BASE, "site": "Marriott"})])[0]["lowest_terms"] == d.UNKNOWN
    r = d.merge([text({**BASE, "price_jpy": None})])[0]
    assert r["cancel_jpy"] is None and r["lowest_terms"] == d.PREPAID


def test_hilton_never_looks_cancellable():
    r = d.merge([text(HILTON)])[0]
    assert r["cancel_jpy"] is None and r["lowest_jpy"] == 90000 and r["lowest_terms"] == d.PREPAID
    assert d.merge([text({**HILTON, "rate_any": "Best Available Rate"})])[0]["lowest_terms"] == d.UNKNOWN   # never guessed


def test_one_row_a_day():
    later = {**BASE, "checked_at": "2027-01-05T19:00:00Z", "price_any_jpy": 140000}
    got = d.merge([text(later, BASE), text(HILTON), text({**BASE, "date": "2027-01-06"}, {**BASE, "date": "2027-01-07", "price_any_jpy": None})])
    assert [(r["date"], r["option_id"], r["lowest_jpy"]) for r in got] == [("2027-01-05", "a", 140000), ("2027-01-05", "h", 90000), ("2027-01-06", "a", 150000)]


def test_real_files():
    data = pathlib.Path(__file__).resolve().parents[1] / "data"
    raw = {(r["date"], r["option_id"], r["price_any_jpy"], r.get("price_jpy")) for f in d.FILES for r in map(json.loads, (data / f).read_text().splitlines())}
    rows = d.merge((data / f).read_text() for f in d.FILES)
    assert rows and all((r["date"], r["option_id"], r["lowest_jpy"], r["cancel_jpy"]) in raw for r in rows)


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
    print("direct rows tests passed")
