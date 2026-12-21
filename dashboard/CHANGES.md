# Dashboard changes

## 21 Dec 2026: 12 hotels tracked instead of "Not tracked" (dataset `hotels`, version 4)

The table had started listing every hotel in the Japan 2027 spreadsheet, and 12 that the daily check did not ask about showed "Not tracked". They are now in the daily Booking.com check (see `hotels.json` at the top of the repo), and the dashboard's own hotel list has the same 12 rows, so their prices show once the check has run. Until then they show "No price".

- Tokyo 8–12 Aug: Gajoen Tokyo, Grand Prince Hotel Takanawa, InterContinental Tokyo Bay, Grand Hyatt Tokyo, InterContinental Tokyo Shinagawa, Hilton Tokyo Odaiba
- Osaka 12–17 Aug: InterContinental Osaka
- Tokyo 19–21 Aug: Hotel Toranomon Hills, ANA InterContinental Tokyo, The Prince Park Tower Tokyo, InterContinental Tokyo Shinagawa, Hilton Tokyo Odaiba

| File | Where it went |
|---|---|
| `hotels-dataset/hotels.json` | Uploaded as the dataset `hotels`' file (asset `a25e186bb75a58a78e7c6dedd35d3c4c`, sha256 `b87f7121…`); the first 21 rows are byte for byte the old file (asset `35236ff6cb135cc954c65b4505e39fb1`, still attached) |

The new rows take where booked, cancel-by date (2027) and 5-star from the spreadsheet on 21 Dec. The Prince Park Tower Tokyo 19–21 Aug copies the Genius 15% of the same hotel's 8–12 Aug row. No Google Hotels prices for the 12.

Not recorded here: the page changes made between dashboard versions 49 and 139 (spreadsheet column, ♥ ★ ◆ trips, `hotels_all`) were made outside this repo.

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
