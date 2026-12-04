#!/usr/bin/env bash
# Opens and merges one PR per TIBCO repo: wip -> main (merge commit).
# Usage: scratch/merge_main_prs.sh <pause_seconds> <short-name>...
#   e.g. scratch/merge_main_prs.sh 300 cloud scribe messaging
# Stops at the first repo whose PR is not mergeable or whose merge fails.
set -u
PAUSE="$1"; shift
export GH_TOKEN="$(gh auth token --user magrawal-tibco)"
LOG=/c/github/docushift-tool/reports/main-merge-$(date +%F).log
BODY='Merge wip into main: the content that is ready for production (readiness report 2026-12-01 Ready).

🤖 Generated with [Claude Code](https://claude.com/claude-code)'
n_total=$#
i=0
for short in "$@"; do
  i=$((i+1))
  repo="en-us-tib-${short}-userdocs"
  dir="/c/github/tibco-docs-aem/$repo"
  url_remote=$(git -C "$dir" remote get-url origin) || { echo "$(date +%T) $repo STOP no repo" | tee -a "$LOG"; exit 1; }
  slug=$(echo "$url_remote" | sed -E 's#.*github\.com[:/](.*)\.git#\1#')
  git -C "$dir" fetch -q origin || { echo "$(date +%T) $repo STOP fetch failed" | tee -a "$LOG"; exit 1; }
  pr_url=$(gh pr create -R "$slug" --base main --head wip \
      --title "Merge wip into main: $repo" --body "$BODY" 2>&1) || {
    echo "$(date +%T) $repo STOP pr create: $pr_url" | tee -a "$LOG"; exit 1; }
  num=${pr_url##*/}
  state=UNKNOWN
  for _ in $(seq 1 12); do
    state=$(gh pr view "$num" -R "$slug" --json mergeable -q .mergeable)
    [ "$state" = MERGEABLE ] || [ "$state" = CONFLICTING ] && break
    sleep 5
  done
  if [ "$state" != MERGEABLE ]; then
    echo "$(date +%T) $repo STOP PR #$num mergeable=$state $pr_url" | tee -a "$LOG"; exit 1
  fi
  if ! out=$(gh pr merge "$num" -R "$slug" --merge 2>&1); then
    echo "$(date +%T) $repo STOP merge failed PR #$num: $out" | tee -a "$LOG"; exit 1
  fi
  sha=$(gh pr view "$num" -R "$slug" --json mergeCommit -q .mergeCommit.oid)
  echo "$(date +%T) $repo merged PR #$num $pr_url merge=${sha:0:7}" | tee -a "$LOG"
  if [ "$i" -lt "$n_total" ] && [ "$PAUSE" -gt 0 ]; then sleep "$PAUSE"; fi
done
echo "$(date +%T) done" | tee -a "$LOG"
