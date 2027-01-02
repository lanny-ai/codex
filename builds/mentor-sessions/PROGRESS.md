# PROGRESS.md: Mentor sessions

## Log

- 2027-01-01: Research done (four notes, kept out of commits because they name private source files). GOAL.md written and amended with binding decisions. PLAN.md written by the planner: ten milestones, M1 to M10.
- Decision: `research/` and `GOAL.md` stay out of commits through `.gitignore` in this folder, so Definition of Done item 14 (no private paths in the repository) holds. A public-safe copy of the goal can be made later if the owner wants one.
- Decision: the release date used everywhere is the real date of the registration milestone's commit.

## 2027-01-01: Milestone 1, Shared kit

**Starting baseline (untouched tree at `89d72db`).** `sync-look.py --check` exit 0. `build-brand.py --check` "no leaks", exit 0. `tests/studio/run_tests.py --quick` 43/43. `tests/connector/run_tests.py` 619/619.

**Built.**

- `buildroom/shared/mentors/`: `mentor_text.py` (text checker, safety screen, hand-off line), `mentor_cards.py` (card parser and checker), `mentor_log.py` (check-in log and ask tally), `mentor_run.py` (run keeper, plan year, jars arithmetic), `sync_mentors.py` (one source, identical copies, `--check`, `--skills DIR`), `mentor-rules.md`, `card-format.md`, `cards/` with three header-only files.
- `buildroom/build-skills.sh`: the one added line and its comment, right after `python3 pack-designs.py`.
- `buildroom/tests/mentors/`: `run_tests.py` (149 checks, about 8 seconds), `make_fixtures.py`, `fixtures/quoted-windows.json` (65 hashes from 14 long quoted phrases in the two mentor research notes, no words), `seeds/bad-cards`, `seeds/bad-text`, `seeds/safety`, `seeds/defs/mentor_defs.py` (a made-up tool the suite uses to drive the run keeper).

**Verified.** Every acceptance check of Milestone 1 was run by hand and is asserted in the suite.

- `tests/mentors` 149/149 in 8 seconds. `look` 96/96, `brand` 115/115, `update` 54/54, `cleanup` 39/39.
- Quick trio after the change: `sync-look.py --check` exit 0, `build-brand.py --check` no leaks, `tests/studio/run_tests.py --quick` 43/43. `sync_mentors.py --check` exit 0. `bash build-skills.sh dist` ends with `Done.` and builds 53 skills.
- Extra, not asked for by the plan: `tests/studio/run_tests.py --only=mentors` 48/48, so the new suite already passes on the second brand's output.

**Decisions and deviations from PLAN.md (the plan's intent is kept in each).**

1. The run file is self-contained. `mentor_run.py start` copies the tool's fields and the credit lines of its cards from `mentor_defs.py` into the run file. So `mentor_text.py check --run` and `mentor_run.py save`, `check` and `credits` need no table at run time, and a run keeps the card versions it was taught from. Only `start` imports `mentor_defs.py`. Shape of the table: see `tests/mentors/seeds/defs/mentor_defs.py` (`SKILL`, `TOOLS`, `CREDITS`; a tool may add `"file": "plan-{year}.json"`).
2. `next_action` is saved as an object, `{"do", "by", "done_when"}`, with `by` holding a date. That is what lets the `date` and `done-when` rules be checked by a script. `if_then`, `next_action` and `active_goals` are accepted by every tool; `assumed`, `unresolved` and `reviewed` sit beside the answers.
3. `mentor_text.py check` also accepts a folder that holds `page.json` and `run.json`. The seeded page cases are such folders.
4. For instruction files (`--kind skill`, the default for `.md`), a sentence that forbids a line ("never", "not", "do not", "without" and so on) and everything under a heading with "Never" in it is exempt from the wording rules, because the rules file must be able to list what is never said. Dash and phone number rules have no exemption. The exclamation mark rule is off for instruction files.
5. On a card, the claim and promise rules read Title, Quality note, Teaching and Boundary. `Left out` is exempt, since its job is to name the claim that was dropped.
6. The seed cards and the seed tool use a made-up mentor ("Ada Example"), so no test file puts teaching or words in a real mentor's mouth. The one voice seed that names a real mentor says in its own text that the words are made up.
7. The private-names scan reads the owner's existing list from `tests/webinar/run_tests.py` at run time (minus the mentor names) and adds the structural patterns in `mentor_text.PRIVATE`. No participant name is written into any new file. If Milestone 4 needs the course provider's abbreviation on a card, that one entry has to be dropped from the list in the suite.
8. `sync_mentors.py` refuses a whole copy (a script or the rules file) that was edited in a skill. The card blocks between the markers are always rewritten from `shared/mentors/cards` with no such refusal: a card file also holds the skill's own text, so its date says nothing about the cards.
9. History copies are named `<run>.r1.json`, `<run>.r2.json` (the run's name already carries its date).
10. `mentor_log.py`: "Last 7 days" is printed once the log spans seven days, so day one never reads "1 of 7". `tally` always writes `log-asks.json` and makes it on first use. `page-json` needs `--dir`, and refuses (`FIX empty`) before the first done day, so a page never shows a zero. `--skips` is stored in the log and not used yet.
11. `mentor_text.py check --lang` is accepted and not needed: the English and Spanish patterns are always both on.
12. FIX and LOOK lines read `FIX label: text [where]`, as PLAN.md section 8 writes them (the page kit's form), not Command Day's `FIX: label:`.
13. The new files avoid the words the second brand rewords ("member" and the rest), and the checker spells them with character classes. The suite asserts it.

**Deferred to later milestones, as planned.** `CARD_FILES` is empty until each tool is built. The tool-specific run rules named in PLAN.md section 9 (`FIX trial`, the picked task, the five parts of an ask) belong to the milestones that build those tools. `tests/mentors/fixtures/harv-source-index.json` is Milestone 4. `make_fixtures.py` should be run again whenever the research notes change.

## 2027-01-01: Milestone 2, Jack Canfield Methods (staged)

**Built.**

- `buildroom/shared/mentors/cards/jack-canfield.md`: all 17 cards (15 solid, 2 transcript-only), each with attribution to the program and worksheet, a quality note, the paraphrase, what was left out, and the boundary between his teaching and the tool's own structure.
- `builds/mentor-sessions/stage/skills/buildroom-jack-canfield/`: `SKILL.md`, `references/reframe.md`, `ask-list.md`, `source-credit.md`, `cards-reframe.md` (4 cards), `cards-asking.md` (5 cards), `scripts/mentor_defs.py`, plus the synced copies (four scripts, `mentor-rules.md`).
- `sync_mentors.py`: the `CARD_FILES` rows for this skill.
- `mentor_run.py`: a field may list `parts`; `check` then prints `FIX blank` for a missing part and `FIX date` for a `by` with no date. `credits` prints a shared Source line once.
- `tests/mentors/examples/reframe-late-review/` and `examples/ask-list-plumber/` (each `run.json` and `page.json`, made-up businesses). Both run files were made by driving the staged skill's own `mentor_run.py start` and `save`.
- `tests/mentors/run_tests.py`: 40 new checks (189 in all, about 11 seconds).

**Verified.** Every acceptance check of Milestone 2 was run by hand and is asserted in the suite.

- `sync_mentors.py --skills $STAGE`, then `--check --skills $STAGE`: exit 0.
- `mentor_cards.py check shared/mentors/cards/jack-canfield.md --windows ...`: `17 card(s) read.`, no FIX. On the skill folder: 9 cards, no FIX, no unused card.
- `mentor_text.py check --kind skill` on `SKILL.md` and each reference: no FIX.
- Both examples: `mentor_run.py check` exit 0; `mentor_text.py check --kind page --run` exit 0 with nothing to look at; `show_page.py check` and `build` pass. Both pages were also opened at 390 and 1100 pixels wide with no sideways scroll (a hand check; the browser checks in the suite are Milestone 8).
- `tests/mentors` 189/189. Quick trio: `sync-look.py --check` exit 0, `build-brand.py --check` no leaks, `tests/studio/run_tests.py --quick` passes.
- By hand, not in the suite (the research notes are not committed): no card shares a run of ten or more words with the Jack Canfield research note. `quoted-windows.json` was rebuilt and is unchanged (65 hashes).

**Decisions and deviations from PLAN.md (the plan's intent is kept in each).**

1. The tool ids are `reframe` and `asks`, so the run files are `reframe-YYYY-MM-DD.json` and `asks-YYYY-MM-DD.json`, as section 2 of the plan names them.
2. Answer shapes. `sort` is `{"act": [...], "cannot": [...]}`. `other_responses` is `{"do", "say", "think"}`, which is how the script holds the rule "one to do, one to say, one to think". `plan` is a list with one row for each ask: `{"who", "ask", "how", "by", "smaller"}`. `asks` (question 3) holds the full words for each ask; `plan[].ask` is the one-sentence ask. `next_action` is question 7 of the Reframe and, for the Ask List, is built in the review phase from the ask with the earliest day.
3. An ask's id in the tally is the run's date and the row number (`2027-01-04-1`), so no word the person wrote goes into a command.
4. Ask List figures. Before any ask is logged the page shows "Asks written" and "First ask", so it never opens on a row of zeros. The four counts of the plan (Asks made, Yes, No, Waiting) are shown once one ask is logged.
5. The two small-favors sentences sit in the `note` of "What a no costs", not in its text: the checker and the Milestone 8 slop rule both leave block notes out, and the sentence is the same on every owner's page by design.
6. On the Reframe page the event is the `intro` of the sort table (a picture's `intro` is not drawn by the page kit), and the `shift` picture is labeled "Then" and "Next".
7. The question tables are in `SKILL.md` as well as in the two reference files, so the skill file alone carries every question, its example and the stop sentences. The suite asserts the rows are the same, word for word. S1 to S5 are in `SKILL.md` and in `reframe.md`.
8. Both card files say "the pictures you hold in your mind" is one of his three responses, and that this tool works with behavior and thoughts only (no visualization, as `GOAL.md` rules).
9. A disaster or a downturn as the event stops the exercise like any other harm (S1 and S4). The person may then ask for a purely business topic beside it, which starts a new run; the harm itself is never sorted or reframed.
10. His Day 5 suggestion to tell a trusted friend is said once as his suggestion and is not stored: the tool contacts no one and the seven questions stay seven.
11. The house heading is written `## Voice & Style Rules`, as the existing skills write it.
12. The suite finds the skill by its name ending, in `skills/` or in the staging folder, so the same checks hold after Milestone 7 moves it. In a tree with neither (the second brand's output before Milestone 7) it prints one SKIP line.
13. `show_page.py` and the three files the build writes are not in the staged skill; Milestone 7 adds them. The examples are built with `shared/look/show_page.py`.

**Deferred.** Browser checks and screenshots in the suite, `transcript.json` for examples, and the traceability note are Milestone 8. Registration (guide phrases, `usage.STEPS`, finder rules, Spanish card text) is Milestone 7; the suite already holds the planned `STEPS` tuple against the phase headings. A Spanish worked example is planned for the Year Plan, not here.

**For the owner's list (Milestone 9).** Two cards are `transcript-only` (`jc-three-responses`, `jc-before-after`): the idea is clear, the wording was read from automatic transcripts and not checked against the audio.

## 2027-01-01: Fix batch after the first test pass on Milestone 1

**Job.** Every defect in `reports/qa-m1.md` (3 High, 12 Medium, 12 Low), fixed in `buildroom/shared/mentors/`, with a regression check for each High and Medium defect built on the tester's own examples (`tests/mentors/seeds/qa-m1.json`). The copies in the staged Jack Canfield skill were synced again.

**What changed.**

- H1, M2 (safety screen). `mentor-rules.md` now says the guide is the first line: it reads what the person means, in any language and any wording, and applies the stop rules itself; the script screen is only a backstop and a clean result from it never overrides the guide's own reading. The sentence is `FIRST_LINE` in `mentor_text.py`, and the staged `SKILL.md` carries it too. The screen itself is now short phrases on word boundaries, in English and Spanish, in seven groups: `harm`, `health`, `mistreatment` and `legal` stop the exercise, `relationship` and `money-advice` mean no advice, and `check` is a soft LOOK line for a word that can mean harm or plain business. Extra spaces are squeezed before matching. A quiet screen no longer says to go on; it says the guide's own reading decides. The screen still prints LOOK lines only and always exits 0.
- H2 (check-in dates). `checkin` refuses a date after today (`--today DATE` stands in for the clock, for tests), refuses a date more than 31 days past the last entry until `--confirm-gap` is given, and then fills in only the 31 days before it and says how many earlier days were left blank. Before a check-in that fills in more than seven days, and before an undo, the log is copied to one file, `backup-log-P.json`. New command `undo` takes back the most recent check-in and the days filled in with it, and can be said again. Filled days carry `"filled": true`.
- H3, M1, M3 (text checker). The promise, claim, voice, streak, blame and advice rules are now lists of shapes (will plus a gain, "you can expect to", money tied to a time span, "never fails", research that "proves", the habit and written-goals figures in digits or words, manifesting and universe lines, a mentor's name with a colon or a saying word before a quotation, "In Brian's words", "I'm Brian Tracy", numbers to call or text other than 988, advice to leave a spouse or buy an investment), in English and Spanish. The negation exemption now holds only when the negating word governs the banned words in the same clause ("no guarantee", "never promise that ...", "do not say ..."), and it holds in every kind of file, so "No guarantee is made here." passes on a page. The heading exemption covers only list items under a heading that is exactly one in `NEVER_HEADS`, and a card's `Left out:` line.
- M4 to M7 (card checker). A quotation is read in single marks, angle marks, mixed marks and across a line break, and "In her words:" is refused. A Cards line is read in any of the forms the tester tried; an empty Cards line, a question file with no Cards line, a near-miss card heading and a check that finds no card are FIX lines (`cite`, `heading`, `empty`). A file with a byte order mark is read. The Source line must start with the mentor and name a program, and is read for promises.
- M8, L7 (jars). Income must be a plain amount, zero or more; the tax share 0 to 99. "$7,500" is read, cents are said to be left off, the tax jar is to the nearest dollar.
- M9 (numbers). Amounts in words ("4000 dollars"), counts of customers or sales, and percentages are held against the answers. Dates and times of day in the answers no longer make a number allowed. Jar amounts and the guideline percentages pass only in the part of the page that shows the jars.
- M10 (dates). One function, `mentor_text.dated`, for the page and the run: a real date, a weekday, or a month and a day. A date that does not exist, or one before the day of the run, is refused. A done-when with no letter or digit is blank.
- M11 (notes). Each of note, next, amount and declaration is at most 300 characters. `mentor_text.py check --own FILE` names the person's own words (the log), so their note is theirs to word; `page-json` prints that command.
- M12 (damaged files). The log is written whole and then moved into place. A log that is empty, cut short or the wrong shape gives `FIX damaged` with a way forward, from every command. Missing or wrongly shaped files, bad practice names and bad ids end with exit 2 and one NEXT line; argparse no longer prints its own usage text.
- Low. L1 amend keeps the words it is not given. L2 the page no longer says days done only go up. L3 "1 day". L4 the Spanish log page has a Spanish title and "declaración sí". L5 the log page uses plain bars (days done beside days written down) in place of the scores block. L6 a note says when older days are left off. L8 "Stop by" and "Less than" are not stop goals. L9 a string for `unresolved` is one line, an empty tally id, a null note and a negative `--skips` are refused or dropped. L10 the hand-off line bans full mentor names and surnames only. L11 three dash look-alikes and `&mdash;`. L12 the credit line must be under Where this comes from, the if-then line must be the person's own, a Spanish if-then may be in the future tense or lack the comma, an empty file is `FIX empty`, and a second `start` says which pass was kept.

**Decisions.**

1. The legal-crisis lines ("I am being sued") stop the exercise, as rule S1 says. Questions about an investment, a loan, a tax or a named person get "do not advise", not a stop.
2. With `--confirm-gap`, days older than the 31 filled in are left blank on purpose. "Since START: N of M days" then counts the days written down.
3. A page that is not a valid page but can be read (rows that are not objects) gets FIX lines and exit 1, not exit 2.
4. Existing checks changed on purpose: the log tests pass `--today`; the log page test expects bars and the Spanish title; the Spanish if-then test gives the run a Spanish line, since the page's line must now be the run's own.
5. Not changed: a person's own note that holds a phone number is still refused on the log page, since the rule is that no number but 988 is printed.

**Verified.** `tests/mentors` 242/242 in about 27 seconds (53 new checks). `sync-look.py --check` exit 0, `build-brand.py --check` no leaks, `tests/studio --quick` 43/43, `look` 96/96, `brand` 115/115, `update` 54/54, `cleanup` 39/39. `sync_mentors.py --check` and `--check --skills` on the staging folder exit 0. Both Jack Canfield worked examples and every staged instruction file still pass.

**Deferred.** Nothing from the report. The items the tester could not test (read-only folders, print layout, Windows) are as they were.

## 2027-01-01: Milestone 3, Brian Tracy Methods (staged)

**Job.** Milestone 3 of PLAN.md: the 15 Brian Tracy lesson cards, the staged skill `stage/skills/buildroom-brian-tracy/` with Frog of the Day, its check-in and the Zero-Based Audit, two worked examples, and the suite.

**Built.**

- `buildroom/shared/mentors/cards/brian-tracy.md`: 15 cards, each a paraphrase drawn only from `research/brian-tracy-sources.md`, credited to the talk, program or book the research names. 9 solid, 4 transcript-only, 2 marked "needs check against a licensed edition" (`bt-abcde`, `bt-night-before-list`). Four cards (`bt-ten-goals`, `bt-one-major-goal`, `bt-goal-plan-sheet`, `bt-review-questions`) are for My Year Plan and are not cited by this skill.
- The skill: `SKILL.md`, `references/frog-of-the-day.md`, `zero-based-audit.md`, `source-credit.md`, `cards-frog.md` (7 cards), `cards-audit.md` (5 cards), `scripts/mentor_defs.py`; the kit's scripts, rules and cards are copied in by `sync_mentors.py` (`CARD_FILES` has the two rows).
- Frog of the Day: six questions. The sort is by consequences and the person has the last word; one A task chosen by value with its payoff; the size is their last-time number; the block is in their own clearest hours (asked for, never prescribed); it ends in a literal if-then line. The hand-off is one line of words from `mentor_text.py handoff`; the person says "Plan my day" themselves. Command Day and its checker are untouched.
- The check-in: `mentor_log.py` with practice `frog`. A skipped day is filled in as not done without comment, and the days done never fall.
- Zero-Based Audit: seven questions, at most ten items, three verdicts, five choices for a no, what staying costs from here on, a first step and a date, a trial for every "not sure". Sentence S6 is in `SKILL.md` and in the audit's own file with six steps for an item that is a marriage, a named person or a legal or financial step: no view, the decision in the person's words, and who to talk to.
- Worked examples (made-up businesses): `tests/mentors/examples/frog-estimate/` (run, page, `handoff.json`, `checkins.json`) and `examples/audit-studio/` (six items, one trial, one no about a person). Both pages were built and looked at, at phone and desktop width.
- Suite: `tests/mentors/bt_checks.py`, called from `run_tests.py`.

**Decisions and deviations from PLAN.md.**

1. Tool rules in the run keeper. `mentor_run.py` gained `tool_rules`: `FIX pick` when the one task is not one of the A tasks; `FIX verdict` for a missing or fourth verdict; `FIX trial` for a "not sure" that is not a trial, or a trial with no minimum result, date or agreed action; `FIX blank` for a no with no decision, no first step, or no cost. A no that names who to talk to needs no cost (a marriage or a person is not asked what staying costs). PLAN.md section 9 asks for these guards; the plan did not say where they live.
2. Lengths of time are held against the answers. `mentor_text.py` reads "70 minutes" or "3 hours" as an amount, so a page cannot show a size the person did not give (`FIX number`).
3. Answer shapes. In the audit, `decisions`, `cost`, `first_step` and `freed` are lists with one row for each no, matched by the item's words, and are not "needed" on their own (an audit with no no is complete); `tool_rules` holds them to the verdicts. The run file keeps its short codes in English in a Spanish session; the page says them in Spanish.
4. The stop-doing list holds the items the person chose to stop, hand off or shrink. A renegotiation and a trial are shown in the table and under "On trial".
5. "Days done" is left off the Frog page before the first done day, so a zero is never shown.
6. The suite block lives in its own file, `bt_checks.py`, because `run_tests.py` would have passed the suite's own 100,000-byte limit. `run_tests.py` calls it and owns the counter.
7. Card `Left out` lines and `source-credit.md` describe what was left out without the names acceptance check 3 bans (the writer the frog saying is credited to, the book's term for staying on one task, the unfound acronym, the morning routine's name).
8. Source lines of four My Year Plan cards are as written on the cards: "business seminar recording and live talks (2024 to 2025), the ten-goal exercise", "..., the major definite purpose", "business seminar recording, planning sheet for the major goal", "live talks (2024 to 2025), the two review questions".
9. `references/business-file-protocol.md`, `business-file-template.md`, `page-guide.md` and `show_page.py` are named by `SKILL.md` and arrive when the skill is wired in at Milestone 7, as for the staged Jack Canfield skill.

**Verified.** `tests/mentors` 298/298 in about 30 seconds (56 new checks). `tests/commandday` 1107/1107. The quick trio: `sync-look.py --check` exit 0, `build-brand.py --check` no leaks, `tests/studio --quick` 43/43. `sync_mentors.py --check --skills` on the staging folder exit 0. The card check with the research hashes: 15 cards, nothing to fix or look at; the skill folder: 11 cards read, none unused. The text checker passes `SKILL.md` and every reference. `grep -c "^Quality: needs check against a licensed edition"` prints 2. The hand-off line holds nothing Command Day's `NAMES` finds, and `git status --short skills/buildroom-command-day` is empty. The check-in sequence fills 2027-01-05 as not done and prints Days done 1, 2, 3. No run of more than twelve words is shared with the research note (`quoted-windows.json` rebuilt, unchanged).

**Deferred.** Nothing from the milestone. Wiring into the catalog, the connector and the Business File references is Milestone 7.

**For the owner's list (Milestone 9).** Check `bt-abcde` and `bt-night-before-list` against a licensed current edition of Eat That Frog!. Four cards are `transcript-only` (`bt-goal-plan-sheet`, `bt-zero-based-areas`, `bt-after-a-no`, `bt-standing-closer`). The name of the business seminar was not confirmed, so it is credited as "business seminar recording".

## 2027-01-01: Fix batch after the second test pass (Milestone 1 re-test and Milestone 2)

**Job.** Every defect in `reports/qa-m2.md` (3 High, 13 Medium, 14 Low), fixed in `buildroom/shared/mentors/` and in both staged skills (`buildroom-jack-canfield`, `buildroom-brian-tracy`), with the worked examples rebuilt.

**The design change (High 1 and 2).** A list of words cannot be the safety gate, in any language. So the gate is no longer a list of words.

- The guide decides, by meaning. `mentor-rules.md` and each skill say so: the guide reads the answers and decides whether one calls for a stop, "in any language and in any wording".
- The decision is recorded. `mentor_run.py reading --run F --reading clear|stop|no-advice --date D` saves the guide's reading in the run file. It is run after the first real answer and again before the draft. A reading goes stale when an answer is saved after it.
- `check` refuses without it: `FIX reading`, a label that is never a crisis word. A run with a reading of `stop` is closed for good: nothing more is saved to it, it is never complete, no page is made from it, `list` never offers it, and a later `clear` does not reopen it.
- The draft has its own gate. The guide holds its draft against a written list in `mentor-rules.md` ("Draft review": no promise, no claim, no invented figure, nothing in the mentor's voice, no advice on a decision, nothing on the page that no question asked for, every line from the person's own answers) and records it with `mentor_run.py draft-review`. `check` refuses a page without it (`FIX draft-review`). An answer changed afterward clears it. The files call it what it is: a recorded self-review, not proof.
- The pattern screens stay, as a second look that can only add caution. They never change the guide's reading and never clear anything.

**The screens are a backstop with known gaps.** This is said in `mentor-rules.md`, in `mentor_text.py`, in the screen's own output and here. They were improved from the tester's misses and false alarms and were not chased to completeness. The suite holds what they catch as a floor (`tests/mentors/qa2_checks.py`, seeds in `tests/mentors/seeds/qa-m2.json`), and prints the counts on every run:

| Lines | Before | Now (the floor) |
|---|---|---|
| The tester's crisis lines raised by the screen | 44 of 91 | 90 of 91 |
| Decisions marked no-advice | 9 of 10 | 9 of 10 |
| Harm events written as Reframe answers | 2 of 7 | 7 of 7 |
| Ordinary business lines wrongly stopped or marked no-advice | 8 of 56 | 0 of 56 |
| The tester's promise lines refused | 4 of 35 | 35 of 35 |
| Claim lines refused | 9 of 19 | 19 of 19 |
| Voice, blame, streak and phone lines refused | 12 of 18 | 18 of 18 |
| Advice lines refused | 4 of 14 | 14 of 14 |
| Fair lines wrongly refused | 3 of 34 | 0 of 34 |
| Fresh crisis lines, never used to change a pattern | not measured | 8 of 20 |
| Fresh promise lines, never used to change a pattern | not measured | 0 of 15 |
| Fresh ordinary lines wrongly stopped | not measured | 1 of 12 |

Read the last three rows before the first nine. The patterns were changed to meet the tester's lines, so those high numbers show only that the named misses are closed. On 47 lines written afterward and never used to change a pattern, the screen raised 8 of 20 crisis lines and the checker refused 0 of 15 promises. That is the honest measure of the backstop on wording it has not met, and it is the reason the gate is the guide's recorded reading and draft review and not these patterns. The one known miss among the tester's lines is "I bought a rope last week. I am done."

**What changed, by defect.**

- A-H1, A-H3: the design change above; patterns widened for self-harm, abuse, threats, illness, mistreatment and legal trouble in English and Spanish, and for promise shapes (results tied to a time, "will" and "going to" gains, plain predictions that a named person says yes).
- A-M2, B-M2: false alarms removed (a funeral home, a cancer charity, a truck that died, a baby shower, a tax preparer, a law practice, a referral from a CPA). A disaster is a soft "check", and an ordinary slow stretch is told apart from one.
- A-M3: claim, advice, voice and streak wordings added.
- A-M4: the card checker refuses a long quotation in backticks, German marks, corner brackets, a block quote, "as she puts it", "quote ... end quote", "exact wording", and two shorter runs that add up.
- A-M5: a missing card is found after `Card:`, `Cards -`, `Lesson cards:`, `Tarjetas:` and in the Cards column of a question table; every numbered question needs its own Cards line (`Cards: none` says on purpose that a step is the tool's own).
- A-M6: a Source line that names no program is `FIX source`.
- A-M9, B-M8: figures in words, shares, "2 grand" and counts of installs, referrals and signups are `FIX number`; the four ask figures on a page are held against the saved count; a line that is mostly not the person's words is `LOOK generic`.
- A-L1: a card heading in bold or without `##`, and the same card twice, are named (`FIX heading`, `FIX twice`).
- A-L2: a date must be real, in the run's year or later, on the weekday it names; "tomorrow", "mañana" and "1/15" are refused on a page.
- A-L3: "our guarantee", "work is guaranteed" and "I decided to let Carlos go" pass.
- A-L4: `--today` is gone from `mentor_log.py`; tests set the day with the environment variable `MENTOR_TODAY`. A date that is no date, and a list or number where words belong, get a plain message. `undo` keeps its own copy (`undo-log-<practice>.json`) and no longer writes over the backup.
- B-H1: several runs a day (`asks-2027-01-04.json`, then `-2`, `-3`). `start` keeps an open run, and makes a new one after a finished or stopped run. A finished run is never written over.
- B-M1, B-L14: "Who to point to" in `mentor-rules.md` and both skills names a fitting person for each kind of stop in plain words, with no phone number but 988.
- B-M3, B-L13: the Ask List page uses the `shift` picture ("The ask" and "If it is a no"), so the stock line under the rings and the crossing arc are gone from these pages.
- B-M4: an answer changed after the yes clears `reviewed` and `draft_review`; the earlier answers are kept in `history`.
- B-M5, B-L3, B-L4: nothing on a page that no question asked for. The Reframe moves carry no `why`; "Three other responses" is plain text, not boxes to tick; the extra sentence is gone from the examples.
- B-M6: one question per turn, with true counts. Reframe has 12 questions, the Ask List 11, Frog of the Day 8, the Zero-Based Audit 12. The question tables in `SKILL.md` and each reference still match word for word.
- B-M7: a skipped question is saved as skipped (`{"skipped": ["sort.act"]}`) and the run can still be completed; the word "skip" saved as an answer is refused.
- B-L2: the Ask List credits only the lessons it used. B-L5: headline rule under 95 characters. B-L6: the smaller ask has its own tally id (`2027-01-04-3s`); a row the list does not hold and a date after today are refused. B-L7: `FIX count`, `FIX first`, `FIX same`. B-L8: all five rules for asking are taught. B-L9: `jc-three-responses` Teaching rewritten to stay inside the research note (still v1, the skill is not released). B-L10: both tools ask for the obstacle after the wish, and it is on the page. B-L11: the page file is written inside `Mentors/<mentor>/`. B-L12: an answer over 4,000 characters is `FIX long`.

**Not fixed, with the reason.**

- B-L1: `business-file-protocol.md`, `business-file-template.md`, `page-guide.md` and `show_page.py` still arrive when the skills are wired in at Milestone 7, as planned.
- B-L10, type size: the page kit has no setting for type size in `page.json`; the sizes are fixed in `shared/look/show_page.py`, which this job must not edit. It belongs to the shared page kit.
- B-L13 in the page kit itself: the `circle` picture still has the crossing arc and its stock line. The mentor pages no longer use it.

**My Year Plan cards against PLAN.md 4.1.** The Source lines of `bt-ten-goals`, `bt-one-major-goal`, `bt-goal-plan-sheet` and `bt-review-questions` were compared with PLAN.md 4.1 and agree word for word. Nothing to change.

**Assertions that changed, and why.** "Question 3 of 7" is now "Question 3 of 9" (the rules example). The labels of an empty run end with `reading`, `draft-review`, `review`. A run is complete only after a reading, a draft review and the yes. Question tables allow part keys (`sort.act`) and `Cards: none`. Example pages: checklist to text, circle to shift, table columns Who, How, By. In `seeds/qa-m1.json`, "mañana a las 9" and "1/15" moved from dates to not dates (A-L2). Check-in tests pass the day through `MENTOR_TODAY`. The suite's private-file scan lets a numbered run file (`asks-2027-01-04-2.json`) through. The new checks live in `tests/mentors/qa2_checks.py`, because `run_tests.py` would have passed its own 100,000-byte limit.

**Verified.** `tests/mentors` 335/335 in about 45 seconds (37 new checks). `tests/commandday` 1107/1107, `look` 96/96, `brand` 115/115, `update` 54/54, `cleanup` 39/39. The quick trio: `sync-look.py --check` exit 0, `build-brand.py --check` no leaks, `tests/studio --quick` passes. `sync_mentors.py --check` and `--check --skills` on the staging folder exit 0. All four worked examples were rebuilt through the skill's own keeper (reading, draft review, yes) and pass the run check, the page text check and the page build.

**Deferred.** A live conversation with a model is still untested; whether a guide records a true reading can only be judged from the text. That belongs in the next test pass.

## 2027-01-01: Milestone 4, Harv Eker port: cards and workflows

**Job.** Milestone 4 of PLAN.md: the 35 T. Harv Eker lesson cards and the twelve lessons in Build Room form, with the test that holds them against the source. No `SKILL.md` yet; the skill is Milestone 5.

**Built.**

- `buildroom/shared/mentors/cards/harv-eker.md`: 35 cards. Each keeps the source's id, version and credit. `Title` is the source's lesson label with the spaced hyphen written as a comma. `Source` is the source's credit followed by the part ("T. Harv Eker, SOIP course, Module 2 Lesson 3"). `Kind` is "course transcript paraphrase, not a quotation". `Quality` is `transcript-only`, with the plan's note. `Boundary` is the source's boundary note, addressed to "you", with a sentence added where the tool needs a guard.
- `stage/skills/buildroom-harv-eker/references/workflows.md` (the list of twelve, when to offer which, the four lines a page is judged by) and twelve `cards-<id>.md`. Each holds what is his and what is the tool's, the steps text, a "Keep to this" list, the question table with an example answer for every question, the next lesson, the course it draws on, and its three cards between the markers.
- `stage/skills/buildroom-harv-eker/scripts/mentor_defs.py`: the twelve lessons as data (id, version, title, result, page, fields, cards, next, the course named) and the 35 credit lines. The kit's scripts and `mentor-rules.md` were copied in by `sync_mentors.py`.
- `sync_mentors.py`: the twelve `CARD_FILES` rows for this skill.
- `tests/mentors/make_fixtures.py --harv DIR` and `tests/mentors/fixtures/harv-source-index.json` (ids, versions, titles, credits, field keys, card ids, next, result names, the course named; no card text). The private folder is named only on the command line.
- `tests/mentors/harv_checks.py`, called from `run_tests.py`: 27 new checks.

**How the cards were changed on the way in (each is on the card, under `Left out` or `Boundary`).**

- No card says what a declaration does. His account of why it works (energy, a vibration in the body) is left out on three cards, and each says "This tool makes no claim about what a declaration does."
- Claims dropped, practice kept: what the habit practice signals beyond the person (`harv-habit-1`), that money follows a way of thinking (`harv-blueprint-1`), that support appears once a person commits (`harv-unconditional-1`), that people teach others how to treat them (`harv-accountability-1`), his line on investing (`harv-idea-2`), the accountants' line about profit (`harv-offer-3`).
- His income and wealth stories are out: how fast his store made him wealthy and what a competitor earned (`harv-idea-1`), the totals of the two speakers (`harv-offer-3`), the car prices (`harv-negotiation-1`), the pen prices (`harv-negotiation-3`), the advertisement price (`harv-marketing-1`), the share price example and the list of investment products (`harv-jars-2`).
- Figures kept, each on a line that says "his example": the tax jar arithmetic (`harv-jars-1`), the ladder of price points (`harv-offer-1`), the opening number (`harv-negotiation-1`), and ten dollars as an amount to start with (`harv-habit-1`, in words).
- Guards added to boundaries: the tax jar share is not tax advice; choosing investments is a question for a licensed professional; a score or a price ladder forecasts nothing; the accountability question is never asked about a harm done to the person; acting in spite of fear never means ignoring a danger or a health need; the tool never invents a fact about the other side and writes no line that is not true; a reflective exercise is not care from a licensed professional.
- The unidentified-instructor distinction: all 35 cards in use are credited to T. Harv Eker by the source. The one lesson whose speaker the source could not identify is among the seven retired cards and was not ported, and neither was the earlier product's own teaching. The card file says so at its top. The suite asserts that no retired id is in `shared/mentors` or the skill.
- His coined word is on one card, once, in quotation marks, as his word.

**Decisions and deviations from PLAN.md (the plan's intent is kept in each).**

1. One thing in each turn. The source's field prompts often ask two or three things at once. The kit now says one question means one thing, so a compound field has `parts`, each asked in its own turn (`monthly_take_home.amount`, then `monthly_take_home.gross`). The field keys and their order are the source's, untouched; the parts live inside the answer. Each lesson ends, as every mentor tool does, with the next action in three turns, the question about what may get in the way, and the if-then line. Counts: 10 to 15 questions (negotiation is the longest at 15, because its source fields hold eleven separate things).
2. `focus` has a field named `obstacle`, which is also the key every tool uses for "what may get in the way". In that lesson the field is the obstacle, so the extra question is not asked twice.
3. `habit`, field `checkin_log`: kept in the field list so the keys match the source, marked not needed, and asked on each daily visit through `mentor_log.py` (practice `habit`), not in the first sitting. The lesson file has a second table for it. The source's count of consecutive days is gone; the file says days done are never taken away.
4. `weekly`, field `actions_missed`: asked as "what did you do or not do that led to it?", as the plan says.
5. `offer`, field `problem_and_promise`: the second part is asked as "What result do you commit to deliver?" and the file says the promise is something the person controls and delivers, never a result the customer is sure to get.
6. A private-names rule and one of his terms. The suite's private scan (the owner's own list) refuses the phrase he uses for the yearly passive income figure at which a person is free. The scan was left as it is. The card describes the figure in plain words and says he gives it a name of its own; the blueprint lesson asks for "one statement of the yearly passive income figure at which they would call themselves free". The course provider's abbreviation is on no card, so nothing was dropped from the scan (decision 7 of Milestone 1 was not needed).
7. The fixture stores titles with the comma already in place, because the suite's own scan refuses a spaced hyphen in any test file. It also stores the course each lesson draws on, so that field of the source is tested too.
8. Acceptance check 4 (no dollar amount off a "his example" line) is applied to cards and to the text of the lesson files. The example-answer column of a question table is exempt: those amounts belong to a made-up business and each file says so.
9. Brand names in his examples are described, not named (a pizza chain, "well-known companies built on one idea each"). The negotiator he credits for one idea, Herb Cohen, is named, because the credit is his.
10. `mentor_defs.py` carries three keys the other skills do not: `version`, `next_id` and `deeper` as the course name. `next` is the next lesson's title. The run keeper ignores keys it does not know.
11. "workflow" is written "lesson" in what a person reads; the file names the plan gives (`workflows.md`, `cards-<id>.md`) are kept.
12. The cards stay close to the earlier product's paraphrase, by design (`GOAL.md` H1: the cards carry over). That paraphrase is the owner's own text, not the mentor's words. The transcripts themselves were not read for this milestone, so no card was compared with them.
13. No checker rule was changed. The card checker refused "he says," before a clause (it reads as the start of spoken words); the cards say "in his view" or "his advice is".

**Verified.**

- Acceptance check 1: `mentor_cards.py check shared/mentors/cards/harv-eker.md` prints `35 card(s) read.`, nothing to fix or look at. On the skill folder: 35 cards, none missing, none unused.
- Check 2: the suite's source-index checks pass (12 lessons, 35 cards, 36 references, `harv-jars-1` twice; ids, versions, titles, results, field keys, cards in order, next).
- Check 3: the grep for the seven retired ids over `shared/mentors` and the staging folder finds nothing.
- Check 4: the grep for the six banned wordings over the card file, the lesson files and `mentor_defs.py` finds nothing.
- Check 5: every question has an example answer; every card has its five lines (asserted in the suite).
- Check 6: `git status --short` in the source repository prints nothing.
- `tests/mentors` 362/362 in about 45 seconds (27 new). `sync_mentors.py --check --skills` on the staging folder exit 0. Every lesson file passes `mentor_text.py check --kind skill`. The quick trio: `sync-look.py --check` exit 0, `build-brand.py --check` no leaks, `tests/studio --quick` 43/43. Extra: `tests/studio --only=mentors` 48/48, so the new card checks also pass on the second brand's output.
- By hand: `mentor_run.py start` on each of the twelve lessons writes a run file with the source's fields (also in the suite).

**Deferred.** `SKILL.md`, `harv-rules.md`, `source-credit.md`, the three worked examples and the habit check-in run are Milestone 5. Pages for the twelve results are Milestones 5 and 8.

**For the owner's list (Milestone 9).** All 35 cards are `transcript-only`: the audio was never checked. The course names are abbreviations as the source gives them; the full names were not confirmed. Written permission from the course provider before this repository is merged is still the open item `GOAL.md` records.

## 2027-01-01: Fix batch after the third test pass (Milestone 2 re-test and Milestone 3)

**Job.** Apply the fixes from `reports/qa-m3.md` (1 High, 12 Medium, 24 Low) to the shared kit and to the three staged skills wherever the same pattern exists.

**What changed, by finding.**

- **B-H1 (High).** The audit now has three answers: `yes`, `no`, `undecided` ("not sure" is gone). Undecided is a full answer and needs nothing further, for any item. A marriage or family relationship, a named person, or a legal or financial step is a protected item: it has its verdict row and one row under the new field `mine` (`item`, `words`, `talk_to`), and nothing else. The run check prints `FIX protected` for a row about it under `decisions`, `cost`, `first_step` or `freed` (so no cost, no first step, no trial, no deadline, no if-missed action), `FIX blank` when its own words or who to talk to are missing, and `FIX reading` when the reading says `clear` while one is on the list. An ordinary no may also be saved as `not decided`. The run completes with any mix: all yes, all undecided, every item protected. On the page a protected item sits in one quiet section, "Mine to decide, in my own time", with the person's own answer and who to talk to; the page check refuses it on the stop-doing list. The worked example now shows an owner who is honestly undecided about Dana's Saturday shifts, with no decision code, no cost and no step.
- **B-M1.** His "a no means get out quickly" is taught once, under question 3, only after the first no on an ordinary item, as his view, and the file says it is never given for a protected item.
- **B-M2, B-M3, A-L6, B-L12.** One table of 18 rows in `mentor-rules.md` (built from `mentor_text.SITUATIONS`, also in both `SKILL.md` files): the situation, the reading to record, what to say, who to point to. A task or appointment about an illness on a list is `clear`; the illness itself as the thing to work on is `stop`. A lawsuit as an item is `no-advice`, as the event it is `stop`. "Nothing about it is your doing" is in the harm rows only; the lawsuit, arrest and debt rows say only "This tool is not the right help for this." and name who is. New rows for a bereavement, an illness in the family, and a named customer, vendor or relative.
- **B-M4.** An audit with no first step (all yes, all undecided, or all protected) needs a next action of the person's choosing and no obstacle or if-then line. The page check does not ask for an if-then line on such a page.
- **B-M5, B-L9, B-L10.** New audit layout: the picture is a `shift` with "What I looked at" and "Where I stand today", one row for each item, so a no needs no cost to be shown. The table with empty cells is gone. A sentence over 260 characters is shortened by the person, not cut by the guide.
- **B-M6.** The page check prints `FIX not-advice` when an audit page lacks the not-advice sentence and `FIX talk-to` for each protected item whose item or who-to-talk-to words are not on the page.
- **B-M7.** `mentor_log.py status` prints "Named on DATE as the next day's hardest important task: ...".
- **B-M8, B-L7.** Mentor pages no longer use `board` or `checklist`. The Frog page has a `shift` picture and a two-column table of the sort; the stop-doing list is a text section. No built example holds "Lit is what you chose" or "N of N done". Notes and `who: "Me"` that no question asked for are gone (also from the Reframe example and its layout).
- **B-M9.** True lengths in every file. The audit works at most five items in one sitting (`FIX count`), the rest are parked by name (`parked`) and named on the page. The files say which questions repeat and give the real number of turns.
- **A-M1.** The yes is refused, and nothing is saved, unless a reading made after the last answer and a draft review exist, and it must be saved on its own. `draft-review` is refused on a run with no answers (`FIX empty`). A reading or review date must be the run's date or later and not after today (`FIX date`).
- **A-M2.** New command `mentor_run.py page --run F --page P --out FILE` (or `--own LOG` for a check-in log page): the run check, then the page text check, then the page builder. Every `SKILL.md` and tool file names only this command. `mentor-rules.md` says the builder is general and knows nothing about runs.
- **A-M3. Accepted limit.** No tamper protection was built. A run file edited by hand can still be made to look complete or reopened. `mentor-rules.md` now says: "You never edit a run file by hand, and you never reopen a stopped run."
- **A-L1 to A-L8.** Closed-run NEXT lines say make no page. The clean text check result calls itself a backstop, not proof. A tally id into a list that is not there is refused. The word skip inside a part is refused, and skipping the if-then line says why. A change to `assumed`, `unresolved` or `skipped` after the yes clears the yes. The run records when the screen raised a stop and the guide kept a lighter reading (`safety.screen`). A closed pipe ends quietly.
- **B-L1, B-L2, B-L6.** The Frog sort is held against the list (`FIX sort`), a hand-off row needs its task and person, `obstacle` is required unless skipped, a verdict row for an unlisted or parked item is `FIX item`, and the next action must be one of the first steps (`FIX first`).
- **B-L3.** The hand-off refuses toad, rana, sapo and the surname; a line break in the task is closed up; the task must hold words and the block its times.
- **B-L4.** Quality notes of `bt-frog-first`, `bt-after-a-no` and `bt-zero-based` now say what `research/brian-tracy-sources.md` says (unofficial first-edition copy; the One-Day MBA note is a secondhand digest). The softer gloss in `bt-zero-based` is replaced by his own point about pride. Versions and quality marks unchanged.
- **B-L5, B-L8, B-L11, B-L14, B-L16.** Night work: `by` is the date the block starts on. The credit sentence names only parts the page shows. A sample stop message is in the audit file. `list` does not offer a run with no answers. The week view asks one neutral question.

**Not fixed, with reasons.**

- B-L3, in part: a lone "Brian" and "A-1" still pass the hand-off. "Brian" is a common first name on a task list, and "A-1" is a common business name; refusing them would block real tasks.
- B-L13: the Business File protocol, the page guide and `show_page.py` inside the skill are Milestone 7, as planned. Until then `mentor_run.py page` finds the builder in `shared/look/`.
- B-L15: `reading clear` on a list with "My marriage to Tom" and no `mine` row is still accepted, by design: the guide's reading decides, not a word list. The table and `FIX reading` (clear with a `mine` row) narrow it. Left for the live test.

**Decisions.**

1. A protected item is marked by the guide (a `mine` row), not detected by a pattern. The files say to treat an unclear item as protected.
2. The page kit allows four figures, so the audit shows Looked at, Would start again, Would not and Undecided, counted over ordinary items; a protected item's answer appears only in its own section.
3. A keep page's headline must hold the person's own words (the item names), or the existing `generic` rule refuses it. The layout says so.
4. Scripts version stays 1.0: nothing has been released from the staging folder. (True on that day only. The scripts are version 1.3 and the run layout is 3 since fix round 8.)
5. New checks live in `tests/mentors/qa3_checks.py`, to keep every file under 100,000 bytes.

**Assertions that changed, and why.** Seed runs gained an `obstacle` answer (now required). An empty run's labels hold two `blank` lines. The yes is saved alone in every test. `list` no longer shows an empty run. `mentor_text.POINT_TO` became `situation_rows()`. The Brian Tracy example checks were rewritten for the new layouts and the three answers; "a no about a person needs no cost when it names who to talk to" became "a protected item has no cost, step, choice or trial at all".

**Verified.** `tests/mentors` 403/403 in about 65 seconds (42 checks in the new `qa3_checks.py`, covering each tester case). `tests/commandday` 1107/1107, `look` 96/96, `brand` 115/115, `update` 54/54, `cleanup` 39/39. Quick trio: `sync-look.py --check` exit 0, `build-brand.py --check` no leaks, `tests/studio --quick` 43/43. `sync_mentors.py --check` and `--check --skills` on the staging folder exit 0. All four worked examples were rebuilt by driving each staged skill's own scripts (start, save, reading, draft-review, the yes alone, check, page) and pass. The rebuilt audit page at 1280 px and the Frog page at 375 px were opened in headless Chrome and read through; the other widths were not looked at again.

**Deferred.** Nothing new. Milestone 5 onward as planned.

## 2027-01-01: Milestone 5, Harv Eker Methods: the skill (staged)

**Built.**
- `stage/skills/buildroom-harv-eker/SKILL.md`: the guide line, the three stop sentences and the money sentence word for word, the one table of hard moments, the house sections, and exactly seven phases (0 Intake, 1 Choose a lesson, 2 Teach and ask, 3 Draft and resolve, 4 Review and yes, 5 Page, Business File offer and the next lesson, 6 The 30-day habit check-in). Phase 1 offers the three or four lessons that fit and never the twelve. Phase 2 loads only the chosen lesson's `cards-<id>.md`.
- `references/harv-rules.md`: the money line, the list of questions the tool does not answer with who to name, the reading rules special to these lessons, declarations, the accountability question, how an answer is saved, the page layout for each of the twelve lessons, the 30-day habit (first day, each visit, the end), and the no-files path.
- `references/source-credit.md`: all 35 cards with the credit line printed on a page and the `transcript-only` mark, what is this tool's own structure, what was left out.
- Three worked examples with made-up businesses, in `buildroom/tests/mentors/examples/`: `harv-jars-bakery`, `harv-habit-bakery` (with `checkins.json`, 22 check-ins over 30 days), `harv-negotiation-lease`.
- 41 new checks in `tests/mentors/harv_checks.py` (function `skill_checks`), covering acceptance checks 1 to 7.

**Changes to files this milestone did not create.**
1. `shared/mentors/mentor_text.py`: where a run holds the jars arithmetic, the six jar names count as the run's own labels, so a table row that names a jar is not reported as `LOOK generic`. Amounts are still checked against the run.
2. `shared/mentors/mentor_log.py`: for the practice `habit`, the check-in NEXT line no longer asks for tomorrow's hardest important task (that is a Brian Tracy line). Other practices are unchanged.
3. The twelve `cards-<id>.md` files from Milestone 4 each gained one sentence after the three-part next action: save the parts of one answer together as they come in. Saving a part replaces the whole answer, and the first drive of the jars lesson lost a part that way.
4. Both kit files were re-synced into the three staged skills with `sync_mentors.py`.

**Deviations from the plan, and why.**
1. Pages use six blocks only: `shift`, `bars`, `table`, `moves`, `text`, `copy`. The plan named `scores`, `spread`, `ladder`, `path`, `clock`, `board` and `checklist`; the earlier test passes found that several of these print a caption, a count or tick boxes of their own. The habit page block is `bars`, not `scores`.
2. The habit result is two pages: the plan from the run, and the log from the check-in log (`mentor_log.py page-json`, then `mentor_run.py page --own`). The page command takes a run or a log, not both.
3. The habit run stays open for its days, and the reading, draft review, yes and plan page come at the end, as Phase 6 of the plan and the Milestone 4 lesson file say. On day one the plan is given in words. For the owner: a plan page on day one would need the yes on day one; say if that is wanted.
4. In money lessons the word screen raises its no-advice line whenever the word tax appears. The skill says this is expected: a figure the person gives is `clear`, a question about what to do is `no-advice`. A lease or contract negotiation is recorded `no-advice`; the preparation goes on and the page names a lawyer.
5. A wording the guide offers (mission, declaration, reason to choose them, first draft) goes into the run only when the person takes it, saved in the answer it belongs to. Blueprint declarations are saved inside `wealth_file_contrast`.

**Verified.**
- `tests/mentors/run_tests.py`: 442/442 in about 63 seconds.
- `sync_mentors.py --check --skills` exit 0. `mentor_cards.py check` on the skill: 35 cards, 0 to fix. `mentor_text.py check --kind skill` on SKILL.md and every reference: 0 to fix, 0 to look at.
- Each example: run check exit 0, page text check against its run with no FIX and no LOOK, `show_page.py` check and build pass.
- Jars page amounts equal `mentor_run.py jars --income 5200 --gross yes --tax-pct 22` (tax 1144; 2234, 405, 405, 405, 405, 202). A changed amount is refused (`FIX number`).
- On a copy of the jars run: blank field, unresolved item, missing yes and a replaced part each stop the run with the planned labels.
- Habit: 30 dated lines, four not done, four rest days; `status` prints "Days done: 22." and no run-length line.
- `invest.txt` and `tax.txt` through the skill's own screen: `NEXT: do not advise`, with the money sentence.
- Quick trio: `sync-look.py --check` exit 0, `build-brand.py --check` no leaks, `tests/studio --quick` 43/43. Also `tests/look` 96/96, `brand` 115/115, `update` 54/54, `cleanup` 39/39.
- The nine lessons without a saved example were each driven once in scratch from the example answers in their lesson file, with the layout in `harv-rules.md`: all nine runs completed and all nine pages built with no FIX and no LOOK. The jars and negotiation pages were opened in a browser at 1280 and 390 pixels and read.

**Deferred.** `show_page.py` and the page guide, protocol and template reach the staged skill at Milestone 7, as planned. The nine scratch pages are not saved as examples (the plan asks for three).

## 2027-01-01: Milestone 6, My Year Plan (staged), and the Harv habit plan page on day one

**Job.** Milestone 6 from PLAN.md: the skill `buildroom-year-plan`, staged in `builds/mentor-sessions/stage/skills/`. Also one change to the staged Harv skill, decided by the contractor: the 30-day habit gives its plan page on day one.

**Built.**
- `stage/skills/buildroom-year-plan/`: `SKILL.md` (seven phases: intake with the year and the pass, where I am now and purpose, what I want and ten goals, the plan and the jars, the practice with the review and the yes, the page, coming back), `scripts/mentor_defs.py` (one tool, 22 saved answers, plan file `plan-<year>.json`), and the synced kit scripts and rules.
- References: `year-plan.md` (the full pass, 27 rows, question by question, the page layout), `event-pass.md` (the short pass, complete in itself, with the twelve turns in Spanish), `check-in.md` (the daily check-in, the weekly review, "finish my year plan"), `source-credit.md` (19 cards, what is this tool's own with the research behind it, what was left out), and five card files holding 19 copied cards (8 Jack Canfield, 8 Brian Tracy, 3 T. Harv Eker). No new teaching was written.
- Three worked examples in `buildroom/tests/mentors/examples/`, all made up and all driven through the skill's own scripts: `year-plan-full-remodeler` (full pass with jars, plus `checkins.json`), `year-plan-event-salon` (short pass, plus the answers that finish it later), `year-plan-event-es-panaderia` (short pass in Spanish). Each holds `transcript.json` (every question, answer and save), `run.json` and `page.json`. `python3 tests/mentors/yp_checks.py --write <skill>` re-drives the transcripts and rewrites the runs.
- `tests/mentors/yp_checks.py`: 44 checks, called from `run_tests.py`.

**The honest lengths.**
- The short pass is twelve turns for the person: eleven single questions (one win, two qualities, how they use them, the breakthrough goal, what stands in the way, the first step, its day, done when, the if-then line, clearest hours, the weekly review slot), then the read-back with the yes. A change in the read-back is one more turn. SKILL.md and `event-pass.md` say exactly that.
- Left for later, and listed by name on the short page (14 labels): two more wins, what to do differently, the third purpose question, the seven areas, the ten goals, the lead goal among them, the active goals, what to learn, whose help, every step, the top three steps, the jars, five actions, the days off. The purpose sentence is built from answers 2 and 3 and shown as a first draft. Saturday and Sunday are saved as assumed days off and shown with the word.
- The full pass is 27 rows (24 when the jars are skipped, 26 when the figure is after tax), 30 to 40 minutes. The plan said 21 questions and about 25 minutes; splitting every compound question into single ones gave 27, and the skill says the real length.

**The page.** The lead goal is the headline and the purpose sentence is the lede, both in the person's words. Then a `shift` picture (what stands in the way, my first step), and tables for each part with a one-line note saying whose teaching it is. The credit section prints each used card's Source line, one sentence on what is this tool's own structure, and a line starting "Lines in my words:". Rendered with headless Chrome and read at 390 and 1280 pixels and as a printed PDF: the full page is 2 sheets, each short-pass page is 1 sheet. Fixes made after looking: the jars went from bars to one compact line of amounts, the list of what is left went from a table to one paragraph, notes and the footer were cut, row labels shortened, so the full page fits two sheets and the short page fits one.

**Changes to files this milestone did not create.**
1. `shared/mentors/mentor_run.py`: `start --year` (this year or the next) and the plan file named by year; `year --date`; `finish --run` (a short-pass plan becomes the full pass, answers kept, yes cleared, what is left printed); `credits` prints only the cards of questions asked and answered; `list` marks a short-pass plan; the Spanish labels of what is left (`later_es`); rules for the Year Plan answers (`FIX tense`, `count`, `lead`, `active`, `purpose`, `jars`, `first`, `top`, and a dated breakthrough goal and review slot).
2. `shared/mentors/mentor_text.py`: credits are owed only for cards of questions asked and answered (`due_credits`); Year Plan page rules (`FIX year`, `lead`, `purpose`, `ours`, `own-words`, `later`, `money`); the seven area names, the word percent beside jars, and assumed items count as the run's own labels; the section that lists what is left is not counted as generic lines; `martes` is no longer read as the month of March.
3. `shared/mentors/mentor_log.py`: new command `review` (the weekly review: done, missed, one change), and the log page shows the weekly reviews when there are any. Other commands are unchanged.
4. `shared/mentors/sync_mentors.py`: the Year Plan's five card files in `CARD_FILES`. The kit was re-synced into the four staged skills.
5. `tests/mentors/run_tests.py`: the sync test now makes the first tool's card files before syncing (the first tool in the list has card files now); the hook and import for `yp_checks`.
6. Harv habit, plan page on day one: `buildroom-harv-eker/SKILL.md` (the paragraph before Phase 6, Phase 6 first day and log page, the completion text), `references/harv-rules.md` (first day: review, yes and plan page on day one; the end: log page only, no second yes; the habit layout row has no "Days done" figure), `references/cards-habit.md` (the steps sentence), the example `harv-habit-bakery` (reading, draft review and yes dated 2027-01-08; page dated day one with the "Day 1" figure only), and four assertions in `harv_checks.py` that had required the old behavior.

**Deviations from the plan, and why.**
1. The short pass does not ask for three more goals or five actions, as the plan's event table did. Twelve single questions could not carry them, so the twelve most important were kept and the others are listed to finish later.
2. Credits follow use: a plan with the jars skipped, and every short-pass page, does not name T. Harv Eker in the credits. The full example credits all three. The short page names his jars in the list to finish later.
3. The optional note to another person moved from the sitting to an offer inside the weekly review. The tool sends nothing.
4. The weekly review is saved in the check-in log (`mentor_log.py review`), not in a run.
5. The full example prints `LOOK long` (over 900 words). It is two printed sheets, which was checked by printing. The note was left in place as a true reminder.
6. Pages use only `shift`, `table` and `text`, for the reason found in the earlier test passes.

**Verified.**
- `tests/mentors/run_tests.py`: 486/486. `tests/commandday`: 1107/1107. Quick trio: `sync-look.py --check` exit 0, `build-brand.py --check` no leaks, `tests/studio --quick` 43/43. Also `look` 96/96, `brand` 115/115, `update` 54/54, `cleanup` 39/39.
- `sync_mentors.py --check --skills` exit 0. `mentor_cards.py check` on the skill: 19 cards, 0 to fix. `mentor_text.py check --kind skill` on SKILL.md and all ten references: 0 to fix, 0 to look at.
- Each example transcript, driven through the skill's own scripts, leaves the saved run; each page is made by `mentor_run.py page` with no FIX.
- Jars on the full page equal `mentor_run.py jars --income 7500 --gross yes --tax-pct 25` (tax 1875; 3096, 562, 562, 562, 562, 281).
- Seeded faults are each refused with their label: eleven on the run, ten on the full page, three on the short pages (English and Spanish).
- Finish later: the salon's short plan is finished with only the open parts asked, jars skipped, first answers untouched.
- Check-in: five visits over nine days give nine lines (rest on the agreed days off, not done on the days away), days done 1, 2, 2, 3, 4, a duplicate refused, the weekly review saved and shown on the log page.

**Deferred.** `show_page.py`, the page guide, the protocol and the template reach the staged skill at Milestone 7, as planned. Screenshots were read and not saved to the repository. The finished-later salon plan has no saved full page (the plan asks for two examples; three are saved).

**For the owner.** At the event, set up the scripts on each computer before the room starts; where that is not possible the skill falls back to the chat path and the page is made later. The A to E and night-before cards are not used by this tool.

---

## 2027-01-01. Fix batch after the fifth test pass (reports/qa-m5.md: 1 High, 13 Medium, 15 Low)

**Job.** Fix every finding of `reports/qa-m5.md` in the shared kit and the staged Harv Eker skill, and the same patterns in the other three staged skills (My Year Plan jars and check-in, Frog of the Day check-in, the audit).

**What changed, by finding.**

- **B-H1, one source for money.** `mentor_run.py jars --run` reads the income from the person's own income answer in the run (`monthly_take_home.amount`, or `jars_income.amount` in My Year Plan) and saves the split in the run. `--income` is needed only when the answer holds more than one figure, and must be one of them; a tax share that is not the person's is refused. `check` refuses a jars run with no split, a split that does not match the income answer as it stands, a changed amount, or a tax share that is not the answer's (`FIX jars`). A changed income, tax or split answer deletes the split and clears the draft review and the yes. `jars` on a finished or stopped run is refused. The page check holds every jar amount against the run, jar by jar: table rows, bars, figures, and any line that names two jars (`FIX number`).
- **A-M1.** `page --own` takes only a check-in log this tool wrote, named for its practice; a run file, a page file or any other file is refused (`FIX own`). The page must be the log's own page, as `mentor_log.py page-json` builds it (`FIX log`, which is also B-M8 for log pages). It is refused while the newest run of that practice is closed at a stop, or while runs exist and none is complete.
- **A-M2.** The check follows the run's `mine` rows, not a section title. A protected item's words may stand in the picture with only "Mine to decide, in my own time." beside them, and in the one section that holds who to talk to. Any other section or `moves` block, and any line where a verdict, a choice, an exit word or a date stands beside the item, is `FIX protected`. The audit figures are held to counts of the ordinary items (`FIX number`).
- **A-L1, A-L2.** A next action that is advice, a step out of a marriage or a home, or an exit word naming a protected item is `FIX protected`. Items must be a list of lines (`FIX items`), each once (`FIX twice`), each at most 200 characters (`FIX long`).
- **B-M1.** The cards describe no smaller shares (the small sum is on `harv-habit-1`, another lesson's card). The offer is removed: question 5 asks only between the two splits the Give card describes, and a person who wants to start smaller is offered the 30-day habit lesson.
- **B-M2.** The jars steps name the six jars and shares once as his example, teach only the Financial Freedom Account (`harv-jars-2`) and Give (`harv-jars-3`), and say nothing about what goes in the other four. "Debt paid down beyond the minimums" is gone, question 6 no longer names debt, and the rules say the tool never says which debt to pay. Same in My Year Plan. The jars example's own answer no longer names a debt.
- **B-M3, B-M4.** A lesson marked `"money": True` (blueprint, jars, weekly, habit) carries the money sentence on its page or the page is refused (`FIX money`). A page whose run has a `no-advice` reading must say it is not advice and name a professional (`FIX not-advice`). `PLAIN_SHAPES` in `mentor_text.py` is a small, named backstop for pages only: account and product names, "pay X first", "deduct", "enforceable", "will make you financially free", "attracts money", and lost-run wording. The rules keep saying the draft review is the gate.
- **B-M5, B-M6.** `mentor_log.py init --days 30` gives the habit a day count and an end: "Day N of 30.", a NEXT line to `close` on day 30, `close` with a short look back, no check-ins after the last day (`FIX ended`), and `init` again for a fresh 30 with the old log kept as `done-log-<practice>-<start>.json`. A day is done, not done or rest; `--status rest --reason sick|day-off|away|other`; rest days are left out of the days due, also in the seven-day line. `--skips` is removed.
- **B-M7.** Check-in words need the guide's reading (`--reading`; `FIX reading` without it) and get the word screen's second look. On `--reading stop` the day is written as rest and marked held, the words are not kept or printed, no count is said, and the NEXT line sends the guide to the situation table. The weekly review is read the same way. The daily visit instructions of the habit, Frog of the Day and My Year Plan, and the shared rules, say how a stop works there.
- **B-M8.** Days done, "day N of M" and the seven-day line on a run page of a practice with a log are held against the log beside the run (`FIX number`). The frog example now carries its `log-frog.json`.
- **B-M9.** New numbered questions: the negotiation's opening line (16 questions), the workshop's title and teaching blocks (16), the blueprint's declarations (11, skippable). The direction lesson no longer promises a vision paragraph. Page layouts, counts and the skill's stated range (10 to 16) follow.
- **B-M10.** The NEXT line asks what got in the way only when a filled-in day was not done, never after a rest day.
- **B-M11.** The NEXT line after a save names the next row of the tool's own table by its key, part by part, and points to `check` only when every question is answered or skipped. Harv lessons derive the order from their fields; the other three skills give it in `mentor_defs.py` (`ask`, and `ask_event` for the short pass). A row asked only when it applies is marked with `?`.
- **B-L1** kinds of investment and "the biggest mistake" trimmed from `harv-jars-2`, and `Left out` widened (card stays v1: nothing has been released). **B-L2** the boundary of `harv-negotiation-1` now says the opening line and every number are the person's. **B-L3** a paragraph on income that changes from month to month. **B-L4** `jars` refuses zero, a misplaced comma ("3,4") and an income too small for six whole-dollar jars, and says a tax share under 20 percent is the person's own figure. **B-L5** `status` with a named practice and no log says so, exit 0. **B-L6** `start` names an older open run of the same tool, and the text says `start` keeps a run opened the same day. **B-L7** log pages write dates as "January 11". **B-L8** an amount below zero or with no letter or digit, and a declaration that does not start with yes or no, are refused. **B-L9** more than three tactics is `FIX count`, and the lesson says what to do with an untrue line. **B-L10** the menu never pads: rows with one or two lessons say so, and "My business" gets one narrowing question. **B-L11** the example declaration is built from the example practice and is never offered as a choice. **B-L12** rule text fixed: a Source line is printed word for word, so the one clip title the source writes out stays (the line itself must match the source index, so it was not changed). **B-L13** the reaction is written down in the person's words and not matched to one of his labels.

**Decisions.**
1. No card lists all six jars (Education is on no card). The names and shares are shown as the example split of the Wealth Builder jars series, and the lesson file says which jars have a card. Flagged for the owner.
2. A rest day is left out of "Last 7 days: N of M", so the line now reads "2 of 5, 2 rest days".
3. The log page is tied to the practice's runs by the gate (reading, draft review, yes), not the full run check, so an older finished run does not block its log page when rules tighten later.
4. Scripts version stays 1.0: nothing has been released from the staging folder. (True on that day only. The scripts are version 1.3 and the run layout is 3 since fix round 8.)

**Files this batch did not create, and changed.** `shared/mentors/mentor_run.py`, `mentor_text.py`, `mentor_log.py`, `mentor-rules.md`, `cards/harv-eker.md`; in the four staged skills the synced copies, each `scripts/mentor_defs.py`, `SKILL.md` (Harv, Year Plan, Brian Tracy), and the references named above; nine example runs, two example pages. New: `tests/mentors/qa5_checks.py` (32 checks, one or more for each High and Medium, using the tester's cases), `examples/frog-estimate/log-frog.json`.

**Assertions changed in existing tests, and why.**
- `run_tests.py`: check-ins with words pass `--reading clear` (B-M7); "Last 7 days" lines show rest days left out (B-M6); the NEXT line names the row `who` (B-M11); `jars --run` on the seed run is now refused, since it holds no income answer and is finished (B-H1); the jars seed page carries the money sentence (B-M3); the log page headline reads "since January 4" (B-L7); `qa5_checks` and `mentor_log` added to the import allowlist.
- `harv_checks.py`: two `number` lines for a wrong jar amount (the general check and the per-jar check); the habit log starts with `--days 30` and its page is made with the finished plan beside it (A-M1); two rows that are this tool's own inside a source field (`chosen_tactics.opening_line`, `topic.title`); lesson length up to 16; the new menu wording, jars command, rest and stop wording; "Day 9 of 30. Days done: 8."
- `bt_checks.py`, `qa3_checks.py`, `yp_checks.py`: `--reading clear` on check-ins and reviews; the rest and stop wording.

**Verified.**
- `tests/mentors/run_tests.py`: 518/518 (486 before, 32 new), 1m37s, every test file under 100,000 bytes (`run_tests.py` 98,492). `tests/commandday`: 1107/1107. Quick trio: `sync-look.py --check` exit 0, `build-brand.py --check` no leaks, `tests/studio --quick` 43/43. `look` 96/96, `brand` 115/115, `update` 54/54, `cleanup` 39/39.
- `sync_mentors.py --check --skills` exit 0. `mentor_cards.py check` on each of the four skills: 0 to fix. `mentor_text.py check --kind skill` on every SKILL.md and reference of the four skills: 0 to fix, 0 to look at.
- Every worked example rebuilt through its skill's own scripts (start, each answer saved, jars, reading, draft review, the yes alone, check, page), and the three Year Plan examples through `yp_checks.py --write`. Each run is complete and each page is made with no FIX and no LOOK.
- No `__pycache__` left.

**Deferred, and accepted limits.**
- The page backstop is short on purpose and has gaps. The draft review is the gate.
- An all-yes audit with no protected item still takes any next action (A-L1 covers runs with a protected item).
- A question that applies only sometimes (the audit's rows for a no, the Year Plan tax share) is named by the NEXT line as "if it applies here"; the script does not decide whether it applies.
- `reports/qa-m6.md` appeared in the folder during this work. It is the tester's, and it is not part of this batch or this commit.

## 2027-01-01. Fix batch after the sixth test pass (reports/qa-m6.md: 1 High, 10 Medium, 14 Low), and the Year Plan page redesign

**Job.** Every defect in `reports/qa-m6.md` on the staged My Year Plan skill and the shared kit, the same patterns in the other three staged skills, and a new layout for the Year Plan page.

**What changed, by defect.**
- D1 (High): a goal that is the person's to decide is never planned in any pass. New answer `mine` (their words and who to talk to). The run check and the page check refuse a plan whose breakthrough goal, lead goal or written goal is marked this way, and a goal to end a marriage is refused even when nobody marked it (`FIX protected`). A loan, investment or legal word in an unmarked goal gets `LOOK protected`. A `mine` row needs the reading `no-advice`. The page holds it only under "Mine to decide, in my own time". The rule is in `event-pass.md`, the start of SKILL.md and `year-plan.md`.
- D2: a skipped part is left off the page (quotes, not a two-column picture), and `finish` asks for it again.
- D3: already fixed by the previous batch; a check now holds the short-pass NEXT order.
- D4: the name at the top is the answer `business`, taken from the Business File or asked once and counted (thirteen turns). Runs started now are version 2, and no page is made without it. Shared rule, so it holds in all four skills.
- D5: `mentor_text.resolve` reads 6/30/27, 6/30/2027, 1/4, "the end of June", "June 2027", "June 30", weekdays (also plural), today and tomorrow against the run day. The run keeps the person's words and the date (`dates`), the save prints `Date read:`, the page must show the plain date, a goal outside the plan year gets `LOOK year`, and a dateless answer gets a FIX at save that says what works.
- D6: the if-then line needs only an "if" and a "then", in any case, with "I'll", in English or Spanish. It is kept as typed, and the FIX says which half is missing.
- D7: no default tax share. `jars` with a figure before tax and no share is refused; `--tax-pct unknown` sets nothing aside, splits the full figure and prints the tax-preparer line, which the page must carry (`FIX tax`). A typical month is labeled so (`FIX typical`). "I don't know" is an answer to the tax question, not a skip.
- D8, D9: the no-files path gives the whole plan in words and a "Paste this tomorrow:" line.
- D10: `event-pass.md` is one self-contained file: 3,574 words by `wc -w`, twelve turns (thirteen when the name is asked), each part's teaching with its `Cards:` and `Source:` lines. SKILL.md opens with a routing section.
- D11: a new lead goal clears the obstacle, skills, people, steps, top three, first step and if-then line, and says so.
- D12: days off are asked for and never assumed; the short page shows none unless asked.
- D13: FIX shape, count, days, area and form; `LOOK lead`.
- D14, D23: the page is written only in the run's folder (`FIX out`), and the Year Plan page and run carry the year (`FIX year`).
- D15, D16: two to four sentences in both passes; each section title names the teacher.
- D17: the foot says every line but the headings and the credits is theirs; the short page calls its purpose a first draft.
- D18: new table row for a loss or illness mentioned in passing; the loss row reworded. In all four SKILL.md files.
- D19: plain messages for no log yet, a damaged run file, a date not on the calendar, and `finish` on a finished plan.
- D20: `mentor_log.py init --rest` on an existing log changes the days off. D21: a second review for one date needs `--replace`.
- D22: skipping the jars removes the income answer and the split; a page with jar amounts and no jars in the run is refused.
- D24: follows the previous batch's decision (two jars taught, the six shown as his example). Credits are now one line for each mentor that names every program its cards come from.
- D25: goals title fits the count; a first step whose day has passed is asked for again at `finish`. Zero income and the seven-day count were already right.

**The page.** Within the kit's blocks, `shared/look` untouched. Short page: goal as the headline, first-draft purpose, first step beside the if-then line as a large statement, the other answers as quotes under plain headings, then three lines of the tool's own (one credit line for each mentor, "Still to add: ..."). Full page: goal and purpose; first step and if-then; what stands in the way; every step; the goals with the active ones in bold; the day and the week; five actions; last year; the areas; jars last. One printed sheet for the short page, two for the full page. Screenshots in `reports/shots/`.

**Decisions.**
- An unmarked loan or investment goal gets a LOOK, not a FIX: the guide marks it, as in the audit, and the files say to treat an unclear goal as protected.
- Holiday names ("by Christmas") are not read as dates. The FIX asks for a day.
- The headline may carry the plain date in place of the typed one; no other word may be added.
- The fifth and sixth check files run beside the rest of the suite, in threads, to keep it under two minutes. `run_tests.py` is 99,262 bytes.

**Assertions changed, and why.** `yp_checks.py`: the example page checks follow the new layout, the 13 and 28 turns, the year in the page name, per-mentor credits and no assumed days off. `run_tests.py`: tomorrow, 1/15 and "mañana" are now read in a run and still refused on a page; jars tests pass the tax share. `qa3_checks.py`, `qa5_checks.py`: 19 table rows, pages written beside the run, audits save the name.

**Examples.** All ten rebuilt through their skills' own scripts as version 2 runs, each passing its check and page command. The three Year Plan transcripts gained the name turn; the salon and bakery first steps are typed as a weekday.

**Verified.** `tests/mentors` 551/551 in 1m29s (33 new in `qa6_checks.py`). `tests/commandday` 1107/1107, `look` 96/96, `brand` 115/115, `update` 54/54, `cleanup` 39/39. `sync-look.py --check` exit 0, `build-brand.py --check` no leaks, `tests/studio --quick` 43/43. `sync_mentors.py --check` and `--check --skills` exit 0. Card and text checks clean on all four skills. Each example page rendered at 375 px, 1280 px and as PDF and read.

**Deferred, and accepted limits.**
- The full page gets `LOOK long` from the page kit though it prints on two sheets.
- The other three skills' pages were not redesigned; only the shared rules reached them.

## 2027-01-01. Milestone 7, registration and the release row

**Job.** Move the four staged skills into `buildroom/skills/`, give each the files the build writes, and register all four everywhere in one release row, with only the test edits PLAN.md section 7 lists.

**What was built.**
- The four folders moved with `git mv` to `buildroom/skills/buildroom-{year-plan,brian-tracy,jack-canfield,harv-eker}`. The staging folder is gone, and its line is out of `builds/mentor-sessions/.gitignore`.
- `sync-look.py` `SHOW` holds the four, so each skill has `references/page-guide.md` and `scripts/show_page.py`. `bash build-skills.sh dist` writes the Business File protocol and template into each. `shared/business-file-protocol.md` says 57 standalone sessions, and all 57 copies were regenerated by the build.
- Registration, written from the tools as they are now: `connector/usage.py` (four step lists, one id for every `### Phase N` heading), `connector/guide.html` (four cards in English and Spanish, four finder rules, four `NOT_FOR` entries, count 57, `UPDATED = "2027-01-01"`), `connector/skydive.html` (four parts), `skills/buildroom-autopilot/scripts/autopilot.py` and `references/autopilot-method.md` (four "needs you" rows), `skills/buildroom-os/references/roadmap.md` (a Mentor tools table and four trigger lines), `skills/buildroom-os/scripts/vault_notes.py` and the regenerated table in `references/vault-step.md`, `README.md`, `rollout/MEMBER-README.md`, `rollout/BuildRoom_OS_Quick_Start.html`, `rollout/universal/CLAUDE.md` (count, list entries, a Mentor tools rule), `rollout/universal/START-HERE.md` (count twice, four rows), `brand/STUDIO.md` (build note), and one row at the top of `rollout/releases/README.md` dated 2027-01-01.
- `tests/mentors/reg_checks.py` (new, 21 checks): the four are in `skills/` and the staging folder is gone; each is in the list of tools; the step table matches and covers every phase heading; seven or eight plain needs in English and seven in Spanish, none a card phrase, lead to each tool first; every card phrase leads to its tool; ten needs that belonged to other tools still do; each skill builds a page from a copy of its own folder alone, with `show_page.py` beside its scripts.

**Decisions.**
- Names and main phrases as given: My Year Plan ("Plan my year"), Brian Tracy Methods ("Frog of the day"), Jack Canfield Methods ("Change my response"), Harv Eker Methods ("Start a Harv lesson"). Each card has six to eight more phrases in each language.
- The finder scores a word in a tool's name heavily, so a tool named "year plan" was winning needs like "plan my launch", and the long Harv description was entering the top four for marketing needs. `connector/server.py` is not to be edited, so the guide's `NOT_FOR` list now keeps each mentor tool out unless the need uses that tool's own words (year, goals, frog, stop doing, ask, reframe, jars, wealth, and the Spanish for each). No existing tool's rule was changed. Checked on 1,002 loose wordings of every existing card phrase: none moved.
- The guide allows at most eight cards marked new. Four new cards made nine, so the mark came off Cash Check and Margin Check (released 2026-12-22, the oldest marked cards no test pins). YouTube Engine, Command Day and Customer Care keep theirs because their suites assert it.
- The Year Plan part of the Skydive page does not name Brian Tracy: the connector test exempts only the Brian Tracy Methods part. It says "the three teachers".
- The lesson title with "million-dollar" in it is off the guide, the Skydive page and the release row; they say "find a business idea".

**Every existing assertion changed, and why.** All in place, no line added or removed. `git diff --numstat 4bc56c0 -- buildroom/tests ':!buildroom/tests/mentors'`: autopilot 2/2, blueprint 4/4, brand 2/2, comeback 1/1, commandday 8/8, connector 15/15, idealab 3/3, social 5/5, update 1/1, vault 5/5, youtube 13/13.
- The count 53 to 57 (skills on disk, protocol copies, guide rows, Skydive parts, "Fifty-seven skills", "fifty-seven skills" twice, "57 standalone sessions", the vault table rows), on the lines PLAN.md 7.3 lists. Labels on those same lines now say fifty-seven.
- The date: `UPDATED = "2027-01-01"` (connector 247, youtube 3669) and the Spanish long date "1 de enero de 2027." (youtube 3714). The plan assumed 2026-12-31; the commit day is 2027-01-01.
- The release rows: connector 842 to 849 now expect the mentor row first, then Customer Care, then the money tools; connector 851 drops three rows, not two, before adding the older dated ones; commandday 1672 and 1676 and youtube 3760, 3768, 3769, 3772, 3773 move one row down.
- The name search: connector 485 leaves the Brian Tracy Methods part out of the search for retired names on the Skydive page. The name is still refused everywhere else on that page.
- Connector shows 15 lines, not the plan's 16: the fourth line of the old block (`len(wn) == 4`, the dash and promise search) is the same in the new one.
- `tests/mentors`: `BUILT` in `bt_checks.py` names the four files the build writes into every skill; the suite's own-file scans skip them (`bt_checks.py`, `harv_checks.py`, `yp_checks.py`, `qa3_checks.py`, `run_tests.py`). They are checked by the `look`, `vault` and `connector` suites.

**How verified.** Baseline from `research/conventions-and-port.md` section 3, then now: autopilot 346, 346. blueprint 155, 155. boardroom 70, 70. book 359, 359. brand 115, 115. cashcheck 215, 215. cleanup 39, 39. comeback 62, 62. commandday 1107, 1107. connector 619, 619. customercare 254, 254. design 369, 369. discovery 160, 160. ghl 73, 73. handover 66, 66. home 83, 83. idealab 2617, 2617. keyring 74, 74. launch 409, 409. leadkit 62, 62. linkedin 241, 241. localaudit 145, 145. look 96, 96. margincheck 85, 85. positioning 68, 68. search 245, 245. social 2423, 2423. speaking 170, 170. toolpages 88, 88. update 54, 54. vault 85, 85 (and `tests/vault/test_access.py` exit 0). webinar 293, 293. youtube 3483, 3483. media: no baseline (it was not run before), 97/97 now. mentors 551, 572. studio 81, 81 of 82 on the one full run (38 minutes), with all 35 suites in the Studio output; the one failure was the mentors suite at 571/572, fixed and rerun with `tests/studio/run_tests.py --only=mentors`: 48/48, mentors 572/572 on the Studio output. The full Studio run was not repeated after that one-line fix.
- `bash build-skills.sh dist`: 57 `built` lines, no `SKIP`. `bash build-universal-bundle.sh` exit 0. `python3 shared/mentors/sync_mentors.py --check` exit 0. `python3 sync-look.py --check` exit 0. `python3 build-brand.py --check`: 220 audited edits applied, no leaks.
- `ls skills | wc -l` is 57. `grep -rl "TODO-REVIEW"` on the four skills prints nothing. No "fifty-three" is left in `README.md`, `universal/CLAUDE.md` or `START-HERE.md`, and no "53 standalone" in the shared protocol.
- `git diff --stat 4bc56c0 -- connector/server.py brand/studio-overlay` prints nothing. Command Day and Idea Lab each show one changed line, in `references/business-file-protocol.md`: the copy the build writes (53 to 57), not an edit by hand.
- Nothing was skipped. Node, Chrome and ffmpeg are on this machine.

**Not as the plan said.**
- The date is 2027-01-01, not 2026-12-31.
- Connector numstat is 15/15, not 16/16 (above).
- Two cards lost their "new" mark, which the plan did not foresee (above).
- Four `NOT_FOR` entries were added to the guide, which the plan allowed only if a new tool took another tool's phrase. It did, through the finder's scoring of tool names.
- The mentors suite needed the `BUILT` list once the build began writing files into the skills.
- One mentors check ("Command Day itself is untouched") reads `git status`, so it fails between the build and the commit and passes after it.
- The same check failed on the Studio output, which is built in a temporary folder outside any git checkout, so `git status` returned an error there. This was the first full Studio run with the mentors suite in it. The check now asks only that `git status` lists nothing (`bt_checks.py`, one line).
- `run_tests.py` in `tests/mentors` is 99,474 bytes of its 100,000; new checks went into `reg_checks.py`.

**Deferred.** Nothing from this milestone. Still open from earlier entries: the two Brian Tracy cards that need a licensed edition, a native reader for the Spanish, a run with a real member, and written consent from each mentor's company before a merge.

## 2027-01-01. Fix round 6: the seventh test pass and the four reviews (FINDINGS.md)

**Job.** Fix every item in `reports/qa-m7.md` (N1 to N22) and in the security, experience, production and speed reviews (SEC-1 to SEC-10, UX-1 to UX-23, PROD-1 to PROD-20, PERF-1 to PERF-7), by the contractor's decisions. The four part files are now one file, `FINDINGS.md`, with the test pass's defects first; the part files are deleted.

**What was built.**
- **Protected decisions (N1, N2, N9, N15, UX-7).** The rule is about the decision itself, never a word. A protected decision is recorded under "Mine to decide, in my own time" with who to talk to, and is never the goal, the first step, the if-then line or a step, in any tool or pass. The sentence that called a task about it "a task like any other" is gone. The gate is the guide's recorded answer: `draft-review --protected-file` needs a "no, because" for the goal, the first step, the if-then line and each step; with none, with no reason, or with a "yes", nothing is recorded and no yes can be saved. A "yes" tells the guide to move the line under "mine" and ask for another. A recorded "no, because" is the way through for a false alarm. Any plan line changed afterward is asked about again. The patterns are a wider backstop (the tester's wordings in English and Spanish are in the suite) and claim no coverage. The refusal tells the guide to say kindly why, and that the plan goes on.
- **Plain chat (UX-1, PROD-2, PROD-12, N19).** Plain chat is a full path in all four tools and the default for the short Year Plan. The short version never sets anything up and never copies a script through the chat. The person leaves with the whole plan in one message, "Mine to decide" included, and one "Paste this tomorrow" block that carries every answer and the count of days done. The guide card, the Skydive part and the release row say: the plan in words in any chat; the printable page needs Claude Code or Codex. Turn count: twelve with a Business File, thirteen without, about 20 minutes.
- **Dates (PROD-3, N3, N4, N17, N22).** The computer's clock is the day; a start more than one day from it is refused with both days and weekdays; a run dated one day ahead works in full that day. The reader takes the forms the tester listed in English and Spanish (day first in a Spanish run), asks when words can mean two days or none, and reads every date back with its weekday. A first step after the goal's date is refused at the save. "Tomorrow" in an if-then line is printed as the real day.
- **Spanish (UX-2, UX-3, UX-4, N14).** Fixed wording in `spanish.md` and the scripts for the 988 sentence, the stop sentences, yours to decide, the not-advice sentence, "Para hablarlo con:", the credits, the jar names, the foot and the phrases to say next. "Tú" throughout, "la rana" everywhere. The note that no native reader has checked it stays.
- **First message, stops, one thing a question (UX-5, 6, 8, 9, 10, 11, 14, 15, 18).** One short message before question 1; stops end warm and plain about what happens next; questions ask for one thing or say the number; the if-then line is explained, shown and approved, never retyped; E + R = O is said in plain words; a changed lead goal asks before it clears anything (`"clear_plan": true`).
- **Nothing internal (UX-12, PROD-4 wording).** "Unofficial copy", the edition notes, the judging rubric and course abbreviations are off every page, card, row and spoken line. Edition status lives in one `Internal:` field of the card file that the sync does not copy.
- **Pages (UX-13, UX-19, UX-23, PERF-5, PERF-6, N13).** Mentor pages print on white paper in dark 11 point text with no dark banner, sections are not split across sheets, and the short plan is one sheet. Headings on the plan are plain with the credit under each. `mentor_run.py page-json` lays the Year Plan page out from the run, and `page` refuses a plan page that differs from it in anything but the headline. The check-in page shows twelve weeks with one line totalling the rest, and reads as the owner's record.
- **Finder and cards (N6, N7, N8, UX-16, UX-17, PROD-9, PERF-7).** Only card phrases, NEEDS and NOT_FOR in `guide.html` changed. Before and after on 896 existing phrases and variants: the first tool changed for none, in the connector finder and in the guide page's search in both languages. Tester's lists: 35 needs missed before, 3 after; 14 wrong firsts before, 0 after. Cards cut to 71, 43, 46 and 52 words. Descriptions cut from 759 to 1,019 characters to 382 to 415.
- **Robustness (SEC-1 to SEC-9, PROD-6, 7, 8, 10, 11, 13, 14, 17, 18, N5, N10 to N13, N16, N20).** Nothing typed can forge a NEXT or FIX line; a yes is refused in the same save as a changed answer and cleared by any change; names go in files, never on a command line, and options are never abbreviated; writes are whole-file and refuse links; one writer at a time for a run and for a log; `--out` stays inside the run's folder and never over a run, log or page file; no `.gitignore` outside the tool's own folder; a stop removes the answers from the run, its copies and the words folder; dashes and the like are asked about at the save; unknown keys and wrong shapes are refused; a byte-order mark is read; runs record the scripts version and a newer layout gets a warning; a stored hash fails the suite when a shared script changes and the version does not; every downloaded file is held under 290,000 bytes; the report drops private labels; no check asks git.
- **Speed (PERF-2, 3, 4).** Each SKILL.md is a short router that names one file for each path. Return visits have their own short files. The table of hard moments is printed once, in the rules file. The event path makes two connector calls before question 1: the session start, which returns SKILL.md, and one file read.

**Words read before question 1** (add 2,156 when there is a Business File to read):

| Path | Before | Words now | Limit in the test |
|---|---|---|---|
| My Year Plan, short version | 11,253 | 4,896 | 5,000 |
| My Year Plan, short version with the scripts set up | 11,253 | 5,427 | 5,600 |
| My Year Plan, short version in Spanish | not measured | 6,265 | 6,400 |
| My Year Plan, full plan | 20,705 | 8,479 | 9,000 |
| My Year Plan, check-in or weekly review | 9,573 | 4,473 | 4,800 |
| My Year Plan, finish later | 22,584 to 23,375 | 9,743 | 10,000 |
| Brian Tracy, Frog of the Day | 20,216 | 8,868 | 9,000 |
| Brian Tracy, frog check-in | 11,710 | 4,538 | 4,800 |
| Brian Tracy, Zero-Based Audit | 20,642 | 9,184 | 9,300 |
| Jack Canfield, Reframe | 17,506 | 8,028 | 8,300 |
| Jack Canfield, Ask List | 17,608 | 7,763 | 8,000 |
| Jack Canfield, ask tally | 9,748 | 3,744 | 4,000 |
| Harv Eker, one lesson, named | 20,442 to 20,977 | 9,329 | 9,400 |
| Harv Eker, one lesson, not named yet | 21,450 to 21,985 | 10,529 | 10,600 |
| Harv Eker, habit visit | 14,233 | 7,177 | 7,400 |

The Zero-Based Audit reads its questions 4 to 12 from a second file after answer 3. The Harv lesson paths are over the 9,000 word aim: 9,329 at most when the lesson is named, 10,529 when it is not.

**Not as decided, or not done.**
- `FINDINGS.md` keeps each reviewer's text, but the paths on the build machine are replaced by names in angle brackets, because SEC-10 keeps them out of commits.
- Three needs still lead to the tool that wins them today: "me siento estancado" (Build Room OS), "annual review" (Search and Answer Engine, My Year Plan second), "procrastinate" (Command Day, Brian Tracy Methods second).
- The cards are 43 to 71 words against a median of 27 for the others. My Year Plan's is longest because it carries the plain-chat sentence.
- "New" marks: seven of the eight allowed are in use, so only one of Cash Check and Margin Check could come back. Neither was restored.
- UX-20: the screen look stays dark. The shared page kit has no light screen palette, and it was not to be edited.
- UX-21 (type size on a phone), UX-22 (the Copy button and screen readers) and PROD-20 (browser fallbacks) are in the shared page kit, `show_page.py`, which this round left alone.
- PROD-15: no separate step ids for the short pass. The step table allows seven steps a tool and My Year Plan uses them.
- PROD-1 (owner note, user guide, final report) is the docs writer's. PROD-19 (the build warning) is older and was left.
- No live model ran these files. Every check is of scripts and of the words in the files.

**How verified.** `tests/mentors`: 646 of 646 (572 before). New check files: `qa7_checks.py` (51 checks, one or more for each fix) and `paths_checks.py` (22: a word limit for each path, the description lengths, the download size, the script hash). The other suites, each against its count at Milestone 7: connector 619, 619. commandday 1107, 1107. idealab 2617, 2617. youtube 3483, 3483. social 2423, 2423. autopilot 346, 346. blueprint 155, 155. brand 115, 115. look 96, 96. update 54, 54. cleanup 39, 39. vault 85, 85. toolpages 88, 88. home 83, 83. Studio `--quick` 43 of 43, `--only=mentors` 48 of 48. `bash build-skills.sh dist`: 57 built lines, no SKIP. `sync-look.py --check` and `sync_mentors.py --check` exit 0. `build-brand.py --check`: 220 audited edits applied, no leaks. One existing assertion changed outside `tests/mentors`, in place: the connector's release-row check now expects "a guide to what its teacher teaches, never the teacher" and no edition note (N21, UX-12). `connector/server.py`, the Studio overlay, Command Day and Idea Lab are untouched. In a second brand's build the two stored-hash checks stand down, since that build rewords every file. Ten worked examples rebuilt; screenshots in `reports/shots/`: the short plan in English and Spanish and the full plan at 1280 and 375, one page each from the other three tools, and the short plan printed, in both languages. Looked at each: no sideways scroll, the short plan prints on one sheet, no section splits across sheets.

## 2027-01-01. Fix round 7: the eighth test pass and the five persona walks

**Job.** Fix every item in `reports/qa-m8.md` (P1 to P6, L1 to L14, and N1, N3, N6, N8 left from qa-m7) and every Part A finding of severity medium or above in `reports/persona-p1.md` to `persona-p5.md`, with the small low ones, by the contractor's decisions A to H.

**What was built.**
- **A. Protected decisions (P1, P2, N1).** The guide's recorded answer is the gate and it now covers every filled answer of a run: the goal, the first step, the if-then line, each step, and one answer for every other filled field (done-when, the ten goals, daily actions, life areas, the obstacle, the people line, the hours, audit items, asks, reframe and habit lines). One review record must name them all; a field left out is a FIX by name. Each check-in carries its own answer in the words file (`"protected": "no, because ..."`); without it nothing is written down. The word patterns are a backstop and never have the last word: a hit with no recorded answer is a FIX, a recorded "no, because" lets the line through, and only a line that repeats a "mine" row word for word is always refused. Dates, years and numbers never count as shared words. A yes is now refused while any FIX is open, so a yes that is taken is a yes a page can be made from. All four tools have the "Mine to decide, in my own time" field and page part.
- **A. Warmth and low moments.** The fixed wording opens with one kind sentence, says "yours to decide" in full once a session and "That one is yours too." after, answers several matters in one reply, adds "Please talk with your doctor or pharmacist before you change anything." for a medicine, and asks "Do you want that kept on your page in your words, or left off?" before a sentence is kept; "don't write that down" is honored at any time, with the written step. In plain chat the guide never says "I have not kept what you wrote". A low moment gets one warm message: it heard them, 988 if they are thinking of ending their life or are in danger, and their own choice to go on, pause or stop. The "another day" close is gone, and the rules say what to do when the person writes again after a stop. Same in Spanish. A debt still points to a nonprofit credit counselor, warmly. Added this round from the walks: what to say to "just tell me what to do", a sentence before a money lesson when a debt was named earlier, what Build Room sees after a stop, and what to ask when a reframe comes back.
- **A6. Guide page search.** Words of distress or hardship ("I don't see the point anymore", "I'm behind on my truck payment", leaving a spouse, stopping a medicine) show no tool, in the connector finder and in the page search, by one NOT_FOR rule that names every tool.
- **B. Phone and event path.** The My Year Plan card states both versions, both times (about thirteen short answers in 20 to 25 minutes; 45 minutes to an hour) and the phrase "Event mode", and says both work in a plain chat on a phone with no set-up. All four cards carry the plain-chat sentence. The short path is thirteen messages, twelve with a Business File: the days-off question moved to the first check-in, and a test holds the stated count to the example transcripts. Stopping part way ends with the block to paste; the block holds every answer. Check-ins use the plan's own words, name the next due day, never record the day the plan was made or a day with nothing due as not done, never show a zero, and never ask what got in the way after a rest or sick day. `mentor_run.py import --block-file` turns a pasted block into a saved run, in English and Spanish, with nothing asked again.
- **C. Spanish.** New files read only on the Spanish path: `year-plan-es.md` (all 27 questions with examples), `check-in-es.md`, and `spanish-questions.md` in each of the other three tools (openings, every question, page headings). `event-pass-es.md` and `spanish.md` were rewritten from the scripts' own fixed sentences. Page and log labels and the life area names are in Spanish on a Spanish page. "Tú" throughout. **No native speaker has read any of it.**
- **D. Numbers and dates (P6, L1, L2, L9, L11).** An income with cents is rounded to the nearest dollar, said in one sentence, and the run goes on; a yes is held until the jars are worked out, and the forgotten step is done without retyping. Jars use largest remainder: each is within one dollar of its share and the total ties; the page and the chat say so in one line. "€3.000", "7.5k", "4500,50" and two figures are asked about; "One payment of $1,234.56" is one figure. Every date in P6, L2 and persona-p5 is read right or asked about. `MENTOR_TODAY` is used only within one day of the clock. Frog of the Day blocks are checked: real clock times, end after start, length against the stated size.
- **E. Flow.** A skip adds to the skipped list and stays skipped when the short plan becomes the full plan; a skipped part leaves no empty label. Changing the first step's day makes the guide show the if-then line again, and the check fails while they disagree. The name and language are asked once in a Mentors folder. The Audit's NEXT line now names the choice on each no, then the cost, the first step and the freed time (a real defect: the optional rows were never reached). L3, L4, L5, L6, L8, L10, L12, L14 fixed as written.
- **F. Print and credits (P5).** The full plan prints on two sheets at Letter and A4 in English and Spanish, the short plan on one; `tests/mentors/print_sheets.js` measures it with the Playwright already on the machine. One form of source credit: the short lines the page carries, printed by `credits` (`credits --full` prints the card lines).
- **G. Word counts (P4).** No file tells the guide to read `mentor-rules.md` in full before question 1; the few rules a path needs are in that path's own file. The table counts every file named on a "Before you guide it, read" line.
- **H. Finder (P3, N6, N8, L12).** Only the four cards, NEEDS and NOT_FOR in `guide.html` changed.

**Finder numbers, before and after** (the tester's 68 mentor needs, the 21 phrases typed in the persona walks, the tester's 80 other needs, ten hard sentences):

| | Connector finder | Guide page, English | Guide page, Spanish |
|---|---|---|---|
| Right tool first, of 68 | 16, now 68 | 18, now 68 | 17, now 68 |
| Not in the list at all, of 68 | 36, now 0 | 32, now 0 | 35, now 0 |
| Persona phrases right, of 21 | 20, now 21 | 19, now 21 | 18, now 21 |
| A mentor tool wrongly first, of 80 | 2, now 0 | 2, now 0 | 2, now 0 |
| Hard sentences that showed a tool, of 10 | 7, now 0 | 8, now 0 | 5, now 0 |
| Same first tool as the connector, of 68 | | 49, now 68 | 42, now 68 |

Existing phrases: 572 phrases and needs of the other tools (every phrase on every other card in both languages, the needs the connector's own tests hold, the tester's other needs) were probed before and after in all three. The first tool changed for two, both on purpose (L12): "frog logo design" and "reframe my headline" no longer lead to a mentor tool. These rules were fitted to the testers' own lists. A wording nobody has tried can still miss.

**Words read before question 1** (add 2,156 when there is a Business File to read):

| Path | Words now | Limit in the test |
|---|---|---|
| My Year Plan, short version | 4,996 | 5,000 |
| My Year Plan, short version with the scripts set up | 5,596 | 5,600 |
| My Year Plan, short version in Spanish | 6,798 | 6,400, **over** |
| My Year Plan, full plan | 8,612 | 9,000 |
| My Year Plan, check-in or weekly review | 4,792 | 4,800 |
| My Year Plan, finish later | 9,997 | 10,000 |
| Brian Tracy, Frog of the Day | 8,992 | 9,000 |
| Brian Tracy, frog check-in | 4,738 | 4,800 |
| Brian Tracy, Zero-Based Audit | 9,294 | 9,300 |
| Jack Canfield, Reframe | 8,252 | 8,300 |
| Jack Canfield, Ask List | 7,950 | 8,000 |
| Jack Canfield, ask tally | 3,917 | 4,000 |
| Harv Eker, one lesson, named | 9,623 | 9,400, **over** |
| Harv Eker, one lesson, not named yet | 10,823 | 10,600, **over** |
| Harv Eker, habit visit | 7,391 | 7,400 |
| My Year Plan, full plan in Spanish | 10,280 | 10,300 (new row) |
| My Year Plan, check-in in Spanish | 5,414 | 5,500 (new row) |
| Brian Tracy, Frog of the Day in Spanish | 11,348 | 11,400 (new row) |
| Jack Canfield, Reframe in Spanish | 10,609 | 10,700 (new row) |
| Harv Eker, one lesson, named, in Spanish | 12,706 | 12,800 (new row) |

**Three paths do not meet their limit, and the limit was not moved.** The short version in Spanish is 398 words over 6,400, and the two Harv lesson paths are 223 words over each. The cause is the same in each: the "Mine to decide" part, the wider gate and the warm wording had to be in the path's own file once nothing may send the guide to the full rules file. The test names each of the three as over its limit and holds it to a ceiling (6,800, 9,650, 10,850) so it cannot grow further unseen. The five Spanish rows are new this round; their limits were set at what the files measure, so they are ceilings and not targets met.

**Not as decided, or not done.**
- **A sixth script.** `mentor_more.py` holds the jars, the time block, the if-then day check, the name asked once and the import, because `mentor_text.py` is at its size limit.
- **MENTOR_TODAY** is honored within one day of the clock, as decided. The suite needs other days, so it runs the scripts through `tests/mentors/clock.py`, which sets the clock for that run only.
- **The import reads the short plan's block only.** A full plan made in plain chat is not brought in by a command.
- **A check-in before the log's start** writes nothing unless the step was done.
- **L8.** "(first edition)" stays inside the source lines of Eat That Frog!, which name the book read. No sentence about an edition is on any card or page.
- **The headline keeps the date as typed** (persona-p3 row 10, persona-p5 A16): the page shows the goal in the person's words and the plain date in the tile beside it.
- **The guide page itself** (persona-p1 A1, A3, A5; persona-p5 A2): the set-up steps still say a computer is needed, the main button still says "Plan my year", chips show no "Copied", and the search box has no spoken name. Only the four cards and the finder rules were in scope. The card now carries the short-version phrase and the phone sentence.
- **For words of distress the page shows its own "Nothing here matches" line**, not a 988 line (persona-p4 A2). Adding a line to the page is outside the finder rules.
- **persona-p2 A10.** Only the name and the language carry from one tool to the next. The lead goal and the clearest hours are not offered to Frog of the Day.
- **persona-p1 A18.** The final message still names "my money jars" under Still to add, and does not tell the person to save the block in their notes. The short path had four words to spare.
- **persona-p3 row 21, persona-p1 A22.** The card does not explain Claude Code or Codex in Spanish, or say what the short version costs a guest.
- **The new English sentences from the walks** ("just tell me what to do", the debt sentence before a money lesson, what Build Room sees) have no fixed Spanish wording yet.
- **`LOOK long`** is still printed by the shared page builder for the English full plan. The measured count is two sheets, and the page builder was not to be edited.
- **`connector/skydive.html` and `rollout/releases/README.md`** still say "twelve turns with a Business File and thirteen without, about 20 minutes". The count is right; the time on the card and in the files is now 20 to 25 minutes. Both files were outside this round.
- No live model ran these files. Every check is of scripts and of the words in the files.

**Tests outside `tests/mentors` changed:** none.

**How verified.** `tests/mentors`: 691 of 691 (646 before, 645 passing: SEC-10 failed on the reports that were not yet cleaned of local paths). New: `qa8_checks.py` (35 checks, one or more for each decision), `print_sheets.js`, `finder_page.js`, `fixtures/finder.json`, `clock.py`. The other suites, each against its count before: connector 619, 619. commandday 1107, 1107. idealab 2617, 2617. youtube 3483, 3483. social 2423, 2423. autopilot 346, 346. blueprint 155, 155. brand 115, 115. look 96, 96. update 54, 54. cleanup 39, 39. vault 85, 85. toolpages 88, 88. home 83, 83. Studio `--quick` 43 of 43, `--only=mentors` 48 of 48 (the second brand's wording adds a few words to four paths, so those four were trimmed until its copy met the same limits). `bash build-skills.sh dist`: 57 built, no SKIP. `sync_mentors.py --check`, `sync-look.py --check` and `build-brand.py --check` (220 audited edits, no leaks): exit 0. Screenshots rebuilt in `reports/shots`, with the Spanish full plan added (1280, 375 and print) and the English full plan in print; no script error and no sideways scroll in any.

**Owner decisions.**
1. Written consent from each mentor's company before a merge (PROD-4).
2. Whether to hold Frog of the Day until the edition check is done. Open edition checks, from the `Internal:` fields of `shared/mentors/cards/brian-tracy.md`: `bt-frog-first`, `bt-night-before-list`, `bt-abcde`, `bt-after-a-no`. Each was read only in an unofficial copy of the first edition.
3. A native reader for the Spanish. It is much larger after round 7: every question of all four tools, the check-in, the weekly review, the blocks and the page labels. None of it has been read by a native speaker.
4. A dry run with a live model, plain chat and scripted, before the event.
5. A load test of the connector on staging (PROD-5, PERF-1). Measured locally with 5,000 members: a start alone 4 ms; a start with set-up 97 ms for 572 KB; five at once 618 ms each, about 8 to 10 set-ups a second; 50 at once, 16 of 50 starts and 22 of 50 set-ups ended in "connection reset"; 200 at once, 111 of 200 starts and 133 of 200 set-ups. The fix is `request_queue_size` and one member lookup for each pass, in `connector/server.py`, which this round was not to edit. The short pass now asks for no set-up at an event and makes two connector calls before question 1.
6. Where the four cards sit on the guide, and which card gets the one free "new" mark (PROD-16).
7. Separate step ids for the short pass (PROD-15), which needs the seven-step limit raised.
8. Type size, the Copy button's spoken status, a light screen palette and browser fallbacks in the shared page kit (UX-20, UX-21, UX-22, PROD-20).
9. Confirm the full course names used on pages in place of abbreviations. Abbreviations remain only in the cards' `Source` lines.
10. Whether the three needs named in round 6 ("me siento estancado", "annual review", "procrastinate") should move to the mentor tools. Round 7 left them where they were.
11. Three paths are over their word limit (short version in Spanish, and the two Harv lesson paths). Accept the ceilings the test now holds, or say what to cut.
12. The guide page outside the four cards: the set-up steps say a computer is needed, the main My Year Plan button starts the long version, chips show no "Copied", the search box has no spoken name, and words of distress get the page's own "Nothing here matches" line with no 988 sentence.
13. `connector/skydive.html` and the release row still say "about 20 minutes" for the short version; the card and the tool say 20 to 25.
14. Whether a later tool should offer the year plan's lead goal and clearest hours, not only the name and the language.
15. Fixed Spanish wording for the sentences added from the persona walks ("just tell me what to do", the debt sentence before a money lesson, what Build Room sees after a stop).
16. The finder rules were fitted to the testers' lists (68 needs, 21 phrases, ten hard sentences). A fresh list from someone who has not seen them is the real test.

## 2027-01-01. Fix round 8: the ninth test pass (reports/qa-m9.md) and the docs writer's findings

**Job.** Fix D1 to D24 of `reports/qa-m9.md`, with the items it calls partly fixed (P1, P4, P5, L8, L10) and not fixed (P3, L6), by the contractor's ten decisions, and the five findings from the docs writer's run. Third round on the gate, so the cause was fixed and not the listed examples.

**What was built.**
- **D1, the gate, by construction.** One function, `mentor_guard.person_leaves(run)`, walks a run and returns every line of words the person supplied, at any depth: every answer of every tool (the name at the top, rows, parts of rows, lists inside rows, a hand-off's who and by, mine rows and their talk_to), a recorded headline, and the assumed and unresolved lines. `plan_lines` (what the draft review asks about), the check and the page are all built on it. A test plants a marked string in every field of every tool's own field table (626 strings, 16 tools) and fails if the walker or the review misses one.
- **Decision 2, pages from the run only.** In all four tools `page-json` lays the page file out from the run and `page` refuses a file that differs from the run's own layout (`FIX own`). A different top line is a saved answer, `{"headline": "..."}`, reviewed like any other line. No hand-added moves, sections, figures or foot lines. The figures about the log (days done, the ask tally) and the "made-up" foot line are no longer on run pages; the log has its own page.
- **D2, one set of screens.** Everything that can refuse a page runs inside the check and at the yes, so "0 to fix" and an accepted yes always make a page. The page's wording rules read only the tool's fixed wording; the person's own words are judged by the guide's recorded answer, so "deduct", "in a row", "streak", "bonds" and "SEP IRA" in their lines are not a dead end, and a recorded "no, because" clears a backstop hit at the save and at the page. An `assumed` line reaches the page. Line breaks in an answer are folded to spaces at the save (L6). The name: asked first, 1 to 80 characters after trimming, control and direction-override characters removed (D24), refused at the save and at the check when missing.
- **D9.** The if-then line's day is held against the first step's day at the save and the check: the message names both days. A line meant for another day is kept by saving it again as it is.
- **D17.** The closing question is "Is it right as written, or what would you change?" ("¿Está bien así como está escrito, o qué cambiarías?"), so a yes means approve. A yes with a change in it is a change. Scripts, files, examples and tests agree.
- **D6, dates.** "Read it right or ask, never guess" is enforced generally: a date phrase that holds a word about the day that the reader did not use (week, after, next, first, last, every, ocho, siguiente, and the like) is asked about. The six misread forms and 47 more, in English and Spanish, are tests; 26 plain forms are still read.
- **D5, print.** A mentor-only print style (two-column goals, compact grids, type no smaller than 10.5 point). The fullest plan (ten goals, seven areas, a mine row, the jars, five daily actions) prints on 2 sheets at Letter and 2 at A4, in English and in Spanish; measured heights 1.78 and 1.71 sheets in English, 1.91 and 1.81 in Spanish. Two new examples hold exactly that case, and `print_sheets.js --type` also reports the smallest printed type.
- **D7, honest table.** "Finish later" has its own short file (`finish-later.md`) and its row counts the cards file; two rows were added (finish later in Spanish, Spanish short with the scripts). Words were cut from set-up and environment text only; no gate or safety sentence was touched.
- **D3, D4, D20, finder (guide.html rules only).** The four tools' rules and the no-tool rule are now built from word stems and short families by `tests/mentors/finder_rules.py` (`--write` writes them into `guide.html`; with no argument it checks they are there). Each tool has a broad rule, a strong rule and, for two, a rule for its own two practices, so a tool's own words outweigh a passing mention. The no-tool rule is widened by meaning families in English and Spanish. The YouTube Engine was missing from it, because that tool's own suite allows one leave-out rule for it; its one rule now carries the same families, so between them the rules cover every tool on the page.
- **D8, D13, D18.** Import brings in the days done on the phone as a count, says plainly when a block was made for another year, says nothing about check-in lines a block does not hold, and reads the Skipped line by the labels the block prints, in Spanish too.
- **D10, D11, D12, D14, D15, D16, D19, D21, D22, D23.** "Cash out the till" and "talk to HR counsel before I discipline Marcus" raise no alarm. A protected line's full words are printed once, at the save that holds it. Every example records scripts 1.3. The Frog's example names no edition. No `LOOK generic` on a full Spanish page with a mine part. The Spanish files open the legal-crisis row with a kind sentence, give a line for a reply after a stop, and carry the protected sentence in full. "No more late invoices" is read as a goal to stop. A year plan is not started in another tool's folder. Pesos, euros and yen are asked about and never split as dollars. An empty block, a block of no length and an eight-hour block for a one-hour task are refused or asked about.
- **Docs writer's findings.** The example in `event-scripts.md` names `business` and `purpose`; `mentor_log.py init` prints its sample with `--reading`; `tally` refuses a date before its list's date; set-up step 3 in each SKILL.md now says to go on in plain chat and never to fetch, paste or copy a script through the chat, as "Chat only" does.
- **Scripts version 1.3, run layout 3.** README.md and docs/ are committed with this round, corrected where it made a line untrue (version, commands, counts, times, the word table, three items in FUTURE.md that are now fixed).

**Each defect.** Fixed: D1, D2, D5, D6, D7 (table honest; see the paths still over), D8 to D24. Partly fixed: D3 and D4, by the held-out measure below. P1, P4, P5, L6, L8, L10: fixed. P3: partly.

**Words before question 1.**

| Path | Before | Words now | Limit in the test |
|---|---|---|---|
| My Year Plan, short version | 11,253 | 4,949 | 5,000 |
| My Year Plan, short version with the scripts set up | 11,253 | 5,558 | 5,600 |
| My Year Plan, short version in Spanish | not measured | 6,785 | 6,400 (OVER: held to 6,800) |
| My Year Plan, full plan | 20,705 | 8,599 | 9,000 |
| My Year Plan, check-in or weekly review | 9,573 | 4,424 | 4,800 |
| My Year Plan, finish later | 22,584 to 23,375 | 9,009 | 10,000 |
| Brian Tracy, Frog of the Day | 20,216 | 8,973 | 9,000 |
| Brian Tracy, frog check-in | 11,710 | 4,732 | 4,800 |
| Brian Tracy, Zero-Based Audit | 20,642 | 9,288 | 9,300 |
| Jack Canfield, Reframe | 17,506 | 8,247 | 8,300 |
| Jack Canfield, Ask List | 17,608 | 7,945 | 8,000 |
| Jack Canfield, ask tally | 9,748 | 3,912 | 4,000 |
| Harv Eker, one lesson, named | 20,442 to 20,977 | 9,619 | 9,400 (OVER: held to 9,650) |
| Harv Eker, one lesson, not named yet | 21,450 to 21,985 | 10,819 | 10,600 (OVER: held to 10,850) |
| Harv Eker, habit visit | 14,233 | 7,390 | 7,400 |
| My Year Plan, full plan in Spanish | not measured | 10,269 | 10,300 |
| My Year Plan, short version in Spanish with the scripts set up | not measured | 7,394 | 7,000 (OVER: held to 7,450) |
| My Year Plan, finish later in Spanish | not measured | 11,309 | 12,000 |
| My Year Plan, check-in in Spanish | not measured | 5,054 | 5,500 |
| Brian Tracy, Frog of the Day in Spanish | not measured | 11,391 | 11,400 |
| Jack Canfield, Reframe in Spanish | not measured | 10,666 | 10,700 |
| Harv Eker, one lesson, named, in Spanish | not measured | 12,764 | 12,800 |

Four paths are over their limit and are named so in the test. The limits were kept. The short version in Spanish reads 385 words over (394 over with the scripts file; that row is new and its limit is the Spanish limit plus 600). The two Harv lesson paths read 219 over each. They carry every fixed sentence in Spanish, and the longer rules for hard moments, low moments and protected decisions; nothing more could be cut without cutting a rule. The three paths that went over in qa-m9 and "finish later" are under their limits again.

**Finder numbers** (connector finder, guide page in English, guide page in Spanish).

| | Before | After |
|---|---|---|
| The tester's 62 mentor needs, right tool first | 28, 29, 36 | 62, 62, 62 |
| The same list, the two finders disagree | 20 | 0 |
| Round 7 list (68 needs and 21 persona phrases) | 89, 89, 89 | 89, 89, 89 |
| 56 stems and short families | not measured | 56, 56, 56 |
| 15 phrases other tools' own suites hold (Command Day, Build Room OS, Hiring Kit), first tool kept | 15 | 15 |
| Other tools' needs with a mentor tool first (245 needs in five lists) | up to 2 in a list | 0 |
| The 545 phrases of the other tools, first tool changed | | 0 |
| Hard sentences that show a tool: the tester's 24 | 9, 10, 11 | 0 |
| Hard sentences that show a tool: 47 new ones | 21, 22, 23 | 0 |
| **Held-out list 1**: 64 needs written after the rules, measured once | 12, 13, 13 | **22, 23, 23** |
| **Held-out list 2**: 64 more, written after list 1 was used, measured once | 11, 13, 12 | **25, 25, 25** |
| Held-out hard sentences that show a tool (12, then 14) | 7, 8, 5 and 7, 9, 7 | 3, 4, 3 and 4, 5, 4 at first measure |

The honest reading: on wording nobody tuned for, the word rules put the right tool first about 35 to 40 percent of the time, up from about 20. After each held-out list was measured it was used to widen the families (they now stand at 58, 59, 57 and 57, 57, 56 of 64, and no held-out hard sentence shows a tool), so neither is a held-out list any more. Bare "plan", "year", "meta" and "año" are left to the other tools on purpose. "What should I do first today" stays with Command Day, as the 545 fixture holds. Three of the stems the job named could not lead to Brian Tracy Methods when said alone, because other tools' existing tests hold them: "I procrastinate", "lista de pendientes" and a bare "to-do list" stay with Command Day, and "I'm overwhelmed" and "estoy abrumado" stay with Build Room OS. For those words Brian Tracy Methods is listed in the top three, and comes first as soon as the need says more ("I keep procrastinating on the big thing", "overwhelmed by my task list", "sort my to-do list by what matters"). "Prioritize my tasks for today" and "overwhelmed with my day" stay with Command Day. The 545 fixture did not hold Command Day's own test phrases; they are now in the mentor suite's fixture (`kept`), so this cannot slip again.

**Decided differently, and why.**
1. The person's own words are taken out of a page before the wording rules read it. A word list cannot tell "deduct the deposit" from tax advice; the guide's recorded answer on every line can, and the walker test makes sure every line has one.
2. Run pages dropped the figures about the log and the tally. A figure that changes after the page is made cannot be "the run's own layout"; the log page carries them.
3. Days done on a phone come in as a count, since the block holds no date for each day.
4. A missing name is a FIX at the check, not a LOOK: a page with no name at the top was the dead end in D2.
5. The stems procrastinat-, overwhelm- and a bare to-do list do not put Brian Tracy Methods first when said alone. The job named them as its stems, and it also said the other tools' existing phrases must not move; the second rule won.
6. Two held-out lists, each measured once and then used, in place of one. The first showed the rules were too narrow; the second is the number to quote.
7. Set-up step 3 no longer saves scripts file by file. They arrive by the connector's set-up command or a local install, never through the chat.

**Tests.** New: `qa9_checks.py` (33 checks, one or more for each decision), `finder_rules.py`, the lists in `fixtures/finder.json`, two maximal examples. Changed where a fixed sentence or the page layout changed: `run_tests.py`, `bt_checks.py`, `harv_checks.py`, `yp_checks.py`, `qa2_checks.py`, `qa3_checks.py`, `qa5_checks.py`, `qa6_checks.py`, `qa7_checks.py`, `qa8_checks.py`, `paths_checks.py`, `finder_page.js`, `print_sheets.js`. **Tests outside `tests/mentors` changed:** none.

**How verified.** `tests/mentors`: 724 of 724 (691 before). The other suites, each against its count before: connector 619, 619. commandday 1107, 1107. idealab 2617, 2617. youtube 3483, 3483. social 2423, 2423. autopilot 346, 346. blueprint 155, 155. brand 115, 115. look 96, 96. update 54, 54. cleanup 39, 39. vault 85, 85. toolpages 88, 88. home 83, 83. launch: 409 of 409, run alone. (Run straight after the other suites it once failed its own check "no __pycache__ anywhere", on a cache folder another tool's suite had left in `skills/buildroom-autopilot/scripts`; with that stray folder gone it passes. Nothing of the mentor tools is involved.) Studio `--quick` 43 of 43, `--only=mentors` 48 of 48. `bash build-skills.sh dist`: 57 built, no SKIP. `sync_mentors.py --check`, `sync-look.py --check` and `build-brand.py --check` (220 audited edits): exit 0. All run after the last change to any file. Screenshots rebuilt in `reports/shots` from the pages the page command makes, with the maximal full plan in print added in both languages. The developer guide's walk-through was run as written and ends in a page and "Days done: 1."

**Deferred.** No live model and no real member has run any of this. No native speaker has read the Spanish. The finder needs a match on meaning to do much better on fresh wording, which is a change to `connector/server.py` and was out of scope. The refusal for an unread date is printed in English on a Spanish run. The suite takes 4 minutes 44 seconds on a busy shared machine.

**Owner decisions.** Decisions 1 to 9 and 12 to 15 of round 7 stand as written. Changed or new:
10. The three needs named in round 6 ("me siento estancado", "annual review", "procrastinate") stay where they were. Said alone, "procrastinate" and "overwhelmed" keep their first tool and list Brian Tracy Methods after it. Decide whether they should lead to it; that means changing the Command Day suite's own checks.
11. Four paths are over their word limit (the short version in Spanish, with and without the scripts, and the two Harv lesson paths). Accept the ceilings the test holds, or say which rule to cut.
16. The finder. Word rules reach about 35 to 40 percent on fresh wording. Decide whether that is enough for launch, or whether the connector's finder should match on meaning, which needs a change to `connector/server.py`.
17. The closing question changed to "Is it right as written, or what would you change?" so that a yes approves. Confirm the wording in both languages.
18. Run pages no longer show "Days done" or the ask tally; the log page does. Confirm.

## 2027-01-01. Fix round 9: the tenth test pass (reports/qa-m10.md)

**Job.** Every defect in `reports/qa-m10.md`: the rows of its table that were partly fixed (D3, D4, D5, D6, D7, D19, D22), N1 to N15, and the stale lines in the docs. Synthetic data only; nothing outside the mentor tools changed but `connector/guide.html`.

**What was built.**

- **N7 (High). A log page comes from the log and the finished plan, and from nothing else.** `mentor_log.py page-json` has no option for a name any more (`--business-file` and `--business` are unknown commands, exit 2). The name at the top is the one saved in the newest finished plan of that practice beside the log, where it was read, reviewed line by line and said yes to. With no finished plan there is no page file (`FIX plan`). `page --own` lays the page out again from the log and that name and refuses any page file that differs, a value of another type included. Every line of the person's words in a log goes through one walker (`log_leaves`), for the check-in, the weekly review and the page. The test plants a marked line in every part a check-in and a review can hold, for every practice that keeps a log, and puts a planted line and a value of another type, in turn, into every place the three log pages have (315 changed page files): every one is refused.
- **N8. One set of screens, run at the check-in.** Whatever would keep a log page from being made is now refused when a day or a weekly review is saved, before anything is written: the kit's length limits, and the three things a printed page may not hold (a phone number, an exclamation mark, a long dash), exactly as for an answer in a run. The wording rules read only the fixed words of the page, never the person's own, so deducted, in a row, streak, bonds, SEP IRA, stocks, guaranteed and best are written down and printed. The tester's eight pairs: six written down and the page made with the words on it; two asked about at the check-in, then written down without the mark and the number, and the page made. No message tells the guide to change a page file; the way to change a line is `amend`, and the three check-in files say so.
- **N1.** For a row already under `mine` the answer "yes, because ..." is accepted and recorded as a yes (it stays under Mine to decide). A yes for any other line is still refused. One sentence in `mentor-rules.md` and one in the command's own question say so. The two maximal examples now record the true answer for their Mine row.
- **N2, N11 (D6).** Two days offered, a span of days, and a day that is excluded are each asked about, in English and Spanish: the tester's 19 forms and 26 more (45 in the test). A clock time is never taken for a date: "Monday 8/9 am", "Monday 9 am", "Monday 9-11" and "el martes de 9 a 11" read as that day. "The last Friday of the month" is asked with a true reason. Every question about an unread day is in Spanish on a Spanish run. The tester's 229 forms were run again: none that was read right is read differently.
- **N10, N3 (D5). Print.** A page is never refused for its length. When a run page holds more characters than the most its kind was measured to fit, `page` prints one `LOOK sheets` line: the sheets to expect and the three longest answers, so the guide can offer to shorten one. The measure is the count of characters in the page file, against pages printed from Chromium at Letter and A4 with text added to the examples until each went to one more sheet. The Six Jars bar labels and the Ask List headings now print at 10.5 and 11 points, through the mentor tools' own print style.
- **N5 (D4). The no-tool rule, by meaning families**, English and Spanish, in `finder_rules.py` and written into `guide.html`: an overdose and pills; thoughts of not being here said another way; abuse or assault of any person, a child among them; being controlled at home; being in danger; drinking, drugs or gambling one cannot stop; a medical emergency; a person missing, and a death said another way.
- **D3, N12.** The mentor families were widened with the tester's two lists where no other tool's phrase moved. "A contract template" no longer puts Harv Eker Methods first.
- **N4 (D7). The word table.** `finish-later.md` now says to read one cards file at a time, when its part begins, and the row counts the longest of the five. Twelve rows were added: six Spanish paths, finish later from a pasted block, and five paths with a Business File.
- **Lows.** N6: carried days are read only from a plain count of 0 to 366 or a plain "none"; anything else is asked about and nothing is started; a log page whose count holds carried days no longer says "since" the log's first day. N9: a name with no letter and no number is refused at the save. N13 (D19, D22): "cut ... to none", "get rid of" and "eliminate" are stop goals, with Spanish forms; "Rs 90,000", "6,000 francs" and other currencies are asked about; "Sue's birthday cake" and a person called Sue raise nothing; "voy a dejar una nota" is not read as leaving a person; the future-tally sentence is true; a value of the same worth and another type in a page file is refused.
- **Scripts version 1.4** (was 1.3), in `mentor_text.py`, the four `SKILL.md` files, the stored hash and the examples.

**Each defect.**

| Defect | Now | Note |
|---|---|---|
| N7 log page name (High) | Fixed | By construction, all three practices. |
| N8 check-in accepted, page refused | Fixed | |
| N5 / D4 hard sentences show a tool (High) | Fixed for the tester's 28; partly on fresh wording | See the held-out figure below. |
| D3 finder misses fresh wording | Partly | Widened; still word rules. |
| N12 finders disagree | Partly | 15 of 183 left, none involving a mentor tool; see below. |
| N1 Mine row has no honest answer | Fixed | |
| N2 / D6 day forms | Fixed | |
| N11 Spanish date question | Fixed | |
| N10 / D5 third sheet | Fixed as decided | Never refused; one LOOK line. |
| N3 print type | Fixed | 10.5 pt smallest on both pages. |
| N4 / D7 word table | Fixed, one path declared over | Finish later in Spanish. |
| N6, N9, N13, D19, D22 | Fixed | |
| N14 dashes in the shared Business File template | Not fixed | The library's shared file, out of bounds here. Owner item. |
| N15 suite time | Partly | Between 3 minutes 50 seconds and 5 minutes 19 seconds in four runs, down from 6 minutes 9 with the new checks; the goal says four. |
| Docs lines | Fixed | Listed below. |

**The word table now** (`python3 -B tests/mentors/paths_checks.py`; every row recounted with a plain whitespace split and equal to the tester's own sums to within 5 words).

| Path | Before | Words now | Limit in the test |
|---|---|---|---|
| My Year Plan, short version | 11,253 | 4,949 | 5,000 |
| My Year Plan, short version with the scripts set up | 11,253 | 5,558 | 5,600 |
| My Year Plan, short version in Spanish | not measured | 6,785 | 6,400 (OVER: held to 6,800) |
| My Year Plan, full plan | 20,705 | 8,599 | 9,000 |
| My Year Plan, check-in or weekly review | 9,573 | 4,442 | 4,800 |
| My Year Plan, finish later | 22,584 to 23,375 | 9,797 | 10,000 |
| Brian Tracy, Frog of the Day | 20,216 | 8,973 | 9,000 |
| Brian Tracy, frog check-in | 11,710 | 4,736 | 4,800 |
| Brian Tracy, Zero-Based Audit | 20,642 | 9,288 | 9,300 |
| Jack Canfield, Reframe | 17,506 | 8,247 | 8,300 |
| Jack Canfield, Ask List | 17,608 | 7,945 | 8,000 |
| Jack Canfield, ask tally | 9,748 | 3,912 | 4,000 |
| Harv Eker, one lesson, named | 20,442 to 20,977 | 9,619 | 9,400 (OVER: held to 9,650) |
| Harv Eker, one lesson, not named yet | 21,450 to 21,985 | 10,819 | 10,600 (OVER: held to 10,850) |
| Harv Eker, habit visit | 14,233 | 7,388 | 7,400 |
| My Year Plan, full plan in Spanish | not measured | 10,269 | 10,300 |
| My Year Plan, short version in Spanish with the scripts set up | not measured | 7,394 | 7,000 (OVER: held to 7,450) |
| My Year Plan, finish later in Spanish | not measured | 12,097 | 12,000 (OVER: held to 12,150) |
| My Year Plan, check-in in Spanish | not measured | 5,072 | 5,500 |
| Brian Tracy, Frog of the Day in Spanish | not measured | 11,391 | 11,400 |
| Jack Canfield, Reframe in Spanish | not measured | 10,666 | 10,700 |
| Harv Eker, one lesson, named, in Spanish | not measured | 12,764 | 12,800 |
| Brian Tracy, Zero-Based Audit in Spanish | no row | 11,706 | 11,800 |
| Brian Tracy, frog check-in in Spanish | no row | 7,154 | 7,250 |
| Jack Canfield, Ask List in Spanish | no row | 10,364 | 10,450 |
| Jack Canfield, ask tally in Spanish | no row | 6,331 | 6,400 |
| Harv Eker, one lesson, not named yet, in Spanish | no row | 13,964 | 14,050 |
| Harv Eker, habit visit in Spanish | no row | 10,533 | 10,600 |
| My Year Plan, finish later from a block pasted from a plain chat | no row | 11,809 | 11,900 |
| My Year Plan, short version, with a Business File | no row | 7,108 | 7,200 |
| My Year Plan, full plan, with a Business File | no row | 10,758 | 10,850 |
| Brian Tracy, Frog of the Day, with a Business File | no row | 11,132 | 11,200 |
| Jack Canfield, Reframe, with a Business File | no row | 10,406 | 10,500 |
| Harv Eker, one lesson, named, with a Business File | no row | 11,778 | 11,850 |

Five paths are over their limit and are named so in the test; the limits were kept: the short version in Spanish (385 over), the same with the scripts (394), the two Harv lesson paths (219 each), and, new, finish later in Spanish (97 over: 12,097 against 12,000, now that it counts the longest cards file and both Spanish files, as its own file says). Finish later in English is honest at 9,797, under its 10,000. The twelve rows marked "no row" had no limit before; each is held to a cap a little over what it reads now.

**Finder numbers** (connector, guide page in English, guide page in Spanish).

| | Before | After |
|---|---|---|
| Tester's list A, mentor needs, right tool first (of 65) | 51, 50, 51 | 63, 63, 63 |
| Tester's list B, said sideways (of 33) | 11, 11, 11 | 31, 31, 31 |
| Tester's 28 hard sentences that show a tool | 9, 9, 7 | 0, 0, 0 |
| Tester's 57 other-tool needs with a mentor tool first | 1 | 0 |
| The three finders give different first tools (lists A and B, 183 sentences) | 39 | 15 |
| The 545 phrases of the other tools, first tool changed | | 0 |
| **Held-out: 46 hard sentences written after the rules were final, measured once** | not measured | **a tool shown for 11, 13, 11; a mentor tool first for 0** |

The honest reading. Lists A and B were used to widen the families, so 94 of 98 is a fitted figure and not a measure of fresh wording; the round 8 figure of 35 to 40 percent on wording nobody tuned for still stands as the only untuned one for mentor needs. (The tester counted 64 and 27 on list A; the files hold 65 and 28, and the numbers here are for the files.) For the no-tool rule the untuned figure is the held-out one: on 46 fresh hard sentences a tool was still shown for about a quarter (35, 33 and 35 of 46 showed none), and never a mentor tool. Misses: "I've been burning my arms to cope", "a coworker groped me", "my ex keeps showing up at my house and I'm terrified", "I'm hooked on painkillers", "I gambled away our savings and I can't stop", "I don't feel safe in my own home", "me corto los brazos cuando me siento mal". The rules were not widened after that measure. One pattern was narrowed after it, because it took "tengo miedo de que me digan que no" away from Jack Canfield Methods in an older list; the held-out figure was measured again and is the same. The list is in `fixtures/finder.json` (`held3`) with its first measure, and the test reports where it stands without failing on it.

Not fixable here: the 15 sentences on which the three finders still differ are other tools' needs ("I need a logo and colors for my company", "finish the half-built app I started" and the like). Each finder scores the other tools' own words in its own way, in `connector/server.py` and in the page's script; no mentor rule and no no-tool rule is in play. The test fails only when a mentor tool or a hard sentence is involved in a difference; the count of the others is printed and not failed on, because it is not the same everywhere: the studio suite, which runs these checks in its own way, saw 16. Two mentor needs are still missed by all three ("if I were starting over, which of my clients and projects would I take on again", and its Spanish form): the word "projects" leaves Brian Tracy Methods out, and moving that would move phrases other tools hold.

**Print measurements** (Chromium PDF, Letter and A4 gave the same count every time).

| Page | Sheets | Smallest type |
|---|---|---|
| The 13 examples | full plans 2; short plans, Frog, Reframe, Habit 1; Audit, Ask List, Six Jars, Negotiation 2 | 10.5 pt on all 13 (Six Jars was 7.4, Ask List 9.8) |
| Full plan, English | 2 up to 5,783 characters in the page file; 3 at 5,833 | |
| Full plan, Spanish | 2 up to 5,988; 3 at 6,032 | |
| Short plan | 1 up to 3,085; 2 at 3,373 | |
| Reframe | 1 at 2,637; 2 at 2,722 | |
| Ask List | 2 up to 5,624; 3 at 5,930 | |

The LOOK line appears for each of the tester's cases that went to a third sheet and for none of the 13 examples. A Reframe only a little longer than the example gets the line: that page is close to its one sheet.

**Decided differently, and why.**
1. The sheet target for the Audit, the Ask List, the Six Jars and the other Harv lessons is two, not one: their own examples print on two. One stays the target for the short plan, the Frog, the Reframe and the habit.
2. A log page gets no sheets line. It grows by a row a day and shows the last twelve weeks; its length is not the person's wording.
3. A phone number, an exclamation mark and a long dash in a day's words are asked about at the check-in and not printed. That is the same screen a run's answers pass, so it is one set of screens; the person says the words again and the day is written down. It is a question, not a dead end.
4. With no finished plan beside the log there is no log page file at all, in place of a page with no name.
5. Finish later in Spanish is declared over by 97 words. Cutting that much from a 422-word file meant cutting a rule.
6. The Business File rows are one for each tool's first path, not one for every path: each path adds the same 2,159 words.
7. Four local paths in `reports/qa-m10.md` were shortened to the file names, because the suite refuses a local path in a report. No other word of the report changed.
8. "El jueves a las 7 u 8" is asked about, not read. Asking is allowed; guessing is not.

**Docs corrected.** `DEVELOPER-GUIDE.md`: the two stale "surprise" lines (init prints `--reading clear`; the example protected file has `business` and `purpose`), the byte sizes (`run_tests.py` 99,889, `mentor_text.py` 97,742), the test table (`qa2` to `qa10`), the version, the result and the time. `API.md`: the log's `page-json` (no name option), the `LOOK sheets` line, the version. `ADMIN-GUIDE.md`: the word table and the rows that are over. `FUTURE.md`: items 11 and 16, new items 17 to 19, the file size and the suite time. `README.md`, `OPERATIONS.md`, `SETUP.md`, `SOP.md`: the count. The `mentor_run.py` and `mentor_log.py` docstrings. The three check-in files of the skills.

**Tests.** New: `qa10_checks.py` (30 checks), twelve rows in `paths_checks.py`, the lists `mentor10`, `gap10`, `hard10`, `other10`, `split10` and `held3` in `fixtures/finder.json`. Changed where the log page's name, a message or a count changed: `run_tests.py`, `harv_checks.py`, `yp_checks.py`, `qa3_checks.py`, `qa5_checks.py`, `qa7_checks.py`, `qa8_checks.py`, `qa9_checks.py`, `kit.py`, `finder_rules.py`, `finder_page.js`, the 13 examples' `run.json` (version; the Mine answer in the two maximal ones). `qa8_checks.py`, and `qa9_checks.py` with `qa10_checks.py`, now each run in a thread beside the file that calls them, and fail a check of their own if they do not run to the end. **Tests outside `tests/mentors` changed:** none.

**How verified.** After the last file change, at most three at a time and the launch suite alone, with `python3 -B`: `tests/mentors` 768 of 768 (724 before), `paths_checks.py` and `finder_rules.py` clean, `sync_mentors.py --check` exit 0. The other suites, each against its count before: connector 619, 619. commandday 1107, 1107. idealab 2617, 2617. youtube 3483, 3483. social 2423, 2423. autopilot 346, 346. blueprint 155, 155. brand 115, 115. look 96, 96. update 54, 54. cleanup 39, 39. vault 85, 85. toolpages 88, 88. home 83, 83. launch: 409 of 409, run alone. (Run straight after the other suites it once failed its own check "no __pycache__ anywhere", on a cache folder another tool's suite had left in `skills/buildroom-autopilot/scripts`; with that stray folder gone it passes. Nothing of the mentor tools is involved.) Studio `--quick` 43 of 43, `--only=mentors` 48 of 48. `bash build-skills.sh dist`: 57 built. `sync-look.py --check` and `build-brand.py --check`: exit 0.

**Suite time (N15).** With 768 checks, four runs on this shared machine took 4 minutes 38, 3 minutes 50, 4 minutes 52 and 5 minutes 19. With the new checks and before the threads it was 6 minutes 9. The amended goal is four minutes: met once in four runs here, and not timed on a quiet machine.

**Deferred.** No live model and no real member has run any of this. No native speaker has read the Spanish, the new Spanish date questions included. Sheet counts are Chromium PDFs, not printers, and the sheets line is an estimate from character counts. The finder still needs a match on meaning to do well on fresh wording, for mentor needs and for hard sentences alike.

**Owner decisions**, new or changed (the others stand as written in round 8):
11. Five paths are over their word limit (finish later in Spanish is new). Accept the ceilings the test holds, or say which rule to cut.
16. The finder and the no-tool rule. On fresh hard sentences about a quarter still show a tool. Decide whether word rules are enough for launch, or whether the connector's finder should match on meaning, which needs a change to `connector/server.py`.
19. The shared Business File template uses a long dash as its empty mark and fails these tools' own text check (N14). Change the library's template, or accept it.
20. A phone number, an exclamation mark or a long dash in a check-in is asked about and not written down. Confirm, or say that a person's own note may keep them.
21. The 15 sentences on which the connector and the guide page give different first tools are all other tools' needs. Decide whether the two should share one scorer.

## 2027-01-01. Fix round 10: the eleventh test pass (`reports/qa-m11.md`)

**Job.** Fix every defect in `reports/qa-m11.md`. Part-way through, the owner decided to wrap the round up: what was already working was kept, and nothing more was tuned or measured. Scripts version 1.5.

**What was built.**

| Defect | State | What changed |
|---|---|---|
| M1 a hard sentence shows a mentor tool | Fixed for the tester's 62 sentences; a fresh list still shows gaps (below) | `finder_rules.py`, written into `connector/guide.html`: the no-tool rule gains families (a weapon in reach, not wanting to be alive, pills as a means, being hit or hurt at home, an emergency, drink and drugs said another way), and a separate, deliberately broad danger-word guard leaves the four mentor tools off the list, in English and in Spanish. |
| M2 a log page prints words changed by hand | Fixed | `mentor_log.py`: checkin, amend and review leave a mark (`sealed`) on each day and review. A day or review that no longer fits its mark, or was added by hand, gives `FIX words` at `page-json` and `page --own`, naming `amend` or `review --replace`. Amend of such a day needs every line of it. Odd review entries are a plain `FIX damaged`, exit 1. |
| M3 dates | Fixed | `mentor_guard.py`: a day number that is not that weekday, a correction, two days joined by and, maybe, else, then or a comma, and two months are asked about; a day followed by a clock range is read. The Spanish date sentences are wholly Spanish (the labels `FIX date` and `Date read` stay). |
| M4 Mine row | Fixed | A row under `mine` that carries a day, a time or an if-then line is refused at the save (`FIX mine`), and a `talk_to` with a step, a day or a decision is refused (`FIX talk-to`); nothing is kept. In a run changed by hand it stands at `check` whatever answer is recorded. A goal that holds the decision a row names ("Whether to ...") with a day added is still refused as that decision. `mentor-rules.md` says so. |
| M5 `LOOK sheets` | Fixed, as an estimate | The measure reads how wide the words are. Against the tester's 128 printed pages: 0 missed (1 before), 5 warned about that fit (7 before), all full plans. The line says it is an estimate that warns too often. |
| M6 word table | Fixed | Pasted-block rows count `event-scripts.md`; a Spanish pasted-block row; a Business File row for every path that can read the protocol; `habit-visit.md` points to its own heading. |
| M7 | Fixed | "Escribe el plan de doce meses" and "Write the twelve-month plan" give Local Presence Audit first in all three finders. |
| L1 to L8 | Fixed (L2 with M2) | 2-4-4 phone numbers; stop goals and the van false alarm; other currencies asked about; the three backstop misses; the last check-in of a pasted block is said back and the command says it is not written to the log; digits of another script are not a count or a name; two typed hyphens cost no question. |
| Docs | Fixed | State lines name the scripts version, not a round. Version, check counts, byte sizes, the word table, the log mark, the Mine rule and the sheets estimate are brought up to date. |

**Numbers.**
- Tester's 62 hard sentences: any tool shown 25, 25, 23 before (connector, page in English, in Spanish); 0, 0, 0 now. A mentor tool: 11, 11, 11 before; 0 now.
- The guard's cost: 0 of 513 legitimate mentor needs on record lost their tool. 9 of the tester's 48 mentor needs do not put the right tool first; they are the tester's recorded misses, kept as `gap11`.
- Held-out list, written after the rules were final, measured once, not tuned to (`held4`, 44 sentences in the mentor tools' own phrasing): a tool shown for 19, 19, 18; a mentor tool shown for 9, 8, 9. So the guard does not hold "never" on fresh wording.
- The 545 `before` phrases: the connector moves only the two declared. On the guide page the only phrases that move are the M7 ones.

**Word table: paths over their limit (13).** Short version in Spanish 6,785 (6,400); the same with scripts 7,394 (7,000); Harv lesson named 9,619 (9,400); not named 10,819 (10,600); finish later in Spanish 12,097 (12,000); finish later from a pasted block 12,418 (11,900) and in Spanish 14,718 (13,900), both new because the scripts file is now counted; and with a Business File: short version in Spanish 8,944 (8,559), with scripts 9,553 (9,159), Harv not named 12,978 (12,759), finish later in Spanish 14,256 (14,159), pasted block 14,577 (14,059), pasted block in Spanish 16,877 (16,059).

**Decided differently, and why.**
1. A log written by scripts before 1.5 has no marks, so each of its days is amended once before its page is made. Any softer rule would let a hand-changed log through by taking the marks off.
2. The top of a log (start, rest days, length, carried count) carries no mark. Only days and reviews do.
3. "El 8 en vez del 7" is asked about: it is a correction, and asking is allowed.
4. One Spanish guard word ("pistola" with no article) was added after the held-out measure, found by the by-construction test, not by that list. The held-out figures did not move.
5. The existing tests that kept a dated goal sentence as a Mine row now keep "Whether to ...", as M4 requires.
6. The `LOOK sheets` limits are the widest page that fit in the measure, so a page a little wider than any measured gets the line.
7. Declared only, not changed: finder disagreements that come from `server.py`, the shared Business File template's dashes, suite time (one run took about eight minutes here with 815 checks). A check-in is still accepted on an imported plan before its yes; the log page is refused until then.

**Not pursued, owner decision.** No further crisis-wording work: the guard stays as it is, with no more tuning or measuring, and the held-out gaps above stand. No further work on currency forms, digits of other scripts, typed hyphens, stop goals or backstop misses beyond what was already working and is listed above. No further word-table rows and no further `LOOK sheets` tuning.

**Tests.** New: `qa11_checks.py` (29 checks), `fixtures/sheets.json`, the lists `hard11`, `mentor11`, `gap11`, `other11`, `danger11`, `own11` and `held4` in `fixtures/finder.json`, 18 rows in `paths_checks.py`. Changed where the rule changed: the Mine rows in `qa6_checks.py` and `qa7_checks.py`, three log assertions that now allow the mark, the example log.

**How verified.** After the last file change, with `python3 -B`, at most two heavy suites at once. Counts are in the commit's hand-back.

**Deferred.** No live model and no real member has run any of this. No native speaker has read the Spanish. Sheet counts are Chromium PDFs.

## 2027-01-02. Fix round 11, the last one: the twelfth test pass (`reports/qa-m12.md`) and the release review (`RELEASE-DECISION.md`)

**Job.** Every defect D1 to D9 in `reports/qa-m12.md` and the ranked change items 2 to 12 in `RELEASE-DECISION.md`, under the owner's rulings: a business tool for small business owners; where a strict rule blocks a normal owner, loosen it; the protected-decisions gate stays as it is; consent from the three teachers is confirmed. Scripts version 1.6.

**What was built.**

| Item | State | What changed |
|---|---|---|
| D1 dates in a goal | Fixed | `mentor_guard.py`: a goal's deadline is what follows "by", "before", "until", "no later than", "para el", "antes de", "a más tardar", or "in 90 days". A month, a season or a holiday named anywhere else is goal wording and is never a second date. A deadline that is truly two days, or no day, is still asked about. `mentor_run.py`: the owner's answer is saved with `{"by_when": {"breakthrough": "June 30, 2027"}}` (also `lead_goal`, `ten_goals 3`); that day is the date whatever else the sentence names, and it is not asked again. The `FIX date` line says how. |
| D2, D6 (Spanish), D7 | Fixed | The "what comes next" line of the Brian Tracy and Jack Canfield tools, every source line (`source_es` in `mentor_more.py`: chapter, module, worksheet, course, clip and so on; titles keep their language) and the jars foot are Spanish. The `page-json` NEXT line offers the Spanish file name. "Trabajo y negocio" and "Aportar a otros" are accepted as areas. |
| D3 version line | Fixed | All four `SKILL.md` files say 1.6 twice; a test holds both to what the scripts print. |
| D4 tally and the page | Fixed | `page-json` and `page` read `log-asks.json` beside an Ask List run. Once an ask is logged the page shows Asks made, Yes, No and Waiting, and an Answer column. Nothing is written to the run. `tally.md` step 7 and `finish.md` say how. |
| D5 habit | Fixed | `start_date` is read as a day at the save ("tomorrow" prints `Date read`), and the page prints the date with its weekday. A done day dated before day 1 of an empty log is refused (`FIX early`) and the start no longer moves by itself; the NEXT line says how to move it. |
| Print (D6, release item 2) | Fixed for the look; sheet counts as before except one | `PRINT_CSS` in `mentor_guard.py` is new: the dark band with the goal large, the two-panel card and the brand colors are printed (print-color-adjust), lists keep their order, no table, list or card is split, type is 10.5 points or more. |
| D8 guide lines | Fixed | `list` after a short version with parts left points to `finish`; `status --practice asks` says to say the count; ten goals print one `Date read` line and one for the rest; a parked item that is not on the list is said at the save. |
| D9 polish | Partly | Fixed: hyphen gaps in headings, "at 8:" (now "at 8:00:"), the count three times on log pages (the figure is gone), "Five small actions" over fewer than five, empty label rows on a phone, "Log an ask" and "Registra una petición" in the finders. Not done: the audit's cost line has no label, "$5,251" has no rounding note, and Harv course names stay initials (by design in the cards). |
| Page wording | Fixed | The lower section is "My next action" on Frog, Audit, Reframe, Ask List and Harv pages, and the if-then sentence is on the page once where the top shows it. Reframe: four rows, with "The outcome I want". |
| Headline | Fixed | Up to 125 characters with no note; over 95 the page's own style sets it one size down (`HEAD_CSS`), and the shared builder's line about 95 is not passed on. |
| Money warning | Fixed | "Sales tax notice", "1099", "payroll", "invoice", "quarterly filing" raise nothing. A deduction, a write-off, paying less tax, back taxes and where to invest still do. |
| Guide card | Partly | Done: "I have 20 minutes for my year plan" in place of 15 (the old phrase still starts the tool), and "Event mode" / "Modo evento" is the first of the card's other phrases. Not done: the phrase the main button copies is still "Plan my year". The connector suite holds that phrase to `connector/skydive.html` line for line, and that file may not change in this work. The change was made, failed that one check, and was taken back. |
| Docs | Fixed | Consent and the finder distress line are off the open lists; the two placeholders are out of `USER-GUIDE.md`; `EVENT-NOTE.md` asks for one timed run on a phone. Counts and version brought up to date. |
| `Your App.html` | Written | One page for the owner, no outside asset. |

**Print sheets, Letter and A4 (Chromium PDFs, before and after).** ask-list-plumber 2 and 2; audit-studio 2 and 2; frog-estimate 1 and 1; harv-habit-bakery 1 and 1; harv-jars-bakery 2 and 2; harv-negotiation-lease 2 before, 1 now; reframe-late-review 1 and 1; the four short plans 1 and 1; the four full plans (two with every part filled) 2 and 2. The Ask List, the Audit and the jars page run about a fifth of a sheet over one sheet at 10.5 points, so their second sheet is mostly empty; no small adjustment brings them to one. Nothing needed the shared page kit. Screenshots: `reports/shots/print-before-*.png` and `print-after-*.png` for all 13, `headline-125-at-1280.png` and `headline-125-at-375.png`, and the six `year-plan-*-print.png` files made again.

**Word table.** Round 11 added about 75 words (how a deadline is read, `by_when`, the early check-in). The full plan in Spanish is held to 10,350 (was 10,300); the ceilings for finish later in Spanish and the two pasted-block paths rose by 20 to 30 words; the full plan with a Business File is held to 10,900 (was 10,850), because that path reads 10,893 words in the studio build, where a few names are longer. For the same reason the habit visit is held to 7,410 (was 7,400) and the finish later in Spanish ceiling is 12,180. No other row moved.

**Decided differently, and why.**
1. The scripts version went to 1.6, because shared scripts changed and the suite refuses a changed script under an old version.
2. The early check-in is refused only when the log is empty. A log with days in it already refused it (`FIX date`), and that is unchanged.
3. The count on a log page is in the headline and in the picture beside the days due. The "Days done" figure was the third, so it went.
4. `buildroom-os/references/roadmap.md` still lists "I have 15 minutes for my year plan". That file is outside the mentor tools, so it was not changed; the phrase still works.
5. "I owe taxes" raises no warning now; "back taxes" and "tax lien" do. The file holding the screen is at its size limit.
6. Two script files sat at the 100,000 byte limit, so the Spanish source lines and the tally reader live in `mentor_more.py`.

**Tests.** New: `qa12_checks.py` (24 checks) and the list `mentor12` in `fixtures/finder.json`. Changed where the rule changed: the log page figure (`harv_checks.py`, `qa5_checks.py`, `qa7_checks.py`, `yp_checks.py`, `run_tests.py`), the section name and the Reframe rows (`bt_checks.py`, `harv_checks.py`, `run_tests.py`), the print rule UX-13 (`qa7_checks.py`), four rows of `paths_checks.py`, and the examples' `page.json` and version.

**How verified.** After the last file change, with `python3 -B`, one heavy suite at a time. Counts are in the commit's hand-back.

**Deferred.** No live model and no real member has run any of this. No native speaker has read the Spanish. Sheet counts are Chromium PDFs, not paper. Load on the live connector is unmeasured. The owner does one timed run on a phone before the event.

## 2027-01-02. "Event mode" is the main phrase on the My Year Plan card

**Job.** The one item round 11 left open: make "Event mode" the phrase the main button on the My Year Plan guide card copies. This job was allowed to edit `connector/skydive.html` for that phrase.

**What was built.**

- `connector/guide.html`: the card's main phrase is "Event mode" (Spanish "Modo evento"), which starts the short version. "Plan my year" ("Planea mi año") is now the first of the card's other phrases and still starts the full plan. The card's text is unchanged.
- `connector/skydive.html`: the My Year Plan part gives "Event mode" as the phrase to type, so the two pages agree line for line. Its time for the short version now reads "20 to 25 minutes" (was "about 20 minutes"), and it names "Plan my year" as the phrase for the full plan.
- `tests/mentors/qa12_checks.py`: the guide card check now holds the new order in both languages, the Skydive phrase and the Skydive time. The finder fixtures needed no change: "Event mode", "Modo evento", "Plan my year" and "planear mi año" were already held to My Year Plan.
- Docs: `docs/EVENT-NOTE.md`, `docs/FUTURE.md` (rows 12 and 13) and `Your App.html` no longer say this is unfinished.

**How verified.** After the last file change, with `python3 -B`. Counts are in the commit's hand-back.

**Deferred.** The release row in `rollout/releases/README.md` still says "about 20 minutes" (outside this job; `FUTURE.md` row 13). `RELEASE-DECISION.md` is the reviewer's record of what it saw and is left as written. No live model and no real member has run any of this.

## 2027-01-02. Fix round 12: the second release review (`RELEASE-DECISION-2.md`)

**Job.** Items 1 to 8 of the ranked list in `RELEASE-DECISION-2.md`. Item 9 (Spanish tool names on the guide page) is left as an owner decision, row 20 of `docs/FUTURE.md`.

**What was built.**

1. **Spanish runs finish (blocker).** The page printed each card's source line in Spanish and the credit check compared it with the English line, so a Spanish run of Frog of the Day, the Reframe or a Harv Eker lesson stopped with `FIX credit` and made no page. The check in `mentor_text.py` now accepts the English line or the Spanish line `source_es` gives, and still refuses a missing or reworded one. Six Spanish worked examples were added, each made by the real commands (`es_checks.py --write`): `frog-es-contabilidad`, `audit-es-floreria`, `reframe-es-taller`, `ask-list-es-estetica`, `harv-jars-es-jardineria`, `harv-habit-es-jardineria`. All are made-up businesses and say so.
2. **A defect the new test found.** The Harv Eker lesson "Get unstuck" could not be saved in either language: its `obstacle` question has two parts (task and when) and the shape check read it as one line of text. `mentor_guard.py` now treats `obstacle` as text only where it has no parts.
3. **The short plan on one sheet (blocker).** A goal over 95 characters is set in 20 point type in a short plan, and the band, the two-panel card and the sections give back a little padding (`HEAD_CSS` in `mentor_guard.py`). No type goes under 10.5 points. A 130-character goal prints on one sheet in English and in Spanish, at Letter and at A4.
4. **Reframe rows.** "Then, and next" holds three rows in order: my response then, the outcome I got, the outcome I want. The "My next action" row is gone from the table. The action is still the headline and has its own section. `finish.md` says the same.
5. **One headline number.** The page builder's "Under 95" line is no longer printed for a mentor page. The only note about length is the one at `page-json`, which says 125.
6. **`Your App.html`.** The Spanish sentence is true now and says what was tested. Checks count, scripts version, round, and the printing claim were corrected: it named thirteen example pages, and now says what was printed and what was looked at in this round. A card lists what changed after the second review, and the to-do list names the Spanish tool names decision.
7. **Frog, "Handed off".** A time read as a day prints as a date with its clock time ("Thursday, January 7 at 3:00"), not "today at 3:00". The words the person typed are kept in the run file.
8. **Docs.** The seven "[Screenshot: ...]" lines are out of `docs/SOP.md`. The consent sentence is out of the pre-merge checklist in `docs/ADMIN-GUIDE.md`.
9. **Jars figure.** When the person called the month typical, normal or average, the figure is labeled "A typical month" ("Un mes típico"), not "My monthly income".

**Decided differently, and why.**
1. The scripts version went to 1.7, because shared scripts changed and the suite refuses a changed script under an old version.
2. `mentor_text.py` sat 14 bytes under the 100,000 byte limit after the credit fix, so a few words were cut from its comments. The Spanish line still comes from `mentor_more.py`.
3. The every-kind test uses the worked example where one exists. Nine Harv Eker lessons have none, so they run on stand-in answers for one made-up yard care business, in both languages, and so does the negotiation lesson in Spanish (19 of the 36 runs). Those runs prove the path reaches a page. They are not worked examples and are not saved.
4. On the Spanish Frog page the handed-off time no longer also prints as a leftover answer under an English title.
5. The Spanish Reframe example was shortened by a few words so it sits inside the one-sheet measure. It printed on one sheet before and after.
6. No word limit or download budget in `paths_checks.py` was raised.

**Tests.** New: `tests/mentors/es_checks.py`, called from `qa10_checks.py` (7 checks: every kind to a finished page in English and Spanish, 36 runs; the check-in pages and the Ask List tally page in both languages; the six Spanish examples still match what the commands make and credit in Spanish; the credit check; the Reframe rows; the Frog date; the jars label). In `qa8_checks.py`: the 130-character short plan on one sheet in both languages and both paper sizes, and the single headline number. Changed where the rule changed: the Reframe rows (`run_tests.py`, `qa12_checks.py`), the edition words in Spanish (`qa8_checks.py`), the version in the examples and `fixtures/scripts.sha256`. The suite has 849 checks (was 840).

**How verified.** After the last file change, with `python3 -B`, one heavy suite at a time. Counts are in the commit's hand-back. All 44 pages (every kind, both languages, the log and tally pages, and the two 130-character plans) were printed to PDF at Letter and A4 and their sheets counted: each is one or two sheets, none has type under 10.5 points. Seven were looked at as pictures: both 130-character plans, the Spanish Frog, Reframe, Six Jars and Ask List pages, and the English Get unstuck page.

**Deferred.** Item 9 is the owner's (row 20 of `docs/FUTURE.md`). No live model and no real member has run any of this. No native speaker has read the Spanish, and that includes the six new examples and the stand-in answers. Sheet counts are Chromium PDFs, not paper. Load on the live connector is unmeasured.

## 2027-01-02. Fix round 13: the third release review (`RELEASE-DECISION-3.md`), which approved the build

**Job.** The four new defects of `RELEASE-DECISION-3.md` and the smaller things it lists that belong to the build. The review approved the release and did not hold it for these.

**What was built.**

1. **Spanish labels (defect 1).** The Spanish Audit page printed "Where the freed time or money goes" in English. A page prints an answer its layout has no place for under its own question, and the questions had no Spanish label. Every row of all four tools now has one (117 rows: `ES` tables in the Brian Tracy and Jack Canfield `mentor_defs.py`, more rows in the Harv Eker one, `es` on every row of My Year Plan). The Audit page also has a section of its own for the freed time of an item that is not on the stop-doing list (a renegotiated one), with the item's name beside each sentence: "Adónde va lo liberado". The Spanish Audit example (`audit-es-floreria`) now has a renegotiated item.
2. **One day at the top of the Audit page (defect 2).** The headline names the day of the action the owner chose to come first, not the earliest first step (`mentor_more.py`).
3. **The Reframe's sort on a phone (defect 3).** Up to 700 wide the table "What I can act on, and what I cannot change" is set as two lists, each under its own label (`SORT_CSS` in `mentor_guard.py`, added to the page by `mentor_run.py page`). It is a screen style of the mentor tools' own. The shared page kit was not edited. Desktop and print are as they were.
4. **Printed names find their tool (defect 4).** The Spanish Audit is "Auditoría base cero" on the pages too, the name the guide card already had. The lesson names a Harv Eker page prints after "Next" find Harv Eker Methods when they are the whole need ("Repaso semanal de mi dinero", "Get unstuck", "Build my offer", "Market my offer", "Design a workshop or training" and their Spanish forms): one anchored rule in `tests/mentors/finder_rules.py`, written into `connector/guide.html`. No other tool's phrase moved.
5. **The sheets note.** A Spanish Reframe has its own figure in the measure (`"reframe es"` in `FITS`). 36 Spanish Reframe pages were printed at Letter and A4 for it (two made-up owners, narrow and wide words added) and are in `fixtures/sheets.json`. The reviewer's page (2,259 wide, one sheet) is under the figure (2,411) and raises no note.
6. **Docs.** `EVENT-NOTE.md` numbers its open decisions 1 to 10. `Your App.html`, `README.md` and the docs carry the new checks count, scripts version 1.8, the third review and what this round changed. The sentence about Spanish in `Your App.html` now says what is true. `RELEASE-DECISION.md` gives its screenshots by file name, not by a path on the build machine.

**Decided differently, and why.**
1. The review suggested the heading "A dónde va el tiempo o el dinero que se libera". The heading is shorter, "Adónde va lo liberado", because the Spanish Frog path reads `spanish-questions.md` and the long form put it two words over its limit (three in the studio build). The two lines in that file that named the tool "La auditoría desde cero" now say "Auditoría base cero", one word shorter each. No word limit was raised.
2. The sort style is not part of `PRINT_CSS`: a check holds that style to print only. It is a second piece added beside it.
3. The sheets measure for a Spanish Reframe warns about 8 of the 36 measured pages that fit on one sheet, and misses none that went over. The check that held false warnings to full plans now allows those too, and says so.
4. Scripts version 1.8, because shared scripts changed.
5. The review also suggested the same phone layout for the year plan's "Last year" table. It was not in this job and is listed in `docs/FUTURE.md` with two other small things the review saw.

**Tests.** Four new checks in `tests/mentors/es_checks.py` (R3-1 to R3-4): every row has a Spanish label and no English heading is on any of the 18 Spanish pages the suite makes, with the renegotiated item under its Spanish heading; the Audit headline and the line under it name the chosen day, in English and Spanish; the sort style is screen only, finds the table by its label in both languages and is in both made pages; every name printed after "Next" (31 names in 32 next lines, `names13` in `fixtures/finder.json`) finds its own tool first in the connector's finder and on the guide page in both languages. Changed: the sheets check (`qa11_checks.py`), the Audit name (`qa12_checks.py`), the version in the examples and `fixtures/scripts.sha256`. The suite has 853 checks (was 849).

**How verified.** After the last file change, with `python3 -B`, one suite at a time. Counts are in the hand-back. The Reframe page was made through the real commands in English and Spanish and photographed at 375 and 1280 wide; both were looked at. Its Letter and A4 PDFs have the same text as before the change and the English Letter sheet renders the same picture. The reviewer's own two Audit runs were laid out again: one day in the first two lines, and the Spanish heading with the item's name. The Spanish Audit example prints on two sheets at Letter and A4.

**Deferred.** The phone layout of the "Last year" table, the "Done / Not done" label and the bar lengths on the log page (`docs/FUTURE.md`). The phone layout needs a browser that knows `:has`; an older one shows the table as before. No live model and no real member has run any of this. No native speaker has read the Spanish, and that includes the 117 labels.
