# Japan-hotel-prices

Daily hotel prices for the Japan 2027 trip: 21 hotel options (Tokyo, Osaka, Kyoto, 8–21 Aug 2027),
2 adults + 1 child aged 10, one room, GBP.

## The daily run

| | |
|---|---|
| Workflow | [.github/workflows/daily-prices.yml](.github/workflows/daily-prices.yml): one run, one commit |
| Start it | `./run_daily.sh` starts it now and waits. GitHub's own schedule (05:30, 09:30, 13:30, 17:30, 21:30 UTC) runs hours late, so it is the safety net and the retry slots; a run with nothing to do finishes in seconds |
| Booking.com | [booking_check.py](booking_check.py), daily, all 21 options; at most five attempts a day, at least three hours apart (robot checks come in spells), requests 10-20 s apart. `./run_daily.sh --local` runs it from your home connection if GitHub stays blocked |
| Google Hotels | [serpapi_check.py](serpapi_check.py) via SerpApi, four days after the last check, plus a rescue on any day Booking.com was blocked on every attempt (inside the free 250 searches a month) |
| Hotel list | [hotels.json](hotels.json): the one list both checks read |
| Tests | `python tests/test_booking.py && python tests/test_serpapi.py` (offline) |

## Data

| File | What |
|---|---|
| `data/booking_latest.json` | Today's Booking.com result for all 21 options, plus `attempts` and `unpriced_since` |
| `data/booking_prices.jsonl` | Every priced Booking.com row, one per line (from 13 Nov 2026) |
| `data/booking_requests.jsonl` | One line per Booking.com attempt: outcome and where any robot check came from. `python booking_check.py --block-report` summarises it by hour and location |
| `data/serpapi_latest.json`, `data/serpapi_prices.jsonl` | The same for Google Hotels; `reason` says why it ran (routine, rescue or forced) |

## Start on time from a Claude cloud task

GitHub starts scheduled runs hours late, and can skip them. A Claude cloud scheduled task at
06:25 UK starts the run instead, so the 07:00 read gets today's prices. It needs a GitHub token,
which only you create and paste, so it never passes through a chat:

1. GitHub → Settings → Developer settings → Fine-grained tokens → Generate new token.
   Name `jhp-dispatch-cloud-0625`; Expiration: Custom, **15 Sep 2027** (nine months, past the last
   check on 7 Aug and the end of the trip, so it never needs replacing); Only select repositories:
   `Japan-hotel-prices`; Repository permissions: **Actions: Read and write** (Metadata: Read is
   added for you). Nothing else.
2. claude.ai → Scheduled tasks → New: daily at 06:25 UK time, notifications off, with the
   instructions below, putting the token where it says `<TOKEN>`. Keep it in this task only, and
   don't share the task.
3. Nothing to rotate: the token expires by itself after the project ends. Regenerate it only if
   it might have leaked (see the run labels below).

```
Start today's Japan hotel price run on GitHub. Run exactly this one command with Bash, and nothing else:
curl -sS -o /dev/null -w "%{http_code}" -X POST -H "Authorization: Bearer <TOKEN>" -H "Accept: application/vnd.github+json" https://api.github.com/repos/AshleyBlanche1/Japan-hotel-prices/actions/workflows/daily-prices.yml/dispatches -d '{"ref":"main","inputs":{"source":"cloud-0625"}}'
Reply with only the HTTP status it printed (204 means started). Never print, repeat, summarise or save the token anywhere, never add -v or any other option that shows headers, and send no notification.
```

Each run's name in the Actions list says who started it: `cloud-0625` (this task), `mac`
(`run_daily.sh`), `schedule`, or `manual`, plus `force` or `serpapi` if ticked. A run with any other
label was started with your token or login by something else: regenerate the token.

## Credentials

Names and facts only, never values: those stay where the table says.

| Name | Kept in | Scope | Expires | Rotate |
|---|---|---|---|---|
| `SERPAPI_KEY` | GitHub → repo Settings → Secrets → Actions | SerpApi searches (free 250 a month) | Never | serpapi.com dashboard → new key → update the secret |
| `GITHUB_TOKEN` | Made by GitHub for each run | Read the repo; only the `check` job may push | End of the run | Automatic |
| `gh` login | Your Mac's keychain (`gh auth login`) | Your GitHub account | Until you log out | `gh auth refresh` |
| `jhp-dispatch-cloud-0625` | The 06:25 Claude cloud task only | This repo, Actions read and write | 15 Sep 2027 | Only if it might have leaked: GitHub token page → Regenerate → paste into the task |

Secret scanning and push protection are on for this repo.

No price is ever estimated or carried forward: an option with no readable price has null prices and a status.
Background: [docs/booking-endpoints.md](docs/booking-endpoints.md), [docs/github-actions-test.md](docs/github-actions-test.md).
