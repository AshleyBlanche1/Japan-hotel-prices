import copy, json, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from datetime import datetime, timezone
import booking_alert as ba
import direct_check as dc
from hotels import OPTIONS

NOW = datetime(2026, 12, 22, 9, tzinfo=timezone.utc)
FREE = {"deadline": {"absoluteDeadline": "2027-08-07T12:00:00+09:00"}}


def rate(room, plan, amount, rules=()):
    return {"roomTypeCode": room, "ratePlanCode": plan, "rates": [{"total": {"amountAfterTax": amount, "currencyCode": "JPY", "decimals": 2}, "cancelPolicies": list(rules)}]}


STAY = {
    "basicPropertyInfo": {"hotelCode": "96185"}, "timeSpan": {"start": "2027-08-08", "end": "2027-08-12"},
    "roomTypes": [{"roomTypeCode": c, "roomDescription": {"name": n}, "occupancy": {"maxOccupancy": m}} for c, n, m in (("KING", "Alcove King", 3), ("TWO", "For two only", 2))],
    "ratePlans": [{"ratePlanCode": "FLEX", "ratePlanName": "Flexible", "cancelPenalties": [FREE]}, {"ratePlanCode": "PRE", "ratePlanName": "Prepaid", "cancelPenalties": [{"policyCode": "AP"}]}],
    "roomRates": [rate("KING", "FLEX", 48238194, [FREE]), rate("KING", "PRE", 36636603), rate("TWO", "FLEX", 100, [FREE])],
}


class Reply:
    def __init__(self, status, body, kind="application/json"):
        self.status_code, self.body, self.ok = status, body, status < 400
        self.headers, self.content = {"content-type": kind}, b"x"

    def json(self):
        return self.body

    def raise_for_status(self):
        if not self.ok:
            raise dc.requests.HTTPError(str(self.status_code))


class Site:
    def __init__(self, token, rates=None):
        self.token, self.rates, self.calls = token, rates, 0

    def post(self, *a, **k):
        self.calls += 1
        return self.token

    def get(self, url, headers, **k):
        self.calls += 1
        assert headers["Authorization"] == "Bearer guest"
        return self.rates


GUEST = Reply(201, {"accessToken": "guest"})
status = lambda site: dc.run(site, NOW)["results"][0]["status"]


def test_bookings():
    ids = {o["option_id"]: o for o in OPTIONS}
    assert len(dc.BOOKINGS) == 20 and [b["option_id"] for b in dc.SCRIPTED] == ["tokyo-1-1-hotel-tokyo"]
    for b in dc.BOOKINGS:
        o = ids[b["option_id"]]
        assert (b["checkin"], b["checkout"]) == (o["checkin"], o["checkout"])
        assert (b["method"] == "page") == ("url" in b) and b["method"] in ("script", "page", "connector")


def test_prices():
    r = dc.extract(STAY, NOW)
    assert r["price_jpy"] == 482381.94 and r["room"] == "Alcove King" and r["status"] == "ok"   # a room for two is skipped
    assert r["price_any_jpy"] == 366366.03 and r["rate_any"] == "Prepaid"
    late = dc.extract(STAY, datetime(2027, 8, 7, 9, tzinfo=timezone.utc))                      # deadline gone
    assert late["price_jpy"] is None and late["status"] == "non-refundable only"
    empty = dc.extract({**STAY, "roomRates": []}, NOW)
    assert empty["status"] == "sold out" and empty["price_any_jpy"] is None
    usd = copy.deepcopy(STAY); usd["roomRates"][0]["rates"][0]["total"]["currencyCode"] = "USD"
    try:
        dc.extract(usd, NOW); assert False, "another currency must not be saved as yen"
    except ValueError:
        pass


def test_replies():
    dc.PAUSE = 0
    assert status(Site(GUEST, Reply(200, [STAY]))) == "ok"
    refused = Site(Reply(403, None, "text/html"))
    assert status(refused) == "blocked" and refused.calls == 1                                 # nothing asked after a refusal
    assert status(Site(GUEST, Reply(200, None, "text/html"))) == "blocked"
    assert status(Site(GUEST, Reply(500, {}))).startswith("error")
    assert status(Site(GUEST, Reply(200, []))).startswith("error")
    other = {**STAY, "timeSpan": {"start": "2027-08-09", "end": "2027-08-12"}}
    assert status(Site(GUEST, Reply(200, [other]))).startswith("error")                        # wrong dates


def test_once_a_day_and_one_notice():
    day = lambda s: {"date": "2026-12-22", "results": [{"option_id": "tokyo-1-1-hotel-tokyo", "status": s}]}
    assert all(dc.finished(day(s), "2026-12-22") for s in ("ok", "blocked", "sold out"))
    assert not dc.finished(day("error: Timeout"), "2026-12-22") and not dc.finished(day("ok"), "2026-12-23") and not dc.finished({}, "2026-12-22")
    assert dc.new_problems(day("blocked")["results"], day("ok")) and dc.new_problems(day("blocked")["results"], {})
    assert not dc.new_problems(day("blocked")["results"], day("blocked")) and not dc.new_problems(day("ok")["results"], {})


def test_alert():
    row = lambda p, o="tokyo-1-grand-hyatt-tokyo": {"option_id": o, "price_gbp": p}
    booked = {"tokyo-1-grand-hyatt-tokyo": 1000.0}
    a, s = ba.compare([row(1000)], booked, {}); assert not a and s == {}                        # the same price is no drop
    a, s = ba.compare([row(990)], booked, {}); assert len(a) == 1 and s == {"tokyo-1-grand-hyatt-tokyo": 990}
    a, s = ba.compare([row(985)], booked, s); assert not a                                      # next day: no second alert
    a, s = ba.compare([row(None)], booked, s); assert not a and s                               # no price: remembered
    a, s = ba.compare([row(980)], booked, s); assert len(a) == 1                                # £10 lower again
    a, s = ba.compare([row(1200)], booked, s); assert not a and s == {}                         # back up: reset
    a, s = ba.compare([row(1, "not-booked")], booked, {}); assert not a
    text = ba.message({**row(990), "stay": "x", "room": "Twin", "taxes_included": False}, "Hotel")
    assert "990.00" in text and "1,000" not in text and "taxes" in text                         # never the booked price


def test_secret_never_printed(capture=None):
    import contextlib, io
    out = io.StringIO()
    os.environ["BOOKED_PRICES"] = '{"tokyo-1-grand-hyatt-tokyo": {"gbp": "4321.99x"}}'
    with contextlib.redirect_stdout(out):
        assert ba.main([]) == 1
    os.environ["BOOKED_PRICES"] = ""
    with contextlib.redirect_stdout(out):
        assert ba.main([]) == 0
    assert "4321" not in out.getvalue()


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
    print("direct tests passed")
