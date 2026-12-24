# Dashboard changes


## 24 Dec 2026: moving photographs behind the page (dashboard version 195)

The drawn neon skyline and rain are replaced by 21 real photographs of Japan that move. Nothing in the figures, tables, charts or slicers changed. In `moving-background/`: `background.js` and `background.css` are the code, `page.diff` the exact change to `files/index.html`, and `photos.json` the photographs, when each shows, who took it and where it is stored.

- **Three photographs a day**, by UK time: morning from 05:00, afternoon from 12:00, evening from 17:00 (until 04:59). The page changes them by itself.
- **What moves**: water, mist, clouds, lights and trees, inside outlines drawn for each photograph. Bamboo leans from the foot as one stem; other trees lean and spring back in place.
- **Behind the whole page.** The photograph stays put while the page scrolls. It is `position: sticky`, not `fixed`: in version 193 it was `fixed` and scrolled away inside the dashboard's own frame. Version 194 fixed that; 195 closed a plain strip under the last card.
- **Cards** are tinted glass, and the page's colours follow the photograph.
- **When it can't move**: a still with Reduce Motion on, a plain photograph without WebGL. A failed download is tried again.

Photographs are from Unsplash (free licence, credit not required).

Tested on a copy: 1,620 drawings across 30 slicer settings against version 192, none different; four kinds of frame at two widths, with the photograph covering the window throughout. Checked on the live page from top to bottom at desktop width. Not checked on a real phone.

## 24 Dec 2026: the booked room in the other charts (dashboard version 192)

Version 191 gave the booked room its own history in the table, card and price trend, but the other charts still mixed in the earlier room. `booked-room-charts/page.diff` is the exact change to `files/index.html`.

- **Fare calendar**: best and dearest day count the booked room only. "The hotel I picked" shows the earlier room's days in grey as "different room"; "Cheapest in this stay" uses the cheapest hotel whose price counts.
- **Price orbit**: the earlier room's days are dashed outlines, with the price and "not the one you booked" on hover.
- **Matrix view**: the earlier room's prices are grey and never the day's lowest; the hover compares a price only with the same room.
- **All stays chart**: the hover says "(other room)".

Whole-trip totals for past days still include the earlier room; "Cheapest trip so far" says so.

Tested on a copy: today's data, the booked room's first and third day, and a day it isn't found.

## 24 Dec 2026: one exchange rate, and the booked room's own history (dashboard version 191)

`live-rate/page.diff` is the exact change to `files/index.html`.

- **One exchange rate.** Pounds are compared at Booking.com's own rate, taken from the latest day it gave both yen and pounds (used for up to 7 days). The booking and the hotels' own websites are converted from yen at it in CHEAPEST TODAY, LOWEST, VS LOWEST and the trip picks, so the exchange rate never looks like a price change. YOUR SHEET stays as recorded; hover for its value at the latest rate. Until a yen price is saved, everything is worked out as before.
- **The booked room has its own history.** Once a hotel has a booked-room price, lows, highs and "since" count that room only. Earlier prices, for another room, show as grey dashes in the price trend.
- **No stand-in room.** From that day on, a Booking.com row that is not for the booked room is ignored, so on a day the booked room isn't found the hotel shows "No price". The older sync would otherwise add its cheapest room.
- **"Cheapest trip so far"** says so when it was worked out with a different room from the booked one.
- **Hotel card**: one fact per line. The footnote and the price log's description now say up to eight tries a day.

Tested on a copy with four kinds of day: today's data, all the new details, booked room missing, and no yen.

## 24 Dec 2026: what a Booking.com price includes (dashboard version 190)

A check of all 33 options against the website found the saved prices right, but the page reading them wrongly in places. `price-details/page.diff` is the exact change to `files/index.html`.

- **Genius estimate removed.** It took the hotel's Genius % off a price that already had a Genius discount in it. "G 15%" stays beside the hotel, as information.
- **VS BOOKED** says "different room" when the price is not for the booked room, and compares in yen once Booking.com's yen price is saved (in pounds until then), so the exchange rate no longer looks like a price change. LAST CHECK is blank on the day a hotel switches to its booked room.
- **BOOKING.COM** has the yen price under the pounds, "members" when the price needs a sign-in, and "+ charges" when extra charges may apply. The hotel card spells these out, with the room and the price before discounts.
- **CANCEL BY** keeps the booking's date and adds the Booking.com price's own date. The card and the "First free-cancel deadline" tile use the price's own date.
- **Google Hotels and TripAdvisor** prices say "any room".
- `daily` now carries the details saved with each price; `matrix` also takes `daily`. Site `Booking.com (cheapest room)` is known to `matrix` and shown only on the card and in the price's hover.

Not changed: earlier Royal Park prices are for its cheapest room, so its chart steps up on the day the booked room starts. That is the room, not the price.

## 22 Dec 2026: the hotels' own website prices (page version 156, new dataset `direct`)

For the 20 hotels booked direct with a chain, the dashboard now shows two prices from the chain's own website, in yen for the whole stay after tax:

- **Hotel's site**: the cheapest rate that can be cancelled free of charge, against what was booked in yen (green when it is lower).
- **Lowest on site**: the cheapest rate of any kind, for information only, always labelled with what is known about cancelling it.

They appear in the "Every hotel" table (two new columns), on the hotel card and in the ranked list. They are in yen because the sites and the bookings are; nothing is converted, and neither price counts in CHEAPEST TODAY or any trip total.

Hilton's connector gives only its lowest rate and no cancellation terms (checked in all its tools on 22 Dec). Its offers list says that rate, "Honors Discount Advance Purchase", needs full non-refundable prepayment, so it is labelled non-refundable; any other Hilton rate would be labelled "terms not given".

Data: `direct_rows.py` merges `data/direct_prices.jsonl`, `hilton_prices.jsonl` and `page_prices.jsonl` into one list. The cloud task "Japan 2027 direct prices sync" (09:30, 13:30, 20:30 UK) runs it and replaces the dataset's file when something is new. It is separate from the Booking.com sync and touches only `direct`.

| File in `hotel-sites/` | Where it is in `files/index.html` |
|---|---|
| `direct-latest-calc.js` | Before `dash.calc('fav_trips', ...)` |
| `helpers.js` | Inside `window.jp`, before `const fail`; its `return` also gives `yen, own, ownFig, ownVs, ownLine` |
| `focus-card.js` | `dash.draw('focus', ...)`, after `wrap.append(a, b);` |
| `table-cells.js` | `dash.draw('matrix', ...)`, before `tr.append(name, booked, price, ...)`, which now has `site, siteLow` after `price` |
| `styles.css` | After the `.jp td.two small` rule |

One-line changes: the ranked list adds `J.ownLine(o)` under each bar; the table has two more `<th>` after BOOKING.COM, `colspan` 13 instead of 11, a minimum width of 1330px instead of 1080px, and three more sentences in the note above it.

## 22 Dec 2026: 11 cancel-by dates corrected (dataset `hotels`, version 5; page version 155)

Eleven of the first 21 options still had the cancel-by date from the 25 Oct spreadsheet, each later than the date in the 21 Dec spreadsheet. All 33 now match the 21 Dec spreadsheet.

| Option | Was | Now |
|---|---|---|
| JW Marriott Hotel Tokyo, 8–12 Aug | 4 Aug | 22 Jul |
| The Prince Park Tower Tokyo, 8–12 Aug | 5 Aug | 3 Aug |
| Grand Prince Hotel Shin Takanawa, 8–12 Aug | 5 Aug | 3 Aug |
| The Gate Hotel Osaka by Hulic | 9 Aug | 7 Aug |
| RIHGA Royal Hotel Osaka | 9 Aug | 11 Jul |
| The Royal Park Hotel Iconic Osaka Midosuji | 8 Aug | 5 Aug |
| Dusit Thani Kyoto | 12 Aug | 11 Aug |
| The Thousand Kyoto | 25 Jul | 14 Jul |
| JW Marriott Hotel Tokyo, 19–21 Aug | 15 Aug | 2 Aug |
| Grand Prince Hotel Takanawa, 19–21 Aug | 16 Aug | 16 Jul |
| Grand Prince Hotel Shin Takanawa, 19–21 Aug | 16 Aug | 14 Aug |

The note above the "Every hotel" table said spreadsheet-only hotels "are not in the daily price checks yet". All 33 are now checked, so it says: A hotel marked “Not tracked” is only in your spreadsheet, with no daily price check.

| File | Where it went |
|---|---|
| `hotels-dataset/hotels.json` | Uploaded as the dataset `hotels`' file (asset `52105a5e9b2b7646312f07c5840647bb`, sha256 `2549440f…`); the old file (asset `a25e186bb75a58a78e7c6dedd35d3c4c`) is still attached. The dataset's description now says the dates come from the 21 Dec spreadsheet |
| `spreadsheet-column/table.html` | One sentence replaced in `<section class="card board" id="drill-down">` |

Not changed: page versions 141–154 were made outside this repo and are not recorded here.

## 21 Dec 2026: record of page changes made outside this repo (dashboard versions 50–140)

These page changes were made on the dashboard directly, not through this repo. The code below is copied from `files/index.html` at version 140 (17:33 UTC, 21 Dec), so it is what the page runs now. It was copied by hand and syntax-checked, not compared byte for byte.

**Spreadsheet column and pairing** (`spreadsheet-column/`)

- New dataset `sheet` (store `data/sheet/prices`): each hotel's price from the Japan 2027 spreadsheet on 21 Dec, in £ and ¥, where it is booked and its cancel-by date. Its rows are in the dashboard's store, not in this repo.
- New calc `hotels_all`: the tracked hotels, each paired one to one with its spreadsheet row in the same stay by the distinctive words of the name ("The Strings" counts as InterContinental Tokyo Shinagawa). Each spreadsheet hotel with no tracked match is added as `sheet-<id>` with `from_sheet: true`, so it appears as "Not tracked". Since the 12 hotels were added on 21 Dec (entry below), they pair with their spreadsheet rows and show "No price" instead (seen on the page that evening).
- Every calc and drawing that read `hotels` now reads `hotels_all`: the `daily`, `feed_daily`, `hotel_latest`, `stays`, `kpis` and `matrix` calcs, `model()`, and the `data-source` attributes. `prices-by-day/card.html` is updated to match.
- The "Every hotel" table gained YOUR SHEET (what you booked; green when it is cheaper than Booking.com) and VS BOOKED (Booking.com today against your booking). CHEAPEST TODAY now includes your booking. Spreadsheet-only hotels show "Not tracked".
- Version 140: each stay in the table is sorted by CHEAPEST TODAY, lowest first; hotels with no price go last.

| File | Where it is in `files/index.html` |
|---|---|
| `spreadsheet-column/hotels_all.js` | Top of the first `<script>`, before `dash.calc('daily', ...)` |
| `spreadsheet-column/matrix-calc.js` | `dash.calc('matrix', ...)`, replacing the earlier version |
| `spreadsheet-column/table.html` | `<section class="card board" id="drill-down">`, replacing the earlier version |
| `spreadsheet-column/matrix-draw.js` | `dash.draw('matrix', ...)`, replacing the earlier version |

**♥ ★ ◆ trips** (`trip-picks/`)

- Each reader can mark one hotel per stay with ♥, ★ or ◆, from the table or the hotel card. A card "Your trip with the hotels you picked" totals each trip at each hotel's cheapest price today, or the booked price if cheaper.
- Picks are saved per reader in dataset `favs` (store `data/users/<id>/favs`). If a save fails, the pick is undone and "That pick wasn't saved" shows.

| File | Where it is in `files/index.html` |
|---|---|
| `trip-picks/picks.css` | After the `td.pr.win` rule in the `/* matrix */` styles |
| `trip-picks/picks-card.html` | `<article class="card picks" id="picks">` in the stay section's left column |
| `trip-picks/favs.js` | Inside `window.jp`, after `rows` |
| `trip-picks/fav_trips.js` | Last calc in the first `<script>` |
| `trip-picks/fav-draws.js` | After `dash.draw('rank', ...)` |

One-line changes elsewhere:

- `window.jp` also returns `FAV, favs, isFav, favButtons`.
- `NAMES` (the drawings `redraw()` repeats) also lists `'fav-total', 'fav-hotels', 'fav-note'`.
- The `rank` list shows a hotel's ♥ ★ ◆ after its name (`fvb` span).
- The hotel card (`focus`) has a row of ♥ ★ ◆ buttons labelled "Add to a trip" (`fvrow`).

## 21 Dec 2026: 12 hotels tracked instead of "Not tracked" (dataset `hotels`, version 4)

The table had started listing every hotel in the Japan 2027 spreadsheet, and 12 that the daily check did not ask about showed "Not tracked". They are now in the daily Booking.com check (see `hotels.json` at the top of the repo), and the dashboard's own hotel list has the same 12 rows, so their prices show once the check has run. Until then they show "No price".

- Tokyo 8–12 Aug: Gajoen Tokyo, Grand Prince Hotel Takanawa, InterContinental Tokyo Bay, Grand Hyatt Tokyo, InterContinental Tokyo Shinagawa, Hilton Tokyo Odaiba
- Osaka 12–17 Aug: InterContinental Osaka
- Tokyo 19–21 Aug: Hotel Toranomon Hills, ANA InterContinental Tokyo, The Prince Park Tower Tokyo, InterContinental Tokyo Shinagawa, Hilton Tokyo Odaiba

| File | Where it went |
|---|---|
| `hotels-dataset/hotels.json` | Uploaded as the dataset `hotels`' file (asset `a25e186bb75a58a78e7c6dedd35d3c4c`, sha256 `b87f7121…`); the first 21 rows are byte for byte the old file (asset `35236ff6cb135cc954c65b4505e39fb1`, still attached) |

The new rows take where booked, cancel-by date (2027) and 5-star from the spreadsheet on 21 Dec. The Prince Park Tower Tokyo 19–21 Aug copies the Genius 15% of the same hotel's 8–12 Aug row. No Google Hotels prices for the 12.

The page changes made between dashboard versions 49 and 140 (spreadsheet column, ♥ ★ ◆ trips, `hotels_all`) are recorded in the entry above.

## 16 Dec 2026: "Prices by day" replaces "Price over time" (dashboard versions 42–49)

The "Price over time" chart in the stay section (one shared scale, every hotel's line on top of each other) is replaced by a "Prices by day" card with a Graph | Matrix slicer.

- **Graph** (default): one row per hotel in the chosen stay, cheapest today first. Each row has its own small line chart on its own scale, today's exact price, and the change since the first check. A green dot marks each hotel's lowest price so far. Dragging across the charts moves one guide down every row and shows that day's prices. Tapping a row picks that hotel, as the list beside it does.
- **Matrix**: one row per hotel and one column per day, shaded from cheaper to dearer within the stay; the cheapest hotel each day is underlined in green. Hovering over a cell shows the change since the previous check and that day's rank.
- Both follow the existing City, Price source and Whole stay / A night controls. Days with no saved price show as a dotted line (Graph) or hatched column (Matrix). Prices show to the penny.

Code, exactly as sent to the dashboard:

| File | Where it went in `files/index.html` |
|---|---|
| `prices-by-day/card.css` | Inserted before the `/* matrix */` styles |
| `prices-by-day/card.html` | Replaced the `<article class="card chartcard">` holding "Price over time" |
| `prices-by-day/trend.js` | Replaced the old `dash.draw('trend', ...)` drawing |

Three one-line changes to the page's shared script:

- `state` gained `pview: 'graph'` (which view the card shows).
- `redraw()` now shows the legend line for the open view: `document.querySelectorAll('.jp [data-pv]').forEach((n) => { n.hidden = n.dataset.pv !== state.pview; });`
- The slicer listener no longer resets the fare calendar's week when the view changes: `b.dataset.set === 'cal' || b.dataset.set === 'pview' ? {} : { calOff: 0 }`.

Mock-up it was built from: claude.ai artifact `18ad0754-22f8-421d-b63f-d77df7e3a883`.
