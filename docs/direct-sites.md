# Hotels' own websites: what each needs

Looked at on 22 Dec 2026 in Chrome (requests recorded, secret values never saved). 20 of the 33 options are booked direct.

| Chain | Bookings | Price reply | From a plain script | How it is checked |
|---|---|---|---|---|
| 1 Hotels | 1 | `GET 1hotels.dolli.cloud/api/hotel/room-stays` | Works, with a guest token from `POST /api/tokens` | `direct_check.py`, daily on GitHub |
| IHG | 8 | `POST apis.ihg.com/availability/v3/hotels/offers` | HTTP 403, `AkamaiGHost` | `reader/`, when Ashley clicks |
| Hyatt | 3 | `GET www.hyatt.com/en-US/shop/service/rooms/roomrates/<code>` | Kasada bot check | `reader/`, when Ashley clicks |
| Marriott | 3 | `POST www.marriott.com/mi/query/PhoenixBookDTTSearchProductsByProperty` | Akamai bot check | `reader/`, when Ashley clicks |
| Hilton | 5 | Hilton's connector for Claude (`get_pricing`) | HTTP 403 | Daily Claude cloud task, saved by `hilton_save.py` |

Also tried on 22 Dec 2026: the DirectBooker connector (a price for 1 of 8 hotels, The Osaka Station Hotel) and Gondola
(needs an account). Hilton's connector gives only the lowest rate, which was a prepaid one for every stay, not the cheapest cancellable rate.

None of the connector's tools (`get_pricing`, `search_hotels`, `get_hotel_details`, `get_hotel_room_types`, `get_offers`) returns cancellation
terms or a second rate. `get_offers` does say the Advance Purchase rate needs "Full non-refundable prepayment". `get_pricing` takes an `offerId`, so
another named rate can be asked for (Hilton Kyoto, "2X Points": 97,568 yen), but its reply has no terms either.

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

## The page reader

- It listens to the reply the page asked for itself (`tap.js`), only while a check runs, and sends the site nothing extra.
- Pages open one at a time, 5 seconds apart. A chain that gives no prices twice is skipped. It solves and hides nothing.
- Totals are for the whole stay after tax, as the site gives them. IHG and Hyatt *show* prices per night, which is why typing them in went wrong.
- Hyatt gives cancellation terms in words, which differ by hotel. New wording shows as an error rather than a guess.
- Hyatt's totals leave out Tokyo's accommodation tax where the hotel collects it itself.

## Setup (Ashley)

| What | How |
|---|---|
| Booked prices secret | `gh secret set BOOKED_PRICES < ~/Library/Application\ Support/japan-2027/booked_prices.json` |
| Page reader, once | `python3 reader/host.py install`, then load `reader/extension` in `chrome://extensions` (Developer mode, Load unpacked) |
| Check prices | Click the reader's icon in Chrome |

If a booking changes, edit `booked_prices.json` and set the secret again.
