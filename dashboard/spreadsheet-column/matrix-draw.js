  dash.draw('matrix', (box) => {
    if (J.failed('matrix', 'daily')) { const tr = el('tr'), td = el('td', null, 'Failed to load'); td.colSpan = 11; tr.append(td); box.replaceChildren(tr); return; }
    if (!J.ok('matrix', 'daily', 'hotels_all')) { box.replaceChildren(); return; }
    const m = J.model(), daily = J.rows('daily'), stay = box.dataset.stay, selId = (m.pick(stay) || {}).option_id;
    // Each stay's hotels from lowest to highest price: the cheapest price available today (Cheapest today), hotels with no price last.
    const key = (r) => (r.best_gbp == null ? Infinity : r.best_gbp);
    const rowsM = J.rows('matrix').filter((r) => r.stay_id === stay).sort((a, b) => key(a) - key(b) || String(a.hotel).localeCompare(String(b.hotel)));
    const move = (v, dir, base) => {
      const td = el('td', 'mv'), sp = el('span', null, v == null ? '–' : dir === 0 ? 'same' : (dir < 0 ? '▼ ' : '▲ ') + gbp(v));
      if (v != null && dir !== 0) { const a = Math.min(.42, .1 + v / (base || 1) * 1.6).toFixed(2); sp.style.background = dir < 0 ? `rgba(91,228,155,${a})` : `rgba(255,92,157,${a})`; sp.style.color = dir < 0 ? '#B9F5D3' : '#FFD1E3'; } else sp.style.color = 'var(--mute)';
      td.append(sp); return td;
    };
    J.mark(box, J.anim('matrix-' + stay) );
    box.replaceChildren(...rowsM.map((r, ri) => {
      const tr = el('tr', (r.cheapest ? 'cheap ' : '') + (r.stale ? 'stale ' : '') + (stay === state.stay && r.option_id === selId ? 'on' : '')); tr.dataset.key = r.option_id; tr.tabIndex = 0; tr.style.setProperty('--i', ri);
      const name = el('td'); const dot = el('span', 'cd'); dot.setAttribute('aria-hidden', 'true'); name.append(J.favButtons(stay, r.option_id, r.hotel), dot, document.createTextNode(r.hotel)); if (r.genius_pct) name.append(el('span', 'gz', 'G ' + r.genius_pct + '%'));
      const live = r.stale || r.booking_gbp == null ? null : r.booking_gbp, both = live != null && r.booked_gbp != null;
      const booked = el('td', 'pr' + (both && r.booked_gbp <= live ? ' win' : ''), r.booked_gbp == null ? '–' : gbp(r.booked_gbp)); if (r.booked_gbp == null) booked.classList.add('dim');
      const price = el('td', 'pr' + (r.stale ? ' badc' : '') + (both && live <= r.booked_gbp ? ' win' : ''), r.from_sheet ? 'Not tracked' : r.stale ? 'No price' : gbp(r.booking_gbp)); if (r.stale) price.style.font = '700 13px var(--disp)';
      const pts = daily.filter((d) => d.option_id === r.option_id).sort((a, b) => a.date.localeCompare(b.date)).map((d) => ({ date: d.date, v: d.price_gbp }));
      const trend = el('td'); trend.style.textAlign = 'center'; trend.append(J.spark(pts, 78, 24, r.stale ? '#8F8DB8' : pts.length && pts[pts.length - 1].v <= pts[0].v ? '#5BE49B' : '#FF8CBC'));
      const low = el('td', r.at_low && !r.stale ? 'good' : 'dim', gbp(r.low_gbp));
      const vsLow = r.stale || r.vs_low_gbp == null ? el('td', 'dim', '–') : r.vs_low_gbp <= 0 ? el('td', 'good', 'At lowest') : el('td', 'warnc', '+' + gbp(r.vs_low_gbp));
      const vsBooked = r.vs_booked_gbp == null ? el('td', 'dim', '–') : move(r.vs_booked_gbp, r.vs_booked_dir, r.booked_gbp);
      const best = el('td', 'two', r.best_gbp == null ? '–' : gbp(r.best_gbp)); if (r.best_where) { best.append(el('small', null, r.best_where)); if (/^Your booking/.test(r.best_where)) best.style.color = 'var(--good)'; }
      tr.append(name, booked, price, el('td', 'dim', r.night_gbp == null ? '–' : gbp(r.night_gbp)), r.stale ? el('td', 'dim', '–') : move(r.last_move_gbp, r.last_dir, r.booking_gbp), vsBooked, low, vsLow, trend, best, el('td', null, r.cancel_by ? day(r.cancel_by) : '–'));
      const open = () => { J.set({ stay, picks: Object.assign({}, state.picks, { [stay]: r.option_id }) }); const t = document.getElementById('stay'); if (t) t.scrollIntoView({ behavior: 'smooth', block: 'start' }); dash.setLink('stay'); };
      tr.addEventListener('click', open); tr.addEventListener('keydown', (ev) => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); open(); } });
      return tr;
    }));
  });
