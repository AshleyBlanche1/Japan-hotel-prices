# Japan 2027 hotel prices

Tracks prices for 33 hotel options (Tokyo, Osaka, Kyoto; 2 adults, 1 child aged 10) until the trip starts on 7 Aug 2027. Results feed a claude.ai dashboard. Read this first; read code only for the part being changed.

## Files

| File | What it does |
|---|---|
| `booking_check.py` | Booking.com prices: POST to `/dml/graphql`, no cookies. Up to `MAX_ATTEMPTS` (8) a day, at least `MIN_GAP` (3 h) apart; `--force` ignores both. `--due` says whether a try is due (the watchdogs use it). `--block-report` summarises robot checks. Saves pounds, and from the same reply yen (`price_jpy`), the price before discounts, each discount and `members_price`; if Booking.com refuses those fields it falls back to the plain request |
| `booked_room_check.py`, `booked_rooms.json` | One particular room instead of the hotel's cheapest (Royal Park Iconic: Superior Twin, room only). Walks up from the cheapest rate with the website's own price filter; matches by room id, else the same terms under a new name; otherwise saves no price. Runs after `booking_check.py`, 2 or so extra requests a day |
| `dashboard_rows.py` | Writes `data/dashboard_rows.json`, today's Booking.com rows as the dashboard's price log should hold them; `--merge` puts them into the log (cloud task "Japan 2027 full price rows"). Site `Booking.com` is the booked room for options in `booked_rooms.json`, whose cheapest room goes under `Booking.com (cheapest room)` |
| `serpapi_check.py` | Google Hotels via SerpApi: routine every `CHECK_EVERY` (4) days after the last check, plus a rescue when Booking.com is blocked on every attempt. Free tier: 250 searches a month |
| `hotels.json`, `hotels.py` | The 33 options: dates, Booking.com slug, Google name. The first 21 are also on Google Hotels; the 12 added on 21 Dec 2026 have no `google_name` (Booking.com only, to stay inside SerpApi's free 250). New options go at the end. The dashboard keeps its own copy (`dashboard/hotels-dataset/`): add a hotel to both |
| `direct_check.py`, `direct_hotels.json` | Hotels' own sites: the 20 direct bookings and how each is checked. Only 1 Hotel Tokyo is asked by script (guest token, then rates; yen after tax). See `docs/direct-sites.md` |
| `booking_alert.py` | Compares saved Booking.com prices with the booked prices (secret `BOOKED_PRICES`; never print or commit them, the repo is public). One alert per drop |
| `reader/` | Chrome page reader for IHG, Hyatt and Marriott (14 bookings). Ashley clicks it; `extension/` opens each hotel's page and reads the price reply the page itself receives, `host.py` checks the rows, commits and pushes them on `main`. Only during a check she starts; never unattended |
| `hilton_save.py` | Checks and saves the prices Hilton's connector gives the cloud task "Japan 2027 Hilton prices" (5 bookings, lowest rate only). The task pushes `data/hilton_*` to `main` |
| `direct_rows.py` | Merges the three files of hotels' own prices into the dashboard's dataset `direct`; run by the cloud task "Japan 2027 direct prices sync" straight from `main` |
| `.github/workflows/daily-prices.yml` | Cron `17 * * * *` UTC: tests (last-good code if they fail) → Booking.com → booked rooms → SerpApi → commit → retry queued after a robot check (`retry-wait` environment, 3 h timer); `report` job fails the run (GitHub e-mails) on every blocked try and on any real problem. Manual inputs: force, serpapi, source |
| `.github/workflows/watchdog.yml` | Cron `47 * * * *`: keeps the daily workflow on, starts it when a try is due, tells healthchecks whether a try has happened (from 06:00 UK) and whether today is priced (from 13:00 UK) |
| `.github/workflows/direct-prices.yml`, `booking-alert.yml` | Separate from the Booking.com workflow on purpose; a failure there never touches it |
| `ops/` | The outside watchdogs: `cloudflare-watchdog.js` (Cloudflare Worker) and `apps-script-watchdog.gs` (Google Apps Script). Deployed by hand; see `docs/redundancy.md` |
| `dashboard/` | Record of dashboard changes: `CHANGES.md` plus the exact code added to the page, one folder per feature |
| `run_daily.sh` | Starts the workflow from the Mac; `--local` runs the Booking.com check from home and pushes (main only, clean tree) |
| `data/` | `booking_latest.json` (today), `booking_prices.jsonl` (history), `booking_requests.jsonl` (one line per attempt), `serpapi_*`, `booked_room_*` (one particular room), `dashboard_rows.json`, `direct_*` (hotels' own sites), `page_prices.jsonl` (page reader), `hilton_*`, `booking_alerts.json` |
| `docs/github-actions-test.md` | Journal: what was tried, what was ruled out, and why |
| `tests/` | `python3 tests/test_booking.py`, `test_booked_room.py`, `test_serpapi.py`, `test_direct.py`, `test_direct_rows.py`, `test_hilton_save.py`, `test_reader_host.py` and `node tests/test_reader.mjs`; run all eight after any change |

## Rules

- **No bot-protection workarounds**: no proxies, cookie or anti-bot token reuse, browser impersonation or rotating IPs. A robot check (HTTP 202, `x-amzn-waf-action`) is recorded as "robot check", then retried hours later.
- **Ruled out already** (see the journal): batching via GraphQL aliases (returns the first hotel's results for all) and JSON-array bodies (HTTP 400); scripts asking IHG, Hyatt, Marriott or Hilton directly (`docs/direct-sites.md`).
- Copy prices exactly, pence included. Never round or estimate.
- Commit on a branch. Ashley pushes and merges. No `Co-Authored-By` trailer.
- Every dashboard change also goes in the repo: the code sent to the page in `dashboard/<feature>/` and an entry in `dashboard/CHANGES.md`, committed on a branch.
- Never handle the GitHub dispatch tokens. Ashley creates them and pastes them into Cloudflare and Apps Script directly. The healthchecks ping URL is not an account credential (it only sends verdicts); Claude may set it as the `HC_PING_URL` secret.
- Claude cloud tasks cannot start GitHub runs: their network blocks api.github.com (16 Dec 2026: HTTP 415, then 403; the token was never used).

## Outside this repo

- Dashboard: claude.ai artifact `020b1de6-e42f-4ea1-be52-5221b12138ad` (datasets `hotels`, `prices`, `sheet`, `direct`). It reads priced rows only.
- Cloud tasks for the hotels' own prices: Hilton 08:20 (pushes `data/hilton_*` to `main`); direct prices sync 09:30, 13:30, 20:30 UK (changes only the dataset `direct`).
- Cloud tasks: hourly sync (07:52, 10:52, 14:52, 18:52, 22:52 UK) copies `booking_latest.json` into the dashboard; "Japan 2027 full price rows" (08:10, 11:10, 15:10, 19:10, 23:10) then replaces those rows with the full ones from `dashboard_rows.json`; the 07:00 task sends the morning summary and warns when today has no Booking.com prices. Outside watchdogs: Cloudflare Worker and Google Apps Script (`ops/`); alerts: healthchecks.io. See `docs/redundancy.md`.
