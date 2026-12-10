# Routines: the optional weekday morning run

A scheduled run can have the morning plan waiting when the member sits down. It is optional. It reads and drafts only; anything that writes, adds, starts or sends waits for a live session with the member.

## 1. Offer it once, plainly

Show, in plain words:

- **What it reads:** today's calendar through the member's own connector, the Business File, and `command-day/` (yesterday's day file and the log).
- **What it writes:** one draft plan and a draft Today page in `command-day/`, nothing else.
- **What it never does:** add or change a calendar event, send an email or a message, start a workflow, create a task, approve anything, or run any script with `--yes`.
- **When:** a weekday time the member picks, about 30 minutes before their morning plan time.

Then ask plainly, without selling it: "Would you like this to run on weekday mornings, or would you rather plan with me live for now?" Either answer is fine. No is a fine answer; say so and move on, and note "Revisit the morning run" in §26 *Routine* four weeks out. If yes, write the prompt (section 2), check it, and show the exact settings: the prompt, the schedule, the connectors it may read, where the draft goes. Create the scheduled task only after a second, separate yes to those settings. Without a tool that creates scheduled tasks here, give the member the setup steps (section 3) instead.

## 2. The prompt (self-contained)

Fill the brackets from §26, save it to `command-day/handoff/routine-morning.md`, and check it with `day_check.py routine`:

```
Every weekday at [time] in [time zone], read my calendar for today, my Business File and the command-day folder.
Draft my morning plan: one top task with why it pays and its source, two or three next, and the day's blocks at about 70% of my free time with buffers, peak hours [peak hours] protected.
Save the draft plan and a draft Today page in command-day. This run reads and drafts only.
Never add, change or delete a calendar event. Never send an email or a message. Never start a workflow, create a task or approve anything.
Leave every focus block as proposed; I say yes to them in a live session.
Set every send, create and delete tool to Always ask.
```

## 3. Setting it up

- **Claude (desktop app or claude.ai) scheduled tasks:** create a scheduled task with the prompt above, the weekday schedule and only the connectors it reads. In the connector settings, set every send, create and delete tool to "Always ask", so a scheduled run can never use one on its own.
- **Claude Code scheduled tasks:** the same prompt and schedule, run from the folder that holds the Business File, with write and send tools set to ask.
- **Codex scheduled tasks:** the same prompt and schedule, in the folder that holds the Business File, with approval required for every write.

Record it on the §26 *Routine* line: ON, the schedule, where it delivers, the connectors, and "reads and drafts only".

## 4. Pausing or deleting it

Say how, in the member's tool: open the scheduled tasks list, pause it or delete it. Update the §26 *Routine* line to OFF.

## 5. Other read-and-draft runs

The same shape works for one task the member hands off with the route "set it to run". Each one gets its own prompt file, `command-day/handoff/routine-<slug>.md`, passes `day_check.py routine`, and is offered with the same two yeses. For example, new enquiries:

```
Every weekday at 7:30 in [time zone], read my inbox for new enquiries since yesterday.
Draft a reply to each one into my drafts folder, in the voice from my Business File. This run reads and drafts only.
Never send an email or a message. Never add, change or delete a calendar event. Never start a workflow, create a task or approve anything.
Set every send, create and delete tool to Always ask.
```

`day_check.py routine` reads every line: any line that would send, book, add an event, create a task, delete, decline, cancel, approve, start a workflow or run a script with `--yes` must be a never line, or it is a FIX. The prompt must say "reads and drafts only", carry a never line about sending, and set tools to "Always ask".
