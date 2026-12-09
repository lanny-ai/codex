# Build Room — Skills Library

The Build Room's weekly automations as installable Claude Code and Codex skills, unified by the **Build Room Business File** — one member-owned document that every session reads at the start and updates at the end, so each week compounds on the last automatically instead of relying on the member to keep documents open beside them.

Start with [`BUSINESS-FILE-SPEC.md`](BUSINESS-FILE-SPEC.md) for the design, rules for authoring new weekly skills, and the section registry.

## Contents

| Path | What it is |
|---|---|
| `BUSINESS-FILE-SPEC.md` | The Business File design: schema authority, statuses, versioning, authoring rules. |
| `templates/BUILDROOM_BUSINESS_FILE.md` | The blank file members start from. |
| `shared/business-file-protocol.md` | The behavioral contract every skill embeds (canonical copy). |
| `curriculum/` | Raw STEP1/STEP2 curriculum pairs authored here, before packaging. |
| `skills/` | Skill sources. Each `references/knowledge-base.md` and `references/prompt-system.md` is a byte-identical copy of the week's original STEP1/STEP2 files. |
| `build-skills.sh` | Packages every skill into an installable `.skill` (a zip). Refuses to package drafts with unresolved `TODO-REVIEW` markers. |
| `generate-skill.py` | Scaffolds a new weekly skill from a raw STEP1/STEP2 curriculum pair. |
| `rollout/` | Member-facing launch assets: Quick Start HTML, the Rent Calculator (September W1 giveaway; exports a §9 block), the Build Room OS one-pager, member README, facilitator run-of-show. |
| `build-universal-bundle.sh` | Packages `dist/BuildRoom_OS.zip`: one drag-and-drop folder for Claude Code (`.claude/skills/`) and Codex (`.codex/skills/`), with `CLAUDE.md`/`AGENTS.md`, optional global installers, the tools, and the Business File. Sources in `rollout/universal/`. |

## The skills (v1)

| Skill | Curriculum week | Writes | Requires |
|---|---|---|---|
| `buildroom-ideal-client-avatar` | Offer Clarity W1 | §2 | — |
| `buildroom-signature-offer` | Offer Clarity W2 | §3 | §2 |
| `buildroom-positioning-messaging` | Offer Clarity W3 | §4 | §2 §3 |
| `buildroom-offer-page-copy` | Offer Clarity W4 | §5 | §2 §3 §4 |
| `buildroom-funnel-map` | Automation & Funnels W1 (+ Traffic Strategy and Build it in GHL phases, 2026-10-10) | §6 (incl. traffic strategy and CRM build lines) | §1 (best with §2 §3) |
| `buildroom-lead-capture` | Automation & Funnels W3 (retrofit + application builder, 2026-10-10) | §7 (incl. application line) | §6 |
| `buildroom-os` | — (program navigator) | §1, §8 only | — |
| `buildroom-sop-creator` | Operations & SOPs W1 | §9 | §1 |
| `buildroom-hiring-kit` | Operations & SOPs W2 | §10 | §9 |
| `buildroom-training-docs` | Operations & SOPs W3 | §11 | §9 §10 |
| `buildroom-ops-dashboard` | Operations & SOPs W4 | §12 | §9 §11 |
| *(tool)* `rollout/Business_File_Viewer.html` | Anytime tool | reads the whole file, writes nothing | — |
| `buildroom-decision-machine` | Automation & Funnels W2 (rebuilt from the Apr 15/22, May 27, Aug 5 sessions) | §16 | §3 §6 |
| `buildroom-leadgen` | Lead Generation Engine (4 modules, retrofit of the Lead Gen Machine) | §14 | §1 (best §2 §3) |
| `buildroom-sales-script` | Sales Conversations (retrofit of the Sales Coach) | §15 | §3 (best §2 §4) |
| `buildroom-audience-insight` | Hardening pass (retrofit of the Audience Insight Playbook) | §2 sourced language, with provenance | §1 |
| `buildroom-offer-deep-dive` | Hardening pass (retrofit of the Million-Dollar Offer Maker) | §3 | best §3 §2 |
| `buildroom-copy-engine` | Copy tool (Kern + Halbert) | §8 only (and, on the member's confirmation, a page status in §5 or §7) | best §2 §3 |
| `buildroom-ad-studio` | Advertising (2026-10-14): brief → matrix → three concepts → copy → statics in three ratios → review → launch kit; paid generation through the shared ledger | §18, §13 rows | §2 §3 (best §4 §7) |
| `buildroom-video-director` | Video (2026-10-14): one director, four playbooks (ad, content, sales, proof), real footage first, generated B-roll through the ledger, SubMagic or burned captions, separate review, kit; the Video Engine elective folded in as volume mode | §19; §18 proof vault, §14 content, §5/§15 references, §13 rows | §1 §2 (best §3 §4 §17) |
| `buildroom-boardroom` | Elective (the founder's C-Suite Boardroom plugin, rebuilt from the Jul 1 session; five persona files byte-identical) | §13 row, §8 | — |
| `buildroom-linkedin` | LinkedIn Engine (2026-10-16): organic LinkedIn pipeline built on October 2026 research (interest-based feed, formats, comment-first daily routine, warm-signal DMs, account safety); profile, pillars, voice-first posts, carousel and banner renderer, pipeline tracker, analytics scorecard; the member acts by hand | §14 LinkedIn lines, §13 rows, §8 | §1 §2 (best §3 §4 §17) |
| `buildroom-social-engine` | Social Engine (2026-12-07): Instagram and Facebook in about 20 minutes a day, built on December 2026 research (each claim tagged by source and date); profile and bio as a landing page, 3 or 4 pillars for 90 days, today's post with branded images (`render_social.mjs`), captions, alt text and stories, Reel briefs handed to the Video Director, Facebook Page and groups mode, the reply sheet for DMs and comments, a local log and weekly scorecard, optional GoHighLevel scheduling as drafts or at approved times, in beta (`ghl_social.py`, the member's own key, previews first; reads back posts, reach and shares only); images need Claude Code or Codex, and a plain chat gets the words for Canva or the phone; the checker `social_check.py` refuses bait, promises and dashes; the member approves and publishes every post | §14 Social lines, §19 Content series, §13 rows, §8 | §1 §2 (best §3 §4 §7 §22) |
| `buildroom-proof-engine` | Proof Engine (2026-10-24): the founder's case-study loop (trigger, capture, file, deploy), the 3-question interview, permission states, proof classes A–E/H/X/R/U, honesty rules, placement rules per tool | §18 proof vault and never-say, §19 testimonials count, §13 rows, §8 | §1 (best §3) |
| `buildroom-search-answer-engine` | Search & Answer Engine (2026-10-28): found and cited in Google, Maps, YouTube and AI answers without ads, on October 2026 research (five notes, one report) and the founder's OS Cortex AEO method; Business Profile scoring (rank vs buyer items), a rated question map, the answer-page gate (two page kinds, claim ledger, typical result, scope note), the review loop under Google's policy and the FTC rule, five free listings, YouTube briefs, a monthly citation check; five scripts (map, gate, profile, citation check, publish and index), 191 tests | §21, one §14 channel row, §18 review count, §13 rows, §8 | §1 §2 (best §3 §4 §14 §18); Python 3 only, no packages, ffmpeg not needed |
| `buildroom-event-launcher` | Event Launcher (2026-10-17): live launch events (3-day bootcamp, 5-day challenge, workshop, webinar, founding-member launch) on the founder's boot camp method, partner-launch practice and October 2026 research; launch math, belief-first emails, calendar files, run-of-show, the close, a launch gate, follow-up by stage, debrief to the member's Obsidian vault | §20, §13 rows, §8 | §1 §2 §3 (best §4 §6 §16 §17) |
| `buildroom-webinar-builder` | Webinar Builder (2026-11-11): the webinar itself, on the founder's live-first method, the vault's webinar research (credited teachers' structures, never their scripts) and November 2026 research; a live 60-minute talk minute by minute with teaching blocks that close their own loops, the offer disclosed on the agenda, an honest Q&A bank, slides an older room can read (a .pptx with notes, built and inspected for type size and contrast), the moderator sheet, the registration page words, a "what's on offer" one-pager, a go-live check against `close.md` and the proof bank, rehearsal and run scorecards from Zoom's files, the diagnosis, and an honest recorded version only after a live run converts | §20 Webinar line, §13 rows, §8 | §1 §2 §3 (best §4 §17 §18 §20) |
| `buildroom-brand-kit` | Brand Kit (2026-11-21): takes in a member's existing brand (logo files, guide, colour codes, fonts, or a website) without changing it, or builds one with them (brief, three directions shown in use, wordmark drawn as vector outlines from the font file, measured palette); `brandkit.py` read / roles / fonts / check / board / lock / section; writes `Design/Brand/` (kit, logo files, brand sheet) and the shared `Design/System/tokens.json` with a `brand` block that the LinkedIn renderer, the Website Design Studio and the other design skills read; §22 |
| `buildroom-local-presence-audit` | Local Presence Audit (2026-12-02): one local business checked the way a nearby customer meets it; `audit.py` new / site / check / dossier / gaps / catalog, a catalog of 32 checks in five areas each tied to the tool that fixes it or to a named gap, a dossier page in two styles at a private address, `publish.py` for Cloudflare Pages (tested against a stand-in only). Writes `Audits/`; a §8 row only. |
| `buildroom-never-miss-a-lead` | Never Miss a Lead (2026-12-02): the replies a local business sends when it cannot pick up; `lead_kit.py` new / check / sheet / values / catalog, ten messages with limits, a setup and test page, and its own value list for `ghl_push.py --list`. Sends nothing. Writes `LeadKit/`; a §8 row only. |
| `buildroom-bring-them-back` | Bring Them Back (2026-12-02): messages to people who already bought; `comeback.py` new / check / sheet / values / catalog, nine campaigns (five always running, four seasonal), a year-at-a-glance page, and its own value list for `ghl_push.py --list`. Never sees the list, sends nothing. Writes `ComeBack/`; a §8 row only. |
| `buildroom-idea-lab` | Idea Lab (2026-12-03): finds ideas that fit the founder and tests one before it is built; `idea_lab.py` new (with `--path existing` and `--fast`) / check / sheet / checkin / park / unpark / switch / deepen / quick / kit / ready / handoff / text / catalog / selfcheck, ten scoring questions, five evidence labels, research rows with sources, six tests in order each with a printable kit, a one-page promise, interview records checked against the saved notes, a cost check, a build brief, handoff files for Build It, Signature Offer and Lead Capture, and a page that shows the ideas side by side with one next step. |
| `buildroom-website-design-studio` | Website Design Studio (2026-11-13): a look that is the member's own, on a public four-step design workflow (taste, tools, direction, dial) and November 2026 research; a taste vault of screenshots in the member's Obsidian vault with a confirmed plain-words read, three very different directions of the real landing page side by side (at most three rounds), a tweak bar of sliders and toggles on a page token contract, Kie.ai images through the shared media ledger (never a real person generated), a lock into a Design System (`tokens.json`, `tokens.css`, `slides.json`, `design-system.md`) that every skill that designs reads, and a go-live check for contrast, text size for a 50+ audience, phone fit, reference images, image rights, unsourced numbers and eight generic AI tells | §22, §18 brand kit pointer, §13 rows, §8 | §1 §2 (best §3 §4 §5/§7 §18) |
| `buildroom-book-builder` | AI Momentum Labs Book Builder (2026-11-14): the manuscript half of the AI Momentum Labs book engine as a guided skill, with the engine's proposed review process run as real steps; a fifteen-question intake answered mostly from the Business File, a sufficiency gate, an outline the member approves, chapters drafted one at a time with a book record carrying what earlier chapters established, a developmental memo whose changes are tracked in an issue register, a sample-chapter edit the member approves, a line edit, an independent developmental review, a source, fact and permission audit, simulated and real test readers kept apart with acceptance thresholds, an independent copyedit, a regression check, and a gate (dashes, missing sections, repeated passages, numbers, quotations and clients the author did not supply, permissions, banned lines, every stage done, no open P0 or P1); twelve chapters and about 62,000 words by default, any shape the member wants; manuscript only | §23, §13 rows, §8 | §1 §2 (best §3 §4 §17 §18) |
| `buildroom-speaking-engine` | Speaking Engine (2026-11-15): the member's two old speaking GPTs rebuilt as one guided skill, clients first and fees second; a seventeen-question speaking profile drafted from the Business File and confirmed by the member, one to three talks a host can book, a bio and one-page speaker sheet built from the proof bank, real stages recorded only with a source and a date seen, a vetting score with ten red flags (pay-to-speak named as such), a pitch and two follow-ups each checked by `pitch_check.py` for unsourced figures, unsupported claims, pressure and placeholders, a pipeline with bookings and a debrief after every talk, a dated plan, and a scorecard that refuses to draw a conclusion from fewer than ten pitches; the full talk is handed to the Webinar Builder; writes §24 |
| `buildroom-autopilot` | Autopilot (2026-11-19): drafts the foundation (ideal client, offer, positioning) from the Business File, the discovery ledger and the member's files, stops once for the member to review a Foundation Reveal page, then drafts the offer page, funnel, lead capture, sales script, follow-up and one lead gen module straight through, ending with a Your Build handover page. Refuses to start on a thin file without the member's own choice. Every line tagged confirmed, from files or drafted; facts are never drafted; nothing is published, sent or paid for | §2–§4 provisional (tagged); document names for §5–§7, §14–§16; §8 | `tests/autopilot` |
| `buildroom-company-blueprint` | Company Blueprint (2026-11-15): the business written down as seats, results and numbers so it depends less on the owner; three aim questions drafted from the Business File, the functions and who covers each, an accountability chart, a position contract per seat (a mission, three to seven checkable results, authority on both sides, procedures, hand-offs; vague lines are refused), one to five measures per position with exact definitions (a rate needs both halves; a baseline needs where it was read; a target needs a basis; watching-people measures are refused), a hand-off ranking from the member's own hours, a five-step read of owner dependence, and a review that will not record a person as the cause until the other causes are ruled out; renders the chart, contracts, definitions and scorecard; ties together §9 to §12; writes §25 |
| `buildroom-source-watcher` | Elective (the founder's Watcher Master generator, rebuilt from the Jun 17 session; generator skill and references byte-identical; Video-to-Vault skills included) | §1 tools, §13 row, §8 | — |
| `buildroom-obsidian` | Elective (the Obsidian + Claude Code month, rebuilt from the Jun 3/10/24 sessions and office hours) | §1 tools, §13 row, §8 | — |
| `buildroom-compass` | Anytime (the founder's Compass interview, rebuilt from the Jul 22 live test and the sessions that explain it) | §17, §13 row, §8 | — |
| `buildroom-agent-forge` | Elective (the founder's thirteen-element agent builder, rebuilt from the Jul 29 preview and bootcamp) | §13 row, §8 | — |
| `buildroom-triage` | Elective (the founder's finishing crew, 2026-10-31): one project marked finishing now, the rest parked with a revisit date | §13 statuses, §8 | §13 |
| `buildroom-finish-it` | Elective (the finishing crew): snapshot, audit, owner questions, scope cut, plan for the gap, the build crew, ship checklist | §13 row, §8 | §1 §2 (best §13) |
| `buildroom-build-it` | Elective (the finishing crew): brainstorm, Pursue Goal, planner, builder, QA, four reviewers, five-persona panel, docs, release judge | §13 row, §8 | §1 §2 (best §13) |
| `buildroom-continuity` | Elective (the Continuity System, from community member Jenn, 2026-11-04): PROJECT, STATE and DECISIONS kept current in `projects/<name>/continuity/` so any long project survives new threads and tool switches | nothing (reads §1, §13; never writes the Business File) | — |
| `buildroom-discovery-engine` | The Magic Business Genie rebuilt: research first, confirm, scripted gaps, then the ten Genie prompts; own business, client, or prospect | §1–§4 provisional, §13; client file; prospect brief | — |
| `buildroom-funnel-scorecard` | Automation & Funnels W4 (the founder's recurring funnel test, from the Sep 10/16 sessions) | §6 lines, §13 rows, §12 rows | §6 (best §16 §3) |
| `buildroom-brainstorm` | Anytime tool (with `rollout/Brainstorm_Board.html`) | §8, §13 last-brainstorm line | — |
| `buildroom-brainstorm-capture` | Anytime tool | §13 | — |

`buildroom-lead-capture` is the retrofit of the previously shipped skill: its three original references are byte-identical; the SKILL.md gained the Business File protocol and, later, the application-builder branch (`references/application-builder.md`, the Build Lab loop with the founder's Codex Prompt Library prompts 1, 2, 3, 12, 13). `buildroom-os` is the front door — it reads the file, shows progress, and routes the member to exactly one next session. `buildroom-source-watcher` (the founder's Watcher Master, generator skill byte-identical) works standalone and, when a file is present, pre-fills its interests profile from it and writes a §1 tools line, one §13 row, and §8.

## Producing a new weekly skill

```bash
python3 generate-skill.py --step1 W1_Knowledge_Base.txt --step2 W1_Prompt_System.txt \
    --name buildroom-content-system --writes 24 --writes-label "Content System" --requires 2,3
```

The generator copies both curriculum files byte-for-byte into `references/`, parses the prompt titles, knowledge-base sections, and input-template fields, and writes a `SKILL.md` draft in the house pattern with every judgment point marked `TODO-REVIEW`. Then:

1. Resolve every `TODO-REVIEW` (the frontmatter description's trigger phrases matter most — that is what makes the skill fire).
2. For a new section number, register it: add the section to `templates/BUILDROOM_BUSINESS_FILE.md`, the spec's registry, and `buildroom-os/references/roadmap.md`.
3. `bash build-skills.sh` (syncs the protocol and template into every skill) and test-drive the skill in Claude Code or Codex before shipping. Unresolved drafts are skipped with a warning, so a scaffold can never ship by accident.

This turns each remaining roadmap week into scaffold-and-review work: the writing that remains is exactly the writing that needs human judgment.

## Build

```bash
bash build-skills.sh            # syncs protocol + template into every skill; emits dist/*.skill (zips, for inspection)
bash build-universal-bundle.sh  # emits dist/BuildRoom_OS.zip (Claude Code + Codex, one folder)
```

Members unzip `BuildRoom_OS.zip` and open Claude Code or Codex in the folder; the skills load on their own and read and write the Business File in place. A member without one gets it created in their first session. Cowork is not a supported path.
