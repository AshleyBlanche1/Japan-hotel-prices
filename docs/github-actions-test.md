# Booking.com check from GitHub Actions: test results

Can `booking_check.py` read Booking.com prices from GitHub's network, with the Mac closed?
Workflow: `.github/workflows/booking-test.yml` (manual only). Each run's full log and JSON are saved as an artifact
(`booking-test-<run>-<attempt>`), and a results table is on the run's summary page.

Same request as from the Mac: plain Python `requests`, honest User-Agent, no cookies,
sequential, 5–10 s apart. See `docs/booking-endpoints.md`.

## Status (13 Nov 2026): works from GitHub; daily workflow live

**Outcome so far: works from GitHub.** Both GitHub runs got HTTP 200 JSON for every request,
with no challenge, no 202/403/429, no `x-amzn-waf-action` header and no non-JSON body.
Ashley chose to go live after these runs rather than wait for two more test runs, so the
daily workflow is running; its first scheduled runs serve as the remaining evidence.

## Runs

| Run (UTC start) | Trigger | Options | Requests | Priced | Non-200 / challenge | CloudFront POP | Run |
|---|---|---|---|---|---|---|---|
| 2026-11-13 22:35 | manual | 3 test | 4 | 3 / 3 | none | PHX52 (Phoenix) | [43520554187](https://github.com/AshleyBlanche1/Japan-hotel-prices/actions/runs/43520554187) |
| 2026-11-13 22:36 | manual | 21 | 26 | **19 / 21** | none | SFO5 (San Francisco) | [43520706155](https://github.com/AshleyBlanche1/Japan-hotel-prices/actions/runs/43520706155) |

Every response had `server: istio-envoy`, `via: … cloudfront.net (CloudFront)` and the same
five set-cookie names as from the Mac (`bkng`, `bkng_sso_auth`, `pcm_consent`,
`persisted_currency`, `persisted_lang`). The script refuses all cookies, so none were sent back.

### Unpriced options in the 22:36 run

| Option | GitHub | Mac | Notes |
|---|---|---|---|
| tokyo-1-1-hotel-tokyo (8–12 Aug) | sold out | sold out | Genuine: the website says "We have no availability on our site for this property" for these dates. |
| tokyo-2-jw-marriott-hotel-tokyo (19–21 Aug) | sold out | **£932.00**, free cancellation (Mac, 22:41, a few minutes later) | GitHub's runners are in the US; Booking.com may offer a different inventory to US visitors, or this was a momentary gap. Watch the daily runs; if it repeats, a manual test run with "all" ticked logs the full response bodies. |

## Same-hour comparison with the Mac

GitHub run 22:35–22:36 UTC; Mac run 22:37 UTC (same script, `--hotels 3`).

| Option | GitHub price_gbp / price_any_gbp | Mac price_gbp / price_any_gbp | Room (both) | Match |
|---|---|---|---|---|
| tokyo-1-jw-marriott-hotel-tokyo | £1,804.24 / £1,804.24 | £1,804.24 / £1,804.24 | Urban Deluxe Twin | exact |
| osaka-the-osaka-station-hotel | £1,391.77 / £1,391.77 | £1,391.77 / £1,391.77 | Scenic Allure King Room | exact |
| kyoto-hilton-kyoto | £509.88 / £423.21 | £509.88 / £423.21 | Family Twin Room | exact |

The 21-option GitHub run (22:36) against the Mac's last full run (21:56, 40 minutes earlier,
so not the same hour):

- **Prices identical for 15 of the 19 options GitHub priced.** Two of those (RIHGA Royal
  Osaka, Dusit Thani Kyoto) named a different room at the same price.
- **4 prices differed**, and 3 of them equal a price the Mac itself returned in an earlier
  run that day: Grand Prince Shin Takanawa 8–12 Aug £937.67 (Mac runs: £937.67 and £887.87),
  The Thousand Kyoto £437.53 (Mac: £437.53 and £490.03/£458.35), Grand Prince Takanawa
  £611.29 (Mac: £611.29 and £578.99). Celestine Kyoto Gion £531.76 had not been seen on the
  Mac (£492.37 in every Mac run).
- Prices moved between Mac runs in the same way, so these look like Booking.com's offer
  changing over time rather than a GitHub/Mac difference; the same-hour comparison above
  shows no difference at all.

## Decision (Task 3)

**Works from GitHub: daily workflow live** (Ashley's decision on 13 Nov, after the runs above,
instead of waiting for three 21-option test runs).

`.github/workflows/booking-daily.yml` runs at 05:30 UTC every day (and on demand), writes
`data/booking_latest.json` and commits it as `Booking.com prices YYYY-MM-DD`. The run is
marked **failed**, which makes GitHub send a failed-run notice, when:

- Booking.com still shows a robot check after that run's attempts (HTTP 202, `x-amzn-waf-action`, or a challenge page; see the retry rules below);
- any option has an `error: ...` status (for example a timeout after the one retry);
- fewer than 18 of 21 options are priced;
- the file is not dated today or does not have 21 results;
- the script crashes or the push is rejected.

`sold out` and `non-refundable only` are not errors. The file is committed before the check,
so a bad day is still visible in the data. Each run's summary page shows the 21-row table.

## 15 Nov 2026: first robot check from GitHub, and retries added

| Run (UTC) | Trigger | Requests | Result | Response |
|---|---|---|---|---|
| 2026-11-15 13:54 | manual, `booking-daily.yml` | 1 | **robot check**, 0 of 21 priced | HTTP 202, empty body, `server: CloudFront`, `x-amzn-waf-action: challenge`, POP IAD61 (Virginia) |
| 2026-11-15, shortly after | Mac, 1 option | 1 | priced (JW Marriott £1,806.90) | HTTP 200 JSON, `server: istio-envoy` |
| 2026-11-15 15:00 | manual, `booking-test.yml`, 3 options | 4 | 3 of 3 priced | HTTP 200 JSON, same POP IAD61 |

The challenge came from the CloudFront edge (AWS WAF), not Booking's own servers. The same
edge location let a different GitHub server through an hour later, and the Mac was never
challenged, so this looks like the reputation of that one runner's address (AWS WAF has
managed rules aimed at cloud-hosting addresses), not a new rule for everyone. Other projects
report the same 202 + `x-amzn-waf-action: challenge` from GitHub-hosted runners against other
AWS WAF-protected sites. GitHub runs so far: 5 of 6 succeeded.

Also observed: GitHub starts the scheduled runs very late. The SerpApi run set for 06:23 UTC
started between 13:21 and 16:41 UTC on each of 7–14 Nov; GitHub does not guarantee start times
for scheduled workflows.

**Retries (Ashley's decision, 15 Nov), at most three attempts a day:**

1. Morning run (05:30 UTC schedule).
2. If that is challenged: wait five minutes, then one second attempt on a fresh GitHub server,
   asking only about the options not yet priced (`--retry-robot-check`).
3. Evening run (17:30 UTC schedule, `--evening`): does nothing if today's file has no robot
   check or error; otherwise one more attempt for those options, or a full run if there is no
   file for today. No five-minute retry in the evening.

After that, nothing more is asked until the next day. Each run ends with one pass/fail result
(the `report` job), so each run sends one notification.

## 14 Dec 2026: one workflow, started on demand

After a month of runs (13 Nov – 14 Dec):

- **GitHub started the scheduled runs hours late.** 05:30 UTC runs committed between 13:30 and
  21:00 UTC, so the 07:00 UK read nearly always got the previous day's prices. Now
  `run_daily.sh` starts the run by hand just before the read; the schedules stay as a fallback.
- **Evening runs that started after midnight lost whole days.** A 17:30 run that GitHub started
  after midnight became the next day's first attempt. On 11 and 14 Dec it hit a robot check,
  and the old "not asking again until tomorrow" rule then blocked every later run that day,
  including the five-minute retry. Now every run does whatever today still needs, whatever
  started it, up to three attempts a day (a counter in the file); `force` ignores the limit.
- **Bright Data never returned a price** in 42 daily runs (no offers found, or 45 s timeouts).
  Removed.
- **Dusit Thani Kyoto was missing from Booking's search for 15 days** (18 Nov – 2 Dec). Each day
  that failed the run and sent a notice. The status is now `not listed in search results`, a
  warning. Errors only fail the run on their first day (`unpriced_since` in the file).
- Booking.com prices now also go to `data/booking_prices.jsonl` (backfilled from git history);
  runs that asked nothing no longer commit; `daily.yml` and `booking-daily.yml` merged into
  `daily-prices.yml`; the unused HTML scraper removed; one `hotels.json` for both checks.

Robot checks so far: on the first attempt on 4 of 32 days (15 Nov, 4 Dec, 11 Dec, 14 Dec).
15 Nov and 4 Dec recovered the same day; 11 and 14 Dec were the after-midnight case above.

## 15 Dec 2026: retries hours apart, Google Hotels as the rescue

- **Batching tried and ruled out.** Booking.com accepts several searches as GraphQL aliases in
  one request (HTTP 200) but answers every one with the first search's results; a list of
  operations in one request gets HTTP 400. So the check stays at one request per hotel (plus one
  for the free-cancellation rate when the cheapest is non-refundable), 5-10 s apart.
- **The five-minute retry is gone.** Robot checks come in spells, so a retry minutes later
  usually met the same one. Attempts are now at least three hours apart (`MIN_GAP` in
  `booking_check.py`), still at most three a day. The schedule has five slots a day (05:30,
  09:30, 13:30, 17:30, 21:30 UTC); GitHub starting them late does not matter for retries, and a
  slot with nothing to do finishes in seconds without a commit.
- **Google Hotels rescues a blocked day.** If all three attempts end in a robot check, the same
  run checks SerpApi for all 21 options (`reason` in `serpapi_latest.json`). Routine SerpApi
  checks moved from every third to every fourth day to leave searches for three rescue days a
  month inside the free 250.
- **Failure notices only for a lost or broken day**: blocked all day and the rescue priced fewer
  than 18, fewer than 18 priced for another reason, an error on its first day, a stale file or a
  crash. A robot check with attempts left and a rescued day are warnings.

Why not more: on 30 of 32 days GitHub priced every hotel Booking.com listed, and a hotel's price
moves a median 0.3% a day (586 day-to-day changes; 9 in 10 under 3.7%), so a missed day hides
little. Anything needing a home device or another service would add more than it saves.
- **A hotel dropping out of Booking.com's search e-mails once.** `not listed in search results`
  now fails the run on its first day, like an error, then stays a warning while it lasts, so a
  real removal is noticed without the daily notices of 18 Nov – 2 Dec.
- **Google Hotels counts four days from the last check**, not calendar days. The 07:00 cloud task
  only reads `serpapi_latest.json`, so a routine check the morning after a rescue would have
  overwritten the rescue before it was saved to the dashboard.

## 15 Dec 2026: getting Booking.com's own prices as close to every day as possible

| Change | Why |
|---|---|
| Five attempts a day, at least three hours apart (was three) | Blocks come in spells (14 Dec stayed blocked 16 hours); more, wider-spread attempts reach past one |
| Schedule slots every four hours round the clock (01:30, 05:30 ... 21:30 UTC) | Attempts land at different times of day; a slot with nothing to do finishes in seconds |
| Requests 10-20 s apart (was 5-10 s) | A lighter caller; a run takes about 5-7 minutes. The free-cancellation lookup was already only made when the cheapest rate is non-refundable |
| Attempt log `data/booking_requests.jsonl` and `--block-report` | Each attempt's outcome, which request was challenged, HTTP status, WAF action and CloudFront location, to tune timing from evidence |
| `./run_daily.sh --local` | One command to run the check over the home connection and push, for a day GitHub's network stays blocked |
| Run started from a Claude cloud task (needs a fine-grained token) | So the attempts happen even if GitHub's scheduler is late or skips; see README |

Estimated from 32 days (88% priced first time, about two in three retries succeeding): about 99% of
days get Booking.com's own prices automatically, and the home command covers the rest.

## 19 Dec 2026: report job cancelled by a stalled download

The 00:22 run (started by the Apps Script watchdog) priced 21 of 21 and committed them, but its `report` job was
cancelled: `actions/checkout` hung fetching from GitHub (a `git-remote-https` process stuck) until the job's
5-minute limit. No report ran for that run, and GitHub sends no e-mail for a cancelled run.

| Change | Why |
|---|---|
| The report's download has 2 minutes per try, with a second try if the first stalls; job limit 8 minutes | A stalled download no longer uses up the whole job, so the report still runs. Two failed tries fail the run, so GitHub e-mails |
| `actions/checkout`, `setup-python` and `upload-artifact` moved to v7 | GitHub warned that v4/v5 run on Node.js 20, which it is retiring; v7 runs on Node.js 24. Checked: no v5-v7 breaking change affects these workflows (Python 3.12 still supported, `git push` still works with checkout's credentials, the removed `pip-install` input was never used) |

## 21 Dec 2026: 12 more hotel options from the spreadsheet (21 → 33)

The dashboard started listing every hotel in the Japan 2027 spreadsheet. Twelve of them were not
in `hotels.json`, so they showed "Not tracked". They are now added, Booking.com only.

| Decision | Why |
|---|---|
| One run for all 33, the new 12 at the end | Every robot check from GitHub so far came on request 1 (15 Nov, 16 Dec, 17 Dec), never part-way through a run, so the run's length is not what triggers it. At the end, a block part-way through would never cost one of the original 21; unpriced options are retried 3 hours later |
| 6 of the 12 reuse a Booking.com slug already in use for the other stay | Their hotel ids are cached in `data/booking_hotel_ids.json`: no lookup, no new failure point |
| 4 new slugs found by web search, not by opening Booking.com | `grand-hyatt-tokyo`, `the-strings-tokyo` (Booking.com's page for InterContinental Tokyo Shinagawa keeps its old name), `hilton-tokyo-odaiba`, `intercontinental-osaka`. A wrong slug fails only that option, and the report e-mails it on its first day |
| No Google Hotels for the new 12 (no `google_name`) | 33 options would need about 363 SerpApi searches a month (8 routine checks + 3 rescue days), over the free 250 |
| Report job and watchdog count `hotels.json` | The report failed any day without exactly 21 results. Both now allow up to 3 unpriced, as before (18 of 21 → 30 of 33) |

A run grows from about 28 requests (about 7 minutes) to about 44 (about 11 minutes); the check job's limit is 25.
The first run after the merge asks only the 12 new options, keeping the day's 21 prices.
Correction, the same day: both outside watchdogs (Cloudflare and Apps Script, deployed by hand) had 21 written in. On the merge day they saw the 21-row file as complete, so they would not start the run for the 12 new options (the next day was unaffected: no file yet means a try is due). They now read the number of options from `hotels.json` on main each hour (33 if that read fails) and judge a good day as all but 3 priced, so adding a hotel no longer needs them re-pasted. Ashley re-pastes them once for this change.

## 24 Dec 2026: yen, discounts and one particular room

- The search reply can also give the price in the hotel's own currency (`displayPrice.amountPerStayHotelCurr`), the price before discounts (`priceBeforeDiscount`) and each discount (`discounts`). Same request, no extra calls. An unknown field makes Booking.com refuse the whole request (HTTP 200 with a GraphQL error), hence the fallback to the plain request.
- `selected_currency=JPY` in the address also gives yen, but then not pounds.
- "Genius discount" is in the signed-out price; the website shows it as "Sign in for this members-only price".
- The search returns one rate per hotel, the cheapest. The website's price filter (`price=JPY-<yen a night>-max-1`) set just above that rate returns the next one up. That is how `booked_room_check.py` reaches a dearer room.
- `blockId.mealPlanId` at the Royal Park Iconic: 2 = room only, 1 = breakfast. Other hotels use other numbers (Dusit Thani: 42), so it is set per room in `booked_rooms.json`.
