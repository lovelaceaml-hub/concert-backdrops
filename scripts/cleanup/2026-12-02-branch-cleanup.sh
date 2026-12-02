#!/usr/bin/env bash
# Repository cleanup asked for by Anthony on 2026-12-02:
# "Make sure all the commits and everything that we've done is pushed, merged, or deleted so that we can clean up the repository."
#
# Keeps: main, claude/stoic-brahmagupta-y90ho2 and the nine claude/sNN-rich-v2 branches (work in progress).
# Merged list: branches whose changes are already in main. They are deleted.
# Archive list: unfinished or superseded work. Each tip is saved as tag archive/<branch> first, then the branch is deleted.
# Deleting a branch closes its open pull request automatically. Nothing is lost: restore with
#   git push origin refs/tags/archive/<branch>:refs/heads/<branch>
#
# Safety: a branch is skipped if its tip moved since the list was made (someone pushed to it).
# Run from a clean clone of lovelaceaml-hub/concert-backdrops:  bash scripts/cleanup/2026-12-02-branch-cleanup.sh
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
DIR=scripts/cleanup
git fetch --prune --tags origin
skip=0; archived=0; deleted=0
check() { local b=$1 sha=$2; local now; now=$(git rev-parse -q --verify "refs/remotes/origin/$b" || true)
  if [ -z "$now" ]; then echo "gone already: $b"; return 1; fi
  if [ "$now" != "$sha" ]; then echo "SKIP (moved since the list was made): $b"; skip=$((skip+1)); return 1; fi; }
# GitHub deletes the branch only if it still points at the listed commit (server-side lease).
delete_exact() { local b=$1 sha=$2
  if git push --force-with-lease="refs/heads/$b:$sha" origin ":refs/heads/$b"; then deleted=$((deleted+1))
  else echo "SKIP (branch changed on GitHub, kept): $b"; skip=$((skip+1)); fi; }
while read -r b sha; do
  [ -n "$b" ] || continue; check "$b" "$sha" || continue
  if ! git push origin "$sha:refs/tags/archive/$b"; then echo "SKIP (archive tag push failed, branch kept): $b"; skip=$((skip+1)); continue; fi
  tagsha=$(git ls-remote origin "refs/tags/archive/$b" | cut -f1)
  if [ "$tagsha" != "$sha" ]; then echo "SKIP (archive tag not confirmed on GitHub, branch kept): $b"; skip=$((skip+1)); continue; fi
  archived=$((archived+1))
  delete_exact "$b" "$sha"
done < "$DIR/2026-12-02-archive.txt"
while read -r b sha; do
  [ -n "$b" ] || continue; check "$b" "$sha" || continue
  delete_exact "$b" "$sha"
done < "$DIR/2026-12-02-merged.txt"
echo "archive tags made: $archived, branches deleted: $deleted, skipped (moved, changed, or archive failed): $skip"
git fetch --prune origin && echo "remaining branches:" && git branch -r | grep -v HEAD
