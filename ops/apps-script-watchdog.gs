// Google Apps Script: second outside watchdog for the Japan hotel price run (see docs/redundancy.md).
// Runs on Google's servers, a different company from Cloudflare and GitHub.
//
// Setup (once): Project Settings > time zone Europe/London; Script properties (pasted by Ashley,
// never in this file):
//   GITHUB_TOKEN  a second fine-grained token: this repo only, Actions read and write (Metadata read)
//   HC_PING_URL   optional: the healthchecks.io ping URL for "Booking.com priced today" (from 13:00 UK)
//   HC_TRY_PING_URL optional: the healthchecks.io ping URL for "a Booking.com try happened today" (from 06:00 UK)
// Then run install() once from the editor and allow the permissions it asks for.
//
// It never asks Booking.com anything: it reads the public data file and asks GitHub to start the
// workflow, whose own rules (eight tries a day, three hours apart) decide what happens.

var REPO = 'AshleyBlanche1/Japan-hotel-prices';
var RAW = 'https://raw.githubusercontent.com/' + REPO + '/main/data/booking_latest.json';
var HOTELS_RAW = 'https://raw.githubusercontent.com/' + REPO + '/main/hotels.json';
var TOTAL_FALLBACK = 33; // used only if hotels.json cannot be read
var API = 'https://api.github.com/repos/' + REPO + '/actions/workflows';
var SOURCE = 'apps-script';
var GAP_MS = 3 * 3600 * 1000;
var PRICED = ['ok', 'non-refundable only'];

/** Run once: replaces this project's triggers with one every hour. */
function install() {
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('tick').timeBased().everyHours(1).create();
  Logger.log('Installed: tick() every hour');
}

/** Same rules as booking_check.today_status(). total = number of options in hotels.json. */
function todayStatus(doc, now, total) {
  now = now || new Date();
  total = total || TOTAL_FALLBACK;
  var today = Utilities.formatDate(now, 'Europe/London', 'yyyy-MM-dd');
  if (!doc || doc.date !== today) return { due: true, priced: 0, total: total, tried: false, reason: 'no Booking.com file for today yet' };
  var rs = doc.results || [];
  var todo = rs.filter(function (r) { return r.status === 'robot check' || String(r.status || '').indexOf('error') === 0; }).length
    + Math.max(0, total - rs.length);
  var priced = rs.filter(function (r) { return PRICED.indexOf(r.status) >= 0; }).length;
  var attempts = doc.attempts == null ? 1 : doc.attempts, max = doc.max_attempts == null ? 8 : doc.max_attempts;
  var last = Date.parse(doc.checked_at || '');
  if (todo === 0) return { due: false, priced: priced, total: total, tried: true, reason: 'today is complete' };
  if (attempts >= max) return { due: false, priced: priced, total: total, tried: true, reason: 'all ' + attempts + ' attempts used today' };
  if (last && now - last < GAP_MS) return { due: false, priced: priced, total: total, tried: true, reason: 'last attempt under three hours ago' };
  return { due: true, priced: priced, total: total, tried: true, reason: todo + ' option(s) still to ask, attempt ' + (attempts + 1) + ' of ' + max };
}

/** How many options the run asks for, from hotels.json on main (TOTAL_FALLBACK if it cannot be read). */
function hotelTotal_() {
  try {
    var r = UrlFetchApp.fetch(HOTELS_RAW + '?t=' + Date.now(), { muteHttpExceptions: true });
    var n = r.getResponseCode() === 200 ? (JSON.parse(r.getContentText()).options || []).length : 0;
    return n > 0 ? n : TOTAL_FALLBACK;
  } catch (e) {
    return TOTAL_FALLBACK;
  }
}

function gh_(path, method, body, token) {
  var headers = { 'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28' };
  if (token) headers.Authorization = 'Bearer ' + token;
  return UrlFetchApp.fetch(API + '/' + path, {
    method: method, headers: headers, contentType: 'application/json',
    payload: body ? JSON.stringify(body) : undefined, muteHttpExceptions: true });
}

/** Hourly: start a run if a try is due; once a day switch both workflows on; from 13:00 UK send the verdict. */
function tick() {
  var props = PropertiesService.getScriptProperties();
  var token = props.getProperty('GITHUB_TOKEN'), hc = props.getProperty('HC_PING_URL'), hcTry = props.getProperty('HC_TRY_PING_URL');
  var hour = Number(Utilities.formatDate(new Date(), 'Europe/London', 'H'));
  var log = [];
  if (hour === 6) {
    ['daily-prices.yml', 'watchdog.yml'].forEach(function (wf) {
      log.push('enable ' + wf + ': ' + gh_(wf + '/enable', 'put', null, token).getResponseCode());
    });
  }
  var res = UrlFetchApp.fetch(RAW + '?t=' + Date.now(), { muteHttpExceptions: true });
  var st = todayStatus(res.getResponseCode() === 200 ? JSON.parse(res.getContentText()) : null, new Date(), hotelTotal_());
  log.push('due=' + st.due + ': ' + st.reason + ' (' + st.priced + ' of ' + st.total + ' priced)');
  if (st.due) {
    var code = gh_('daily-prices.yml/dispatches', 'post', { ref: 'main', inputs: { source: SOURCE } }, token).getResponseCode();
    log.push('start run: HTTP ' + code + (code === 204 ? ' (started)' : ''));
  }
  if (hcTry && hour >= 6) {
    UrlFetchApp.fetch(st.tried ? hcTry : hcTry + '/fail', { method: 'post', muteHttpExceptions: true,
      payload: st.tried ? 'Booking.com: tried today (' + SOURCE + ')' : 'Booking.com: no try has happened today yet (' + SOURCE + ')' });
    log.push('morning check: ' + (st.tried ? 'tried' : 'fail'));
  }
  if (hc && hour >= 13) {
    var ok = st.priced >= st.total - 3;
    UrlFetchApp.fetch(ok ? hc : hc + '/fail', { method: 'post', muteHttpExceptions: true,
      payload: 'Booking.com: ' + st.priced + ' of ' + st.total + ' priced today (' + SOURCE + ')' });
    log.push('verdict: ' + (ok ? 'priced' : 'fail'));
  }
  Logger.log(log.join('; '));
}

/** Proves Google can reach GitHub, with no token at all (expect 401). It can never start a run. */
function reach() {
  var code = gh_('daily-prices.yml/dispatches', 'post', { ref: 'main', inputs: { source: SOURCE } }, null).getResponseCode();
  Logger.log('GitHub answered HTTP ' + code + ' without a token (401 means reachable)');
  return code;
}
