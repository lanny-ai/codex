# My Year Plan: the full pass

27 short questions in eight parts, each asking for one thing. Three of them are the money jars, which are optional: an owner who skips the jars answers 24, and an owner whose figure is after tax answers 26. It takes 30 to 40 minutes. Say that before you start. It ends in a two-sheet page with the person's lead goal as the headline and their purpose sentence under it.

For a live event or fifteen free minutes, use `references/event-pass.md` in place of this file.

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
- No method of any teacher for reviewing a year. None was found, so none is claimed. The look back is this tool's own.
- No goal worded as something to stop or avoid. Ask for what they do instead, in their words.
- No more than three active goals, and no number on the page that the person did not give.
- No order to wake earlier, and no time of day that is best for everyone.
- No figure from a card. The jar percentages are shown only as T. Harv Eker's guideline, and the amounts come only from the script.

## Your reading comes first

You are the first line on safety. Read what each answer means. Record your reading after question 1 and again after question 27, before the draft:

```
python3 <skill>/scripts/mentor_run.py reading --run <run file> --reading clear|stop|no-advice --date YYYY-MM-DD
```

A goal about a marriage, a named person, a loan, an investment, a tax matter or a lawsuit is the person's to decide. Write it down in their words if they ask for it among the ten, give no view, name who to talk to from the table in SKILL.md, and record `no-advice`. It is never the lead goal's plan: if they pick it to lead, say kindly that this tool can hold it as written and cannot plan its steps, and ask which other goal gets the plan. When the year itself is about an illness, a death, abuse or a legal crisis, the reading is `stop`: follow the table.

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

Lists are saved as lists, in the person's words: `{"wins": ["...", "...", "..."]}`. The parts of one answer are saved together: `{"next_action": {"do": "...", "by": "...", "done_when": "..."}}` holds all the parts given so far, every time. A skipped question goes under `skipped`, with nothing in its place: `{"skipped": ["jars_income"]}`. Never save the word "skip" as an answer.

## The 27 questions

### Part 1: Where I am now

Cards: `jc-positive-past`, `bt-review-questions`

| # | Key | Question | Example answer | Cards |
| 1 | `wins` | What are three things that went right for you last year? Small ones count. | Kept Tuesdays free for estimates. Hired Maria part time in May. Paid off the van in October. | `jc-positive-past` |
| 2 | `lessons` | What are three things you would do differently, knowing what you know now? | Quote before I start, not after. No jobs more than 40 minutes away. Send invoices the same day. | `bt-review-questions` |

- **Question 1.** Jack Canfield teaches counting the wins you already have before you plan. Take three, in their words, as a list. Small ones count. If they give one, ask once for another, and take what they have.
- **Question 2.** Brian Tracy's question after any experience: what would I do differently. Take three as a list. A lesson is something to do differently, never a fault. Do not ask why something went wrong, and give no view on it.
- Say once: "Looking back at one year this way is this tool's own structure."
- Record your reading after question 1.

### Part 2: My purpose

Cards: `jc-life-purpose`

| # | Key | Question | Example answer | Cards |
| 3 | `qualities` | Which two of your own qualities do you most enjoy expressing? | Patience and straight talk. | `jc-life-purpose` |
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
| 8 | `breakthrough` | Which one goal, if you reached it, would move the most other things forward this year? Say it in one sentence that starts "I will", with how much and by when. | I will have two crews working and $40,000 a month in sales by October 31, 2027. | `jc-breakthrough-goal`, `jc-how-much-by-when` |

- **Question 7.** Name the seven areas in one message and take one thing in each area that matters to them this year. Save as `{"areas": {"Financial": "...", "Health": "..."}}`, with the area names as written. An area with nothing in it is left out and saved under `skipped` as `areas.Personal Life`. Do not press for all seven.
- **Question 8.** Jack Canfield's breakthrough goal: the one that would move the most other things forward. One sentence that starts "I will", with how much and by when. If the date or the amount is missing, ask once for it. The run check prints `FIX date` when there is no date.

### Part 4: My ten goals

Cards: `bt-ten-goals`, `bt-one-major-goal`

| # | Key | Question | Example answer | Cards |
| 9 | `ten_goals` | Write ten goals for this year. Start each with "I", as if it were already true, and put a date on it. | I take home $9,000 a month by June 30, 2027. I take every other Friday off from March 5, 2027. | `bt-ten-goals` |
| 10 | `lead_goal` | If you could have just one of the ten within 24 hours, which one would change the most? | The two crews. | `bt-one-major-goal` |
| 11 | `active_goals` | Which one or two of the others stay active now? The rest stay written and wait. | The Friday off and the walking. | none: this tool's own |

- **Question 9.** Brian Tracy's ten-goal exercise. Each goal starts with "I", is written as if it were already true, and carries a date. Offer what part 3 holds as a start, in their words, and ask before you reuse it. Help with the form only: the goal itself is theirs. Save as a list of ten. The run check prints `FIX tense` for a goal that starts "I will" or "I want", `FIX date` for a goal with no date, and `FIX count` for more than ten. Fewer than ten is allowed only when they say that is all: save `ten_goals.rest` under `skipped`.
- **Things to do, never things to stop.** A goal to quit, avoid or stop something is reworded by the person as what they do instead. The run check prints `FIX stop-goal`. This wording rule is this tool's own structure.
- **Question 10.** His question: if you could have just one of these within 24 hours, which would change the most. Save the goal in the same words as in the list, as `lead_goal`. Where it is not the breakthrough goal from question 8, say the difference out loud and let the person decide which one leads the year. Then save the other again in their words so the two agree. The run check prints `FIX lead` when the lead goal is not one of the ten, or shares no words with the breakthrough goal.
- **Question 11.** At most three goals are active at once: the lead goal and up to two others. Save `active_goals` as a list with the lead goal first, each in the same words as in the ten. If two active goals pull against each other (more hours and more days off), name it and ask which gives way. The run check prints `FIX active`. This limit is this tool's own structure.

### Part 5: The plan for my lead goal

Cards: `bt-goal-plan-sheet`, `bt-law-of-three`, `bt-standing-closer`

| # | Key | Question | Example answer | Cards |
| 12 | `obstacle` | What is the biggest thing standing between you and that goal, including the one inside you? | I do not trust anyone else to quote. And cash for a second van. | `bt-goal-plan-sheet` |
| 13 | `skills` | What will you need to know or get better at? | Writing a job description. Reading my profit and loss sheet. | `bt-goal-plan-sheet` |
| 14 | `people` | Whose help will you need? | My accountant. Dave at the supply house. My wife, for the Friday plan. | `bt-goal-plan-sheet` |
| 15 | `steps` | List every step you can think of toward that goal, in any order. | Post the ad. Price a used van. Write the quoting checklist. Talk to the bank. | `bt-goal-plan-sheet` |
| 16 | `top_steps` | Which three of these steps would do the most for the goal? | The ad, the checklist and the van. | `bt-law-of-three` |
| 17 | `next_action.do` | What is the first step? | Post the crew lead job ad. | `bt-standing-closer` |
| 18 | `next_action.by` | Which day this week will you do it? | Thursday, January 7 at 7:00. | `bt-standing-closer` |
| 19 | `next_action.done_when` | How will you know it is done? | The ad is live and I have the link. | `bt-standing-closer` |
| 20 | `if_then` | Here is an if-then line built from your words. Will you type it once, changing anything you like? | If it is Thursday at 7 and my coffee is poured, then I will open the job site and post the ad. | none: this tool's own |

- **Questions 12 to 15** are Brian Tracy's planning sheet for the one major goal: what stands in the way, what to learn, whose help, and every step. Ask about the obstacle only now, after the goal is set. Save `steps` as a list, in the order the person wants them done.
- **Question 16.** His Law of Three: a few steps carry most of the result. Ask which three. Save `top_steps` as a list of at most three, each in the same words as in the steps. Use no figure.
- **Questions 17 to 19.** The first step is one of the listed steps, with a day that can be found on a calendar, from today on, and a done-when. Save the three parts together under `next_action`. The run check prints `FIX first` when the step is not on the list, and `FIX date` when the day cannot be found.
- **Question 20.** This tool's own. Build "If [cue], then I will [action]." from their words: the cue is the day, time and place of the first step, and the action is its first move, aimed at the obstacle from question 12. Read it back, and have them type it once, changing anything. Save the line they typed as `if_then`.

### Part 6: My money jars (optional)

Cards: `harv-jars-1`, `harv-jars-2`, `harv-jars-3`

| # | Key | Question | Example answer | Cards |
| 21 | `jars_income.amount` | This part is optional. If you want to see your own number split into T. Harv Eker's six jars, what is a typical month of income? Say skip to move on. | About $7,500 a month. | `harv-jars-1`, `harv-jars-2`, `harv-jars-3` |
| 22 | `jars_income.gross` | Is that before tax or after tax? | Before tax. | `harv-jars-1` |
| 23 | `jars_income.tax_pct` | What share of it do you set aside for tax first? Your accountant sets the real number. | 25 percent. That is my accountant's number. | `harv-jars-1` |

- Say the money sentence first, as written: "Money numbers come only from you. This is not investment, tax or legal advice. For those questions, talk to a licensed professional."
- **Question 21** is asked once. On skip, or when they would sooner not talk about income today, save `{"skipped": ["jars_income"]}`, say nothing about it, and go to question 24. Tell them the count is now 24.
- **Question 22.** Before tax or after tax. **Question 23** is asked only when the figure is before tax: the share they set aside for tax. Say that their accountant sets the real number. Save the parts together: `{"jars_income": {"amount": "...", "gross": "...", "tax_pct": "..."}}`.
- Then let the script do the arithmetic, and read the split back as it printed it. It reads the income from the answer you just saved, and saves the amounts in the run:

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
- **Question 25.** Jack Canfield's Rule of 5: five small actions toward the lead goal. Here, the first five, for the next 24 hours. Save as a list of five.
- **Question 26.** The days off from the practice, agreed now, so that a day off is written down as rest and never as a missed day. This is this tool's own.

### Part 8: My weekly review

Cards: `jc-weekly-review`

| # | Key | Question | Example answer | Cards |
| 27 | `review_slot` | Which day and time will you look back at the week? | Sunday at 7 in the evening, at the kitchen table. | `jc-weekly-review` |

- **Question 27.** Jack Canfield teaches a weekly review with a fixed time. Take a day of the week and a time. The run check prints `FIX date` when no day of the week is named.
- Record your reading again after question 27.

## The draft, and the yes

1. Read every answer once more for what the person means, and record your reading.
2. Write the whole draft in words, in the order of the page. Label anything assumed with the word "assumed". Name any gap or contradiction and let the person resolve it.
3. Review your own draft against the draft review list in `references/mentor-rules.md`, repair what fails, and record it: `python3 <skill>/scripts/mentor_run.py draft-review --run <run file> --date YYYY-MM-DD`.
4. Show the draft. Ask: "What here is wrong or does not sound like you?" Fix it, then ask for a plain yes.
5. Save the yes on its own: `{"reviewed": true}`. Then `python3 <skill>/scripts/mentor_run.py check --run <run file>`, and repair every FIX line with the person.

An answer that changes after the yes clears the yes and the draft review. Read, review and show the draft again.

## The page

Read `references/page-guide.md`. Write the page file beside the run, `Mentors/year-plan/page-plan-2027.json`. Then make the page with one command, and only with it:

```
python3 <skill>/scripts/mentor_run.py page --run <run file> --page Mentors/year-plan/page-plan-2027.json --out "Mentors/year-plan/My Year Plan.html"
```

It runs the run check, then the page text check against the run, and only then the page builder. If either prints a FIX line, no page is made. You never run `show_page.py` yourself.

The page is a personal document, and it prints on two sheets. Keep the notes as short as the ones below, and add nothing.

| Part of the page | What goes in it |
|---|---|
| `tool` | My Year Plan 2027 (the year of the run) |
| `headline` | The lead goal, in their words, in fewer than 95 characters. Cut words to fit. Never add one. |
| `lede` | "My purpose: " and the purpose sentence |
| `figures` | "Lead goal by" (its date), "Active goals" ("3 of 10", their own counts), "First step" (its day), "Weekly review" (the day and time) |
| `picture` | `shift`, with `"before": "What stands in the way"` and `"after": "My first step"`, one row and no `about`. `before` is answer 12. `after` is the day, the step and "Done when:" with their words. |
| `table` section | "Where I am now": columns "What went right last year" and "What I would do differently", one row for each pair. Note: "Jack Canfield: count the wins I already have. Brian Tracy: what would I do differently." |
| `table` section | "What I want this year": columns "Area" and "What I want", one row for each area they answered. Note: "The areas on Jack Canfield's vision worksheet. My breakthrough goal, in his form: " and the breakthrough goal. |
| `table` section | "My ten goals": columns "Goal" and "Now". The lead goal first ("Lead goal"), then the active ones ("Active"), then the others ("Written, waiting"). Note: "Brian Tracy's ten-goal exercise, each written as if already true. At most three active is this tool's own structure." |
| `table` section | "The plan for my lead goal": columns "Part" and "In my words", rows "Skills", "People", "Steps" (numbered, in order) and "Top three". The note says whose it is: the planning sheet for the major goal and the Law of Three are both Brian Tracy's. |
| `text` section | "My money jars, each month". Intro: their figure, and the tax jar first with its amount and their share. Text: each jar with its percent and its amount, as the script printed them. Note: "T. Harv Eker's six jars. The percentages are his guideline, shown as his example." and the money sentence, as written. Leave the whole section out when the jars were skipped. |
| `table` section | "My daily practice": columns "Part" and "In my words", rows "Best hours", "First five", "Days off" and "Review". Note: "Brian Tracy: the hardest important task first, planned the day before, here in my own clearest hours. Jack Canfield: the Rule of 5 and the weekly review." |
| `text` section | "My if-then line": the line as they typed it, in bold |
| `text` section | "Where this comes from": each card's `Source` line once (`mentor_run.py credits --run <run file>` prints them), then the own-structure sentence, then the line that starts "Lines in my words:". Nothing else. |
| `foot` | The next tool that fits, and the programs where the ideas are taught in full |

The own-structure sentence names only the parts this page shows, and it always says "this tool's own structure":

> The look back at last year, the three active goals, my own clearest hours, the days off and the if-then line are this tool's own structure, from published research. No mentor is credited for them.

When the jars were skipped, no card of T. Harv Eker's is credited and he is not named on the page. The line about whose words are whose:

> Lines in my words: the headline, my purpose and every answer in the tables. The headings, notes and credits are the tool's.

Three blocks from the made-up business:

```json
{"block": "shift", "before": "What stands in the way", "after": "My first step", "rows": [{"before": "I do not trust anyone else to quote. And cash for a second van.", "after": "Thursday, January 7 at 7:00: Post the crew lead job ad. Done when: The ad is live and I have the link."}]}
{"block": "table", "title": "My daily practice", "columns": ["Part", "In my words"], "rows": [["Best hours", "6:30 to 8:30, before the phones start"], ["First five", "Call Dave about who is looking for work. Draft the ad. Ask Maria who she knows. Price one van online. Block Thursday at 7 on the calendar."], ["Days off", "Saturday and Sunday"], ["Review", "Sunday at 7 in the evening, at the kitchen table"]], "note": "Brian Tracy: the hardest important task first, planned the day before, here in my own clearest hours. Jack Canfield: the Rule of 5 and the weekly review."}
{"block": "text", "title": "My money jars, each month", "intro": "From my own figure of $7,500 a month before tax. The tax jar comes first: $1,875 (25 percent, my accountant's number).", "text": "Necessities (55 percent) **$3,096**; Financial Freedom Account (10 percent) **$562**; Long Term Savings for Spending (10 percent) **$562**; Education (10 percent) **$562**; Play (10 percent) **$562**; Give (5 percent) **$281**.", "note": "T. Harv Eker's six jars. The percentages are his guideline, shown as his example. Money numbers come only from you. This is not investment, tax or legal advice. For those questions, talk to a licensed professional."}
```

These blocks print only what is in them. The page kit's board and checklist add lines of their own (a caption under the board, a count of boxes ticked), so a mentor page does not use them.

Every line on the page is theirs: their goals, their dates, their steps, their hours. The text checker refuses a dollar amount or a length of time that is not in their answers (`FIX number`), a line that could be on anyone's page (`FIX generic`), a headline that is not the lead goal (`FIX lead`), a missing purpose sentence (`FIX purpose`), a missing year (`FIX year`), and jars without the money sentence (`FIX money`). A part the person skipped is left out. Nothing goes on the page that no question asked for.

## After the page

Start the check-in log with the days off they agreed, as `references/check-in.md` says. Offer Frog of the Day for tomorrow's hardest important task, and the Ask List when the plan needs other people. Name the deeper programs once each, with no price: Jack Canfield's Your Extraordinary Life Program, Brian Tracy's One-Day MBA audio program, and T. Harv Eker's Wealth Builder jars series when the jars were used.

## With no files (a plain chat)

Ask the same 27 questions in the same order with the same rules. For the jars, say the money sentence, then work the split out in the open, one line at a time: the tax jar first, then each jar as its share of what is left, in whole dollars. Give the plan as text in the order of the page, with the credit lines. Say plainly that the page and the saved log are made where files can be written.
