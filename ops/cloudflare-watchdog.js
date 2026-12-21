// Cloudflare Worker: outside watchdog for the Japan hotel price run (see docs/redundancy.md).
// Runs on Cloudflare's servers, so it keeps working when GitHub's own schedule does not.
//
// Cron triggers (UTC), set in the Worker's Settings > Triggers:
//   "25 6 * * *"  morning start: switch both workflows on, then start a run if a try is due
//   "50 * * * *"  hourly: start a run if a try is due; from 13:00 UK send the day's verdict
//
// Secrets and variables (Settings > Variables and secrets), pasted by Ashley, never in this file:
//   GITHUB_TOKEN  fine-grained token: this repo only, Actions read and write (Metadata read)
//   HC_PING_URL   optional: the healthchecks.io ping URL for "Booking.com priced today" (from 13:00 UK)
//   HC_TRY_PING_URL optional: the healthchecks.io ping URL for "a Booking.com try happened today" (from 06:00 UK)
//
// It never asks Booking.com anything: it only reads the public data file and asks GitHub to start
// the workflow, whose own rules (eight tries a day, three hours apart) decide what happens.

const REPO = "AshleyBlanche1/Japan-hotel-prices";
const RAW = "https://raw.githubusercontent.com/" + REPO + "/main/data/booking_latest.json";
const HOTELS_RAW = "https://raw.githubusercontent.com/" + REPO + "/main/hotels.json";
const TOTAL_FALLBACK = 33; // used only if hotels.json cannot be read
const API = "https://api.github.com/repos/" + REPO + "/actions/workflows";
const SOURCE = "cloudflare";
const GAP_MS = 3 * 3600 * 1000;
const PRICED = ["ok", "non-refundable only"];

const ukDate = (d = new Date()) =>
  new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/London" }).format(d); // YYYY-MM-DD
const ukHour = (d = new Date()) =>
  Number(new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/London", hour: "2-digit", hourCycle: "h23" }).format(d));

// Same rules as booking_check.today_status(): due unless today is complete, today's attempts are
// used up, or the last attempt was under three hours ago. total = number of options in hotels.json.
export function todayStatus(doc, now = new Date(), total = TOTAL_FALLBACK) {
  const today = ukDate(now);
  if (!doc || doc.date !== today) return { due: true, priced: 0, total, tried: false, reason: "no Booking.com file for today yet" };
  const rs = doc.results || [];
  const todo = rs.filter((r) => r.status === "robot check" || String(r.status || "").startsWith("error")).length
    + Math.max(0, total - rs.length);
  const priced = rs.filter((r) => PRICED.includes(r.status)).length;
  const attempts = doc.attempts ?? 1, max = doc.max_attempts ?? 8;
  const last = Date.parse(doc.checked_at || "");
  if (todo === 0) return { due: false, priced, total, tried: true, reason: "today is complete" };
  if (attempts >= max) return { due: false, priced, total, tried: true, reason: "all " + attempts + " attempts used today" };
  if (last && now - last < GAP_MS) return { due: false, priced, total, tried: true, reason: "last attempt under three hours ago" };
  return { due: true, priced, total, tried: true, reason: todo + " option(s) still to ask, attempt " + (attempts + 1) + " of " + max };
}

// How many options the run asks for, from hotels.json on main (TOTAL_FALLBACK if it cannot be read).
async function hotelTotal() {
  try {
    const r = await fetch(HOTELS_RAW + "?t=" + Date.now(), { cf: { cacheTtl: 0 } });
    const n = r.ok ? ((await r.json()).options || []).length : 0;
    return n > 0 ? n : TOTAL_FALLBACK;
  } catch (e) {
    return TOTAL_FALLBACK;
  }
}

function gh(env, path, method, body) {
  const headers = { "Accept": "application/vnd.github+json", "User-Agent": "jhp-watchdog",
                    "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json" };
  if (env.GITHUB_TOKEN) headers.Authorization = "Bearer " + env.GITHUB_TOKEN;
  return fetch(API + "/" + path, { method, headers, body: body ? JSON.stringify(body) : undefined });
}

async function tick(env, cron) {
  const log = [];
  if (cron === "25 6 * * *") {
    for (const wf of ["daily-prices.yml", "watchdog.yml"]) {
      const r = await gh(env, wf + "/enable", "PUT");
      log.push("enable " + wf + ": " + r.status);
    }
  }
  const res = await fetch(RAW + "?t=" + Date.now(), { cf: { cacheTtl: 0 } });
  const doc = res.ok ? await res.json() : null;
  const st = todayStatus(doc, new Date(), await hotelTotal());
  log.push("due=" + st.due + ": " + st.reason + " (" + st.priced + " of " + st.total + " priced)");
  if (st.due) {
    const r = await gh(env, "daily-prices.yml/dispatches", "POST", { ref: "main", inputs: { source: SOURCE } });
    log.push("start run: HTTP " + r.status + (r.status === 204 ? " (started)" : ""));
  }
  if (env.HC_TRY_PING_URL && ukHour() >= 6) {
    await fetch(st.tried ? env.HC_TRY_PING_URL : env.HC_TRY_PING_URL + "/fail", {
      method: "POST", body: st.tried ? "Booking.com: tried today (" + SOURCE + ")"
                                     : "Booking.com: no try has happened today yet (" + SOURCE + ")" });
    log.push("morning check: " + (st.tried ? "tried" : "fail"));
  }
  if (env.HC_PING_URL && ukHour() >= 13) {
    const ok = st.priced >= st.total - 3;
    await fetch(ok ? env.HC_PING_URL : env.HC_PING_URL + "/fail", {
      method: "POST", body: "Booking.com: " + st.priced + " of " + st.total + " priced today (" + SOURCE + ")" });
    log.push("verdict: " + (ok ? "priced" : "fail"));
  }
  console.log(log.join("; "));
  return log;
}

export default {
  async scheduled(event, env, ctx) {
    ctx.waitUntil(tick(env, event.cron));
  },
  // GET /status shows what the watchdog sees. GET /reach asks GitHub with no token at all, to prove
  // Cloudflare can reach GitHub (expect 401); it can never start a run.
  async fetch(request, env) {
    const path = new URL(request.url).pathname;
    if (path === "/reach") {
      const r = await gh({}, "daily-prices.yml/dispatches", "POST", { ref: "main", inputs: { source: SOURCE } });
      const text = (await r.text()).slice(0, 300);
      return new Response("GitHub answered HTTP " + r.status + " without a token (401 means reachable)\n" + text + "\n");
    }
    if (path === "/status") {
      const res = await fetch(RAW + "?t=" + Date.now());
      const st = todayStatus(res.ok ? await res.json() : null, new Date(), await hotelTotal());
      return new Response(JSON.stringify({ ...st, token_set: Boolean(env.GITHUB_TOKEN),
                                           healthchecks_set: Boolean(env.HC_PING_URL),
                                           try_check_set: Boolean(env.HC_TRY_PING_URL) }, null, 1) + "\n");
    }
    return new Response("Japan hotel prices watchdog. /status, /reach\n");
  },
};
