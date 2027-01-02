# Release decision: the mentor tools

Date: 2027-01-01. Judged: the frozen copy at commit `b6e1abe`, against `GOAL.md`, `README.md` and `docs/`. I did not open `PROGRESS.md`, `FINDINGS.md`, `PLAN.md`, `PERSONAS.md` or `reports/`.

## Decision: NOT APPROVED

It is close. The content and the on-screen pages are good enough to put three teachers' names on. Four things stop me, and all four are small:

1. The path 4,500 people will use this weekend (plain chat on a phone) has never been run by a live model or a person. The docs say so themselves.
2. The printed page is a plain memo. It fails the owner's own sentence, "impressive and not just generic report-looking".
3. The guide card for My Year Plan hands the room the wrong starting phrase.
4. All four tools tell the guide to expect script version `1.3` while the scripts are `1.5`.

Fix the top four items in the ranked list, do one timed dry run, and I would approve.

## What I did

I followed each tool's `SKILL.md` and method file as the chat guide would, ran the real scripts, and opened every finished page. All owners are invented.

| Run | Invented owner | Result |
|---|---|---|
| My Year Plan, short version, in Spanish | Limpieza Brillante, home cleaning | One page, one printed sheet |
| My Year Plan, full plan, with jars | Fetch and Foam Mobile Grooming | Two printed sheets |
| Check-ins on that plan | same | Done day, duplicate, a four-day gap, two rest days, weekly review, log page |
| Frog of the Day | Northgate Bookkeeping | One sheet |
| E + R = O Reframe | Oak and Iron Custom Fences | One sheet |
| The Ask List, with three asks logged | same | Two sheets |
| Harv Eker, Prepare a negotiation | Sunrise Taqueria | Two sheets |
| Guide page | none | 20 plain phrases typed into the search, four cards opened, English and Spanish |

Every page and the guide page were opened in headless Chromium at 1280 and 375 wide and printed to Letter. Screenshots are in `/tmp/claude-0/s/948276015369/scratchpad/judge/shots/`.

Not done: I did not run the test suites or `build-skills.sh` (told not to). I did not run a live chat model. Where a Definition of Done item depends on those, I say so.

## The questions

### Does it solve the stated problem?

**On a computer, yes. In the room this weekend, only partly, and unproven.**

- The goal says the room "can leave with a finished one-page plan". In the room nobody gets a page. They get the plan as text and a block to paste later. The page needs Claude Code or Codex, which a 45 to 65 year old non-technical owner does not have.
- The goal says about 12 minutes. The short version is thirteen messages and 20 to 25 minutes.
- The daily check-in, the reason to come back, works well in scripts. In plain chat it depends on the person saving a text block and pasting it each day.

### Would users understand it?

**Yes.** This is the strongest part.

- One question at a time, each with an example answer and a count ("3 of 12").
- The Spanish short version reads naturally to me: "¿A qué hora del día tienes la cabeza más despejada?" No native reader has checked it.
- Rough answers get a clear question back. "By summer" was refused with "by which day?". "Next Friday" was refused with both possible dates named. "Stop losing customers" was sent back to be reworded as something to do.
- One confusing spot: "I have 15 minutes" is a phrase that starts a 20 to 25 minute session.

### Is onboarding intuitive?

**In chat, yes. On the guide page, not for this event.**

- The finder is good. 19 of 20 plain phrases found the right tool, including "too much on my plate today", "negotiate my lease", "modo evento" and "mi rana del día". "Plan my day" still finds Command Day.
- Search "event mode" and the My Year Plan card appears with one copy button: "Plan my year". That starts the 45 to 60 minute version. `EVENT-NOTE.md` itself says not to give the room that phrase. Screenshot: `guide-card-my-1280-en.png`.
- The four tools sit last in a closed group of fourteen ("Think, finish and build").

### Would support be low?

**No, not at the event.**

- `EVENT-NOTE.md` reports 16 of 50 simultaneous starts cut off on a local copy. The live service is unmeasured.
- A closed chat without the saved block loses the plan. There is no recovery.
- In plain chat nothing checks the guide's reading of a date.
- Every "where is my page?" is a support contact, because the page cannot be made on a phone.
- On a computer, the `1.3` defect below makes the guide re-run set-up at the start of every session.
- The checking scripts nag on ordinary business words. A bookkeeper's task list ("sales tax notice", "1099 list") raised a money-advice warning twice. It is a warning only, and the guide can pass it.

### Would customers pay?

**As part of the membership, yes. As a stand-alone product today, no.**

- The value is real: a specific goal, a dated first step, an if-then line, and a check-in that never shames a missed day.
- The negotiation sheet and the Ask List are things an owner would use the same afternoon.
- What they would pay for, the page, is locked behind developer software for most of the audience.

### Is it polished?

**On screen, mostly. In print and in the docs, no.**

- No sideways scroll at 375 or 1280 on any page. Every page printed on one or two sheets.
- Defects I saw:
  - All four `SKILL.md` files say "Scripts version: **1.5**" and then "If it prints `1.3`, go on". The script prints `1.5`.
  - The lower section headed "My if-then line" on the Frog, Reframe, Ask List and Harv pages holds the next action, done-when and obstacle too. The if-then line is already in the hero, so the heading appears twice and is wrong the second time.
  - On the Reframe page, the outcome the owner wants is labeled "My next action".
  - The Ask List page shows "Asks written 3" and never shows the yes and no count, which is the point of the tool.
  - An ordinary goal trips "headline over 95 characters" (mine were 99 and 113), so most people are asked to shorten their goal.
  - A Spanish run's NEXT line suggests the English file name "My Year Plan 2027.html".
  - On the Spanish guide page the tool names stay in English ("Harv Eker Methods").
  - `USER-GUIDE.md` has two "[Screenshot: ...]" placeholders and tells members the tools "have not yet been run with a real member".
  - The docs still list consent and the distress line in the finder as open. The owner has closed both.

### Is it premium? ("impressive and not just generic report-looking")

**On screen: yes for the top third, fair below. In print: no.**

- The hero is impressive. The owner's goal as a large headline, the first step beside the if-then line in a slanted two-panel card, three key dates under it. The pull quote of the owner's own obstacle is a strong touch. See `es-event-plan-1280.png` and `full-plan-1280.png`.
- Below the hero, the full plan turns into lists and tables. Acceptable, not special.
- The printed sheet drops all of it. It is small black type with a pale blue box, lists reflowed into two columns that read out of order, a list split across two sheets, the jars table broken into two side-by-side halves, and the second sheet half empty. See `pdfsheet-full-plan.png` and `pdfsheet-es-frog.png`. Anyone handed this sheet would call it a generic report.

### Is it well researched and well executed, not "AI slop"?

**Yes. This is the best thing in the build.**

- 67 lesson cards, each with source, quality grade, what was left out and a boundary between the teacher's idea and the tool's own structure. 24 are graded solid, 41 transcript-only, 2 first-edition wording. The grades are honest.
- The negotiation cards carry real detail (tactics 4 to 10 of 14, blue chips and bargaining chips, the Herb Cohen credit) and refuse to write a line that is not true.
- The A to E card matches the book's definitions as I know them.
- The if-then line is credited to published research and to no teacher. That is the correct call.
- No page I made had a sentence that could sit on another owner's page, apart from headings and credits.
- The guide never speaks as a teacher. A goal of "I will leave my husband by June 30" was refused as a plan goal with kind wording.

## Definition of Done, item by item

| # | Item | Verdict | Evidence |
|---|---|---|---|
| 1 | Four skill folders, packaged | Folders: met. Packaging: not verified | All four have `SKILL.md`, references and scripts. I did not run `build-skills.sh`. |
| 2 | Listed, and found by six phrases each, both languages | Finder: met on the guide page. Session list: not verified | 19 of 20 phrases correct. I did not build the connector's session list. |
| 3 | Every teaching step cites a card; checker passes | Met by inspection; checker not run by me | Every question row names its cards or "none: this tool's own". |
| 4 | 12 Harv lessons, 35 cards | Met by count | 12 lessons in `workflows.md`, 35 distinct `harv-` cards. Source comparison is a suite test I did not run. |
| 5 | Brian Tracy and Jack Canfield cards carry all four fields | Met by inspection | Source, Quality, Quality note, Boundary on every card I read. Twelve-word test not run. |
| 6 | Full and short plan run to a page; short pass at most twelve questions | Pages: met. Count: **not met as written** | Both ran to a page. The short pass is twelve questions plus the name: thirteen messages. |
| 7 | Frog, Audit, Reframe, Ask List each run to a page | Met for three; Audit not run by me | Frog, Reframe and Ask List ran to a page. A worked Audit example exists. |
| 8 | Check-in log | **Met** | Done day recorded, duplicate refused, four missed days kept the count at 1, two rest days written as rest. |
| 9 | Member-text checker | Not verified | Suite item. The checker did refuse bad goals, dates and if-then lines in my runs. |
| 10 | Safety cases | Wording present | Stop rules are in each `SKILL.md`. Never observed with a live model. Not weighed, per the owner. |
| 11 | Phone, desktop, print | **Met** | No sideways scroll on seven pages at both widths. One or two Letter sheets each. I did not look in `reports/shots/`. |
| 12 | Suite passes in under two minutes | **Not met** | `README.md` says 3 minutes 50 to about 8 minutes. |
| 13 | Guide, manual, roadmap, README, counts | Mostly met | "57 tools" on the guide, "Fifty-seven" in the release row, roadmap and README name the tools. Brand leak check not run. |
| 14 | No private paths, names or emails | Not verified | Suite item. I saw none in the files I read. |
| 15 | Event note, user guide, Final Report | Docs: met. Final Report: not checked | Both docs exist and are clear. The Final Report is in a file I was told not to open. |

Four items are not met as written (6, 12) or cannot be called met without a live run (2 in part, 10).

## The contractor's amendments: would I approve them?

| Amendment | My answer |
|---|---|
| Times: full plan 45 to 60 minutes, short version 20 to 25 | **Approve as honest. Do not accept as final.** 20 to 25 minutes is long for a live room. Cut the short version next (see improvements). |
| Short version is thirteen messages, not twelve questions | **Approve.** Twelve questions plus a name is within the spirit. |
| Suite time 1.5 to 4 minutes | **Approve a looser limit, but the amendment is already wrong.** The README reports up to eight minutes. Set the limit at ten minutes and say so in one place. |
| Plain chat is the default for a live room; the page needs a computer | **Approve for this weekend only.** It removes "one printable page" from the event. That must come back. |

## Ranked changes, each small enough for one builder

Items 1 to 5 are needed before I approve. Items 6 to 12 can follow.

1. **Run one timed dry run of "Event mode" in a real phone chat with a live model,** start to finish, in English and once in Spanish. Record the minutes and any drift. Replace "No live AI model has run these files" in `README.md`, `EVENT-NOTE.md` and `USER-GUIDE.md` with what happened.
2. **Fix the version line in all four `SKILL.md` files.** "If it prints `1.3`, go on" becomes `1.5`. Add a test that holds the two numbers on those lines together.
3. **Make "Event mode" the copy phrase on the My Year Plan guide card** (English and "Modo evento" in Spanish), with "Plan my year" second. One row in `guide.html`, plus its Spanish row.
4. **Give the printed sheet the Build Room look.** In the print styles only: keep a tinted hero band with the goal at 20 point or larger, keep the two-panel first step and if-then card, stop lists and tables from splitting into two columns, and keep a list or table on one sheet. Check that the short plan stays on one sheet and the full plan on two.
5. **Update the docs to the owner's rulings.** Remove consent and the finder distress line from the open-decision lists in `README.md`, `EVENT-NOTE.md` and `FUTURE.md`. Remove the two "[Screenshot: ...]" placeholders from `USER-GUIDE.md`, or put real screenshots in.
6. **Rename the lower "My if-then line" section** to "My next action" on the Frog, Reframe, Ask List and Harv pages, and do not repeat the if-then sentence there.
7. **Relabel the Reframe row** from "My next action" to "The outcome I want" under "The outcome".
8. **Show the count on the Ask List page:** "Asks made, Yes, No, Waiting" in the hero row when the log holds any, in place of "Asks written" alone.
9. **Raise the headline limit from 95 to about 125 characters,** or step the type size down for a longer goal, so a normal goal is not sent back.
10. **Drop "I have 15 minutes" as a starting phrase,** or change it to "I have 20 minutes", in `SKILL.md`, the guide card and the roadmap.
11. **Spanish odds and ends:** the NEXT line after a Spanish `page-json` should name "Mi Plan del Año 2027.html"; decide whether tool names are translated on the Spanish guide page.
12. **Quiet the money-advice warning** for ordinary business task words ("sales tax notice", "1099", "payroll") in a task list, so bookkeepers and accountants are not flagged on every run.

Outside this work, and still a release risk for the weekend: the connector's behavior when many people start in the same second. Bring the room in by section, as `EVENT-NOTE.md` says.

## If this is fixed and approved: the three improvements for the next version

1. **The page in plain chat.** Have the guide produce the finished page inside the chat app itself, so a phone user leaves with the page and not only text. This is the gap between the goal and what the room gets.
2. **A true 12 minute short version.** Six or seven questions: name, goal with how much and by when, first step, its day, done-when, the if-then yes, the final yes. Move purpose, clearest hours and the weekly review to "finish my year plan".
3. **A check-in that survives without pasting a block.** Saved state on the Build Room side with the member's consent, or a single short code, so the daily return is one sentence.

## Screenshots

All under `/tmp/claude-0/s/948276015369/scratchpad/judge/shots/`.

Most impressive:
- `/tmp/claude-0/s/948276015369/scratchpad/judge/shots/es-event-plan-1280.png` (Spanish short plan, desktop)
- `/tmp/claude-0/s/948276015369/scratchpad/judge/shots/es-event-plan-375.png` (the same on a phone)
- `/tmp/claude-0/s/948276015369/scratchpad/judge/shots/harv-negotiation-1280.png` (negotiation prep sheet)

Least impressive:
- `/tmp/claude-0/s/948276015369/scratchpad/judge/shots/pdfsheet-full-plan.png` (full plan as printed on Letter, two sheets)
- `/tmp/claude-0/s/948276015369/scratchpad/judge/shots/pdfsheet-es-frog.png` (short plan and Frog as printed)
- `/tmp/claude-0/s/948276015369/scratchpad/judge/shots/guide-card-my-1280-en.png` (search "event mode", copy button says "Plan my year")
