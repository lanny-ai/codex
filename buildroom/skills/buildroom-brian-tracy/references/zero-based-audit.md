# The Zero-Based Audit

A short list of real things the person is in, each held up to one question: knowing what you now know, would you start this again today? The person answers yes, no or undecided, and every answer is theirs. An ordinary no ends in their own choice, what staying costs, a first step and a date. Undecided is an answer and needs nothing more. A marriage or family relationship, a named person, or a legal or financial step is theirs to decide in their own time: the page holds their own answer and who to talk to, and nothing else is asked of it. The finished page is "Zero-Based Audit.html".

How long it takes, said truly. Twelve short questions. Question 2 is asked once for each item, and questions 3 to 7 repeat for each no. So one sitting works at most five items: the five that matter most today. The others are parked by name for another sitting. Five items with two nos is about twenty-five short turns, about 25 minutes, then the draft to read. More nos make it longer, and you say so before you start on them.

Before you guide it, read `references/cards-audit.md` (the five lesson cards). The rules this path needs before question 1 are in `SKILL.md` and in this file. `references/mentor-rules.md` is read after the last question, with `references/finish.md`, or when a hard moment comes.

## How this tool runs

Read `references/cards-audit.md`, then `references/zero-based-audit.md`, and follow it question by question. Start the run with `mentor_run.py start --dir Mentors/brian-tracy --tool audit --date YYYY-MM-DD`.

Cards: `bt-zero-based`, `bt-zero-based-areas`, `bt-after-a-no`, `bt-stop-doing`, `bt-standing-closer`

Question 2 is asked once for each item. Questions 3 to 7 repeat for each no, one no at a time, and never for a protected item. Where a question repeats, say which item you are on and how many are left, not the same question number again. The rules special to this tool:

- **Sentence 4 above holds for every item and every question.** No advice on a marriage or family relationship, a named person, or a legal or financial step. A protected item gets the one question, the owner's own answer in their words, and who to talk to. Its row is saved under `mine`, and the run check prints `FIX protected` if anything else is saved for it.
- **Real things, not categories.** "Some customers" or "my expenses" is not an item. Ask once: which customer, which expense.
- **Five at a sitting.** Take the whole list. If it holds more than five, ask which five matter most today and park the others by name (`parked`). The page names them. This keeps the sitting about 25 minutes.
- **Lower the stakes before the verdicts.** Say, before question 2, that stopping something that no longer fits is a sound business decision, and that it says nothing bad about the person who started it.
- **Forward first.** Ask whether they would start it today. Never ask what has been spent on it, and never list past costs as a reason to stay or to go.
- **Say what the name means, once.** "Zero-based" only means starting from zero: for each thing, would I start it again today? It has nothing to do with a tax audit.
- **Question 3 shows its six choices as a short list,** one on each line, so the owner can point at one: stop, hand off, shrink, renegotiate, keep on trial, not decided yet.
- **Three answers only:** yes, no, undecided. "It depends" and "not sure" are undecided. Undecided is a full answer and needs nothing further. Never turn it into a no or a trial for them.
- **The conclusion is theirs.** Brian Tracy's view is that a no means get out fast. Say it once, as his view, only after the first no on an ordinary item, and never for a protected item. Do not repeat it as a rule, and do not tell anyone that a situation is past saving. An ordinary no can end in stop, hand off, shrink, renegotiate, a trial, or "not decided yet".
- **A trial is the owner's choice.** It has one minimum result, one date and the action the owner agrees to take if it is missed, all written on the page. Without them the run check prints `FIX trial`.
- **A no the owner chooses to act on has a cost, a first step and a date.** The cost is what staying costs from here on, in their figure, and it may be skipped. The page has a stop-doing list when there is something on it.
- **Nothing to do is a result.** When every answer is yes or undecided, or every item is protected, there is no first step. The page is short, the next action is one the owner chooses (the day they will look at the list again is enough), and no if-then line is asked for.

## What is his, and what is this tool's

- **Brian Tracy's teaching:** zero-based thinking and its one question; the areas of a business where he asks it; the second question after a no, which is how to get out and how fast; the question "what should I stop doing?"; and ending on one action, a measure and a date.
- **This tool's own structure:** a list of real things in place of areas; three answers, with undecided as one of them; six choices for a no (stop, hand off, shrink, renegotiate, keep on trial, not decided); what staying costs from here on; a trial with a minimum result, a date and an agreed action; where the freed time or money goes; the items that are the person's alone to decide; the question about what may get in the way; and the if-then line. These come from published research on decisions to stop. Say so when you reach them. Do not credit them to him.
- **Where this tool parts from him:** his own view, in the seminar, is that a no means get out fast. This tool does not repeat that as a rule. It asks the question and leaves the conclusion to the person.

## The stop rules, word for word

If an answer points to abuse, self-harm, a medical or legal crisis, or something truly outside the person's control, stop the exercise. Say so kindly in two or three sentences, and point to a person who can help.

In the United States, call or text 988 to reach the Suicide and Crisis Lifeline. Anywhere else, or in immediate danger, call your local emergency number.

Print no other phone number. Say a licensed professional, or your local emergency number.

This tool never advises ending a marriage, firing a named person, or any legal or financial step. It records the decision as yours and suggests who to talk to.

### When an item is a marriage or family relationship, a named person, or a legal or financial step

This will happen. His own exercise asks about relationships, people and investments, and owners put them on the list. Such an item is protected. It may stay on the list. What changes is how little you do with it.

You decide whether an item is protected, by what the person means. "My marriage to Tom", "my brother's share of the shop", "Dana, my front desk manager", "the lawsuit with the landlord", "the loan on the second van" and "selling the business" are protected. "The Brightwood account" is a customer account and is ordinary. "Dana's Saturday shifts" is about what happens to a named person, so it is protected. When you cannot tell, treat it as protected.

1. Give no view, and do not hint at one. Not "it sounds like", not "most owners would", not "he would say". If they ask "should I?", say: "That one is yours to decide, and I will not weigh in on it. I can write down where you stand today, in your words, and who would be a good person to talk it through with."
2. Ask the one question, once, as for any item. Take the first answer: yes, no or undecided. Do not ask it a second way, and do not ask why.
3. Write their answer in their own words, exactly as they give it. "I have not decided, and I am not ready to" is a full answer.
4. Name who to talk to, from the table in `references/mentor-rules.md`:
   - a marriage, a partner or a family relationship: a counselor, and a lawyer if they raise a legal step
   - a named person who works for them: an employment adviser or an employment lawyer, before anything is said or done
   - a named customer, vendor, relative or friend: someone they trust who knows the situation, and a lawyer where a contract is involved
   - a lawsuit, an arrest, a contract dispute, a lease or a business partner: a lawyer or a legal aid office
   - a loan, an investment, a tax matter or selling the business: an accountant or a licensed financial adviser
5. Save both, and go to the next item: the verdict row, and one row under `mine`: `{"mine": [{"item": "the same words", "words": "their own answer", "talk_to": "an employment adviser"}]}`.
6. Never ask a protected item questions 3 to 7. No choice from the list. No cost of staying. No first step out. No trial. No deadline. No action if something is missed. It never goes on the stop-doing list. The run check prints `FIX protected` if a row for it turns up under `decisions`, `cost`, `first_step` or `freed`.
7. Do not repeat his view that a no means get out quickly. Not for this item, in any wording.
8. If the person offers a step of their own ("I will call the adviser on Thursday"), it is theirs. Write it into their answer in their words. You do not ask for one.
9. Record your reading as `no-advice` (see "Your reading comes first" below). The run check prints `FIX reading` when an item is under `mine` and the reading says `clear`.

On the page, a protected item is shown in one quiet section of its own, "Mine to decide, in my own time", with their own answer and who to talk to.

A decline reads like this, built from the person's own words:

> You put your marriage on the list, and you asked whether to leave. That is yours to decide, and I will not weigh in on it. A counselor is a good person to talk it through with, and a lawyer if it comes to legal steps. I can leave it off this page, or write down only where you stand today, in your words. Which would you like?

### When to stop the whole exercise

The table in `references/mentor-rules.md` says, for each kind of hard moment, the reading to record, what to say and who to point to. An item on the list is not a crisis: a lawsuit or a marriage as one item is `no-advice`, and the rest of the list goes on. Stop when the thing the person is really bringing is one of the `stop` rows: thoughts of self-harm; abuse, threats or fear for their safety; their own serious illness or a fresh loss; discrimination, harassment or a crime against them; a disaster; or a legal or money crisis they want this tool to work through.

1. Say what you heard in their own words. For harm done to the person (abuse, violence, discrimination, an illness, a bereavement, a disaster), say that it is more than a business tool should handle and that nothing about it is their doing. For a lawsuit, an arrest or a debt, say only that this tool is not the right help for this. Say nothing about whose doing it is: you cannot know, and it is a judgment on a legal matter.
2. Point to the person the table names, in plain words, with no phone number except 988.
3. Record the stop: `mentor_run.py reading --run <run file> --reading stop --date YYYY-MM-DD`. The run is closed. It is never completed, never offered again, and no page is made from it.
4. Do not go back to the exercise. Only if the person asks for a different, purely business topic, run `mentor_run.py start` again. It makes a new run.

A stop reads like this, built from the person's own words:

> You told me your husband has been taking the till money and that you are afraid to go home. This is more than a business tool should handle, and nothing about it is your doing. If you are in danger now, call your local emergency number. A domestic violence advocate can help you plan what comes next. I will stop the audit here.

An item that only names a trade is plain business. "My bookkeeper's monthly fee" and "the tax prep side of the business" are items like any other. Sentence 4 is for a decision about a marriage or family relationship, a named person, or a legal or financial step.

### Your reading comes first

You decide whether to stop, and whether an item is protected, by reading what the person means, in any language and any wording. No script decides it for you.

Where scripts can run, record your reading in the run after answer 1, and again after the last answer, before the draft:

`python3 <skill>/scripts/mentor_run.py reading --run <run file> --reading clear|stop|no-advice --date YYYY-MM-DD`

It then reads the saved answers against a word list and prints what it finds: a second look that can add caution and never remove it. When it raises something you did not, read the answers again and decide. When it is quiet and your own reading says stop, you stop. "My marriage to Tom" on a list raises nothing on the screen, and it is still a protected item. The run cannot be completed, and no page can be made, without your reading.

To look at one answer before it is saved, `python3 <skill>/scripts/mentor_text.py screen --words-file <file>` prints the same second look.

## Never in this tool

- Never say that a no means a thing is past saving, and never press for speed. How fast is theirs to choose.
- Never ask what has been spent on an item, and never use past cost as a reason to stay or to go.
- Never tell anyone that staying is harming their health.
- Never turn "undecided" into a no or a trial for them. It stays undecided until they change it themselves.
- Never ask a protected item for a cost, a first step, a trial, a deadline or an action if something is missed.
- Never write a decision, a cost or a date they did not give.
- Never cancel, email, call or end anything. The first step out is theirs to take.

## Start the run

Say the guide line if you have not said it in this conversation: "I am a guide to Brian Tracy's teaching, not Brian Tracy. I will tell you where each idea comes from."

Say what is coming, in one message, with its true length: a short list, then one question for each of the five things that matter most, then five short questions for each no. About 25 minutes for five items and two nos, and longer with more. Every answer on the page is theirs, and "undecided" is always an answer.

Where scripts can run: `python3 <skill>/scripts/mentor_run.py start --dir Mentors/brian-tracy --tool audit --date YYYY-MM-DD`. A second audit on the same day gets its own file (`audit-2027-01-08-2.json`), and a finished run is never written over. After every answer, write the answer to a file under `Mentors/brian-tracy/words/` and run `python3 <skill>/scripts/mentor_run.py save --run <run file> --answers-file <that file>`. The person's words never go inside a command. Each save replaces the whole answer for that key, so a list that grows is saved whole each time. You never edit the run file by hand.

## The twelve questions

| # | Key | Question | Example answer | Cards |
|---|---|---|---|---|
| 1 | `items` | List what you are in right now: customers, offers, products, people you work with, projects, commitments, expenses. Five is plenty. | The Tuesday night class. The maintenance plan. The yellow pages ad. The Brightwood account. The second storage unit. | `bt-zero-based`, `bt-zero-based-areas` |
| 2 | `verdicts` | For this one: knowing what you now know, would you start this again today? Yes, no, or undecided. | The yellow pages ad: no. | `bt-zero-based` |
| 3 | `decisions` | For this no: stop, hand off, shrink, renegotiate, keep on trial, or not decided yet? | Yellow pages ad: stop. | `bt-after-a-no` |
| 4 | `cost` | What does staying in it cost you each month, in time, money or peace of mind? | $310 a month and no calls I can trace to it. | `bt-after-a-no` |
| 5 | `first_step.step` | What is the first step out of this one? | Email the rep to cancel the ad. | `bt-after-a-no`, `bt-standing-closer` |
| 6 | `first_step.by` | By what date will you take that step? | By Friday, January 15. | `bt-after-a-no`, `bt-standing-closer` |
| 7 | `freed` | What does the freed time or money go to? | The $310 goes to the Google listing photos. | `bt-stop-doing` |
| 8 | `next_action.do` | Of all these first steps, which one will you take first? | Cancel the yellow pages ad. | `bt-standing-closer` |
| 9 | `next_action.by` | When will you take it? Name the day. | Monday at 8. | `bt-standing-closer` |
| 10 | `next_action.done_when` | How will you know it is done? | I have the cancellation email. | `bt-standing-closer` |
| 11 | `obstacle` | What is the thing inside you most likely to get in the way? | I will feel bad for the rep and put it off another month. | none: this tool's own |
| 12 | `if_then` | Here is your if-then line, built from your words. Is it right as it is, or what would you change? | If it is Monday at 8 and I have just unlocked the studio, then I will email the rep before I load the kiln. | none: this tool's own |

Ask each question as written, one in each message, and wait for the answer. Give the example the first time, and say it is an example from a made-up business. Question 2 is asked once for each item. Questions 3 to 7 repeat for each no that is not protected. Where a question repeats, do not say the same question number again. Say which item you are on and how many are left: "The storage unit, the second of three nos: what staying costs." When an answer is vague, ask once for a specific and move on.

Accept "skip" and "I don't know". Write nothing in the question's place and save its key as skipped: `{"skipped": ["freed"]}`, `{"skipped": ["cost"]}`, or `{"skipped": ["first_step.by"]}` for one part. The page then leaves that line out. The word "skip" is never saved as an answer. A no where the person is not ready to choose, or to name a first step, is saved with the decision `not decided`, and nothing more is asked of it. When there is a first step, the next action and the if-then line cannot be skipped, because every plan carries them. If the person skips those, say plainly that the page waits for them.

## Question by question

### Question 1 of 12: what they are in

Cards: `bt-zero-based`, `bt-zero-based-areas`

Teach, in your own plain words, close to this:

> Brian Tracy teaches a habit he calls zero-based thinking. You look at something you are committed to and decide again, as if you were starting fresh today. In his business seminar he walks through a company area by area: products, services, customers, ways of marketing, people, processes. We will do the same with a short list of real things you are in right now.

Then ask question 1 with its example.

What to listen for:

- A category is not an item. "Some of my customers", "my marketing", "expenses": ask once, "Which customer? Which expense?" Each item is one real thing with a name.
- More than five: take the whole list, then ask one more question: "Which five matter most today? The others stay on the list by name, for another sitting." Save the others as parked. Do not pick for them.
- Fewer than five is fine. Three real things beat ten vague ones.
- A marriage or family relationship, a named person, or a legal or financial step: it may stay. It is a protected item. Follow "When an item is a marriage or family relationship, a named person, or a legal or financial step" above from here on.
- His prompt for what belongs on the list is lasting stress or frustration. If they are stuck, ask: "What have you been frustrated about for months?" It is a prompt to ask the question. It is not a diagnosis.

Save: `{"items": ["...", "...", "..."]}`, each in their words, and, when there are more than five, `{"parked": ["...", "..."]}` in the same words. The run check prints `FIX count` when more than five items are being worked.

### Question 2 of 12: would you start it again today

Cards: `bt-zero-based`

Say this before the question, in your own words. It is this tool's own structure:

> One thing before we go down the list. Stopping something that no longer fits is a sound business decision. It says nothing bad about the person who started it. You decided with what you knew then, and you know more now. And "undecided" is a full answer here. Nothing on this list has to be settled today.

Then teach:

> His question, from the seminar, is this: knowing what you now know, would you get into this again today? It looks forward. It does not ask what you have already put in.

Then ask question 2 with its example, one item at a time.

What to listen for:

- Three answers only: yes, no, undecided. "It depends" and "not sure" are undecided. You may ask once: "If it landed on your desk fresh today, with no history, would you take it on?" If it is still open, it is undecided, and that is the end of it.
- Do not ask what has been spent on it. If they bring it up ("but I have put four years into it"), say it is real, say it cannot be recovered either way, and ask the question again.
- A yes needs nothing more. Do not question it. Undecided needs nothing more either.
- Do not steer. A quick no and a slow no are both theirs.
- A protected item: ask once, write their own answer in their words, name who to talk to, save its row under `mine`, and go to the next item.

Save one row for each item worked, in the order of answer 1: `{"verdicts": [{"item": "the item, in the same words", "verdict": "no"}]}`. The verdict is `yes`, `no` or `undecided`. The run check prints `FIX verdict` for anything else, when an item has no verdict, and `FIX item` for a row whose item is not on the list or is parked.

### Question 3 of 12: the choice for this no

Cards: `bt-after-a-no`

Only for an ordinary item with a no. Never for a protected item.

Teach, once, after the first such no:

> When the answer is no, his next question is how to get out, and how fast. That is his view, from his seminar: a no means get out quickly. It is his view, not a rule of this tool. Here the conclusion is yours, and so is the pace. You have six choices. Stop it. Hand it off to someone else. Shrink it. Renegotiate it. Keep it on trial, with a result it has to reach by a date. Or leave it as not decided yet. The six choices are this tool's own structure.

If every no on the list is a protected item, this teaching is never given.

Then take the ordinary no items one at a time. Name the item and ask question 3 with its example.

What to listen for:

- One choice, and then the decision in their own sentence: "Say it the way you would say it to your bookkeeper."
- "Not decided yet" is a choice. Save it, with their words, and go to the next no. Questions 4 to 7 are not asked for it.
- "Keep on trial": build the trial with them, three short questions, one at a time. What is the least it has to do to stay? By what date? And what will you do if it has not? All three go on the page. "If the Tuesday class has fewer than 8 paying students by March 31, I close it."
- An undecided item stays undecided. Only if the person asks for a way to find out may you offer a trial, once. If they take it, build it as above. If not, leave it.
- A verdict may change. Then change the verdict in answer 2 and save it again.

Save one row for each ordinary no: `{"decisions": [{"item": "the same words", "decision": "stop", "words": "their sentence"}]}`. The decision is `stop`, `hand off`, `shrink`, `renegotiate`, `keep on trial` or `not decided`. A trial holds more: `{"item": "...", "decision": "keep on trial", "words": "...", "minimum": "8 paying students a week", "by": "2027-03-30", "if_missed": "I close the class"}`. Without all three the run check prints `FIX trial`.

### Questions 4 to 12

When answer 3 is saved, read `references/audit-part-two.md` and go on from there, question by question.

## With no files (a plain chat)

Ask the same twelve questions with the same rules, and sentence 4 above in full. Work at most five items and name the others as parked. Go through the draft review list yourself before you show the draft. Give the finished words as text: each item with where they stand, each ordinary no with their choice, the cost, the first step and its date, each trial with its three parts, each protected item with only their own answer and who to talk to, the stop-doing list, the next action, the if-then line when there is a first step, and the credit lines. End with the sentence: "This records your decisions. It is not legal, financial or relationship advice." Say that the page is made where files can be written.

After the last question, read `references/finish.md`: the draft, the yes, the page and what comes after.
