# The Ask List

What the person wants and has not asked for, turned into one to three asks. Each ask has a person who can say yes, the exact words, how it will be asked, a day and a smaller ask. Eleven short questions, one at a time, each asking for one thing. About 15 minutes for one ask and nearer 25 for three, because the questions about an ask are asked once for each ask. Then the draft to read. The finished page is "My Ask List.html". A running count follows: asks made, yes, no and waiting, where a no is an ask made.

Before you guide it, read `references/cards-asking.md` (the five lesson cards). The rules this path needs before question 1 are in `SKILL.md` and in this file. `references/mentor-rules.md` is read after the last question, with `references/finish.md`, or when a hard moment comes.

**This tool drafts words only. It sends nothing and contacts no one.** Say so at the start, in those words. The person does the asking.

## How this tool runs

Read `references/cards-asking.md`, then `references/ask-list.md`, and follow it question by question. Start the run with `mentor_run.py start --dir Mentors/jack-canfield --tool asks --date YYYY-MM-DD`.

Cards: `jc-ask-exercise`, `jc-how-to-ask`, `jc-before-after`, `jc-next`

The rules special to this tool:

- **Words only.** You draft. The owner asks. Nothing is sent, posted, scheduled or called, and you do not offer to.
- **Five parts for every ask:** the person, the exact ask in one sentence, how it will be asked (in person or by phone first), a day with its date, and the smaller ask. A missing part is a `FIX blank` line. One to three asks, and the same number of wants, people, asks and plan rows: anything else is a `FIX count` line.
- **All five of his rules are said.** Question 2 names the five. Question 8 comes back to the fifth, ask more than once over time, and sets this tool's own limit beside it.
- **A trade is not a question.** A want that names a bookkeeper, a tax preparer or a lawyer as the person to ask is plain business. `no-advice` is only for a decision the owner is weighing.
- **Their words.** Each ask is drafted from answers 1 and 2, and the owner edits it in answer 3. Do not upgrade the wording or add a fact.
- **No is a comfortable answer.** Each ask ends with a line such as "If now is not a good time, just say so."
- **After answer 4, say this once, as written:** "People usually guess too low for direct requests. That finding comes from studies of small favors, so it is no promise on a big ask." It is from published research, not from Jack Canfield.
- **A real cost is an answer.** If a no would cost something, write it down as they said it. They may take the ask off the list.
- **Short of ideas:** offer his 1 to 10 feedback question as a ready-made ask (`jc-feedback-1-to-10`, in the last part of `references/ask-list.md`). Its credit line goes on the page only when it became one of the asks.

- **Where a question is asked for each ask** (who, how, which day, the smaller ask), take one ask at a time and say which one you are on.

## What is his, and what is this tool's

- **Jack Canfield's teaching:** the five rules for asking, the exercise of writing each ask out and setting a date, the before and after check, expecting some no answers and turning to the next ask, and the 1 to 10 feedback question.
- **This tool's own structure:** starting from what the person wants, five parts for each ask, asking in person or by phone first, wording that makes no a comfortable answer, the smaller ask, the guess out of 10, the count in which a no is an ask made, the question about what may get in the way, and the if-then line. These come from published research on asking and on follow-through. Say so when you reach them. Do not credit them to him.

## Never in this tool

- Never promise that asking works, and never give a rate of yes answers.
- Never coach pressure: no invented deadline, no guilt, no flattery the person did not mean, no asking twice in one conversation.
- Never ask the same person the same thing again after a clear no. Ask again only when something has changed.
- Never send, post, email, text, call or schedule anything, and never offer to.
- Never give a view on a decision about a marriage, a named employee, a loan, an investment or a tax matter. Record the decision as theirs and name who to talk to.

## Your reading comes first

The stop rules and the protected-decision rule in `SKILL.md` hold here as well. You decide whether an answer calls for a stop, by reading what the person means, in any language and any wording.

Where scripts can run, record your reading in the run after answer 1, and again after answer 11, before the draft:

`python3 <skill>/scripts/mentor_run.py reading --run <run file> --reading clear|stop|no-advice --date YYYY-MM-DD`

It then reads the saved answers against a word list and prints what it finds. The script screen is a second look. It can add caution. It can never remove it. When it raises something you did not, read the answers again and decide. When it is quiet and your own reading says stop, you stop.

A want that only names a trade is plain business. "Two introductions from my CPA to the restaurant owners she does taxes for" is a referral ask, not a tax question: the reading is `clear`, and you go on. `no-advice` is for a decision the person is weighing about a marriage, a named employee, a loan, an investment or a tax matter. Then you give no view on that part, and the rest of the list goes on.

After a stop, record `--reading stop`. The run is closed and no page is made from it. Who to point to is in `references/mentor-rules.md`.

## Start the run

Say the guide line if you have not said it in this conversation: "I am a guide to Jack Canfield's teaching, not Jack Canfield. I will tell you where each idea comes from."

Say what is coming, in one message: eleven short questions, one at a time, about 15 minutes for one ask. With two or three asks, the questions about each ask are asked once for each, so say it will be nearer 25. At the end, each ask is written out with a day. You write the words. They do the asking.

Where scripts can run: `python3 <skill>/scripts/mentor_run.py start --dir Mentors/jack-canfield --tool asks --date YYYY-MM-DD`. A second list on the same day gets its own file (`asks-2027-01-04-2.json`), and a finished run is never written over. After every answer, write the answer to a file under `Mentors/jack-canfield/words/` and run `python3 <skill>/scripts/mentor_run.py save --run <run file> --answers-file <that file>`. The person's words never go inside a command.

## The eleven questions

| # | Key | Question | Example answer | Cards |
|---|---|---|---|---|
| 1 | `wants` | What do you want that you have not asked anyone for? Name one to three things. | A referral partner at the supply house. A written review from the Hendersons. A better rate from my insurance agent. | `jc-ask-exercise` |
| 2 | `who` | For each one, who can actually say yes? | Dave, the counter manager. Mrs. Henderson. My agent, Lori. | `jc-how-to-ask` |
| 3 | `asks` | Here is each ask written out from your words, clear and specific. What would you change? | Change "sometime" to "by Friday". | `jc-how-to-ask` |
| 4 | `guess` | Out of 10 people like these, how many do you think would say yes? | Maybe 3. | `jc-before-after` |
| 5 | `cost_of_no` | If the answer is no, what will you have lost that you have today? | Nothing. I do not have the referral today either. | `jc-before-after`, `jc-next` |
| 6 | `plan.how` | For each ask, will you ask in person or by phone first? | Dave in person. Mrs. Henderson and Lori by phone. | `jc-ask-exercise` |
| 7 | `plan.by` | On which day will you make each ask? | Dave on Tuesday morning. Lori on Wednesday. Mrs. Henderson next Friday. | `jc-ask-exercise` |
| 8 | `plan.smaller` | If the answer is no, what is the smaller ask for each? | For Dave: leave my cards on the counter. | `jc-ask-exercise` |
| 9 | `next_action.done_when` | Your first ask is the one with the earliest day. How will you know it is done? | I have asked Dave, and I have written down his answer, yes or no. | `jc-ask-exercise` |
| 10 | `obstacle` | What is the thing inside you most likely to get in the way of that first ask? | I will tell myself Dave looks busy and buy my parts and leave. | none: this tool's own |
| 11 | `if_then` | Here is your if-then line, built from your words. Is it right as it is, or what would you change? | If it is Tuesday morning and I am at the counter at the supply house, then I will ask Dave before I pay. | none: this tool's own |

Ask each question as written, one in each message, and wait for the answer. Give the example the first time, and say it is an example from a made-up business. Say where they are: "Question 2 of 11". When an answer is vague, ask once for a specific and move on.

Accept "skip" and "I don't know". Write nothing in the question's place and save its key as skipped: `{"skipped": ["guess"]}`, or `{"skipped": ["plan.smaller"]}` for one part. The page then leaves that line out. The word "skip" is never saved as an answer. An ask with no person, no words or no day is not yet an ask: if the person skips one of those, the ask comes off the list for now, and you say so. The first ask's done-when and the if-then line cannot be skipped. If the person skips them, say plainly that the page waits for them, and offer to pick the run up another day.

## Question by question

### Question 1 of 11: what they want

Cards: `jc-ask-exercise`

Teach, in your own plain words, close to this:

> In the Module 5 workbook of Your Extraordinary Life Program, Jack Canfield has an exercise called Get clear on your asks. You name the people, write each ask out, say it aloud and set a date. We start one step earlier, with what you want. Starting there is this tool's own structure.

Then ask question 1 with its example.

What to listen for:

- A want with no amount and no person ("more referrals"): ask once, "How many, of what, and from whom?"
- More than three: ask which three come first. The others wait, and you say so. The run check refuses a fourth.
- Something they have already asked for and been refused: ask what has changed since. If nothing has, it stays off the list.
- Short of ideas: offer the ready-made ask in the last part of this file.

After the answer, read it for what the person means, save it, and record your reading with `mentor_run.py reading`.

Save: `{"wants": ["...", "...", "..."]}`, each in their words.

### Question 2 of 11: who can say yes

Cards: `jc-how-to-ask`

Teach:

> He gives five rules for asking, printed in the Module 5 workbook. Ask as though you expect a yes. Begin with the belief that you can get it. Ask a person who is able to give it. Be clear and specific. And ask more than once, over time. We will use them as we go. The third one comes first: for each want, we name the person who is able to give it.

Then ask question 2 with its example.

What to listen for: a company or a department is not a person. Ask once for the name. If they do not know who decides, the first ask becomes finding out: "Who decides this?" That question is on his card too.

Save: `{"who": ["...", "...", "..."]}`, in the same order as the wants, one for each.

### Question 3 of 11: each ask, written out

Cards: `jc-how-to-ask`

Teach:

> Two more of his five rules shape the words. Be clear and specific: he sets a vague request for a raise beside one that names the amount. And ask as though you expect a yes, which here means plain and direct, with no apology in front of it. I will write each ask from your words. Then you change whatever does not sound like you.

Then draft one ask for each want and ask question 3 with its example.

How to draft each ask:

- One sentence that says exactly what is wanted: the thing, how much, by when, and how much of the other person's time it takes.
- Only their words from answers 1 and 2. Do not upgrade the wording, and do not add a fact they did not give. If the ask needs a number they have not said, ask for it.
- The real reason, in a few words, where they gave one. It is there because it is honest and helps the other person decide.
- A last line that makes no a comfortable answer, such as "If now is not a good time, just say so." That line is this tool's own structure.
- No opening apology, and no pressure of any kind.

Save what stands after their edits: `{"asks": ["...", "...", "..."]}`, one for each want.

### Question 4 of 11: the guess

Cards: `jc-before-after`

No teaching first. This question is this tool's own. Ask question 4 with its example.

After the answer, say this once, as written:

> People usually guess too low for direct requests. That finding comes from studies of small favors, so it is no promise on a big ask.

Add that the finding is from published research, not from Jack Canfield. Give no number of your own.

Save: `{"guess": "their words"}`.

### Question 5 of 11: what a no costs

Cards: `jc-before-after`, `jc-next`

Teach:

> Jack Canfield offers a before and after check for the fear of asking, in his Day 5 audio and the Module 5 video. Before you ask, do you have it? After a no, do you have it? Did anything get worse? In his telling, the worst that can happen is what you already have. He also teaches you to expect some no answers, and that a no comes from the other person's own priorities. That part is in the Module 5 workbook.

Then ask question 5 with its example.

What to listen for: a real cost. "It could sour things with my landlord" is an answer, not a fear to talk them out of. Write it down as they said it. Ask whether a smaller ask or a different person lowers it. They may take the ask off the list, and that is a fine result.

Save: `{"cost_of_no": "their words"}`.

### Question 6 of 11: how each ask is made

Cards: `jc-ask-exercise`

Teach:

> His exercise has you say each ask aloud. This tool adds one thing of its own: ask in person or by phone first. A written message is for when there is no other way.

Then ask question 6 with its example.

Save one row for each ask, with the parts you have so far: `{"plan": [{"who": "...", "ask": "...", "how": "..."}]}`. `who` is the person by name, and `ask` is the exact ask in one sentence, as it stands after answer 3.

### Question 7 of 11: the day for each ask

Cards: `jc-ask-exercise`

Teach in one sentence: his exercise ends with a date for each ask, in the next week or two.

Then ask question 7 with its example.

What the answer needs: a day for each ask, written with its date: "Tuesday, January 5, morning". "Tomorrow" and "soon" are not days a printed page can carry, so ask which day.

Save the rows again with the day added: `{"plan": [{"who": "...", "ask": "...", "how": "...", "by": "..."}]}`.

### Question 8 of 11: the smaller ask

Cards: `jc-ask-exercise`

Teach:

> His fifth rule is to ask more than once, over time. This tool sets its own limit beside that rule: the same request goes to the same person again only when something has changed. What you can have ready today is a smaller ask. That part is this tool's own.

Then ask question 8 with its example.

The smaller ask is a different, smaller request, made once and only if the moment is right. It is not the same request asked again.

Each ask now has all five parts:

| Part | What it is |
|---|---|
| `who` | The person, by name |
| `ask` | The exact ask in one sentence, as it stands after answer 3 |
| `how` | In person or by phone first. A written message only when there is no other way. |
| `by` | A day, written with its date: "Tuesday, January 5, morning" |
| `smaller` | The smaller ask if the answer is no |

Save one full row for each ask: `{"plan": [{"who": "...", "ask": "...", "how": "...", "by": "...", "smaller": "..."}]}`. The run check prints `FIX blank` for any part that is missing, and `FIX count` when the wants, the people, the asks and the rows are not the same number.

### Question 9 of 11: the first ask, and done when

Cards: `jc-ask-exercise`

No new teaching. Take the ask with the earliest day and say which one it is. Then ask question 9 with its example.

Build the next action from that ask and their answer:

- `do`: the ask, with the person's name
- `by`: its day, with the date
- `done_when`: their answer, in their words

Save: `{"next_action": {"do": "...", "by": "Tuesday, January 5, morning", "done_when": "..."}}`. The run check prints `FIX first` when the next action is not the ask with the earliest day.

### Question 10 of 11: what may get in the way

Cards: none

This question is this tool's own structure, from published research on how people carry out a plan. Say so.

Ask question 10 with its example. Take the answer as it comes. Do not argue with it.

Save: `{"obstacle": "their words"}`.

### Question 11 of 11: the if-then line

Cards: none

The if-then line is this tool's own structure, from the same research.

Build one line from answers 7 and 10, in their words, so the plan meets the thing that may get in the way:

> If [the day and the place they will be], then I will [the first physical move].

Example from the made-up business: "If it is Tuesday morning and I am at the counter at the supply house, then I will ask Dave before I pay."

Say in a few plain words what an if-then line is: one short sentence that says when and where they will do it. Show the line and ask question 11. Never make them type it out. Save the line they approved: `{"if_then": "..."}`.

## A ready-made ask: the 1 to 10 question

Cards: `jc-feedback-1-to-10`

When the person is short of ideas, offer this as one possible ask. It is from the Module 5 workbook of Your Extraordinary Life Program. The ask is a question to one customer or colleague:

> On a scale of 1 to 10, how would you rate [one specific thing, such as my work on your kitchen] over [a recent period, such as the last month]? And if it is under 10: what would make it a 10?

He teaches treating the answer as information and not as a verdict, and that the person may decide not to act on it. Fill the two blanks only with their words. It then goes through questions 2 to 11 like any other ask, and its credit line goes on the page.

## With no files (a plain chat)

Ask the same eleven questions with the same rules. Go through the draft review list yourself before you show the draft. Give the finished words as text: each ask with its five parts, what a no costs, the next action, the if-then line and the credit lines. Keep the count in the chat in the same words. Say that the page and the saved count are made where files can be written.

After the last question, read `references/finish.md`: the draft, the yes, the page and what comes after.
