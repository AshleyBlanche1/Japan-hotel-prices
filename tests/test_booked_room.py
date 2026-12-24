"""Offline tests for booked_room_check.py and dashboard_rows.py (no network, made-up prices)."""
import json
import os
import pathlib
import re
import sys
import tempfile
from datetime import datetime, timedelta, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
import booked_room_check as br
import booking_check as bc
import dashboard_rows as dr

OID = "osaka-the-royal-park-hotel-iconic-osaka-midosuji"
WANT = json.load(open(br.ROOMS))[OID]
HID, N = 77, 5
STD, SUP = "Standard Twin Room (Max 3 Persons) - Non-Smoking", "Superior Twin Room (Max 3 Persons) - Non-Smoking"
# room id, name, meal plan (2 = room only, 1 = breakfast), guests, yen for the stay
RATES = [("204", STD, 2, 3, 100000.0), (WANT["room_id"], SUP, 2, 3, 110000.0), ("204", STD, 1, 3, 130000.0),
         (WANT["room_id"], SUP, 1, 3, 140000.0), ("900", "Executive Twin Room", 1, 3, 180000.0)]


class Hotel:
    """Answers like the search: the cheapest rate at or above the filter's yen per night, else hotel not listed."""

    def __init__(self, rates, fail=None):
        self.rates, self.fail, self.asked = rates, fail, []

    def post(self, op, query, variables, label=None):
        chosen = variables["input"]["filters"]["selectedFilters"]
        self.asked.append(chosen)
        if self.fail:
            raise self.fail
        assert chosen.startswith("fc=2")
        m = re.search(r"price=JPY-(\d+)-max-1", chosen)
        left = sorted((r for r in self.rates if r[4] / N >= int(m[1] if m else 0)), key=lambda r: r[4])
        if not left:
            return {"data": {"searchQueries": {"search": {"results": []}}}}
        rid, name, meal, guests, yen = left[0]
        return {"data": {"searchQueries": {"search": {"results": [{
            "basicPropertyData": {"id": HID}, "policies": {"showFreeCancellation": True}, "soldOutInfo": {"isSoldOut": False},
            "priceDisplayInfoIrene": {"chargesInfo": {"translation": "Additional charges may apply"},
                "displayPrice": {"amountPerStay": {"amountUnformatted": yen / 200, "currency": "GBP"},
                                 "amountPerStayHotelCurr": {"amountUnformatted": yen, "currency": "JPY"}}},
            "blocks": [{"blockId": {"roomId": rid, "occupancy": guests, "mealPlanId": meal}, "freeCancellationUntil": "2027-08-08T15:00:00Z"}],
            "matchingUnitConfigurations": {"unitConfigurations": [{"name": name, "unitId": int(rid)}]}}]}}}}


def find(rates):
    h = Hotel(rates)
    return (*br.find_room(h, HID, "2027-08-12", "2027-08-17", N, WANT), h.asked)


def test_finds_the_room_not_the_cheapest():
    o, status, asked = find(RATES)
    assert status == "ok" and o["room"] == SUP and o["price_jpy"] == 110000.0 and o["price"] == 550.0 and o["matched_by"] == "id"
    assert asked == ["fc=2", "fc=2;price=JPY-20001-max-1"]
    o, status, asked = find(RATES[1:])  # already the cheapest: one search
    assert o["price_jpy"] == 110000.0 and len(asked) == 1


def test_never_another_rate():
    # Only the breakfast rate of the right room is left: no price, not the breakfast price
    o, status, asked = find([r for r in RATES if r[4] != 110000.0])
    assert o is None and status == "booked room not offered" and len(asked) <= br.MAX_STEPS
    # The right room is gone altogether
    assert find([r for r in RATES if r[1] != SUP])[:2] == (None, "booked room not offered")
    # Its old id is still on sale with breakfast: another superior twin is another room, not a new name
    other = ("555", "Superior Twin Room, Corner (Max 3 Persons)", 2, 3, 115000.0)
    assert find([r for r in RATES if r[4] != 110000.0] + [other])[0] is None
    assert find([])[:2] == (None, bc.NOT_LISTED)


def test_renamed_room():
    # Same id, new name
    o, _, _ = find([RATES[0], (WANT["room_id"], "Superior Twin, City Side", 2, 3, 111000.0)])
    assert o["matched_by"] == "id" and o["room"] == "Superior Twin, City Side"
    # New id and name, same terms
    new = ("555", "Superior Twin Room for 3", 2, 3, 112000.0)
    o, _, _ = find([RATES[0], new, RATES[4]])
    assert o["matched_by"] == "terms" and o["room"] == "Superior Twin Room for 3" and o["price_jpy"] == 112000.0
    # Not a match: with breakfast, for two, or not a superior twin
    for bad in (("555", "Superior Twin", 1, 3, 112000.0), ("555", "Superior Twin", 2, 2, 112000.0), ("555", "Deluxe Twin", 2, 3, 112000.0)):
        assert find([RATES[0], bad])[0] is None


def test_run_limits():
    now = datetime(2026, 12, 25, 7, 0, tzinfo=timezone.utc)
    ids = bc.IDS_FILE
    slug = next(o["booking_slug"] for o in br.OPTIONS if o["option_id"] == OID)
    keep = bc.LATEST, br.LATEST, bc.IDS_FILE
    with tempfile.TemporaryDirectory() as d:
        bc.LATEST, br.LATEST, bc.IDS_FILE = (os.path.join(d, x) for x in ("main.json", "room.json", "ids.json"))
        try:
            json.dump({slug: HID}, open(bc.IDS_FILE, "w"))
            main = lambda date, status: json.dump({"date": date, "results": [{"option_id": OID, "status": status}]}, open(bc.LATEST, "w"))
            for date, status in (("2026-12-24", "ok"), ("2026-12-25", "robot check")):  # not answered today: ask nothing
                main(date, status)
                h = Hotel(RATES)
                assert br.run(now, h) is None and h.asked == []
            main("2026-12-25", "ok")
            doc = br.run(now, Hotel(RATES, bc.RobotCheck("HTTP 202")))
            assert doc["results"][0]["status"] == "robot check" and doc["results"][0]["price_gbp"] is None and doc["tries"] == 1
            json.dump(doc, open(br.LATEST, "w"))
            assert br.run(now + timedelta(hours=1), Hotel(RATES)) is None  # too soon
            doc = br.run(now + timedelta(hours=3), Hotel(RATES))
            r = doc["results"][0]
            assert r["status"] == "ok" and r["site"] == "Booking.com" and r["price_jpy"] == 110000.0 and doc["tries"] == 2
            json.dump(doc, open(br.LATEST, "w"))
            assert br.run(now + timedelta(hours=9), Hotel(RATES)) is None  # settled for the day
            assert br.run(now + timedelta(days=1), Hotel(RATES)) is None  # tomorrow, but no main answer yet
        finally:
            bc.LATEST, br.LATEST, bc.IDS_FILE = keep


def test_dashboard_rows():
    base = {"date": "2026-12-25", "checked_at": "t", "price_any_gbp": 400.0, "refundable": True}
    main = {"date": "2026-12-25", "results": [dict(base, option_id=OID, site="Booking.com", price_gbp=500.0, room=STD),
                                              dict(base, option_id="kyoto-x", site="Booking.com", price_gbp=300.0, price_jpy=60000.0, room="R"),
                                              dict(base, option_id="kyoto-y", site="Booking.com", price_gbp=None, price_any_gbp=None)]}
    room = {"date": "2026-12-25", "results": [dict(base, option_id=OID, site="Booking.com", price_gbp=550.0, price_jpy=110000.0, room=SUP)]}
    got = {(r["option_id"], r["site"]): r for r in dr.rows(main, room, {OID: WANT})}
    assert set(got) == {(OID, dr.CHEAPEST), (OID, "Booking.com"), ("kyoto-x", "Booking.com")}
    assert got[(OID, "Booking.com")]["price_gbp"] == 550.0 and got[(OID, "Booking.com")]["booked_room"] is True
    assert got[(OID, dr.CHEAPEST)]["price_gbp"] == 500.0 and got[("kyoto-x", "Booking.com")]["price_jpy"] == 60000.0
    # No booked-room price today (none, unpriced, or yesterday's file): a gap, never the cheapest room in its place
    for gone in (None, {"date": "2026-12-25", "results": [dict(room["results"][0], price_gbp=None)]}, dict(room, date="2026-12-24")):
        assert (OID, "Booking.com") not in {(r["option_id"], r["site"]) for r in dr.rows(main, gone, {OID: WANT})}


def test_merge_into_the_price_log():
    D = "2026-12-25"
    row = lambda oid, site, gbp, at="06:30", date=D, **kw: dict(date=date, option_id=oid, site=site, price_gbp=gbp, checked_at=f"{date}T{at}:00Z", **kw)
    doc = {"date": D, "results": [row(OID, dr.CHEAPEST, 500.0, price_jpy=1.0), row(OID, "Booking.com", 550.0, "06:40", booked_room=True),
                                  row("kyoto-x", "Booking.com", 300.0, price_jpy=60000.0)]}
    others = [row(OID, "Booking.com", 499.0, date="2026-12-24"), row("kyoto-x", "Booking.com via TripAdvisor", 280.0), row("kyoto-z", "Booking.com", 9.0)]
    # the older sync saved the cheapest room as the hotel's price, and a short row for the other hotel
    log = others + [row(OID, "Booking.com", 500.0), row("kyoto-x", "Booking.com", 300.0)]
    out, added, replaced = dr.merge(log, doc, {OID: WANT})
    assert out[:3] == others and (added, replaced) == (1, 2) and len(out) == 6
    assert sorted(map(str, out[3:])) == sorted(map(str, doc["results"]))
    assert dr.merge(out, doc, {OID: WANT}) == (out, 0, 0)  # run again: nothing to do
    # no booked-room price today: a gap under Booking.com, the cheapest room under its own site
    gap = {"date": D, "results": [r for r in doc["results"] if not r.get("booked_room")]}
    out, _, _ = dr.merge(log, gap, {OID: WANT})
    assert [r["site"] for r in out if r["option_id"] == OID and r["date"] == D] == [dr.CHEAPEST]
    # a later check already in the log is kept
    later = [row("kyoto-x", "Booking.com", 310.0, "12:00")]
    assert later[0] in dr.merge(later, doc, {OID: WANT})[0]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("booked room tests passed")
