dash.calc('matrix', {
  title: 'Every hotel, every number, every source',
  description: 'One row per hotel option. Booked is what you have the hotel booked for in your Japan 2027 spreadsheet (21 Dec) and where; a tracked hotel not in it keeps its chain website price from your 25 Oct spreadsheet. Booking.com price is its latest free-cancellation whole-stay price; last check move is the size of the change against the previous saved price (direction: fell -1, rose 1); vs booked is Booking.com less booked; lowest is its lowest Booking.com price so far; Genius is the Booking.com price less the hotel’s level 2 Genius discount; Google Hotels and TripAdvisor are each hotel’s latest price from those sources within 5 days of their latest check; cheapest today is the lowest of all of these and the booked price, and where it is; night is cheapest today divided by the nights.',
  inputs: ['hotels_all', 'prices', 'hotel_latest', 'sheet'],
  fn: (hotels, prices, hotel_latest, sheet) => {
    const priced = prices.filter((p) => p.price_gbp != null && p.price_gbp !== '').slice().sort((a, b) => (a.date + (a.checked_at || '')).localeCompare(b.date + (b.checked_at || '')));
    const lastDay = {}; priced.forEach((p) => { const d = String(p.date).slice(0, 10); if (!lastDay[p.site] || d > lastDay[p.site]) lastDay[p.site] = d; });
    const perDay = (id, site) => { const m = new Map(); priced.filter((p) => p.option_id === id && p.site === site).forEach((p) => m.set(String(p.date).slice(0, 10), Number(p.price_gbp))); return m; };
    const recent = (id, site) => { const m = perDay(id, site), d = [...m.keys()].sort().pop(); return d && lastDay[site] && (Date.parse(lastDay[site]) - Date.parse(d)) / 86400000 <= 5 ? m.get(d) : null; };
    const known = ['Booking.com', 'Booking.com via Google Hotels', 'Booking.com via TripAdvisor', 'Public tracker (May 2027 stay)'];
    return hotels.slice().sort((a, b) => a.stay_order - b.stay_order).map((h) => {
      const live = [...perDay(h.option_id, 'Booking.com').values()];
      const g = recent(h.option_id, 'Booking.com via Google Hotels'), t = recent(h.option_id, 'Booking.com via TripAdvisor');
      const sh = h.sheet_id ? sheet.find((s) => s.id === h.sheet_id) : null;
      const old = sh ? null : priced.filter((p) => p.option_id === h.option_id && !known.includes(p.site)).pop();
      const booked = sh ? Math.round(Number(sh.price_gbp)) : old ? Math.round(Number(old.price_gbp)) : null;
      const via = sh ? sh.booked_via : old ? old.site + ' (25 Oct)' : null;
      const hl = hotel_latest.find((r) => r.option_id === h.option_id);
      const now = live.length ? live[live.length - 1] : null, prev = live.length > 1 ? live[live.length - 2] : null;
      const pct = Number(h.genius_pct) || null, stale = hl ? hl.stale : true;
      const nowR = now == null || stale ? null : Math.round(now), genius = pct && nowR != null ? Math.round(now * (1 - pct / 100)) : null;
      const offers = [[booked, 'Your booking' + (via ? ' · ' + via : '')], [genius, 'Booking.com Genius'], [nowR, 'Booking.com'], [g == null ? null : Math.round(g), 'Google Hotels'], [t == null ? null : Math.round(t), 'TripAdvisor, 3 guests']].filter((o) => o[0] != null);
      const best = offers.reduce((a, o) => (!a || o[0] < a[0] ? o : a), null);
      return { option_id: h.option_id, stay_id: h.stay_id, hotel: h.hotel, nights: Number(h.nights), stale, cheapest: hl ? hl.is_cheapest : false, from_sheet: !!h.from_sheet,
        booked_gbp: booked, booked_jpy: sh && sh.price_jpy != null ? Number(sh.price_jpy) : null, booked_via: via,
        booking_gbp: now == null ? null : Math.round(now), booking_date: hl ? hl.date : null, night_gbp: best ? Math.round(best[0] / Number(h.nights)) : null,
        last_move_gbp: now == null || prev == null ? null : Math.round(Math.abs(now - prev)), last_dir: now == null || prev == null ? 0 : Math.sign(Math.round(now - prev)),
        vs_booked_gbp: nowR == null || booked == null ? null : Math.abs(nowR - booked), vs_booked_dir: nowR == null || booked == null ? 0 : Math.sign(nowR - booked),
        low_gbp: live.length ? Math.round(Math.min(...live)) : null, at_low: live.length ? now === Math.min(...live) : false, vs_low_gbp: live.length && now != null ? Math.round(now) - Math.round(Math.min(...live)) : null,
        genius_pct: pct, genius_gbp: genius, google_gbp: g == null ? null : Math.round(g), tripadvisor_gbp: t == null ? null : Math.round(t),
        best_gbp: best ? best[0] : null, best_where: best ? best[1] : null, cancel_by: h.cancel_by };
    });
  },
});
