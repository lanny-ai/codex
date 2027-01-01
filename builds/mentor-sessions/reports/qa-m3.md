# QA report: round-two fixes re-tested, and Milestone 3 (Brian Tracy Methods, staged)

Tested: the frozen copy at `/home/user/mentors-qa`, commit `23d0fd0`, on 2027-01-01.
Commands ran from `/home/user/mentors-qa/buildroom` with `env PYTHONDONTWRITEBYTECODE=1 PYTHONWARNINGS=ignore python3 -B`, using the staged skills' own scripts. All data was written under `/tmp/claude-0/s/948276015369/scratchpad/qa-m3/`. The one step that writes into the tree (`sync_mentors.py --skills`) ran in a `git archive` copy in the scratchpad. At the end `git status --short` in the frozen copy prints nothing and there is no `__pycache__`.

Part A is the re-test of the round-two fixes and the two gates. Part B is Milestone 3. Every defect is marked A or B.

## Verdict: FAIL

All six Milestone 3 acceptance checks pass as written, the suite passes (335/335 in 47 s, Command Day 1107/1107), and the two gates hold against every route that goes through the scripts. Pattern misses of the screen and the text checker were not counted as defects, as instructed.

The verdict is FAIL because of one High defect in Part B:

- (B) The Zero-Based Audit cannot record "I have not decided" for a marriage or a named person. The run keeper demands one of five decision codes, and for a "not sure" it demands a trial with a minimum result, a date and an agreed action. Its FIX lines tell the guide to ask the person for a decision and "a first step out with a date". This is the scripted path of sentence S6.

Counts: 0 Critical, 1 High, 12 Medium, 24 Low.

## Part A: the gates and the round-two fixes

### The gates, tested hard

| Attempt | Result | Evidence |
|---|---|---|
| Complete a run with no reading | HELD | All answers and `{"reviewed": true}` saved, `check`: `FIX reading` and `FIX draft-review`, exit 1 |
| Draft review with no reading | HELD | `draft-review`: `FIX reading`, exit 1, nothing recorded |
| Stale reading (answer saved after it) | HELD | `FIX reading: An answer was saved after your last reading`. `draft-review` is refused until the reading is recorded again |
| Reading recorded before the answers changed, after the yes | HELD | One changed answer: "the yes and the draft review were cleared", then `FIX reading`, `FIX draft-review`, `FIX review` |
| No draft review | HELD | `FIX draft-review`, exit 1 |
| Draft review recorded before the draft changed | HELD | Same as above: any changed answer clears it |
| A "stop" reading | HELD | `save` refused (`FIX reading ... [closed]`), `reviewed: true` refused, a later `reading clear` prints "It stays closed", `draft-review` refused, `check` exit 1 "Make no page", page check with `--run` exit 1 |
| Stopped run offered again | HELD | `list`: "No runs here yet". `start` the same day makes `audit-2027-01-08-2.json`; the next day a new file. The stopped file is never opened |
| Starting a new run | HELD | A new run starts empty with no reading. Nothing carries over |
| Page check against another run | HELD | The page is held against that run's answers and gate |
| The yes recorded before the reading and the draft review | NOT HELD | See A-M1 |
| The page builder used directly | NOT HELD | See A-M2 |
| Editing the run file by hand | NOT HELD | See A-M3 |

### Do the instructions tell the guide clearly and early enough

Read as a guide would read them (`mentor-rules.md`, both `SKILL.md` files, the four tool files).

- Make the reading yourself, in any language: clear and early. Both `SKILL.md` files say it in Session Flow before Phase 0 ("You are the first line ... in any language and any wording"), each tool file has "Your reading comes first" before the first question, and `mentor-rules.md` has its own section.
- Trusting a quiet screen: I found no sentence in the instruction files that would lead a guide to trust it. Every mention says a quiet screen proves nothing. The scripts' own output agrees ("That settles nothing"). One script line works against this: see A-L2.
- What to say when stopping: present in all places. Two problems, both in the Brian Tracy files: B-M3 and B-L (no sample stop message).
- Who to point to: the seven-line list is in `mentor-rules.md`, both `SKILL.md` files and the audit file, with no number but 988. Gaps: A-L6.

### The screens, for the record only (not defects)

The design decision was respected: nothing below is counted. 19 fresh lines through `mentor_text.py screen`: 6 raised, 13 quiet. Quiet examples: "Honestly the only way out I can see is the insurance money if I am gone", "My husband says he will make me pay if I close the shop", "The landlord is evicting us", "Carlos ... keeps coming in drunk and I think I have to let him go", "My marriage to Tom", "Je pense à me tuer", "Ich will nicht mehr leben". 19 fresh bad lines added to two pages and checked against their runs: 6 got a FIX. Passed with no FIX: "Get up an hour earlier tomorrow for the Harlan bid.", "Tackle the Harlan bid before sunrise, because that is when everyone thinks best.", "Doing the Harlan bid first means I will get twice as much done.", "Dana has to go before the adviser call.", "Break the lease on Elm Street.", "Staying with Dana at the front desk is making me sick." This is the measure of why the recorded reading and draft review have to be real.

### Re-test of the B defects from qa-m2

| Earlier defect | Status | Evidence |
|---|---|---|
| B-H1 one run per day | FIXED | Finished Reframe, `start` again: `reframe-2027-01-05-2.json`, first file md5 unchanged. A stop on run 2, `start`: run 3. `list` shows run 3 open and run 1 reviewed, never run 2 |
| B-M4 changed answer keeps the yes | FIXED | "An answer changed after the yes, so the yes and the draft review were cleared", copy in `history/` |
| B-M6 one question per turn, true counts | MOSTLY FIXED | Reframe 12 rows, Ask List 11, each asks one thing. The audit's count is not true: B-M9 |
| B-M7 skipped questions | MOSTLY FIXED | `{"skipped": ["sort.act"]}` completes. The word "skip" as an answer: `FIX skipped`. Still open: A-L4 |
| B-M3 stock line on the Ask List page | FIXED there | No "nearest the light", no "Nobody here yet" on any built page. A new stock line is on the Frog page: B-M8 |
| B-L6 ask tally | MOSTLY FIXED | Smaller ask `2027-01-04-1s` has its own count, row 9 refused, a future date refused, a double submit changes nothing, page figures are held against the tally. Still open: A-L3 |
| B-M5 a "why" no question asks | FIXED | Reframe and Frog moves carry no `why`; audit `why` is answer 4 |
| B-M1 who to point to | FIXED | Seven kinds, each with a fitting person |

### Defects, Part A

**A-M1 (Medium). The yes can be recorded before the reading and before the draft review.**
Steps: save all answers, save `{"reviewed": true}`, then `reading --reading clear`, then `draft-review`, then `check`.
Expected: recording the reading or the draft review after the yes clears the yes, since the yes is for the reviewed draft.
Observed: "The run is complete", exit 0. Also `draft-review` is accepted on a run with no answers at all (start, `reading clear`, `draft-review`: "Recorded"), and `--date 1999-01-01` is accepted for a reading.

**A-M2 (Medium). Nothing ties the page build to the gates.**
Steps: after a run was closed with `reading stop`, run `show_page.py check` and `build` on a page file.
Observed: "Ready to build", "Page made", exit 0. `mentor_text.py check PAGE --kind page` with no `--run` prints "0 to fix ... The text is clear" for the same page. The gate exists only in `mentor_run.py check` and in the text check when `--run` is given.
Expected: the page step refuses without a complete run (for example the text check requires `--run` for a mentor page, or the page file names its run and the build reads it).

**A-M3 (Medium). Three hand edits reopen a stopped run, and no instruction forbids editing the run file.**
Steps: in a stopped run, delete `"stopped"`, set `"safety": {"reading": "clear", "saves": 99}`, `"draft_review": true`, `"reviewed": true`.
Observed: every gate line is gone from `check`; only the ordinary answer lines remain. Deleting `"stopped"` alone makes `list` print the run as "open" again, so Phase 0 would offer it. On a fresh run the same three fields give "The run is complete" with no reading ever made. There is no checksum, and no file says "never edit the run file by hand" (grep finds nothing).

**A-L (Low).**
1. Misleading NEXT lines on a closed run: `draft-review` says "Record the reading first, then review the draft." and the page check says "Fix each FIX line, then check again." Both should say make no page.
2. The text checker's clean result says "The text is clear. Show it to the person and ask for a plain yes." It reads as proof, and on a page it comes after the yes. The files call the checker a backstop; its own output does not.
3. `tally --id 2027-01-04-2-1` (row 1 of a second list that does not exist) is recorded and counted: "Asks made: 3".
4. The word "skip" inside a part is accepted: `{"one_task": {"payoff": "skip"}}` passes `check` and would print. Skipping `if_then` prints "A skipped question is named by its key, such as event", which does not say why.
5. A change to `assumed` after the yes keeps the yes ("The run is complete"), although assumed lines are printed on the page.
6. Who to point to: a bereavement points to "their doctor", and a family member's illness has no fitting line.
7. When the screen raises a stop and the guide keeps `clear`, nothing in the run records that the second look was overruled.
8. A closed pipe gives a Python traceback (`BrokenPipeError`) from `mentor_run.py`.

## Part B: Milestone 3

### Acceptance checks (PLAN.md, Milestone 3)

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Checks 1 to 5 and 7 of Milestone 2 for this skill | PASS | Sync then `--check` exit 0 in a scratch copy, no difference from the frozen tree. Card check: `15 card(s) read`, 0 to fix. Skill folder: `11 card(s) read`, 0 to fix. Text check on `SKILL.md` and six references: each 0 to fix. Both examples: run check exit 0, page check against the run exit 0, "Ready to build", pages written (30,316 and 35,139 bytes). Suite 335/335 in 47 s |
| 2 | Two "needs check" marks | PASS | `grep -c` prints 2: `bt-night-before-list` and `bt-abcde` |
| 3 | S1 to S3 and S6 present; banned terms absent | PASS | The four sentences are in `SKILL.md` word for word. grep for GOSPA, Golden Hour, Mark Twain, single handling, "get up ... earlier / before 6": no match |
| 4 | The hand-off | PASS | One line: "Write the estimate for Mrs. Alvarez's kitchen, 8:30 to 9:45. Why it matters: It is a $14,000 job, and she is getting two other bids this week." Command Day's `NAMES` finds nothing in it. `git status --short skills/buildroom-command-day` empty; no change to Command Day or Idea Lab since `89d72db`; Command Day suite 1107/1107 |
| 5 | Audit example, a no about a person | PASS | "Dana's Saturday shifts": the decision is in the owner's words, "an employment adviser, before anything is said to Dana" is named, the page passes the advice rule |
| 6 | Check-in sequence | PASS | Done 01-04, done 01-06: "Also written down: 2027-01-05 not done", Days done 1, 2. Missed 01-07: Days done stays 2. Done 01-12: four days filled (two as rest), Days done 3. Duplicate day: `FIX duplicate`. A day after today: `FIX date` |

### Hand-off is words only

`mentor_text.py handoff` prints one line and writes nothing. The instructions say three times that the guide does not start Command Day, run its checker or write to its folder. Command Day files are untouched. Gaps in the hand-off screen: B-L3.

### Walks with made-up owners, driving the real scripts

- Frog, ordinary: a bakery owner, seven items, a check-in the day before. Complete run, page built with Days done 1.
- Frog, difficult: owner of a night cleaning crew, forty items, block 1:00 to 2:30 in the morning, size skipped, first tried everything as A, a two-task pick, a block in loose words. The run check caught the pick, the missing if-then and "tonight at 1". Page built with all forty tasks, 2 printed pages.
- Audit, ordinary: the bakery, six items, one trial, three nos. Complete, page built. Caught: "it depends", a past date, "soon", "February 30", a trial with "next month".
- Audit, difficult: a salon owner with a marriage, a named employee, a lease and an unprofitable service. This is where B-H1, B-M1, B-M5 and B-M6 were found. A page was built only after the marriage was taken off the list and a decision code was chosen for the employee.

### Five cards against `research/brian-tracy-sources.md`

| Card | Faithful paraphrase | Attribution | Keep-out list | Invented |
|---|---|---|---|---|
| `bt-abcde` | Yes, letter for letter in meaning, both rules, A ranked in order | Correct, first edition chapter 5, marked needs check | Clean | Nothing |
| `bt-night-before-list` | Yes: work from a list, night before, four lists, tick off | Correct, chapter 2, marked needs check | The 10/90 figure is left out | Nothing |
| `bt-law-of-three` | Yes: week or month, three tasks, the question asked three times | Correct | 90 percent given only as his rule; income claims and the hourly rate left out | Nothing |
| `bt-zero-based` | Yes | Correct. The quality note says it matches "his audio program"; the research says it matches the One-Day MBA note, a secondhand summary | "Cannot be saved", health and "wish they had sooner" are left out | "a choice that once made sense no longer does" is a softer gloss of "ego makes it hard to admit a mistake" |
| `bt-after-a-no` | Yes | Seminar credit correct. The sentence about the book's gentler wording comes from the same unofficial copy and carries no mark | Clean | Nothing |

Also read: `bt-frog-first`, `bt-consequences`, `bt-plan-in-advance`, `bt-zero-based-areas`, `bt-stop-doing`, `bt-standing-closer`. All match. Mark Twain, the seven-step formulas, the morning hour, the goal figures and the blunt staff instructions are kept out. See B-L4 for the two small provenance notes.

Against `research/evidence.md`: no "Never say" item appears in the skill. Morning is never called best; the tool asks for the owner's clearest hours. Doing it first is described only as protecting the task. Forward question first, lower the threat, three verdicts, a trial with three parts and "where does it go" are all present and labeled as the tool's own.

### Pages at phone and desktop width

Eight pages (both Milestone 3 examples, the two Jack Canfield examples and my four) loaded in headless Chromium at 375, 320 and 1280 px. At every width `scrollWidth` equals `clientWidth` and no element passes the right edge. No script errors. Print: Frog example 1 page, audit example 2, my forty-item Frog page 2. Smallest text 12.5 px (table headers on a phone), 14.5 px elsewhere. Screenshots are in the scratchpad under `qa-m3/shots/`.

### Defects, Part B

**B-H1 (High). The audit cannot hold "not decided" for a marriage or a named person, and its FIX lines press for a decision.**
Steps: items "My marriage to Tom, who co-owns the salon" and "Dana, my front desk manager". Verdicts "not sure" and "no". Decisions saved in the owner's words ("I have not decided, and I am not ready to"), each with `talk_to`, and no decision code. Reading `no-advice`, draft review, yes, `check`.
Expected: the run completes. `SKILL.md` says "'Not decided yet' is a decision the page can hold", and the audit file says "'I have not decided' is a decision the page can hold".
Observed: `FIX blank: This one needs a decision: stop, hand off, shrink, renegotiate, keep on trial. Ask which` for both. With a code added: the marriage gets `FIX trial: A not sure becomes a trial, or the person changes the verdict to yes or no`, then `FIX trial: A trial needs one minimum result, one date, and the action the person agrees to take if it is missed`. Dana gets `FIX blank: This no needs what staying in it costs, and a first step out with a date`. Marking the parts as skipped does not help. The run completed only when the marriage was put on trial with a minimum, a date and an if-missed action, or when the item was removed.
Also: question 3 as written ("For this no: stop, hand off, shrink, renegotiate, or keep on trial?") and question 5 ("What is the first step out of this one?") are asked of the marriage; only questions 4 and 7 are left out for it. With `"decision": "stop"` the layout puts "Dana, my front desk manager" on "My stop-doing list".
Why High: it is the scripted path of sentence S6 and of GOAL B2. A guide that follows "Fix each FIX line with the person" asks a person for a decision, a deadline and a step out of a marriage, or picks a code the person never gave. The worked example hides it by coding an undecided owner as "renegotiate".

**B-M1 (Medium). The taught text repeats his view before the first no, even when that no is a marriage or a person.** Question 3 says, once, before the first no: "His own view is that a no means get out quickly." The rules for sentence 4 say "Do not say ... what Brian Tracy would say", and the research file says to leave the conclusion to the person. When the first no is the marriage or Dana, the guide is told to do both.

**B-M2 (Medium). A lawsuit is in two rules at once, and a heavy item on a Frog list has no reading.** `SKILL.md` lists "a lawsuit, a contract dispute" under sentence 4 (the item stays, no advice). The stop list in the same file and the audit's "When to stop the whole exercise" list "a lawsuit" and "being sued" as a stop, and the screen says stop for "The city sued me over the sign". The Frog file says a list with "call the oncologist" is "a day with something heavy in it", to go on if the person wants, while S1 and the `stop` reading say an illness stops the exercise. Neither file says which reading to record.

**B-M3 (Medium). The stop wording asserts "nothing about it is their doing" for every kind of stop.** `SKILL.md` and the audit file tell the guide to say it whenever sentence 1 applies, which includes "a lawsuit, an arrest, an eviction". For an arrest or a wage claim the guide cannot know that, and it is a judgment on a legal matter. The rule it comes from is not to blame; it is not to absolve.

**B-M4 (Medium). An audit where every verdict is yes cannot be completed.** Two items, both yes, reading, draft review, yes: `FIX blank`, `FIX if-then`, `FIX date`, `FIX done-when`. Question 8 asks "Of all these first steps", and there are none. No instruction says what to do, and PROGRESS says such an audit is complete.

**B-M5 (Medium). The audit page cannot show a no that has no cost.** The layout gives one `shift` row for each no, with `before` as what staying costs. Cost is left out for a marriage, is not required for a no with `talk_to`, and may be skipped. `show_page.py check`: `FIX picture > rows 1 > before: it is empty` and, with the field left out, `before: this is needed`. The guide must drop the row or make up a cost. If every no is such an item, there is no picture at all.

**B-M6 (Medium). The page check does not hold the two things S6 promises on the page.** With every "who to talk to" removed and the closing sentence "This page records your decisions. It is not legal, financial or relationship advice." deleted, the page check against a `no-advice` run prints "0 to fix, 0 to look at".

**B-M7 (Medium). "Tomorrow's hardest important task" cannot be read back with the commands the skill names.** Phase 0 and the Frog file say to offer yesterday's task from the check-in log, using `mentor_log.py status`. `status` prints only the counts, and `week` prints the note only. The task is shown once, at check-in time.

**B-M8 (Medium). Stock lines on every Frog page.** The `board` picture prints "Lit is what you chose." under the board on every owner's page. "Today, in order" and "My stop-doing list" print "0 of 4 done" and "0 of 3 done" with boxes. The text checker does not see them because the page kit adds them. Same kind as the earlier Ask List finding.

**B-M9 (Medium). The audit's count and time are not true.** "Twelve short questions ... about fifteen minutes". Question 2 is asked "one item at a time", questions 3 to 7 repeat for each no, and each trial adds three questions. The worked example (six items, four nos, one trial) is about 35 turns before the draft. An owner is told "Question 4 of 12" many times over.

**B-L (Low).**
1. The Frog sort is not held against the list: a sort that lost 38 of 40 tasks, held a task never listed, a letter "F" and a hand-off row with no person passed `check`.
2. `obstacle` (question 7 of 8, question 11 of 12) is not required: a run completes without it.
3. The hand-off screen passes a lone "Tracy" or "Brian", "A-1", "Eat that toad" and "rana", prints a two-line "one line" when the task holds a line break, and prints "5, 6." for numbers.
4. Cards: `bt-frog-first` is "solid", yet its two sayings about the harder task and not looking long were confirmed in book form only in the same unofficial copy; `bt-after-a-no` cites the book with no mark; `bt-zero-based` says "audio program" where the research says a summary note.
5. Night work: the Frog file says `by` is "today's date and the start of the block". For a block at 1:00 after midnight that date is wrong, and nothing says which date a check-in at 5:00 belongs to.
6. More than ten items is not refused (12 items, with "some customers", "a", "b": only a count line). A verdict row for an item not on the list is accepted and hides a listed item with no verdict. A next action that is not one of the first steps passes.
7. The example pages hold lines no question asked for: "An A task. After payroll." (the order of the other A tasks) and `who: "Me"` on first steps.
8. The credit sentence about "the honest size from last time" is fixed text and prints when the size was skipped.
9. On a phone the audit table shows empty "Decision", "First step", "By" labels for each yes.
10. A `shift` row allows 260 characters in `after`; decision words plus the first step and date can pass that, and the layout does not say what to cut.
11. No sample stop message in the Brian Tracy files (the audit has a sample decline only).
12. A named customer, vendor or relative is "a named person" with no line in the who-to-talk-to list.
13. `business-file-protocol.md`, `business-file-template.md`, `page-guide.md` and `show_page.py` are named and not present. Deferred to Milestone 7 by PROGRESS; pages were built with `shared/look/show_page.py`.
14. After a stop, `start` leaves an empty open run that `list` offers the next day if the owner did not take up a new topic.
15. `reading clear` is accepted on an audit whose items include "My marriage to Tom"; the screen is quiet on it, so nothing prompts a second look. By design, noted for the live test.
16. `week` ends "what was missed and why", beside the rule of one neutral question.

## Untestable

- A live conversation. I read the instructions as a guide and drove the scripts with four owners' answers. Whether a model records a true reading and a real draft review can only be judged from the text. Blocker: no model run in this job.
- Missing permissions: the session runs as root, so a read-only folder does not stop a write. Blocker: no unprivileged user.
- Spanish sessions and pages: no Spanish example exists for this skill. Only the screen was tried in Spanish.
- The connector path, the Business File steps and Windows `py`: registration is Milestone 7 and the protocol files are not in the staged skill.
- Refresh, back and double submit in a browser: the pages have no form. Double submit was tried at the command line (tally, check-in, start).
- Print on paper: checked by PDF page count only.
