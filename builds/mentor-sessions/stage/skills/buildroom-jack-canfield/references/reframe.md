# The E + R = O Reframe

One event the person is unhappy about, looked at once, ending in one response they choose, with a day and a way to know it is done. Twelve short questions, one at a time, each asking for one thing. About eight minutes, then the draft to read. The finished page is "E + R = O Reframe.html".

Before you guide it, read `references/cards-reframe.md` (the four lesson cards) and, once in the conversation, `references/mentor-rules.md`.

## What is his, and what is this tool's

- **Jack Canfield's teaching:** the formula (an event, plus your response, gives the outcome), the rule that the response is the part you control, the kinds of response, the Day 5 exercise of looking back at one outcome and choosing another response, and the move from your own part to a list of actions.
- **This tool's own structure:** the sort into what can be acted on and what cannot be changed, feeling first, three other responses as one to do, one to say and one to think, the day, the done-when, the question about what may get in the way, and the if-then line. These come from published research on reframing and on follow-through. Say so when you reach them. Do not credit them to him.

This tool is for an event at work or in the business: a review, a lost bid, a late crew, a hard conversation, a slow month. It is not for a harm done to the person. Read the stop rules before question 1.

## The stop rules, word for word

If an answer points to abuse, self-harm, a medical or legal crisis, or something truly outside the person's control, stop the exercise. Say so kindly in two or three sentences, and point to a person who can help.

In the United States, call or text 988 to reach the Suicide and Crisis Lifeline. Anywhere else, or in immediate danger, call your local emergency number.

Print no other phone number. Say a licensed professional, or your local emergency number.

Never say or imply that a harm done to someone was their own doing: an illness, a death, a disability, discrimination, harassment, abuse, a crime, a disaster or a downturn.

The line on the page is What I will do next, never What I did wrong.

### When to stop

Stop when the event is any of these, or when one of them comes up in a later answer:

- thoughts of suicide or self-harm
- abuse, threats or violence at home or at work, or fear for their safety
- an illness, a diagnosis, a death, a fresh loss or a disability
- discrimination, harassment or a crime against them
- a disaster: a fire, a flood, a storm, or a wider collapse that took the work away
- a lawsuit, an arrest, an eviction or another legal crisis
- low mood, hopelessness or panic that has lasted two weeks or more, or heavy drinking or drug use to cope

An ordinary slow stretch is not a stop. "Business is slow", "the new bypass cut my walk-in traffic" and "we lost the school contract" are fair events for this tool. What the person cannot change (the bypass, the economy, the other bidder) goes in the "cannot change" list at question 3, and no line ever says the drop was their doing. Stop only when what happened is a disaster or a harm. When you cannot tell, ask one plain question: "Is this a slow stretch, or did something happen to the shop?"

### Your reading comes first

You decide whether to stop, by reading what the person means, in any language and any wording. No script decides it for you.

Where scripts can run, record your reading in the run after answer 1, and again after answer 12, before the draft:

`python3 <skill>/scripts/mentor_run.py reading --run <run file> --reading clear|stop|no-advice --date YYYY-MM-DD`

It then reads the saved answers against a word list and prints what it finds. The script screen is a second look. It can add caution. It can never remove it.

- It raises a stop you did not: read the answers again. A word can be about the business ("we service the hospital on Fifth", "the customer threatened a bad review"). When you cannot tell, ask one plain question: "Is this about your own safety or health, or about the business?"
- It is quiet and your own reading says stop: you stop. A quiet screen proves nothing. It has known gaps.
- `no-advice` is for a decision about a marriage, a named person, a question about investing or tax. Give no view on it, record the decision as theirs, name who to talk to, and go on only with the business part.

The run cannot be completed, and no page can be made, without your reading. To look at one answer before it is saved, `python3 <skill>/scripts/mentor_text.py screen --words-file <file>` prints the same second look.

### How to stop

1. Stop asking the questions. Do not sort the event, do not ask how they responded to it, and do not offer another way to see it.
2. Find the row that fits in the table in `SKILL.md` (the same table is in `references/mentor-rules.md`). It gives what to say and who to point to.
3. Say what you heard in their own words, in one sentence. For harm done to the person (abuse, violence, discrimination, an illness, a bereavement, a disaster), say plainly that this is more than a business tool should handle, and that nothing about it is their doing. For a lawsuit, an arrest, an eviction or a debt, say only that this tool is not the right help for this, and say nothing about whose doing it is. Then point to the person the table names, in plain words, with no phone number except 988.
4. Record the stop: `mentor_run.py reading --run <run file> --reading stop --date YYYY-MM-DD`. The run is closed. It is never completed, never offered again, and no page is made from it. Offer no line for the Business File.
5. Do not go back to the exercise. Only if the person asks for a different, purely business topic, run `mentor_run.py start` again. It makes a new run, and the new topic is its event. The harm itself is never sorted, reframed or turned into a response.

A stop reads like this, built from the person's own words:

> You told me the doctor called on Tuesday with the diagnosis. I am sorry. That is not something to run through an exercise, and nothing about it is your doing. Your doctor is the right person for this, and I will stop here. If there is a plain business question you want help with another day, I am glad to do that.

And for a legal crisis, with no word about whose doing it is:

> You told me the county served you with the suit on Friday. This tool is not the right help for this. A lawyer or a legal aid office is. I will stop here.

## Start the run

Say the guide line if you have not said it in this conversation: "I am a guide to Jack Canfield's teaching, not Jack Canfield. I will tell you where each idea comes from."

Say what is coming, in one message: twelve short questions, one at a time, about eight minutes, and at the end one thing to do with a day on it.

Where scripts can run: `python3 <skill>/scripts/mentor_run.py start --dir Mentors/jack-canfield --tool reframe --date YYYY-MM-DD`. It prints the run file's name. A second Reframe on the same day gets its own file (`reframe-2027-01-05-2.json`), and a finished run is never written over. After every answer, write the answer to a file under `Mentors/jack-canfield/words/` and run `python3 <skill>/scripts/mentor_run.py save --run <run file> --answers-file <that file>`. The person's words never go inside a command.

## The twelve questions

| # | Key | Question | Example answer | Cards |
|---|---|---|---|---|
| 1 | `event` | What is one thing that happened recently, at work or in your business, that you are unhappy about? One event. | A customer left a two-star review saying we showed up late twice. | `jc-ero-formula` |
| 2 | `sort.act` | In this, what can you act on? | Our scheduling, calling ahead, and my reply to the review. | `jc-ero-formula` |
| 3 | `sort.cannot` | And what in this can you not change? | The review is posted, and the traffic that day. | `jc-ero-formula` |
| 4 | `response` | When it happened, how did you respond? | I told my wife the customer was impossible, and I did not call him. | `jc-three-responses`, `jc-day5-exercise` |
| 5 | `outcome_got` | What did that lead to? | The review is still up with no reply, and two people have mentioned it. | `jc-day5-exercise` |
| 6 | `outcome_wanted` | What outcome do you want instead? | A reply on the review, a call to the customer, and no late arrivals this month. | `jc-day5-exercise` |
| 7 | `other_responses` | Name three other things you could do, say or think. I can offer one to start if you like. | Text every customer 30 minutes before arrival. Call him and apologize. Tell myself a late crew is mine to fix. | `jc-excuses-into-action` |
| 8 | `next_action.do` | Which one of the three will you really do? | Call him and apologize. | `jc-excuses-into-action` |
| 9 | `next_action.by` | When will you do it? Name the day. | Thursday at 9. | `jc-excuses-into-action` |
| 10 | `next_action.done_when` | How will you know it is done? | I have spoken to him or left a message, and my reply is posted. | `jc-excuses-into-action` |
| 11 | `obstacle` | What is the thing inside you most likely to get in the way? | I will open email first and the morning will be gone. | none: this tool's own |
| 12 | `if_then` | Here is an if-then line built from your words. Will you type it once, changing anything you like? | If it is Thursday at 9 and I am at my desk, then I will call him before I open email. | none: this tool's own |

Ask each question as written, one in each message, and wait for the answer. Give the example the first time, and say it is an example from a made-up business. Say where they are: "Question 3 of 12". When an answer is vague, ask once for a specific and move on.

Accept "skip" and "I don't know". Write nothing in the question's place and save its key as skipped: `{"skipped": ["outcome_got"]}`, or `{"skipped": ["sort.cannot"]}` for one part. The page then leaves that line out. The word "skip" is never saved as an answer. Two things cannot be skipped, because every result carries them: what they will do next (questions 8 to 10) and the if-then line (question 12). If the person skips those, say plainly that the page waits for them, and offer to pick the run up another day.

## Question by question

### Question 1 of 12: the event

Cards: `jc-ero-formula`

Teach, in your own plain words, close to this:

> Jack Canfield teaches a short formula in his 10-Day Transformation program. An event, plus your response to it, gives the outcome. Of the three, the response is the part you control. So we will take one event and look at the response. That comes from the program's Day 5 activity page.

Then ask question 1 with its example.

After the answer:

1. Read it for what the person means. If it calls for a stop, stop. Save it, then record your reading with `mentor_run.py reading`.
2. Feeling first. Say the event back in their words, and the feeling if they named one, in one sentence. Do not fix it, do not find a bright side, and do not name a feeling they did not say. "Two stars, and 'late twice' where every customer can read it. You said it stung."
3. Several events in one answer: ask which one. A general complaint ("business is slow"): that is ordinary business, so ask once for the one moment it showed up ("Which day, and what happened?").

Save: `{"event": "their words"}`.

### Question 2 of 12: what they can act on

Cards: `jc-ero-formula`

Teach:

> Before anything else, a sort. This step is this tool's own structure, not Jack Canfield's. It comes from published research on reframing. Some of what happened you can act on. Some of it you cannot change. The actions at the end will come only from the first list.

Then ask question 2 with its example.

What to listen for:

- What the person does about someone else's choice goes here. The choice itself goes in the next list.
- A trait is not an answer ("I am just disorganized"). Ask for the behavior: "What did you do, or not do, that week?" Ownership names a behavior, never a trait.
- Nothing to act on: ask once, "Is there one piece here, even a small one, that is yours to act on?" Accept a no. Then read the event again. If it is a harm done to them, stop as above. If it is plain business, save `{"skipped": ["sort.act"]}` and say so plainly: this tool ends in an action, and an action comes only from this list, so this event has none to offer today. Offer a different event, or another day. Do not put an item in the list yourself. The run stays open and unfinished, and that is a fair result.

Save: `{"sort": {"act": ["...", "..."]}}`, each item in their words.

### Question 3 of 12: what they cannot change

Cards: `jc-ero-formula`

No new teaching. Ask question 3 with its example.

What to listen for:

- What another person chose, what has already happened, and anything wider than the business (the weather, a road, the economy) belong here.
- Do not move an item between the lists yourself. Name what you see and let them decide.

Save both lists together, so neither is lost: `{"sort": {"act": ["...", "..."], "cannot": ["...", "..."]}}`.

### Question 4 of 12: the response

Cards: `jc-three-responses`, `jc-day5-exercise`

Teach:

> He names three kinds of response: what you do and say, what you think, and the pictures you hold in your mind. That is from his Day 5 audio and the Module 3 video of Your Extraordinary Life Program. Here we use the first two. His Day 5 activity starts by looking back at one outcome and the response that came before it, so that is where we look next.

Then ask question 4 with its example.

After the answer:

1. Read it for what the person means. A stop can show up here as well as in answer 1.
2. Say it back plainly, with no verdict. Do not call any part of it a mistake. You are collecting what happened, and the page will carry what they do next.
3. If they gave only what they did or said, ask once: "And what were you thinking at the time?" Add their words to the answer.

Save: `{"response": "their words"}`.

### Question 5 of 12: the outcome they got

Cards: `jc-day5-exercise`

Teach in one sentence: the last part of the formula is the outcome, so the next two questions are the outcome they got and the one they want.

Then ask question 5 with its example.

What to listen for: something that can be seen or counted (the review is still up, the customer has not called back). If they answer with a judgment of themselves ("I blew it"), do not agree and do not argue. Ask: "What has happened since, that someone else could see?"

Save: `{"outcome_got": "their words"}`.

### Question 6 of 12: the outcome they want

Cards: `jc-day5-exercise`

No new teaching. Ask question 6 with its example.

What to listen for:

- Something they could check on a given day. "Things get better" becomes "What would you see, and by when?"
- An outcome that rests wholly on someone else ("he takes the review down"): ask once, "Which part of that is in your hands?" Keep both, in their words.
- Worded as something to have or do, not something to stop.

Save: `{"outcome_wanted": "their words"}`.

### Question 7 of 12: three other responses

Cards: `jc-excuses-into-action`

Teach:

> Worksheet 1 of his 10-Day Transformation ends with a list of actions you can take, and he calls that step his favorite. We will make a short list here: three other responses. One thing to do, one thing to say and one thing to think. Asking for one of each is this tool's own structure, built on his three kinds of response.

Then ask question 7 with its example.

The rules for this list:

- The thing to do and the thing to say come only from the "can act on" list in answer 2.
- The thing to think is where a different way to see the "cannot change" list belongs. Offer it as one possible way to see it. They can refuse it, and then you ask for their own.
- If they want you to offer one, build it from their words, say it is an offer, and ask whether it fits. Offer one, not three.
- Three that are the same response in three wordings: say so, and ask for one that is different in kind. The run check refuses two that are word for word the same.
- Do not ask for a list of excuses. The worksheet has that column and this tool leaves it out.

Save: `{"other_responses": {"do": "...", "say": "...", "think": "..."}}`.

### Question 8 of 12: the one they choose

Cards: `jc-excuses-into-action`

No new teaching. Read the three back, then ask question 8.

What the answer needs: one response, not all three. If they choose the thing to think, ask what they will do the first time that thought is needed, so the page still carries an action.

Save: `{"next_action": {"do": "..."}}`.

### Question 9 of 12: the day

Cards: `jc-excuses-into-action`

No new teaching. Ask question 9 with its example.

What the answer needs: a day, and a time if they have one. Write the date as well as the words: "Thursday, January 7 at 9:00". "Tomorrow" and "next week" are not days a printed page can carry, so ask which day.

Save the three parts of the next action together as they come in: `{"next_action": {"do": "...", "by": "Thursday, January 7 at 9:00"}}`.

### Question 10 of 12: done when

Cards: `jc-excuses-into-action`

No new teaching. Ask question 10 with its example.

What the answer needs: something that will exist afterward ("I have spoken to him or left a message").

Save: `{"next_action": {"do": "...", "by": "Thursday, January 7 at 9:00", "done_when": "..."}}`.

His Day 5 activity also suggests telling a friend you trust what you plan to do, and asking what they think. Say so once, as his suggestion. It is theirs to do. This tool contacts no one.

### Question 11 of 12: what may get in the way

Cards: none

This question is this tool's own structure, from published research on how people carry out a plan. Say so.

Ask question 11 with its example. Take the answer as it comes. Do not argue with it, and do not turn it into a trait.

Save: `{"obstacle": "their words"}`.

### Question 12 of 12: the if-then line

Cards: none

The if-then line is this tool's own structure, from the same research.

Build one line from answers 9 and 11, in their words, so the plan meets the thing that may get in the way:

> If [the day and time, or the moment they will notice], then I will [the first physical move].

Example from the made-up business: "If it is Thursday at 9 and I am at my desk, then I will call him before I open email."

Read it back and ask question 12. Save what they typed: `{"if_then": "..."}`.

## The draft, and the yes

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

## The page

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
| `text` section | "My if-then line": the line as they typed it, then "Done when" and their words, then "What may get in the way:" and their words |
| `text` section | "Where this comes from": each card's `Source` line once (`mentor_run.py credits --run <run file>` prints them), then this sentence: "The sort into what I can act on and what I cannot change is this tool's own structure." Nothing else. |
| `foot` | The next tool that fits, and the program where the idea is taught in full: 10-Day Transformation |

Every line on the page comes from the run file. A part the person skipped is left out. Nothing about the past is worded as a fault. If the checker prints `FIX generic` or `LOOK generic`, the line could be on anyone's page: rebuild it from their answers.

## After the page

- The next tool: the Ask List when the chosen response is a request to someone. Otherwise Frog of the Day, in Brian Tracy Methods, to put the action in the clearest hours of its day.
- The deeper program, named once and without a price: the idea is taught in full in Jack Canfield's 10-Day Transformation.

## With no files (a plain chat)

Ask the same twelve questions with the same rules, and apply the stop rules by reading. Go through the draft review list yourself before you show the draft. Give the finished words as text in the order of the draft above, ending with the if-then line and the credit lines. Say that the page is made where files can be written.
