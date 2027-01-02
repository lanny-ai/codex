# Command reference: the mentor scripts

The mentor tools have no web API. This page is a short reference for the scripts. Every command here was run before it was written down.

`<skill>` is a skill folder, such as `buildroom/skills/buildroom-year-plan`. Each skill carries its own copy of the same scripts. Run commands from the folder that holds `Mentors/` (the member's Build Room folder, or a scratch folder). On Windows use `py` in place of `python3`.

## How every command answers

- Plain lines say what happened.
- `FIX label: ...` is something that must be settled. The command exits 1.
- `LOOK label: ...` is something to read again. It does not fail the command.
- `NEXT: ...` is the one thing to do next. The guide follows it.
- A command that cannot be understood, or a missing or damaged file, exits 2.
- Dates are written `2027-01-04`. A date must be today by the computer's clock, or one day either side of it, unless noted.
- The member's words always go in a file. They are never put on a command line.

## mentor_run.py: the run keeper

| Command | What it does |
|---|---|
| `version` | Prints the scripts version (`VERSION` in `mentor_text.py`). |
| `year --date D` | Prints the year a plan made on that date covers. December gives the next year. |
| `list --dir Mentors/<tool>` | Lists runs: open, reviewed, and short-pass plans with parts to finish. Stopped and empty runs are not listed. |
| `start --dir Mentors/<tool> --tool ID --date D [--pass full\|event] [--year Y] [--lang en\|es]` | Starts a run, or keeps the run that is already open. `--pass event` is the short year plan. |
| `save --run FILE --answers-file FILE` | Saves one answer from a JSON file. Prints `Date read:` for any date it read, and a `NEXT:` line naming the next question. |
| `reading --run FILE --reading clear\|stop\|no-advice --date D` | Records the guide's own reading. `stop` closes the run for good and removes the answers. |
| `draft-review --run FILE --date D --protected-file FILE` | Records the guide's self-review and its "no, because" answer for every filled line. |
| `check --run FILE` | Says what is still to fix. "0 to fix" means the run is complete. |
| `credits --run FILE [--full]` | Prints the source lines the page carries. `--full` prints each card's own line and version. |
| `jars --run FILE --gross yes\|no [--tax-pct N\|unknown] [--give 5\|10]` | Works out the six jars from the income answer in the run and saves the split. With `--income N` and no `--run` it only prints. |
| `page-json --run FILE --out FILE` | Lays the page file out from the run, in all four tools. A different top line is a saved answer, `{"headline": "..."}`, reviewed like any other line. |
| `page --run FILE --page FILE --out FILE.html` | Checks the run, refuses a page file that differs from the run's own layout (`FIX own`), checks the page text, then makes the page. `--out` must be inside the run's own folder. When the page is likely to print on more sheets than its kind is meant to (one for a short plan, a Frog, a Reframe or a habit; two for a full plan and the rest), it prints one `LOOK sheets` line with the sheets to expect and the longest answers, and makes the page all the same. The line is an estimate from how wide the words are (an M counts for more than an i), and it is set to warn too often rather than too seldom: it can name a page that still fits. |
| `page --own LOGFILE --page FILE --out FILE.html` | The same for a check-in log page. |
| `import --dir Mentors/year-plan --block-file FILE --date D [--lang es]` | Turns a pasted short-plan block into a saved run. |
| `finish --run FILE` | Turns a short year plan into the full plan and lists what is left to ask. |

Tool ids: `year-plan`; `frog`, `audit`; `reframe`, `asks`; `direction`, `focus`, `blueprint`, `jars`, `idea`, `offer`, `marketing`, `negotiation`, `workshop`, `leadership`, `weekly`, `habit`. Each skill's scripts know only that skill's ids.

Answer files hold one JSON object. Examples from the short year plan:

```
{"business": "Cedar Street Plumbing"}
{"wins": ["Hired a second plumber in May."]}
{"next_action": {"do": "Post the job ad.", "by": "Thursday, January 7 at 7:00", "done_when": "The ad is live."}}
{"if_then": "If it is Thursday, January 7 at 7:00 and my coffee is poured, then I will post the job ad."}
{"skipped": ["obstacle"]}
{"mine": [{"words": "Whether to ...", "talk_to": "my lawyer"}]}
{"reviewed": true}
```

The yes, `{"reviewed": true}`, is saved on its own, after a reading and a draft review.

A row under `mine` names the decision itself. A row that carries a day, a time or an if-then line is refused at the save (`FIX mine`), and so is a `talk_to` that holds a step, a day or a decision (`FIX talk-to`). Nothing is kept, and no recorded answer lets such a row through a check.

## mentor_log.py: the check-in log and the ask count

| Command | What it does |
|---|---|
| `init --dir DIR --practice P --start D [--rest sat,sun\|none] [--days 30]` | Starts a log. Run again with a new `--rest` to change the days off. `--days 30` is for the wealth habit. |
| `status --dir DIR --practice P` | Prints days done and the task named for the next day. |
| `checkin --dir DIR --practice P --date D --status done\|missed\|rest [--reason sick\|day-off\|away\|other] [--reading R] [--words-file F] [--confirm-gap]` | Records one day. With words, `--reading` is required. Days in between are filled in as not done, or as rest on an agreed day off. |
| `amend` (same options as `checkin`) | Changes a day that is already written down. Every day and every weekly review carries a mark (`sealed`) of the lines, the status and the recorded answer as the command wrote them. A day or a review changed or added by hand no longer fits its mark, and `page-json` and `page --own` refuse it with `FIX words` until it is written again with `amend` (every line of the day in the words file) or `review --replace`. A log written by scripts before version 1.5 has no marks: each of its days is amended once before its page is made. The top of the log (start, rest days, length, a carried count) carries no mark. |
| `undo --dir DIR --practice P` | Takes back the most recent check-in. A copy of the log is kept. |
| `week --dir DIR --practice P` | Prints the last seven days. |
| `review --dir DIR --practice P --date D --reading R --words-file F [--replace]` | Saves a weekly review. `--replace` writes one again. |
| `close --dir DIR --practice P` | Closes a log, such as the 30 days of the habit. |
| `tally --dir Mentors/jack-canfield --id RUNDATE-ROW --result asked\|yes\|no\|waiting --date D` | Logs one ask. Prints "Asks made: 1. Yes: 0. No: 1. Waiting: 0." |
| `page-json --dir DIR --practice P --out FILE [--lang es]` | Writes the log's page file. The name at its top is the finished plan's own: there is no option for a name, and no page file is written until a plan of that practice is finished. |

Practices: `year-plan`, `frog`, `habit`.

A words file for a check-in: `{"note": "...", "next": "...", "protected": "no, because ..."}`.

## mentor_text.py: text checks

| Command | What it does |
|---|---|
| `check FILE` | Reads an instruction file or a page for a dash, a promise, a claim, a teacher's voice and the like. |
| `screen --words-file F` | The safety word screen. A second look only. It always exits 0. |
| `handoff --words-file F` | Builds the one line Frog of the Day hands to Command Day. The file holds `{"task": "...", "block": "7:00 to 8:10"}`. |
| `version` | Prints the scripts version. |

## mentor_cards.py: lesson cards

| Command | What it does |
|---|---|
| `check [PATH ...]` | Checks a card file, or a skill folder and the steps that cite its cards. |
| `list` | Lists the cards the skill carries, with version and quality mark. |
| `show ID` | Prints one card. |

## Maintainer commands (run from `buildroom/`)

| Command | What it does |
|---|---|
| `python3 shared/mentors/sync_mentors.py` | Copies the shared scripts, rules and cards into the four skills. |
| `python3 shared/mentors/sync_mentors.py --check` | Changes nothing. Names each copy that differs and exits 1. |
| `python3 -B tests/mentors/paths_checks.py` | Prints the table of words read before question 1 on each path. |
| `python3 -B tests/mentors/paths_checks.py --write` | Stores the new hash of the shared scripts, after a script and `VERSION` both changed. |
| `python3 tests/mentors/run_tests.py` | The mentor test suite. |
| `bash build-skills.sh dist` | Syncs and builds all 57 skills. |

`mentor_guard.py` and `mentor_more.py` have no commands of their own, apart from `version` in `mentor_more.py`.
