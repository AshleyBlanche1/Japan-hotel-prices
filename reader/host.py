"""Mac helper for the Chrome page reader (reader/extension). Chrome starts it; it is never left running.

  python3 reader/host.py install      let the extension talk to this helper
  python3 reader/host.py uninstall    undo that

The extension sends one of two messages:
  list    the bookings to open, from direct_hotels.json, with the booked price if it is saved on this Mac
          (booked_prices.json, never in the repo: it is public)
  save    the rows it read. They are checked, added to data/page_prices.jsonl, committed and pushed on main.
          Nothing is lost if that fails: rows wait in the Library folder and go with the next save.
"""
import json
import math
import pathlib
import re
import shlex
import struct
import subprocess
import sys
from datetime import date

REPO = pathlib.Path(__file__).resolve().parents[1]
HOME = pathlib.Path.home() / "Library/Application Support/japan-2027"
WAITING = HOME / "page_prices_waiting.jsonl"
TARGET = "data/page_prices.jsonl"
NAME = "com.japan2027.reader"
EXTENSION = "acbkighnpmnbpbjoccnjojmlonmligma"
CHROME = pathlib.Path.home() / f"Library/Application Support/Google/Chrome/NativeMessagingHosts/{NAME}.json"
TEXT = ("room", "rate", "free_cancellation_until", "cancellation_terms", "room_any", "rate_any")
STATUSES = ("ok", "non-refundable only", "sold out")


def bookings(today, repo=REPO):
    listed = json.loads((repo / "direct_hotels.json").read_text())["bookings"]
    return [b for b in listed if b["method"] == "page" and b["cancel_by"] >= today.isoformat()]


def listing(today):
    private = HOME / "booked_prices.json"
    booked = json.loads(private.read_text()) if private.exists() else {}
    return [{**b, "booked_jpy": booked.get(b["option_id"], {}).get("jpy")} for b in bookings(today)]


def clean(rows, known, today):
    """The rows as they will be saved. Anything unexpected is refused, not repaired."""
    sites = {b["option_id"]: b["chain"] for b in known}
    out = []
    for r in rows:
        if r["option_id"] not in sites or r["status"] not in STATUSES:
            raise ValueError(f"unexpected row: {str(r.get('option_id'))[:60]}")
        if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", r["checked_at"]):
            raise ValueError("unexpected time")
        for k in ("price_jpy", "price_any_jpy"):
            if r[k] is not None and not (type(r[k]) in (int, float) and math.isfinite(r[k]) and 10_000 <= r[k] <= 10_000_000):
                raise ValueError(f"{r['option_id']}: unlikely whole-stay price")
        out.append({"date": today.isoformat(), "option_id": r["option_id"], "site": sites[r["option_id"]], "checked_at": r["checked_at"],
                    "price_jpy": r["price_jpy"], "price_any_jpy": r["price_any_jpy"], "status": r["status"], "taxes_included": True,
                    **{k: (str(r[k])[:200] if r.get(k) else None) for k in TEXT}})
    return out


def lines(path):
    return [x for x in path.read_text().splitlines() if x.strip()] if path.exists() else []


def push(repo=REPO, waiting=WAITING):
    """Commit and push every waiting row. Returns how many were new."""
    def git(*a):
        done = subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, timeout=60)
        if done.returncode:
            raise RuntimeError(f"git {a[0]}: {(done.stderr.strip() or 'failed').splitlines()[-1][:200]}")
        return done.stdout.strip()
    if git("branch", "--show-current") != "main":
        raise RuntimeError("the repo folder is not on main")
    if git("diff", "--cached", "--name-only"):
        raise RuntimeError("other changes are staged in the repo folder")
    # Not "git pull": it reads a list that any other fetch running at the same moment also writes to (22 Dec 2026).
    git("fetch", "origin", "main:refs/remotes/origin/main")
    git("merge", "--ff-only", "origin/main")
    have, target = set(lines(repo / TARGET)), repo / TARGET
    new = [x for x in lines(waiting) if x not in have]
    if new:
        with target.open("a") as f:
            f.write("\n".join(new) + "\n")
        git("add", TARGET)
        git("commit", "-m", f"Hotel page prices {date.today().isoformat()}")
    if git("log", "--oneline", "origin/main..main"):
        git("push", "origin", "main")
    waiting.unlink(missing_ok=True)
    return len(new)


def answer(message):
    today = date.today()
    if message.get("cmd") == "list":
        return {"ok": True, "bookings": listing(today)}
    if message.get("cmd") == "save":
        rows = clean(message["rows"], bookings(today), today)
        HOME.mkdir(parents=True, exist_ok=True)
        with WAITING.open("a") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        try:
            return {"ok": True, "message": f"Saved {push()} price(s) to GitHub."}
        except (RuntimeError, OSError, subprocess.SubprocessError) as e:
            return {"ok": True, "message": f"Kept {len(rows)} price(s) on this Mac, not on GitHub yet: {e}. They go with the next check."}
    raise ValueError("unknown request")


def serve():
    size = struct.unpack("=I", sys.stdin.buffer.read(4))[0]
    try:
        reply = answer(json.loads(sys.stdin.buffer.read(size)))
    except Exception as e:  # always answer, or Chrome only says the helper stopped
        reply = {"ok": False, "error": f"{type(e).__name__}: {e}"}
    data = json.dumps(reply).encode()
    sys.stdout.buffer.write(struct.pack("=I", len(data)) + data)
    sys.stdout.buffer.flush()


def install():
    HOME.mkdir(parents=True, exist_ok=True)
    start = HOME / "reader-host.sh"
    start.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(pathlib.Path(__file__).resolve()))} serve\n")
    start.chmod(0o700)
    CHROME.parent.mkdir(parents=True, exist_ok=True)
    CHROME.write_text(json.dumps({"name": NAME, "description": "Japan 2027 hotel page reader", "path": str(start), "type": "stdio",
                                  "allowed_origins": [f"chrome-extension://{EXTENSION}/"]}, indent=1))
    print("Helper ready. In Chrome: chrome://extensions, Developer mode on, Load unpacked, choose:")
    print(REPO / "reader/extension")


def uninstall():
    CHROME.unlink(missing_ok=True)
    (HOME / "reader-host.sh").unlink(missing_ok=True)
    print("Helper removed. Remove the extension itself in chrome://extensions.")


if __name__ == "__main__":
    {"install": install, "uninstall": uninstall, "serve": serve}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: sys.exit(__doc__))()
