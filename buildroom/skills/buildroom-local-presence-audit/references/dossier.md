# Local Presence Audit: the page

`audit.py dossier AUDIT` turns a checked audit into one HTML page. It refuses while `audit.py check` still has a `FIX`.

## Two styles

- **`--style classified`** (default): the dark "dossier" look, with a confidential header and a stamp. It is theater, and it works when the member is opening a conversation: it makes an owner feel researched. The content is the same.
- **`--style plain`**: a clean report in the member's colors. Fill `prepared_by.accent`, `.ink` and `.paper` with six-digit color codes from the member's brand kit (`Design/System/tokens.json`); anything left empty uses a neutral default. Choose this for an owner who would find the spy look silly, and for regulated trades.

Ask the member which they want. Do not choose for them.

## Two views

- **`--view client`** (default) is for the owner. It has the four area scores, the business profile, the biggest opportunities with what was seen and why each matters, the rivals, the AI answers, every check, and the member's plan if they wrote one. It never names a Build Room tool.
- **`--view member`** is the member's worksheet, saved beside the audit as `worksheet.html`. Each opportunity adds "Fix it with: say ..." and the tool, or "No Build Room tool yet" for a gap. It is never published and never sent to the owner. `publish.py` refuses a folder that contains one.

## What is on the owner's page, and what is not

Everything on it was seen and dated, or is marked not checked. The footer says so. The `plan` section is the member's own words about what they would do: write it with them, keep it to the work (not results), and leave prices out unless the member asks for them.

## Privacy

A page about a real business is not for the public.

- Each audit gets a private address: a random string in `audit.json`, used as the folder name under `Audits/_site/`.
- Every page asks search engines not to list it, and the site folder carries a `_headers` file and a `robots.txt` that say the same.
- Anyone who has the link can open the page. Tell the member this in those words. It is private by being unguessable, not by a password.
- To take a page down, delete its folder from `Audits/_site/` and publish again.

## Publishing

1. With the member's Cloudflare key on the Key Ring (`key_ring.py add cloudflare`, see `references/key-ring.md` in `buildroom-os`) and a Cloudflare Pages project kept for audits: `publish.py Audits/_site --project NAME`. Run it with `--dry-run` first and tell the member which pages would go up.
2. Each upload replaces that project's pages with the folder, so use a project that serves nothing else. All audits live in the one `_site` folder for that reason.
3. The page's address is the project's address (or the member's own domain, if one is connected to the project) followed by the audit's private path.
4. Without a key, or without Node.js on the computer, say so in one sentence and hand over the file. The page is one self-contained HTML file and can be emailed or opened from a folder.

`publish.py` runs Cloudflare's own command-line tool. It has been tested against a stand-in, not against a real Cloudflare account: the first time a member publishes, open the page and confirm it before the link is sent to anyone.
