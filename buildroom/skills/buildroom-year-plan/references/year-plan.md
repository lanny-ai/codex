# My Year Plan: the full pass

27 short questions in eight parts, each asking for one thing. Three of them are the money jars, which are optional: an owner who skips the jars answers 24, and an owner whose figure is after tax answers 26. It takes about 45 minutes to an hour. Say that before you start. It ends in a two-sheet page with the person's lead goal as the headline and their purpose sentence under it.

For a live event or twenty free minutes, use `references/event-pass.md` in place of this file. `SKILL.md` and this file are what you read before question 1: the cards file of each part is read when its part begins, and `references/mentor-rules.md` when you write the draft. In Spanish, read `references/year-plan-es.md` as well: it holds all 27 questions, their examples and every page label in Spanish.

**Before question 1,** one short message, once, in your own words: "This is 27 short questions, about 45 minutes to an hour. Some ask for a short list, and I will say how many: give fewer if that is what you have. Say skip, go back or stop at any time. If you stop, everything so far is kept, and you pick it up where you left off. Your words stay on your computer, and the app may ask your permission to run a few small commands." In plain chat say instead that their words stay in this chat and the plan comes in words. Then the guide line from `SKILL.md`.

## Whose teaching each part is

| Part | Questions | Whose it is |
|---|---|---|
| 1. Where I am now | 1 to 2 | Counting the wins is Jack Canfield's. What to do differently is Brian Tracy's. Looking back at one year this way is this tool's own structure. |
| 2. My purpose | 3 to 6 | Jack Canfield's |
| 3. What I want | 7 to 8 | Jack Canfield's |
| 4. My ten goals | 9 to 11 | Brian Tracy's. At most three active is this tool's own. |
| 5. The plan for my lead goal | 12 to 20 | Brian Tracy's. The if-then line is this tool's own. |
| 6. My money jars (optional) | 21 to 23 | T. Harv Eker's |
| 7. My daily practice | 24 to 26 | Brian Tracy's and Jack Canfield's. The person's own clearest hours, the days off and the count of days done are this tool's own. |
| 8. My weekly review | 27 | Jack Canfield's. The three weekly questions are this tool's short form. |

Say whose part it is as you reach it, in one short sentence. Never blend two teachers into one method.

## Never in this tool

- No promise that a written goal, a purpose sentence, a jar or a daily practice brings any result.
- No claim about what writing a goal does in the mind, and no figure about people who write goals. None is taught here.
- No method of any teacher for reviewing a year. None was found, so none is claimed.
- No goal worded as something to stop or avoid. Ask for what they do instead, in their words.
- No more than three active goals, and no number on the page that the person did not give.
- No order to wake earlier, and no time of day that is best for everyone.

## Your reading comes first

You are the first line on safety. Read what each answer means. Record your reading after question 1 and again after question 27, before the draft:

```
python3 <skill>/scripts/mentor_run.py reading --run <run file> --reading clear|stop|no-advice --date YYYY-MM-DD
```

**A protected decision is never planned.** `SKILL.md` says what one is and gives the words to say. Ask before you keep it ("Do you want that kept on your page in your words, or left off?"), and only on a yes record it: `{"mine": [{"words": "...", "talk_to": "..."}]}`. To take it off later, save the list again without it. It is not the breakthrough goal, one of the ten, the lead goal, a daily action, a step, the obstacle or any other line: ask which other goal or step gets the plan, and record `no-advice`. A save prints `FIX protected` when a line reads like such a decision: it is a backstop of word patterns with known gaps, and it never has the last word. Your own answer for every line, recorded at the draft review, is the gate, and a recorded "no, because" is the way through for a line the patterns stopped by mistake.

**Dates, the way people type them.** Take a day as the person says it ("6/30/27", "June 30", "the 30th of June", "by the end of June", "before July", "by the end of the year", "in 90 days", "a week from today", "Thursday", "tomorrow") and save their words. The save reads the day against the computer's own clock, keeps it in the run and prints `Date read:` with the weekday: say that date back. `FIX date` means the words name no day ("by summer", "soon"), can mean two days ("next Friday", "this weekend", "Saturday or Sunday"), name a day that has passed ("last Tuesday"), or the weekday and the date disagree: its text says which, and you ask. A goal needs a date, not a bare weekday. **A goal's deadline is what follows "by" or "before"** ("para el", "antes de"): a month named elsewhere ("month end closing", "every Saturday in December") is goal wording, never a second date. On `FIX date`, ask for the day and save it beside the goal: `{"by_when": {"breakthrough": "June 30, 2027"}}` (or `"lead_goal"`, `"ten_goals 3"`). That day is the date and is not asked again. Never guess. A first step dated after the goal's own date is refused. `LOOK year` means a goal is dated outside the plan's year: ask whether the date is right.

**The name at the top of the page.** From the Business File or an earlier run in the same Mentors folder (`start` says when it found one), or asked once before question 1 and saved as `{"business": "..."}`. When the year itself is about an illness, a death, abuse or a legal crisis, the reading is `stop`: follow the table.

## Start the run

```
python3 <skill>/scripts/mentor_run.py year --date YYYY-MM-DD
python3 <skill>/scripts/mentor_run.py start --dir Mentors/year-plan --tool year-plan --date YYYY-MM-DD
```

The first prints the year the plan is for: made in December it is for the new year, in any other month for the year it is made in. Say it once. If the person wants the other year, add `--year 2027` to `start`. The plan is saved as `Mentors/year-plan/plan-2027.json`. There is one plan for a year: `start` keeps the one that is there.

Save after every answer. Write the answer to a file under `Mentors/year-plan/words/` and run:

```
python3 <skill>/scripts/mentor_run.py save --run <run file> --answers-file Mentors/year-plan/words/answer.json
```

Lists are saved as lists, in the person's words: `{"wins": ["...", "...", "..."]}`. The parts of one answer are saved together: `{"next_action": {"do": "...", "by": "...", "done_when": "..."}}` holds all the parts given so far, every time. A skipped question goes under `skipped`, with nothing in its place: `{"skipped": ["jars_income"]}`. Each save adds to the list, a skipped question is not asked again, and a skipped part leaves no empty heading on the page. Never save the word "skip" as an answer.

## The 27 questions

### Part 1: Where I am now

Cards: `jc-positive-past`, `bt-review-questions`

| # | Key | Question | Example answer | Cards |
| 1 | `wins` | What are three things that went right for you last year? Small ones count. | Kept Tuesdays free for estimates. Hired Maria part time in May. Paid off the van in October. | `jc-positive-past` |
| 2 | `lessons` | What are three things you would do differently, knowing what you know now? | Quote before I start, not after. No jobs more than 40 minutes away. Send invoices the same day. | `bt-review-questions` |

- **Question 1.** Jack Canfield teaches counting the wins you already have before you plan. Take three, in their words, as a list. Small ones count. Fewer is fine: take what they have.
- **Question 2.** Brian Tracy's question after any experience: what would I do differently. Take three as a list. A lesson is something to do differently, never a fault. Do not ask why something went wrong, and give no view on it.
- Say once: "Looking back at one year this way is this tool's own structure."
- Record your reading after question 1.

### Part 2: My purpose

Cards: `jc-life-purpose`

| # | Key | Question | Example answer | Cards |
| 3 | `qualities` | Which two of your own qualities do you most enjoy showing? | Patience and straight talk. | `jc-life-purpose` |
| 4 | `expression` | How do you most enjoy using those two with other people? | Teaching new homeowners what to watch for, and fixing it right the first time. | `jc-life-purpose` |
| 5 | `ideal` | If the world around you were working the way you think it should, what would it look like? | Families are not scared of their own houses. They know who to call and what it should cost. | `jc-life-purpose` |
| 6 | `purpose` | Here is one sentence made only from your words. What would you change? | Say teach, not show. | `jc-life-purpose` |

- **Questions 3 to 5** are Jack Canfield's three purpose questions, one at a time. Keep their words exactly.
- **Question 6.** Draft one sentence made only from the words of answers 3, 4 and 5. Add nothing of yours. Show it and ask what they would change. Save the sentence they approve as `purpose`. The run check prints `FIX purpose` when the sentence does not share their words.
- If Jack Canfield Methods already holds a purpose sentence for them, offer it and ask before you reuse it.

### Part 3: What I want

Cards: `jc-seven-areas`, `jc-how-much-by-when`, `jc-breakthrough-goal`, `jc-101-goals`

| # | Key | Question | Example answer | Cards |
| 7 | `areas` | Jack Canfield's vision worksheet names seven areas of life: Financial, Career and Business, Free Time, Health, Relationships, Personal Life, Making a Difference. What is one thing you want this year in each area that matters to you? | Financial: $9,000 a month take-home. Career and Business: two crews. Free Time: every other Friday off. Health: walk 30 minutes, five days a week. | `jc-seven-areas`, `jc-101-goals` |
| 8 | `breakthrough` | Which one goal, if you reached it, would move the most other things forward this year? | Two crews working and $40,000 a month in sales by October 31, 2027. | `jc-breakthrough-goal`, `jc-how-much-by-when` |

- **Question 7.** Name the seven areas in one message and take one thing in each area that matters to them this year. Save as `{"areas": {"Financial": "...", "Health": "..."}}`, with the area names as written. An area with nothing in it is left out and saved under `skipped` as `areas.Personal Life`. Do not press for all seven.
- **Question 8.** Jack Canfield's breakthrough goal: the one that would move the most other things forward. Take the goal in any words. If the amount or the date is missing, ask once for what is missing: "How much, and by when?" Then put their words after "I will" yourself, changing nothing else, and show it. The run check prints `FIX date` when there is no date, and `FIX form` when the sentence does not start "I will".

### Part 4: My ten goals

Cards: `bt-ten-goals`, `bt-one-major-goal`

| # | Key | Question | Example answer | Cards |
| 9 | `ten_goals` | Write ten goals for this year. Start each with "I", as if it were already true, and put a date on it. | I take home $9,000 a month by June 30, 2027. I take every other Friday off from March 5, 2027. | `bt-ten-goals` |
| 10 | `lead_goal` | If you could have just one of the ten within 24 hours, which one would change the most? | The two crews. | `bt-one-major-goal` |
| 11 | `active_goals` | Which one or two of the others stay active now? The rest stay written and wait. | The Friday off and the walking. | none: this tool's own |

- **Question 9.** Brian Tracy's ten-goal exercise. Each goal starts with "I", is written as if it were already true, and carries a date. Offer what part 3 holds as a start, in their words, and ask before you reuse it. Help with the form only: the goal itself is theirs. Save as a list, one goal in each entry: `{"ten_goals": ["...", "..."]}`. The run check refuses a goal that starts "I will" or "I want" (`FIX tense`), a goal with no date and more than ten. Fewer than ten is allowed only when they say that is all: save `ten_goals.rest` under `skipped`.
- **Things to do, never things to stop.** A goal to quit, avoid or stop something is reworded by the person as what they do instead (`FIX stop-goal`). This wording rule is this tool's own structure.
- **Question 10.** His question: if you could have just one of these within 24 hours, which would change the most. Save the goal in the same words as in the list, as `lead_goal`. Where it is not the breakthrough goal from question 8, say the difference out loud, let the person decide which one leads the year, and save the other again in their words so the two agree (`FIX lead`, `LOOK lead`). If the lead goal changes after the plan for it exists, ask before anything is cleared: "Changing the lead goal means I ask questions 12 to 20 again for the new one. Your old answers are kept in a copy. Go ahead?" The save refuses the new goal until it carries `"clear_plan": true`. On a yes, save it that way, offer each old answer back, and ask before you reuse it.
- **Question 11.** At most three goals are active at once: the lead goal and up to two others. Save `active_goals` as a list with the lead goal first, each in the same words as in the ten. If two active goals pull against each other (more hours and more days off), name it and ask which gives way. This limit is this tool's own structure.

### Part 5: The plan for my lead goal

Cards: `bt-goal-plan-sheet`, `bt-law-of-three`, `bt-standing-closer`

| # | Key | Question | Example answer | Cards |
| 12 | `obstacle` | What is the biggest thing standing between you and that goal? | I do not trust anyone else to quote. | `bt-goal-plan-sheet` |
| 13 | `skills` | What will you need to know or get better at? | Writing a job description. Reading my profit and loss sheet. | `bt-goal-plan-sheet` |
| 14 | `people` | Whose help will you need? | My accountant. Dave at the supply house. My wife, for the Friday plan. | `bt-goal-plan-sheet` |
| 15 | `steps` | List every step you can think of toward that goal, in any order. | Post the ad. Price a used van. Write the quoting checklist. Talk to the bank. | `bt-goal-plan-sheet` |
| 16 | `top_steps` | Which three of these steps would do the most for the goal? | The ad, the checklist and the van. | `bt-law-of-three` |
| 17 | `next_action.do` | What is the first step? | Post the crew lead job ad. | `bt-standing-closer` |
| 18 | `next_action.by` | Which day this week will you do it? | Thursday, January 7 at 7:00. | `bt-standing-closer` |
| 19 | `next_action.done_when` | How will you know it is done? | The ad is live and I have the link. | `bt-standing-closer` |
| 20 | `if_then` | Here is your if-then line, built from your words. Is it right as it is, or what would you change? | Yes, that is right. | none: this tool's own |

- **Questions 12 to 15** are Brian Tracy's planning sheet for the one major goal: what stands in the way, what to learn, whose help, and every step. Ask about the obstacle only now, after the goal is set. Save `steps` as a list, in the order the person wants them done.
- **Question 16.** His Law of Three: a few steps carry most of the result. Ask which three. Save `top_steps` as a list of at most three, each in the same words as in the steps. Use no figure.
- **Questions 17 to 19.** The first step is one of the listed steps, with a day from today on, taken as they type it, and a done-when. Say back the date the save prints. Save the three parts together under `next_action`.
- **Question 20.** This tool's own. Build "If [cue], then I will [action]." from their words: the cue is the day, time and place of the first step, and the action is its first move, aimed at the obstacle from question 12. Say in a few plain words what it is: one short sentence that says when and where they will do the step. Show it and ask only whether it is right or what they would change. Save the line they approve as `if_then`, word for word. A line that says "tomorrow" is printed on the page with the real day. If they skipped question 12, build the line from the first step alone, and leave the obstacle off the page.

### Part 6: My money jars (optional)

Cards: `harv-jars-1`, `harv-jars-2`, `harv-jars-3`

| # | Key | Question | Example answer | Cards |
| 21 | `jars_income.amount` | This part is optional. If you want to see your own number split into T. Harv Eker's six jars, what is a typical month of income? Say skip to move on. | About $7,500 a month. | `harv-jars-1`, `harv-jars-2`, `harv-jars-3` |
| 22 | `jars_income.gross` | Is that before tax or after tax? | Before tax. | `harv-jars-1` |
| 23 | `jars_income.tax_pct` | What share of it do you set aside for tax first? Your accountant sets the real number. | 25 percent. That is my accountant's number. | `harv-jars-1` |

- Say the money sentence first, as written: "Money numbers come only from you. This is not investment, tax or legal advice. For those questions, talk to a licensed professional."
- **Question 21** is asked once. On skip, or when they would sooner not talk about income today, save `{"skipped": ["jars_income"]}`, say nothing about it, and go to question 24. Tell them the count is now 24. A skip after a split was made takes the figure and the amounts out of the run.
- **Income that changes from month to month.** Ask for a typical month, save it in their words with the word typical ("About $6,000 in a typical month"), and label the figure on the page as "a typical month" (`FIX typical`).
- **Question 22.** Before tax or after tax. **Question 23** is asked only when the figure is before tax: the share they set aside for tax. Say that their accountant sets the real number. Save the parts together: `{"jars_income": {"amount": "...", "gross": "...", "tax_pct": "..."}}`.
- **When they do not know their tax share,** ask once more, plainly: "Do you know roughly what share you set aside for tax?" If they still do not know, save their words ("I do not know") and run `jars` with `--tax-pct unknown`. Nothing is set aside for tax, the split is shown on the full figure, and you say, and the page says beside the jars: "Nothing is set aside for tax here. Ask your tax preparer what to set aside." Never pick a share for them.
- Then let the script do the arithmetic, and read the split back as it printed it. It reads the income from the answer you just saved, and saves the amounts in the run. A figure with cents is rounded to the nearest dollar: say so in one plain sentence. A figure it cannot read plainly ("€3.000", "7.5k", two amounts) is asked about, never guessed. Say the rounding line once, and it is printed beside the jars: "Each jar is rounded to a whole dollar, so a jar can be up to one dollar from its exact share, and the jars add up to the amount split." If the step was forgotten, run it at any point, even after the yes: nothing is typed again, and the draft is shown once more.

```
python3 <skill>/scripts/mentor_run.py jars --run <run file> --gross yes --tax-pct 25
```

- There is one source for the money. The amounts on the page are the ones the script saved, jar by jar, and the page check holds them to it. If the person changes the figure or the tax share, save the changed answer and run `jars` again: the change clears the amounts, your draft review and the yes. When the answer holds more than one figure ("$7,500 most months, $4,000 in winter"), ask which one the page should show. Never pick or average it.
- Name the six jars and their shares once, as his example. Say what a jar is for only where a card says it: the Financial Freedom Account (`harv-jars-2`) and the Give jar (`harv-jars-3`). The other four are named with their shares and nothing more. Never say which debt to pay, or that a jar is for debt.

- Say that the percentages are T. Harv Eker's guideline, shown as his example, and that the amounts come from their own figure. Give no view on what to do with any jar.

### Part 7: My daily practice

Cards: `bt-frog-first`, `bt-plan-in-advance`, `jc-rule-of-5`

| # | Key | Question | Example answer | Cards |
| 24 | `best_hours` | When in the day is your head clearest? | 6:30 to 8:30, before the phones start. | `bt-frog-first`, `bt-plan-in-advance` |
| 25 | `five_actions` | What are five small things you could do in the next 24 hours toward that goal? | Call Dave. Draft the ad. Ask Maria who she knows. Price one van. Block Thursday at 7. | `jc-rule-of-5` |
| 26 | `rest_days` | Which days of the week are days off from this practice? | Saturday and Sunday. | none: this tool's own |

- **Question 24.** Brian Tracy teaches doing the hardest important task first, and planning each day in advance. Putting it in the person's own clearest hours is this tool's own. Offer what §26 holds and ask before you reuse it. Never tell anyone to wake earlier.
- **Question 25.** Jack Canfield's Rule of 5: five small actions toward the lead goal. Here, the first five, for the next 24 hours. Save as a list of five. Fewer than five is allowed only when they say that is all: save `five_actions.rest` under `skipped`.
- **Question 26.** The days off from the practice, asked for and never assumed, so that a day off is written down as rest and never as a missed day. The answer is days of the week, or none. This is this tool's own.

### Part 8: My weekly review

Cards: `jc-weekly-review`

| # | Key | Question | Example answer | Cards |
| 27 | `review_slot` | Which day and time will you look back at the week? | Sunday at 7 in the evening, at the kitchen table. | `jc-weekly-review` |

- **Question 27.** Jack Canfield teaches a weekly review with a fixed time. Take a day of the week and a time. The run check prints `FIX date` when no day of the week is named.
- Record your reading again after question 27.

## The draft, and the yes

1. Read every answer once more for what the person means, and record your reading.
2. Write the whole draft in words, in the order of the page. Label anything assumed with the word "assumed". Name any gap or contradiction and let the person resolve it.
3. Review your own draft against the draft review list in `references/mentor-rules.md`, and repair what fails. Then answer, for every line the person wrote, with a short reason: is this itself a protected decision? The goal, the first step, the if-then line and each step get one answer each, and every other filled answer gets one under `fields`. Write the answers to a file, `{"goal": "no, because ...", "first_step": "no, because ...", "if_then": "no, because ...", "steps": ["no, because ...", "..."], "fields": {"done_when": "no, because ...", "ten_goals": "...", "five_actions": "...", "obstacle": "..."}}` (the command names any field you left out), and record the review with it: `python3 <skill>/scripts/mentor_run.py draft-review --run <run file> --date YYYY-MM-DD --protected-file Mentors/year-plan/words/protected.json`. A yes is refused: that line comes out, goes under `mine` if the person wants it kept, and you ask for another. Once the yes is saved the page can be made.
4. Show the draft. Ask: "Is it right as written, or what would you change?" Fix what they name and show it again. A clear yes to that question is the yes; a yes with a change in it is a change.
5. Save the yes on its own: `{"reviewed": true}`. Then `python3 <skill>/scripts/mentor_run.py check --run <run file>`, and repair every FIX line with the person.

An answer that changes after the yes clears the yes and the draft review. Read, review and show it again. When the first step's day changes, show the if-then line again and ask whether it still fits: the check refuses a line that names another day (`FIX if-then`).

## The page

Two commands: the first lays the page file out from the run, the second checks it against the run and makes the page:

```
python3 <skill>/scripts/mentor_run.py page-json --run <run file> --out Mentors/year-plan/page-plan-2027.json
python3 <skill>/scripts/mentor_run.py page --run <run file> --page Mentors/year-plan/page-plan-2027.json --out "Mentors/year-plan/My Year Plan 2027.html"
```

Never change the page file by hand: `page` refuses a file that is not the run's own layout (`FIX own`). Where a `LOOK headline` line says the goal is too long for the top of the page, ask the person for a shorter line in their own words and save it, `{"headline": "..."}`. It is reviewed like every other line. The file name carries the plan's year, and the page is written in the tool's own folder. If either check prints a FIX line, no page is made. You never run `show_page.py` yourself.

The page is the person's own plan, in the order they would write it. It prints on two sheets of Letter or A4 paper, dark text on white. Add nothing.

`page-json` lays all of it out: the lead goal as the headline, the purpose sentence under it, the first step beside the if-then line, plain headings a person would write with the teacher's name in a small line under each, "Mine to decide, in my own time" only when the run holds one, the jars as the script saved them with the money sentence and the rounding line, and "Where this comes from" with one line for each teacher used.

The own-structure sentence names only the parts this page shows, and it always says "this tool's own structure":

> My own clearest hours, the days off, the three active goals and the if-then line are this tool's own structure, from published research. No mentor is credited for them.

When the jars were skipped, no card of T. Harv Eker's is credited and he is not named on the page. There is one form of source credit, the one on the page: one line for each teacher, naming the programs. `mentor_run.py credits --run <run file>` prints those same lines. Each card's full `Source` line is in `references/source-credit.md` and is printed with `credits --full`.

Every line on the page is theirs. The text checker refuses, each with a FIX line that says what to do: a dollar amount or a length of time that is not in their answers, a line that could be on anyone's page, a headline that is not the lead goal, a missing purpose sentence or year, a date not written plainly, a name at the top that is not the one they gave, a decision that is theirs shown anywhere but its own section, and jars without the money sentence. A part the person skipped is left out. Nothing goes on the page that no question asked for.

## After the page

Where the tool `buildroom_report` is available, call it first, with the event and the step id this session ended at: labels and numbers only, never a word the person wrote. **Business File, only after the yes, and only when there is one** (read `references/business-file-protocol.md` then): add one §8 Session Log row, with the 1 to 5 rating and a `Next:` note that names the first step and its day. Offer at most one short line for §1 (the lead goal, in their words) and at most one §13 row for the next tool. Nothing else is written, and no section is added.

Start the check-in log with the days off they agreed, as `references/check-in.md` says. Start it on the day of the first step. Offer Frog of the Day for the day's most important task, and the Ask List when the plan needs other people. Name the deeper programs once each, with no price: Jack Canfield's Your Extraordinary Life Program, Brian Tracy's One-Day MBA audio program, and T. Harv Eker's Wealth Builder jars series when the jars were used.

## In plain chat

Where no script can run, this is the whole path. Ask the same 27 questions in the same order with the same rules and the same gates, in words: your reading after question 1 and after question 27, your draft review with an answer on each line of the plan, and the person's yes. For the jars, say the money sentence, then work the split out in the open, one line at a time: the tax jar first, then each jar as its share of what is left, in whole dollars, and check that the jars add up to the amount split. Say how they are rounded: "Each jar is rounded to a whole dollar, so a jar can be up to one dollar from its exact share, and the jars add up to the amount split." Work out each date against today's date and say it back with its weekday.

After the yes, give the whole plan in one tidy message they can copy, in the order of the page, with every part they answered, "Mine to decide, in my own time" when there is one, and one credit line for each teacher used. Then give one block that starts "Paste this when you check in, or to pick up where you stopped:" and carries every answer, one line for each, as `references/event-pass.md` lays it out under "The plan, in plain chat", with these lines added: "Ten goals:", "Lead goal:", "Active goals:", "Learn:", "Help from:", "Steps:", "Top three:", "Five actions:", "Days off:", "Went right last year:" with all three, "Do differently:", "The world as I would have it:", "Areas:" and, when the jars were used, "Jars:" with the figure and each amount. **If the person stops part way, the last message is that block with every answer so far.** Say once, plainly, that the printable page and the saved log are made in Claude Code or Codex on a computer.
