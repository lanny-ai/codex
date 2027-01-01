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
