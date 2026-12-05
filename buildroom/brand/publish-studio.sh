#!/usr/bin/env bash
# Publish AI Momentum Studio: build it from the Build Room source, refuse if anything leaked,
# and put the result on the branch the Studio service on Railway deploys from.
#
#   bash buildroom/brand/publish-studio.sh            # build, check, commit to studio-release, push
#   bash buildroom/brand/publish-studio.sh --no-push  # everything except the push
#
# The Studio output is a complete tree with its own railway.json, .dockerignore and Dockerfile
# (studio/connector/Dockerfile), so Railway builds it exactly as it builds Build Room from main.
# The branch holds generated files only. Never edit it by hand: change the Build Room source or
# brand/studio.json and publish again.
set -euo pipefail
cd "$(dirname "$0")/../.."
BRANCH="studio-release"
SRC="$(git rev-parse --short HEAD)"
if [ -n "$(git status --porcelain)" ]; then echo "ERROR: commit or stash your changes first, so the release matches a commit." >&2; exit 1; fi
OUT="$(mktemp -d)"; WT="$(mktemp -d)"
trap 'git worktree remove --force "$WT" 2>/dev/null || true; rm -rf "$OUT" "$WT"' EXIT
python3 buildroom/build-brand.py --check --out "$OUT/tree"
find buildroom -name __pycache__ -type d -prune -exec rm -rf {} +
git fetch -q origin "$BRANCH" 2>/dev/null || true
if git rev-parse -q --verify "origin/$BRANCH" >/dev/null; then
  git worktree add -q --detach "$WT" "origin/$BRANCH"
else
  git worktree add -q --detach "$WT" HEAD
  git -C "$WT" checkout -q --orphan "$BRANCH"
fi
git -C "$WT" rm -rq --ignore-unmatch . >/dev/null 2>&1 || true
find "$WT" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
cp -R "$OUT/tree/." "$WT/"
# Railway redeploys only when a watched path changes (studio/connector, studio/skills). A release that
# changes something else, such as .dockerignore, must still deploy, so each one carries its source commit here.
echo "$SRC" > "$WT/studio/connector/RELEASE"
git -C "$WT" add -A
if git -C "$WT" diff --cached --quiet; then echo "Studio is already up to date with $SRC."; exit 0; fi
git -C "$WT" commit -q -m "AI Momentum Studio, built from $SRC"
echo "built Studio from $SRC: $(git -C "$WT" rev-parse --short HEAD)"
if [ "${1:-}" = "--no-push" ]; then echo "not pushed (--no-push)"; exit 0; fi
git -C "$WT" push -q origin "HEAD:refs/heads/$BRANCH"
echo "pushed to $BRANCH. Railway deploys the Studio service from it."
