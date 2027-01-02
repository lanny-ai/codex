# Developer Guide: the mentor tools

For a developer who will change the code or the instruction files. Read `ARCHITECTURE.md` first. Paths are relative to the repository root. State described: the scripts at the version `VERSION` names in `buildroom/shared/mentors/mentor_text.py`.

## Ground rules

1. **One source.** Shared scripts, `mentor-rules.md`, `spanish.md` and the lesson cards live in `buildroom/shared/mentors/`. Never edit the copies inside a skill. The sync refuses an edited copy:
   ```
   ERROR .../skills/buildroom-year-plan/scripts/mentor_log.py was edited in the skill. Move the change into shared/mentors/mentor_log.py, then run this again.
   ```
2. **Standard library only.** No new dependency, no network call, in any script or test.
3. **The member's words never go on a command line.** They go in a file.
4. **Every script answers in the house style:** plain lines, `FIX label:`, `LOOK label:`, one `NEXT:` line, exit 1 on a FIX, exit 2 when the command or a file cannot be read. No traceback.
5. **Writes are whole-file**, through a temporary file, and refuse links. Use the helpers in `mentor_guard.py`.
6. **Do not edit** `buildroom/connector/server.py`, `buildroom/shared/look/` (the shared page builder), Command Day or Idea Lab. They were out of bounds for this work, and other tools depend on them.
7. **Size limits the suite holds:** every test file under 100,000 bytes (`run_tests.py` is 99,974, so new checks go in new files), and every file a set-up downloads under 290,000 bytes (`show_page.py` is 280,423). `mentor_text.py` is 98,994 bytes, which is why newer helpers live in `mentor_more.py` and `mentor_guard.py`.
8. **Wording rules** for anything a person reads: plain American English, short sentences, no dash as punctuation, no exclamation marks, no promise of a result, no words in a teacher's voice, no phone number but 988. `mentor_text.py check FILE` enforces most of it.
9. **A second brand is built from these files.** The instruction files say "the owner" or "the person". `python3 build-brand.py --check` must end with `no leaks`.
10. **No git command that changes anything, no merge, no deploy**, without the owner's explicit word.

## Where things are

| You want to change | Edit | Then |
|---|---|---|
| A shared script | `buildroom/shared/mentors/mentor_*.py` | Raise `VERSION`, sync, store the hash (see below) |
| A tool's fields, question order or card list | `buildroom/skills/<skill>/scripts/mentor_defs.py` | Update the question table in the method file to match, word for word |
| What the guide says on one path | That path's file in `buildroom/skills/<skill>/references/` | Text check, word-count table |
| A rule all four tools share | `buildroom/shared/mentors/mentor-rules.md` (and the short copy of it in each `SKILL.md`, which a test holds) | Sync |
| A lesson card | `buildroom/shared/mentors/cards/<mentor>.md` | Card check, sync |
| Which card file holds which cards | `CARD_FILES` in `buildroom/shared/mentors/sync_mentors.py` | Sync |
| A fixed Spanish sentence | `buildroom/shared/mentors/spanish.md`, or the tool's own Spanish file | Sync, text check, word-count table |
| A guide card or a finder rule | `buildroom/connector/guide.html` (the four cards, `NEEDS`, `NOT_FOR`) | Mentor suite and connector suite |
| The step list for usage reports | `buildroom/connector/usage.py` | It must match every `### Phase N` heading in the skill's `SKILL.md` |

## Try it end to end

This script was run as written, from an empty scratch folder, and it finished with a page and a check-in. It does not depend on the day you run it. Set `SK` to the skill folder in your checkout first.

```
# Run from an empty scratch folder. SK is the skill folder in your checkout.
SK=${SK:?set SK to buildroom/skills/buildroom-year-plan}
D=$(date +%F)
M="python3 $SK/scripts/mentor_run.py"; L="python3 $SK/scripts/mentor_log.py"
Y=$($M year --date $D)
R=Mentors/year-plan/plan-$Y.json; W=Mentors/year-plan/words
$M start --dir Mentors/year-plan --tool year-plan --date $D --pass event
sv(){ printf '%s' "$1" > $W/answer.json; $M save --run $R --answers-file $W/answer.json; }
sv '{"business": "Cedar Street Plumbing"}'
sv '{"wins": ["Hired a second plumber in May."]}'
$M reading --run $R --reading clear --date $D
sv '{"qualities": "Patience and straight talk."}'
sv '{"expression": "Teaching new homeowners what to watch for, and fixing it right the first time."}'
sv '{"breakthrough": "I will have two trucks working and $40,000 a month in sales by the end of the year."}'
sv '{"obstacle": "I do not trust anyone else to quote."}'
sv '{"next_action": {"do": "Post the job ad for a lead plumber.", "by": "tomorrow at 7:00", "done_when": "The ad is live and I have the link."}}'
sv '{"if_then": "If it is tomorrow at 7:00 and my coffee is poured, then I will post the job ad for a lead plumber."}'
sv '{"best_hours": "6:30 to 8:30, before the phones start."}'
sv '{"review_slot": "Sunday at 7 in the evening, at the kitchen table."}'
sv '{"purpose": "I use my patience and straight talk to teach new homeowners what to watch for and fix it right the first time."}'
$M reading --run $R --reading clear --date $D
cat > $W/protected.json <<'J'
{"goal": "no, because it is a hiring and sales goal for their own shop",
 "first_step": "no, because posting a job ad is an ordinary business step",
 "if_then": "no, because it only says when the ad is posted",
 "fields": {"business": "no, because it is the name of the shop",
  "done_when": "no, because it says when the ad counts as posted",
  "wins": "no, because it is a past hire, not a decision",
  "qualities": "no, because they are personal qualities",
  "expression": "no, because it is how they work with customers",
  "obstacle": "no, because it is about quoting jobs",
  "best_hours": "no, because it is a time of day",
  "review_slot": "no, because it is a day and time",
  "purpose": "no, because it is a purpose sentence"}}
J
$M draft-review --run $R --date $D --protected-file $W/protected.json
sv '{"reviewed": true}'
$M check --run $R
$M page-json --run $R --out Mentors/year-plan/page-plan-$Y.json
$M page --run $R --page Mentors/year-plan/page-plan-$Y.json --out "Mentors/year-plan/My Year Plan $Y.html"
$L init --dir Mentors/year-plan --practice year-plan --start $D
printf '{"note": "Posted the ad early. It is live.", "next": "Call back the first two people who answer the ad.", "protected": "no, because it is about a job ad and call backs"}' > $W/day.json
$L checkin --dir Mentors/year-plan --practice year-plan --date $D --status done --reading clear --words-file $W/day.json
$L status --dir Mentors/year-plan --practice year-plan
```

Lines to look for in the output:

```
Started My Year Plan: Mentors/year-plan/plan-2027.json
Date read: "tomorrow at 7:00" is Saturday, January 2, 2027. Say that date back to the person with its weekday, and show it that way on the page.
Recorded on 2027-01-01: you went through your draft against these 7 lines. This is your own review, written down. It is not proof.
0 to fix, 0 to look at.
Page made: Mentors/year-plan/My Year Plan 2027.html
Days done: 1.
```

In a real session the log starts on the day of the first step. The script above starts it today only so that the check-in can be shown.

To try a pasted block, save it to a file and run:

```
python3 $SK/scripts/mentor_run.py import --dir Mentors/year-plan --block-file Mentors/year-plan/words/block.txt --date $(date +%F)
```

It printed `Brought in 11 answers from the block into Mentors/year-plan/plan-2027.json` and a `Date read:` line for each date. Then `finish --run Mentors/year-plan/plan-2027.json` printed `This plan is now the full pass. Every answer from the short pass was kept.` and the 14 parts left to ask.

## The run file

One JSON file for each run. Keys worth knowing:

| Key | Holds |
|---|---|
| `version` | The layout number (3 today). A newer layout than the scripts know gets a warning. |
| `scripts` | The scripts version that wrote it (the `VERSION` of that day). |
| `tool`, `pass`, `date`, `year`, `lang` | What was started. |
| `fields`, `ask`, `ask_event`, `credits` | Copied from `mentor_defs.py` at `start`, so a run keeps the card versions it was taught from. |
| `answers`, `skipped`, `assumed`, `unresolved` | What the person said. |
| `dates` | The person's words for a date, and the date the script read. |
| `safety` | The guide's last reading and the save count it was made at. A later save makes it stale. |
| `protected_review`, `draft_review`, `reviewed` | The recorded gates. Any changed answer clears them. |

## The tests

```
cd buildroom
python3 tests/mentors/run_tests.py
```

Result here: `849/849 checks passed`. It took between 3 minutes 50 seconds and 5 minutes 19 seconds in four runs on a shared machine when it had 768 checks; the goal allows four minutes. With 840 checks one run on the same machine took about nine minutes while other suites ran beside it. The owner ruled in round 11 that the suite's run time is not an acceptance criterion. It has not been timed on a quiet machine. `qa8_checks.py`, and `qa9_checks.py` with `qa10_checks.py`, `qa11_checks.py` and `qa12_checks.py`, each run in a thread of their own beside the file that calls them (`kit.beside`).

| File | What it checks |
|---|---|
| `run_tests.py` | The shared kit, and it calls the files below. It owns the counter. |
| `bt_checks.py`, `harv_checks.py`, `yp_checks.py` | Brian Tracy, Harv Eker, My Year Plan. Jack Canfield's checks are in `run_tests.py`. |
| `qa2_checks.py` to `qa11_checks.py` | One or more checks for each defect the test passes found. `qa10_checks.py` calls `qa11_checks.py` in the same way. `qa9_checks.py` calls `qa10_checks.py` and hands it the finder results it already has. |
| `reg_checks.py` | Registration: the tools are listed, the finder leads plain needs to the right tool. |
| `paths_checks.py` | Word limits for each path, description lengths, download sizes, the script hash. |
| `clock.py` | Runs one script with the clock set to another day. For tests only. |
| `print_sheets.js`, `finder_page.js` | Printed sheet counts and the guide page search. They need Node and Playwright. |
| `finder_rules.py` | Builds the four tools' finder rules and the no-tool rule from word families. With no argument it checks that `guide.html` holds them; `--write` writes them. |
| `es_checks.py` | Drives every kind of tool to a finished page through the real commands, in English and in Spanish, with the check-in and tally pages after. `--write` makes the six Spanish examples again from their answers. |
| `examples/` | Nineteen worked runs on made-up businesses, each with `run.json` and `page.json`. Six are Spanish runs of Frog of the Day, the Audit, the Reframe, the Ask List, the Six Jars lesson and the 30-day habit. |
| `seeds/` | Bad cards, bad text and safety lines the checkers must refuse, with a made-up mentor. |
| `fixtures/` | Hashes and indexes. No source words. |

Related suites to run when you touch registration: `python3 tests/connector/run_tests.py` (619/619 here, 52 seconds) and `python3 tests/studio/run_tests.py --quick` (43/43 here).

When a change to a script changes what an example run looks like, rebuild the examples through the skill's own scripts. For My Year Plan: `python3 tests/mentors/yp_checks.py --write skills/buildroom-year-plan` drives each example's `transcript.json` and rewrites its `run.json`. That command was not run for this page.

`make_fixtures.py` rebuilds two fixtures from private research notes that are not in the repository. You cannot run it without them, and you do not need to unless a source note changes.

## Changing a script: the version rule

A member's saved scripts are replaced only when the version changes. So:

1. Edit the script in `buildroom/shared/mentors/`.
2. Raise `VERSION` in `buildroom/shared/mentors/mentor_text.py`.
3. Change the number after `Scripts version:` (written in bold) to the same number in all four `SKILL.md` files.
4. `python3 shared/mentors/sync_mentors.py`
5. `python3 -B tests/mentors/paths_checks.py --write`. It prints `Stored the hash of the shared scripts for version N.` with your new number.
6. Run the suite.

The suite fails if a shared script changed and the version did not.

## Adding or changing a question

1. In the skill's `mentor_defs.py`, add the field (key, label, whether it is needed, its cards) and put its key in the `ask` order.
2. In the method file, add the row to the question table: number, key, question, example answer, cards. One question mark, one thing asked.
3. If the step teaches, it must cite a card that exists. If it is the tool's own structure, write `Cards: none` and say so to the person.
4. Update the stated count of questions and the honest time everywhere the path states it. A test compares stated counts with the example transcripts.
5. Run the word-count table. Several paths have fewer than 10 words to spare.

## The safety design, for anyone tempted to "improve" the patterns

The word patterns in `mentor_text.py` and `mentor_guard.py` are a second look. They were fitted to the testers' own lines and score poorly on fresh wording. Do not treat a higher pattern score as safety. The gate is the guide's recorded reading, its recorded answers on protected decisions, and its recorded draft review. Those three have not been observed with a live model. Any change here should come with a live test plan, not only new patterns.

## Things that will surprise you

- `start` keeps a run that is already open. It does not make a second one, and it does not change the pass of an open run.
- A date one day ahead of the clock is accepted everywhere, for time zones.
- `save` can print `Saved.` and a FIX line together and exit 1. The answer is kept and the FIX must be settled before the next question.
- `list` does not show a run closed at a stop, or a run with no answers.
- A check-in that carries words needs `--reading` (the sample command `mentor_log.py init` prints has `--reading clear`) and an answer of the guide's in the words file. Words a log page cannot print (a phone number, an exclamation mark, a long dash) are asked about at the check-in, and nothing is written down.
- `draft-review` asks for every filled answer by name. For a row under `mine` the honest answer is "yes, because ...", and it is accepted there and nowhere else.
- A log page takes its name from the finished plan beside the log. `mentor_log.py page-json` has no option for a name, and it makes no page file until a plan of that practice is finished.
- `page` can print one `LOOK sheets` line when a page is likely to print on more sheets than its kind is meant to. The page is made all the same. It is an estimate from the width of the words (`WIDE` and `FITS` in `mentor_more.py`, measured against 128 printed pages in `tests/mentors/fixtures/sheets.json`), and it warns too often rather than too seldom.
- `jars` rounds each jar to a whole dollar by largest remainder, so amounts differ by a dollar from a plain rounding.
- `build-skills.sh` and `sync-look.py` print a `SyntaxWarning` from line 432 of `sync-look.py`. It is older than this work.
