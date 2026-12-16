# Dashboard changes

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
