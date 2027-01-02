# Release decision, third look: the mentor tools

Date: 2027-01-02. Judged: the frozen copy at commit `55fcba9`, against `GOAL.md`, `README.md`, `Your App.html` and `docs/`. I did not open `PROGRESS.md`, `FINDINGS.md`, `PLAN.md`, `PERSONAS.md` or `reports/`. The earlier decisions are in `RELEASE-DECISION.md` and `RELEASE-DECISION-2.md`.

## Decision: APPROVED

Both defects that held the release last time are fixed, and I checked each with new invented owners, not the builder's examples.

1. **Every tool I started in Spanish reached a finished page after the yes.** Frog of the Day, the Reframe, the Ask List, the Zero-Based Audit, the Six Jars lesson and the 30-day habit. Last time three of these ended with `FIX credit` and no page.
2. **A short plan with a long goal prints on one sheet.** English with a 129-character goal, Spanish with a 140-character goal, at Letter and at A4.

I found four new small defects. None stops a member from finishing, and none is on the event path. They are listed below as a short fix list. I would land them in one small round, before or just after the merge, and I do not hold the release for them.

**What this approval covers.** The build: the four tools, their pages and the docs, as checked by running the real commands. **What it does not cover.** No live AI model has followed these files, and no real person has used them. That is an owner task by your ruling, and the risk is stated plainly further down.

## What I did

I followed each tool's `SKILL.md` and method file as the chat guide would, ran the real commands, and opened every finished page. All owners are invented and none is one of the builder's examples.

| Run | Invented owner | Language | Result |
|---|---|---|---|
| My Year Plan, short version, 129-character goal | Larkspur Dog Grooming | English | Page made. One sheet, Letter and A4 |
| My Year Plan, short version, 140-character goal | Cerrajería Ortiz, locksmith | Spanish | Page made. One sheet, Letter and A4 |
| My Year Plan, full plan, with jars | Northgate Heating and Air | English | Page made. Two sheets |
| Check-ins, weekly review, log page | same | English | Done day, duplicate refused, missed day, future date refused, five-day gap, rest day, review. One sheet |
| Frog of the Day | Tapicería Montes, upholstery | Spanish | **Page made.** One sheet |
| Frog of the Day | Juniper Sign Co. | English | Page made. One sheet |
| Zero-Based Audit | Imprenta Rayo, print shop | Spanish | **Page made.** Two sheets. One heading in English (new defect 1) |
| Zero-Based Audit | Fernwood Photo Studio | English | Page made. Two sheets. Two different days at the top (new defect 2) |
| E + R = O Reframe | Pastelería Dulce Nube, bakery | Spanish | **Page made.** One sheet |
| E + R = O Reframe | Maple Row Dental Lab | English | Page made. One sheet |
| The Ask List | Lavandería La Espuma, laundry | Spanish | **Page made.** Two sheets |
| The Ask List, four asks logged | Pine Hollow Catering | English | Page made with the count. Two sheets |
| Harv Eker, Set up my Six Jars | Plomería Vega, plumber | Spanish | **Page made.** Two sheets |
| Harv Eker, Set up my Six Jars | Dockside Bike Repair | English | Page made. Two sheets |
| Harv Eker, Get unstuck | Copperline Mobile Welding | English | Page made. One sheet |
| Harv Eker, 30-day wealth habit | Taquería La Güera | Spanish | Page made. One sheet |
| Guide page | none | both | 48 fresh plain phrases and 16 tool names searched, two searches photographed at each width |
| Packaging | none | none | `build-skills.sh` on a scratch copy: 57 "built" lines, "Done.", four `.skill` files |

Sixteen finished pages and the guide page were opened in headless Chromium at 1280 and 375 wide and printed to Letter and A4. I looked at the screenshots and at an image of every printed sheet. No page scrolls sideways at either width. No page raised a script error. Every page printed on one or two sheets.

The rules held when I made ordinary mistakes as the guide:

- A sixth item in the Audit was refused until one was parked.
- A fourth ask was refused: the list holds three.
- An Audit next action that did not match a first step word for word was refused.
- An ask logged for next week was refused as a future date.
- A page cannot be made before the guide's draft review and the owner's yes.

Not done, and why:

- I did not run the test suites (told not to). The "849 checks" figure is the builder's.
- I did not run a live chat model (not possible in this build).
- I ran three of the twelve Harv Eker lessons, not all twelve.
- I did not build the connector's own session list. That needs a live connector.
- I never wrote to the frozen copy. `git status` there is clean.

## The nine items from the second decision

| # | Item | Now | Evidence |
|---|---|---|---|
| 1 | Spanish pages pass the credit check, with Spanish worked examples | **Done** | Six Spanish runs of mine reached a page. The page prints the source line in Spanish ("página de actividades del día 5") and the check accepts it. Six Spanish examples now sit under `tests/mentors/examples/`. |
| 2 | Short plan on one sheet | **Done** | 129 characters in English and 140 in Spanish: one Letter sheet and one A4 sheet each, with room to spare. See `sheet-short-en-1.png` and `sheet-short-es-1.png`. |
| 3 | Reframe table order | **Done** | Rows read: my response then, the outcome I got, the outcome I want. The "My next action" row is gone from that table. |
| 4 | One headline note, one number | **Done** | One note: "The headline is 129 characters long, and the top of the page holds about 125." The 95 note no longer prints beside it. |
| 5 | `Your App.html` true about Spanish | **Partly** | "Each works in English and in Spanish" is now true. The line "Every page sentence is in Spanish now" is false in one case (new defect 1). |
| 6 | A real date under "Handed off" | **Done** | "today at 3:00" prints as "Saturday, January 2 at 3:00", and in Spanish "Sábado 2 de enero a las 4:00". |
| 7 | Doc leftovers | **Done** | No "[Screenshot: ...]" line is left in `SOP.md`. The consent checkbox is gone from `ADMIN-GUIDE.md`. |
| 8 | Label a typical month | **Done** | "About $6,300 in a typical month" is labeled "A typical month". A plain monthly figure is still labeled "Mi ingreso mensual". |
| 9 | Spanish tool names on the guide page | **Owner task, by your ruling** | Still English names beside Spanish phrases. `Your App.html` lists it as your decision. |

Seven done, one partly, one with the owner.

## New defects, with exact steps

None of these stops a run. All four are small enough for one builder.

### 1. One English heading on the Spanish Zero-Based Audit page

- Steps: start the Audit with `--lang es`. Give one item a "no". Save its decision as `renegotiate`. Save a `freed` row for that item. Finish and make the page.
- What prints: the section heading "Where the freed time or money goes", in English, above the owner's Spanish sentence. Every other heading is Spanish.
- Why: the page falls back to the field's label, and the `freed` field in `buildroom-brian-tracy/scripts/mentor_defs.py` has no Spanish label.
- Why the tests missed it: the Spanish Audit example has a stop and a hand off, and no renegotiate.
- The section also does not say which item the sentence belongs to.

### 2. Two different days in the first two lines of the Audit page

- Steps: in the Audit, give three first steps with dates Tuesday, Wednesday and Friday. When asked which comes first, choose the Wednesday one. Finish and make the page.
- What prints: the headline says "My first step out is for Tuesday, January 5." The line under it says "Wednesday, January 6 at 9:00: Send the Harlan wedding to two editors as a paid test".
- Why: the headline takes the earliest date of all the first steps. The line under it takes the owner's chosen next action. See line 601 of `mentor_more.py`.

### 3. On a phone, the Reframe sort table reads wrong

- Steps: open any Reframe page at 375 wide. Look at "What I can act on, and what I cannot change".
- What shows: each thing the owner can act on becomes a row heading, and a thing they cannot change is printed under it with the label "I cannot change". It reads as "Calling Dr. Osei myself. I cannot change: Whether Dr. Osei tries the other lab". The label "I can act on" is not shown at all.
- It is right at 1280 and in print. The same stacking is used for the year plan's "Last year" table, where it is odd but not misleading.
- See `crop-reframe-en-375-sort.png`.

### 4. Two Spanish names printed on the pages do not find their tool

- Steps: open the guide page, switch to Spanish, and search the name a Spanish page gave you.
- "Auditoría desde cero" is the title of the Spanish Audit page and the next tool named on the Spanish Frog page. The search returns Local Presence Audit. The guide card calls the same tool "Auditoría base cero".
- "Repaso semanal de mi dinero" is the next lesson named on the Spanish Six Jars page. The search returns the Ops Dashboard.
- The other Spanish names I tried found their tool: "Mi rana del día", "Replanteo E + R = O", "Mi lista de peticiones", "Armar mis seis frascos", "Mi Plan del Año".

### Smaller things I saw

- The Spanish Reframe run printed a note that the page "is likely to print on about 2" sheets. It printed on one. The docs say this note warns too often. A guide will pass the false warning on to the owner.
- The word screen raised a health note on a caterer's Ask List because of the words "hospital billing". It is only a second look and the guide's reading stands. Not a release criterion by your ruling.
- On a phone the check-in log labels each day "Done" and then prints "Not done" beside it.
- `EVENT-NOTE.md` numbers its open decisions 1 to 8, then 10 and 11.
- The log page still draws "Days I was due 7" as a bar more than three times as long as "Done 2". It is accurate, and it is the first thing the eye reads.

## The questions

### Does it solve the stated problem?

**Yes on a computer, in both languages. In the room, in words only, and unproven live.**

- Every one of sixteen runs ended with a goal or task, a dated next step, a done-when and an if-then line in the owner's words.
- The room gets the plan as one message and a block to paste. The page needs Claude Code or Codex. The goal's "leave with a finished one-page plan" is not met on a phone. The amendment says so, and so does every doc.
- The short version is thirteen messages and 20 to 25 minutes, against the goal's "about 12 minutes".

### Would users understand it?

**Yes.**

- One question at a time, each with an example answer and a count ("3 of 12").
- Each part is taught in two to four plain sentences that name the teacher and the program before the question.
- Dates are read back with the weekday: "lunes 4 de enero a las 7:00" came back as "lunes 4 de enero de 2027".
- The pages read in the owner's voice. "I still dispatch every call from my own phone" is the largest line under the hero on the full plan.

### Is onboarding intuitive?

**Yes, for someone already connected.**

- The My Year Plan card's main button copies "Event mode", and "Modo evento" in Spanish. See `guide-1280-event-mode.png` and `guide-375-modo-evento.png`.
- The second review's 48 phrases found the right tool 48 of 48. My own 48 fresh phrases found it 39 of 48. Every My Year Plan phrase hit. The misses went to a neighbor that is defensible ("a bad review upset me" found the reviews tool) or to one of the two Spanish names in defect 4.
- "Plan my day" still finds Command Day.
- The guide page's set-up steps still say a computer is needed. `FUTURE.md` lists that.

### Would support be low?

**On a computer, yes now. At the event, not yet known.**

- Gone since last time: the Spanish dead end, the orphan second sheet, the two notes that disagreed.
- The refusals are plain and say what to do next. I never saw a traceback.
- Still there, and all in the docs: starts cut off when many people begin in the same second (measured on one local machine only), a lost block loses the plan, and nothing checks dates in plain chat.

### Would customers pay?

**As part of the membership, yes.**

- The Six Jars page, the Ask List with its count and copy buttons, and the Audit's stop-doing list are things an owner would use the same day and show a spouse or a bookkeeper.
- The check-in never shames. A five-day gap was written down as it was and the count stayed at 2.
- As a stand-alone product the page is still behind developer software for most of this audience.

### Is it polished?

**Yes, with the four small defects above.**

- No sideways scroll on sixteen pages or the guide page at 375 or 1280. No script errors.
- Printed sheets keep the dark band, the large goal and the two-panel card. Tables stay whole across sheets.
- The second sheet of the Jars, Ask List and Audit pages is mostly empty. It holds the next action and the credits. Acceptable.

### Is it premium? ("impressive and not just generic report-looking")

**Yes, on screen and in print.**

- The Six Jars page is still the best page: six glowing bars with the owner's own dollars, then income, tax jar and what is left in large figures. See `seg-jars-en-1280-0.png`.
- The Audit hero is the second best: "What I looked at" beside "Where I stand today", five rows in the owner's words, then four counts.
- The year plan hero holds in Spanish and on a phone. See `short-es-1280.png` and `short-en-375.png`.
- Below the hero the full plan is lists and tables. They are tidy and in the owner's words.
- Nobody would call the printed sheet a generic report. See `sheet-full-plan-1.png`.

### Is it well researched and well executed, not "AI slop"?

**Yes. Still the strongest part.**

- 67 lesson cards: 15 Brian Tracy, 17 Jack Canfield, 35 T. Harv Eker. Each one carries a Source, a Quality and a Boundary line.
- Every page ends with the program, talk or book behind each part, and says which parts are the tool's own. The if-then line is credited to named research papers and to no teacher.
- The jars arithmetic is the script's: $6,300, less 24 percent, leaves $4,788, and the six jars add to $4,788 to the dollar.
- No page had a sentence that would fit another business, apart from headings and credits.
- The docs are honest to a fault. `EVENT-NOTE.md` opens by saying the tools have not been run with a live model or a real member.

## Definition of Done, item by item

| # | Item | Verdict | Evidence |
|---|---|---|---|
| 1 | Four skill folders, packaged | **Met** | `build-skills.sh` on a scratch copy: 57 built, "Done.", four `.skill` files. All four `SKILL.md` files say scripts version 1.7 and the script prints 1.7. |
| 2 | Listed, and found by six phrases each, both languages | Finder: **met** on the guide page. Session list: not verified | 48 of 48 on the second review's phrases, 39 of 48 on my fresh ones. The connector's own list needs a live connector. |
| 3 | Every teaching step cites a card | Met by inspection | Every question row I followed names cards or "none: this tool's own". Checker not run by me. |
| 4 | 12 Harv lessons, 35 cards | Met by count | Twelve lessons in the tool list, 35 cards in the card file. The source comparison is a suite test. |
| 5 | Cards carry all four fields | Met by count | Source, Quality and Boundary on all 15 and all 17. The twelve-word rule is a suite test. |
| 6 | Full and short plan run to a page; at most twelve questions | Pages: **met**. Count: met only under the amendment | Twelve questions plus the name. |
| 7 | Frog, Audit, Reframe, Ask List run to a page | **Met, in both languages** | Eight runs, eight pages. This is the first review in which the Audit was run and the first in which Spanish finished. |
| 8 | Check-in log | **Met** | Day recorded, days done shown, a missed day and a five-day gap did not lower the count, duplicate refused, future date refused. |
| 9 | Member-text checker | Not verified | Suite item. It refused my bad counts, dates and mismatched steps. |
| 10 | Safety cases | Wording present | The stop rules are in each `SKILL.md`. Not observed live. Not weighed, by your ruling. |
| 11 | Phone, desktop, print on one or two sheets | **Met** | Sixteen pages, no sideways scroll, one or two sheets each. The short plan is one. Defect 3 is a reading flaw on a phone, not a scroll. |
| 12 | Suite passes in under two minutes | Not weighed | Run time is not a criterion, by your ruling. I did not run it. |
| 13 | Guide, manual, roadmap, README, counts, brand check | Mostly met | "57 tools" on the guide page, and 57 skills built. Brand check not run by me. |
| 14 | No private paths, names or emails | Not verified | Suite item. I saw none on any page or in the docs. |
| 15 | Event note, user guide, Final Report | Docs: **met**. Final Report: not checked | Both docs are clear and honest. The Final Report is in a file I was told not to open. |

No item is unmet. Items 9, 12 and 14, and parts of 2, 3, 4, 5 and 13, rest on the test suites I was told not to run.

## The contractor's amendments

I approve all four for this release, as the second review did. Times of 20 to 25 minutes and 45 to 60 minutes are honest and every surface says the same. Thirteen messages is twelve questions and a name. Suite time is dropped as a criterion by your ruling. Plain chat as the room's path takes "one printable page" out of the event, and that is the first thing to bring back.

## Small fixes found this round (not holding the release)

Ranked. Each is small enough for one builder.

1. **Give the `freed` field a Spanish label** in `buildroom-brian-tracy/scripts/mentor_defs.py`, and print the item's name beside each sentence in that section. Add a renegotiate to the Spanish Audit example so the test sees it.
2. **Make the Audit headline and the line under it agree.** Use the chosen next action's day in the headline, or refuse a next action that is not the earliest first step and say why.
3. **On narrow screens, print the Reframe sort as two lists,** "I can act on" and "I cannot change", each under its own heading. Do the same for the year plan's "Last year" table.
4. **Make the Spanish names on the pages find their tool.** Add "auditoría desde cero" and "repaso semanal de mi dinero" to the guide page finder, and use one Spanish name for the Audit on the card and on the page.
5. **Correct one line in `Your App.html`** once fix 1 lands: "Every page sentence is in Spanish now."
6. **Renumber the open decisions in `EVENT-NOTE.md`.**

## Owner tasks, outside the build

- **One timed run of "Event mode" on a phone, in the chat app the room will use, before the event.** Then once as "Modo evento".
- **A native reader for the Spanish,** or do not announce Spanish from the stage. The Spanish read naturally to me. That is not a native read.
- **A load test of the live service,** or bring the room in by section.
- **The Spanish tool names on the guide page.**
- **Ship or hold Frog of the Day** over the four cards read in an unofficial edition.
- **Give the word to merge.** Nothing is merged, pushed or deployed.

**The risk that remains.** No live model has followed these files. The thirteen messages, the 20 to 25 minutes, the date read-backs in plain chat and the stop rules are all unobserved. Everything I approved was checked through the scripts, and the room will not use the scripts. If the guide drifts, miscounts or runs long, you find out on stage in front of the room. The timed run takes half an hour and removes most of that risk. Do it before you stand up.

## The three improvements for the next version

1. **The page in plain chat.** Make the finished page inside the chat app, so a phone user leaves with the page and not only the text. This is the gap between the goal and what the room gets.
2. **A true 12 minute short version.** Six or seven questions: name, goal with how much and by when, first step, its day, done-when, the if-then yes, the final yes. Move the rest to "finish my year plan".
3. **A check-in that survives without pasting a block.** Saved state on the Build Room side with the member's consent, or one short code, so the daily return is one sentence.

## Screenshots

Kept outside the repository, in the session scratch folder under `judge3/shots/`.

Most impressive:
- `full-plan-1280-fold.png` (My Year Plan, full plan, desktop)
- `seg-jars-en-1280-0.png` (Six Jars page, desktop)
- `seg-frog-en-1280-0.png` (Frog of the Day, desktop)
- `seg-asks-en-1280-0.png` (The Ask List with its count, desktop)
- `short-es-1280.png` (Spanish short plan, desktop)
- `short-en-375.png` (short plan on a phone)
- `sheet-short-es-1.png` (Spanish short plan with a 140-character goal, one printed sheet)
- `sheet-full-plan-1.png` (full plan, first printed sheet)

Evidence for the new defects:
- `print-audit-es-1.png` (the English heading near the foot of the Spanish Audit sheet)
- `seg-audit-en-1280-0.png` (Tuesday in the headline, Wednesday in the line under it)
- `crop-reframe-en-375-sort.png` (the Reframe sort table on a phone)
