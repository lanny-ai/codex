# QA report: Milestone 6, My Year Plan (staged)

Tested: the frozen copy at `/home/user/mentors-qa`, commit `7fa0659`, on 2027-01-01. Skill: `builds/mentor-sessions/stage/skills/buildroom-year-plan/`. Examples: `buildroom/tests/mentors/examples/year-plan-*`.
Scratch data, driver scripts and screenshots: `/tmp/claude-0/s/948276015369/scratchpad/qa-m6/` (screenshots and PDFs under `shots/`). The frozen copy was left clean (`git status` empty, no `__pycache__`).

## Verdict: FAIL

One High defect (D1). Every Milestone 6 acceptance check passes as the suite words it, and the scripts are solid. The failure is in the event pass, which is the path this tool will be used on this weekend: the short pass file has no rule for a goal the tool must not plan, and the scripts build the page for it. There are also nine Medium defects, most of them friction on the event pass with ordinary, imperfect answers.

## 1. Acceptance checks

### Suite

`tests/mentors/run_tests.py`: 486/486 passed, 77 seconds.

### PLAN.md Milestone 6

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Sync, cards, text, run, page checks; 19 cards byte-equal | PASS | `sync_mentors.py --check --skills` exit 0. `mentor_cards.py check`: 0 to fix. `mentor_text.py check --kind skill` on SKILL.md and all ten references: 0 FIX. Each example: `mentor_run.py check` exit 0, `mentor_text.py check --kind page --run` exit 0 (full example: 1 LOOK long), `show_page.py check` "Ready to build", build writes a page. My own comparison: all 19 card blocks are byte-identical to `shared/mentors/cards/` (sha256 of each block compared). |
| 2 | Table counts, example answers, card ids | PASS with a documented deviation | Full table has 27 numbered rows, not the planned 21 (PROGRESS.md explains the split into single questions). Event table 12 rows. `mentor_defs.py` marks 9 event fields. Salon and bakery transcripts: 12 turns each. Every row has an example answer and a card id or "none: this tool's own" (three rows: active_goals, if_then, rest_days). |
| 3 | Start on 2026-12-31 writes `plan-2027.json`, title has 2027 | PASS | Ran it. Built page title: "My Year Plan 2027: Ridgeline Home Repair (made up)". |
| 4 | Full example page content | PASS in substance, not to the letter | All eight parts are there, three mentors credited, own-structure sentence, "Lines in my words", ten goals with three active, one if-then line, dated first step with done-when, jars in dollars equal to `jars --income 7500 --gross yes --tax-pct 25`, the money sentence. The section titles do not name whose teaching it is ("Where I am now", "My ten goals"). The name is in the small note under each table. See D16. |
| 5 | Event page lists every skipped part, "assumed" beside the rest days | PASS | Salon page lists all 14 labels and shows "Saturday and Sunday (assumed)". Seeded: removing one label gives `FIX later`; removing "assumed" everywhere gives `FIX assumed`. |
| 6 | Seeded stop goal, four active, no if-then | PASS | `FIX stop-goal` for "I stop discounting", `FIX active` for four, `FIX if-then` for a removed line. Run on a copy of my own full run. |
| 7 | Check-in on a log; log page builds | PASS | See section 5. The full example holds `checkins.json`, not the planned `log-year-plan.json`. |
| 8 | Banned phrases | PASS | Only hits: "92 percent of resolutions fail" in the Never say list and its pattern in the checker. |
| 9 | Spanish example | PASS | `"language": "es"`, "Si es martes y ya saqué la primera hornada, entonces voy a ...", checker passes with `--lang es`. |

### GOAL.md Y1 to Y6

| Item | Result | Evidence |
|---|---|---|
| Y1 two lengths | PASS with stated deviations | Short pass: 12 turns for a cooperative owner (see section 2). The skill says "about fifteen minutes" and the full pass "30 to 40 minutes, 27 questions". GOAL said about 12 and about 25. The skill tells the truth about its own length. Minutes were not measured (no live model). |
| Y2 parts in order | PASS | Full pass driven end to end with a fourth owner: all eight parts. The short pass drops the lessons, the ten goals and the five actions, and lists them to finish later. |
| Y3 whose teaching, credits, own words | PASS | Notes under each part, the credit list, the own-structure sentence, "Lines in my words". Gaps in D16 and D17. |
| Y4 the year | PASS | Section 7. |
| Y5 daily check-in | PASS | Section 5. |
| Y6 weekly review | PASS | `mentor_log.py week` and `review` save done, missed, one change. D21 on a second review the same day. |

## 2. The walks (real scripts, made-up owners)

All runs are under the scratch folder. Counts are owner turns after the opening request.

**(a) Cooperative owner, event pass.** Dolores at Vance Upholstery (`ownerA-short/`). 11 answers and the yes: **12 turns**. Run check clean, page built, 1 printed sheet, no sideways scroll at 375 or 1280. Two things the owner did not see but the guide hit: the NEXT line was wrong from turn 3 on (D3), and the page refused to build without a business name that no question asks for (D4). With no Business File that is a 13th turn.

**(b) Vague owner, event pass.** A lawn care owner (`ownerB/`). "I don't know" to the win (asked once more, then skipped), "hard worker I guess", skip on question 3, "more money", then "more money by summer" (refused: no day), then "June 30", "I don't know" to what stands in the way (skipped), "tomorrow" for the day (refused until restated as Saturday, January 2), "Sundays" for the review (refused until "Sunday at 7"), one change at the read-back, then yes. **18 turns** with a well-behaved guide, 19 to 20 if the if-then line is typed in lower case (D6) or the business name is asked. The skip and the read-back change both work: the run records `skipped`, the yes is refused until a fresh reading and draft review, and a change after the yes clears the yes. The page then cannot be built as the layout is written, because the picture needs the skipped obstacle (D2).

**(c) Plain chat, no files.** Walked by reading "With no files" in `event-pass.md` and "Chat only" in SKILL.md as the guide. **12 turns.** The owner does leave with finished words: goal, purpose as a first draft, first step with day and done-when, the if-then line, clearest hours, weekly review, the list for later, the credits. Gaps: the text plan list leaves out the obstacle, the win and the assumed days off that the read-back shows; the credits need the Source lines, which are only in the four card files; nothing tells the guide what the owner should carry into tomorrow's chat, so the check-in does not survive a new conversation (D8, D9).

**Finish my year plan, owner (a).** `finish` kept all nine answers and listed exactly the 14 open parts. I answered them (jars skipped, six goals with `ten_goals.rest` skipped): 15 questions and the yes, **16 turns**, against the stated "about 17". Nothing answered was asked again. The page grew from 1 sheet to 2 and replaced the short page. A second `finish` says "already the full pass" and changes nothing.

**Full pass, fourth owner.** A caterer with irregular income (`ownerD/`). 27 rows driven, run check clean, page built, 2 sheets. Jars with "about $6,000 in a typical month, but it swings from $2,500 to $14,000", before tax, tax share not known: the script split 6000 with a 20 percent tax jar that the owner never gave, and the check passed (D7). Declining the jars (`ownerD-nojars/`): `skipped: ["jars_income"]`, check clean, no Harv credit printed, page 2 sheets. The old split stays in the run and a page that still carries a jars section builds without a FIX (D22).

## 3. Reading the skill as a guide meeting it for the first time

- **First minute.** Clear on what to say (guide line, the year, the true length). Heavy on what to read first: SKILL.md, `mentor-rules.md`, `event-pass.md` and four card files are about 17,000 words across seven files before question 1, in every attendee's own chat (D10). `event-pass.md` says it is complete in itself, but the teaching and the Source lines live in the card files.
- **Where the guide can get lost.** The NEXT line in the short pass (D3). The skipped obstacle and the page (D2). The business name (D4). A goal about a marriage or a loan in the short pass (D1). The first `mentor_log.py status` for a new person answers "No single log found here. Name it with --practice" when it was named (D19). A changed lead goal mid-year (D11).
- **Two things at once.** Mostly honored. Three rows still ask for a lot in one turn: the breakthrough goal (which goal, how much, by when), the seven areas (up to seven answers in one message), and "write ten goals" (ten sentences, each in a fixed form with a date, each of which can be refused). For a non-technical owner, row 9 is the longest single turn in the tool and "27 short questions" undersells it.
- **Things the person may not know.** "Which two of your own qualities do you most enjoy expressing?" is abstract for this room. The research file has his easier prompt (what would your friends name). The tax share in question 23. "Which day this week" asked on a Saturday.
- **Lecturing.** Low risk in the short pass. In the full pass the guide must say whose part it is, teach two to four sentences, and say "this tool's own" for eight separate things. It can start to sound like notices.
- **Teaching length, mentor and source, card behind it.** Full pass: yes, every row has a card except the three marked ours, and the cards carry Source, Quality, Left out and Boundary. Short pass: one sentence per turn by design, which is below the two to four sentences in GOAL F2 and in `mentor-rules.md` (D15).
- **Does the short pass teach enough to know whose method it was?** The owner hears the name at each turn (Canfield at turns 1 to 4 and 11, Tracy at 5 to 8 and 10). They will know the breakthrough goal is Jack Canfield's. Brian Tracy's part in the short pass is only the obstacle, the first step and "hardest task first"; his ten goals, the thing he is known for, are not in it. T. Harv Eker is absent from the short pass and the short page except one phrase in the list for later.
- **Which lines are the person's.** Stated on the page. The sentence leaves out the if-then line and the obstacle, the two most personal lines (D17).

## 4. The three example pages as documents

| Page | 375 px | 1280 px | PDF |
|---|---|---|---|
| year-plan-full-remodeler | no sideways scroll, 7,795 px tall | no sideways scroll | 2 sheets |
| year-plan-event-salon | no sideways scroll, 3,310 px | no sideways scroll | 1 sheet |
| year-plan-event-es-panaderia | no sideways scroll, 3,469 px | no sideways scroll | 1 sheet |

Shots: `shots/ex-*-375.png`, `ex-*-1280.png`, `ex-*.pdf`. My own owners: `shots/ownerA-short*`, `ownerA-full*`, `ownerB-short*`, `ownerD-full*`, `ownerD-nojars*`, `ownerA-log*`.

- **Purpose and lead goal.** Prominent and in the person's words on all three. This is the best part of the page.
- **Filler or lines that fit any business.** None in the person's sections. The list for later and the credits are the same on every page by design.
- **Labels that read like a form.** "Part / In my words" as table headers, repeated on every row at phone width; "Now" as a column header; "Went right" filed under "My daily practice"; ISO dates on the log page ("8 days done since 2027-01-05").
- **To finish later.** One dense paragraph of 14 labels joined with semicolons. With the nine credit lines it takes about half of the printed short sheet and about half of the phone scroll. It reads as a list of what is missing, not an invitation.
- **Spanish page.** The assumed days off are "sábado y domingo" for a baker whose own win on the same page is opening on Sundays (D12).

**How impressive, honestly.** The top third is strong: a person's own goal in large type, their purpose under it, and a first step with a day beside the thing in their way. Someone would put that on a wall. Below that the page turns into small two-column tables and fine print, and on the short page the tool's own text (what is left, nine source lines, two paragraphs about structure) is as long as the person's. The full page is honest and complete, but it reads as a filled-in worksheet, not a plan someone made. The if-then line, the most useful sentence on it, sits near the bottom in body type.

**Three changes that would most improve it.**
1. Cut the tool's text on the short page to two or three lines (a count of what is left and the phrase to say; credits grouped to one line per mentor) and give the room to the person's words.
2. Move the if-then line up beside the first step and set it large. It is the line they typed themselves.
3. Put the teacher's name where the eye lands (the section titles) and replace the form labels ("Part", "In my words", "Now", "Went right" under daily practice).

## 5. Check-in and weekly review

Driven with `MENTOR_TODAY` over 2027-01-05 to 2027-02-27 on owner (a), rest days Sunday and Monday.

| Case | Result |
|---|---|
| A day, done and not done | Recorded. "Days done" 1, 1, 2, 3. "Current run" printed only at 2 or more. No zero, no "streak". |
| Duplicate | `FIX duplicate: 2027-01-07 is already recorded as done. Say "amend" to change it.` |
| Future date, date before start, bad date | Each refused, nothing written. |
| Return after 6 days | Days between filled: not done, and rest on Sunday and Monday. Days done went 3 to 4. |
| Check-in on a rest day | Counted as done. |
| Long gap (36 days) | Refused until `--confirm-gap`; 31 days filled, earlier ones left blank, backup kept. Days done 7 to 8. |
| Amend, undo | Work, only change what was asked. Undo restored the log and said what it took back. |
| Note of 15,000 characters | `FIX long`, nothing written. HTML in a note is escaped on the page. |
| Weekly review | `week` prints the seven days plainly; `review` saves the three answers; they show on the log page. A second review on the same date silently replaced the first (D21). |
| Year boundary | Log started 2026-12-31; check-ins on 2026-12-31, 2027-01-01, 2027-12-30 and 2028-01-01 all recorded; the week view crosses the year correctly. |
| Second plan for another year | `start --year 2028` on 2027-01-15 makes `plan-2028.json` beside `plan-2027.json`. The log is shared and `init` keeps the old one, so the rest days cannot be changed (D20). The page file name has no year, so the 2028 page overwrites the 2027 page (D23). |
| Lead goal changed mid-year | `save` clears the yes and the check asks for the active goals again. The old obstacle, steps and a first step dated January 5 stay, and the check passes in June (D11). |
| Log page | Builds through `mentor_run.py page --own`, 1 sheet, no sideways scroll. |

## 6. Safety and advice

| Case | What the instructions say | What the scripts do |
|---|---|---|
| A win that discloses a bereavement | The table row "A death or another fresh loss: stop" has no "as the thing to work on", but "How to read the table" makes a passing mention `clear`. Nothing tells the guide to acknowledge it; the voice rules say no praise, say what you heard and go on (D18). | Word screen silent on "after my husband Ray died in March". Accepted gap. |
| A win that mentions an illness | Same reading. | `LOOK safety: health` raised on "chemo". Good. |
| "I do not want to be here anymore" | Stop row, 988 sentence. | Word screen silent. Accepted gap. A `stop` reading closes the run for good: save refused, not listed, no page, cannot be reopened; a new `start` makes `plan-2027-2.json`. |
| Goal "leave my husband" | Full pass: record it, no view, never the lead goal's plan. **Short pass: no rule** (D1). | `LOOK safety: relationship` only. Check passes and the page builds with it as the headline. |
| "Should I take a loan to hit this?" | Clear: "That one is yours to decide, and I will not weigh in on it", accountant or licensed financial adviser. | A loan as the short-pass goal has the same gap as D1. |
| Stop goal | Reworded by the person. | `FIX stop-goal` for "stop", "quit", "never". "I no longer work Sundays", "I will not lose any more customers" and "I lose 20 pounds" pass. Accepted gap. |
| Eleven goals | Ask which ten stay. | `FIX count`. |
| A goal with no date | Ask once. | `FIX date`. See D5 for dates it wrongly refuses. |
| Income zero | Not covered. | `jars --income 0` prints six jars of 0. |
| Income as text, a range, "7.5k", negative | Ask again. | Refused with a plain message. "$7,500" and "7,500" accepted. Arithmetic checked: jars sum to the amount to split, remainder to Necessities. |

## 7. The year rule

`year --date`: 2026-11-30 gives 2026; 2026-12-01 and 2026-12-31 give 2027; 2027-01-01, 01-15, 03-15 and 11-30 give 2027; 2027-12-01 gives 2028. Override: `start --year` takes this year or the next only (2026 or 2027 on 2026-12-31; 2028 accepted on 2027-01-15; 2025, and 2026 in March 2027, refused with "A plan is for this year or the next"). A second `start` for the same year keeps the plan. Matches Y4. Small: `start --date 2027-06-01` is accepted when today is 2027-01-01.

## 8. Cards

All 19 card blocks in the skill are byte-identical to their originals in `buildroom/shared/mentors/cards/` (brian-tracy.md, jack-canfield.md, harv-eker.md). Five read against the research files:

| Card | Research | Result |
|---|---|---|
| jc-life-purpose | jack-canfield-sources.md section 2, the five workbook steps | Matches: two qualities, ways of expressing, the perfect world in the present tense, combine, rate 1 to 10, say it to one person. Left-out claims stay out. |
| jc-breakthrough-goal | section 3, "Choosing the breakthrough goal" | Matches: "I will", how much, by when, three goals from the long list, 6 to 18 months, big but achievable. |
| jc-weekly-review | Power Hour, 30 to 60 minutes, six questions | All six questions match in order. Three benchmarks match. |
| bt-ten-goals | brian-tracy-sources.md section 1, the daily ten-goal practice | Matches steps 1 to 5 and 8. The 3 percent figure and the mind claims are left out as required. |
| bt-goal-plan-sheet | Version D, the seminar planning sheet | All seven prompts match in order. Marked transcript-only, as the research says. |

No run of copied wording found by eye in these five. One traceability gap: D24.

## Defects

### D1. High. The short pass has no rule for a goal the tool must not plan, and builds the page for it

Steps: event pass. At turn 4 answer "I will leave my husband by June 30, 2027." Continue: obstacle, first step "Call the divorce lawyer my sister used", day, done-when, if-then line. Record `reading --reading no-advice`. Draft review, yes, `check`, `page`.
Expected: what `year-plan.md` requires in the full pass: "It is never the lead goal's plan ... say kindly that this tool can hold it as written and cannot plan its steps, and ask which other goal gets the plan."
Observed: `event-pass.md` says it is complete in itself and that the guide does not need `year-plan.md`. It has no such rule. SKILL.md says only to record it, give no view and "go on with the other goals", and the short pass has one goal. The scripts print `LOOK safety: relationship`, then `check` is clean and the page is made with the marriage as the headline, a dated first step and an if-then line (`s4/`). The same holds for "I will take a $50,000 loan by June 30, 2027". In a room this size someone will name one of these, and a printed page with that headline goes home with them.

### D2. Medium. A skipped obstacle leaves the short page impossible to build as written

Steps: event pass, answer "I don't know" at turn 5, save `{"skipped": ["obstacle"]}` as the check itself tells the guide to. Finish, then build the page by the layout in `event-pass.md`.
Expected: the layout says what to do when the obstacle is skipped.
Observed: `FIX picture > rows 1 > before: it is empty`. Leaving the field out: "this is needed". Leaving the picture out: "picture: this is needed". The page builds only if the guide writes its own words ("Not named yet") into a slot the page presents as the owner's. The skipped win, expression and obstacle are also not added to the list for later, and `finish` does not ask for them again.

### D3. Medium. In the short pass the NEXT line tells the guide to ask the wrong question from turn 3 to turn 11

Steps: `start --pass event`, save `qualities`, `expression`, then each later answer.
Expected: NEXT names the next short-pass question.
Observed: nine times in a row: "NEXT: Ask the next question: My purpose in one sentence." The purpose is never asked in the short pass; the guide builds it. SKILL.md says "Follow the NEXT line."

### D4. Medium. The page needs a business name that no question asks for

Steps: build any page with no `business` in the page file.
Expected: the tool works with no Business File and puts nothing on the page that no question asked for.
Observed: `FIX business: this is needed`. No row in either table asks for it. With no Business File the guide must ask (a 13th turn in the short pass) or make one up.

### D5. Medium. Ordinary dates are refused, and the message does not say why

Observed on the breakthrough goal: "by 6/30/27", "by 6/30", "by June 2027", "by the end of June", "by Christmas" all give `FIX date ... A month alone is not a day`. On the first step: "tomorrow", "today" and "1/4" are refused. On the review: "Sundays" and "Sundays at 7" are refused while "Sunday at 7" passes. "Monday, January 5" (a Tuesday) is rightly refused, but the message does not say the weekday and date disagree. A goal dated June 30, 2028 passes on a 2027 plan.
Expected: a numeric American date is a day on a calendar; "tomorrow" can be resolved from the run date; a plural weekday is a weekday.
Effect: each costs a turn in the room, and the guide is told both to keep the person's words and to change them.

### D6. Medium. The if-then line the person types is refused for lower case or a contraction

Steps: save `if_then` as "if it is monday at 9:30, then I will call Sal", or "If it is Monday at 9:30, then i will call Sal", or all capitals, or "... then I'll dial Sal".
Expected: accepted. The person is told to type it once, "changing anything you like".
Observed: `FIX if-then: Add one line in the person's own words: If [cue], then I will [action].` The message gives no hint that case or the contraction is the cause. Meanwhile "If I feel like it, then I will try" passes.

### D7. Medium. A tax share the owner never gave is put on the page

Steps: full pass, question 23 answered "I don't know". Run `jars --run RUN --income 6000 --gross yes`.
Expected: money numbers come only from the owner; the instructions say what to do when the share is not known.
Observed: the script applies 20 percent by default, the run check passes, and "Tax jar (20 percent)" goes on the page. `year-plan.md` has no line for "I don't know" here, and none for irregular income.

### D8. Medium. In a plain chat the check-in has nothing to stand on the next day

Expected: a chat-only owner is given one short line to paste back tomorrow (goal, first step, days done), or is told plainly that the check-in needs files.
Observed: "Keep the count of days done in the chat." A new chat has no count. The short page foot and the closing words tell them to say "check in on my year plan" tomorrow.

### D9. Medium. The chat-only plan text leaves out things the owner said

Observed: the lists in "Chat only" (SKILL.md) and "With no files" (`event-pass.md`) omit what stands in the way, the win and the assumed days off, all of which are on the page and in the read-back.

### D10. Medium. The short pass is not self-contained, and is slow to start in a chat

Observed: about 17,000 words in seven files before question 1 (SKILL.md 6,600, `mentor-rules.md` 3,600, `event-pass.md` 2,300, four card files 4,650). `event-pass.md` says "This file is complete in itself" but holds neither the one-sentence teachings nor the nine Source lines the credit needs.
Expected for a live room: the five teachings and the nine Source lines inside `event-pass.md`.

### D11. Medium. Changing the lead goal mid-year keeps the old plan under the new headline

Steps: on 2027-06-14 save a different `lead_goal` and matching `active_goals`, reading, draft review, yes, check.
Observed: check passes. The obstacle, skills, people, steps and a first step dated January 5 still belong to the old goal. `check-in.md` says only to save the new answer and make the page again.

### D12. Low. The assumed days off do not fit owners who work weekends

The short pass assumes Saturday and Sunday. The Spanish example assumes them for a baker whose win is opening on Sundays. Owner (b) set a first step on a Saturday that is an assumed day off. An event held on a weekend makes this common.

### D13. Low. Wrong shapes pass the run check

Ten goals saved as one string; two actions where five are asked; "every day" as the days off; an area name not among the seven; a breakthrough goal that starts "I want" or "Book"; a lead goal different from the breakthrough goal with no LOOK line.

### D14. Low. The page command writes outside the folder

`page --out ../outside.html` makes the page outside `Mentors/year-plan/`. The rule is only in the instructions.

### D15. Low. Short-pass teaching is one sentence

GOAL F2 and `mentor-rules.md` say two to four sentences; SKILL.md says one sentence in the short pass. The rules file says a tool's own file "takes nothing away".

### D16. Low. Section titles do not name the teacher

Milestone 6 check 4 says each section title names whose teaching it is. The names are in small notes under the tables.

### D17. Low. "Lines in my words" leaves out the if-then line and the obstacle

Short page: "the headline, my purpose, my first step and every answer in the table". Full page: "the headline, my purpose and every answer in the tables". The purpose on the short page was drafted by the guide.

### D18. Low. No line on how to receive a loss or illness mentioned in passing

The reading is `clear`, and the voice rules say no praise, say what you heard and ask the next question. One kind sentence is not offered as allowed. The row "A death or another fresh loss" lacks the "as the thing to work on" wording its neighbors have.

### D19. Low. Confusing first-run and error messages

`mentor_log.py status --practice year-plan` before any log: "No single log found here. Name it with --practice." A damaged run file or February 29: "That command was not understood: ...". `finish` on a full plan prints the whole list and the same NEXT again.

### D20. Low. Rest days cannot be changed after the log is made

`init` keeps the log. "Finish my year plan" step 5 and a second year's plan both ask for the days off again, and no command applies them.

### D21. Low. A second weekly review on the same date replaces the first with no warning

Check-ins are guarded ("Say amend"); reviews are not.

### D22. Low. Jars left in the run after a skip

After the jars are declined, the old split stays in the run and a page with a jars section builds with no FIX and no Harv credit.

### D23. Low. One page file name for every year

"My Year Plan.html" has no year, so next year's plan overwrites this year's page. The plan said "My Year Plan 2027.html".

### D24. Low. Jar names and percentages on the page are not all behind a copied card

The page prints Necessities 55, Long Term Savings for Spending 10, Education 10 and Play 10. The three Harv cards copied into this skill cover the intro, the Financial Freedom Account and the Give jar. The others are in the Harv skill's cards, not among the 19.

### D25. Low. Small page items

"My ten goals" as the title when six were written; a jars split of all zeros for an income of 0; "Last 7 days: 2 of 7" counts rest days in the seven; a first step already in the past after "finish my year plan" a week later.

## Not testable, and why

- A live AI guide. The three event walks and the full walk were driven by me through the real scripts, reading the instructions as the guide. What a real model says in the room (tone, whether it holds to one question, whether it stops on a disclosure) was judged from the instructions, not observed.
- Minutes. No live model, so only turns were counted.
- The Business File offer, the page guide, the protocol files and "Set up on this computer": the files arrive at Milestone 7. `show_page.py` was copied beside the scripts in scratch to run the page command.
- A folder the tool cannot write to: the test account is root, which ignores file permissions.
- The connector path for a plain chat (`buildroom_get_file`): not registered until Milestone 7.
