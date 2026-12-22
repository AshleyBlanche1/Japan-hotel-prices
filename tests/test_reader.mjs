// node tests/test_reader.mjs
import assert from 'node:assert/strict';
import '../reader/extension/parse.js';
const NOW = new Date('2027-01-05T00:00:00Z'), STAY = {checkin: '2027-08-12', checkout: '2027-08-17'};
const read = (d, b, url = 'https://x.test/', now = NOW) => jhpRead(JSON.stringify(d), url, b, now);

const offer = (code, total, refundable, until, extra = {}) => ({ratePlanCode: code, availableStatus: 'AVAILABLE', productUses: [{inventoryTypeCode: 'K', isMainProduct: true}], totalRate: {amountAfterTax: String(total)},
  policies: {isRefundable: refundable, cancellationNoShow: {deadline: {dateTime: until}}}, ...extra});
const IHG = {chain: 'IHG', site_code: 'AAAAA', ...STAY};
const ihg = {startDate: STAY.checkin, endDate: STAY.checkout, hotels: [{hotelMnemonic: 'AAAAA', propertyCurrency: 'JPY', productDefinitions: [{inventoryTypeCode: 'K', inventoryTypeName: 'King'}],
  ratePlanDefinitions: [{code: 'PRE', name: 'Prepaid'}, {code: 'FLEX', name: 'Flexible'}, {code: 'PTS', name: 'Reward Nights', isRewardNight: true}],
  rateDetails: {offers: [offer('PTS', 50, true, '2027-07-13T18:00:00'), offer('PRE', 300000, false, '2027-01-04T18:00:00'), offer('FLEX', 350000, true, '2027-07-13T18:00:00')]}}]};
let r = read(ihg, IHG);
assert.deepEqual([r.price_jpy, r.rate, r.room, r.free_cancellation_until, r.price_any_jpy, r.rate_any, r.status], [350000, 'Flexible', 'King', '2027-07-13T18:00:00+09:00', 300000, 'Prepaid', 'ok']);
assert.equal(read(ihg, IHG, undefined, new Date('2027-07-13T09:00:01Z')).status, 'non-refundable only');   // deadline passed (Japan time)
assert.equal(read(ihg, {...IHG, site_code: 'BBBBB'}), null);
assert.equal(read(ihg, {...IHG, checkout: '2027-08-18'}), null);
assert.equal(read({...ihg, hotels: [{hotelMnemonic: 'AAAAA', lowestCashOnlyCost: {}}]}, IHG), null);         // the summary reply: keep waiting
assert.throws(() => read({...ihg, hotels: [{...ihg.hotels[0], propertyCurrency: 'GBP'}]}, IHG), /JPY/);
const empty = structuredClone(ihg); empty.hotels[0].rateDetails.offers = [];
assert.equal(read(empty, IHG).status, 'sold out');

const HY = {chain: 'Hyatt', site_code: 'aaaaa', ...STAY}, url = 'https://www.hyatt.com/en-US/shop/service/rooms/roomrates/aaaaa?checkinDate=2027-08-12&checkoutDate=2027-08-17&kids=1';
const plan = (name, total, words, cat = 'CASH') => ({name, ratePlanCategory: cat, currencyCode: 'JPY', totalAfterTax: total, penaltyDescription: words});
const hyatt = {roomRates: {T: {roomType: {title: 'Twin'}, ratePlans: [plan('Points', 1, '3 DAYS BEFORE X', 'POINTS'), plan('Advance', 300000.39, 'FULL PREPAYMENT/NO REFUND/NO CHANGES'), plan('Member', 400000.5, '3 DAYS BEFORE 11:59PM LOCAL HOTEL TIME')]}}};
r = read(hyatt, HY, url);
assert.deepEqual([r.price_jpy, r.cancellation_terms, r.free_cancellation_until, r.price_any_jpy], [400000.5, '3 DAYS BEFORE 11:59PM LOCAL HOTEL TIME', null, 300000.39]);   // not rounded, no date worked out
assert.equal(read(hyatt, HY, url.replace('kids=1', 'kids=0')), null);
assert.equal(read(hyatt, HY, url.replace('08-12', '08-13')), null);
assert.equal(read(hyatt, HY, url, new Date('2027-08-10T00:00:00Z')).status, 'non-refundable only');
const worded = (w, now) => read({roomRates: {T: {roomType: {title: 'Twin'}, ratePlans: [plan('Member', 400000, w)]}}}, HY, url, now).status;
assert.equal(worded('11:59PM HOTEL TIME 2 DAYS BFR ARRV OR PAY 1 NIGHT FEE /CCARD RQRD'), 'ok');
assert.equal(worded('24 HOURS PRIOR TO ARRIVAL'), 'ok');
assert.equal(worded('24 HOURS PRIOR TO ARRIVAL', new Date('2027-08-11T00:00:00+09:00')), 'non-refundable only');
assert.throws(() => worded('SOMETHING NEW'), /new cancellation wording/);

const MA = {chain: 'Marriott', site_code: 'AAAAA', ...STAY};
const node = (total, until, id = 'AAAAA|RATE|KING|2027-08-12|2027-08-17|x') => ({node: {id: btoa(id), basicInformation: {name: 'King', freeCancellationUntil: until}, rates: {name: 'Rate ' + total}, totalPricing: {rateModes: total ? {grandTotal: {amount: {amount: total, currency: 'JPY', decimalPoint: 0}}} : {}}}});
const marriott = (...edges) => ({data: {commerce: {product: {searchProductsByProperty: {edges}}}}});
r = read(marriott(node(null), node(300000, null), node(350000, '2027-08-11T00:00:00Z')), MA);
assert.deepEqual([r.price_jpy, r.price_any_jpy, r.status], [350000, 300000, 'ok']);
assert.equal(read(marriott(node(1e5, null, 'AAAAA|RATE|KING|2027-08-13|2027-08-17|x')), MA), null);
assert.equal(read({data: {}}, MA), null);
console.log('reader tests passed');
