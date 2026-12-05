#!/usr/bin/env bash
# Build the drag-and-drop install folder for Claude Code AND Codex.
# Usage: bash build-universal-bundle.sh   (emits dist/AI_Momentum_Studio.zip)
#
# Layout of the zip (one top-level folder, AI_Momentum_Studio/):
#   START-HERE.md                  install steps for every tool
#   CLAUDE.md / AGENTS.md          project instructions (Claude Code reads CLAUDE.md, Codex reads AGENTS.md)
#   .claude/skills/<skill>/        project-scoped skills for Claude Code   (auto-discovered)
#   .codex/skills/<skill>/         project-scoped skills for Codex         (auto-discovered)
#   skills/<skill>/                the same skills, visible; install.sh copies these globally
#   install.sh / install.ps1       optional: copy skills into ~/.claude/skills and ~/.codex/skills
#   update.sh / update.ps1         update an existing AI Momentum Studio folder; never touches the Studio File
#   tools/*.html                   Rent Calculator, Brainstorm Board, Studio File Viewer, Quick Start
#   templates/STUDIO_FILE_TEMPLATE.md  the blank Studio File. The zip never carries
#                                  STUDIO_FILE.md itself, so unzipping a release over a
#                                  builder's folder can never replace their filled-in file.
set -euo pipefail
cd "$(dirname "$0")"

bash build-skills.sh dist >/dev/null

STAGE_ROOT="dist/.universal-stage"
STAGE="$STAGE_ROOT/AI_Momentum_Studio"
rm -rf "./${STAGE_ROOT:?}"; mkdir -p "$STAGE"

# skills: visible copy + the two auto-discovered locations
mkdir -p "$STAGE/skills" "$STAGE/.claude/skills" "$STAGE/.codex/skills"
for d in skills/*/; do
  name="$(basename "$d")"
  cp -R "$d" "$STAGE/skills/$name"
done
cp -R "$STAGE/skills/." "$STAGE/.claude/skills/"
cp -R "$STAGE/skills/." "$STAGE/.codex/skills/"


# tools
mkdir -p "$STAGE/tools"
cp rollout/Rent_Calculator.html rollout/Brainstorm_Board.html rollout/Business_File_Viewer.html rollout/AI_Momentum_Studio_Quick_Start.html "$STAGE/tools/"

# builder file + docs
mkdir -p "$STAGE/templates"
cp templates/STUDIO_FILE.md "$STAGE/templates/STUDIO_FILE_TEMPLATE.md"
cp rollout/universal/START-HERE.md "$STAGE/"
cp rollout/universal/CLAUDE.md "$STAGE/CLAUDE.md"
cp rollout/universal/CLAUDE.md "$STAGE/AGENTS.md"
cp rollout/universal/install.sh rollout/universal/install.ps1 rollout/universal/update.sh rollout/universal/update.ps1 "$STAGE/"
chmod +x "$STAGE/install.sh" "$STAGE/update.sh"
# Safety: the builder's own file must never be in a release.
if [ -e "$STAGE/STUDIO_FILE.md" ]; then echo "ERROR: STUDIO_FILE.md must not be in the zip" >&2; exit 1; fi

OUT="dist/AI_Momentum_Studio.zip"
rm -f "$OUT"
(cd "$STAGE_ROOT" && zip -qr "../$(basename "$OUT")" AI_Momentum_Studio)
rm -rf "./${STAGE_ROOT:?}"
echo "built $OUT ($(du -h "$OUT" | cut -f1))"
unzip -l "$OUT" | awk 'NR>3 && NF==4 {print $4}' | grep -v '/$' | sed 's|^AI_Momentum_Studio/||' | grep -v '^\.claude/\|^\.codex/\|^skills/' | sort
