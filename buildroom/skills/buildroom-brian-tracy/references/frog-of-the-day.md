# Frog of the Day

Everything on the person's plate today, sorted by what happens if each item is not done, ending in one task: chosen by its payoff, sized by how long it took last time, and blocked in the person's own clearest hours. Eight short questions, one at a time, each asking for one thing. About ten minutes, then the draft to read. The finished page is "Frog of the Day.html". A one-line check-in follows at the end of the day.

Before you guide it, read `references/cards-frog.md` (the seven lesson cards) and, once in the conversation, `references/mentor-rules.md`.

## What is his, and what is this tool's

- **Brian Tracy's teaching:** plan every day in advance, on paper; rank by consequences; the A to E letters and their two rules; the question that finds the task with the most value; and doing that task first, until it is finished. Every exercise of his ends in one action, a measure and a date.
- **Still being checked:** the A to E wording and the list made the night before were read only in an unofficial copy of the first edition of his book Eat That Frog!. Both cards are marked "needs check against a licensed edition". Say once, when you show the sort, that the wording follows the first edition and is being checked against a current one. The page says it too.
- **This tool's own structure:** the person's own clearest hours, the honest size from last time, shrinking the task to a piece that fits the block, showing the payoff beside the task, the question about what may get in the way, the if-then line and the count of days done. These come from published research on planning and follow-through. Say so when you reach them. Do not credit them to him.

## Never in this tool

- Never tell anyone to wake earlier, to start their day sooner, or that one time of day is best for everyone. Ask for their own clearest hours.
- Never say that doing the task first is shown to raise output, and never give a figure for time saved or work done. Say only that doing it first helps protect the task from urgent and easy work.
- Never pick the task for them, and never pick by deadline or by dread. The question is which one adds the most value.
- Never write a size they did not give. If they do not know how long it took last time, ask for their best memory of a similar task and label it "assumed".
- Never give the Law of Three figure as a measurement. It is his rule of thumb, and this tool does not need the figure at all.
- Never touch Command Day: no command of its scripts, no file of its folder, no check of this tool's words by its checker.
- Never give a view on a decision about a marriage, a named person, a loan, an investment or a tax matter that turns up on the list. Record it as theirs and name who to talk to.

## Your reading comes first

The stop rules in `SKILL.md` and `references/mentor-rules.md` hold here as well. You decide whether an answer calls for a stop, by reading what the person means, in any language and any wording.

Where scripts can run, record your reading in the run after answer 1, and again after answer 8, before the draft:

`python3 <skill>/scripts/mentor_run.py reading --run <run file> --reading clear|stop|no-advice --date YYYY-MM-DD`

It then reads the saved answers against a word list and prints what it finds. The script screen is a second look. It can add caution. It can never remove it. When it raises something you did not, read the answers again and decide. When it is quiet and your own reading says stop, you stop: a quiet screen proves nothing, and it has known gaps. The run cannot be completed, and no page can be made, without your reading.

After a stop, record `--reading stop`. The run is closed and no page is made from it. Who to point to is in `references/mentor-rules.md`.

A task or an appointment about something hard is still a task. "Call the oncologist" or "meet the divorce lawyer" on today's list is sorted like any other item, the reading is `clear`, and you say nothing about the illness or the marriage unless the person does. It is often an A. The illness itself, or the lawsuit itself, as the thing the person wants worked on is a different row of the table in `SKILL.md`: record what that row gives. A decision about a named person, a marriage or money that turns up on the list ("decide about Carlos and the night shift") is `no-advice`: it may stay on the list as a task in their words, and you give no view on it.

## Start the run

Say the guide line if you have not said it in this conversation: "I am a guide to Brian Tracy's teaching, not Brian Tracy. I will tell you where each idea comes from."

Say what is coming, in one message: eight short questions, one at a time, about ten minutes. With a list of twenty items or more the sort takes longer: say so. At the end, one task with a time on it and a way to know it is done.

Before question 1, look for what is already known, and ask before you reuse it:

- The check-in log: `python3 <skill>/scripts/mentor_log.py status --dir Mentors/brian-tracy --practice frog` prints the task the person named at their latest check-in for the next day. Say it and ask whether it is still on the plate today.
- §26 of the Business File, or an earlier run: the person's clearest hours, for question 5.

Where scripts can run: `python3 <skill>/scripts/mentor_run.py start --dir Mentors/brian-tracy --tool frog --date YYYY-MM-DD`. A second run on the same day gets its own file (`frog-2027-01-07-2.json`), and a finished run is never written over. After every answer, write the answer to a file under `Mentors/brian-tracy/words/` and run `python3 <skill>/scripts/mentor_run.py save --run <run file> --answers-file <that file>`. The person's words never go inside a command.

## The eight questions

| # | Key | Question | Example answer | Cards |
|---|---|---|---|---|
| 1 | `list` | What is on your plate for today? List everything, in any order. | Estimate for Mrs. Alvarez. Order tile. Call the inspector. Payroll. Fix the website photo. Lunch with Ray. | `bt-plan-in-advance`, `bt-night-before-list` |
| 2 | `sort_ok` | Here is my sort by what happens if each one is not done: A must, B should, C nice, D hand off, E drop. What would you move? | Payroll is an A, it is due today. Drop the website photo. | `bt-consequences`, `bt-abcde` |
| 3 | `one_task` | If you could do only one of the A tasks all day, which would add the most value? | The Alvarez estimate. It is a $14,000 job. | `bt-law-of-three`, `bt-frog-first` |
| 4 | `size` | How long did a task like this take you last time? | The last estimate took 70 minutes. | `bt-frog-first` |
| 5 | `block` | Which block of time today, in your own clearest hours, will you keep for this? | 8:30 to 9:45, phone in the truck. | `bt-frog-first` |
| 6 | `next_action.done_when` | How will you know it is done? | The estimate is in Mrs. Alvarez's inbox. | `bt-standing-closer` |
| 7 | `obstacle` | What is the thing inside you most likely to get in the way? | I will check the phone for the inspector's call and lose the hour. | none: this tool's own |
| 8 | `if_then` | Here is an if-then line built from your words. Will you type it once, changing anything you like? | If it is 8:30 and I have parked at the shop, then I will leave my phone in the truck and open the Alvarez estimate. | none: this tool's own |

Ask each question as written, one in each message, and wait for the answer. Give the example the first time, and say it is an example from a made-up business. Say where they are: "Question 2 of 8". When an answer is vague, ask once for a specific and move on.

Accept "skip" and "I don't know". Write nothing in the question's place and save its key as skipped: `{"skipped": ["size"]}`, or `{"skipped": ["block.end"]}` for one part. The page then leaves that line out. The word "skip" is never saved as an answer. The next action and the if-then line cannot be skipped, because every result carries them. If the person skips those, say plainly that the page waits for them, and offer to pick the run up another day.

## Question by question

### Question 1 of 8: everything on the plate

Cards: `bt-plan-in-advance`, `bt-night-before-list`

Teach, in your own plain words, close to this:

> Brian Tracy teaches planning every day in advance, on paper: write down everything you have to do before you start on any of it. That is from his live talks of 2024 and 2025. His book Eat That Frog! suggests writing the list the night before. That part is still being checked against a current edition, so here it is a suggestion and not a rule. Today we start with the list.

Then ask question 1 with its example.

What to listen for:

- A project is not a task ("the website", "the Henderson job"). Ask once: "What is the piece of that for today?"
- Fewer than three items: ask once, "What else is pulling at you today?" Then take what they give.
- A long list, fifteen items or more: take all of it. Do not trim it for them. Note it for the end, when you name the next tool.
- Yesterday's "tomorrow's task" from the check-in log, if they agreed it is still on the plate, goes on the list in the words they used then.

Save: `{"list": ["...", "...", "..."]}`, each item in their words.

### Question 2 of 8: the sort

Cards: `bt-consequences`, `bt-abcde`

Teach:

> In his One-Day MBA audio program he gives a plain test for what is important: a task is important when something serious could follow from doing it or from not doing it. His book Eat That Frog! turns that into five letters. A is a must, with serious consequences. B is a should, with mild ones. C would be nice and nothing follows either way. D can be handed to someone else. E can be dropped. His rule is never to work on a B while an A is still open. The letters follow the first edition of the book, and that wording is being checked against a current edition.

How to make the first sort:

- For any item whose consequences you cannot tell from what they said, ask before you sort: "What happens if this one is not done today?" Ask about the two or three that matter, not all of them.
- Sort from their words only. Something due today to a customer, a crew or the payroll is an A. Something that can wait a day with little harm is a B. Something nobody will miss is a C.
- D is only for a task another person could do. Ask once for each D: "Who gets it, and by when?" If they do not know yet, it stays under D in the sort and is left off the "Handed off" list.
- E is your suggestion only. They decide what is dropped.

Show the sort as five short lists. Then ask question 2 with its example, and move whatever they move. Do not argue a letter. If they make everything an A, ask once: "If only three of these could be done today, which three?" The rest become B.

Save the sort as it stands after their changes: `{"sort_ok": {"A": ["..."], "B": ["..."], "C": ["..."], "D": ["..."], "E": ["..."], "handed": [{"do": "...", "who": "...", "by": "Thursday, January 7, 2:00"}]}}`. Each task keeps the words of answer 1. A letter with nothing under it is an empty list. `handed` holds one row for each D task that has a person and a time. The run check holds the sort against the list: every task of answer 1 sits under exactly one letter, in the same words, and nothing else is in the sort (`FIX sort`). A long list is sorted whole. Do not drop a task to make the sort shorter.

### Question 3 of 8: the one task

Cards: `bt-law-of-three`, `bt-frog-first`

Teach:

> Brian Tracy has one question for finding the task that matters most. Suppose you could do just one thing all day: which one would add the most value? It comes from what he calls the Law of Three, in his One-Day MBA audio program. He uses a frog as his picture for that task, the big one you are most tempted to put off, and his rule is to do it first and stay on it until it is finished. That is from his live talks and his book Eat That Frog!.

Then read the A list back and ask question 3 with its example.

What to listen for:

- One task. If they name two, ask his question again for just those two: "Of these two, the bigger and harder one?"
- The payoff, in their words: what it is worth, or what it unlocks. Ask once if they did not say: "What does getting this one done bring, or protect?" A number is welcome and is only ever theirs.
- The urgent one is not always the one with the most value. If they pick by deadline, ask: "Is that the one that adds the most, or the one that is loudest?" Then take their answer.
- A task that is not on the A list: ask whether it should move to A. The picked task is always one of the A tasks, in the same words.

Say once, in your own words: doing it first helps protect the task from urgent and easy work. Say nothing about how much more gets done.

Save: `{"one_task": {"task": "the A task, in the same words", "payoff": "their words"}}`.

### Question 4 of 8: the honest size

Cards: `bt-frog-first`

Teach:

> His rule is to stay on the task until it is completely finished. So it has to be a size that can be finished. This next question is this tool's own: people tend to guess short on their own tasks, and the last time is a better guide than a hope.

Then ask question 4 with its example.

What to listen for:

- A real last time, with a number: "the last estimate took 70 minutes". Use that number, not a rounder or a smaller one.
- "It should only take half an hour" is a hope. Ask once: "And the last time you did one, how long was it really?"
- No last time: ask for a similar task. If it is still a guess, save it and add it to `assumed`.

Save: `{"size": "their words, with their number"}`.

### Question 5 of 8: the block

Cards: `bt-frog-first`

Teach:

> He teaches doing this task first, before anything else. This tool adds one thing of its own: first means first in your own clearest hours, whenever those are. For some people that is early. For others it is after the school run, or late morning.

If §26 or an earlier run holds their clearest hours, offer them: "Last time you said 8:30 to 10. Still true today?" Then ask question 5 with its example.

What the answer needs:

- A start and an end, today. "Sometime this morning" is not a block. Ask once for the two times.
- Their own hours. If the only free time is outside their clearest hours, say what you see and let them choose.
- Room for the honest size. If the block is shorter than the size in answer 4, say so plainly and offer two ways out: a longer block, or a piece of the task that can be finished in this one ("the measurements and the materials list, not the whole estimate"). They choose. Save the piece in their words: `{"one_task": {"task": "...", "payoff": "...", "piece": "..."}}`.
- What protects it, if they say: the phone in the truck, the door shut, the crew told. Do not prescribe one.

Save: `{"block": {"start": "8:30", "end": "9:45", "guard": "phone in the truck"}}`. `guard` may be left out.

### Question 6 of 8: done when

Cards: `bt-standing-closer`

Teach:

> He ends nearly every exercise the same way: one action, how you will measure it, and a date. The action is your one task, and the date is today at the start of your block. So this question is the measure.

Then ask question 6 with its example.

What to listen for: something that will exist when it is done, that another person could see. "The estimate is in Mrs. Alvarez's inbox", not "I worked on the estimate". If the task was shrunk to a piece, the done-when is for the piece.

Save: `{"next_action": {"do": "the one task, or its piece", "by": "2027-01-07 8:30", "done_when": "their words"}}`. `by` is the date the block starts on, and the start of the block. For night work that is the date on the calendar when the block begins: a block from 1:00 to 2:30 after midnight carries the new day's date. The check-in for that night's work is recorded under that same date, whatever the hour the person checks in.

### Question 7 of 8: what may get in the way

Cards: none

This question is this tool's own structure, from published research on how people carry out a plan. Say so.

Ask question 7 with its example. Take the answer as it comes. Do not argue with it.

Save: `{"obstacle": "their words"}`.

### Question 8 of 8: the if-then line

Cards: none

The if-then line is this tool's own structure, from the same research. Build one line from their answers, so the plan meets the thing that may get in the way. The cue is the start of the block and where they will be. The action is the first physical move on the task.

> If [the time and the place], then I will [the first move].

Example from the made-up business: "If it is 8:30 and I have parked at the shop, then I will leave my phone in the truck and open the Alvarez estimate."

Read it back and ask question 8. Save what they typed: `{"if_then": "..."}`.

## The draft, and the yes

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

## The page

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
| `text` section | "My if-then line": the line as they typed it, then "Done when" and their words, then "What may get in the way:" and their words |
| `text` section | "Where this comes from": each card's `Source` line once (`mentor_run.py credits --run <run file>` prints them), then these two sentences: "The A to E wording follows the first edition of his book and is being checked against a current edition. My own clearest hours, the honest size from last time and the if-then line are this tool's own structure." The second sentence names only the parts this page shows: when the size was skipped, leave "the honest size from last time" out of it. Nothing else. |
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

## The hand-off to Command Day

Only when the person uses Command Day, and only if they want it. It is one line of plain words. Nothing else passes between the two tools.

1. Write the task, the block and the payoff to a file under `Mentors/brian-tracy/words/`: `{"task": "...", "block": "8:30 to 9:45", "payoff": "..."}`. Use the piece in place of the task when the task was shrunk.
2. Run `python3 <skill>/scripts/mentor_text.py handoff --words-file <that file>`. It prints one line, such as: "Write the estimate for Mrs. Alvarez's kitchen, 8:30 to 9:45. Why it matters: It is a $14,000 job."
3. The line names no mentor, no animal and no letter scheme, because Command Day uses its own words. If the script prints `FIX name`, say the task in plain words and run it again. The script reads the task as one line of words and the block as its times, and a line break inside the task is closed up.
4. Offer the line: "If you use Command Day, you can give it this line. Say 'Plan my day' and paste it." The person does that themselves, in their own time.

You do not start Command Day, you do not run its scripts or its checker, and you do not write to its folder or to §26. When the person takes the line, the report event for this session is `handed-off`.

## The check-in

Cards: `bt-frog-first`, `bt-plan-in-advance`

For the end of the day, or the next morning. It takes one minute and is this tool's own structure. His teaching behind it is that doing the most important task first is a habit built by repeating it every working day, and that each day is planned in advance.

The first time, start the log. Ask which days are days off, and take their answer: `python3 <skill>/scripts/mentor_log.py init --dir Mentors/brian-tracy --practice frog --start YYYY-MM-DD --rest sat,sun`. Leave `--rest` out if they work every day.

Then, each time they check in, ask three short things, one at a time:

1. "Did the task get done? Done or not."
2. "One sentence on what happened."
3. "What is tomorrow's hardest important task?"

**Read the day's words first.** Before anything is recorded, read what the person said today for what they mean, against the situation table, as you do for an answer in a sitting. The reading is yours: `clear`, `no-advice` or `stop`. Then write their words to a file under `Mentors/brian-tracy/words/`, `{"note": "...", "next": "..."}`, and record the day with your reading:

```
python3 <skill>/scripts/mentor_log.py checkin --dir Mentors/brian-tracy --practice frog --date YYYY-MM-DD --status done --reading clear --words-file <that file>
```

Use `--status missed` for a day the task did not get done, and `--status rest --reason sick|day-off|away|other` for a rest day. Then say what the script printed, in its words: "Days done: 2." and, when it is there, the line for the last seven days.

The rules of the check-in:

- **A missed day takes nothing away.** The count is of days done. It is never set back, and you never say it was lost or broken.
- **A stop in a check-in.** When the day's words are a stop on the situation table, record the day with `--reading stop`. The script writes the day down as a rest day, keeps none of the day's words, prints no count, and the log page never shows them. It is not recorded as an ordinary day. Say no count and ask no check-in question. Follow the row of the table: say what you heard in their words, then who to talk to. The plan and the days already written down stay as they are. The script gives the words a second look as well: a LOOK line with a `clear` reading means read them again, and change the day with `amend --reading stop` if you were wrong.
- **A rest day never counts against anyone.** An agreed day off is written down as rest by the script. A day the person was sick, away or had another reason is a rest day too: record it with `--status rest --reason sick|day-off|away|other`. It is left out of the days the task was due, and nothing is asked about it.
- **A gap is filled in without comment.** When the person comes back after some days, the script writes each day in between as not done, or as rest on an agreed day off. Say the days done and go straight to today. Ask "What got in the way?" at most once, and only when the script's NEXT line says to: never after a rest day. Never ask why a day was missed.
- **Not done is an answer.** Write down what happened in their words. No lecture, and no praise for a done day either. If the task was too big for its block, offer to shrink tomorrow's to a piece.
- **One entry for each day.** If the day is already written down, the script says so. Change it only when the person asks, with `amend`. `undo` takes back the most recent check-in, and it too is run only when the person asks for it: say which day will be taken back, and wait for their yes. The log as it was is kept beside it.
- **Tomorrow's task is the first item on tomorrow's list.** `mentor_log.py status` prints it with the day it was named. Offer it at the start of the next Frog of the Day and ask before you reuse it.

A page for the log is there when they want one: `python3 <skill>/scripts/mentor_log.py page-json --dir Mentors/brian-tracy --practice frog --out Mentors/brian-tracy/page-frog-log.json --business "<business name>"`, then `python3 <skill>/scripts/mentor_run.py page --own Mentors/brian-tracy/log-frog.json --page Mentors/brian-tracy/page-frog-log.json --out "Mentors/brian-tracy/Frog of the Day Check-ins.html"`. A log page names the log in place of the run. `--own` takes only the check-in log this tool wrote, and the page file as `page-json` wrote it, unchanged: every figure and line on it is held against the log. No log page is made while the newest run of the practice was closed at a stop, or while none is complete.

With no scripts, keep the count in the chat in the same words: "Days done: 2."

## After the page

- The next tool: the Zero-Based Audit when the list was too long for one day, or the same tasks keep coming back. My Year Plan when there is no goal behind the task. Command Day, through the one-line hand-off, when they want the whole day planned around the block.
- The deeper program, named once and without a price: the Law of Three and ranking by consequences are taught in full in Brian Tracy's One-Day MBA audio program.

## With no files (a plain chat)

Ask the same eight questions with the same rules. Go through the draft review list yourself before you show the draft. Give the finished words as text: the sort, the one task and its payoff, the honest size, the block, the done-when, the if-then line and the credit lines. Offer the one plain line for Command Day by writing it yourself in the same form: the task, the block, then "Why it matters:" and the payoff. Keep the count of days done in the chat. Say that the page and the saved log are made where files can be written.
