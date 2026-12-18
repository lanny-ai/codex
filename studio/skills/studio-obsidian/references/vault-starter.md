# Vault Starter — the layout, the standing instructions, the templates, the routines

A starter shape for a builder's vault, reconstructed from the structure of the founder's own vault after a summer of use and from what the June sessions taught. Structure and field names only. Everything here is a default the builder may rename; the rules that matter are marked **keep**.

## 1. Layout

```
AI_Momentum_Studio/                   the builder's AI Momentum Studio folder, opened as the vault (local disk, never OneDrive)
  CLAUDE.md  AGENTS.md          the toolkit's instructions; replaced on every update, so never edited
  VAULT.md                      the vault's own standing rules (section 2); the toolkit's CLAUDE.md points here
  STUDIO_FILE.md    the builder's Studio File; it stays here
  Command Center.md             the front door: what's live, what's next, where things are
  STATE.md                      current phase, NEXT ACTION, blockers, a dated log
  DECISIONS.md                  append-only: DECISION / WHY / REJECTED
  knowledge/                    the curated brain
    meetings/                   transcripts and notes, by program or client
    sources/                    external material: videos/, documents/, decks/
    entities/                   people, companies, tools (one note each)
    frameworks/                 named methods the builder uses
    sops/                       the Operations Pack lives here once §9 exists
    prompts/                    reusable prompts and routines
  search/                       the question map, answer-page drafts, the Business Profile record and the monthly citation checks (the Search & Answer Engine)
  launches/                     one folder per launch event, plus a debrief note each and _index.md (the Event Launcher reads these before planning the next one; a webinar's talk, deck and scorecards sit in its webinar/ subfolder)
  Design/                       the Website Design Studio: Taste Vault/ (screenshots you like, filed and read), one folder per page designed, and System/ (your locked colours, fonts and sizes, read by every skill that designs)
  External/                     what watchers write; never edited by hand until promoted
  memory/                       build logs (one short note per finished AI Momentum Studio build lands here), tasks/open, tasks/done
  templates/                    the note templates below
  voice/brand-voice.md          the builder's voice, once captured
  .claude/skills/               the AI Momentum Studio skills, and any others the builder installs
  .scripts/                     scheduled routines, if any
```

**Keep:** external content in its own folder, tagged `external` and `unprocessed`, promoted by hand only. **Keep:** light, consistent frontmatter from day one. **Keep:** every note earns at least one inbound link, checked in the weekly sweep.

## 2. VAULT.md, the standing instructions

A starting point. These go in `VAULT.md`, not `CLAUDE.md`: updates replace the toolkit's `CLAUDE.md`, which tells every session to read `VAULT.md` when it exists.

```
# This vault

This folder is my second brain and my AI Momentum Studio workspace. Read it before you answer me.

## Rules
- Check my knowledge base first. Search knowledge/ before answering from general knowledge, and tell me which notes you used.
- My Studio File is STUDIO_FILE.md, in this folder. AI Momentum Studio builds read it at the start and save their changes to it. It never moves.
- Light frontmatter on every note you create: title, type, date, source, tags.
- Link generously, even to notes that don't exist yet. Never leave a new note with no links.
- External material goes under External/ (watchers) or knowledge/sources/ (things I asked for). Never edit my own notes to add external content.
- Quality gate: before filing anything, ask whether it is useful to what I'm building. Skip promo, filler, and hype.
- When I say "as my [CFO / copywriter / strategist]", answer in that role using the relevant notes as your knowledge.
- When I say "save", write a build log to memory/ with what we did and what's next.
- One output per ask. If I ask for three things, give me the first and stop.
- Don't code unless I ask you to build something. If I'm thinking, collaborate.

## AI Momentum Studio builds
- Sessions may read my notes: ask me each time
- Never read:
- Session notes: on
```

**The last three lines are the builder's switches for every AI Momentum Studio build** (the vault section of `business-file-protocol.md`). Explain them in plain words before writing them, and set them the way the builder answers:

- **Sessions may read my notes.** With a vault, every tool looks through the notes before it asks its questions. `ask me each time` means it shows a short list of note names first and reads only the ones the builder says yes to. `always` means it reads without asking and says in one line which notes it read. `never` means no tool opens a note.
- **Never read.** Folders or files that stay off limits to every tool whatever the line above says, separated by commas: `Never read: Personal, Finance`. Ask the builder what belongs here.
- **Session notes.** `on` means each finished session files one short note in `memory/` with links to what it made and the notes it used. `off` means none is written.

The builder can change these three lines by hand whenever they like. Nothing about the vault is sent to the connector.

## 3. Templates (`templates/`)

`knowledge-note.md`
```
---
title:
type: note
domain:
date:
source:
tags: []
---
## TL;DR
## Notes
## Related
```

`transcript.md`
```
---
title:
type: transcript
transcript_source: meeting | video | podcast
date:
duration_minutes:
source:
status: inbox
tags: []
---
## TL;DR
## Notes
## Related
```

`entity.md`
```
---
title:
type: entity
entity_kind: person | company | tool
aliases: []
tags: []
---
```

`task.md`
```
---
title:
created:
assigned_to:
status: open
priority:
tags: []
---
## Acceptance criteria
## Plan
## Evidence
```

## 4. Day-one prompts

1. "Hi. I want you to help me get all my data into Obsidian. Ask me where it lives, one source at a time."
2. "Interview me about my business, one question at a time, and file what you learn as notes."
3. "I'm getting my Obsidian database going. Coach me: research the five best first steps for someone in my situation, then go do the first one."
4. "Here is my focus and here are my goals: [...]. Use them as the quality gate for everything you file."
5. "Write me a one-page cheat sheet of the commands I'll use most."
6. "Based on everything you know about my business, what are the five highest leveraged ways I can use this?"

## 5. Routines

| Routine | Words to say | Cadence |
|---|---|---|
| Morning briefing | "Look at my recent notes, open loops, and anything marked as a task or follow-up in my vault. Tell me my three top priorities today, what's waiting on me, and one thing I'm probably forgetting. Keep it short." | Daily, scheduled |
| Ask your brain | "Search my whole vault and answer this: [...]. Tell me which notes you used." | Daily, by hand |
| Frictionless capture | "Here's a rough, messy thought. File it properly." | Whenever |
| Weekly synthesis | "Review the notes I added or changed in the last 7 days. Surface the 3 most useful connections or patterns. Flag anything I left unfinished, and turn the single best insight into a short post in my voice." | Weekly, 20 minutes |
| Connection sweep | "Find the notes with no inbound links and connect them to what they belong with. Report what you linked." | Weekly |
| Gap finder | "Tell me what is thin or missing in my vault for [goal], then research the web to fill the single biggest gap." | Monthly |
| Save a command | "Save what you just did as a command called /[name] so I can run it with one word." | After any useful run |
| Watchers | see the Source Watcher elective | Weekly per source |
| Taste top-up | "Sort my taste vault." (after dropping in three screenshots of designs that caught your eye this week) | Weekly, 5 minutes |

Scheduling is spoken: "run this every weekday at 7am." Confirm which mechanism the tool created (a scheduled task, cron, launchd) and where it logs.
