      // The hotel's own website, in yen: what can be cancelled, then the lowest rate of any kind for information only.
      const o = J.own(r.option_id), site = el('td', 'two', !o ? '–' : o.cancel_jpy == null ? 'Not given' : J.yen(o.cancel_jpy)), siteLow = el('td', 'two', o ? J.yen(o.lowest_jpy) : '–');
      if (o) {
        if (o.over_booked_dir < 0) site.style.color = 'var(--good)'; else if (o.cancel_jpy != null) site.style.color = 'inherit';
        site.append(el('small', null, (o.cancel_jpy == null ? 'only its lowest rate' : J.ownVs(o)) + ' · ' + day(o.date)));
        siteLow.append(el('small', o.lowest_terms === 'can be cancelled' ? null : 'warnc', o.lowest_terms));
      }
