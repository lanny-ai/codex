# The Zero-Based Audit: questions 4 to 12

Read this after answer 3 is saved. It goes on from `references/zero-based-audit.md`, and every rule in that file still holds here: your reading comes first, the stop rules, and a protected decision is recorded under "mine" and never planned, not as the first step out, the action that comes first or the if-then line.

### Question 4 of 12: what staying costs

Cards: `bt-after-a-no`

No new teaching. Say that this question is this tool's own, and that it looks forward: what staying costs from here on, not what has gone into it. Ask question 4 with its example, for this no.

What to listen for:

- Their own figure: dollars a month, hours a week, or the thing it keeps them from. Never a figure of yours, and never a sum you worked out for them.
- Peace of mind is an answer. Write it as they said it.
- Ask it only for a no with a choice to stop, hand off, shrink or renegotiate. Not for a trial, not for "not decided", and never for a protected item.
- If they skip it, save `{"skipped": ["cost"]}`. The page shows the no without a cost.

Save one row for each no they answered: `{"cost": [{"item": "the same words", "cost": "their words"}]}`.

### Question 5 of 12: the first step out

Cards: `bt-after-a-no`, `bt-standing-closer`

Teach in one or two sentences: his exercise ends by asking which actions you will take, or stop taking, and by what date. So each no with a choice to act gets one first step and one date. Ask question 5 with its example, for this no.

What the answer needs:

- One step, small enough to do in one sitting: an email, a call, a notice, a price sheet. Not the whole exit.
- If they are not ready to name one, change the decision to `not decided` with them and go on. Do not press.

Save one row for each such no, with what you have so far: `{"first_step": [{"item": "the same words", "step": "their words"}]}`.

### Question 6 of 12: the date for that step

Cards: `bt-after-a-no`, `bt-standing-closer`

No new teaching. Ask question 6 with its example, for this no.

What the answer needs:

- A date that can be found on a calendar. Write the date as well as the words: "Monday, January 11". "Soon" and "next month" are not dates, so ask which day.
- How fast is theirs. Do not press for an earlier date.

Save the row again with the date added: `{"first_step": [{"item": "the same words", "step": "their words", "by": "2027-01-11"}]}`. The run check prints `FIX date` for a row with no day, and `FIX blank` for a no with a choice to act and no first step.

### Question 7 of 12: where the freed time or money goes

Cards: `bt-stop-doing`

Teach:

> In his One-Day MBA audio program, one of the closing questions is what you should stop doing right away. This tool adds a question of its own to it: where does the freed time or money go? A stop holds better when what it frees already has a place to go.

Then ask question 7 with its example, for this no.

What to listen for: something specific, in their words. "More time for the business" becomes "Which hours, for what?" Accept "I do not know yet" and write that down.

Save one row for each no they answered: `{"freed": [{"item": "the same words", "goes_to": "their words"}]}`.

Then go back to question 3 for the next ordinary no. When each one has its rows, go on to question 8.

### Question 8 of 12: the one action that comes first

Cards: `bt-standing-closer`

Teach:

> He ends nearly every exercise the same way: the one action you will take first, how you will measure it, and a date.

When there are first steps, read them back, then ask question 8 with its example. The answer is one of the first steps, in the same words, not a new one. The run check prints `FIX first` otherwise.

When there is nothing to do, because every answer was yes or undecided, or every item is the person's alone to decide, there are no first steps and that is a sound result. Say so: "Nothing on this list needs a step out today." Then ask, in place of question 8: "What is the one thing you will do next about this list? It can be as small as the day you will look at it again." Take what they choose. Questions 9 and 10 follow. Questions 11 and 12 are not asked: no if-then line is built where there is nothing to carry out.

Save: `{"next_action": {"do": "..."}}`.

### Question 9 of 12: the day

Cards: `bt-standing-closer`

No new teaching. Ask question 9 with its example.

What the answer needs: a day, and a time if they have one, written with its date: "Monday, January 11 at 8:00".

Save the parts together as they come in: `{"next_action": {"do": "...", "by": "2027-01-11 8:00"}}`.

### Question 10 of 12: done when

Cards: `bt-standing-closer`

No new teaching. Ask question 10 with its example.

What the answer needs: something that will exist when it is done ("I have the cancellation email").

Save: `{"next_action": {"do": "...", "by": "2027-01-11 8:00", "done_when": "..."}}`.

### Question 11 of 12: what may get in the way

Cards: none

Only when there is a first step. This question is this tool's own structure, from published research on how people carry out a plan. Say so.

Ask question 11 with its example. Take the answer as it comes. Do not argue with it. If they skip it, save `{"skipped": ["obstacle"]}`.

Save: `{"obstacle": "their words"}`.

### Question 12 of 12: the if-then line

Cards: none

Only when there is a first step. The if-then line is this tool's own structure, from the same research. Build one line from their answers, so the plan meets the thing that may get in the way. It is for the first action.

> If [the day, the time and the place], then I will [the first move].

Example from the made-up business: "If it is Monday at 8 and I have just unlocked the studio, then I will email the visitor guide before I load the kiln."

Say in a few plain words what an if-then line is: one short sentence that says when and where they will do it. Show the line and ask question 12. Never make them type it out. Save the line they approved: `{"if_then": "..."}`.

After the last question, read `references/finish.md`: the draft, the yes, the page and what comes after.
