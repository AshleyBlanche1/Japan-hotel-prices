  // Heart, star and clover trip totals, from fav_trips.
  const favRow = (b) => { const id = b.dataset.icon, d = dash.data('fav_trips'); return d.status === 'ok' ? (d.data || []).find((r) => r.icon === id) || null : null; };
  dash.draw('fav-total', (b) => {
    const r = favRow(b); if (!r) { b.textContent = '—'; return; }
    const txt = r.shown_gbp == null ? '–' : gbp(r.shown_gbp), changed = b.textContent !== txt;
    b.textContent = txt; b.style.color = r.complete ? '' : 'var(--mute)'; J.mark(b, changed && J.anim('fav-total-' + r.icon));
  });
  dash.draw('fav-hotels', (b) => { const r = favRow(b); b.textContent = !r ? '—' : r.hotels || 'No hotels picked yet'; });
  dash.draw('fav-note', (b) => {
    const r = favRow(b); if (!r || !J.ok('hotels_all')) { b.textContent = '—'; return; }
    const stays = J.model().stays, miss = String(r.missing || '').split(' ').filter(Boolean).map((id) => { const s = stays.find((x) => x.id === id); return s ? s.city + ' ' + s.dates : id; });
    const booked = r.booked_gbp == null ? null : 'booked ' + gbp(r.booked_gbp) + (r.shown_gbp != null && r.shown_gbp < r.booked_gbp ? ' · ' + gbp(r.booked_gbp - r.shown_gbp) + ' less today' : '');
    b.textContent = r.picked === 0 ? 'Tap ' + (J.FAV.find((f) => f.k === r.icon) || {}).g + ' on a hotel in each stay' : miss.length ? 'So far · still to pick: ' + miss.join(', ') : !r.complete ? 'One of these hotels has no price today' : booked || 'Whole trip at today’s cheapest prices';
  });
