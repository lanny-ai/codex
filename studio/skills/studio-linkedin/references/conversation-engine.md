# The conversation engine: attention → conversation → call

Posts earn attention; conversations earn clients. This is the daily routine that turns the first into the second, by hand, 20 to 30 minutes a day. Every message below is a draft the builder edits and sends themselves (`account-safety.md`).

## 1. The daily 20 minutes

| Minutes | What | Output |
|---|---|---|
| 0–10 | **Comment** on 5 posts from the watch list (below), substantively; 10 if the builder has 30 minutes [van der Blom spends 25 to 30 minutes a day commenting] | Comments the builder writes, logged with `log-comments` |
| 10–13 | **Reply** to comments on the builder's own recent posts; open a second exchange with the fitting ones | Warm signals logged |
| 13–17 | **Act on warm signals:** connection requests and first DMs to people who signalled (commented, viewed and fit, new role, inbound request) | `li_pipeline.py add` / `touch --text-file` |
| 17–20 | **Follow-ups due today** (`li_pipeline.py due`) | Follow-ups sent or closed |

`li_pipeline.py today` prints this list from the builder's own log. When someone answers, log it with `li_pipeline.py reply <id>`; the follow-ups stop. On a busy day: comments and follow-ups only.

**On a posting day** the routine moves to the post: 10 minutes of comments on the watch list shortly before posting, then stay with the post for the first hour or two and reply to every comment with a real answer or a question (K4) [practitioner: Alić and Welsh both work the hours after posting; LinkedIn ranks live discussions]. Follow-ups wait until later that day.

**The measure that matters:** every warm signal answered within 48 hours. Volume follows from posting and commenting; it is never chased with cold requests.

## 2. The watch list (whose posts to comment on)

Three tiers, named by the builder, kept in `linkedin/watch-list.md` (names and profile links the builder chose; no scraping):
- **Tier A, 10 to 20 ideal clients.** Comment before any DM; it warms the relationship and shows the builder's thinking.
- **Tier B, 10 to 20 peers and complementary experts** whose audience is the builder's buyer (an accountant for a CFO, a lawyer for an M&A advisor). Their comment sections are where buyers already are.
- **Tier C, 3 to 5 larger voices in the niche**, for reach.
Turn on the notification bell for tiers A and B so their posts surface. Commenting on off-topic posts teaches the feed the wrong topic [practitioner: van der Blom]; stay inside the pillars.

## 3. What a good comment is

LinkedIn has said commenting regularly can triple profile views (reported secondhand), and automated or excessive comments are limited [LinkedIn Help a524166]. Two to four sentences, one specific idea, never "Great post!", never a pitch.

- **K1, add a layer** [practitioner: Welsh's formula]: "[Specific line from the post] is the part most people skip. With [client type] the version that bites is [concrete example or number]. Do you see [X] or [Y] more often?"
- **K2, respectful nuance** [practitioner: Alić]: "Agree on [point]. One nuance from [N] years doing [X]: it flips when [condition]. We saw that with a [client type] who [brief result]." Proof-light: end at "…it flips when [condition], for example [a situation the builder has seen, no result claimed]."
- **K3, mini-framework:** "Three things that made this work for my clients: 1) … 2) … 3) …. Number 2 is the one people underrate." Proof-light: "Three things I'd check first: 1) … 2) … 3) …."

**Comments and messages are public words too.** Before the builder posts a comment or sends a message drafted here: no client result, client words or "my clients" claim that is not consented proof in the file or story bank; nothing on §18's never-say list; no open offer element (guarantee, places, price); no retired line or paraphrase of one. The same rules as the post gate, in four lines.
- **K4, reply on your own post, open a second exchange:** "Thanks [Name]. When you hit [their issue], what did you try first?"
- Comment within the first few hours of a post when you can. Write each one; the skill may suggest an angle from the builder's story bank, never the finished comment pasted blind.

## 4. Connection requests

**Who, in order** [built on LinkedIn's 2022 InMail data: recent activity +45%, profile viewed +78%, shared connection +45%]:
1. People who engaged with the builder's posts
2. People who viewed the profile and fit the ideal client
3. Tier A accounts the builder has commented on for a week or two
4. Peers and referral partners
5. Event and community co-builders
6. Cold ideal-client profiles (last)

**Note or no note:** five datasets agree a note does not raise acceptance; two show it lifts replies (8.2% versus 5.3%, Belkins 2026). Free accounts get a handful of personalized notes a month (LinkedIn's page says 5; builders in 2026 report 3), 200 characters each; the pipeline warns from the fourth. So: **blank requests by default; save notes for tiers 1 and 2, citing the signal.**
- **C1, blank request:** the default for everyone else; no text.
- **C2, signal note** (≤200 characters): "Hi [Name], enjoyed your comment on [Person]'s post about [topic], especially [specific]. I work on the same problem with [client type]. Good to be connected."
- **C3, welcoming an inbound request that fits** (as a DM after accepting, only with a real reason): "Thanks for connecting, [Name]. Saw you're [role] at [company]. What's taking most of your attention right now on [area]? No agenda, I like knowing who's here."
Withdraw requests still pending after three weeks (withdrawing does not restore the weekly quota).

## 5. Warm signals (the only reasons to start a DM)

| Signal | Tag | Source the builder sees |
|---|---|---|
| Commented on the builder's post | `sig:commented-my-post` | Notifications |
| Commented on a peer's post about the builder's problem | `sig:commented-peer-post` | The thread |
| Viewed the profile and fits | `sig:viewed-profile` | "Who viewed your profile" (free: last 90 days, a few names) |
| New role in the last 90 days | `sig:new-role` | Their profile or notification |
| Posted about the problem the builder solves | `sig:posted-problem` | Feed |
| Sent the builder a connection request | `sig:inbound-connect` | Invitations |
| DM'd the builder first | `sig:dm-inbound` | Messages |
| Same event or community | `sig:event` | Event page |
| Introduced or referred by someone | `sig:referral` | The introduction |
| Launched or announced something relevant (a new service, a raise, an expansion) | `sig:launch` | Their post or company page |

| Reacted to the builder's post and fits (a weaker signal: comment on their next post or visit their profile before a DM) | `sig:reacted` | The post's reactions list |
| Already knows the builder: a past client, an old colleague, someone they have worked with | `sig:known` | The builder's memory and their Connections export |

No signal, no DM. Cold strangers get a comment first. That includes people the Prospector found by searching (`sig:fit`, `prospector.md`): a comment or a blank request first, and a first message only after they accept, opening with what the builder noticed about them. A blank connection request to a tier A account the builder has been commenting on is fine; log the count with `li_pipeline.py log-requests <n>` so the pace guard sees it.

**The existing network first.** For an established expert the fastest clock is the people who already know them [research: warm outbound is weeks, content is months]. In Phase 4, go through the builder's Connections export (`import-connections`) and their own memory for 10 to 20 past clients, colleagues and referrers who fit or know someone who does; log them with `sig:known` and send **R1** one at a time over two weeks. The Lead Gen Machine's warm-network module does the same across every channel; if the builder has run it, use its list rather than starting again.
- **R1, reconnect** (no pitch): "Hi [Name], [a real shared memory: the project, the year]. I've been [what the builder does now, one line] and you came to mind because [specific reason]. How are things at [company]?" 

## 6. DMs: conversation first, call when earned

Under about 400 characters [LinkedIn Talent data], about them, easy to say no to [practitioner: Josh Braun], one question. Message within 24 to 48 hours of the signal.

**Opening (engagement → conversation)**
- **D1, commented on my post:** "Hi [Name], thanks for your comment on my [topic] post. You mentioned [their point]. Is that something you're dealing with at [company] now, or more an observation?"
- **D2, engaged with the topic, offer the resource here (instead of comment-gating):** "[Name], noticed you've been in a few threads on [problem]. I put together a short [checklist] on [specific outcome]. Want me to send it?"
- **D3, trigger event:** "Congrats on the [new role], [Name]. In the first 90 days most [role]s I work with run into [specific problem]. On your radar yet, or too early?" ("most [role]s I work with" only if the builder works with them; otherwise "a common one in the first 90 days is [problem]")
- **D4, profile viewer who fits:** "Hi [Name], saw you stopped by my profile, appreciate it. Anything around [topic] you're working through? Happy to point you to something useful."

**Deepening**
- **D6, when the pain is unclear** [practitioner: Braun's "poke the bear"]: "Out of curiosity, how are you handling [problem] today? Most [client type] I talk to either [A] or [B], and both have trade-offs."

**The call ask, only after two or more real exchanges** [practitioner: Morgan J. Ingram, "sell the meeting, not the product"; Braun, permission to say no]
- **D5:** "Sounds like [their problem, in their words]. I've helped [similar client] with exactly that. Would a [call length from §6]-minute call to map your options be useful? If not, no problem, happy to keep swapping notes here."
- **D5, no proof yet** (no consented client story to point to): "Sounds like [their problem, in their words]. That's the exact problem [offer] is built for. Would a [call length]-minute call to map your options be useful? If not, no problem, happy to keep swapping notes here."
- The link: the builder's §6 booking calendar. Log "call offered", then "call booked" when it lands.

**Follow-ups: two, then stop** [data: Expandi H2 2026, 3-message sequences 9.8% versus 5.0% for 5+]
- **F1, day 3 to 5, add value (never "just bumping this"):** "[Name], one more thought on [topic]: [one-line insight or a relevant post]. No need to reply if it's not timely."
- **F2, day 7 to 10, permission to close:** "Haven't heard back, so I'll assume [topic] isn't a priority right now. Totally fine. If that changes, just reply here."
- Then nurture: keep commenting on their posts; re-engage only on a new signal, no sooner than 60 to 90 days.

**V1, voice note** (mobile app, 1st-degree connections only, up to one minute [LinkedIn Help a548233]): as the second touch after someone replied, or for a strong warm signal. Under 45 seconds, spoken by the builder: "Hi [Name], [the signal: your comment on X / your new role]. [One insight tied to their situation, 20 to 30 seconds.] Curious, [one easy question]?" Never as a cold first touch; never an AI voice clone.

Every DM draft goes through Kern, uses the builder's voice, and is edited by the builder before sending. The skill never sends.

## 7. Sales Navigator: when it is worth it

Core costs about $119.99 a month ($89.99 a month billed yearly) in October 2026 [LinkedIn pricing page; an older LinkedIn page still shows $99.99]. Worth it when the builder posts consistently, has a defined ideal-client list, does the daily routine, and has hit the free account's monthly search limit; it pays for itself with one extra client a year. Useful parts: saved searches with alerts (job changes, recent posts), lead lists, 50 InMails a month (Premium Career has 5, Premium Business 15; messages to 1st-degree connections need no credits and LinkedIn publishes no cap on them). Not yet if the builder is not posting or has no clear ideal client. Free alternatives: notification bells on tier A and B, "Who viewed your profile", a manual warm list in the pipeline, Google alerts for client triggers.

## 8. Diagnosis (weekly, from the scorecard)

| Symptom | Likely cause | Fix |
|---|---|---|
| Few profile views | Too few or weak comments; posts off-pillar | More substantive comments on tiers A and B; tighten pillars |
| Views up, few accepts or follows | Profile not converting | Headline and banner (profile playbook) |
| Accepts, no replies | Messages too long, about the builder, or no signal referenced | Shorter, signal-first, one question |
| Replies, no calls | No clear next step, or asked too early | D5 only after two exchanges; make the call low-stakes |
| Calls, no clients | Offer or sales conversation | Route to **Sales Conversations** ("Help me with my sales call") or **Offer Deep Dive** |
