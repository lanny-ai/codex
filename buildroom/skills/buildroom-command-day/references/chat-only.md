# Chat only: Command Day with no terminal

When no script can run (the Claude app, or claude.ai through the connector), Command Day still works. It is lighter: only the Business File travels, and nothing is pasted each morning when it lives in a Claude Project.

## 1. The plan in the chat

- Read the calendar through the member's connector if this conversation has one (Google, Microsoft 365, or GoHighLevel's own connector); otherwise the member pastes or types the day. After a GoHighLevel or Calendly read, ask what else is on the day: those show their own bookings only.
- Do the time math by hand with the same rules as `day-shape.md`: free time inside work hours, about 70% of it for tasks, a 10-minute buffer after every block, nothing over a meeting, the top task in peak hours when it fits.
- Write a short chat plan, about eight lines that read well on a phone: the one thing with why it pays and where that comes from, the first step and the start time, then two more, the day's meetings and lunch, and one thing they might be forgetting. This short plan is the Today view; offer it as a page (an artifact) only where the chat can show one.
- Check it yourself against the rules in `safety.md` and `priorities.md` before the member sees it.

## 2. Writes still need a yes

A focus block added through the member's calendar connector still goes preview, then yes, in a turn of its own (`calendar-sources.md` section 5), numbered 1, 2, 3. Without a write tool there is no yes step: say "Your plan, to add to your calendar yourself if you like".

## 3. Only the Business File travels

- **Suggest a Claude Project once:** "Put your Business File in a Claude Project as project knowledge, and start each morning in that project. Then nothing needs pasting." Where there is no project, the member pastes the Business File only at the weekly review and CEO Day.
- **Each evening close updates the *Last 7 days* line,** short: one entry per day, such as `Mon Dec 14: flyer, done · Tue Dec 15: proposal, carried (too big) · tomorrow: proposal, first page`. Keep only the last seven days.
- **The carry-forward note, written at the end of each chat** (the evening close, or the morning when there is no close): a short block the member copies once and pastes over the last one in the Claude Project's instructions (or as a project knowledge file named "Command Day carry forward"). Then the next chat in that Project already knows last night's one thing and what rolled forward, and the member retells nothing. Keep it under ten lines:

  ```
  Command Day carry forward (replace the last one)
  Last 7 days: Mon Dec 14: flyer, done · Tue Dec 15: proposal, carried (too big)
  Tomorrow's one thing: proposal, first page, 9:00 at my desk
  Carried, out of sight: newsletter draft; update the bio
  ```
- **Each morning,** plan from the Business File, the carry-forward note in the Project and what the member says about today. Start from its "Tomorrow's one thing". Do not ask them to paste anything else.
- **The weekly review works from the *Last 7 days* line:** the wins are the days marked done, the real numbers are counted from it ("the one thing got done on 4 days", labeled "from your Last 7 days line"), and nothing is rebuilt from memory. Then the line goes into §26 with the rest of the review's changes, as the protocol's ending says: only the changed sections, in one code block (or updated in place where files can be written). Never ask for a separate log block.

## 4. What needs a terminal

The GoHighLevel key reader (`day_calendar.py read --source ghl`) and the Calendly reader, the Today page file, the local log, the checker, and GoHighLevel workflows and tasks. In chat, a handoff brief for Agent Forge or Build It is written in the chat for the member to copy.
