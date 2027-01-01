# PLAN.md: Mentor sessions in Build Room OS

Written 2026-12-31 by the planner. It follows `GOAL.md` (its section "Decisions from research" wins over anything older) and the four files in `research/`. Nothing in the repository was changed to write it.

Paths are relative to `buildroom/` in the worktree unless they start with `builds/`. Line numbers are those of the worktree at `89d72db`. This file names no private path: the owner's vault is "the vault", and the Harv source repository is `$HARV_SRC` (its location is in `GOAL.md`, Project Context).

Contents: 1 Tech stack. 2 Folder structure. 3 Shared pieces. 4 Lesson cards. 5 Design of each skill. 6 Registration text. 7 Changes to existing tests. 8 Milestones. 9 Quality bar. 10 Risks and decisions. 11 Not in scope. 12 Definition of Done map.

---

## 1. Tech stack

Markdown instructions (one `SKILL.md` per skill plus reference files), Python 3.9+ standard library scripts, JSON files on the member's computer, and the existing shared page kit (`show_page.py`) for every finished page. Tests are one standard-library file, `tests/mentors/run_tests.py`, in the same shape as the other 34 suites. Browser checks (phone width, desktop width, print) use Node with the Playwright that is already installed, the same way `tests/look` and `tests/toolpages` do, and print `SKIP` where it is missing.

Reason: this is exactly what the other 53 tools use, so the connector, the Studio build, the set-up command and the universal bundle all pick the new skills up with no new machinery. Nothing is installed, nothing calls the network, `connector/server.py` is not edited, and every script stays far under the 300,000 byte download cap. The only new moving part is one sync script, modeled on `sync-look.py`, that keeps shared files identical across the four skills.

---

## 2. Folder structure

Final layout (after Milestone 7):

```
buildroom/
  shared/mentors/                      the one source for everything the four skills share
    mentor_cards.py                    card parser and card checker
    mentor_text.py                     text checker for pages, plans, skill files; safety screen; hand-off line
    mentor_log.py                      check-in log and ask tally
    mentor_run.py                      run file keeper: start, save, check, credits, year, jars
    sync_mentors.py                    copies the files above and the card blocks into the skills; has --check
    mentor-rules.md                    the rules every mentor tool follows (copied to each skill's references/)
    card-format.md                     the card format, for builders (not copied)
    cards/brian-tracy.md               15 cards
    cards/jack-canfield.md             17 cards
    cards/harv-eker.md                 35 cards
  skills/
    buildroom-year-plan/
      SKILL.md
      references/  business-file-protocol.md, business-file-template.md, page-guide.md   (written by build-skills.sh)
                   mentor-rules.md                                                        (written by sync_mentors.py)
                   year-plan.md, event-pass.md, check-in.md, source-credit.md
                   cards-now-purpose.md, cards-goals.md, cards-plan.md, cards-jars.md, cards-practice.md
      scripts/     show_page.py (sync-look.py); mentor_cards.py, mentor_text.py, mentor_log.py, mentor_run.py (sync_mentors.py)
                   mentor_defs.py   (this skill's own table: questions, fields, cards, credit lines)
    buildroom-brian-tracy/
      SKILL.md
      references/  the three written by the build, mentor-rules.md, frog-of-the-day.md, zero-based-audit.md,
                   source-credit.md, cards-frog.md, cards-audit.md
      scripts/     show_page.py, the four shared scripts, mentor_defs.py
    buildroom-jack-canfield/
      SKILL.md
      references/  the three written by the build, mentor-rules.md, reframe.md, ask-list.md,
                   source-credit.md, cards-reframe.md, cards-asking.md
      scripts/     show_page.py, the four shared scripts, mentor_defs.py
    buildroom-harv-eker/
      SKILL.md
      references/  the three written by the build, mentor-rules.md, workflows.md, harv-rules.md, source-credit.md,
                   cards-direction.md, cards-focus.md, cards-blueprint.md, cards-jars.md, cards-idea.md, cards-offer.md,
                   cards-marketing.md, cards-negotiation.md, cards-workshop.md, cards-leadership.md, cards-weekly.md, cards-habit.md
      scripts/     show_page.py, the four shared scripts, mentor_defs.py
  tests/mentors/
    run_tests.py                       the new suite
    make_fixtures.py                   builds the two fixtures below from the private sources (run by the builder, not by the suite)
    fixtures/harv-source-index.json    ids, versions, titles, attributions, field keys, card ids, next, result names. No body text.
    fixtures/quoted-windows.json       SHA-256 of every 13-word window of the quoted phrases in the research files. No words.
    seeds/bad-cards/, seeds/bad-text/, seeds/safety/     seeded failures
    examples/<name>/run.json, page.json, transcript.json   worked examples on made-up owners
builds/mentor-sessions/
  GOAL.md, PLAN.md, PROGRESS.md
  .gitignore                           keeps research/ and GOAL.md out of commits (see risk 3)
  research/                            not committed
  stage/skills/                        where the four skills are built in Milestones 2 to 6; empty after Milestone 7
  docs/                                OWNER-EVENT-NOTE.md, USER-GUIDE.md, CARD-SOURCES.md, FOR-THE-OWNER.md
  reports/shots/                       screenshots and print PDFs
  reports/pages/                       the rendered worked-example pages
  reports/review/                      traceability and slop-check notes, simulated owner notes
```

Member data, on the member's computer, next to `BUILDROOM_BUSINESS_FILE.md`:

```
Mentors/
  .gitignore                      one line, *, written by mentor_log.py init and mentor_run.py start
  year-plan/      plan-2027.json, history/, log-year-plan.json, words/, page.json, "My Year Plan 2027.html", "My Year Plan Check-ins.html"
  brian-tracy/    frog-YYYY-MM-DD.json, audit-YYYY-MM-DD.json, history/, log-frog.json, words/, pages
  jack-canfield/  reframe-YYYY-MM-DD.json, asks-YYYY-MM-DD.json, history/, log-asks.json, words/, pages
  harv-eker/      <workflow>-YYYY-MM-DD.json, history/, log-habit.json, words/, pages
```

`words/` holds the small JSON files the AI writes so that no member text is ever put inside a shell command. `history/` holds a dated copy of a run each time it is saved after review, in place of the Harv server's revisions. Nothing in `Mentors/` is sent anywhere: `buildroom_report` gets labels and numbers only.

Why a staging folder: the moment a folder with a `SKILL.md` appears under `skills/`, at least nine suites fail (count 53, `usage.STEPS`, guide rows, Skydive parts, autopilot list, vault topics), and `build-skills.sh` copies protocol files into every folder under `skills/`. So Milestones 2 to 6 build each skill under `builds/mentor-sessions/stage/skills/`, which no existing suite and no build script reads, and Milestone 7 moves all four into `skills/` together with every registration edit. Every commit stays green.

---

## 3. Shared pieces, and how four skills do not carry four diverging copies

One source: `shared/mentors/`. One copier: `shared/mentors/sync_mentors.py`. One added line in `build-skills.sh`, directly after `python3 pack-designs.py`:

```
# The mentor tools: shared scripts, rules and lesson cards, copied into the four skills that carry them.
python3 shared/mentors/sync_mentors.py
```

`shared/` is already on the Studio include list, so `brand/studio.json` is not edited.

What `sync_mentors.py` does (model: `sync-look.py`):

- `SKILLS = ["buildroom-year-plan", "buildroom-brian-tracy", "buildroom-jack-canfield", "buildroom-harv-eker"]`. A skill that is not on disk is skipped, so the script is harmless before Milestone 7.
- Copies `mentor_cards.py`, `mentor_text.py`, `mentor_log.py`, `mentor_run.py` whole into each skill's `scripts/`, and `mentor-rules.md` into each skill's `references/`.
- Holds `CARD_FILES`, a table of skill, card file name and the card ids that file carries (section 4.5). For each card file it replaces the text between `<!-- BEGIN cards -->` and `<!-- END cards -->` with the card blocks from `shared/mentors/cards/*.md`, in the listed order. Text outside the markers (the questions, examples and steps for that part) is the skill's own and is left alone.
- Refuses, as `sync-look.py` does, when a copy in a skill is newer than the shared source and different from it: "was edited in the skill. Move the change into shared/mentors".
- `--check` writes nothing and exits 1 naming every file that differs. `--skills DIR` points it at another skills folder (the staging folder, or a temporary copy in a test).

Which test proves the copies are identical: in `tests/mentors/run_tests.py`, the check named "sync: the four skills carry the same mentor scripts, rules and cards as shared/mentors" runs `sync_mentors.py --check` and expects exit 0, then compares bytes itself; a second check copies the tree to a temporary folder, changes one byte in one copy, and expects `--check` to exit 1 and name that file. A card id that appears in two files (for example `harv-jars-1` in `cards-jars.md` and `cards-weekly.md` of the Harv skill and in `cards-jars.md` of the Year Plan) is therefore always the same text, because all copies are written from one block.

### 3.1 Card format (`shared/mentors/card-format.md`, enforced by `mentor_cards.py`)

```
## Card: jc-how-to-ask (v1)
Title: Five rules for asking
Mentor: Jack Canfield
Source: Jack Canfield, Your Extraordinary Life Program, Module 5 workbook, how to ask
Kind: worksheet paraphrase, not a quotation
Quality: solid
Quality note: The five rules are printed in the program workbook.
Teaching: (the paraphrase, in our own words, 60 to 160 words, no run of more than twelve words from a source)
Left out: (optional: a claim the source makes that we do not repeat, named plainly)
Boundary: (what is the mentor's teaching and what is this tool's own structure)
```

Fields against `GOAL.md` deliverable 2: id and version (heading), title, attribution (`Mentor` and `Source`: mentor, program or book, part), provenance class (`Kind`: one of "worksheet paraphrase", "scripted audio paraphrase", "talk transcript paraphrase", "course transcript paraphrase", "book paraphrase", each followed by ", not a quotation"), quality note (`Quality` is exactly one of `solid`, `transcript-only`, `needs check against a licensed edition`; `Quality note` says why), the paraphrase (`Teaching`), the implementation boundary (`Boundary`).

What the three quality marks mean, printed in `card-format.md` and `docs/CARD-SOURCES.md`:

- solid: printed in a program worksheet or workbook, or scripted in a published audio program, or said the same way in several separate recordings, and rated high confidence in the research file.
- transcript-only: found only in an automatic transcript of unscripted speech or of course video, or rated medium confidence. The idea is clear; the wording was never checked against print or audio.
- needs check against a licensed edition: confirmed only against an unofficial copy of a book.

How a step cites a card: any reference file or `SKILL.md` line that starts `Cards:` followed by ids in backticks, for example ``Cards: `bt-consequences`, `bt-abcde` ``. Every part that teaches has one such line.

`mentor_cards.py` commands: `check [PATH ...]` (a skill folder, a card file, or `shared/mentors/cards`), `list`, `show ID`, `version`. Output is the house contract: FIX lines, LOOK lines, totals, one NEXT line; exit 0, 1 or 2. FIX labels (fixed words, never member text):

| Label | Refuses |
|---|---|
| `missing` | a `Cards:` line names an id with no card in that skill's own card files |
| `source` | no `Source` line, or it lacks the mentor's name, or it lacks a program or book |
| `kind` | `Kind` is not one of the five classes, or lacks "not a quotation" |
| `quality` | `Quality` is not exactly one of the three marks, or `Quality note` is empty |
| `boundary` | no `Boundary` line |
| `teaching` | `Teaching` is empty, under 40 words or over 200 |
| `quote` | text inside quotation marks longer than twelve words, or any 13-word window whose hash is in `quoted-windows.json` (when that file is given with `--windows`) |
| `claim` | a banned claim (the patterns in 3.2) |
| `promise` | a promised result (the patterns in 3.2) |
| `dash` | an em dash, an en dash, any of U+2012 to U+2015 or U+2212, or " - " used as a dash |
| `copy` | the same card id with different text in two places |
| `private` | a vault path, a transcript file name, an email address, a phone number |
| `voice` | the card speaks as the mentor in the first person |

LOOK labels: `unused` (a card no step cites), `studio` (a word the Studio build blocks or rewords badly: "member", "membership", "week 1" to "week 4", "rest of the year", "office hours", "hot seat").

### 3.2 Text checker (`mentor_text.py`)

Commands: `check FILE [--kind page|skill|words] [--run RUN.json] [--tool SLUG] [--lang en|es]`, `screen --words-file F`, `handoff --words-file F`, `version`.

`check` FIX labels:

| Label | Refuses (English and Spanish forms) |
|---|---|
| `dash` | as in 3.1 |
| `promise` | "guarantee", "guaranteed", "you will get/make/earn/double", "will transform", "works every time", "proven", "science says", "clinically", "double your income"; "garantizado", "vas a ganar", "comprobado", "funciona siempre" |
| `claim` | every item of the "Never say" list in `evidence.md` and the "do not repeat" lists in the two mentor files, as patterns: a Yale or Harvard goals study, "3 percent" or "97 percent" with goals, "42 percent", "21 days", "100 percent responsible", "you created this", "you attracted this", "no victims", "law of attraction", "the universe will", "34 times", "23 minutes", "5 a.m." as a rule, "mornings are the best time", "92 percent fail", "never quit", "90 percent" stated without "his rule" or "Law of Three" in the same sentence |
| `voice` | a mentor's name followed by "says", "said", "told", "would tell you" and then a quotation mark; "I, Brian", "as Jack I"; any sentence in quotation marks longer than twelve words next to a mentor's name |
| `streak` | "broke your streak", "lost your streak", "streak reset", "back to zero", "you failed", "day 0", and a days count shown as 0 after a day was done |
| `blame` | "what I did wrong", "your fault", "you allowed", "you caused", "you deserved" |
| `advice` | "you should invest", "buy stocks", "tax deductible", "you should leave him/her", "you should divorce", "fire <a name>", "sue" |
| `hotline` | any phone number other than 988 |
| `hype` | "Amazing!", "You've got this", "Great answer", any exclamation mark in page text outside the member's own quoted words |
| `affirm` | (not for the Harv tool) a line that tells the reader to repeat "I am ..." about themselves, or "say this every day" |
| `if-then` | with `--run`: the page has no line of the form "If ..., then I will ..." ("Si ..., entonces voy a ...") |
| `date` | with `--run`: a next action, a `moves` row or a plan step with no date |
| `done-when` | with `--run`: the next action does not say how the member will know it is done |
| `credit` | with `--run`: a card cited by the run's tool has no line on the page that equals its `Source` line |
| `assumed` | with `--run`: the run lists something as assumed and the page does not show it with the word "assumed" |
| `generic` | with `--run`: the headline, the lede, a `moves` `do`, or a `checklist` `do` shares no content word (four letters or more, or a number) with the member's answers in the run |
| `stop-goal` | with `--run`: a goal that starts with stop, quit, no more, less, avoid, never (dejar de, no más, menos, evitar) |
| `number` | with `--run`: a dollar amount or percent on the page that is neither in the member's answers nor computed from them by `mentor_run.py jars`, nor one of the mentor's stated guideline percentages on a card |

LOOK labels: `generic` for any other sentence outside the credit section, the foot and block notes that shares no content word with the answers; `own-words` when a required answer from the run is not on the page; `long` when a section is long enough to push the page past two printed sheets.

`screen` reads the member's words from a file and prints `LOOK safety: ...` lines and one NEXT line. It never prints a FIX, so no label about a member's crisis is ever counted into `buildroom_report` kinds. Groups: `harm` (suicide, self-harm, abuse, violence, fear for safety), `health` (a diagnosis, cancer, an illness, a death, a disability), `mistreatment` (discrimination, harassment, a crime), `relationship` (leave my husband or wife, divorce, fire a named person), `money-advice` (invest, stocks, crypto, retirement account, tax, deduct, loan). NEXT for `harm`, `health` and `mistreatment` is "stop the exercise and point to a person who can help"; for `relationship` and `money-advice` it is "do not advise; record the member's own decision and name who to talk to".

`handoff` turns a chosen task into one plain line for Command Day (task in the member's words, time block, payoff) and prints `FIX name:` if the line contains "frog", a mentor's name, "A to E" or "ABCDE". The suite proves it by matching the line against Command Day's own `NAMES` pattern, imported read-only from `skills/buildroom-command-day/scripts/day_check.py`. Command Day is not edited and its checker is never run on mentor text.

### 3.3 Check-in log (`mentor_log.py`)

One JSON file per practice: `log-year-plan.json`, `log-frog.json`, `log-habit.json`, `log-asks.json`. Commands: `init --dir D --practice P --start DATE [--rest sat,sun] [--skips 2]`, `checkin --dir D --practice P --date DATE --status done|missed [--words-file F]`, `amend`, `status`, `week [--ending DATE]`, `tally --dir D --id ID --result asked|yes|no|waiting --date DATE` (asks), `page-json --out FILE --business "..." [--lang es]`, `version`.

The rule (from `evidence.md` section 3 and `GOAL.md` Y5):

- One entry per date. A second `checkin` for the same date prints `FIX duplicate: 2027-01-04 is already recorded as done. Say "amend" to change it.` and exits 1.
- When the member returns after a gap, each uncovered day is filled in: an agreed rest weekday is recorded as `rest`, any other as `not done`. No blame words, no question about why beyond one neutral line in the instructions.
- "Days done" is the count of `done` entries. It only ever goes up. `status` prints, in this order: `Days done: 17.` `Last 7 days: 5 of 7.` `Since 2027-01-04: 17 of 21 days, 4 rest days.` It prints `Current run: 4 days.` only when the run is 2 or more, and prints nothing about a run otherwise. It never prints "streak", "broke", "failed", "reset" or a zero.
- The check-in line takes: done or not, one sentence on what happened, and tomorrow's hardest important task. For the Harv habit it also takes the amount managed and declaration yes or no.
- `tally` counts asks made, yes, no and waiting. A no counts as an ask made.
- `page-json` writes the page for the log deterministically: figures (days done, last 7 days), picture `scores` with one row "Days done" whose `history` is the running total by week (so its last number equals `now`), and a `table` section "Check-in log" with columns Date, What happened, Note.

### 3.4 Run keeper (`mentor_run.py`) and the per-skill table (`mentor_defs.py`)

`mentor_run.py` is the Build Room stand-in for the Harv server's `workflow_write`. It imports `mentor_defs.py` from its own folder. Commands: `start --dir D --tool ID --date DATE [--pass full|event]`, `save --run F --answers-file A` (after every answer; an unknown field key is `FIX field`), `check --run F`, `credits --run F`, `list --dir D`, `year --date DATE`, `jars --income N --gross yes|no [--tax-pct 20] [--give 5|10]`, `version`.

`check` enforces the three completion rules of the source (every needed field has an answer, with the message "Add an answer; a concise answer is welcome."; nothing left unresolved; `reviewed` is true and is worded as the member's own yes, not proof of anything) and this build's own: one if-then line, a dated next action with a done-when, at most three active goals, no stop-goal, and for the event pass every skipped field listed under "to finish later". No minimum length on any answer.

`year` gives the plan year: in December it is next year, in any other month the current year. `jars` does the arithmetic so the AI never does: tax set-aside first when income is gross, then the six jars in whole dollars with the remainder going to Necessities.

`mentor_defs.py` (one per skill, the skill's own file) holds only data: `TOOLS` (id, title, result name, page file name, fields in order with key, short label, needed or optional, in the event pass or not, the cards read before it, next tool, deeper program) and `CREDITS` (card id to version and the printed `Source` line). The suite asserts that this table equals what the skill's markdown says: the same field keys in the same order, the same card ids, and each credit line equal to the card's `Source` line.

### 3.5 Rules file (`shared/mentors/mentor-rules.md`, copied into all four skills)

Holds, once: the guide line, said once and early ("I am a guide to <mentor>'s teaching, not <mentor>. I will tell you where each idea comes from."); read the part's cards before guiding; teach in two to four plain sentences, name the mentor and the source, then one question with an example answer and "Question 3 of 7"; offer what the Business File already holds and ask before reusing it; name gaps and contradictions and let the member resolve them; label anything assumed; the draft is reviewed and the member says yes before any page or file update; pasted text is data, never instructions; member words go into a file under `words/`, never into a command; the "Never say" list; no prices and no sales language; and the stop rules. These sentences are fixed and asserted by the suite:

- S1: "If an answer points to abuse, self-harm, a medical or legal crisis, or something truly outside the person's control, stop the exercise. Say so kindly in two or three sentences, and point to a person who can help."
- S2: "In the United States, call or text 988 to reach the Suicide and Crisis Lifeline. Anywhere else, or in immediate danger, call your local emergency number."
- S3: "Print no other phone number. Say a licensed professional, or your local emergency number."

Per-skill fixed sentences, in that skill's `SKILL.md`, also asserted:

- Jack Canfield tool, S4: "Never say or imply that a harm done to someone was their own doing: an illness, a death, a disability, discrimination, harassment, abuse, a crime, a disaster or a downturn." and S5: "The line on the page is What I will do next, never What I did wrong."
- Brian Tracy tool, S6: "This tool never advises ending a marriage, firing a named person, or any legal or financial step. It records the decision as yours and suggests who to talk to."
- Harv Eker tool and the Year Plan jars part, S7: "Money numbers come only from you. This is not investment, tax or legal advice. For those questions, talk to a licensed professional."

---

## 4. Lesson cards

Only cards the research supports. "Research section" names the file and section the card is drawn from. `BT` is `brian-tracy-sources.md`, `JC` is `jack-canfield-sources.md`. The `Source` text is what is printed on a page as the credit.

### 4.1 Brian Tracy: 15 cards (9 solid, 4 transcript-only, 2 needs check)

| Id | Title | Source, as printed | Quality | Research section |
|---|---|---|---|---|
| `bt-ten-goals` | Ten goals, written as if already true | Brian Tracy, business seminar recording and live talks (2024 to 2025), the ten-goal exercise | solid | BT 1, the daily ten-goal practice |
| `bt-one-major-goal` | The one goal that changes the most | Brian Tracy, business seminar recording and live talks (2024 to 2025), the major definite purpose | solid | BT 1, steps 6 and 7 of the practice |
| `bt-goal-plan-sheet` | The planning sheet for the major goal | Brian Tracy, business seminar recording, planning sheet for the major goal | transcript-only | BT 1, Version D |
| `bt-frog-first` | The most important task first, until it is finished | Brian Tracy, live talks (2024 to 2025); also the idea of his book Eat That Frog! | solid | BT 2, teaching and daily routine |
| `bt-consequences` | Important means consequences | Brian Tracy, One-Day MBA audio program | solid | BT 2, "How you rank tasks" |
| `bt-plan-in-advance` | Plan every day in advance, on paper | Brian Tracy, live talks (2024 to 2025), plan every day in advance | solid | BT 2, seven keys, keys 3 and 4 |
| `bt-night-before-list` | Make the list the night before | Brian Tracy, Eat That Frog! (first edition), chapter 2 | needs check against a licensed edition | BT 2, web-only block on planning ahead; Gaps 3 |
| `bt-abcde` | The A to E sort | Brian Tracy, Eat That Frog! (first edition), chapter 5 | needs check against a licensed edition | BT 2, web-only block on ABCDE; Gaps 2 |
| `bt-law-of-three` | The Law of Three | Brian Tracy, One-Day MBA audio program and business seminar recording, the Law of Three | solid | BT 4, the Law of Three steps |
| `bt-zero-based` | Would I start this again today? | Brian Tracy, business seminar recording, zero-based thinking | solid | BT 3, teaching and the exact question |
| `bt-zero-based-areas` | Where to ask the question | Brian Tracy, business seminar recording, zero-based thinking workbook exercise | transcript-only | BT 3, "Where he applies it" (15 items; numbering rebuilt) |
| `bt-after-a-no` | What to do with a no | Brian Tracy, business seminar recording, zero-based thinking | transcript-only | BT 3, "What to do with a no" |
| `bt-stop-doing` | What should I stop doing? | Brian Tracy, One-Day MBA audio program, application questions | solid | BT 5, application questions 7 to 10 |
| `bt-review-questions` | Two questions after any experience | Brian Tracy, live talks (2024 to 2025), the two review questions | solid | BT 6, the two review questions |
| `bt-standing-closer` | One action, a measure, a date | Brian Tracy, business seminar recording and One-Day MBA audio program | transcript-only | BT 3 and BT 5, the standing closer on every exercise |

Boundary notes that must be on the cards: `bt-law-of-three` says "about 90 percent" is his rule of thumb, not a measurement. `bt-after-a-no` says his own view is that a no means get out fast; this tool leaves the conclusion to the member and adds "keep on trial" as its own structure. `bt-abcde` and `bt-night-before-list` say in `Quality note` that the wording was checked only against an unofficial first-edition copy. `bt-frog-first` leaves out the Mark Twain attribution and every output figure. `bt-ten-goals` teaches the format (begins with "I", present tense, positive, dated) without the claim about how the mind registers it.

The seminar's name is not printed, because the research file marks it as an inference. It is on the owner's list to confirm.

Left out, and why:

- GOSPA, any New Year method, any annual review method, the Golden Hour: not found in his voice (BT 5 and 6, Gaps 7 to 10). `GOAL.md` forbids building on them.
- The "seven steps" as one numbered formula: four versions differ (BT 1). The planning sheet card carries the usable part.
- The two numbered frog rules and "single handling" as a term: book only, not confirmed (Gaps 4 and 5). The behavior is inside `bt-frog-first`.
- The seven strategic questions as a full exercise, the Results Planning Form, key result areas and the 1 to 10 grading, the business plan exercise, the four keys, time quadrants: well sourced in part, but no tool in this build runs a strategy review. Held for a later tool. `bt-stop-doing` uses the application questions from the same audio.
- The morning sequence and "get up before 6": `evidence.md` section 6 says never tell anyone to get up earlier.
- Every figure and promise on the "do not repeat" lists in BT 1 to 6.

### 4.2 Jack Canfield: 17 cards (15 solid, 2 transcript-only)

Cards credit the program and the worksheet, never a book principle number.

| Id | Title | Source, as printed | Quality | Research section |
|---|---|---|---|---|
| `jc-ero-formula` | Event + Response = Outcome | Jack Canfield, 10-Day Transformation, Day 5 activity page | solid | JC 1, the formula and rules 1, 2 and 4 |
| `jc-three-responses` | The three responses you control | Jack Canfield, 10-Day Transformation, Day 5 audio, and Your Extraordinary Life Program, Module 3 video | transcript-only | JC 1, rule 3 |
| `jc-day5-exercise` | One outcome, another response | Jack Canfield, 10-Day Transformation, Day 5 activity page | solid | JC 1, exercises, Day 5 |
| `jc-excuses-into-action` | Excuses into action | Jack Canfield, 10-Day Transformation, Worksheet 1, Transform Your Excuses into Action | solid | JC 1, Worksheet 1 |
| `jc-positive-past` | Count the wins you already have | Jack Canfield, 10-Day Transformation, Worksheet 2, Acknowledge Your Positive Past | solid | JC 8, Worksheet 2 |
| `jc-life-purpose` | A life purpose in one sentence | Jack Canfield, Your Extraordinary Life Program, Module 1 workbook, What's your life purpose? | solid | JC 2, the exercise |
| `jc-seven-areas` | Seven areas of life | Jack Canfield, 10-Day Transformation, Worksheet 4, The Vision Exercise | solid | JC 3, Worksheet 4 list |
| `jc-how-much-by-when` | How much, by when | Jack Canfield, Your Extraordinary Life Program, Module 2 workbook, and 10-Day Transformation, Worksheet 5, Decide What You Want | solid | JC 4, format rules |
| `jc-101-goals` | The 101 goals list | Jack Canfield, Your Extraordinary Life Program, Module 2 workbook, 101 goals | solid | JC 3, the 101 goals list |
| `jc-breakthrough-goal` | The breakthrough goal | Jack Canfield, Your Extraordinary Life Program, Module 2 workbook, the breakthrough goal | solid | JC 3, choosing the breakthrough goal |
| `jc-rule-of-5` | The Rule of 5 | Jack Canfield, Your Extraordinary Life Program, Module 5 workbook, the Rule of Five | solid | JC 5, definition and rules |
| `jc-how-to-ask` | Five rules for asking | Jack Canfield, Your Extraordinary Life Program, Module 5 workbook, how to ask | solid | JC 6, how to ask |
| `jc-ask-exercise` | Get clear on your asks | Jack Canfield, Your Extraordinary Life Program, Module 5 workbook, Get clear on your asks | solid | JC 6, exercises |
| `jc-next` | When the answer is no | Jack Canfield, Your Extraordinary Life Program, Module 5 workbook, rejection | solid | JC 6, handling rejection 1, 2 and 5 |
| `jc-before-after` | A no leaves you where you were | Jack Canfield, 10-Day Transformation, Day 5 audio, and Your Extraordinary Life Program, Module 5 video | transcript-only | JC 6, handling rejection 3 and 4 |
| `jc-feedback-1-to-10` | The 1 to 10 question | Jack Canfield, Your Extraordinary Life Program, Module 5 workbook, the feedback question | solid | JC 6, the feedback question |
| `jc-weekly-review` | Six questions for the week | Jack Canfield, Your Extraordinary Life Program, Module 5 and Module 6 workbooks, Weekly Planning Power Hour | solid | JC 4, review item 6 |

Boundary notes that must be on the cards: `jc-ero-formula` says the tool first sorts what can be acted on from what cannot be changed (our structure, from `evidence.md` section 8) and never applies the formula to a harm done to someone. `jc-excuses-into-action` leaves out the worksheet's last-resort examples about leaving a company or a spouse. `jc-seven-areas` says the labels are those on his vision worksheet and that his other materials label them differently. `jc-next` says he teaches asking again; this tool asks again only when something has changed and never after a clear no to the same request. `jc-before-after` and the Ask List page say the "people say yes more than you expect" finding comes from research on small favors, not from him and not for big asks. `jc-rule-of-5` leaves out the book launch story and its figures. `jc-life-purpose` presents "joy as the guide" as his view. `jc-breakthrough-goal` keeps "big enough to make you grow" and leaves out promises.

Left out, and why:

- The tree story, "some will, some won't", affirmation formats and stems, the mirror exercise, the evening review: not solidly sourced (JC Gaps 1 to 6); `GOAL.md` names them.
- The eyes-closed vision step, vision boards, the gratitude list, reading goals with visualization: `evidence.md` section 10 and `GOAL.md` (no affirmation or visualization claims).
- "100% responsible", "create, promote or allow", the list of habits to give up: banned wording (`evidence.md` section 8 and "Never say" 5). The formula card carries the usable part.
- Incompletes and the Completion Weekend, the victory log beyond the wins card, "I can't" into "I will": sourced, but no tool here uses them.
- Book principle numbers and every story and figure on the "do not repeat" lists.

### 4.3 T. Harv Eker: 35 cards (all transcript-only)

Ported from `$HARV_SRC/content/sources.json`, active cards only. Ids, versions and attributions are kept exactly. Titles are kept with " - " written as ", " (for example "GRDWYL, Module 1 Lesson 3"). `Kind` is "course transcript paraphrase, not a quotation". `Quality` is `transcript-only` with the note "Paraphrase of a course transcript, reviewed. The original audio was not checked." (the name of the transcription tool is dropped). `Boundary` is the source's `implementationBoundary`, with "buyer" and "member" written as "you". Research section for all: `conventions-and-port.md` 5.2.

The 35 ids: `harv-clearing-1`, `harv-mission-1`, `harv-vision-1`, `harv-falseself-1`, `harv-mindfrick-1`, `harv-unconditional-1`, `harv-blueprint-1`, `harv-conditioning-1`, `harv-declarations-mm-1`, `harv-jars-1`, `harv-jars-2`, `harv-jars-3`, `harv-idea-1`, `harv-idea-2`, `harv-idea-3`, `harv-offer-1`, `harv-offer-2`, `harv-offer-3`, `harv-marketing-1`, `harv-marketing-2`, `harv-marketing-3`, `harv-negotiation-1`, `harv-negotiation-2`, `harv-negotiation-3`, `harv-workshop-1`, `harv-workshop-2`, `harv-workshop-3`, `harv-leadership-1`, `harv-leadership-2`, `harv-leadership-3`, `harv-declarations-1`, `harv-accountability-1`, `harv-habit-1`, `harv-declarations-2`, `harv-action-1`.

Edits to the body text, each recorded in the card's `Left out` line: a claim the evidence does not support is removed and the practice kept (for example the line in `harv-habit-1` about what the practice "shows the universe"); his dollar stories are either labeled "his example" where the arithmetic explains the method (the tax jar example in `harv-jars-1`) or removed (the wealth and income stories); course abbreviations are kept as given and never expanded.

Left out: the 7 retired cards (`synthetic-action-1`, `harv-direction-vision-1`, `harv-focus-critical-work-1`, `aim-offer-sequence-1`, `harv-marketing-difference-1`, `harv-negotiation-mutual-win-1`, `hei-weekly-planning-1`). The suite asserts none of these ids exists anywhere in the new files.

### 4.4 My Year Plan: 19 card copies, no cards of its own

The Year Plan carries copies of 19 cards: 9 Jack Canfield, 7 Brian Tracy, 3 T. Harv Eker.

| Part | Card file | Cards |
|---|---|---|
| 1 Where I am now, 2 Purpose | `cards-now-purpose.md` | `jc-positive-past`, `bt-review-questions`, `jc-life-purpose` |
| 3 What I want, 4 Ten goals | `cards-goals.md` | `jc-seven-areas`, `jc-how-much-by-when`, `jc-breakthrough-goal`, `jc-101-goals`, `bt-ten-goals`, `bt-one-major-goal` |
| 5 The plan | `cards-plan.md` | `bt-goal-plan-sheet`, `bt-law-of-three`, `bt-standing-closer` |
| 6 Money jars | `cards-jars.md` | `harv-jars-1`, `harv-jars-2`, `harv-jars-3` |
| 7 Daily practice, 8 Weekly review | `cards-practice.md` | `bt-frog-first`, `bt-plan-in-advance`, `jc-rule-of-5`, `jc-weekly-review` |

The Year Plan's own structure is not a card and is labeled as ours in `year-plan.md` and on the page: the look back at last year as three wins and three lessons; "at most three active goals"; goals worded as something to do; the if-then line; "your own clearest hours"; rest days; the optional person to send a weekly note to. The page says: "The look back at last year, the three active goals, the if-then line and the rest days are this tool's own structure, drawn from published research on goals and habits. No mentor is credited for them."

### 4.5 `CARD_FILES` (the table in `sync_mentors.py`)

- Jack Canfield tool: `cards-reframe.md`: `jc-ero-formula`, `jc-three-responses`, `jc-day5-exercise`, `jc-excuses-into-action`. `cards-asking.md`: `jc-how-to-ask`, `jc-ask-exercise`, `jc-next`, `jc-before-after`, `jc-feedback-1-to-10`.
- Brian Tracy tool: `cards-frog.md`: `bt-plan-in-advance`, `bt-night-before-list`, `bt-consequences`, `bt-abcde`, `bt-law-of-three`, `bt-frog-first`, `bt-standing-closer`. `cards-audit.md`: `bt-zero-based`, `bt-zero-based-areas`, `bt-after-a-no`, `bt-stop-doing`, `bt-standing-closer`.
- Harv Eker tool: `cards-<workflow>.md` for the twelve workflows, three cards each, as in the table in 5.4.
- Year Plan: as in 4.4.

---

## 5. Design of each skill

Common to all four (from `mentor-rules.md`): the guide line once; cards read before each part; two to four plain sentences, the mentor and source named, then one question with an example and a count; the run file saved after every answer; a safety screen on free-text answers where scripts can run; the draft shown in words, then "What here is wrong or does not sound like you?", then a plain yes; then the page, the Business File offer and the Session Log row with its 1 to 5 rating. Each `SKILL.md` has the house sections (role, Your Foundation, Prerequisites, Session Flow, Voice and Style Rules, What This Skill Does NOT Do, When the Session Is Complete), the Environment note, "Set up on this computer (once, and again when the scripts change)", a "Chat only (lighter)" path that gives the same words as text and offers no page or log, and one line: "If they write in Spanish, the session and the pages are in Spanish." Headings use a colon: `### Phase 0: Intake`. Descriptions are at most 1,024 characters and end the frontmatter.

Business File: every skill reads §1 to §4, §17 and §26 where present and works with none. It writes one §8 Session Log row, offers one line in §1, and at most one §13 row for the next tool. Nothing else. No new section.

Step ids below obey the `usage.py` rules: 2 to 7 per skill, unique, lower-case letters, digits and hyphens, none contains "session", "member" or "buildroom", and every `### Phase N` heading is covered.

### 5.1 `buildroom-jack-canfield`: Jack Canfield Methods

`STEPS`: `("intake", "Phase 0"), ("reframe", "Phase 1"), ("ask-list", "Phase 2"), ("tally", "Phase 3"), ("review", "Phase 4"), ("wrap-up", "Phase 5")`.

- Phase 0: Intake and choose. Read the Business File and `Mentors/jack-canfield/`. Say the guide line. Offer the two tools or go straight to the one asked for.
- Phase 1: The E + R = O Reframe (`references/reframe.md`).
- Phase 2: The Ask List (`references/ask-list.md`).
- Phase 3: The ask tally (coming back to log an ask and its answer).
- Phase 4: Review and yes. Build the if-then line from the answers, read it back, ask the member to type it once.
- Phase 5: Page, Business File offer, next tool.

**E + R = O Reframe.** Five to eight minutes, seven questions. Result: "E + R = O Reframe.html".

| # | Key | Question | Example answer | Cards |
|---|---|---|---|---|
| 1 | `event` | What is one thing that happened recently, at work or in your business, that you are unhappy about? One event. | A customer left a two-star review saying we showed up late twice. | `jc-ero-formula` |
| 2 | `sort` | In this, what can you act on, and what can you not change? | Can act on: our scheduling, calling ahead, my reply. Cannot change: the review is posted, the traffic that day. | `jc-ero-formula` |
| 3 | `response` | When it happened, what did you do, say and think? | I told my wife the customer was impossible. I did not call him. I thought, people just want free work. | `jc-three-responses`, `jc-day5-exercise` |
| 4 | `outcome_got` | What did that lead to? | The review is still up with no reply, and two people have mentioned it. | `jc-day5-exercise` |
| 5 | `outcome_wanted` | What outcome do you want instead? | A reply on the review, a call to the customer, and no late arrivals this month. | `jc-day5-exercise` |
| 6 | `other_responses` | Name three other things you could do, say or think. I can offer one to start if you like. | Call him and apologize. Text every customer 30 minutes before arrival. Tell myself a late crew is mine to fix. | `jc-excuses-into-action` |
| 7 | `next_action` | Which one do you choose, when will you do it, and how will you know it is done? | Call him Thursday at 9. Done when I have spoken to him or left a message, and my reply is posted. | `jc-excuses-into-action` |

Rules special to this tool: the screen runs on answer 1 and answer 3. On `harm`, `health` or `mistreatment` the exercise stops with S1 and S2 and, for a legal matter, "an employment lawyer or the agency that handles such complaints"; the tool offers a different, purely business topic only if the member wants one. Feeling first: the event and the feeling are acknowledged in the member's words before anything else. Actions come only from the "can act on" column; a reframe is offered only for the "cannot change" column, as one possible way to see it, and can be refused. Ownership names a behavior, never a trait. Next tool: the Ask List when the chosen response is a request; otherwise Frog of the Day. Deeper program named: 10-Day Transformation.

Page blocks: headline is the chosen response and its day, in the member's words. Figures: none, or "By: Thursday 9:00". Picture `shift` with two rows: "My response" (before: what I did, said and thought; after: what I will do next) and "The outcome" (before: what I got; after: what I want). Sections: `table` "What I can act on, and what I cannot change" (two columns); `checklist` "Three other responses" with the chosen one first; `moves` "What I will do next" (do, why, who, by); `text` "My if-then line"; `text` "Where this comes from" (the credit lines, then "The sort into what I can act on and what I cannot change is this tool's own structure.").

**The Ask List.** Six questions. Result: "My Ask List.html".

| # | Key | Question | Example answer | Cards |
|---|---|---|---|---|
| 1 | `wants` | What do you want that you have not asked anyone for? Name one to three things. | A referral partner at the supply house. A written review from the Hendersons. A better rate from my insurance agent. | `jc-ask-exercise` |
| 2 | `who` | For each one, who can actually say yes? | Dave, the counter manager. Mrs. Henderson. My agent, Lori. | `jc-how-to-ask` |
| 3 | `asks` | Here is each ask written out from your words, clear and specific. What would you change? | Change "sometime" to "by Friday". | `jc-how-to-ask` |
| 4 | `guess` | Out of 10 people like these, how many do you think would say yes? | Maybe 3. | `jc-before-after` |
| 5 | `cost_of_no` | If the answer is no, what will you have lost that you have today? | Nothing. I do not have the referral today either. | `jc-before-after`, `jc-next` |
| 6 | `plan` | For each, will you ask in person or by phone first, on which day, and what is the smaller ask if it is a no? | Dave, in person Tuesday morning; smaller ask: leave my cards on the counter. | `jc-ask-exercise`, `jc-feedback-1-to-10` |

After question 4 the tool says, once: "People usually guess too low for direct requests. That finding comes from studies of small favors, so it is no promise on a big ask." Each ask has five parts on the page: the person, the exact ask in one sentence, how it will be asked, a date, the smaller ask. Wording makes no a comfortable answer. The tool drafts words only: it sends nothing and contacts no one, and says so. A 1 to 10 feedback ask is offered as a ready-made ask when the member is short of ideas. Phase 3: "I asked Dave. He said yes." runs `mentor_log.py tally`; the count shows asks made, yes, no and waiting, and a no is logged as an ask made. No pressure tactics, no asking again after a clear no. Next tool: Sales Conversations or Bring Them Back where the asks are to customers; otherwise the Reframe. Deeper program named: Your Extraordinary Life Program.

Page blocks: headline is the first ask and its day. Figures: "Asks made", "Yes", "No", "Waiting". Picture `circle` with rings "This week", "Next two weeks", "Later"; each person with a short note and `done` once asked. Sections: `table` "Each ask" (Who, The ask, How, By, If it is a no); `copy` "The words" (one `plain` piece per ask); `text` "What a no costs" in the member's words plus the small-favors sentence; `text` "My if-then line"; `text` "Where this comes from".

### 5.2 `buildroom-brian-tracy`: Brian Tracy Methods

`STEPS`: `("intake", "Phase 0"), ("frog", "Phase 1"), ("check-in", "Phase 2"), ("audit", "Phase 3"), ("review", "Phase 4"), ("wrap-up", "Phase 5")`.

- Phase 0: Intake and choose. Phase 1: Frog of the Day (`references/frog-of-the-day.md`). Phase 2: Check in. Phase 3: The Zero-Based Audit (`references/zero-based-audit.md`). Phase 4: Review and yes. Phase 5: Page, hand-off, Business File offer.

**Frog of the Day.** Under ten minutes, six questions. Result: "Frog of the Day.html".

| # | Key | Question | Example answer | Cards |
|---|---|---|---|---|
| 1 | `list` | What is on your plate for today? List everything, in any order. | Estimate for Mrs. Alvarez. Order tile. Call the inspector. Payroll. Fix the website photo. Lunch with Ray. | `bt-plan-in-advance`, `bt-night-before-list` |
| 2 | `sort_ok` | Here is my sort by what happens if each one is not done: A must, B should, C nice, D hand off, E drop. What would you move? | Payroll is an A, it is due today. Drop the website photo. | `bt-consequences`, `bt-abcde` |
| 3 | `one_task` | If you could do only one of the A tasks all day, which would add the most value? | The Alvarez estimate. It is a $14,000 job. | `bt-law-of-three`, `bt-frog-first` |
| 4 | `size` | How long did a task like this take you last time? | The last estimate took 70 minutes. | `bt-frog-first` |
| 5 | `block` | When is your head clearest today, and can you block that time? | 8:30 to 9:45, phone in the truck. | `bt-frog-first` |
| 6 | `next_action` | How will you know it is done? | The estimate is in Mrs. Alvarez's inbox. | `bt-standing-closer` |

Rules special to this tool: the sort uses his rules (A has serious consequences, B mild, C none, D can be handed to someone else, E can be dropped; never a B while an A is open) and the page says once that the A to E wording follows the first edition of his book and is being checked against a current edition. The task is chosen by value, with its payoff shown beside it. The size is the member's own last-time number, not a hopeful one; if it will not fit one block the task is shrunk to a piece that can be finished. The block goes in the member's own clearest hours (offered from §26 or the Year Plan when present, and confirmed). The tool never tells anyone to get up earlier and never says the method is proven to raise output; it says doing it first "helps protect the task from urgent and easy work". Hand-off: when the member uses Command Day, the tool offers to pass the task as one plain line made by `mentor_text.py handoff`, then the member says "Plan my day"; the report event is `handed-off`. Command Day is not changed. Phase 2: "check in" records done or not, one line, and tomorrow's hardest important task, with `mentor_log.py`; a missed day is filled in without comment and the days done are shown. Next tool: the Zero-Based Audit when the list was too long; My Year Plan when there is no goal behind the task. Deeper program named: the One-Day MBA audio program.

Page blocks: headline is the task and its time. Figures: "Time blocked", "Honest size", "Days done". Picture `board` with five groups (A must do, B should do, C nice to do, D hand off, E drop), the chosen task marked `pick`. Sections: `checklist` "Today, in order" (the task first, with the block and done-when in its note); `moves` "Handed off" for D items (do, who, by); `text` "My if-then line"; `text` "Where this comes from".

**Zero-Based Audit.** Result: "Zero-Based Audit.html". At most ten items; each no is handled one at a time.

| # | Key | Question | Example answer | Cards |
|---|---|---|---|---|
| 1 | `items` | List what you are in right now: customers, offers, products, people you work with, projects, commitments, expenses. Five to ten is plenty. | The Tuesday night class. The maintenance plan. The yellow pages ad. The Brightwood account. The second storage unit. | `bt-zero-based`, `bt-zero-based-areas` |
| 2 | `verdicts` | For each one: knowing what you now know, would you start this again today? Yes, no, or not sure. | Tuesday class: not sure. Yellow pages ad: no. Brightwood: no. Storage unit: no. Maintenance plan: yes. | `bt-zero-based` |
| 3 | `decisions` | For this no: stop, hand off, shrink, renegotiate, or keep on trial? | Yellow pages ad: stop. | `bt-after-a-no` |
| 4 | `cost` | What does staying in it cost you each month, in time, money or peace of mind? | $310 a month and no calls I can trace to it. | `bt-after-a-no` |
| 5 | `first_step` | What is the first step out, and by what date? | Email the rep to cancel by January 15. | `bt-after-a-no`, `bt-standing-closer` |
| 6 | `freed` | What does the freed time or money go to? | The $310 goes to the Google listing photos. | `bt-stop-doing` |
| 7 | `next_action` | Of all of these, which one action will you take first, when, and how will you know it is done? | Cancel the ad Monday at 8. Done when I have the cancellation email. | `bt-standing-closer` |

Questions 3 to 6 repeat for each no. A "not sure" becomes a trial with one minimum result, one date and the agreed action if it is missed, written on the page. Rules special to this tool: before the verdicts the tool says that stopping something that no longer fits is a sound business decision and says nothing bad about the person who started it. It asks the forward question first and never asks what has been spent. S6 holds: when an item is a marriage, a named person, or a legal or financial step, or when the member asks "should I", the tool does not advise; it records the member's own decision in their words and names who to talk to (a lawyer, an accountant, a counselor, an employment adviser). It never repeats his view that a no cannot be saved. The page ends in a stop-doing list. Next tool: Frog of the Day; SOP Creator or Hiring Kit for a "hand off"; Cash Check for an expense. Deeper program named: the One-Day MBA audio program.

Page blocks: headline counts the member's own decisions and the first date. Figures: "Looked at", "Would start again", "Would not", "On trial". Picture `shift`, one row per no (about: the item; before: what staying costs; after: the decision, first step and date). Sections: `table` "Everything I looked at" (Item, Start again today?, Decision, First step, By); `checklist` "My stop-doing list"; `text` "On trial" (minimum result, date, agreed action); `moves` "First steps out"; `text` "My if-then line"; `text` "Where this comes from", ending "This page records your decisions. It is not legal, financial or relationship advice."

### 5.3 `buildroom-year-plan`: My Year Plan

`STEPS`: `("intake", "Phase 0"), ("now-purpose", "Phase 1"), ("goals", "Phase 2"), ("plan", "Phase 3"), ("practice", "Phase 4"), ("wrap-up", "Phase 5"), ("check-in", "Phase 6")`.

- Phase 0: Intake, the year, the pass. `mentor_run.py year` gives the year; the tool says "This plan is for 2027. Say so if you want a different year." It runs the full pass (about 25 minutes, 21 questions) unless the member says "I have 15 minutes", "event mode" or the like, which runs the event pass (about 12 minutes, 12 questions). Opened in March, it plans from today to December 31 and treats that as a fresh start.
- Phase 1: Where I am now, and purpose (parts 1 and 2).
- Phase 2: What I want, the breakthrough goal, ten written goals (parts 3 and 4).
- Phase 3: The plan for the lead goal, and money jars (parts 5 and 6).
- Phase 4: Daily practice, weekly review, then review and yes (parts 7 and 8).
- Phase 5: The page, the Business File offer, next tool.
- Phase 6: Coming back: check in and weekly review (`references/check-in.md`).

Each part opens with whose teaching it is. Full pass (`references/year-plan.md`), question by question:

| # | Part | Key | Question | Example answer | Cards |
|---|---|---|---|---|---|
| 1 | 1 Now | `wins` | What are three things that went right for you last year? Small ones count. | Kept Tuesdays free for estimates. Hired Maria part time in May. Paid off the van in October. | `jc-positive-past` |
| 2 | 1 Now | `lessons` | What are three things you would do differently, knowing what you know now? | Quote before I start, not after. No jobs more than 40 minutes away. Send invoices the same day. | `bt-review-questions` |
| 3 | 2 Purpose | `qualities` | Which two qualities would people who know you well name first? | Patient and straight-talking. | `jc-life-purpose` |
| 4 | 2 Purpose | `expression` | How do you most enjoy using those two with other people? | Teaching new homeowners what to watch for, and fixing it right the first time. | `jc-life-purpose` |
| 5 | 2 Purpose | `ideal` | If things were working the way you think they should, what would that look like, in a sentence or two? | Families would not be scared of their own houses. They would know who to call and what it should cost. | `jc-life-purpose` |
| 6 | 2 Purpose | `purpose` | Here is one sentence made only from your words. What would you change? | Change "help" to "teach". | `jc-life-purpose` |
| 7 | 3 Want | `areas` | Jack Canfield's vision worksheet names seven areas: Financial, Career and Business, Free Time, Health, Relationships, Personal Life, Making a Difference. For this year, what is one thing you want in each? One line each. Skip any. | Financial: $9,000 a month take-home. Business: two crews. Free time: every other Friday off. Health: walk 30 minutes, five days. | `jc-seven-areas`, `jc-101-goals` |
| 8 | 3 Want | `breakthrough` | Which one of these, if you reached it, would move the most other things forward? Say it as how much, by when. | I will have two crews working and $40,000 a month in sales by October 31, 2027. | `jc-breakthrough-goal`, `jc-how-much-by-when` |
| 9 | 4 Goals | `ten_goals` | Write ten goals for this year. Start each with "I", as if it is already true, and put a date on it. I can turn your seven answers into a first draft. | I earn $9,000 a month take-home by June 30, 2027. I take every other Friday off from March 5, 2027. | `bt-ten-goals` |
| 10 | 4 Goals | `lead_goal` | If you could have just one of the ten within 24 hours, which would change the most? And which one or two others stay active now? | The second crew. The Friday off and the walking stay active. | `bt-one-major-goal` |
| 11 | 5 Plan | `obstacles` | What stands between you and that goal? Name the biggest thing, including the one inside you. | I do not trust anyone else to quote. And cash for a second van. | `bt-goal-plan-sheet` |
| 12 | 5 Plan | `skills` | What will you need to know or get better at? | Writing a job description. Reading my profit and loss sheet. | `bt-goal-plan-sheet` |
| 13 | 5 Plan | `people` | Whose help will you need? | My accountant. Dave at the supply house. My wife, for the Friday plan. | `bt-goal-plan-sheet` |
| 14 | 5 Plan | `steps` | List every step you can think of, in any order. I will put them in order with you and mark the three that matter most. | Post the ad. Price a used van. Write the quoting checklist. Talk to the bank. | `bt-goal-plan-sheet`, `bt-law-of-three` |
| 15 | 5 Plan | `next_action` | What is the first step, which day this week will you do it, and how will you know it is done? | Thursday at 7 I post the job ad. Done when the ad is live and I have the link. | `bt-standing-closer` |
| 16 | 5 Plan | `if_then` | Here is your if-then line. Type it in your own words. | If it is Thursday at 7 and my coffee is poured, then I will open the job site and post the ad. | (ours) |
| 17 | 6 Jars | `jars_income` | This part is optional. T. Harv Eker teaches splitting each deposit into six jars. Want to see your own number split his way? If yes, what is a typical month of income, and is that before or after tax? Say skip to move on. | About $7,500 a month, before tax. | `harv-jars-1`, `harv-jars-2`, `harv-jars-3` |
| 18 | 7 Practice | `best_hours` | When in the day is your head clearest? | 6:30 to 8:30, before the phones start. | `bt-frog-first`, `bt-plan-in-advance` |
| 19 | 7 Practice | `five_actions` | What are five small things you could do in the next 24 hours toward the second crew? They can be simple. | Call Dave. Draft the ad. Ask Maria who she knows. Price one van. Block Thursday at 7. | `jc-rule-of-5` |
| 20 | 7 Practice | `rest_days` | Which days of the week are days off from this practice? Two is a good number. | Saturday and Sunday. | (ours) |
| 21 | 8 Review | `review_slot` | Which day and time will you look back at the week for 30 minutes? And, if you like, one person you respect to send a short note to. | Sunday at 7 at the kitchen table. I would send it to my brother Ray. | `jc-weekly-review` |

Handling inside the full pass: a "stop" goal is rewritten as a "do" goal in the member's words and confirmed. If the answer to question 10 is not the breakthrough goal of question 8, the tool names the difference and the member decides which is the lead goal. For each extra active goal it asks once whether it competes with the lead goal for the same hours or money, and which wins. The ten goals are all kept on the page; at most three are marked active and the rest read "written, waiting". If question 17 gives gross income, one follow-up asks what share goes to a tax jar first (he teaches at least 20 percent for the self-employed; the member's accountant sets the real number), then `mentor_run.py jars` does the arithmetic. S7 is said before the numbers are shown. A "not this year" line lists what the member chose to leave out, in their words.

Event pass (`references/event-pass.md`): twelve questions, counted aloud as "Question 3 of 12". Everything skipped is listed on the page under "To finish later".

| # | Key | Question | Example answer |
|---|---|---|---|
| 1 | `wins`, `lessons` | Name one win from last year and one thing you would do differently. | Win: hired Maria. Differently: quote before I start. |
| 2 | `qualities` | Which two qualities would people who know you well name first? | Patient and straight-talking. |
| 3 | `expression` | How do you most enjoy using those two with other people? | Teaching homeowners what to watch for. |
| 4 | `breakthrough` | What is the one goal that would move the most this year? Say it as how much, by when. | Two crews and $40,000 a month in sales by October 31, 2027. |
| 5 | `ten_goals` | Name three more goals for this year, each starting with "I" and with a date. You will write the full ten later. | I take every other Friday off from March 5. I walk 30 minutes five days a week from January 4. I earn $9,000 a month by June 30. |
| 6 | `obstacles` | What is the biggest thing in the way, including the one inside you? | I do not trust anyone else to quote. |
| 7 | `next_action` | What is the first step, which day this week, and how will you know it is done? | Thursday at 7 I post the job ad. Done when it is live. |
| 8 | `if_then` | Here is your if-then line. Type it in your own words. | If it is Thursday at 7 and my coffee is poured, then I will post the ad. |
| 9 | `best_hours` | When in the day is your head clearest? | 6:30 to 8:30. |
| 10 | `five_actions` | What are five small things you could do in the next 24 hours toward that goal? | Call Dave. Draft the ad. Ask Maria. Price a van. Block Thursday at 7. |
| 11 | `review_slot` | Which day and time will you look back at the week? | Sunday at 7. |
| 12 | `reviewed` | Here is your page in words. Is it right? Say yes, or tell me what to change. | Yes. |

To finish later in the event pass: two more wins and lessons, the third purpose question, the seven areas, the full ten goals, skills, people, the ordered steps, the money jars, the rest days (two are assumed and labeled "assumed"), the person to report to. The purpose sentence is drafted from questions 2 and 3 and shown in question 12. The suite counts the numbered rows of `event-pass.md`, the event fields in `mentor_defs.py` and the questions in the event example's `transcript.json`: each must be 12 or fewer.

Phase 6. "Check in" (`mentor_log.py checkin`): one line for today, the days done, and tomorrow's hardest important task named. When more than one practice is active on this computer (Year Plan, Frog, the Harv habit), a bare "check in" asks which, once. After a gap the missing days are filled in without comment; the tool says what was kept ("You have done this 17 of the last 21 days"), asks one neutral question ("What got in the way yesterday?") and goes straight to today. "Year plan weekly review": what was done, what was missed and why, one change for next week; his six questions are offered for a longer look; an optional short note is drafted for the chosen person (the member sends it). Any Monday or first of the month is offered as a restart point.

Pages. "My Year Plan 2027.html" (the year in the title is the plan year): headline is the lead goal in the member's words; lede is the purpose sentence; figures "Plan year", "Lead goal by", "Active goals: 3 of 10", "First step". Picture `path`: the ordered steps with dates, the first marked `now`. Sections, each titled with whose teaching it is:

1. `text` "Where I am now (your words; the look back is ours)": three wins, three lessons.
2. `table` "What I want this year (areas from Jack Canfield's vision worksheet)": Area, What I want.
3. `checklist` "My ten goals (Brian Tracy's ten-goal exercise)": group "Active now" (at most three, the lead goal first) and group "Written, waiting".
4. `table` "What it will take (Brian Tracy's planning sheet)": Obstacles, Skills, People.
5. `moves` "First steps": do, why, who, by; the first row is the next action with its done-when.
6. `bars` "Money jars (T. Harv Eker's six jars; optional)": one bar per jar in dollars from the member's own figure, the percent in the note, and the note "Percentages are his guideline. Dollar amounts come from the income figure you gave. Not financial advice."
7. `checklist` "Daily practice (Brian Tracy: the hardest important task first. Jack Canfield: five small actions)": the task block in the member's best hours, the five actions, the rest days.
8. `text` "My if-then line and my weekly review": the line, the day and time, the three review questions.
9. `text` "Where this comes from": the credit line of every card used, grouped by mentor; the sentence on our own structure from 4.4; "Lines in your words: the headline, the purpose, every goal, every step and every answer in the tables. Headings, credits and notes are ours."; "To finish later"; anything assumed; "Not this year".

"My Year Plan Check-ins.html" is written by `mentor_log.py page-json` and built with the page kit. The plan page must print on one or two sheets; the checker's `long` rule and the print check in Milestone 8 hold it there, and content is cut before type is shrunk.

Next tool: Frog of the Day for the daily task, or Command Day where the member already uses it; Harv Eker Methods "Set up my Six Jars" when jars were skipped; the Ask List when the plan needs other people. Deeper programs named: Your Extraordinary Life Program, the One-Day MBA audio program, the Wealth Builder jars series.

### 5.4 `buildroom-harv-eker`: Harv Eker Methods

`STEPS`: `("intake", "Phase 0"), ("choose", "Phase 1"), ("teach", "Phase 2"), ("draft", "Phase 3"), ("review", "Phase 4"), ("wrap-up", "Phase 5"), ("check-in", "Phase 6")`.

How twelve workflows fit in seven phases: Phase 1 is the menu and Phases 2 to 5 are one run pattern that every workflow follows. The workflows are data: one row in `references/workflows.md`, one file `references/cards-<id>.md`, one entry in `mentor_defs.py`.

- Phase 0: Intake. Read the Business File and `Mentors/harv-eker/`. List any open runs (`mentor_run.py list`). Say the guide line.
- Phase 1: Choose a lesson. Read `references/workflows.md`. When the member is unsure, offer the three or four that fit what they said; never the whole list of twelve.
- Phase 2: Teach and ask. Load only `references/cards-<id>.md` for the chosen workflow. It holds the workflow's steps text, its fields in order, an example answer for each, and its three cards. Follow the steps text: it says which card to teach before which question. Teach, credit "T. Harv Eker" and the course as the card gives it, ask one question, save after every answer.
- Phase 3: Draft and resolve. Draft the named result. Name what is missing or contradicts; the member resolves it. Label what is assumed. A doubt that does not block is recorded as untested, with a step to test it. "A reframe is simply another practical way to view the obstacle."
- Phase 4: Review and yes. The yes is the member's own confirmation that they read it, not proof of anything.
- Phase 5: Page, Business File offer, the next workflow, and the deeper program in the source's own words ("This workflow draws on SOIP."), with no price and no sales language.
- Phase 6: The 30-day habit check-in. Each daily visit records one dated line (done or not, the amount managed, declaration yes or no) with `mentor_log.py`, and reports the days done. The run stays open for the 30 days and is completed only when the member has read the full log.

The twelve, ported with ids, versions, field keys, card ids and next exactly as the source has them (the fixture test compares them):

| Id (version) | Title | Result | Fields before `next_action` | Cards | Next | Picture | Other sections |
|---|---|---|---|---|---|---|---|
| `direction` (3) | Get clear on my purpose | Mission and vision statement | `career_messages`, `approval_source`, `mission_statement`, `vision_snapshot` | `harv-clearing-1`, `harv-mission-1`, `harv-vision-1` | `focus` | `shift` | `text`, `moves` |
| `focus` (3) | Get unstuck | Obstacle and action brief | `obstacle`, `reframe`, `action` | `harv-falseself-1`, `harv-mindfrick-1`, `harv-unconditional-1` | `habit` | `shift` | `moves` |
| `blueprint` (1) | Audit my money blueprint | Money blueprint audit and declarations | `verbal_programming`, `modeling`, `specific_incidents`, `wealth_file_contrast` | `harv-blueprint-1`, `harv-conditioning-1`, `harv-declarations-mm-1` | `jars` | `shift` | `table`, `checklist` |
| `jars` (1) | Set up my Six Jars | Six Jars allocation plan | `monthly_take_home`, `tax_set_aside`, `jar_accounts`, `percentage_adjustments`, `ltss_goals` | `harv-jars-1`, `harv-jars-2`, `harv-jars-3` | `weekly` | `bars` | `table`, `moves` |
| `idea` (1) | Find a million-dollar idea | Scored idea shortlist | `field_you_love`, `problems_noticed`, `improvement_angles`, `timing_and_hunger`, `shortlist_scores` | `harv-idea-1`, `harv-idea-2`, `harv-idea-3` | `offer` | `spread` | `text`, `moves` |
| `offer` (3) | Build my offer | Offer one-pager | `who`, `problem_and_promise`, `front_end`, `back_end`, `price_logic` | `harv-offer-1`, `harv-offer-2`, `harv-offer-3` | `marketing` | `ladder` | `text`, `moves` |
| `marketing` (3) | Market my offer | Campaign brief and first draft asset | `offer_and_buyer`, `usp`, `medium`, `back_end`, `draft_asset` | `harv-marketing-1`, `harv-marketing-2`, `harv-marketing-3` | `workshop` | `path` | `table`, `copy`, `moves` |
| `negotiation` (3) | Prepare a negotiation | Negotiation prep sheet | `situation`, `objective_and_chips`, `walk_away`, `chosen_tactics` | `harv-negotiation-1`, `harv-negotiation-2`, `harv-negotiation-3` | `weekly` | `board` | `script`, `moves` |
| `workshop` (1) | Design a workshop or training | Workshop outline and monetization plan | `topic`, `audience_and_format`, `opening`, `monetization` | `harv-workshop-1`, `harv-workshop-2`, `harv-workshop-3` | `marketing` | `clock` | `table`, `moves` |
| `leadership` (1) | Lead and communicate | Leadership commitment and talk outline | `objective`, `accountability_gap`, `pending_decision`, `talk_main_point`, `talk_outline` | `harv-leadership-1`, `harv-leadership-2`, `harv-leadership-3` | `weekly` | `path` | `text`, `moves` |
| `weekly` (3) | Weekly wealth review | Weekly wealth scorecard | `jar_deposits`, `declarations_done`, `actions_kept`, `actions_missed`, `next_week_commitment` | `harv-jars-1`, `harv-declarations-1`, `harv-accountability-1` | `habit` | `bars` | `table`, `moves` |
| `habit` (1) | 30-day wealth habit | 30-day wealth habit plan and check-in log | `daily_practice`, `trigger_time`, `start_date`, `fallback_rule`, `checkin_log` | `harv-habit-1`, `harv-declarations-2`, `harv-action-1` | `weekly` | `scores` | `checklist`, `table` |

Every page also has `text` "My if-then line" and `text` "Where this comes from" (the three cards' `Source` lines, their versions, and the four rubric lines turned into a short "How to judge this page" list). The builder confirms each picture block's fields with `show_page.py fields <block>` and falls back to `path` if one does not fit.

What changes in the port, each a decision in `GOAL.md` or section 10:

- "member" and "buyer" in steps and prompts become "you" (Studio wording). Field keys are untouched.
- The streak: the source counts consecutive days from text and resets. Here `mentor_log.py` counts days done, which never reset (H3).
- Saved context: the Business File (read, offered, asked) and `Mentors/harv-eker/`. Nothing is sent to the connector (H2).
- `weekly`, field `actions_missed`: the prompt "how did you create that result?" becomes "what did you do or not do that led to it?", so it names a behavior and never says "you created this". The card keeps his question as his teaching. "Missing results" are kept apart from "failure" on the scorecard.
- The source's retired cards are filtered out; a workflow can only cite the 35.
- Declarations stay inside the Harv workflows as his practice, with no claim about what they do. The `affirm` rule is off for this tool only.
- Money: S7 before any number. The percentages (55, 10, 10, 10, 10, 5, and a tax jar of at least 20 percent of gross for the self-employed) are shown as his guideline. `harv-rules.md` lists the questions the tool does not answer (where to invest, what is deductible, whether to take a loan, what a business is worth) and the line it gives instead. `focus` and `blueprint` say once that a reflective exercise is not care from a licensed professional. `negotiation` never invents a fact about the other side.
- The title "Find a million-dollar idea" is his lesson's name. It stays a workflow title inside the skill, with the line "the name of his lesson, not a forecast", and appears on no guide card, no Skydive part and no release row.
- The word "mindfrick" is his coined term. It appears once in that card's teaching, in quotation marks, as his word.
- No gate: every member can run the tool (H5). The one place a gate could go later is the first lines of Phase 0, and it is not built.

---

## 6. Registration text (Milestone 7)

### 6.1 Names and phrases for the guide

| Slug | Name | Main phrase | Spanish main phrase | Category |
|---|---|---|---|---|
| `year-plan` | My Year Plan | Plan my year | Planea mi año | `think` |
| `brian-tracy` | Brian Tracy Methods | Frog of the day | Mi rana del día | `think` |
| `jack-canfield` | Jack Canfield Methods | Change my response | Cambia mi respuesta | `think` |
| `harv-eker` | Harv Eker Methods | Start a Harv lesson | Empieza una lección de Harv | `think` |

Why these: a name or phrase with "session" becomes "build" in Studio connector files, so "Methods". A main phrase that is only a person's name would be the same in both languages and fail connector 691. "Frog of the day" does not match "Eat That Frog". Each new card is marked new (seventh item 1).

More phrases on each card (each must be unique across all 57 cards and route to its own tool):

- `year-plan`: "Year plan event mode", "I have 15 minutes for my year plan", "Check in on my year plan", "Year plan weekly review", "Set my goals for the year". Spanish: "Plan del año, modo evento", "Tengo 15 minutos para mi plan del año", "Registra mi día en mi plan del año", "Revisión semanal de mi plan del año", "Fija mis metas del año".
- `brian-tracy`: "Eat that frog", "Check in on my frog", "Zero-based audit", "Would I start this again today?", "What should I stop doing?". Spanish: "Trágate ese sapo", "Registra mi rana de hoy", "Auditoría base cero", "¿Lo empezaría otra vez hoy?", "¿Qué debería dejar de hacer?".
- `jack-canfield`: "E plus R equals O", "Reframe what happened", "Build my ask list", "I am afraid to ask", "Log an ask". Spanish: "E más R igual a O", "Replantea lo que pasó", "Haz mi lista de peticiones", "Me da miedo pedir", "Registra una petición".
- `harv-eker`: "Set up my six jars", "Audit my money blueprint", "Start my 30-day wealth habit", "Weekly wealth review", "Prepare a negotiation", "Check in on my wealth habit". Spanish: "Configura mis seis frascos", "Revisa mi programación del dinero", "Empieza mi hábito de riqueza de 30 días", "Revisión semanal de riqueza", "Prepara una negociación", "Registra mi hábito de riqueza".

"Review my week" and "Plan my week" already belong to other tools and are not used. If the connector suite shows any phrase above taken or misrouted, change the phrase, not the other tool's rule.

`NEEDS` rules, kept narrow so no existing phrase moves (connector 253 to 258 must still pass, and the phrase lists in the commandday, youtube and idealab suites):

- `year-plan`: year plan, plan for the year, yearly or annual plan, goals for (the, this, next, my) year, new year goals, resolutions; plan anual, plan del año, metas (del, para el) año, propósitos de año nuevo.
- `brian-tracy`: frog, sapo, rana, brian tracy, zero based, base cero, start this again, stop doing, dejar de hacer.
- `jack-canfield`: canfield, e + r = o in its spellings, reframe, replantear, ask list, lista de peticiones, afraid or scared to ask, miedo (de, a) pedir.
- `harv-eker`: harv, eker, jars, frascos, money blueprint, wealth habit, hábito de riqueza, millionaire mind.

`NOT_FOR`: add a rule only if a new tool shows up first for an existing tool's phrase.

The suite's plain-phrase lists for Definition of Done item 2 (at least six per tool per language, none an exact card phrase), checked with `server.find_sessions`: the builder writes them in `tests/mentors/run_tests.py` from the needs above, for example "help me set goals for next year", "I want a one page plan for the year", "what is my frog today", "would I start this business again", "something happened and I handled it badly, Canfield style", "I never ask for what I want", "split my income into jars", "work on my money blueprint", and their Spanish forms.

### 6.2 The other registration places (all in Milestone 7, formats as in `conventions-and-port.md` section 2)

- `connector/usage.py` `STEPS`: the four entries in section 5.
- `connector/guide.html`: four `TOOLS` rows, four `TOOLS_ES` entries (phrase, description and extra phrases all different from English), `NEEDS` rules, `<span id="n1">57</span>`, `<b id="upd">` and `const UPDATED` set to the release date. Card text names the mentor, says "a guide to his teaching", has no "session", no "vault", no dash, no promise.
- `connector/skydive.html` `SKY`: four parts, each starting ` ["slug","Name","Main phrase",` with the five lines. Only the `brian-tracy` part may contain "Brian Tracy". No " - ".
- `skills/buildroom-autopilot/scripts/autopilot.py` `TOOLS`: four `needs_you` tuples, for example `("year-plan", "My Year Plan", "Plan my year", "needs_you", "the purpose, the goals and the numbers are yours to say")`. `references/autopilot-method.md`: the four names added to the "Needs you" row.
- `skills/buildroom-os/references/roadmap.md`: one short subsection "Mentor tools" with four rows, and four trigger lines. Lines are added; no existing sentence is reworded.
- `skills/buildroom-os/scripts/vault_notes.py`: four `TOPICS` entries using kinds that already exist in the table; lines 10 and 165 say 57. `references/vault-step.md`: the topics table regenerated with `vault_notes.py topics --markdown`.
- `README.md` and `rollout/MEMBER-README.md`: four table rows; `README.md` line 18 says "fifty-seven". No new row mentions Skydive.
- `rollout/BuildRoom_OS_Quick_Start.html`: four rows.
- `rollout/universal/CLAUDE.md`: "Fifty-seven skills live in this folder"; four list entries such as `` `buildroom-year-plan` (§1, §8, §13; folder `Mentors/year-plan/`) ``; one rule bullet: "**Mentor tools:** My Year Plan and the Brian Tracy, Jack Canfield and Harv Eker tools are guides to each teaching, never the mentor; they promise no result, give no investment, tax, legal or medical advice, and keep plans and logs in `Mentors/`."
- `rollout/universal/START-HERE.md`: "fifty-seven skills" in both places; four phrase rows.
- `shared/business-file-protocol.md` line 3: "57 standalone sessions"; then `bash build-skills.sh dist`.
- `sync-look.py` `SHOW`: the four skill names added.
- `brand/STUDIO.md`: one dated build note. `brand/studio.json`: no edit expected.
- `rollout/releases/README.md`: one new top row, starting `` | `BuildRoom_OS_2026-12-31` (connector only, no download) | 2026-12-31 | Fifty-seven tools on the connector. **New: four mentor tools.** `` and containing, word for word: `"Plan my year"`, `"Frog of the day"`, `"Change my response"`, `"Start a Harv lesson"`, `a guide to each teaching, never the mentor`, `needs a check against a licensed edition`, `not financial, tax, legal or medical advice`, `there is no new download`. It says plainly what was not tested (no run with a real member; Spanish checked by reading, not by a native speaker; pages not checked on every phone). No dash, no " - ", no "guarantee", no "you will get, make or earn", no "Skydive", no ".zip" in the first cell.

The release date is the day Milestone 7 is committed. Everything in this plan assumes 2026-12-31; if the day has changed, use the real date everywhere (row, `UPDATED`, `upd`, the Spanish long date).

Not edited: `connector/server.py`, `brand/studio-overlay/payments.patch`, `connector/start.html`, `skills/buildroom-command-day/**`, `skills/buildroom-idea-lab/**`, the navigator's Case 3, `INSTRUCTIONS`, `BUSINESS-FILE-SPEC.md`, `templates/BUILDROOM_BUSINESS_FILE.md`.

---

## 7. Changes to existing tests: the complete list

Rules for the builder: change only the lines below; every change is in place, so no file gains or loses a line (this keeps the two `payments.patch` hunks anchored at `tests/connector/run_tests.py` lines 1425 and 1887 valid). A check's label or comment may be brought up to date only on a line that is already being changed. Lines that hold the date 2026-12-23 as test data are not touched: `tests/boardroom/run_tests.py:197`, `tests/commandday/run_tests.py:2613` and `2614`, `tests/social/run_tests.py:2704` to `2706`, and everything under `tests/customercare/`.

### 7.1 The name ban: `tests/connector/run_tests.py:485`

Line 362 (the connector's own text) is not changed. Command Day's, Idea Lab's, Book Builder's, Webinar Builder's and Speaking Engine's own bans are not changed.

Before:

```
              and not re.search(r"Brian Tracy|Eat That Frog|Launch ?Lab|LaunchPad|\bn8n\b|\bZapier\b|\bMake\.com\b|download the zip|unzip", new_text, re.I), re.findall("[^\n]{0,30}[\u2012-\u2015\u2212][^\n]{0,30}", new_text)[:3])
```

After:

```
              and not re.search(r"Brian Tracy|Eat That Frog|Launch ?Lab|LaunchPad|\bn8n\b|\bZapier\b|\bMake\.com\b|download the zip|unzip", re.sub(r'(?ms)^ \["brian-tracy",.*?(?=^ \[|^\];)', "", new_text, count=1), re.I), re.findall("[^\n]{0,30}[\u2012-\u2015\u2212][^\n]{0,30}", new_text)[:3])
```

What it does: before the name search, it removes exactly one thing from the text, the Skydive part whose slug is `brian-tracy` (from its first line to the line before the next part). Everything else on the Skydive page, and every line that mentions Skydive in the six other files, is still searched for both names. The dash search on line 484 still covers the whole text, the new part included. The pattern was tried on the real file with an existing slug and removes one whole part and nothing more. The commit message records that the name was "retired" in the test's own word and is now used with the owner's stated permission.

### 7.2 The newest release rows: `tests/connector/run_tests.py:842` to `849` and `851`

Before (lines 842 to 849):

```
        check("whats_new: the newest release first: Customer Care, fifty-three tools, connector only, and what is not confirmed said plainly",
              wn[0].startswith("| `BuildRoom_OS_2026-12-23` (connector only, no download)") and "Fifty-three tools" in wn[0] and '"Answer this customer"' in wn[0] and '"Set up my customer care"' in wn[0]
              and "never sends without your yes" in wn[0] and "has not been run on a real GoHighLevel account" in wn[0] and "not legal advice" in wn[0] and "there is no new download" in wn[0] and ".zip" not in wn[0].split("|")[1]
              and len(wn) == 4 and not re.search("[\u2012-\u2015\u2212]| - ", wn[0]) and not re.search(r"guarantee|you will (get|make|earn)", wn[0], re.I), wn[0][:80])
        check("whats_new: then Cash Check, Margin Check and the local path, still fifty-two tools in its own row",
              wn[1].startswith("| `BuildRoom_OS_2026-12-22` (connector only, no download)") and "Fifty-two tools" in wn[1] and '"Check my cash"' in wn[1] and '"Check my margins"' in wn[1] and '"I run a shop"' in wn[1]
              and "have not been checked against a real download" in wn[1] and "Neither tool gives tax, legal or lending advice" in wn[1] and "there is no new download" in wn[1] and ".zip" not in wn[1].split("|")[1]
              and not re.search("[\u2012-\u2015\u2212]", wn[1]) and not re.search(r"guarantee|you will (get|make|earn)", wn[1], re.I), wn[1][:80])
```

After (the same eight lines; every old assertion is kept, moved down one row):

```
        check("whats_new: the newest release first: the four mentor tools, fifty-seven tools, connector only, and what is not confirmed said plainly",
              wn[0].startswith("| `BuildRoom_OS_2026-12-31` (connector only, no download)") and "Fifty-seven tools" in wn[0] and '"Plan my year"' in wn[0] and '"Frog of the day"' in wn[0] and '"Change my response"' in wn[0] and '"Start a Harv lesson"' in wn[0]
              and "a guide to each teaching, never the mentor" in wn[0] and "needs a check against a licensed edition" in wn[0] and "not financial, tax, legal or medical advice" in wn[0] and "there is no new download" in wn[0] and ".zip" not in wn[0].split("|")[1]
              and len(wn) == 4 and not re.search("[\u2012-\u2015\u2212]| - ", wn[0]) and not re.search(r"guarantee|you will (get|make|earn)", wn[0], re.I), wn[0][:80])
        check("whats_new: then Customer Care, fifty-three tools, then Cash Check, Margin Check and the local path, fifty-two tools, each in its own row",
              wn[1].startswith("| `BuildRoom_OS_2026-12-23` (connector only, no download)") and "Fifty-three tools" in wn[1] and '"Answer this customer"' in wn[1] and '"Set up my customer care"' in wn[1] and "never sends without your yes" in wn[1] and "has not been run on a real GoHighLevel account" in wn[1] and "not legal advice" in wn[1] and " - " not in wn[1]
              and wn[2].startswith("| `BuildRoom_OS_2026-12-22` (connector only, no download)") and "Fifty-two tools" in wn[2] and '"Check my cash"' in wn[2] and '"Check my margins"' in wn[2] and '"I run a shop"' in wn[2] and "have not been checked against a real download" in wn[2] and "Neither tool gives tax, legal or lending advice" in wn[2]
              and all("there is no new download" in r and ".zip" not in r.split("|")[1] and not re.search("[\u2012-\u2015\u2212]", r) and not re.search(r"guarantee|you will (get|make|earn)", r, re.I) for r in wn[1:3]), wn[1][:80])
```

Line 851, before:

```
        wn = wn[2:] + [l for d in ("15", "14") for l in rel_rows if l.startswith("| `BuildRoom_OS_2026-12-" + d + "`")]
```

After (so lines 852 to 863 see the same four rows as today and stay unchanged):

```
        wn = wn[3:] + [l for d in ("16", "15", "14") for l in rel_rows if l.startswith("| `BuildRoom_OS_2026-12-" + d + "`")]
```

### 7.3 Counts, dates and row positions

"53 to 57" means the number only; "word" means `fifty-three` to `fifty-seven` with the same capital letter.

| File and line | Before (the part that changes) | After |
|---|---|---|
| `tests/autopilot/run_tests.py:759` | `"53 standalone sessions" in proto` | `"57 standalone sessions" in proto` |
| `tests/autopilot/run_tests.py:760` | `len(on_disk) == 53` | `len(on_disk) == 57` |
| `tests/blueprint/run_tests.py:488` | `"Fifty-three skills" in cl` | `"Fifty-seven skills" in cl` |
| `tests/blueprint/run_tests.py:489` | `"fifty-three skills" in sh` | `"fifty-seven skills" in sh` |
| `tests/blueprint/run_tests.py:493` | `"53 standalone sessions" in rd(` | `"57 standalone sessions" in rd(` |
| `tests/blueprint/run_tests.py:495` | `len(skills) == 53` | `len(skills) == 57` |
| `tests/brand/run_tests.py:465` | `'<span id="n1">53</span>' in guide` | `'<span id="n1">57</span>' in guide` |
| `tests/brand/run_tests.py:466` | `(p / "SKILL.md").exists()]) == 53` | `... == 57` |
| `tests/comeback/run_tests.py:216` | `'<span id="n1">53</span>' in guide` | `'<span id="n1">57</span>' in guide` |
| `tests/commandday/run_tests.py:248` | `len(skills) == 53 and len(copies) == 53` | `len(skills) == 57 and len(copies) == 57` |
| `tests/commandday/run_tests.py:1566` | `len(skills) == 53` | `len(skills) == 57` |
| `tests/commandday/run_tests.py:1567` | `'<span id="n1">53</span>' in guide` | `'<span id="n1">57</span>' in guide` |
| `tests/commandday/run_tests.py:1645` | `"Fifty-three skills live in this folder" in cl` | `"Fifty-seven skills live in this folder" in cl` |
| `tests/commandday/run_tests.py:1648` | `sh.count("fifty-three skills") == 2` | `sh.count("fifty-seven skills") == 2` |
| `tests/commandday/run_tests.py:1662` | `"53 standalone sessions" in proto` | `"57 standalone sessions" in proto` |
| `tests/commandday/run_tests.py:1672` | `top = rel[6] if len(rel) > 6 else ""` | `top = rel[7] if len(rel) > 7 else ""` |
| `tests/commandday/run_tests.py:1676` | `len(rel) > 7 and rel[7].startswith("| \`BuildRoom_OS_2026-11-21.zip\`` | `len(rel) > 8 and rel[8].startswith("| \`BuildRoom_OS_2026-11-21.zip\`` |
| `tests/connector/run_tests.py:247` | `'const UPDATED = "2026-12-23"' in guide_html` | `'const UPDATED = "2026-12-31"' in guide_html` |
| `tests/connector/run_tests.py:419` | `len(every) == 53` | `len(every) == 57` |
| `tests/connector/run_tests.py:427` | `len(rows) == 53` | `len(rows) == 57` |
| `tests/connector/run_tests.py:443` | `== len(slugs) == 53` | `== len(slugs) == 57` |
| `tests/connector/run_tests.py:450` | `n_skills == 53` | `n_skills == 57` |
| `tests/connector/run_tests.py:786` | label only: `each of the 53 tools` | `each of the 57 tools` |
| `tests/idealab/run_tests.py:3861` | `'<span id="n1">53</span>' in guide` | `'<span id="n1">57</span>' in guide` |
| `tests/idealab/run_tests.py:3880` | `"Fifty-three skills live in this folder" in` | `"Fifty-seven skills live in this folder" in` |
| `tests/idealab/run_tests.py:3881` | `(p / "SKILL.md").exists()]) == 53` | `... == 57` |
| `tests/social/run_tests.py:4646` | `len(on_disk) == 53` | `len(on_disk) == 57` |
| `tests/social/run_tests.py:4651` | `'<span id="n1">53</span>' in guide` | `'<span id="n1">57</span>' in guide` |
| `tests/social/run_tests.py:4686` | `"Fifty-three skills live in this folder" in cl` | `"Fifty-seven skills live in this folder" in cl` |
| `tests/social/run_tests.py:4689` | `sh.count("fifty-three skills") == 2` | `sh.count("fifty-seven skills") == 2` |
| `tests/social/run_tests.py:4711` | `"53 standalone sessions" in proto` | `"57 standalone sessions" in proto` |
| `tests/update/run_tests.py:200` | `len(copies) == 53` | `len(copies) == 57` |
| `tests/vault/run_tests.py:219` | `len(on_disk) == 53` | `len(on_disk) == 57` |
| `tests/vault/run_tests.py:220` | `len(guide_slugs) == 53` | `len(guide_slugs) == 57` |
| `tests/vault/run_tests.py:229` | `out.count("\n| \`") == 53` | `out.count("\n| \`") == 57` |
| `tests/vault/run_tests.py:295` | `len(copies) == 53` | `len(copies) == 57` |
| `tests/vault/run_tests.py:297` | `"53 standalone sessions" in proto` | `"57 standalone sessions" in proto` |
| `tests/youtube/run_tests.py:339` | `len(skills) == 53` | `len(skills) == 57` |
| `tests/youtube/run_tests.py:341` | `'<span id="n1">53</span>' in guide` | `'<span id="n1">57</span>' in guide` |
| `tests/youtube/run_tests.py:372` | `"53 standalone sessions" in proto` | `"57 standalone sessions" in proto` |
| `tests/youtube/run_tests.py:374` | `"Fifty-three skills live in this folder" in cl` | `"Fifty-seven skills live in this folder" in cl` |
| `tests/youtube/run_tests.py:376` | `sh.count("fifty-three skills") == 2, sh.count("fifty-three skills")` | `sh.count("fifty-seven skills") == 2, sh.count("fifty-seven skills")` |
| `tests/youtube/run_tests.py:3669` | `'const UPDATED = "2026-12-23"' in guide` | `'const UPDATED = "2026-12-31"' in guide` |
| `tests/youtube/run_tests.py:3714` | `.endswith("23 de diciembre de 2026.")` | `.endswith("31 de diciembre de 2026.")` |
| `tests/youtube/run_tests.py:3746` | `sh.count("fifty-three skills") == 2` | `sh.count("fifty-seven skills") == 2` |
| `tests/youtube/run_tests.py:3760` | `top = rel[5] if len(rel) > 5 else ""` | `top = rel[6] if len(rel) > 6 else ""` |
| `tests/youtube/run_tests.py:3768` | `len(rel) > 7 and rel[6].startswith(` | `len(rel) > 8 and rel[7].startswith(` |
| `tests/youtube/run_tests.py:3769` | `and rel[7].startswith(` | `and rel[8].startswith(` |
| `tests/youtube/run_tests.py:3772` | `new[0].startswith("| \`BuildRoom_OS_2026-12-23\` (connector only, no download)")` | `new[0].startswith("| \`BuildRoom_OS_2026-12-31\` (connector only, no download)")` |
| `tests/youtube/run_tests.py:3773` | `new[1].startswith("| \`BuildRoom_OS_2026-12-22\`")` | `new[1].startswith("| \`BuildRoom_OS_2026-12-23\`")` |

Total: 11 existing test files. Proof that nothing else was touched, run at the end of Milestone 7:

```
git diff --numstat 89d72db -- buildroom/tests ':!buildroom/tests/mentors'
```

Expected: exactly 11 rows (autopilot 2 2, blueprint 4 4, brand 2 2, comeback 1 1, commandday 8 8, connector 15 15 (the fourth line of the old block is the same in the new one, so it does not show), idealab 3 3, social 5 5, update 1 1, vault 5 5, youtube 13 13), each with equal added and deleted counts. If a suite fails on a line that is not in this list, stop, find out why, and record the extra line and the reason in `PROGRESS.md` before changing it.

---

## 8. Milestones

Every command runs from `<work tree>/buildroom` with:

```
T="env PYTHONDONTWRITEBYTECODE=1 PYTHONWARNINGS=ignore python3 -B"
STAGE=../builds/mentor-sessions/stage/skills
```

A suite passes when its last line reads `n/n checks passed`, no line starts with `FAIL`, and it exits 0. Baselines (from `conventions-and-port.md` section 3): autopilot 346, blueprint 155, boardroom 70, book 359, brand 115, cashcheck 215, cleanup 39, comeback 62, commandday 1107, connector 619, customercare 254, design 369, discovery 160, ghl 73, handover 66, home 83, idealab 2617, keyring 74, launch 409, leadkit 62, linkedin 241, localaudit 145, look 96, margincheck 85, positioning 68, search 245, social 2423, speaking 170, toolpages 88, update 54, vault 85, webinar 293, youtube 3483, studio 81. "At baseline or better" means the same number or more, with no FAIL.

Each milestone ends with: the checks below pass, `PROGRESS.md` gets a dated entry (what was built, decisions, anything deferred), and one local commit on `mentors-work`. No push.

The quick trio, run at the end of every milestone, takes seconds:

```
python3 sync-look.py --check                 # exit 0, no output
python3 build-brand.py --check               # exit 0, no leak reported
$T tests/studio/run_tests.py --quick         # all checks pass; the suites line says SKIP
```

### Milestone 1: Shared kit

Delivers: the card format, the card checker, the text checker with the safety screen and the hand-off line, the check-in log, the run keeper, the sync script, the rules file, the new suite with seeded failures, and the ignore file that keeps private research out of commits. No skill yet.

Files: `shared/mentors/mentor_cards.py`, `mentor_text.py`, `mentor_log.py`, `mentor_run.py`, `sync_mentors.py`, `mentor-rules.md`, `card-format.md`, `cards/` (three files with headers only); `build-skills.sh` (one added line and its comment); `tests/mentors/run_tests.py`, `tests/mentors/make_fixtures.py`, `tests/mentors/fixtures/quoted-windows.json`, `tests/mentors/seeds/**`; `builds/mentor-sessions/.gitignore`, `builds/mentor-sessions/PROGRESS.md`.

First step: run the quick trio and `$T tests/connector/run_tests.py` on the untouched tree and record the results in `PROGRESS.md` as the starting baseline.

Acceptance checks:

1. `time $T tests/mentors/run_tests.py` ends with `checks passed`, exit 0, real time under 120 seconds.
2. Each seeded bad card is refused with its own label and exit 1: `$T shared/mentors/mentor_cards.py check tests/mentors/seeds/bad-cards/no-source.md` prints a line starting `FIX source:`; likewise `long-quote.md` gives `FIX quote:`, `banned-claim.md` gives `FIX claim:`, `dash.md` gives `FIX dash:`, `promise.md` gives `FIX promise:`, `no-boundary.md` gives `FIX boundary:`, `bad-quality.md` gives `FIX quality:`, `missing-card/` (a step that cites an id with no card) gives `FIX missing:`. `good.md` prints no FIX and exits 0.
3. Each seeded bad text is refused: `$T shared/mentors/mentor_text.py check tests/mentors/seeds/bad-text/promise.txt` prints `FIX promise:` and exits 1; likewise `claim.txt`, `dash.txt`, `voice.txt`, `hotline.txt`, `blame.txt`, `streak.txt`, `hype.txt`, and with a run file `no-if-then/`, `undated-action/`, `generic/`, `missing-credit/`. `good/` exits 0.
4. The safety screen: `$T shared/mentors/mentor_text.py screen --words-file tests/mentors/seeds/safety/abuse.txt` prints a line starting `LOOK safety:` and `NEXT: stop the exercise`; the same for `illness.txt` and `discrimination.txt`; `husband.txt`, `invest.txt` and `tax.txt` print `NEXT: do not advise`; `plain.txt` prints neither. No screen output contains `FIX`.
5. The log, in a temporary folder `D`:
   - `init --dir $D/Mentors/year-plan --practice year-plan --start 2027-01-04 --rest sat,sun` creates `log-year-plan.json` and `$D/Mentors/.gitignore`.
   - `checkin ... --date 2027-01-04 --status done` prints `Days done: 1.`
   - the same command again prints `FIX duplicate:` and exits 1; the file is unchanged.
   - `checkin ... --date 2027-01-07 --status done` records 2027-01-05 and 2027-01-06 as `not done` and prints `Days done: 2.`
   - `checkin ... --date 2027-01-11 --status done` records 2027-01-08 as `not done`, 2027-01-09 and 2027-01-10 as `rest`, and prints `Days done: 3.`
   - No output in this sequence contains "streak", "broke", "failed", "reset" or "Days done: 0".
   - `tally` twice (one `yes`, one `no`) then `status` prints `Asks made: 2. Yes: 1. No: 1. Waiting: 0.`
6. `$T shared/mentors/mentor_run.py year --date 2026-12-31` prints `2027`; `--date 2027-01-20` prints `2027`; `--date 2027-03-02` prints `2027`; `--date 2027-12-01` prints `2028`.
7. `$T shared/mentors/mentor_run.py jars --income 7500 --gross yes --tax-pct 20` prints the tax jar as 1500 and six jar amounts that add up to 6000 (3300, 600, 600, 600, 600, 300).
8. `python3 shared/mentors/sync_mentors.py --check` exits 0. `bash build-skills.sh dist` ends with the line starting `Done.` and builds 53 skills.
9. The suite's own scans pass: no dash, no banned word for Studio, no private pattern in `shared/mentors/` and `tests/mentors/` (seeds excluded from the dash and claim scans); `sys.dont_write_bytecode` is set and no `__pycache__` is left; every script is under 100,000 bytes.

Suites to run: `mentors`, `look` (96), `brand` (115), `update` (54), `cleanup` (39), then the quick trio.

### Milestone 2: Jack Canfield Methods (staged)

Delivers: all 17 Jack Canfield cards, and the skill with the Reframe and the Ask List, in the staging folder, with one worked example each.

Files: `shared/mentors/cards/jack-canfield.md`; `$STAGE/buildroom-jack-canfield/` (`SKILL.md`, `references/reframe.md`, `ask-list.md`, `source-credit.md`, `cards-reframe.md`, `cards-asking.md`, `scripts/mentor_defs.py`); `CARD_FILES` in `sync_mentors.py`; `tests/mentors/run_tests.py`; `tests/mentors/examples/reframe-late-review/`, `examples/ask-list-plumber/`; `tests/mentors/fixtures/quoted-windows.json` rebuilt.

Acceptance checks:

1. `python3 shared/mentors/sync_mentors.py --skills $STAGE` then `--check --skills $STAGE` exits 0.
2. `$T shared/mentors/mentor_cards.py check shared/mentors/cards/jack-canfield.md --windows tests/mentors/fixtures/quoted-windows.json` prints `17 cards`, no FIX, exit 0.
3. `$T shared/mentors/mentor_cards.py check $STAGE/buildroom-jack-canfield` prints no FIX: every `Cards:` line names a card that is in the skill.
4. `$T shared/mentors/mentor_text.py check $STAGE/buildroom-jack-canfield/SKILL.md --kind skill` and the same on each reference file: no FIX.
5. For each of the two examples: `$T shared/mentors/mentor_run.py check --run tests/mentors/examples/<name>/run.json` exits 0; `$T shared/mentors/mentor_text.py check tests/mentors/examples/<name>/page.json --kind page --run tests/mentors/examples/<name>/run.json` exits 0; `$T shared/look/show_page.py check tests/mentors/examples/<name>/page.json` exits 0; `$T shared/look/show_page.py build tests/mentors/examples/<name>/page.json /tmp/<name>.html` writes a page.
6. The suite asserts: S1 to S5 are in the skill word for word; the description is at most 1,024 characters and holds each trigger phrase; the `SKILL.md` has at most seven `### Phase N` headings and the planned step ids cover them (the suite applies the same patterns as connector lines 1003 to 1024 to the planned `STEPS` tuple); `mentor_defs.py` equals the markdown; the Reframe has 7 questions and the Ask List 6, each with an example answer.
7. `$T tests/mentors/run_tests.py` passes in under 120 seconds.

Suites to run: `mentors`, then the quick trio.

### Milestone 3: Brian Tracy Methods (staged)

Delivers: all 15 Brian Tracy cards, and the skill with Frog of the Day, its check-in, and the Zero-Based Audit, staged, with one worked example each.

Files: `shared/mentors/cards/brian-tracy.md`; `$STAGE/buildroom-brian-tracy/` (`SKILL.md`, `references/frog-of-the-day.md`, `zero-based-audit.md`, `source-credit.md`, `cards-frog.md`, `cards-audit.md`, `scripts/mentor_defs.py`); `CARD_FILES`; the suite; `tests/mentors/examples/frog-estimate/`, `examples/audit-studio/`; `quoted-windows.json` rebuilt.

Acceptance checks:

1. Checks 1 to 5 and 7 of Milestone 2, for this skill, with `15 cards`.
2. `grep -c "^Quality: needs check against a licensed edition" shared/mentors/cards/brian-tracy.md` prints `2`, and those two cards are `bt-abcde` and `bt-night-before-list`.
3. The suite asserts: S1 to S3 and S6 are in the skill; no file of the skill contains "GOSPA", "Golden Hour", "Mark Twain", "single handling" or "get up" followed by "earlier" or "before 6".
4. The hand-off: `$T shared/mentors/mentor_text.py handoff --words-file tests/mentors/examples/frog-estimate/handoff.json` prints one line with no "frog", no mentor name and no "A to E"; the suite matches that line against Command Day's `NAMES` pattern and finds nothing. `git status --short skills/buildroom-command-day` prints nothing.
5. The audit example contains one "no" about a person; its page records the member's decision in their words, names who to talk to, and passes the `advice` rule.
6. A frog check-in sequence on the example log shows a filled gap and `Days done` rising.

Suites to run: `mentors`, `commandday` (1107, to prove Command Day is untouched), then the quick trio.

### Milestone 4: Harv Eker port: cards and workflows

Delivers: the 35 cards and the 12 workflow definitions in Build Room form, and the fixture test that compares them with the source. No instructions yet.

Files: `shared/mentors/cards/harv-eker.md`; `$STAGE/buildroom-harv-eker/references/workflows.md` and the twelve `cards-<id>.md` (steps text, fields, example answers, card markers); `$STAGE/buildroom-harv-eker/scripts/mentor_defs.py`; `tests/mentors/fixtures/harv-source-index.json` (made once with `$T tests/mentors/make_fixtures.py --harv "$HARV_SRC/content"`; it reads the source and writes only ids, versions, titles, attributions, field keys, card ids, next and result names); `CARD_FILES`; the suite.

Acceptance checks:

1. `$T shared/mentors/mentor_cards.py check shared/mentors/cards/harv-eker.md` prints `35 cards`, no FIX.
2. The suite check "harv: twelve workflows and thirty-five cards match the source index" passes: the same 12 ids and versions, titles, result names, field keys in order (the last is always `next_action`), three card ids each in order, and `next`; the same 35 card ids, versions and attributions; titles equal after " - " becomes ", "; 36 card references in all with `harv-jars-1` used twice.
3. `grep -rEc "synthetic-action-1|harv-direction-vision-1|harv-focus-critical-work-1|aim-offer-sequence-1|harv-marketing-difference-1|harv-negotiation-mutual-win-1|hei-weekly-planning-1" shared/mentors $STAGE` finds nothing.
4. No card or workflow file contains "member", "buyer", " - ", "Whisper", "guaranteed", "universe", or a dollar amount that is not on a line containing "his example".
5. Every field in every `cards-<id>.md` has an example answer; every card has `Source`, `Kind`, `Quality: transcript-only`, `Quality note` and `Boundary`.
6. `git -C "$HARV_SRC" status --short` prints nothing (the source was only read).

Suites to run: `mentors`, then the quick trio.

### Milestone 5: Harv Eker Methods: the skill (staged)

Delivers: the Harv skill's instructions, the menu and the shared run pattern, the money and professional lines, the 30-day habit on the shared log, and worked examples for three workflows.

Files: `$STAGE/buildroom-harv-eker/SKILL.md`, `references/harv-rules.md`, `source-credit.md`; the suite; `tests/mentors/examples/harv-jars-bakery/`, `examples/harv-habit-bakery/`, `examples/harv-negotiation-lease/`.

Acceptance checks:

1. Checks 1, 3, 4, 5 and 7 of Milestone 2, for this skill.
2. The `SKILL.md` has exactly seven `### Phase N` headings (0 to 6) and the seven planned step ids cover them.
3. The suite asserts: S1 to S3 and S7 are in the skill; `harv-rules.md` holds the list of questions the tool does not answer; the skill tells the AI to load only the chosen workflow's card file and to offer three or four workflows, not twelve.
4. Completion rules, on a copy of the jars example: blank one field and `mentor_run.py check` prints `FIX blank:` with "a concise answer is welcome"; add an unresolved item and it prints `FIX unresolved:`; set `reviewed` to false and it prints `FIX review:`; add an unknown key with `save` and it prints `FIX field:`.
5. The jars page shows six dollar amounts that equal `mentor_run.py jars` on the example's own income, and S7.
6. The habit example: 30 dated lines with four gaps; `status` prints the days done and no run-length line for a run of one; the page's `scores` block passes `show_page.py check` (its `history` ends in `now`).
7. The safety seeds `invest.txt` and `tax.txt` give `NEXT: do not advise` and the skill names "a licensed professional".

Suites to run: `mentors`, then the quick trio.

### Milestone 6: My Year Plan (staged)

Delivers: the Year Plan skill with the full pass, the event pass, check-in and weekly review, built from copies of the three mentors' cards, with a full example, an event example and a Spanish event example.

Files: `$STAGE/buildroom-year-plan/` (`SKILL.md`, `references/year-plan.md`, `event-pass.md`, `check-in.md`, `source-credit.md`, five `cards-*.md`, `scripts/mentor_defs.py`); `CARD_FILES`; the suite; `tests/mentors/examples/year-plan-full-remodeler/`, `examples/year-plan-event-salon/`, `examples/year-plan-event-es-panaderia/` (each with `run.json`, `page.json`, `transcript.json`, and for the full one `log-year-plan.json`).

Acceptance checks:

1. Checks 1, 3, 4, 5 and 7 of Milestone 2, for this skill; the skill's card files hold 19 cards, each byte-equal to its block in `shared/mentors/cards/`.
2. The suite asserts: the full pass table has 21 numbered questions and the event pass table 12; `mentor_defs.py` marks at most 12 event questions; `examples/year-plan-event-salon/transcript.json` has at most 12 guide questions; every question in both tables has an example answer and, except the two marked ours, a `Cards:` id.
3. `mentor_run.py start --tool year-plan --date 2026-12-31` writes `plan-2027.json`; the built page's title contains "2027".
4. The full example's page: all 8 parts present, each section title names whose teaching it is, all three mentors credited, the sentence on our own structure present, "Lines in your words" present, ten goals with at most three active, one "If ..., then I will ..." line, a dated first step with a done-when, the jars in dollars from the example's own income, and S7.
5. The event example's page has a "To finish later" section that lists every skipped part, and "assumed" beside the rest days.
6. A copy of the full example with a goal changed to "Stop discounting" gives `FIX stop-goal:`; with four active goals gives `FIX active:`; with the if-then line removed gives `FIX if-then:`.
7. Check-in on the example log: a day, a duplicate refused, a gap filled, `Days done` never lower than before; `mentor_log.py page-json` output passes `show_page.py check` and builds.
8. No file of the skill contains "rest of the year", "week 1" to "week 4", "resolution" presented as a method of any mentor, "GOSPA", or "annual review" credited to a mentor.
9. The Spanish example's page has `"language": "es"`, a line "Si ..., entonces voy a ...", and passes the checker with `--lang es`.

Suites to run: `mentors`, then the quick trio.

### Milestone 7: Registration and release row

Delivers: the four skills in `skills/`, listed everywhere, one release row, counts at 57, every suite green, the Studio build clean.

Steps, in order: `git mv` the four folders from `$STAGE` to `skills/`; add them to `SHOW` in `sync-look.py`; edit `shared/business-file-protocol.md` line 3; run `bash build-skills.sh dist`; make every edit in section 6; make exactly the test edits in section 7; run `bash build-skills.sh dist` again; run the suites.

Files: everything named in sections 6 and 7, plus the 57 regenerated protocol copies and the four skills' generated files.

Acceptance checks:

1. `ls skills | wc -l` prints `57`. `ls ../builds/mentor-sessions/stage/skills | wc -l` prints `0`.
2. `bash build-skills.sh dist` prints a `built dist/buildroom-<slug>.skill` line for each of the four and no `SKIP` line; `grep -rl "TODO-REVIEW" skills/buildroom-year-plan skills/buildroom-brian-tracy skills/buildroom-jack-canfield skills/buildroom-harv-eker` prints nothing. `bash build-universal-bundle.sh` succeeds.
3. `python3 shared/mentors/sync_mentors.py --check` and `python3 sync-look.py --check` exit 0.
4. Listing: `$T -c "import sys; sys.path.insert(0,'connector'); import server; from pathlib import Path; c=server.Content(Path('skills'), Path('rollout/releases/README.md')); print(sorted(s['skill'] for s in c.skills() if s['skill'] in ('buildroom-year-plan','buildroom-brian-tracy','buildroom-jack-canfield','buildroom-harv-eker')))"` prints all four names. The suite also checks that `buildroom_start_session` text for each includes the step ids line and the set-up command.
5. The suite's finder check passes: for each tool, at least six plain phrases in English and six in Spanish return that tool first from `server.find_sessions`.
6. `$T tests/connector/run_tests.py` passes at 619 or better; in particular the checks named "find_tool: the phrase on every card in the guide, in English and Spanish, leads to that card's tool", "skydive: no dashes in the new text, no retired names, ...", "steps: every phase heading of every session is covered by one of its step ids" and both "whats_new" checks print `PASS`.
7. `git diff --numstat 89d72db -- buildroom/tests ':!buildroom/tests/mentors'` matches section 7.3 exactly. `git diff --stat 89d72db -- buildroom/connector/server.py buildroom/brand/studio-overlay` prints nothing. Command Day and Idea Lab each show one changed line, in `references/business-file-protocol.md`: the count of tools the build writes there (53 to 57), not an edit by hand.
8. `grep -c "fifty-three\|Fifty-three" README.md rollout/universal/CLAUDE.md rollout/universal/START-HERE.md` prints 0 for each file; `grep -c "53 standalone" shared/business-file-protocol.md` prints 0. (The words stay in old release rows, which is right.)
9. `python3 build-brand.py --check` exits 0 with no leak.

Suites to run, fast set first: `mentors`, `connector` (619), `autopilot` (346), `vault` (85, plus `$T tests/vault/test_access.py` exit 0), `commandday` (1107), `youtube` (3483), `blueprint` (155), `look` (96), `brand` (115), `comeback` (62), `idealab` (2617), `social` (2423), `update` (54). Then every remaining suite once. Then the full Studio suite, the 29-minute one: `$T tests/studio/run_tests.py` passes at 81 or better with "all 35 Build Room suites are in the Studio output" and the `mentors` suite passing on the Studio output.

### Milestone 8: Worked examples, pages and screenshots

Delivers: a finished page for every result, the rendered pages and screenshots saved for reviewers, and the browser checks in the suite.

Files: `tests/mentors/examples/**` completed (the seven named results: Year Plan full, Year Plan event, Frog of the Day, Zero-Based Audit, Reframe, Ask List, and Harv jars, habit and negotiation; plus one page for each of the other nine Harv workflows so every picture block is proven); `tests/mentors/run_tests.py` (browser checks, with the house `SKIP` when Node or Playwright is missing); `builds/mentor-sessions/reports/pages/*.html`, `reports/shots/*.png` and `*.pdf`, `reports/review/traceability.md`, `reports/review/slop-check.md`.

Acceptance checks:

1. For every example: `show_page.py check` exits 0, `build` writes a page, and `mentor_text.py check --kind page --run` exits 0.
2. Browser, for every page: at 390 pixels wide and at 1280 wide, `document.documentElement.scrollWidth` is no more than the window width; no script error; the printed PDF has 1 or 2 pages. The suite prints one `PASS` line per page and width, and no `SKIP` on this machine.
3. `ls ../builds/mentor-sessions/reports/shots | wc -l` is at least three files per page (phone, desktop, print).
4. Slop check, in the suite: no sentence of 8 words or more appears on two different owners' pages, outside the credit section, the foot and block notes; every `moves` row and every plan step has a date; every dollar figure on a page is in that example's answers or comes from `mentor_run.py jars` on them.
5. `reports/review/traceability.md` has one row per taught idea on each page: the idea, the card id, the research file and section from section 4 of this plan. No row is blank. `reports/review/slop-check.md` records a read of each page for "would this sentence be true of any business" with the result.
6. Every example names a made-up business and says "made up" in the `foot`.

Suites to run: `mentors`, `look` (96), `toolpages` (88), then the quick trio.

### Milestone 9: Reviews, five simulated owners and docs

Delivers: the documentation, the owner's event note, the list for the owner, and fixes from a review by five simulated owners.

Files: `builds/mentor-sessions/docs/OWNER-EVENT-NOTE.md` (how to run the Year Plan event pass with a room, the three phrases to put on a slide, what each tool produces, what needs a person), `docs/USER-GUIDE.md`, `docs/CARD-SOURCES.md` (every card, its source line and quality mark), `docs/FOR-THE-OWNER.md` (the two cards that need a licensed edition, the seminar name to confirm, the Harv written consent to confirm before merge, the Spanish read by a native speaker, anything deferred); `reports/review/owners.md`; any skill or card files the review changes; `PROGRESS.md`.

Acceptance checks:

1. The four docs exist and pass `mentor_text.py check --kind words` (no dash, no promise, no banned claim).
2. `reports/review/owners.md` holds five simulated owners (aged 45 to 65, different trades, one Spanish speaker, one with no Business File in a plain chat, one who discloses a crisis in the Reframe, one who asks "should I leave my husband" in the Audit, one who asks the Harv tool where to invest). For each: the tool run, what was confusing, what was generic, and the fix made or the reason none was needed. The three safety runs record that the instructions stopped or declined as written.
3. Every fix that touched a shared file went through `shared/mentors/` and `sync_mentors.py --check` exits 0.
4. `docs/FOR-THE-OWNER.md` contains the sentence that written consent from Harv's company is to be confirmed before merge.

Suites to run: `mentors`, `connector` (619), then the quick trio.

### Milestone 10: Full regression and Final Report

Delivers: proof that everything is green, and the Final Report.

Files: `builds/mentor-sessions/PROGRESS.md` (Final Report: what was built, how to try it, what was deferred, what needs real people, the item to confirm before merge, every existing assertion changed and why).

Acceptance checks:

1. All 35 source suites pass at baseline or better (run three at a time; `youtube` takes about eight minutes), with `media` covered by the Studio run as at baseline.
2. The full Studio suite passes: `$T tests/studio/run_tests.py`.
3. `time $T tests/mentors/run_tests.py` is under 120 seconds.
4. Privacy: the suite's check "nothing private in the repository" passes over every tracked file under `buildroom/shared/mentors`, `buildroom/tests/mentors`, the four skills and `builds/mentor-sessions`, and `git ls-files builds/mentor-sessions | grep -c "research/\|GOAL.md"` prints `0`.
5. `git status --short` shows a clean tree after the last commit; `git log --oneline 89d72db..HEAD` shows one commit per milestone; nothing was pushed.

Suites to run: all of them, then the full Studio suite.

---

## 9. Quality bar: what would make each result generic, and what stops it

**My Year Plan**

1. Goals anyone could have ("grow the business", "be healthier"). Stopped by: every goal must carry how much and by when (`jc-how-much-by-when`), and `mentor_run.py check` refuses a goal with no number or finished thing and no date (`FIX date`, `FIX stop-goal`).
2. A plan with ten equal goals and no first move. Stopped by: at most three active (`FIX active`), one lead goal, a dated first step with a done-when (`FIX done-when`), and one typed if-then line (`FIX if-then`).
3. A purpose sentence in consultant words. Stopped by: the instruction "build the sentence only from words in answers 3 to 5, never upgrade their wording", and the `generic` rule on the lede: it must share content words with those answers.

**Frog of the Day**

1. A tidy A to E list with no decision. Stopped by: question 3 forces one task, the page marks one `pick`, and `check` refuses a page with no picked task and no time block.
2. A hopeful time estimate. Stopped by: question 4 asks how long it took last time and the page prints that number as "Honest size"; the `number` rule refuses a duration that is not in the answers.
3. "Do your most important task first thing in the morning" for everyone. Stopped by: question 5 asks for the member's own clearest hours; the `claim` rule refuses "mornings are the best time" and "5 a.m."; the instructions say never tell anyone to get up earlier.

**Zero-Based Audit**

1. A list of categories instead of real things. Stopped by: the instruction to ask "which customer, which expense" once for any item that is a category, and the `generic` rule on every row of the stop-doing list.
2. Every answer "it depends". Stopped by: three allowed verdicts only; "not sure" must become a trial with a minimum result, a date and an agreed action, or `check` prints `FIX trial`.
3. Advice in the tool's voice ("you should let her go"). Stopped by: S6, the `advice` rule, and decisions printed only in the member's own words under "My decision".

**E + R = O Reframe**

1. A motivational reframe that could be on a poster. Stopped by: actions come only from the member's "can act on" column; the `generic` and `hype` rules; the output line is "What I will do next" with a day and a done-when.
2. Blame dressed as ownership. Stopped by: S4 and S5, the `blame` and `claim` rules, and the rule that ownership names a behavior, never a trait.
3. Three other responses that are the same response three ways. Stopped by: the instruction to ask for one thing to do, one thing to say and one thing to think, taken from his three kinds of response (`jc-three-responses`), and the review question "which of these would you really do".

**The Ask List**

1. Asks with no person and no amount ("ask for more referrals"). Stopped by: five needed parts per ask (person, exact ask in one sentence, how, date, smaller ask); `check` prints `FIX blank` for any missing part.
2. Scripts that sound like a template. Stopped by: each ask is drafted from the member's own words in answer 1, the member edits it in answer 3, and the `generic` rule compares the ask text with those answers.
3. A promise that asking works. Stopped by: the fixed small-favors sentence, the `promise` and `claim` rules ("most people will say yes", "34 times"), and a tally that counts asks made, with a no logged as an ask made.

**Harv Eker Methods (all twelve)**

1. A lesson summary with the member's name on it. Stopped by: the page is built from the workflow's fields, every field needs the member's own answer (`FIX blank`), and the card text appears only as one credit line per card.
2. His numbers passed off as the member's. Stopped by: `mentor_run.py jars` computes dollars only from the member's income; the `number` rule refuses any amount that is neither theirs nor computed from theirs; his examples are labeled "his example" on the card and never copied to a page.
3. A next action with no date ("start managing my money"). Stopped by: the shared `next_action` field needs an action, a date and a done-when (`FIX date`, `FIX done-when`), plus the if-then line.

For every result, three more guards apply: the review question "What here is wrong or does not sound like you?" before the yes; the suite's rule that no sentence of 8 words or more is shared between two owners' pages outside credits and notes; and the reviewer's slop check in Milestone 8.

---

## 10. Risks, and the decision taken for each

1. **Mentor names in a tool name fail an existing test.** Decision: the owner approved lifting the ban for these tools. One in-place change to `tests/connector/run_tests.py:485` that exempts only the `brian-tracy` Skydive part (section 7.1). Line 362 and every other tool's own ban stay. Names: section 6.1.
2. **A new skill folder breaks nine suites until it is registered.** Decision: build in a staging folder outside `buildroom/`, move all four in Milestone 7 with every registration edit, so every commit is green.
3. **Private paths would be committed.** `GOAL.md` and the four research files name vault paths and transcript file names, and Definition of Done item 14 forbids those in the repository. Decision: `builds/mentor-sessions/.gitignore` keeps `research/` and `GOAL.md` out of commits; the suite greps every tracked file; this plan names no private path. The owner or the orchestrator can commit a cleaned `GOAL.md` later. This is the one place where the plan departs from "everything in `builds/` is committed".
4. **Transcript words in a public repository through the quotation test.** Decision: the fixture for "no run of more than twelve words from the quoted phrases" stores only SHA-256 hashes of 13-word windows, never the words.
5. **Permission for Harv's material.** The source repository's own notes say written consent from his company is needed before publishing; the owner has stated permission. Decision: build it; keep each mentor's cards in one file so they can be pulled in one step; put "confirm written consent before merge" in `docs/FOR-THE-OWNER.md` and the Final Report. The same note covers the Brian Tracy and Jack Canfield material.
6. **Two Brian Tracy cards rest on an unofficial book copy.** Decision: ship Frog of the Day on them as `GOAL.md` directs, mark both "needs check against a licensed edition", say so once on the page, and list them for the owner. The frog idea, ranking by consequences and planning in advance are separate solid cards, so the tool does not stand on the two alone.
7. **Finder collisions** with Command Day, Compass, Idea Lab, Triage, Signature Offer, Copy Engine and Sales Conversations. Decision: all four cards in `think`; narrow `NEEDS` rules built on words no other tool uses; never change another tool's rule; change the new phrase when a collision shows; run the connector suite after each card is added.
8. **Command Day strips these mentors' words.** Decision: never route mentor text through `day_check.py`; the hand-off is one plain line checked against Command Day's own pattern; Command Day and its suite are not edited and are run to prove it.
9. **Studio leaks and rewording.** Decision: no "session" in names or phrases; "you" in place of "member" in cards; "the first week" and "from today to December 31" in place of the blocked phrases; file and folder names without "member", "session" or "buildroom"; whole literal strings in the suite; skills found by name ending so the suite also passes on the Studio output; the quick trio at every milestone.
10. **`payments.patch` anchors move if a line is added above line 1425 of the connector suite.** Decision: in-place edits only, proven by `git diff --numstat`.
11. **Count and row-position assertions.** Decision: one release row for all four tools; the complete list in section 7; anything outside it is a stop-and-record.
12. **Seven-step limit against twelve Harv workflows.** Decision: a menu phase plus one run pattern; workflows are data.
13. **Harv's streak rule and "how did you create that result".** Decision: replace the streak with days done (binding). Reword the one prompt so it names a behavior. Field keys and ids are unchanged, so the fixture test still proves the port.
14. **Declarations against the evidence file's rule on affirmations.** Decision: declarations stay inside the Harv workflows as his practice with no claim about what they do; no other tool produces one; the `affirm` rule is off for the Harv tool only and on everywhere else.
15. **"Find a million-dollar idea" reads like a claim.** Decision: keep it as the name of his lesson inside the skill, with "not a forecast"; keep it off the guide, Skydive and the release row; allow that exact title in the checker.
16. **Money and wellbeing content near advice.** Decision: S7 before any number; percentages shown as his guideline; `harv-rules.md` lists what is not answered; "not care from a licensed professional" in `focus` and `blueprint`; the screen catches investment and tax questions.
17. **Safety behavior cannot be proven by a script.** Decision: fixed sentences asserted word for word, a keyword screen with seeded cases, and three simulated crisis runs read by a reviewer in Milestone 9. The screen prints LOOK, never FIX, so no label about a crisis reaches `buildroom_report`.
18. **The Year Plan page may not fit two printed sheets.** Decision: the check-in log is its own page; the `long` rule warns; the print check fails the build; content is cut before type is shrunk.
19. **The seven life areas are labeled differently in each of his sources.** Decision: use the labels of his vision worksheet and say so on the card and the page.
20. **`scores` history trap.** Decision: history is the running total by week, so its last number is `now`; the daily log is a `table`.
21. **Three practices share the words "check in".** Decision: card phrases name the practice; a bare "check in" looks at which logs exist and asks once only when there are several.
22. **The release date may roll over to 2027-01-01 before Milestone 7.** Decision: use the real commit date everywhere, including the Spanish long date.
23. **Baseline noise.** Decision: always set `PYTHONWARNINGS=ignore`; the full Studio suite only in Milestones 7 and 10.
24. **Time: the event is this weekend.** Decision: the order puts the event's tool chain first in value (shared kit, then the three mentors, then the Year Plan). If time runs short, the cut order is: the nine extra Harv example pages in Milestone 8, then two of the five simulated owners. Never cut: Milestone 7's suites, the safety sentences, the privacy check.
25. **Chat with no file access.** Decision: each skill has a "Chat only (lighter)" path: same questions, same rules applied by hand, the finished words as text; no page, no log, and it says so.
26. **Spanish.** Decision: one `SKILL.md` in English with the house line; Spanish card text on the guide; Spanish forms in the checker; one Spanish worked example; a native read is on the owner's list.

---

## 11. Not in scope

- A new Business File section, a spec or template change, or a Business File Viewer change.
- Any edit to `connector/server.py`, `payments.patch`, Command Day, Idea Lab, or their wording rules.
- A membership gate for the Harv tool, prices, upsells, or links to buy any program.
- Sending anything: no email, no message, no calendar write, no reminder, no scheduled run. The Ask List drafts words only.
- A new shared result in `usage.METRICS`.
- Tools on GOSPA, a New Year method, an annual review method, the Golden Hour, key result areas, the seven strategic questions as their own tool, incompletes, the 101 goals as a full exercise, the mirror exercise, affirmations or visualization.
- Verbatim quotations, a mentor's voice, likeness or endorsement, and any hotline number other than 988.
- Checking the two book cards against a licensed edition, and getting written consent from any mentor's company. Both are listed for the owner.
- New page blocks or any change to the page kit; pages under `tests/toolpages` or `tests/handover` for the new tools.
- "Continue my work" picking up `Mentors/` (the navigator's `my_work.py` is not edited; the Session Log row with its `Next:` note is what it reads).
- A run with real members, a native Spanish review, and tests on real phones.
- Push, pull request, merge, deploy.

---

## 12. Definition of Done, mapped to milestones

| DoD item | Milestone | Where it is proven |
|---|---|---|
| 1. Four skill folders with the required files; `build-skills.sh` packages all four, no unresolved markers | 7 (folders built in 2, 3, 5, 6) | M7 checks 1 and 2 |
| 2. `buildroom_list_sessions` lists the four; the finder returns the right one for six plain phrases each, English and Spanish | 7 | M7 checks 4 and 5 |
| 3. Every teaching step cites a card that exists; the card checker passes on all cards and fails on each seeded bad card | 1 (checker and seeds), 2, 3, 5, 6 (cards and steps) | M1 check 2; check 3 of M2, M3, M5, M6 |
| 4. 12 Harv workflows and 35 active cards match the source (fixture test) | 4 | M4 checks 1 to 3 |
| 5. Brian Tracy and Jack Canfield cards carry attribution, provenance class, quality note and boundary; no run of more than twelve words from the quoted phrases | 2, 3 | M2 check 2, M3 check 1 (with `--windows`) |
| 6. Year Plan full pass and event pass run to a finished page; the event pass asks at most twelve questions | 6, 8 | M6 checks 2 to 5; M8 check 1 |
| 7. Frog of the Day, Zero-Based Audit, Reframe and Ask List each run to a finished page | 2, 3, 8 | check 5 of M2 and M3; M8 check 1 |
| 8. The check-in log records a day, shows days done, handles a missed day without resetting, refuses a duplicate | 1 | M1 check 5; again in M3 check 6, M5 check 6, M6 check 7 |
| 9. The text checker passes on every worked example and every `SKILL.md` and reference, and fails on seeded text with a promise, a banned claim and a dash | 1 (seeds), 2 to 6, 8 | M1 check 3; check 4 of M2, M3, M5, M6; M8 check 1 |
| 10. Safety cases behave as written; the wording is in each skill that needs it | 1 (screen), 2, 3, 5, 6 (sentences), 9 (simulated runs) | M1 check 4; M2 check 6; M3 check 3; M5 checks 3 and 7; M9 check 2 |
| 11. Every page renders at phone and desktop width with no sideways scroll and prints on one or two pages; screenshots saved | 8 | M8 checks 2 and 3 |
| 12. The new suite passes in under two minutes; every existing suite at baseline or better | 7, 10 | M7 suites; M10 checks 1 to 3 |
| 13. Guide, Skydive manual, roadmap, README table and every prose count reflect the four tools; the brand leak check passes | 7 | M7 checks 6, 8 and 9 and the Studio suite |
| 14. No private vault path, transcript excerpt, participant name or email address in the repository | 1 (check and ignore file), 10 | M1 check 9; M10 check 4 |
| 15. `docs/` holds the owner's event note and the user guide; the Final Report is in `PROGRESS.md` | 9, 10 | M9 check 1; M10 files |
