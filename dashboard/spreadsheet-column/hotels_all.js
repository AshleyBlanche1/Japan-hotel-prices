// Pairs each tracked hotel with its row in the Japan 2027 spreadsheet, one to one, within the same stay. Names are compared by their distinctive words (dropping "hotel", "the", "by", "5*", city names and the like); a name the hotel was known by before counts as the same word ("The Strings" is now "InterContinental Tokyo Shinagawa"). Exact matches pair first, then the closest.
const SHEET_STOP = new Set(['hotel', 'hotels', 'the', 'by', 'an', 'a', 'and', 'of', 'tokyo', 'osaka', 'kyoto', 'ihg', 'resort', 'resorts', 'spa', 'autograph', 'collection', 'grand', 'hilton', 'marriott', 'hyatt', 'intercontinental', '5']);
const SHEET_ALIAS = { strings: 'shinagawa' };
const sheetWords = (s) => {
  const w = String(s || '').toLowerCase().replace(/5\*/g, ' ').replace(/[^a-z0-9]+/g, ' ').trim().split(' ').filter(Boolean).map((x) => SHEET_ALIAS[x] || x);
  const key = w.filter((x) => !SHEET_STOP.has(x));
  return { all: new Set(w.map((x) => (x === 'strings' ? 'shinagawa' : x))), key: new Set(key.length ? key : w) };
};
const sheetScore = (a, b) => {
  const A = sheetWords(a), B = sheetWords(b), inter = [...A.key].filter((x) => B.key.has(x)).length;
  if (!inter) return 0;
  const union = new Set([...A.key, ...B.key]).size, small = Math.min(A.key.size, B.key.size);
  const brand = [...A.all].filter((x) => B.all.has(x)).length / new Set([...A.all, ...B.all]).size;
  return inter === union ? 2 + brand : inter === small ? 1 + inter / union + brand / 10 : inter / union >= 0.5 ? inter / union + brand / 10 : 0;
};
const sheetPairs = (hotels, sheet) => {
  const rows = sheet.filter((s) => s.hotel && s.price_gbp != null && s.price_gbp !== ''), cand = [];
  hotels.forEach((h) => rows.forEach((s) => { if (s.stay_id === h.stay_id) { const sc = sheetScore(h.hotel, s.hotel); if (sc > 0) cand.push([sc, h.option_id, s.id]); } }));
  cand.sort((a, b) => b[0] - a[0]);
  const byHotel = new Map(), used = new Set();
  cand.forEach(([, h, s]) => { if (!byHotel.has(h) && !used.has(s)) { byHotel.set(h, s); used.add(s); } });
  return byHotel;
};

dash.calc('hotels_all', {
  title: 'Every hotel option',
  description: 'The tracked hotels, each with the id of its row in your Japan 2027 spreadsheet (paired one to one within a stay by the distinctive words of the name; The Strings counts as InterContinental Tokyo Shinagawa), plus each spreadsheet hotel with no tracked match. A spreadsheet-only hotel takes its stay’s dates and nights from the tracked hotels and its cancel-by date (2027) from the spreadsheet.',
  inputs: ['hotels', 'sheet'],
  fn: (hotels, sheet) => {
    const MONTHS = { january: '01', february: '02', march: '03', april: '04', may: '05', june: '06', july: '07', august: '08', september: '09', october: '10', november: '11', december: '12' };
    const iso = (s) => { const m = /^(\d{1,2})(?:st|nd|rd|th)?\s+([a-z]+)/i.exec(String(s || '').trim()); return m && MONTHS[m[2].toLowerCase()] ? '2027-' + MONTHS[m[2].toLowerCase()] + '-' + m[1].padStart(2, '0') : null; };
    const pairs = sheetPairs(hotels, sheet), used = new Set(pairs.values());
    const tracked = hotels.map((h) => Object.assign({}, h, { sheet_id: pairs.get(h.option_id) || null }));
    const extra = sheet.filter((s) => !used.has(s.id) && s.hotel && s.price_gbp != null && s.price_gbp !== '').map((s) => {
      const base = hotels.find((h) => h.stay_id === s.stay_id); if (!base) return null;
      return { option_id: 'sheet-' + s.id, stay_id: base.stay_id, stay_order: base.stay_order, city: base.city, stay_label: base.stay_label, check_in: base.check_in, check_out: base.check_out, nights: base.nights,
        hotel: String(s.hotel).replace(/\s*5\*\s*$/, ''), genius_pct: null, cancel_by: iso(s.cancel_by), from_sheet: true, sheet_id: s.id };
    }).filter(Boolean);
    return tracked.concat(extra);
  },
});
