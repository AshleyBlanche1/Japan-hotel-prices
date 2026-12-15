#!/usr/bin/env bash
# Start today's price check on GitHub now, wait for it to finish, then pull the results.
#
# GitHub starts scheduled runs many hours late, so whatever reads the prices at 07:00 UK should
# run this first (about 06:30). A run started this way begins within seconds and takes 5-7
# minutes. If Booking.com shows a robot check, the scheduled runs try again at least three hours
# later (up to five attempts a day), and Google Hotels fills the day in if every attempt is blocked.
#
# Needs the GitHub CLI, logged in (gh auth login). Extra arguments go to "gh workflow run":
#   ./run_daily.sh                     the normal daily run
#   ./run_daily.sh -f force=true       ask Booking.com now, even within three hours of the last attempt
#                                      or with today's five attempts used up
#   ./run_daily.sh -f serpapi=true     also check SerpApi today (21 of the 250 free monthly searches)
#   ./run_daily.sh --local             run the Booking.com check on this computer instead, over your
#                                      home connection, then commit and push: the fallback for a day
#                                      GitHub's network stays blocked (the failure e-mail says so).
#                                      Needs this folder on main with no uncommitted changes.
# Exit status is 0 if the run passed, non-zero if it failed (its summary page says why).
set -euo pipefail

REPO="AshleyBlanche1/Japan-hotel-prices"
WORKFLOW="daily-prices.yml"
cd "$(dirname "$0")"

summary() {
  python3 - <<'EOF'
import json
d = json.load(open("data/booking_latest.json"))
priced = sum(r["status"] in ("ok", "non-refundable only") for r in d["results"])
print(f"Booking.com {d['date']}: {priced} of {len(d['results'])} priced "
      f"(attempt {d.get('attempts', '?')} today, runner {d.get('runner', '?')})")
EOF
}

if [ "${1:-}" = "--local" ]; then
  if [ "$(git rev-parse --abbrev-ref HEAD)" != "main" ]; then
    echo "Switch to main first: git checkout main" >&2; exit 1
  fi
  if ! git diff --quiet || ! git diff --cached --quiet; then
    echo "Commit or stash your changes first; this commits only the price files." >&2; exit 1
  fi
  git pull --ff-only --quiet origin main
  python3 tests/test_booking.py > /dev/null
  # --force: you are choosing to ask now, whatever today's attempt count or spacing says
  python3 -u booking_check.py --write --force
  git add data/booking_latest.json data/booking_prices.jsonl data/booking_requests.jsonl data/booking_hotel_ids.json
  if git diff --cached --quiet; then
    echo "Nothing new to commit."
  else
    git commit --quiet -m "Booking.com prices $(TZ=Europe/London date +%F) (home)"
    if ! git pull --rebase --quiet origin main; then
      git rebase --abort
      echo "A GitHub run saved prices at the same time; nothing was pushed. Run 'git reset --hard origin/main' and try again." >&2
      exit 1
    fi
    git push --quiet origin main
    echo "Pushed. The hourly cloud sync copies these prices to the dashboard within the hour."
  fi
  summary
  exit 0
fi

latest() {
  gh run list -R "$REPO" -w "$WORKFLOW" -e workflow_dispatch -L 1 --json databaseId -q '.[0].databaseId // 0'
}

before=$(latest)
gh workflow run "$WORKFLOW" -R "$REPO" --ref main -f source=mac "$@"
run_id=$before
for _ in $(seq 30); do  # the new run takes a few seconds to appear
  sleep 2
  run_id=$(latest)
  [ "$run_id" != "$before" ] && break
done
if [ "$run_id" = "$before" ]; then
  echo "The run did not appear within a minute; see https://github.com/$REPO/actions" >&2
  exit 1
fi

echo "Started https://github.com/$REPO/actions/runs/$run_id"
status=0
gh run watch "$run_id" -R "$REPO" --interval 30 --exit-status > /dev/null || status=$?
git pull --ff-only --quiet origin main || echo "Could not pull the results; run 'git pull' by hand." >&2
summary
exit $status
