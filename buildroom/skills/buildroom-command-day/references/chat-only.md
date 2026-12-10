# Chat only: Command Day with no terminal

When no script can run (the Claude app, or claude.ai through the connector), Command Day still works. It is lighter, and the member keeps the log.

## 1. The plan in the chat

- Read the calendar through the member's connector if this conversation has one (Google, Microsoft 365, or GoHighLevel's own connector); otherwise the member pastes or types the day. After a GoHighLevel or Calendly read, ask what else is on the day: those show their own bookings only.
- Do the time math by hand with the same rules as `day-shape.md`: free time inside work hours, about 70% of it for tasks, a 10-minute buffer after every block, nothing over a meeting, the top task in peak hours when it fits.
- Write the plan as short lines that read well on a phone: the one top task with why it pays and its source, the first step and the start time, two next, the day's schedule, what's waiting on me, and one thing they might be forgetting.
- Check it yourself against `safety.md` and `priorities.md`, and say which you checked.

## 2. Writes still need a yes

A focus block added through the member's calendar connector still goes preview, then yes, in a turn of its own (`calendar-sources.md` section 5). Without a write tool, the member adds the block by hand from the plan.

## 3. The log travels with the member

At the end of each session, give the member a short plain log block to keep (paste it into a note or a file):

```
COMMAND DAY LOG
Date: 2026-12-10
Top task: [task] | done: yes or no
Next: [task], [task]
Rolled: [task] (too big, wrong time, or someone else)
Handed off: [task] to [route]
Tomorrow's top task: [task] at [time]
30-day priority: [line] until [date]
```

Each session, ask them to paste the last block before planning. With no log, plan from today only.

## 4. What needs a terminal

The GoHighLevel key reader (`day_calendar.py read --source ghl`) and the Calendly reader, the Today page file, the local log, the checker, and GoHighLevel workflows and tasks. In chat, a handoff brief for Agent Forge or Build It is written in the chat for the member to copy.
