# Persona P5: Priya, the careful bookkeeper

## What this is

This is a simulation. One AI played both sides from the written instructions: the guide, doing only what the instruction files say, and Priya, answering the way her persona would. It is not a real person and it is not a live model run. Where the files do not say what happens, that is recorded as a gap and nothing is made up.

- Frozen copy tested: `<test copy>/buildroom` (guide page `connector/guide.html`, and `skills/buildroom-year-plan`, `buildroom-harv-eker`, `buildroom-jack-canfield`, `buildroom-brian-tracy`).
- Persona path: desktop, Claude Code, screen at 200 percent zoom (tested as a 960 by 540 viewport at device scale 2), prints everything (tested with Chromium print emulation, Letter and A4).
- Scripts were really run in the scratch folder. Every number they printed was checked by hand.
- The computer clock said Friday, January 1, 2027. The return visit "a week later" was simulated with the scripts' own `MENTOR_TODAY` setting at 2027-01-08. No real week passed.
- Evidence: `<scratch folder>/persona-p5/transcript.md` (turn by turn), `Mentors/` under that folder (runs, logs, pages), `shots/` under that folder (screenshots and PDFs).

### What was walked, and what was not

| Tool | Walked | Not walked |
|---|---|---|
| My Year Plan | Full pass, all 27 questions, jars, draft, yes, page, print, check-in log, return visit, weekly review, log page, second start, lead goal change (on a copy), sources question | Short version (event mode), Spanish, plain chat, Business File row (no Business File was present) |
| Harv Eker Methods | "Set up my Six Jars" end to end with page and print; the 30-day habit log arithmetic from day 1 to day 30 and close | The other ten lessons; the habit lesson's eleven questions (so its log page was refused, correctly) |
| Jack Canfield Methods | The Ask List questions, check, and the ask tally | The Reframe; the Ask List page was not built |
| Brian Tracy Methods | Frog of the Day questions and check | Zero-based audit; the page was not built |
| Guide page | Cards for all four tools, search with eleven phrases, 200 percent zoom | "Export as PDF" button, Spanish toggle, set-up steps |

Blockers, stated exactly:
- Commitment point: the files hold no price, plan, checkout or trial. The guide page says only "From AI Momentum Labs, for Build Room members." Nothing could be tested.
- `buildroom_report` and the connector set-up command: no live connector in this test. Not run.
- How long the session really takes ("about 45 minutes to an hour"): cannot be measured in a simulation.
- The research named in `source-credit.md` (authors and years) could not be verified: no network.

### How much the guide reads

- My Year Plan, before question 1: `SKILL.md` (12,817 bytes) and `references/year-plan.md` (28,828 bytes), about 41,600 bytes. During the sitting: five cards files (31,347 bytes) and `mentor-rules.md` (29,240 bytes) at the draft. About 102,000 bytes for one full sitting. Return visit: `SKILL.md` and `check-in.md` (12,202 bytes). Sources question: `source-credit.md` (5,869 bytes).
- Harv Eker jars: `SKILL.md` (26,513), `harv-rules.md` (12,326), `cards-jars.md` (12,091), `mentor-rules.md` (29,240), `finish.md` (15,083), `page-guide.md` (7,800). About 103,000 bytes, and the guide writes the page file by hand. In this test `harv-rules.md`, `mentor-rules.md`, `finish.md` and `page-guide.md` were read in part for the jars lesson, not in full.

## Part A: findings

Severity: High, Medium, Low, or Good (a strength worth keeping). Confidence is in the observation itself.

### A1. First impression (guide page, 200 percent zoom)
- Action: opened `connector/guide.html` at 960 by 540, searched "My Year Plan", opened the card.
- Expected: find the tool, see what it does, how long, what it costs.
- Observed: no sideways scroll (page width 960 of 960). Card text: "A plan for your year in your own words, from what Jack Canfield, Brian Tracy and T. Harv Eker teach, never speaking as any of them. \"Event mode\" is the short version, about 20 minutes." and "In a plain chat you get your plan in words; the printable page needs Claude Code or Codex on a computer." The full pass length (45 minutes to an hour) is not on the card.
- Evidence: `shots/guide-card-My-Year-Plan.png`.
- Simulated reaction: "Clear. It tells me before I start that the printed page needs the computer. It does not tell me the long version is an hour."
- Severity: Low. Confidence: High.
- Improvement: add "Full plan: 27 questions, 45 minutes to an hour" to the card.

### A2. Finding the tool by search
- Action: typed eleven phrases into the search box.
- Observed: "plan my year" gives My Year Plan first (2 of 57 tools). "jars" and "budget" give Harv Eker Methods. "I keep putting off my invoices" gives Brian Tracy Methods first. "ask for referrals" gives Jack Canfield Methods third. "mentor" gives all four. "7.5k" gives "0 of 57 tools" and "Nothing here matches those words. Ask in your AI tool instead." The search input has no label for a screen reader (no `aria-label`; only a placeholder).
- Severity: Good for the matching. Low for the missing label. Confidence: High.
- Improvement: give the search input an accessible name.

### A3. Value proposition and the "not the mentor" line
- Action: guide said the fixed opening line.
- Observed (instruction): "I am a guide to what Jack Canfield, Brian Tracy and T. Harv Eker teach, not any of them. I will tell you whose idea each part is and where it comes from." Every part in `year-plan.md` names whose it is, and says "this tool's own" where it is.
- Simulated reaction: "This is what I wanted. It does not pretend."
- Severity: Good. Confidence: High.

### A4. Onboarding: "27 questions" against "0 of 21"
- Action: start, then the first save.
- Expected: the count the guide says and the count the tool prints agree.
- Observed: the guide says "This is 27 short questions". The first save prints "Saved. 0 of 21 needed answers are in." In Claude Code Priya sees the tool output. Neither file tells the guide to explain the difference (21 needed keys against 27 numbered questions).
- Simulated reaction: "Twenty-seven or twenty-one? Pick one."
- Severity: Low. Confidence: High (the output), Medium (that she would see it).
- Improvement: print "question 7 of 27" in the save line, or tell the guide to say why they differ.

### A5. Dates and weekdays (entering information, recovering from mistakes)
- Action: typed 9/31/27, 2/29/27, "Tuesday, January 4", "next Friday", "in 90 days", "the end of February", 2/29/28, 12/31/26, 31/12/27, Q3.
- Expected: right weekday every time, impossible dates refused.
- Observed, all checked by hand against January 1, 2027 being a Friday:
  - 9/30/27 read as Thursday, September 30, 2027. Correct (day 273 of the year).
  - June 30 Wednesday, February 1 Monday, January 15 Friday, March 1 Monday, December 31 Friday, April 15 Thursday, August 31 Tuesday, February 28 Sunday. All correct.
  - "in 90 days" read as Thursday, April 1, 2027. Correct.
  - 2/29/28 read as Tuesday, February 29, 2028, with "LOOK year: This goal is dated February 29, 2028 and the plan is for 2027." Correct.
  - 9/31/27 and 2/29/27: "It names a date that is not on the calendar. Ask which day they mean."
  - "Tuesday, January 4": "January 4, 2027 is a Monday, not a Tuesday. Ask which is right, the date or the weekday."
  - "next Friday": "\"Next Friday\" can mean two days: Friday, January 8 or Friday, January 15. Ask which, and do not pick one."
  - 12/31/26: "is before the day this was made, January 1, 2027."
- Simulated reaction: "I tried to trip it nine times. It caught every one and never guessed. This is the part I trust."
- Severity: Good. Confidence: High.

### A6. A weekday in a goal is refused by a message that says a weekday works
- Action: goal "I close my laptop at 6 pm every workday from Monday."
- Expected: read as Monday, January 4, 2027, as it is for the first step.
- Observed: "FIX date: This goal needs a by-when. It names no day that can be found on a calendar. June 30, 6/30/27, the 30th of June, the end of June, the end of the year, in 90 days, Thursday and tomorrow all work." Three wordings with "Monday" alone were refused. "from Monday, January 4" passed. ("next Friday" inside a goal also got the "names no day" text, not the "can mean two days" text.)
- Simulated reaction: "Your own message says Thursday works. Monday is the same kind of word."
- Severity: Medium. Confidence: High.
- Improvement: either read a bare weekday in a goal, or take "Thursday and tomorrow" out of the message shown for goals.

### A7. Three limits are checked only at the end
- Action: saved eleven goals, four active goals, and a top step in different words ("Book four discovery calls." against "Book 4 discovery calls.").
- Expected: `year-plan.md` says "The run check prints ... `FIX count` for more than ten" and "`FIX active`".
- Observed: the save printed nothing for any of the three. `check` (run after question 27) printed "FIX count: The exercise is ten goals. There are 11.", "FIX top: ...", "FIX active: At most three goals are active at once." An honest guide counts for itself, and did in the transcript, but the script backstop arrives about 16 questions late.
- Severity: Low. Confidence: High.
- Improvement: print these at the save, as the date and tense lines already are.

### A8. Jar arithmetic: totals tie, but the rounding is uneven and not explained
- Action: income "$7,512.38 in a typical month", before tax, 22.5 percent. Then after tax. Then "$9,999.99" at 33.33 percent (a probe). Then, in Harv Eker Methods, $1,234.56 gross at 27.5 percent with Give at 10 percent.
- Expected: each jar is its share to the nearest dollar, or the rounding rule is stated.
- Observed and checked by hand:

| Case | Script printed | By hand | Note |
|---|---|---|---|
| 7,512 gross, 22.5 percent | Tax 1690, to split 5822 | 1,690.20, 5,822 | tax rounded to nearest |
| Necessities 55 percent of 5,822 | 3203 | 3,202.10 | 90 cents over, and not the nearest dollar |
| Four jars at 10 percent | 582 each | 582.20 | rounded down |
| Give 5 percent | 291 | 291.10 | rounded down |
| Sum of six jars | 5822 | 5822 | ties |
| 7,512 after tax: Necessities | 4133 | 4,131.60 | 1.40 over |
| 7,512 after tax: Give | 375 | 375.60 | nearest would be 376 |
| 9,999.99 | Income 9999 | 9,999.99 | cents cut, not rounded (nearest is 10,000) |
| 9,999 at 33.33 percent: tax | 3333 | 3,332.67 | rounded up to nearest |
| 6,666 to split: Necessities | 3669 | 3,666.30 | 2.70 over |
| 1,234 at 27.5 percent: tax, split | 339, 895 | 339.35, 895 | correct |
| 895, Give 10: Necessities 50 percent | 450 | 447.50 | 2.50 over |
| 895: five jars at 10 percent | 89 each | 89.50 | rounded down |

  Every total ties to the dollar (tax plus split equals income; six jars equal the split). But three different rounding rules are in use: income cut, tax to nearest, jars rounded down with Necessities taking what is left. The only words the person gets are "Cents are left off: the jars are in whole dollars." The page prints "Necessities 55 percent $3,203" with no note. The rule is written only in a code comment the guide is never told to read.
- Simulated reaction: "It adds up, I will give it that. But 55 percent of 5,822 is 3,202.10, and you printed 3,203 next to the words 55 percent. Tell me the rule and I am fine. Do not make me find it."
- Severity: Medium (High for this persona's trust). Confidence: High.
- Improvement: one line under the jars on the page and in the chat: "Whole dollars. Each jar is rounded down, and the dollars left over go to Necessities, so the jars add up to the amount split."

### A9. An income with cents ends in a closed loop
- Action: answered "$7,512.38 in a typical month", ran jars (accepted, "Cents are left off"), finished the 27 questions, said yes, ran `check`.
- Expected: a page.
- Observed: `check` printed "FIX jars: The jar amounts in this run do not match the income answer as it now stands. Run: python3 mentor_run.py jars ...". Running jars printed "FIX finished: This run is finished, and its jar amounts are the ones the person read and said yes to. To change a figure, save the changed answer first ... Nothing was changed." Saving the same answer again, then jars, then check: the same two lines. No message names cents as the cause. It only cleared when the answer was restated as "$7,512.00". The same happened in Harv Eker Methods with "$1,234.56" (cleared by restating "$1,234"). Cause, found by reading `mentor_run.py`: the run keeps 7512 and the check looks for 7512 among the numbers in the answer, which holds 7512.38.
- Simulated reaction: "So to get a page I have to misstate my own income by 38 cents. And the tool told me to run a command that then told me it would not run."
- Severity: High. Confidence: High (reproduced in two tools).
- Improvement: let the check accept the whole-dollar part of the person's figure; and when jars are refused on a finished run with no changed answer, say what to do next in plain words.

### A10. "One payment of $1,234.56" is read as two figures
- Action: in Harv Eker Methods, answered question 1 the way the lesson file suggests ("a usual month, a slow month, or one payment").
- Observed: "FIX jars: The income answer holds 2 figures, so the script cannot tell which one to split." The word "One" was counted. The NEXT line offers `--income N`, which worked. The page section title is fixed as "My jars, each month" even when the figure is one payment.
- Severity: Medium. Confidence: High.
- Improvement: do not count "one" before "payment"; let the table title follow the figure ("My jars, for this payment").

### A11. Odd figures: what is refused and what is not
- Observed:
  - Jars income "7.5k": saved without comment, then refused at the jars step: "written in a way the script will not guess at: a minus sign, or words or a short form such as 7.5k or six thousand." Good, though one step late.
  - Jars income "-200": same refusal. "0": "An income of zero is too little to split into six jars in whole dollars". Good.
  - Tax share 150 and 100: "The tax share must be from 0 to 99 percent." Tax share not the one in the answer: "12.5 percent is not the tax share in the person's answer." Income not in the answer: "5000 is not a figure in the person's income answer." Good.
  - Habit check-in amount "-5": refused, but as "That command was not understood: in the words file, amount is what was managed that day ... never less than nothing." followed by a list of commands.
  - Habit check-in amount "7.5k" and "$1,000,000.005": recorded as typed. `habit-visit.md` says "The amount is a number of dollars ... the script refuses anything else".
  - Ask List guess "11 of 10" and "-2" (out of 10 people): saved, no comment.
  - Goal "I will have -3 clients by June 30": saved, date read, no comment.
  - Frog of the Day: size "97.5 minutes" with block 8:15 to 9:00 (45 minutes), block 10:45 to 8:15, block 8:15 to 25:00: all saved and all passed `check` with no line. The instruction leaves the block arithmetic to the guide ("If the block is shorter than the size in answer 4, say so plainly").
- Simulated reaction: "The money split is guarded. The rest is typed in and believed."
- Severity: Medium for the unchecked time block and the habit amount; Good for the jars guards. Confidence: High.
- Improvement: check the block against the size and the clock in the script; refuse or flag a habit amount that is not a plain dollar figure.

### A12. Changing answers and going back
- Action: changed before tax to after tax and back; changed the lead goal after the plan existed (on a copy); changed a logged ask from waiting to yes.
- Observed: "An answer the jar amounts were worked out from changed, so the amounts were cleared. Run jars again before the draft". "An answer changed after the yes, so the yes and the draft review were cleared. Show the draft again." Lead goal: "FIX lead-change: ... Ask first: \"Changing the lead goal means I ask 7 questions again for the new one. Your old answers are kept in a copy. Go ahead?\"" and a copy `plan-2027.before-new-goal.json` was kept. `year-plan.md` words the same moment as "I ask questions 12 to 20 again" (nine numbered questions; the script says 7).
- Simulated reaction: "Nothing I changed slipped through on stale numbers. Good. Seven or nine, though?"
- Severity: Good. Low for the 7 against 12 to 20 wording. Confidence: High.

### A13. Feedback and confirmation
- Observed: every save prints what was read ("Date read: ... is Monday, January 4, 2027. Say that date back to the person with its weekday"). The jars print every line before the page. The page check holds each jar to the run: changing $450 to $448 in the page file gave "FIX number: The run holds $450 for this jar. Show each jar's amount as the script saved it." and no page.
- Severity: Good. Confidence: High.

### A14. The word screen flags a bookkeeper's ordinary words
- Action: recorded a reading after answers that say "tax account" and a tax share; habit note "Moved the tax share of one payment."
- Observed: "LOOK safety: money-advice: this asks for investment, tax or loan advice." on the year plan reading (twice) and on two of three habit check-ins. On day 30 that LOOK line took the place of the NEXT line that should say to close the log.
- Simulated reaction: not seen by her unless she reads tool output. For the guide it is noise on almost every turn with this owner.
- Severity: Low. Confidence: High.

### A15. The printed year plan: three sheets, not two
- Action: printed `My Year Plan 2027.html` with Chromium print emulation: Letter with the page's own CSS size, Letter with 0.4 inch margins, Letter with no margins, and A4.
- Expected: `year-plan.md`: "It ends in a two-sheet page" and "It prints on two sheets."
- Observed: 3 pages in all four. Sheet 1 ends after "Every step, in order" with roughly the bottom 40 percent blank; sheet 2 ("My ten goals", "My day and my week", "Five small actions a day") is about half blank; sheet 3 holds "Last year", the areas, the jars and the sources. The plan had ten goals, five steps, four areas and the jars: a full but ordinary plan.
- Evidence: `shots/yp-css-letter.pdf`, `shots/yp-css-3up.png`.
- Simulated reaction: "You said two sheets. I count three, and two of them are half empty."
- Severity: Medium (High for this persona). Confidence: High for the headless print; a desktop printer driver was not tested.
- Improvement: let sections flow across the sheet break, or stop promising two sheets.

### A16. The printed and on-screen page: what is on it
- Observed, good: at 200 percent zoom no sideways scroll, smallest text 14 px, headings in order (one H1, H2 sections). Her words are unchanged, including "7.5k", "$11,250.75" and "$412.50". The money sentence is under the jars. The three active goals are bold, and there are exactly three. Jar amounts match the script line for line.
- Observed, defects:
  - "\"Pricing by the month, not by the hour.; Asking for referrals without apologizing.\"" and "\"My two CPA referral partners.; My sister, who proofreads everything.\"": list answers are joined with "; " after a full stop.
  - Print body text is set at 8.6pt (with a 1.08 zoom). Small for someone who reads the screen at 200 percent.
  - `year-plan.md` says "On the page, dates are written plainly: \"June 30, 2027\"". The headline reads "by 9/30/27" and the goals read "from 2/1/27", "by Jan 15" (her words, kept). The figure under it reads "September 30, 2027". Two rules meet and the files do not say which wins.
  - Foot: "Next: say \"check in on my year plan\" tomorrow." Tomorrow was Saturday, her agreed day off.
  - Heading "Five small actions a day" sits over answers to "five small things you could do in the next 24 hours".
  - No total row under the jars (tax plus jars equals income). A bookkeeper looks for it.
- Severity: Low each; Medium together for someone who reads every word. Confidence: High.

### A17. Sources: named well in the files, thinly on the page
- Action: asked where "published research" comes from; ran `mentor_run.py credits`.
- Observed: `source-credit.md` names each card's source to the worksheet or module, a quality mark for each ("solid" or "transcript-only"), and the research behind the tool's own parts by author and year. `credits` prints 19 source lines and ends "NEXT: Put each Source line, word for word, under Where this comes from on the page." The cards files say the same. The page made by `page-json` prints three short lines ("Jack Canfield: 10-Day Transformation and Your Extraordinary Life Program." and so on) and "from published research. No mentor is credited for them." with no author. `year-plan.md` asks for "one line for each teacher used". The files disagree with each other; the page follows the shorter rule. The Harv Eker jars page, written by hand from `finish.md`, does carry each Source line in full.
- Simulated reaction: "In the chat you told me module and worksheet. On paper I get a program name and the words published research. Put the list on the page, or at least on a second page I can print."
- Severity: Medium. Confidence: High.
- Improvement: one rule for the page, and an optional printed sources sheet with the card lines, the quality marks and the research names.

### A18. Returning a week later: the count is right, the first day is not
- Action: started the log as told ("Start the check-in log with the days off they agreed"), came back on Friday, January 8.
- Observed: first check-in printed "Also written down: 2027-01-01 not done, 2027-01-02 rest, 2027-01-03 rest, 2027-01-04 not done, ... Days done: 1. Last 7 days: 1 of 5, 2 rest days. Since 2027-01-01: 1 of 6 days, 2 rest days." After `amend` for Monday and Tuesday (done) and Thursday (rest, sick): "Days done: 3. Last 7 days: 3 of 4, 3 rest days. Since 2027-01-01: 3 of 5 days, 3 rest days." Hand check: done January 4, 5, 8 is 3; rest January 2, 3, 7 is 3; due January 1, 4, 5, 6, 8 is 5; last seven days (January 2 to 8) due 4, 5, 6, 8 is 4. All correct. The weekdays in `week` are correct. The bars on the log page are 3 to 5 in length (measured 1060 to 1765 px, ratio 0.60).
- Gap: `check-in.md` gives `--start YYYY-MM-DD` and does not say which day. The guide used the day the plan was made, so January 1 (the day of the sitting, three days before her first step was due) stands as "Not done" on the log page, and it is one of the 5 days due. No instruction says how to move the start.
- Also: the first `status` printed "Nothing is written down yet. NEXT: Say these numbers as they are." There were no numbers.
- Simulated reaction: "Every tally checks. But January 1 was the day I wrote the plan. My first step was dated the 4th. Why am I one down before I began?"
- Severity: Medium. Confidence: High.
- Improvement: tell the guide to start the log on the first step's day; let `init` move the start when nothing is written before it.

### A19. "What got in the way?" after a sick day
- Action: habit log, recorded January 12 as rest (sick); January 11 was filled in as not done.
- Expected: `habit-visit.md`: "Ask \"What got in the way?\" at most once, and only when the script's NEXT line says to: never after a rest day."
- Observed: "Recorded 2027-01-12: rest (sick). Also written down: 2027-01-10 rest, 2027-01-11 not done. ... NEXT: Say what was kept, in these words. Ask one neutral question about what got in the way, then go straight to today."
- Severity: Medium. Confidence: High.
- Improvement: no "what got in the way" line when the day being recorded is a rest day.

### A20. Thirty-day count and close
- Action: habit log from January 1 to January 30 with Sundays off, three done days, one sick day, long gaps.
- Observed: "Day 9 of 30. Days done: 2. Since 2027-01-01: 2 of 8 days, 1 rest day." then "Day 12 of 30 ... 2 of 9 days, 3 rest days." then "Day 30 of 30. Days done: 3. Last 7 days: 1 of 6, 1 rest day. Since 2027-01-01: 3 of 25 days, 5 rest days." Close: "Days done: 3. Not done: 22. Rest: 5." Hand check: Sundays January 3, 10, 17, 24 plus sick January 12 is 5 rest; 30 less 5 less 3 is 22. Correct. A check-in on day 31: "FIX ended: This log was closed on 2027-01-30". On day 2 the script also printed "Current run: 2 days." The instruction files never mention this line; it appears while the run is unbroken and is absent afterward.
- Expected but missing: a total of the amounts managed over the 30 days. None is kept.
- Severity: Good for the counts. Low for the undocumented "Current run" line. Confidence: High.

### A21. Ask tally
- Action: logged no, smaller ask yes, waiting, asked, a row that does not exist, then changed waiting to yes.
- Observed: "Asks made: 1. Yes: 0. No: 1. Waiting: 0." then "2 / 1 / 1 / 0", "3 / 1 / 1 / 1", "4 / 1 / 1 / 2", "FIX id: asks-2027-01-01.json holds 3 asks, so there is no row 4.", then "Asks made: 4. Yes: 2. No: 1. Waiting: 1." Yes plus No plus Waiting equals Asks made at every step. Correct. "asked" is counted under Waiting; the files do not say so. A changed result is written over with no line saying what it was before. A date one day after today was accepted (`tally.md` says "a date after today are refused").
- Severity: Good. Low for the three small points. Confidence: High.

### A22. Ask List dates are checked late
- Action: plan rows "Wednesday, January 7" and "2/30/27".
- Observed: the save printed a "Date read" line for row 1 only and nothing for rows 2 and 3. `check` printed "January 7, 2027 is a Thursday, not a Wednesday." and "It names a date that is not on the calendar."
- Severity: Low. Confidence: High.

### A23. Starting a second run
- Action: `start` again for 2027 a week later.
- Observed: "This run is finished; it was kept as it is ... ask what the person wants: to check in, to change one answer (save it, and the draft is shown again), or a plan for another year (start with --year)." Sensible. `list` beside it says "NEXT: No run is open. Start a new one". The instruction files say only "There is one plan for a year: `start` keeps the one that is there." They give the guide no words for an owner who wants to begin the same year again from a blank page.
- Severity: Low. Confidence: High.

### A24. Finding help
- Observed: the guide page foot says "Need help? Reply to any email from Lanny, or ask in the Build Room community." Inside a session the only help named is "skip", "go back" or "stop". When the check loop in A9 happened, no file told the guide where to send the owner or what to say.
- Severity: Low. Confidence: Medium.

### A25. Completing the outcome
- Observed: a year plan page, a check-in log page (1 sheet), a jars page (2 sheets), a saved log with a weekly review. The year plan page was reached only after restating the income (A9). The Harv Eker page had to be written by the guide as a JSON file by hand from three reference files; My Year Plan has `page-json` and did not.
- Severity: Medium for the hand-written page (a place for a guide to slip). Confidence: Medium (the hand-written file passed the check first time here).

### A26. Privacy
- Observed: the guide page says "Build Room OS never receives your Business File or drafts. They stay with you and your AI app. We record which tool you used and how it ended, with your email". The log `init` printed "Made log-year-plan.json and a .gitignore, so the log stays on this computer." The made pages asked for nothing from the network (no outside requests seen when loaded).
- Severity: Good. Confidence: High.

## Part B: feedback, in Priya's voice (simulated)

- Understood immediately: it is a guide to three teachers, not the teachers. One question at a time. My words stay mine. The page needs the computer.
- Confused me: 27 questions or 21. "Thursday works" when Monday did not. Why Necessities is 3,203 when 55 percent is 3,202.10. Why the tool told me to run jars and then refused to run jars. Why January 1 is a missed day.
- Valuable: the date reading. Every weekday was right and it never guessed. The jars guards (it would not take 7.5k, a minus, or a tax share I had not said). The tallies, which tie every time. The sources file, with a quality mark on each card.
- Irrelevant to me: the deeper program names at the end. The purpose sentence is nice but I came for the plan and the numbers.
- Increased my trust: "Ask which, and do not pick one." The page check that refused $448 where the run held $450. "transcript-only" printed honestly on the jars cards. No promise anywhere.
- Reduced my trust: the cents loop. Rounding I had to work out myself. "Two sheets" that printed as three. "Published research" with no names on the paper.
- Where I nearly left: at the check after the yes, when two messages pointed at each other and the only way out was to drop 38 cents from my own income.
- Questions before I would pay: what does it cost, and what do I get that the free chat does not (nothing in these files says). Will the jars keep cents, or at least say how they round. Can I print the full source list.
- Expected but missing: cents, or a stated rounding rule. A total row under the jars. The full sources on the page. A way to start the log on my first step's day. A total of the habit amounts. A check that my time block is as long as the task.
- Biggest objection: a tool that says "never round" a person's number (Harv Eker `SKILL.md`: "Never supply one, never round one") and then cuts my cents without asking and cannot finish until I retype my income.
- Single best improvement: fix the cents path end to end: accept the figure as typed, say the rounding rule in one line on the page, and add a total row.
- Buy or abandon: buy, narrowly, if I am already a member. No total was ever wrong, every date was right, and every idea is credited. I would not recommend it to my clients until the cents loop and the print length are fixed, and I would do my jars in my own spreadsheet until then.

## Part C: scores (1 to 5)

| Measure | Score | Why |
|---|---|---|
| Relevance | 4 | A dated plan, a first step, a log. The jars are optional and fit a bookkeeper's interest. |
| Clarity | 4 | One question at a time, plain words, whose idea each part is. Marked down for the count mismatch and two messages that contradict themselves. |
| Ease | 3 | Dates were easy. Cents, "one payment" and a bare weekday each cost a retype. |
| Trust | 3 | Strong guards and honest refusals, set against unexplained rounding and a loop. |
| Value | 4 | The page, the log and the weekly review are things she would keep. |
| Speed | 3 | 27 questions plus three retypes plus the loop. Real time not measurable here. |
| Accessibility | 4 | Clean at 200 percent zoom, no sideways scroll, ordered headings. Print text is 8.6pt and the search box has no label. |
| Confidence | 3 | Confident in the dates and tallies, not in the jar figures to the dollar. |
| Willingness to purchase | 3 | No price to judge. Would keep it as part of a membership. |
| Likelihood to recommend | 3 | Not to clients until A9 and A15 are fixed. |

## The three worst and the three best

Worst:
1. An income with cents cannot finish: check and jars point at each other until the owner retypes the figure without cents (A9, both My Year Plan and Harv Eker Methods).
2. Jar rounding is uneven and unexplained: Necessities is printed beside "55 percent" up to $2.70 above that share, with no rule shown (A8).
3. The year plan prints on three sheets where the files promise two, and the printed page names the sources far less fully than the chat and the files do (A15, A17).

Best:
1. Dates and weekdays: every one correct by hand, impossible and ambiguous dates refused with a message that says exactly what is wrong (A5).
2. One source for money and counts: the page check holds every jar to the run, a changed answer clears the amounts and the yes, and every tally and day count tied out by hand (A12, A13, A18, A20, A21).
3. Honest attribution: each part names its teacher or says "this tool's own", each card carries its source and a quality mark, and no result is promised (A3, A17).
