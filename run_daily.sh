#!/usr/bin/env bash
# Start today's price check on GitHub now, wait for it to finish, then pull the results.
#
# GitHub starts scheduled runs many hours late, so whatever reads the prices at 07:00 UK should
# run this first (about 06:30). A run started this way begins within seconds and takes 3-5
# minutes. If Booking.com shows a robot check, the scheduled runs try again at least three hours
# later, and Google Hotels fills the day in if all three attempts are blocked.
#
# Needs the GitHub CLI, logged in (gh auth login). Extra arguments go to "gh workflow run":
#   ./run_daily.sh                     the normal daily run
#   ./run_daily.sh -f force=true       ask Booking.com now, even within three hours of the last attempt
#                                      or with today's three attempts used up
#   ./run_daily.sh -f serpapi=true     also check SerpApi today (21 of the 250 free monthly searches)
# Exit status is 0 if the run passed, non-zero if it failed (its summary page says why).
set -euo pipefail

REPO="AshleyBlanche1/Japan-hotel-prices"
WORKFLOW="daily-prices.yml"
cd "$(dirname "$0")"

latest() {
  gh run list -R "$REPO" -w "$WORKFLOW" -e workflow_dispatch -L 1 --json databaseId -q '.[0].databaseId // 0'
}

before=$(latest)
gh workflow run "$WORKFLOW" -R "$REPO" --ref main "$@"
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
python3 - <<'EOF'
import json
d = json.load(open("data/booking_latest.json"))
priced = sum(r["status"] in ("ok", "non-refundable only") for r in d["results"])
print(f"Booking.com {d['date']}: {priced} of {len(d['results'])} priced (attempt {d.get('attempts', '?')} today)")
EOF
exit $status
