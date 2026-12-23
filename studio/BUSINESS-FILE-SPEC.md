# Studio File — Specification

**Version 1.18 · 2026-12-23** (1.17 · 2026-12-22; 1.16 · 2026-12-14; 1.15 · 2026-12-10; 1.14 · 2026-12-07; 1.13 · 2026-11-21; 1.12 · 2026-11-21; 1.11 · 2026-11-15; 1.10 · 2026-11-15; 1.9 · 2026-11-14; 1.8 · 2026-11-13; 1.7 · 2026-11-11; 1.6 · 2026-10-28; 1.5 · 2026-10-17; 1.4 · 2026-10-16; 1.3 · 2026-10-14; 1.2 · 2026-10-14; 1.1 · 2026-09-30; 1.0 · 2026-08-26)

## Why this exists

AI Momentum Studio's compounding promise ("every ZIP builds on the last") is currently enforced by builder discipline: each week's prompt system opens with a checklist — *"ICA Document from Week 1 open beside you?"* — and the builder is the integration layer. If they lose a document, skip a week, or paste a stale version, the compounding breaks silently.

The Studio File moves that discipline into the skills. It is **one markdown document per builder** that every AI Momentum Studio skill reads at session start and updates at session end. By month three, a session opens already knowing the builder's ICA, offer, positioning, price, and metrics — and asks only what is genuinely new.

## Design principles

1. **One file, builder-owned, plain markdown.** No app, no database, no lock-in. It lives with the builder's documents; they can read and edit every line.
2. **Distillation, not archive.** The file carries decisions and key verbatims (~2,500-word ceiling). Full deliverables live in their own documents, referenced by name. This keeps the file paste-able into any session forever.
3. **The schema is the curriculum's own dependency graph.** Section fields were derived directly from the April W4 input template — the week that consumes everything W1–W3 produced — plus each week's own input template. The proof of correctness: April W4 can pre-fill its entire input template from a completed file.
4. **Statuses make trust visible.** Every section carries `not started / provisional / complete` with a date and the skill that wrote it. Work built on a provisional foundation inherits the flag, so builders always know which outputs are load-bearing.
5. **Builder edits are authoritative.** Skills never overwrite hand edits silently and never write unconfirmed facts.

## The artifacts

| File | Role |
|---|---|
| `templates/STUDIO_FILE.md` | The blank file builders start from. Canonical schema. |
| `shared/business-file-protocol.md` | The behavioral contract every skill embeds (read/write/conflict/size rules). |
| `skills/*/references/business-file-{template,protocol}.md` | Per-skill embedded copies (skills are standalone installers; `build-skills.sh` syncs them from the canonical sources). |

## Section registry (v1.18)

| § | Section | Written by | Requires |
|---|---|---|---|
| 1 | Business Snapshot | any session (opportunistic) | — |
| 2 | Ideal Client Avatar | Ideal Client Avatar | — |
| 3 | Signature Offer | Signature Offer | §2 |
| 4 | Positioning & Messaging | Positioning & Messaging | §2, §3 |
| 5 | Offer Page | Offer Page Copy | §2, §3, §4 |
| 6 | Funnel & Automation | Funnel Map | §1 (better with §2, §3) |
| 7 | Lead Capture | Lead Capture | §6 |
| 9 | Operations & SOPs | SOP Creator | §1 |
| 10 | Team & Hiring | Hiring Ad + Interview Kit | §9 |
| 11 | Training & Onboarding | Team Training Doc Builder | §9, §10 |
| 12 | Weekly Ops | Weekly Ops Dashboard | §9, §11 |
| 13 | Build Plan | Brainstorm Capture (any session may append) | — |
| 14 | Lead Generation Engine | Lead Gen Machine (four modules); LinkedIn Engine (the three LinkedIn lines); Social Engine (the three Social lines); YouTube Engine (the three YouTube lines) | §1; best with §2, §3 |
| 15 | Sales Conversations | Sales Conversations | §3; best with §2, §4 |
| 16 | Follow-Up Engine | Decision Machine | §3, §6; best with §2, §7 |
| 17 | Founder Compass | Compass (anytime; redo when circumstances change) | — |
| 18 | Advertising | Ad Studio | §2, §3; best with §4, §7 |
| 19 | Video | Video Director | §1, §2; best with §3, §4, §17 |
| 20 | Launches & Events | Event Launcher (the Webinar line: Webinar Builder) | §1, §2, §3; best with §4, §6, §16, §17 |
| 21 | Search & Answer Presence | Search & Answer Engine | §1, §2; best with §3, §4, §14, §18 |
| 22 | Design System | Brand Kit · Website Design Studio | §1; best with §2, §3, §4, §5 or §7, §18 |
| 23 | Book | AI Momentum Labs Book Builder | §1, §2; best with §3, §4, §17, §18 |
| 24 | Speaking | Speaking Engine | §1, §2; best with §3, §4, §6, §17, §18, §22 |
| 25 | Company Blueprint | Company Blueprint | §1, §3; best with §9, §10, §11, §12, §17 |
| 26 | Daily Operating Rhythm | Command Day | §1; best with §3, §12, §17, §25 |
| 27 | Cash & Margins | Cash Check (cash lines); Margin Check (margin lines) | §1 |
| 8 | Build Log | every session (append-only) | — |

The **Video Director** writes §19 and, by playbook, a §18 proof vault entry (proof), the §14 content line (content) and a §5 or §15 reference (sales). The **Proof Engine** keeps the proof bank in `proof/` and writes only §18's proof-vault and never-say lines, §19's testimonial count, §13 rows and §8; every other skill reads proof from that bank with its class and permission. The **Event Launcher** writes §20 (one current launch, its results and lessons, and a line per past launch) and, when the builder keeps an Obsidian vault, a launch note there; the launch's emails, run sheet and tracker live in a `launches/` folder, never in the file. The **Webinar Builder** (v1.7) writes only §20's *Webinar* line (the talk version, format and length, the three beliefs, the last check and rehearsal, the last run's lessons, the folder); the talk, deck and scorecards live in `launches/<slug>/webinar/`. The **LinkedIn Engine** writes the three LinkedIn lines of §14 (engine, routine, last four weeks) and, when it was empty, §14's content line with LinkedIn as the platform. §1 *Retired lines* (v1.3) binds every skill: a line listed there is never used again in any output. The **Funnel Scorecard** also updates the §18 current-cycle line (winner, next brief) when it reads ad results, on the builder's confirmation. Three skills write into sections owned by other sessions, by design: **Audience Insight** writes §2's sourced language, pains, and objections (with provenance tags); **Offer Deep Dive** hardens §3; the **Copy Engine** writes only §8 and, on confirmation, a page status in §5 or §7. Each asks before replacing anything a builder or the owning session wrote. The **Website Design Studio** (v1.8) writes §22 (the taste vault, the directions tried, the locked system, imagery rules, do and don't, the files, which skills have used it) and, once §22 is complete, a pointer on §18's *Brand kit* line; the screenshots, pages and the system itself (`tokens.json`, `tokens.css`, `slides.json`, `design-system.md`) live in the builder's vault under `Design/`, never in the file. Every skill that designs (Lead Capture, Offer Page Copy, the Webinar Builder, the Ad Studio, the Video Director) reads §22 and its `tokens.json` before inventing colours or fonts. The **AI Momentum Labs Book Builder** (v1.9) writes §23 (the book's title and promise, its shape, the stage reached, the last gate, the reader round with real and simulated readers kept apart, open issues, the folder); the intake, sources, outline, manuscript, editions, issue register and reader reports live in `book/<slug>/`, never in the file. It reads §1 *Retired lines* and §18 *Never-say claims* and blocks a manuscript that uses them. The **Search & Answer Engine** writes §21, one §14 channel row for organic search, and §18's review count and rating only (shared with the Ad Studio and the Proof Engine: its status at the end of that line, the section's own status left to the session that owns it).

**Provenance rule (v1.1).** §2 carries two language banks: *Sourced language*, where every line has a `[client]` or `[web: source]` tag, and *Hypothesis language*, tagged `[hypothesis]`. Downstream skills prefer sourced lines and flag any draft that leans on hypotheses. No skill may move a line from hypothesis to sourced without a source.

`studio-os` (the program navigator) registers no section: it reads everything and writes only §1 and §8, per rule 5 below. It reads §13 to surface captured ideas that have no next step.

§13 is the one section any session may **append** to (never rewrite): when a build session surfaces an idea outside its scope, it adds a `captured` row rather than losing it. Only Brainstorm Capture edits existing rows.

Future months extend the registry by **adding sections** (e.g. §24 Content System) — never by restructuring existing ones. A skill built against v1.0 must still parse a v1.x file.

## Rules for authoring new AI Momentum Studio skills

Every new weekly skill MUST:

1. Ship `business-file-protocol.md` and `business-file-template.md` in its `references/` and follow the protocol verbatim.
2. Declare its prerequisites (by section number) in its SKILL.md and implement the two-path fallback (run prerequisite / provisional interview).
3. Map its input template onto file sections: pre-fill what exists, confirm once, ask only the gaps.
4. End by emitting the full updated file + a Build Log row with the builder's 1–5 rating.
5. Keep its writes inside its registered sections plus §1 and §8.

## Versioning

Version 1.11 also adds two fields to §4, *Market sophistication* and *Belief to move*, written by Positioning & Messaging and read by the Copy Engine and Ad Studio. Older files simply lack them; skills that read them fall back to §2's awareness stage and ask.

Version 1.12 adds four fields to §1: *How someone books or buys*, *Background and credentials*, *A typical client result* and *Never claim or promise*. Deep Discovery and Autopilot write them; every session reads *Never claim or promise* the way it reads *Retired lines*. Older files simply lack them, and a session adds a field the first time it has something to put there.

Version 1.13 adds one field to §22, *Brand kit* (whether the brand is the builder's own or was made here, the logo files, the brand sheet and the lock date), written by the **Brand Kit** session, which now shares §22 with the Website Design Studio: Brand Kit locks the logo, colours and typefaces; the Website Design Studio builds pages on them and keeps the `brand` block when it locks again. Both write the same `Design/System/tokens.json`. Older files simply lack the field.

Version 1.14 adds three lines to §14, *Social engine*, *Social routine* and *Social last 4 weeks* (Instagram and Facebook: platforms, pillars, the daily routine and the last four weeks' real numbers), written by the **Social Engine** session after the LinkedIn lines. §14 stays shared with the Lead Gen Machine and the LinkedIn Engine; each writes only its own lines. Older files simply lack them, and the Social Engine adds them the first time it has something to put there.

Version 1.15 adds §26, *Daily Operating Rhythm* (the 30-day priority and its lock, the kill list, goals, peak hours, the open window, planning times, the calendar, the automations the builder can hand work to, the routine, the last four weeks and, for builders who use Command Day in a chat with no terminal, the last seven days), written by the **Command Day** session. Day plans, the log and reviews live in `command-day/`, never in the file. Older files simply lack it; Command Day adds it the first time it has something to put there.

Version 1.16 adds three lines to §14, *YouTube engine*, *YouTube routine* and *YouTube last 4 weeks* (the channel, who it is for, the pillars, the cadence, the film and publish days and the last four weeks' real numbers; no subscriber count anywhere), written by the **YouTube Engine** session after the Social lines. §14 stays shared; each tool writes only its own lines. Older files simply lack them, and the YouTube Engine adds them the first time it has something to put there.

Version 1.17 adds §27, *Cash & Margins*, shared by **Cash Check** (the cash lines: when it was checked, the lowest day, an average week, what is set aside for others, busy and slow months, what was agreed) and **Margin Check** (the margin lines: items costed, best earners, what costs more than it brings in, the shop before and after owner pay, price decisions). Each writes only its own lines and leaves the other's as they are. Results only: no account numbers, no transactions, no supplier prices, no names of customers or staff; the working files stay in `CashCheck/` and `MarginCheck/`. Older files simply lack it, and either session adds it the first time it has something to put there.

Version 1.18 adds one line to §9, *Customer care* (where the `CustomerCare/` folder is, what may be offered without asking, who takes the hard ones, the channels, promises kept in the last 30 days), written by the **Customer Care** session. SOP Creator still owns the section, and each writes only its own lines. No customer, no message and no case ever goes in the file. Older files simply lack the line, and Customer Care adds it the first time it has something to put there.

The file carries `File version: 1.18` in its header (the spec version above). Additive changes (new sections, new fields) bump the minor version and require no migration. Skills treat unknown sections as opaque and preserve them byte-for-byte on rewrite — this is what lets a builder's file move safely between skill generations.
