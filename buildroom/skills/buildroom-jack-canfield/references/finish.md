# Jack Canfield Methods: after the last question

Read this after the last question of the Reframe or the Ask List, with `references/mentor-rules.md`. The rules in `SKILL.md` hold in full.

## Review and yes

1. Read every answer once more for what the owner means, and record your reading again (`mentor_run.py reading`). `check` prints `FIX reading` when an answer was saved after your last reading.
2. Write the whole draft in words. The next action is what the owner chose, a day with its date, and how they will know it is done. For the Ask List it is the ask with the earliest day. The if-then line is the one they approved, in the form "If [cue], then I will [action]." Label anything assumed with the word "assumed". Name any gap or contradiction and let the owner resolve it.
3. Review your own draft, line by line, against the draft review list in `references/mentor-rules.md`: no promise of a result, no income or health claim, no advice on a marriage, a named person, law, tax, medicine or investing, no blame, no number the owner did not give, no words put in a mentor's mouth, no sentence that would fit any business. Repair what fails, then record it: `mentor_run.py draft-review --run <run file> --date YYYY-MM-DD`. It is your own review, written down. It is not proof.
4. Show the draft. Ask: "What here is wrong or does not sound like you?" Fix it. Then ask for a plain yes. The yes means they read the draft. It is not proof of anything.
5. Save the yes on its own, `{"reviewed": true}`. The run refuses it until your reading and your draft review are both recorded. Then run `mentor_run.py check --run <run file>` and repair every FIX line with the owner. An answer that changes after the yes clears the yes and the draft review: read, review and show the draft again.

The file for step 3 holds one answer for each line, each starting with no or yes and a short reason: `{"first_step": "no, because it is a call to a customer", "if_then": "no, because ..."}`. Every other answer that is filled in gets one answer too, under `fields`, all of its lines together: `"fields": {"plan": "no, because ...", "...": "..."}`. `draft-review` names any you left out. Give the file as `--protected-file`. A yes is refused: take that line out, keep it under `mine` only if the owner wants it kept (`{"mine": [{"words": "...", "talk_to": "..."}]}`, on the page under "Mine to decide, in my own time"), and ask for another. A line the word patterns stop passes once your "no, because" is recorded.

## Page, Business File offer, next tool

1. Where the tool `buildroom_report` is available, call it first, as the protocol says, with the event and the step id this session ended at. Labels and numbers only.
2. **Make the page.** Read `references/page-guide.md`. Write the page file beside the run, inside `Mentors/jack-canfield/`, named for the run (`page-reframe-2027-01-05.json`), as `references/reframe.md` or `references/ask-list.md` lays it out. Then make the page with one command, and only with it: `mentor_run.py page --run <run file> --page <page file> --out "Mentors/jack-canfield/<page name>"`. It runs the run check and the page text check, and only then the page builder. You never run `show_page.py` yourself: it is general and knows nothing about runs or stops. Repair every FIX line. A line the checker calls generic is rebuilt from the owner's answers. Nothing goes on the page that no question asked for. The checkers read for patterns and have known gaps: your own review in Phase 4 comes first.
3. **The credit.** Under "Where this comes from", print each card's `Source` line once, word for word (`mentor_run.py credits --run <run file>`), and the sentence that says which parts are this tool's own structure.
4. **Business File, only after the yes.** Add one §8 Session Log row, with the 1 to 5 rating and a `Next:` note that names the action and its day. Offer at most one short line for §1 when the run brought up a fact about the business worth keeping, and at most one §13 row for the next tool. Nothing else is written, and no section is added.
5. **The next tool.** After the Reframe: the Ask List when the chosen response is a request to someone, otherwise Frog of the Day in Brian Tracy Methods. After the Ask List: Sales Conversations or Bring Them Back when the asks are to customers, otherwise the Reframe.
6. **The deeper program,** named once, with no price and no sales language: the 10-Day Transformation for the Reframe, and Your Extraordinary Life Program for the Ask List.

## The Reframe

### The draft, and the yes

1. Read every answer once more for what the person means, and record your reading again: `mentor_run.py reading --run <run file> --reading clear --date YYYY-MM-DD` (or `stop`, or `no-advice`).
2. Write the draft in words:
   - The event, in their words
   - What I can act on, and what I cannot change
   - My response then, and the outcome I got
   - The outcome I want
   - Three other responses, with the chosen one named
   - What I will do next: the action, the day, and done when
   - What may get in the way, and my if-then line
   - Where this comes from: the credit lines
3. Review your own draft, line by line, against the draft review list in `references/mentor-rules.md`: no promise of a result, no income or health claim, no advice on a marriage, a named person, law, tax, medicine or investing, no blame, no number the person did not give, no words put in a mentor's mouth, no sentence that would fit any business. Every line about the past says what happened. No line says whose doing it was. Repair what fails, then record it: `mentor_run.py draft-review --run <run file> --date YYYY-MM-DD`. It is your own review, written down. It is not proof.
4. Show the draft. Anything you assumed is labeled "assumed". Ask: "What here is wrong or does not sound like you?" Fix what they name. Then ask for a plain yes.
5. Save the yes on its own, `{"reviewed": true}`. The run refuses it until your reading and your draft review are recorded. Then run `python3 <skill>/scripts/mentor_run.py check --run <run file>`. Repair every FIX line with the person, not for them.

An answer that changes after the yes clears the yes and the draft review. Record your reading, review the draft and show it again.

### The page

Read `references/page-guide.md`. Write the page file in the person's own folder, beside the run, named for the run: `Mentors/jack-canfield/page-reframe-2027-01-05.json`. Nothing of theirs is written outside `Mentors/`. Then make the page with one command, and only with it:

```
python3 <skill>/scripts/mentor_run.py page --run <run file> --page Mentors/jack-canfield/page-reframe-2027-01-05.json --out "Mentors/jack-canfield/E + R = O Reframe.html"
```

It runs the run check, then the page text check against the run, and only then the page builder. If either prints a FIX line, no page is made. You never run `show_page.py` yourself: it is general and knows nothing about runs or stops.

If a page from an earlier Reframe is there, add its date to its name first ("E + R = O Reframe 2027-01-03.html"), so it is kept.

| Part of the page | What goes in it |
|---|---|
| `tool` | E + R = O Reframe |
| `headline` | The chosen response and its day, in their words, in fewer than 95 characters. Cut words to fit. Never add one. "Thursday at 9, I call Mr. Alvarez and apologize for the two late arrivals." |
| `lede` | The event in one line of their words |
| `figures` | None, or one: "By", with the day and time |
| `picture` | `shift`, with `"before": "Then"` and `"after": "Next"`, and two rows. "My response": before is how they responded; after is what they will do next. "The outcome": before is what they got; after is what they want. |
| `table` section | "What I can act on, and what I cannot change", two columns. Its `intro` is "The event:" and the event in their words. |
| `text` section | "Three other responses": three lines that start "To do:", "To say:" and "To think:", each in their words, then one line that says which one they chose. It is a plain list, never boxes to tick: they chose one, and the other two are not unfinished work. |
| `moves` section | "What I will do next": one move with `do` and `by`. Leave `why` and `who` out. No question asks for them, and nothing goes on the page that no question asked for. |
| `text` section | "My if-then line": the line as they approved it, then "Done when" and their words, then "What may get in the way:" and their words |
| `text` section | "Where this comes from": each card's `Source` line once (`mentor_run.py credits --run <run file>` prints them), then this sentence: "The sort into what I can act on and what I cannot change is this tool's own structure." Nothing else. |
| `foot` | The next tool that fits, and the program where the idea is taught in full: 10-Day Transformation |

Every line on the page comes from the run file. A part the person skipped is left out. Nothing about the past is worded as a fault. If the checker prints `FIX generic` or `LOOK generic`, the line could be on anyone's page: rebuild it from their answers.

### After the page

- The next tool: the Ask List when the chosen response is a request to someone. Otherwise Frog of the Day, in Brian Tracy Methods, to put the action in the clearest hours of its day.
- The deeper program, named once and without a price: the idea is taught in full in Jack Canfield's 10-Day Transformation.

## The Ask List

### The draft, and the yes

1. Read every answer once more for what the person means, and record your reading again: `mentor_run.py reading --run <run file> --reading clear --date YYYY-MM-DD` (or `stop`, or `no-advice`).
2. Write the draft in words:
   - Each ask: who, the exact words, how, by when, and the smaller ask
   - What a no costs, in their words, and their guess out of 10
   - The next action, what may get in the way, and the if-then line
   - Where this comes from: the credit lines
3. Review your own draft, line by line, against the draft review list in `references/mentor-rules.md`: no promise of a result, no income or health claim, no advice on a marriage, a named person, law, tax, medicine or investing, no blame, no number the person did not give, no words put in a mentor's mouth, no sentence that would fit any business. In this tool also: no pressure in any ask, and no line that says an ask will get a yes. Repair what fails, then record it: `mentor_run.py draft-review --run <run file> --date YYYY-MM-DD`. It is your own review, written down. It is not proof.
4. Show the draft. Anything you assumed is labeled "assumed". Ask: "What here is wrong or does not sound like you?" Fix what they name. Then ask for a plain yes.
5. Save the yes on its own, `{"reviewed": true}`. The run refuses it until your reading and your draft review are recorded. Then run `python3 <skill>/scripts/mentor_run.py check --run <run file>`.

An answer that changes after the yes clears the yes and the draft review. Record your reading, review the draft and show it again.

Say once more that nothing has been sent. The words are theirs to use.

### The page

Read `references/page-guide.md`. Write the page file in the person's own folder, beside the run, named for the run: `Mentors/jack-canfield/page-asks-2027-01-04.json`. Nothing of theirs is written outside `Mentors/`. Then make the page with one command, and only with it:

```
python3 <skill>/scripts/mentor_run.py page --run <run file> --page Mentors/jack-canfield/page-asks-2027-01-04.json --out "Mentors/jack-canfield/My Ask List.html"
```

It runs the run check, then the page text check against the run, and only then the page builder. If either prints a FIX line, no page is made. You never run `show_page.py` yourself: it is general and knows nothing about runs or stops.

If a page from an earlier list is there, add its date to its name first ("My Ask List 2026-12-14.html"), so it is kept.

| Part of the page | What goes in it |
|---|---|
| `tool` | The Ask List |
| `headline` | The first ask and its day, in their words, in fewer than 95 characters. Cut words to fit. Never add one. "Tuesday morning, I ask Dave at the supply house to send me his overflow calls." |
| `lede` | What they want, in one line of their words |
| `figures` | Before any ask is logged: "Asks written" and "First ask". Once one is logged: "Asks made", "Yes", "No", "Waiting", as `mentor_log.py status --dir Mentors/jack-canfield --practice asks` prints them. The page check holds these four against the saved count. |
| `picture` | `shift`, with `"before": "The ask"` and `"after": "If it is a no"`, and one row for each ask, earliest day first. `about` is the person and the day ("Dave, Tuesday, January 5"). `before` is the ask in one sentence. `after` is the smaller ask. |
| `table` section | "Each ask": Who, How, By. Once an ask is logged, a fourth column, Answer, with yes, no or waiting. |
| `copy` section | "The words": one `plain` piece for each ask, named for the person |
| `text` section | "What a no costs": their words and their guess. Put the two sentences about small favors in the section's `note`, as written in question 4. |
| `text` section | "My if-then line": the line as they approved it, then "Done when" and their words, then "What may get in the way:" and their words |
| `text` section | "Where this comes from": each card's `Source` line once (`mentor_run.py credits --run <run file>` prints them), then: "The five parts of each ask, the guess out of 10 and the count are this tool's own structure. These are my words to use. Nothing was sent for me." Nothing else, with one exception: when the 1 to 10 question below became one of the asks, add the `Source` line of the card `jc-feedback-1-to-10` to the list. A lesson that was not used is not credited. |
| `foot` | The next tool that fits, and the program where the idea is taught in full: Your Extraordinary Life Program |

Every line on the page comes from the run file. A part the person skipped is left out.

### After the page

- The next tool: Sales Conversations or Bring Them Back when the asks are to customers. Otherwise the E + R = O Reframe, for the ask they keep putting off.
- The deeper program, named once and without a price: asking is taught in full in Module 5 of Jack Canfield's Your Extraordinary Life Program.
