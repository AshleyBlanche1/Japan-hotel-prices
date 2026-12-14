# Japan-hotel-prices

Daily hotel prices for the Japan 2027 trip: 21 hotel options (Tokyo, Osaka, Kyoto, 8–21 Aug 2027),
2 adults + 1 child aged 10, one room, GBP.

## The daily run

| | |
|---|---|
| Workflow | [.github/workflows/daily-prices.yml](.github/workflows/daily-prices.yml): one run, one commit |
| Start it | `./run_daily.sh` starts it now and waits (GitHub's own schedule runs hours late, so 05:30 and 17:30 UTC are only a fallback) |
| Booking.com | [booking_check.py](booking_check.py), daily, all 21 options; at most three attempts a day, including a five-minute retry after a robot check |
| Google Hotels | [serpapi_check.py](serpapi_check.py) via SerpApi, every third day (inside the free 250 searches a month) |
| Hotel list | [hotels.json](hotels.json): the one list both checks read |
| Tests | `python tests/test_booking.py && python tests/test_serpapi.py` (offline) |

## Data

| File | What |
|---|---|
| `data/booking_latest.json` | Today's Booking.com result for all 21 options, plus `attempts` and `unpriced_since` |
| `data/booking_prices.jsonl` | Every priced Booking.com row, one per line (from 13 Nov 2026) |
| `data/serpapi_latest.json`, `data/serpapi_prices.jsonl` | The same for Google Hotels |

No price is ever estimated or carried forward: an option with no readable price has null prices and a status.
Background: [docs/booking-endpoints.md](docs/booking-endpoints.md), [docs/github-actions-test.md](docs/github-actions-test.md).
