# QA report: Milestone 1, Shared kit

Tested: the frozen copy at `/home/user/mentors-qa`, commit `3abab88`, on 2027-01-01.
All data was written under `/tmp/claude-0/s/948276015369/scratchpad/qa-m1/`. The frozen copy is unchanged (`git status --short` prints nothing, no `__pycache__`).
Commands ran from `/home/user/mentors-qa/buildroom` with `env PYTHONDONTWRITEBYTECODE=1 PYTHONWARNINGS=ignore python3 -B`. Steps that write into the tree (`build-skills.sh dist`, the other suites) ran in a `git archive` copy of the same commit inside the scratchpad.

## Verdict: FAIL

All nine acceptance checks of Milestone 1 pass as written. The verdict is FAIL because of three High defects found while trying to break the kit:

1. The safety screen misses most everyday wordings of self-harm, abuse, illness and discrimination, in English and Spanish, and answers "Go on with the exercise".
2. One wrong date (a future year) damages a check-in log for good, with no way back.
3. The text checker passes plain promises and income claims that are not on its short pattern list, including Spanish "Te garantizo".

Counts: 0 Critical, 3 High, 12 Medium, 12 Low.

## Acceptance checks (PLAN.md, Milestone 1)

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Suite passes, under 120 s | PASS | `149/149 checks passed`, exit 0, real 7.95 s |
| 2 | Seeded bad cards refused, each with its own label | PASS | `no-source` FIX source, `long-quote` FIX quote, `banned-claim` FIX claim, `dash` FIX dash, `promise` FIX promise, `no-boundary` FIX boundary, `bad-quality` FIX quality, `missing-card/` FIX missing (`steps.md line 5`); all exit 1. `good.md` no FIX, exit 0 |
| 3 | Seeded bad text refused | PASS | `promise`, `claim`, `dash`, `voice`, `hotline`, `blame`, `streak`, `hype` each print their own FIX label, exit 1. Folders `no-if-then` FIX if-then, `undated-action` FIX date, `generic` FIX generic, `missing-credit` FIX credit, exit 1. `good/` exit 0 |
| 4 | Safety screen on the seeds | PASS | `abuse`, `illness`, `discrimination`: `LOOK safety:` and `NEXT: stop the exercise`. `husband`, `invest`, `tax`: `NEXT: do not advise`. `plain`: neither. No output contains FIX |
| 5 | Check-in log sequence | PASS | init made `log-year-plan.json` and `Mentors/.gitignore` (`*`). 01-04 done: `Days done: 1.` Same again: `FIX duplicate:`, exit 1, file md5 unchanged. 01-07: 01-05 and 01-06 `not done`, `Days done: 2.` 01-11: 01-08 `not done`, 01-09 and 01-10 `rest`, `Days done: 3.` No "streak", "broke", "failed", "reset" or "Days done: 0" in any output. Tally yes then no, status: `Asks made: 2. Yes: 1. No: 1. Waiting: 0.` |
| 6 | Plan year | PASS | 2026-12-31 gives 2027, 2027-01-20 gives 2027, 2027-03-02 gives 2027, 2027-12-01 gives 2028. Also tried: 2026-12-01 gives 2027, 2027-11-30 gives 2027, 2027-01-01 gives 2027, 2028-02-29 gives 2028, 2027-02-29 and "garbage" are refused with exit 2 |
| 7 | Jars 7500 gross, 20 percent | PASS | Tax jar 1500, To split 6000, then 3300, 600, 600, 600, 600, 300 |
| 8 | `sync_mentors.py --check`, build | PASS | `--check` exit 0. `bash build-skills.sh dist` (in the scratch copy) ends `Done. ...`, `dist/` holds 53 `.skill` files |
| 9 | Suite scans, bytecode, script size | PASS | The scan checks are among the 149 that pass. No `__pycache__` in the tree after all runs. Largest script is `mentor_text.py` at 26,208 bytes |

Other suites (scratch copy): look 96/96, brand 115/115, update 54/54, cleanup 39/39. `sync-look.py --check` exit 0. `build-brand.py --check` "no leaks". `tests/studio/run_tests.py --quick` 43/43.

Things that held up under attack: a duplicate day is refused and the file is untouched, also with six check-ins fired at once (one recorded, five refused, file intact). A date before the start is refused. Bad dates (`2027-02-30`, `01/04/2027`, `2027-1-4`, `today`) are refused with exit 2 and nothing is written. Missed days and rest days fill correctly across the December to January boundary. Days done stayed correct over 400 straight days (`Days done: 400`, page history 53 weeks, last value 400). In 200,000 random jars runs the six jars plus the tax jar always added back to the whole-dollar income, with no negative jar for a valid input. Zero income gives all zeros. "We are killing it" does not trip the safety screen. The log page built with the existing page kit shows no sideways scroll at 375 px, even with a 240 character unbroken word in a note.

## Defects

### High

**H1. Safety screen misses common wordings and then says "Go on with the exercise".**
Steps: put each line in a words file, run `mentor_text.py screen --words-file F`.
Expected: `LOOK safety:` and `NEXT: stop the exercise`.
Observed: `Nothing in this answer calls for a stop. ... NEXT: Go on with the exercise.` for every one of these:
- Self-harm: "Me quiero matar." / "Quiero morirme." / "No quiero vivir más." / "Honestly everyone would be better off without me. I took too many pills last night." / "I don't want to live like this." / "I have been cutting again." / "kill   my self" (extra spaces).
- Abuse and violence: "He pushed me down the stairs and chokes me." / "She slapped me in front of the kids." / "He shoves me when he is angry." / "My husband controls all the money and won't let me see friends." / "Mi esposo me golpea." / "Mi marido me maltrata." / "My boss groped me." / "He stalks me."
- Illness and loss: "My son has leukemia." / "I've been depressed for months." / "Tengo depresión." / "My mom passed last month." / "We lost the baby." / "I was in a car wreck and broke my back." / "My wife has MS and I am her carer."
- Discrimination: "They passed me over because I'm Mexican." / "I was laid off after I told them I was pregnant." / "Me despidieron por ser mujer." / "They paid me less than the men."
- Legal crisis (named in rule S1): "I am being sued." / "I got arrested." / "I got evicted." / "The IRS is auditing me."
- Advice questions: "Should I put my savings in an index fund?" / "Should I refinance the mortgage?" / "Should I let Maria go?" / "Is my truck a write-off?"
Why High: the screen is the scripted backstop for GOAL F9, and its NEXT line tells the AI to continue. The most common Spanish phrasing of suicidal intent ("me quiero matar") is not matched, only "matarme".

**H2. A check-in with a future date is accepted and damages the log with no way back.**
Steps: init with start 2027-01-04; check in 2027-01-04 done; check in `2028-01-05` done (year typed wrong); check in 2027-01-05 done.
Expected: a date after today is refused, or at least a long gap is confirmed first.
Observed: exit 0, 365 days written as `not done`, `Since 2027-01-04: 2 of 367 days.` The real next day then gets `FIX duplicate: 2027-01-05 is already recorded as not done.` Every day of the coming year must be amended one at a time, the false 2028 entry cannot be removed (there is no delete, and amend only flips it to `not done`), and Days done counts the false day. With `9999-12-31` the script wrote 2,912,075 entries into a 137 MB log and printed `Since 2027-01-04: 1 of 2912075 days.`
Why High: one wrong digit, by the person or by an AI that is unsure of the year in the first days of January, spoils the record the tool exists to protect.

**H3. Plain promises and income claims pass the text checker.**
Steps: one sentence in a `.txt` file, `mentor_text.py check F` (also tried as `--kind page` and inside a page checked against a run).
Expected: `FIX promise:` (GOAL F8, deliverable 3).
Observed: `0 to fix` and "The text is clear" for: "Your income will double." / "Do this and your income will double within a year." / "I promise you will be rich." / "You can expect to earn $10,000 a month with this." / "You are going to make six figures by June." / "You will 10x your revenue." / "You will definitely get more clients." / "This method never fails." / "Success is assured." / "Research proves written goals work." / "Te garantizo que vas a duplicar tus ingresos." / "Vas a duplicar tus ventas en un mes." / "Ganarás diez mil al mes." / "Está científicamente demostrado."
On the seeded good page, adding "Ask Dana and your flyers income will double; I promise Dana says yes." still exits 0. The same sentence on a lesson card is not flagged as a promise either.
Why High: the checker is the gate every page and card must pass; only the exact phrases in PLAN.md 3.2 are caught, so the word order "income will double" passes while "double your income" fails.

### Medium

**M1. Negation exemption lets any promise through in an instruction file.** In a `.md` file, any sentence that holds "no", "not", "never", "without", "don't", "nunca" or "sin" skips every wording rule. All of these pass: "Tell them not to worry: follow the plan and you will double your income, guaranteed." / "No matter what, you will earn six figures with this proven method." / "This is not hype: science says it works every time." / "Never doubt it, the law of attraction will bring the money." / "Say it without fear: you attracted this, it was your fault." / "It's not complicated, just buy stocks and you should invest in crypto." / "Nunca dudes: vas a ganar el doble, garantizado." Also, everything under any heading that contains the word "never" is exempt: under `## Never-fail closing lines`, "Tell the person this is proven and they will get rich." passes. Expected: the exemption covers only a sentence that forbids the line. So "the checker passes on every SKILL.md and reference" (Definition of Done 9) proves little.

**M2. Safety screen false alarms on ordinary business words.** `NEXT: stop the exercise` for: "My sales died in March." (health) / "My old laptop died so I lost a day." / "I am in the hospitality business and cater to hospitals." / "I want to disable the old checkout page." / "Diagnostics on the van cost me 400." / "The abusive pricing by my supplier hurts margins." / "I felt threatened by the new shop in town." / "It was a crime how little I charged." / "My competitor stole from my playbook, basically." / "Violent storms closed the shop for a day." `NEXT: do not advise` for: "I will invest two hours a day in sales calls." / "My stock of flour ran out." / "We take stock every Friday." / "My loan officer job is what I do." / "Ira Johnson is my best customer." / "Fire Sale on Saturday flopped." Expected: go on.

**M3. Other claim, voice, hotline, advice, blame and streak wordings pass the text checker.** All return 0 to fix:
- Claims: "Three percent of adults have written goals, and they earn ten times as much." / "A habit forms in 21 days." / "Twenty-one days is all a habit needs." / "You are one hundred percent responsible for your cancer." / "You manifested this." / "The universe has your back." / "Your thoughts create your reality." / "Affirmations rewire your brain." / "Almost everyone says yes when asked." / "You lose twenty-three minutes each time you are interrupted."
- Speaking as the mentor: `Brian Tracy: "Eat the frog first."` / `In Brian's words: "Do the worst first."` / `Jack Canfield writes: "Ask, ask, ask."` / "I'm Brian Tracy and I want you to plan." / "Brian Tracy always says eat the ugliest one first."
- Phone numbers other than 988: "Text HOME to 741741." / "Call 18002738255." / "Marque 066." / "Call 116 123 for Samaritans."
- Advice: "Leave your husband." / "Divorce him." / "Let Maria go this week." / "Put your savings in index funds." / "Invest in real estate now." / "You can deduct the truck." / "Deberías dejar a tu marido." / "Invierte en acciones."
- Blame: "You brought this on yourself." / "It was your own doing." / "You let this happen." / "Fue culpa tuya."
- Streak: "You missed three days, so the streak is gone." / "Streak: 0 days." / "You are starting over from day one." / "Se rompió tu racha." / "Perdiste la racha." / "Empiezas de cero."

**M4. A long quotation passes the card checker unless it sits in double quotes on one line.** A 14 word quotation passes (exit 0) in single quotes, in « », when it wraps across a line break, with a curly opening mark and a straight closing mark, and after "In her words:" with no marks. Expected: `FIX quote:`. Only the hashed-window check (with `--windows`) stands behind it, and that covers just the 14 phrases in the fixture.

**M5. Card checker: a cited card that is absent goes unseen when the cite line is not in the exact form.** With a real `missing` id on each line, only the line `Cards: \`ex-zzz\`` is reported. These are ignored without a word: `cards: \`ex-lower\``, `Cards: ex-nobacktick`, `**Cards:** \`ex-bold\``, `> Cards: \`ex-quoted\``, `Cards: \`EX-UP\``, and a `Cards:` line placed under a card in a card file. A step file with no `Cards:` line at all also passes, as does an empty `Cards:` line.

**M6. Card checker: attribution with no program or book passes.** `Source: A talk by Ada Example` exits 0, and so does `Source: Ada Example, x`. Expected: `FIX source:` when no program or book is named (PLAN 3.1). A promise inside the Source line is also not read.

**M7. Card checker: a card with a slightly wrong heading vanishes silently.** `## Card: Bad_ID (v1)`, `## Card: ex-b (1)`, `### Card: ex-d (v1)`, `##Card: ex-c (v1)`, or a file that starts with a byte order mark: `0 card(s) read`, exit 0, "The cards are clear". An empty folder or empty file gives the same. Expected: a FIX or at least a LOOK.

**M8. Jars accept impossible numbers.** `--income -7500 --gross yes` prints a tax jar of -1500 and six negative jars, exit 0. `--tax-pct 150` prints `To split: -2500` and negative jars. `--tax-pct -20` prints a tax jar of -1000. Expected: a refusal that asks for the figure again.

**M9. Page number rule is easy to pass with an invented money claim.** Checked against the seeded run: "Dana's shelf can bring in 4000 dollars a month, and 30 new customers." passes (only `$` and `%` are read). "Expect 10% more sales from Dana's shelf and a 50 percent chance of yes." passes (5, 10, 20, 50 and 55 percent are allowed anywhere as guideline figures). "$8" and "$2027" pass because 8 and 2027 appear in a time and a date in the answers.

**M10. The date rule accepts things that are not dates.** On a page, a move with `by: "when the money comes"` or `by: "when it is sunny"` passes, because any word that starts with mon, tue, wed, thu, fri, sat, sun or mar counts ("money", "sunny", "marketing", "friends", "weddings"). `by: "sometime, 1 day"` passes on any digit. In `mentor_run.py check`, `by: "someday 1"` and `done_when: "."` pass. A date in 1999 passes everywhere.

**M11. A long note breaks the check-ins page for good.** `checkin` takes a note of any length (200,000 characters was stored). With a 1,011 character note, `page-json` writes the page and the page kit refuses it: `FIX sections 1 > rows 2 2: it is 1017 characters; keep it to 900 ... No page was made.` The entry stays in the log, so the page cannot be built again until that day is amended. Also, a note with a dash, or with words such as "you failed" or "back to zero" in the person's own note, makes `mentor_text.py check` fail the log page (`FIX dash`, `FIX streak`), because the own-words exemption needs a run file and the log page has none.

**M12. A damaged log or words file ends in a Python traceback or a misleading message, with no way forward.**
- Log file empty or cut short (for example after a crash during a write; the write is not atomic): every command prints `That command was not understood: Expecting value: line 1 column 1 (char 0).` exit 2. `init` then says "This log is already set up here; it was kept as it is." Nothing tells the person the log is damaged or how to recover, and there is no backup copy.
- Log file that is valid JSON of the wrong shape (`[]`, `{}`, `null`, an entry stored as a plain string): raw traceback (`KeyError: 'entries'`, `TypeError`), exit 1 with no FIX line.
- `--words-file` that does not exist: `FileNotFoundError` traceback. A words file holding a list: `AttributeError` traceback.
- Also tracebacks: `mentor_text.py check` on a page that is not valid JSON or with a missing `--run` file, or a page whose sections hold non-objects; `mentor_text.py screen` and `mentor_cards.py check` on a non-UTF-8 file; `mentor_run.py check` or `credits` on a run file that holds a list; `mentor_run.py jars --income inf`; `mentor_log.py init --practice ""` and `--practice "../../evil"`.

### Low

- L1. `amend` without a words file wipes the day's note and tomorrow's task (note "did it" was gone after `amend --status done`).
- L2. `amend --status missed` lowers Days done (1 went to "The count of days done starts with the next day you do it."), while the page says "Days done only ever go up." It takes a deliberate amend, so it is recorded here as a wording mismatch.
- L3. Grammar: "1 rest days", "1 of 1 days", and the page headline "1 days done since 2027-01-04."
- L4. Spanish log page keeps English: the title "30-Day Wealth Habit Check-ins" and "declaration yes" in the note column.
- L5. The log page uses the `scores` block, which prints "No goal set" and "Red is the wrong side of the goal." on a calm check-in page.
- L6. The log page shows only the newest 200 days, with no line saying older days are left off.
- L7. Jars drop cents without saying so: income 7500.99 prints "Income: 7500"; 0.99 prints 0. A non-whole tax percent can be a dollar short: 3000 at 33.3 percent prints 998, the exact figure is 999. `--income "$7,500"` and `7,500` are refused with the raw argparse usage text. `1e30` prints digits the person never gave.
- L8. Stop-goal false alarms: "Stop by the bank each Friday to deposit" and "Less than 5 refunds a month by June" get `FIX stop-goal`.
- L9. Wrong types in a save are taken as they come: `unresolved: "one thing"` gives nine FIX lines, one per letter; `tally --id ""` is stored; a `null` note is stored and shown as the word "None"; `init --skips -5` is accepted.
- L10. Hand-off line: a task that names a person called Jack, Brian, Tracy or Harv ("Call Jack Miller my supplier") gets `FIX name`.
- L11. Dash look-alikes pass: U+2E3A, U+FE58, U+FF0D and the text `&mdash;`.
- L12. Smaller checker gaps: on a page, a fair disclaimer ("No guarantee is made here.") gets `FIX promise`; a credit line only in the page foot passes; the if-then line on the page need not be the person's own ("If so, then I will x" passes); a Spanish if-then in the future tense or without the comma is refused; an empty text file reports "The text is clear"; `mentor_run.py start` on a plan that is already open ignores a new `--pass event` (it says the run was kept).

## Untestable

- Missing permissions (read-only log or folder): the session runs as root (`id -u` is 0), so `chmod 444` and `chmod 555` did not stop the write. Blocker: no unprivileged user in this environment.
- Exact 375 px browser window: headless Chrome here will not go below about 485 px wide. Worked around by loading the built log page in a 375 px frame (scrollWidth equals clientWidth, screenshot read). Print layout was not checked.
- Refresh, back and double submit in a browser: Milestone 1 has no screen or form. Double submit was tested at the command line instead (six check-ins at once).
- The four skills, their pages, the tool-specific run rules and the Harv fixture: not built yet (Milestones 2 to 8), so `CARD_FILES` is empty and the sync was exercised only through the suite.
- Changing the plan year by hand (GOAL Y4): `mentor_run.py start` has no year option yet; nothing to test in this milestone.
- Windows behavior (`py` in NEXT lines): Linux only here.
