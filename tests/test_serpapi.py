import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from datetime import date, timedelta
import serpapi_check as sc
from serpapi_check import extract, same_hotel, HOTELS

def test_extract():
    detail = {"name": "Hilton Kyoto", "prices": [
        {"source": "Booking.com", "rate_per_night": {"extracted_lowest": 256}},
        {"source": "Agoda", "rate_per_night": {"extracted_lowest": 240}, "total_rate": {"extracted_lowest": 482}},
    ]}
    r = extract(detail, 2)
    assert r["price_gbp"] == 512 and r["nightly_gbp"] == 256
    assert r["cheapest_site"] == "Agoda" and r["cheapest_stay_gbp"] == 482
    assert extract({"prices": []}, 2)["status"] == "no prices"

def test_matching_and_rotation():
    assert same_hotel("Hilton Kyoto", "Hilton Kyoto")
    assert not same_hotel("Hilton Kyoto", "Kyoto Tower Hotel")
    groups = [[h for i, h in enumerate(HOTELS) if i % 3 == g] for g in range(3)]
    assert [len(g) for g in groups] == [7, 7, 7]

def test_plan():
    check_day = date(2026, 12, 15)
    while check_day.toordinal() % sc.CHECK_EVERY:
        check_day += timedelta(days=1)
    other_day = check_day + timedelta(days=1)
    t = other_day.isoformat()
    blocked = {"date": t, "attempts": 3, "results": [{"status": "robot check"}] * 21}
    priced = lambda d, n: {"date": d.isoformat(), "results": [{"price_gbp": 1 if i < n else None} for i in range(21)]}
    assert sc.plan(check_day, False, {}, {}).startswith("routine")
    assert sc.plan(other_day, False, {}, {}) is None                      # not a check day
    assert sc.plan(other_day, False, {}, blocked).startswith("rescue")    # blocked on all 3 attempts
    assert sc.plan(other_day, False, {}, blocked | {"attempts": 2}) is None   # attempts left: wait
    assert sc.plan(other_day, False, {}, blocked | {"date": "2000-01-01"}) is None
    assert sc.plan(other_day, False, {}, {"date": t, "attempts": 3, "results": [{"status": "ok"}] * 21}) is None
    assert sc.plan(other_day, False, priced(other_day, 21), blocked) is None   # at most once a day
    assert sc.plan(other_day, False, priced(other_day, 3), blocked) is None
    assert sc.plan(other_day, True, priced(other_day, 3), {}) == "forced"     # forced: incomplete day only
    assert sc.plan(other_day, True, priced(other_day, 21), {}) is None
    # Budget: the most routine checks a month (8 in 31 days) plus three rescue days stay inside the free 250
    assert -(-31 // sc.CHECK_EVERY) * 21 + 3 * 21 <= 250

if __name__ == "__main__":
    test_extract(); test_matching_and_rotation(); test_plan(); print("serpapi tests passed")
