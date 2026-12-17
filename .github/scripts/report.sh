#!/usr/bin/env bash
# One issue when the daily build has failed three days in a row, closed by the next good run.
# Needs RESULT (success or anything else), GH_TOKEN, and GitHub's own GITHUB_* variables.
set -euo pipefail
export GH_REPO=$GITHUB_REPOSITORY
TITLE="Daily build keeps failing"
run_url="$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID"

issue=$(gh issue list --state open --limit 100 --app github-actions --json number,title \
  --jq "map(select(.title == \"$TITLE\"))[0].number // empty")

if [ "$RESULT" = success ]; then
  if [ -n "$issue" ]; then gh issue close "$issue" --comment "Fixed: $run_url"; fi
  exit 0
fi
if [ -n "$issue" ]; then exit 0; fi # already reported

# This run is still going, so the two before it are the newest completed ones
failed_before=$(gh run list --workflow build.yml --event schedule --status completed --limit 2 --json conclusion \
  --jq 'map(select(.conclusion == "failure" or .conclusion == "cancelled" or .conclusion == "timed_out")) | length')
if [ "$failed_before" -lt 2 ]; then exit 0; fi

failed_jobs=$(gh run view "$GITHUB_RUN_ID" --json jobs \
  --jq '.jobs[] | select(.conclusion == "failure" or .conclusion == "cancelled" or .conclusion == "timed_out") | "- [\(.name)](\(.url))"')
gh issue create --title "$TITLE" --body "Three daily runs in a row have failed. Failed in [the latest one]($run_url):

$failed_jobs

Files already published stay as they are. This issue closes itself after a good run."
