# Admin Guide: keeping the mentor tools correct

For the person who maintains the content: the teaching cards, the fixed sentences, the counts and the checks. You need a checkout of the repository and a terminal. You do not need to write code for most of this.

All commands run from the `buildroom/` folder. Each procedure here was tried on a scratch copy at commit `72311e0`, and the messages quoted are real. The page was brought up to date for fix round 8, the commit after it; of its commands, only the test suite, the word table and the developer walk-through were run again then.

## What you are responsible for

- The lesson cards say what each teacher teaches, in our own words, credited, with no quotation and no promise.
- Every fixed sentence exists in English and in Spanish.
- The copies inside the four skills match the shared source.
- The honest times and counts in the files match what the tools really ask.
- Nothing is merged or made public without the owner's explicit word.

## The one rule that prevents most mistakes

**Edit in `shared/mentors/`. Never edit a copy inside a skill.** The shared scripts, `mentor-rules.md`, `spanish.md` and the cards are copied into the four skills by one command. A tool's own files (its `SKILL.md`, its method files, its own Spanish file) are edited in the skill.

## Procedure 1: update a card of teaching

The cards are in `shared/mentors/cards/`: `brian-tracy.md`, `jack-canfield.md`, `harv-eker.md`. The format is in `shared/mentors/card-format.md`.

1. Open the card file and find the card by its id, such as `## Card: jc-next (v1)`.
2. Edit the `Teaching` line. Keep it a paraphrase in our own words, 60 to 160 words (the tests hold that range for two of the three files), about what the teacher teaches and never in their voice. No run of more than twelve words from a source. No figure, no promise. If you remove a claim the source makes, name it on the `Left out` line.
3. Check the file:
   ```
   python3 shared/mentors/mentor_cards.py check shared/mentors/cards/jack-canfield.md
   ```
   Good: `17 card(s) read.` and `0 to fix, 0 to look at.`
   Bad, for example: `FIX promise: Take out the promised result. Say what the step is and why it matters, never what it will bring. [jc-next in jack-canfield.md]`
4. Copy it into the tools (Procedure 3).
5. If the path file repeats the card's teaching in its own words (the short year plan does, in `skills/buildroom-year-plan/references/event-pass.md` under "What to teach, part by part"), change that text to match.
6. Run the word-count table (Procedure 4) and the tests (Procedure 5).

**About the version number.** The card format says to raise the version when the teaching changes. Today the tests pin every version: Jack Canfield and Brian Tracy cards at 1, and T. Harv Eker cards at the versions of the source index. Nothing has been released yet, so the project has changed wording in place and kept `v1`. Raising a version is a developer change, because three things must move together: the card heading, the number beside that card in `CREDITS` in each `skills/<skill>/scripts/mentor_defs.py` that lists it, and the pinned test. Tried on a scratch copy: with only the heading raised to `v2`, the sync passed, the card check passed, and a new run still recorded version 1. Only one test failed, and for Jack Canfield cards no test compares the two numbers. Ask a developer.

**Cards with an open follow-up.** An `Internal:` line on a card is a note for the owner. Four Brian Tracy cards have one about an edition check. Do not remove it until the check is done. It is never shown to a member.

## Procedure 2: add a sentence in both languages

Decide first where the sentence belongs:

| The sentence is | English goes in | Spanish goes in |
|---|---|---|
| A fixed safety or "yours to decide" sentence used by all four tools | `shared/mentors/mentor-rules.md`, and the matching paragraph in each `SKILL.md` | `shared/mentors/spanish.md` |
| Something the guide says on the short year plan | `skills/buildroom-year-plan/references/event-pass.md` | `skills/buildroom-year-plan/references/event-pass-es.md` |
| Something on the full year plan, its check-in or finishing a short plan | `year-plan.md`, `check-in.md` or `finish-later.md` in that skill's `references/` | `year-plan-es.md` or `check-in-es.md` |
| Something in one of the other three tools | That tool's method file in `references/` | That tool's `references/spanish-questions.md` |

Then:

1. Write the English sentence. Plain words, no dash, no exclamation mark, no promise.
2. Write the Spanish sentence. Neutral Latin American Spanish, with "tú". Keep the honest note at the top of the Spanish file that no native reader has checked the wording, until one has.
3. Check both files:
   ```
   python3 skills/buildroom-year-plan/scripts/mentor_text.py check skills/buildroom-year-plan/references/event-pass.md
   python3 skills/buildroom-year-plan/scripts/mentor_text.py check skills/buildroom-year-plan/references/event-pass-es.md
   ```
   Good: `0 to fix, 0 to look at.`
4. If you edited a file in `shared/mentors/`, copy it into the tools (Procedure 3).
5. Run the word-count table (Procedure 4). **This is where most sentence changes fail.** The short year plan has 4 words to spare. Tried on a scratch copy: one added sentence of 15 words gave
   ```
   FAIL  words: My Year Plan, short version reads no more than 5,000 words before question 1
   ```
   To add a sentence there, cut the same number of words somewhere on the same path. Do not raise a limit without the owner's word.
6. Run the tests (Procedure 5).

A few sentences are also held inside the scripts (for example the 988 sentence and the stop sentences in `mentor_text.py`). If your sentence must change there too, ask a developer, because a script change needs a version change.

## Procedure 3: re-sync the shared kit into the four skills

```
python3 shared/mentors/sync_mentors.py --check
python3 shared/mentors/sync_mentors.py
python3 shared/mentors/sync_mentors.py --check
```

- The first check tells you what is behind. Example: `ERROR these differ from shared/mentors: .../skills/buildroom-jack-canfield/references/cards-asking.md. Run: python3 shared/mentors/sync_mentors.py`
- The sync prints nothing when it works.
- The last check prints nothing and exits 0. That is the proof the copies match.
- If you see `ERROR ... was edited in the skill. Move the change into shared/mentors/..., then run this again.`, someone edited a copy. Move that edit into the shared file, then sync again.

`bash build-skills.sh dist` runs the same sync as one of its steps.

## Procedure 4: run the word-count table

The guide should read as little as possible before the first question. Each path has a limit, and a test holds it.

```
python3 -B tests/mentors/paths_checks.py
```

Real output today:

```
| Path | Before | Words now | Limit in the test |
|---|---|---|---|
| My Year Plan, short version | 11,253 | 4,958 | 5,000 |
| My Year Plan, short version with the scripts set up | 11,253 | 5,585 | 5,600 |
| My Year Plan, short version in Spanish | not measured | 6,794 | 6,400 (OVER: held to 6,800) |
| My Year Plan, full plan | 20,705 | 8,671 | 9,000 |
| My Year Plan, check-in or weekly review | 9,573 | 4,470 | 4,800 |
| My Year Plan, finish later | 22,584 to 23,375 | 9,869 | 10,000 |
| Brian Tracy, Frog of the Day | 20,216 | 8,973 | 9,000 |
| Brian Tracy, frog check-in | 11,710 | 4,755 | 4,800 |
| Brian Tracy, Zero-Based Audit | 20,642 | 9,288 | 9,300 |
| Jack Canfield, Reframe | 17,506 | 8,247 | 8,300 |
| Jack Canfield, Ask List | 17,608 | 7,945 | 8,000 |
| Jack Canfield, ask tally | 9,748 | 3,949 | 4,000 |
| Harv Eker, one lesson, named | 20,442 to 20,977 | 9,619 | 9,400 (OVER: held to 9,650) |
| Harv Eker, one lesson, not named yet | 21,450 to 21,985 | 10,819 | 10,600 (OVER: held to 10,850) |
| Harv Eker, habit visit | 14,233 | 7,398 | 7,410 |
| My Year Plan, full plan in Spanish | not measured | 10,341 | 10,350 |
| My Year Plan, short version in Spanish with the scripts set up | not measured | 7,421 | 7,000 (OVER: held to 7,450) |
| My Year Plan, finish later in Spanish | not measured | 12,169 | 12,000 (OVER: held to 12,180) |
| My Year Plan, check-in in Spanish | not measured | 5,100 | 5,500 |
| Brian Tracy, Frog of the Day in Spanish | not measured | 11,391 | 11,400 |
| Jack Canfield, Reframe in Spanish | not measured | 10,666 | 10,700 |
| Harv Eker, one lesson, named, in Spanish | not measured | 12,764 | 12,800 |
| Brian Tracy, Zero-Based Audit in Spanish | no row | 11,706 | 11,800 |
| Brian Tracy, frog check-in in Spanish | no row | 7,173 | 7,250 |
| Jack Canfield, Ask List in Spanish | no row | 10,364 | 10,450 |
| Jack Canfield, ask tally in Spanish | no row | 6,368 | 6,400 |
| Harv Eker, one lesson, not named yet, in Spanish | no row | 13,964 | 14,050 |
| Harv Eker, habit visit in Spanish | no row | 10,543 | 10,600 |
| My Year Plan, finish later from a block pasted from a plain chat | no row | 12,527 | 11,900 (OVER: held to 12,530) |
| My Year Plan, finish later from a block pasted from a plain chat, in Spanish | no row | 14,827 | 13,900 (OVER: held to 14,830) |
| My Year Plan, short version, with a Business File | no row | 7,117 | 7,200 |
| My Year Plan, full plan, with a Business File | no row | 10,830 | 10,900 |
| Brian Tracy, Frog of the Day, with a Business File | no row | 11,132 | 11,200 |
| Jack Canfield, Reframe, with a Business File | no row | 10,406 | 10,500 |
| Harv Eker, one lesson, named, with a Business File | no row | 11,778 | 11,850 |
| My Year Plan, short version with the scripts set up, with a Business File | no row | 7,744 | 7,759 |
| My Year Plan, short version in Spanish, with a Business File | no row | 8,953 | 8,559 (OVER: held to 8,959) |
| My Year Plan, finish later, with a Business File | no row | 12,028 | 12,159 |
| Brian Tracy, Zero-Based Audit, with a Business File | no row | 11,447 | 11,459 |
| Jack Canfield, Ask List, with a Business File | no row | 10,104 | 10,159 |
| Harv Eker, one lesson, not named yet, with a Business File | no row | 12,978 | 12,759 (OVER: held to 13,009) |
| My Year Plan, full plan in Spanish, with a Business File | no row | 12,500 | 12,509 |
| My Year Plan, short version in Spanish with the scripts set up, with a Business File | no row | 9,580 | 9,159 (OVER: held to 9,609) |
| My Year Plan, finish later in Spanish, with a Business File | no row | 14,328 | 14,159 (OVER: held to 14,339) |
| Brian Tracy, Frog of the Day in Spanish, with a Business File | no row | 13,550 | 13,559 |
| Jack Canfield, Reframe in Spanish, with a Business File | no row | 12,825 | 12,859 |
| Harv Eker, one lesson, named, in Spanish, with a Business File | no row | 14,923 | 14,959 |
| Brian Tracy, Zero-Based Audit in Spanish, with a Business File | no row | 13,865 | 13,959 |
| Jack Canfield, Ask List in Spanish, with a Business File | no row | 12,523 | 12,609 |
| Harv Eker, one lesson, not named yet, in Spanish, with a Business File | no row | 16,123 | 16,209 |
| My Year Plan, finish later from a block pasted from a plain chat, with a Business File | no row | 14,686 | 14,059 (OVER: held to 14,689) |
| My Year Plan, finish later from a block pasted from a plain chat, in Spanish, with a Business File | no row | 16,986 | 16,059 (OVER: held to 16,989) |
```

How to read it: "Words now" must be at or under the limit. Thirteen rows are known to be over and are held to a ceiling: the short version in Spanish, with and without the scripts; the two Harv lesson paths; finish later in Spanish; finish later from a pasted block, in English and in Spanish, since the count includes the scripts file that `check-in.md` sends the guide to; and six of the same paths with a Business File (all but the Harv lesson that is named: the Harv lesson that is named keeps a limit of its own with a Business File and is under it). The rows marked "no row" were added in the tenth and eleventh rounds. Those of the tenth are held to what they read then. A row that ends "with a Business File" and is not one of the first five is made by the test itself: the path's own files and the protocol, held to the path's limit and the words of the protocol. A return visit (a check-in, a tally, a habit visit) has no such row, since its file names no Business File. That is an open owner decision, not something to fix quietly. Any other row that says OVER after your change means your change must be cut back.

## Procedure 5: run the tests

```
python3 tests/mentors/run_tests.py
```

Good: the last line is `840/840 checks passed`. A failure prints a line that starts `FAIL` with the name of the check. Allow up to ten minutes on a busy machine.

If you touched `connector/guide.html` or `connector/usage.py`, also run:

```
python3 tests/connector/run_tests.py
```

Good: `619/619 checks passed`.

## Procedure 6: build

```
bash build-skills.sh dist
python3 build-brand.py --check
```

Good: 57 lines that start with `built`, then `Done. Skills synced; .skill zips in dist/ are for inspection only (members install the universal zip).` The brand check ends with `no leaks`. One `SyntaxWarning` line from `sync-look.py` is old and harmless.

## What must be true before a merge

Tick every line. If one is not true, stop.

- [ ] `python3 shared/mentors/sync_mentors.py --check` prints nothing.
- [ ] `python3 sync-look.py --check` exits 0.
- [ ] `python3 build-brand.py --check` ends with `no leaks`.
- [ ] `bash build-skills.sh dist` prints 57 `built` lines and no `SKIP`.
- [ ] `python3 tests/mentors/run_tests.py` ends with `840/840 checks passed` (or the new total, with no FAIL).
- [ ] `python3 tests/connector/run_tests.py` passes, if registration files changed.
- [ ] The word-count table shows no new OVER row.
- [ ] Every card and instruction file you touched passes its check with `0 to fix`.
- [ ] If a script changed: `VERSION` was raised, the four `SKILL.md` files name the same version, and the hash was stored (a developer step, in `DEVELOPER-GUIDE.md`).
- [ ] No real member or client name, no email address, no key and no private path is in any file you added.
- [ ] The owner decisions in `FUTURE.md` that block a merge are settled. Written consent from each teacher's company is confirmed by the owner.
- [ ] **The owner has said, in their own words, to merge.** Passing checks are not permission. Nobody merges on their own judgment.

After a merge, delivery happens through the existing pipeline. The hosting service rebuilds the connector from `main` when files under `buildroom/connector/` or `buildroom/skills/` change. There is no deploy step for you to run, and this guide adds none.

## What the tools may never say

Keep this list in mind whenever you edit words.

- The guide describes what the teachers teach, paraphrased and credited. It never speaks as them and never quotes them.
- No promise of a result, no income claim, no health claim.
- No advice on a marriage, a named person, law, tax, medicine or investing. Those decisions stay the person's.
- No phone number except 988.
- No claim that a teacher built, reviewed or endorses the tool.
- No statement that the tools have been tested with real members, or that the Spanish has been reviewed, until that is true.
