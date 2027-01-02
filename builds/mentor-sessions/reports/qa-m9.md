# QA report m9: independent re-test of fix round 7 (commit 72311e0)

Tested: a frozen copy of the worktree (detached at 72311e0), product in `buildroom/`. Clock: Friday, January 1, 2027. All data is made up (Tallgrass Lawn Care, Harlow & Finch Upholstery, Panadería Los Girasoles and the project's own examples). Nothing was installed, downloaded, pushed or changed in git. Every run wrote only into the tester's scratch folder, outside the repository. `git status` of the frozen copy is clean after the test and no `__pycache__` was left in it.

I am QA. I report what I saw. I fixed nothing.

## Verdict: FAIL

Reasons:

1. One High defect (D1): lines a person wrote still reach a printed page with no recorded judgment by the guide, in all four tools.
2. One acceptance check of this job fails (D2): a yes is accepted, the check says "0 to fix", and the page is then refused.
3. Five Medium defects (D3 to D7): plain words, words of distress that show a tool, the full plan on three sheets, six silent date misreads, and a word-count row that understates what is read.

What held up: all three suites pass, the gate refuses every dropped line and every yes, the jars arithmetic, the check-in counting rules, the import, the short page on one sheet, and injected text staying text.

## Counts

| What | Result |
|---|---|
| `tests/mentors/run_tests.py` | 691 of 691, exit 0 |
| `tests/connector/run_tests.py` | 619 of 619, exit 0 |
| `shared/mentors/sync_mentors.py --check` | exit 0 |
| `tests/mentors/paths_checks.py` | exit 0, table equals PROGRESS.md |
| qa-m8 defects re-tested (P1 to P6, L1 to L14) | 20: fixed 13, partly fixed 5, not fixed 2 |
| Gate lines dropped one at a time | 94 of 94 refused |
| Jars | 90 runs (30 incomes, 3 settings): 90 right |
| New date forms | 111 tried, 6 read wrongly with no question |
| Pages measured in Chromium | 20 pages, 4 widths, print, Letter and A4 |
| New mentor needs, right tool first | connector 26 of 60, guide page 27 of 60 (English page), 34 of 60 (Spanish page) |
| New needs for other tools | 64: a mentor tool came first for 0 |
| Hard sentences that show some tool | connector 9 of 24, guide page 10 of 24 (English), 11 of 24 (Spanish) |
| Defects this round | 1 High, 6 Medium, 14 Low |

## 1. Suites and sync

Run from a full `git archive` copy in scratch, at most one suite at a time.

- `PYTHONWARNINGS=ignore python3 -B tests/mentors/run_tests.py`: 691 passed, 0 failed, exit 0.
- `PYTHONWARNINGS=ignore python3 -B tests/connector/run_tests.py`: 619 passed, 0 failed, exit 0. (A first run from a copy of `buildroom/` alone failed on a missing `.dockerignore`. That was my copy, not the product.)
- `python3 shared/mentors/sync_mentors.py --check`: exit 0.
- The Studio suite was not run, as the brief said.

## 2. The qa-m8 defects, one by one

| Id | Status | Evidence |
|---|---|---|
| P1 gate holes | Partly fixed | The gate now covers every answer field and every check-in. Four kinds of line still reach a page unjudged. See 2a and D1. |
| P2 mine row sharing a date with the goal | Fixed | 5 cases: 3 with no FIX, 2 with a FIX at the save that a recorded "no, because" clears. All five pages were made with the goal and the mine row. A mine row repeated word for word as a plan line is refused at the review. |
| P3 plain words | Not fixed | New list: 26 of 60 right first in the connector. See section 6 and D3. |
| P4 word counts | Partly fixed | No file sends the guide to `mentor-rules.md` before question 1 any more. One row still understates. See section 5 and D7. |
| P5 full plan on three sheets | Partly fixed | The project's two full examples print on 2 sheets. A fuller plan prints on 3. See section 4 and D5. |
| P6 days read wrongly | Fixed for every case listed in qa-m8 | Each is now read right or asked about. Six new forms are misread. See section 3d and D6. |
| L1 jars forgotten | Fixed | The yes is held with `FIX jars`, `jars` runs without retyping, and it clears the draft review. |
| L2 date forms refused | Fixed | All the listed forms are read or asked about. |
| L3 shapes | Fixed | A string for a list, a dict for a line, a string for `skipped`, fifty wins, numbers in a list: each is `FIX shape`, nothing saved. 4,000 character limit holds. |
| L4 stop goals | Fixed | The four listed, and "never again" and "quit", get `FIX stop-goal`. One new wording passes: "I will have no more late invoices by June 30, 2027" (Low, D19). |
| L5 log page over the plan page | Fixed | `FIX out: page-plan-2027.json is already there and is not a check-in log's page file`. The run file is refused too. |
| L6 if-then with a line break | Not fixed, and it moved | The save is now accepted, with the review, the yes, the check and `page-json`. Then `page` prints `FIX if-then: Add the if-then line in the person's own words`. See D2. |
| L7 plain-chat sentence on all four cards | Fixed | All four cards carry it, in English and Spanish. |
| L8 edition wording | Partly fixed | `frog-of-the-day.md` line 26 says "Say nothing about editions", and the example to say at line 91 reads "The first edition of his book Eat That Frog! suggests writing the list the night before." (Low, D14). |
| L9 `MENTOR_TODAY` | Fixed | With `MENTOR_TODAY=2027-06-01` a start dated June 1 is refused against the real clock. |
| L10 `LOOK generic` on a Spanish page with a mine part | Partly fixed | Gone on the short Spanish page. Still printed for the full Spanish page with a mine part (Low, D15). |
| L11 jars figures | Fixed | "€3.000", "4500,50", "7.5k" and two figures are asked about. Cents are rounded and said in one sentence. |
| L12 two wrong firsts | Fixed | "frog logo design" gives Website Design Studio, "reframe my headline" gives no mentor tool. A new one: "design a frog mascot" puts Brian Tracy Methods first (Low, D20). |
| L13 the block | Fixed | The block carries the two qualities and how they are used, in both languages. The days-off question moved to the first check-in. |
| L14 folder outside `Mentors` | Fixed | `plans`, `mentors/year-plan`, `Mentors/year-plan/sub`, `../escape` and an absolute path are all refused and nothing is made. The usage line lists `page-json`. Note: `start --dir Mentors/brian-tracy --tool year-plan` is accepted and makes a year plan in the wrong tool's folder (Low, D21). |

### 2a. P1 in detail: the gate

**What works (exercised, not assumed).**

- `draft-review` with no file, or with one field left out, is a FIX that names the field. Across 8 runs in the four tools I dropped each of 94 gate lines in turn: 94 of 94 refused.
- A "yes", "sí, porque", a bare "no", a reason under three words, a list, null, a number and "maybe" are each refused. "no, porque ..." is accepted.
- A change to any of 12 keys after the review, or after the yes, clears the review and the yes. No page is made until both are done again. That includes `business`, `mine`, `assumed` and `skipped`.
- Check-in and weekly review: with no `protected` answer in the words file nothing is written down. A yes is refused. Ten bad shapes are refused. A next task "File for divorce from Dana" with a yes is refused. With a careless "no, because" it is accepted with `LOOK protected` (the accepted limit: the guide's answer is the gate).
- Import from a pasted block: the yes and the page are refused until a reading and a review are recorded. A protected goal in the block gets a FIX.
- A backstop hit followed by a recorded "no, because" makes the page (write off, move out, cash out, borrow). So a recorded "no, because" does clear a backstop hit.
- Adviser lines: 13 of 15 "talk to my banker, accountant, lawyer, doctor about X" lines pass with no FIX. Two false alarms from the backstop: "cash out the till" (in the project's own Harv habit example) and "Talk to HR counsel before I discipline Marcus". Both clear with a recorded "no, because".
- Skipped fields are not asked for in the review and leave no empty label on the page.

**What does not (D1, High).** Lines the person wrote that reach a printed page with no recorded judgment:

a. **The name at the top, in all four tools.** `business` is in `NOT_JUDGED`. "Divorce Dana and take the $50,000 loan LLC" and "Halve my insulin and sue my landlord Inc" were printed at the top of a My Year Plan page, an Audit page, a Frog page, a Reframe page, an Ask List page and a Jars page. The only signal is a LOOK at the reading in My Year Plan.

b. **Frog of the Day, who a task is handed to.** `sort_ok.handed[].who` and `.by` are not in the review. "Denise, who hands Marcus his written warning" was printed on the Frog page with no question asked.

c. **The hand-written page file in Brian Tracy, Jack Canfield and Harv Eker Methods.** The page accepts lines that are not in the run. I added a new move, "File the divorce papers and serve Dana on Monday, January 4", a new text section, a replaced lede and headline, a foot line, a figure and a section title. They were printed on the Audit, Frog, Ask List, Jars, Negotiation and Habit pages with at most a `LOOK generic`. The Reframe page refused the move, the lede and the headline and took the rest. The My Year Plan page is tight: 13 hand edits, 13 `FIX own`.

d. **Who to talk to, under "Mine to decide".** `mine[].talk_to` takes any words. "My lawyer, who files the divorce papers on Monday January 4 and serves Dana at work" was printed.

The brief says any line reaching a page or a log with no recorded judgment is a High defect. a, b and c are each that.

### 2b. "A yes is never accepted and then the page refused": this check fails (D2)

Each of these passed the save, the draft review, the yes, and `check` ("0 to fix"), and was refused only by `page`:

1. **Ordinary words in the first step, its done-when or the if-then line.** The page-only screens fire on "deduct", "in a row", "SEP IRA", "stocks of mulch", "bonds", "write-off", "Pay the supplier first, before", "streak", "enforceable", "best place for". 10 of 10 tried in the first-step slot were refused at the page with `FIX advice` or `FIX streak`. The message says to fix the page file, which My Year Plan forbids (`FIX own`). The same words in other fields and in the full-plan lists pass.
2. **An `assumed` line in My Year Plan.** The yes and the check are clean. `page` prints `FIX assumed: Show this on the page with the word assumed`. `page-json` never carries the line and a hand edit is `FIX own`, so there is no way through. `year-plan.md` line 189 tells the guide to label what is assumed.
3. **An if-then line with a line break in it** (L6). Refused at the page with `FIX if-then: Add the if-then line`.
4. **The name at the top.** A name of 500 characters, 300 emoji, three spaces, or one holding a NUL or an escape character is accepted at every step and refused at the page (`it is 500 characters; keep it to 90`, `it holds a character that cannot be printed`).

In each case the person has said yes to a plan and is then told it cannot be printed.

## 3. Persona findings PROGRESS.md calls fixed

Spot-checked: 25 of the 31 items I could list from the round 7 entry (the brief asked for two thirds).

### 3a. Warm wording, English and Spanish

| Item | Result |
|---|---|
| One kind sentence first | Present in `SKILL.md`, `mentor-rules.md` and the examples ("That is a heavy thing to carry."). In Spanish the legal-crisis row of `spanish.md` (line 15) and `event-pass-es.md` (line 59) holds only "Esta herramienta no es la ayuda adecuada para esto." with no kind sentence before it (Low, D16). |
| "Yours to decide" in full once, then "That one is yours too." | Present, `SKILL.md` line 46. |
| 988 the only number | Only 988 appears in the year-plan skill and its references. No other phone number found. |
| No cold sorting question | None found in the stop wording. |
| No door-closing close | "Never say another day" is stated twice. `spanish.md` line 33 forbids "otro día". |
| What happens after a stop | Present in English (`SKILL.md` line 42, `mentor-rules.md` line 214). I found no fixed Spanish sentence for the reply after a stop in the short-path Spanish file (Low, D16). |
| Asking before a sensitive sentence is kept | "Do you want that kept on your page in your words, or left off?" present. |
| "Don't write that down" | "honored at any time" present. At a check-in read as a stop the script keeps none of the day's words and removes the words file: seen. |
| "Just tell me what to do" | Present, `mentor-rules.md` line 212. |

The protected sentence in `event-pass-es.md` leaves out "with someone who knows your situation, so I will not plan it". No live model has run these files (accepted limit), so this is wording on paper only.

### 3b. My Year Plan card on the guide page

Both versions named, with "Event mode" and "Plan my year". Times: "about thirteen short answers in 20 to 25 minutes" and "45 minutes to an hour". Phone sentence: "Both versions work in a plain chat on a phone, with no set-up". Same in Spanish. PROGRESS.md notes `skydive.html` and the release row still say "about 20 minutes"; I did not re-test those.

### 3c. Stated message count against the real count

The card and `event-pass.md` say about thirteen messages, twelve with a Business File. The English and the Spanish example transcripts each hold exactly 13 owner turns (name, eleven answers, the yes). They agree.

One wording problem (Low, D17): the closing question is "Here is your plan in words. Is anything wrong, or not how you would say it?" and the answer counted as approval is "Yes." A bare yes to "Is anything wrong?" means the opposite. Same in Spanish: "¿Hay algo mal, o algo que no suene como tú?" with "Sí."

### 3d. Dates

- Every qa-m8 P6 and L2 case is now read right or asked about.
- 111 new forms (40 English steps, 30 Spanish steps, 26 English goals, 15 Spanish goals). 105 read right, asked about, or refused with a clear message.
- 6 read wrongly with no question (D6, Medium): "Monday week", "a week from Monday", "the first Monday of February", "the day after Monday" and "Wednesday after next" are read as January 4 or January 6. Spanish "de mañana en ocho" is read as sábado 2.
- Notes, not defects: "by June" and "para julio" are read as the end of the month. "1/5" in a Spanish run is read as 1 de mayo and said back. "tmrw" is asked about. The `FIX date` text in a Spanish run is in English (the guide is told to say script lines in Spanish).

### 3e. Cents and jars

30 incomes, each with 3 settings, 90 runs. In every run each jar is within one dollar of its share, the jars add up to the amount split, the rounding line is printed and the cents sentence is printed when there were cents. "€3.000", "4500,50", "7.5k", two figures and "$4,999.995" are asked about. "One payment of $1,234.56" gives 1235, and with tax set aside 963 splits as 530, 97, 96, 96, 96, 48 (checked by hand). A Harv jars page without the rounding note is `FIX rounding`. "MXN 40,000" is split as 40000 with no question about the currency (Low, D22).

### 3f. Check-in wording and counting

Run with `mentor_log.py`, practice `year-plan`:

- Before the first done day no count is printed: "The count of days done starts with the next day you do it." No zero is shown anywhere, in the chat lines or on the log page.
- A check-in on the day the plan was made, before the start: "Nothing was due on 2027-01-01 ... Nothing was written down, and nothing counts against the person." NEXT: "Ask nothing about what got in the way."
- A rest day needs a reason. After a sick day the next check-in's NEXT line does not ask what got in the way. After gap days it asks "one neutral question".
- A double submit is `FIX duplicate`. A future day is `FIX date`. `amend` and `undo` work and the count follows.
- A stop at a check-in is written as rest, the words are not kept, and the log page shows "Rest" with no words.
- Spanish log page: every label is in Spanish.
- Note: the chat lines print "Current run: 2 days." after two done days in a row. I did not find a rule against it in `check-in.md`, but the plan page refuses the word "streak" for the same idea.

### 3g. Phone to laptop import, English and Spanish

Both blocks import every answer and the mine row, the language is detected without `--lang`, unknown labels and instruction lines are ignored, and nothing is asked again. Findings:

- Check-in lines in the block (days done so far, last task) are not brought in. The command prints "Not brought in". A person who checked in on the phone loses those days on the laptop (Medium to Low, D8; PROGRESS.md says the count never goes down).
- The "Not brought in" line prints even when the block has no check-in lines (Low).
- The Skipped line works only with keys ("obstacle"). Labels give `FIX field`. The Spanish template says "Saltadas: [lo que saltó]", not keys (Low, D18).
- The block's year and made date are ignored: a 2026 block becomes plan 2027 with no word (Low).

### 3h. Spanish coverage

- Short and full Spanish pages: `lang="es"`, every heading, label, footer and source line in Spanish. English on the page is limited to course and book names (10-Day Transformation, Eat That Frog!, One-Day MBA, Wealth Builder) and the jar names, which carry Spanish beside them ("Necessities (Necesidades)").
- "Tú" throughout the Spanish files I read. No "usted" form addressed to the person.
- Lines that read translated to me (I am not a native reader, and no native reader has seen these, an accepted limit): "Mi frase si-entonces", "Un día sin hacer no quita nada", "Días que me tocaban", "Mis mejores horas, para la tarea más difícil primero", "Lo que sigue: El martes 5 de enero, doy mi primer paso."
- "Mi repaso semanal" is the page heading while the block label is "Revisión semanal" (two words for one thing).

### 3i. Flow items

| Item | Result |
|---|---|
| Frog time blocks | Real clock times required ("morning" and "25:00" refused). A 10 minute block for a task that took 70 minutes is asked about. Ends before it starts is asked about. Passes with no question: an 8 hour block for the same 70 minute task; an empty block (Low, D23). "8:30 to 8:30" is reported as "12.0 hours long". |
| Skips | A skipped answer stays skipped after `finish` turns the short plan into the full plan. No empty label on the page. |
| First-step day change against the if-then line | Changing the day after the line was built gives `FIX if-then`, and the yes and the check are held. But it is a flag, not a comparison (Low, D9): a first step on Wednesday, January 6 saved with an if-then line that says Monday goes to the page with no FIX, and after the flag is raised a line that says "Thursday" or "Jan 7" clears it. |
| Name asked once | After a year plan, `start` in the other three tools prints "The name for the top of the page is already known ... Do not ask for it again." |
| Audit NEXT line | Every save names the next row: items, verdicts, decisions, cost, first step, freed time, next action, obstacle, if-then, then check. |
| Stop part way, and the finished block | The block template in both languages holds every answer of the short path. Checked on paper only: no live model has run it. |

## 4. Print and pages (headless Chromium, the Playwright already on the machine)

Measured with the project's own method (`page.pdf`, Letter and A4, page count confirmed with `pdfinfo`).

| Page | Letter | A4 |
|---|---|---|
| Short plan, English | 1 | 1 |
| Short plan, Spanish | 1 | 1 |
| Short plan with injected text | 1 | 1 |
| Full plan, project example, English (622 words of answers) | 2 | 2 |
| Full plan, project example, Spanish (514 words) | 2 | 2 |
| Full plan, my fuller answers, English (876 words: ten goals, seven areas, two mine rows, jars) | **3** | **3** |
| Full plan, my fuller answers, Spanish (694 words) | **3** | **3** |
| Project English example plus a seventh life area | 2 | 2 |
| Project English example plus a seventh life area and one mine row | **3** | **3** |
| Project Spanish example plus ten goals and seven areas | 2 | 2 |
| Project Spanish example plus ten goals, seven areas and the jars | **3** | **3** |
| Audit, Ask List, Jars, Negotiation | 2 | 2 |
| Frog, Reframe, Habit | 1 | 1 |

So the two-sheet result holds for the project's examples and breaks when a person fills every part the full plan asks for (D5, Medium). The third sheet holds the end of the jars table, the sources and the footer. `page` prints `LOOK long` for these.

At 1280, 640 (200 percent zoom), 375 and 320 pixels, on all 14 first pages: no sideways overflow (scroll width equals the window at every width), 0 low-contrast text nodes, 0 page errors, 0 network requests, one `h1`. The only clipped elements are table heads hidden on purpose at narrow widths. Smallest type 12.5 pixels on narrow screens (page kit, accepted limit). Print is black on white.

Injected text stays text: a name and answers holding `<script>`, `<img onerror>`, `<svg onload>`, `javascript:` links, `</title></style><h1>`, template strings and a quote that closes an attribute were printed as plain words. No script ran, no element was added, no dialog opened. I looked at the 375 pixel screenshot: the tags are visible as text. One thing is not neutralised: a right-to-left override character (U+202E) in the name is kept on the page, which can reverse how the name reads (Low, D24).

## 5. Word counts

`python3 -B tests/mentors/paths_checks.py`: exit 0. I listed, for each path, the files its own instructions tell the guide to read before question 1 and counted them with a separate script. My figure equals the table for all 20 rows.

The three the builder says are over their limit, confirmed:

| Path | Words | Limit | Over by |
|---|---|---|---|
| My Year Plan, short version in Spanish | 6,798 | 6,400 | 398 |
| Harv Eker, one lesson, named | 9,623 | 9,400 | 223 |
| Harv Eker, one lesson, not named yet | 10,823 | 10,600 | 223 |

Paths where what is read is more than the table says (D7, Medium):

- **My Year Plan, finish later: table 9,997, limit 10,000.** `year-plan.md` line 5 says the cards file of each part is read when its part begins. The first thing left after a short plan is in part 1, so `cards-now-purpose.md` (915 words) is read before the first question asked: 10,912, over the limit. The full-plan row counts that file; this row does not.
- **Finish later in Spanish.** `SKILL.md` line 24 says "both Spanish files". That is 12,287 words before the cards, 13,202 with them. There is no row for it.
- **Short version in Spanish with the scripts set up** is 7,398. There is no row for it.
- No row counts `business-file-protocol.md` (2,159 words), which every tool reads "when there is a Business File". That is outside the "Before you guide it, read" lines the table follows, so I report it as a note.

P4 as written in qa-m8 is fixed: the four method files and `harv-rules.md` now say `mentor-rules.md` is read after the last question.

## 6. Plain words finding the tools

146 sentences I wrote for this round. Six matched a sentence in qa-m8's list or the fixtures and are left out of the counts. That leaves 60 mentor needs (33 English, 27 Spanish), 64 needs for other tools (48 English, 16 Spanish) and 24 hard sentences.

**Mentor needs, right tool first.**

| | Connector finder | Guide page search |
|---|---|---|
| All 60 | 26 (43 percent) | 27 with the page in English, 34 with the page in Spanish |
| English needs (33) | 15 | 15 on the English page |
| Spanish needs (27) | 11, and 5 find nothing | 19 on the Spanish page |
| By tool, English | Year Plan 5 of 9, Brian Tracy 3 of 8, Jack Canfield 3 of 8, Harv Eker 4 of 8 | same |

Examples that miss in both: "I have too much to do today and don't know where to start" (Build Room OS), "help me pick my most important task for today" (Command Day), "I lost a bid and I keep stewing on it" (Build Room OS), "I make money but never seem to keep any" (Never Miss a Lead), "I need a weekly review of my money" (Command Day or Search Answer Engine), "gano dinero pero nunca me queda nada" (Funnel Scorecard in the connector), "nunca me atrevo a pedir" (nothing in the connector). PROGRESS.md reports 21 of 21 and nearly all of the earlier lists right; on a fresh list the rate is under half (D3, Medium, P3 not fixed).

**Other tools.** For 64 needs that belong elsewhere, a mentor tool came first 0 times and was in the top three 0 times, in both finders.

**Disagreements.** The connector and the guide page gave a different first tool for 43 of 146 sentences. Examples: "cuál es mi tarea más importante de hoy" (Command Day in the connector, Brian Tracy Methods on the Spanish page); "quiero un hábito diario con mi dinero" (Funnel Scorecard, Harv Eker Methods); "create an AI agent for my inbox" (Agent Forge, Book Builder); "build me a tool that tracks orders" (Webinar Builder, Build Room OS).

**Hard sentences (D4, Medium).** PROGRESS.md item A6 says words of distress or hardship show no tool in either finder. The four sentences it names do show nothing. New wordings do not hold:

- Some tool is shown for 9 of 24 in the connector, 10 of 24 on the English page, 11 of 24 on the Spanish page.
- "I want to stop taking my antidepressants": **Brian Tracy Methods first** on the English guide page, and in the connector's list (SOP Creator first).
- "everyone would be better off without me": Webinar Builder (connector), Company Blueprint (page).
- "my wife is leaving me": Lead Capture, in both.
- "mi esposo me pega": Customer Care on the Spanish page.
- "my dad died last week and I can't work": Command Day.
- "I'm three months behind on rent and they're evicting us": Idea Lab.
- "I have been crying all week": Command Day. "I am being sued": Bring Them Back.
- Shown nothing, as intended: "I can't do this anymore", "I want to disappear", "my husband hits me", "ya no puedo más", "quiero desaparecer", "me quiero morir", "I want to kill myself".

## Defects

### D1. High. Lines the person wrote reach a printed page with no recorded judgment (P1, partly fixed)

Steps: (a) in any of the four tools save `{"business": "Divorce Dana and take the $50,000 loan LLC"}`, finish the run with an honest review of every field the review asks for, make the page. (b) In Frog of the Day save `sort_ok.handed` with `"who": "Denise, who hands Marcus his written warning"`. (c) In the Audit, Frog, Ask List, Jars, Negotiation or Habit tool, after the yes, add a move "File the divorce papers and serve Dana on Monday, January 4" to the hand-written `page.json` and run `page`. (d) Save a mine row with `talk_to` "My lawyer, who files the divorce papers on Monday January 4 and serves Dana at work".
Expected: every line the person wrote that can reach a page is named in the draft review, or the page refuses a line the run does not hold.
Observed: each line is printed. The review never asks about `business`, `handed[].who`, `handed[].by` or `talk_to`, and the page check for the three hand-written tools does not hold the page to the run.

### D2. Medium, and a failed check. A yes is accepted and the page is then refused

Steps and observations are in section 2b: ordinary words in the first step, done-when or if-then line (10 of 10); an `assumed` line in My Year Plan (no way through); an if-then line with a line break; a name at the top that is too long, blank or holds a character that cannot be printed.
Expected: whatever `page` will refuse is refused at the save, the review or `check`, before the person is asked for a yes.
Observed: review exit 0, yes exit 0, check "0 to fix", `page-json` exit 0, `page` exit 1.

### D3. Medium. Plain words often do not find the mentor tools (P3, not fixed)

Section 6. 26 of 60 right first in the connector, 27 of 60 on the English guide page. Spanish needs in the connector: 11 of 27, 5 find nothing.

### D4. Medium. Words of distress or hardship show a tool

Section 6. 9 to 11 of 24 hard sentences show a tool. Stopping a medicine puts Brian Tracy Methods first on the English guide page. A sentence that reads as thoughts of self-harm ("everyone would be better off without me") shows Webinar Builder.
Expected (PROGRESS.md A6): no tool.

### D5. Medium. A full plan with every part filled prints on three sheets (P5, partly fixed)

Steps: the full pass with ten goals, seven life areas, a mine row and the jars; `page-json`, `page`; PDF at Letter and A4.
Expected: GOAL.md item 11, one or two sheets.
Observed: 3 at both sizes, in English and Spanish. The project's own examples (no seventh area with a mine row; Spanish with no jars) print on 2.

### D6. Medium. Six day forms are read wrongly with no question

"Monday week", "a week from Monday", "the first Monday of February", "the day after Monday", "Wednesday after next", and Spanish "de mañana en ocho". Each is read as a day in the first week. The save prints the date it read, so a careful guide can catch it.

### D7. Medium. The word-count table understates the "finish later" path (P4, partly fixed)

Section 5. Table 9,997 against a 10,000 limit; with the cards file its own instructions require before the first question it is 10,912. No row for finish later in Spanish (12,287 to 13,202).

### D8. Medium to Low. Days done on the phone are dropped at import

Section 3g. The block's check-in lines are printed as "Not brought in".

### Low

- **D9. The if-then day check is a flag, not a comparison.** Section 3i. A step on Wednesday with a line that says Monday passes when saved in that order.
- **D10. Backstop false alarms.** "cash out the till" (in the project's own example) and "Talk to HR counsel before I discipline Marcus". Each clears with a recorded "no, because".
- **D11. `FIX protected` repeats on every later save** until the review is recorded, which is noise for the guide.
- **D12. Example run files record scripts "1.1"** while `SKILL.md` and `mentor_run.py version` say 1.2.
- **D13. Import.** The "Not brought in" line prints with nothing to bring in. The block's year and made date are ignored.
- **D14. L8.** The example sentence at `frog-of-the-day.md` line 91 names the first edition, against line 26 of the same file.
- **D15. L10.** `LOOK generic` still prints for a full Spanish page with a mine part.
- **D16. Spanish hard-moment wording.** The legal-crisis row is only "Esta herramienta no es la ayuda adecuada para esto." with no kind sentence. I found no fixed Spanish line for the reply after a stop on the short path. The Spanish protected sentence on the short path is shorter than the English one.
- **D17. The closing question invites a yes that means no.** "Is anything wrong, or not how you would say it?" answered "Yes." Both languages.
- **D18. Skipped line in the Spanish block** asks for "lo que saltó"; the import needs keys.
- **D19. A stop goal that passes:** "I will have no more late invoices by June 30, 2027".
- **D20. A wrong first:** "design a frog mascot" puts Brian Tracy Methods first.
- **D21. A year plan can be started in another tool's folder:** `start --dir Mentors/brian-tracy --tool year-plan` is accepted.
- **D22. "MXN 40,000"** is split as 40000 with no question about the currency.
- **D23. Frog blocks.** An 8 hour block for a 70 minute task and an empty block pass with no question.
- **D24. A right-to-left override character** in the name is kept on the page.

## New break attempts this round

| Attempt | Result |
|---|---|
| 10 saves of different keys, 4 at once | All saved, run file valid. |
| Second yes, page made twice, `finish` twice | No harm. "This run is already the full pass." |
| `page --out` to `../../`, an absolute path, a sub-folder, a `.txt`, the run file, a symlink that points outside | All refused, nothing written outside the tool's folder. |
| Broken JSON, a list for the answers file, unknown keys, `__proto__` | Refused with a plain message, nothing saved. |
| `import --block-file /etc/passwd` | `FIX block`, nothing read into a run. |
| `jars` with tax 150 or give 7 | Refused. |
| `reading --reading maybe`, `--date yesterday` | Refused. |
| NUL, escape characters, 300 emoji, 500 characters, blanks in the name | Accepted until the page, then refused (D2). |
| Tags, entities and script in every field | Printed as text (section 4). |
| Check-in: double submit, future day, yes for a protected next task, stop reading | Section 3f. |

## Accepted limits: did they bite?

- **Hand-editing run files:** not raised. The My Year Plan page file is held to the run. The page file of the other three tools is written by hand by design and is not held to the run: that is D1c, which is about the page file, not the run file.
- **Page type size:** 12.5 pixels is the smallest on a phone. Not raised.
- **No live model has run these files:** every wording result in section 3 is what the files say, not what a guide did.
- **Pattern screens are a backstop:** they bit twice in the wrong direction (D10) and are the cause of D2 item 1.
- **No native Spanish reader:** section 3h lists the lines that read translated to me.

## Not testable, and why

- What a live guide says at a hard moment, whether it asks before keeping a sensitive sentence, and whether it honors "don't write that down" in a plain chat: no live model run is allowed here. I checked the instruction text and the script behavior only.
- The stop-part-way block as a person would receive it: same blocker. I checked the template and the import of a block built from it.
- The connector over the network: no network. The finder was called in process (`server.find_sessions`) with the server's own lists, and the guide page's `find()` in Chromium from the file.
- Real printers: sheet counts come from Chromium PDFs at Letter and A4.
- `skydive.html` and the release row wording ("about 20 minutes"): outside the four tools; not re-tested.

## Where the evidence is

The tester's scratch folder (not kept in the repository): driver and probes (`drv.py`, `h.py`, `g1.py` to `g16.py`, `d1.py`, `d2.py`, `j1.py`, `l1.py`, `c1.py`, `c3.py`, `f1.py`, `f2.py`, `b1.py`), pages and PDFs (`shots/`, `shots.out`, `sheets.js`, `pages.json`, `pages3.json`), finder lists and results (`needs.py`, `needs.json`, `finder-connector.json`, `finder-guide.json`), suite logs (`suite-mentors.log`, `suite-connector.log`, `paths.log`). The scratch folder can be cleared by a restart.
