#!/usr/bin/env bash
# AI Momentum Studio — optional global install for Claude Code and Codex (Mac / Linux).
# Copies the skills in ./skills into ~/.claude/skills and ~/.codex/skills so they work in every project.
# Safe to re-run: replaces only folders named studio-*. Touches nothing else.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$HERE/skills"
[ -d "$SRC" ] || { echo "No skills/ folder next to this script. Unzip AI_Momentum_Studio.zip fully first."; exit 1; }

for TARGET in "$HOME/.claude/skills" "$HOME/.codex/skills"; do
  mkdir -p "$TARGET"
  n=0
  for d in "$SRC"/studio-*/; do
    name="$(basename "$d")"
    rm -rf "${TARGET:?}/${name:?}"
    cp -R "$d" "$TARGET/$name"
    n=$((n+1))
  done
  echo "Installed $n AI Momentum Studio skills into $TARGET"
done

echo
echo "Done. Open Claude Code or Codex in this folder and say: I'm new to AI Momentum Studio — set me up."
echo "Always start AI Momentum Studio builds in this folder, so they find your Studio File."
echo "Your Studio File stays in this folder: $HERE/STUDIO_FILE.md"
