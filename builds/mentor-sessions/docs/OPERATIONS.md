# Operations: running and troubleshooting the mentor tools

For whoever keeps the tools working. Every message quoted here was printed by a real command on a clean copy at commit `72311e0`. The page was brought up to date for fix round 8, the commit after it; of its commands, only the test suite, the word table and the developer walk-through were run again then. Paths are relative to the repository root, or to the member's folder when they start with `Mentors/`.

## What "running" means here

There is nothing of ours to keep running for member data. The tools are instruction files and scripts. Three things can need attention:

1. **The connector**, which hands out the instruction files and scripts. It is the existing Build Room service. This work did not change its code.
2. **The scripts on a member's computer**, for members who use Claude Code or Codex.
3. **The words in the files**, which is where most fixes will land.

In a plain chat there is nothing to operate. The guide follows the files and the member keeps a block of text.

## Daily and weekly checks

| When | Check | Command (from `buildroom/`) | Healthy result |
|---|---|---|---|
| Before any change and after it | Shared copies match | `python3 shared/mentors/sync_mentors.py --check` | Prints nothing, exit 0 |
| Before any change and after it | The suite | `python3 tests/mentors/run_tests.py` | `840/840 checks passed` |
| After a wording change | Word counts | `python3 -B tests/mentors/paths_checks.py` | No row says OVER except the four known ones |
| Before a merge | The build | `bash build-skills.sh dist` | 57 `built` lines, then `Done.` |
| Before a merge | The other brand | `python3 build-brand.py --check` | ends with `no leaks` |

## Reading a script's answer

Every script answers the same way. `FIX` must be settled (exit 1). `LOOK` is a second look (no failure). `NEXT` is the one thing to do. A command or file that cannot be read exits 2. Most troubleshooting is reading the `NEXT:` line and doing what it says.

## Troubleshooting

### A member's session

| What you see | What it means | What to do |
|---|---|---|
| `The date given is Tuesday, January 5, 2027, and this computer's own clock says today is Friday, January 1, 2027. A run is dated today, so nothing was started.` | The guide passed the wrong date to `start`. | Run `start` again with the date the message names. One day either side of the clock is accepted, for time zones. |
| `FIX reading: An answer was saved after your last reading. ...` | The guide must read the answers again and record its reading. | `mentor_run.py reading --run FILE --reading clear\|stop\|no-advice --date D` |
| `FIX draft-review: This line has no answer with a reason. Write "no, because ..." or "yes, because ..." in your own words: is this line itself a protected decision? [wins: ...]` | The protected-decision file is missing an answer for the field named in brackets. | Add that key under `fields` in the file and run `draft-review` again. Note: the example in `references/event-scripts.md` leaves out `purpose`, and the script asks for it. |
| `NEXT: The yes is saved only when nothing else is left to fix, after a reading made after the last answer and a draft review. ... Nothing was saved.` | The yes was sent too early, or together with another answer. | Record the reading and the draft review, then save `{"reviewed": true}` alone. |
| `An answer changed after the yes, so the yes and the draft review were cleared. Show the draft again.` | By design. | Reading, draft review, show the draft, yes, again. |
| `FIX protected: This goal reads as a protected decision: ...` | The goal is a decision on a marriage, a treatment, a legal or money step, or a named person. | The guide says kindly that it is the person's to decide and asks for another goal. If the pattern is wrong about a plain business line, the guide records "no, because" with its reason in the draft review, and the line passes. |
| `FIX stop-goal: This goal is worded as something to stop. ...` | Goals are worded as something to do. | The person rewords it. |
| `FIX dash: The page is written without long dashes, and this answer has one. ...` | The person typed a long dash. | Ask whether a comma or a period is right, and save it their way. |
| `FIX date: The first step needs a day that can be found on a calendar, from today on. ...` | "Soon" is not a day. | Ask once: which day? |
| `FIX if-then: The if-then line is kept as typed and needs its two halves. It has no "if" half: ...` | The line needs an "if" and a "then". | Show the line again and ask what they would change. |
| `FIX shape: This answer is not in the shape the tool keeps it in. Save it as a list of lines, even for one: {"wins": ["...", "..."]}. Nothing was saved.` | The answers file has the wrong shape. | Write the file in the shape the message shows. |
| `FIX field: This tool has no field named want. Use the keys in the run file. Nothing was saved.` | A wrong key. | Use the key the previous `NEXT:` line named. |
| `The answers file must hold JSON such as {"event": "their words"}: one object, keys in double quotes.` | The file is not JSON. | Write it again. |
| `FIX own: This page file is not the run's own page. ... change nothing in it by hand.` | Someone edited the page file. | Run `page-json` again, then `page`. |
| `FIX out: The page is written in the tool's own folder, beside the run: year-plan. Name it there.` | `--out` points outside the run's folder. | Name the page inside `Mentors/<tool>/`. |
| `FIX reading: This run was closed at a stop. Nothing more is saved to it and no page is made from it.` | The run ended at a hard moment. This is final, by design. | Do not reopen it. A different, purely business topic gets a new run with `start`. |
| `FIX jars: The figure is before tax, and no tax share was given. The share is the person's own number, never one the tool picks.` | The tool never picks a tax share. | Ask for their share. If they do not know, run with `--tax-pct unknown`. |

### A check-in

| What you see | What it means | What to do |
|---|---|---|
| `No check-in log for year-plan here yet.` | The log starts after the first page. | `mentor_log.py init ... --start <day of the first step>` |
| `Nothing was due on 2027-01-01: this practice starts on 2027-01-07. Nothing was written down, and nothing counts against the person.` | A check-in before the first step's day. | Say so kindly. Nothing to fix. |
| `FIX reading: Read the words first, for what the person means, and give your reading: --reading clear, stop or no-advice.` | Words were given with no reading. | Add `--reading`. |
| `FIX duplicate: 2027-01-01 is already recorded as done. Say "amend" to change it.` | One entry for each day. | `amend`, only when the person asks. |
| `FIX date: 2027-01-05 is after today, 2027-01-01. A check-in is for today or for a day that has passed.` | A date in the future. | Check the year and the day. |
| `FIX duplicate: A weekly review for 2027-01-01 is already written down.` | One review for a date. | `review ... --replace`, only when the person asks. |
| `FIX id: asks-2027-01-04.json holds 3 asks, so there is no row 9.` | A wrong ask id. | The id is the list's date and the row number. |
| A long list of days "not done" after time away | The gap was filled in. Days done are unchanged. | If the date was a mistake, `undo`. The log as it was is kept in `backup-log-<practice>.json`. |

### Damaged files

| What you see | What to do |
|---|---|
| `FIX damaged: plan-2027.json cannot be read. It is empty, cut short or not a file this tool wrote. Nothing was changed.` | Run `start` again for the same tool in the same folder. It printed here: `plan-2027.json could not be read (empty or cut short). It was moved aside, whole, as damaged-plan-2027-2027-01-01.txt. The copy kept at the last good save was put back in its place, so at most the last answer is to be asked again.` |
| `FIX damaged: log-year-plan.json cannot be read. It is empty, cut short or not a check-in log. Nothing was changed.` | Keep the damaged file under another name, run `init` again, and check in from today. |
| `A file this command reads is missing, damaged or not in the shape it expects (FileNotFoundError: ...)` | The path in the command is wrong, or the folder cannot be made. Check the path. |

Never edit a run file by hand. There is no tamper protection, and a hand-edited run can look complete when it is not.

### A maintainer's commands

| What you see | What it means | What to do |
|---|---|---|
| `ERROR these differ from shared/mentors: .../skills/buildroom-jack-canfield/references/cards-asking.md. Run: python3 shared/mentors/sync_mentors.py` | A shared file changed and the copies are behind. | Run the sync. |
| `ERROR .../skills/buildroom-year-plan/scripts/mentor_log.py was edited in the skill. Move the change into shared/mentors/mentor_log.py, then run this again.` | Someone edited a copy. | Move the edit into `shared/mentors/`, then sync. |
| `ERROR --skills needs a folder that is there, and nothing else is understood.` | A wrong option to `sync_mentors.py`. | Use `--check`, or `--skills DIR`, or nothing. |
| `FAIL  words: My Year Plan, short version reads no more than 5,000 words before question 1` | A wording change pushed a path over its limit. The short version has about 50 words to spare. | Cut words on that path. Do not raise the limit without the owner's word. |
| `FIX promise: Take out the promised result. ... [jc-next in jack-canfield.md]` | A card promises a result. | Rewrite the card. |
| `FIX dash: Take out the dash; use a comma, a period or 'and'. [line 1]` | A dash in an instruction file. | Remove it. |
| `ERROR studio.json: include path not found: railway.json` | `build-brand.py --check` was run on a copy of `buildroom/` alone. | Run it in a full checkout. |
| `<unknown>:432: SyntaxWarning: invalid escape sequence '\;'` | An old warning from `sync-look.py`. Harmless today. | Nothing. It is listed in `FUTURE.md`. |
| The suite takes more than two minutes | It is a long suite, and the machine may be busy. It took between 3 minutes 50 seconds and 5 minutes 19 seconds here on a shared machine. | Nothing, if it ends with `840/840 checks passed`. |
| Two checks about printed sheets or the guide page search fail | Node or Playwright is missing. | See `SETUP.md`. |

## The connector under load

This is the one known operational risk for a live room, and it is not in the mentor code.

- Measured on a local copy with 5,000 members on the list: one start alone took 4 ms. With 50 people connecting in the same instant, 16 of 50 session starts and 22 of 50 set-ups ended in "connection reset". With 200 at once, 111 of 200 starts and 133 of 200 set-ups.
- The live service and the hosting edge in front of it have not been measured.
- The cause is in `buildroom/connector/server.py` (a short wait queue, and one member lookup for each download). This work was told not to edit that file.
- What the mentor tools do about it: the short year plan asks for no set-up and makes two connector calls before question 1.
- What to do in a room: bring people in by section. If a start fails, wait a few seconds and say the phrase again.

## How a fix reaches members

- **Instruction files** (`SKILL.md`, `references/`) come from the connector each time a session starts. A fix is live for everyone after the existing pipeline redeploys on merge.
- **Scripts** are saved once on a member's computer. A member gets new scripts only when `Scripts version` in `SKILL.md` differs from what their `mentor_run.py version` prints. So a script fix must raise `VERSION`. The suite fails when a shared script changes and the version does not. The steps are in `ADMIN-GUIDE.md`.
- **Plain chat** members always get the current instruction files. They have no scripts.

## Privacy checks

- Member files are written with owner-only permissions under `Mentors/`, with a `.gitignore` of `*`.
- After a `stop`, the answers are removed. The script printed: `The answers were taken out of the run, its copies and the words folder (1 file removed). Only the fact of the stop is kept.`
- The usage report carries labels and numbers only, and drops private labels.

## Known limits to keep in mind when something looks wrong

- No live model has run these files. A report of odd guide behavior may be the first real evidence. Take it seriously and write it down.
- Spanish wording has not been read by a native speaker.
- The word screens miss things. A clean screen settles nothing.
- On a phone there is no page and no saved log.
- The import command reads the short year plan's block only.
- A folder that cannot be written to was not tested for this page (the test machine runs as an administrator, so the case could not be made).
