# My Year Plan: check in, weekly review, finish later

Three ways back into a plan that is already made. Each is short. None of them asks again for what the plan already holds.

Cards: `bt-frog-first`, `bt-plan-in-advance`, `jc-rule-of-5`, `jc-weekly-review`

The teaching behind them: Brian Tracy teaches doing the hardest important task first, every working day, and planning each day in advance. Jack Canfield teaches five small actions a day toward one goal, and a weekly review at a fixed time. The count of days done, the agreed days off and the three weekly questions are this tool's own structure.

## Start the log (once, after the first page)

Ask which days of the week are days off from the practice, or take the answer to question 26. After the short pass the days off were assumed: ask now, and take their answer.

```
python3 <skill>/scripts/mentor_log.py init --dir Mentors/year-plan --practice year-plan --start YYYY-MM-DD --rest sat,sun
```

Leave `--rest` out if they work every day.

## The check-in

For the end of the day, or the next morning. It takes one minute. First look: `python3 <skill>/scripts/mentor_log.py status --dir Mentors/year-plan --practice year-plan`. Then ask three short things, one at a time:

1. "Did today's hardest important task get done? Done or not."
2. "One sentence on what happened."
3. "What is tomorrow's hardest important task toward your lead goal?"

Write their words to a file under `Mentors/year-plan/words/`, `{"note": "...", "next": "..."}`, and record the day:

```
python3 <skill>/scripts/mentor_log.py checkin --dir Mentors/year-plan --practice year-plan --date YYYY-MM-DD --status done --words-file <that file>
```

Use `--status missed` for a day the task did not get done. Then say what the script printed, in its words: "Days done: 2." and, when it is there, the line for the last seven days.

The rules of the check-in:

- **A missed day takes nothing away.** The count is of days done. It is never set back, and you never say it was lost or broken. Never show a zero. Before the first done day, say nothing about a count.
- **A day off is rest.** An agreed day off is written down as rest, by the script. It is never a missed day, and you do not remark on it.
- **A gap is filled in without comment.** When the person comes back after some days, the script writes each day in between as not done, or as rest on an agreed day off. Say the days done. Ask at most one neutral question, "What got in the way?", and go straight to today. Never ask why a day was missed.
- **Not done is an answer.** Write down what happened in their words. No lecture, and no praise for a done day either. If the task was too big, offer to shrink tomorrow's to a piece.
- **One entry for each day.** If the day is already written down, the script says so. Change it only when the person asks, with `amend`. `undo` takes back the most recent check-in, and it too is run only when the person asks for it: say which day will be taken back, and wait for their yes.
- **A long time away.** After a month or more away, the script asks you to confirm the date. Say the days done as they stand. Offer to go on from today, and name a natural restart point they might like: the first of the month, a Monday, their birthday. The choice is theirs. The days done stay.
- **Tomorrow's task** is printed by `status` with the day it was named. Offer it at the next check-in, or to Frog of the Day, and ask before you reuse it.

A page for the log is there when they want one:

```
python3 <skill>/scripts/mentor_log.py page-json --dir Mentors/year-plan --practice year-plan --out Mentors/year-plan/page-log.json --business "<business name>"
python3 <skill>/scripts/mentor_run.py page --own Mentors/year-plan/log-year-plan.json --page Mentors/year-plan/page-log.json --out "Mentors/year-plan/My Year Plan Check-ins.html"
```

A log page has no run behind it, so it names the log in place of the run. For a Spanish page, add `--lang es` to the first command.

## The weekly review

At the day and time the person chose in question 27, or whenever they say "year plan weekly review". Jack Canfield teaches a weekly review at a fixed time. The three questions below are this tool's short form of it. Say so once.

First show the week: `python3 <skill>/scripts/mentor_log.py week --dir Mentors/year-plan --practice year-plan`. Say the lines as the script printed them. Then ask, one at a time:

1. "What got done this week toward your lead goal?"
2. "What was missed, and what got in the way?" A week with nothing missed has no answer here, and that is fine.
3. "What is the one thing you will change next week?"

Write their words to a file, `{"done": "...", "missed": "...", "change": "..."}`, and save the review:

```
python3 <skill>/scripts/mentor_log.py review --dir Mentors/year-plan --practice year-plan --date YYYY-MM-DD --words-file <that file>
```

Then say the one change back in their words and ask which day this week it starts. That is the whole review.

- Ask "what got in the way" once, and take the answer as given. No blame, no score for the week, and no view on how the week should have gone.
- One change, not a list. If they name three, ask which one.
- If they ask for more, offer Jack Canfield's own weekly questions from the card, one at a time, and stop when they have had enough.
- If the change needs another person, offer once: "Is there a note you would like to send about it? You would write it and send it yourself." This tool sends nothing.
- If the lead goal itself has changed, do not edit the plan by hand. Save the new answer to the plan's run with `mentor_run.py save`, which clears the yes, then review, show the draft and make the page again.

The weekly reviews are shown on the log page, newest first.

## Finish my year plan

For a plan made in the short pass. Find it with `python3 <skill>/scripts/mentor_run.py list --dir Mentors/year-plan`: it is listed as a short pass with parts to finish later. Then:

```
python3 <skill>/scripts/mentor_run.py finish --run Mentors/year-plan/plan-2027.json
```

The plan becomes the full pass, every answer is kept, and the script prints what is left to ask. Then:

1. Read `references/year-plan.md` and the cards files for the parts that are left.
2. Say how much is left, honestly: "About 17 short questions, 20 to 25 minutes. Nothing you answered is asked again."
3. Ask only for what the script listed, in the order of the full table, each with its own question and example. Say where they are as you go: "Left to finish: 4 of 17."
4. For the parts the short pass touched: ask for two more wins and add them to the one they gave. Ask the third purpose question, then show the purpose sentence again with its words added and ask what they would change. When the ten goals are written, show the breakthrough goal as the first of them, reworded by the person as if already true, and ask before you keep it.
5. Ask for the days off, and clear the assumption: save `{"rest_days": "...", "assumed": []}`.
6. The jars are asked once, and may be skipped, as in the full pass.
7. Then the reading, the draft review, the draft and the yes again, as in the full pass. The full page replaces the short one. Keep the short page under a name with its date if they would like to.

If `finish` is run on a plan that is already full, it says so and changes nothing.

## With no scripts

Keep the count in the chat in the same words: "Days done: 2." For the weekly review, ask the three questions and give the answers back as three lines.
