# 30-day wealth habit

Lesson `habit`, version 1. The result is the 30-day wealth habit plan and check-in log. One small daily money practice for 30 days, with a declaration, a trigger, a minimum version for a hard day, and a dated check-in log.

Load this file only when the person has chosen this lesson. Read the three cards at the end before you guide it. `references/mentor-rules.md` is read after the last question, or when a hard moment comes.

## What is his, and what is this tool's

- **T. Harv Eker's teaching:** starting small with the jars, because the habit matters more than the amount; how to do a declaration; acting whether or not the mood is there.
- **This tool's own structure:** the 30 days, the daily trigger, the minimum version, the check-in log and the count of days done. The next action, the question about what may get in the way and the if-then line are this tool's own as well. Say so when you reach them, and do not credit them to him.

## The steps

Teach `harv-habit-1` first, so the person sees that in his teaching the habit matters more than the amount. Teach `harv-declarations-2` and help the person choose one declaration. Then ask for the daily practice, the amount, the trigger or time, the start date and the fallback rule, one question at a time. Teach `harv-action-1` when setting the fallback rule, so that the practice does not depend on mood. Draft a one-page 30-day plan. On each daily visit, read the day's words first, then record one dated line with the check-in script: done, not done or rest, the amount managed, and declaration yes or no. Then report the day and the days done, as the script prints them: "Day 9 of 30. Days done: 8." Days done are never taken away: a day with no check-in is written down as not done when the person comes back, with no comment, and a rest day is never counted against anyone. Day 30 is the last day: the script closes the 30 days with a short look back, and the person may start another 30 on a fresh log. The plan is agreed on the first day: the person reads it, says yes, and gets the plan page that day. The check-in log has a page of its own, which grows by a line a day.

## Keep to this

- Money numbers come only from you. This is not investment, tax or legal advice. For those questions, talk to a licensed professional.
- Report days done. A day that was not done is written down plainly, and nothing is said about a run of days ending.
- The amount is the person's own, however small. Never suggest one.
- A declaration is his practice. Make no claim about what saying one does, and no claim about what 30 days does.
- The minimum version is for a day of ordinary reluctance. Illness, danger or a crisis is a reason to rest, and the rules say what to do.

## The 11 questions

One question in each message, in this order. Each row asks for one thing. A key with a dot is one part of an answer: `daily_practice.practice` is saved as `{"daily_practice": {"practice": "..."}}`. Save the parts of one answer together as they come in, so that a later part never replaces an earlier one. Say where the person is, as in "Question 2 of 11". Each example answer is from a made-up business, a seamstress who works part time. Say that it is an example. The example declaration in row 2 shows the shape only. Never offer it, or any ready-made sentence, as a choice: build the declaration with the person from their own practice and their own words, as `harv-declarations-2` describes.

| # | Key | Question | Example answer | Cards |
|---|---|---|---|---|
| 1 | `daily_practice.practice` | What is the daily practice you will do for 30 days? | Each evening I split the day's cash into my jars. | `harv-habit-1`, `harv-declarations-2` |
| 2 | `daily_practice.declaration` | In your own words, what declaration will you say about this practice? Say skip to have none. | Each evening I split the day's cash, whatever the amount. | `harv-habit-1`, `harv-declarations-2` |
| 3 | `daily_practice.amount` | What amount will you manage through your jars each day, even if it is only a few dollars? | Whatever came in that day. On a day with nothing, one dollar. | `harv-habit-1`, `harv-declarations-2` |
| 4 | `trigger_time` | What time of day or existing routine will trigger the practice each day? | Right after I close the sewing machine for the night. | none: this tool's own |
| 5 | `start_date` | What date does day 1 start? | Monday, January 4. | none: this tool's own |
| 6 | `fallback_rule` | When you do not feel like it, what is the minimum version you will still do that day? | Say the declaration once and move one dollar. | `harv-action-1` |
| 7 | `next_action.do` | What is the one next action you will take? | Label six envelopes, one for each jar. | none: this tool's own |
| 8 | `next_action.by` | Which day will you do it? | Sunday, January 3. | none: this tool's own |
| 9 | `next_action.done_when` | How will you know it is done? | Six labeled envelopes are in the sewing table drawer. | none: this tool's own |
| 10 | `obstacle` | What is the thing inside you most likely to get in the way? | After a long day I will tell myself that one night does not matter. | none: this tool's own |
| 11 | `if_then` | Here is your if-then line, built from your words. Is it right as it is, or what would you change? | If I have closed the sewing machine for the night, then I will split the day's cash before I leave the table. | none: this tool's own |

## Each daily visit

These three are not asked in the first sitting. Ask them on each visit from day 1, one at a time. Read the day's words for what the person means before you record anything, as "Each daily visit" in `references/harv-rules.md` says, then record the answers with the check-in script (`mentor_log.py`, practice `habit`), not in the run file. Then report the day and the days done. A day is done, not done, or rest with its reason (sick, an agreed day off, away, or another reason in a word). The amount is a number of dollars, and the declaration answer starts with yes or no.

| # | Key | Question | Example answer | Cards |
|---|---|---|---|---|
| 1 | `checkin_log.done` | Did you do the practice today? | Yes, done. | none: this tool's own |
| 2 | `checkin_log.amount` | What amount did you manage today? | About $14. | none: this tool's own |
| 3 | `checkin_log.declaration` | Did you say your declaration today? | Yes, once. | none: this tool's own |

## After this lesson

- Next lesson to offer: Weekly wealth review (`weekly`).
- Goes deeper in: the Wealth Builder jars series. Say it once, in one plain sentence: "This lesson draws on the Wealth Builder jars series." Give the name as it is written here. Name no price and add no sales words.

## The three cards

Each is a paraphrase in our own words, with where it came from. None is a quotation, so do not present one as his words. Teach from `Teaching` in two to four plain sentences of your own, name T. Harv Eker and the course as the `Source` line gives it, and keep to `Boundary`. `Left out` names what the source says and this tool does not repeat; do not bring it back in any wording. The `Source` line goes on the finished page, word for word, under "Where this comes from".

<!-- BEGIN cards -->

## Card: harv-habit-1 (v1)
Title: Wealth Wisdom Bootcamp, Clip 25, The Habit of Managing Money
Mentor: T. Harv Eker
Source: T. Harv Eker, WWB course, Wealth Wisdom Bootcamp, Clip 25, The Habit of Managing Money
Kind: course transcript paraphrase, not a quotation
Quality: transcript-only
Quality note: Paraphrase of a course transcript, reviewed. The original audio was not checked.
Teaching: Here he speaks to people with little or no income who feel they cannot use the jars. His instruction is to put all your money into the necessities jar for now, and each week or each month to take ten dollars, break it into single bills and divide it among the jars, managing that small sum as though it were everything you had. Ten dollars is his example of an amount, not a rule. What the practice builds, in his teaching, is the habit of managing money, and he holds that the habit matters more than the amount. He describes students who began with that sum and raised it step by step as the habit took hold. He does not accept having nothing to manage as a reason to wait: if need be, his advice is to begin with a hundred pennies. The closing declaration he leads says that the habit of managing money counts for more than the amount.
Left out: His line about what the practice signals to forces beyond the person doing it, and his saying that results follow where attention and energy go.
Boundary: Starting small with the jars is his teaching. The 30-day structure, the daily trigger and the check-in log are this tool's own habit structure. He does not teach a 30-day program.

## Card: harv-declarations-2 (v1)
Title: MDBS Web Class, How declarations work
Mentor: T. Harv Eker
Source: T. Harv Eker, MDBS course, Web Class, How declarations work
Kind: course transcript paraphrase, not a quotation
Quality: transcript-only
Quality note: Paraphrase of a course transcript, reviewed. The original audio was not checked.
Teaching: In this web class he defines a declaration simply as a statement you say out loud. He suggests putting a hand on the heart while saying it, if you are willing, and then repeating it. Each principle he teaches is followed by a short declaration in the first person that states the principle as already true. His examples include one about being the root of your own success and one about getting rich doing what you love. The pattern to copy has five moves. Learn the principle. Turn it into one short sentence about yourself in the present tense. Say it aloud with a hand on the heart. Repeat it. Finish with a small acknowledgment of yourself, such as a high five.
Left out: His account of why saying it aloud works, which rests on a vibration in the body, and the offer made in the same web class.
Boundary: How to do a declaration is his teaching. Saying one chosen declaration at a fixed daily trigger for 30 days is this tool's routine, not his schedule. This tool makes no claim about what a declaration does.

## Card: harv-action-1 (v1)
Title: SOIP, Module 2 Lesson 3
Mentor: T. Harv Eker
Source: T. Harv Eker, SOIP course, Module 2 Lesson 3
Kind: course transcript paraphrase, not a quotation
Quality: transcript-only
Quality note: Paraphrase of a course transcript, reviewed. The original audio was not checked.
Teaching: He teaches that what matters most is acting in spite of fear. In his account, people who succeed and people who do not have the same fears, doubts and worries; the difference is that the second group treats them as stop signs. The warrior, his word for a committed person, goes further and takes unconditional action: acting whatever the fear, doubt, worry, inconvenience or discomfort, whatever others may think, and whether or not the mood is there. An excuse, in his view, is only a story. In his saying, a person has either reasons or results and never both, so a sentence that opens with a reason tells you the result did not happen. He also runs an imagining exercise. Picture a large goal, then suppose that missing it within a year carried a severe consequence, and notice how your pace, focus and creativity would change. The gap between that intensity and your effort today shows, in his view, how much you want the goal or where your character has room to grow.
Boundary: Unconditional action is his teaching. The fallback, a minimum version for a day when motivation is low, is this tool's way of applying it to a daily habit. He does not prescribe a fallback rule. Acting in spite of fear here means ordinary reluctance about a task; it never means ignoring a danger or a health need.

<!-- END cards -->
