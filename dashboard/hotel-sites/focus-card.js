    // The hotel's own website: what can be cancelled, and the lowest rate of any kind for information.
    const o = J.own(sel.option_id);
    if (o) {
      const box2 = el('div', 'ownbox'), fig = (k, v, note) => { const w = el('div'); w.append(el('div', 'k', k), v, el('div', 'n', note)); return w; };
      const until = /\+09:00$/.test(o.cancel_until || '') ? 'until ' + day(o.cancel_until) : '';
      box2.append(el('div', 'k t', 'On ' + o.site + '’s own site · whole stay · checked ' + day(o.date)),
        fig('Can be cancelled free', o.cancel_jpy == null ? el('span', 'v', 'Not given') : J.ownFig(o, 'cancel_jpy', 'v' + (o.over_booked_dir < 0 ? ' good' : '')), o.cancel_jpy == null ? 'this site gives only its lowest rate' : [until, J.ownVs(o)].filter(Boolean).join(' · ')),
        fig('Lowest rate, for information', J.ownFig(o, 'lowest_jpy', 'v'), o.lowest_terms));
      wrap.append(box2);
    }
