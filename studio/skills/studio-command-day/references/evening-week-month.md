# Evening close, weekly review and CEO Day

Three short rituals that close the loop. Each one ends on purpose and records only real numbers.

## 1. Evening close ("close my day"), about 3 minutes

1. **What got done.** Read the day file and ask: "Which of these got done?" Say what got done plainly, and celebrate it in one line. Done is done; size does not matter.
2. **Each open item rolls forward** with one neutral question: too big, wrong time, or should someone else do it? Too big gets a smaller first step; wrong time gets tomorrow or later; someone else goes to `delegation.md`. Never a count of what was missed.
3. **Tomorrow's top task**, with why it pays, a first step and a time (`priorities.md`). On a Friday, or the builder's last work day of the week, it is Monday's one thing; `close` says so and the NEXT line names Monday's roll.
4. `day_log.py close` records done, rolled (with the reason chosen) and tomorrow's top task. Tomorrow's `day_plan.py roll` proposes that one thing as the top task and carries each reason as a note. Offer to build tomorrow's Today page now.
5. **In the first week only, one set-up question** kept from Set up (SKILL.md, Phase 0), such as "When do you like to take calls?" or "Is lunch at noon right for you?", saved with `day_log.py init`. One a night, and only when the builder has a minute.
6. **End the day:** "You're done for the day." Switching off in the evening is part of the plan.
7. **Chat only:** update the *Last 7 days* line and write the carry-forward note (`chat-only.md`).

## 2. Weekly review ("plan my week"), about 15 minutes

1. **Wins first:** every item marked done this week, from the day plans (in chat only, from the *Last 7 days* line). When `.aimomentum-studio/work.json` is in the folder, add each piece of work the builder said they used this week (its `uses`), and change nothing in it: the navigator's "Review my week" keeps that. If they did that review in this conversation, do not ask about the same work again.
2. **Real numbers, each with its source, after the wins:** from the log (the days the one thing got done, focus time in hours and minutes, focus blocks, handoffs), §12 metrics, or numbers the builder types, labeled "typed". No estimates, and no count of days planned beside them: it reads like a score.
3. **Three big goals for next week,** each tied to a §26 goal or the 30-day priority.
4. **Time reserved for each goal** as proposed focus blocks across next week. Read next week's calendar (normalize with `--week`), propose a time for each goal with the builder, write them to `command-day/inbox/week-blocks-<week>.json` (`{"blocks": [{"goal", "date", "start", "minutes"}]}`) and run `day_plan.py week --week <week> --blocks-file ...`. Then the same preview and yes as a day: `day_log.py day --week <week>`, `approve --week <week> ... --items`, add only what was approved, `wrote --week <week>`. When the calendar cannot take blocks, they are the builder's to add by hand.
5. **One thing to hand off** next week (`delegation.md`).
6. **Monday is a fresh start.** Nothing from this week is carried as a pile: after a recorded review, Monday's `day_plan.py roll` puts last week's open items in later, out of sight, each from its newest plan only (finished work never comes back), and keeps the one thing chosen at the last close as Monday's top task.
7. `day_log.py week` records it; `day_today.py build-week` makes the Week page: wins first, then next week's three goals.

## 3. CEO Day ("run my CEO Day"), once a month, about an hour

The founder's monthly format, asked one question at a time:

1. **What worked** this month?
2. **What did not?**
3. **The kill list:** a project to stop, a task to pause, an idea to shelve, a commitment to cut. Each gets its date.
4. **The bottleneck:** the one thing that, if it moved, would move the most.
5. **The decision lock:** "For the next 30 days, my CEO priority is ___." Locked today, until 30 days from today.
6. **The boundary that protects it:** the one thing the builder will say no to so the priority gets time.
7. **The one outcome that defines success** at the end of the 30 days, in the builder's own words.

`day_log.py month` records it with the lock date and the until date. `day_today.py build-month` makes the CEO Day page. §26 gets the 30-day priority line and the kill list line.

**While the lock stands:** ask once a day, at planning, whether the one thing serves the priority (`priorities.md` section 6), and record the answer with `day_log.py lock-answer`. Accept either answer; it is not asked again that day or shown on a page. A second CEO Day inside the lock asks before it replaces the priority.
