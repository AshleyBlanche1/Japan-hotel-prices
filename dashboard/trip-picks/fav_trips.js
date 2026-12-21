dash.calc('fav_trips', {
  title: 'Your heart, star and clover trips',
  description: 'For each icon: the hotel you marked with it in each stay, and the whole trip at each hotel’s cheapest price today (or what you booked, if that is cheaper). Shown is that total once every stay has a priced hotel, else the sum so far; booked is the total of what you booked, when every picked hotel is booked.',
  inputs: ['matrix', 'favs'],
  fn: (matrix, favs) => {
    const f = favs[0] || {}, stays = [...new Set(matrix.map((r) => r.stay_id))];
    return ['heart', 'star', 'clover'].map((icon) => {
      const picks = stays.map((st) => matrix.find((r) => r.stay_id === st && r.option_id === f[icon + '_' + st.replace(/[^a-z0-9]/gi, '')]) || null);
      const chosen = picks.filter(Boolean), sum = chosen.reduce((a, r) => a + (r.best_gbp || 0), 0);
      const complete = chosen.length === stays.length && chosen.every((r) => r.best_gbp != null);
      return { icon, picked: chosen.length, stays: stays.length, complete, hotels: chosen.map((r) => r.hotel).join(' · '), shown_gbp: chosen.length ? sum : null,
        booked_gbp: chosen.length && chosen.every((r) => r.booked_gbp != null) ? chosen.reduce((a, r) => a + r.booked_gbp, 0) : null,
        missing: stays.filter((st, i) => !picks[i]).join(' ') };
    });
  },
});
