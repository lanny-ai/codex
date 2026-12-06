# Idea Lab: fast mode (about 15 to 20 minutes)

A quick pass is for a live session or a first look. In about 15 to 20 minutes the builder sees three ideas side by side, picks one and leaves with one first step. It is a first look, not a decision, and you say so.

For a quick pass you read this file and the "Fast mode" section of the session, and nothing else, but for one section of the kit guide at the very end (section 5, step 6). The other reference files are for the full run.

## 1. What a quick pass covers, and what it skips

| Covered | Skipped until later |
|---|---|
| Three founder questions | The rest of the founder's picture: strengths, limits, hours, budget |
| Three ideas, every field filled, drafted by you | Research |
| The ten scores for each, proposed by you and corrected by the builder | The sensitivity setting for each idea |
| A choice, why, and the smallest test | The belief that sinks the idea, and the stopping point |
| The page, marked "Quick pass" | All six tests |
| The questions for the first conversations, ready to use | |

## 2. The time, honestly

| Minutes | Step |
|---|---|
| 1 | Say what this is: "A quick pass, about 15 to 20 minutes. A first look, not a decision. Nothing gets tested today." Run `idea_lab.py new --name "..." --fast`. |
| 3 to 4 | The three questions, one at a time. |
| 4 to 5 | Three ideas. You draft every field. You read each back in one sentence. The builder corrects. |
| 4 to 5 | The scores. You propose all of them with one short reason each. The builder changes only the ones they disagree with. |
| 2 | The builder chooses. `check`, then `sheet`. |
| 2 | The builder opens the page. You give the next step and say what was skipped. |
| 2 | You write the message and the questions for the first conversations, and give them to the builder in the chat. |

It does not fit in 15 minutes if you ask the builder for each of thirty scores one by one, or read every field of every idea aloud. Do neither.

## 3. The three questions

1. What have you done for work? (`founder.experience`)
2. Which problems have you watched happen, more than once? (`founder.problems_seen`)
3. Who could you talk to this month without paying for ads? (`founder.people_they_can_reach`. Write who, and about how many: if the answer has no number, ask "About how many?")

For a builder with a business (`--path existing --fast`), read the Studio File first and ask instead: what do you sell and to whom (`sells`, `serves`; confirm in one sentence if the file answers), how many customers could you contact this month (`customers_reachable`, a whole number), and what do they keep asking for that you do not sell (`asked_for`; write the same answer into `problems_seen`, in their words). These are the same three the session lists under "Fast mode". `experience` is not asked for in a quick pass: the check lists it as skipped, and that is fine.

## 4. Three ideas, fast

1. Draft all three yourself from the answers. Each needs every field: `name`, `customer`, `painful_job`, `current_alternative`, `recurring_value`, `how_to_reach`, `why_ai`, `founder_advantage`, `risks`, `cheapest_test`. `new` prints the template.
2. Read each back in one sentence, not field by field: "For office staff at small schools: chasing permission forms. Right?" Change what the builder corrects.
3. Label every claim `hypothesis` unless the builder tells you they saw it or who told them. In a quick pass almost everything is a guess. The page shows that, and that is the point.
4. If the builder arrives with an idea, it is one of the three.
5. For "What AI adds" (`why_ai`), "little or nothing" is a normal answer. A shampoo kit, a plan for a kitchen or a workshop may need no AI at all. Write "Little or nothing: ..." with one plain reason, and do not invent a use for it. The only answer the script refuses is one that says nothing more than "it uses AI".

## 5. Scores, choice, page

1. `idea_lab.py catalog` lists the ten questions and their ids. Propose all ten scores for each idea yourself, 0, 1 or 2, and say them with one short reason each: "Reach: 2, you know forty of them. Pain: 1, it comes up monthly. Already paying: 0, nobody pays for this today."
2. Ask one question for each idea: "Which of these do you disagree with?" Change only those. Do not defend a score. The scores are the builder's judgment, and the page says so.
3. The builder chooses. Write `chosen.idea`, `chosen.reason` in their words, and `chosen.cheapest_test`.
4. `idea_lab.py check IdeaLab/lab.json`. In fast mode the skipped items come back as `LOOK` lines ending "(skipped in the quick pass)", not as `FIX` lines: the founder's picture, the research, the belief that sinks the idea, the stopping point and the sensitivity setting.
5. `idea_lab.py sheet IdeaLab/lab.json`. Tell the builder: "Open the file IdeaLab/Idea_Lab.html. It opens in your browser." The page carries a "Quick pass" mark and a box, "Skipped in this quick pass", that lists what was left out, says nothing was tested, and says how to fill those in later: tell your assistant "Make my Idea Lab a full run". Give the builder the short summary from `idea_lab.py text IdeaLab/lab.json` in the chat as well. On a phone, or when the builder cannot open files, that summary is the page.
6. **End with the questions ready.** Write the `interviews` kit for the chosen idea into `kits.interviews`: the short message that asks for a conversation, and 6 to 9 questions about what already happened (`references/test-kits.md` section 2 is the one other file to open for this, and only that section). Run `idea_lab.py kit IdeaLab/lab.json --test interviews`, then `sheet`, then `text` again. The summary now carries the message and the questions in plain words, and says in so many words that this is a quick pass, that parts were skipped and that nothing was tested yet. Paste it into the chat. The builder leaves with the questions, without having to ask for them.

## 6. What fast mode never relaxes

The quick pass skips steps. It does not lower the bar on honesty.

- A promise of money or a sure result is still refused.
- A forecast or a figure for how big a market is, is still refused.
- `observed` and `reported` still need a source.
- Nothing is invented: no competitor, no price, no quote, no result.
- Every idea still needs every field and all ten scores, and there are still three to five ideas.
- A quick pass can never be handed on. `ready` and `handoff` refuse it.

In a live session there is pressure to make an idea sound good. Do not. Say "that is a guess" out loud. It is the most useful thing the room will hear.

## 7. Say it out loud at the end

"This was a quick pass. We skipped the belief that would sink the idea, the point where you would stop, the risk check and the research. Nothing here has been tested. Your next step is one thing:" and then the `NEXT:` line, in your own words.

## 8. Turning it into a full run

"Continue my Idea Lab" on a quick pass means carry on: run `idea_lab.py checkin IdeaLab/lab.json`, give the one next step, and stop there. A quick pass can go on through the tests as it is. Never run `deepen` because the builder said "continue".

Make it a full run only when the builder asks ("Make my Idea Lab a full run", "finish the parts we skipped") or says they have about ten minutes. Ask first: "This takes about ten minutes of questions, and until they are answered I cannot make your page or your sheets again. Do it now?" Then:

1. `idea_lab.py checkin IdeaLab/lab.json`.
2. `idea_lab.py deepen IdeaLab/lab.json`. It changes the record to a full run and removes nothing. Ideas, scores and the choice stay as they are. It prints "Now a full run. Nothing was removed." and then what a check prints: each skipped item that must now be filled as a `FIX` line (at most seven at a time), the `LOOK` lines, the totals and one `NEXT:` line. It ends with exit code 1 while any `FIX` line remains. That is expected, not a failure: the record is already a full run.
3. Fill each one with the builder: the founder's picture, `chosen.riskiest_assumption`, `chosen.stop_if`, and `sensitive` for every idea (with `risks` written out for a sensitive one). Run `check` after each few, since more lines may appear once the first seven are done.
4. Do the research now, following `references/research-method.md`, or set `web_search` to `"no"` and say so.
5. Ask whether three ideas were enough. This is the moment to add a fourth or to park one.
6. `check` until no `FIX` line is left, then `sheet`. The "Quick pass" mark is gone. Carry on with the tests.

`deepen` on a record that is already a full run says so in one plain line, changes nothing and ends with exit code 0. `quick` on a record that is already a quick pass does the same.

**To undo it.** If the builder is called away before the questions are answered, run `idea_lab.py quick IdeaLab/lab.json` (`deepen --undo` does the same). Nothing else is changed, so the record is a quick pass again and the page and the kits can be made as before. The timeline shows both steps: "Made a full run", then "Made a quick pass again". No hand edit is needed.
