# Setup: the mentor tools

For a developer or maintainer. Everything here was run from a clean copy of the repository at commit `72311e0` before it was written down. The page was brought up to date for fix round 8, the commit after it; of its commands, only the test suite, the word table and the developer walk-through were run again then. All paths are relative to the repository root unless they start with `Mentors/`, which is the member's own folder.

## What you need

| Need | Why | Checked with |
|---|---|---|
| Python 3.9 or later | Every script. Standard library only. Nothing to install with pip. | `python3 --version` (run here on 3.13). On Windows use `py` where these pages say `python3`. |
| bash | `buildroom/build-skills.sh` | `bash --version` |
| Node with Playwright and a Chromium | Two checks in the test suite: printed sheet counts and the guide page search. The suite installs nothing. Without Node those two checks fail. | `node -e "require('playwright')"` |
| git | To get the code. No test asks git about the tree. | |

There is no database, no API key, no account and no network call in any mentor script or test.

## Get a clean copy and confirm it works

From the repository root:

```
cd buildroom
python3 shared/mentors/sync_mentors.py --check
python3 sync-look.py --check
python3 build-brand.py --check
bash build-skills.sh dist
python3 tests/mentors/run_tests.py
```

What each printed here:

- `sync_mentors.py --check`: prints nothing, exit 0. That means every copy in the four skills matches `shared/mentors/`.
- `sync-look.py --check`: exit 0. It prints one warning line that is older than this work and harmless today:
  ```
  <unknown>:432: SyntaxWarning: invalid escape sequence '\;'
  ```
- `build-brand.py --check`: ends with
  ```
  built studio: 1214 files, 220 audited edits applied, 8 own file(s) and 26 own change(s) added, in .../buildroom/dist/studio
  no leaks
  ```
  This command needs the whole repository, not only the `buildroom` folder. Run on a copy of `buildroom` alone it prints `ERROR studio.json: include path not found: railway.json`.
- `build-skills.sh dist`: 57 lines that start with `built`, then
  ```
  Done. Skills synced; .skill zips in dist/ are for inspection only (members install the universal zip).
  ```
  It took about 3 seconds.
- `tests/mentors/run_tests.py`: ends with
  ```
  853/853 checks passed
  ```
  On a busy shared machine it took 4 minutes 44 seconds here. Budget for that.

## Try a tool by hand

You do not need the connector to try the scripts. Make an empty scratch folder, and point `SK` at a skill folder in your checkout. A full walk-through that was run end to end is in `DEVELOPER-GUIDE.md`. The first three commands:

```
SK=<your checkout>/buildroom/skills/buildroom-year-plan
python3 $SK/scripts/mentor_run.py version
python3 $SK/scripts/mentor_run.py start --dir Mentors/year-plan --tool year-plan --date $(date +%F) --pass event
```

Real output:

```
1.8
NEXT: Compare this with the version in SKILL.md; when they differ, set up this tool on this computer again.
Started My Year Plan: Mentors/year-plan/plan-2027.json
```

The `--date` must be today by the computer's own clock, or one day either side of it.

## Environment variables

The scripts read one environment variable. The test suite reads one more. There are no others.

| Variable | Read by | Purpose | Example |
|---|---|---|---|
| `MENTOR_TODAY` | `mentor_text.py` and `mentor_log.py` (and through them `mentor_run.py`) | Names the person's own day when their time zone puts them one day ahead of or behind the computer's clock. It is used only when it is within one day of the clock. Any other date is ignored and the clock is used. It is optional and normally unset. A value that is not a date stops the command with "is not a date. A date is written 2027-01-04". | `MENTOR_TODAY=2027-01-02` |
| `MENTOR_SUITE_CLOCK` | `buildroom/tests/mentors/clock.py` only | For tests. Sets the clock for one run of one script, so a test can check-in on another day. The scripts themselves never read it. Never set it for a member. | `MENTOR_SUITE_CLOCK=2027-03-01 python3 -B tests/mentors/clock.py <script> <args>` |

Two more names appear in the test code. The suite sets them for the scripts it starts. Python itself reads them. No mentor script does, and you do not need to set them:

| Variable | Set by | Purpose | Value |
|---|---|---|---|
| `PYTHONDONTWRITEBYTECODE` | The test files | Stops Python from leaving `__pycache__` folders in the skills | `1` |
| `PYTHONWARNINGS` | The test files | Keeps warning lines out of captured output | `ignore` |

What was verified for `MENTOR_TODAY`, with the clock at 2027-01-01:

```
$ MENTOR_TODAY=2027-03-01 python3 <skill>/scripts/mentor_log.py checkin --dir Mentors/brian-tracy --practice frog --date 2027-03-01 --status done
FIX date: 2027-03-01 is after today, 2027-01-01. A check-in is for today or for a day that has passed.
NEXT: Check the year and the day, then run it again with the right date. Nothing was written down.
```

The connector has its own variables (member list, download secret, data folder). They belong to the existing connector and are documented in `buildroom/connector/README.md`. This work did not add or change any of them.

## How the scripts reach a member

On a member's computer the scripts are saved once, by the set-up command the connector gives at the end of a session's instructions. The guide runs it only in Claude Code or Codex on the member's own computer, and never at a live event. The guide checks first with `mentor_run.py version` and sets up again only when the number differs from `Scripts version` in `SKILL.md` (1.3 today).

The set-up command against the live connector was not run for this page. The connector's own test suite runs it against a local copy of the server.

## Where things are saved

- Member data: `Mentors/<tool>/` beside the member's Business File. A `.gitignore` holding `*` is written into `Mentors/` so nothing there is ever committed.
- Build output: `buildroom/dist/`. It is for inspection only.
- Tests write only to temporary folders.
