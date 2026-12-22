import importlib.util, pathlib, plistlib
from datetime import date
ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("hsc", ROOT / "mac/hotel_site_check.py")
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
PAGES = h.pages()
DAY = date(2027, 1, 9)


def test_pages():
    assert len(PAGES) == 6 and {b["chain"] for b in PAGES} == {"Hyatt", "Marriott"}
    assert all(b["url"].startswith(("https://www.hyatt.com/", "https://www.marriott.com/")) for b in PAGES)


def test_yen():
    for t in ("412345", "¥412,345", " JPY 412,345 ", "412,345円"):
        assert h.parse_yen(t) == 412345, t
    for t in ("", "abc", "1,234.50", "£1,234", "339", "41,23,45", "99999999999", "412345; rm"):
        assert h.parse_yen(t) is None, t


def test_due():
    d = lambda state, day: [b["option_id"] for b in h.due(PAGES, state, day)]
    assert len(d({}, DAY)) == 6
    done = {"last_full": "2027-01-09", "last_any": "2027-01-09"}
    assert d(done, DAY) == [] and d(done, date(2027, 1, 15)) == [] and len(d(done, date(2027, 1, 16))) == 6
    near = {"last_full": "2027-07-20", "last_any": "2027-07-20"}
    assert d(near, date(2027, 7, 21)) == ["tokyo-1-grand-hyatt-tokyo", "tokyo-1-hotel-toranomon-hills"]  # 13 and 14 days left
    assert d({**near, "last_any": "2027-07-21"}, date(2027, 7, 21)) == []      # once a day
    assert "tokyo-1-grand-hyatt-tokyo" not in d({}, date(2027, 8, 4))          # past its cancel-by date
    assert d({}, date(2027, 8, 18)) == []


def asker(replies, seen):
    it = iter(replies)
    def ask(text, buttons, answer=False):
        seen.append(text); return next(it)
    return ask


def test_check():
    opened, seen = [], []
    oid = PAGES[0]["option_id"]
    replies = [("Start", ""), ("Save", "abc"), ("Save", "300,000"), ("Skip", ""), ("OK", "")]
    rows, done = h.check(PAGES[:2], DAY, asker(replies, seen), opened.append, {oid: {"jpy": 412345}})
    assert done and [r["price_jpy"] for r in rows] == [300000] and rows[0]["option_id"] == oid
    assert opened == [b["url"] for b in PAGES[:2]] and "isn't a whole-stay price" in seen[2] and "Cheaper" in seen[-1]
    rows, done = h.check(PAGES, DAY, asker([("Not now", "")], []), opened.append)
    assert rows == [] and not done and len(opened) == 2                        # no page opened
    rows, done = h.check(PAGES, DAY, asker([("Start", ""), ("Save", "300000"), ("Stop", "")], []), opened.append)
    assert len(rows) == 1 and not done                                         # kept, and asked again tomorrow


def test_save_and_plist():
    a, b = {"option_id": "x", "checked_at": "1"}, {"option_id": "x", "checked_at": "2"}
    assert h.unsaved([a, b], [a]) == [b] and h.unsaved([a], [a]) == []
    p = plistlib.loads(plistlib.dumps(h.plist()))
    assert "Downloads" not in p["ProgramArguments"][1] and p["ProgramArguments"][2] == "timer"


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
    print("hotel site check tests passed")
