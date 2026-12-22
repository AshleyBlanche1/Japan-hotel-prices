# Redundancy: Booking.com prices every day, and an alert if not

## Why

| Day | What went wrong |
|---|---|
| 11 Dec 2026 | A bug (a lock set at midnight) stopped the retries. Fixed in PR #1 |
| 14 Dec 2026 | Booking.com showed a robot check on both tries, from GitHub's servers |
| 15 Dec 2026 | GitHub never started the new workflow (created late on 14 Dec, schedule changed again on 15 Dec), so nothing ran and nothing reported |

The old workflows ran at least once every day from 10 Nov to 14 Dec, usually 6-9 hours late. GitHub's
schedule is reliable enough to be one layer, not the only one. A laptop or home device is not used
(`mac/hotel_site_check.py`, added 22 Dec 2026, is an optional extra: nothing here depends on it).

A Claude cloud task cannot start runs: its network blocks api.github.com (16 Dec: HTTP 415, then 403,
and GitHub showed the token as never used).

## The layers

| # | Layer | Covers | Where |
|---|---|---|---|
| 1 | GitHub schedule every hour at :17 | A dropped or late slot: 24 chances a day | `daily-prices.yml` |
| 2 | Retry queued after every robot check: waits three hours in the `retry-wait` environment (no runner time), then tries again | Retries lost when a scheduled slot is dropped | `daily-prices.yml` |
| 3 | Up to eight tries a day, three hours apart | A robot-check spell lasting into the afternoon | `booking_check.py` (`MAX_ATTEMPTS`, `MIN_GAP`) |
| 4 | Cloudflare Worker: hourly, starts a run when a try is due; at 06:25 UTC switches both workflows on first | GitHub's schedule failing entirely (15 Dec) | `ops/cloudflare-watchdog.js` |
| 5 | Google Hotels rescue when every Booking.com try is blocked | A day with no Booking.com answer still gets prices | `serpapi_check.py` |
| 6 | healthchecks.io verdict: from 13:00 UK each watchdog sends "priced" (all but 3 options from Booking.com: 30+ of 33) or "fail". healthchecks e-mails and notifies the phone on "fail", on recovery, and when no verdict arrives for a day | Silence: a day when nothing ran, so nothing reported | `watchdog.yml`, both outside watchdogs |
| 7 | GitHub failure e-mail for **every blocked try** (with the time the next try is due), when every try was blocked (even if Google Hotels filled the day), or when new code failed | Each failed run, as it happens | `daily-prices.yml` report job |
| 8 | Watchdog workflow, hourly at :47: starts the daily workflow when a try is due | The daily workflow's own schedule stopping | `watchdog.yml` |
| 9 | Google Apps Script: hourly, the same as layer 4 from another company, with its own token | Cloudflare down, or its token revoked | `ops/apps-script-watchdog.gs` |
| 10 | Last-good code: each run that asks Booking.com with passing tests tags `last-good`; if the tests fail or the script crashes, the run uses that version | A bug in new code (like 11 Dec) | `daily-prices.yml` |
| 11 | Health guard: the watchdog workflow switches the daily workflow on every hour; Cloudflare and Apps Script switch both on every morning | GitHub switching a schedule off (60 days without commits, or by mistake) | `watchdog.yml`, both outside watchdogs |
| 13 | healthchecks.io morning check "a Booking.com try happened today": from 06:00 UK each watchdog sends "tried" or "fail"; e-mail on "fail" or if no check arrives for a day | A day with no run at all, caught in the morning rather than at 13:00 | `watchdog.yml`, both outside watchdogs (`HC_TRY_PING_URL`) |
| 12 | Stale-data warning: the 07:00 Claude summary opens with a warning when today has no Booking.com prices; the dashboard shows a banner when its latest Booking.com prices are over a day old | Every automated alert missed | claude.ai task and dashboard |

Every trigger only *starts* the workflow. The workflow's own rules (eight tries, three hours apart, ask
only what is missing) decide whether Booking.com is asked, so extra starts never mean extra requests.

## What a bad day looks like

| Time (UK) | What happens |
|---|---|
| 00:17 | First try of the day (layer 1). Robot check: GitHub e-mails (layer 7) and a retry is queued (layer 2) |
| 01:17-02:50 | Hourly starts from layers 1, 4, 8 and 9 stop at once: last try under three hours ago |
| 03:17 | Second try, from whichever trigger comes first after the three hours |
| ... | Up to eight tries, three hours apart |
| 06:00 | No try has happened at all: healthchecks gets "fail" on the morning check and alerts (layer 13) |
| 13:00 | No Booking.com prices yet: healthchecks gets "fail" and alerts (layer 6) |
| Last try blocked | Google Hotels fills the day (layer 5); GitHub e-mails (layer 7) |
| A later try works | healthchecks gets "priced" and sends a recovery notice |

Booking.com is never asked more than eight times a day, and a blocked try stops at its first request.

## Setup outside the repo

GitHub tokens are pasted by Ashley only; they never go in the repo or a chat. The healthchecks ping URL only sends verdicts, so it is set like any other setting (repo secret `HC_PING_URL`, set 16 Dec 2026), but never committed.

| What | Steps |
|---|---|
| `retry-wait` environment | Repo → Settings → Environments → `retry-wait` → Wait timer **180** minutes, no reviewers, no branch rule |
| healthchecks.io | Checks "Japan prices: Booking.com priced today" (`HC_PING_URL`) and "Japan prices: a Booking.com try happened today" (`HC_TRY_PING_URL`): period 1 day, grace 2 hours each. Copy its ping URL into the repo secret `HC_PING_URL`, the Worker's `HC_PING_URL` and the script property `HC_PING_URL`. E-mail and phone (app or Pushover/ntfy) integrations on |
| Cloudflare Worker `jhp-watchdog` | Paste `ops/cloudflare-watchdog.js` into the Worker editor; Triggers → Cron: `25 6 * * *` and `50 * * * *`; secret `GITHUB_TOKEN` = token `jhp-dispatch-cloud-0625` (regenerated); secret `HC_PING_URL`. Check: open `/reach` (expect 401 with no token involved) and `/status` |
| Google Apps Script `jhp-watchdog` | New project at script.google.com; paste `ops/apps-script-watchdog.gs`; Project Settings → time zone Europe/London; script properties `GITHUB_TOKEN` = new token `jhp-dispatch-apps-script` (this repo, Actions read and write, expires 15 Sep 2027) and `HC_PING_URL`; run `reach` (expect 401), then `install` |
| Delete | The claude.ai task "Japan 2027 start GitHub price run (06:25)": it cannot reach GitHub |

## Checking it works

- `python3 booking_check.py --due` says what any watchdog would decide now.
- The Actions list shows who started each run (`schedule`, `retry`, `watchdog`, `cloudflare`, `apps-script`).
- healthchecks.io shows the last verdict and who sent it.
