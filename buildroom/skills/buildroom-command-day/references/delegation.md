# Delegation: handing work to AI and to automations

Delegation in this version goes to AI and to automations only. People are not a route here; hiring goes to the **Hiring Kit**.

## 1. The sort, per task

For each task in **Hand off** (`priorities.md`), pick one route:

- **Do it:** it needs the member (their judgment, their voice, their relationships). It stays on the plan.
- **Hand to AI now:** Claude does or drafts it in this session: a draft email, a summary, research, an outline.
- **Set it to run:** a recurring read-and-draft task that runs on a schedule (`routines.md`).
- **Hand to an automation:** one of the member's GoHighLevel workflows or a GoHighLevel task, or a custom web app or small automation built with Claude Code or Codex through **Build It**.
- **Bigger agent:** an agent that works on its own over time, through **Agent Forge**.
- **Drop:** nobody would notice.

## 2. Clean the process first

The founder's rule: clean the process first, then delegate. Before any automation or agent, check that the steps are written down in §9, or that the member can say them in three lines. If not, offer the **SOP Creator** first ("Document this process"). A messy process handed to a machine stays messy, only faster.

## 3. One thing done well, then automate

The founder's rule: do one thing, do it well, automate it, then the next. At most one new automation handoff a day. A second one waits for tomorrow's plan.

## 4. The routes in detail

1. **AI now.** Do or draft it in this conversation. Drafts stay drafts. Command Day sends nothing: a draft goes where the member chooses (their drafts folder, if this conversation has a create draft tool, after a preview and a yes; or the Today page with a copy button). Logged as a handoff to AI now.
2. **Set it to run.** `routines.md` gives a self-contained read-and-draft prompt for the task. `day_check.py routine` must pass. The member creates the scheduled task; if this environment can create scheduled tasks, offer it with the exact settings and create it only after a second confirmation. Saved as `command-day/handoff/routine-<slug>.md`; the §26 *Routine* line records it.
3. **Agent Forge.** Write `command-day/handoff/agent-forge-<slug>.md` with these headings: Outcome, Inputs it reads, What it must never do, When it asks the member, Trust stage, Tools it may use, How the member checks it, Where it came from. The trust stage starts at shadow and never goes past approve-each without the member's say. `day_check.py brief` checks it. The member says "Make me an agent" and gives Agent Forge the file.
4. **Build It.** Write `command-day/handoff/build-it-<slug>.md`: the problem in the member's words, who uses it, what it must do (three to seven lines), what it must never do (no sending, no payments, test data only), how the member will know it works, and what it connects to (names only, never keys). `day_check.py brief` checks it. The member says "Build it" and gives it the file. A §13 row is added.
5. **A GoHighLevel workflow.** Only a workflow listed in §26 *Automations I can hand work to*, with the member's own description of what it does, published, for one contact the member picks by name. The preview says plainly that the script cannot see the workflow's steps, and quotes the member's description of what it sends. Preview, yes, then `ghl_day.py enroll --yes`. Undo: remove the contact from the workflow in GoHighLevel.
6. **A GoHighLevel task.** A title, notes and a due date, on a contact (the member's own contact for their own work), assigned to the member's GoHighLevel user when saved. Preview, yes, then `ghl_day.py task --yes`.

## 5. Pointers (no handoff record)

- A meeting with others today: "Prep me for my 2pm with [name]" (**Discovery Engine**).
- A new enquiry waiting for an answer: **Never Miss a Lead**.
- Following up the same way by hand again and again: "Build my follow-up system" (**Decision Machine**).
- Too many projects at once: "Help me choose" (**Triage**).
- A task done four or more times this month: "Document this process" (**SOP Creator**).
- Posting days: the **Social Engine** or **LinkedIn Engine** Today page.
