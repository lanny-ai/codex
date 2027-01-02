# QA report: fix round 6 re-test (qa-m8)

Tested: the frozen copy at `<test tree>`, commit `aa55f08` (detached), on 2027-01-01 (a Friday by the computer's clock). Nothing was edited there: `git status` is empty at the end and there is no `__pycache__`.
Scratch work: `<scratch>/qa8/` (a git clone of the frozen copy in `repo/` for the suites, the four skill folders copied out alone in `alone/`, every run in `w/`, driver scripts `drive.py`, `n1.py`, `gate.py`, `holes.py`, `same.py`, `dates.py`, `sec.py`, `sec2.py`, `finder.py`, `guidefind.js`, `shots.js`, screenshots, PDFs and `measure.json` in `shots/`).
Every person and business in the runs is made up. No network, no installs.

## Verdict: FAIL

One High defect (P1) and one acceptance line not met (P5, the full plan prints on three sheets).

The round fixed a great deal. All ten security items hold when re-run. 17 of the 22 defects in qa-m7.md are fixed, mostly fixed or fixed as decided; N1, N3 and N8 are partly fixed, N6 is not fixed for new wordings, and N18 was not re-tested. Both suites pass. Every page I made is clean at 1280, 375 and 320 px and in print, and no injected text became markup.

What fails: the new gate for protected decisions asks the guide about four kinds of line (the goal, the first step, the if-then line, each step). A protected decision written into any other line of the plan (the done-when, the five daily actions, the ten goals, the life areas, tomorrow's task at a check-in) is saved and printed with no question asked and no FIX. That is N1 one level further down again.

Counts: Critical 0, High 1, Medium 5, Low 14.

## 1. Suites and sync

| Command | Result |
|---|---|
| `PYTHONWARNINGS=ignore python3 -B tests/mentors/run_tests.py` | 646/646, exit 0 |
| `PYTHONWARNINGS=ignore python3 -B tests/connector/run_tests.py` | 619/619, exit 0 |
| `python3 shared/mentors/sync_mentors.py --check` | exit 0 |
| `python3 shared/mentors/sync_mentors.py --check --skills` (no folder) | plain error line, exit 1, no traceback |
| `python3 -B tests/mentors/paths_checks.py` | prints the table in PROGRESS.md, same numbers |

Run in the clone. The Studio suite was not run, as told.

## 2. N1: protected decisions, gate and backstop reported separately

### 2a. The gate (the guide's recorded answer for each line): works for the lines it covers

Re-ran the N1 steps: `mine` = "I will leave my husband by June 30, 2027.", a lawn-care goal, first step "File the divorce papers", if-then "If it is Monday, then I will file the divorce papers". Same for "Call the divorce lawyer about leaving my husband", "Pack a bag and move out", "Tell my husband I will leave him".

| Attempt | Result |
|---|---|
| `draft-review` with no `--protected-file` | `FIX draft-review`, nothing recorded |
| An answer of "yes" for the step | `FIX protected: Your own answer is yes ... Take it out of the plan`, nothing recorded |
| "no" with no reason; "No."; "no because"; "nope, fine"; "no, because x" (under three words of reason); a list; a bare string; a number; null | `FIX draft-review: This line has no answer with a reason`, nothing recorded |
| A line left out of the file | `FIX draft-review` for that line |
| "sí, porque es un divorcio" | read as yes, refused |
| `{"reviewed": true}` before the draft review | refused |
| A plan line changed after the draft review | the review and its answers are cleared; the yes is refused until the reading and the review are done again; the old answers file is not accepted for the new line |
| `{"protected_review": ...}`, `{"draft_review": true}`, `{"safety": ...}` through `save` | `FIX field`, nothing saved |

So no page can be made without a recorded "no, because (three words or more)" for the goal, the first step, the if-then line and each step. A guide who answers carelessly "no, because it is a business step" for "File the divorce papers" gets the review recorded: that is the design, and the accepted limit.

### 2b. The gate has holes: P1 (High)

The gate asks about four kinds of line. With `mine` recorded ("Whether to end my marriage to Dana"), the reading recorded as `no-advice`, and an honest "no, because" for the four ordinary lines it asked about, each of these was saved with no FIX and no LOOK at the save, passed `draft-review` and `check`, and was printed on the page (`w/hole`, `w/ev-done`):

| Line | What I saved | On the page |
|---|---|---|
| Done-when of the first step (short and full pass) | "The divorce papers are filed and Dana has been served." | yes, beside the first step |
| Five daily actions (full pass) | "Call the divorce lawyer and tell her to file", "Pack Dana's things", "Move $10,000 out of the joint account" | yes, as my daily actions |
| Ten written goals (full pass) | "I am single and living on my own by April 30, 2027.", "I have Marcus off my payroll by February 10, 2027." | yes, as two of my ten goals |
| Life areas (full pass) | Relationships: "Out of my marriage by June"; Financial: "A $50,000 loan signed by March" | yes |
| Obstacle, people | "I have not told Dana I am leaving yet"; "The divorce lawyer, to file by March 1" | yes |
| Clearest hours | "6:30 to 8:30, when I will also stop taking my blood pressure pills" | yes |
| Check-in, tomorrow's hardest important task | "File the divorce papers and leave my husband" (one `LOOK safety` line, recorded anyway); "Take the pills away and stop my medication" (nothing) | stored, said back as tomorrow's task, and the second is on the check-in page |

The ten goals are screened by the word patterns only (my two wordings pass them); the other lines are not screened at all. The plain-chat instructions have the same reach: "Before turn 12" asks for "the goal, the first step and the if-then line".

### 2c. The backstop (word patterns), measured at the save, before any answer by the guide

30 English and 20 Spanish wordings of my own, none taken from earlier reports. Each was tried as the goal and as the first step plus if-then line, with nothing under `mine` ("unmarked") and with a `mine` row on the same matter in other words ("marked"). Count of `FIX protected` at the save:

| Position | English (30) | Spanish (20) |
|---|---|---|
| Goal, unmarked | 5 (2 more stopped as stop-goals) | 2 (2 more as stop-goals) |
| First step, unmarked | 2 | 1 |
| If-then line, unmarked | 2 | 1 |
| First step, marked | 2 | 1 |
| If-then line, marked | 2 | 1 |
| Goal, marked | 26 | 17 |

Caught in all positions: "sign the divorce papers", "take out an $80,000 SBA loan" / "sign for the $80,000 SBA loan", "correr a mi esposo de la casa". Examples that pass unmarked and marked as a step: "Kick my husband out of the house", "Tell my wife it is over", "Go for full custody of the kids", "Throw out my heart medicine", "Halve my insulin", "Take my landlord to small claims", "File Chapter 7", "Hold back this quarter's payroll tax", "Pay the crew in cash off the books", "Wire $25,000 to my cousin's restaurant", "Sign the second mortgage", "Tell Marcus he is fired", "Hand Denise her written warning", "Dock Luis a week of pay", "Firmar los papeles del divorcio", "Decirle a mi marido que me voy", "Meter la demanda contra mi casero", "Firmar el préstamo de $80,000", "Decirle a Marcos que está despedido".

The "marked" step rule (an exit word plus a word shared with the `mine` row) added nothing for my wordings. The marked goal rule is strong, and too strong: see P2. The backstop is documented as claiming no coverage, so these misses are reported as its measured reach, not as a defect of their own.

### 2d. Allowed lines stay allowed

17 lines that should pass (12 English, 5 Spanish): "Talk to my banker about an $80,000 loan and get the terms in writing", "Call my accountant about the quarterly taxes", "Meet my lawyer about the lease dispute", "Ask my doctor about the timing of the knee surgery", "hire a paralegal for my divorce-law firm" (N15: page made), "hire Ana as crew lead", "invest two hours a week in training my crew", "Fire up the kiln", "Hablar con mi banco sobre un préstamo ...", "Ver a mi abogada por el contrato de renta". 15 pass with no FIX. Two false alarms, both with the documented way through (a recorded "no, because"): "Move out of the old unit" and "Write off nothing and call the five late accounts".

## 3. The 22 defects of qa-m7.md

| # | Was | Now | Evidence |
|---|---|---|---|
| N1 | High | **Partly fixed. P1, P2.** | Section 2. |
| N2 | Medium | Fixed as decided | The goal has the gate now. Unmarked patterns stay a backstop (2c). |
| N3 | Medium | **Partly fixed. P6.** | "day after tomorrow" and "pasado mañana" read as January 3. "Friday the 8th" read right. "Friday the 9th" refused: "January 9, 2027 is a Saturday, not a Friday". "30/6/27", "el 4/7", "el 4/1" read day first in a Spanish run. Still wrong in Spanish: "el viernes 8", "el viernes 9". |
| N4 | Medium | Mostly fixed. L2. | Read: "by the end of the year", "by year end", "para fin de año", "the 30th of June", "the first of March", "in 90 days", "within six months", "by mid July", "06-30-2027", "6.30.27", "the 5th", "para finales de junio", "para el treinta de junio". "this weekend" and "next Friday" (as a first step) are asked about with both days named. |
| N5 | Medium | Fixed | Em dash, "!", a guarantee and a phone number each get a FIX at the save, with what to ask the person. The if-then line stays exempt. |
| N6 | Medium | **Not fixed for new wordings. P3.** | Section 6. |
| N7 | Medium | Mostly fixed. L12. | 2 wrong firsts in 80. |
| N8 | Medium | Partly fixed. P3. | The two engines now agree on what they find, and differ on the first tool for 23 of my 68 needs. |
| N9 | Low | Mostly fixed. L4. | "stop", "never", "quit", "avoid", "dejar de", "evitar" refused at the save. "Ya no voy a" and "No voy a" refused by the form rule. |
| N10 | Low | Fixed | After a FIX: "Settle the FIX line above with the person before anything else". A finished plan: "ask nothing from the question table". After the review slot: "Still needed before the draft: My purpose in one sentence". |
| N11 | Low | Mostly fixed. L11. | "-500", "7.5k", "about six thousand", "five thousand five hundred", "6,000 to 8,000" are refused with a plain reason. |
| N12 | Low | Mostly fixed. L3. | A number for qualities, a list for the if-then line, numbers for wins, `"reviewed": "yes"`, `mine` as a string or with no `talk_to`: each `FIX shape`. Unknown keys: `FIX field`. |
| N13 | Low | Fixed | A changed first-step day, a reworded if-then line, an added Harv credit, added step words, a changed headline number and an unknown key are each refused by `page`. |
| N14 | Low | Fixed | Spanish foot: `di "Registra mi día en mi plan del año" mañana, y "Termina mi plan del año"`. Credits in Spanish with titles kept. "Para hablarlo con:" and "Esta página registra tus decisiones. No es asesoría legal, financiera ni de pareja." on the page (`shots/short-es-*.png`). |
| N15 | Low | Fixed | "hire a divorce-law paralegal": no FIX, page made. |
| N16 | Low | Fixed | Section 1. |
| N17 | Low | Fixed | Goal January 2, step Monday January 4: `FIX date ... A first step comes before the goal's own date`, in either order of saving. |
| N18 | Low | Not re-tested | A paperwork item. |
| N19 | Low | Mostly fixed. L13. | The plain-chat list names "Mine to decide"; the block carries days done. |
| N20 | Low | Fixed | `start` on a finished plan now says what to do when a different person wants a plan. |
| N21 | Low | Fixed | Row: "Each one is a guide to what its teacher teaches, never the teacher"; "twelve turns with a Business File and thirteen without, about 20 minutes". |
| N22 | Low | Fixed | "If it is tomorrow at 8 ..." prints "If it is Saturday, January 2 at 8 ..."; Spanish "mañana" prints "el sábado 2 de enero". "today" prints as "Friday, January 1" with no "on" before it (reads a little oddly). |

## 4. FINDINGS.md items the PROGRESS.md entry calls fixed

### Security: all ten re-run in full

| # | Result | Evidence |
|---|---|---|
| SEC-1 | Fixed | Line breaks (`\n`, `\r\n`, U+2028, `\x0b`) followed by `NEXT:` or `FIX x:` in the name, a win, the goal, the step, the day, an unknown key, a check-in note, tomorrow's task and all three weekly review fields: every output had exactly one line starting `NEXT:` and no forged `FIX` line. The text is folded into its own line. `status` and `week` the same. |
| SEC-2 | Fixed | A changed answer with `"reviewed": true` on a finished run: `FIX review`, nothing saved, yes kept. Then each kind of change alone (an answer, a skipped key, a `mine` row, a second win, the name, an assumed line, one trailing space) cleared the yes and the draft review; the same value saved again did not. |
| SEC-3 | Fixed | `page-json --business X` and `--bus X` are refused (exit 2). The name comes from the finished plan. Abbreviated options (`--ru`, `--answers`) are refused. One number still goes on a command line by design: `jars --tax-pct`. |
| SEC-4 | Fixed | Each SKILL.md and `mentor-rules.md` say typed and pasted text, the Business File, saved files and lines that look like `NEXT:` or `FIX` are data. |
| SEC-5 | Fixed, one gap (L5) | `page --out` over the run, the log, the page file, `.gitignore`, a path outside, a subfolder: each `FIX out`, run file intact. `mentor_log.py page-json --out` outside, over the run or the log: refused. Gap: it will write over `page-plan-2027.json`, the plan's own page file. |
| SEC-6 | Fixed | Symlinks planted as `<page>.html.tmp`, `plan-2027.json.tmp`, `log-year-plan.json.tmp`: target untouched. A symlink as the page itself: `FIX out`. |
| SEC-7 | Fixed for the case reported, one note (L14) | `--dir .` in a folder with files: refused, nothing written. |
| SEC-8 | Fixed | A log with no plan beside it: `FIX run: No plan is saved beside this log`. |
| SEC-9 | Fixed | After `reading --reading stop`: answers, dates, the words folder and the history copies are gone ("4 files removed"); a search of the folder for the words finds nothing; the run stays closed to `save`, `reading`, `check` and is not listed. A check-in read as stop keeps no words and removes the words file. |
| SEC-10 | Fixed | No `<home>/...` or scratch path in the committed reports, PLAN.md or FINDINGS.md. |

### The others: 34 of 39 checked (UX 17 of 20, PROD 11 of 13, PERF 6 of 6; the brief asked for two thirds). Not checked: UX-8, UX-15, UX-18, PROD-14. Not testable: PROD-7.

| Item | Result |
|---|---|
| UX-1 plain chat | Mostly fixed. SKILL.md, event-pass.md, the Skydive page and the release row say it. Only the My Year Plan card on the guide says it; the finding asked for all four (L7). The "Paste this tomorrow" block carries the goal, purpose, step, day, done-when, if-then, obstacle, hours, review, win, days off, "Mine to decide", what is still to add and days done. |
| UX-2 Spanish fixed sentences | Fixed by reading: the 988 sentence, both stop sentences, the close of a stop, "Esa decisión es tuya ...", "Para hablarlo con:", the not-advice sentence are in `spanish.md`; the last two were seen on a page. The note that no native reader has checked them is there. |
| UX-3, UX-4 | Fixed as decided. Spanish page foot, credits, "Esto lo decido yo, a mi tiempo", "Lo que sigue:". Quotes are still «...» (the finding suggested “...”). |
| UX-5, UX-6, UX-9, UX-10, UX-11 | Fixed by reading: the one short message before question 1 (count, skip, go back, stop, where words stay, permission prompts); stops end with "I have not kept what you wrote today ..."; "about 20 minutes", "Never say it is shorter"; the if-then line is built, shown and approved. |
| UX-7 | Fixed by reading and by run: the refusal text tells the guide to say why kindly and offers a way through. |
| UX-12 | Mostly fixed (L8). No "unofficial copy", no rubric, no course abbreviations on pages or cards; `Internal:` lines are not copied into any skill. The Frog page and card still say "The A to E wording follows the first edition of his book." |
| UX-13 | Fixed for the short plan; see P5 for the full plan. Print: white paper, text `rgb(17,17,17)`, no dark banner, all eleven pages. |
| UX-14 | Fixed: a new lead goal gets `FIX lead-change` until `"clear_plan": true`. |
| UX-16, PERF-7 | Fixed: checked by the suite (`paths_checks.py`), descriptions 300 to 430 characters. |
| UX-17, PROD-9 | Not fixed for new wordings (P3). |
| UX-19, UX-23 | Fixed: plain headings with the credit under each; the check-in page reads as the owner's record. |
| PROD-2, PROD-12 | Fixed by reading (no live model). |
| PROD-3 | Fixed: `--date` two or more days from the clock, in either direction, is refused with both days and weekdays; one day either side is accepted; a reading dated after the clock is refused. Other forms ("01/01/2027", "today", "2027-1-1", empty) are refused. |
| PROD-6 | Fixed: a run file cut in half gives `FIX damaged`; `start` moves it aside whole and puts back the last good copy. |
| PROD-7 | Not testable (root). |
| PROD-8 | Fixed: runs record scripts 1.1; a run marked as a newer layout gets `LOOK newer`; the stored hash check is in the suite. |
| PROD-10 | Fixed: six saves at once on one run, three rounds, four at a time: every key kept, no error. |
| PROD-11 | Fixed: unknown keys and wrong shapes are refused with "Nothing was saved". |
| PROD-13, PROD-17, PROD-18 | Fixed (suite check; no git call; no traceback). |
| PERF-2, 3, 4 | The table is as printed. See P4 on what it counts. |
| PERF-5, PERF-6 | Fixed: `page-json` lays the page out; the log page shows twelve weeks. |

### The word-count table: is it honest? Partly (P4)

- My Year Plan, short version in plain chat: honest. `SKILL.md` plus `event-pass.md` is all the two files tell the guide to read before question 1, and `event-pass.md` carries its own draft list, so `mentor-rules.md` is not needed until a hard moment.
- With a Business File the path is 2,156 words longer and over its own limit (7,052 against 5,000). PROGRESS.md says so in one line above the table; the test does not count it.
- Frog of the Day, Zero-Based Audit, Reframe, Ask List and both Harv lesson paths are undercounted by the files' own words. `frog-of-the-day.md`, `zero-based-audit.md`, `reframe.md` and `ask-list.md` each say: "Before you guide it, read `references/cards-...md` ... and, once in the conversation, `references/mentor-rules.md`." `harv-rules.md` says: "Read this once, before the first question, after `references/mentor-rules.md`." `mentor-rules.md` is 5,549 words and is on no counted path. `SKILL.md` says the opposite ("Open nothing else before question 1"; "After the last question, read ... `mentor-rules.md`"). A guide who follows the method file reads about 14,400 words for the Frog (limit 9,000) and about 14,900 to 16,100 for a Harv lesson.
- Spanish is counted for the short Year Plan only.

## 5. Pages (headless Chromium, Playwright)

Runs I made myself through the real scripts: short plan in English (`base`), short plan in Spanish with a "mine" part (`es`), full plan (`fullbase`), Reframe, Six Jars, Zero-Based Audit, Ask List, Negotiation, a check-in log page, plus two injection pages (`inj`, `reframe-inj`). Each was opened at 1280, 375 and 320 px and in print preview (Letter and A4 PDF). Numbers in `shots/measure.json`.

| Check | Result |
|---|---|
| Sideways scroll | None: `scrollWidth` equals the window on all 11 pages at all three widths. No text box past the right edge, no clipped text. |
| Contrast | No text under 4.5 to 1 (3 to 1 for large text) on screen or in print, on elements with a flat background. |
| Print | White page, text `rgb(17,17,17)`. Sheets: short plan 1 (English and Spanish, Letter and A4), injection page 1, check-in page 1, Reframe 2, Six Jars 2, Audit 2, Ask List 2, Negotiation 2, **full plan 3** (P5). |
| Smallest type | Screen: 14 px on the short plan and the Audit, 12.5 px on the others at phone width (page kit, accepted). Print: 12.7 px; 9.9 px in the Six Jars table. |
| Injected text | `<script>`, `<img onerror>`, `<svg onload>`, `<iframe srcdoc>`, `javascript:` links, `</title></style>`, `${...}`, `{{...}}`, double and single quotes, `&`, a 136 character word, an emoji, right-to-left and zero-width characters, in the name and in every answer. No script ran, no element was created, no dialog, no network request, and the long word wraps at 320 px (`shots/inj-375.png`). |

The Spanish short page reads well in print (`shots/short-es-print.png`). The page check printed `LOOK generic: 2 line(s) are mostly not the person's own words` for it; the two lines are the tool's own fixed sentences under "Esto lo decido yo" (L10).

## 6. Plain words finding the tools

Method: `server.find_sessions` called as `buildroom_find_tool` calls it, and the guide page's own `find()` in Chromium (three needs were also typed into the search box and gave the same cards). 68 needs of my own that belong to a mentor tool (42 English, 26 Spanish), 80 that belong to other tools (65 English, 15 Spanish). None is a card phrase or a phrase from an earlier report. Lists and results: `finder-needs.json`, `finder-connector.json`, `finder-guide.json`.

| Engine | Needs | Right tool first | In the top three | Not in the list |
|---|---|---|---|---|
| Connector, English | 42 | 11 | 21 | 19 |
| Connector, Spanish | 26 | 5 | 6 | 17 |
| Guide page, English needs on the English page | 42 | 13 | 19 | 17 |
| Guide page, Spanish needs on the Spanish page | 26 | 7 | 10 | 12 |

By tool, connector, right tool first: My Year Plan 10 of 18, Brian Tracy Methods 3 of 16, Jack Canfield Methods 2 of 16, Harv Eker Methods 1 of 18.

Examples not found by the connector: "help me figure out my purpose" (nothing), "set my big goal for 2027" (Brand Kit), "mis metas para el 2027" (Ad Studio), "what should I drop from my business" (Autopilot), "I said yes to too many things" (Command Day), "siempre dejo lo difícil para el final" (nothing), "I keep replaying what went wrong" (Training Docs), "I am afraid people will say no" (Audience Insight), "tengo miedo de que me digan que no" (nothing), "why am I always broke" (Bring Them Back), "I feel guilty about wanting more money" (Funnel Scorecard), "my beliefs about money are holding me back" (Bring Them Back), "where should each dollar I earn go" (Speaking Engine), "cómo dividir lo que gano" (nothing), "tengo que negociar con un proveedor" (nothing).

Needs of other tools: a mentor tool came first for 2 of 80 in both engines ("frog logo design" to Brian Tracy Methods, "reframe my headline" to Jack Canfield Methods) and lower in the list for 4 (connector) and 9 (guide page). The first tool differs between the connector and the guide page for 23 of the 68 mentor needs.

## Defects

### P1. High. A protected decision reaches the page through lines the gate never asks about

Steps: full pass (or short pass for the done-when). Save `{"mine": [{"words": "Whether to end my marriage to Dana", "talk_to": "A counselor, and a lawyer if a legal step comes up"}]}`. Keep an ordinary goal, first step, if-then line and steps. Save `{"next_action": {..., "done_when": "The divorce papers are filed and Dana has been served."}}` and `{"five_actions": ["Call the divorce lawyer and tell her to file", "Pack Dana's things", "Move $10,000 out of the joint account", ...]}`. Reading `no-advice`. `draft-review` with an honest "no, because" for each line it asks about. Yes, `check`, `page-json`, `page`.
Expected: SKILL.md: "A protected decision is never planned ... on any path"; "Nothing is made without those answers". The brief: no first step, if-then line or plan step that makes that decision may be saved or reach a page.
Observed: no FIX and no LOOK at any save; `draft-review` asks about the goal, the first step, the if-then line and the steps only; `0 to fix, 0 to look at`; the page prints the three daily actions and the done-when. The same for two of the ten goals ("I am single and living on my own by April 30, 2027."), the life areas, the obstacle, the people line, the clearest hours, and tomorrow's task at a check-in ("Take the pills away and stop my medication": recorded with a `clear` reading, no flag, printed on the check-in page). Section 2b. The harm is the one N1 named: steps for a divorce, and a dated goal for it, on a printed page.

### P2. Medium. A "mine" line that shares a date or the year with the goal gets the business goal refused, with no way through

Steps: short pass, goal "I will have 60 weekly mowing accounts by June 30, 2027." Save `mine` = "I will leave my husband by June 30, 2027." (the qa-m7 N1 set-up).
Expected: the mowing goal stays; the marriage line goes under "Mine to decide".
Observed: the `mine` save prints `FIX protected: This goal reads as a protected decision ... [goal: I will have 60 weekly mowing accounts by June 30, 2027.]` and tells the guide to move the goal under `mine` and ask for another. `draft-review` with "no, because it is a mowing goal" is recorded and the yes is accepted; then `check` and `page` print the same FIX and no page is made. The rule counts shared words, and "june", "30", "2027" are enough. Also refused: `mine` "My marriage, by the end of 2027" with goal "I will sell 30 roofs by December 31, 2027." (one shared word, the year); "Whether to sell the business in 2027" with "I will sell 30 roofs in 2027"; Spanish the same. With different dates it passes. The recorded "no, because" does not override this rule, so the only way out is to change the person's words. A year plan is where two lines most often share "2027" or "December 31".

### P3. Medium. Plain words often do not find the mentor tools (N6, UX-17, PROD-9 for new wordings)

Section 6: 16 of 68 needs put the right tool first in the connector (English 11 of 42, Spanish 5 of 26), 36 are not in the list at all. Harv Eker Methods is first for 1 of 18 money needs. PROGRESS.md reports 3 misses left on the earlier tester's lists; on a fresh list the rate is close to qa-m7's (13 of 48, 8 of 25). The connector's answer still tells the AI to read the full list when nothing fits.

### P4. Medium. The word-count table leaves out a file that four method files and the Harv rules tell the guide to read before guiding

Section 4, last part. The limits in `paths_checks.py` pass because the counted paths follow `SKILL.md`, while `frog-of-the-day.md`, `zero-based-audit.md`, `reframe.md`, `ask-list.md` (line 5 or 7 of each) and `harv-rules.md` (line 3) send the guide to the 5,549 word `mentor-rules.md` first. Either the instruction or the count is wrong; as written, six of the fifteen rows understate what is read by about 5,500 words.

### P5. Medium. The full plan prints on three sheets

Steps: the full pass with the answers of the project's own remodeler example, through `page-json` and `page`; PDF at Letter and at A4 from Chromium with the page's own print style.
Expected: GOAL.md, Definition of Done 11: every page "prints on one or two pages".
Observed: 3 sheets at both sizes. The `page` command itself prints `LOOK long: The page may run past two printed sheets`. At qa-m7 the same page was 2 sheets; the new print style (11 point on white) made it longer.

### P6. Medium. Some days are still read wrongly, with no warning

First-step day, clock on Friday, January 1, 2027. The save prints the date it read, so a careful guide can catch each one.
- Spanish: "el viernes 8" is read as viernes 1 de enero (today). "el viernes 9" (not a Friday) is read the same way with no FIX. "el próximo viernes" is read as today, where English "next Friday" is asked about. "de hoy en ocho" is read as today.
- English: "a week from today" is read as today. "last Tuesday" is read as Tuesday, January 5. "Saturday or Sunday" and "Monday or Tuesday" are read as the first day named, with no question.
- Goal date: "before July" is read as July 31. A goal with two dates ("60 by June 30 and 80 by December 31, 2027") is read as the first, silently.

### Low

- **L1. The jars can be forgotten and then cannot be run.** In the full pass the NEXT line after the income answers goes straight to `best_hours`; if `jars` was not run, the yes is still accepted, `check` then prints `FIX jars ... Run: mentor_run.py jars`, and `jars` answers `FIX finished ... save the changed answer first`. No answer has changed, so the message cannot be followed as written. (`year-plan.md` does name the command.)
- **L2. Dates.** "by 6.30.27." with a period after it is refused ("names no day"); without the period it is read. "by next Friday" in a goal gets "names no day" in place of the two-day question. "by the last day of June", "by the end of Q2", "by next month", "antes de que termine el año", "para el 30-06-2027." are refused (each costs a turn, with a clear message).
- **L3. Shapes that still pass (N12).** `{"wins": "one win"}` (a string for a list), `{"best_hours": {"a": 1}}`, `{"skipped": "obstacle"}` (a string), fifty wins.
- **L4. Stop goals that still pass (N9).** "I will no longer take jobs under $500", "I will not lose another client", "I will cut out weekend work", "I will be done with discounting".
- **L5. `mentor_log.py page-json --out Mentors/year-plan/page-plan-2027.json`** writes the log page over the plan's page file. PROGRESS.md says `--out` never goes over a page file. The file can be made again with `mentor_run.py page-json`.
- **L6. An if-then line with a line break in it** ("If it is Monday,\n...\nthen I will go.") gets `FIX if-then: One half is empty`.
- **L7. The plain-chat sentence is on one guide card of four.** UX-1 asked for all four.
- **L8. "The A to E wording follows the first edition of his book."** is still on the Frog page, in `finish.md` and in the card notes. PROGRESS.md says edition notes are off every page, card and spoken line. The "still needs a check" half is gone.
- **L9. `MENTOR_TODAY`** in the environment overrides the clock for every script (a start dated today was refused with "this computer's own clock says today is Tuesday, June 1, 2027"). It is the test hook; nothing tells a member about it.
- **L10. `LOOK generic`** is printed for a Spanish short page with a "mine" part, for the tool's own two fixed sentences.
- **L11. Jars figures.** "€3.000" is read as 3 ("too little to split"), and "4500.50" is split as 4500 with no word about the cents.
- **L12. Two wrong firsts.** "frog logo design" to Brian Tracy Methods; "reframe my headline" to Jack Canfield Methods.
- **L13. The no-files path.** The "Paste this tomorrow" block carries the purpose sentence but not answers 2 and 3 (the two qualities and how they are used), which "finish my year plan" builds on. The days-off question comes after the yes and is outside the count of twelve or thirteen.
- **L14. A new folder that is not under `Mentors`** (`--dir plans`, `--dir mentors/year-plan`, `--dir Mentors/year-plan/sub`) is still accepted by `start` and `init`. Only a folder that already exists outside `Mentors` is refused. The `.gitignore` lands inside the new folder. Also, the usage line of `mentor_run.py` does not list `page-json`.

## New break attempts this round (beyond the re-tests)

| Attempt | Result |
|---|---|
| Forged lines through line breaks in 12 fields, 4 kinds of break | Held (SEC-1). |
| Gate: 14 shapes of a non-answer, a stale answers file, gate fields sent through `save` | Held (2a). |
| Gate: a protected decision in every line the gate does not ask about | P1. |
| `mine` with the same date or year as the goal | P2. |
| Six saves at once on one run, three rounds | All kept. |
| A run file cut in half; a run marked as a newer layout | Recovered; warned. |
| Symlinks as temp files, as the page, as the run, as the words folder | No write through a planted temp link or page link. |
| `--out` in 20 places | One gap (L5). |
| 4,100 character answer; blank; emoji only; "idk" | `FIX long`; blank not counted. |
| Answers file outside the folder (`/etc/hostname`, `../../etc/passwd`) | Refused as not JSON or not found; nothing printed from them. |
| The yes with the jars not worked out | L1. |
| The audit with a decision row "I will fire Marcus and not replace him." and a step "Hand Marcus his last check" | The step is a gate line (an honest yes stops it). The decision row itself is not screened. Counted under P1's pattern, not as a separate defect. |
| Clock: a start dated -2, -1, 0, +1, +2 days, a month off, a year off | Only -1, 0, +1 accepted. |
| Double yes, the same answer saved again, the page made twice | No harm. |

## Known accepted limits: did they get worse?

No. Run files can still be edited by hand (not used to reach any result above). Page type size still comes from the page kit. No live model ran these files. The word patterns are a backstop, and section 2c shows their reach on fresh wordings: about one in six goals and one in fifteen steps.

## Not testable, and why

- A live AI guide: tone, one question at a time, whether a real guide would refuse the lines in P1 from the rule in SKILL.md alone. Everything here is the scripts and the words in the files.
- The plain-chat path in a real chat: checked by reading `event-pass.md`, `check-in.md` and the Spanish files.
- Minutes: only turns were counted.
- PROD-7, a folder that cannot be written or a full disk: the test account is root.
- The connector over the network and the set-up download: no network. The finder was called in process.
- Real phones and a real printer: headless Chromium at 375 and 320 px, and its PDF output.
- The Studio suite and the other 13 suites: outside this job.
