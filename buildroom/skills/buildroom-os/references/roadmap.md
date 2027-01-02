# Build Room Program Map

The Build Room (AI Momentum Labs) is a monthly-theme, weekly-session program for service businesses, coaches, consultants, and agencies. Each session is a guided build with a Claude skill; every session reads and updates the member's **Build Room Business File**, so the work compounds.

## Sequences and sessions

### Foundation sequence — Offer Clarity & Positioning
Run in order: Ideal Client Avatar, then Positioning & Messaging, then Signature Offer. Positioning comes before the offer, so the offer is built to match the position. The Business File section numbers do not follow that order and do not change: §3 is still Signature Offer and §4 is still Positioning & Messaging. Everything else in the program stands on these.

| # | Session | Skill | Builds (file §) | Requires |
|---|---|---|---|---|
| 1 | Ideal Client Avatar | `buildroom-ideal-client-avatar` | §2 | — |
| 2 | Positioning & Messaging | `buildroom-positioning-messaging` | §4 | §2 (uses §3 when it is already built; otherwise works from §1) |
| 3 | Signature Offer | `buildroom-signature-offer` | §3 | §2 (best with §4, which it is built to agree with) |
| 4 | Offer Page Copy | `buildroom-offer-page-copy` | §5 | §2 §3 §4 |

**One command for the foundation.** "Build my foundation" (the foundation run of `buildroom-autopilot`) does sessions 1 to 3 in one go: research first (it starts the Discovery Engine session itself), the few questions nobody but the member can answer, then the ideal client, the positioning and the offer, shown on one review page. After the member's go-ahead it writes §2, §3 and §4 and stops. It needs a folder (Cowork, Claude Code or Codex). In a plain chat, the same three sessions are run by hand, in that order: avatar, positioning, offer. A member who built §3 before §4 under the earlier order has nothing to redo: their next session is simply the one still missing. The baseline extras worth doing by hand straight after are Compass ("Build my compass") and Brand Kit ("Set up my brand kit").

### Funnel sequence — Automation & Funnels
Run after the foundation (needs at least §2 and §3 to produce strong output).

| # | Session | Skill | Builds (file §) | Requires |
|---|---|---|---|---|
| 5 | Funnel Map & First Automation (Traffic Strategy phase: channels proposed from §1–§3, member confirms; Build it in GHL phase: API push + browser build + launch test) | `buildroom-funnel-map` | §6 | §1 (best with §2 §3) |
| 6 | Decision Machine (follow-up engine) | `buildroom-decision-machine` | §16 | §3 §6 (best with §2 §7) |
| 7 | Lead Capture System (form, or a web application built in place with the Build Lab loop) | `buildroom-lead-capture` | §7 | §6 |
| 8 | Funnel Scorecard + Leak Finder | `buildroom-funnel-scorecard` | §6 scorecard lines, §13 rows, §12 rows | §6 (best with §16 §3); run after a week of real traffic |

### Lead Generation sequence — Lead Generation Engine
Run after the foundation (needs §1; every message gets sharper with §2 and §3). One skill, four modules, one session each, in order.

| # | Module | Skill | Builds (file §) | Requires |
|---|---|---|---|---|
| 1 | Warm Network Activation | `buildroom-leadgen` | §14 (provisional until all four run) | §1 (best with §2 §3) |
| 2 | The Outreach Machine | `buildroom-leadgen` | §14 | Module 1 |
| 3 | The Referral System | `buildroom-leadgen` | §14 | Module 1 |
| 4 | Content Lead Engine + Pipeline | `buildroom-leadgen` | §14 (complete) | Modules 1–3; reads §6 §7 |
| 5 | LinkedIn Engine (profile as landing page, 2–3 pillars, three posts a week from the member's own stories, carousels, the daily 20-minute comment-and-DM routine, a local pipeline to booked calls, the weekly scorecard from LinkedIn's export; drafts only, the member acts) | `buildroom-linkedin` | §14 LinkedIn lines, §13 rows | §1 §2 (best with §3 §4 §17); any time after Module 1, or first when LinkedIn is the primary channel |
| 6 | Social Engine (Instagram and Facebook: profile and bio as a landing page, 3 or 4 pillars held for 90 days, today's post with finished images and caption, Reel briefs for the Video Director, Facebook Page and groups, the reply sheet for DMs and comments, the weekly scorecard, optional GoHighLevel scheduling as drafts; the member approves and publishes every post) | `buildroom-social-engine` | §14 Social lines, §13 rows | §1 §2 (best with §3 §4 §17); any time after Module 1, or first when Instagram or Facebook is the primary channel |
| 7 | YouTube Engine (the channel as a landing page, 3 or 4 pillars from buyers' real questions, an upload pack for each long video with a brief for the Video Director, 2 or 3 Shorts, a rhythm the member keeps, comment replies, the scorecard every four weeks, optional GoHighLevel drafts in beta; the member uploads and publishes every video) | `buildroom-youtube-engine` | §14 YouTube lines, §13 rows | requires §1, §2 (best with §3 §4 §7 §21 §22); any time after Module 1, or first when YouTube is the primary channel |

### Sales sequence — Sales Conversations

| # | Session | Skill | Builds (file §) | Requires |
|---|---|---|---|---|
| 1 | Sales Conversations (script + role-play) | `buildroom-sales-script` | §15 | §3 (best with §2 §4) |

### Proof — Proof Engine
Run as soon as one client has a result, then ten minutes a week. Every page, email, ad, post and launch is capped by the proof bank.

| # | Session | Skill | Builds (file §) | Requires |
|---|---|---|---|---|
| 1 | Proof Engine (trigger → five-question interview → filed with permission and class → one placement) | `buildroom-proof-engine` | §18 proof vault, §19 count, §13 rows | §1 (best with §3) |

### Search — Search & Answer Engine
Run once §2 exists and the member has a website or meets customers in person; then a weekly routine of about two and a half hours. Profile first, pages second, listings and mentions third, YouTube fourth, ChatGPT last.

| # | Session | Skill | Builds (file §) | Requires |
|---|---|---|---|---|
| 1 | Search & Answer Engine (eligibility and profile → question map → one answer page a week through the gate → review loop → listings and one mention a month → YouTube brief → monthly citation check) | `buildroom-search-answer-engine` | §21, one §14 channel row, §18 review count, §13 rows | §1 §2 (best with §3 §4 §14 §18) |

### Local businesses: the local path

For a member who serves local, brick-and-mortar businesses as clients, or who runs one. No prerequisites. It reads and reports; the fixes are other sessions.

**The local path.** A member who runs a physical shop (a store, restaurant, cafe, salon, gym, repair shop, or a trade with a counter) takes these one at a time, in this order: **Local Presence Audit → Never Miss a Lead → Cash Check → Margin Check → Bring Them Back → SOP Creator.** `references/local-path.md` has the detail: read it for these members. They do not need the foundation first, and are not sent to avatars, offers or funnels first. Name the first one they have not done, and only that one. A need they name wins over the order: money running short goes to Cash Check today, prices to Margin Check. The foundation is worth offering once the path is done, or when they ask for ads, a new website or an offer page.

| # | Session | Skill | Builds (file §) | Requires |
|---|---|---|---|---|
| 1 | Local Presence Audit (one local business checked the way a nearby customer meets it: Google profile, reviews, website, AI answers, follow-up, and how the business runs: 32 checks → every check is seen and dated or marked not checked, nothing estimated → the biggest opportunities ranked, each tied to the Build Room tool that fixes it or to a named gap → a dossier page for the owner at a private address, in a classified or a plain style, and a worksheet for the member → published to the member's Cloudflare Pages when their key is on the Key Ring) | `buildroom-local-presence-audit` | `Audits/<business>/`; a §8 row only | none |
| 2 | Never Miss a Lead (who replies to a new inquiry and by when → the missed-call text, after-hours text, web inquiry reply, voicemail greeting and up to three follow-ups with a closing message, written with the owner → checked: replies only, never an advert, the first text names the business and says how to stop, no name tags, no pressure → a page showing each message as the customer sees it, the timeline, setup steps and a test list → on a yes, the words loaded into GoHighLevel as values; nothing is switched on) | `buildroom-never-miss-a-lead` | `LeadKit/`; a §8 row only | none; the owner takes part |
| 3 | Cash Check (a bank, card, Square or QuickBooks export read by a script, or six questions → what is owed to others set apart → 13 weeks, each with its lowest day → the day it gets tight, the gap and the cause → a hard test with sales down and a week late → the safest fixes first, never payroll or taxes, never a cash advance → one printable page and a saved forecast to compare with next time) | `buildroom-cash-check` | §27 cash lines; `CashCheck/` | none; the owner's bank balance and bills |
| 4 | Margin Check (the top ten sellers from a register report, a short sheet or the chat → true cost with waste, card fees, supplies and work, each figure marked yours or assumed → ranked by the dollars left, or by the hour when time is the limit → the shop before and after owner pay → what a price change can lose before it hurts, never a sales forecast → one printable page with three moves at most) | `buildroom-margin-check` | §27 margin lines; `MarginCheck/` | none; what the owner pays for what they sell |
| 5 | Bring Them Back (where the customer list lives and why those people can be contacted → a thank-you, a win-back, a reminder, a referral ask, a birthday note and up to four seasonal messages, chosen and written with the owner → checked: only people who bought and agreed, a real offer with a day it ends or none, no pressure, no reward for a review, a cap per month, a footer with how to stop and the postal address → a page showing the year at a glance, each message, setup steps and what to count → on a yes, the words loaded into GoHighLevel as values; nothing is sent) | `buildroom-bring-them-back` | `ComeBack/`; a §8 row only | a customer list the business may contact; the owner takes part |

### Design — Brand Kit and Website Design Studio
Run **Brand Kit** before anything public is made (a post image, a page, a slide, an ad): about fifteen minutes when the member already has a logo and colors, one session when they have none. Run **Website Design Studio** before the first page goes live, or any time the member's pages look generic. Every skill that designs reads §22.

| # | Session | Skill | Builds (file §) | Requires |
|---|---|---|---|---|
| 1 | Brand Kit (takes in the member's own logo, colors, brand guide and fonts exactly as they are, checks them and says what is missing; or, when there is no brand, a short brief → three real directions shown in use on the member's own words → their choice → a logo set in type and drawn as vector shapes; then the lock: logo files, palette, typefaces, the brand sheet, and the Design System every skill reads) | `buildroom-brand-kit` | §22, the §18 brand kit pointer, §13 rows | §1 (best with §2 §3 §4) |
| 2 | Website Design Studio ("build me a website": two messages, then a finished homepage, nothing needed first. The full build starts from the brand kit when there is one; taste vault of screenshots in the Obsidian vault → the "what you keep choosing" read → three very different directions of a landing page, side by side, at most three rounds → the tweak bar → Kie.ai images where the member's photos run out → the lock: colors, fonts, sizes, do and don't → the go-live check) | `buildroom-website-design-studio` | §22, the §18 brand kit pointer, §13 rows | §1 §2 (best with §3 §4 §5 or §7 §18) |

### Book — AI Momentum Labs Book Builder
Run once the member knows their reader (§2) and, ideally, has an offer for the book to lead to (§3). A book is many sessions; `book.json` holds the state.

| # | Session | Skill | Builds (file §) | Requires |
|---|---|---|---|---|
| 1 | AI Momentum Labs Book Builder (fifteen-question intake, mostly from the file → sufficiency gate → an outline the member approves → chapters one at a time from their material → developmental memo → sample-chapter edit and the member's decision → line edit → independent review and fact audit → simulated and real test readers → copyedit → regression check → the gate; twelve chapters by default, any shape the member wants; manuscript only) | `buildroom-book-builder` | §23, §13 rows | §1 §2 (best with §3 §4 §17 §18) |

### Speaking — Speaking Engine
Run once the member knows their buyer (§2); better with an offer for the talk to lead to (§3). Speaking is many short sittings; `speaking/pipeline.json` holds the state.

| # | Session | Skill | Builds (file §) | Requires |
|---|---|---|---|---|
| 1 | Speaking Engine (a seventeen-question speaking profile drafted from the file and confirmed by the member → one to three talks a host can book → bio and one-page speaker sheet → real stages found with their source, vetted for bad deals → a checked pitch for each → follow-ups, bookings and a debrief after every talk → a scorecard from the member's own counts; clients first, fees second; the full talk is handed to the Webinar Builder) | `buildroom-speaking-engine` | §24, §13 rows | §1 §2 (best with §3 §4 §6 §17 §18 §22) |

### Systems — Company Blueprint
Run once there is an offer to organize around (§3). It reads the procedures, role, training and weekly view already built (§9–§12) and ties them together. `blueprint/blueprint.json` holds the state.

| # | Session | Skill | Builds (file §) | Requires |
|---|---|---|---|---|
| 1 | Company Blueprint (three aim questions drafted from the file → the functions and who covers each → an accountability chart → a position contract per seat, written as checkable results with authority → one to five measures per position with exact definitions, the member's own baselines and no benchmarks → which hat to hand off first → a review that looks for the cause before the person) | `buildroom-company-blueprint` | §25, §13 rows | §1 §3 (best with §9 §10 §11 §12 §17) |

### Your day: Command Day
Run anytime, every working day. It reads §1, §3, §12, §17 and §25 to name the one task that pays most today, and keeps its records in `command-day/`. Focus blocks go on the member's own calendar only after a yes; it never moves, cancels or declines a meeting with other people; a scheduled run reads and drafts only.

| Session | Skill | Builds (file §) | Requires |
|---|---|---|---|
| Command Day (the morning plan: one top task with its payoff and source, two or three next, blocks at about 70% of free time with buffers and peak hours protected; just tell me; the evening close; the weekly review; a monthly CEO Day with a kill list and a 30-day decision lock; handoffs to AI, a read-and-draft scheduled task, GoHighLevel workflows and tasks, Agent Forge or Build It) | `buildroom-command-day` | §26, §13 rows | §1 (best with §3 §12 §17 §25) |

### Mentor tools: My Year Plan and three teachers' methods
Run anytime. Each one is a guide to what the teacher teaches and never speaks as the teacher. None promises a result, and none gives investment, tax, legal, medical or relationship advice. Plans, answers and check-in logs stay in `Mentors/` beside the Business File. The file itself gets one §8 row, at most one offered line in §1 and at most one §13 row.

| Session | Skill | Builds (file §) | Requires |
|---|---|---|---|
| My Year Plan (a purpose sentence, what the member wants this year, one breakthrough goal, ten written goals with one lead goal and at most three active, the plan and the first step for the lead goal, the money jars if wanted, a daily practice and a weekly review → one printable page named for the plan's year; a short pass of twelve turns for a live event, finished later with "Finish my year plan"; a daily check-in that counts the days done) | `buildroom-year-plan` | §8, an offered §1 line, a §13 row; folder `Mentors/year-plan/` | none (reads §1 to §4, §17 and §26 where present) |
| Brian Tracy Methods (Frog of the Day: today's list sorted A to E, one task to start first, sized by last time and blocked in the member's own clearest hours, with a check-in; the Zero-Based Audit: "would I start this again today?" for up to five things at a sitting, with a first step and a date for each no the member acts on) | `buildroom-brian-tracy` | §8, an offered §1 line, a §13 row; folder `Mentors/brian-tracy/` | none (reads §1 to §4, §17 and §26 where present) |
| Jack Canfield Methods (the E + R = O Reframe: one event and the one response the member chooses next; the Ask List: one to three clear asks, each with a person, the words, a day and a smaller ask, and a count of asks made; it drafts words and sends nothing) | `buildroom-jack-canfield` | §8, an offered §1 line, a §13 row; folder `Mentors/jack-canfield/` | none (reads §1 to §4, §17 and §26 where present) |
| Harv Eker Methods (twelve lessons, one at a sitting: purpose, getting unstuck, the money blueprint, the six jars from the member's own income figure, a business idea, an offer, marketing, a negotiation, a workshop, leading, a weekly wealth review, and a 30-day wealth habit with a daily check-in) | `buildroom-harv-eker` | §8, an offered §1 line, a §13 row; folder `Mentors/harv-eker/` | none (reads §1 to §4, §17 and §26 where present) |

### Launch sequence — Event Launcher
Run once there is a decided offer (§3) and a list or audience to invite; repeat each quarter or each cohort. The debrief from each launch feeds the next.

| # | Session | Skill | Builds (file §) | Requires |
|---|---|---|---|---|
| 1 | Event Launcher (launch math → format → the one belief → emails one at a time → calendar file → run-of-show → the close → launch gate → live days → follow-up by stage → debrief into the Obsidian vault) | `buildroom-event-launcher` | §20, §13 rows | §1 §2 §3 (best with §4 §6 §16 §17) |
| 2 | Webinar Builder, when the event is a webinar or a bootcamp day (the big idea and three beliefs → the talk block by block → slides and notes → registration page words and the one-pager → the go-live check → a recorded rehearsal and its scorecard → after each run, the review and the next version) | `buildroom-webinar-builder` | §20 Webinar line, §13 rows | §1 §2 §3 (best with §4 §17 §18 §20) |

### Advertising and video sequence — Ad Studio, Video Director
Run after the funnel has a live destination (§7 or §5) and, ideally, after the Traffic Strategy says paid traffic is on. Monthly: one cycle per month.

| # | Session | Skill | Builds (file §) | Requires |
|---|---|---|---|---|
| 1 | Ad Studio (brief → matrix → three concepts → copy → statics in three ratios → review → launch kit; paid image generation through a spend ledger) | `buildroom-ad-studio` | §18, §13 rows | §2 §3 (best with §4 §7) |

| 2 | Video Director (one director, four playbooks: ad, content, sales, proof; real footage first, generated B-roll through the ledger, SubMagic or burned captions, separate review, publish kit; volume mode for content series and the Video Engine zip) | `buildroom-video-director` | §19; §18 proof vault (proof), §14 content (content), §5/§15 reference (sales), §13 rows | §1 §2 (best §3 §4 §17) |

Video ads start in the Ad Studio, which hands the concept to the director. The **proof** playbook is the highest-leverage video for most members: run it as soon as a client has a result, because every ad and page is capped by the proof vault. The Video Engine elective is retired into the director's volume mode ("Set up the video engine" routes there). Route "How did my ads do?" to the **Funnel Scorecard** until the results loop ships.

### Operations sequence — Operations & SOPs
Run after the foundation. Documents the business so it can be delegated.

| # | Session | Skill | Builds (file §) | Requires |
|---|---|---|---|---|
| 1 | SOP Creator System | `buildroom-sop-creator` | §9 | §1 |
| 2 | Hiring Ad + Interview Kit | `buildroom-hiring-kit` | §10 | §9 |
| 3 | Team Training Doc Builder | `buildroom-training-docs` | §11 | §9 §10 |
| 4 | Weekly Ops Dashboard | `buildroom-ops-dashboard` | §12 | §9 §11 |

### Anytime tools — Brainstorm to Build Plan
Not sequenced. Run whenever the member has an idea session to hold or one to capture.

| Session | Skill | Builds (file §) | Requires |
|---|---|---|---|
| Brainstorm Session (with the Brainstorm Board page) | `buildroom-brainstorm` | §13 (via Capture) | — (best with §1; uses §12 constraint and §13 parked items when present) |
| Brainstorm Capture | `buildroom-brainstorm-capture` | §13 | — |
| Idea Lab (the founder's experience, reach and the problems they have seen, or the customers an existing business already has → three to five ideas, researched with sources where the assistant can search the web, and scored on the same ten questions, each claim marked for how well it is known → one chosen with the belief that would sink it → six small tests in order, each with a prepared kit, interview notes turned into records → a build brief and handoff files for Build It, Signature Offer and Lead Capture; a quick pass of about 15 to 20 minutes, a parking lot, check-ins; `IdeaLab/Idea_Lab.html`, `IdeaLab/kits/`, `IdeaLab/promise/`, `IdeaLab/handoff/`) | `buildroom-idea-lab` | §8 log only | — (works with no Business File; for a member with no business yet, or one who wants a new product; reads §1 to §3 first on the existing-business path) |

Capture turns a raw brainstorm (board export, transcript, notes) into outcome records — proto-SOPs for process outcomes, build briefs for build outcomes — and Build Plan rows. A `captured` row with no next step for more than four weeks is a routing signal: recommend scheduling or parking it.

### Hardening passes and engines — run when the file says so
| Session | Skill | Writes | When to route here |
|---|---|---|---|
| Audience Insight | `buildroom-audience-insight` | §2 sourced language, pains, objections (with provenance) | §2 holds only `[hypothesis]` language, or the member has real client material they haven't used. Recommend before §5 or §7 ships. |
| Offer Deep Dive | `buildroom-offer-deep-dive` | §3 (belief, value stack, math, guarantee, urgency) | §3 is complete but sales are slow, price objections dominate, or the member is about to write the offer page. |
| Copy Engine | `buildroom-copy-engine` | §8 only (and a page status in §5/§7 on confirmation) | Any request to write or improve emails, ads, posts, pages, letters. Not a session; a tool that reads the whole file. |

### Electives
| Session | Skill | Notes |
|---|---|---|
| C-Suite Boardroom | `buildroom-boardroom` | The founder's C-Suite Boardroom: four executives who genuinely disagree plus a chairperson who forces the call. Reads the whole file as the board pack; writes one §13 row (the decision, with its flip condition as an open question) and §8. Route here for any decision the member is circling. |
| Source Watcher | `buildroom-source-watcher` | The founder's Watcher Master: generates a watcher for any of eight source types with filters derived from the member's goals and hard-coded vault protection; the Video-to-Vault YouTube skills ride along. Standalone, or with a file: pre-fills interests from §1 to §4 and §12 and writes §1 tools, one §13 row, §8. Route here when the member wants their knowledge base to grow without them. |
| Second Brain | `buildroom-obsidian` | The Obsidian + Claude Code second brain: install, CLAUDE.md and templates, a gated first fill, routines and expert hats; the Business File moves into the vault root. Writes §1 tools, one §13 row, §8. Route here when a member says Claude keeps forgetting their business, or before any heavy knowledge work. |
| Compass | `buildroom-compass` (anytime, writes §17) | The founder's Compass: a one-question-at-a-time interview producing the personal clarity document (values, energy map, personality, zone of genius, blind spots, Compass Statement) into §17 Founder Compass. Requires nothing; redo when circumstances change. Route here first when a member says they feel misaligned, or before any copy session when §17 is empty. |
| Agent Forge | `buildroom-agent-forge` | The founder's Agent Forge as a skill: the thirteen elements applied one question at a time with defaults from the file, templates for the common agents, a plain-language proposal path, and a scrub-and-rebuild path for downloaded skills. Reads §1, §9, §12, §13; writes one §13 row and §8. Route here when a §9 candidate is Go or Partial, or when the member says make me an agent. |
| Triage | `buildroom-triage` | The finishing crew, step one: one project marked finishing now, the rest parked in §13 with a revisit date 30 days out. Never two. |
| Finish It | `buildroom-finish-it` | The finishing crew for an existing project: snapshot, audit (STATE.md), the owner's questions, scope cut to the smallest shippable version (GOAL.md, LATER.md), then Build It's crew and a ship checklist. |
| Build It | `buildroom-build-it` | The finishing crew for a new idea: brainstorm, Pursue Goal (GOAL.md), then planner, builder, QA, four reviewers, a five-persona panel seeded from §2, docs and a release judge. |
| Continuity System | `buildroom-continuity` | From community member Jenn: PROJECT, STATE and DECISIONS in `projects/<name>/continuity/` keep any long project resumable across threads and between Claude and Codex. Reads the Business File, never writes it. |
| Autopilot | `buildroom-autopilot` | Two ways in. "Build my foundation" is the foundation run: research first (it starts the Discovery Engine session itself when there is no ledger), the gap questions, then the ideal client, positioning and offer drafted without interviewing the member, one stop for them to review the Foundation Reveal page, §2 to §4 written on their go-ahead, and it stops. "Run autopilot" drafts the rest (offer page, funnel, lead capture, sales script, follow-up and one lead gen module) straight through, ending with a Your Build page, and only on an approved foundation: an approved foundation run, or §2, §3 and §4 built by hand. Without one it says so and offers to build the foundation first. Needs a folder (Cowork, Claude Code or Codex). It refuses to start on a thin file without the member's own choice. Every section it writes is `provisional`. It never publishes, sends or spends, and it lists the sessions that need the member with the phrase that starts each. |
| Discovery Engine | `buildroom-discovery-engine` | The founder's Magic Business Genie (36 questions + ten prompts) rebuilt per the 2026-10-07 co-design: research first, score and confirm, scripted gaps, then the prompts. Three subjects: own business, client (separate file), prospect (brief). For the member's own business it runs Deep Discovery: agree what may be read, research their files, public footprint and market, keep a sourced ledger, show "What I found," ask at most ten questions, and give a readiness guide. For a member with little written down it runs a short interview instead ("Interview me about my business") and hands back their business on one page, in their own words. |

### Sessions kept as notes, not skills
| Session | Why not a skill | Where it lives |
|---|---|---|
| Buzz (2026-08-12) | A third-party open-source desktop app where humans and agents share channels, shown as a demo. The founder called it "just an operation layer" over the second brain, told members not to let it distract from money-making, and by 08-26 was off the stock app and onto a custom build. No Build Room artifact, unstable vendor onboarding, no member follow-through. If a member asks: the vault is still the brain; the Second Brain and Source Watcher electives are the durable parts. | This note. |
| Agent Forge app (2026-07-29) | The hosted builder never reached members (workspace-gated publish). The thirteen elements it encoded are the `buildroom-agent-forge` elective. | `buildroom-agent-forge` |

## Trigger phrases to hand the member

When routing, give the member the exact words to start the session:

- Build Room OS (this navigator, and the five-minute onboarding other sessions send a member back to) → "Where do I start?"
- Ideal Client Avatar → "Help me build my ideal client avatar" · "Help me describe my best customer"
- Positioning & Messaging → "Help me position my business"
- Signature Offer → "Help me build my signature offer"
- Offer Page Copy → "Write my offer page"
- Funnel Map → "Help me map my funnel"
- Lead Capture → "Help me build my opt-in page"
- Decision Machine → "Build my follow-up system"
- Funnel Scorecard → "Where is my funnel leaking?"
- SOP Creator → "Help me document my processes"
- Hiring Kit → "Help me hire for this role"
- Training Docs → "Help me train my new hire"
- Ops Dashboard → "What numbers should I be watching every week?"
- Lead Gen Machine → "Help me get more leads" (the skill picks the module from §14)
- LinkedIn Engine → "Build my LinkedIn engine" · "Fix my LinkedIn profile" · "Write my LinkedIn posts" · "Plan my LinkedIn week" · "Who should I message on LinkedIn today" · "Write today's LinkedIn post" · "Find me leads on LinkedIn" · "Write my LinkedIn opening lines" · "What do I say next to this person" · "How is my LinkedIn doing"
- Social Engine → "Build my social engine" · "Help me with my Instagram" · "What should I post on Facebook" · "Write today's Instagram post" · "Write today's Facebook post" · "Fix my Instagram bio" · "Write my Reel" · "What do I say to this DM" · "Help me in Facebook groups" · "Plan my Instagram week" · "Schedule my week in GoHighLevel" · "How is my Instagram doing"
- YouTube Engine → "Build my YouTube engine" · "What should I make a video about" · "Plan my YouTube video" · "Write my YouTube title" · "Plan my Shorts" · "Turn this video into Shorts" · "Fix my YouTube channel" · "Reply to this YouTube comment" · "I published it on YouTube" · "How is my YouTube doing" · "Show me how the YouTube engine works"
- Proof Engine → "Capture this win" · "Ask for a testimonial" · "Build my proof bank" · "What proof can I use"
- Search & Answer Engine → "Get found on Google" · "Fix my Google Business Profile" · "Get more Google reviews" · "Answer this question on my website" · "Publish this page" · "Am I showing up in ChatGPT" · "Search week"
- AI Momentum Labs Book Builder → "Write my book" · "Plan my book" · "Write the next chapter" · "Edit my book" · "Review my book" · "Have readers test my book" · "Is my book ready" · "How is my book coming along"
- Speaking Engine → "Get me speaking gigs" · "Find me places to speak" · "Help me pick a talk topic" · "Make my speaker one-sheet" · "Write my speaker pitch" · "Who should I pitch today" · "Is this speaking offer legit" · "How did my talk go" · "How is my speaking going"
- Quick wins, about five minutes each, no foundation needed (the navigator writes these itself) → "What do I say about my business?" · "I have a call today" · "Help me follow up on a quote"
- Picking up again (the navigator) → "Continue my work" · "Review my week"
- Autopilot, the foundation run (first, straight after onboarding, where there is a folder) → "Build my foundation" · "Build my business file" · "Run the foundation" · "Set up my foundation" · "Construye mi base"
- Autopilot, the rest (only after the foundation is approved) → "Run autopilot" · "Run the whole build" · "Build everything for me" · after a run: "Fill in one answer across my drafts"
- Company Blueprint → "Build my company blueprint" · "Map my business" · "Make my org chart" · "Write a position contract" · "What should I measure" · "Set my KPIs" · "What should I hand off first" · "How dependent is my business on me" · "Review my numbers"
- Command Day → "Plan my day" · "What should I work on today" · "Just tell me what to do today" · "Close my day" · "Plan my week" · "Run my CEO Day" · "Delegate this to AI" · "Hand this to an automation" · "Set up my morning plan"
- Brand Kit → "Set up my brand kit" · "Here is my brand kit" · "Here is my logo" · "Use my brand colors" · "I don't have a brand" · "Make me a brand kit" · "Make me a logo" · "My posts look like AI made them" · "Show me my brand sheet"
- Website Design Studio → "Build me a website" · "Make my website look like me" · "Design my landing page" · "My pages look like AI made them" · "Set up my taste vault" · "Tweak my page" · "Is my page ready to go live" · "Change my brand colors"
- Webinar Builder → "Build my webinar" · "Write my webinar title and registration page" · "Make my webinar slides" · "Is my webinar ready" · "Rehearse my webinar" · "How did my webinar go" · "Why didn't my webinar sell" · "Make my webinar evergreen"
- Event Launcher → "Plan my launch" · "Help me run a challenge" · "I want to do a 3-day bootcamp" · "Write my launch emails" · "Run sheet for day 2" · "Plan the close" · "Launch partners" · "Is my launch ready" · "How did my launch do"
- Sales Conversations → "Help me with my sales call"
- Ad Studio → "Make me ads"
- Video Director → "Make me a video" (ad, content, sales) · "Help me get a client testimonial video" (proof) · "Set up the video engine" (volume mode)
- Audience Insight → "Find the words my clients actually use"
- Offer Deep Dive → "Make my offer a no-brainer"
- Copy Engine → "Write me [the piece]"
- Discovery Engine (anytime) → "Run discovery on this business" · "Research my business first" · "Interview me about my business" · "Read my files and tell me what you found"
- Agent Forge (elective) → "Make me an agent"
- Triage (elective) → "Triage my projects"
- Finish It (elective) → "Finish it"
- Build It (elective) → "Build me an app"
- Continuity System (elective) → "Set up the continuity system for this project"
- Compass (anytime) → "Build my compass"
- Second Brain (elective) → "Set up my second brain"
- Source Watcher (elective) → "Build me a source watcher"
- C-Suite Boardroom (elective) → "Convene the board"
- Brainstorm → "Let's brainstorm"
- Brainstorm Capture → "Capture what we decided"
- Local Presence Audit (anytime) → "Audit a local business" · "Run a local presence audit" · "Build a dossier for [business]" · "Audit my own shop"
- Never Miss a Lead (anytime) → "Never miss a lead" · "Set up missed call text back" · "Write my voicemail greeting" · "Follow up my inquiries"
- Idea Lab (anytime) → "Find me a business idea" · "Open the Idea Lab" · "What business should I start?" · "Is my idea worth building?" · "Test my idea before I build it" · "Continue my Idea Lab" · "Check in on my Idea Lab" · "Idea Lab quick pass" · "I have 15 minutes, find me an idea" · "New product for my existing customers" · "Find a new product for my business" · "Prepare my interview questions" · "Here are my interview notes" · "Park this idea" · "Hand my idea to Build It" · "Make my Idea Lab a full run"
- Cash Check (anytime) → "Check my cash" · "Will I run out of cash" · "Can I make payroll" · "Make my 13-week cash forecast" · "How did my cash forecast do"
- Margin Check (anytime) → "Check my margins" · "Which items make money" · "What should I charge for this" · "Should I raise my prices" · "What does this cost me"
- Bring Them Back (anytime) → "Bring them back" · "Win back past customers" · "Set up a customer reminder" · "Ask for referrals" · "Plan my seasonal promotions"
- Customer Care (anytime) → "Answer this customer" · "Set up my customer care" · "Customer care today" · "Who is waiting on me" · "What did I promise" · "What did you learn from my customers" · "A customer is angry" · "Let me practice an angry customer"
- My Year Plan (anytime) → "Plan my year" · "My year plan" · "Set my goals for the year" · "Event mode" · "I have 15 minutes for my year plan" · "Finish my year plan" · "Check in on my year plan" · "Year plan weekly review"
- Brian Tracy Methods (anytime) → "Frog of the day" · "Eat that frog" · "What is my frog today?" · "Check in on my frog" · "Zero-based audit" · "Would I start this again today?" · "What should I stop doing?"
- Jack Canfield Methods (anytime) → "Change my response" · "E plus R equals O" · "Reframe what happened" · "Build my ask list" · "My ask list" · "I am afraid to ask" · "Log an ask"
- Harv Eker Methods (anytime) → "Start a Harv lesson" · "Set up my six jars" · "Money jars" · "Audit my money blueprint" · "Start my 30-day wealth habit" · "30 day money habit" · "Weekly wealth review" · "Prepare a negotiation" · "Check in on my wealth habit"

## Themes on the 2026 roadmap (sessions arriving through the year)

Offer Clarity & Positioning · Lead Generation Engine · Sales Conversations · Content That Converts · Client Delivery Systems · Operations & SOPs · Automation & Funnels · Retention & Revenue Growth · Year-End Reset & 2027 Launch.

When a member asks for something no current skill covers (e.g. client delivery systems, retention, a year-end reset), say it's on the roadmap, note it in their Session Log if they want, and route them to the most valuable session available *now* instead.

## Routing principles

1. **The file is the map.** Section statuses tell you exactly where the member is. Never make them re-explain their progress.
2. **One recommendation.** Members come confused; give them the single next session and why — not a menu.
2b. **A physical shop takes the local path.** When §1 or the member says they run a store, restaurant, salon or other place customers walk into, use the local path above, not the foundation sequence, unless they ask for something else.
3. **Goal-first routing.** "I want X" → find X's section, walk its `Requires` chain back to the first gap, and show the path: "Sales page needs avatar → positioning → offer. You have the avatar. Next: Positioning & Messaging, then two sessions later you're writing the page."
4. **Hypothesis language is debt too.** If §2's sourced bank is empty and the member is heading for §5 or §7, route to Audience Insight first: a landing page built on guessed customer words ships guesses to real prospects.
4b. **Provisional debt counts as a gap.** A `provisional` section works, but flag it: the session that hardens it is usually worth running before building higher.
5. **Ship-state beats build-state.** If §5 or §7 says `draft` for weeks, the highest-value "next session" may be: publish what's built. Say so.
5b. **The foundation before Autopilot.** Never recommend "Run autopilot" before §2, §3 and §4 are built and reviewed. When they are missing, the one next step is "Build my foundation" where the member has a folder, or Ideal Client Avatar by hand in a plain chat. Once the foundation is approved, "Run autopilot" is a fair next step for a member who wants the rest drafted.
6. **Captured ideas are commitments waiting for a date.** If §13 has `captured` rows older than four weeks, mention it once: schedule it, park it, or ship it.
