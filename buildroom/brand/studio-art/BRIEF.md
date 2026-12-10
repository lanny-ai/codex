# Art for the AI Momentum Studio plans page

Three AI-generated illustrations for `buildroom/brand/studio-overlay/buildroom/connector/plans.html`.
This brief is written for a Claude session running on the owner's Mac, where the Kie.ai key lives.

## Rules
- Never print, echo, log or commit an API key. Read it into the process environment only.
- Change nothing outside this folder (`buildroom/brand/studio-art/`). Do not merge anything.
- No model identifiers in commit messages. No names or email addresses in the repo.
- Leave the working tree clean. Delete any `__pycache__` folders you create.

## 1. Find the key
Look for `KIE_API_KEY` on this Mac without printing its value: `.env` files under the home folder
(search file contents for the name, list paths only), `~/.zshrc`, `~/.zprofile`, and the macOS Keychain.
If there is none, stop and say so. Do not ask anyone to paste a key into chat.

## 2. Generate
Kie.ai, base `https://api.kie.ai`, `Authorization: Bearer`. `buildroom/shared/media/gen.py` has notes on the API;
use it or call the API directly. Use a current high-quality still-image model. At most about 3 tries per image.

Every image: illustrative art only. No text, letters, numbers, logos or interface text. No fake product screenshots.
No faces, no people shown as customers. Nothing that implies a result (no rising charts, no money).
One palette, so the three read as a set: deep navy (#0b1020), gold to orange (#ffe7a3, #ffb547, #f97316), a little cyan (#4fe3ff).

1. `hero.jpg` (16:9, 1600x900): one glowing line of light enters from the left and fans out into many small, tidy,
   finished building blocks or pages on the right. Dark navy, gold and orange light. Keep the left third calm and dark.
2. `file.jpg` (3:2, 1200x800): one luminous document at the center, fine threads of light running out to a ring of
   smaller pages around it. A light version is fine (soft off-white #f5f6fa with navy and gold).
3. `desk.jpg` (3:2, 1200x800): a calm desk from above or behind: an open laptop with an abstract glowing screen
   (nothing readable), a notebook, a coffee cup, warm gold light on navy shadows. No person, or only hands.

## 3. Save and push
- Look at each result and reject any with text, faces or a broken look.
- Convert to JPEG, quality about 80, at the sizes above, each under 200 KB (`sips` works).
- Save the three files in this folder. Add `README.md` here with the model used, the exact prompt for each image,
  the date, and a line saying these are AI-generated illustrations with no real people or product screenshots.
- Commit only this folder on the branch `claude/studio-sales-page` and push. No force-push.
