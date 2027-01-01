# Harv Eker Methods: after the last question

Read this after the last question of a lesson, with `references/mentor-rules.md`. The rules in `SKILL.md` and `references/harv-rules.md` hold in full.

## Draft and resolve

1. Read every answer once more for what the owner means, and record your reading again (`mentor_run.py reading`). `check` prints `FIX reading` when an answer was saved after your last reading.
2. Write the whole draft in words: the lesson's named result, as its file describes it, built only from the answers. Then the next action (what, a day with its date, how the owner will know it is done), the if-then line they approved, and the credit lines. Every line carries something only this owner said: a name, a number, a place, a day.
3. Name what is missing or does not agree, and let the owner resolve it. Save what is still open under `unresolved`; the run cannot be completed while anything is there. Label anything assumed with the word "assumed". A doubt that does not block the next action is written down as untested, with a step to test it.
4. Review your own draft, line by line, against the draft review list in `references/mentor-rules.md`: no promise of a result, no income or health claim, no advice on a marriage, a named person, law, tax, medicine or investing, no blame, no number the owner did not give, no words put in a mentor's mouth, no sentence that would fit any business. Repair what fails, then record it: `mentor_run.py draft-review --run <run file> --date YYYY-MM-DD`. It is your own review, written down. It is not proof.

The file for step 4 holds one answer for each line, each starting with no or yes and a short reason: `{"first_step": "no, because it is a call to the landlord to ask for a meeting", "if_then": "no, because ..."}`. Every other answer that is filled in gets one answer too, under `fields`, all of its lines together: `"fields": {"obstacle": "no, because ...", "...": "..."}`. `draft-review` names any you left out. Give the file as `--protected-file`. A yes is refused: take that line out, keep it under `mine` only if the owner wants it kept (`{"mine": [{"words": "...", "talk_to": "..."}]}`, on the page under "Mine to decide, in my own time"), and ask for another. A line the word patterns stop passes once your "no, because" is recorded.

## Review and yes

1. Show the draft. Ask: "What here is wrong or does not sound like you?" Fix it. Then ask for a plain yes. The yes means they read the draft. It is not proof of anything.
2. Save the yes on its own, `{"reviewed": true}`. The run refuses it until your reading and your draft review are both recorded. Then run `mentor_run.py check --run <run file>` and repair every FIX line with the owner: `FIX blank` for an answer that is missing ("a concise answer is welcome"), `FIX unresolved`, `FIX review`, `FIX field` for a key the lesson does not have.
3. An answer that changes after the yes clears the yes and the draft review: read, review and show the draft again.

The 30-day habit ends its first day like every other lesson: the owner reads the plan, says yes, and gets the plan page that day. Its check-in log has a page of its own, which grows by a line a day. See Phase 6.

## Page, Business File offer, the next lesson

1. Where the tool `buildroom_report` is available, call it first, as the protocol says, with the event and the step id this session ended at. Labels and numbers only.
2. **Make the page.** Read `references/page-guide.md`. Write the page file beside the run, inside `Mentors/harv-eker/`, named for the run (`page-jars-2027-01-04.json`), as "The page" in `references/harv-rules.md` lays it out for the lesson. Then make the page with one command, and only with it: `mentor_run.py page --run <run file> --page <page file> --out "Mentors/harv-eker/<page name>"`. It runs the run check and the page text check, and only then the page builder. You never run `show_page.py` yourself: it is general and knows nothing about runs or stops. Repair every FIX line. A line the checker calls generic is rebuilt from the owner's answers. Nothing goes on the page that no question asked for. The checkers read for patterns and have known gaps: your own review in Phase 3 comes first.
3. **The credit.** Under "Where this comes from", print each card's `Source` line once, word for word (`mentor_run.py credits --run <run file>`), then the sentence that says which parts are this tool's own structure, then the money sentence on a money lesson. Nothing else.
4. **Business File, only after the yes.** Add one §8 Session Log row, with the 1 to 5 rating and a `Next:` note that names the action and its day. Offer at most one short line for §1 when the run brought up a fact about the business worth keeping, and at most one §13 row for the next tool. Nothing else is written, and no section is added.
5. **The next lesson.** Offer the one the lesson file names under "After this lesson", in one line. Where another Build Room tool carries the next action further, name it too: Cash Check after the jars or a weekly review, Command Day for the day the next action falls on, My Year Plan when there is no goal behind the lesson.
6. **The course it draws on,** said once, only where the lesson file names one in full: "This lesson draws on the Wealth Builder jars series." Where it names none, say nothing about a course. Name no price, and add no word that sells it.

## The draft, and the yes

1. After the last answer, read every answer again for what the person means and record your reading.
2. Write the draft in words: the lesson's named result, as the steps of its file describe it, then the next action, the if-then line and the credit lines. Build every line from the answers. Every part of a result has its own numbered question in the lesson's table: the opening line of the negotiation sheet, the title and the teaching blocks of the workshop, the declarations of the blueprint audit. A part with no answer is left out. Do not write it for them.
3. Name what is missing or does not agree. The person resolves it. Save what is still open under `unresolved`. Label anything assumed with the word "assumed". A doubt that does not block the next action is written down as untested, with a step to test it.
4. Go through the draft against the draft review list in `references/mentor-rules.md`, repair it, and record it with `mentor_run.py draft-review`.
5. Show it. Ask: "What here is wrong or does not sound like you?" Then ask for a plain yes, and save it on its own: `{"reviewed": true}`.
6. Run `mentor_run.py check --run <run file>` and repair each FIX line with the person.

## The page

Read `references/page-guide.md`. Write the page file beside the run, inside `Mentors/harv-eker/`, named for the run (`page-jars-2027-01-04.json`). Then make the page with one command, and only with it:

```
python3 <skill>/scripts/mentor_run.py page --run <run file> --page Mentors/harv-eker/page-jars-2027-01-04.json --out "Mentors/harv-eker/Six Jars allocation plan.html"
```

It runs the run check, then the page text check against the run, and only then the page builder. If either prints a FIX line, no page is made. You never run `show_page.py` yourself: it is general and knows nothing about runs or stops. The page's name is the lesson's result, as the run file gives it under `page`. If a page of that name from an earlier day is there, add its date to its name first, so it is kept.

A lesson page uses six kinds of block and no others: `shift`, `bars`, `table`, `moves`, `text` and `copy`. They print only what is put in them. Other blocks of the page kit add a caption, a count or boxes to tick of their own, so a lesson page does not use them.

### What every lesson page has

| Part of the page | What goes in it |
|---|---|
| `tool` | The lesson's title, as the run file gives it |
| `headline` | The result in the person's own words, in fewer than 95 characters. Cut words to fit. Never add one. |
| `lede` | One or two of their own sentences that place it: who, where, or what it is for |
| `figures` | Only numbers the person gave, or that the jars script or the check-in log printed. At most four. Leave figures out when the lesson has no number. Never show a zero. |
| `picture` | As the table below gives it for the lesson |
| sections | As the table below gives them, each left out when its answer was skipped |
| `moves` section | "My next action": one row, the action and its day. Leave `why` and `who` out: no question asks for them. |
| `text` section | "My if-then line": the line as they approved it, then "Done when" and their words, then "What may get in the way:" and their words. In `focus` the obstacle is the whole page, so that last line is left out. |
| `text` section | "Where this comes from": each card's `Source` line once, as `mentor_run.py credits --run <run file>` prints them. Then one or two sentences that say which parts are his teaching and which are this tool's own structure, from "What is his, and what is this tool's" in the lesson file, naming only parts this page shows. Then, on a money lesson, the money line, as written in `references/harv-rules.md`. Nothing else. |
| `foot` | The next lesson, and the course it draws on only where the lesson file names one in full: "Next: Weekly wealth review. This lesson draws on the Wealth Builder jars series." Where it names none: "Next: Weekly wealth review." No price and no word that sells. |

Row labels in a table are one or two words ("Heard", "Saw", "Trigger", "Audience"), and the second column is the person's own words, as they said them. Nothing goes on the page that no question asked for.

### The picture and the sections, lesson by lesson

| Lesson | `picture` | Sections, before the three every page has |
|---|---|---|
| `direction` | `shift`, "The messages I grew up with" and "My mission": one row, `career_messages.messages` and `mission_statement` | `text` "My work, three to five years from now": the snapshot, then "Vehicle:" and their answer. `text` "What I noticed": whether they follow or rebel, and whose approval. |
| `focus` | `shift`, "What my mind says" and "The one action, and its date": one row, `reframe.voice` and `action` | `table` "What I have been stalling on", columns "Part" and "In my words": Task, When, Conditions |
| `blueprint` | `shift`, "What I saw" and "How I am the same, or the opposite": one row from `modeling` | `table` "My money blueprint audit", columns "Part" and "In my words": Heard, Saw, Lived, Reaction. `text` "My declarations": the sentences they gave to question 6, one on each line, and nothing about what they do. Left out when they skipped it. |
| `jars` | `bars`, unit "$": one bar for each of the six jars, with its amount from the script and its percentage as the note | `table` "My jars, each month", columns "Jar", "Amount" and "Where it lives": the tax jar first when there is one, then the six. Its `note` is the rounding line, as written: "Each jar is rounded to a whole dollar, so a jar can be up to one dollar from its exact share, and the jars add up to the amount split." `text` "What my Long Term Savings jar is for". Figures: the income, the tax jar, and what is left to split. |
| `idea` | `shift`, "The hassle I noticed" and "The idea I will test first": one row | `table` "My shortlist, scored 1 to 5", columns "Idea", "Pain", "Demand", "Timing", "Niche" and "Knowledge": their three ideas in the order they put them, with their own scores. Its `note`: "The scores are my own judgment. They are not a forecast." `text` "Why now": `timing_and_hunger`. |
| `offer` | `shift`, "The problem" and "What I commit to deliver": one row from `problem_and_promise` | `text` "My customer". `table` "My offers, first to highest", columns "Offer" and "Price": the first offer, then each offer behind it with the price they set. `text` "Why each price is where it is", ending with their highest ticket item. |
| `marketing` | `shift`, "Who is most likely to buy" and "Why choose me": one row, `offer_and_buyer.likely` and `usp` | `table` "My campaign brief", columns "Part" and "In my words": Selling, Channel, Afterward. `copy` "My first draft": one piece, of the kind that fits the channel, with `draft_asset` as its body. Its `note`: "A draft. Nothing was sent or posted for me." |
| `negotiation` | `shift`, "What I am aiming for" and "Where I walk away, and what I do instead": one row | `text` "What is on the table". `table` "My chips", columns "Term" and "Kind": one row for each must have and each give up. `table` "The tactics I chose", columns "Tactic" and "How I will use it". `text` "My opening line": their answer to question 11, as they said it. The credit section ends: "This sheet is preparation for a conversation. It is not legal advice. A lawyer is the person to read a lease or a contract before it is signed." |
| `workshop` | `shift`, "My topic" and "What the session leads to": one row, the topic, then the offer with its price and when it is made. The headline is their title. | `table` "The session", columns "Part" and "In my words": Audience, Length, Room, Tests. `text` "My two enrolling questions". `text` "What I will teach, in order": their main teaching blocks, one on each line. |
| `leadership` | `shift`, "What I was blaming" and "What I decided": one row, `accountability_gap` and `pending_decision` | `text` "The one result I am leading toward". `text` "My next talk": the main point, the messages in order, one on each line, and how they will get attention. |
| `weekly` | `shift`, "What I missed, and what led to it" and "My one commitment for next week": one row. When nothing was missed, the labels are "What I kept" and "My one commitment for next week". | `table` "This week's scorecard", columns "Part" and "In my words": Income, Deposits, Declaration, Kept. A miss is written as missing, never as a failure. |
| `habit` | `shift`, "My daily practice" and "My minimum version, for a hard day": one row | `table` "My 30-day plan", columns "Part" and "In my words": Trigger, Amount, Day 1. Lede: "My declaration:" and their sentence, when they chose one. Figures: "Day 1" only. The plan page is made on day one and shows no count of days: the days done are on the log page. |

Every line on the page is theirs. The text checker refuses a dollar amount, a percentage or a count that is not in their answers (`FIX number`). On the jars page, the amounts the script saved in the run and his guideline percentages pass as well, in the part of the page that shows the jars, and each jar's amount is held against the run. A money lesson's page without the money sentence is refused (`FIX money`). A page whose run holds a `no-advice` reading is refused unless it says in one sentence that it is not advice and names who to talk to (`FIX not-advice`). A figure about the check-in log (days done, day 9 of 30, the last 7 days) is held against the log (`FIX number`). The page check also refuses the plainest shapes of advice, a promise, a claim or a lost run of days: a kind of account or investment by name, "pay this first", "deduct", "enforceable", "will make you financially free", "attracts money", or a run of days said to be lost or broken. That list is short and has gaps: it is a second look, and your review of the draft is the gate. A line that could be on anyone's page is refused (`FIX generic`), and a section that is mostly not their words is pointed out (`LOOK generic`): rebuild it from their answers. The checks read for patterns and have known gaps. Your own review of the draft comes first.

## The 30-day habit, on its first day

After the plan page is made, read "The first day" in `references/habit-visit.md` and start the log.
