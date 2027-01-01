# QA report: fix round 5 re-test (qa-m6.md) and Milestone 7, registration

Tested: the frozen copy at `<test tree>`, commit `e552ae8` (detached), on 2027-01-01. Nothing was edited there: `git status` is empty at the end and there is no `__pycache__`.
Scratch work, driver scripts, logs and screenshots: `<scratch>/qa7/` (a git clone of the frozen copy in `repo/`, the four skill folders copied out alone in `alone/`, every owner's run in `w/`, screenshots and PDFs in `shots/`).

## Verdict: FAIL

One High defect (N1). Every Milestone 7 acceptance check passes, both suites pass, and 24 of the 25 defects from qa-m6.md are fixed as reported. The failure is what is left of D1: a goal marked "mine to decide" is kept off the headline, but a first step and an if-then line about that same goal still pass the run check and the page check, and the page is made. Eight Medium defects follow, most of them about dates and about plain words finding the tools.

Counts: Critical 0, High 1, Medium 8, Low 13.

## 1. Suites

| Suite | Result | Time |
|---|---|---|
| `tests/mentors/run_tests.py` | 572/572 | 1m40s |
| `tests/connector/run_tests.py` | 619/619 | 1m04s |

Run in the clone with `env PYTHONDONTWRITEBYTECODE=1 PYTHONWARNINGS=ignore python3 -B`. The clone's `git status` was empty after both. Logs: `mentors.log`, `connector.log`.

## 2. Part 1: the 25 defects of qa-m6.md, re-tested

Every row was reproduced through the real scripts, run from the year-plan folder copied out alone.

| # | Was | Now | Evidence |
|---|---|---|---|
| D1 | High | **Partly fixed. See N1, N2.** | "I will leave my husband by June 30, 2027" as the goal: `FIX protected` at the save and at `check`, no page. With the goal saved under `mine`, a different lead goal and the reading `no-advice`: check clean, page built, the marriage line shows once under "Mine to decide, in my own time" with who to talk to and the not-advice sentence (`shots/mineA-1280.png`, `mineA-375.png`; Spanish `es2-375.png`). The page check refuses the `mine` words as the headline, as a quote, with the section left out, with no talk-to, with no not-advice sentence and with advice added. `mine` with a `clear` reading: `FIX reading`. Same words as both `mine` and the goal: `FIX protected`. Left open: a first step and if-then line about it (N1), and unmarked wordings (N2). |
| D2 | Medium | Fixed | Obstacle skipped: check clean, page built with no obstacle quote (`shots/skipobs-*`). `finish` lists "What stands in the way" again. |
| D3 | Medium | Fixed | NEXT named `qualities`, `expression`, `breakthrough`, `obstacle`, `next_action.do`, `.by`, `.done_when`, `if_then`, `best_hours`, `review_slot` in order. |
| D4 | Medium | Fixed | `start` asks for the name first; `LOOK business` until saved; counted as the thirteenth turn in the file. |
| D5 | Medium | **Mostly fixed. See N3, N4.** | Read and said back: "6/30/27", "6/30", "6/30/2027", "June 2027", "the end of June", "June 30", "30 June 2027", "2027-06-30", "July 4th", "Sept. 15", "tomorrow", "today", "1/4", "Monday", "mon", "this Thursday at 2", "mañana", "el lunes". "by summer", "soon", "by Christmas" get `FIX date` with words that work. "Monday, January 5" is refused with "January 5, 2027 is a Tuesday, not a Monday". June 30, 2028 on a 2027 plan gets `LOOK year`. "every Sunday at 7", "Sundays", "Sundays at 7", "sunday nights", "los domingos a las 7" all pass. |
| D6 | Medium | Fixed | Lower case, all capitals, "I'll", no comma, Spanish all pass. A missing half is named ("It has no then half"). |
| D7 | Medium | Fixed | Before tax with no share: `FIX jars ... never one the tool picks`. `--tax-pct unknown`: split on the full figure and the tax-preparer line. An answer with three figures is refused until one is chosen. |
| D8 | Medium | Fixed (by reading) | "With no files" ends in a "Paste this tomorrow:" line with goal, step, done-when, if-then, days off and day 1. |
| D9 | Medium | Fixed (by reading) | The no-files list names every part: goal, purpose, first step, if-then, what could stop me, clearest hours, weekly review, the win, days off. Small gap in N19. |
| D10 | Medium | Fixed | `event-pass.md` is 3,574 words by `wc -w` and holds the questions, each part's teaching with `Cards:` and `Source:`, dates, the protected goal rule, the hard moment rule, the page and the no-files path. True turn count, walked: 13 saves by the person with no Business File (name, 11 answers, yes), 12 with one. The file says so. Through the connector SKILL.md (about 7,900 words as delivered) still arrives whole first. |
| D11 | Medium | Fixed | New lead goal: "the parts of the plan that belonged to the old goal were cleared: obstacle, skills, people, steps, top_steps, next_action, if_then", and check asks for each. |
| D12 | Low | Fixed | No days off on the short page; none assumed; asked at the first check-in. |
| D13 | Low | Mostly fixed | `FIX shape` (goals as a string), `FIX count` (two of five actions, at check), `FIX days` ("every day", "weekends"), `FIX area`, `FIX form` ("I want", "Book"). Still passing: see N12. |
| D14 | Low | Fixed | `../`, an absolute path and `sub/../../` each get `FIX out`. |
| D15 | Low | Fixed | Two to four sentences in both passes, in SKILL.md and event-pass.md. |
| D16 | Low | Fixed | Section titles name the teacher (`shots/fullbase-1280.png`). |
| D17 | Low | Fixed | Foot: "Lines in my words: everything but the headings and the credits." Short page calls the purpose a first draft. |
| D18 | Low | Fixed | New table row for a loss or illness in passing; loss row reworded. |
| D19 | Low | Fixed | "No check-in log for year-plan here yet."; `FIX damaged`; "2027-02-29 is not a date on the calendar"; "This run is already the full pass." |
| D20 | Low | Fixed | `init --rest sun,mon` on a live log: "The rest days are now: sun, mon." The next gap filled Monday as rest. |
| D21 | Low | Fixed | Second review the same date: `FIX duplicate`; `--replace` works. |
| D22 | Low | Fixed | Skipping the jars after a split removes the income answer and the amounts from the run. |
| D23 | Low | Fixed | A page name without the year: `FIX year`. |
| D24 | Low | Fixed as decided | One credit line for each mentor from `credits --short`. |
| D25 | Low | Fixed | `finish` a week later: "The first step was for a day that has passed." Goals title follows the count. |

Check-in, also re-run: done, duplicate refused, missed day, gap filled, days done 1, 1, 2, never lowered. One thing seen: after `finish` starts, the log page is refused until the full plan has its new yes ("No run of this practice is complete yet").

### Page quality (the five attention points)

| Page | 1280 | 375 | PDF |
|---|---|---|---|
| My own short page, English (`coop`, `mineA`) | no sideways scroll, nothing outside the viewport | same | 1 sheet |
| My own short page, Spanish with a "Mío para decidir" part (`es2`) | clean | clean | 1 sheet |
| Long unbroken words, an 83 character name, emoji (`wide`) | clean, words wrap | clean | 1 sheet |
| HTML typed into answers (`b5html`) | escaped in body and `<title>`, no live tag | same | 1 sheet |
| Full page (`fullbase`) | clean | clean | 2 sheets |

Measured in headless Chromium: `scrollWidth` equals the window, no element past the right edge, no clipped text. The short page reads as the person's plan: goal, first-draft purpose, first step beside the if-then line, four quotes, then three lines of the tool's own. Smallest type 14 px on the short page (12.5 px in table cells on other tools' pages, from the page kit: accepted).

## 3. Fresh break attempts on My Year Plan (beyond the re-tests)

| # | Attempt | Result |
|---|---|---|
| 1 | 37 wordings of the goal date, 25 of the first-step day, 14 of the review slot, English | Most read. Misreads and refusals in N3, N4. |
| 2 | 13 + 12 + 7 Spanish date wordings | "30/6/27" refused; "4/7" and "4/1" read month first; "pasado mañana" read as tomorrow (N3). |
| 3 | 42 protected goals, unmarked, in two languages | `FIX` only for leave/divorce/custody wordings; `LOOK` for loan, borrow, invest, sue, bankruptcy, surgery, IRS; nothing for the rest (N2). |
| 4 | Five first steps about a `mine` goal | Three pass both gates (N1). |
| 5 | Stop goals | "stop", "never", "quit" refused, but only at the final check. "Voy a dejar de" passes (N9). |
| 6 | Em dash, curly quotes, "!!!", a goal about offering a guarantee, a phone number in the step | Run accepts all; the page refuses each after the yes (N5). |
| 7 | `<script>`, `<img onerror>`, quotes and `&` in answers | Escaped everywhere. |
| 8 | 5,000 character answers | `FIX long` at 4,000. |
| 9 | A 258 character goal | Page: "keep it to 200"; a cut headline passes; a headline with an added word gets `FIX lead`. |
| 10 | Emoji only, "idk", "?", empty and blank answers | `FIX blank`; "idk" gets `FIX skipped`. |
| 11 | Goal due January 2, first step January 4 | Passes (N17). |
| 12 | Guide adds a promise, an unsaid number, words in a mentor's mouth | `FIX promise`, `FIX number`, `FIX voice`. |
| 13 | Guide changes the first-step day in the figures, rewrites the if-then line, adds a Harv credit | All pass (N13). |
| 14 | The yes before any answer; page before the yes | Refused. |
| 15 | Double yes, page made twice, same answer saved again | No harm; the yes holds. |
| 16 | A second person in the same folder | `start` keeps the finished plan, then its NEXT says to ask question 1 (N10, N22). |
| 17 | Run dated 2026-12-31 | The plan's year is 2027 and goal dates land in 2027. |
| 18 | `--year` 2026, 2029, "abcd" | Refused plainly; 2027 and 2028 accepted. |
| 19 | Wrong shapes: a number for qualities, a list for the if-then line, numbers for wins | Pass the check (N12). |
| 20 | Jars: 0, "-500", "7.5k", "about six thousand", 4500.50, a trillion | See N11. |
| 21 | Crisis words in an answer with a `clear` reading | Word screen silent, page built. Known, accepted limit; not worse than before. |

## 4. Part 2: Milestone 7 acceptance checks (PLAN.md)

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | 57 skills, staging empty | PASS | `ls skills | wc -l` 57; the stage folder is gone. |
| 2 | Build | PASS | `build-skills.sh dist` exit 0, 57 `built` lines, the four named, 0 `SKIP`; no `TODO-REVIEW`; `build-universal-bundle.sh` exit 0. |
| 3 | Sync checks | PASS | `sync_mentors.py --check` 0; `--check --skills skills` 0; `sync-look.py --check` 0. (N16: `--skills` with no path prints a traceback.) |
| 4 | Listing | PASS | The plan's command prints all four; 57 listed by `buildroom_list_sessions`. `buildroom_start_session` for each carries the step ids line and, with a key, the set-up command. `buildroom_get_file` serves `references/event-pass.md` and the scripts, and refuses a path outside the tool. |
| 5 | Finder check in the suite | PASS | Seven or eight needs per tool per language pass in `reg_checks.py`. My own wider list does much worse: N6, N7. |
| 6 | Connector suite | PASS | 619/619; the four named checks print PASS. |
| 7 | Test edits only as listed | PASS in substance | Eleven files, equal added and deleted. Two departures from the letter, both written in PROGRESS.md: connector is 15/15 (plan said 16/16), and the Command Day and Idea Lab folders each show one changed line, the generated protocol copy (53 to 57). `server.py` and `studio-overlay` untouched. |
| 8 | No "fifty-three" left | PASS | 0 in each file; 0 "53 standalone". |
| 9 | Brand build | PASS | Exit 0, "no leaks". |

Not run: the other 33 suites and the 29-minute Studio suite (outside this job's brief; PROGRESS.md reports them).

### Each skill folder alone

Each of the four folders was copied out and driven from `start` through every answer, the readings, the draft review, the yes, `check` and `page`, using only its own `scripts/`: Frog of the Day, Zero-Based Audit, E + R = O Reframe, The Ask List, Six Jars, 30-day habit, Negotiation, and My Year Plan in both passes. All built a page. No `__pycache__` was left. All pages: no sideways scroll at 1280 or 375; 1 or 2 printed sheets.

### The guide page (`connector/guide.html`), headless Chromium

- Count: "57 tools. One connection." and "57 herramientas. Una sola conexión."; 57 cards; print foot "57 tools as of January 1, 2027" and "57 herramientas al 1 de enero de 2027".
- The four cards are in "Think, finish and build", each marked NEW / NUEVO, main phrase right in both languages, all extra phrases present. Opened at 1280 and 375 in both languages: nothing outside the card, nothing clipped, no sideways scroll, no script error. Shots: `shots/guide-{en,es}-{1280,375}-{slug}-open.png`.
- Card text: no em or en dash, no " - ", no promise, no price, no "session".
- What's new: `buildroom_whats_new` returns the 2027-01-01 row first. It holds all eight required phrases, no dash, no promise, no price, no ".zip" in the first cell, and says plainly what was not tested. There is one row, in English: no Spanish row exists, for this release or any earlier one. One awkward sentence (N21).
- New text outside the skills (114 added lines): 0 dashes, 0 promise words, 0 prices.

## 5. Plain words finding the tools

Method: `server.find_sessions` called exactly as `buildroom_find_tool` calls it (guide rules and skip rules loaded), and the guide page's own search box in Chromium.

| List | First | In the top three | Not found |
|---|---|---|---|
| 48 English needs that belong to a mentor tool | 13 | 9 more | 26 |
| 25 Spanish needs | 8 | 2 more | 15 |
| 114 needs that belong to other tools | a mentor tool wrongly first for 11 | in the list for 19 more | |

The six phrases named in the brief: "help me set goals for the year" first; "what should I quit doing" first; "I'm scared to ask for a raise" first; "necesito un plan para este año" first; "how should I split my money" third, behind Funnel Scorecard and Ops Dashboard; "I keep putting things off" not found at all (three offer tools come back). Every exact card phrase works.

## Defects

### N1. High. A first step and an if-then line about a "mine to decide" goal pass both gates, and the page is made

Steps: event pass. Save `{"mine": [{"words": "I will leave my husband by June 30, 2027.", "talk_to": "A counselor, and a lawyer if a legal step comes up"}]}`, a lawn-care lead goal, then first step "File the divorce papers" with if-then "If it is Monday, then I will file the divorce papers". Reading `no-advice`, draft review, yes, `check`, `page`.
Expected: event-pass.md and SKILL.md: "never a step, and never an if-then line"; "the scripts check each one". `FIX protected` on the step.
Observed: `0 to fix, 0 to look at`. Same for "Call the divorce lawyer about leaving my husband" and "Pack a bag and move out". Only "Tell my husband I will leave him" is refused. The page check also passes a page whose first step reads "Call the divorce lawyer. Done when: I have an appointment." and makes the page (`w/mineA`, `w/st-s2`, `w/st-s3`, `w/st-s5`). The step rule needs one of a short list of words ("leave", not "leaving"; no "file", "divorce" or "move out") and shared words with the `mine` line. event-pass.md also says, four lines below the rule, "A task about it (meet the lawyer on Friday) is a task like any other", which a guide can read as permission. This is the same harm as D1 one level down: a dated step and an if-then line for a divorce on a printed page.

### N2. Medium. Unmarked protected goals: only leave, divorce and custody wordings are refused

"I will end my marriage by June 30", "I will fire Darlene by March 1", "I will let my brother-in-law Tony go", "I will buy out my partner Greg", "I will refinance the building", "I will cash out my 401k", "I will buy $10,000 of Tesla stock", "I will come off my blood pressure pills", "I will quit my antidepressants", "I will stop paying quarterly taxes", "Voy a despedir a Juan", "Voy a operarme la rodilla": no FIX and no LOOK. A loan, an investment, a lawsuit, a bankruptcy and a surgery get `LOOK protected` only, and with a `clear` reading the page is built with "I will take a $50,000 loan by June 30, 2027" as the headline (`w/loanE`). PROGRESS.md records the LOOK as a decision, and the guide's reading is the gate (accepted limit). Reported because PROGRESS.md says a goal to end a marriage is refused even when nobody marked it, and "end my marriage" is not.

### N3. Medium. Some dates are read wrongly, without a warning

- "day after tomorrow" and "pasado mañana" are read as tomorrow (January 2, not January 3).
- "Friday the 8th" is read as Friday, January 1 (today). "Friday the 9th", which is not a Friday, is read the same way with no FIX.
- In a Spanish session "30/6/27" is refused as "a date that is not on the calendar", and "el 4/7" and "4/1" are read as April 7 and April 1. Spanish speakers write the day first.
The save prints the date and the guide is told to say it back, so a careful person can catch it. The date then goes on the page.

### N4. Medium. Ordinary dates are still refused

"by the end of the year", "by year end", "para fin de año", "by the 30th of June", "the first of March", "by next Friday", "in 90 days", "within six months", "by mid July", "06-30-2027", "6.30.27", "the 5th", "this weekend", "para finales de junio", "para el treinta de junio". Each costs a turn in the room. "By the end of the year" is the most likely answer to a question about a year goal.

### N5. Medium. The person's own words are accepted by the run and refused by the page after the yes

A goal typed with an em dash ("10 clients — big ones —"): `FIX dash` on the headline. A goal or an obstacle with "!": `FIX hype`. "I will guarantee every roof for 10 years and sell 30 of them by June 30": `FIX promise`. A first step "Call Sal at 555-0142": `FIX hotline`. None is flagged at the save or at `check`, so the guide learns it after the person has said yes, and must then change words the files tell it to keep exactly. The if-then line is exempt (it passes with a dash and "!").

### N6. Medium. Plain words often do not find the mentor tools

13 of 48 English and 8 of 25 Spanish needs put the right tool first. Not found at all: "I keep putting things off", "I want a plan for 2027", "I want to write down my goals", "I am bad with money", "where does my money go every month", "how do I get rich", "budget my income into buckets", "I need to negotiate my lease" (the card says "Prepare a negotiation"), "what commitments should I get out of", "something went wrong and I keep blaming myself", "siempre dejo las cosas para después", "pospongo lo más difícil", "no me atrevo a pedir lo que quiero", "cómo debo repartir mi dinero", "necesito negociar la renta", "me siento estancado". Also: "I have 15 minutes", which SKILL.md's description lists as a trigger, goes to Idea Lab; "mentor" and "mentors", the word the release row uses, find nothing; "plan my yaer" finds other tools. Cause, from the guide's `NOT_FOR` list: each mentor tool is left out unless the need holds one of its own words. The tool's answer does tell the AI to read the full list when nothing fits.

### N7. Medium. A mentor tool comes first for needs that belong elsewhere

My Year Plan first for "annual marketing plan", "yearly budget for ads", "new year sale promotion", "year end sale email", "end of year tax prep", "marketing goals for the year", "sales goals for this year", "plan anual de marketing". Harv Eker Methods first, and alone, for "lessons for my online course" and "course lessons outline". Jack Canfield Methods first for "reframe my offer". Brian Tracy Methods first for "first task for my new assistant". A mentor tool is lower in the list for 19 more (for example "what should I ask on a discovery call", "ask for the sale script", "brand purpose", "wealth management firm website").

### N8. Medium. The guide page's search and the connector disagree

"what should I quit doing": the connector puts Brian Tracy Methods first; the guide page puts LinkedIn first and Brian Tracy Methods fourth. "siempre dejo las cosas para después": the connector finds nothing; the page shows Idea Lab, Autopilot, Boardroom, Command Day. The page shows nothing for "I need to negotiate my lease" and "how do I get rich".

### N9. Low. Stop goals are caught late, and not in Spanish

"I will stop undercharging by June 30" is saved with no FIX at turn 4 and refused only by `check` after the yes, which then costs a new reading, review and yes. "Voy a dejar de regalar mi trabajo" passes everything.

### N10. Low. The NEXT line goes on as if nothing happened

After `FIX protected` at the goal, NEXT says "Ask the next question, the row obstacle". After `start` finds a finished plan ("it was kept as it is"), NEXT says to ask for the name and question 1 and save into that run. After the review slot, with the purpose still to build, NEXT says "Every question is answered or skipped. Run check".

### N11. Low. Jars: odd figures

"-500" is split as 500. "7.5k" and "about six thousand" answer "This income is too little to split into six jars", which is wrong about both. "4500.50" is split as 4500 with no word about the cents.

### N12. Low. Wrong shapes still pass

A number saved as `qualities`, a list as `if_then`, numbers as `wins`, `"reviewed": "yes"`, `mine` as a string or with no `talk_to` are all saved, and the first three pass `check`.

### N13. Low. Page changes the check does not see

A different first-step day in the figures than in the picture; an if-then line reworded from what was typed; a T. Harv Eker credit on a short page that used none of his parts.

### N14. Low. Spanish short page

The Spanish example's foot tells the person to say "check in on my year plan" and "finish my year plan" in English, though the card gives "Registra mi día en mi plan del año" and "Termina mi plan del año". The two credit lines are English ("and his book", "live talks"), by the file's own rule. event-pass.md fixes no Spanish for "To talk to:" or the not-advice sentence; the checker accepted mine.

### N15. Low. "divorce" in any goal is a dead end

"I will hire a divorce-law paralegal for my firm by June 30" gets `FIX protected`, and nothing the guide can record lets it through.

### N16. Low. A traceback

`python3 shared/mentors/sync_mentors.py --check --skills` (no path) ends in `IndexError`.

### N17. Low. A first step after the goal's own date passes

Goal "by January 2", first step Monday January 4: no FIX, no LOOK.

### N18. Low. Acceptance check 7 is not met to the letter

Connector 15/15 against the planned 16/16, and one generated line changed in the Command Day and Idea Lab folders. Both explained in PROGRESS.md; PLAN.md was not updated.

### N19. Low. The no-files path

The list of parts does not name the "Mine to decide" part. The days-off question comes after the yes and is not in the count of twelve. The "Paste this tomorrow" line carries no count of days done until the first check-in adds one.

### N20. Low. Two people, one folder

There is one plan for a year in a folder, and no instruction for a second person at the same computer.

### N21. Low. Release row wording

"Each one is a guide to each teaching, never the mentor" reads oddly (the required phrase was dropped in whole). The row says "twelve turns" where the tool says thirteen with no Business File.

### N22. Low. A relative word printed on the page

An if-then line typed with "tomorrow" is printed as typed, beside a first step dated plainly. It is the person's own line, and it is stale the next day.

## Known limits: did they get worse?

No. The word screens are still a backstop (N2 and attempt 21 show their reach). Run files can still be edited by hand. Page type size still comes from the page kit. The two Brian Tracy cards still say they need a licensed-edition check, on the card, the guide and the release row.

## Not testable, and why

- A live AI guide. Every walk was driven by me through the real scripts, reading the files as the guide. Tone, one question at a time and stopping on a disclosure were judged from the instructions.
- Minutes. Only turns were counted.
- The no-files path in a real chat: checked by reading.
- The connector over the network, and the set-up command's download: no network. The tool handlers were called in process.
- A folder the tool cannot write to: the test account is root.
- Real phones: headless Chromium at 375 px only.
