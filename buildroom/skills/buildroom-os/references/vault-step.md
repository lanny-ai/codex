# The vault step

For every Build Room session, when the member's working folder is also an Obsidian vault. The short form is in `business-file-protocol.md` under "If the folder is an Obsidian vault". This file is the detail. Read it only in a vault.

The point: a member who keeps call notes, client stories, past offers and transcripts in their vault should not have to paste them in or answer questions their own notes already answer. Every session looks in the vault first, with the member's yes, and files one note when it is done.

## 1. Is this a vault?

Only where you can read files (Cowork, Claude Code, Codex). The working folder is a vault when it holds a `.obsidian` folder (Obsidian makes it when a folder is opened as a vault) or a `VAULT.md` (the Second Brain session writes it).

**No vault: stop here.** Say nothing about vaults or Obsidian, do not suggest setting one up, and run the session exactly as written. In a regular chat with no folder there is nothing to check.

With the helper: `python3 vault_notes.py detect .` prints `VAULT: no` or `VAULT: yes` with what `VAULT.md` says.

## 2. The member's rules come first

If `VAULT.md` exists, read it and follow it. It is the member's file. Never overwrite it, and never add a line to it without their yes. Three lines in it steer this step. A member can write them in their own words; these are the forms the helper reads:

```
- Sessions may read my notes: ask me each time
- Never read: Personal, Finance
- Session notes: on
```

- **Sessions may read my notes:** `ask me each time` (the default when the line is missing), `always`, or `never`.
- **Never read:** folders or files that are off limits. This wins over everything else in this file, in every session, including sessions with vault steps of their own. Never open, list the contents of, search or quote anything inside them.
- **Session notes:** `on` or `off`. When it is `off`, write no session note and do not offer one.

## 3. Look before you ask

When: after the Business File is read, before the session's own questions.

1. **List names, not contents.** Get the helper once per session: load `scripts/vault_notes.py` from `buildroom-os` with `buildroom_get_file`, save it as `buildroom-os/scripts/vault_notes.py` in the working folder (in an old local install it is already under `skills/buildroom-os/scripts/`), and run:

   `python3 buildroom-os/scripts/vault_notes.py list . --session <session name>`

   It prints up to eight notes that look useful for this session, newest and most specific first, each with its date, its size and the kind of note it looks like. By default it uses only file names, folders, and dates. It shortlists up to eight names before opening anything. Only with standing permission can it also rank that shortlist by the front matter at the top of each note (tags, type, title, date) and the heading lines, on the member's computer. It prints nothing from inside a note. It never enters a folder that `VAULT.md` puts off limits. Add `--names-only` and it opens no file at all. Add `--exclude <folder>` for anything the member names on the spot.

   No Python on this computer: do the same by hand. List file names only (never open a note to decide), in the folders the table in section 7 points to, newest first, and leave out everything section 4 leaves out.

2. **Ask once, in one message.** Show the names with one line on why each looks useful, then ask which you may read. In the member's language. In English:

   > This folder is also your Obsidian vault. Before I ask you anything, these notes look useful for [session]:
   > 1. `knowledge/meetings/2026-11-04 Discovery call.md` (call notes, November 4)
   > 2. `knowledge/sources/documents/Old sales page 2024.md` (a past sales page, from May 2024)
   >
   > So far a script on your computer has looked only at file names and dates. I have not read any of these notes. Which may I read? Say all, some by number, or none. The helper sends nothing to Build Room. Your AI app may process approved content.

   In Spanish:

   > Esta carpeta también es tu bóveda de Obsidian. Antes de hacerte preguntas, estas notas parecen útiles para [sesión]:
   > 1. `knowledge/meetings/2026-11-04 Discovery call.md` (notas de una llamada, 4 de noviembre)
   > 2. `knowledge/sources/documents/Old sales page 2024.md` (una página de ventas anterior, de mayo de 2024)
   >
   > Hasta ahora un programa en tu computadora solo ha mirado los nombres de archivo y las fechas. No he leído ninguna de estas notas. ¿Cuáles puedo leer? Di todas, algunas por número, o ninguna. El programa no envía notas a Build Room. Tu aplicación de IA puede procesar el contenido autorizado.

   If you listed the names by hand, or ran the helper with `--names-only`, say "I have looked only at file names" instead. Say what was really done.

3. **Open only what they agreed to.** A "no" or "none" is final for this session: open nothing, do not ask again, and carry on as written. Never open off-limits or private files.

4. **The standing choice.** After the member's first yes, offer it once: "Want me to do this without asking each time? I would add this line to your `VAULT.md`: `- Sessions may read my notes: always`. Tell me any folder to leave out and I will add `- Never read: [folder]` beside it. You can change either line whenever you like." Add the lines only on their yes, at the end of `VAULT.md` under a heading `## Build Room sessions`, changing nothing else in the file. If there is no `VAULT.md` (a vault the member made themselves), create one holding only that heading and those lines, on their yes. When the member says it in their own words first ("always read my vault, except Personal"), show them the exact lines and add them on their yes.

   With `always` in `VAULT.md`: do not ask. Run the list, read what it lists, and tell the member in one line which notes you read ("I read three of your notes first: the November 4 discovery call, your testimonials note and your 2024 sales page.").

5. **Use what you read to ask less.** Put what the notes answer into the session's "Here's what I'm working from" summary, each line tagged with its note, and ask only what is still open.

## 4. Limits

- **Eight notes at most in one session.** Enough for a session to stop re-asking what is written down, small enough that the member can read the list in one glance and the session still has room to work. The list never grows past eight; if the member wants a different note read, they name it and it takes the place of one on the list. An Autopilot run gets one list of up to twenty for the whole run (section 6).
- **Notes only.** `.md`, `.markdown` and `.txt`. Never an image, a PDF, a recording or any other binary for this step.
- **Never offered:** anything off limits in `VAULT.md`; a file whose name looks like passwords, keys, tax, bank, medical or personal records; hidden folders; `backups/`, `discovery/`, `autopilot/`, `templates/`, the toolkit's own folders; `External/` (what watchers brought in, not the member's own word until they promote it); notes that earlier sessions filed (`type: session`); the Business File itself, which is read as the protocol says.
- **A large note** (a long transcript): read the part the session needs, not all of it.

## 5. What a note is worth

- **A note is a source, not the member's word.** Anything taken from a note is tagged `[file: path]`, the same tag Deep Discovery uses for the member's own files. It goes into the Business File only after the member confirms it in this session, as rule 4 of the contract says. Until then it lives in the summary and the session's drafts, tagged.
- **Now beats then.** What the member says in this session outranks every note. When a note and the Business File disagree, show both and ask which is current. Never choose.
- **Old notes.** The helper marks a note `old` when it is dated more than twelve months ago or sits in an archive or "Old" folder. Say its date when you use it ("your sales page from May 2024 says $1,500. Is that still the price?"). Never rely on an old note for a price, a guarantee, an offer name or how the work runs without asking.
- **A client's words are not proof yet.** A quote, a result or a story found in a note informs the work: the member's language, their objections, what to ask about. It is not publishable. Nothing a client said goes into a page, an ad, an email or a post until the Proof Engine session has recorded permission for it in the proof bank (§18). Finding it in a note changes nothing about that. Words from a private call or message are "not for public quoting" unless the files show the person agreed.
- **Retired lines stay retired**, wherever they turn up.

## 6. Sessions with vault steps of their own, and Autopilot

Where a session has its own vault instructions, those are the vault read for that session. Do not run section 3 as well, and never ask twice.

- **Discovery Engine:** its inventory and scope agreement (`discover.py inventory`) are the vault read. Pass the `Never read` folders to `--exclude`.
- **Book Builder:** list names only before approval, then scan only approved paths with --approved. Never enter an excluded folder.
- **Event Launcher:** its read of past launch notes and its own write-back to `launches/`.
- **Website Design Studio:** its `Design/` folder and taste vault.
- **Second Brain and Source Watcher:** they build and feed the vault. Nothing to look up first.
- **Navigator:** reads the Business File only.

Those sessions still file the one session note in section 8, except where their own write-back already is that note (the Event Launcher's launch note).

**Autopilot** runs several sessions without the member. The look happens once, at the start of the run, under one yes, and is recorded in the run; later steps reuse it and never ask.
- In a foundation run the Discovery Engine session is the first step, and its scope agreement is the one yes. Record it: `autopilot.py vault --dir autopilot --words "<what they said>" --scope discovery`.
- In "Run autopilot" (the rest), after the plan is made and before the first step: `vault_notes.py list . --session autopilot` (one list, twenty notes at most), ask the one question in section 3, then record the answer: `autopilot.py vault --dir autopilot --words "<what they said>" --read "<note>" "<note>"`. A no is recorded with no `--read`.
- From then on `autopilot.py next` prints the notes with every step. Each step reads only those. A run with no vault records nothing and prints nothing about one.
- At the end, one session note for the whole run, not one per step.

## 7. What each session looks for

From each session's own inputs. The helper holds the same table (`vault_notes.py topics`).

| Session | Notes worth looking for | How |
|---|---|---|
| `ad-studio` | past ads and what ran; testimonials, client wins and results; past offers, proposals and pricing; client notes, intake forms and client stories | shared step |
| `agent-forge` | processes, checklists and how you do things; ideas, brainstorms and project notes | shared step |
| `audience-insight` | call notes and transcripts; client notes, intake forms and client stories; objections and lost deals; FAQs and the questions people ask | shared step |
| `autopilot` | client notes, intake forms and client stories; call notes and transcripts; past offers, proposals and pricing; positioning, competitors and messaging; testimonials, client wins and results; objections and lost deals; past sales pages and page copy; emails and sequences you have sent; outreach messages, referral asks and partner notes; FAQs and the questions people ask | shared step |
| `boardroom` | decisions, plans and goals; funnel numbers, metrics and reports; past offers, proposals and pricing | shared step |
| `book-builder` | frameworks, chapters and long-form writing; your own stories, talks and writing; talks, podcasts and speaking; testimonials, client wins and results | own steps: its own source scan (book_plan.py source scan), with the member choosing each note |
| `brainstorm` | ideas, brainstorms and project notes; decisions, plans and goals | shared step |
| `brainstorm-capture` | ideas, brainstorms and project notes; call notes and transcripts; decisions, plans and goals | shared step |
| `brand-kit` | brand guides, colors and fonts; positioning, competitors and messaging | shared step |
| `brian-tracy` | tasks, open loops and weekly reviews; decisions, plans and goals | shared step |
| `bring-them-back` | services, hours, seasons and customer notes; emails and sequences you have sent; past offers, proposals and pricing | shared step |
| `build-it` | ideas, brainstorms and project notes; processes, checklists and how you do things | shared step |
| `cash-check` | funnel numbers, metrics and reports; services, hours, seasons and customer notes | shared step |
| `command-day` | tasks, open loops and weekly reviews; decisions, plans and goals | shared step |
| `company-blueprint` | processes, checklists and how you do things; roles, hiring and training notes; funnel numbers, metrics and reports | shared step |
| `compass` | values, vision and what matters to you; your own stories, talks and writing; decisions, plans and goals | shared step |
| `continuity` | ideas, brainstorms and project notes; decisions, plans and goals | shared step |
| `copy-engine` | your own stories, talks and writing; emails and sequences you have sent; testimonials, client wins and results; past sales pages and page copy | shared step |
| `customer-care` | FAQs and the questions people ask; processes, checklists and how you do things; services, hours, seasons and customer notes; emails and sequences you have sent; past offers, proposals and pricing | own steps: its Truth Report asks once, by name, what it may read |
| `decision-machine` | emails and sequences you have sent; objections and lost deals; FAQs and the questions people ask; testimonials, client wins and results | shared step |
| `discovery-engine` | past offers, proposals and pricing; client notes, intake forms and client stories; testimonials, client wins and results; your own stories, talks and writing; call notes and transcripts; positioning, competitors and messaging | own steps: its own inventory and scope agreement (discover.py inventory) |
| `event-launcher` | past events, webinars and launches; testimonials, client wins and results; emails and sequences you have sent; funnel numbers, metrics and reports | own steps: its own read of past launch notes (launch_tracker.py obsidian-read) and its own write-back |
| `finish-it` | ideas, brainstorms and project notes; decisions, plans and goals | shared step |
| `funnel-map` | funnel numbers, metrics and reports; emails and sequences you have sent; past sales pages and page copy; past offers, proposals and pricing | shared step |
| `funnel-scorecard` | funnel numbers, metrics and reports; past ads and what ran; past events, webinars and launches | shared step |
| `harv-eker` | funnel numbers, metrics and reports; decisions, plans and goals; values, vision and what matters to you | shared step |
| `hiring-kit` | roles, hiring and training notes; processes, checklists and how you do things | shared step |
| `idea-lab` | ideas, brainstorms and project notes; client notes, intake forms and client stories; call notes and transcripts | shared step |
| `ideal-client-avatar` | call notes and transcripts; client notes, intake forms and client stories; objections and lost deals; testimonials, client wins and results | shared step |
| `jack-canfield` | decisions, plans and goals; values, vision and what matters to you | shared step |
| `lead-capture` | past sales pages and page copy; FAQs and the questions people ask; client notes, intake forms and client stories; emails and sequences you have sent | shared step |
| `leadgen` | outreach messages, referral asks and partner notes; client notes, intake forms and client stories; testimonials, client wins and results; posts, content ideas and drafts | shared step |
| `linkedin` | posts, content ideas and drafts; your own stories, talks and writing; testimonials, client wins and results; client notes, intake forms and client stories | shared step |
| `local-presence-audit` | reviews, search questions and listings; services, hours, seasons and customer notes | shared step |
| `margin-check` | funnel numbers, metrics and reports; past offers, proposals and pricing; services, hours, seasons and customer notes | shared step |
| `never-miss-a-lead` | FAQs and the questions people ask; services, hours, seasons and customer notes; processes, checklists and how you do things | shared step |
| `obsidian` | processes, checklists and how you do things; your own stories, talks and writing; call notes and transcripts | own steps: the set-up itself: the first fill, one source at a time, through the quality gate |
| `offer-deep-dive` | past offers, proposals and pricing; objections and lost deals; testimonials, client wins and results; call notes and transcripts | shared step |
| `offer-page-copy` | testimonials, client wins and results; client notes, intake forms and client stories; FAQs and the questions people ask; past sales pages and page copy; past offers, proposals and pricing | shared step |
| `ops-dashboard` | funnel numbers, metrics and reports; processes, checklists and how you do things; decisions, plans and goals | shared step |
| `os` | nothing | no look: the navigator reads the Business File only and names the next session |
| `positioning-messaging` | positioning, competitors and messaging; client notes, intake forms and client stories; call notes and transcripts; past offers, proposals and pricing | shared step |
| `proof-engine` | testimonials, client wins and results; client notes, intake forms and client stories; call notes and transcripts | shared step |
| `sales-script` | call notes and transcripts; objections and lost deals; past offers, proposals and pricing; testimonials, client wins and results | shared step |
| `search-answer-engine` | FAQs and the questions people ask; reviews, search questions and listings; call notes and transcripts; testimonials, client wins and results | shared step |
| `signature-offer` | past offers, proposals and pricing; client notes, intake forms and client stories; testimonials, client wins and results; call notes and transcripts | shared step |
| `social-engine` | posts, content ideas and drafts; your own stories, talks and writing; testimonials, client wins and results; client notes, intake forms and client stories | shared step |
| `sop-creator` | processes, checklists and how you do things; roles, hiring and training notes; call notes and transcripts | shared step |
| `source-watcher` | decisions, plans and goals; ideas, brainstorms and project notes | own steps: it writes outside material to External/ only and reads none of the member's notes |
| `speaking-engine` | talks, podcasts and speaking; your own stories, talks and writing; testimonials, client wins and results; past events, webinars and launches | shared step |
| `training-docs` | processes, checklists and how you do things; roles, hiring and training notes | shared step |
| `triage` | ideas, brainstorms and project notes; decisions, plans and goals | shared step |
| `video-director` | video scripts and footage notes; testimonials, client wins and results; your own stories, talks and writing; posts, content ideas and drafts | shared step |
| `webinar-builder` | past events, webinars and launches; talks, podcasts and speaking; objections and lost deals; testimonials, client wins and results; FAQs and the questions people ask | shared step |
| `website-design-studio` | brand guides, colors and fonts; past sales pages and page copy; testimonials, client wins and results | own steps: its own Design/ folder and taste vault |
| `year-plan` | decisions, plans and goals; values, vision and what matters to you; tasks, open loops and weekly reviews | shared step |
| `youtube-engine` | video scripts and footage notes; FAQs and the questions people ask; posts, content ideas and drafts; call notes and transcripts | shared step |

## 8. File what you made

When the session finishes in a vault, after its normal outputs and the Business File update, file one short note in `memory/` (where the vault keeps its session logs).

- `VAULT.md` says `Session notes: on`: write it and say so in one line.
- `Session notes: off`: write nothing and do not offer.
- No such line: offer once ("Want a short note of this session filed in your vault, in `memory/`, with links to what we made? I can do that after every session."). On a yes, write the note and offer to add `- Session notes: on` to `VAULT.md`. On a no, offer to add `- Session notes: off` so they are not asked again. Either line only on their yes.

`python3 buildroom-os/scripts/vault_notes.py note . --session <session name> --summary "<one line: what was made>" --made <file> <file> --drew-on <note> <note> --sections "§5" "§8"`

It writes `memory/YYYY-MM-DD-<session>.md` with the vault's light front matter (`title`, `type: session`, `date`, `source`, `tags`), what was made as Obsidian links (`[[launches/plan]]` for a note, `[[Offer_Page.html]]` for any other file), the notes the session drew on, and the Business File sections it updated. It links only files that exist in the vault, never writes over a file, and changes no other note. By hand, write the same note in the same place.

Rules for the note:
- One note per finished session. A session the member stopped part-way gets a note only if they ask.
- Short: what was made and where it is. Never paste a deliverable, a client's words or a key into it.
- Never rewrite, rename or move the member's own notes to link them. Links go one way, from the session note.
- Never create a second Business File, and never copy the Business File into the note.

## 9. What never leaves the computer

The vault, like the Business File, stays on the member's computer. Nothing in this step is sent anywhere: the helper has no network code, and no note, note name, folder name or count of notes is ever sent to the connector. `buildroom_report` carries the session name, how it ended and its check counts, as before, and nothing about the vault.
