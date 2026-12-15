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

No price is ever estimated or carried forward: an option with no readable price has null prices and a status.
Background: [docs/booking-endpoints.md](docs/booking-endpoints.md), [docs/github-actions-test.md](docs/github-actions-test.md).
