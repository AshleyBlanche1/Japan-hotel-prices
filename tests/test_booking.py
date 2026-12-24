"""Offline tests for booking_check.py (no network). Response shapes copied from what
Booking.com's /dml/graphql returned on 2026-11-13 (see docs/booking-endpoints.md)."""
import json
import os
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import booking_check as bc

N = len(bc.HOTELS)  # options in hotels.json (33 since 21 Dec 2026)

JW, HILTON = 14630603, 12078874
FIELDS = ["date", "option_id", "site", "checked_at", "price_gbp", "price_any_gbp", "genius_gbp",
          "before_discount_gbp", "price_jpy", "room", "taxes_included", "refundable",
          "free_cancellation_until", "discounts", "members_price", "source", "status"]
STATUSES = ("ok", "non-refundable only", "sold out", "robot check", bc.NOT_LISTED)


def result(hid, amount, fc=True, charges="Includes taxes and charges", sold_out=False, currency="GBP",
           room="Family Twin Room", room_id=1207887415, occupancy=3, fc_until="2027-08-16T15:00:00Z"):
    return {"displayName": {"text": "x"}, "basicPropertyData": {"id": hid, "pageName": "x"},
            "policies": {"showFreeCancellation": fc}, "soldOutInfo": {"isSoldOut": sold_out},
            "priceDisplayInfoIrene": None if amount is None else {
                "chargesInfo": {"translation": charges},
                "displayPrice": {"amountPerStay": {"amountUnformatted": amount, "currency": currency}}},
            "blocks": [] if amount is None else [{"blockId": {"roomId": str(room_id), "occupancy": occupancy},
                                                  "finalPrice": {"amount": amount, "currency": currency},
                                                  "freeCancellationUntil": fc_until if fc else None}],
            "matchingUnitConfigurations": None if amount is None else
                {"unitConfigurations": [{"name": room, "unitId": room_id}]}}


def page(*results):
    return {"data": {"searchQueries": {"search": {"results": list(results)}}}}


def fields(any_page, hid, fc_page=None):
    a, s = bc.offer(any_page, hid)
    f, fs = bc.offer(fc_page, hid) if fc_page else (None, None)
    return bc.row("2026-11-14", "x", "t", bc.combine(a, s, f, fs), "GitHub")


class FakeResponse:
    def __init__(self, status, text, headers=None):
        self.status_code, self.text, self.headers = status, text, headers or {}

    def json(self):
        return json.loads(self.text)


def test_free_cancellation_cheapest():
    # Observed: JW Marriott 8-12 Aug, first result, nearby hotels after it
    r = fields(page(result(JW, 1804.24462787781, room="Urban Deluxe Twin", room_id=1463060301,
                           fc_until="2027-07-24T15:00:00Z"), result(1, 950.0)), JW)
    assert list(r) == FIELDS
    assert r["status"] == "ok" and r["price_gbp"] == r["price_any_gbp"] == 1804.24
    assert r["room"] == "Urban Deluxe Twin" and r["taxes_included"] is True and r["refundable"] is True
    assert r["free_cancellation_until"] == "2027-07-24"  # website: "Free cancellation before 25 July 2027"
    assert r["genius_gbp"] is None and r["before_discount_gbp"] is None and r["price_jpy"] is None
    assert r["source"] == "Booking.com check via GitHub (2 adults, 1 child aged 10)"
    # Our hotel not listed first: still picked by id
    assert fields(page(result(1, 500.0), result(JW, 1804.0)), JW)["price_any_gbp"] == 1804.0


def test_non_refundable_cheapest():
    # Observed: Hilton Kyoto 17-19 Aug, cheapest £423.21 non-refundable; with fc=2 filter £509.88
    cheap = page(result(HILTON, 423.21, fc=False, charges="Additional charges may apply", room="Twin Room", room_id=1))
    fc = page(result(HILTON, 509.88454016434866, charges="Additional charges may apply"))
    r = fields(cheap, HILTON, fc)
    assert r["status"] == "ok" and r["price_any_gbp"] == 423.21 and r["price_gbp"] == 509.88
    assert r["room"] == "Family Twin Room" and r["refundable"] is True and r["taxes_included"] is False
    assert r["free_cancellation_until"] == "2027-08-16"
    # No free-cancellation rate at all
    r = fields(cheap, HILTON, page(result(HILTON, None)))
    assert r["status"] == "non-refundable only" and r["price_gbp"] is None and r["price_any_gbp"] == 423.21
    assert r["refundable"] is False and r["free_cancellation_until"] is None
    # Hotel drops out of the free-cancellation results: also non-refundable only
    assert fields(cheap, HILTON, page(result(1, 300.0)))["status"] == "non-refundable only"
    # Free-cancellation request failed: say so, never guess
    a, s = bc.offer(cheap, HILTON)
    r = bc.row("d", "x", "t", bc.combine(a, s, None, "failed: ConnectionError: reset"), "Mac")
    assert r["price_gbp"] is None and r["refundable"] is False and r["status"].startswith("error: free-cancellation")


def test_no_price():
    assert fields(page(result(JW, None)), JW)["status"] == "error: no rate for 2 adults + 1 child"
    assert fields(page(result(JW, 0)), JW)["status"] == "error: no rate for 2 adults + 1 child"
    # occupancy is unreliable: 2 (JW Marriott) and 0 (Prince hotels) are valid party rates
    assert fields(page(result(JW, 900.0, occupancy=2)), JW)["status"] == "ok"
    assert fields(page(result(277479, 2103.58, occupancy=0, charges="Additional charges may apply")), 277479)["price_gbp"] == 2103.58
    assert fields(page(result(JW, 900.0, occupancy=1)), JW)["status"] == "error: no rate for 2 adults + 1 child"
    assert fields(page(result(JW, 900.0, sold_out=True)), JW)["status"] == "sold out"
    assert fields(page(result(1, 900.0)), JW)["status"] == bc.NOT_LISTED  # a warning, not an error
    assert fields(page(result(JW, 900.0, currency="JPY")), JW)["status"].startswith("error")
    r = fields(page(result(JW, None)), JW)
    assert all(r[k] is None for k in ("price_gbp", "price_any_gbp", "room", "taxes_included")) and r["refundable"] is False


def test_classify():
    # Observed without cookies on the hotel page: HTTP 202 + AWS WAF challenge HTML
    challenge = '<html><head><script src="/__challenge_x/challenge.js"></script><script>AwsWafIntegration</script></head></html>'
    for resp in (FakeResponse(202, challenge), FakeResponse(200, challenge),
                 FakeResponse(405, "", {"x-amzn-waf-action": "captcha"})):
        try:
            bc.classify(resp)
            raise AssertionError("challenge not detected")
        except bc.RobotCheck:
            pass
    for resp in (FakeResponse(403, "Forbidden"), FakeResponse(200, "<html>maintenance</html>"),
                 FakeResponse(200, '{"errors":[{"message":"Unknown fragment"}]}')):
        try:
            bc.classify(resp)
            raise AssertionError("error not raised")
        except RuntimeError:
            pass
    assert bc.classify(FakeResponse(200, '{"data":{"__typename":"Query"}}'))["data"]


def test_operation_names_match_queries():
    # The server rejects an operationName that is not defined in the query text
    import inspect, re
    src = inspect.getsource(bc)
    defined = set(re.findall(r"query (\w+)\(", bc.ID_QUERY + bc.SEARCH_QUERY + bc.DETAIL_QUERY))
    used = set(re.findall(r'client\.post\("(\w+)"', src))
    assert used and used <= defined, (used, defined)


class FakeClient:
    calls = 0

    def __init__(self, diagnose=False):
        pass


def with_fake_check(outcomes, fn):
    """Run fn with bc.check replaced: outcomes maps slug -> fields dict or an exception to raise."""
    asked = []
    orig_check, orig_client, orig_ids = bc.check, bc.Client, bc.IDS_FILE

    def fake_check(client, slug, ci, co, ids):
        asked.append(slug)
        o = outcomes.get(slug, dict(bc.EMPTY, price_gbp=100.0, price_any_gbp=100.0, status="ok"))
        if isinstance(o, Exception):
            raise o
        return o

    with tempfile.TemporaryDirectory() as d:
        bc.check, bc.Client, bc.IDS_FILE = fake_check, FakeClient, os.path.join(d, "ids.json")
        try:
            return fn(d), asked
        finally:
            bc.check, bc.Client, bc.IDS_FILE = orig_check, orig_client, orig_ids


def test_file_format_and_robot_check():
    def go(d):
        return bc.run(bc.HOTELS, os.path.join(d, "latest.json"))
    # Challenge on the 4th option: it and every later option are "robot check", nothing more is asked
    doc, asked = with_fake_check({"the-prince-sakura-tower-tokyo": bc.RobotCheck("HTTP 202")}, go)
    assert list(doc) == ["date", "checked_at", "runner", "attempts", "max_attempts", "unpriced_since", "results"]
    assert doc["runner"] in ("mac", "github-actions") and doc["attempts"] == 1 and doc["unpriced_since"] == {}
    assert doc["max_attempts"] == bc.MAX_ATTEMPTS
    assert [r["option_id"] for r in doc["results"]] == [h[0] for h in bc.HOTELS]  # every option, in order
    assert all(list(r) == FIELDS and r["date"] == doc["date"] for r in doc["results"])
    assert [r["status"] for r in doc["results"]][3:] == ["robot check"] * (N - 3) and len(asked) == 4
    assert all(r["status"] in STATUSES or r["status"].startswith("error: ") for r in doc["results"])
    # A dropped connection on one option is recorded and the rest carry on
    doc, asked = with_fake_check({"hilton-kyoto": ConnectionError("reset")}, go)
    assert doc["results"][14]["status"].startswith("error: ConnectionError") and len(asked) == N
    assert doc["results"][14]["price_gbp"] is None and doc["results"][15]["status"] == "ok"


def prev_doc(date, status_for, attempts=None):
    doc = {"date": date, "checked_at": "x", "runner": "github-actions", "results": [
        dict(bc.row(date, h[0], "earlier", dict(bc.EMPTY, price_gbp=1.0, price_any_gbp=1.0, status="ok"), "GitHub"),
             status=status_for(i)) for i, h in enumerate(bc.HOTELS)]}
    if attempts is not None:
        doc["attempts"] = attempts
    return doc


def go_with(prev, **kw):
    def go(d):
        p = os.path.join(d, "latest.json")
        json.dump(prev, open(p, "w"))
        return bc.run(bc.HOTELS, p, **kw)
    return go


def test_same_day_rerun():
    today = bc.datetime.now(bc.LONDON).date().isoformat()

    # A second attempt: only the "robot check" options (here 3 onwards) are asked again
    state = {}
    robot_from_3 = prev_doc(today, lambda i: "robot check" if i > 2 else "ok", attempts=1)
    doc, asked = with_fake_check({}, go_with(robot_from_3, state=state))
    assert asked == [h[1] for h in bc.HOTELS[3:]] and state["blocked"] is False and state["acted"] is True
    assert [r["status"] for r in doc["results"]] == ["ok"] * N and doc["results"][0]["checked_at"] == "earlier"
    assert doc["attempts"] == state["attempts"] == 2 and len(state["new"]) == N - 3
    # 21 Dec 2026: today's file was written before the 12 new options were added: only they are asked,
    # the 21 already priced today are kept
    before = prev_doc(today, lambda i: "ok", attempts=1)
    before["results"] = before["results"][:21]
    doc, asked = with_fake_check({}, go_with(before))
    assert asked == [h[1] for h in bc.HOTELS[21:]] and [r["option_id"] for r in doc["results"]] == [h[0] for h in bc.HOTELS]
    assert all(r["checked_at"] == "earlier" for r in doc["results"][:21]) and doc["attempts"] == 2
    # ...and if it is challenged too, state says so
    state = {}
    doc, asked = with_fake_check({"jw-marriott-tokyo": bc.RobotCheck("HTTP 202")},
                                 go_with(prev_doc(today, lambda i: "robot check", attempts=1), state=state))
    assert state["blocked"] is True and len(asked) == 2 and doc["results"][1]["status"] == "robot check"

    # Nothing to ask if today's file is settled (sold out and not listed are answers): no new file
    clean = prev_doc(today, lambda i: "sold out" if i == 0 else (bc.NOT_LISTED if i == 11 else "ok"))
    state = {}
    doc, asked = with_fake_check({}, go_with(clean, state=state))
    assert doc is None and asked == [] and state["acted"] is False
    # Robot check / error options are re-asked, priced ones kept
    doc, asked = with_fake_check({}, go_with(prev_doc(today, lambda i: "robot check" if i >= 19 else
                                                      ("error: HTTP 500" if i == 4 else "ok"), attempts=1)))
    assert asked == [bc.HOTELS[i][1] for i in [4] + list(range(19, N))] and len(doc["results"]) == N
    assert doc["results"][5]["checked_at"] == "earlier" and doc["results"][4]["checked_at"] != "earlier"

    # Yesterday's file: nothing is carried forward, a full run
    doc, asked = with_fake_check({}, go_with(prev_doc("2000-01-01", lambda i: "ok", attempts=3)))
    assert len(asked) == N and doc["attempts"] == 1
    assert all(r["date"] == today and r["checked_at"] != "earlier" for r in doc["results"])

    # All of today's attempts made: ask nothing more until tomorrow, unless forced
    assert bc.MAX_ATTEMPTS == 8
    used_up = prev_doc(today, lambda i: "robot check", attempts=bc.MAX_ATTEMPTS)
    doc, asked = with_fake_check({}, go_with(used_up))
    assert doc is None and asked == []
    doc, asked = with_fake_check({}, go_with(prev_doc(today, lambda i: "robot check", attempts=bc.MAX_ATTEMPTS - 1)))
    assert len(asked) == N and doc["attempts"] == bc.MAX_ATTEMPTS
    doc, asked = with_fake_check({}, go_with(used_up, force=True))
    assert len(asked) == N and doc["attempts"] == bc.MAX_ATTEMPTS + 1


def test_late_run_after_midnight():
    # 11 and 14 Dec 2026: the evening run started after midnight, became the day's first attempt
    # and hit a robot check; the old rule then refused every later run that day. Now a file from
    # before attempts were counted (no "attempts") counts as one attempt and the next run retries.
    today = bc.datetime.now(bc.LONDON).date().isoformat()
    state = {}
    doc, asked = with_fake_check({}, go_with(prev_doc(today, lambda i: "robot check"), state=state))
    assert len(asked) == N and doc["attempts"] == 2 and state["blocked"] is False


def test_attempts_spaced_three_hours():
    # Robot checks come in spells: a retry within three hours of the last attempt asks nothing
    today = bc.datetime.now(bc.LONDON).date().isoformat()
    now = bc.datetime.now(bc.timezone.utc)
    def blocked_at(hours_ago):
        return prev_doc(today, lambda i: "robot check", attempts=1) | {
            "checked_at": (now - bc.timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    state = {}
    doc, asked = with_fake_check({}, go_with(blocked_at(1), state=state))
    assert doc is None and asked == [] and state["acted"] is False
    doc, asked = with_fake_check({}, go_with(blocked_at(1), force=True))
    assert len(asked) == N
    doc, asked = with_fake_check({}, go_with(blocked_at(3.1)))
    assert len(asked) == N and doc["attempts"] == 2
    # A complete day says so, whatever the time; yesterday's file never holds a run back
    done = prev_doc(today, lambda i: "ok") | {"checked_at": now.strftime("%Y-%m-%dT%H:%M:%SZ")}
    assert with_fake_check({}, go_with(done))[0] is None
    late = prev_doc("2000-01-01", lambda i: "robot check", attempts=3) | {"checked_at": now.strftime("%Y-%m-%dT%H:%M:%SZ")}
    assert len(with_fake_check({}, go_with(late))[1]) == N
    assert bc.parse_utc("2026-12-15T06:31:02Z").hour == 6 and bc.parse_utc("x") is None and bc.parse_utc(None) is None


def test_today_status_for_watchdogs():
    # The watchdogs ask "is a try due?" without asking Booking.com; it must agree with run()
    today = bc.datetime.now(bc.LONDON).date().isoformat()
    now = bc.datetime.now(bc.timezone.utc)
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "latest.json")
        st = bc.today_status(bc.HOTELS, p)   # no file yet
        assert st["due"] and len(st["todo"]) == N and st["priced"] == 0 and not st["complete"]
        for doc, due, complete in [
            (prev_doc(today, lambda i: "ok"), False, True),
            (prev_doc("2000-01-01", lambda i: "ok", attempts=3), True, False),
            (prev_doc(today, lambda i: "robot check", attempts=bc.MAX_ATTEMPTS), False, False),
            (prev_doc(today, lambda i: "robot check", attempts=1)
             | {"checked_at": (now - bc.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")}, False, False),
            (prev_doc(today, lambda i: "robot check", attempts=1)
             | {"checked_at": (now - bc.timedelta(hours=3.1)).strftime("%Y-%m-%dT%H:%M:%SZ")}, True, False)]:
            json.dump(doc, open(p, "w"))
            st = bc.today_status(bc.HOTELS, p)
            assert (st["due"], st["complete"]) == (due, complete), st["reason"]
        assert bc.today_status(bc.HOTELS, p, force=True)["due"]
        out = os.path.join(d, "gh_out")
        os.environ["GITHUB_OUTPUT"] = out
        try:
            assert bc.main(["--due", "--out", p]) == 0
        finally:
            del os.environ["GITHUB_OUTPUT"]
        assert "due=true" in open(out).read()


def test_unpriced_since_and_history():
    today = bc.datetime.now(bc.LONDON).date().isoformat()
    dusit = 11
    # Yesterday's file (older format) already had Dusit Thani unlisted: 'since' carries over
    yesterday = prev_doc("2026-11-18", lambda i: bc.NOT_LISTED if i == dusit else "ok")
    doc, _ = with_fake_check({"dusit-thani-kyoto": dict(bc.EMPTY, status=bc.NOT_LISTED),
                              "1-tokyo": dict(bc.EMPTY, status="sold out")}, go_with(yesterday))
    assert doc["unpriced_since"] == {bc.HOTELS[dusit][0]: {"status": bc.NOT_LISTED, "since": "2026-11-18"},
                                     bc.HOTELS[0][0]: {"status": "sold out", "since": today}}
    # A different status starts a new 'since'
    doc2, _ = with_fake_check({"dusit-thani-kyoto": dict(bc.EMPTY, status="sold out")}, go_with(doc | {"date": "x"}))
    assert doc2["unpriced_since"] == {bc.HOTELS[dusit][0]: {"status": "sold out", "since": today}}
    # History gets this run's priced rows only
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "h.jsonl")
        n = bc.append_history(doc["results"], p)
        lines = [json.loads(x) for x in open(p)]
        assert n == len(lines) == N - 2 and all(r["status"] in bc.PRICED for r in lines)


def test_attempt_log():
    # Each attempt is logged: outcome, how far it got and where the challenge came from
    state = {}
    class Last(FakeClient):
        def __init__(self, diagnose=False):
            self.calls, self.last = 4, {"http": 202, "waf": "challenge", "pop": "IAD61-P1"}
    with tempfile.TemporaryDirectory() as d:
        orig = bc.Client
        def go(dd):
            bc.Client = Last
            try:
                return bc.run(bc.HOTELS, os.path.join(dd, "latest.json"), state=state)
            finally:
                bc.Client = orig
        doc, asked = with_fake_check({"the-prince-sakura-tower-tokyo": bc.RobotCheck("HTTP 202")}, go)
        e = state["log"]
        assert e["outcome"] == "blocked" and e["attempt"] == 1 and e["asked"] == N and e["priced"] == 3
        assert e["blocked_at"] == {"http": 202, "waf": "challenge", "pop": "IAD61-P1", "request": 4} and e["pop"] == "IAD61-P1"
        p = os.path.join(d, "attempts.jsonl")
        bc.append_attempt(e, p); bc.append_attempt(dict(e, outcome="ok", at="2026-12-15T13:31:00Z"), p)
        bc.block_report(p)   # prints, must not fail
        assert len(open(p).readlines()) == 2
    bc.block_report(os.path.join(tempfile.gettempdir(), "no-such-file.jsonl"))


def detailed(hid, gbp, jpy, before=None, discounts=(), **kw):
    """A result as DETAIL_QUERY returns it (shape seen on 24 Dec 2026)."""
    r = result(hid, gbp, **kw)
    r["priceDisplayInfoIrene"]["displayPrice"]["amountPerStayHotelCurr"] = {"amountUnformatted": jpy, "currency": "JPY"}
    r["priceDisplayInfoIrene"]["priceBeforeDiscount"] = {"amountPerStay": {"amountUnformatted": before or 0.0, "currency": "GBP" if before else ""}}
    r["priceDisplayInfoIrene"]["discounts"] = [{"name": {"translation": n}, "amount": {"amountUnformatted": a, "currency": "GBP"}} for n, a in discounts]
    return r


def test_yen_and_discounts():
    for part in ("amountPerStayHotelCurr", "priceBeforeDiscount", "discounts", "mealPlanId"):
        assert part in bc.DETAIL_QUERY and part not in bc.SEARCH_QUERY
    r = fields(page(detailed(JW, 1486.4114121243, 306575.28, 2202.09098, [("Bonus savings", 495.4704707), ("Genius discount", 220.2090981)])), JW)
    assert (r["price_gbp"], r["price_jpy"], r["before_discount_gbp"]) == (1486.41, 306575.28, 2202.09)
    assert r["discounts"] == [{"name": "Bonus savings", "gbp": 495.47}, {"name": "Genius discount", "gbp": 220.21}]
    assert r["members_price"] is True and list(r) == FIELDS
    # no discount: an empty list, and the reply's 0.0 "before" price is not a price
    r = fields(page(detailed(JW, 933.04, 192441.384165)), JW)
    assert r["price_jpy"] == 192441.38 and r["before_discount_gbp"] is None and r["discounts"] == [] and r["members_price"] is False
    # cheapest rate non-refundable: the yen and discounts belong to the free-cancellation rate that price_gbp is
    r = fields(page(detailed(JW, 500.0, 103000.0, fc=False)), JW, page(detailed(JW, 600.0, 123600.0, 700.0, [("Genius discount", 100.0)])))
    assert (r["price_gbp"], r["price_jpy"], r["price_any_gbp"], r["members_price"]) == (600.0, 123600.0, 500.0, True)
    r = fields(page(detailed(JW, 500.0, 103000.0, fc=False)), JW, page(result(1, 5.0)))
    assert r["status"] == "non-refundable only" and r["price_jpy"] is None and r["members_price"] is None
    # changed or broken extras never cost the pound price
    for bad in ("x", 5, [None], [{"name": "x"}], {"a": 1}):
        d = detailed(JW, 600.0, 1.0)
        for k in ("discounts", "priceBeforeDiscount"):
            d["priceDisplayInfoIrene"][k] = bad
        assert fields(page(d), JW)["price_gbp"] == 600.0


def test_falls_back_to_the_plain_request():
    class C:
        def __init__(self, errors):
            self.errors, self.asked = errors, []

        def post(self, op, query, variables, label=None):
            self.asked.append("detail" if query == bc.DETAIL_QUERY else "plain")
            e = self.errors.get(self.asked[-1])
            if e:
                raise e
            return page(result(JW, 600.0))

    ids = {"jw": JW}
    c = C({"detail": RuntimeError('GraphQL: Cannot query field "discounts" on type "PriceDisplayInfoIrene".')})
    for _ in range(2):  # asked once with the extras, then plain for the rest of the run
        r = bc.check(c, "jw", "a", "b", ids)
        assert r["price_gbp"] == 600.0 and r["price_jpy"] is None and r["discounts"] is None
    assert c.asked == ["detail", "plain", "plain"]
    c = C({})
    assert bc.check(c, "jw", "a", "b", ids)["status"] == "ok" and c.asked == ["detail"]  # no extra request
    # a robot check or an outage is not retried with the plain request
    for e in (bc.RobotCheck("HTTP 202"), RuntimeError("HTTP 503")):
        c = C({"detail": e})
        try:
            bc.check(c, "jw", "a", "b", ids)
            raise AssertionError("should have raised")
        except (bc.RobotCheck, RuntimeError) as got:
            assert got is e and c.asked == ["detail"]
    # both refused: the error is reported, and the extras are not blamed
    c = C({"detail": RuntimeError("GraphQL: down"), "plain": RuntimeError("GraphQL: down")})
    try:
        bc.check(c, "jw", "a", "b", ids)
        raise AssertionError("should have raised")
    except RuntimeError:
        assert not getattr(c, "plain", False)


def test_hotels():
    assert len(bc.HOTELS) == N == 33 and len({h[0] for h in bc.HOTELS}) == N
    # 21 Dec 2026: 12 options added from the Japan 2027 spreadsheet. They come after the original 21,
    # so a robot check part-way through a run never costs an original one, and have no google_name,
    # so SerpApi stays on the original 21 (33 would need about 363 of the 250 free searches a month).
    from hotels import OPTIONS
    assert all(o.get("google_name") for o in OPTIONS[:21]) and not any(o.get("google_name") for o in OPTIONS[21:])
    assert all(o["option_id"].split("-")[0] in ("tokyo", "osaka", "kyoto") and o["booking_slug"] for o in OPTIONS)
    assert [h[0].split("-")[0] for h in bc.TEST_HOTELS] == ["tokyo", "osaka", "kyoto"]
    inp = bc.search_input(JW, "2027-08-08", "2027-08-12")
    assert inp["location"] == {"destType": "HOTEL", "destId": JW} and inp["filters"] == {}
    assert inp["nbAdults"] == 2 and inp["nbChildren"] == 1 and inp["childrenAges"] == [10] and inp["nbRooms"] == 1
    assert bc.search_input(JW, "a", "b", bc.FREE_CANCELLATION)["filters"] == {"selectedFilters": "fc=2"}
    assert bc.PAUSE[0] >= 10
    assert bc.last_free_cancellation_day("2027-08-06T15:00:00Z") == "2027-08-06"
    assert bc.last_free_cancellation_day(None) is None
    # No cookies are stored or sent, even within a run
    c = bc.Client()
    assert tuple(c.s.cookies._policy.allowed_domains()) == ()  # no domain may set cookies
    req = c.s.prepare_request(bc.requests.Request("POST", bc.URL, json={}))
    assert "Cookie" not in req.headers


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("booking tests passed")
