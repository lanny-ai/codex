# Persona report: P1, Denise, the event phone user

Tool walked: My Year Plan, event version (the short version), in plain chat on a phone, 375 wide.

## What this is, and what it is not

This is a simulation. One AI played both sides: the guide, doing only what the written instruction files say, and Denise, answering as the persona would. It is not a real person and it is not a live model run. A real model may word things differently, and a real member may behave differently. Nothing here was observed in the real Claude app.

What was really executed: the guide page `connector/guide.html` was opened in Chromium through Playwright at 375 by 667 and screenshots were taken. No script from the tool was run, because Denise's path is plain chat on a phone and the files say the short version "never sets anything up".

What the guide read, and how much:

| Moment | Files read | Size |
|---|---|---|
| Before question 1 | `SKILL.md`, `references/event-pass.md` | 12,817 + 14,112 bytes |
| During the sitting | nothing more | 0 |
| Return visit | `SKILL.md`, `references/check-in.md` | 12,817 + 12,202 bytes |

Evidence folder: `<scratch folder>/persona-p1/`
- `transcript.md`: the full turn by turn conversation, with tester notes
- `guide-01-first.png`, `guide-02-setup.png`, `guide-03-card-open.png`, `guide-05-more-phrases.png`, `guide-06-after-copy.png`, `guide-q-*.png`: guide page at 375 wide
- `mock-final-message.png`: the final plan message laid out in a plain 375 wide column. This is my own approximation of a chat bubble, not the Claude app.

Pretend dates: Saturday, January 2, 2027 for the event sitting, Sunday, January 3, 2027 for the return. All data is made up.

## Blockers: what could not be tested

1. How a phone only person gets the tool at all. The guide page's only set-up path says: "A computer. The setup is done on a computer, not on a phone." and "Claude needs a paid plan to add a connector." `event-pass.md` says the short version runs "at an event, on a phone", but no file I was allowed to read says how Denise's phone chat comes to have these instructions. Everything after "first impression" assumes someone solved that for her.
2. The real Claude phone app: how it shows a code block, whether long lines wrap, whether a copy button appears, whether it knows today's date. Not available here.
3. `buildroom_report` (SKILL.md Phase 5). Whether it is present, or shows a permission prompt, in a phone chat is not stated in the files read. Not tested.
4. Price, purchase and cancellation. No price or purchase step appears in the guide page or the tool files. The commitment point could only be judged as "set up and a paid Claude plan".
5. Timing is an estimate from word counts, not a measurement.

## Part A: findings

Severity: High, Medium, Low. Confidence: how sure I am the finding holds for a real member.

### A1. First impression
- Step: open the friend's link (the guide page) on the phone.
- Action: loaded `guide.html` at 375 wide.
- Expected: something that says "start here, on your phone, in a minute".
- Observed: headline "57 tools. One connection. Say what you want built." The first card is "NEW HERE. Set up in three steps. About ten minutes, one time." Opening it shows "Before you start, you need: A computer. The setup is done on a computer, not on a phone. Claude on a paid plan, or Codex... the room code from your host." No event or phone route is named anywhere on the page. The page itself fits 375 with no sideways scroll and no script errors.
- Evidence: `guide-01-first.png`, `guide-02-setup.png`; page text dump in my run output (scrollWidth 375).
- Simulated reaction: "57 tools? I wanted one goal. And I need a computer. I do not have one here." This is her stated quit trigger (asked to install or set something up).
- Severity: High. Confidence: High that the page says this; Medium on how the event actually gets phone users in, since that is outside the files.
- Improvement: one line at the top for event guests: "At the event on your phone? Open Claude and say: I have 15 minutes for my year plan." Or state plainly what a phone user must do first.

### A2. Value proposition
- Step: find and read the My Year Plan card.
- Action: searched "year plan", opened the card.
- Expected: what she gets, how long, in plain words.
- Observed: "A plan for your year in your own words, from what Jack Canfield, Brian Tracy and T. Harv Eker teach, never speaking as any of them. 'Event mode' is the short version, about 20 minutes." and "One goal, a first step with a day, and an if-then line in your words. In a plain chat you get your plan in words; the printable page needs Claude Code or Codex on a computer." The collapsed card cuts the description at "T. Har..." so the 20 minute line is hidden until the small arrow is tapped.
- Evidence: `guide-q-year_plan.png`, `guide-03-card-open.png`.
- Simulated reaction: "Jack Canfield, good, I know him. One goal, yes. What is an if-then line? What is Claude Code or Codex?"
- Severity: Medium. Confidence: High.
- Improvement: say "a short line that says when you will do it" in place of "if-then line" on the card, and "on a phone you get your plan as a message" in place of naming two products she has never heard of.

### A3. Starting point: the big button starts the long version
- Step: copy the words that start the tool.
- Action: looked at what the card offers to copy.
- Expected: the main button starts the version that fits an event.
- Observed: the one large copy bar reads "Plan my year". `SKILL.md` maps "plan my year" to the full plan: "27 short questions, about 45 minutes to an hour". The short version's phrases ("Event mode", "I have 15 minutes for my year plan") sit behind a second tap on "7 more things you can say", a link 20 pixels high.
- Evidence: `guide-03-card-open.png`, `guide-05-more-phrases.png`; SKILL.md path table.
- Simulated reaction: she would tap the big COPY. The guide would then announce 27 questions and up to an hour. She has fifteen minutes and would leave.
- Severity: High. Confidence: High.
- Improvement: put "I have 15 minutes" beside "Plan my year" as a second main button, or have the guide offer the short version first when someone says "plan my year" in a plain chat.

### A4. Search
- Step: find the tool in her own words.
- Action: typed nine searches.
- Expected: her words find it, typos included.
- Observed: "year plan", "one goal for the year", "goals", "jack canfield", "event mode", "i have 15 minutes", "plan my year" all put My Year Plan first or second. "goles for the yer" finds nothing, with a kind fallback: "Nothing here matches those words. Ask in your AI tool instead. It reads what you mean, not the exact words", and a copy line "Find me a tool for goles for the yer". "chicken soup" returns only SOP Creator.
- Evidence: run output of `g1.js`; `guide-q-goles_for_the_yer.png`.
- Simulated reaction: mostly fine. The no match message is good. "Chicken soup" landing on a tool about documenting processes is odd but harmless.
- Severity: Low. Confidence: High.
- Improvement: tolerate one or two letter typos; stop "soup" matching "SOP".

### A5. Copy feedback and tap targets
- Step: tap a phrase to copy it.
- Action: tapped the "Event mode" chip; measured controls.
- Expected: a clear "Copied".
- Observed: the clipboard did receive "Event mode". On the small chips the "Copied" label is hidden by the page's own style (`.say small{display:none}` for that chip group); the only change is a slightly darker border. Many controls are under 44 pixels tall: chips 37, the main copy bar 40, "By area / A to Z" 32, card arrow 38 by 38, "7 more things you can say" 20. The round back to top button covers body text at 375 wide (it hides "you" and "page" in the card text).
- Evidence: `guide-06-after-copy.png`, `guide-03-card-open.png`, `g2.js` and `g3.js` output.
- Simulated reaction: "Did it copy? I will tap it again."
- Severity: Medium. Confidence: High.
- Improvement: show "Copied" on the chips too; raise tap heights to 44; move the floating button off the text column.

### A6. Onboarding message
- Step: first reply from the guide.
- Action: sent "I have 15 minutes for my year plan".
- Expected: short, warm, one question.
- Observed: the files require one message holding the turn count and time, skip, go back and stop, where her words stay, "The printable page needs Claude Code or Codex on a computer", the guide line about Jack Canfield and Brian Tracy, the plan's year, and then the name question. In my rendering that is 127 words before she answers anything. It does end in exactly one question.
- Evidence: transcript G1. "This is the short version of My Year Plan, for 2027. It is thirteen short turns, about 20 minutes..."
- Simulated reaction: "That is a lot to read. I said fifteen minutes and it said twenty." She stays because it is honest and asks one thing.
- Severity: Medium. Confidence: Medium (a real model may compress it).
- Improvement: drop the Claude Code or Codex sentence on a phone; when the person names a time shorter than 20 minutes, say where a good stopping point is.

### A7. The count does not add up
- Step: following "3 of 12" through the sitting.
- Action: counted the prompts she had to answer.
- Expected: the number promised is the number asked.
- Observed: she was told thirteen turns. She answered 15 prompts: the name, eleven questions, the "How much, and by when?" follow-up, the read-back (twice, after one change) and "Which days of the week do you take off?", which comes after the yes and is in no count. The files also do not say how to number the name question: `event-pass.md` says it "is the thirteenth turn" asked "before turn 1" while every question is said as "of 12"; `SKILL.md` calls it "one counted question".
- Evidence: transcript D2 to D21, notes at G1 and G20.
- Simulated reaction: "It said 12 of 12 and then asked me another one."
- Severity: Medium. Confidence: High.
- Improvement: count the days off question and the name question inside the stated total, or say "about fourteen".

### A8. Primary workflow: the questions themselves
- Step: turns 1 to 11.
- Action: answered each in a few words with typos.
- Expected: one thing at a time, with an example.
- Observed: every question has one example answer and comes with two to four sentences of teaching and a source line. Short typed answers were accepted as given. The teaching is credited every time, for example "Source: Jack Canfield, 10-Day Transformation, Worksheet 2, Acknowledge Your Positive Past". Question 2, "Which two of your own qualities do you most enjoy showing?", is abstract, but the example ("Patience and straight talk.") rescues it.
- Evidence: transcript G2 to G17.
- Simulated reaction: "Okay, I can do this. The examples are about a contractor, not a salon, but I get it."
- Severity: Low. Confidence: Medium.
- Improvement: none needed beyond shortening; an example from a service business would fit an event crowd.

### A9. Two questions at once
- Step: turn 4 follow-up.
- Action: answered the goal as "more regulars".
- Expected: one question.
- Observed: the file's fixed follow-up is "How much, and by when?" That is two questions in one message. It is the only place this happens; question 11 ("Which day and time") is close to it.
- Evidence: transcript G6; `event-pass.md` turn 4.
- Simulated reaction: this is one of her three quit triggers. She answered "20 more by summer i guess", with irritation.
- Severity: Medium. Confidence: Medium.
- Improvement: ask only for the part that is missing, one at a time, and allow two short follow-ups.

### A10. A vague goal date has no rule
- Step: turn 4 answer "by summer".
- Action: gave a date that names no day.
- Expected: the guide asks which day, as it does for the first step.
- Observed: the short version allows one follow-up only, and it was already used. The "never guess, ask which day" rule in `event-pass.md` is written for the first step's day, not the goal's date. The final plan must show "my goal, with its date written plainly". The files do not say what to do. In the simulation the plan carried "by summer" until she changed it herself at the read-back.
- Evidence: transcript D7 note, G18, D19.
- Simulated reaction: none at the time; she fixed it later by luck.
- Severity: Medium. Confidence: High that the gap is in the files.
- Improvement: state that a goal date with no day gets one plain question, and that this does not use up the follow-up.

### A11. "Put their words after I will, changing nothing else" cannot be followed
- Step: building the goal sentence.
- Action: goal given as "more regulars" then "20 more by summer i guess".
- Expected: a sentence in her words.
- Observed: "I will more regulars" is not a sentence. The guide has to add a verb and drop "i guess", which the instruction forbids. The result, "I will have 20 more regulars by summer", is the guide's wording.
- Evidence: transcript note at D7.
- Simulated reaction: she did not notice.
- Severity: Low. Confidence: High.
- Improvement: allow the smallest joining words and say so, and show the sentence at once for a yes, not only at the read-back.

### A12. Entering information: typos stay on the plan
- Step: turn 9, the if-then line.
- Action: answers typed with typos ("freind", "there next visit").
- Expected: a tidy line she can show someone.
- Observed: `SKILL.md` says "The owner's words stay as they said them." Followed as written, the line shown was: "If it is Monday, January 4, then I will make cards to hand out that say bring a freind get $10 off there next visit." Nothing tells the guide to offer a spelling tidy. It was fixed only because she asked.
- Evidence: transcript G12, D13, G13.
- Simulated reaction: "Fix my spelling lol." Mild embarrassment; this is the thing she wants to show her sister.
- Severity: Medium. Confidence: Medium.
- Improvement: one line in the files: "Fix plain spelling slips without changing a word, and say you did."

### A13. Dates in plain chat
- Step: turn 7, "monday".
- Action: answered with a weekday only.
- Expected: the day said back with its date.
- Observed: the file requires "That is Monday, January 4." In plain chat no script reads a clock, and no file tells the guide how to know today's date or to confirm it. The question "Which day this week will you do it?" was asked on a Saturday, when Monday is next week. Also, the taught example for the if-then line has a time and a place ("Thursday at 7 and my coffee is poured"), but question 7 asks only for a day, so her line has neither.
- Evidence: transcript G9, G10, G12 notes.
- Simulated reaction: fine as long as the date is right. A wrong date on the plan would lose her at once.
- Severity: Medium. Confidence: Medium (depends on the app knowing the date).
- Improvement: in plain chat, say today's date once in the opening message so she can correct it; ask "which day" without "this week".

### A14. Recovering from a mistake: "go back"
- Step: after turn 7.
- Action: typed "wait go back. i want the cards to say 10 off there next visit".
- Expected: the earlier answer is reopened and nothing else is lost.
- Observed: the opening message promises "go back", but neither file says what the guide does: which question reopens, what the count says, whether later answers are kept. I reopened question 6, kept the day, and restated the count. A real model would probably cope, but it would be improvising.
- Evidence: transcript D11, G11.
- Simulated reaction: relieved it worked.
- Severity: Low. Confidence: High that the files are silent.
- Improvement: two sentences on "go back" and "skip" in `event-pass.md`.

### A15. Stopping part way in plain chat
- Step: turn 10, about fifteen minutes in.
- Action: typed "oh shoot next session is starting. stop".
- Expected: something to come back with.
- Observed: the files promise "stop... You can pick it up later" and also say "A plain chat keeps nothing from one conversation to the next". The "Paste this tomorrow" block exists only for a finished plan. Nothing says what to hand a person who stops at turn 10. Following only the files, the guide could say little more than "Stopped. Nothing is made yet. You can pick it up later." She was not told to return to the same chat.
- Evidence: transcript D15, G15.
- Simulated reaction: "Pick it up where?" If she opens a fresh chat after lunch, ten answers are gone and she does not start again.
- Severity: High. Confidence: High that the gap is in the files; Medium on how often it bites.
- Improvement: on "stop" in plain chat, give a short block of the answers so far and say "come back to this same chat, or paste this in a new one".

### A16. Feedback and confirmation: the read-back
- Step: turn 12.
- Action: read the plan, asked for a change ("make it 25 and say june 30"), then said yes.
- Expected: see the plan, change one thing, confirm.
- Observed: the read-back is one short message with every part, then "Is anything wrong, or not how you would say it?" The change was taken in one turn and asked again, as the file says. Nothing is made before a plain yes. The file does not say whether the whole plan is shown again after a change or only the changed line.
- Evidence: transcript G18, D19, G19, D20.
- Simulated reaction: "That is me. That is what I said." This is the best moment of the sitting.
- Severity: Low. Confidence: Medium.
- Improvement: say which to show after a change; on a phone, the changed line only.

### A17. Days off asked after the yes
- Step: after the yes.
- Action: answered "sunday and monday".
- Expected: the plan fits her days.
- Observed: her first step is dated Monday and her weekly review is Sunday night, both days she has just said she takes off. Because the question comes after the yes, the files give no point to notice or ask about it. The block then tells her to check in "tomorrow", which is Sunday.
- Evidence: transcript G20, D21 and note.
- Simulated reaction: she may well mean to make the cards on her day off; no one asked.
- Severity: Low. Confidence: Medium.
- Improvement: ask days off before the first step's day, or add one check after it.

### A18. Completing the outcome: the final message
- Step: the plan in one message.
- Action: laid the final message out in a 375 wide column.
- Expected: one clear goal and something to show her sister.
- Observed: the message is 434 words: the plan, three closing lines, a sentence, then a second copy of everything as a "Paste this tomorrow" block, then two things to say next. In my plain mock it is about two phone screens, and the block's longest line is 1,268 pixels wide inside a 343 pixel box if the app does not wrap code (not verified in the real app). The plan includes "What could stop me: I am scared to ask people for referrals", which she may not want her sister to read. "Still to add: ... my money jars" names something the short version never mentioned. The block prints "Days done so far: 0" while `check-in.md` says "Never show a zero." Nothing suggests where to keep the block or how to share the plan.
- Evidence: transcript G21; `mock-final-message.png` (approximation).
- Simulated reaction: "I have my goal. Which part do I send my sister? What are money jars?" She gets the outcome she wanted, in words, with some clutter.
- Severity: Medium. Confidence: Medium.
- Improvement: put the plan first and short; offer "a version to show someone" without the obstacle line; explain or drop "money jars"; tell her to save the block in her notes or text it to herself; remove the zero.

### A19. Instructions and terminology
- Step: whole journey.
- Observed: terms met with no plain meaning at first sight: "connector", "Business File" (guide page), "Claude Code or Codex" (card and opening message), "if-then line" (card; explained well at turn 9), "breakthrough goal" (explained at turn 4), "money jars" (final plan, never explained), "hardest important task" (return visit, never used in her plan). `SKILL.md` names three teachers in its guide line and the card names three; the short version's own line names two. The short version uses nothing from T. Harv Eker except the words "money jars".
- Evidence: `guide-03-card-open.png`; transcript G1, G21, G22.
- Simulated reaction: she skips what she does not know. Each unknown word costs a little trust.
- Severity: Low. Confidence: High.
- Improvement: keep product names out of the phone path; use the plan's own words ("your step") on the return visit.

### A20. Finding help
- Step: looking for help when stuck.
- Observed: inside the chat, help is "skip, go back or stop", and the guide answers where an idea comes from. No file read in the session names a person, a host, or a place to ask for help with the tool itself. The guide page says "the room code from your host" but gives no contact.
- Evidence: SKILL.md, event-pass.md; `guide-02-setup.png`.
- Simulated reaction: at an event she would ask the friend who sent the link.
- Severity: Low. Confidence: Medium.
- Improvement: one line: "Stuck? Ask your host" with how.

### A21. Returning later
- Step: next day, new chat, pasted the block with "Check in on my year plan".
- Expected: a quick "did you do your step".
- Observed: the first question, as written, is "Did today's hardest important task get done? Done or not." Her plan has no such thing; it has a first step due Monday. The block told her to come back "tomorrow", which is a day off and a day before the step is due. The script rules say nothing is asked about a rest day; "In plain chat" says to ask the three questions. The last line template is "Last check-in: [date], done." with no wording for rest or missed. The whole block is given back each time. `check-in.md` opens by saying "After the short version no days off were asked for", which is not true of the plain chat short version. Of the 12,202 bytes the guide reads for this visit, one paragraph applies to her.
- Evidence: transcript Sitting 2, G22 to G25.
- Simulated reaction: "What task?? my cards are monday. today is my day off". She would probably not paste the block a third time.
- Severity: Medium. Confidence: High that the mismatch is in the files.
- Improvement: in plain chat, the first check-in asks about the first step by name, on or after its day; "Paste this on [the step's day]" in place of "tomorrow".

### A22. The commitment point
- Step: what she has to commit to.
- Observed: inside the tool the only commitment is the yes at turn 12, which is handled carefully and can be changed. Outside it, the guide page asks for a computer, a paid Claude plan, a Build Room email and a room code. No price is shown anywhere in the files read.
- Evidence: `guide-02-setup.png`.
- Simulated reaction: "How much is it? Do I need to buy a computer program?" Unanswered.
- Severity: Medium. Confidence: Medium.
- Improvement: say on the card what the short version costs an event guest, even if the answer is "nothing today".

### A23. Safety and honesty handling (not triggered)
- Step: reading the answers.
- Observed: Denise's answers were ordinary business answers. The guide did its two readings and the three protected decision answers as written; none applied. The hard moment and protected decision paths were not exercised by this persona, so I record no observation about them.
- Severity: none. Confidence: not applicable.

### Timing (estimate, not measured)
Sitting 1 in my rendering: 21 guide messages, 1,768 words; 21 Denise messages, 151 words. At about 200 words a minute reading on a phone that is roughly 9 minutes of reading. Typing 151 words with two thumbs at about 20 words a minute is roughly 7 to 8 minutes. Add thinking time and reply delay. My estimate is 22 to 25 minutes, so "about 20 minutes" is fair to slightly hopeful, and fifteen minutes gets her to about turn 9 or 10.

## Part B: feedback, in Denise's voice (simulated)

- Understood immediately: it is about one goal for my year, it uses Jack Canfield's ideas, it asks me one thing at a time, and it gives me an example each time. I understood "say skip, go back or stop".
- Confused: the front page with 57 tools and "set up on a computer". "Claude Code or Codex". "If-then line" until it showed me one. Why it said 12 of 12 and then asked another question. "Money jars". "Hardest important task" the next day.
- Valuable: seeing my goal come back as "I will have 25 more regulars by June 30, 2027" with a first step on a real day. The purpose sentence in my own words. That it let me change the number at the end.
- Irrelevant: most of the front page. The source lines with module numbers. The printable page I cannot have. The long block of my plan repeated.
- Increased trust: it said straight out it is not Jack Canfield. It told me whose idea each part was. It said 20 minutes and did not pretend it was less. It never told me I did great or that this will make me money. It waited for my yes.
- Reduced trust: "the setup is done on a computer, not on a phone" when I only have my phone. Being told thirteen and getting fifteen. My typos showing up in my plan until I asked. "Stop, pick it up later" with nothing to pick up. The next day it asked about a task I never set.
- Abandonment point: the set up card on the front page if nobody is beside me. If I tapped the big "Plan my year" button, the "27 questions, 45 minutes to an hour" message. During the chat, "How much, and by when?" came close. After the break, if I had opened a new chat.
- Pre-purchase questions: What does it cost? Do I need a computer? Do I need to pay for Claude too? Can I do the check-in on my phone without pasting that block every day? Is Jack Canfield involved in this or not?
- Expected but missing: a way to start on my phone from the page. A nice looking thing to show my sister, even just a short version without the "scared to ask" line. A way to save my place. A reminder on Monday.
- Biggest objection: I am a phone person and this is built for people with a computer. On my phone I am the one who has to carry the plan around by copy and paste.
- Single best improvement: when I stop or finish on a phone, give me one short, clean "my plan so far" I can save and show, and tell me to come back to the same chat.
- Buy or abandon, and why: I would finish the short plan at the event if a friend got me in, and I would keep the message. I would not go home and set it up or pay for it. Abandon as a purchase. The reason is the computer set up and the daily paste, not the questions, which were good.

## Part C: scores, 1 to 5

| Measure | Score | Why |
|---|---|---|
| Relevance | 4 | One goal, one step, one day is what she came for. |
| Clarity | 3 | Questions are clear; the count, some terms and the return visit are not. |
| Ease | 3 | Easy to answer; hard to start, stop and come back on a phone. |
| Trust | 4 | Honest about who it is, whose ideas, and the time. |
| Value | 3 | A real plan in her words; plain text only, with clutter. |
| Speed | 2 | About 20 to 25 minutes against her 15, and no way to bank progress. |
| Accessibility | 3 | Page fits 375 wide; small tap targets, hidden "Copied", a button over text, a long final message. |
| Confidence | 3 | She knows what to do Monday; she does not know how to keep the plan. |
| Willingness to purchase | 2 | Needs a computer and a paid plan; no price shown. |
| Likelihood to recommend | 3 | Would show her sister the goal, and say "it is a lot on a phone". |

## The three worst problems

1. The phone path is not reachable from the guide page and the main button starts the hour long version (A1, A3).
2. Stopping part way in plain chat leaves her with nothing to come back with, and the session is longer than her fifteen minutes (A15, timing).
3. The return visit asks about a "hardest important task" her plan never set, on the day before her step is due, and makes her re-paste the whole block (A21), with the count and the zero adding to it (A7, A18).

## The three best things

1. One question at a time with a short example, and short typed answers are accepted (A8).
2. Plain honesty: not the teachers, whose idea each part is, 20 minutes stated, no praise, no promise (A6, A8).
3. The read-back and the yes: her words come back, a change takes one turn, nothing is made before she agrees (A16).
