# Architecture: the mentor tools

How the four mentor tools are put together. All paths are relative to the repository root. State described: the scripts at the version `VERSION` names in `buildroom/shared/mentors/mentor_text.py`.

## In one paragraph

A mentor tool is a set of instruction files that an AI guide follows with a member, plus a few small Python scripts. The instruction files say what to teach, what to ask and when to stop. The scripts save the member's answers in a file on the member's own computer, check them, and make one printable page. There is no server of our own in the loop for member data. The existing Build Room connector only hands out the instruction files and the scripts. In a plain chat no script runs at all, and the guide does the same work in words.

## The four tools

| Skill folder (under `buildroom/skills/`) | Name | Tool ids the run keeper knows |
|---|---|---|
| `buildroom-year-plan` | My Year Plan | `year-plan` (two passes: `full` and `event`) |
| `buildroom-brian-tracy` | Brian Tracy Methods | `frog`, `audit` |
| `buildroom-jack-canfield` | Jack Canfield Methods | `reframe`, `asks` |
| `buildroom-harv-eker` | Harv Eker Methods | `direction`, `focus`, `blueprint`, `jars`, `idea`, `offer`, `marketing`, `negotiation`, `workshop`, `leadership`, `weekly`, `habit` |

## The parts

```
buildroom/
  shared/mentors/              the one source for everything shared
    mentor_run.py              run keeper: start, save, reading, draft-review, check, finish, page-json, page, import, credits, list, year, jars
    mentor_log.py              check-in log and ask tally: init, checkin, amend, undo, close, status, week, review, tally, page-json
    mentor_text.py             text checker, safety word screen, hand-off line; holds VERSION
    mentor_cards.py            lesson card parser and checker
    mentor_guard.py            safe file writes, locks, protected-decision patterns (no command of its own)
    mentor_more.py             jars arithmetic, time block check, import of a pasted block (no command of its own)
    sync_mentors.py            copies the files above, the rules and the cards into the four skills
    mentor-rules.md            the rules every mentor tool follows (copied into each skill)
    spanish.md                 the fixed Spanish sentences (copied into each skill)
    card-format.md             the lesson card format, for builders only
    cards/                     brian-tracy.md (15 cards), jack-canfield.md (17), harv-eker.md (35)
  shared/look/show_page.py     the shared page builder (not part of this work; copied into skills by sync-look.py)
  skills/buildroom-<tool>/
    SKILL.md                   a short router: the fixed rules, and one file to read for each path
    references/                the method files, the card files, finish and check-in files, Spanish files, source-credit.md
    scripts/                   copies of the six shared scripts, show_page.py, and the skill's own mentor_defs.py
  connector/guide.html         the four cards, the finder rules (NEEDS, NOT_FOR)
  connector/usage.py           the step list for each tool
  tests/mentors/               the test suite, worked examples, fixtures and seeds
```

Each skill's `scripts/mentor_defs.py` is the only script that is not shared. It is a data table: the tool's fields, the order of its questions, its cards and their credit lines.

## How a session runs

### Path 1: plain chat (the default for the short year plan)

1. The member says a phrase such as "Event mode".
2. The guide gets `SKILL.md` from the connector and reads the one file the path names (for the short year plan, `references/event-pass.md`).
3. The guide teaches each part in two to four sentences, names the teacher and the source, and asks one question in each message.
4. Before the read-back the guide reads every answer again, answers the protected-decision question for every line, and holds its draft against the draft review list.
5. The member says yes. The guide gives the whole plan in one message and one block that starts "Paste this when you check in, or to pick up where you stopped:".

Nothing is saved anywhere but the chat. No script checks anything on this path. The rules are only as good as the guide's following of them.

### Path 2: with the scripts, on the member's own computer

The same conversation, with a script call after each answer.

```
start  ->  save (once for each answer)  ->  reading  ->  draft-review  ->  save {"reviewed": true}  ->  check  ->  page-json / page
```

- `start` copies the tool's fields and card credits from `mentor_defs.py` into a run file. The run file is self-contained from then on.
- `save` reads one answer from a JSON file (never from the command line) and prints a `NEXT:` line that names the next question.
- `reading` records the guide's own judgment of what the answers mean: `clear`, `stop` or `no-advice`.
- `draft-review` records the guide's self-review and its "no, because" answer for every filled line.
- The yes is refused until a fresh reading and a draft review exist, and it must be saved on its own.
- `page` runs the run check, then the page text check, then the page builder. It is the only way a page is made.

### Return visits

The check-in, the weekly review and the ask tally go through `mentor_log.py`. They read one short file (`check-in.md`, `tally.md` or `habit-visit.md`) and nothing else. Finishing a short year plan reads `finish-later.md`.

## Where member data lives

On the member's computer, beside the Business File:

```
Mentors/
  .gitignore                   one line, *, so nothing here is ever committed
  year-plan/
    plan-2027.json             the run file (one plan for a year)
    page-plan-2027.json        the page layout, built from the run
    My Year Plan 2027.html     the page
    log-year-plan.json         the check-in log
    history/                   plan-2027.last.json (last good copy), plan-2027.r1.json (copy at each yes)
    words/                     the small JSON files the guide writes answers into
  brian-tracy/                 frog-YYYY-MM-DD.json, audit-YYYY-MM-DD.json, log-frog.json
  jack-canfield/               reframe-YYYY-MM-DD.json, asks-YYYY-MM-DD.json, log-asks.json
  harv-eker/                   <lesson>-YYYY-MM-DD.json, log-habit.json
```

Files are written with owner-only permissions, whole-file through a temporary file, and links are refused.

Nothing the member writes is sent to the connector. At the end of a session the guide may call `buildroom_report` with labels and numbers only (the tool, the step, counts of FIX lines). Private labels are dropped from that report.

## The gates, and what each one really is

| Gate | Who holds it | What it is |
|---|---|---|
| The reading (`clear`, `stop`, `no-advice`) | The guide | The guide's own judgment, written down. It is the real safety gate. |
| The protected-decision answers | The guide | One "no, because" for every filled line. A "yes" takes the line out of the plan. |
| The draft review | The guide | A recorded self-review against seven lines. The script says so itself: "It is not proof." |
| The yes | The member | Means the member read the draft. |
| The word screen and the page text check | Scripts | Pattern matching in English and Spanish. A safety net with known gaps. They can add caution and never remove it. |

On wording the patterns had not met, an earlier test pass measured the screen at 8 of 20 crisis lines raised and the checker at 0 of 15 promise lines refused. That is why the gate is the guide's recorded judgment and not the patterns. The recorded judgment has never been observed with a live model.

A run with a reading of `stop` is closed for good. Its answers are removed from the run, its copies and the words folder. Only the fact of the stop is kept.

## Lesson cards

A card is one idea a teacher teaches, in our own words: id, version, title, mentor, source, kind, quality mark, quality note, teaching, what was left out, and the boundary between the teacher's idea and the tool's own structure. The format is in `buildroom/shared/mentors/card-format.md`.

- 67 cards: 24 marked `solid`, 41 `transcript-only`, 2 `first-edition wording`.
- All 35 T. Harv Eker cards are `transcript-only`.
- My Year Plan has no card of its own. Its 19 cards are copies of cards from the other three tools.
- A step that teaches must cite a card that exists (`Cards:` lines). `mentor_cards.py check` enforces this.
- An `Internal:` line on a card holds follow-up notes for the owner. It is never copied into a tool or shown on a page.

## Registration

A tool is visible to members through: the four cards and finder rules in `buildroom/connector/guide.html`, the step lists in `buildroom/connector/usage.py`, parts in `buildroom/connector/skydive.html`, and one row in `buildroom/rollout/releases/README.md`. `buildroom/connector/server.py` was not edited by this work.

## Build and delivery

- `bash buildroom/build-skills.sh dist` runs the sync steps (including `shared/mentors/sync_mentors.py`) and packs 57 skills.
- Delivery to members is the existing pipeline: the hosting service rebuilds the connector from `main` when files under `buildroom/connector/` or `buildroom/skills/` change (see `railway.json` and `buildroom/connector/README.md`). This work adds no deploy step.
- Scripts reach a member's computer through the connector's set-up command, once, and again when `Scripts version` in `SKILL.md` differs from what `mentor_run.py version` prints. The current version is the one `VERSION` names in `mentor_text.py`; `python3 mentor_run.py version` prints it.

## Known limits

- No live model has run these files. No real member has used them.
- Spanish wording has not been read by a native speaker.
- The pattern screens are a safety net with gaps, as measured above.
- The printable page and the saved log need a computer with Claude Code or Codex and Python 3.9 or later.
- Many simultaneous session starts can be cut off by the connector. Measured on a local copy only (50 at once: 16 of 50 starts reset). The live service is unmeasured, and the cause is in connector code this work did not touch.
- There is no tamper protection. A run file edited by hand can be made to look complete. The rules tell the guide never to edit one.
- The import command reads the short year plan's block only.
- Four reading paths are over their word limit and held to a ceiling by the test.
- Written consent from each teacher's company is an owner item before anything public.
