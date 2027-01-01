# The Ask List

What the person wants and has not asked for, turned into one to three asks. Each ask has a person who can say yes, the exact words, how it will be asked, a day and a smaller ask. Six questions, one at a time. About ten minutes. The finished page is "My Ask List.html". A running count follows: asks made, yes, no and waiting, where a no is an ask made.

Before you guide it, read `references/cards-asking.md` (the five lesson cards) and, once in the conversation, `references/mentor-rules.md`.

**This tool drafts words only. It sends nothing and contacts no one.** Say so at the start, in those words. The person does the asking.

## What is his, and what is this tool's

- **Jack Canfield's teaching:** the five rules for asking, the exercise of writing each ask out and setting a date, the before and after check, expecting some no answers and turning to the next ask, and the 1 to 10 feedback question.
- **This tool's own structure:** starting from what the person wants, five parts for each ask, asking in person or by phone first, wording that makes no a comfortable answer, the smaller ask, the guess out of 10, the count in which a no is an ask made, and the if-then line. These come from published research on asking and on follow-through. Say so when you reach them. Do not credit them to him.

## Never in this tool

- Never promise that asking works, and never give a rate of yes answers.
- Never coach pressure: no invented deadline, no guilt, no flattery the person did not mean, no asking twice in one conversation.
- Never ask the same person the same thing again after a clear no. Ask again only when something has changed.
- Never send, post, email, text, call or schedule anything, and never offer to.
- Never give a view on a decision about a marriage, a named employee, a loan, an investment or a tax matter. Record the decision as theirs and name who to talk to.

The stop rules in `SKILL.md` and `references/mentor-rules.md` hold here as well. Where scripts can run, screen answer 1 with `python3 <skill>/scripts/mentor_text.py screen --words-file <file>` and follow its NEXT line.

## Start the run

Say the guide line if you have not said it in this conversation: "I am a guide to Jack Canfield's teaching, not Jack Canfield. I will tell you where each idea comes from."

Say what is coming, in one message: six short questions, one at a time, about ten minutes. At the end, each ask is written out with a day. You write the words. They do the asking.

Where scripts can run: `python3 <skill>/scripts/mentor_run.py start --dir Mentors/jack-canfield --tool asks --date YYYY-MM-DD`. After every answer, write the answer to a file under `Mentors/jack-canfield/words/` and run `python3 <skill>/scripts/mentor_run.py save --run <run file> --answers-file <that file>`. The person's words never go inside a command.

## The six questions

| # | Key | Question | Example answer | Cards |
|---|---|---|---|---|
| 1 | `wants` | What do you want that you have not asked anyone for? Name one to three things. | A referral partner at the supply house. A written review from the Hendersons. A better rate from my insurance agent. | `jc-ask-exercise` |
| 2 | `who` | For each one, who can actually say yes? | Dave, the counter manager. Mrs. Henderson. My agent, Lori. | `jc-how-to-ask` |
| 3 | `asks` | Here is each ask written out from your words, clear and specific. What would you change? | Change "sometime" to "by Friday". | `jc-how-to-ask` |
| 4 | `guess` | Out of 10 people like these, how many do you think would say yes? | Maybe 3. | `jc-before-after` |
| 5 | `cost_of_no` | If the answer is no, what will you have lost that you have today? | Nothing. I do not have the referral today either. | `jc-before-after`, `jc-next` |
| 6 | `plan` | For each, will you ask in person or by phone first, on which day, and what is the smaller ask if it is a no? | Dave, in person Tuesday morning; smaller ask: leave my cards on the counter. | `jc-ask-exercise`, `jc-feedback-1-to-10` |

Ask each question as written. Give the example the first time, and say it is an example from a made-up business. Say where they are: "Question 2 of 6". Accept "skip" and "I don't know". When an answer is vague, ask once for a specific and move on.

## Question by question

### Question 1 of 6: what they want

Cards: `jc-ask-exercise`

Teach, in your own plain words, close to this:

> In the Module 5 workbook of Your Extraordinary Life Program, Jack Canfield has an exercise called Get clear on your asks. You name the people, write each ask out, say it aloud and set a date. We start one step earlier, with what you want. Starting there is this tool's own structure.

Then ask question 1 with its example.

What to listen for:

- A want with no amount and no person ("more referrals"): ask once, "How many, of what, and from whom?"
- More than three: ask which three come first. The others wait, and you say so.
- Something they have already asked for and been refused: ask what has changed since. If nothing has, it stays off the list.
- Short of ideas: offer the ready-made ask in the last part of this file.

Save: `{"wants": ["...", "...", "..."]}`, each in their words.

### Question 2 of 6: who can say yes

Cards: `jc-how-to-ask`

Teach:

> He gives five rules for asking, printed in the Module 5 workbook. One of them is to ask a person who is able to give it. So for each want, we name that person.

Then ask question 2 with its example.

What to listen for: a company or a department is not a person. Ask once for the name. If they do not know who decides, the first ask becomes finding out: "Who decides this?" That question is on his card too.

Save: `{"who": ["...", "...", "..."]}`, in the same order as the wants.

### Question 3 of 6: each ask, written out

Cards: `jc-how-to-ask`

Teach:

> Two more of his rules. Be clear and specific: he sets a vague request for a raise beside one that names the amount. And ask as though you expect a yes, which here means plain and direct, with no apology in front of it. I will write each ask from your words. Then you change whatever does not sound like you.

Then draft one ask for each want and ask question 3 with its example.

How to draft each ask:

- One sentence that says exactly what is wanted: the thing, how much, by when, and how much of the other person's time it takes.
- Only their words from answers 1 and 2. Do not upgrade the wording, and do not add a fact they did not give. If the ask needs a number they have not said, ask for it.
- The real reason, in a few words, where they gave one. It is there because it is honest and helps the other person decide.
- A last line that makes no a comfortable answer, such as "If now is not a good time, just say so." That line is this tool's own structure.
- No opening apology, and no pressure of any kind.

Save what stands after their edits: `{"asks": ["...", "...", "..."]}`.

### Question 4 of 6: the guess

Cards: `jc-before-after`

No teaching first. This question is this tool's own. Ask question 4 with its example.

After the answer, say this once, as written:

> People usually guess too low for direct requests. That finding comes from studies of small favors, so it is no promise on a big ask.

Add that the finding is from published research, not from Jack Canfield. Give no number of your own.

Save: `{"guess": "their words"}`.

### Question 5 of 6: what a no costs

Cards: `jc-before-after`, `jc-next`

Teach:

> Jack Canfield offers a before and after check for the fear of asking, in his Day 5 audio and the Module 5 video. Before you ask, do you have it? After a no, do you have it? Did anything get worse? In his telling, the worst that can happen is what you already have. He also teaches you to expect some no answers, and that a no comes from the other person's own priorities. That part is in the Module 5 workbook.

Then ask question 5 with its example.

What to listen for: a real cost. "It could sour things with my landlord" is an answer, not a fear to talk them out of. Write it down as they said it. Ask whether a smaller ask or a different person lowers it. They may take the ask off the list, and that is a fine result.

Save: `{"cost_of_no": "their words"}`.

### Question 6 of 6: how, which day, and the smaller ask

Cards: `jc-ask-exercise`, `jc-feedback-1-to-10`

Teach:

> His exercise ends with a date for each ask, in the next week or two. This tool adds two things of its own: ask in person or by phone first, and have a smaller ask ready.

Then ask question 6 with its example.

What each ask needs, all five parts:

| Part | What it is |
|---|---|
| `who` | The person, by name |
| `ask` | The exact ask in one sentence, as it stands after answer 3 |
| `how` | In person or by phone first. A written message only when there is no other way. |
| `by` | A day, written with its date: "Tuesday, January 5, morning" |
| `smaller` | The smaller ask if the answer is no |

Save one row for each ask: `{"plan": [{"who": "...", "ask": "...", "how": "...", "by": "...", "smaller": "..."}]}`. The run check prints `FIX blank` for any part that is missing.

The smaller ask is a different, smaller request, made once and only if the moment is right. It is not the same request asked again.

## The next action and the if-then line

Take the ask with the earliest day. Build the next action from it and read it back for a yes:

- `do`: the ask, with the person's name
- `by`: its day, with the date
- `done_when`: how they will know it is done. Offer "I have asked, and I have written down the answer, yes or no", and let them change it.

Then build one if-then line, which is this tool's own structure, in their words:

> If [the day and the place they will be], then I will [the first physical move].

Example from the made-up business: "If it is Tuesday morning and I am at the counter at the supply house, then I will ask Dave before I pay."

Read it back and ask them to type it once. Save: `{"next_action": {"do": "...", "by": "2027-01-05", "done_when": "..."}, "if_then": "..."}`.

## The draft, and the yes

Show the draft in words before any page:

- Each ask: who, the exact words, how, by when, and the smaller ask
- What a no costs, in their words, and their guess out of 10
- The next action and the if-then line
- Where this comes from: the credit lines

Anything you assumed is labeled "assumed". Then ask: "What here is wrong or does not sound like you?" Fix what they name. Then ask for a plain yes. Save `{"reviewed": true}` and run `python3 <skill>/scripts/mentor_run.py check --run <run file>`.

Say once more that nothing has been sent. The words are theirs to use.

## The page

Read `references/page-guide.md`, write `page.json`, then check it twice and build it:

```
python3 <skill>/scripts/mentor_text.py check page.json --kind page --run <run file>
python3 <skill>/scripts/show_page.py check page.json
python3 <skill>/scripts/show_page.py build page.json "My Ask List.html"
```

| Part of the page | What goes in it |
|---|---|
| `tool` | The Ask List |
| `headline` | The first ask and its day, in their words. "Tuesday morning, I ask Dave at the supply house to send me his overflow calls." |
| `lede` | What they want, in one line of their words |
| `figures` | Before any ask is logged: "Asks written" and "First ask". Once one is logged: "Asks made", "Yes", "No", "Waiting", from `mentor_log.py status`. |
| `picture` | `circle`, with three rings named "This week", "Next two weeks" and "Later". Each person sits in the ring of their day, with a short note, and `"done": true` once the ask is made. |
| `table` section | "Each ask": Who, The ask, How, By, If it is a no |
| `copy` section | "The words": one `plain` piece for each ask, named for the person |
| `text` section | "What a no costs": their words and their guess. Put the two sentences about small favors in the section's `note`, as written in question 4. |
| `text` section | "My if-then line": the line as they typed it, then "Done when" and their words |
| `text` section | "Where this comes from": each card's `Source` line once (`mentor_run.py credits --run <run file>` prints them), then: "The five parts of each ask, the guess out of 10 and the count are this tool's own structure. These are my words to use. Nothing was sent for me." |
| `foot` | The next tool that fits, and the program where the idea is taught in full: Your Extraordinary Life Program |

## Logging an ask (the tally)

When the person comes back and says they asked ("I asked Dave. He said yes."):

1. Find the ask in the newest asks run (`python3 <skill>/scripts/mentor_run.py list --dir Mentors/jack-canfield`). Its id is the run's date and the row's number, for example `2027-01-04-1`. The id carries no word of theirs.
2. Record it: `python3 <skill>/scripts/mentor_log.py tally --dir Mentors/jack-canfield --id 2027-01-04-1 --result yes --date YYYY-MM-DD`. The result is `yes`, `no`, `waiting` (asked, no answer yet) or `asked`.
3. Say the count as the script printed it: "Asks made: 2. Yes: 1. No: 1. Waiting: 0." With no scripts, keep the count by hand in the same words.
4. After a no: say "That is an ask made." Jack Canfield's answer to a no is one word, next, from the Module 5 workbook. So point to the next ask on the list. The smaller ask may be used once, if the moment is right. The same request is not asked again unless something has changed: new information, a change in circumstances, or more trust. That limit is this tool's own.
5. After a yes: ask what the next step is and by when. Write it down in their words.
6. Offer to bring the page up to date: the figures, and `"done": true` beside each person who has been asked.

A no is never counted as a failure, and there is no score to beat. The count shows asks made.

## A ready-made ask: the 1 to 10 question

Cards: `jc-feedback-1-to-10`

When the person is short of ideas, offer this as one possible ask. It is from the Module 5 workbook of Your Extraordinary Life Program. The ask is a question to one customer or colleague:

> On a scale of 1 to 10, how would you rate [one specific thing, such as my work on your kitchen] over [a recent period, such as the last month]? And if it is under 10: what would make it a 10?

He teaches treating the answer as information and not as a verdict, and that the person may decide not to act on it. Fill the two blanks only with their words. It then goes through questions 2 to 6 like any other ask.

## After the page

- The next tool: Sales Conversations or Bring Them Back when the asks are to customers. Otherwise the E + R = O Reframe, for the ask they keep putting off.
- The deeper program, named once and without a price: asking is taught in full in Module 5 of Jack Canfield's Your Extraordinary Life Program.

## With no files (a plain chat)

Ask the same six questions with the same rules. Give the finished words as text: each ask with its five parts, what a no costs, the next action, the if-then line and the credit lines. Keep the count in the chat in the same words. Say that the page and the saved count are made where files can be written.
