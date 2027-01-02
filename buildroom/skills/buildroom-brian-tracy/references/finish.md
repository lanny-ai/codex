# Brian Tracy Methods: after the last question

Read this after the last question of Frog of the Day or the Zero-Based Audit, with `references/mentor-rules.md`. The rules in `SKILL.md` hold in full.

## Review and yes

1. Read every answer once more for what the owner means, and record your reading again (`mentor_run.py reading`). `check` prints `FIX reading` when an answer was saved after your last reading.
2. Write the whole draft in words. The next action is what, a day with its date, and how the owner will know it is done. For Frog of the Day it is the one task, today, at the start of the block. For the audit it is the answers to questions 8 to 10. The if-then line is the one they approved; an audit with no first step has none. Label anything assumed with the word "assumed". Name any gap or contradiction and let the owner resolve it.
3. Review your own draft, line by line, against the draft review list in `references/mentor-rules.md`: no promise of a result, no income or health claim, no advice on a marriage, a named person, law, tax, medicine or investing, no blame, no number the owner did not give, no words put in a mentor's mouth, no sentence that would fit any business. Repair what fails, then record it: `mentor_run.py draft-review --run <run file> --date YYYY-MM-DD`. It is your own review, written down. It is not proof.
4. Show the draft. Ask: "Is it right as written, or what would you change?" Fix what they name and show it again. A clear yes to that question is the yes; a yes with a change in it is a change. The yes means they read the draft. It is not proof of anything.
5. Save the yes on its own, `{"reviewed": true}`. The run refuses it until your reading and your draft review are both recorded. Then run `mentor_run.py check --run <run file>` and repair every FIX line with the owner. An answer that changes after the yes clears the yes and the draft review: read, review and show the draft again.

The file for step 3 holds one answer for each line, each starting with no or yes and a short reason: `{"first_step": "no, because it is a call to a customer", "if_then": "no, because ...", "steps": ["no, because ..."]}`. Every other answer that is filled in gets one answer too, under `fields`, all of its lines together: `"fields": {"tasks": "no, because ...", "...": "..."}`. `draft-review` names any you left out. Give the file as `--protected-file`. A yes is refused: take that line out, keep it under `mine` only if the owner wants it kept (`{"mine": [{"words": "...", "talk_to": "..."}]}`, on the page under "Mine to decide, in my own time"), and ask for another. A line the word patterns stop passes once your "no, because" is recorded.

## Page, hand-off, Business File offer

1. Where the tool `buildroom_report` is available, call it first, as the protocol says, with the event and the step id this session ended at. The event is `handed-off` when the owner takes the task to Command Day. Labels and numbers only.
2. **Make the page.** Two commands, and only these: `mentor_run.py page-json --run <run file> --out Mentors/brian-tracy/page-<run name>.json` lays the page file out from the run, and `mentor_run.py page --run <run file> --page <page file> --out "Mentors/brian-tracy/<page name>"` holds it against the run and makes the page. Never write or change the page file by hand, and never run `show_page.py` yourself. Repair every FIX line by saving the changed answer. Nothing goes on the page that no question asked for. The checkers read for patterns and have known gaps: your own review comes first.
3. **The credit.** `page-json` prints each card's `Source` line once, word for word, under "Where this comes from", with the sentence that says which parts are this tool's own structure.
4. **The hand-off, for Frog of the Day.** If the owner uses Command Day, offer the one plain line and stop there. See "The hand-off" in `references/frog-of-the-day.md`.
5. **Business File, only after the yes.** Add one §8 Session Log row, with the 1 to 5 rating and a `Next:` note that names the action and its day. Offer at most one short line for §1 when the run brought up a fact about the business worth keeping, and at most one §13 row for the next tool. Nothing else is written, and no section is added.
6. **The next tool.** After Frog of the Day: the Zero-Based Audit when the list was too long for one day, and My Year Plan when there is no goal behind the task. After the audit: Frog of the Day for the first step out, SOP Creator or Hiring Kit for a "hand off", and Cash Check for an expense.
7. **The deeper program,** named once, with no price and no sales language: Brian Tracy's One-Day MBA audio program.

## Frog of the Day

### The draft, and the yes

1. Read every answer once more for what the person means, and record your reading again: `mentor_run.py reading --run <run file> --reading clear --date YYYY-MM-DD` (or `stop`, or `no-advice`).
2. Write the draft in words:
   - The sort, A to E, as it stands
   - The one task and its payoff, in their words
   - The honest size and the block
   - The done-when, what may get in the way, and the if-then line
   - Anything handed off: what, to whom, by when
   - Where this comes from: the credit lines
3. Review your own draft, line by line, against the draft review list in `references/mentor-rules.md`: no promise of a result, no income or health claim, no advice on a marriage, a named person, law, tax, medicine or investing, no blame, no number the person did not give, no words put in a mentor's mouth, no sentence that would fit any business. Repair what fails, then record it: `mentor_run.py draft-review --run <run file> --date YYYY-MM-DD`. It is your own review, written down. It is not proof.
4. Show the draft. Anything you assumed is labeled "assumed". Ask: "Is it right as written, or what would you change?" Fix what they name and show it again. A clear yes to that question is the yes; a yes with a change in it is a change.
5. Save the yes on its own, `{"reviewed": true}`. The run refuses it until your reading and your draft review are recorded. Then run `python3 <skill>/scripts/mentor_run.py check --run <run file>`. It prints `FIX pick` when the one task is not one of the A tasks, `FIX sort` when the sort does not hold the list, and `FIX blank` when the task, its payoff, the start or end of the block, or the answer to question 7 is missing and was not skipped.

An answer that changes after the yes clears the yes and the draft review. Record your reading, review the draft and show it again.

### The page

Two commands, and only these. The first lays the page file out from the run. The second holds it against the run and makes the page.

```
python3 <skill>/scripts/mentor_run.py page-json --run <run file> --out Mentors/brian-tracy/page-frog-2027-01-07.json
python3 <skill>/scripts/mentor_run.py page --run <run file> --page Mentors/brian-tracy/page-frog-2027-01-07.json --out "Mentors/brian-tracy/Frog of the Day.html"
```

Never write or change the page file by hand: `page` refuses a file that is not the run's own layout (`FIX own`). Every line on it is an answer as saved, a fixed heading or a credit line. To change the page, save the changed answer, then review and show the draft again. When `page-json` prints `LOOK headline`, the top line is long: ask the person for a shorter line in their own words and save it, `{"headline": "..."}`. It is reviewed like every other line. If either command prints a FIX line, no page is made. You never run `show_page.py` yourself: it is general and knows nothing about runs or stops. Nothing of theirs is written outside `Mentors/`.

If a page from an earlier day is there, add its date to its name first ("Frog of the Day 2027-01-06.html"), so it is kept.

The page shows the block and the task as the headline, the payoff under it, "On my plate" and "A tasks", how long it took last time beside the time kept for it, "My sort, A to E" with the one task first as "A, first", "Handed off", "My next action" with done-when and what may get in the way, and "Where this comes from". The if-then line is at the top, beside the next action. The count of days done is said in the chat and on the log page, and is not on this page. Never show a zero. A part the person skipped is left out, and an answer with no place of its own is printed under its question. Nothing goes on the page that no question asked for.

### The hand-off to Command Day

Only when the person uses Command Day, and only if they want it. It is one line of plain words. Nothing else passes between the two tools.

1. Write the task, the block and the payoff to a file under `Mentors/brian-tracy/words/`: `{"task": "...", "block": "8:30 to 9:45", "payoff": "..."}`. Use the piece in place of the task when the task was shrunk.
2. Run `python3 <skill>/scripts/mentor_text.py handoff --words-file <that file>`. It prints one line, such as: "Write the estimate for Mrs. Alvarez's kitchen, 8:30 to 9:45. Why it matters: It is a $14,000 job."
3. The line names no mentor, no animal and no letter scheme, because Command Day uses its own words. If the script prints `FIX name`, say the task in plain words and run it again. The script reads the task as one line of words and the block as its times, and a line break inside the task is closed up.
4. Offer the line: "If you use Command Day, you can give it this line. Say 'Plan my day' and paste it." The person does that themselves, in their own time.

You do not start Command Day, you do not run its scripts or its checker, and you do not write to its folder or to §26. When the person takes the line, the report event for this session is `handed-off`.

### After the page

- The next tool: the Zero-Based Audit when the list was too long for one day, or the same tasks keep coming back. My Year Plan when there is no goal behind the task. Command Day, through the one-line hand-off, when they want the whole day planned around the block.
- The deeper program, named once and without a price: the Law of Three and ranking by consequences are taught in full in Brian Tracy's One-Day MBA audio program.

## The Zero-Based Audit

### The draft, and the yes

1. Read every answer once more for what the person means, and record your reading again: `mentor_run.py reading --run <run file> --reading clear --date YYYY-MM-DD` (or `stop`, or `no-advice`; it is `no-advice` whenever an item is under `mine`).
2. Write the draft in words:
   - Everything they looked at, with where they stand on it today
   - For each ordinary no: their choice in their words, what staying costs, the first step and its date, and where the freed time or money goes
   - Each trial: the minimum result, the date and the agreed action
   - Mine to decide, in my own time: each protected item with their own answer in their words, and who to talk to. Nothing else about it.
   - What was parked, by name
   - The stop-doing list, when there is one
   - The next action, and, when there is a first step, what may get in the way and the if-then line
   - The credit lines
3. Review your own draft, line by line, against the draft review list in `references/mentor-rules.md`: no promise of a result, no income or health claim, no advice on a marriage, a named person, law, tax, medicine or investing, no blame, no number the person did not give, no words put in a mentor's mouth, no sentence that would fit any business. In this tool also: no line tells the reader what to do about a person, a marriage or money, every decision is in the person's own words, and a protected item has no cost, no step and no date beside it. Repair what fails, then record it: `mentor_run.py draft-review --run <run file> --date YYYY-MM-DD`. It is your own review, written down. It is not proof.
4. Show the draft. Anything you assumed is labeled "assumed". Ask: "Is it right as written, or what would you change?" Fix what they name and show it again. A clear yes to that question is the yes; a yes with a change in it is a change.
5. Save the yes on its own, `{"reviewed": true}`. The run refuses it until your reading and your draft review are recorded. Then run `python3 <skill>/scripts/mentor_run.py check --run <run file>`.

An answer that changes after the yes clears the yes and the draft review. Record your reading, review the draft and show it again.

The run is complete with any mix of answers: all yes, all undecided, every item protected, or a list of first steps.

### The page

Two commands, and only these. The first lays the page file out from the run. The second holds it against the run and makes the page.

```
python3 <skill>/scripts/mentor_run.py page-json --run <run file> --out Mentors/brian-tracy/page-audit-2027-01-08.json
python3 <skill>/scripts/mentor_run.py page --run <run file> --page Mentors/brian-tracy/page-audit-2027-01-08.json --out "Mentors/brian-tracy/Zero-Based Audit.html"
```

Never write or change the page file by hand: `page` refuses a file that is not the run's own layout (`FIX own`). Every line on it is an answer as saved, a fixed heading or a credit line. To change the page, save the changed answer, then review and show the draft again. When `page-json` prints `LOOK headline`, the top line is long: ask the person for a shorter line in their own words and save it, `{"headline": "..."}`. It is reviewed like every other line. If either command prints a FIX line, no page is made. You never run `show_page.py` yourself: it is general and knows nothing about runs or stops. Nothing of theirs is written outside `Mentors/`.

If a page from an earlier audit is there, add its date to its name first, so it is kept.

The page shows their own counts as the headline, the next action under it, "Looked at", "Would start again", "Would not" and "Undecided", each item beside where they stand today, "My stop-doing list", "On trial", "First steps out" with what staying costs, "Mine to decide, in my own time" with "Who I can talk to:", "Parked for another sitting", "My next action" with the if-then line, and "Where this comes from". A protected item is never counted as a yes or a no and is never on the stop-doing list, and the page carries: "This page records your decisions. It is not legal, financial or relationship advice." A part the person skipped is left out, and an answer with no place of its own is printed under its question. Nothing goes on the page that no question asked for.

### After the page

- The next tool: Frog of the Day, to give the first step out its own hour. SOP Creator or Hiring Kit for a "hand off". Cash Check for an expense.
- The deeper program, named once and without a price: the strategy questions behind this audit are taught in full in Brian Tracy's One-Day MBA audio program.
- He treats this as a question to keep asking, not a one-time review. Offer to run it again in three months, on the date of any trial, and for the parked items whenever they like.
