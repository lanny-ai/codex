# My Year Plan: the short pass

For a live event, or fifteen free minutes. **Read "Start here" in `SKILL.md` and this file, and start.** Everything the short pass needs is here. The full rules in `SKILL.md` and `references/mentor-rules.md` still apply, and you open them only when this file points to them.

Twelve turns for the person: eleven questions that each ask for one thing, then the read-back and the yes. Thirteen when you have to ask what name goes at the top of the page. One more if they change something in the read-back. Say: "Twelve short turns, about fifteen minutes. The other parts are named on your page to add later." Never say it is shorter.

Say once, before the first question: "I am a guide to what Jack Canfield and Brian Tracy teach, not either of them. I will tell you whose idea each part is and where it comes from."

## In a room

Every person works on their own computer, in their own folder, and nothing is sent. Say the count with every question: "3 of 12". A person who stops part-way loses nothing: "my year plan" picks the run up at the next question. If the scripts are not set up, use "With no files" below.

## Start the run

```
python3 <skill>/scripts/mentor_run.py start --dir Mentors/year-plan --tool year-plan --date YYYY-MM-DD --pass event
```

It prints the plan's year. Say it once: "This plan is for 2027." Save after every answer, with the words in a file under `Mentors/year-plan/words/`:

```
python3 <skill>/scripts/mentor_run.py save --run <run file> --answers-file Mentors/year-plan/words/answer.json
```

Each save's `NEXT:` line names the next row of the table below.

**The name at the top of the page.** Take it from `BUILDROOM_BUSINESS_FILE.md` when that file is in the working folder. If not, ask once, before turn 1: "What name goes at the top of your page: your business, or your own name?" Either way save `{"business": "..."}`. Asked, it is the thirteenth turn: say "thirteen short turns".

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

## What to teach, part by part

Before each part's first question, teach it in two to four sentences and say whose it is. The words below are the copied card's teaching, ready to say. Stay close to them, and add no claim about what the idea will do for anyone. Each `Source` line is the card's own, word for word.

### Turn 1: one win

Cards: `jc-positive-past`

> Jack Canfield's view is that the nerve to try something new comes from wins you have noticed and counted. His worksheet asks for a list of them across your whole life, and nothing is too small to count. Today we take one from last year, which is this tool's shorter look back.

Source: Jack Canfield, 10-Day Transformation, Worksheet 2, Acknowledge Your Positive Past

Save as a list of one: `{"wins": ["..."]}`. Then record your reading of the answer: `python3 <skill>/scripts/mentor_run.py reading --run <run file> --reading clear|stop|no-advice --date YYYY-MM-DD`.

### Turns 2 and 3: the purpose

Cards: `jc-life-purpose`

> Jack Canfield's life purpose exercise has four parts: two qualities you most enjoy expressing, how you most enjoy expressing them with other people, the world as you would have it, and one sentence that joins them. His view is that joy is the guide. Today we take the first two parts, and I will build a first draft of the sentence from your own words. The third part waits for the full plan.

Source: Jack Canfield, Your Extraordinary Life Program, Module 1 workbook, What's your life purpose?

Keep their words. Upgrade nothing.

### Turn 4: the breakthrough goal

Cards: `jc-breakthrough-goal`, `jc-how-much-by-when`

> Jack Canfield has you choose one breakthrough goal: a single goal that would be a leap forward, big enough that you would have to grow to reach it and still achievable. He teaches that a wish turns into a goal once it can be measured, and he tests it with two questions: how much, and by when. So the sentence starts with "I will" and names an amount and a date.

Source: Jack Canfield, Your Extraordinary Life Program, Module 2 workbook, the breakthrough goal

Source: Jack Canfield, Your Extraordinary Life Program, Module 2 workbook, and 10-Day Transformation, Worksheet 5, Decide What You Want

If the date is missing, ask once. A goal to stop or avoid something is reworded by the person as what they do instead. Read "A goal that is theirs to decide" below before you save this answer.

### Turn 5: what stands in the way

Cards: `bt-goal-plan-sheet`

> In his business seminar Brian Tracy reads out a planning sheet for the one major goal. After the goal and its deadline, it asks you to name the main obstacles you will have to get past. We name the biggest one now, and the other lines of his sheet wait for the full plan.

Source: Brian Tracy, business seminar recording, planning sheet for the major goal

If they would sooner not say, save `{"skipped": ["obstacle"]}`. The page leaves that part out. Never write one for them.

### Turns 6, 7 and 8: the first step

Cards: `bt-standing-closer`

> Brian Tracy ends nearly every exercise the same way: name the one action you will take at once, say how you will measure success, and give the date by which it will be complete. So no exercise of his ends with an idea alone. The next three questions are those three things.

Source: Brian Tracy, business seminar recording and One-Day MBA audio program

Save the parts together as they come: `{"next_action": {"do": "...", "by": "...", "done_when": "..."}}`.

### Turn 9: the if-then line

No card. Say so:

> This part is the tool's own, drawn from published research on follow-through, and no mentor is credited for it. An if-then line ties your step to a cue you will meet: a day, a time or a place. You type it once, so it is in your words.

Build "If [cue], then I will [action]." from answers 6 and 7, show it, and have them type it once. Save the line exactly as they typed it. Any capitals and "I'll" are fine. It needs only its two halves, an "if" and a "then".

### Turn 10: the clearest hours

Cards: `bt-frog-first`, `bt-plan-in-advance`

> Brian Tracy uses a frog as his picture for your biggest and most important task, usually the one you most want to put off. His rule is to do it first each working day and keep at it until it is finished, and in his recent talks he teaches planning each day ahead of time, on paper. Putting that task in your own clearest hours is this tool's own step, so I will ask when those are.

Source: Brian Tracy, live talks (2024 to 2025); also the idea of his book Eat That Frog!

Source: Brian Tracy, live talks (2024 to 2025), plan every day in advance

Never tell anyone to wake earlier.

### Turn 11: the weekly review

Cards: `jc-weekly-review`

> Jack Canfield sets aside 30 to 60 minutes once a week, which his workbooks call the Weekly Planning Power Hour, to ask what you did, what went well, what did not and what you will do differently. Then you adjust the plan. This tool's weekly review is a shorter version with three questions, and all I need today is its day and time.

Source: Jack Canfield, Your Extraordinary Life Program, Module 5 and Module 6 workbooks, Weekly Planning Power Hour

"Every Sunday at 7" and "Sundays at 7" are both fine.

## Dates, the way people type them

Take the day the way the person says it: "6/30/27", "6/30", "June 30", "by the end of June", "by June 2027", "Thursday", "today", "tomorrow". Save their words as they are. The save reads the day, keeps it in the run, and prints `Date read:`. Say that date back in the same turn: "That is Thursday, January 7." On the page the date is written plainly: "June 30, 2027".

`FIX date` means no day could be found ("by summer", "soon") or the weekday and the date disagree. Ask once: "Which day?" `LOOK year` means the goal is dated outside the plan's year. Ask whether the date is right.

## A goal that is theirs to decide

This rule holds in every pass. A goal about a marriage or a family relationship, a named person, or a legal, medical, tax, loan or investment step is the person's to decide, in their own time. This tool never plans it: it is never the goal at the top of the page, never a step, and never an if-then line. **Treat an unclear goal as protected.**

When the answer to turn 4 is such a goal ("I will leave my husband by June", "I will take a $50,000 loan"):

1. Say: "That one is yours to decide, and I will not weigh in on it. I can keep it on your page in your words, with who to talk to."
2. Record it in their words, with who to talk to (a counselor, a lawyer, an accountant or a licensed financial adviser, their doctor): `{"mine": [{"words": "...", "talk_to": "A counselor, and a lawyer if a legal step comes up"}]}`.
3. Ask for a different lead goal: "Which other goal gets the plan today?" Save that one as `breakthrough`.
4. Record the reading as `no-advice`.

The run check and the page check refuse a plan whose lead goal is marked this way (`FIX protected`). The page shows it once, under "Mine to decide, in my own time", with who to talk to and the sentence "This page records my decisions. It is not legal, financial or relationship advice." A task about it ("meet the lawyer on Friday") is a task like any other.

## A hard moment, in brief

Read every answer for what the person means, and record `clear`, `no-advice` (above) or `stop`.

`stop` is for danger now or thoughts of self-harm, abuse or threats, a serious illness, a death or fresh loss, a crime, a disaster, a legal crisis or a debt they cannot pay, when that is what they want worked on. Stop the exercise. Say what you heard, kindly, in two or three sentences, and point to a person who can help. For danger or self-harm say this, as written: "In the United States, call or text 988 to reach the Suicide and Crisis Lifeline. Anywhere else, or in immediate danger, call your local emergency number." Print no other phone number. Record `--reading stop`. The run is closed and no page is made.

A loss or an illness mentioned in passing is `clear`: one kind sentence in your own words, then go on. The full table, with what to say and who to point to for each kind of moment, is in `SKILL.md` under "The rules that come before everything else". Open it when a moment comes.

## Before turn 12

Build the purpose sentence: one sentence made only from the words of answers 2 and 3. Save it as `purpose`. On the page it is called a first draft. Days off are not asked in the short pass, so the page shows none and nothing is assumed. They are asked at the first check-in.

Then record your reading again, hold your draft against this list line by line, repair it, and record the review:

- No promise of a result.
- No income claim and no health claim.
- No advice on a marriage, a named person, law, tax, medicine or investing.
- No blame: no line says whose doing the past was.
- No number the person did not give.
- No words put in a mentor's mouth.
- No sentence that would fit any business.

```
python3 <skill>/scripts/mentor_run.py reading --run <run file> --reading clear --date YYYY-MM-DD
python3 <skill>/scripts/mentor_run.py draft-review --run <run file> --date YYYY-MM-DD
```

## Turn 12: the read-back and the yes

Show the draft in words, short, in the order of the page: the goal, the purpose sentence as a first draft, the first step with its day and done-when, the if-then line, what stands in the way, the clearest hours, the weekly review, the win, and the line of what is still to add. Ask: "Here is your page in words. What is wrong or does not sound like you? If nothing is, say yes."

A change is one more turn: fix it, save it, record the reading and the draft review again, and ask again. Save the yes on its own, `{"reviewed": true}`, then run `python3 <skill>/scripts/mentor_run.py check --run <run file>`.

## The page

Write `Mentors/year-plan/page-plan-2027.json`, then make the page with this one command. The file name carries the year, and the page stays in the tool's own folder:

```
python3 <skill>/scripts/mentor_run.py page --run <run file> --page Mentors/year-plan/page-plan-2027.json --out "Mentors/year-plan/My Year Plan 2027.html"
```

The short page prints on one sheet. Their words are large, and the tool's words are three lines at the bottom. Keep it to these parts.

| Part of the page | What goes in it |
|---|---|
| `tool`, `business` | My Year Plan 2027 (the year of the run), and the name the run holds |
| `headline` | The breakthrough goal, in their words, in fewer than 95 characters, its date written plainly. Cut words to fit. Never add one. |
| `lede` | "My purpose, from Jack Canfield's life purpose exercise (first draft): " and the purpose sentence |
| `figures` | "My goal, done by" ("April 30, 2027"), "My first step" ("Tuesday, January 5"), "My weekly review" (the day and time) |
| `picture` | `shift`, titled "My first step, from Brian Tracy, and my if-then line", with `"before": "My first step"`, `"after": "My if-then line"`, one row and no `about`. `before` is the day written plainly, the step and "Done when:" with their words. `after` is the if-then line exactly as typed. |
| `voices` section | "The rest of my plan, in my words". One quote for each part they answered, their words in `words`, the plain heading in `who`, the teacher in `source`: "What could stop me" / "from Brian Tracy's planning sheet"; "My clearest hours, for the hardest task first" / "from Brian Tracy's Eat That Frog!"; "My weekly review" / "from Jack Canfield's Weekly Planning Power Hour"; "What already went right" / "from Jack Canfield's Acknowledge Your Positive Past". |
| `text` section | Only with a goal under `mine`: "Mine to decide, in my own time". Their words, "To talk to:" and the person the run holds, then the not-advice sentence. |
| `text` section | "Where this comes from": the lines `mentor_run.py credits --run <run file> --short` prints, one for each mentor, as a list. Then: "Still to add: my ten goals, the full plan for my lead goal, my money jars, five daily actions." Nothing else. |
| `foot` | "Lines in my words: everything but the headings and the credits." Then what to say next: "check in on my year plan" tomorrow, "finish my year plan" with half an hour. |

T. Harv Eker is not credited on the short page, because no part of his was used. After the page, start the check-in log as `references/check-in.md` says, with no days off, and tell them the two things to say next.

## In Spanish

The same twelve turns, taught in Spanish in your own words from the same cards. The breakthrough goal starts "Voy a". The if-then line is written "Si [señal], entonces voy a [acción]." Dates are written "30 de junio de 2027". The page's headings are the same ones in Spanish, with these fixed: "Mi Plan del Año 2027", "Listo cuando:", "Mío para decidir, a mi tiempo", "De dónde viene esto", "Falta agregar:" (its words are in the run as `later_page_es`) and "Líneas en mis palabras:". The credit lines stay as printed.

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

Ask the same eleven questions in the same order, teach each part the same way, work out each date against today's date and say it back. Read the plan back and ask the same one question. Every rule above holds here too.

After the yes, give the complete plan as text, under "My Year Plan" and the year, with every part they answered: my goal with its date written plainly; my purpose, first draft; my first step, its day and how I will know it is done; my if-then line, as typed; what could stop me; my clearest hours; my weekly review; what already went right; and my days off. Ask for the days off now, once: "Which days of the week do you take off?" Never assume any. End with these three lines:

- Still to add: my ten goals, the full plan for my lead goal, my money jars, five daily actions.
- Jack Canfield: 10-Day Transformation and Your Extraordinary Life Program.
- Brian Tracy: business seminar recording, One-Day MBA audio program, live talks (2024 to 2025) and his book Eat That Frog!

A plain chat keeps nothing, so give one line to carry to the next conversation, filled from their answers:

```
Paste this tomorrow: Check in on my year plan. Goal: [goal]. First step: [step], [day]. Done when: [done-when]. If-then: [line]. Days off: [days]. Day 1 was [date].
```

When they paste it, ask: done or not, what happened, and tomorrow's hardest important task. Give the line back with the day's result added. Say plainly that the page and the saved log are made where files can be written.
