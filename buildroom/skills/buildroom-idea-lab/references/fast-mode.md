# Idea Lab: fast mode (15 minutes)

A quick pass is for a live session or a first sitting. In fifteen minutes the member sees three ideas side by side, picks one and leaves with one first step. It is a first look, not a decision, and you say so.

## 1. What a quick pass covers, and what it skips

| Covered | Skipped until later |
|---|---|
| Three founder questions | The rest of the founder's picture: strengths, limits, hours, budget |
| Three ideas, every field filled | Research |
| The ten scores for each | The sensitivity setting for each idea |
| A choice, why, and the smallest test | The belief that sinks the idea, and the stopping point |
| The page, marked "Quick pass" | All six tests |

## 2. The fifteen minutes

| Minutes | Step |
|---|---|
| 1 | Say what this is: "A quick pass. A first look, not a decision. Nothing gets tested today." Run `idea_lab.py new --name "..." --fast`. |
| 4 | The three questions, one at a time. |
| 4 | Three ideas. You draft, the member corrects. |
| 3 | The ten scores, idea by idea. |
| 2 | The member chooses. `check`, then `sheet`. |
| 1 | Read the `NEXT:` line and the skipped list. |

## 3. The three questions

1. What have you done for work? (`founder.experience`)
2. Which problems have you watched happen, more than once? (`founder.problems_seen`)
3. Who could you talk to this month without paying for ads? (`founder.people_they_can_reach`)

For a member with a business (`--path existing --fast`), read the Business File first and ask instead: what do you sell and to whom (`sells`, `serves`, skipped if the file answers), how many customers could you contact this month (`customers_reachable`), and what do they keep asking for that you do not sell (`asked_for`).

## 4. Three ideas, fast

1. Draft all three yourself from the answers. Each needs every field: name, who it is for, the job that hurts, what they do today, why they would come back, how to reach them, what AI adds, the founder's edge, what could go wrong, the cheapest test.
2. Read each back in one sentence: "For office staff at small schools: chasing permission forms. Right?" Change what the member corrects.
3. Label every claim `hypothesis` unless the member tells you they saw it or who told them. In fifteen minutes almost everything is a guess. The page shows that, and that is the point.
4. If the member arrives with an idea, it is one of the three.

## 5. Scores, choice, page

1. Go through the ten questions for each idea: 0, 1 or 2. Keep it moving. A first answer is fine.
2. The member chooses. Write `chosen.idea`, `chosen.reason` in their words, and `chosen.cheapest_test`.
3. `idea_lab.py check IdeaLab/lab.json`. In fast mode the skipped items come back as `LOOK` lines ending "(skipped in the quick pass)", not as `FIX` lines.
4. `idea_lab.py sheet IdeaLab/lab.json`. The page carries a "Quick pass" mark and a box, "Skipped in this quick pass", that lists what was left out and says nothing was tested.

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

"This was a quick pass. We skipped the belief that would sink the idea, the point where you would stop, the risk check and the research. Nothing here has been tested. Your next step is one thing:" and then the `NEXT:` line.

## 8. Turning it into a full run

When the member comes back ("Continue my Idea Lab"):

1. `idea_lab.py checkin IdeaLab/lab.json`.
2. `idea_lab.py deepen IdeaLab/lab.json`. It changes the record to a full run and removes nothing. Ideas, scores and the choice stay as they are. It prints what was skipped as `FIX` lines.
3. Fill each one with the member: the rest of the founder's picture, `chosen.riskiest_assumption`, `chosen.stop_if`, and `sensitive` for every idea (with `risks` written out for a sensitive one).
4. Do the research now, following `references/research-method.md`, or set `web_search` to `"no"` and say so.
5. Ask whether three ideas were enough. This is the moment to add a fourth or to park one.
6. `check` until no `FIX` line is left, then `sheet`. The "Quick pass" mark is gone. Carry on with the tests.

`deepen` on a record that is already a full run says so and changes nothing.
