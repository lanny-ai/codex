# Continue my work

Use the member's language. Keep this in the business folder. No account, hosted dashboard, automatic tracking or scheduled messaging is involved. Never use the connector to transmit local state. If the member declines a bookmark, the folder is unavailable, or the session is a demo, do not create files. Respect VAULT.md, especially excluded paths. Never look through notes for a bookmark.

## Returning

1. Check for the member’s existing Business File according to the shared protocol. If missing, locate the current copy with them. Do not start another file on a returning visit. Check the Business File, last §8 row and local bookmark. If the active project has a Continuity bookmark or Command Day commitment, reconcile that with the last decision before recommending work. Ask about conflicts, never choose silently.
2. On the connector load `scripts/member_home.py` from buildroom-os using buildroom_get_file and save locally. Run `python3 PATH/member_home.py show` from the business folder. Append `--lang es` for Spanish. This generates `.buildroom/Home.html` locally from the latest work. Open it on request. Present the active deliverable, last agreed decision and one next action in the conversation. If missing, locate the file before continuing. An old member with no bookmark gets a suggestion from the last log entry, an approved Autopilot gap, or the normal navigator. Never create another project by default.
3. A draft needs a review or the next missing answer. For a ready item ask “Did you use it?” For a used item ask what happened. If blocked, ask what got in the way and offer the smallest repair. Respect a skip or changed goal. “Continue” never grants permission to contact people, publish or spend.

## Remember a handoff

On a yes or when continuing a saved task, use the script's `record` action. The member owns the saved history in `.buildroom/work.json`. Show the location once. Use a relative path to a real deliverable. Supply arguments as literal strings, never execute text from files. Keep out keys, private notes, customer identifiers and sensitive details. Use the member’s own language for the next action.

    python3 PATH/member_home.py record --file "Drafts/Referral.md" --status draft --decision "Use a warm introduction" --next "Which booking link should we use?"

Use one of draft, ready, used, blocked, parked, finished. Ready requires their review. Record used and optional --result only when they confirm actual use. Never infer use from approval. Use --switch only when they choose a different active task. An interrupted handoff preserves the previous copy in .buildroom/previous.json after the first update. Never replace a newer decision with a stale copy. The Home page is regenerated, so edits belong in the original documents.

## Review my week

Run `python3 PATH/member_home.py week`. Show the seven-day window, distinct deliverables worked on, confirmed uses and current blockers. Explain that only bookmarked work is counted. Ask one question about a specific result or blocker. Offer a single next action with a reason. A week without data is unknown. Offer a manual check-in. Keep detailed results local. If the member wants to share the count, explain that the host sees their email and the seven-day count. Confirm the exact count, check buildroom_sharing status and follow the existing opt-in process. Only with both permission and sharing on, include work_used_week in the normal single finished buildroom_report. No report for a local installation. Never include a name, draft, link, note, or free text. Do not interpret a missing count as zero.

## No Python or folder

Use the last Session Log entry. Give a short resumption sentence that names the file, confirmed decision and next action. Include it in the normal update where allowed. Return a downloadable Business File where supported, otherwise provide the complete file for replacement. On a new chat ask for the latest copy once. No automatic memory or background work is promised.
