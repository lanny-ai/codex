# My Year Plan: the short version, with the scripts

Read this only where the scripts are already set up (`python3 <skill>/scripts/mentor_run.py version` prints the version `SKILL.md` names). It adds the saved run and the printable page to `references/event-pass.md`.

## The run

```
python3 <skill>/scripts/mentor_run.py start --dir Mentors/year-plan --tool year-plan --date YYYY-MM-DD --pass event
```

The date is today by the computer's clock. Add `--lang es` for Spanish. Save after every answer, with the words in a file under `Mentors/year-plan/words/`, never on the command line:

```
python3 <skill>/scripts/mentor_run.py save --run <run file> --answers-file Mentors/year-plan/words/answer.json
```

The file holds one answer as JSON: `{"business": "..."}`, `{"wins": ["..."]}`, `{"breakthrough": "I will ..."}`, `{"next_action": {"do": "...", "by": "...", "done_when": "..."}}`, `{"if_then": "..."}`, `{"skipped": ["obstacle"]}`, `{"mine": [{"words": "...", "talk_to": "..."}]}`. A skip adds to the list. A sentence the person wants off the page is taken off by saving `mine` again without it (`{"mine": []}`). When `start` says it read the name from an earlier run, do not ask for it. Each save's `NEXT:` line names the next row of the table. A `Date read:` line is the day the save read: say it back. On `FIX date` for the goal, ask for the day and save it: `{"by_when": {"breakthrough": "June 30, 2027"}}`. Settle a `FIX` line with the person before the next question.

After the first answer and again after the last one, record your reading:

```
python3 <skill>/scripts/mentor_run.py reading --run <run file> --reading clear|stop|no-advice --date YYYY-MM-DD
```

On `stop` the answers are taken out of the run.

## Before turn 12

Save the purpose sentence as `{"purpose": "..."}`. Record the second reading. Write your answers on the protected-decision question to a file, each starting with no or yes and a short reason: one for the goal, the first step and the if-then line, and one under `fields` for every other answer that is filled in, the name and the purpose sentence included (`draft-review` names any you left out). Then record the draft review:

```
{"goal": "no, because it is a hiring goal for her own shop", "first_step": "no, because ...", "if_then": "no, because ...",
 "fields": {"business": "no, because it is her shop's name", "done_when": "no, because ...", "wins": "...", "qualities": "...", "expression": "...", "purpose": "...",
            "obstacle": "...", "best_hours": "...", "review_slot": "..."}}
python3 <skill>/scripts/mentor_run.py draft-review --run <run file> --date YYYY-MM-DD --protected-file Mentors/year-plan/words/protected.json
```

A yes is refused: the line comes out, goes under `mine` if the person wants it kept, and you ask for another. A line the word patterns stop passes once your "no, because" is recorded. After a clear yes to the closing question, save it alone, `{"reviewed": true}`, then run `python3 <skill>/scripts/mentor_run.py check --run <run file>`.

## The page

The first command lays the page file out from the run; the second makes the page.

```
python3 <skill>/scripts/mentor_run.py page-json --run <run file> --out Mentors/year-plan/page-plan-2027.json
python3 <skill>/scripts/mentor_run.py page --run <run file> --page Mentors/year-plan/page-plan-2027.json --out "Mentors/year-plan/My Year Plan 2027.html"
```

Never change the page file by hand: `page` refuses a file that is not the run's own layout. Where a `LOOK headline` line says the goal is too long for the top, ask the person for a shorter line in their own words and save it, `{"headline": "..."}`; it is reviewed like every other line. You never run `show_page.py` yourself. The short page prints on one sheet.

Then start the check-in log on the day of the first step, with no days off:

```
python3 <skill>/scripts/mentor_log.py init --dir Mentors/year-plan --practice year-plan --start <the day of the first step, YYYY-MM-DD>
```

Tell them where the page is and the two things to say next: "check in on my year plan" on the day of the first step or after, and "finish my year plan" when they have half an hour.
