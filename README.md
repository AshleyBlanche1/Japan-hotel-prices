# Japan-hotel-prices

Daily hotel prices for the Japan 2027 trip: 33 hotel options (Tokyo, Osaka, Kyoto, 8–21 Aug 2027),
2 adults + 1 child aged 10, one room, GBP.

## The daily run

| | |
|---|---|
| Workflow | [.github/workflows/daily-prices.yml](.github/workflows/daily-prices.yml): one run, one commit |
| Start it | Automatic, from several independent triggers: GitHub every hour at :17, a retry queued three hours after each robot check, the watchdog workflow (hourly at :47), and two outside watchdogs (Cloudflare, Google Apps Script). See [docs/redundancy.md](docs/redundancy.md). A run with nothing due finishes in seconds. `./run_daily.sh` starts one by hand |
| Booking.com | [booking_check.py](booking_check.py), daily, all 33 options; at most eight attempts a day, at least three hours apart (robot checks come in spells), requests 10-20 s apart. `./run_daily.sh --local` runs it from your home connection if GitHub stays blocked |
| Google Hotels | [serpapi_check.py](serpapi_check.py) via SerpApi, four days after the last check, plus a rescue on any day Booking.com was blocked on every attempt (inside the free 250 searches a month) |
| Hotel list | [hotels.json](hotels.json): the one list both checks read |
| Tests | `python tests/test_booking.py && python tests/test_serpapi.py && python tests/test_direct.py && python tests/test_reader_host.py && python tests/test_hilton_save.py && python tests/test_direct_rows.py && node tests/test_reader.mjs` (offline) |

## Data

| File | What |
|---|---|
| `data/booking_latest.json` | Today's Booking.com result for all 33 options, plus `attempts` and `unpriced_since` |
| `data/booking_prices.jsonl` | Every priced Booking.com row, one per line (from 13 Nov 2026) |
| `data/booking_requests.jsonl` | One line per Booking.com attempt: outcome and where any robot check came from. `python booking_check.py --block-report` summarises it by hour and location |
| `data/serpapi_latest.json`, `data/serpapi_prices.jsonl` | The same for Google Hotels; `reason` says why it ran (routine, rescue or forced) |

## Redundancy and alerts

Every layer, what it covers and how to set it up: [docs/redundancy.md](docs/redundancy.md).

Each run's name in the Actions list says who started it: `schedule`, `retry`, `watchdog`,
`cloudflare`, `apps-script`, `mac` (`run_daily.sh`) or `manual`, plus `force` or `serpapi` if ticked.
A run with any other label was started with one of your tokens or your login by something else:
regenerate that token.

## Credentials

Names and facts only, never values: those stay where the table says.

| Name | Kept in | Scope | Expires | Rotate |
|---|---|---|---|---|
| `SERPAPI_KEY` | GitHub → repo Settings → Secrets → Actions | SerpApi searches (free 250 a month) | Never | serpapi.com dashboard → new key → update the secret |
| `GITHUB_TOKEN` | Made by GitHub for each run | Read the repo; only the `check` job may push | End of the run | Automatic |
| `gh` login | Your Mac's keychain (`gh auth login`) | Your GitHub account | Until you log out | `gh auth refresh` |
| `jhp-dispatch-cloud-0625` | Cloudflare Worker `jhp-watchdog` → Variables and secrets → `GITHUB_TOKEN` | This repo, Actions read and write | 15 Sep 2027 | Only if it might have leaked: GitHub token page → Regenerate → paste into the Worker |
| `jhp-dispatch-apps-script` | Google Apps Script `jhp-watchdog` → Project Settings → Script properties → `GITHUB_TOKEN` | This repo, Actions read and write | 15 Sep 2027 | As above, pasted into the script property |
| `HC_PING_URL` | GitHub repo secret, the Worker and the script property | Sends the daily verdict to healthchecks.io | Never | healthchecks.io → the check → Regenerate ping URL → paste into all three |

Secret scanning and push protection are on for this repo.

No price is ever estimated or carried forward: an option with no readable price has null prices and a status.
Background: [docs/booking-endpoints.md](docs/booking-endpoints.md), [docs/github-actions-test.md](docs/github-actions-test.md).
