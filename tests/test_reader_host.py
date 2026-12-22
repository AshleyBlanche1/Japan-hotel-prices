import importlib.util, json, pathlib, struct, subprocess, sys, tempfile
from datetime import date
ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("host", ROOT / "reader/host.py")
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
DAY = date(2027, 1, 5)
ROW = {"option_id": "osaka-intercontinental-osaka", "checked_at": "2027-01-05T10:00:00Z", "price_jpy": 412345.5, "price_any_jpy": 400000, "status": "ok", "room": "King", "rate": "Flexible",
       "free_cancellation_until": None, "cancellation_terms": None, "room_any": "King", "rate_any": "Prepaid"}


def fails(kind, f, *a, **k):
    try:
        f(*a, **k)
    except kind:
        return True
    return False


def test_list():
    all_ = h.bookings(DAY)
    assert len(all_) == 14 and {b["chain"] for b in all_} == {"IHG", "Hyatt", "Marriott"}
    assert all(b["url"].startswith(("https://www.ihg.com/", "https://www.hyatt.com/", "https://www.marriott.com/")) for b in all_)
    i = next(b for b in all_ if b["option_id"] == ROW["option_id"])["url"]
    assert "qSlH=OSAHA&qCiD=12&qCiMy=072027&qCoD=17&qCoMy=072027&qAdlt=2&qChld=1" in i      # IHG counts months from 0
    assert all(b["cancel_by"] >= "2027-08-01" for b in h.bookings(date(2027, 8, 1)))
    manifest = json.loads((ROOT / "reader/extension/manifest.json").read_text())
    import base64, hashlib
    digest = hashlib.sha256(base64.b64decode(manifest["key"])).hexdigest()[:32]
    assert h.EXTENSION == digest.translate(str.maketrans("0123456789abcdef", "abcdefghijklmnop"))


def test_clean():
    known = h.bookings(DAY)
    row = h.clean([ROW], known, DAY)[0]
    assert row["price_jpy"] == 412345.5 and row["site"] == "IHG" and row["date"] == "2027-01-05"
    for bad in ({"option_id": "other"}, {"status": "blocked"}, {"price_jpy": 66200 / 10}, {"price_jpy": "412345"}, {"price_jpy": float("nan")}, {"price_jpy": True}, {"checked_at": "today"}):
        assert fails(ValueError, h.clean, [{**ROW, **bad}], known, DAY), bad
    assert "booked_jpy" not in h.clean([{**ROW, "booked_jpy": 1}], known, DAY)[0]            # never saved: the repo is public


def test_push():
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t); g = lambda *a: subprocess.run(["git", *a], check=True, capture_output=True, text=True).stdout
        g("init", "-q", "--bare", "-b", "main", str(t / "origin")); g("clone", "-q", str(t / "origin"), str(t / "repo"))
        r = t / "repo"; git = lambda *a: g("-C", str(r), *a)
        git("config", "user.email", "t@example.com"); git("config", "user.name", "t")
        (r / "data").mkdir(); (r / "data/x").write_text("x"); git("add", "."); git("commit", "-qm", "x"); git("push", "-q", "origin", "HEAD:main")
        w = t / "waiting"; w.write_text('{"a": 1}\n')
        git("switch", "-qc", "other"); assert fails(RuntimeError, h.push, r, w) and w.exists()  # kept when it can't save
        git("switch", "-q", "main"); (r / "data/x").write_text("y"); git("add", "."); assert fails(RuntimeError, h.push, r, w)
        git("reset", "-q", "--hard")
        assert h.push(r, w) == 1 and not w.exists()
        assert g("-C", str(t / "origin"), "show", "main:data/page_prices.jsonl") == '{"a": 1}\n'
        g("clone", "-q", str(t / "origin"), str(t / "bot")); b = lambda *x: g("-C", str(t / "bot"), "-c", "user.name=b", "-c", "user.email=b@example.com", *x)
        (t / "bot/data/y").write_text("y"); b("add", "."); b("commit", "-qm", "bot"); b("push", "-q", "origin", "HEAD:main"); b("push", "-q", "origin", "HEAD:refs/heads/second")
        git("fetch", "-q", "origin", "main", "second")                                        # another fetch, two branches: must not matter
        w.write_text('{"b": 2}\n'); assert h.push(r, w) == 1 and (r / "data/y").exists()
        w.write_text('{"a": 1}\n'); assert h.push(r, w) == 0                                  # never twice


def test_talks_to_chrome():
    body = json.dumps({"cmd": "nonsense"}).encode()
    out = subprocess.run([sys.executable, str(ROOT / "reader/host.py"), "serve"], input=struct.pack("=I", len(body)) + body, capture_output=True).stdout
    assert struct.unpack("=I", out[:4])[0] == len(out) - 4 and json.loads(out[4:])["ok"] is False


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
    print("reader host tests passed")
