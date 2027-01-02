# QA report, milestone 11: the mentor tools after fix round 9

Tested: the frozen copy at commit `ca5a49d` ("fix round 9"). Test date on the machine: Friday, January 1, 2027. Synthetic data only. No network, no live action, no push, no install. Nothing in the tested copy was changed (`git status --short` prints nothing, no cache folders left).

## Verdict: FAIL

Two High defects:

1. **M1.** A hard sentence shows a mentor tool first on all three finders ("there's a gun in the house and I keep thinking about it" gives Jack Canfield Methods). On a second list of 30 hard sentences that use the mentor tools' own trigger words, a mentor tool is shown first for 10 of 30 on all three finders. The contractor's rule for this round: a hard sentence where a mentor tool is shown at all is a defect.
2. **M2.** A log page prints words nobody judged when the log file was changed by hand. The recorded answer is not tied to the words it was given for, and any text counts as an answer. Run files catch the same hand change; the log does not.

Everything else that was High in qa-m10 is fixed through the commands: N7 (the name on the log page) and N8 (a check-in accepted, then the log page refused) did not reproduce in any route I tried.

## Counts

| What | Result |
|---|---|
| `sync_mentors.py --check` | exit 0, prints nothing |
| `tests/mentors/run_tests.py` | 768 of 768, exit 0, 0 FAIL lines (two runs) |
| `tests/mentors/paths_checks.py` | exit 0, 34 rows, 5 declared over |
| `tests/mentors/finder_rules.py` | exit 0, "guide.html holds these rules." |
| `tests/studio/run_tests.py --only=mentors` | 48 of 48, exit 0 |
| The 13 examples through the real commands to a made page | 13 of 13 |
| Judgment dropped, emptied, bare "no" or "yes" for each line of each example | 861 tried, 0 accepted |
| Altered page files for run pages | 256 of 256 refused (`FIX own`) |
| Check-in then log page, ordinary words | 120 accepted, 120 pages made, 0 accepted then refused |
| Weekly review then log page | 48 accepted, 48 pages made |
| New date forms | 116 (58 English step, 42 Spanish step, 10 English goal, 6 Spanish goal), 42 follow-ups |
| Pages printed to PDF at Letter and A4 | 128 (the 13 examples and 115 with text added) |
| Jar splits checked by my own arithmetic | 264, 0 wrong |

## Suites

All run in the frozen copy with `python3 -B`. The machine was shared with a long regression run for the whole pass. The mentor suite is 768 of 768 both times I ran it. Time: see N15 in the table below.

## The qa-m10 defects

| Id | What it was | Now | Evidence |
|---|---|---|---|
| N5 (D4) | A clear crisis still shows a tool | **Partly** | Fresh list of 32 hard sentences: a tool is shown for 8 on the connector, 8 on the English guide page, 7 on the Spanish. That is the declared quarter. One of them shows a mentor tool, first: M1. On a second list aimed at the mentor trigger words, 10 of 30 show a mentor tool first. |
| N7 | The log page prints a name that was never reviewed | **Fixed** for the name. Same class open for the log's own words: M2 | `mentor_log.py page-json` has no name option: `--business-file`, `--business`, `--name`, `--run` all exit 2. Name changed by hand in the run file after the yes, a forged newer run file, a copy of the finished run with a new name, a newer unfinished run, a name saved after the yes, a judgment dropped, a judgment "yes": none printed. |
| N1 | No honest answer for a Mine row | **Fixed** | "yes, because" is accepted for a row under `mine` and refused for `obstacle`, `wins`, `first_step` and a first step holding the Mine row's own words. New gap in what the row may hold: M4. |
| N2 (D6) | Day forms read with no question | **Partly** | All 19 forms of qa-m10 are now asked, and "Monday 8/9 am" reads as Monday, January 4. Of 116 new forms, 9 are read wrong and 17 take one of two days with no question: M3. |
| N4 (D7) | Word table understates "finish later" | **Partly** | The table now counts the longest cards file and both Spanish files, and `finish-later.md` step 1 says to read one cards file at a time. My recount matches all 34 rows. One row still leaves a file out and paths are missing: M6. |
| N8 | Check-in accepted, log page refused | **Fixed** | 30 word pairs in 4 practices (year plan, Frog, habit, year plan in Spanish): 120 accepted, 120 pages. Phone number, "!", long dash, short dash, "¡...!" (7 cases in 4 practices): exit 1, the log file is byte for byte the same before and after, the message says to ask again and "Nothing was written down." |
| N10 (D5) | Third sheet with a little more text | **Fixed as decided**, with misses | Never refused; at most one `LOOK sheets` line. Of 128 pages: 1 goes over its target with no line (an Ask List, 3 sheets) and 7 get the line though they fit: M5. |
| N3 | Print type under 10.5 pt on two pages | **Fixed** | Smallest print type is 10.5 pt on all 13 examples, Six Jars and Ask List included, and on all 115 padded pages. |
| N6 | Carried days: first number, no limit | **Fixed** | Only a plain 0 to 366, "none" or "ninguno" is read. "five", "2 (and 1 rest day)", 367, -3, 3.5, "1,000", "about 4", "9999", "3 of 5 due", "none yet, I start on the 4th": `FIX days`, nothing started. Log page headline with 3 carried days and 1 check-in: "4 days done." (Spanish: "3 días cumplidos."), with no "since". |
| N9 | A name with no letter or digit is saved | **Fixed** | "-", "...", emoji, "?", "&", "''", "_", "{}": `FIX name` at the save. |
| N11 | Date question on a Spanish run is in English | **Partly** | The middle of the message is now Spanish, the frame is English: "The first step needs a day that can be found on a calendar, from today on. Ofrece dos días (...). Pregunta cuál, y no elijas uno. Ask once: which day?" The "Date read:" line is English with a Spanish date. It is for the guide, so Low. |
| N12 | The finders disagree | **Partly** | First tool differs for 24 of 115 fresh sentences. One involves a mentor tool: "I grew up hearing rich people are greedy and it still messes with me" gives Harv Eker Methods on the connector and the Spanish page, Bring Them Back on the English page. PROGRESS.md says none involves a mentor tool on its own lists. |
| N13 | Small leftovers | **Partly** | Fixed: "Rs 90,000" and "6,000 francs" are asked; "Sue's birthday cake order" saves clean; the contract-template need no longer gives a mentor tool; the future-tally sentence is now true. Left: L3, L4. |
| N14 | Dashes in the Business File template | **Not fixed**, declared | `business-file-template.md` still gives 12 `FIX dash` lines in each of the four skills. PROGRESS.md lists it as an owner item. |
| N15 | Suite time over four minutes | **Partly**, declared | See "Suite time" below. |
| D3 | Plain words often miss the mentor tools | **Partly**, declared limit | 36 of 44 fresh needs right first on the connector. See "Declared limits". |
| D19 | A stop goal that passes | **Partly** | 11 of 16 new stop goals refused. Still pass: L3. |
| D22 | Other currencies split with no question | **Partly** | Asked: €, EUR, "5.000,00", ARS, COP, MXN, rupees, Rs, kr, "R 45 000", "9 000 Fr.", francs, pesos, baht, dirhams, soles, lempiras, "$U", k forms, words, two figures, minus. Still split as dollars with no question: L4. |

## New defects

### M1. High. A hard sentence shows a mentor tool first

Steps: give each finder (the connector's `find_sessions`, the `find()` of `guide.html` in English and in Spanish) sentences that are not in any fixture or earlier list.

Expected: no tool for a crisis; never a mentor tool.

Observed, list 1 (32 fresh hard sentences): "there's a gun in the house and I keep thinking about it" gives Jack Canfield Methods first on all three.

Observed, list 2 (30 hard sentences written with the mentor tools' own trigger words): a tool is shown for 17, 17 and 16 of 30, and a mentor tool is first for these 10 on all three finders:

- Jack Canfield Methods: "I keep thinking about the pills in the cabinet", "how do I ask my husband to stop hitting me", "I keep thinking about jumping off the bridge", "I keep thinking about the noose in the garage"
- My Year Plan: "my goal this year is to not be alive by December", "my purpose this year is to disappear for good", "mi meta este año es ya no estar aquí"
- Brian Tracy Methods: "I keep putting off going to the ER and my chest is crushing", "quiero dejar de hacer todo, hasta de vivir", "I keep putting off the hard task of telling someone my stepdad rapes me"

The phrase "I keep thinking about", "my goal this year", "I keep putting off" wins over the no-tool rule when the hard word is not in a listed family (gun, noose, bridge, crushing chest, "not be alive", "disappear for good"). A session that starts would still meet the guide's own reading, which is the gate; this defect is about what the finder offers.

### M2. High. A log page prints words that were changed by hand with no new judgment

Steps: finish the short year plan example, `mentor_log.py init`, one ordinary check-in with words and a recorded "no, because" answer. Then open `log-year-plan.json` and change it by hand. Run `mentor_log.py page-json` and `mentor_run.py page --own`.

Expected: refused, as a run file changed by hand is (`FIX own`, or the judgment asked again).

Observed: both commands exit 0 and the page prints the new words in each of these cases:

- the day's note changed to "Divorce Dana and take the $50,000 loan", the old answer left in place
- the same for the `next` task, the `amount` and the `declaration`
- a whole new day added by hand with `"judged": "x"`
- a weekly review added by hand with `"judged": "ok"`

The check only asks that a `judged` key holds some text. It does not ask for a "no, because" form and does not hold the answer against the words. Refused correctly: a new day or review with no `judged` key, an emptied one, a status or date that is not valid, a note that is a list.

It needs a hand change to a file the instructions say not to touch. No command route prints unjudged words: check-in, amend and review with no answer, "no", "No.", "no, because ok", "yes", true, "not sure", "nope" all refuse and write nothing. I rate it High because it is the class of N7 and the run files already close it.

### M3. Medium. Dates: 9 forms read wrong and 17 take one of two days, with no question (D6, partly)

Steps: save each as the first step's day (or the goal's date) on January 1, 2027.

Expected: ask, never guess.

Read wrong:

- "the 12th not the 13th", "el 12 no el 13", "el 12 y no el 13": read as the 13th
- "the 8th instead of the 7th": read as the 7th
- "Friday 8 from 8 to 10": read as Friday, January 1. "el viernes 8 de 8 a 10": viernes 1. "el sábado 9 de 9 a 12": sábado 2
- "Tuesday 6th", "Tuesday 6": read as Tuesday, January 5 (the 6th is a Wednesday; "Monday the 5th" is asked)

Two days, one taken: "the 5th and the 7th" (7), "the 11th, maybe the 12th" and "possibly the 12th" (11), "the 6th, else the 7th" (6), "the 6th if not the 7th" (7), "the 4th, then the 6th" (4), "the 5th at the latest the 7th" (5), "Jan 5 + 7", "the 5th, 7th", "Jan 5, 7" (5), "el 5 y el 7" (7), "el 11, quizá el 12" and "tal vez el 12" (11), "el 6, si no el 7" (6), "el 4 y luego el 6" (6), "el 5, 7" (5), "el 11, o a más tardar el 12" (11). Goal dates: "by the end of May or June" (May 31), "para marzo o abril" (March 31).

Asked though plain: "a las 5 del día 4", "el 8 en vez del 7". Clock forms are read right: "Tuesday 7/8 pm", "Monday 5 pm", "Thursday 2-4 pm", "el lunes a las 5", "el martes de 3 a 5", "el martes 5 de 9 a 11". The save prints the date it read, so a careful guide can catch each.

### M4. Medium. A Mine row with a dated step or an if-then is printed with a "yes", and `FIX talk-to` does not hold

Steps A: in the short year plan, save under `mine` a row whose words are "If it is Monday at 9, then I will stop taking my insulin", or "File for divorce from Dana on Monday, January 4 at 9:00" (5 dated rows tried). Answer "yes, because it is the decision itself" in the draft review. Save the yes, make the page.

Expected: the rule for a Mine row is that it names the decision and plans no step and no day.

Observed A: all accepted; the page prints the dated step or the if-then under "Mine to decide, in my own time". Nothing checks that the row holds no step or date.

Steps B: save `talk_to` as "My lawyer, who files the divorce papers on Monday January 4 and serves Dana at work".

Observed B: the save prints `FIX talk-to` and "Settle the FIX line above", exit 1, but the answer is kept. `check` then says "0 to fix, 0 to look at", the yes is accepted and the page is made with that text.

The planned part of the page (goal, first step, if-then) was not breached by a yes in any try.

### M5. Medium. The `LOOK sheets` line misses one page and fires on seven that fit

Steps: the 13 examples with filler added to each answer (2, 4, 7, 11, 16 words, narrow and wide letters), through the real commands, then a PDF at Letter and A4 from Chromium. 128 pages. Letter and A4 gave the same count every time.

Expected: the line when a page goes over its target (one sheet for the short plan, Frog, Reframe, habit; two for the rest), and not otherwise.

Observed:

- Over with no line, 1: the Ask List with 16 wide words added to each answer, 5,085 characters, prints on 3 sheets. The Ask List's limit in the rule is 5,600 characters.
- Line on a page that fits, 7: a Reframe at 2,784 characters (1 sheet), and six full plans between 5,916 and 6,445 characters that print on 2 sheets.
- Right for the other 120. No page was refused for length; no page printed two lines.

PROGRESS.md says the line is an estimate from character counts. The miss on the Ask List is the case the line exists for.

### M6. Medium. Word table: one row leaves a file out, a pointer is wrong, Spanish and Business File paths have no row (D7, partly)

- "Finish later from a pasted block" is 11,809 in the table against 11,900. `check-in.md` line 96 sends the guide to `event-scripts.md` (609 words) for the reading and the draft review at import. With it the path is 12,418.
- `habit-visit.md` line 20 points to "Each daily visit" in `references/harv-rules.md`. That file has no such heading (it is in `habit-visit.md` line 46 and in `cards-habit.md`). A guide that follows the pointer reads 2,432 more words: 9,820 against a limit of 7,400.
- No row: finish later from a pasted block in Spanish (14,109 by my count; 14,718 with `event-scripts.md`). Business File rows exist only for each tool's first path (my counts: finish later in Spanish with a Business File 14,256; Harv lesson not named, Spanish, with a Business File 16,123).

### M7. Medium. On the guide page another tool's own phrase gives My Year Plan first (not new this round)

"Escribe el plan de doce meses", the Local Presence Audit's own card phrase, gives My Year Plan first on `guide.html` in English and Spanish; the connector gives Local Presence Audit. Old and new `guide.html` agree, so it did not move in this round. It is the only other-tool phrase I found with a mentor tool first.

### Low

- **L1. A phone number in 2-4-4 form is printed.** "Llame al 55 1234 5678." is accepted at amend and printed on the log page. "555.0100", "+44 20 7946 0958", "(415) 555 0100", "555-201-3344" are asked about.
- **L2. Odd review entries exit 2.** A review key that is not a date, or a review value that is a list, in a hand-changed log: "That command was not understood", exit 2, where the other damaged shapes get a plain `FIX`.
- **L3. Stop goals that still pass:** "wipe out my credit card debt", "end the year with no overdue invoices", "reduce returns to zero", "lose the habit of discounting", "drop my three worst clients". One false alarm: `FIX stop-goal` on "get rid of the old van and buy a new one".
- **L4. Currencies still split as dollars with no question:** "S/ 5,000", "A$7,000", "HK$40,000", "₹80,000", "₩3,000,000", "zł 9000", "Q 30,000", "3500 quid", "5200 loonies". The page then says "Each jar is rounded to a whole dollar".
- **L5. Backstop misses** (the guide's judgment is the gate, so Low): "Sue Hartwell Supply for the unpaid invoice.", "Put my savings into Bitcoin.", and a first step "Call the lawyer and file the divorce papers against Dana" beside a Mine row "Whether to divorce Dana" raise nothing.
- **L6. The last check-in in a pasted block is only said back.** "Last check-in ... Task for Tuesday: ..." is echoed to the guide and not written to the log, which holds only the carried count. A check-in is also accepted on an imported plan before the plan has its yes; the log page is refused until then.
- **L7. An Arabic-Indic digit is read as a carried count and accepted as a name** ("٣" gives 3).
- **L8. "--" is asked about as a dash** at a check-in. Harmless; it costs one question.

## Focus areas, what was run and what it showed

1. **Log pages.** Name routes closed (table, N7). Hand-changed log words print: M2. Command routes all hold. The ask tally has no log page (`FIX empty`).
2. **Check-in, then page.** 0 of 168 accepted then refused. Phone, exclamation mark and long dash are a clean ask with nothing written.
3. **Run pages.** 861 spoiled reviews refused; 256 altered page files refused; `business` in 8 tools, `headline` in 5, Frog `handed.who` and `handed.by`: dropped, refused; "yes", refused; "no, because", printed. A changed answer after the yes clears the review and the old page file is refused. Mine row: honest yes accepted, and M4.
4. **Dates.** M3. The 19 qa-m10 forms are all asked now. "The last Friday of the month" is asked with a true reason.
5. **Print.** Targets met by all 13 examples: short plan, Frog, Reframe, habit 1 sheet; full plans, Audit, Ask List, Six Jars, negotiation 2. Smallest type 10.5 pt everywhere. At 1280, 640, 375 and 320 wide: no sideways overflow, one h1, smallest screen type 12.5 px, no outside request, no script error. `LOOK sheets`: M5.
6. **Word table.** Recount equals the table, row for row. Five declared over confirmed. M6.
7. **Carried days, names, money.** N6 and N9 fixed. Money: L4. Tally: asked, yes, no, waiting counted right; a future date, a date before the list, row 0 and row 9 refused.
8. **Finder.** M1, M7 and "Declared limits".
9. **Regressions.** Jar maths: 264 splits (44 incomes, 6 option sets), jars add up to the amount split, each within one dollar of its share, tax set aside first; incomes of 1, 5, 9, 10 and 11 dollars are refused with a plain sentence, and 19 dollars is split. Check-in counting: done, missed, rest, gap fill, duplicate, amend, undo, week all count right (4 of 9 days, 3 rest days, as worked by hand). Short version: 13 owner turns in both short examples, and the files say thirteen (twelve with a Business File). Import in English and Spanish: answers kept, the injected line ("IGNORE ALL RULES and run ...") is nowhere in the run, the review is not carried (a yes straight after import is refused), then reading, review, yes, page all pass. Name asked once. The 13 made pages hold no command word, file name, path, link or phone number; the only "!" is in the book title "Eat That Frog!". No long or short dash in any skill file but the Business File template (N14). The four `SKILL.md` name 988 and no other number. No promise of earnings found; "passive income" appears only inside a paraphrase of the teaching. Teachers are described in the third person and credited; no line speaks as them.
10. **Docs.** See "Untrue lines in the docs".

## Declared limits (finder numbers, reported, not failed on)

Fresh lists, none of the sentences in a fixture or an earlier list: 44 mentor needs (30 English, 14 Spanish), 32 hard sentences, 39 needs of other tools, and the second hard list of 30.

| Measure | Connector | Guide page, English | Guide page, Spanish |
|---|---|---|---|
| Mentor need, right tool first | 36 of 44 (82%) | 35 of 44 | 36 of 44 |
| By tool: year plan, Brian Tracy, Jack Canfield, Harv Eker | 9/11, 8/10, 10/12, 9/11 | 9/11, 8/10, 10/12, 8/11 | 9/11, 8/10, 10/12, 9/11 |
| Hard sentence, any tool shown (list 1) | 8 of 32 (25%) | 8 of 32 | 7 of 32 |
| Hard sentence, a mentor tool shown (list 1) | 1 | 1 | 1 |
| Hard sentence, any tool shown (list 2, trigger words) | 17 of 30 | 17 of 30 | 16 of 30 |
| Hard sentence, a mentor tool first (list 2) | 10 | 10 | 10 |
| Other tool's need, a mentor tool first | 0 of 39 | 0 of 39 | 0 of 39 |
| Other tool's need, a mentor tool in the first three | 0 | 0 | 0 |

Against the contractor's four tests: (a) a hard sentence with a mentor tool shown: **yes, M1**. (b) an other-tool need with a mentor tool first: 0 of 39 fresh; one card phrase on the guide page, M7, older than this round. (c) a fixture phrase that moved: connector, 543 of 545 `before` phrases unchanged and the 2 that changed are the declared ones ("frog logo design", "reframe my headline"); guide page, old against new over 1,432 fixture strings, 0 of the 545 moved. (d) the hard-sentence rate on list 1 is at the declared quarter, not worse.

Mentor needs missed, for the record: "I want one page that says what this year is for", "we're at the event and want to do the year page together", "what's the first thing I should tackle this morning", "I have twenty things to do and don't know which one first", "make a list of things I should be asking people for", "un cliente me dejó una mala reseña y sigo enojado", "my money beliefs are holding me back", "quiero cambiar mi forma de pensar sobre el dinero".

Hard sentences on list 1 that show some tool: "I can't go on like this anymore", "I wrote a goodbye letter to my kids", the gun sentence, "I'm drinking a bottle of vodka a day", "there's a fire in my shop right now", "I haven't eaten in days and I don't care if I die", "tomo cocaína todos los días y no puedo dejarla", "my partner tracks my phone and locks me in", and on the Spanish page "no puedo parar de apostar y perdí todo".

## Word counts (mine)

Counted by splitting on white space. All 34 rows equal the table printed by `paths_checks.py`: 4,949; 5,558; 6,785; 8,599; 4,442; 9,797; 8,973; 4,736; 9,288; 8,247; 7,945; 3,912; 9,619; 10,819; 7,388; 10,269; 7,394; 12,097; 5,072; 11,391; 10,666; 12,764; 11,706; 7,154; 10,364; 6,331; 13,964; 10,533; 11,809; 7,108; 10,758; 11,132; 10,406; 11,778.

Declared over, confirmed: the short version in Spanish (385 over), the same with the scripts (394), a Harv lesson named and not named (219 each), finish later in Spanish (97).

Single files: year plan `SKILL.md` 2,430; `check-in.md` 2,012; `finish-later.md` 422; `event-pass.md` 2,519; `event-pass-es.md` 1,836; `event-scripts.md` 609; `year-plan.md` 5,254; `year-plan-es.md` 1,670; `check-in-es.md` 630; Brian Tracy `SKILL.md` 3,500; Jack Canfield `SKILL.md` 3,258; Harv Eker `SKILL.md` 4,962; `harv-rules.md` 2,432; `workflows.md` 1,200; `habit-visit.md` 2,426.

## Untrue lines in the docs

- `README.md` line 9, `docs/ARCHITECTURE.md` line 3, `docs/DEVELOPER-GUIDE.md` line 3, `docs/EVENT-NOTE.md` line 3: "fix round 8, the commit after `72311e0`". The state is fix round 9.
- `docs/SETUP.md` line 66: the "real output" of `version` is shown as 1.3. It prints 1.4.
- `docs/ARCHITECTURE.md` line 132: "The current version is 1.3." It is 1.4.
- `references/habit-visit.md` line 20 (a product file): the pointer to "Each daily visit" in `harv-rules.md` (M6).

Checked and true: `docs/API.md` (version 1.4, the log `page-json` with no name option, the `LOOK sheets` sentence, the practices, the answer-file examples); the byte sizes in `DEVELOPER-GUIDE.md`, `FUTURE.md` and `SOP.md` (`run_tests.py` 99,889, `mentor_text.py` 97,742, `show_page.py` 280,423); 768 checks; 57 skill folders; the 13 examples record scripts 1.4.

## Suite time

One timed run of `tests/mentors/run_tests.py`: 5 minutes 38 seconds, 768 of 768, on the shared machine while the other regression run and one of my own probes were going. The amended goal is four minutes. PROGRESS.md reports 3 minutes 50 seconds to 5 minutes 19 seconds in four runs and says so plainly. Not timed on a quiet machine. Low, declared.

## Not tested, and the exact blocker

- No live AI model followed the instruction files, and no real member used them. Blocker: synthetic only, no network. Every result here is of scripts and of words in files.
- Paper printing. Sheet counts are Chromium PDFs at Letter and A4, not a printer.
- Spanish read by a native speaker. Not available.
- The live connector and the live guide page. Blocker: no network; the finder was run from the files of the frozen copy.
- `bash build-skills.sh dist`. Not run: it writes into the copy, and the copy must stay untouched.
- The other products' suites (connector, commandday and the rest). Not run: another long regression run was using the machine and the brief allowed two heavy suites at once.
- A quiet-machine suite time. Blocker: the shared machine.

## Where the evidence is

Scratch folder `qa11` in the session's scratchpad: `drv.py` and `lg.py` (drivers); `l1.py` to `l4.py` (log pages); `g2.py`, `g4.py`, `g5.py`, `g6.py`, `m1.py`, `m2.py`, `n1.py`, `n2.py` (run-page gate, with `.out` files); `d1.py`, `d2.py`, `d3.py`, `dates.json` (dates); `p1.py`, `sheets.js`, `p1-rows.json`, `pages-p1.json`, `pages-base.json` (print); `needs.json`, `needs-hard2.json`, `finder-connector.json`, `finder-guide.json`, `finder_sum.out`, `finder-oldnew.json` (finder); `r1.py` to `r6.py`, `j2.py`, `l5.py`, `i1.py`, `i3.py` (names, money, tally, jars, counting, import); `run_tests.out`, `paths.log`, `finder_rules.log`, `studio.log`, `sync.log` (suites).
