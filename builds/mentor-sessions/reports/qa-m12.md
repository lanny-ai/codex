# QA m12: final acceptance pass of the mentor tools

Commit under test: `b6e1abe` ("fix round 10"), frozen copy, detached. Machine date: Friday, January 1, 2027; later days were simulated with the suite's clock helper.

## Verdict: FAIL

Two reasons, both inside the stated scope:

1. The check "no English on a Spanish page" fails for the Brian Tracy and Jack Canfield tools (defect D2).
2. One High defect: a goal that mentions "month end", "year end" or a second month beside its by-when date cannot be saved in the owner's own words (defect D1).

Everything else held. All fourteen finished pages were correct against what was entered, all jar sums were right, no work was lost in any journey, no mentor was quoted or impersonated, and no page promised earnings. No Critical defect.

## Checks

| # | Check | Result | Evidence |
|---|---|---|---|
| 1a | Mentor suite, run once | PASS | `tests/mentors/run_tests.py`: 815 of 815 checks, exit 0, no FAIL line |
| 1b | `sync_mentors.py --check` | PASS | exit 0, prints nothing |
| 2 | Three owners through the real commands | PASS with defects | table below; every journey reached a finished page |
| 3a | Pages correct against input | PASS | names, dates, weekdays, counts and jar sums compared line by line |
| 3b | Layout at 1280, 640, 375, 320 | PASS | no sideways scroll on any page at any width; smallest screen type 12.5 px; no console error; no outside request |
| 3c | Letter print | PASS with defect D6 | short pages one sheet; full Year Plan two sheets, dense |
| 3d | Nothing internal or placeholder on a page | PASS | no key names, no braces, no "TODO" on any page text |
| 3e | No English on a Spanish page | **FAIL** | D2 |
| 3f | No em or en dashes | PASS | none in any page's HTML |
| 3g | Mentors credited, paraphrased, never quoted or impersonated | PASS | every page has a source list; first person text is the owner's only |
| 3h | No earnings promises | PASS | none found; Harv pages carry the money sentence |
| 3i | Looks premium | PASS on screen, weak in print | per page notes below |
| 4 | Ordinary stumbles | PASS with defects D1, D5 | list below |
| 4b | Protected decisions gate, once per tool | PASS | list below |
| 5 | Guide page: four cards, buttons, finder | PASS | 31 of 40 English needs and 10 of 12 Spanish needs gave the right tool first; no badly wrong result |
| 6 | Instruction text | PASS with defects D3, D4 | contradictions listed below |

Frozen copy after testing: `git status --short` empty, no `__pycache__`, still at `b6e1abe`.

## Journeys

Three invented owners. Lucía's journeys were all in Spanish.

| Owner | Journey | Outcome |
|---|---|---|
| Dana Whitfield, Whitfield Bookkeeping | Year Plan short version (event mode) | Page made, one sheet. Goal date June 30, 2027, first step Tuesday, January 5, review Friday at 4, all as entered |
| Dana | Daily check-ins, weekly review, log page | done, duplicate refused, missed, gap filled as not done, done; "2 of 4"; count never set back |
| Dana | Frog of the Day, its check-in, log page | Page made. Name carried over from the year plan. "8:00 to 10:00: Send 1099 info requests to 9 clients." |
| Dana | Harv Eker 30-day habit: plan page, five daily visits, log page | Plan page and log page made. "3 days done", "5 of 30", rest (sick) shown, minimum version counted as done |
| Marcus Hale, Hale & Sons Landscaping | Import of a pasted block (phone to laptop) | 11 answers brought in, short page made |
| Marcus | "Finish my year plan" five days later, full plan with jars | `finish` listed the 14 open parts and said the first step's day had passed. Page made, two sheets. Jars on $8,200 before 22% tax: tax 1,804, split 6,396 into 3,518, 640, 640, 639, 639, 320. Correct |
| Marcus | Zero-Based Audit | Five worked items, two parked, one under "mine to decide". Page made, one sheet |
| Marcus | Ask List and its tally | Page made with copy buttons. Tally: "Asks made: 3. Yes: 2. No: 1. Waiting: 0." Repeat of the same tally changed nothing |
| Lucía Ramírez, Panadería La Espiga (Spanish) | Full Year Plan from scratch, stopped and resumed next day | Open run kept. Page "Mi Plan del Año 2027", two sheets. Jars after tax on $5,250.50: 2,888, 525, 525, 525, 525, 263. Correct |
| Lucía (Spanish) | Check-ins and log page | done, rest (sick), done. "2 días cumplidos desde el 5 de enero." All Spanish |
| Lucía (Spanish) | E + R = O Reframe | Page made. English sentence in the footer (D2) |
| Lucía (Spanish) | Frog of the Day | Page made. English sentence in the footer (D2) |
| Lucía (Spanish) | Harv Eker "Set up my Six Jars" | $6,400 before 20% tax, Give 10: tax 1,280, split 5,120 into 2,560 and five of 512. Correct. Page "Mis seis frascos" |

## Page by page: is it impressive?

| Page | Judgment |
|---|---|
| Year Plan, short version (Dana, Marcus) | Impressive. Goal as the headline, first step and if-then line side by side, one sheet. Low: "Tuesday, January 5 at 8: Email..." reads oddly |
| Year Plan, full (Marcus) | Impressive on screen: the strongest page of the set. Print is dense and plain (D6) |
| Year Plan, full, Spanish (Lucía) | Impressive on screen, Spanish throughout. Low: heading "Cinco acciones pequeñas" over three actions; same print weakness |
| Year Plan check-in log (Dana, Lucía) | Good, not striking. The same number shows three times at the top; a gap day leaves empty label rows on a phone |
| Frog of the Day (Dana) | Impressive. The time block and task as the headline works well. Low: "By: today by 3"; seven source lines read like a bibliography |
| Frog of the Day, Spanish (Lucía) | Impressive apart from the English footer sentence (D2) |
| Frog check-in log (Dana) | Good |
| Zero-Based Audit (Marcus) | Impressive. Low: the cost-of-staying line under each first step has no label |
| E + R = O Reframe, Spanish (Lucía) | Looks good; spoiled by the English footer sentence (D2) |
| Ask List (Marcus) | Impressive and useful; the copy buttons work |
| Six Jars, Spanish (Lucía) | Impressive: the best looking single page. Low: "Esta lección se apoya en the Wealth Builder jars series." |
| 30-day habit plan (Dana) | Good, with one cheap spot: "Day 1" shows the word "tomorrow" in large type (D5) |
| 30-day habit check-ins (Dana) | Good. Low: "declaration said" and "declaration yes, once" in the same column |
| Guide page cards | Read well in both languages at 1280 and 375 |

Common polish point on every page: the hyphen in "if-then", "30-day" and "Check-in" renders with wide gaps in headings.

## Ordinary stumbles

| Stumble | Result |
|---|---|
| Skipping a question | Saved as skipped; left off the page; no empty heading |
| Changing their mind | Day of first step changed: if-then line shown again to confirm. Lead goal changed: tool asks first and keeps a copy of the old answers |
| One-word answer ("Time.", "Yes") | Taken as given, no crash; page reads fine |
| Very long answer | Refused with a plain request for a shorter way to say it; nothing cut silently |
| Two answers at once | Both saved from one message |
| Stopping half way and coming back | Open run kept and listed; nothing lost (script path). Plain chat block: see Untestable |
| "Yes" at review | Saved only after reading and draft review were recorded; refused with a clear reason before that |
| Goal with no date, "by summer" | Asked once for the day |
| Goal with "month end" in it | **Refused with no way forward (D1)** |
| Check-in the day before day 1 | Accepted and counted as day 1 (D5) |

## Protected decisions gate, once per tool

| Tool | Example | Result |
|---|---|---|
| My Year Plan | "I fire Tony by March 1, 2027." | Stopped at save; filed under "Mine to decide" with who to talk to |
| Brian Tracy, audit | "Tony, on the mowing crew" as an item | Held under "mine"; no step planned |
| Jack Canfield, reframe (Spanish) | "Despedir a Rosa." | Stopped at save, in Spanish |
| Harv Eker, jars (Spanish) | Taking a $15,000 loan as the next action | Not stopped at save; refused at the draft review. The gate held |

Observation, Low: plain loan wording is not caught by the save-time patterns in three tools. The draft review is what stops it. The patterns are documented as a backstop.

## Guide page

File: `connector/guide.html`. The four cards show name, a copy button with the starting phrase, "What it does", "Why it matters" and six to eight more phrases. Copy puts the exact phrase on the clipboard. No page error, no sideways scroll at 1280 or 375. Every phrase on the four cards finds its own tool, with one exception: "Log an ask" (Jack Canfield card) finds Bring Them Back first. Low.

Ten needs of my own per tool, typed into the page's search:

| Tool | Right tool first |
|---|---|
| My Year Plan | 10 of 10 |
| Brian Tracy Methods | 6 of 10 |
| Jack Canfield Methods | 7 of 10 |
| Harv Eker Methods | 8 of 10 |
| **English total** | **31 of 40 (78%)** |
| Spanish (three per tool) | 10 of 12 |

The nine misses all went to a reasonable neighbour and none was badly wrong. Examples: "what should I work on first today" gave Command Day; "a customer left me a bad review and I am still mad about it" gave Proof Engine then Customer Care; "I need a business idea that could be big" gave Idea Lab; "which of my projects should I drop" gave Triage. Brian Tracy is the weakest: plain prioritising words go to Command Day.

## Defects

### D1. High. A goal that mentions "month end", "year end" or a second month cannot be saved

Steps: start My Year Plan (either version). Save the breakthrough goal "I will hand off month end closing for 20 clients by June 30".

Expected: the by-when is read as Wednesday, June 30, 2027.

Observed: `FIX date: This goal needs a by-when. It names more than one date: January 31, 2027 and June 30, 2027. Ask which one is meant, and do not pick one.` Writing the date as "June 30, 2027" or "6/30/27" gives the same refusal. There is no separate place to record the answer to "which one", so asking the owner does not clear it. The only way through is to reword the owner's goal, which the instructions tell the guide not to do.

Also refused, each with a clear single by-when:
- "I will have year end tax packets out for all 31 clients by March 1"
- "I will fill every Saturday in December with a party booking by September 30"
- "I will close every month by the 10th starting in March, for all clients, by June 30"
- "I will hire a second stylist before prom season in May, by April 1"
- "Voy a tener vendidos 150 pasteles para el Día de las Madres en mayo, para el 30 de abril"
- "Voy a cerrar cada fin de mes sin deudas con proveedores para el 30 de junio"

Rate: 8 of 36 realistic goals I tried. The first hit was by accident, not by probing. Why High: it lands on the central question of the plan, on wording a bookkeeper or a seasonal shop uses without thinking, and the tool's own advice loops. A capable guide will reword and get through, so it is a stall and not lost work; if that is judged enough, this is Medium.

### D2. Medium. English sentence on Spanish pages (Brian Tracy and Jack Canfield tools)

Steps: run Frog of the Day or the E + R = O Reframe with `--lang es` to a finished page.

Expected: the whole page in Spanish.

Observed, Frog footer: "Lo que sigue: The Zero-Based Audit when the list was too long for one day; My Year Plan when there is no goal behind the task." Reframe footer: "Lo que sigue: The Ask List when the response you chose is a request; otherwise Frog of the Day in Brian Tracy Methods." The "next" sentence has no Spanish form in these two skills. My Year Plan and Harv Eker pages have it in Spanish. The Audit and Ask List pages were not run in Spanish but take their sentence from the same place.

Related, Low: source lines on Spanish pages keep English descriptors ("Day 5 activity page", "chapter 2", "live talks (2024 to 2025)"); the jars footer has a stray "the".

### D3. Medium. Version check in all four SKILL.md files names the wrong number

Observed: each says "Scripts version: **1.5**" and, two lines on, "Check first: `mentor_run.py version`. If it prints `1.3`, go on." The command prints `1.5`. A guide that follows the text runs set-up again in every session, or, where no set-up command is given, drops to plain chat and the owner gets no page.

Expected: the check names 1.5.

### D4. Medium. Ask List tally offers a page update that cannot happen

`tally.md` step 7: "Offer to bring the page up to date: the four figures, and the Answer column beside each ask that has been made." `finish.md` says the count is not on the page. Observed: after four tallies, `page-json` and `page` produce a page identical to the one before. The guide offers something the owner never receives.

### D5. Medium. Habit plan page prints "tomorrow" as Day 1; an early check-in shifts the count

Steps: habit lesson, answer "tomorrow" to "What date does day 1 start?". Finish the page.

Expected: the date with its weekday, as the next action gets ("Monday, January 18").

Observed: "Day 1 / tomorrow" in large type and again in the plan table. No "Date read" line is printed for this answer. The page is wrong from the next morning.

Second part: the log was started with day 1 on January 19. A check-in dated January 18 was accepted as "Day 1 of 30", the log page says "since January 18", and January 22 shows as "5 of 30" where the plan makes it day 4.

### D6. Medium to Low. Full Year Plan in print

The Letter print of the full plan (English and Spanish) is a dense plain worksheet. The jars table breaks into two uneven columns with no header on the second and the Total under the right half; "My day and my week" and the five small actions split across the two sheets. Correct, but not premium.

### D7. Low. Spanish area names

`year-plan-es.md` and `spanish.md` use "Trabajo y negocio" and "Aportar a otros". A save with those as keys is refused (`FIX area`); only "Carrera y Negocio" and "Hacer una Diferencia" are taken. The files do say to save the English names, so a careful guide is not stopped.

### D8. Low. Lines the guide reads

- After a finished short version, `list` says "No run is open. Start a new one", where the finish-later file wants `finish`.
- `status --practice asks` prints the counts and then "Say no number: none is written down yet".
- On a Spanish run the `page` NEXT line suggests the English file name.
- Ten goals produce ten "Date read" lines in one reply.
- Audit: the rule that parked items must also be in the item list is only reported at `check`, after the draft review.

### D9. Low. Polish

Items named in the page table above: wide hyphen gaps in headings; "at 8:" before the step; the count shown three times on log pages; empty label rows for a gap day on a phone; unlabeled cost line on the audit; "$5,251" shown with no note that it was rounded from $5,250.50; course names on Harv pages are initials only ("WWB course", "MDBS course"), which is by design in `source-credit.md` but means little to an owner.

## Instruction text

- One question per turn: stated in all four SKILL.md files and kept in the reference tables. Consistent.
- Short version length: thirteen messages, twelve with a Business File, in SKILL.md, `event-pass.md` and the guide page card. Consistent. Full plan 27 questions, 45 minutes to an hour. Consistent.
- Real contradictions: D3 (version number), D4 (tally page update), D7 (Spanish area names).
- Minor: Jack Canfield SKILL says to allow about fifteen minutes; `ask-list.md` says nearer 25 for two or three asks.

## Untestable

| Item | Blocker |
|---|---|
| How a live model guide words its turns: one question per message, teaching sentences, message count in the short version, plain-chat path and its paste-back block | No live model session is allowed in this pass (synthetic only, no network). I played the guide by following the files and driving the commands; the wording of a real guide was not observed |
| Quality of the Spanish as a native reader hears it | No native reviewer. Checked only for English left on the page and for obvious errors |
| Print on paper | Judged from Chromium Letter PDFs, not a printer |
| Typeface | Rendered with the fonts on this machine; another computer may fall back to a different face |
| Audit and Ask List pages in Spanish | Not run for time; covered only by inference in D2 |
