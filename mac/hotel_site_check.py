"""Weekly reminder to look at Hyatt's and Marriott's own prices. Ashley reads them; nothing here does.

Those sites answer a person's browser, not a script, so this only opens each page in Chrome with the
dates and guests filled in, and asks for the price you see. It never reads a page.

  python3 mac/hotel_site_check.py install     copy it to your Library folder and start the timer
  python3 mac/hotel_site_check.py run         do a check now
  python3 mac/hotel_site_check.py save        add what you typed to the repo, commit and push (on main)
  python3 mac/hotel_site_check.py status      last check, and how many prices wait to be saved
  python3 mac/hotel_site_check.py uninstall   stop and remove the timer (typed prices are kept)

The timer looks every day at 10:00, or when the Mac next wakes. It asks once a week, and every day
for a hotel in the 14 days up to its cancel-by date. "Not now" asks again the next day.

Everything private stays in ~/Library/Application Support/japan-2027: a background job may not read
Downloads, and booked_prices.json must not go in the repo, which is public.
"""
import json
import pathlib
import plistlib
import re
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone

HOME = pathlib.Path.home() / "Library/Application Support/japan-2027"
LABEL = "com.japan2027.hotel-site-check"
PLIST = pathlib.Path.home() / f"Library/LaunchAgents/{LABEL}.plist"
HERE = pathlib.Path(__file__).resolve()
TITLE = "Japan 2027 hotel prices"
WEEK, CLOSE = 7, 14


def load(path, default):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return default


def pages():
    """The bookings to open: from the copy beside the installed script, else from the repo."""
    beside = HERE.with_name("direct_hotels.json")
    source = beside if beside.exists() else HERE.parents[1] / "direct_hotels.json"
    return [b for b in json.loads(source.read_text())["bookings"] if b["method"] == "page"]


def due(bookings, state, today):
    """Every open booking once a week; near its cancel-by date, that booking every day."""
    open_ = [b for b in bookings if date.fromisoformat(b["cancel_by"]) >= today]
    last = state.get("last_full")
    if not last or (today - date.fromisoformat(last)).days >= WEEK:
        return open_
    if state.get("last_any") == today.isoformat():
        return []
    return [b for b in open_ if date.fromisoformat(b["cancel_by"]) - today <= timedelta(days=CLOSE)]


def parse_yen(text):
    """412345 from '¥412,345'. None if it isn't a plausible whole-stay price in yen."""
    m = re.fullmatch(r"\s*(?:JPY|[\u00a5\uffe5])?\s*(\d{1,3}(?:,\d{3})+|\d+)\s*(?:JPY|yen|円)?\s*", text, re.I)
    value = int(m.group(1).replace(",", "")) if m else 0
    return value if 10_000 <= value <= 10_000_000 else None


def dialog(text, buttons, answer=False, wait=900):
    """(button, typed text). Text goes in as arguments, never as part of the script."""
    script = ('on run a\nset r to display dialog (item 1 of a) with title (item 2 of a) buttons (items 4 thru -1 of a) '
              'default button (item -1 of a)' + (' default answer ""' if answer else '') +
              ' giving up after ((item 3 of a) as integer)\nif gave up of r then return "gave up"\nreturn (button returned of r) & linefeed & '
              + ('(text returned of r)' if answer else '""') + '\nend run')
    out = subprocess.run(["osascript", "-e", script, text, TITLE, str(wait), *buttons], capture_output=True, text=True)
    if out.returncode:
        raise SystemExit(f"window failed: {out.stderr.strip()}")
    button, _, typed = out.stdout.rstrip("\n").partition("\n")
    return button, typed


def nice(day):
    d = date.fromisoformat(day)
    return f"{d.day} {d:%b}"


def check(bookings, today, ask=dialog, show=None, booked=None):
    """(rows typed in, finished?)."""
    show = show or (lambda url: subprocess.run(["open", "-a", "Google Chrome", url], check=True))
    booked, rows = booked or {}, []
    button, _ = ask(f"Check {len(bookings)} hotel price(s) now? Each page opens in Chrome, then you type in the price you see.", ["Not now", "Start"])
    if button != "Start":
        return rows, False
    for i, b in enumerate(bookings, 1):
        show(b["url"])
        text = (f"{i} of {len(bookings)}: {b['hotel']}, {nice(b['checkin'])} to {nice(b['checkout'])}\n\n"
                "Cheapest rate you can cancel free of charge: total for the whole stay in yen, including taxes and fees.")
        hint = ""
        while True:
            button, typed = ask(hint + text, ["Stop", "Skip", "Save"], answer=True)
            if button in ("Stop", "gave up"):
                return rows, False
            if button == "Skip":
                break
            price = parse_yen(typed)
            if price:
                rows.append({"date": today.isoformat(), "option_id": b["option_id"], "site": b["chain"],
                             "checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                             "price_jpy": price, "source": "typed in from the hotel's own website"})
                break
            hint = f"“{typed}” isn't a whole-stay price in yen, such as 412,345.\n\n"
    names = {b["option_id"]: f"{b['hotel']}, {nice(b['checkin'])}" for b in bookings}
    cheaper = [f"{names[r['option_id']]}: ¥{r['price_jpy']:,} (you booked ¥{booked[r['option_id']]['jpy']:,})"
               for r in rows if r["option_id"] in booked and r["price_jpy"] < booked[r["option_id"]]["jpy"]]
    if rows:
        ask(("Cheaper than your booking:\n\n" + "\n".join(cheaper)) if cheaper else
            "Saved. None is cheaper than your booking." if booked else "Saved.", ["OK"])
    return rows, True


def run(force):
    HOME.mkdir(parents=True, exist_ok=True)
    today, state = date.today(), load(HOME / "state.json", {})
    todo = [b for b in pages() if date.fromisoformat(b["cancel_by"]) >= today] if force else due(pages(), state, today)
    if not todo:
        print("Nothing due today."); return
    rows, finished = check(todo, today, booked=load(HOME / "booked_prices.json", {}))
    with (HOME / "typed_prices.jsonl").open("a") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    if finished:
        state["last_any"] = today.isoformat()
        if len(todo) == len([b for b in pages() if date.fromisoformat(b["cancel_by"]) >= today]):
            state["last_full"] = today.isoformat()
        (HOME / "state.json").write_text(json.dumps(state))
    print(f"{len(rows)} price(s) typed in.")


def unsaved(typed, repo):
    key = lambda r: (r["option_id"], r["checked_at"])
    have = {key(r) for r in repo}
    return [r for r in typed if key(r) not in have]


def rows_in(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path.exists() else []


def save():
    repo = HERE.parents[1]
    if not (repo / ".git").exists():
        raise SystemExit("Run this from the repo folder: python3 mac/hotel_site_check.py save")
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True).stdout.strip()
    if git("branch", "--show-current") != "main":
        raise SystemExit("Switch to main first: git switch main")
    if git("diff", "--cached", "--name-only"):
        raise SystemExit("Something is already staged; commit or unstage it first.")
    git("pull", "--ff-only")
    target = repo / "data/manual_prices.jsonl"
    new = unsaved(rows_in(HOME / "typed_prices.jsonl"), rows_in(target))
    if new:
        with target.open("a") as f:
            for r in new:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        git("add", "data/manual_prices.jsonl")
        git("commit", "-m", f"Hotel site prices typed in, {date.today().isoformat()}")
    if git("log", "--oneline", "origin/main..main"):
        git("push", "origin", "main")
    print(f"{len(new)} new price(s) saved and pushed." if new else "Nothing new to save.")


def install():
    HOME.mkdir(parents=True, exist_ok=True)
    shutil.copy(HERE, HOME / HERE.name)
    shutil.copy(HERE.parents[1] / "direct_hotels.json", HOME)
    PLIST.parent.mkdir(exist_ok=True)
    PLIST.write_bytes(plistlib.dumps(plist()))
    target = f"gui/{subprocess.check_output(['id', '-u'], text=True).strip()}"
    subprocess.run(["launchctl", "bootout", f"{target}/{LABEL}"], capture_output=True)
    subprocess.run(["launchctl", "bootstrap", target, str(PLIST)], check=True)
    print("Timer on: every day at 10:00 or when the Mac next wakes. It asks once a week.")


def plist():
    return {"Label": LABEL, "ProgramArguments": [sys.executable, str(HOME / HERE.name), "timer"],
            "StartCalendarInterval": {"Hour": 10, "Minute": 0}, "ProcessType": "Interactive",
            "StandardOutPath": str(HOME / "timer.log"), "StandardErrorPath": str(HOME / "timer.log")}


def uninstall():
    uid = subprocess.check_output(["id", "-u"], text=True).strip()
    subprocess.run(["launchctl", "bootout", f"gui/{uid}/{LABEL}"], capture_output=True)
    PLIST.unlink(missing_ok=True)
    print(f"Timer off. Your typed prices are still in {HOME}")


def status():
    state, typed = load(HOME / "state.json", {}), rows_in(HOME / "typed_prices.jsonl")
    print(f"Timer: {'on' if PLIST.exists() else 'off'}. Last full check: {state.get('last_full', 'never')}. Typed in so far: {len(typed)}.")
    repo = HERE.parents[1] / "data"
    if repo.exists():
        print(f"Waiting to be saved to the repo: {len(unsaved(typed, rows_in(repo / 'manual_prices.jsonl')))}")


if __name__ == "__main__":
    commands = {"install": install, "run": lambda: run(True), "timer": lambda: run(False), "save": save, "status": status, "uninstall": uninstall}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        raise SystemExit(__doc__)
    commands[sys.argv[1]]()
