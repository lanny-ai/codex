# SOP: the mentor tools

Standard operating procedure. Written for a new employee who starts tomorrow and has never seen this project. Follow the numbered steps in order. Every command was run on a clean copy at commit `72311e0` before it was written here. The page was brought up to date for fix round 8, the commit after it; of its commands, only the test suite, the word table and the developer walk-through were run again then.

**Three rules before anything else**

1. You never merge, push or deploy on your own. The merge needs the owner's explicit word, every time.
2. You edit shared things in `buildroom/shared/mentors/`, never the copies inside a skill.
3. These tools are not yet proven with real customers. No live AI model has run them, and no native speaker has read the Spanish. Do not tell anyone otherwise.

---

## SOP 1: Your first day (set up and confirm)

1. Get a checkout of the repository and open a terminal in it.
2. Check Python: `python3 --version`. You need 3.9 or later. On Windows type `py` wherever this page says `python3`.
3. Go into the product folder: `cd buildroom`
4. Run the copy check: `python3 shared/mentors/sync_mentors.py --check`
   - Expected: it prints nothing.
5. Run the tests: `python3 tests/mentors/run_tests.py`
   - Expected last line: `768/768 checks passed`. Allow up to six minutes.
   - If two checks about printed sheets or the guide page search fail, Node or Playwright is missing. Tell your lead. Do not install anything without asking.
6. Run the build: `bash build-skills.sh dist`
   - Expected: 57 lines that start with `built`, then a line that starts `Done.`
   - One line with `SyntaxWarning` is old and harmless.
7. Read `USER-GUIDE.md` so you know what a member sees, then `ARCHITECTURE.md`.

[Screenshot: a terminal showing the last lines of the test run, ending with "768/768 checks passed"]

[Screenshot: a terminal showing the build output ending with the "Done." line]

---

## SOP 2: Operate (a normal day)

There is no server of ours to watch for member data. Your daily job is small.

1. Check for reports from members or the owner about something the guide said or did.
2. For each report, write down: which tool, which phrase started it, plain chat or computer, English or Spanish, and the exact words that looked wrong. Never copy a member's private answers into a ticket or a file in the repository.
3. Decide what kind of problem it is:
   - The guide said something it should not (a promise, advice, a teacher's voice, a wrong count or time): go to SOP 3A.
   - A teaching is wrong or badly credited: go to SOP 3B.
   - A script printed an error: go to SOP 5.
   - Someone was in distress and the guide handled it badly: tell the owner the same day. This is the most serious kind of report.
4. Once a week, run steps 4 to 6 of SOP 1 again, so a problem is found early.

[Screenshot: the four mentor cards on the Build Room guide page]

---

## SOP 3: Update

### 3A. Change or add a sentence the guide says (both languages)

1. Find the file. For the short year plan it is `skills/buildroom-year-plan/references/event-pass.md`, and its Spanish is `event-pass-es.md` in the same folder. The full table of which file holds what is in `ADMIN-GUIDE.md`, Procedure 2.
2. Make the English change. Plain words. No dash, no exclamation mark, no promise.
3. Make the same change in the Spanish file. Use "tú". Leave the note that no native reader has checked the wording.
4. Check both files:
   `python3 skills/buildroom-year-plan/scripts/mentor_text.py check <file>`
   - Expected: `0 to fix, 0 to look at.`
5. If the file you edited is in `shared/mentors/`, run SOP 3C.
6. Run the word-count table: `python3 -B tests/mentors/paths_checks.py`
   - Expected: no new row that says OVER. Four rows are already over and are the owner's to decide.
   - The short year plan has 4 words to spare. If your sentence pushes it over, cut the same number of words from the same file. Never raise a limit yourself.
7. Run the tests (SOP 1, step 5).

[Screenshot: the word-count table in a terminal, with the "Words now" and "Limit in the test" columns visible]

### 3B. Update a card of teaching

1. Open the card file in `shared/mentors/cards/` and find the card by its id.
2. Edit only the `Teaching` line (and `Left out` or `Boundary` if they must follow). Our own words. No quotation. No promise. Do not change the version number, the `Source` line or the id. Those need a developer.
3. Check it: `python3 shared/mentors/mentor_cards.py check shared/mentors/cards/<file>.md`
   - Expected: the number of cards read, then `0 to fix, 0 to look at.`
4. Run SOP 3C, then step 6 and step 7 of SOP 3A.
5. If the short year plan repeats this teaching in `event-pass.md`, change it there too, and in `event-pass-es.md`.

[Screenshot: one lesson card open in an editor, with the Teaching, Left out and Boundary lines visible]

### 3C. Re-sync the shared kit into the four skills

1. `python3 shared/mentors/sync_mentors.py`
   - Expected: it prints nothing.
2. `python3 shared/mentors/sync_mentors.py --check`
   - Expected: it prints nothing.
3. If it prints `ERROR ... was edited in the skill`, someone changed a copy. Move that change into the file in `shared/mentors/` that the message names, then start again at step 1.

### 3D. Change a script

Do not do this alone in your first weeks. A script change needs a version change, so that members' saved scripts are replaced. The steps are in `DEVELOPER-GUIDE.md` under "Changing a script: the version rule".

---

## SOP 4: Deploy

There is no deploy step for you to run. Read this section anyway, so you know what happens.

1. Finish the checklist "What must be true before a merge" in `ADMIN-GUIDE.md`. Every line ticked.
2. Send the owner a short note: what changed, which checks passed with their real numbers, and what is still open.
3. Wait for the owner's explicit word to merge. "Looks good" about something else is not that word. If you are not sure, ask.
4. The merge is made by whoever the owner names. You do not merge.
5. After a merge, the existing pipeline does the rest by itself. The hosting service rebuilds the connector from `main` when files under `buildroom/connector/` or `buildroom/skills/` change.
6. Members then get the new instruction files the next time they start a session. Members who use the scripts on a computer get new scripts only when the scripts version was raised.

Nothing in this work has been merged or deployed yet. The step after a merge (watching the pipeline and starting a session to see the new words) has not been done for these tools, so there is no verified screenshot or command for it here.

[Screenshot: the hosting service's deploy log after a merge, showing a successful build]

---

## SOP 5: Troubleshoot

1. Read the whole message. Every script ends with a line that starts `NEXT:`. It tells you what to do.
2. Find the message in the tables in `OPERATIONS.md`. The most common ones:

   | You see | Do this |
   |---|---|
   | `The date given is ..., and this computer's own clock says today is .... A run is dated today, so nothing was started.` | Use today's date. |
   | `FIX reading: An answer was saved after your last reading.` | The guide records its reading again, then the draft review, then the yes. |
   | `FIX damaged: plan-2027.json cannot be read.` | Run `start` again for that tool in the same folder. It puts back the last good copy. |
   | `FIX duplicate: 2027-01-01 is already recorded as done. Say "amend" to change it.` | Nothing, unless the member asks to change the day. |
   | `ERROR these differ from shared/mentors: ...` | SOP 3C. |
   | `FAIL  words: ... reads no more than 5,000 words before question 1` | Cut words on that path. |
3. Never open a member's run file and edit it by hand.
4. Never reopen a run that was closed at a stop. That is by design.
5. If many people report that a session would not start at the same moment, it is most likely the connector under load. That sits in connector code this work did not touch, and it has not been measured on the live service. Tell the owner. In a live room, bring people in by section.
6. If you cannot find the message, run the tests (SOP 1, step 5). If they pass, the scripts are as built and the problem is probably in how the guide followed the words. Write down exactly what happened and pass it to a developer.

[Screenshot: a script answer in a terminal with the FIX line and the NEXT line marked]

---

## SOP 6: Maintain (monthly)

1. Run SOP 1, steps 4 to 6.
2. Open `FUTURE.md`. For each owner decision, ask whether it has been settled. If it has, ask a developer to make the change it unlocks.
3. Check the four Brian Tracy cards that carry an `Internal:` note about an edition check. If the check has been done, a developer removes the note and corrects the card.
4. Ask whether a native speaker has now read the Spanish. Until the answer is yes, the honest notes stay in the Spanish files and nobody announces the Spanish as reviewed.
5. Ask whether a live run with a real model and real people has happened. Until it has, every description of these tools says so.
6. Look at the size of `skills/buildroom-year-plan/scripts/show_page.py`. It is 280,423 bytes, and the connector refuses a download over 300,000. The suite fails at 290,000. If it is close, tell a developer.

---

## Who decides what

| Decision | Who |
|---|---|
| Merge | The owner, in their own words, every time |
| Anything public that uses a teacher's name | The owner, after written consent from that teacher's company |
| Raising a word limit | The owner |
| Changing a card's source line, id or version | A developer, with the owner's knowledge |
| Changing a script | A developer |
| Fixing a sentence or a card's wording | You, following SOP 3 |
