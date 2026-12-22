  // Prices from the hotel's own website: always yen for the whole stay, shown to the last digit given.
  const yen = (v) => (v == null ? '–' : '¥' + d3.format(Number.isInteger(v) ? ',' : ',.2f')(v));
  const own = (id) => (ok('direct_latest') ? rows('direct_latest').find((r) => r.option_id === id) : null) || null;
  const ownFig = (o, field, cls) => { const e = el('span', cls, yen(o[field])); e.dataset.source = 'direct_latest'; e.dataset.field = field; e.dataset.where = 'option_id=' + encodeURIComponent(o.option_id); return e; };
  const ownVs = (o) => (o.over_booked_jpy == null ? '' : o.over_booked_dir === 0 ? 'same as booked' : yen(o.over_booked_jpy) + (o.over_booked_dir < 0 ? ' under booked' : ' over booked'));
  const ownLine = (o) => {
    const w = el('span', 'own'); w.append('Hotel’s site, whole stay: ');
    if (o.cancel_jpy != null) w.append(ownFig(o, 'cancel_jpy', o.over_booked_dir < 0 ? 'good' : 'fig'), ' can cancel');
    if (o.cancel_jpy !== o.lowest_jpy) w.append(o.cancel_jpy != null ? ' · ' : '', ownFig(o, 'lowest_jpy', 'fig'), ' lowest, ' + o.lowest_terms);
    return w;
  };
