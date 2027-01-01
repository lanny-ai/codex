# Brian Tracy Methods: after the last question

Read this after the last question of Frog of the Day or the Zero-Based Audit, with `references/mentor-rules.md`. The rules in `SKILL.md` hold in full.

## Review and yes

1. Read every answer once more for what the owner means, and record your reading again (`mentor_run.py reading`). `check` prints `FIX reading` when an answer was saved after your last reading.
2. Write the whole draft in words. The next action is what, a day with its date, and how the owner will know it is done. For Frog of the Day it is the one task, today, at the start of the block. For the audit it is the answers to questions 8 to 10. The if-then line is the one they approved; an audit with no first step has none. Label anything assumed with the word "assumed". Name any gap or contradiction and let the owner resolve it.
3. Review your own draft, line by line, against the draft review list in `references/mentor-rules.md`: no promise of a result, no income or health claim, no advice on a marriage, a named person, law, tax, medicine or investing, no blame, no number the owner did not give, no words put in a mentor's mouth, no sentence that would fit any business. Repair what fails, then record it: `mentor_run.py draft-review --run <run file> --date YYYY-MM-DD`. It is your own review, written down. It is not proof.
4. Show the draft. Ask: "What here is wrong or does not sound like you?" Fix it. Then ask for a plain yes. The yes means they read the draft. It is not proof of anything.
5. Save the yes on its own, `{"reviewed": true}`. The run refuses it until your reading and your draft review are both recorded. Then run `mentor_run.py check --run <run file>` and repair every FIX line with the owner. An answer that changes after the yes clears the yes and the draft review: read, review and show the draft again.

The file for step 3 holds one answer for each line, each starting with no or yes and a short reason: `{"first_step": "no, because it is a call to a customer", "if_then": "no, because ...", "steps": ["no, because ..."]}`. Every other answer that is filled in gets one answer too, under `fields`, all of its lines together: `"fields": {"tasks": "no, because ...", "...": "..."}`. `draft-review` names any you left out. Give the file as `--protected-file`. A yes is refused: take that line out, keep it under `mine` only if the owner wants it kept (`{"mine": [{"words": "...", "talk_to": "..."}]}`, on the page under "Mine to decide, in my own time"), and ask for another. A line the word patterns stop passes once your "no, because" is recorded.

## Page, hand-off, Business File offer

1. Where the tool `buildroom_report` is available, call it first, as the protocol says, with the event and the step id this session ended at. The event is `handed-off` when the owner takes the task to Command Day. Labels and numbers only.
2. **Make the page.** Read `references/page-guide.md`. Write the page file beside the run, inside `Mentors/brian-tracy/`, named for the run (`page-frog-2027-01-07.json`), as `references/frog-of-the-day.md` or `references/zero-based-audit.md` lays it out. Then make the page with one command, and only with it: `mentor_run.py page --run <run file> --page <page file> --out "Mentors/brian-tracy/<page name>"`. It runs the run check and the page text check, and only then the page builder. You never run `show_page.py` yourself: it is general and knows nothing about runs or stops. Repair every FIX line. A line the checker calls generic is rebuilt from the owner's answers. Nothing goes on the page that no question asked for. The checkers read for patterns and have known gaps: your own review in Phase 4 comes first.
3. **The credit.** Under "Where this comes from", print each card's `Source` line once, word for word (`mentor_run.py credits --run <run file>`), and the sentences that say which parts are this tool's own structure.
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
4. Show the draft. Anything you assumed is labeled "assumed". Ask: "What here is wrong or does not sound like you?" Fix what they name. Then ask for a plain yes.
5. Save the yes on its own, `{"reviewed": true}`. The run refuses it until your reading and your draft review are recorded. Then run `python3 <skill>/scripts/mentor_run.py check --run <run file>`. It prints `FIX pick` when the one task is not one of the A tasks, `FIX sort` when the sort does not hold the list, and `FIX blank` when the task, its payoff, the start or end of the block, or the answer to question 7 is missing and was not skipped.

An answer that changes after the yes clears the yes and the draft review. Record your reading, review the draft and show it again.

### The page

Read `references/page-guide.md`. Write the page file in the person's own folder, beside the run, named for the run: `Mentors/brian-tracy/page-frog-2027-01-07.json`. Nothing of theirs is written outside `Mentors/`. Then make the page with one command, and only with it:

```
python3 <skill>/scripts/mentor_run.py page --run <run file> --page Mentors/brian-tracy/page-frog-2027-01-07.json --out "Mentors/brian-tracy/Frog of the Day.html"
```

It runs the run check, then the page text check against the run, and only then the page builder. If either prints a FIX line, no page is made. You never run `show_page.py` yourself: it is general and knows nothing about runs or stops.

If a page from an earlier day is there, add its date to its name first ("Frog of the Day 2027-01-06.html"), so it is kept.

| Part of the page | What goes in it |
|---|---|
| `tool` | Frog of the Day |
| `headline` | The task and its time, in their words, in fewer than 95 characters. Cut words to fit. Never add one. "8:30 to 9:45, I write the estimate for Mrs. Alvarez's kitchen." |
| `lede` | The payoff, in their words |
| `figures` | "On my plate" (how many tasks they listed), "A tasks" (how many they sorted under A), and "Days done" from `mentor_log.py status` once one day is done. Before the first done day, leave "Days done" off. Never show a zero. |
| `picture` | `shift`, with `"before": "How long it took last time"` and `"after": "The time I am keeping for it"`, one row and no `about`. `before` is their answer 4, with their number. `after` is the block, with what guards it if they said. If answer 4 was skipped, the labels are "Why this one" and "When": `before` is the payoff and `after` is the block. |
| `table` section | "My sort, A to E": columns "Task" and "Letter", one row for every task they listed, in the order A, B, C, D, E. The one task is the first row, and its letter reads "A, first". The other letters read "A must do", "B should do", "C nice to do", "D hand off" and "E drop". Every task is there, however long the list. Nothing is added to a row: no note and no order that no question asked for. |
| `moves` section | "Handed off": one row for each row of `handed` (do, who, by). Leave `why` out: no question asks for it. Leave the section out when nothing was handed off. |
| `text` section | "My if-then line": the line as they approved it, then "Done when" and their words, then "What may get in the way:" and their words |
| `text` section | "Where this comes from": each card's `Source` line once (`mentor_run.py credits --run <run file>` prints them), then this sentence: "My own clearest hours, the honest size from last time and the if-then line are this tool's own structure." It names only the parts this page shows: when the size was skipped, leave "the honest size from last time" out of it. Nothing else. |
| `foot` | The next tool that fits, and the program where the idea is taught in full: Brian Tracy's One-Day MBA audio program |

The picture and the sort, from the made-up business:

```json
{"block": "shift", "before": "How long it took last time", "after": "The time I am keeping for it",
 "rows": [{"before": "The last kitchen estimate took 70 minutes.", "after": "8:30 to 9:45, phone in the truck"}]}
{"block": "table", "title": "My sort, A to E", "columns": ["Task", "Letter"], "rows": [
  ["Write the estimate for Mrs. Alvarez's kitchen", "A, first"], ["Run payroll", "A must do"],
  ["Lunch with Ray from the lumber yard", "B should do"], ["Order tile for the Pruitt bathroom", "D hand off"],
  ["Fix the photo on the website home page", "E drop"]]}
```

These blocks print only what is in them. The page kit's board and checklist add lines of their own (a caption under the board, a count of boxes ticked), so a mentor page does not use them.

Every line on the page is theirs: their tasks, their payoff, their number, their hours. The text checker refuses a dollar amount or a length of time that is not in their answers (`FIX number`), and a line that could be on anyone's page (`FIX generic`, or `LOOK generic` for a line that is mostly not their words). A part the person skipped is left out. Nothing goes on the page that no question asked for.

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
4. Show the draft. Anything you assumed is labeled "assumed". Ask: "What here is wrong or does not sound like you?" Fix what they name. Then ask for a plain yes.
5. Save the yes on its own, `{"reviewed": true}`. The run refuses it until your reading and your draft review are recorded. Then run `python3 <skill>/scripts/mentor_run.py check --run <run file>`.

An answer that changes after the yes clears the yes and the draft review. Record your reading, review the draft and show it again.

The run is complete with any mix of answers: all yes, all undecided, every item protected, or a list of first steps.

### The page

Read `references/page-guide.md`. Write the page file in the person's own folder, beside the run, named for the run: `Mentors/brian-tracy/page-audit-2027-01-08.json`. Nothing of theirs is written outside `Mentors/`. Then make the page with one command, and only with it:

```
python3 <skill>/scripts/mentor_run.py page --run <run file> --page Mentors/brian-tracy/page-audit-2027-01-08.json --out "Mentors/brian-tracy/Zero-Based Audit.html"
```

It runs the run check, then the page text check against the run, and only then the page builder. If either prints a FIX line, no page is made. You never run `show_page.py` yourself: it is general and knows nothing about runs or stops.

If a page from an earlier audit is there, add its date to its name first ("Zero-Based Audit 2026-10-02.html"), so it is kept.

| Part of the page | What goes in it |
|---|---|
| `tool` | Zero-Based Audit |
| `headline` | Their own counts, and the first date when there is one, in fewer than 95 characters. "Two things I would not start again today. The first one ends Monday, January 11." With nothing to do, name the things themselves: "The Tuesday class, the kiln plan and the Friday run: I would start all three again." The page check refuses a headline that holds none of their own words. |
| `lede` | The next action, in their words |
| `figures` | At most four, counts of their own answers: "Looked at" (the items worked), then "Would start again", "Would not" and "Undecided" for the ordinary items. An item on trial is counted by its answer. A protected item is counted under "Looked at" only: its answer is shown in its own section and nowhere else. Leave out a figure that would be zero. |
| `picture` | `shift`, with `"before": "What I looked at"` and `"after": "Where I stand today"`. One row for each item worked, in the order of answer 1, with no `about`. `before` is the item. `after` is, for a yes, "Yes. I would start it again."; for a no or a trial, their decision in their own sentence (`words`); for undecided, "Undecided."; for a protected item, only "Mine to decide, in my own time." If their sentence is longer than 260 characters, ask them for the short form of it. Do not cut it yourself. |
| `text` section | "My stop-doing list": one line for each no they chose to stop, hand off or shrink, written "- **The item.** Stop." and then where the freed time or money goes, in their words. Leave the section out when there is none. A protected item is never on it. |
| `text` section | "On trial": for each trial, the item, the minimum result, the date and the agreed action, in their words. Leave the section out when there is no trial. |
| `moves` section | "First steps out": one row for each first step (`do`, `why`, `by`), the earliest first. `why` is what staying costs, in their words, as answer 4 gave it. Leave `why` out when that question was skipped. Leave `who` out unless the person named someone. Leave the section out when there is no first step. |
| `text` section | "Mine to decide, in my own time": for each protected item, "**The item.**" and their own answer in their words, then a line "Who I can talk to:" and the `talk_to` words as the run holds them. No cost, no step, no date. Leave the section out when there is no such item. |
| `text` section | "Parked for another sitting": the parked items by name, one line each. Leave the section out when nothing was parked. |
| `text` section | "My if-then line": the line as they approved it, then "Done when" and their words, then "What may get in the way:" and their words. With nothing to do, the section is "What comes next": the next action with its day, then "Done when" and their words. |
| `text` section | "Where this comes from": each card's `Source` line once (`mentor_run.py credits --run <run file>` prints them), then one sentence that names only the parts this page shows, such as: "The choices for a no, the cost of staying, the trial and the if-then line are this tool's own structure." and, last, as written: "This page records your decisions. It is not legal, financial or relationship advice." |
| `foot` | The next tool that fits, and the program where the idea is taught in full: Brian Tracy's One-Day MBA audio program |

The page check holds two things on every audit page: the sentence "This page records your decisions. It is not legal, financial or relationship advice." (`FIX not-advice`), and, for every protected item, the item with who to talk to (`FIX talk-to`). It holds a protected item to the picture and its own quiet section, whatever any section is titled: its words in any other section, or beside a verdict, a choice, a step or a date anywhere on the page, are refused (`FIX protected`), and a figure that counts its answer is refused (`FIX number`). The run check refuses a next action that is a step out of a protected item (`FIX protected`), and a list of items that is not a list of short lines, each item once (`FIX items`, `FIX twice`, `FIX long`).

What the page never holds: a sentence that tells the reader what they should do about a person, a marriage or money; a cost they did not give; a date they did not choose. A decision appears only in their own words. A part the person skipped is left out, and nothing goes on the page that no question asked for.

In Spanish, the page says the answers and the choices in Spanish (sí, no, sin decidir; parar, delegar, reducir, renegociar, a prueba, sin decidir), the quiet section is "Mío para decidir, a mi tiempo", and the last sentence is "Esta página registra tus decisiones. No es asesoría legal, financiera ni de pareja." The run file keeps the English codes.

### After the page

- The next tool: Frog of the Day, to give the first step out its own hour. SOP Creator or Hiring Kit for a "hand off". Cash Check for an expense.
- The deeper program, named once and without a price: the strategy questions behind this audit are taught in full in Brian Tracy's One-Day MBA audio program.
- He treats this as a question to keep asking, not a one-time review. Offer to run it again in three months, on the date of any trial, and for the parked items whenever they like.
