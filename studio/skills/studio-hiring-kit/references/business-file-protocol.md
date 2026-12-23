# Studio File Protocol

Every AI Momentum Studio skill follows this protocol. It is what turns 53 standalone sessions into one compounding system: the builder's context persists in a single document, the **Studio File**, that every session reads at the start and updates at the end.

A blank copy of the file lives at `references/business-file-template.md`.

---

## The contract

1. **Read before asking.** At session start, ask the builder for their Studio File. Every input question the file already answers is skipped: confirmed, not re-asked.
2. **Write before ending.** At session end, update the file: in place where files can be written, or as the changed sections where they cannot (see Session end). A session that ends without updating the file is unfinished.
3. **The builder's edits always win.** The file is theirs. Never overwrite hand-edited content without asking; never "correct" their file silently.
4. **Never invent facts into the file.** Only builder-confirmed content goes in. Drafts and inferences stay in session deliverables until the builder approves them. Content already in the file is carried over exactly: quotes, prices and numbers character for character (a style rule never edits a quote, and a rewrite of the file is checked against the old copy for anything changed that the session did not mean to change). Two exceptions, both tagged so nobody mistakes them for the builder's word. Deep Discovery may write a line found in the builder's own current file, tagged `[file: path]`, once the builder has said their files are current, and a guess of its own the builder said yes to, tagged `[reviewed draft]`. And an Autopilot run which may write a foundation the builder has reviewed into §2 to §4 with every line that is not the builder's own word tagged (`[file: path]`, `[reviewed draft]`, `[draft]`) and the section left `provisional`. A tagged line is a starting point for the session that owns the section, never a fact.
5. **Retired lines stay retired.** Anything listed under §1 *Retired lines* is never used again, by any session, in any output (copy, scripts, ads, pages, videos, examples), even if it still appears elsewhere in the file. That includes paraphrases and claims built on a retired line: the same story without its noun is still the same story. When a session finds one elsewhere in the file, it flags it to the builder rather than using it. When the builder says a line should not be used any more, add it there and confirm. The same goes for **Never claim or promise** in §1: no session writes a claim the builder has listed there.

---

## Session start: intake

Open every session with (adapt wording to the skill's voice; a brand-new builder's first session skips this and creates the file):

> "Do you have your **Studio File**? Paste it or attach it and I'll pick up exactly where your business left off. If you don't have one yet, no problem: I'll create it for you as we go."

**Where you can read files** (Claude Code or Codex on the builder's computer): look for `STUDIO_FILE.md` in the working folder first, read it there, and don't ask the builder to paste it. If it isn't there, ask once whether they keep it in another folder or in an Obsidian vault before you create anything, and work from that copy: a builder must never end up with two Studio Files. A builder who has just said they are new, with no file in the folder, is not asked any of this: their first session creates the file. If you find two, list both by path and date, open neither, and ask which is current; the other is moved to `backups/STUDIO_FILE-other-copy-YYYY-MM-DD.md`, never deleted.

**If they provide the file:**
- Parse the section statuses and content.
- Pre-fill this session's input template from it. Show the builder a short summary of what you already know ("Here's what I'm working from…") and ask them to confirm or correct: one message, not a re-interview.
- Only ask the input-template questions the file leaves blank.
- If the file marks a prerequisite section `provisional`, tell the builder their outputs today will inherit that provisional status until the prerequisite session is run properly.

**If they don't have the file:**
- Say you'll create one. Run the skill's normal intake questions, and additionally capture the §1 Business Snapshot fields if they emerge naturally (don't add a separate interview for them).
- Build the file from `references/business-file-template.md` at session end.

**If a prerequisite section is missing** (each skill's SKILL.md names its prerequisites):
- Offer two paths, builder's choice:
  a. **Run the prerequisite session first** (recommend this when the gap is §2 ICA: everything downstream depends on it), or
  b. **Provisional interview:** a compressed version of the prerequisite's core inputs, four to six questions, 5 minutes, clearly framed as a stopgap. Mark every section built on it `provisional` in the file, and say plainly: "This will work, but the output gets meaningfully stronger once you run the full [session name] session."
- Never silently fabricate the missing foundation.

## If the folder is an Obsidian vault

Only where you can read files. The working folder is a vault when it holds a `.obsidian` folder or a `VAULT.md`. **No vault: skip this section, say nothing about vaults or Obsidian, and run the session exactly as written.** In a vault, load `references/vault-step.md` from `studio-os` (on the connector, with `studio_get_file`) and follow it. In short:

1. **The builder's rules first.** Read `VAULT.md` if it is there and follow it. It is the builder's file: never overwrite it. A folder it puts off limits is never opened, whatever else this section says.
2. **Look before you ask.** After reading the Studio File and before the session's questions, list the notes that look useful for this session by file name only, with one line on why each looks useful, and open only the ones the builder agrees to. Eight notes at most in a session, newest and most specific first. Never a file that looks like passwords, keys or private records, and never an image or other binary. If `VAULT.md` says sessions may always read the vault, do not ask: read, then say in one line which notes you read. Use what you read to pre-fill and to ask fewer questions.
3. **A note is a source, not the builder's word.** Tag anything taken from a note `[file: path]`, and say a note's date when it is more than a year old. It goes into the Studio File only once the builder confirms it. What the builder says now outranks a note. When a note and the Studio File disagree, ask which is current; never choose. A client's words found in a note inform the work, and are not publishable until the Proof Engine session has recorded permission (§18).
4. **File what you made.** When the session finishes, after the Studio File update, write one short session note in `memory/`: what was made, links to those files and to the notes used, the date, and the Studio File sections updated. One note per finished session. Never rewrite or move the builder's notes, never create a second Studio File, and write no note when `VAULT.md` says session notes are off.
5. **Sessions with vault steps of their own** (Discovery Engine, Book Builder, Event Launcher, Website Design Studio, Second Brain, Source Watcher): those steps are the vault read for that session. Do not ask twice. In an Autopilot run the look happens once, at the start, under one yes, and every later step reuses it.

Nothing in this section leaves the computer: no note, note name or count is ever sent to the connector, and `studio_report` carries nothing about the vault.

## During the session

- When a prompt in the skill's `references/prompt-system.md` (if it has one) says to pull from an earlier document ("Pull this from your ICA document"), pull it from the corresponding Studio File section instead. The file is the canonical carrier of prior work.
- If the builder contradicts the file mid-session ("actually we raised our price"), use the new fact and note it for the end-of-session update.

## Session end

Before closing, in this order:

1. **Report first.** Where the tool `studio_report` is available, call it now, before the write-up, so the session counts even if the builder closes the window during it: the session name, the run id `studio_start_build` gave, the event and the step id from the list it gave. The event is `finished` when the session reached its finished point, `handed-off` when it is passing the builder to another session, and `stopped` when the builder stopped part-way. When the builder says they will come back to it later, report `paused` there and then, with the step they reached, and do the update below for what is done so far. If they carry on in the same chat after all, report again when the session ends. Labels and numbers only, and say nothing about the call unless the builder asks.
2. **Update the sections this session built.** Distilled decisions and key verbatims only: the file stores the *essence*; full deliverables (complete ICA document, full page copy, full email sequence) are separate documents the builder saves, referenced from the file by name.
3. **Add any missing section or field.** An older file may lack a section this skill writes (a file from before §18 or §19, say), or a field the template has since added to an existing section. Insert it from the current template, in its registered place (§8 Build Log stays last; a new field goes where the template puts it within its section), with its heading or label, status line and fields, and fill only what this session confirmed. Never write a section's content into another section because its heading is missing.
4. **Set the status line** on each touched section: `complete` or `provisional`, today's date, this skill's name.
5. **Append one Build Log row**: date, session name, outputs produced, status, the builder's 1 to 5 rating (ask for it in one question: "Quick gut check: from 1 to 5, how usable is what we built today?"), and any note worth keeping. When something is unfinished, or made but not used yet, end the note with `Next:` and the one thing to do, in a few words. "Continue my work" finds it there.
6. **Show only what changed. Never print the whole Studio File into the chat.**
   - **Where you can write files** (Cowork, Claude Code, Codex): update the file in place instead, after the backup below. Then say in one or two lines which sections changed and where the file is: "Updated §2 and §8 in STUDIO_FILE.md, in your AI Momentum Studio folder."
   - **In a chat with no folder:** give only the sections that changed, each one whole with its heading and status line, and for the Build Log only the new row, all in one code block. Then one line on how to add them: "In your Studio File, replace each of these sections with the one below, add the new row at the end of the Build Log, and save it." Add: "If you would rather replace the whole file, say whole file and I will give you all of it." Give the whole file only when they ask. A builder with no file yet gets the sections this session filled, with one line to save them as a file named STUDIO_FILE.md; a later session adds any section it needs from the template.

## Never lose what is there

- The **File ID** line in the file's heading ties this file to the subscription, which covers one business. Never change it, never remove it, and never copy it into another file. If the file has no File ID yet, get one with the `studio_file_id` tool and write it in before the session starts. Nothing from inside the file is sent anywhere: only that ID.
- Start from the builder's current file, never from the blank template. Every section, field, Build Log row and hand edit this session did not touch is kept exactly as it was.
- Never delete a section, a Build Log row or a past-launch line, and never shorten a section the session did not work on.
- If the copy you were given is shorter or older than the one in the folder (an old paste), stop and ask which is current before writing anything.
- Where you can write files, copy the file to `backups/STUDIO_FILE-YYYY-MM-DD.md` before the first change of the day.

## Size discipline

The file must stay light enough to paste into any session. Target **under ~2,500 words of the builder's own content**, not counting the template's headings and empty fields. If a section is bloating, distill harder and push detail into the linked full document. Never paste an entire deliverable into the file.

## Conflict rules

- File content vs. builder's live statement → the live statement wins; update the file.
- File content vs. this skill's generated draft → the file wins until the builder approves the draft.
- Two file sections that contradict each other → surface it to the builder ("your §3 price says $5K but §1 says $3.5K: which is current?"), fix per their answer.
