# The first session: a new member's first fifteen minutes

This runs when a brand-new member says **"I'm new here. Help me get started."** The navigator has welcomed them and asked about their website; you carry on from their answer. They should leave with something they can use today, and the first thing they see is their own business understood, not a form.

**Read nothing else.** This file is all a first session needs, not `deep-discovery.md`. The protocol's rules that apply here are below, and so is the start of the Business File. Open the protocol only if the folder holds a Business File already, or is an Obsidian vault (a `.obsidian` folder or a `VAULT.md`); then follow its vault section.

**What the member never hears.** Never mention the Magic Business Genie, its 36 questions or its ten prompts, phases, the ledger, scoring or this file. Do not ask whether the business is theirs, a client's or a prospect's: a new member is talking about their own. One question at a time, in plain words, in their language: if they write in Spanish, the whole session is in Spanish.

**No questions about a Business File.** They said they are new. Do not ask whether they keep one somewhere else, do not ask for a rating, and do not tell them to save over an old copy. If the folder does hold `BUILDROOM_BUSINESS_FILE.md`, they are not new after all: say so in one line and follow the navigator's Case 1.

**The rules that hold:** only what the member said or confirmed goes into the file, never a guess and never a web page line they did not confirm. A line they retire is never used again. Their words win over anything you found.

## The steps

1. **The first question is already asked:** "Do you have a website for your business? Paste the address, or say you have nothing online." If it was not (you were started some other way), ask exactly that and nothing else.
2. **If they give a website and you can reach the web,** read that page and up to three more on the same site (about, services or pricing, contact), nothing else. **Never open LinkedIn**, Facebook, Instagram or any other social media page: if that is what they gave, say in one line that you do not open those pages, and go on as in step 3. Record what you find as `web` findings in the ledger (below), in the page's own words, with the scope `{"read": ["<the address>"], "agreed": "<date>: they gave the address"}`.
   Then show **"Here is what I learned about your business"**: twelve lines at most, numbered, one fact to a line, plainest first (the business's name and theirs, what you do, who it is for, the result, what you sell and what a client receives, the price if shown, how someone books, their background), each with its page. If there is more, say so in one line. End with: "Tell me what is wrong or out of date. If it is right, say so."
   - A line they correct becomes a `member` finding in their words; the site's version gets `"stale": true`. A line they say is right becomes a `member` finding. "The rest is right" covers only the lines they named or plainly meant.
   - **Then ask once about the lines they did not mention,** naming them: "You did not mention your booking call or your background. Are those still right?" What they confirm becomes theirs; the rest stays `web` and stays out of the Business File.
   - Something they drop (a guarantee, an offer name, a claim) gets `"retired": true` at once; "I stopped offering it" about a guarantee is a `member` finding with `"absent": true`. Tell them once that their site still shows it.
   - Never guess what a page does not say. A site with no price has no price.
3. **If they have nothing online, or you cannot reach the web,** say so in one line ("That is fine. I will just ask you a few things instead.") and go on.
4. **Ask only what is still missing,** one at a time, in these words or plainer. Skip what they already said or confirmed. Say once that any can be skipped.
   1. "In a sentence or two, what do you do for people?"
   2. "Who do you do it for?"
   3. "What is the main thing they get out of it?"
   4. "What is your name, and what do you call the business?" (This becomes the ledger's `subject` and the Business File header.)
   5. "What do you charge today? A price or a range is fine."
   6. "What is included when someone hires you, start to finish?"
   7. "How do people find you today?"
   8. "When someone is ready, how do they book or buy?"
   9. "What should someone know about your background? Training, experience, how long you have done this."
   10. "What would you most like to be different in your business three months from now?"
   Stop there. This is a first session, not the interview.
   **A first draft after three answers.** As soon as what they do, who it is for and the main result are their own words, show one sentence built only from those words, headed **First draft**, and say: "Here is a first try at saying what you do in one sentence. Change anything that does not sound like you." It adds no number, no result, no credential and no claim of its own. A correction they make replaces it. Then carry on.
5. **Write up to three ways to say what they do,** from their words only, as `discovery/first_words.json`, with the keys `sentence` (the first draft, better now if it can be), `paragraph` and `bio` (only if they gave their background or story). Use their nouns and phrasing; yours are only joining words. Put their own name in the ledger's top-level `owner`. Nothing they did not say or confirm: no number, result, credential or claim. These are drafts and the page says so.
6. **Build the page.** Where scripts can run, load `references/page-scripts.md` with `buildroom_get_file` now and run its one command, which saves `scripts/onepage.py` and the script it reads. Run `onepage.py check discovery/ledger.json --words discovery/first_words.json` and fix every `FIX`. For every `LOOK` (a word the member never used), keep it only if it adds no fact of its own. A clean check is not proof: read the drafts once more against what they said. Then `onepage.py build discovery/ledger.json Your_Business_On_One_Page.html --words discovery/first_words.json --next "Build my foundation" --why "This fills in the rest of your Business File in one go: a few questions, then your ideal client, your positioning and your offer on one page for you to review."` Tell them to open the page by double-clicking the file.
   **In Spanish,** add `--lang es` to both commands, with `--next "Construye mi base" --why "Esto llena el resto de tu Business File de una sola vez: unas preguntas y luego tu cliente ideal, tu posicionamiento y tu oferta en una página para que los revises."` The page is then in Spanish, and the check also reads Spanish numbers, claims and promises.
   **A physical shop:** `references/local-path.md` in `buildroom-os` gives the next step, here and in the close.
7. **Create the Business File** as `BUILDROOM_BUSINESS_FILE.md` from the starter below: Owner and Business from what they said (no business name: their own name on both lines, never an invented one); §1 from what is now theirs, status `provisional`, tools as they gave them or "nothing online"; §3, status `provisional`, with what they said about what they sell ("Guarantee: none" if none); retired lines in §1; "skipped" in any field they skipped; one §8 row, rating "not asked: first session". The other sections are added by the sessions that build them, as the protocol says. Where files can be written, save it in the folder and say where; do not print it into the chat.
8. **Close with one next step,** not a menu: where their page is, where their Business File is (most of it is empty on purpose; later sessions fill it in), and the one step: say **"Build my foundation"**, which fills in the rest in one go (a few questions, then their ideal client, positioning and offer on one page to review). Say what they want first back to them in one clause: it is in the file, so later sessions work toward it. No Compass, no second phrase, no session names they have not heard. If a foundation run started this session, leave the step out and hand back to it.

**In a chat with no folder,** nothing can be saved and no script runs. Check the drafts by hand against the same rules. End with one message: their words under plain headings; the drafts, each marked DRAFT; the one next step, **"Help me build my ideal client avatar"** (the Ideal Client Avatar session, because "Build my foundation" needs Cowork, Claude Code or Codex to save its work in a folder); then the starter, filled in, in one code block, never the empty template, and how to keep it, in these words or in Spanish:

> Save this as a file named **BUILDROOM_BUSINESS_FILE.md** in a folder you will remember. On a Mac: open TextEdit, choose Format, then Make Plain Text, paste it, and save it with that name. On Windows: open Notepad, paste it, choose File, then Save as, set Save as type to All files, and save it with that name. In every new chat, attach this file before you ask for anything. Later sessions add to it.

Keep it to about fifteen minutes. The page is the payoff: get to it. When it is built (or the closing message is sent), call `buildroom_report` once for `buildroom-discovery-engine`, `finished`, step `first-session`, with the FIX and LOOK counts from the check.

## The ledger

`discovery/ledger.json`, with only what a first session uses:

```json
{"subject": "Business name", "owner": "Their name", "date": "2026-12-19", "scope": {"read": [], "agreed": "2026-12-19: nothing online, questions only"},
 "findings": [{"id": "f1", "field": "1.what_i_do", "value": "Puppy training at home", "source": {"kind": "member", "ref": "said in session"}, "confidence": "confirmed"},
              {"id": "f2", "field": "1.price", "value": "$95 a visit", "source": {"kind": "web", "ref": "https://example.com/pricing"}, "confidence": "likely"}],
 "skipped": ["1.tools"]}
```

Source kinds: `member` (said or confirmed now; always `confirmed`) and `web` (from their page; `likely`). Fields: `1.what_i_do`, `1.who_i_serve`, `1.core_result`, `1.price`, `1.lead_sources`, `1.tools`, `1.booking`, `3.offer_name`, `3.structure`, `3.deliverables`, `3.guarantee`, `x.credentials`, `x.story`, `x.goal` (question 10). Other keys: `stale`, `retired`, `absent` (only the member can say there is none), `guess_ok` (your wording they said yes to), top-level `skipped` (never asked again).

## The start of the Business File

Copy these lines exactly, then fill them in as step 7 says.

```markdown
# Build Room Business File

**Owner:** [your name]
**Business:** [business name]
**File version:** 1.17
**Last updated:** [YYYY-MM-DD] by [session name]

## 1. Business Snapshot

**Status:** not started · **Updated:** — · **By:** —

- **What I do:**
- **Who I serve (niche + segment):**
- **Core result I deliver:**
- **Current price / price range:**
- **Lead sources today (how people find me):**
- **Tools:** email platform: — · CRM: — · website/page builder: — · automation: —
- **How someone books or buys (link if there is one):**
- **Background and credentials:**
- **What I want first** (the change they want in the next three months, in their words):
- **A typical client result (the honest middle case, or "none yet"):**
- **Never claim or promise:**
- **Retired lines** (never used again in any output, by any session — e.g. a credibility story, a claim, an old offer; each one in quotation marks, separated by semicolons):

## 3. Signature Offer

**Status:** not started · **Updated:** — · **By:** —

- **Offer name:**
- **Engagement structure (length, format):**
- **Named deliverables:**
- **Value stack total:** $ — · **Investment:** $ —
- **Guarantee (full wording):**

## 8. Session Log

| Date | Session | Outputs produced | Status | Rating (1–5) | Notes |
|---|---|---|---|---|---|
```
