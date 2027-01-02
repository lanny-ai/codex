# Future work: the mentor tools

What is left, taken from the deferred items and the "Owner decisions" list in `PROGRESS.md`, the open items in `FINDINGS.md`, and a few things found while these pages were written. Nothing here is promised or scheduled. State: built and checked by scripts, not merged.

## Part 1: Owner decisions

These need a person with authority. Code cannot settle them. The numbers are the ones in `PROGRESS.md`. Number 1, written consent from the three teachers, is closed: the owner confirmed it.

### Blocks a merge or anything public

| # | Decision | In plain words |
|---|---|---|
| 2 | Frog of the Day and the edition check | Four Brian Tracy cards (`bt-frog-first`, `bt-night-before-list`, `bt-abcde`, `bt-after-a-no`) were read only in an unofficial copy of the first edition of his book. Hold Frog of the Day until a licensed copy is checked, or ship it as it is. |
| 3 | Spanish | Every question of all four tools, the check-in, the weekly review, the blocks and the page labels are in Spanish now. None of it has been read by a native speaker. Get a reader, or do not announce Spanish. |
| 4 | A live dry run | No live model has run these files. Approve a timed run of the short year plan with a real model and about ten real people, in plain chat and with the scripts, before a live event. |
| 5 | Connector load test | Many people starting at once can be cut off. Measured locally only (50 at once: 16 of 50 starts and 22 of 50 set-ups reset). Approve a test on staging, and a change to the connector if it fails there. That code was out of bounds for this work. |

### Does not block a merge

| # | Decision | In plain words |
|---|---|---|
| 6 | Guide page placement | Where the four cards sit on the guide, and which card gets the one free "new" mark. Cash Check and Margin Check lost theirs to make room. |
| 7 | Counting the event | Give the short version its own step ids, so the numbers can tell it from the full plan. That needs the seven-step limit raised. |
| 8 | Page look | Type size on a phone, what the Copy button says to a screen reader, a light screen look, and fallbacks for older browsers. All four are in the shared page builder, which this work did not edit. |
| 9 | Course names | Confirm the full course names printed on pages. Abbreviations remain only in the cards' source lines. |
| 10 | Three needs | "me siento estancado", "annual review" and "procrastinate" still lead to other tools first. Move them to the mentor tools, or leave them. |
| 11 | Word limits | Five paths read more than their limit: the short version in Spanish, with and without the scripts, the two Harv lesson paths, and finish later in Spanish (12,169 against 12,000, now that it is counted as its file says). Round 11 added about 75 words on how a goal's deadline is read, so the full plan in Spanish is held to 10,350 (was 10,300), the full plan with a Business File to 10,900 (was 10,850), the habit visit to 7,410 (was 7,400), and three ceilings rose by 20 to 30 words. The owner ruled that these internal word budgets are not an acceptance criterion. Twelve rows were added in the tenth round (six Spanish paths, a pasted block, five paths with a Business File); they had no limit before and are held to what they read now. Accept the ceilings the test holds, or say what to cut. |
| 12 | The guide page outside the four cards | The set-up steps say a computer is needed. Phrase chips show no "Copied". The search box has no spoken name. |
| 13 | Stale time | The release row says "about 20 minutes" for the short version. The card, the tool and the Skydive page say 20 to 25. |
| 14 | Carrying answers between tools | Only the name and the language carry over today. Should a later tool offer the year plan's lead goal and clearest hours? |
| 15 | Spanish for new sentences | Three sentences added late have no fixed Spanish: the reply to "just tell me what to do", the debt sentence before a money lesson, and what Build Room sees after a stop. |
| 16 | A fresh finder test | The finder rules are built from word families, not fitted sentences, so fresh wording keeps missing. Round 8: on two fresh lists of 64 needs, each measured once before it was used, the right tool came first for 22 and 25. Round 9: the tenth tester's two lists (98 needs) went from 61 right to 94 after the families were widened with them, which is a fitted figure, not a fresh one. The no-tool rule was widened by meaning families (overdose, self-harm, abuse or assault, addiction, a medical emergency, violence and control at home, a death or a person missing, danger); a list of 46 hard sentences written after the rules were final, and measured once, still showed a tool for 11, 13 and 11 of them (connector, English page, Spanish page), never a mentor tool. A match on meaning would need a change to the connector's server. A new list from someone who has not seen the rules is still the real test. |
| 17 | Dashes in the shared Business File template | `references/business-file-template.md`, the library's shared template that all four tools carry, uses a long dash as its empty mark, so it fails these tools' own text check with 12 `FIX dash` lines. It is not written in this build and was left as it is. Change the shared template, or accept it. |
| 18 | Two needs the finder cannot reach | "If I were starting over, which of my clients and projects would I take on again" (and its Spanish form) is the Zero-Based Audit's own question, and the word "projects" keeps Brian Tracy Methods out of the answer. Fixing it means changing which words leave that tool out. |
| 19 | Fifteen needs where the three finders differ | For 15 of the tenth tester's 183 sentences the connector, the English page and the Spanish page give different first tools. None involves a mentor tool or the no-tool rule: each finder scores the other tools' own words in its own way, in `connector/server.py` and the page's script. |
| 20 | Spanish tool names on the guide page | The Spanish guide page gives the phrases in Spanish ("Modo evento") and the tool names in English ("My Year Plan"). Show "Mi Plan del Año" and the other Spanish names beside them, or keep the English names and say why. Raised as item 9 of the second release review. Not changed in round 12. |

Also for the owner, from earlier entries: all 35 T. Harv Eker cards and 6 others are marked `transcript-only`. Ship them as they are, or have someone who took the courses read them first.

## Part 2: Deferred work

### Needs real people

- A run with a real member, on each kind of app, with the times measured. Every time in the files is untimed.
- A check of one page on an older phone. The page uses styles that need a recent browser.
- Windows, and Python 3.9, the oldest version the tools allow. Neither was tested.
- The set-up command against the live connector, and the connector reached from a phone app.

### Product

- **Import for more than the short plan.** `import` reads only the short year plan's block. A full plan, or a result from another tool, made in plain chat cannot be brought in by a command.
- **The final message of the short plan** names "my money jars" under "Still to add" and does not tell the person to save the block in their notes. The path had four words to spare.
- **The Spanish card** does not explain what Claude Code or Codex are, or what the short version costs a guest.
- **Pages for the other three tools** were not redesigned. Only My Year Plan's page was.
- **Harv Eker examples.** Three of the twelve lessons have a saved worked example, and two of those also have one in Spanish. The other nine are run to a finished page in both languages by the suite, on stand-in answers, and have no saved example. The negotiation lesson has no Spanish example and runs in Spanish on stand-in answers too.
- **Three smaller things the third release review saw, left as they are.** On a phone the year plan's "Last year" table stacks row by row under its first cell (odd, not misleading; the Reframe's sort was the one that misled, and it is fixed). On a phone the check-in log labels each day "Done" and then prints "Not done" beside it. The log page draws "Days I was due" as a longer bar than "Done".
- **A membership gate.** Every member can run every lesson, by the owner's decision. The place a gate could go is known. None is built.
- **Teachings left out on purpose** because no tool uses them yet: the seven strategic questions as a full exercise and other parts of Brian Tracy's material named in `PLAN.md`.

### Engineering

- **The connector under load** (owner decision 5): a longer wait queue and one member lookup for each pass, in `buildroom/connector/server.py`.
- **No tamper protection.** A run file edited by hand can be made to look complete. Accepted as a limit. The rules tell the guide never to edit one.
- **Card versions are not tied together.** For Jack Canfield cards, no test compares the version on a card with the version in `mentor_defs.py`. Tried on a scratch copy: a card raised to `v2` still wrote version 1 into a new run, and only a different, pinned check failed. A check for this would be small.
- **The build warning.** `sync-look.py` line 432 prints `SyntaxWarning: invalid escape sequence '\;'` on every build. Harmless today, an error in a later Python. It is older than this work.
- **`show_page.py` size.** It is 280,423 bytes. The connector refuses downloads over 300,000, and the suite fails at 290,000. The shared page builder has little room to grow.
- **Test file size.** `run_tests.py` is 99,975 bytes of its 100,000, and `mentor_text.py` is 99,986. `mentor_run.py` is 99,250 and `mentor_guard.py` is 99,381. New checks go in new files, and new script code goes in `mentor_more.py`.
- **Suite time.** It took between 3 minutes 50 seconds and 5 minutes 19 seconds in four runs on a shared machine when it had 768 checks (it has 853 now, and one run took about nine minutes beside other suites; the owner ruled in round 11 that run time is not an acceptance criterion), after three test files were moved into threads of their own. The goal was under two, amended to four.
- **A message for a folder that cannot be written to** was changed late and could not be checked while writing these pages.

### Wording debt

- The short version in Spanish is 385 words over its limit, and 394 over with the scripts file. The two Harv lesson paths are 219 words over each.
- The guide cards are 43 to 71 words, against a middle value of 27 for the other tools.
- `GOAL.md` still gives the first estimates ("about 25 minutes", "about 12 minutes", "at most twelve questions"). The tools now say 45 minutes to an hour, 20 to 25 minutes, and about thirteen messages. The files are right. The goal paper was not updated.

## What must not change

Whatever is built next, these stay.

- The guide describes what the teachers teach, paraphrased and credited. It never speaks as them.
- No promise of a result or of earnings.
- Personal decisions stay the person's.
- The guide's recorded judgment is the gate. Word patterns are a safety net.
- 988 is the only phone number.
- Member data stays on the member's computer, or in their own chat.
