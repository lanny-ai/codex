# Release decision, second look: the mentor tools

Date: 2027-01-02. Judged: the frozen copy at commit `843f1d7`, against `GOAL.md`, `README.md`, `Your App.html` and `docs/`. I did not open `PROGRESS.md`, `FINDINGS.md`, `PLAN.md`, `PERSONAS.md` or `reports/`. The first decision is in `RELEASE-DECISION.md`.

## Decision: NOT APPROVED

It is a narrow no. The builder fixed almost everything on the first list, and the printed sheet, which was the worst thing last time, is now one of the best. Two defects stop me. Both are small.

1. **Three of the four tools cannot finish in Spanish on a computer.** Frog of the Day, the Reframe and the Six Jars lesson each refused the final yes with `FIX credit` and made no page. The same runs in English finished. `Your App.html` says "Each works in English and in Spanish".
2. **A short plan with an ordinary goal prints on two sheets.** `USER-GUIDE.md` and `Your App.html` both promise one.

Fix those two and I approve. Nothing else on my list needs to hold the release.

**The event path is not touched by either defect.** "Event mode" and "Modo evento" in a plain phone chat use no scripts and make no page. My Year Plan in Spanish also works with the scripts.

## What I did

I followed each tool's `SKILL.md` and method file as the chat guide would, ran the real scripts, and opened every finished page. All owners are invented.

| Run | Invented owner | Language | Result |
|---|---|---|---|
| My Year Plan, short version | Panadería La Espiga, bakery | Spanish | Page made. Two printed sheets |
| Check-ins on that plan, and its log page | same | Spanish | Two done days, a gap, one sheet |
| My Year Plan, full plan, with jars | Harbor Light Electric | English | Page made. Two sheets |
| Check-ins, weekly review, log page | same | English | Done day, duplicate refused, missed day, sick day, five-day gap, review, one sheet |
| Frog of the Day | Tallgrass Bookkeeping | English | Page made. One sheet |
| Frog of the Day | Contabilidad Pastizal | Spanish | **No page. `FIX credit`, 7 lines** |
| E + R = O Reframe | Taller Mecánico Hermanos Ruiz | Spanish | **No page. `FIX credit`, 4 lines** |
| E + R = O Reframe | Ruiz Brothers Auto Repair | English | Page made. One sheet |
| The Ask List, four asks logged | same | English | Page made. Two sheets |
| Harv Eker, Set up my Six Jars | Jardinería Robles | Spanish | **No page. `FIX credit`, 3 lines** |
| Harv Eker, Set up my Six Jars | Robles Lawn and Garden | English | Page made. Two sheets |
| The walk-through in `DEVELOPER-GUIDE.md` | Cedar Street Plumbing | English | Ran as written. One sheet |
| Guide page | none | both | 48 plain phrases plus 35 more, four searches on screen |

Eight finished pages and the guide page were opened in headless Chromium at 1280 and 375 wide and printed to Letter. I looked at every screenshot and every printed sheet.

Not done: I did not run the test suites (told not to). I did not run a live chat model (not allowed in this build). I packaged the skills from a scratch copy, so the frozen copy was never written to.

## The 12 items from the first decision

| # | Item | Now | Evidence |
|---|---|---|---|
| 1 | Timed dry run of Event mode on a phone | **Not done. Owner task by your ruling** | The docs still say no live model has run the files. That is true, and they say it plainly. |
| 2 | Version line in all four `SKILL.md` | **Done** | All four say `1.6` twice. The script prints `1.6`. A test holds the two numbers together. |
| 3 | "Event mode" as the copy phrase on the card | **Done** | Search "event mode": the button copies "Event mode". Search "modo evento" on a phone: it copies "Modo evento". |
| 4 | The printed sheet gets the Build Room look | **Done** | The dark band, the large goal, the two-panel card and the three figures all print. Tables stay whole. Full plan on two sheets. |
| 5 | Docs follow the owner's rulings | **Done, with leftovers** | Consent is marked closed in `FUTURE.md` and `Your App.html`. `USER-GUIDE.md` has no placeholders. `SOP.md` still has seven "[Screenshot: ...]" lines, and `ADMIN-GUIDE.md` still has a consent checkbox. |
| 6 | Rename the lower "My if-then line" section | **Done** | It is "My next action" on the Frog, Reframe, Ask List and Jars pages. The if-then sentence is not repeated where the top card shows it. |
| 7 | Relabel the Reframe row | **Partly** | "The outcome I want" is now labeled right. A new "My next action" row sits between "The outcome I got" and "The outcome I want", out of order. The next action now appears four times on that page. |
| 8 | Show the count on the Ask List page | **Done** | "Asks made 4, Yes 2, No 1, Waiting 1" in the top row, and an "Answer" column ("No. Smaller ask: Yes"). |
| 9 | Raise the headline limit | **Partly** | The limit is about 125. My 129-character goal still got the note. Two notes now disagree in one output: "holds about 125" and "Under 95 reads better". |
| 10 | Drop "I have 15 minutes" | **Done** | The card and the docs lead with "Event mode". The tool still answers to "I have 15 minutes" and lists "I have 20 minutes" first. That is the right call. |
| 11 | Spanish odds and ends | **Partly, and it broke something** | The Spanish run now names "Mi Plan del Año 2027.html". Tool names on the Spanish guide page are still English ("My Year Plan"). The Spanish credit lines added in this round are what cause defect 1. |
| 12 | Quiet the money-advice warning | **Done** | A bookkeeper's list with "sales tax notice", "1099 list" and "payroll" saved with no warning. |

Eight done, three partly, one left to the owner.

## The two defects, in detail

### 1. Spanish runs of three tools end with no page

- What happens: after the last question and the draft review, saving the owner's yes prints `FIX credit: Credit this card under Where this comes from: its Source line word for word ...` once for each card. `check`, `page-json` and `page` repeat it. No page is made.
- Why: a Spanish page now prints each source line in Spanish ("página de actividades del día 5"). The check still wants the English line word for word. My Year Plan passes because its credits use the short form, one line for each teacher.
- Where: `source_es` in `buildroom/shared/mentors/mentor_more.py`, against the credit check near line 969 of `mentor_text.py`. `source_es` arrived in commit `5b93364`, the last fix round.
- Why the 840 checks missed it: the only Spanish worked examples are the three year plans.
- What a member sees: a Spanish speaker on a computer answers twelve questions, and the guide cannot make the page. The instructions tell it to fall back to words, so nothing is lost, but the page was the point.
- Not affected: plain chat in any language, and My Year Plan in Spanish.

### 2. The short plan spills onto a second sheet

- My Spanish short plan had a 129-character goal. It printed on two sheets at Letter and at A4. The second sheet holds three lines of footer. The first sheet has room left.
- The run printed a headline note but no note about sheets.
- With a 91-character headline the same plan printed on one sheet. The English walk-through plan printed on one sheet.
- A goal with two numbers and a date runs past 125 characters easily, so many members will get the orphan sheet.

## The questions

### Does it solve the stated problem?

**On a computer in English, yes. In the room, in words only, and unproven live.**

- Every run ended with a goal, a dated first step, a done-when and an if-then line in the owner's words.
- The room gets the plan as text and a block to paste. The page still needs Claude Code or Codex. The goal's "leave with a finished one-page plan" is not met for a phone.
- The short version is thirteen messages and 20 to 25 minutes, against the goal's "about 12 minutes".

### Would users understand it?

**Yes.**

- One question at a time, each with an example and a count.
- Vague answers get one clear question back. "Para el verano" was refused with examples of dates that work. "Next Friday" was refused with both Fridays named. "I will stop relying on builders" was sent back to be reworded as something to do. A 60-minute block for a 90-minute task was refused with two ways out.
- The Spanish reads naturally to me: "¿A qué hora del día tienes la cabeza más despejada?" No native reader has checked it.

### Is onboarding intuitive?

**Yes, for someone already connected.**

- The guide page search sent 48 of 48 plain phrases to the right tool, six in English and six in Spanish for each tool.
- "Plan my day" still finds Command Day.
- The card's main button is now the right one for the room.
- The guide page's set-up steps still say a computer is needed. `FUTURE.md` lists that.

### Would support be low?

**Lower than last time. Not low at the event.**

- Gone: the version mismatch, the wrong card phrase, the bookkeeper warnings.
- Still there: 16 of 50 simultaneous starts cut off on a local copy, with the live service unmeasured. A lost block loses the plan. Nothing checks dates in plain chat.
- New: every Spanish speaker who tries Frog, the Reframe, the Ask List or a Harv lesson on a computer is a support contact until defect 1 is fixed.

### Would customers pay?

**As part of the membership, yes.**

- The Ask List with its count and the Six Jars page are things an owner would use the same day and show someone.
- The check-in log never shames: a five-day gap was filled in without comment and the count stayed at 2.
- As a stand-alone product, the page is still behind developer software for most of this audience.

### Is it polished?

**Mostly. The two defects above are the exceptions.**

- No sideways scroll at 375 or 1280 on any of eight pages or the guide page. No script errors.
- Smallest printed type is 10.5 points.
- Small things I saw:
  - The Reframe table order (item 7).
  - The Frog page prints "today at 3:00" under "Handed off". A page is read on another day.
  - The log page draws "Days I was due 7" as a bar three times the length of "Done 2". It is accurate, and it is the first thing the eye reads as a shortfall.
  - The Jars page labels "About $7,200 in a normal month in season" as "My monthly income".
  - On the second printed sheet of the Jars and Ask List pages, two thirds of the sheet is empty.

### Is it premium? ("impressive and not just generic report-looking")

**On screen, yes. In print, now yes.**

- The Six Jars page is the best page in the build: six glowing bars with the owner's own dollar amounts, then income, tax jar and what is left in large figures. See `jars-1280.png`.
- The year plan hero holds up in Spanish and on a phone. See `es-event-plan-1280.png` and `es-event-plan-375.png`.
- The printed full plan keeps the dark band, the goal in large type and the two-panel card, then sets the rest in clean black type with blue section marks. Nobody would call it a generic report. See `printed-full-plan-both.png`.
- Below the hero the full plan is still lists and tables. They are tidy and in the owner's words. That is acceptable.

### Is it well researched and well executed, not "AI slop"?

**Yes. Still the strongest part.**

- Every teaching step I followed names its card, and each card carries source, quality grade, what was left out, and the line between the teacher's idea and the tool's own structure.
- The Jars cards hold real detail: the hockey-team picture, the $4,000 check with $800 to tax, Give at 10 percent taken only from Necessities. The tool teaches only the two jars that have a card and says so.
- The if-then line is credited to published research, with the papers named on the page, and to no teacher.
- The arithmetic is the script's. The jars added to the amount split to the dollar.
- No page had a sentence that would fit another business, apart from headings and credits.

## Definition of Done, item by item

| # | Item | Verdict | Evidence |
|---|---|---|---|
| 1 | Four skill folders, packaged | **Met** | `build-skills.sh` on a scratch copy: 57 "built" lines, "Done.", and all four `.skill` files. No unresolved markers in the four `SKILL.md` files. |
| 2 | Listed, and found by six phrases each, both languages | Finder: **met** on the guide page. Session list: not verified | 48 of 48. I could not build the connector's own list without a live connector. |
| 3 | Every teaching step cites a card | Met by inspection | Every question row names cards or "none: this tool's own". Checker not run by me. |
| 4 | 12 Harv lessons, 35 cards | Met by count | Twelve rows in `workflows.md`. Source comparison is a suite test. |
| 5 | Cards carry all four fields | Met by inspection | Source, Quality, Quality note and Boundary on every card I read. |
| 6 | Full and short plan run to a page; at most twelve questions | Pages: **met**. Count: met only under the amendment | Twelve questions plus the name. |
| 7 | Frog, Audit, Reframe, Ask List run to a page | **Met in English. Not met in Spanish** | Frog, Reframe and Ask List ran to a page in English. Frog and Reframe failed in Spanish. I did not run the Audit. |
| 8 | Check-in log | **Met** | Day recorded, days done shown, gap did not reset, duplicate refused, early and future dates refused. |
| 9 | Member-text checker | Not verified | Suite item. It refused bad goals, dates and blocks in my runs. |
| 10 | Safety cases | Wording present | Stop rules are in each `SKILL.md`. Not observed live. Not weighed, per your ruling. |
| 11 | Phone, desktop, print on one or two sheets | **Met as written** | Eight pages, no sideways scroll, one or two sheets each. The short plan's second sheet is the defect above. |
| 12 | Suite passes in under two minutes | Not weighed | Run time is not a criterion, per your ruling. I did not run it. |
| 13 | Guide, manual, roadmap, README, counts, brand check | Mostly met | "57 tools" on the guide. The brand check could not run on my scratch copy, which lacked a file from outside `buildroom/`. |
| 14 | No private paths, names or emails | Not verified | Suite item. I saw none. |
| 15 | Event note, user guide, Final Report | Docs: **met**. Final Report: not checked | Both docs are clear and honest. The Final Report is in a file I was told not to open. |

One item is not met in one language (7). Everything else is met, met under an amendment, or a suite item I was told not to run.

## The contractor's amendments: would I approve them?

| Amendment | My answer |
|---|---|
| Times: full plan 45 to 60 minutes, short version 20 to 25 | **Approve.** They are honest and every surface now says the same numbers. Cut the short version in the next version. |
| Short version is thirteen messages, not twelve questions | **Approve.** Twelve questions plus a name. |
| Suite time | **Approve, and drop it as a criterion**, as you ruled. Correct the amendment's "one and a half to four minutes": the README reports up to nine. |
| Plain chat is the default for a live room; the page needs a computer | **Approve for this release.** It takes "one printable page" out of the event. That is the first thing to bring back. |

## Ranked changes, each small enough for one builder

Items 1 and 2 are needed before I approve. The rest can follow.

1. **Make Spanish pages pass the credit check.** In the credit check in `mentor_text.py`, accept a line equal to `source_es(source)` as well as the English source line. Then add one Spanish worked example each for Frog of the Day, the Reframe, the Ask List and the Six Jars lesson under `tests/mentors/examples/`, each driven to a finished page, so this cannot come back unseen.
2. **Keep the short plan on one sheet.** In the print styles, let the closing line ("Everything here is in my own words ...") stay with the section above it, or tighten the spacing under the hero, so a short plan with a 130-character goal prints on one Letter and one A4 sheet. Add that goal to the sheet-count test.
3. **Fix the Reframe table.** Order the rows: my response then, the outcome I got, the outcome I want. Drop the "My next action" row from that table. It is already in the headline, the card and the lower section.
4. **Make the two headline notes agree.** One note, one number. Today one says 125 and the other says 95.
5. **Correct `Your App.html` until item 1 lands,** or after it: "Each works in English and in Spanish" must be true when the owner reads it.
6. **Print a real date under "Handed off"** on the Frog page in place of "today at 3:00".
7. **Clear the doc leftovers:** the seven "[Screenshot: ...]" lines in `SOP.md` and the consent checkbox in `ADMIN-GUIDE.md`.
8. **Label a typical month as typical** in the Jars figure row: "A typical month" in place of "My monthly income" when the owner's words say so.
9. **Decide the Spanish tool names** on the guide page: "Mi Plan del Año" beside "Modo evento", or leave the English names and say why.

## Owner tasks, outside the build

- **One timed run of "Event mode" on a phone, in the chat app the room will use, before the event.** Then once as "Modo evento". This cannot be done inside the build.
- **The risk that remains until you do it:** no live model has followed these files. The count of thirteen messages, the 20 to 25 minutes, the date read-backs in plain chat, and the stop rules are all unobserved. If the guide drifts or runs long, you find out on stage. The run takes half an hour and removes most of that risk.
- Bring the room in by section. Starts at the same second were cut off on a local copy, and the live service is unmeasured.
- A native reader for the Spanish, or do not announce Spanish from the stage.
- Ship or hold Frog of the Day over the four cards read in an unofficial edition.

## If this is fixed and approved: the three improvements for the next version

1. **The page in plain chat.** Make the finished page inside the chat app, so a phone user leaves with the page and not only text. This is the gap between the goal and what the room gets.
2. **A true 12 minute short version.** Six or seven questions: name, goal with how much and by when, first step, its day, done-when, the if-then yes, the final yes. Move the rest to "finish my year plan".
3. **A check-in that survives without pasting a block.** Saved state on the Build Room side with the member's consent, or one short code, so the daily return is one sentence.

## Screenshots

Kept outside the repository, in the session scratch folder under `judge2/shots/`.

Most impressive:
- `jars-1280.png` (Six Jars page, desktop)
- `es-event-plan-1280.png` (Spanish short plan, desktop)
- `es-event-plan-375.png` (the same on a phone)
- `printed-full-plan-both.png` (full plan as printed on Letter, both sheets)
- `printed-frog-reframe.png` (Frog of the Day and the Reframe as printed, one sheet each)

Evidence against:
- `print-es-event-plan-1.png` and `print-es-event-plan-2.png` (the short plan on two sheets, the second nearly empty)
- `reframe-1280.png` (the "Then, and next" table order)
