# My Year Plan: the short pass

For a live event, or fifteen free minutes. Twelve turns for the person: eleven questions that each ask for one thing, then the read-back and the yes. One more turn if they change something in the read-back. Say it that way: "Twelve short turns, about fifteen minutes. The other parts are listed on your page to finish later." Never say it is shorter.

This file is complete in itself. You do not need `references/year-plan.md` for the short pass.

Cards: `jc-positive-past`, `jc-life-purpose`, `jc-breakthrough-goal`, `jc-how-much-by-when`, `bt-goal-plan-sheet`, `bt-standing-closer`, `bt-frog-first`, `bt-plan-in-advance`, `jc-weekly-review`

The cards are in `references/cards-now-purpose.md`, `references/cards-goals.md`, `references/cards-plan.md` and `references/cards-practice.md`. Read them before the room starts. During the pass, teach each idea in one sentence and name whose it is.

## In a room

- Every person works on their own computer, in their own folder. Nothing is shared and nothing is sent.
- One turn at a time. Say the count with every question: "3 of 12". A person who falls behind can always see where they are.
- If a person stops part-way, every answer so far is saved. "My year plan" picks the run up at the next question.
- If the scripts are not set up, use the plain chat path at the end of this file. Do not spend the room's time on set-up.

## Start the run

```
python3 <skill>/scripts/mentor_run.py start --dir Mentors/year-plan --tool year-plan --date YYYY-MM-DD --pass event
```

It prints the year the plan is for. Say it once: "This plan is for 2027." Save after every answer, with the words in a file under `Mentors/year-plan/words/`:

```
python3 <skill>/scripts/mentor_run.py save --run <run file> --answers-file Mentors/year-plan/words/answer.json
```

## The twelve turns

| # | Key | Question | Example answer | Cards |
| 1 | `wins` | What is one thing that went right for you last year? A small one counts. | Hired Maria part time in May. | `jc-positive-past` |
| 2 | `qualities` | Which two of your own qualities do you most enjoy expressing? | Patience and straight talk. | `jc-life-purpose` |
| 3 | `expression` | How do you most enjoy using those two with other people? | Teaching new homeowners what to watch for, and fixing it right the first time. | `jc-life-purpose` |
| 4 | `breakthrough` | Which one goal, if you reached it, would move the most other things forward this year? Say it in one sentence that starts "I will", with how much and by when. | I will have two crews working and $40,000 a month in sales by October 31, 2027. | `jc-breakthrough-goal`, `jc-how-much-by-when` |
| 5 | `obstacle` | What is the biggest thing standing between you and that goal, including the one inside you? | I do not trust anyone else to quote. And cash for a second van. | `bt-goal-plan-sheet` |
| 6 | `next_action.do` | What is the first step? | Post the crew lead job ad. | `bt-standing-closer` |
| 7 | `next_action.by` | Which day this week will you do it? | Thursday, January 7 at 7:00. | `bt-standing-closer` |
| 8 | `next_action.done_when` | How will you know it is done? | The ad is live and I have the link. | `bt-standing-closer` |
| 9 | `if_then` | Here is an if-then line built from your words. Will you type it once, changing anything you like? | If it is Thursday at 7 and my coffee is poured, then I will open the job site and post the ad. | none: this tool's own |
| 10 | `best_hours` | When in the day is your head clearest? | 6:30 to 8:30, before the phones start. | `bt-frog-first`, `bt-plan-in-advance` |
| 11 | `review_slot` | Which day and time will you look back at the week? | Sunday at 7 in the evening, at the kitchen table. | `jc-weekly-review` |
| 12 | `reviewed` | Here is your page in words. What is wrong or does not sound like you? If nothing is, say yes. | Yes. | none: this tool's own |

Turn by turn:

1. **One win.** Jack Canfield: count a win you already have. Save as a list of one: `{"wins": ["..."]}`. Then record your reading: `python3 <skill>/scripts/mentor_run.py reading --run <run file> --reading clear|stop|no-advice --date YYYY-MM-DD`.
2. **Two qualities.** The first of Jack Canfield's three purpose questions. Keep their words.
3. **How they use them.** His second question. His third question is left for later.
4. **The breakthrough goal.** Jack Canfield's: one sentence that starts "I will", with how much and by when. If the date is missing, ask once for it, in the same turn's follow-up. A goal to stop or avoid something is reworded by the person as what they do instead.
5. **What stands in the way.** From Brian Tracy's planning sheet, asked only after the goal. It asks for the thing inside them as well.
6. **The first step.** Brian Tracy. Save `{"next_action": {"do": "..."}}`.
7. **Its day.** A day that can be found on a calendar, this week. Save the parts together: `{"next_action": {"do": "...", "by": "..."}}`.
8. **Done when.** Save all three parts together.
9. **The if-then line.** This tool's own. Build "If [cue], then I will [action]." from answers 5 to 7, show it, and have them type it once, changing anything. Save the line they typed.
10. **Their clearest hours.** Brian Tracy: the hardest important task first. Their own clearest hours is this tool's own. Never tell anyone to wake earlier.
11. **The weekly review.** Jack Canfield. A day of the week and a time.
12. **The read-back and the yes.** See below.

What the short pass leaves for later, and says so on the page: two more wins, the three things to do differently, the third purpose question, the seven areas, the ten written goals, the lead goal among them, the active goals, what to learn, whose help, every step, the three steps that matter most, the money jars, five small actions, and the days off. `mentor_run.py start` puts the list in the run as `later`.

## Before turn 12

The person is not asked for these. You build them from what they said, and they see them in the read-back:

- **The purpose sentence.** One sentence made only from the words of answers 2 and 3. Save it as `purpose`. On the page it is called a first draft.
- **The days off.** Saturday and Sunday, saved as assumed: `{"assumed": ["Days off from the daily practice: Saturday and Sunday"]}`. The page shows them with the word "assumed". They change them the first time they check in.

Then record your reading again, review your draft against the list in `references/mentor-rules.md`, and record the review:

```
python3 <skill>/scripts/mentor_run.py reading --run <run file> --reading clear --date YYYY-MM-DD
python3 <skill>/scripts/mentor_run.py draft-review --run <run file> --date YYYY-MM-DD
```

## Turn 12: the read-back and the yes

Show the draft in words, short, in the order of the page: the goal, the purpose sentence as a first draft, what stands in the way, the first step with its day and done-when, the if-then line, the clearest hours, the weekly review, the days off as assumed, and the list of what is left for later. Ask the one question: "Here is your page in words. What is wrong or does not sound like you? If nothing is, say yes."

A change is one more turn: fix it, save it, record the reading and the draft review again, and ask again. Save the yes on its own, `{"reviewed": true}`, then `python3 <skill>/scripts/mentor_run.py check --run <run file>`.

## The page

Write `Mentors/year-plan/page-plan-2027.json`, then make the page with one command, and only with it:

```
python3 <skill>/scripts/mentor_run.py page --run <run file> --page Mentors/year-plan/page-plan-2027.json --out "Mentors/year-plan/My Year Plan.html"
```

The short page prints on one sheet. Keep it to these parts, and add nothing.

| Part of the page | What goes in it |
|---|---|
| `tool` | My Year Plan 2027 (the year of the run) |
| `headline` | The breakthrough goal, in their words, in fewer than 95 characters. Cut words to fit. Never add one. |
| `lede` | "My purpose, first draft: " and the purpose sentence |
| `figures` | "Lead goal by" (its date), "First step" (its day), "Weekly review" (the day and time) |
| `picture` | `shift`, with `"before": "What stands in the way"` and `"after": "My first step"`, one row and no `about`. `after` is the day, the step and "Done when:" with their words. |
| `text` section | "My if-then line": the line as they typed it, in bold |
| `table` section | "My daily practice": columns "Part" and "In my words", rows "Clearest hours", "Weekly review", "Days off" (with "(assumed)") and "Went right". Note: "Brian Tracy: the hardest important task first, here in my own clearest hours. Jack Canfield: the weekly review, and a win I already have." |
| `text` section | Title: To finish later: say "finish my year plan". Text: every label in the run's `later` list, as written, joined with semicolons. The page check prints `FIX later` for a label that is missing. |
| `text` section | "Where this comes from": each card's `Source` line once (`mentor_run.py credits --run <run file>`), then the own-structure sentence, then the line that starts "Lines in my words:" with the assumed days off after it. Nothing else. |
| `foot` | Next: say "check in on my year plan" tomorrow. |

The own-structure sentence, and the line about whose words are whose:

> My purpose is a first draft from two of Jack Canfield's three purpose questions. My own clearest hours, the days off and the if-then line are this tool's own structure, from published research. No mentor is credited for them.

> Lines in my words: the headline, my purpose, my first step and every answer in the table. The headings, notes and credits are the tool's. Assumed: Days off from the daily practice: Saturday and Sunday.

T. Harv Eker is not credited on the short page, because no part of his was used. His jars are named in the list to finish later.

The section that lists what is left, from the made-up business:

```json
{"block": "text", "title": "To finish later: say \"finish my year plan\"", "text": "Three things I would do differently; The world as I would have it, the third purpose question; What I want in each of the seven areas of life; My ten written goals; The one goal of the ten that changes the most; The goals that are active now, three at most; What I will need to learn; Whose help I will need; Every step, in order; The three steps that matter most; The money jars from my own income figure (optional); Five small actions toward the lead goal; My days off from the daily practice; Two more things that went right last year."}
```

After the page, start the check-in log as `references/check-in.md` says, and tell them the two things to say next: "check in on my year plan" tomorrow, and "finish my year plan" when they have half an hour.

## In Spanish

The same twelve turns. The breakthrough goal starts "Voy a". The if-then line is written "Si [señal], entonces voy a [acción]." The page is in Spanish: "Mi Plan del Año 2027", "Mi propósito, primer borrador:", "Lo que se interpone", "Mi primer paso", "Listo cuando:", "Mi frase si-entonces", "Mi práctica diaria", "Para terminar después", "De dónde viene esto", "Líneas en mis palabras:", and "(supuesto)" for an assumed item. The own-structure sentence says "estructura propia de esta herramienta". The labels for the list of what is left are in the run as `later_es`. The `Source` lines stay as they are written.

| # | Key | Pregunta |
|---|---|---|
| 1 | `wins` | ¿Qué es una cosa que te salió bien el año pasado? Una pequeña también cuenta. |
| 2 | `qualities` | ¿Cuáles son las dos cualidades tuyas que más disfrutas expresar? |
| 3 | `expression` | ¿Cómo disfrutas más usar esas dos con otras personas? |
| 4 | `breakthrough` | ¿Cuál es la meta que, si la alcanzaras, movería más cosas este año? Dila en una frase que empiece con "Voy a", con cuánto y para cuándo. |
| 5 | `obstacle` | ¿Qué es lo más grande que se interpone entre tú y esa meta, incluido lo que llevas dentro? |
| 6 | `next_action.do` | ¿Cuál es el primer paso? |
| 7 | `next_action.by` | ¿Qué día de esta semana lo vas a hacer? |
| 8 | `next_action.done_when` | ¿Cómo vas a saber que está hecho? |
| 9 | `if_then` | Aquí está tu frase si-entonces, hecha con tus palabras. ¿La escribes una vez, cambiando lo que quieras? |
| 10 | `best_hours` | ¿A qué hora del día tienes la cabeza más despejada? |
| 11 | `review_slot` | ¿Qué día y a qué hora vas a repasar la semana? |
| 12 | `reviewed` | Aquí está tu página en palabras. ¿Qué está mal o no suena a ti? Si nada, di que sí. |

## With no files (a plain chat)

Ask the same eleven questions in the same order, then read the plan back and ask the same one question. Give the plan as text: the goal, the purpose sentence as a first draft, the first step with its day and done-when, the if-then line, the clearest hours, the weekly review, the list of what is left for later, and the credit lines. Say plainly that the page and the saved log are made where files can be written, and that "finish my year plan" there will ask for these answers once more.
