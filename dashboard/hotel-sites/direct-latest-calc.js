dash.calc('direct_latest', {
  title: 'Each hotel’s own website',
  description: 'One row per hotel booked direct with a chain: the last prices from the chain’s own website, in yen for the whole stay after tax, for 2 adults and 1 child. Can cancel is the cheapest rate that can be cancelled free of charge, and over booked is that less what you booked in yen (direction: under -1, over 1). Lowest is the cheapest rate of any kind, for information only, with what is known about cancelling it. Hilton gives only its lowest rate; its offers page says that rate, Honors Advance Purchase, needs full non-refundable prepayment.',
  inputs: ['hotels_all', 'direct', 'sheet'],
  fn: (hotels, direct, sheet) => hotels.map((h) => {
    const own = direct.filter((d) => d.option_id === h.option_id).sort((a, b) => a.checked_at.localeCompare(b.checked_at)).pop();
    if (!own) return null;
    const sh = sheet.find((s) => s.id === h.sheet_id), booked = sh && sh.price_jpy != null ? Number(sh.price_jpy) : null;
    const over = own.cancel_jpy == null || booked == null ? null : Math.round((own.cancel_jpy - booked) * 100) / 100;
    return { option_id: h.option_id, stay_id: h.stay_id, hotel: h.hotel, site: own.site, date: own.date, cancel_jpy: own.cancel_jpy, cancel_room: own.cancel_room, cancel_rate: own.cancel_rate, cancel_until: own.cancel_until, cancel_words: own.cancel_words,
      lowest_jpy: own.lowest_jpy, lowest_room: own.lowest_room, lowest_rate: own.lowest_rate, lowest_terms: own.lowest_terms, booked_jpy: booked, over_booked_jpy: over == null ? null : Math.abs(over), over_booked_dir: over == null ? 0 : Math.sign(over) };
  }).filter(Boolean),
});
