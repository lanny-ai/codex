# My Year Plan: the short version, with the scripts

Read this only where the scripts are already set up on the person's own computer, in Claude Code or Codex (`python3 <skill>/scripts/mentor_run.py version` prints the version `SKILL.md` names). It adds the saved run and the printable page to `references/event-pass.md`. The questions, the teaching and every rule are the ones in that file. If a script fails, say so in one sentence and go on in plain chat: nothing the person said is lost.

## The run

```
python3 <skill>/scripts/mentor_run.py start --dir Mentors/year-plan --tool year-plan --date YYYY-MM-DD --pass event
```

The date is today by the computer's own clock. Add `--lang es` for a session in Spanish. It prints the plan's year. Save after every answer, with the words in a file under `Mentors/year-plan/words/`, never on the command line:

```
python3 <skill>/scripts/mentor_run.py save --run <run file> --answers-file Mentors/year-plan/words/answer.json
```

The file holds one answer as JSON: `{"business": "..."}`, `{"wins": ["..."]}`, `{"breakthrough": "I will ..."}`, `{"next_action": {"do": "...", "by": "...", "done_when": "..."}}`, `{"if_then": "..."}`, `{"skipped": ["obstacle"]}`, `{"mine": [{"words": "...", "talk_to": "..."}]}`. Each save's `NEXT:` line names the next row of the table. A `Date read:` line is the day the save read: say it back. A `FIX` line printed by a save is settled with the person before the next question.

After the first answer and again after the last one, record your reading:

```
python3 <skill>/scripts/mentor_run.py reading --run <run file> --reading clear|stop|no-advice --date YYYY-MM-DD
```

On `stop` the answers are taken out of the run and only the fact of the stop is kept.

## Before turn 12

Save the purpose sentence as `{"purpose": "..."}`. Record the second reading. Write your three answers on the protected-decision question to a file, each starting with no or yes and a short reason, then record the draft review with it:

```
{"goal": "no, because it is a hiring goal for her own shop", "first_step": "no, because ...", "if_then": "no, because ..."}
python3 <skill>/scripts/mentor_run.py draft-review --run <run file> --date YYYY-MM-DD --protected-file Mentors/year-plan/words/protected.json
```

A yes is refused: the line moves under `mine`, and you ask for another. After the person's yes, save it on its own, `{"reviewed": true}`, then run `python3 <skill>/scripts/mentor_run.py check --run <run file>`.

## The page

Two commands. The first lays the page file out from the run, so you write nothing that is already saved. The second checks it against the run and makes the page:

```
python3 <skill>/scripts/mentor_run.py page-json --run <run file> --out Mentors/year-plan/page-plan-2027.json
python3 <skill>/scripts/mentor_run.py page --run <run file> --page Mentors/year-plan/page-plan-2027.json --out "Mentors/year-plan/My Year Plan 2027.html"
```

Change the page file only where a `LOOK headline` line says the goal is too long for the top of the page: cut words to fit, and never add one. You never run `show_page.py` yourself. The short page prints on one sheet, dark text on white paper.

Then start the check-in log, with no days off, because none were asked for:

```
python3 <skill>/scripts/mentor_log.py init --dir Mentors/year-plan --practice year-plan --start YYYY-MM-DD
```

Tell them where the page is and the two things to say next: "check in on my year plan" tomorrow, and "finish my year plan" when they have half an hour.
