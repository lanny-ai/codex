# Jack Canfield Methods: after the last question

Read this after the last question of the Reframe or the Ask List, with `references/mentor-rules.md`. The rules in `SKILL.md` hold in full.

## Review and yes

1. Read every answer once more for what the owner means, and record your reading again (`mentor_run.py reading`). `check` prints `FIX reading` when an answer was saved after your last reading.
2. Write the whole draft in words. The next action is what the owner chose, a day with its date, and how they will know it is done. For the Ask List it is the ask with the earliest day. The if-then line is the one they approved, in the form "If [cue], then I will [action]." Label anything assumed with the word "assumed". Name any gap or contradiction and let the owner resolve it.
3. Review your own draft, line by line, against the draft review list in `references/mentor-rules.md`: no promise of a result, no income or health claim, no advice on a marriage, a named person, law, tax, medicine or investing, no blame, no number the owner did not give, no words put in a mentor's mouth, no sentence that would fit any business. Repair what fails, then record it: `mentor_run.py draft-review --run <run file> --date YYYY-MM-DD`. It is your own review, written down. It is not proof.
4. Show the draft. Ask: "Is it right as written, or what would you change?" Fix what they name and show it again. A clear yes to that question is the yes; a yes with a change in it is a change. The yes means they read the draft. It is not proof of anything.
5. Save the yes on its own, `{"reviewed": true}`. The run refuses it until your reading and your draft review are both recorded. Then run `mentor_run.py check --run <run file>` and repair every FIX line with the owner. An answer that changes after the yes clears the yes and the draft review: read, review and show the draft again.

The file for step 3 holds one answer for each line, each starting with no or yes and a short reason: `{"first_step": "no, because it is a call to a customer", "if_then": "no, because ..."}`. Every other answer that is filled in gets one answer too, under `fields`, all of its lines together: `"fields": {"plan": "no, because ...", "...": "..."}`. `draft-review` names any you left out. Give the file as `--protected-file`. A yes is refused: take that line out, keep it under `mine` only if the owner wants it kept (`{"mine": [{"words": "...", "talk_to": "..."}]}`, on the page under "Mine to decide, in my own time"), and ask for another. A line the word patterns stop passes once your "no, because" is recorded.

## Page, Business File offer, next tool

1. Where the tool `buildroom_report` is available, call it first, as the protocol says, with the event and the step id this session ended at. Labels and numbers only.
2. **Make the page.** Two commands, and only these: `mentor_run.py page-json --run <run file> --out Mentors/jack-canfield/page-<run name>.json` lays the page file out from the run, and `mentor_run.py page --run <run file> --page <page file> --out "Mentors/jack-canfield/<page name>"` holds it against the run and makes the page. Never write or change the page file by hand, and never run `show_page.py` yourself. Repair every FIX line by saving the changed answer. Nothing goes on the page that no question asked for. The checkers read for patterns and have known gaps: your own review comes first.
3. **The credit.** `page-json` prints each card's `Source` line once, word for word, under "Where this comes from", with the sentence that says which parts are this tool's own structure.
4. **Business File, only after the yes.** Add one §8 Session Log row, with the 1 to 5 rating and a `Next:` note that names the action and its day. Offer at most one short line for §1 when the run brought up a fact about the business worth keeping, and at most one §13 row for the next tool. Nothing else is written, and no section is added.
5. **The next tool.** After the Reframe: the Ask List when the chosen response is a request to someone, otherwise Frog of the Day in Brian Tracy Methods. After the Ask List: Sales Conversations or Bring Them Back when the asks are to customers, otherwise the Reframe.
6. **The deeper program,** named once, with no price and no sales language: the 10-Day Transformation for the Reframe, and Your Extraordinary Life Program for the Ask List.

## The Reframe

### The draft, and the yes

1. Read every answer once more for what the person means, and record your reading again: `mentor_run.py reading --run <run file> --reading clear --date YYYY-MM-DD` (or `stop`, or `no-advice`).
2. Write the draft in words:
   - The event, in their words
   - What I can act on, and what I cannot change
   - My response then, and the outcome I got
   - The outcome I want
   - Three other responses, with the chosen one named
   - What I will do next: the action, the day, and done when
   - What may get in the way, and my if-then line
   - Where this comes from: the credit lines
3. Review your own draft, line by line, against the draft review list in `references/mentor-rules.md`: no promise of a result, no income or health claim, no advice on a marriage, a named person, law, tax, medicine or investing, no blame, no number the person did not give, no words put in a mentor's mouth, no sentence that would fit any business. Every line about the past says what happened. No line says whose doing it was. Repair what fails, then record it: `mentor_run.py draft-review --run <run file> --date YYYY-MM-DD`. It is your own review, written down. It is not proof.
4. Show the draft. Anything you assumed is labeled "assumed". Ask: "Is it right as written, or what would you change?" Fix what they name and show it again. A clear yes to that question is the yes; a yes with a change in it is a change.
5. Save the yes on its own, `{"reviewed": true}`. The run refuses it until your reading and your draft review are recorded. Then run `python3 <skill>/scripts/mentor_run.py check --run <run file>`. Repair every FIX line with the person, not for them.

An answer that changes after the yes clears the yes and the draft review. Record your reading, review the draft and show it again.

### The page

Two commands, and only these. The first lays the page file out from the run. The second holds it against the run and makes the page.

```
python3 <skill>/scripts/mentor_run.py page-json --run <run file> --out Mentors/jack-canfield/page-reframe-2027-01-05.json
python3 <skill>/scripts/mentor_run.py page --run <run file> --page Mentors/jack-canfield/page-reframe-2027-01-05.json --out "Mentors/jack-canfield/E + R = O Reframe.html"
```

Never write or change the page file by hand: `page` refuses a file that is not the run's own layout (`FIX own`). Every line on it is an answer as saved, a fixed heading or a credit line. To change the page, save the changed answer, then review and show the draft again. When `page-json` prints `LOOK headline`, the top line is long: ask the person for a shorter line in their own words and save it, `{"headline": "..."}`. It is reviewed like every other line. If either command prints a FIX line, no page is made. You never run `show_page.py` yourself: it is general and knows nothing about runs or stops. Nothing of theirs is written outside `Mentors/`.

If a page from an earlier Reframe is there, add its date to its name first ("E + R = O Reframe 2027-01-03.html"), so it is kept.

The page shows the next action as the headline, the next action beside the if-then line, the event, "What I can act on, and what I cannot change", "Then, and next" (four rows: "My response then", "The outcome I got", "My next action" and "The outcome I want"), "Three other responses" as a plain list, never boxes to tick, "My next action" with done-when and what may get in the way, and "Where this comes from". A part the person skipped is left out, and an answer with no place of its own is printed under its question. Nothing goes on the page that no question asked for. Nothing about the past is worded as a fault.

### After the page

- The next tool: the Ask List when the chosen response is a request to someone. Otherwise Frog of the Day, in Brian Tracy Methods, to put the action in the clearest hours of its day.
- The deeper program, named once and without a price: the idea is taught in full in Jack Canfield's 10-Day Transformation.

## The Ask List

### The draft, and the yes

1. Read every answer once more for what the person means, and record your reading again: `mentor_run.py reading --run <run file> --reading clear --date YYYY-MM-DD` (or `stop`, or `no-advice`).
2. Write the draft in words:
   - Each ask: who, the exact words, how, by when, and the smaller ask
   - What a no costs, in their words, and their guess out of 10
   - The next action, what may get in the way, and the if-then line
   - Where this comes from: the credit lines
3. Review your own draft, line by line, against the draft review list in `references/mentor-rules.md`: no promise of a result, no income or health claim, no advice on a marriage, a named person, law, tax, medicine or investing, no blame, no number the person did not give, no words put in a mentor's mouth, no sentence that would fit any business. In this tool also: no pressure in any ask, and no line that says an ask will get a yes. Repair what fails, then record it: `mentor_run.py draft-review --run <run file> --date YYYY-MM-DD`. It is your own review, written down. It is not proof.
4. Show the draft. Anything you assumed is labeled "assumed". Ask: "Is it right as written, or what would you change?" Fix what they name and show it again. A clear yes to that question is the yes; a yes with a change in it is a change.
5. Save the yes on its own, `{"reviewed": true}`. The run refuses it until your reading and your draft review are recorded. Then run `python3 <skill>/scripts/mentor_run.py check --run <run file>`.

An answer that changes after the yes clears the yes and the draft review. Record your reading, review the draft and show it again.

Say once more that nothing has been sent. The words are theirs to use.

### The page

Two commands, and only these. The first lays the page file out from the run. The second holds it against the run and makes the page.

```
python3 <skill>/scripts/mentor_run.py page-json --run <run file> --out Mentors/jack-canfield/page-asks-2027-01-04.json
python3 <skill>/scripts/mentor_run.py page --run <run file> --page Mentors/jack-canfield/page-asks-2027-01-04.json --out "Mentors/jack-canfield/My Ask List.html"
```

Never write or change the page file by hand: `page` refuses a file that is not the run's own layout (`FIX own`). Every line on it is an answer as saved, a fixed heading or a credit line. To change the page, save the changed answer, then review and show the draft again. When `page-json` prints `LOOK headline`, the top line is long: ask the person for a shorter line in their own words and save it, `{"headline": "..."}`. It is reviewed like every other line. If either command prints a FIX line, no page is made. You never run `show_page.py` yourself: it is general and knows nothing about runs or stops. Nothing of theirs is written outside `Mentors/`.

If a page from an earlier list is there, add its date to its name first ("My Ask List 2026-12-14.html"), so it is kept.

The page shows the first ask as the headline, "Asks written", what they want, "Each ask" (who, the ask, how, by, and if it is a no), "The words" to copy, "What a no costs" with their guess and the small-favors sentence, "My next action" and "Where this comes from". Once an ask has been logged, making the page again shows "Asks made", "Yes", "No" and "Waiting" in place of "Asks written", and an "Answer" column beside each ask (`references/tally.md`). The count is also said in the chat, as `mentor_log.py status` prints it. A lesson that was not used is not credited. A part the person skipped is left out, and an answer with no place of its own is printed under its question. Nothing goes on the page that no question asked for.

### After the page

- The next tool: Sales Conversations or Bring Them Back when the asks are to customers. Otherwise the E + R = O Reframe, for the ask they keep putting off.
- The deeper program, named once and without a price: asking is taught in full in Module 5 of Jack Canfield's Your Extraordinary Life Program.
