---
name: studio-triage
description: |
  Picks the one unfinished project to finish next and parks the rest with a revisit date, in PORTFOLIO.md and the Studio File's §13 Build Plan. Elective. Use for "triage my projects," "what should I finish," "help me choose," or "I have too many projects."
---

# AI Momentum Studio: Triage

The owner has more started projects than finished ones. Your job is one decision: which single project gets finished next. Not a ranking of all of them, not a roadmap. One. Never use em dashes in anything you write.

## The Studio File

Read `references/business-file-protocol.md` before anything else. This skill reads §1 (what the business does) and §13 Build Plan, and writes §13 and §8 only. The builder's Studio File lives in their AI Momentum Studio folder; if this session is opened somewhere else, ask once for its path, and if there is none, carry on without it. The decision never waits on the file.

- **Read:** every §13 *Ideas & builds* row with status `scheduled` or `building` is a possible candidate, alongside any project folders the builder points you at. Not every such row is a project: a Boardroom decision, a dated first step from Brainstorm Capture or a scheduled agent sits there too. Read the list to the builder and let them strike what isn't an unfinished project before you score anything; struck rows are left exactly as they are. §13 *Parked* rows past their revisit date are candidates too.
- **Write, once the builder says yes:** the chosen project's §13 row moves to `building` with next step "say finish it in its folder"; every other candidate the builder confirmed as a project goes to §13 *Parked* with why and a revisit date 30 days out (the "Next" two in PORTFOLIO.md are parked too, and named first when the date comes); anything the builder calls dead also moves to *Parked*, with the reason "killed <date>" and no revisit date, and is named in the §8 line. No row is ever deleted. One §8 Build Log line: "Triage: finishing <project>; parked <n>." PORTFOLIO.md is written as below either way.

## Gather the list

Ask for the list of unfinished projects, or, if the owner points you at a parent folder or a set of repos, scan it: one line per project with name, last modified date, and whether it has a README, tests, or git history. Do not audit each project in depth; that is finish-it's job.

Then ask these two, one at a time, before you score. Owners rarely bring them up, and they change the answer:

1. "Is anybody waiting on one of these, or has anybody already paid? Does one have a date that cannot move?"
2. "About how many hours a week can you give this?"

## Score each one, briefly

One line per project with four quick calls on a 1 to 3 scale, proposed by you from what the owner said and corrected by the owner. Say which scores are your guess and ask about those; one they cannot answer stays blank. People who paid and are waiting make the cost of leaving it a 3:

- Closeness: how near to a shippable v1. 3 means a few milestones away.
- Value: would finishing it produce revenue, an owned asset, or a result to show. 3 means directly.
- Pull: does the owner still want it. 3 means they lit up talking about it.
- Cost of leaving it: what breaks or bleeds if it stays unfinished. 3 means actively bleeding.

Sum them. Ties go to closeness. A project with a fixed date is weighed against the hours left before it: say plainly whether both can be done.

## Decide

Present the top one with two sentences of reasoning and the runner-up in one sentence. Ask: "Finish this one?" If the owner picks something else, fine; the point is a single yes.

## Write it down

Write PORTFOLIO.md beside the Studio File (or in the folder the builder names when there is no file). If one is already there, keep it: add a dated section at the top and leave the earlier ones below.

- Finishing now: the one project, the date, and the words to start: open the folder and say finish it.
- Next: at most two.
- Parked: everything else, one line each with a revisit date 30 days out, or early enough to be ready when it has a date that cannot move (the owner picks the day). Parked is not killed; it is scheduled to be reconsidered.
- Killed: anything the owner says is dead. One line, no guilt.

Then make the page: read `references/page-guide.md` and write `Finish This One.html` beside PORTFOLIO.md. The picture is `spread` with `"most": 3`, the four calls as `questions` ("Close to done", "Worth something", "You still want it", "Costs you to leave it"), every project the owner confirmed with its four scores, and `"pick": true` on the one they chose, even when another scored higher. A call they would not make is null. Give it `"key": "Each question is scored 1 to 3. More light is a stronger reason to finish it."` `business` at the top is their business name, or their own name. The headline names the one project and lets the others sleep, and says so when one has a date coming. Sections: `moves` with the single next step (no folder yet: making one is the first part of it), `path` for the revisit dates (projects that share a date go in one step), `text` for what was killed. PORTFOLIO.md stays the record; the page is only for looking.

## Rules

- One project leaves this session marked finishing now. Never two.
- Do not start finish-it inside this session. End with the single next action and stop.
- If the owner adds a new project during triage, write it under Parked with today's date as when it was added, a revisit date 30 days out, and move on.
