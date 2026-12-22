const HOST = 'com.japan2027.reader', WAIT = 75000, PAUSE = 5000;
const $ = (s) => document.querySelector(s), note = (t) => { $('#note').textContent = t; };
const host = (m) => chrome.runtime.sendNativeMessage(HOST, m).then((r) => { if (!r?.ok) throw new Error(r?.error || 'no answer from the Mac helper'); return r; });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const money = (v) => (v == null ? '–' : '¥' + v.toLocaleString('en-GB', {maximumFractionDigits: 2}));
let stopped = false;
$('#stop').onclick = () => { stopped = true; note('Stopping after this hotel…'); };

const SCRIPTS = [{id: 'jhp-tap', js: ['tap.js'], world: 'MAIN'}, {id: 'jhp-relay', js: ['relay.js'], world: 'ISOLATED'}].map((s) => ({...s, runAt: 'document_start', persistAcrossSessions: false, matches: chrome.runtime.getManifest().host_permissions}));
const ids = SCRIPTS.map((s) => s.id);
const off = async () => { const on = await chrome.scripting.getRegisteredContentScripts({ids}); if (on.length) await chrome.scripting.unregisterContentScripts({ids: on.map((s) => s.id)}); };

function answer(tabId, b) {
  return new Promise((done) => {
    const finish = (r) => { clearTimeout(timer); chrome.runtime.onMessage.removeListener(hear); chrome.tabs.onRemoved.removeListener(gone); done(r); };
    const hear = (m, from) => {
      if (from.tab?.id !== tabId || m?.jhpReader !== 1) return;
      try { const r = jhpRead(m.text, m.url, b, new Date()); if (r) finish(r); } catch (e) { finish({status: 'error: ' + e.message}); }
    };
    const gone = (id) => { if (id === tabId) finish({status: 'tab closed'}); };
    const timer = setTimeout(() => finish({status: 'no prices seen'}), WAIT);
    chrome.runtime.onMessage.addListener(hear); chrome.tabs.onRemoved.addListener(gone);
  });
}

async function main() {
  const {bookings} = await host({cmd: 'list'});
  $('table').hidden = false; $('#stop').hidden = false;
  const cells = bookings.map((b) => {
    const tr = document.createElement('tr');
    [b.hotel, b.checkin, '', '', 'waiting'].forEach((t, i) => { const td = document.createElement('td'); td.textContent = t; if (i === 2 || i === 3) td.className = 'n'; tr.append(td); });
    $('tbody').append(tr); return tr.children;
  });
  const rows = [], misses = {};
  await off(); await chrome.scripting.registerContentScripts(SCRIPTS);
  const win = await chrome.windows.create({url: 'about:blank', focused: true});
  try {
    for (const [i, b] of bookings.entries()) {
      const c = cells[i];
      if (stopped || misses[b.chain] >= 2) { c[4].textContent = stopped ? 'not checked' : 'skipped: this site gave no prices twice'; continue; }
      note(`Reading ${i + 1} of ${bookings.length}: ${b.hotel}`); c[4].textContent = 'reading…';
      const tab = await chrome.tabs.create({windowId: win.id, url: b.url, active: true});
      const r = await answer(tab.id, b);
      await chrome.tabs.remove(tab.id).catch(() => {});
      c[2].textContent = money(r.price_jpy); c[3].textContent = money(r.price_any_jpy); c[4].textContent = r.status;
      if (r.price_any_jpy == null && r.status !== 'sold out') { misses[b.chain] = (misses[b.chain] || 0) + 1; c[4].className = 'bad'; }
      else { misses[b.chain] = 0; rows.push({option_id: b.option_id, checked_at: new Date().toISOString().slice(0, 19) + 'Z', ...r}); if (b.booked_jpy && r.price_jpy != null && r.price_jpy < b.booked_jpy) { c[2].className = 'n good'; c[4].textContent = 'cheaper than your booking'; } }
      if (i < bookings.length - 1) await sleep(PAUSE);
    }
  } finally { await off(); await chrome.windows.remove(win.id).catch(() => {}); $('#stop').hidden = true; }
  if (!rows.length) return note('No prices read, so nothing was saved.');
  note('Saving…'); note((await host({cmd: 'save', rows})).message);
}
main().catch((e) => note('Problem: ' + e.message));
