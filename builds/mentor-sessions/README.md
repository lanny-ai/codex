# Mentor tools for Build Room OS

Four guided sessions that put the teaching of Jack Canfield, Brian Tracy and T. Harv Eker to work in a member's own AI chat. Each session is a set of instruction files an AI guide follows with a member, plus small Python scripts that save the member's answers, check them and make one printable page.

This folder holds the project papers and the documentation. The product itself is in `buildroom/`.

## Status, stated plainly

**Built and checked by scripts. Not yet proven with real customers. Not merged. Not deployed.** (State: the scripts at the version `mentor_text.py` names in `VERSION`, on the branch `mentors-work`. `PROGRESS.md` says what each round changed.)

- No live AI model has run these files. No real member has used them. Every check so far is of scripts and of the words in the files, on made-up businesses.
- The Spanish has not been read by a native speaker.
- The safety word patterns are a safety net with known gaps. The gate is the guide's own recorded judgment, which has not been observed live.
- The printable page and the saved check-in log need a computer with Claude Code or Codex. In a plain chat, on a phone too, the member gets the result in words.
- Many people starting a session in the same second can be cut off by the connector. That was measured on a local copy only, is unmeasured on the live service, and sits in connector code this work did not touch.
- Most lesson cards (41 of 67) were written from automatic transcripts and are marked so.

The tools promise no result and no earnings. The guide describes what the teachers teach, paraphrased and credited. It never speaks as them.

## The four tools

| Tool | What the member leaves with | Say | Honest length (from the files, untimed) |
|---|---|---|---|
| **My Year Plan** | One goal for the year, a first step with its day, an if-then line, and a daily check-in. The full plan adds purpose, ten goals, the steps and optional money jars. | "Event mode" for the short version, "Plan my year" for the full plan | Short: about thirteen short messages, 20 to 25 minutes. Full: 27 questions, 45 minutes to an hour. |
| **Brian Tracy Methods** | Frog of the Day: the one task to start first today. Zero-Based Audit: what they would not start again. | "Frog of the day", "Zero-based audit" | Frog: eight questions, 10 to 15 minutes. Audit: about 25 minutes for five items. |
| **Jack Canfield Methods** | E + R = O Reframe: the one response they choose next. The Ask List: one to three clear asks with a day each. | "Change my response", "Build my ask list" | About 15 minutes each. |
| **Harv Eker Methods** | Twelve lessons, one page each. Among them six money jars, a negotiation, a 30-day wealth habit. | "Start a Harv lesson" | 10 to 16 questions for each lesson. The files give no minutes. |

## For the owner

Start with these two.

- [`docs/EVENT-NOTE.md`](docs/EVENT-NOTE.md): one page for presenting to a live room. Which path to use, what to say and not say, what can go wrong, and the open decisions.
- [`docs/USER-GUIDE.md`](docs/USER-GUIDE.md): what a member needs to know, in plain words.

Then [`docs/FUTURE.md`](docs/FUTURE.md) for every open decision and what is left.

## For a developer

```
cd buildroom
python3 shared/mentors/sync_mentors.py --check     # prints nothing when the copies match
python3 tests/mentors/run_tests.py                 # ends with: 853/853 checks passed
bash build-skills.sh dist                          # 57 "built" lines, then "Done."
```

All three were run on this commit's files before it was made. The suite took between 3 minutes 50 seconds and 5 minutes 19 seconds in four runs on a shared machine when it had 768 checks; the goal allows four minutes. With 840 checks one run on the same machine took about nine minutes while other suites ran beside it. The owner ruled in round 11 that the suite's run time is not an acceptance criterion. It has not been timed on a quiet machine.

To try a tool by hand, with no connector and no AI, use the walk-through in [`docs/DEVELOPER-GUIDE.md`](docs/DEVELOPER-GUIDE.md). It runs a whole short year plan to a finished page and a check-in.

Requirements: Python 3.9 or later, standard library only. Node with Playwright for two checks in the suite. Details in [`docs/SETUP.md`](docs/SETUP.md).

## All the documents

| Document | For | What it holds |
|---|---|---|
| [`docs/EVENT-NOTE.md`](docs/EVENT-NOTE.md) | Owner | The live event, on one page |
| [`docs/USER-GUIDE.md`](docs/USER-GUIDE.md) | Members | What each tool is for, how to start, how long, phone or computer, check-ins, how to stop, what the tools will not do |
| [`docs/ADMIN-GUIDE.md`](docs/ADMIN-GUIDE.md) | Content maintainer | Update a card, add a sentence in both languages, re-sync, word counts, tests, build, the pre-merge checklist |
| [`docs/SOP.md`](docs/SOP.md) | A new employee | Numbered steps to set up, operate, update, deploy, troubleshoot and maintain |
| [`docs/OPERATIONS.md`](docs/OPERATIONS.md) | Maintainer | Troubleshooting with the real error messages |
| [`docs/SETUP.md`](docs/SETUP.md) | Developer | Requirements, a clean start, every environment variable |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Developer | The parts, the two paths, where data lives, the gates, known limits |
| [`docs/DEVELOPER-GUIDE.md`](docs/DEVELOPER-GUIDE.md) | Developer | Ground rules, where to edit, the walk-through, the tests, the version rule |
| [`docs/API.md`](docs/API.md) | Developer | Command reference for the scripts |
| [`docs/FUTURE.md`](docs/FUTURE.md) | Owner and developer | Owner decisions and deferred work |

## The project papers

| File | What it is |
|---|---|
| `GOAL.md` | The goal and the definition of done. Kept out of commits. Its time estimates are older than the tools. |
| `PLAN.md` | The build plan, ten milestones |
| `PROGRESS.md` | The dated log of what was built, every decision, and the "Owner decisions" list |
| `FINDINGS.md` | The test pass and the security, experience, production and speed reviews |
| `RELEASE-DECISION.md`, `RELEASE-DECISION-2.md`, `RELEASE-DECISION-3.md` | The three release reviews. The second names the two defects fix round 12 closed. The third approved the build and lists the four small defects fix round 13 closed. |
| `PERSONAS.md`, `reports/` | Five simulated owners and the test reports |

## Where the product is

| Path | What |
|---|---|
| `buildroom/skills/buildroom-year-plan`, `buildroom-brian-tracy`, `buildroom-jack-canfield`, `buildroom-harv-eker` | The four tools |
| `buildroom/shared/mentors/` | The one source for the shared scripts, rules and lesson cards |
| `buildroom/tests/mentors/` | The test suite and the worked examples |
| `buildroom/connector/guide.html` | The four cards members see |

## Before a merge

The checklist is in [`docs/ADMIN-GUIDE.md`](docs/ADMIN-GUIDE.md). The last line of it matters most: the merge needs the owner's explicit word. After a merge, delivery happens through the existing pipeline. This work adds no deploy step.
