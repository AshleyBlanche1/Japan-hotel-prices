// Turns a hotel site's own price reply into one row. Each reader returns null if the reply is not the full price list
// for this booking (another hotel, other dates, a summary). Totals are yen for the whole stay after tax, as given.
(function (root) {
  const yen = (amount, currency) => {
    if (currency !== 'JPY') throw new Error('expected JPY, got ' + currency);
    const n = Number(amount);
    if (!(n > 0)) throw new Error('unreadable amount');
    return n;
  };
  const ahead = (when, now) => Boolean(when) && new Date(when) > now;

  function ihg(d, b, now) {
    const h = d.hotels?.[0];
    if (d.hotels?.length !== 1 || h.hotelMnemonic !== b.site_code || !h.rateDetails?.offers || d.startDate !== b.checkin || d.endDate !== b.checkout) return null;
    const room = Object.fromEntries((h.productDefinitions || []).map((p) => [p.inventoryTypeCode, p.inventoryTypeName]));
    const rate = Object.fromEntries((h.ratePlanDefinitions || []).map((r) => [r.code, r]));
    return h.rateDetails.offers.filter((o) => !rate[o.ratePlanCode]?.isRewardNight && o.availableStatus === 'AVAILABLE' && Number(o.totalRate?.amountAfterTax) > 0).map((o) => {
      const use = o.productUses.find((p) => p.isMainProduct) || o.productUses[0], until = o.policies?.cancellationNoShow?.deadline?.dateTime;
      const free = o.policies?.isRefundable === true && ahead(until && until + '+09:00', now);
      return {price: yen(o.totalRate.amountAfterTax, h.propertyCurrency), room: room[use.inventoryTypeCode] || use.inventoryTypeCode, rate: rate[o.ratePlanCode]?.name || o.ratePlanCode, free, until: free ? until + '+09:00' : null, terms: null};
    });
  }

  function hyatt(d, b, now, url) {
    const u = new URL(url), q = u.searchParams;
    if (!d.roomRates || !u.pathname.endsWith('/' + b.site_code) || q.get('checkinDate') !== b.checkin || q.get('checkoutDate') !== b.checkout || q.get('kids') !== '1') return null;
    return Object.values(d.roomRates).flatMap((r) => (r.ratePlans || []).filter((p) => p.ratePlanCategory === 'CASH' && p.totalAfterTax > 0).map((p) => {
      // Hyatt gives terms in words, which differ by hotel: "3 DAYS BEFORE 11:59PM ...", "... 2 DAYS BFR ARRV ...".
      // They are kept word for word, not turned into a date. Wording not seen before is an error, never a guess.
      const words = p.penaltyDescription || '', notice = /(\d+) (DAY|HOUR|HR)S? (?:BEFORE|BFR|PRIOR)/i.exec(words);
      const never = /NO REFUND|NON-?REFUNDABLE/i.test(words);
      if (!never && !notice) throw new Error('new cancellation wording: ' + words.slice(0, 80));
      const free = !never && new Date(b.checkin + 'T00:00:00+09:00') - notice[1] * (/DAY/i.test(notice[2]) ? 864e5 : 36e5) > now;
      return {price: yen(p.totalAfterTax, p.currencyCode), room: r.roomType.title, rate: p.name, free, until: null, terms: p.penaltyDescription || null};
    }));
  }

  function marriott(d, b, now) {
    const edges = d.data?.commerce?.product?.searchProductsByProperty?.edges;
    if (!edges) return null;
    const mine = [b.site_code, b.checkin, b.checkout].join('|');
    const out = [];
    for (const {node: n} of edges) {
      const id = atob(n.id).split('|');
      if ([id[0], id[3], id[4]].join('|') !== mine) return null;
      const a = n.totalPricing?.rateModes?.grandTotal?.amount;
      if (!a) continue;   // points only
      const until = n.basicInformation.freeCancellationUntil, free = ahead(until, now);
      out.push({price: yen(a.amount / 10 ** (a.decimalPoint || 0), a.currency), room: n.basicInformation.name, rate: n.rates.name, free, until: free ? until : null, terms: null});
    }
    return out;
  }

  const READERS = {IHG: ihg, Hyatt: hyatt, Marriott: marriott};
  function read(text, url, b, now) {
    const offers = READERS[b.chain](JSON.parse(text), b, now, url);
    if (!offers) return null;
    const least = (list) => list.reduce((m, o) => (!m || o.price < m.price ? o : m), null);
    const any = least(offers), free = least(offers.filter((o) => o.free));
    return {price_jpy: free?.price ?? null, room: free?.room ?? null, rate: free?.rate ?? null, free_cancellation_until: free?.until ?? null, cancellation_terms: free?.terms ?? null,
      price_any_jpy: any?.price ?? null, room_any: any?.room ?? null, rate_any: any?.rate ?? null, status: free ? 'ok' : any ? 'non-refundable only' : 'sold out'};
  }
  root.jhpRead = read;
})(globalThis);
