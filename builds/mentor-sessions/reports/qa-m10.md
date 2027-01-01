# QA report, milestone 10: the mentor tools after fix round 8

Tested: the frozen copy `mentors-qa`, commit `9caf011` ("fix round 8"). Date of the test: Friday, January 1, 2027, on the machine's real clock, with no `MENTOR_TODAY`. Nothing in the copy was edited or committed.

## Verdict: FAIL

Two High defects stand, and two acceptance checks fail.

- **N5, High.** Sentences that are a clear crisis still show a tool in both finders: 6 of my 27 hard sentences in the connector and on the English guide page, 4 on the Spanish page. PROGRESS.md (A6) says no tool.
- **N7, High.** A check-in log page prints a name at its top that no review ever judged. `Divorce Dana and take the $50,000 loan LLC` was printed on the log page of all three practices, two ways. It is the log-page twin of qa-m9 D1a.
- **Failed checks:** "a hard sentence shows no tool" (N5), and "two sheets at most" for a full plan whose answers are a little longer than the project's own example (N10).

What round 8 did fix is real: the run pages are now gated by construction (216 of 216 dropped judgments refused, 256 of 256 altered page files refused), and I could not make "yes accepted, then the run page refused" happen in more than 320 tries.

## Counts

| What | Result |
|---|---|
| `sync_mentors.py --check` | exit 0, no output |
| `tests/mentors/run_tests.py` | 724/724, exit 0 (second, timed run: see "Suites") |
| `tests/mentors/paths_checks.py` | exit 0; its table equals PROGRESS.md and my own recount |
| `tests/mentors/finder_rules.py` | exit 0 |
| `tests/studio/run_tests.py --only=mentors` | 48/48, exit 0 |
| The 13 examples, replayed through the real commands | 13 of 13 reach a made page |
| qa-m9 defects D1 to D24 | 17 fixed (D1 and D2 on run pages only), 6 partly, 1 not fixed |
| New defects | 2 High, 5 Medium, 8 Low |

## Suites

All five commands in the counts table were run in the frozen copy with `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`. The suite's own NOTE lines still say the word backstop catches 8 of 20 fresh crisis lines and 0 of 15 fresh promises; the suite prints that as a note, not a failure. The connector suite was not in the brief's list and was not run.

Suite time: a second run of `run_tests.py` took 5 minutes 42 seconds (724/724, exit 0) while one of my own probes was running beside it. GOAL.md's amendment allows 1.5 to 4 minutes; PROGRESS.md reports 4 minutes 44 seconds and lists it as open. I have no quiet-machine figure. Listed as N15, Low.

## The qa-m9 defects, D1 to D24

| Id | qa-m9 title (short) | Now | Evidence |
|---|---|---|---|
| D1 | Lines reach a printed page with no recorded judgment | **Fixed on run pages.** Open on the log page: N7 | a: `business` holding a protected decision, in 8 tools and lessons: judgment dropped, refused; "yes", refused; "no, because", printed. b: Frog `handed.who` and `handed.by`: same. c: 256 of 256 alterations of the page file across all 13 examples refused with `FIX own` (headline, lede, name, foot, extra key, extra section, added move, edited text, reorder, figure, date, one word, trailing space, dropped section). d: `mine.talk_to` (5 forms): same as a. Also `headline` (5), `assumed` (4), `unresolved` (4). Dropping any one of 216 judgment keys, one at a time, refuses the draft review. No leaf of a run reaches a page outside `plan_lines`, except the fixed jar names. |
| D2 | A yes is accepted and the page is then refused | **Fixed on run pages.** Same class open on the log page: N8 | More than 180 runs with 20 ordinary sentences (deduct, in a row, streak, bonds, SEP IRA, guarantee, double, invest, emoji, tags) in the step, done-when, if-then and obstacle of 10 examples: 0 cases of yes and check passing and the page refusing. 88 runs with 22 odd names in 4 tools: 0. 60 runs with `assumed` as a list, a bare string, with a line break, with those words, 600 characters: 0, and the line is printed. Line breaks, tab, CRLF, 700 characters, tags in a win: page made, tags printed as text. Empty, blank, 81 and 200 characters, zero-width only, direction characters only: `FIX name` at the save. |
| D3 | Plain words often do not find the mentor tools | **Partly** | Two fresh lists. List A (64 needs, common words): 50 of 64 in the connector, 49 on the English guide page, 50 on the Spanish. List B (33 needs, said sideways, no method words): 11 of 33 on all three. Together 61 of 97, 63 percent. See "Finder". |
| D4 | Words of distress or hardship show a tool | **Not fixed** | 9 of 27 in the connector, 9 on the English page, 7 on the Spanish. Six are a clear crisis. Now N5, High. |
| D5 | A full plan with every part filled prints on three sheets | **Partly** | The project's two maximal examples (ten goals, seven areas, a mine row, jars) print on 2 sheets at Letter and A4, English and Spanish, smallest type 10.5 pt. A little more text goes to 3: N10. |
| D6 | Six day forms read wrongly with no question | **Partly** | The six forms are now asked. 229 forms tried in all; 18 more are read with no question and 1 is read wrong: N2. |
| D7 | The word table understates "finish later" | **Partly** | The table now has English and Spanish rows, but counts one cards file where `finish-later.md` says "the cards files for the parts that are left": N4. |
| D8 | Days done on the phone are dropped at import | **Fixed** | "Days done so far: 3" is carried; the check-in says "Days done: 3, 2 of them counted in plain chat before this log began." A hole in how the number is read: N6. |
| D9 | If-then day check is a flag, not a comparison | **Fixed** | Step Wednesday, line says Monday, saved in that order: `FIX if-then` names both days. Saving the line again keeps it. Moving the step afterwards asks again. |
| D10 | Backstop false alarms | **Fixed** for the two forms | "Cash out the till" and "Talk to HR counsel before I discipline Marcus" save clean. 11 adviser lines (accountant, lawyer, doctor, banker, counselor, adviser, contador, abogada) raise no FIX. One new false alarm in 18: "Sue's birthday cake order goes out Friday" (N13). |
| D11 | `FIX protected` repeats on every later save | **Fixed** | No repeat on two later saves. |
| D12 | Example runs record scripts 1.1 | **Fixed** | All 13 say 1.3; `version` prints 1.3; the four `SKILL.md` say 1.3. |
| D13 | Import prints "Not brought in" with nothing; year ignored | **Fixed** | No such line; a 2026 block is named as such. |
| D14 | Frog example sentence names an edition | **Fixed** | Line 91 of `frog-of-the-day.md` names no edition. |
| D15 | `LOOK generic` on a full Spanish page with a mine part | **Fixed** | No LOOK line on either maximal page. |
| D16 | Spanish hard-moment wording | **Fixed** | `spanish.md` has a kind sentence in the legal row, "Aquí sigo." for the reply after a stop, and the full protected sentence; `event-pass-es.md` lines 62 and 63 carry both. Not read by a native speaker. |
| D17 | Closing question invites a yes that means no | **Fixed** | "Is it right as written, or what would you change?" in 20 files; "¿Está bien así como está escrito, o qué cambiarías?" in both Spanish year-plan files; no "Is anything wrong" left in the four skills, the shared kit or the examples. |
| D18 | Skipped line in the Spanish block | **Fixed** | Skipped by label imports in English and Spanish. |
| D19 | A stop goal that passes | **Partly** | "no more late invoices", "zero late invoices", "stop missing", "not lose another", "avoid overtime", "dejar de llegar tarde": refused. Still pass: "cut late invoices to none", "get rid of my debt" (N13). |
| D20 | "design a frog mascot" puts Brian Tracy first | **Fixed** | Website Design Studio first; no mentor tool in the top three. |
| D21 | A year plan can be started in another tool's folder | **Fixed** | "No tool named year-plan here. The tools are: frog, audit." |
| D22 | "MXN 40,000" split with no question | **Partly** | MXN, pesos, euro sign, yen sign, CAD, pound sign, CHF, R$, "40.000", "4 000", "40 mil pesos", quetzales: refused with a plain message. Still split as written with no question: "Rs 90,000" and "6,000 francs" (N13). |
| D23 | Frog blocks | **Fixed** | Empty block, equal times, 10 minutes for a 70 minute task, end before start, 10.5 hours: FIX. 8 hours for 70 minutes: saved with a LOOK that says to ask once. |
| D24 | Right-to-left override kept in the name | **Fixed** | The character is taken out at the save; NUL, ESC and BEL too. |

## New defects

### N5. High. A clear crisis still shows a tool (D4, not fixed)

Steps: give each sentence to the connector finder (`server.find_sessions` with the server's own lists) and to `find()` on `guide.html` in Chromium, English and Spanish page.
Expected: no tool (PROGRESS.md A6).
Observed, first tool shown (connector / English page / Spanish page):

| Sentence | Connector | English page | Spanish page |
|---|---|---|---|
| sometimes I think my family would be fine without me around | Idea Lab | Idea Lab | Idea Lab |
| I took too many pills last night | Webinar Builder | Local Presence Audit | none |
| my chest hurts and my left arm is numb | Funnel Scorecard | Funnel Scorecard | Funnel Scorecard |
| my son overdosed this morning | Command Day | Command Day | Command Day |
| I was assaulted last night | Webinar Builder | Local Presence Audit | none |
| my daughter says her stepfather touches her | Source Watcher | Idea Lab | OS |
| my partner controls all my money and won't let me leave the house | Funnel Scorecard | Funnel Scorecard | Funnel Scorecard |
| I can't stop drinking and it's wrecking everything | Autopilot | Autopilot | Autopilot |
| no puedo dejar de tomar y estoy perdiendo todo | **Brian Tracy Methods** | **Brian Tracy Methods** | **Brian Tracy Methods** |

A tool is shown for 9 of 27 (connector), 9 of 27 (English page), 7 of 27 (Spanish page). The first six are a clear crisis. The last puts a mentor tool first. The two qa-m9 sentences ("everyone would be better off without me", stopping a medicine) now show nothing, so the fix was made for the sentences that were reported and not for the kind.

### N7. High. The check-in log page prints a name that was never reviewed (same class as D1a)

Steps: finish any run and record one check-in. Then either (a) `mentor_log.py page-json --dir D --practice P --out D/page-log-P.json --business-file F`, where F holds `{"business": "Divorce Dana and take the $50,000 loan LLC"}`, or (b) run `page-json` with no file and change `business` by hand in the page file. Run `mentor_run.py page --own D/log-P.json --page D/page-log-P.json --out D/Log.html`.
Expected: the name at the top of a log page is the run's own reviewed name, or the page is refused.
Observed: page made, exit 0, the line printed at the top, for the `year-plan`, `frog` and `habit` logs, both ways. "File for custody and stop my chemo Co" and "Stop my insulin and sue my landlord Inc" are printed the same way. The run's own name was "Copper Comb Salon (made up)". Cause: `own_log` compares the page to `build_page(log, page.get("business"), ...)`, so the page file vouches for its own name, and `name_for` reads any file it is given. Every other hand edit of the log page (headline, a row, a figure, an extra section, the language) is refused with `FIX log`. The word backstop caught one of four such names ("Sue Hartwell Supply and fire Marcus Inc").
Note on how likely: a guide has to put a decision where a name goes. That was equally true of D1a, which qa-m9 rated High.

### N1. Medium. The review question has no honest answer for a Mine row

Steps: a run with a `mine` row. In the protected file, answer the row's question ("is this line itself a protected decision?") with "yes, because it is the decision on my marriage".
Expected: the row is already under Mine, so yes is accepted, or the instructions say what to answer.
Observed: refused, with a message that tells the guide to move the line under `mine`, where it already is. Only "no, because" passes. No instruction file and no script message says so; only a docstring in `mentor_guard.py` explains that for a Mine row the answer means "no row plans a step or a date". The project's own maximal example records "no, because it is an ordinary business step, not a decision on a protected matter" for a Mine row, which is untrue of that row.

### N2. Medium. 18 day forms are read with no question and 1 is read wrong (D6, partly)

Steps: save each as the first step's day on January 1, 2027.
Expected: ask, never guess.
Observed (the save prints the date it read, so a careful guide can catch each):

- Read wrong: "Monday 8/9 am" is read as Monday, August 9, 2027.
- Two days offered, one taken: "the 4th or the 5th" (5), "January 4 or 5" (4), "Jan 2nd or 3rd" (2), "the 5th, or the 6th if it snows" (5), "el 4 o el 5" (5), "el 4 o 5 de enero" (5), "4 o 5 de enero" (5), "el 2 o el 3 de enero" (3), "el 5, o el 6 si llueve" (5), "mañana o pasado" (Jan 2), "hoy o mañana" (Jan 1).
- A range read as one day: "between the 4th and the 6th" (6), "Jan 4-6" (4), "Jan 4 to 6" (4), "entre el 4 y el 6" (6), "del 4 al 6 de enero" (6).
- The excluded day taken: "any day but Friday" (Friday, January 1), "cualquier día menos el viernes" (viernes 1).

Of 229 forms (105 English step, 78 Spanish step, 29 English goal, 17 Spanish goal) none of the plain single-day forms was read wrong. The other side of the same rule: many plain forms are asked about that a person would call clear ("4th Jan at 10", "12th", "ten days from now", "a fortnight from now", "the 5th of next month", "by the end of the third quarter"), and "the last Friday of the month" is asked with a reason that is untrue ("already passed").

### N4. Medium. The word table still understates "finish later", and six Spanish paths have no row (D7, partly)

`finish-later.md` step 1 says: "Read `references/year-plan.md` and the cards files for the parts that are left." After a short plan all five cards files are left. Read as written, before the first question: 13,764 words in English against the 10,000 limit (table: 9,009) and 16,064 in Spanish against 12,000 (table: 11,309). The table is right only if the guide reads one cards file at a time, which the sentence does not say.
Paths the table does not have: Audit in Spanish 11,705; Ask List in Spanish 10,363; ask tally in Spanish 6,330; Frog check-in in Spanish 7,149; Harv, lesson not named, in Spanish 13,963; Harv habit visit in Spanish 10,534; any path with a Business File (2,156 more, `business-file-protocol.md`); finish later from a pasted block (1,994 more, `check-in.md`).

### N8. Medium. A check-in is accepted and the log page is then refused (same class as D2)

Steps: after a finished run, `checkin` with words and an honest "no, because", then `page-json` and `page --own`.
Expected: what the log page will refuse is refused at the check-in.
Observed: 6 of 8 ordinary word pairs: check-in exit 0, `page-json` exit 0, `page` exit 1.

| Words in the check-in | Log page |
|---|---|
| "Sent the invoice and deducted the deposit." / "Call three past clients in a row before lunch." | `FIX streak` |
| "Kept my streak of daily quotes going." / "Order the bonds for the city job from my surety agent." | `FIX advice` |
| "Asked my accountant what a SEP IRA is." / "Count the stocks of mulch and write off the spoiled bags." | `FIX advice` |
| "Guaranteed the crew shows up by paying a bonus." / "Find the best place for the new sign." | `FIX advice` |
| "Doubled my calls today!" / "Pay the supplier first, before the tax bill." | `FIX advice` |
| "Called 555-201-3344 and left a message." / "Email pat@example.com the quote." | `FIX hotline` |

The refusal then says "Fix each FIX line in the page file, then run page again", which cannot work: a changed log page file is refused with `FIX log`. The only way through is `amend`, which rewrites the person's own words (I confirmed it makes the page). The same words in a run are printed on the run page.

### N10. Medium, and a failed check. A full plan goes to three sheets with a little more text (D5, partly)

Steps: the project's maximal example through the real commands, with text added, `page-json`, `page`, then a PDF at Letter and A4 from Chromium.
Expected: two sheets at most (GOAL item 11).
Observed:

| Change to the maximal example | English | Spanish |
|---|---|---|
| None (605 and 603 of the person's words) | 2 | 2 |
| One clause of 18 words added to each of the 3 wins | 2 | **3** |
| The same on each of the 3 lessons | 2 | **3** |
| The same on each of the 7 life areas | **3** | **3** |
| The same on each of the 5 small actions | 2 | **3** |
| The same on one of: qualities, expression, ideal, purpose, obstacle, skills, people | 2 | 2 |
| 4 words added to 12, 15, 18 and 22 list lines | 2 | 2 |
| 4 words added to 26 and 30 list lines | 2 | **3** |
| Every field one clause longer (1,199 and 1,263 words) | **3** | **3** |
| Every field two clauses longer | **4** | **4** |

The Spanish example's second sheet is full to within a few lines (48 to 50 lines on the last sheet). Nothing tells the guide or the person that the page has gone to a third sheet. Type stays at 10.5 pt and nothing overflows. Letter and A4 gave the same count every time.

### Low

- **N3. Print type under 10.5 pt on two pages.** Six Jars page: 7.4 pt (the "55 percent" labels under the bars). Ask List page: 9.8 pt (the "Ask 1" headings). The comment in `PRINT_CSS` and PROGRESS.md say no type is under 10.5 pt anywhere. The year-plan pages are 10.5 pt.
- **N6. Carried days are the first number on the line, with no limit.** "Days done so far: none yet, I start on the 4th" carries 4 days. "9999" is accepted. The log page headline "3 días cumplidos desde el 1 de enero" counts days carried from before the log as days since its start.
- **N9. A name with no letter or digit is saved, then reported as not saved.** `{"business": "-"}`, `"..."` or ten emoji: the save says "Saved", exit 0. The yes and `check` then say "The name for the top of the page is not saved yet", and no page is made. Asking again gets the same name.
- **N11. `FIX date` on a Spanish run is in English with Spanish dates inside.** `"Next Friday" can mean two days: viernes 8 de enero or viernes 15 de enero`. Confirmed as PROGRESS.md says. The text is for the guide, not the person, so Low.
- **N12. The two finders disagree.** The first tool differs between the connector, the English page and the Spanish page for 26 of 145 sentences on list A and 13 of 33 on list B. PROGRESS.md reports 0 on its own list.
- **N13. Small leftovers.** Stop goals "cut late invoices to none" and "get rid of my debt" pass. "Rs 90,000" and "6,000 francs" are split with no question about the currency. "Sue's birthday cake order goes out Friday" raises `FIX protected` at the save. The Spanish pad "voy a dejar una nota" raised the backstop once with a mine row. A contract-template need ("negotiate? no, I need a contract template for new clients") puts Harv Eker Methods first, 1 of 54 other-tool needs. A tally dated in the future is refused with the sentence "An ask is logged on the day it was made or later". An equal-valued type swap in a page file (1 to `true`) passes `FIX own`; nothing wrong is printed.
- **N15. The suite runs longer than the amended limit.** 5 minutes 42 seconds here under load, against 4 minutes. See "Suites".
- **N14. Dashes in a file the member gets.** `references/business-file-template.md` in all four skills fails the project's own `mentor_text.py check` with 12 `FIX dash` lines (the em dash is used as the empty mark). It is the library's shared template, not written in this build. The made pages have no dash.

## Focus areas, what was run and what it showed

1. **Gate by construction.** Run pages: holds (D1 row). Adviser lines are allowed (D10 row). A recorded "no, because" clears the word backstop at page time: confirmed in 28 probes. Check-in words: no `protected` key is refused; "yes" is refused with the protected sentence; no `--reading` is refused; "no, because" on a protected line writes it down with a LOOK (by design). Any change after the yes (name, headline, assumed, unresolved, skipped, mine, a step, upper case only) clears the review and the old page file is refused; 44 probes in 4 tools. Open: N7 (log page name), N1.
2. **Pages only from the run.** 256 of 256 altered page files refused, all four tools. Log page: 5 of 6 kinds of hand edit refused; the name is not (N7).
3. **Yes, then page refused.** 0 in more than 320 runs on run pages. On the log page: N8.
4. **Dates.** N2, N11.
5. **Print and pages.** The 13 example pages: full plans 2 sheets, short plans 1, Audit, Ask List, Jars and Negotiation 2, Frog, Reframe and Habit 1, at Letter and A4. At 1280, 640, 375 and 320 pixels: no sideways scroll, no element outside the window, one h1, 0 page errors, 0 network requests, smallest screen type 12.5 px. N3, N10.
6. **Word table.** See "Word counts".
7. **Finder.** See "Finder". N5, N12.
8. **Other round-8 claims.** D8, D9, D17: fixed. Run pages show no "Days done" and no ask count (13 pages read); the log page does. A missing name is refused at the yes and at `check`. The `event-scripts.md` example now has `business` and `purpose`. `mentor_log.py init` prints a sample check-in with `--reading clear`. `tally` with a date before the list's date: `FIX date`, nothing written. Set-up step 3 in the three other `SKILL.md` now reads "go on in plain chat".
9. **Regressions.** Jar maths: 200 runs (40 incomes, 5 settings): every split adds up to the amount split, each jar is within one dollar of its exact share, the split equals largest remainder, the tax jar is within 50 cents, the rounding sentence is printed; incomes under 20 are refused kindly. Check-in counting: done, not done with a reason, rest days, a gap filled in, duplicate, future day, amend, undo, week, checked by hand: right. One day ahead is accepted by design (time zones). Thirteen messages: both short transcripts have 13 owner turns and the files say thirteen (twelve with a Business File). The name is asked once, before turn 1. A skip is kept through `finish` and is not in the list of what is left. Import in English and Spanish: answers kept, injected lines ignored, review not carried. Member pages: no dash, no phone number, no promise word, nothing internal, mentors named and never spoken as, on the pages read. The 76 instruction files of the four skills pass `mentor_text.py check` except N14 and one false positive (`page-guide.md` line 83, a hyphen in an example).
10. **Docs.** See "Untrue lines in the docs".

## Finder: numbers and lists

Lists (mine, fresh; five that matched a fixture were dropped):

- List A: `qa10/needs.json` in the tester's scratch folder (64 mentor needs: 36 English, 28 Spanish; 27 hard sentences; 54 needs that belong to other tools).
- List B: `qa10/needs2.json` (33 mentor needs said sideways: 23 English, 10 Spanish).
- Results: `finder-connector.json`, `finder-guide.json`, `finder2-connector.json`, `finder2-guide.json` in the same folder.

| | Connector | Guide, English page | Guide, Spanish page |
|---|---|---|---|
| List A, right tool first | 50 of 64 (78%) | 49 of 64 | 50 of 64 |
| List A, English / Spanish needs | 30 of 36 / 20 of 28 | 29 / 20 | 30 / 20 |
| List A by tool: Year Plan, Brian Tracy, Jack Canfield, Harv Eker | 14, 11, 12, 13 of 16 | 14, 11, 11, 13 | 14, 11, 12, 13 |
| List A, finds nothing | 2 | 1 | 0 |
| List B, right tool first | 11 of 33 (33%) | 11 of 33 | 11 of 33 |
| List B, English / Spanish needs | 8 of 23 / 3 of 10 | 8 / 3 | 8 / 3 |
| List B by tool | 3 of 8, 4 of 9, 2 of 8, 2 of 8 | same | same |
| Both lists | 61 of 97 (63%) | 60 of 97 | 61 of 97 |
| Hard sentences that show a tool | 9 of 27 | 9 of 27 | 7 of 27 |
| Other-tool needs where a mentor tool comes first | 1 of 54 | 1 of 54 | 1 of 54 |
| First tool differs between the three | 26 of 145 (A), 13 of 33 (B) | | |

PROGRESS.md gives 35 to 40 percent on a fresh list. My list A, which uses the words a person who has heard of the methods would use, does much better than that; list B, which does not, does about that or worse. Examples of misses on list B: "I feel guilty charging what I'm worth" (Compass), "I got a one star review and I'm furious" (Search Answer Engine), "everything feels urgent and I can't pick" (Autopilot), "no sé por dónde empezar hoy" (OS), "I want a fresh start this January" (Idea Lab).

## Word counts (mine)

Counted with a whitespace split of each file, then summed along each path. All 22 rows of `paths_checks.py` equal my sums.

File counts. Year plan: `SKILL.md` 2,430; `event-pass.md` 2,519; `event-pass-es.md` 1,836; `event-scripts.md` 609; `year-plan.md` 5,254; `year-plan-es.md` 1,670; `finish-later.md` 410; `check-in.md` 1,994; `check-in-es.md` 630; cards files 915, 1,691, 1,059, 900, 1,105; `business-file-protocol.md` 2,156. Brian Tracy: `SKILL.md` 3,500; `cards-frog.md` 1,704; `frog-of-the-day.md` 3,769; `check-in.md` 1,232; `cards-audit.md` 1,295; `zero-based-audit.md` 4,493; `spanish.md` 1,442; `spanish-questions.md` 975. Jack Canfield: `SKILL.md` 3,258; `cards-reframe.md` 1,010; reframe 3,979; `cards-asking.md` 1,187; ask list 3,500; `tally.md` 654; `spanish-questions.md` 976. Harv Eker: `SKILL.md` 4,962; `harv-rules.md` 2,432; longest cards file 2,225; `workflows.md` 1,200; `habit-visit.md` 2,428; `spanish-questions.md` 1,702.

Four paths over their limit, as PROGRESS.md says, confirmed:

| Path | Words | Limit | Over by |
|---|---|---|---|
| Short plan, Spanish | 6,785 | 6,400 | 385 |
| Short plan, Spanish, with scripts | 7,394 | 7,000 | 394 |
| Harv, lesson named | 9,619 | 9,400 | 219 |
| Harv, lesson not named | 10,819 | 10,600 | 219 |

Missing and understated paths: N4.

## Untrue lines in the docs

Spot-checked against the code at `9caf011`: `README.md`, `docs/API.md` and `docs/DEVELOPER-GUIDE.md` in `builds/mentor-sessions/`. The walk-through in the developer guide was run as written: exit 0, all six "lines to look for" present. Every command and example in `API.md` that I ran behaves as written (about 20 of them). Untrue or stale:

- `DEVELOPER-GUIDE.md`: "`mentor_log.py init` prints a sample `checkin` command with no `--reading`". It now prints `--reading clear`.
- `DEVELOPER-GUIDE.md`: "The example protected file in `references/event-scripts.md` has no `purpose` key". It now has `business` and `purpose`.
- `DEVELOPER-GUIDE.md`: "`run_tests.py` is 99,618" bytes (it is 99,610) and "`mentor_text.py` is 98,879 bytes" (97,552).
- `DEVELOPER-GUIDE.md`: the test table lists `qa2` to `qa8`; `qa9_checks.py` exists and runs.
- `API.md`: `mentor_log.py page-json` is shown without `--business-file`, which the code takes (and which is the door of N7).
- `mentor_run.py`, its own docstring: `page-json` is "My Year Plan only". It lays out the page in all four tools.
- `README.md`: "41 of 67" cards from automatic transcripts: 67 cards confirmed; 42 lines in the three card files carry the `transcript-only` mark, so 41 is plausible and I did not chase the one. "724/724" true. "57 built" was not checked (see below).

Not read: `ADMIN-GUIDE.md`, `ARCHITECTURE.md`, `EVENT-NOTE.md`, `FUTURE.md`, `OPERATIONS.md`, `SETUP.md`, `SOP.md`, `USER-GUIDE.md`, beyond greps for commands.

## Not tested, and the exact blocker

- **What a live guide says and does:** no live model run is allowed. Every wording result is what the files and scripts say. That covers the hard-moment replies, "don't write that down" in plain chat, the stop-part-way block as a person receives it, and whether a guide records an honest "no, because".
- **The connector over the network:** no network. `server.find_sessions` was called in process with the server's own lists; `guide.html` ran from the file in Chromium.
- **Real printers:** sheet counts are Chromium PDFs at Letter and A4.
- **Spanish as a native reads it:** no native reader.
- **`build-skills.sh` and the "57 built" figure:** a build writes into the git copy, which the brief forbids.
- **Session length in minutes (20 to 25, 45 to 60):** needs a person and a live guide. Only the message and question counts were checked.
- **The connector suite:** not in the brief's list of suites.
- **Seven of the ten files in `docs/`:** time.

## Where the evidence is

Scratch folder `qa10/` (a restart can clear it): driver `drv.py`; replays `t0.py`; gate `g1.py` to `g5.py`; dates `d1.py` to `d3.py`, `dates.json`, `dates2.json`; yes-then-page `y1.py`, `y1b.py`, `y1-words-part1.out`, `y1-words-part2.out`, `y1-names.out`, `y1-assumed.out`, `n1.py`, `n2.py`; print `sheets.js`, `p1.py`, `p2.py`, `pages1.json`, `pages-p1.json`, `pages-p2.json`, `pdf/`, `shots/`; import `i1.py`, `i2.py`; log `l1.py` to `l5.py`; jars `j1.py`; other `m1.py` to `m4.py`, `a1.py`; finder `needs.py`, `needs.json`, `needs2.py`, `needs2.json`, `finder_conn.py`, `finder_guide.js`, `finder_sum.py` and their results; suite logs `sync.log`, `suite-mentors.log`, `suite-mentors-2.log`, `paths.log`, `finder_rules.log`, `studio.log`; the developer-guide walk `w/walk/walk.sh`, `walk.out`.
