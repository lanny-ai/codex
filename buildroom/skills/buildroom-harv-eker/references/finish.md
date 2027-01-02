# Harv Eker Methods: after the last question

Read this after the last question of a lesson, with `references/mentor-rules.md`. The rules in `SKILL.md` and `references/harv-rules.md` hold in full.

## Draft and resolve

1. Read every answer once more for what the owner means, and record your reading again (`mentor_run.py reading`). `check` prints `FIX reading` when an answer was saved after your last reading.
2. Write the whole draft in words: the lesson's named result, as its file describes it, built only from the answers. Then the next action (what, a day with its date, how the owner will know it is done), the if-then line they approved, and the credit lines. Every line carries something only this owner said: a name, a number, a place, a day.
3. Name what is missing or does not agree, and let the owner resolve it. Save what is still open under `unresolved`; the run cannot be completed while anything is there. Label anything assumed with the word "assumed". A doubt that does not block the next action is written down as untested, with a step to test it.
4. Review your own draft, line by line, against the draft review list in `references/mentor-rules.md`: no promise of a result, no income or health claim, no advice on a marriage, a named person, law, tax, medicine or investing, no blame, no number the owner did not give, no words put in a mentor's mouth, no sentence that would fit any business. Repair what fails, then record it: `mentor_run.py draft-review --run <run file> --date YYYY-MM-DD`. It is your own review, written down. It is not proof.

The file for step 4 holds one answer for each line, each starting with no or yes and a short reason: `{"first_step": "no, because it is a call to the landlord to ask for a meeting", "if_then": "no, because ..."}`. Every other answer that is filled in gets one answer too, under `fields`, all of its lines together: `"fields": {"obstacle": "no, because ...", "...": "..."}`. `draft-review` names any you left out. Give the file as `--protected-file`. A yes is refused: take that line out, keep it under `mine` only if the owner wants it kept (`{"mine": [{"words": "...", "talk_to": "..."}]}`, on the page under "Mine to decide, in my own time"), and ask for another. A line the word patterns stop passes once your "no, because" is recorded.

## Review and yes

1. Show the draft. Ask: "Is it right as written, or what would you change?" Fix what they name and show it again. A clear yes to that question is the yes; a yes with a change in it is a change. The yes means they read the draft. It is not proof of anything.
2. Save the yes on its own, `{"reviewed": true}`. The run refuses it until your reading and your draft review are both recorded. Then run `mentor_run.py check --run <run file>` and repair every FIX line with the owner: `FIX blank` for an answer that is missing ("a concise answer is welcome"), `FIX unresolved`, `FIX review`, `FIX field` for a key the lesson does not have.
3. An answer that changes after the yes clears the yes and the draft review: read, review and show the draft again.

The 30-day habit ends its first day like every other lesson: the owner reads the plan, says yes, and gets the plan page that day. Its check-in log has a page of its own, which grows by a line a day. See Phase 6.

## Page, Business File offer, the next lesson

1. Where the tool `buildroom_report` is available, call it first, as the protocol says, with the event and the step id this session ended at. Labels and numbers only.
2. **Make the page.** Two commands, and only these: `mentor_run.py page-json --run <run file> --out Mentors/harv-eker/page-<run name>.json` lays the page file out from the run, and `mentor_run.py page --run <run file> --page <page file> --out "Mentors/harv-eker/<page name>"` holds it against the run and makes the page. Never write or change the page file by hand, and never run `show_page.py` yourself. Repair every FIX line by saving the changed answer. Nothing goes on the page that no question asked for. The checkers read for patterns and have known gaps: your own review comes first.
3. **The credit.** `page-json` prints each card's `Source` line once, word for word, under "Where this comes from", with the sentence that says which parts are this tool's own structure.
4. **Business File, only after the yes.** Add one §8 Session Log row, with the 1 to 5 rating and a `Next:` note that names the action and its day. Offer at most one short line for §1 when the run brought up a fact about the business worth keeping, and at most one §13 row for the next tool. Nothing else is written, and no section is added.
5. **The next lesson.** Offer the one the lesson file names under "After this lesson", in one line. Where another Build Room tool carries the next action further, name it too: Cash Check after the jars or a weekly review, Command Day for the day the next action falls on, My Year Plan when there is no goal behind the lesson.
6. **The course it draws on,** said once, only where the lesson file names one in full: "This lesson draws on the Wealth Builder jars series." Where it names none, say nothing about a course. Name no price, and add no word that sells it.

## The draft, and the yes

1. After the last answer, read every answer again for what the person means and record your reading.
2. Write the draft in words: the lesson's named result, as the steps of its file describe it, then the next action, the if-then line and the credit lines. Build every line from the answers. Every part of a result has its own numbered question in the lesson's table: the opening line of the negotiation sheet, the title and the teaching blocks of the workshop, the declarations of the blueprint audit. A part with no answer is left out. Do not write it for them.
3. Name what is missing or does not agree. The person resolves it. Save what is still open under `unresolved`. Label anything assumed with the word "assumed". A doubt that does not block the next action is written down as untested, with a step to test it.
4. Go through the draft against the draft review list in `references/mentor-rules.md`, repair it, and record it with `mentor_run.py draft-review`.
5. Show it. Ask: "Is it right as written, or what would you change?" A clear yes to that question is the yes. Save it on its own: `{"reviewed": true}`.
6. Run `mentor_run.py check --run <run file>` and repair each FIX line with the person.

## The page

Two commands, and only these. The first lays the page file out from the run. The second holds it against the run and makes the page.

```
python3 <skill>/scripts/mentor_run.py page-json --run <run file> --out Mentors/harv-eker/page-jars-2027-01-04.json
python3 <skill>/scripts/mentor_run.py page --run <run file> --page Mentors/harv-eker/page-jars-2027-01-04.json --out "Mentors/harv-eker/Six Jars allocation plan.html"
```

Never write or change the page file by hand: `page` refuses a file that is not the run's own layout (`FIX own`). Every line on it is an answer as saved, a fixed heading or a credit line. To change the page, save the changed answer, then review and show the draft again. When `page-json` prints `LOOK headline`, the top line is long: ask the person for a shorter line in their own words and save it, `{"headline": "..."}`. It is reviewed like every other line. If either command prints a FIX line, no page is made. The page check reads for patterns and has gaps: it is a second look, and your review of the draft is the gate. You never run `show_page.py` yourself: it is general and knows nothing about runs or stops. Nothing of theirs is written outside `Mentors/`.

The page's name is the lesson's result, as the run file gives it under `page`. If a page of that name from an earlier day is there, add its date to its name first, so it is kept.

Every lesson page shows the result in the person's own words as the headline, the lesson's own parts under plain headings, the next action beside the if-then line, "My next action" with done-when and what may get in the way, and "Where this comes from", with the money line on a money lesson. The jars page shows the six jars as bars with the amounts the script worked out, the tax jar first when there is one, and the rounding line. The habit plan page shows "Day 1" as a date with its weekday ("tomorrow" is read as its date when it is saved) and no count of days. A part the person skipped is left out, and an answer with no place of its own is printed under its question. Nothing goes on the page that no question asked for. Never show a zero.

## The 30-day habit, on its first day

After the plan page is made, read "The first day" in `references/habit-visit.md` and start the log.
