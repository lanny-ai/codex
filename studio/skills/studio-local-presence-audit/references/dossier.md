# Local Presence Audit: the page

`audit.py dossier AUDIT` turns a checked audit into one HTML page. It refuses while `audit.py check` still has a `FIX`.

## Two styles

Both wear the builder's own brand and neither names AI Momentum Studio: `prepared_by.accent`, `.ink`, `.paper` and the logos, plus the typefaces when their brand kit (`Design/System/tokens.json`) is in the folder.

- **`--style classified`** (default): the builder's brand after dark, titled a dossier and marked "Eyes only". It is theater, and it works when the builder is opening a conversation: it makes an owner feel researched. The content is the same.
- **`--style plain`**: the same page in daylight, on the builder's own background. Anything left empty uses a neutral default. Choose this for an owner who would find the spy look silly, and for regulated trades.

Ask the builder which they want. Do not choose for them.

## Two views

- **`--view client`** (default) is for the owner. From the top: the business's name with what is working and what is worth fixing; the street, five shops for the five questions a nearby customer asks, with one window for every check; the numbers a customer sees first; what is working (strengths come first, because an owner is reading about their life's work), beside their own website on a phone; the four fixes worth making first, each with what was seen and its impact; review counts side by side with nearby rivals; the question put to the AI tools and who each one named; every check, folded away by area; and the twelve-month plan. It never names an AI Momentum Studio tool.
- **The headline starts with the business's own name,** then what is right, then what is wrong. People look for their own name first.
- **The twelve-month plan** runs along one line, month by month, from `audit.py plan`, each with what will be done that month. Under it, if the builder gave them, two prices: month by month, and the full year. The prices are the builder's own words; the tool never works out a discount or a saving.
- For the bars, record the business's own `business.rating` and `business.reviews` with `rating_source` and `rating_on`, and each rival's figures the same way. A rival with no review count gets no bar: nothing is drawn from a guess.
- Every picture is drawn from the counts in the audit. In the street a lit window is a check in place, a broken red one needs work, and a dark one was not checked. It is a count, not a score, and must never be described as one.
- **`--view builder`** is the builder's worksheet, saved beside the audit as `worksheet.html`. Each opportunity adds "Fix it with: say ..." and the tool, or "No AI Momentum Studio tool yet" for a gap. It is never published and never sent to the owner. `publish.py` refuses a folder that contains one.

## Making it personal

All optional. The page is complete without any of them, and `audit.py check` refuses one that is malformed.

| Field | What it adds |
|---|---|
| `business.screenshot` | The business's own home page inside a phone frame, beside the numbers that were seen. Take it with `site_shot.mjs`; the file sits in the audit's folder. |
| `prepared_by.video` | A recorded message near the top, embedded from YouTube, Loom or Vimeo. Only those three are embedded. |
| `prepared_by.cta_label`, `prepared_by.cta_url` | One button at the end. The address starts with `https://`, `mailto:` or `tel:`. |
| `prepared_by.logo`, `prepared_by.logo_dark` | The builder's logo, at the top and the foot: the dark-background version is used on the classified style. Filled in from the brand kit by `new` and `preparer`, which copy the files into the audit's folder. |
| `prepared_by.name`, `.contact`, `.accent`, `.ink`, `.paper` | Filled in from the builder's Studio File and brand kit when those are in the working folder. Anything the builder typed by hand is kept. |
| `business.photo`, `business.photo_credit` | A wide photo of the place above the name. The credit is required: a photo the builder took, or one the owner supplied. A picture lifted from a Google profile, a review site or the business's own website is somebody else's work; do not use one without the owner's say-so. |
| `published_url` | The page's full address once it is live. `publish.py --domain` fills it in. With it, a printed copy of the page and the one-page sheet carry a QR code back to the live page. |

Pictures are stored inside the page itself, so it is still one file that can be emailed. A link to the page previews with the business's name when it is texted or pasted into a chat.

## The one-page sheet

`audit.py leave AUDIT` writes `leave-behind.html` beside the audit: one Letter page in the builder's brand, with the same street, made to be printed and left on a counter. It never goes in the published folder. `leave_pdf.mjs` makes the PDF and reports `fits_one_page`; if it says false, shorten what was seen on the first three fixes. The QR code is drawn by `qr.py` on the builder's computer: no outside service sees the address.

## Many at once, and the builder's own list

`audit.py batch LIST.csv` starts up to fifty audits and measures their websites. `audit.py index` writes `Audits/index.html` for the builder: every audit, most gaps first, with links to its page and sheet. It is deliberately outside `_site`. A public index would gather every private address in one place, so there is none.

## What changed since last time

`audit.py dossier NEW.json --since OLD.json` puts the gaps closed in the headline and adds a section below the street: gaps closed, new gaps, and the review count and AI answers then and now. It compares only checks made in both audits, and refuses two audits whose business names differ. Use it for the re-audits the twelve-month plan sets at months 6 and 12.

## What is on the owner's page, and what is not

Everything on it was seen and dated, or is marked not checked. The footer says so. The plan is work that will be done, month by month, never a result. Leave prices out unless the builder asks for them.

## Privacy

A page about a real business is not for the public.

- Each audit gets a private address: a random string in `audit.json`, used as the folder name under `Audits/_site/`.
- Every page asks search engines not to list it, and the site folder carries a `_headers` file and a `robots.txt` that say the same.
- Anyone who has the link can open the page. Tell the builder this in those words. It is private by being unguessable, not by a password.
- To take a page down, delete its folder from `Audits/_site/` and publish again.

## Publishing

1. With the builder's Cloudflare key on the Key Ring (`key_ring.py add cloudflare`, see `references/key-ring.md` in `studio-os`) and a Cloudflare Pages project kept for audits: `publish.py Audits/_site --project NAME`. Run it with `--dry-run` first and tell the builder which pages would go up.
2. Each upload replaces that project's pages with the folder, so use a project that serves nothing else. All audits live in the one `_site` folder for that reason.
3. The page's address is the project's address (or the builder's own domain, if one is connected to the project) followed by the audit's private path.
4. Without a key, or without Node.js on the computer, say so in one sentence and hand over the file. The page is one self-contained HTML file and can be emailed or opened from a folder.

`publish.py` runs Cloudflare's own command-line tool. It has been tested against a stand-in, not against a real Cloudflare account: the first time a builder publishes, open the page and confirm it before the link is sent to anyone.
