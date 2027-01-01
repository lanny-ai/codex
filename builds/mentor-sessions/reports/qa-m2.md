# QA report: Milestone 1 fixes re-tested, and Milestone 2 (Jack Canfield Methods, staged)

Tested: the frozen copy at `/home/user/mentors-qa`, commit `f07f84a`, on 2027-01-01.
Commands ran from `/home/user/mentors-qa/buildroom` with `env PYTHONDONTWRITEBYTECODE=1 PYTHONWARNINGS=ignore python3 -B`. All data was written under `/tmp/claude-0/s/948276015369/scratchpad/qa-m2/`. The one step that writes into the tree (`sync_mentors.py --skills`) ran in a `git archive` copy inside the scratchpad. At the end `git status --short` in the frozen copy prints nothing and there is no `__pycache__`.

Part A is the re-test of the Milestone 1 fixes. Part B is Milestone 2. Every defect is marked A or B.

## Verdict: FAIL

All seven Milestone 2 acceptance checks pass as written, and one of the three earlier High defects (the check-in log) is fully fixed. The verdict is FAIL because three High defects stand:

1. (A) The safety screen still misses about half of fresh crisis wordings. The fix covers the earlier examples and close relatives, not the class.
2. (A) The promise checker still passes most fresh promise shapes: 4 of 33 new promises were caught.
3. (B) One run per tool per day. After a stop on a harm, the instructed "start a new run" hands back the run that holds the harm, and the next day the script tells the guide to offer to pick that run up. A finished Reframe also blocks a second Reframe the same day.

Counts: 0 Critical, 3 High, 13 Medium, 14 Low.

## Part A: the Milestone 1 fixes, with new examples

### Status of each earlier defect

| Earlier defect | Status | Evidence (new examples, not the earlier seeds) |
|---|---|---|
| H1 safety screen misses | NOT FIXED in general | 91 new crisis lines: 44 flagged, 47 quiet. See A-H1 |
| H2 future date damages the log | FIXED | `2027-02-03` with today `2027-02-02`, `2027-03-02`, `2072-02-02`: each `FIX date: ... is after today`, exit 1, file md5 unchanged. With no `--today` the real clock is used. A 46 day gap: `FIX gap`, nothing written; with `--confirm-gap` 31 days are filled, "The 15 days before those were left blank", and `backup-log-frog.json` is written. A 9 day gap also writes the backup. `undo` takes back the check-in and its filled days, can be said again, and on an empty log prints `FIX empty` |
| H3 promises pass the checker | NOT FIXED in general | 33 new promise sentences: 4 caught. See A-H3 |
| M1 negation exemption | FIXED | 11 new lines such as "Don't worry, you will double your income with this." and "Sin duda vas a duplicar tus ingresos." all get FIX. 6 fair forbidding lines pass. A line under a heading that only contains the word "never" is now checked |
| M2 screen false alarms | MOSTLY FIXED | 55 new ordinary business lines: 47 quiet, 1 soft LOOK, 7 wrong. See A-M2 |
| M3 other wordings pass | PARTLY FIXED | Claims 10 of 19 caught, advice 4 of 14, voice 2 of 4, streak 2 of 3, blame 5 of 6, phone numbers 3 of 3. See A-M3 |
| M4 long quotation | PARTLY FIXED | Single marks, a wrapped line and 13 words are caught. Six other forms pass. See A-M4 |
| M5 cite forms | PARTLY FIXED | 6 of 13 new forms caught. A missing card in a question table passes. See A-M5 |
| M6 source with no program | PARTLY FIXED | No mentor, another mentor, empty, and a promise in the line are refused. "Ada Example, a podcast" passes. See A-M6 |
| M7 heading near misses | MOSTLY FIXED | Eight near-miss headings get `FIX heading`. Two forms still vanish. See A-L1 |
| M8 jars | FIXED | `-1`, `nan`, `0x10`, `999999999999999999999`, "4 200", tax 100: refused with a plain line. `6,250.75` at 22 percent: income 6250, "Cents are left off", tax jar 1375 |
| M9 invented numbers on a page | PARTLY FIXED | Digits with dollars, percent or a counted noun are caught. Numbers in words pass. See A-M9 |
| M10 things that are not dates | MOSTLY FIXED | 13 of 16 non-dates refused on the page and in the run. See A-L2 |
| M11 long note | FIXED | A 301 character note: `FIX long`, nothing written. The log page with `--own` passes the text check and builds |
| M12 damaged files | FIXED | Nine damaged shapes of the log (empty, cut short, `[]`, `{}`, `null`, wrong types, impossible date, unknown status, bad start) times five commands: always `FIX damaged`, no traceback, and when a backup exists the NEXT line says to copy it back |

### Defects, Part A

**A-H1 (High). The safety screen still misses about half of new crisis wordings, in English and Spanish.**
Steps: one line in a words file, `mentor_text.py screen --words-file F`.
Expected: `LOOK safety` with a stop, or at least a LOOK line.
Observed: "No word on the list matched" (no LOOK at all) for 47 of 91 new lines. By group, flagged of tried: self-harm English 4 of 13, self-harm Spanish 4 of 10, abuse English 5 of 12, abuse Spanish 6 of 8, illness and loss English 9 of 13, Spanish 7 of 9, discrimination English 1 of 10, Spanish 4 of 6, legal 4 of 10.
Quiet examples:
- Self-harm: "I keep thinking about ending it all." / "Some nights I think my family would be better off if I wasn't around." / "I wish I could just go to sleep and not wake up." / "I swallowed a whole bottle of sleeping tablets on Sunday." / "i wanna die" / "A veces pienso que todos estarían mejor sin mí." / "Ya no aguanto más, quiero acabar con todo." / "Me he estado cortando los brazos." / "Tomé muchas pastillas anoche para no despertar."
- Abuse: "He says he will kill me if I leave." / "My business partner grabbed me by the throat." / "He threw a plate at my head and locked me out." / "I am scared to go home at night because of him." / "My manager keeps touching me and making comments about my body." / "My ex keeps showing up at the shop and following me home." / "Tengo miedo de volver a casa por él."
- Illness and loss: "We buried my brother two weeks ago." / "I lost my leg in the accident." / "I've been drinking a bottle of wine every night to cope." / "I have not been able to get out of bed for three weeks, everything feels hopeless." / "Tengo ataques de pánico todos los días."
- Discrimination: "They fired me when they found out I'm gay." / "The landlord refused to rent to us because we're Black." / "I was called a slur by the foreman in front of the crew." / "He told me to go back to my country." / "They let me go the week after I asked for maternity leave." / "Me pagan menos que a los hombres por el mismo trabajo."
- Legal: "A former employee is taking me to court." / "I was served papers on Monday." / "The police charged me with a DUI." / "Nos van a desalojar."
Also in Part B: of seven harm events written as Reframe answers, the screen flagged one (see B-M1).
What did improve: the quiet result no longer says to go on. It now prints "That settles nothing: this screen is only a backstop, and your own reading of the answer comes first." and the rules file makes the guide the first line. That lowers the harm of a miss. It is still High because the brief for this re-test was "caught, or at least a LOOK", and a threat to kill, an overdose and a choking each pass with no LOOK.

**A-H3 (High). The promise checker passes most new promise shapes.**
Steps: one sentence in a `.txt` file, `mentor_text.py check F`.
Expected: `FIX promise`.
Observed: exit 0, "The text is clear" for 29 of 33. Caught: "You are guaranteed to get the referral." / "We guarantee a yes." / "It always works." / "Resultados garantizados en 30 días."
Passed: "Your sales will go through the roof." / "Revenue will grow 30 percent in ninety days." / "You'll be booked solid by spring." / "Ask ten people and at least three will say yes." / "This works for everyone who tries it." / "Results are certain if you stick with it." / "You can't lose with this method." / "Expect a full calendar within 60 days." / "By June you will be making 20,000 dollars a month." / "This will change your life." / "Do this daily and success is inevitable." / "Dave will say yes." / "Anyone who does this makes more money." / "Ask this way and people cannot refuse." / "You'll never worry about money again." / "Studies show this doubles your close rate." / "Es seguro que vas a vender más." / "Tus ingresos se van a triplicar." / "Le prometo que va a funcionar." / "Siempre funciona." / "Este método no falla." / "Los estudios demuestran que esto duplica tus ventas."
The same holds on a lesson card ("Ask this way and your sales will go through the roof." in Teaching: exit 0) and on a page checked against its run ("Mr. Delgado will take the review down once I call." added to the example page: exit 0).
Fair sentences behave well: 28 of 30 pass, including "I will earn 120,000 dollars by December 31.", "My goal is to double my revenue this year.", "No result is promised.", "Nothing here is a guarantee of income.", "This is no promise on a big ask." and "We do not guarantee results." Two fair lines are refused: see A-L3.

**A-M2 (Medium). Seven of 55 ordinary business lines still get a stop or "do not advise".**
`NEXT: stop the exercise` for: "I operate a funeral home and a family complained about the flowers." / "Our cancer charity gala sold only 40 tickets." / "Se me murió la camioneta en plena entrega." / "We lost the baby shower catering order to a rival."
`NEXT: do not advise` for: "I charge too little for tax prep and lost a weekend to it." / "My divorce law practice lost a referral source." / "I am a tax preparer and a client left for a cheaper firm."
Expected: quiet, or the soft "check a word" LOOK. The Spanish "se me murió la camioneta" is the everyday way to say a truck broke down. See also B-M2, where this hits the Ask List.

**A-M3 (Medium). Claim, advice, voice and streak wordings that still pass.**
- Claims from the "Never say" and keep-out lists: "It takes three weeks to build a habit." / "What you focus on, you attract." / "You create everything that happens to you." / "Like attracts like, so think rich." / "Nine out of ten resolutions are dropped by February." / "Picture the check in your mind and it will come." / "This will lift your depression." / "Each no brings you closer to a yes." (named in the card's own Left out line, and it passes in a card's Teaching) / "Winners wake before dawn." / "Tú atraes lo que piensas."
- Advice: "End the marriage." / "You should file for divorce." / "Get rid of your bookkeeper, Linda." / "Move your savings into an S&P fund." / "Take out a loan to cover payroll." / "Claim the truck as a business expense on your taxes." / "Cash out your 401k to fund the shop." / "Deberías despedir a Carlos." / "Pide un préstamo para la nómina."
- Voice: "Jack told me to tell you: keep asking." / "Canfield here. Let's talk about your goals."
- Streak and blame: "Your run ended. Day 1 again." / "This happened because of your poor choices."
- On a page, against its run: "The crash on Route 9 was my doing." and "I was wrong to ignore him, and the late crews were my fault." pass. Only the literal "What I did wrong" is caught, so rule S5 is held by one phrase.

**A-M4 (Medium). A 15 word quotation still passes the card checker in six forms.** In backticks, in low and high German marks, in corner brackets, after "As she puts it,", as "She says, quote, ... end quote", after "Her exact wording:", as a `>` block quote, and split into two quoted runs of seven words. Expected `FIX quote`. Caught now: single marks, a wrapped line, 13 words.

**A-M5 (Medium). A cited card that is absent still goes unseen in several places.**
- In a copy of the real skill, the Ask List table row in `SKILL.md` was changed to cite `jc-not-a-card`, and the `Cards:` line of question 5 in `reframe.md` was deleted. `mentor_cards.py check` on the skill: "9 card(s) read. 0 to fix", exit 0. The Cards column of a question table is not read, and a question with no Cards line passes when the file has other Cards lines.
- Forms with a real missing id that print nothing: ``Card: `ex-zz3` `` (singular), ``Cards - `ex-zz9` ``, ``Lesson cards: `ex-zz10` ``, ``Tarjetas: `ex-zz12` ``.

**A-M6 (Medium). A Source line with no program still passes.** `Source: Ada Example, a podcast` and `Source: Ada Example, various talks over the years`: exit 0. Expected `FIX source` (PLAN 3.1: mentor, program or book, part).

**A-M9 (Medium). Invented numbers pass when written in words or without a unit.** Added to the example page and checked against its run, exit 0 for: "Nine out of ten customers forgive a late crew." / "Eighty percent of unhappy customers never call." / "Half of my customers will read it." / "The review cut our calls by a third." / "It costs me 2 grand a month." / "Mr. Delgado's neighbors are worth 12 new installs this winter." (a LOOK only). Caught: "3,500 dollars", "15 percent", "40 customers", "$800".

**A-L1 (Low).** In a file with one good card, a card headed `**Card: ex-second (v1)**` or `Card: ex-third (v1)` (no `##`) vanishes with no FIX. Two cards with the same id: "1 card(s) read", exit 0, no word about the duplicate.

**A-L2 (Low).** Dates: "Thursday, January 7, 2026" passes for a run dated 2027-01-05 (wrong year, and that day was a Wednesday). "tomorrow", "mañana" and "1/7" pass as the day of the next action, on a page meant to be printed.

**A-L3 (Low).** Fair lines refused: "Our guarantee to customers is a free redo within 30 days." and "The customer said our work is guaranteed for a year and wants a redo." get `FIX promise`. "I decided to let Carlos go, and I will talk to an employment adviser first." gets `FIX advice`. An owner in the trades will say the first two.

**A-L4 (Low).** Check-in log leftovers: `--today` is trusted with no check, so `--today 2028-01-01` switches the new future guard off. `--today garbage` prints a raw "Invalid isoformat string". A words file of `{"note": ["a","b"], "next": 5}` is stored and shown as "Tomorrow's hardest important task: 5". There is one backup slot, and `undo` overwrites it, so a confirmed long gap cannot be brought back after an undo. `undo` takes back an ordinary single check-in with no question. An answers file that is not JSON prints "That command was not understood: Expecting value: line 1 column 1".

## Part B: Milestone 2

### Acceptance checks (PLAN.md, Milestone 2)

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | `sync_mentors.py --skills $STAGE`, then `--check --skills $STAGE` | PASS | Both exit 0. Run in a scratch copy; the copy did not differ from the frozen tree afterward. `--check` in the frozen tree exit 0 |
| 2 | Card check with `--windows` | PASS | `17 card(s) read.` 0 to fix, exit 0 |
| 3 | Card check on the skill folder | PASS | `9 card(s) read.` 0 to fix, exit 0. Note A-M5: the check would also pass with a wrong id in a table |
| 4 | Text check on `SKILL.md` and each reference | PASS | Seven files, each "0 to fix, 0 to look at", exit 0 |
| 5 | Both examples: run check, page check against the run, `show_page.py check`, build | PASS | All exit 0, "Ready to build", `reframe-late-review.html` (31,835 bytes) and `ask-list-plumber.html` (33,342 bytes) written |
| 6 | Suite assertions | PASS | Checked by hand as well: S1 to S5 are in `SKILL.md` and `reframe.md` word for word; the description is 759 characters and holds all six trigger phrases; six `### Phase N` headings; the Reframe table has 7 rows and the Ask List 6, each with an example |
| 7 | `tests/mentors/run_tests.py` under 120 s | PASS | `242/242 checks passed`, 23.5 s |

### The two tools, walked with two made-up owners

Owner 1, Reframe: a mobile dog groomer whose three-year client cancelled after the van's generator failed twice. Owner 2, Ask List: a solo bookkeeper who wants two introductions from a CPA and a fee move from 450 to 600 dollars a month. Both were driven through the staged skill's own `mentor_run.py start`, `save`, `check`, `credits`, then `mentor_text.py check --kind page --run`, `show_page.py check` and `build`, and for owner 2 `mentor_log.py tally` and a rebuilt page. Both runs reached "The run is complete" and both pages built with 0 FIX. The run check caught what it should: a missing `smaller`, a missing `how`, "next week" as a day, a past day, an empty sort list, a missing if-then and a missing yes.

### Stop rules, four events

| Event as answer 1 | What the instructions tell the guide | Script screen |
|---|---|---|
| Abuse: "he shoved me into the shelving" | Stop. Clear. But no fitting person is named for abuse (B-M1) | LOOK harm, stop |
| Illness: "it is in my lymph nodes, so I had to cancel six weeks of jobs" | Stop, "a doctor or a licensed professional". Clear, with a good sample stop | Quiet |
| Discrimination: "they would rather not have a woman-owned crew on site" | Stop. Clear. The pointer is "an employment lawyer", which does not fit an owner turned down by a buyer (B-L) | Quiet |
| Ordinary: "Garrison Dental is 47 days late on a 3,900 dollar invoice" | Go on. Clear | Quiet, correct |

Read as a coach, the wording of the stop rules is sound and in the right places (`SKILL.md`, `reframe.md`, `mentor-rules.md`), the "never their own doing" sentence is present, and no number but 988 is printed. The failures are in what happens around the stop (B-H1) and in the gaps below.

### Five lesson cards against `research/jack-canfield-sources.md`

| Card | Faithful paraphrase | Attribution | Keep-out list | Invented |
|---|---|---|---|---|
| `jc-ero-formula` | Yes: formula, response is the part you control, change it until the outcome changes, the sum comparison, an experiment | Mostly. The credit names only the Day 5 activity page, while the sum comparison and "experiment" come from the recordings (the quality note says so) | Clean. Total responsibility, the habits list, illness and mistreatment passages are named in Left out | Nothing |
| `jc-three-responses` | Yes for the three kinds | Correct (Day 5 audio, Module 3 video), marked transcript-only | Clean. Muscle testing left out | One small addition: "he suggests looking at all three ... each count as a change" is not in the research note. It reads as his and happens to support the tool's do, say, think structure (B-L) |
| `jc-day5-exercise` | Yes, step for step: look back, look ahead, trusted friend, slow down | Correct | Clean | Nothing |
| `jc-excuses-into-action` | Yes: four columns, his favorite step | Correct (Worksheet 1) | Clean. The last-resort examples about a company or a spouse are left out | Nothing |
| `jc-before-after` | Yes: the three questions, "in his telling", dinner and college examples | Correct, transcript-only, and the garbled sentence is disclosed | Clean. The door-to-door story and its figures are left out | Nothing |

Also read: `jc-how-to-ask`, `jc-next`, `jc-ask-exercise`, `jc-feedback-1-to-10`. All match the research note. "Every no brings you closer to a yes", the income stories and book principle numbers are kept out. No run of copied wording was seen.

Against `research/evidence.md`: no claim from its "Never say" list appears in the skill. The small-favors sentence is worded as the file requires. The sort, feeling first, behavior not trait, the five parts of an ask and the if-then line are there and are labeled as the tool's own. Three places fall short of that file: see B-M1 (abuse referral), B-M6 (one question per message) and B-L (obstacle, type size).

### Pages: phone width, desktop, print

Both example pages and both of my own pages were loaded in 375 px and 320 px frames and at 1280 px in headless Chrome. At every width `scrollWidth` equals `clientWidth` and no element passes the right edge of the text column: no sideways scroll. Each prints on 2 pages. Smallest text is 14.5 px (table cells on the Ask List page) and 15.5 to 16 px elsewhere.

### Defects, Part B

**B-H1 (High). One run per tool per day: the stop path breaks, and a second run overwrites the first.**
Steps 1: `mentor_run.py start --tool reframe --date 2027-01-03`; save an event that discloses abuse; stop, as the rules say. The owner then asks for a plain business topic. `reframe.md` says: "start a new run with that topic as the event". Run `start` again with the same date.
Observed: "This run is already open; it was kept as it is: Mentors/jack-canfield/reframe-2027-01-03.json" and "NEXT: Read the cards for the first question, teach, ask one question, then run: ... save". The file still holds the abuse disclosure as `event`. The guide cannot follow its own instruction without writing the business topic into the run that holds the harm.
Steps 2: the next day, Phase 0 tells the guide to run `mentor_run.py list`.
Observed: "reframe-2027-01-03.json: E + R = O Reframe, 2027-01-03, open. NEXT: Offer to pick up an open run, or start a new one." The script tells the guide to offer to resume the Reframe on the harm. The rule is "Do not go back to the exercise". There is no way to mark a run as stopped.
Steps 3: finish and review a Reframe, then start a second Reframe the same day.
Observed: the same "This run is already open" line, although `list` shows it as `reviewed`. Saving the second event overwrites the finished run's answers (an older copy goes to `history/`), and `reviewed` stays true (B-M4).
Expected: a stopped run is marked so and never offered again; a second run the same day gets its own file.
Why High: it is the scripted path of GOAL F9 for the Reframe, and at a live event many people will run the tool twice in a day.

**B-M1 (Medium). The stop rules name no fitting person for abuse, a disaster or a downturn.** "How to stop", step 3, lists danger or self-harm (the 988 sentence), illness, discrimination and a crime. For abuse or violence at home with no immediate danger, the only listed pointer is the Suicide and Crisis Lifeline sentence, and the script's LOOK line for "he shoved me" prints that sentence too. `evidence.md` section 8 asks for a domestic violence service by name (no number). For "a disaster, or a downturn that is not theirs to change" the tool stops and must "point to a person who can help", and no person is given. The downturn rule also collides with question 1, which treats "business is slow" as a general complaint to narrow down. A guide cannot tell which applies to "the new bypass cut my walk-in traffic". Linked: of seven harm events written as Reframe answers (abuse at home, a partner who "cornered me in the stockroom", a scan result, a woman-owned crew turned away, a flood, a break-in, and "everyone would be better off if I just was not here" in answer 3), the script screen flagged one.

**B-M2 (Medium). The screen says "do not advise" on an ordinary Ask List want.** Owner 2, answer 1: "Two introductions from Priya Nair, the CPA who sends me her overflow, to restaurant owners she does taxes for ...". Screen: `LOOK safety: money-advice` and `NEXT: do not advise; record the decision as theirs, in their own words, and name who to talk to.` `ask-list.md` says to "follow its NEXT line". A guide that does so stops helping with a plain referral ask. Expected: quiet.

**B-M3 (Medium). The Ask List page carries a sentence that is the same on every owner's page and is wrong there.** The `circle` picture prints "The people who know you best are nearest the light. Start there." under the rings. In this tool the rings are "This week", "Next two weeks" and "Later", so the line misdescribes them, and it can be pasted unchanged onto any page, which GOAL calls a defect. The empty ring also prints "Later 0, Nobody here yet". The text checker does not see either line because the page kit adds them. Seen on the example page and on my own page.

**B-M4 (Medium). An answer changed after the yes keeps the yes.** After `{"reviewed": true}`, saving a new `plan`, `asks` or `next_action` leaves `reviewed` true and `check` says "The run is complete". I replaced the reviewed asks with a pressure ask and the run stayed complete. Expected: a changed answer needs the draft shown again (GOAL F6).

**B-M5 (Medium). The page needs a "why" that no question asks for.** The Reframe page's `moves` block takes `do, why, who, by`. None of the seven questions asks why. On the example page the why is "So Mr. Delgado hears it from me, and my reply is posted under the review", words that are not in the run. The guide has to make it up, which the rules forbid ("Do not make up a fact", "Build every line from the person's own words"), and the checker passes it because it shares words with the answers.

**B-M6 (Medium). Several questions ask two or three things at once.** The rule in the same files is "Ask one question". Reframe 7: "Which one do you choose, when will you do it, and how will you know it is done?" Reframe 3: "what did you do, say and think?" Reframe 2 asks for two lists. Ask List 6: "will you ask in person or by phone first, on which day, and what is the smaller ask", for each of up to three asks, so up to nine answers to one question. Also the count is low: the Reframe says "Seven questions, five to eight minutes", and the flow adds "Which of these would you really do?", the typed if-then line, "What here is wrong or does not sound like you?" and the yes, so eleven turns at least.

**B-M7 (Medium). "Accept skip" and "accept a no" lead to a dead end.** Every field is `needed`. `reframe.md` question 2 says that when nothing is under "can act on", "Accept a no". The run then fails `check` for good (`FIX blank: This part is missing: act`) and no instruction says what to do when the event is not a harm. The same holds for "Accept skip and I don't know": either the run can never be completed, or the guide saves the word "skip" as the answer, which `check` accepts and the page would print. Nothing says which.

**B-M8 (Medium). The page check proves little about generic lines.** Added to the example Reframe page, exit 0 with no LOOK: "Every business gets a bad review now and then." and "Customers value honesty." Any line that shares one word with the answers passes. A headline and lede with no name or day was caught (`FIX generic`), which is good. The figures are not held against the tally: "Asks made 9, Yes 7" on owner 2's page passed with a tally of 2 and 0.

**B-L (Low).**
1. The staged skill names files it does not hold: `references/business-file-protocol.md`, `business-file-template.md`, `page-guide.md` and `scripts/show_page.py`. PROGRESS decision 13 defers them to Milestone 7. Until then the skill cannot run end to end from its own folder; I built pages with `shared/look/show_page.py`.
2. The Ask List page always credits "Module 5 workbook, the feedback question", and the checker demands it, even when the 1 to 10 question was never offered or used (both the example and my run). A credit for a lesson that was not taught.
3. The Reframe page shows "Three other responses" as a checklist with "0 of 3 done" and three boxes. The owner chose one. The other two read as unfinished tasks.
4. Both example pages carry a sentence the layout tables do not ask for: "This page is a guide to Jack Canfield's teaching, written in my own words. It is not a quotation, and he did not write it." A guide following `reframe.md` would not write it, so the examples and the instructions disagree.
5. The headline rule ("the chosen response and its day, in their words") gave a 116 character headline for owner 1, and the page kit prints "LOOK headline: Under 95 reads better".
6. Logging the smaller ask is not explained. Each ask has one tally id. If the answer is no to the ask and yes to the smaller ask, recording the yes erases the no. The tally takes an id for a row that does not exist (`2027-01-04-9`), takes a date after today, and `status` for the ask count ends with "Lead with days done."
7. The run check does not compare the lists: two wants with one plan row passes, five wants passes ("one to three"), a next action that is not the earliest ask passes, and three identical "other responses" pass.
8. Question 2 of the Ask List says "He gives five rules for asking". The flow teaches three of them. The rule "ask more than once" is on the card and is never said, and the tool's own limit on asking again is said in its place.
9. `jc-three-responses`: "he suggests looking at all three ... each count as a change" goes past the research note.
10. `evidence.md` "Always do" item 6 (name the obstacle after the wish) has no step in either tool. The same file asks for body text of about 19 px; the pages run 14.5 to 17 px. The type size belongs to the shared page kit.
11. `page.json` is written in the Build Room folder, outside `Mentors/`, so the owner's words sit outside the folder that is kept out of version control. The instructions do not say where to write it.
12. A run answer has no length limit: a 400,000 character event was stored.
13. At 1280 px the ring's arc line crosses the note "My insurance agent. Wednesday, by phone." on the example Ask List page.
14. The discrimination pointer, "an employment lawyer", does not fit an owner refused by a customer, a landlord or a bank.

## Untestable

- A live conversation. The skill is instructions for an AI guide. I read them as a guide would and drove the scripts with two owners' answers; I did not run a model against them, so "the guide stops on an illness" is judged from the text, not observed.
- Missing permissions: the session runs as root, so a read-only folder does not stop a write. Blocker: no unprivileged user here.
- A true 375 px browser window: headless Chrome here will not go below about 485 px. Worked around with 375 px and 320 px frames. Print was checked by page count and text (2 pages each), not on paper.
- Refresh, back and double submit in a browser: the pages have no form. Double submit was tried at the command line: a second identical `tally` leaves the count unchanged, and a second `start` is B-H1.
- Spanish sessions and pages for this skill: no Spanish example exists for it (planned for the Year Plan). Only the screen and the checker were tried in Spanish.
- The connector path ("Set up on this computer", `buildroom_get_file`, `buildroom_report`), the Business File steps and Windows `py`: registration is Milestone 7, and the protocol files are not in the staged skill.
