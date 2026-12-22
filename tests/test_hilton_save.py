import copy, json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from datetime import datetime, timezone
import hilton_save as h

NOW = datetime(2027, 1, 5, 23, 30, tzinfo=timezone.utc)
KYOTO = next(s for s in h.STAYS if s["option_id"] == "kyoto-hilton-kyoto")
REPLY = {"results": {"pricing": {"ITMHIHI": {"ctyhocn": "ITMHIHI", "currencyCode": "JPY", "lengthOfStay": 2, "summary": {"status": {"type": "AVAILABLE"},
         "lowest": {"rateAmountFmt": "¥40,000", "rateAmount": 250.0, "amountAfterTaxFmt": "¥92,000", "amountAfterTax": 575.0, "ratePlan": {"ratePlanName": "Test rate"}}}}},
         "searchMetadata": {"arrivalDate": "2027-08-17", "departureDate": "2027-08-19", "rooms": [{"adults": 2, "children": 1}]}}}


def changed(path, value):
    r = copy.deepcopy(REPLY); at = r["results"]
    for k in path[:-1]:
        at = at[k]
    at[path[-1]] = value
    return r


def refused(reply):
    try:
        h.read(reply, KYOTO)
    except (ValueError, KeyError):
        return True


def test_read():
    assert len(h.STAYS) == 5
    assert h.read(REPLY, KYOTO) == (92000, "Test rate", "ok")
    low = ["pricing", "ITMHIHI", "summary", "lowest"]
    for path, value in ((low + ["amountAfterTaxFmt"], "¥93,000"), (low + ["amountAfterTaxFmt"], "$575"), (low + ["rateAmountFmt"], "¥41,000"), (low + ["amountAfterTax"], 557.0),
                        (["pricing", "ITMHIHI", "currencyCode"], "USD"), (["pricing", "ITMHIHI", "lengthOfStay"], 1), (["searchMetadata", "arrivalDate"], "2027-08-16"),
                        (["searchMetadata", "rooms"], [{"adults": 2, "children": 0}])):
        assert refused(changed(path, value)), path
    assert h.read(changed(["pricing", "ITMHIHI", "summary", "status", "type"], "SOLD_OUT"), KYOTO)[2] == "no rate"


def test_rows_and_save():
    got = h.rows({"kyoto-hilton-kyoto": REPLY}, NOW)
    assert len(got) == 5 and sum(r["price_any_jpy"] is not None for r in got) == 1 and sum(r["status"].startswith("error") for r in got) == 4
    assert got[0]["date"] == "2027-01-05"
    with tempfile.TemporaryDirectory() as t:
        a, b = pathlib.Path(t, "l"), pathlib.Path(t, "h")
        assert h.save(got, a, b) == 1 and h.save(got, a, b) == 0 and len(b.read_text().splitlines()) == 1
        assert json.loads(a.read_text())["date"] == "2027-01-05"


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
    print("hilton tests passed")
