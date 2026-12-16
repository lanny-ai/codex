# Routines: the optional weekday morning run

A scheduled run can have the morning plan waiting when the builder sits down. It is optional. It reads and drafts only; anything that writes, adds, starts or sends waits for a live session with the builder.

## 1. Offer it once, plainly

Show, in plain words:

- **What it reads:** today's calendar through the builder's own connector, the Studio File, and `command-day/` (yesterday's day file and the log).
- **What it writes:** one draft file, `command-day/drafts/<date>.md`, written with its file tool. It runs no scripts, so no permission prompt can stall it.
- **What it never does:** add or change a calendar event, send an email or a message, start a workflow, create a task, approve anything, or run any script with `--yes`.
- **When:** a weekday time the builder picks, about 30 minutes before their morning plan time.

Offer it only where a scheduled run can reach the builder's `command-day/` folder: Claude Code, Codex, or the Claude desktop app with access to that folder. A claude.ai scheduled task cannot read a folder on the builder's computer, so do not offer it there.

Then ask plainly, without selling it: "Would you like this to run on weekday mornings, or would you rather plan with me live for now?" Either answer is fine. No is a fine answer; say so and move on, and note "Revisit the morning run" in §26 *Routine* four weeks out. If yes, write the prompt (section 2), check it, and show the exact settings: the prompt, the schedule, the connectors it may read, where the draft goes. Create the scheduled task only after a second, separate yes to those settings. Without a tool that creates scheduled tasks here, give the builder the setup steps (section 3) instead.

## 2. The prompt (self-contained)

Fill the brackets from §26, save it to `command-day/handoff/routine-morning.md`, and check it with `day_check.py routine`:

```
Every weekday at [time] in [time zone], read my calendar for today, my Studio File and the command-day folder.
Draft my morning plan: one top task with why it pays and its source, then two more, and the day's blocks at about 70% of my free time with buffers, peak hours [peak hours] protected.
Write it as one draft file, command-day/drafts/[today's date].md, with your file tool. Run no scripts. This run reads and drafts only.
Never add, change or delete a calendar event. Never send an email or a message. Never start a workflow, create a task or approve anything.
Leave every focus block as proposed; I say yes to them in a live session.
```

The live morning starts from this draft when it is there (SKILL.md, Phase 1).

## 3. Setting it up

A run cannot change its own tool settings, so this is a setup step the builder does once, with you: set every send, create and delete tool to "Always ask" in the connector settings, so a scheduled run can never use one on its own.

- **Claude desktop app scheduled tasks** (with access to the builder's folder): create a scheduled task with the prompt above, the weekday schedule and only the connectors it reads.
- **Claude Code scheduled tasks:** the same prompt and schedule, run from the folder that holds the Studio File, with write and send tools set to ask.
- **Codex scheduled tasks:** the same prompt and schedule, in the folder that holds the Studio File, with approval required for every write.

Record it on the §26 *Routine* line: ON, the schedule, where it delivers, the connectors, and "reads and drafts only".

## 4. Pausing or deleting it

Say how, in the builder's tool: open the scheduled tasks list, pause it or delete it. Update the §26 *Routine* line to OFF.

## 5. Other read-and-draft runs

The same shape works for one task the builder hands off with the route "set it to run". Each one gets its own prompt file, `command-day/handoff/routine-<slug>.md`, passes `day_check.py routine`, and is offered with the same two yeses. For example, new inquiries:

```
Every weekday at 7:30 in [time zone], read my inbox for new inquiries since yesterday.
Draft a reply to each one into my drafts folder, in the voice from my Studio File. This run reads and drafts only.
Never send an email or a message. Never add, change or delete a calendar event. Never start a workflow, create a task or approve anything.
```

`day_check.py routine` reads every line: any line that would send, forward, reply, email, post, tweet, publish, book, invite, add an event, create a task or a contact, move a lead, add a tag, update a record, archive, trash, mark something paid or read, pay, transfer, share, delete, decline, cancel, approve, start a workflow or run a script with `--yes` must be a never line, or it is a FIX. The prompt must say "reads and drafts only" and carry a never line about sending. "Always ask" is a setup step (section 3), not a line in the prompt.
