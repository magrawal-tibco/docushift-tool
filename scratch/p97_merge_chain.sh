#!/usr/bin/env bash
# Phase 97 overnight chain (user handed over merges for the night of 3-4 Dec).
# Usage: scratch/p97_merge_chain.sh <pause_s> <first-pr-to-merge|-> [<sha>:<title-lang>:<warn-before>:<warn-after> ...]
# Merges the given open PR, then for each unit: push sha alone, open PR, wait mergeable, merge, pause.
set -u
PAUSE="$1"; FIRST="$2"; shift 2
REPO=csg-engops-product-docs/${P97_REPO:-loc-ibi-webfocus-userdocs}
DIR=/c/github/ibi-docs-aem/${P97_REPO:-loc-ibi-webfocus-userdocs}
LOG=/c/github/docushift-tool/reports/p97-overnight-$(date +%F).log
export GH_TOKEN="$(gh auth token --user Mayur-Agrawal_citrix)"
say() { echo "$(date '+%F %T') $*" | tee -a "$LOG"; }

merge_pr() {
  local num="$1" state=UNKNOWN
  for _ in $(seq 1 60); do
    state=$(gh pr view "$num" -R "$REPO" --json state,mergeable -q '.state+":"+.mergeable')
    case "$state" in MERGED:*) say "PR #$num already merged"; return 0;;
      OPEN:MERGEABLE|OPEN:CONFLICTING|CLOSED:*) break;; esac
    sleep 10
  done
  [ "$state" = OPEN:MERGEABLE ] || { say "STOP PR #$num state=$state"; return 1; }
  out=$(gh pr merge "$num" -R "$REPO" --merge 2>&1) || { say "STOP merge PR #$num failed: $out"; return 1; }
  say "merged PR #$num merge=$(gh pr view "$num" -R "$REPO" --json mergeCommit -q .mergeCommit.oid | cut -c1-9)"
}

if [ "$FIRST" != "-" ]; then merge_pr "$FIRST" || exit 1; fi
for unit in "$@"; do
  IFS=: read -r sha lang wb wa <<<"$unit"
  [ "$PAUSE" -gt 0 ] && { say "pause ${PAUSE}s before $lang"; sleep "$PAUSE"; }
  git -C "$DIR" fetch -q origin || { say "STOP fetch"; exit 1; }
  git -C "$DIR" merge-base --is-ancestor origin/content-fix "$sha" || { say "STOP $sha not ahead of origin/content-fix"; exit 1; }
  git -C "$DIR" -c credential.helper= -c "credential.helper=!gh auth git-credential" push -q origin "$sha:refs/heads/content-fix" 2>>"$LOG" \
    || { say "STOP push $sha"; exit 1; }
  title=$(git -C "$DIR" log -1 --format=%s "$sha")
  ver=$(echo "$title" | grep -o '9\.[0-9]\.[0-9]*')
  body="$lang $ver pages moved to the English folder names and links (Phase 97, DOCOPS-414). Validate: 0 errors, warnings $wb to $wa. List of old pages to unpublish is kept with the tool reports.

🤖 Generated with [Claude Code](https://claude.com/claude-code)"
  url=$(gh pr create -R "$REPO" --base wip --head content-fix --title "$title" --body "$body" 2>&1) \
    || { say "STOP pr create $sha: $url"; exit 1; }
  say "pushed ${sha:0:9} opened $url"
  merge_pr "${url##*/}" || exit 1
done
say "chain done"
