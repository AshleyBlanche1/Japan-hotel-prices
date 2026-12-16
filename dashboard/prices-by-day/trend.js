  // Prices by day: Graph shows one row per hotel with its own small chart on its own scale; Matrix shows hotel by day.
  const gbp2 = (v) => (v == null || isNaN(v) ? '–' : '£' + d3.format(',.2f')(v));
  dash.draw('trend', (box) => {
    if (!J.ready(box, ...need)) return;
    const m = J.model(), s = m.cur, feed = state.feed, div = state.mode === 'night' ? s.nights : 1, sel = m.pick(s.id);
    const list = m.ranked(feed, s.id).filter((r) => r.inf);
    if (!list.length) return J.empty(box, 'No ' + FEEDS[feed].name + ' prices for this stay yet.');
    const checked = [...new Set(m.fd.filter((d) => d.feed === feed).map((d) => d.date))].sort(), has = new Set(checked), latest = checked[checked.length - 1];
    const days = d3.utcDays(J.toD(checked[0]), new Date(J.toD(latest).getTime() + 86400000)).map((d) => d.toISOString().slice(0, 10));
    const per = new Map(list.map((r) => [r.h.option_id, new Map(m.series(feed, r.h.option_id).map((d) => [d.date, d.v / div]))]));
    const an = J.anim('trend-' + state.pview);
    const pick = (id) => J.set({ picks: Object.assign({}, state.picks, { [s.id]: id }) });

    if (state.pview === 'matrix') {
      const vals = [...per.values()].flatMap((p) => [...p.values()]), lo = d3.min(vals), hi = d3.max(vals);
      const colLow = new Map(checked.map((d) => [d, d3.min(list, (r) => per.get(r.h.option_id).get(d))]));
      const sc = el('div', 'pm-s'), t = el('table', 'pm'), thead = el('thead'), hr = el('tr'), tb = el('tbody');
      t.setAttribute('aria-label', 'Price for each hotel on each day in ' + s.city + ' ' + s.dates + ' from ' + FEEDS[feed].name);
      const h0 = el('th', 'pm-h', 'Hotel'); h0.scope = 'col'; hr.append(h0);
      days.forEach((d, i) => {
        const dt = J.toD(d), th = el('th', has.has(d) ? null : 'pm-gap'); th.scope = 'col';
        if (i === 0 || dt.getUTCDate() === 1) th.append(el('span', 'pm-m', d3.utcFormat('%b')(dt)));
        if (has.has(d)) th.append(document.createTextNode(String(dt.getUTCDate())));
        hr.append(th);
      });
      thead.append(hr);
      list.forEach((r) => {
        const p = per.get(r.h.option_id), tr = el('tr', sel && sel.option_id === r.h.option_id ? 'on' : null);
        const nm = el('th', 'pm-h'); nm.scope = 'row'; nm.title = r.h.hotel;
        nm.append(el('b', null, r.h.hotel), el('small', null, r.inf.stale ? 'no price at last check' : 'now ' + gbp2(r.inf.now / div)));
        tr.append(nm);
        days.forEach((d) => {
          if (!has.has(d)) { tr.append(el('td', 'pm-gap')); return; }
          const v = p.get(d);
          if (v == null) { tr.append(el('td', 'pm-na', '–')); return; }
          const f = hi === lo ? 0 : (v - lo) / (hi - lo), td = el('td', 'pm-v' + (v === colLow.get(d) ? ' lo' : ''), gbp2(v));
          td.style.background = 'rgba(61,224,255,' + (0.62 - f * 0.56).toFixed(3) + ')'; td.tabIndex = 0; td.dataset.h = r.h.option_id; td.dataset.d = d;
          tr.append(td);
        });
        tb.append(tr);
      });
      t.append(thead, tb); sc.append(t); box.replaceChildren(sc); sc.scrollLeft = sc.scrollWidth;
      const tt = J.tip(box);
      const show = (td) => {
        const r = list.find((x) => x.h.option_id === td.dataset.h), p = per.get(td.dataset.h), d = td.dataset.d, v = p.get(d);
        const prev = checked.slice(0, checked.indexOf(d)).reverse().find((q) => p.has(q));
        const lines = [[state.mode === 'night' ? 'A night' : 'Whole stay', gbp2(v)]];
        if (prev) { const ch = Math.round((v - p.get(prev)) * 100) / 100; lines.push(['vs ' + day(prev), ch === 0 ? 'same' : (ch < 0 ? '▼ ' : '▲ ') + gbp2(Math.abs(ch))]); }
        const that = list.map((x) => per.get(x.h.option_id).get(d)).filter((x) => x != null).sort((a, b) => a - b);
        lines.push(['Rank that day', (that.indexOf(v) + 1) + ' of ' + that.length]);
        const b = td.getBoundingClientRect(), o = box.getBoundingClientRect();
        tt.show(b.left - o.left + b.width / 2 - 14, b.top - o.top, r.h.hotel + ' · ' + day(d), lines);
      };
      sc.addEventListener('pointerover', (e) => { const td = e.target.closest('td.pm-v'); if (td) show(td); else tt.hide(); });
      sc.addEventListener('focusin', (e) => { const td = e.target.closest('td.pm-v'); if (td) show(td); });
      sc.addEventListener('pointerleave', () => tt.hide());
      sc.addEventListener('focusout', () => tt.hide());
      sc.addEventListener('scroll', () => tt.hide());
      J.mark(box, an);
      return;
    }

    const head = el('div', 'pg-h'), dateEl = el('span', null, 'Latest · ' + day(latest));
    head.append(el('span', null, 'Hotel'), el('span', null, 'Each hotel on its own scale'), dateEl);
    const rows = el('div', 'pg-rows');
    list.forEach((r, i) => {
      const inf = r.inf, stale = inf.stale, on = sel && sel.option_id === r.h.option_id;
      const row = el('button', 'pg-r' + (on ? ' on' : '')); row.type = 'button'; row.setAttribute('aria-pressed', on ? 'true' : 'false'); row.style.setProperty('--i', i);
      const nm = el('span', 'pg-n');
      nm.append(el('b', null, r.h.hotel), el('small', stale ? 'badc' : i === 0 ? 'good' : null, stale ? 'No price at last check' : i === 0 ? 'Cheapest today' : 'No. ' + (i + 1) + ' today'));
      const ch = Math.round((inf.now - inf.first) * 100) / 100 / div;
      const v = el('span', 'pg-v'), vb = el('b', null, stale ? 'No price' : gbp2(inf.now / div));
      v.append(vb, el('small', null, stale ? 'last ' + gbp2(inf.now / div) + ' on ' + day(inf.date) : ch === 0 ? 'no change' : (ch < 0 ? '▼ ' : '▲ ') + gbp2(Math.abs(ch)) + ' since ' + day(inf.firstDate)));
      row.append(nm, el('span', 'pg-c'), v);
      row._id = r.h.option_id; row._vb = vb; row._def = vb.textContent;
      row.addEventListener('click', () => pick(r.h.option_id));
      rows.append(row);
    });
    const axis = el('div', 'pg-x'), ax = el('span'); axis.append(el('span'), ax, el('span'));
    box.replaceChildren(head, rows, axis);

    const W = Math.max(120, rows.querySelector('.pg-c').clientWidth), H = 40, P = 5;
    const x = d3.scaleUtc([J.toD(days[0]), J.toD(days[days.length - 1])], [P, W - P]), X = (d) => x(J.toD(d));
    rows.querySelectorAll('.pg-r').forEach((row) => {
      const p = per.get(row._id), pts = checked.filter((d) => p.has(d)), vals = pts.map((d) => p.get(d));
      const mn = d3.min(vals), mx = d3.max(vals), span = Math.max(mx - mn, mx * 0.05), mid = (mn + mx) / 2;
      const y = d3.scaleLinear([mid - span / 2, mid + span / 2], [H - 4, 4]); row._y = y;
      const svg = d3.create('svg').attr('viewBox', '0 0 ' + W + ' ' + H).attr('height', H).attr('aria-hidden', 'true');
      const segs = []; let cur = [];
      days.forEach((d) => { if (p.has(d)) cur.push(d); else if (!has.has(d) && cur.length) { segs.push(cur); cur = []; } });
      if (cur.length) segs.push(cur);
      const line = d3.line((d) => X(d), (d) => y(p.get(d)));
      svg.append('line').attr('class', 'pg-base').attr('x1', P).attr('x2', W - P).attr('y1', y(mn)).attr('y2', y(mn));
      segs.forEach((a, k) => {
        if (k) { const b = segs[k - 1][segs[k - 1].length - 1]; svg.append('path').attr('class', 'pg-br').attr('d', line([b, a[0]])); }
        if (a.length === 1) { svg.append('circle').attr('class', 'pg-dot').attr('cx', X(a[0])).attr('cy', y(p.get(a[0]))).attr('r', 2.5); return; }
        svg.append('path').attr('class', 'pg-a').attr('d', d3.area((d) => X(d), H, (d) => y(p.get(d)))(a));
        svg.append('path').attr('class', 'pg-l').attr('pathLength', 1).attr('d', line(a));
      });
      const lowD = pts.filter((d) => p.get(d) === mn).pop(), last = pts[pts.length - 1];
      if (lowD !== last) svg.append('circle').attr('class', 'pg-low').attr('cx', X(lowD)).attr('cy', y(mn)).attr('r', 3);
      svg.append('circle').attr('class', lowD === last ? 'pg-low' : 'pg-now').attr('cx', X(last)).attr('cy', y(p.get(last))).attr('r', 3.5);
      row._g = svg.append('line').attr('class', 'pg-g').attr('y1', 0).attr('y2', H).style('display', 'none');
      row._h = svg.append('circle').attr('class', 'pg-hv').attr('r', 3.5).style('display', 'none');
      row.querySelector('.pg-c').append(svg.node());
    });
    const mid1 = days.filter((d) => d.endsWith('-01') && X(d) > W * 0.25 && X(d) < W * 0.65).pop();
    [days[0], mid1, days[days.length - 1]].filter(Boolean).forEach((d) => { const t = el('i', null, day(d)); t.style.left = (X(d) / W * 100).toFixed(2) + '%'; ax.append(t); });

    const all = () => rows.querySelectorAll('.pg-r');
    const reset = () => { dateEl.textContent = 'Latest · ' + day(latest); all().forEach((r) => { r._g.style('display', 'none'); r._h.style('display', 'none'); r._vb.textContent = r._def; r._vb.nextSibling.style.visibility = ''; }); };
    rows.addEventListener('pointermove', (ev) => {
      const s0 = rows.querySelector('.pg-c svg'); if (!s0) return;
      const b = s0.getBoundingClientRect(); if (ev.clientX < b.left - 6 || ev.clientX > b.right + 6) { reset(); return; }
      const px = (ev.clientX - b.left) * W / b.width, d = checked.reduce((a, q) => (Math.abs(X(q) - px) < Math.abs(X(a) - px) ? q : a), checked[0]);
      dateEl.textContent = day(d);
      all().forEach((r) => {
        const v = per.get(r._id).get(d);
        r._g.style('display', null).attr('x1', X(d)).attr('x2', X(d));
        if (v == null) r._h.style('display', 'none'); else r._h.style('display', null).attr('cx', X(d)).attr('cy', r._y(v));
        r._vb.textContent = v == null ? '–' : gbp2(v); r._vb.nextSibling.style.visibility = 'hidden';
      });
    });
    rows.addEventListener('pointerleave', reset);
    J.mark(box, an);
  });
