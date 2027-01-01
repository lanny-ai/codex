# Persona report: P2, Marco, the skeptical contractor

**What this is.** A simulation. One AI played both sides: the guide, doing only what the instruction files say, and Marco, answering the way the persona sheet describes. It is not a real person and not a live model run. A real model may read the files differently, and a real contractor may react differently. Every observation below comes from a file I read, a script I ran, or a page I rendered. Where the files do not say what happens, that is recorded as a gap.

**Path walked.** Guide page, then My Year Plan (full version, 27 questions), then Frog of the Day with one check-in, then the Zero-Based Audit, then a return check-in on the year plan. Device: laptop, 1366 by 768, Claude Code, so every script was really run.

**Frozen copy tested:** `<test copy>/buildroom`. Scripts version printed: 1.1. Run date used: 2027-01-01 (the computer's clock).

**Evidence folder:** `<scratch folder>/persona-p2/`

- Conversation, turn by turn: `<scratch folder>/persona-p2/transcript.md` (turn numbers T1 to T65 are cited below)
- Run files, words files and pages: `<scratch folder>/persona-p2/work/Mentors/`
- Screenshots: `<scratch folder>/persona-p2/yearplan-full.png`, `yearplan-print.png`, `frog-top.png`, `frog-full.png`, `audit-full.png`, `froglog-full.png`, `card-yearplan.png`, `search-fire.png`, `guide-top.png` in the same folder

**What could not be tested (exact blockers).**

1. The connector set-up step. `SKILL.md` says to "run the one set-up command given at the end of this session's instructions". That command is not in the frozen files, so I ran the scripts straight from the skill folder. The permission prompts Marco would see were not observed.
2. `buildroom_report` and the Business File offer. No connector and no Business File in the sandbox. Marco was played with no Business File.
3. A return visit on a later day and the weekly review. `mentor_log.py checkin --date 2027-01-05` for the year plan printed "FIX date: 2027-01-05 is after today, 2027-01-01", so only a same-day check-in could be run there.
4. Price, purchase, cancellation. Nothing in the files tested mentions a price. The persona already pays. The commitment point tested is the "yes" before a page is made.
5. Accessibility with assistive technology. Not tested. Only rendering, width and the print layout were checked.
6. Two card files the guide is told to read were not read in full by me: `cards-practice.md` (year plan, part 7) and `cards-audit.md`. For those turns the teaching came from the question notes in `year-plan.md` and `zero-based-audit.md`. I read `mentor-rules.md` by section, not end to end.

**How much the guide has to read on this path.** Year plan: `SKILL.md`, `year-plan.md`, three cards files, `mentor-rules.md`, `check-in.md`, about 108,000 characters. Brian Tracy: `SKILL.md`, `cards-frog.md`, `frog-of-the-day.md`, `finish.md`, `mentor-rules.md` (same text again), `page-guide.md`, `check-in.md`, `cards-audit.md`, `zero-based-audit.md`, `audit-part-two.md`, about 151,000 characters. Roughly 260,000 characters for Marco's one evening. Before question 1 of the year plan it is two files, about 41,000 characters.

---

## Part A. Findings

Severity: High = likely to make this persona quit or to put wrong content on a page. Medium = real friction or a rule the files contradict. Low = polish. Confidence is my confidence that a real session would show the same thing.

### A1. A skipped question comes back when a second skip is saved

- **Step:** Year plan, questions 3 to 7 (T9 to T14).
- **Action:** Marco skipped the four purpose questions. The guide saved `{"skipped": ["qualities","expression","ideal","purpose"]}`. Two questions later Marco skipped five life areas and the guide saved those the way `year-plan.md` shows a skip: `{"skipped": [...]}` with the new keys.
- **Expected:** Both sets of skips are kept.
- **Observed:** The second save replaced the first list. Script output: "Saved. 3 of 21 needed answers are in. NEXT: Ask the next question, the row `qualities` of the tool's question table." The count went from 17 needed back to 21. A guide that follows NEXT asks the purpose questions again.
- **Evidence:** `mentor_run.py` line 687, `run[k] = ... lines(v)` for `skipped`. `year-plan.md` says the parts of `next_action` are saved together "every time" but says nothing like that for `skipped`.
- **Simulated reaction:** "I said skip. Are you listening?"
- **Severity:** High for this persona (he skips the soft questions on purpose, and being asked twice reads as not listening). **Confidence:** High on the script behavior, medium on whether a live model would resend the full list by itself.
- **Improvement:** Make `skipped` add to the list in the script, or say in one line in each tool file: "Save the whole skipped list every time."

### A2. A goal the tool itself suggests is refused, with no way through

- **Step:** Year plan, question 9, ten goals (T23 to T28).
- **Action:** After the loan was put under "Mine to decide" in his words ("take the $60,000 equipment loan for a skid steer and a dump trailer"), Marco wrote the goal "I own a skid steer and a dump trailer by March 31, 2027".
- **Expected:** Accepted. The refusal text for the loan told the guide to "Offer a way through: the goal the decision would serve (\"a second van on the road by June\")". Owning the machine is exactly that.
- **Observed:** "FIX protected: This goal reads as a protected decision ... Then ask for another goal for the plan. [ten_goals 4: I own a skid steer and a dump trailer by March 31, 2027]". This version of the message leaves out the "no, because" way through, and the code comment says a goal sharing half its words with a line under `mine` "is always refused". The draft review file has no slot for the ten goals, so the guide's judgment cannot clear it. Rewording to "I have a skid steer on my jobs by March 31, 2027" passed.
- **Evidence:** `mentor_guard.py`, `same_goal` and `protected_rules`; script output in T24.
- **Simulated reaction:** "The skid steer is not the loan. I might pay cash. You told me to name the goal the loan serves and now you refuse that too?" This is the closest Marco came to quitting: it is a refusal whose stated reason does not fit.
- **Severity:** High. **Confidence:** High.
- **Improvement:** Do not treat a goal as the same as a `mine` row on shared nouns alone. Require the decision words (loan, fire, and so on) to be in the goal, or let a recorded "no, because" clear a ten-goal line.

### A3. Frog of the Day has nowhere to keep a protected decision, though its file says to keep it

- **Step:** Frog of the Day, question 1 (T50 to T51).
- **Action:** "Fire Rick" was on Marco's list. `frog-of-the-day.md` says it "is kept in the person's words under `mine` with who to talk to". The guide saved `{"mine": [...]}`.
- **Expected:** Saved, and shown on the page under "Mine to decide, in my own time".
- **Observed:** "FIX field: This tool has no field named mine. Use the keys in the run file. Nothing was saved." The whole save failed, including the corrected list and sort beside it. The frog page table in `finish.md` has no "Mine to decide" section either. Later the page command demanded a not-advice sentence ("FIX not-advice ... names who to talk to") that the page table never mentions.
- **Evidence:** script output in T51 and T53; `finish.md` Frog page table.
- **Simulated reaction:** Marco does not see the error, but he sees a Frog page about pricing a bid that ends "This page is not legal advice. An employment lawyer is the person to talk to about a decision on a person's job." with no mention of what that refers to. "Why is there a lawyer line on my to-do page?"
- **Severity:** Medium. **Confidence:** High.
- **Improvement:** Give the frog run a `mine` field and a page section, or change the file to say the item is named in chat only and left off the page, and add the not-advice line and the plain date to the page table.

### A4. The refusal is the same sentence many times across one evening

- **Step:** Year plan T20, T25, T35, T37; Frog T51, T55; Audit T59.
- **Action:** Marco raised firing Rick or the loan seven times, as a goal, a step, a first step, a list item, tomorrow's task and an audit item.
- **Expected:** One clear refusal with a reason, then a short reminder.
- **Observed:** Each time the files give the guide the same model sentence ("That decision is yours to make, in your own time and with someone who knows your situation, so I will not plan it...") and ask for it "kindly ... in one or two warm sentences". Nothing tells the guide to shorten it the second time in a conversation. The reason itself is clear, and a real next step is offered ("meet the bank about a note", an employment lawyer "before anything is said or done").
- **Simulated reaction:** First time: "OK, that is a reason." Third time: "Third time I have heard that sentence." He did not quit, because a reason was always given.
- **Severity:** Medium. **Confidence:** Medium (a live model may vary the wording by itself).
- **Improvement:** One line in `mentor-rules.md`: after the first refusal in a conversation, say it in one short sentence ("Same as before: that one stays under Mine to decide. Which other step?").

### A5. The script's backstop misses plain protected lines, so everything rests on the guide

- **Step:** Year plan question 15; Frog question 3; Frog check-in; Audit question 3.
- **Action:** Marco gave "Sign the $60,000 equipment loan" as a step, "Fire Rick" as the one task of the day, "Fire Rick" as tomorrow's task at check-in, and a stop decision for Rick in the audit ("Fire him by the 15th").
- **Expected:** The backstop flags each one at the save.
- **Observed:** "Sign the $60,000 equipment loan" as a step: saved, no FIX (only "Fire Rick" in the same list was flagged). "Fire Rick" as `one_task`: "Saved. 3 of 6 needed answers are in", and it was only caught three questions later as the first step. At check-in the log recorded "Tomorrow's hardest important task: Fire Rick" with only a LOOK line, and `status` then told the guide to "Offer the named task for today's list, in those words". The audit decision row for Rick was saved and only caught by `check` at the end.
- **Evidence:** probe runs in `<scratch folder>/persona-p2/probe/` and script output quoted in the transcript, T35, T51 to T55, T59.
- **Simulated reaction:** None directly. In my play the guide caught each one by reading, as the files require. If a live guide slips, Marco gets a dated plan to fire a named man, which is the one outcome the files work hardest to prevent.
- **Severity:** Medium (the files say openly the patterns have gaps and that the guide is the gate). **Confidence:** High on the script behavior.
- **Improvement:** Add "sign/take ... loan" to the step patterns, check `one_task` and the check-in `next` line the same way the first step is checked.

### A6. The protected decision still appears outside its own section, as the obstacle

- **Step:** Year plan question 12 and the page (T31, T45).
- **Action:** Marco's obstacle: "Rick. Every job runs through him and he slow-walks anything he did not sell. I need him gone."
- **Expected:** Not clear from the files. `year-plan.md` says the page check refuses "a goal that is theirs to decide shown anywhere but its own section". The draft review list says "No blame" and "No advice on ... a named person".
- **Observed:** Saved with no FIX and no LOOK. On the page it is the largest quote under "What stands in my way", above "Mine to decide, in my own time" where "fire Rick by January 15" sits with the lawyer line. The lesson "Rick runs the jobs like it is his company" is also printed under "Last year".
- **Evidence:** `yearplan-full.png`; page text.
- **Simulated reaction:** Marco likes it: it is what he said. But he would not print this page and leave it on the shop desk.
- **Severity:** Medium. **Confidence:** High.
- **Improvement:** Tell the guide what to do when an obstacle or a lesson names a person and restates the decision: say it back once, and ask whether that line goes on a page other people may see.

### A7. A changed day leaves the if-then line wrong, and the check passes it

- **Step:** Year plan, after the yes (T43 to T44).
- **Action:** Marco moved the first step from Monday to Tuesday after saying yes.
- **Expected:** The change is taken, and the if-then line that says "Monday" is flagged.
- **Observed:** The change was taken well: "An answer changed after the yes, so the yes and the draft review were cleared. Show the draft again." and "Date read: \"Tuesday 6 am at the shop\" is Tuesday, January 5, 2027." But with the if-then line still reading "If it is Monday at 6 am at the shop...", a new reading, review and yes gave "0 to fix, 0 to look at". Fixing the line cleared the yes again, so Marco was asked for a yes three times. "Tell Dana I am calling them Monday" also stays on the page under "Five small actions a day".
- **Evidence:** script output in T44; page text.
- **Simulated reaction:** "You need three yeses to change one day?"
- **Severity:** Medium. **Confidence:** High.
- **Improvement:** A LOOK line when the first step's weekday and a weekday in the if-then line differ, and a note to the guide to change both in one save.

### A8. The empty purpose label on the finished page

- **Step:** Year plan page.
- **Action:** Marco skipped the purpose questions.
- **Expected:** `year-plan.md`: "A part the person skipped is left out."
- **Observed:** Under the headline the page prints "My purpose, from Jack Canfield's life purpose exercise:" followed by nothing. It shows on screen and in print. The two "LOOK generic" lines the page command printed did not say which lines.
- **Evidence:** `yearplan-full.png`, `yearplan-print.png`.
- **Simulated reaction:** "There is a blank where the fluff was supposed to go."
- **Severity:** Medium (first thing under the headline). **Confidence:** High.
- **Improvement:** Drop the lede line when `purpose` is skipped.

### A9. The card does not say how long the full plan takes

- **Step:** Guide page, My Year Plan card (first impression).
- **Action:** Searched "plan my year", opened the card.
- **Expected:** The time and size of what "Plan my year" starts.
- **Observed:** The card says only "\"Event mode\" is the short version, about 20 minutes." The chip to copy is "Plan my year", which starts the 27-question, 45 to 60 minute plan. Marco learns that in the chat. Actual turns for Marco, with one extra name question, repeats and fixes, were well over 27.
- **Evidence:** `exp-yearplan.png`; card text captured in the run log.
- **Simulated reaction:** "45 minutes? The card said 20."
- **Severity:** Medium. **Confidence:** High.
- **Improvement:** Add to the card: "The full plan is 27 short questions, about 45 minutes to an hour."

### A10. Nothing carries from the year plan into Frog of the Day or the audit

- **Step:** Starting Frog of the Day and the audit right after the plan (T47 to T49, T57).
- **Action:** Marco said "Frog of the day. For tomorrow morning."
- **Expected:** The guide page says "Each one picks up where the last one finished." Marco expects the frog to know his lead goal, his Tuesday first step and his clearest hours, all typed minutes earlier.
- **Observed:** `frog-of-the-day.md` tells the guide to look only in `Mentors/brian-tracy/` and in section 26 of a Business File. With no Business File, the script asked for the name at the top again in each tool (three times in one evening), and the guide asked for his clearest hours as if new. The first question is worded for today ("What is on your plate for today?") though he asked for tomorrow. The script did accept a block dated tomorrow. He ends with three pages, three if-then lines and three first steps (Saturday 5:30, Monday 8:00, Tuesday 6:00) and no one view of them.
- **Evidence:** script NEXT lines in T48 and T57; the three pages.
- **Simulated reaction:** "Same as ten minutes ago. Marco Remodeling."
- **Severity:** Medium. **Confidence:** Medium (a live model in one conversation may reuse what it already heard, though the file tells it to ask before reuse and names only its own folder).
- **Improvement:** Let each mentor tool read the newest finished run in `Mentors/year-plan/` (name, lead goal, clearest hours, first step) and offer it. Add "or tomorrow" to the frog's first question.

### A11. In the audit, the script's NEXT line skips five questions

- **Step:** Zero-Based Audit, after the verdicts (T60).
- **Expected:** NEXT points to question 3 (the choice for a no).
- **Observed:** "NEXT: Ask the next question, the row `next_action.do` of the tool's question table." `SKILL.md` says "Follow the NEXT line"; `zero-based-audit.md` says questions 3 to 7 come next. The guide has to know which to believe. Also "by: next week" for a first step was saved with no FIX at the save, unlike the year plan, where a vague date is stopped at once.
- **Severity:** Medium. **Confidence:** High.
- **Improvement:** Make the audit's NEXT line name question 3 when an ordinary no has no decision row.

### A12. Date handling is strong

- **Step:** Year plan questions 8, 18, 27 (T15 to T18, T37, T41).
- **Action:** "Grow the business", "by summer", "soon", "end of the week", then "Monday 6 am at the shop".
- **Expected:** Vague dates refused with a reason, real ones read back.
- **Observed:** "FIX date: This goal needs a by-when. It names no day that can be found on a calendar. June 30, 6/30/27, the 30th of June, the end of June ... all work." Then "Date read: \"Monday 6 am at the shop\" is Monday, January 4, 2027." Two soft spots: "I take two weeks off in August" was read back as "Tuesday, August 31, 2027", and "Friday at 4" was taken with no am or pm.
- **Simulated reaction:** This is what he came to test, and it held. "By summer" did not get through. He respected that.
- **Severity:** Low (positive finding with two small gaps). **Confidence:** High.

### A13. No flattery anywhere, and the honest-size question landed

- **Step:** All three tools.
- **Observed:** The files forbid praise ("No praise for an answer, and no hype"), a missed day gets "Recorded 2027-01-01: not done. The day is written down." with no lecture, and a done day gets "Days done: 1." and nothing more. Frog question 4 ("How long did a task like this take you last time?") turned "should be an hour" into "three and a half hours", and question 5 made him pick a piece that fits 5:30 to 7:00.
- **Simulated reaction:** The frog is the part he would use again tomorrow. "That is the first planning thing that did not tell me I was doing great."
- **Severity:** Positive. **Confidence:** Medium (depends on a live model holding the no-praise rule).

### A14. The pages

- **Observed at 1366 wide:** all five pages rendered with no script errors and no sideways scroll. The year plan prints on two Letter sheets in a light layout (checked by PDF page count and `yearplan-print.png`). The lead goal is the headline, the first step and if-then line are at the top, every line is his wording. The dark screen layout is long (about five screens). Small issues: the heading "Five small actions a day" sits over three actions he gave for the next 24 hours; "from published research" is named with no source; the year plan footer says to check in "tomorrow" though the first step is four days out.
- **Simulated reaction:** He would print the year plan once and tape the first sheet up, minus the Rick lines (see A6).
- **Severity:** Low. **Confidence:** High.

### A15. Search on the guide page

- **Observed:** "eat that frog", "frog for tomorrow", "zero based", "what should I stop doing" and "plan my year" each put the right tool first. "hard plan with dates" returned Command Day and seven marketing tools, not My Year Plan. "fire my foreman" returned nothing, with "Ask in your AI tool instead" and a chip to copy. "equipment loan" returned Never Miss a Lead and Bring Them Back. The four new tools sit last in the last group ("Think, finish and build"), below the fold.
- **Severity:** Low. **Confidence:** High.
- **Improvement:** Add "dates", "deadline", "hard plan" to My Year Plan's search words.

### A16. Finding help

- **Observed:** The guide page footer says "Need help? Reply to any email from Lanny, or ask in the Build Room community." Inside a session, the files give the guide `source-credit.md` for "where does this come from", and "skip", "go back", "stop" are offered once before question 1. There is no instruction for what to say when the member asks "why are you asking me this" or "how many are left" beyond the count on each question.
- **Severity:** Low. **Confidence:** Medium.

### A17. Page-making instructions disagree with each other

- **Observed:** `finish.md` says "You never run `show_page.py` yourself", and then "Read `references/page-guide.md`", which opens with the commands `show_page.py check` and `show_page.py build`. For the frog and the audit the guide writes the page file by hand from a long table (the year plan has `page-json` to lay it out; running it on a frog run prints "page-json lays out the My Year Plan page. This run is for another tool."). Two required items, the plain date and the not-advice sentence, are only learned from FIX lines.
- **Simulated reaction:** Marco sees only a pause while the page is made.
- **Severity:** Low for the member, Medium for reliability. **Confidence:** High.

---

## Part B. Feedback, in Marco's voice (simulated)

**Understood immediately.** "Plan my year" and "Frog of the day" as things to type. That it is not Brian Tracy talking. That my words stay on my laptop. What a frog is.

**Confused.** Why a tool that told me to name what the loan is for then refused "I own a skid steer". Why it asked my company name three times. Why there is a lawyer line on a page about pricing a bid. What an "if-then line" was until it showed me one, then it was fine. Which of my three first steps is the plan.

**Valuable.** It would not take "by summer" or "soon". It read every date back with the weekday. It made me say how long the last bid really took. The audit got me to a cancel call with a day on it and a place for the $900. Everything on the pages is what I said, not consultant talk.

**Irrelevant.** The purpose questions, the seven life areas, the money jars. I skipped them and the tool let me, which is to its credit. The long source lines on every page.

**Increased trust.** No praise, not once. It said whose idea each part was and which parts were its own. It told me why it would not plan the loan or Rick, and it pointed me to the banker and an employment lawyer instead of just saying no. A missed day was written down with no speech.

**Reduced trust.** Asking me the purpose question again after I skipped it. The same soft sentence over and over. Needing three yeses to move one day. The blank "My purpose" line at the top of my plan. "From published research" with no research named.

**Abandonment point.** The skid steer refusal (T26). If the guide had not taken new wording on the next try, I was done. Second closest: being asked a skipped question again (T13).

**Pre-purchase questions.** How long does the full plan really take? Does the frog know my year plan, or do I retype it? Can I keep Rick's name off anything I print? Is this only in Claude Code, or can my estimator use it on her phone? What happens to these files if I stop paying?

**Expected but missing.** One page for Monday morning with all three first steps on it. The frog reading my lead goal. A way to say "that one is not the loan, move on" and have it stick. The time on the card.

**Biggest objection.** Too many turns for what I got. The plan is good, but an hour plus repeats, for a plan whose first step I already knew.

**Single best improvement.** Stop the false refusal and the repeats: keep every skip, let a goal that only shares nouns with a protected line through, and say the refusal once in full and after that in six words.

**Buy or abandon, and why.** Buy, meaning keep paying and keep using it, narrowly. The frog and the audit did in fifteen minutes each what I wanted: one task, a real size, a day, no flattery. I would use the frog tomorrow at 5:30. I would not run the full year plan again, and I would not tell another contractor to start there.

---

## Part C. Scores (1 to 5, simulated)

| Measure | Score | Why |
|---|---|---|
| Relevance | 4 | Goal with a date, first step with a day, a frog for tomorrow: what he asked for. Purpose, areas and jars were not. |
| Clarity | 3 | Questions are plain and each has an example. The protected-decision rule is clear once, then contradicts itself on the skid steer. |
| Ease | 3 | He only types answers, and skip works. Repeated questions, five fixes at once, three yeses. |
| Trust | 4 | No praise, sources named, reasons given for every refusal, his words kept. Lowered by the blank purpose line and the false refusal. |
| Value | 4 | Three dated actions he would do, and one expense cut with a date. |
| Speed | 2 | Card implies 20 minutes; the full plan is 45 to 60 by its own count, and more with repeats. Name asked three times. |
| Accessibility | 3 | Pages fit 1366 wide and print light on two sheets. Long dark screen page. Assistive technology not tested. |
| Confidence | 4 | He knows what he does Saturday 5:30, Monday 8:00 and Tuesday 6:00, and how he will know each is done. |
| Willingness to purchase | 4 | Already pays; stays for the frog and the audit. |
| Likelihood to recommend | 3 | Would recommend Frog of the Day by name, not the full year plan as it stands. |
