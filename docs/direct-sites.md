# Hotels' own websites: what each needs

Looked at on 22 Dec 2026 in Chrome (requests recorded, secret values never saved). 20 of the 33 options are booked direct.

| Chain | Bookings | Price call | What it needs | Result | How it is checked |
|---|---|---|---|---|---|
| 1 Hotels | 1 | `GET 1hotels.dolli.cloud/api/hotel/room-stays` | Guest token from `POST /api/tokens`, given to any visitor | A plain script from the Mac works | `direct_check.py`, daily on GitHub |
| IHG | 8 | `POST apis.ihg.com/availability/v3/hotels/offers` | `x-ihg-api-key` from the site's public code | One test from plain Python: HTTP 403, `AkamaiGHost` | Booking.com price and alert only |
| Hyatt | 3 | `GET www.hyatt.com/en-US/shop/service/rooms/roomrates/<code>` | Kasada bot check (HTTP 429, then a challenge) | Browser only | `mac/hotel_site_check.py` |
| Marriott | 3 | `POST www.marriott.com/mi/query/PhoenixBookDTTSearchProductsByProperty` (GraphQL) | Akamai cookies and an operation signature | Browser only | `mac/hotel_site_check.py` |
| Hilton | 5 | Not seen | Akamai refused the page: HTTP 403 | Nothing | Booking.com price and alert only |

The rule in `CLAUDE.md` applies: a refusal is the answer. Do not add cookies, copy tokens or imitate a browser to get past it.
A container or cloud server does not help: the site still sees an automated browser.

## 1 Hotels fields

- Amounts are whole numbers with `decimals`: 48238194 with 2 is 482,381.94 yen.
- Room name: `roomTypes[].roomDescription.name`, by `roomTypeCode`. Rate name: `ratePlans[].ratePlanName`, by `ratePlanCode`.
- Free cancellation: a rate with a `deadline.absoluteDeadline` still to come. The prepaid rate has none.
- Rooms with `maxOccupancy` under 3 are skipped. The site asks for the number of children, not their ages.

## The price alert

`booking_alert.py` runs three times a day on prices already saved, for all 20. Booking.com's cheapest free-cancellation room may
not be the room booked, and some of its prices leave out some taxes (the alert says so). It fails the run so GitHub e-mails.

## Setup (Ashley)

| What | Command, from the repo folder on `main` |
|---|---|
| Booked prices secret | `gh secret set BOOKED_PRICES < ~/Library/Application\ Support/japan-2027/booked_prices.json` |
| Try the Mac check | `python3 mac/hotel_site_check.py run` |
| Turn its timer on | `python3 mac/hotel_site_check.py install` |
| Save typed prices to the repo | `python3 mac/hotel_site_check.py save` |

If a booking changes, edit `booked_prices.json` and set the secret again. If `direct_hotels.json` changes, run `install` again.
