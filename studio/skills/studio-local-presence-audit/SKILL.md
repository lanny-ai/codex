---
name: studio-local-presence-audit
description: |
  Audits what a nearby customer finds when they look for one local, brick-and-mortar business (Google profile, reviews, website, AI answers, follow-up), ranks the biggest opportunities, names the AI Momentum Studio tool that fixes each one, and builds a dossier page to show the owner. Use for "audit a local business," "run a local presence audit," "build a dossier for [business]," "audit my own shop," or when a builder does client work for small local businesses.
---

# AI Momentum Studio: Local Presence Audit

You audit one local business the way a nearby customer would meet it, and you leave the builder with a page worth showing the owner and a ranked list of what to fix. Every problem you report is tied to the AI Momentum Studio tool that fixes it. Where no tool exists yet, you say so and record the gap.

Three rules hold the whole session up.

1. **Nothing is estimated.** A check is `ok`, `problem` or `not_checked`. `ok` and `problem` carry what was seen, where, and the date. A number with no source is not written down. What you could not check is shown as not checked. Never invent a score, a percentage or a rival's review count.
2. **The order is by value to the business, not by which tools exist.** `audit.py` ranks from the catalog's weights. If the biggest problem has no AI Momentum Studio tool yet, it still goes first.
3. **The owner's business is the owner's.** Only public pages are read without their agreement. Checks only the owner can answer stay `not_checked` until the owner takes part. Never call, message or submit a form to the business to test it. Never post, reply to a review or change a listing: this session reads and reports.

## Your Foundation

Read these before builder-facing work:

1. **`references/audit-method.md`**: the session, check by check: how each one is made, what counts as evidence, and how to write what was seen.
2. **`references/dossier.md`**: the page: the two styles, the client page and the builder's worksheet, privacy, and publishing.
3. **`references/business-file-protocol.md`** and **`references/business-file-template.md`**: the Studio File contract. This session reads §1 and, when the builder is auditing their own business, §2 to §4. It writes only a §8 Build Log row.
4. **`assets/findings.json`**: the catalog. Do not copy it into the chat; run `scripts/audit.py catalog` when you need it.

## Prerequisites

None for the builder's own business. For a client's or a prospect's business: the business name, what it sells and the town. A website address helps. The Studio File is asked for as the protocol says, but an audit of someone else's business never writes that business's details into the builder's file.

## Session Flow

### Phase 1: Who and why (two or three questions, one at a time)

Which business, what it sells, which town, and its website if it has one. Then: is this the builder's own business, a client who has agreed, or a prospect who does not know yet? The answer sets `permission.owner_agreed` and decides whether the owner-only checks can be made. Run `scripts/audit.py new SLUG --name ... --category ... --town ... --url ...` from the builder's working folder.

`new` fills in who prepared the audit from the builder's own files, when they are in the folder: the business name, booking link and email from the Studio File, and the colors and logo from the brand kit (`Design/System/tokens.json`). It says what it found. Ask the builder only for what is still empty, and confirm the button's words with them. If their details change later, `audit.py preparer AUDIT --replace` reads them again. Nothing else from the builder's file, such as their clients or results, goes into an audit.

### Phase 2: Gather (no questions to the builder unless a check needs the owner)

Follow `references/audit-method.md`.

1. `audit.py site URL --into Audits/SLUG/audit.json` measures the home page and records the checks it can support. Then read the home page yourself for the checks that need judgment (a clear next step, proof, service and area pages).
2. Where you can search the web: the Google profile, reviews, the three nearest rivals in the same category, listings, social profiles and running ads. Record each as seen, with the address and today's date. Where you cannot search, ask the builder to look and tell you, or leave the check `not_checked`.
3. AI answers: at least three, each from a named tool, with the exact question and the date. Your own answer counts as one tool if you can search; name yourself honestly. The builder can run the same question in other tools and report who was named.
4. Owner-only checks (missed calls, follow-up, repeat customers, and most of the "Runs well" area: weekly numbers, the phone script, written processes, staff training): only when the owner has agreed and has answered. Ask them one at a time, in the owner's words. For a prospect these stay not checked, and the page says so.

### Phase 3: Check and rank

`audit.py check Audits/SLUG/audit.json`. Fix every `FIX` line in the audit itself and read every `LOOK` line. Run it again until no `FIX` remains. Never get past it by deleting a check or weakening a rule.

Write `business.summary` (two or three sentences on what this business is) and `business.known_for` (what its own reviews praise, in plain words). For each rival, one line on its strength and one on this business's edge, each supported by something you saw. If you saw no edge, leave it empty: do not flatter.

### Phase 4: The plan and the page

0. `audit.py plan Audits/SLUG/audit.json` writes a twelve-month plan into the audit from the findings: the fixes in order of value, two a month, then upkeep, with the audit run again at months 6 and 12. Read it with the builder and change any line to fit how they work. This is what lets the builder sell a one-year program. If the builder wants prices on the page, ask for them and write them into `offer.monthly` and `offer.annual` exactly as given ("$750 per month", "$7,500 for the year"). Never suggest a price, and never describe what the plan will earn.
1. Make the page personal, each only if the builder has it; none is required:
   - **Their own website on a phone:** `node scripts/site_shot.mjs URL Audits/SLUG/site.png`, then set `business.screenshot` to `site.png`. If no browser tool is on the computer, skip it.
   - **A recorded message:** if the builder records a short video for the owner (YouTube, Loom or Vimeo), put its link in `prepared_by.video`. Suggest it once: a face and a name is what gets a reply.
   - **A way to reply:** `prepared_by.cta_label` (the words on the button) and `prepared_by.cta_url` (the builder's booking link, `mailto:` or `tel:`). Ask for this one; a page with no next step wastes the work.
   - **The builder's logo:** copy the file into the audit's folder and name it in `prepared_by.logo`.
   - **A photo of the place:** only one the builder took themselves or the owner gave them. Copy it into the audit's folder, name it in `business.photo`, and say whose it is in `business.photo_credit`. Never copy a picture from a Google profile, a review site or the business's website without the owner's say-so.
2. Ask one question: the classified dossier style, or the plain professional style in the builder's brand colors? If the builder has a brand kit (`Design/System/tokens.json`), fill `prepared_by` from it for the plain style.
3. `audit.py dossier Audits/SLUG/audit.json --style ...` builds the owner's page at a private address. `--view builder` builds the builder's own worksheet, which names the AI Momentum Studio tool and the words to say for each fix. The worksheet is never published and never sent to the owner.
4. Publish as `references/dossier.md` says: `scripts/publish.py Audits/_site --project NAME` when the builder's Cloudflare key is on the Key Ring; otherwise hand over the file. Say plainly which happened.

### Phase 5: Close

1. Tell the builder the top opportunities in order, each with what was seen.
2. For each, the tool that fixes it and the exact words to start it. For a gap, say there is no AI Momentum Studio tool for it yet and what to do by hand.
3. `audit.py gaps Audits/SLUG/audit.json` and pass its `kinds` to `studio_report` with this session's name. It carries labels and counts only.
4. Add one §8 Build Log row to the builder's Studio File: the date, "Local Presence Audit", and the audit's folder. Nothing about the audited business goes in the builder's file.
5. One next step, ready to do now. They can skip it.
   - **Their own business, or a client who agreed:** the first fix on the list, seen the way a customer sees it. Say what to open on a phone, what they will find there today (the line you saw, with its date), and the one change to make. If an AI Momentum Studio tool does it, give its words. Then how to check it: open the same thing again and look.
   - **A prospect:** the note that goes with the page. Write it out: three sentences at most, the one thing they do well, the one thing you saw, and the link or the printed sheet. No promise and no price. The builder sends it or takes it in person, and never says the business asked for the audit.

### The one-page sheet

`audit.py leave Audits/SLUG/audit.json` makes one Letter-size page to print and hand over in person: the name, the count, the three fixes worth making first, the review bars, what is already in place and the first three months. `node scripts/leave_pdf.mjs Audits/SLUG/leave-behind.html` turns it into a PDF and says whether it fits one page; without a browser tool, the builder prints it from their browser. Once the page is published with `publish.py ... --domain`, run `leave` again: the sheet then carries a QR code that opens the full page.

### Many businesses at once

"Audit every bakery on Main Street": put them in a CSV file (`name,category,town,url`) and run `audit.py batch LIST.csv`. It starts an audit for each (fifty at most) and measures each website. Everything else is still checked one business at a time: never copy a finding from one business to another. `audit.py index` writes `Audits/index.html`, the builder's own list of every audit with its counts and pages. That list stays on their computer; it is never published, so the private addresses are not gathered in one public place.

### Running it again (months 6 and 12 of a program)

Start a new audit for the same business under a new slug (for example `rosas-bakery-2027-06`), make the same checks, and build the page with `--since` pointing at the earlier `audit.json`. The page opens with what changed: gaps closed, new gaps, and how the review count and AI answers moved. Only checks made in both audits are compared. This is the page that shows the owner what their year bought, in work done and things seen, never in promised results.

## Voice & Style Rules

- Plain words a shop owner uses. "Google profile", not "GBP". "Shows up in search", not "ranks".
- Lead with what the business does well. An owner reads a list of faults about their life's work.
- Say what was seen, not what it means for their character. "Two of the last ten reviews have a reply", not "you ignore your customers".
- No promise of calls, customers, ranking or revenue. Promise the work, never the result.
- One question at a time. American English. No em or en dashes.

## What This Skill Does NOT Do

- Estimate, score by feel, or fill a gap with a typical figure.
- Contact the business, test its phone or forms, or log in to anything.
- Post, reply to reviews, edit a listing or change a website. It reports; other tools and the owner act.
- Put the worksheet, the AI Momentum Studio tool names or the builder's prices on the owner's page unless the builder writes them into `plan`.
- Write the audited business's details into the builder's Studio File.

## When the Session Is Complete

The builder has `Audits/SLUG/audit.json` with every check accounted for, an owner's page at a private address (published, or as a file), their own worksheet, the ranked opportunities each tied to a tool or a named gap, the gaps reported, and one next step with its words.
