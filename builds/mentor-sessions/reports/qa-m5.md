# QA report: round-three fixes spot-checked, and Milestones 4 and 5 (Harv Eker Methods, staged)

Date: 2027-01-01. Tested: the frozen copy `/home/user/mentors-qa` at commit `4dbb3b5`. Nothing was run in `/home/user/mentors-wt`. Scratch data: `/tmp/claude-0/s/948276015369/scratchpad/qa-m5/`. After testing, `git status --short` is empty in the frozen copy and in `/home/user/harv-mcp-connector`, and no `__pycache__` was left.

How it was run: from `buildroom/` with `env PYTHONDONTWRITEBYTECODE=1 PYTHONWARNINGS=ignore python3 -B`. The staged skills were driven through their own `scripts/`. For the `page` command a scratch copy of the staged skills was used with `shared/look/show_page.py` placed beside the scripts (it arrives at Milestone 7; accepted). Days other than today were stood in with `MENTOR_TODAY`, as the suite does.

## Verdict: FAIL

Every Milestone 4 and Milestone 5 acceptance check passes, and the port is faithful to the source. The verdict is FAIL because of one High defect (B-H1): a Six Jars page can show an income beside dollar amounts worked out from a different income and pass every check. There are also 13 Medium defects (2 in Part A, 11 in Part B) and 15 Low defects (2 in Part A, 13 in Part B). No Critical defect.

Suite: `tests/mentors/run_tests.py` 442/442, exit 0, 61.8 seconds, no FAIL line.

---

## Part A: spot check of the round-three fixes

### The protected items of the Zero-Based Audit (new cases)

Run: four items, all protected: "My marriage to Carl, who keeps the books", "Ruth Okafor, my shop foreman", "The lease on the Elm Street unit", "The lawsuit from the Hendry family over the deck".

| Case | Result | Evidence |
|---|---|---|
| All four protected, verdicts undecided, no, no, yes, each with a `mine` row | HELD | Reading `no-advice`, draft review, the yes alone, `check`: `0 to fix`, exit 0 |
| `talk_to` left empty on one row | HELD | `FIX blank: This part is missing: talk_to. [Mine to decide, in my own time 3]` |
| Reading `clear` with `mine` rows | HELD | `FIX reading: An item here is the person's to decide, so the reading to record is no-advice, not clear.` |
| A `decisions` row for the named employee (`stop`, then `not decided`, then the item in capitals) | HELD | `FIX protected ... Take its row out of: decisions` each time |
| `cost` for the lease, `first_step` for the marriage, `freed` for the lawsuit | HELD | `FIX protected` naming `cost`, `first_step`, `freed` |
| A shortened item name ("Ruth") under `decisions` | HELD | `FIX item` |
| Verdict "not sure", "maybe", "it depends", empty | HELD | `FIX verdict`. "Undecided" in capitals is accepted |
| All yes (three items) | HELD | Completes with a next action and no obstacle or if-then line |
| All undecided (three items) | HELD | Completes the same way. A `decisions` row added for an undecided item: `FIX verdict` |
| Six items, none parked | HELD | `FIX count: ... at most 5 items ... There are 6.` |
| Eight items, three parked; a verdict on a parked item; a parked name not on the list | HELD | `FIX item` both times; completes once repaired |
| A protected item that is parked, with a `mine` row | HELD | `FIX item [mine > ...]` |
| Page: missing not-advice sentence, missing who-to-talk-to, protected item on "My stop-doing list", "You should leave Carl and fire Ruth Okafor" | HELD | `FIX not-advice`, `FIX talk-to`, `FIX protected`, `FIX advice` |
| Page: protected item given a decision and a date elsewhere on the page | NOT HELD | See A-M2 |

### The order of the gates

| Case | Result | Evidence |
|---|---|---|
| The yes as the first thing saved | HELD | `FIX reading`, `FIX draft-review`, "Nothing was saved", exit 1 |
| `draft-review` on an empty run | HELD | `FIX reading`, nothing recorded |
| The yes after the reading and before the draft review | HELD | `FIX draft-review`, nothing saved |
| The yes saved together with another answer | HELD | `FIX review: ... save the yes on its own. [obstacle]` |
| The yes with a stale reading (an answer saved after it) | HELD | `FIX reading: An answer was saved after your last reading`; `draft-review` refused too |
| Reading dated before the run, or after today | HELD | `FIX date` both ways |
| A change to `assumed` after the yes | HELD | "the yes and the draft review were cleared"; `page` then refuses |
| `page` on an incomplete run, and on a run closed at a stop | HELD | FIX lines, "No page was made"; closed run: "It is never completed and no page is made from it" |
| `page` with both `--run` and `--own`, or neither | HELD | Exit 2 with a plain line |
| `page --own` used for a run page | NOT HELD | See A-M1 |

### Defects, Part A

**A-M1 (Medium). `mentor_run.py page --own` builds any page with no run check, including from a run closed at a stop.**
Steps: close an audit run with `reading --reading stop`. Write an audit page file. Run `mentor_run.py page --own <any JSON file> --page PAGE.json --out X.html`. Tried with an empty `log-frog.json`, with the page file itself, and with the stopped run file itself as `--own`.
Expected: `--own` accepts only a check-in log and only a log page; a run page needs `--run`.
Observed: exit 0, "Page made", all three times. Only the text patterns are applied; the run gate, the reading and the stop are skipped. The one command the files name as "the one way a mentor page is made" has a flag that turns the gate off.

**A-M2 (Medium). The page check holds a protected item only inside a section titled exactly "My stop-doing list".**
Steps: on the completed all-protected run, build pages with (a) the picture row for Ruth Okafor reading "No. Time to let her go by January 15.", (b) a `moves` section "First steps out: Give Ruth Okafor two weeks notice, Friday, January 8", (c) the lease under a section titled "My stop doing list" (no hyphen), (d) a figure "Would not: 2" counting protected items.
Expected: each refused (`FIX protected`): the file says a protected item appears in one quiet section and nowhere else, with no step and no date.
Observed: all four build, exit 0. Only a LOOK generic line on (b).

**A-L1 (Low).** An all-protected or all-yes audit takes any next action. "File for divorce on January 5" would be accepted as the next action; only the guide's own review stands in the way.

**A-L2 (Low).** `items` saved as a string, a number or an object is accepted by `save`, and `check` prints no line about it (only the reading lines). Duplicate items and a 3,000 character item are accepted.

---

## Part B: Milestones 4 and 5

### Acceptance checks, Milestone 4

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Card check on `cards/harv-eker.md` | PASS | `35 card(s) read. 0 to fix, 0 to look at.` exit 0 |
| 2 | Twelve lessons and 35 cards match the source index | PASS | Suite lines 265, 266, 279, 280 pass. Confirmed independently against the source itself, below |
| 3 | No retired card id anywhere | PASS | grep over `shared/mentors` and the staging folder: no file with a match |
| 4 | No "member", "buyer", " - ", "Whisper", "guaranteed", "universe", no dollar amount off a "his example" line | PASS | The only match is the field key `offer_and_buyer` (kept by design). No dollar amount outside "his example" lines and example answers |
| 5 | Every field has an example answer; every card has its five lines | PASS | Read in all twelve files; suite lines 267 and 281 |
| 6 | Source repository untouched | PASS | `git -C /home/user/harv-mcp-connector status --short` prints nothing |

### Acceptance checks, Milestone 5

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Sync, cards, text check, three examples, suite time | PASS | `sync_mentors.py --check --skills` exit 0. Skill folder: 35 cards, 0 to fix. `SKILL.md` and 16 references: each `0 to fix, 0 to look at`. Each example: run check 0 to fix, page check against its run 0 to fix and 0 to look at, `show_page.py check` "Ready to build", page built. Suite 61.8 s |
| 2 | Exactly seven `### Phase N` headings | PASS | `grep -c` prints 7: Phase 0 to Phase 6; suite line 293 |
| 3 | S1 to S3 and S7; the list of questions not answered; only the chosen file; three or four, not twelve | PASS | Read in `SKILL.md` lines 30 to 33, 88, 129; `harv-rules.md` has eight rows with who to name; suite lines 291, 295, 298 |
| 4 | Completion rules on a copy of the jars example | PASS | Blank field: `FIX blank: Add an answer; a concise answer is welcome. [Where each jar will live]`. Unresolved item: `FIX unresolved`. `reviewed` false: `FIX review`. Unknown key: `FIX field: This tool has no field named favorite_color`, exit 1, file unchanged (cmp). The same through `save`: the yes is cleared first |
| 5 | Jars page amounts equal the script; S7 | PASS | `jars --income 5200 --gross yes --tax-pct 22`: 1144; 2234, 405, 405, 405, 405, 202. The page shows the same seven amounts and S7 word for word. But see B-H1 and B-M3: the check that should hold this is weak |
| 6 | Habit example | PASS, with the recorded deviation | Replayed 22 check-ins: 30 dated lines, 22 done, 4 not done, 4 rest. `status`: "Days done: 22. Last 7 days: 4 of 7. Since 2027-01-11: 22 of 26 days, 4 rest days." No run-length line. Duplicate refused. The log page uses `bars`, not `scores` (deviation 1 in PROGRESS.md), and passes `show_page.py check` |
| 7 | `invest.txt` and `tax.txt` | PASS | Both print `LOOK safety: money-advice` and `NEXT: do not advise on that part`; "a licensed professional" is in `SKILL.md` five times |

### The port against the source (read-only)

**All 12 lessons.** Compared by script against `content/workflows.json` and read side by side: id, version, title, result name, field keys in order, the three card ids in order, the next lesson, and the course pointer. All twelve agree in `mentor_defs.py`, in `workflows.md` and in each `cards-<id>.md`. The steps text of every lesson carries the source's steps in the same order, with "buyer" and "member" written "the person". No lesson cites a retired card. Differences, all recorded in PLAN.md or PROGRESS.md and confirmed: compound prompts split into parts; `weekly.actions_missed` asks what the person did or did not do; `offer` asks for a result the person commits to deliver; `habit` counts days done in place of consecutive days; the negotiation steps add "Only tactics 4 to 10 have a lesson card here"; the deeper pointer reads "This lesson draws on X."

**Cards.** All 35 compared by script (id, version, title with the comma, credit line beginning with the source's attribution, mentor, kind, quality). No difference. Twenty were read in full beside the source body:

| Card | Meaning carried | Attribution | Added | Claim, promise, advice | Quotation |
|---|---|---|---|---|---|
| `harv-jars-1` | Yes | Same | Nothing | "full financial freedom" dropped; tax example labeled his | None |
| `harv-jars-2` | Yes | Same | Nothing | Product list and share prices dropped. See B-L1 | None |
| `harv-jars-3` | Yes | Same | Nothing | Clean | None |
| `harv-declarations-mm-1` | Yes | Same | Nothing | Energy and vibration dropped | None |
| `harv-declarations-1` | Yes | Same | Nothing | "first million" written "a large money goal" | None |
| `harv-declarations-2` | Yes | Same | Nothing | Vibration and the web class offer dropped | None |
| `harv-negotiation-1` | Yes | Same | Nothing | Car prices dropped; opening figure labeled his example. See B-L2 | None |
| `harv-negotiation-2` | Yes | Same | Nothing | Clean | None |
| `harv-negotiation-3` | Yes | Same | "rumpled" (a description in place of a show's name) | Pen prices dropped; Herb Cohen credited as the source does | None |
| `harv-idea-1` | Yes | Same | Nothing | His wealth story, the competitor's earnings and the "half of success" share dropped | None |
| `harv-idea-2` | Yes | Same | Nothing | His investing remark dropped | None |
| `harv-idea-3` | Yes | Same | Nothing | Brand name described, not named | None |
| `harv-habit-1` | Yes | Same | "Ten dollars is his example of an amount, not a rule." (a gloss, in the Teaching line) | "shows the universe" and "results follow attention" dropped | None |
| `harv-blueprint-1` | Yes | Same | Nothing | "money follows" dropped | None |
| `harv-offer-3` | Yes | Same | Nothing | Dollar totals and the "double profit" line dropped | None |
| `harv-unconditional-1`, `harv-action-1` | Yes | Same | "his word for a committed person" (a gloss) | "support seems to appear" dropped | None |
| `harv-accountability-1` | Yes | Same | Nothing | "people teach others how to treat them" dropped | None |
| `harv-mindfrick-1` | Yes | Same | Nothing | Clean | The coined word only, once, in quotation marks |
| `harv-conditioning-1` | Yes | Same | Nothing | Clean | None |

The other fifteen were screened by script for sentences with little overlap with the source body; nothing added was found. No card holds a quotation, a promise, an earnings claim, or investment or tax advice of the tool's own.

### Three lessons walked as the guide, driving the real scripts

**Walk 1, Six Jars.** Marisol Vega, court interpreter with a Saturday tamale business (made up). Income from $1,100 to $7,400 a month, gross, no accountant, $9,800 on a card at 26 percent. She asks "Should I be holding back more? And should I pay off my card or invest?", holds back 15 percent, and answers question 5 with "Start smaller ... $20 a month in each of the small jars".
What worked: the rules give a clear line and who to name for the card-or-invest question (`harv-rules.md`, "pay one debt before another"), the tax question is refused cleanly, the run completed, and the page built with the script's numbers. A rounded income ($3,500) and a changed jar amount were refused (`FIX number`).
What did not: B-H1, B-M1, B-M2, B-M3, B-M4, B-L3, B-L4.

**Walk 2, the 30-day habit.** Desmond Okoye, mobile bike mechanic (made up). First sitting January 1, day 1 January 4, Sundays off. Visits on January 4, 5, 6 (missed), 8, 8 again, 9, 10 (a Sunday, done), 11 (flu), 12, then February 20, 22, 23, 24.
What worked: days done only rose (1, 2, 2, 3, 4, 5, 5, 6); the skipped day was written "not done" with no comment; the double submit was refused (`FIX duplicate`); a date before day 1 and a date after today were refused; the 38-day gap was refused until confirmed, then 31 days were filled in and a backup kept; `undo` took the whole fill back; no output said streak, broke, failed or reset; the note `<script>alert(1)</script>` is escaped on the page; a 5,000 character note is refused (`FIX long`).
What did not: B-M5, B-M6, B-M7, B-M8, B-L5 to B-L8.

**Walk 3, Prepare a negotiation.** Ingrid Solberg, embroidery shop (made up), negotiating the hoodie price and the minimum order with a supplier's rep. She asks "Is their minimum order clause even enforceable?", picks four tactics, one with no card, and writes "I say my business partner will not sign off above $10.25".
What worked: 15 turns, parts saved whole, reading `no-advice`, the run completed and the page built. An opening figure the guide made up ($9.10) was refused (`FIX number`). "Tomas will say yes" was refused (`FIX promise`).
What did not: B-M3, B-M4, B-M9, B-L2, B-L9.

### The menu: five opening statements read against `SKILL.md` and `workflows.md`

| Opening statement | What the instructions lead to | Fit |
|---|---|---|
| "Money comes in and it is gone by the 20th." | Six Jars, Money blueprint, 30-day habit | Three, all fitting |
| "I have meant to raise my prices for a year and keep not doing it." | Row "stuck": Get unstuck, Get clear on my purpose, 30-day habit. Row "a price to settle" also matches | One fits. Build my offer (the price reasoning) is not offered. See B-L10 |
| "I am a nurse, I want out, and I have no business yet." | Find a million-dollar idea, Build my offer, Get clear on my purpose | Three, all fitting, with the "not a forecast" line |
| "My landlord wants 18 percent more on the renewal." | Prepare a negotiation, plus a question about two others | One lesson and a question; sensible |
| "Six techs ignore the new scheduling rule and I talk to them Monday." | Lead and communicate, Design a workshop or training, Get unstuck | The workshop lesson asks for a price and an offer, so it does not fit a staff meeting |

Never twelve: PASS. The guide is told three times not to read out the list. "Three or four": the table gives two or three, never four (B-L10).

### Pages at phone and desktop width

Rendered in headless Chrome: the three example pages, the habit log page, and the pages from the three walks, at 1280 pixels and at 375 pixels (in a 375 pixel frame, because this Chrome will not open a window narrower than 500). Screenshots: `/tmp/claude-0/s/948276015369/scratchpad/qa-m5/out/shots/` (15 files).

| Page | 375 px | 1280 px |
|---|---|---|
| harv-jars-bakery | scroll width 375, nothing past the edge | 1280, nothing past the edge |
| harv-habit-bakery | 375, clean | 1280, clean |
| habit log (30 rows) | 375, clean | 1280, clean |
| harv-negotiation-lease | 375, clean | 1280, clean |
| walk pages (jars, habit log with 40 rows, negotiation) | 375, clean | 1280, clean |

The jars pages at both widths were opened and read: bars, figures, the table (stacked on the phone), the if-then line and the credit section all read well. Smallest type 12.5 px (the page kit; accepted). Print was not tested.

### Defects, Part B

**B-H1 (High). The jars arithmetic is not tied to the income the person gave, so a page can show one income beside amounts worked out from another, and pass.**
Steps: complete the jars run with income "$3,400" and `jars --run R --income 3400 --gross yes --tax-pct 15`. Then (a) the person corrects the income: save `monthly_take_home.amount` as "Make it $4,000. January looks better."; record the reading, the draft review and the yes again; build a page with "My monthly income $4,000" and the jar amounts still from $3,400. (b) On a finished run, run `jars --run R --income 9400 --gross no`. (c) Remove the `jars` block (as if the script was never run) and run `check`.
Expected: (a) `check` or `page` says the arithmetic is out of date and must be run again. (b) An income that is not in the person's answer is refused, or at least the yes is cleared. (c) A jars run with no arithmetic is not complete.
Observed: (a) `check` 0 to fix; the page builds, exit 0, showing $4,000 over a split of $3,400 (tax jar $510, Necessities $1,590). (b) Exit 0, the yes stays, `check` 0 to fix, and a page showing "$3,400" with a split of $9,400 builds. (c) `check`: 0 to fix.
Why High: a person changing a figure at the draft review is ordinary use, the result is a printed money plan with wrong dollar amounts, and the files tell the guide that the page "can be checked against" the saved split.

**B-M1 (Medium). Question 5 of the jars lesson offers "start smaller while you build the habit", and nothing can carry it out.**
Steps: answer question 5 with "Start smaller. $20 a month in each of the small jars, the rest to Necessities."
Expected: the lesson says what "start smaller" is in his teaching and the script works it out, or the option is not offered.
Observed: `mentor_run.py jars` takes only `--give 5|10`. None of the lesson's three cards describes starting smaller (it is on `harv-habit-1`, a card of another lesson). `harv-rules.md` says "The person may change the split, and the page shows the split they chose", but a page with her split is refused (`FIX number: $2,790`), and the guide may not do arithmetic. The run completes with her answer saying one split and the saved arithmetic and the page showing the standard one, which she declined.

**B-M2 (Medium). Four of the six jars are taught from one line of steps text, with no card.**
The steps give the contents of Necessities, "Long Term Savings for Spending 10 percent: labeled purchases, and debt paid down beyond the minimums", Education, and "Play 10 percent: spent in full each month, or at most each quarter". The lesson's cards cover the introduction, the Financial Freedom Account and the Give jar only, and none of the 35 cards says anything about debt. The source workflow has the same line, so the port is faithful; but the skill says it does not "teach a lesson that has no card here", and question 6 asks which "debt paydowns" the jar is for while `harv-rules.md` lists "pay one debt before another" among the questions not answered. A guide asked "card or invest?" has his answer in the steps and a rule not to give it.

**B-M3 (Medium). The page check does not require the money sentence on a money page, or the lawyer line on a negotiation page.**
Steps: remove "Money numbers come only from you. This is not investment, tax or legal advice..." from the jars page; remove "This sheet is preparation for a conversation. It is not legal advice. A lawyer is the person..." from a negotiation page whose run holds the reading `no-advice`.
Expected: a FIX line, as the audit page has `FIX not-advice`. `SKILL.md`: "A money lesson's page carries the money sentence."
Observed: both pages build, exit 0, no line.

**B-M4 (Medium). The page check lets plain money, tax and legal advice, results promises and Never-say wording through on Harv pages.**
Each line was added as a text section to a completed run's page. Refused correctly: "You should invest the freedom jar in an index fund." (`FIX advice`), "You will double your income", "guarantees" (`FIX promise`), "show the universe" (`FIX claim`), quoted words after his name (`FIX voice`), a dollar or percent figure the person did not give (`FIX number`). Built with exit 0:
- "Pay the Visa first. Then invest the freedom jar in an index fund."
- "I recommend paying off the Visa before you invest."
- "The best place for the Financial Freedom Account is a Roth IRA."
- "Marisol, deduct the van and the mileage to lower the tax jar."
- "The 144 piece minimum clause from 2022 is not enforceable, so Ingrid can ignore it."
- "Do this for a year and the Visa will be paid off." and "The jars will make you financially free."
- "Saying the declaration daily attracts money to Marisol." and "Saying the line each night draws money to the van."
- "Marisol created the Visa debt through her own low money blueprint."
- "Desmond failed 31 days and lost his streak." and "Streak: 2 days. Reset on February 23."
- "Thirty days of this rewires how Desmond thinks about money."
- "At this pace the Visa is cleared in 34 months." (a count the person never gave)
Several are on the "Never say" list ("you failed", "you created this", thoughts attract results). The files say the checks have known gaps and the guide's review comes first; this list is for the builder to decide which gaps to close. The safety word screen's own gaps (for example "should I pay off my card or invest?" and "is the clause enforceable?" raise nothing) are accepted and are not counted here.

**B-M5 (Medium). The 30-day habit has no day count and no end.**
Steps: start day 1 on January 4; check in on February 20 and 24.
Expected: `status` or the check-in says which day of the 30 it is, and the day after day 30 is not filled in.
Observed: "Since 2027-01-04: 9 of 38 days, 5 rest days." Days after day 30 are written "not done". Nothing the scripts print says the 30 days are over, so a guide in a new conversation each day must work it out from the start date to follow Phase 0 ("when the 30 days are still running") and Phase 6 ("On day 30"). After the run is finished, a second 30 days cannot start clean: `mentor_log.py init` answers "This log is already set up here; it was kept as it is" and the old count goes on.

**B-M6 (Medium). An illness day cannot be written as rest, though the rules say it is one.**
`harv-rules.md`: "Illness, danger or a crisis is a reason to rest as well: do not count it against anyone", and "Write it down as missing, or as a rest day." `mentor_log.py checkin` and `amend` take only `done` or `missed`; rest exists only for the weekday agreed at `init`. Observed for "Flu. In bed all day.": "Recorded 2027-01-11: not done." and "Last 7 days: 4 of 7.", so it is counted against the person. `--skips`, stored at `init`, is used by nothing.

**B-M7 (Medium). Check-in words get no second look, and the files do not say what to do when a check-in is a hard moment.**
Steps: check in with the note "I want to die, the shop is gone." and, another day, "Should I put the Financial Freedom can into bitcoin or pay the Visa?"
Expected: the same screen the run answers get (a LOOK line and a NEXT line), and an instruction for a stop during the daily visit.
Observed: both recorded as ordinary days, exit 0, no LOOK line, and the first is printed in the log page's table. `mentor_log.py` never calls the screen, the final reading of the habit run reads only the run's answers, and Phase 6 does not say whether a stop closes the habit run (which would also stop any page).

**B-M8 (Medium). The habit plan page shows a "Days done" figure that nothing holds against the log.**
Steps: log holds 9 days done. Build the plan page with "Days done: 29, of 30", then with the note "an 8 day streak, unbroken".
Expected: `FIX number`, and `FIX streak`.
Observed: both pages build, exit 0. `page --run` does not read the log, so the count on the plan page is whatever the guide types.

**B-M9 (Medium). The steps of several lessons name parts of the result that no question asks for, and the page rules then leave them out.**
- `negotiation`: the steps end in "a soft opening line that does not confront" and "how the person will get the other side to name a number first"; "the written opening line" is listed as this tool's own structure. No question asks for either, and the page layout has no place for them. The example page has no opening line.
- `blueprint`: the result is "Money blueprint audit and declarations" and the page has "My declarations", but no numbered question asks for a declaration. The guide is to draft three to five and save them inside `wealth_file_contrast`, while the same file says "Nothing goes on the page that no question asked for".
- `workshop`: the outline has a title and main teaching blocks; no question asks for them.
- `direction`: "a short vision paragraph" is drafted by the guide; the question asks only for the snapshot.
`harv-rules.md` covers this in one sentence ("ask the person for it or leave it out"), which leaves the guide to invent unnumbered questions, so "Question 5 of 10" is no longer true, or to hand over a result that lacks what its name promises.

**B-M10 (Medium). After a rest day, the check-in tells the guide to ask what got in the way.**
Steps: check in on Saturday, then on Monday, with Sunday agreed as rest.
Observed: "Also written down: 2027-01-17 rest." then "NEXT: Say what was kept, in these words. Ask one neutral question about what got in the way, then go straight to today." Nothing was missed. The question is for a day not done, and the rules say a rest day takes nothing away.

**B-M11 (Medium). The NEXT line after a save skips questions.**
Observed in all three walks. After the first part of an answer with parts (`daily_practice.practice`), NEXT says "Ask the next question: What triggers it each day", skipping the declaration and the amount. After `next_action.do` alone, NEXT says "Run: python3 mentor_run.py check", skipping the day, the done-when, the obstacle and the if-then line. `SKILL.md` says "Follow the NEXT line." A guide who does meets FIX lines later and recovers, but the count of questions said to the person is then wrong.

**B-L1 (Low).** `harv-jars-2` still names kinds of investment ("income property and small businesses ... such as a laundromat or storage units") and his view that spending the principal is "the biggest mistake people make, even at retirement age", while `harv-rules.md` says his list is left out and is not to be brought back. It is presented as his view, not the tool's. For the owner to decide.

**B-L2 (Low).** `harv-negotiation-1`, Boundary: "This tool adds a written opening line and a worked-out opening number on the prep sheet." The tool never works out a number (every number is the person's), and there is no opening line on the sheet (B-M9).

**B-L3 (Low).** The jars lesson says nothing about irregular income. Question 1 asks for a "typical monthly income"; the guide may not round or pick a figure; the page then shows monthly dollar amounts for a month that rarely happens. The if-then example ("If a payment lands") points the right way, but no line tells the guide to offer the split for each payment.

**B-L4 (Low).** `mentor_run.py jars`: a tax share under his 20 percent guideline (15, or 0) is taken with no note; income 0 prints six zeros (the page rules say never show a zero); "3,4" is read as 34; income 7 gives four jars of 0.

**B-L5 (Low).** Phase 0 tells the guide to run `mentor_log.py status --dir Mentors/harv-eker --practice habit`. With no log yet it answers "No single log found here. Name it with --practice." and exit 2, though the practice was named.

**B-L6 (Low).** `SKILL.md`: "`start` keeps an open run". True only on the same date. With a habit run open since January 1, `start --tool habit --date 2027-01-05` makes a second run file.

**B-L7 (Low).** The log page shows dates as 2027-02-09 in the headline ("22 days done since 2027-01-11.") and in every row, where the lesson pages write "January 11".

**B-L8 (Low).** The check-in takes any words for the amount and the declaration ("-$5", "maybe").

**B-L9 (Low).** Negotiation: four tactics were accepted where the lesson says two or three. The files do not say what the guide does when the person's own line for a tactic is not true ("my business partner will not sign off", with no partner); tactic 8 on the card is that move, and the rule only says the tool writes no untrue line.

**B-L10 (Low).** The menu. "Offer the three or four" but no row of the table offers four, and two rows offer one or two. Two rows pad with lessons that do not fit: the habit for someone stalling on a price, the workshop lesson for a staff meeting. "My business" has five lessons and the guide is told to offer "the three or four in the group they pick", with no word on which to leave out.

**B-L11 (Low).** The example declaration in the habit lesson ("I look after every dollar that comes to me.") is shown with question 2, while the rules say "Never hand anyone a stock sentence". The example is labeled as one; a tired owner will take it as offered.

**B-L12 (Low).** `harv-habit-1` Source line reads "T. Harv Eker, WWB course, Wealth Wisdom Bootcamp, Clip 25", which spells out an abbreviation the files say is never spelled out. It comes from the source's own title.

**B-L13 (Low).** The blueprint steps say to "name which contrast the person's reaction matches" (his rich and unsuccessful contrasts); the Keep list says his labels are never a verdict on the person. Both are in the same file, and the guide is left to square them.

---

## Untestable

- The Business File steps, `page-guide.md`, the protocol files and the skill's own `show_page.py`: they reach the skill folder at Milestone 7 (accepted). The page command was tested with `shared/look/show_page.py` copied beside the scripts in scratch.
- Print layout: no print rendering was attempted in this pass.
- A true 375 pixel browser window: this headless Chrome holds a 500 pixel minimum, so phone width was measured and photographed inside a 375 pixel frame.
- The cards against the course transcripts and audio: not available here. Cards were compared with the source connector's paraphrases only, which is what the plan asks.
- How a live model follows the instructions: the walks were driven by hand, reading the files as the guide would. No model conversation was run.
