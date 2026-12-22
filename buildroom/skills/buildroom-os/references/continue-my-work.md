# Continue my work, and Review my week

One answer to "where was I?", from the member's own folder. Everything is in their language. Nothing here is ever sent to the connector.

## Who keeps what

Each thing is kept in one place, so there is never a second bookmark:

| What | Kept in | Changed by |
|---|---|---|
| A piece of work, its next step, and whether it was used | `.buildroom/work.json` | `my_work.py`, here |
| The next step of a long project (a book, an app, a launch) | `continuity/STATE.md` in the project | Continuity System |
| How far an Autopilot run got | `autopilot/run.json` | Autopilot |
| Today's plan and what got done | `command-day/` | Command Day |
| What each session made, and its `Next:` | §8 Session Log | every session |

`my_work.py show` reads them all and answers with the newest one that is unfinished. You never copy a next step from one into another.

Set up on this computer: `scripts/my_work.py`

Where no command follows this page, load that script with `buildroom_get_file` and save it as `buildroom-os/scripts/my_work.py`. Run it from the folder that holds the Business File: `python3 buildroom-os/scripts/my_work.py show` (`py` on Windows; add `--lang es` in Spanish).

## "Continue my work" / «Continúa mi trabajo»

1. Run `show`. Say what it found in two or three plain lines: the piece, what was decided, the next step. Never read out the labels. Then ask its `ASK` question, and wait.
2. `ALSO` lines are other open work: name them in one line, so the choice is theirs. `LOOK` is something to tell them. `FOUND` is a file that may have moved: ask, then run `moved`.
3. Do what they choose:
   - **A piece of work:** open that file and do the next step with them. If it needs a full session, start that session.
   - **Ready, and they used it:** `used`, then ask what happened. **Not used:** ask what got in the way, and offer the smallest fix.
   - **A project:** start the Continuity System and follow its "Pick up". **An Autopilot run:** start Autopilot.
   - **Drafts waiting for the same thing:** if it is something to write in (a link, a phone number, a price), load `references/one-answer.md` from `buildroom-autopilot` and follow it. If it is a photo or a client's permission, help them get it.
   - **They ask what now:** one action, never two. An open next step on this piece comes first. Only when it has none, give the one next session as the navigator does.
   - **The plan changed:** save the old piece as `parked` and go with what they want now. Nothing is deleted.
4. "Continue" is a yes to working on it, never to sending, publishing or spending.

**Nothing found, or no Business File here:** ask once where they keep it, or what they were working on. Never start a second Business File.

## Keep their place

Offer once, at a natural stop: "Want me to keep your place, so next time I can ask how it went?" A no means nothing is written, and it is not offered again in this chat. If `.buildroom/work.json` is already there, they said yes before: keep it up to date without asking.

`my_work.py save --file "Drafts/Referral email.md" --stage draft --words .buildroom/words.json`

- Write the words to that file first: `{"next": "Add the booking link", "decided": "Warm introduction, no discount"}`. Plain words, in their language, with no key, no customer's name and nothing private.
- **draft:** not finished. **ready:** they have read it and said it is good. **blocked:** waiting on something. **parked:** not now. **finished:** nothing left to do.
- **used** is only ever their word: `used --file ... --words ...` (`result` is what happened, in their words; `--on` is the day). Approving a draft is not using it.
- `page` makes `My_Work.html`, if they want to see it all on one page.

## "Review my week" / «Revisa mi semana»

1. Run `week`. Tell them, in a few lines: what they worked on, what they used and what came of it, what is ready but not used, and what is stuck. No scores and no blame.
2. Ask its `ASK` question. Record what they say with `used` or `save`.
3. **Unknown is not zero.** With nothing written down, say you do not know, and ask.
4. End with one next action and why. If there is a `command-day/` folder, that is **"Plan my week"** (Command Day), which sets next week's goals and time. This looks back; that plans ahead.

**Sharing the count.** Only if `buildroom_sharing` already says sharing is on for them, and only a number they have just confirmed: send `work_used_week` under `numbers` in this visit's one report. The number, never what it was. If sharing is off or was never asked about, send nothing and do not ask here.

## In a chat with no folder

Ask them to paste their Business File, or the block they kept from last time. Use the newest §8 row and its `Next:`. Neither? "What were you working on, and where did you stop?" At the end, give one block to keep: the piece, what was decided, and `Next:` with the one step.

## The report

Call `buildroom_report` once for `buildroom-os`: `handed-off` when another session takes over, otherwise `finished`; step `continue`.
