# Today's post

One post per run, for Instagram or for a Facebook Page, in the builder's own words, delivered as one page the builder opens on their own computer. The skill drafts, renders, checks and builds the page; the builder edits and posts by hand (`account-safety.md`). Everything on the page is labeled "Draft, edit before posting".

Platform facts carry their source type and date (`platform-principles.md` explains the tags). Last checked December 2026. Everything untagged is AI Momentum Studio practice.

## 1. The run, in order

1. **Pick the topic.** From the calendar (`social/calendar.md`) and the pillar it names, or the builder's choice today. One topic per post, said in the buyer's words, for the target awareness stage the calendar names (`content-system.md` §12; no calendar: unaware or problem-aware unless this is an offer post). Check `social_log.py next-kind` for value or offer, and `keyword-ok` before any keyword post. Read `social_log.py winners` first: start from the pillar, format or kind of hook that worked, with new material from the story bank.
2. **Find what it is built on.** A story, photo, opinion or permitted client win from `story-bank.md`, or a two-minute capture now (one prompt from `content-system.md` §2). Nothing invented. This goes in `based_on`.
3. **Three hooks** (`content-system.md` §4): a question, a plain bold claim, a story start, each leading with what the target stage needs (a cold reader's situation or problem, a warmer reader's proof or next step). The builder chooses one.
4. **The draft through Kern** (`kern-framework.md`): the caption's first line restates the chosen hook; one idea; plain words; one next step (save, send, or DM a question). Caption rules in `content-system.md` §5.
5. **Slides or the card.** Write the render spec (`social/specs/<id>.json`) from the brand kit and run `render_social.mjs`. Slide 2 has its own headline. Each slide gets alt text in the spec and in the post file. Instagram slides and cards are 3:4 (1080x1440) by default; for a builder who schedules through GoHighLevel they are 4:5 (`"ratio": "4:5"`, 1080x1350), because GoHighLevel takes Instagram images only from 1.91:1 to 4:5 and refuses 3:4.
6. **Story frames** for the same day: a teaser, a question, and a link sticker to the opt-in when the builder has one. Rendered at 1080x1920; for a builder who schedules through GoHighLevel, as JPEG (`"format": "jpg"` in the story spec), since Social Planner takes Instagram stories as JPEG only and without a caption.
7. **The shareability line:** who would they send this to, and why. If nobody comes to mind, the post is not ready.
8. **Check:** `social_check.py post social/posts/<id>.json --log social/log.json`. Fix every FIX line. Then resolve every `promise` LOOK with the builder before the post is approved: reword the line, or say in one sentence why it is not a promise. Read the other LOOK lines with them too.
9. **The page:** `social_today.py build social/posts/<id>.json social/Today-<id>.html --log social/log.json` (one dated page per post, so building the next day's page never replaces this one). Tell the builder to open it by double-clicking the file.
10. **After posting:** the builder says "I posted it" and pastes the link; Log mode records it.

A Facebook post follows `facebook-and-groups.md`: a plainer caption, no comment-keyword ask, and the link in the first comment when the post needs one.

### No pictures on this computer

When the renderer cannot run (no Node or no Playwright, or the builder cannot install them) or there is no image maker, the post and its page still work. Leave out `image` in the post file's slides and story frames, keep each one's `headline` or `text` and `alt`, and build the page with `--no-images`: `social_today.py build social/posts/<id>.json social/Today-<id>.html --log social/log.json --no-images`. The page shows each slide's words and alt text where the picture would be, with one LOOK at the top, and the checklist starts with making the pictures. The builder makes each slide in Canva or in the phone's Instagram editor from those words. Say this plainly; never ask a builder to install anything they are unsure about.

### Chat only (no files, no scripts)

In a chat with no access to the builder's computer, nothing here runs. Write the post in the chat instead: the three hooks, the caption, each slide's words and alt text, the story frame words, and the shareability line, labeled "draft, edit before posting". Check it yourself against `content-system.md` §10 (the post gate) and `account-safety.md`, rule by rule, and say which rules you checked: the scripts' checks did not run. The builder makes the pictures in Canva or on the phone from the slide words.

## 2. The post file

One file per post: `social/posts/<YYYY-MM-DD>-<ig|fb>.json`. Image paths are relative to the `social/` folder, like `renders/2026-12-08-ig_01.png`, with forward slashes; the page looks there first, then beside the post file. Every image must be inside the `social/` folder: a path that leaves it (`../`, or one that starts at the top of the disk) is refused.

```json
{"id": "2026-12-08-ig", "date": "2026-12-08", "platform": "instagram",
 "kind": "value", "format": "carousel", "pillar": "Job hunting after 50",
 "topic": "Why good résumés get no replies", "angle": "The first line does the sorting",
 "based_on": "My own story of rewriting my résumé in 2019 after 30 years in one job",
 "hooks": ["a question", "a plain bold claim", "a story start"], "hook_chosen": 1,
 "caption": "first line restates the hook ... #tag1 #tag2",
 "first_comment": "",
 "share_check": "A friend who is job hunting after 50, because ...",
 "slides": [{"image": "renders/2026-12-08-ig_01.png", "headline": "...", "alt": "..."}],
 "stories": [{"image": "renders/2026-12-08-story_01.png", "alt": "..."}],
 "images": [{"image": "renders/2026-12-08-card.png", "alt": "...", "ai": false}],
 "keyword": null,
 "proof": [{"story": "P-003", "scope": ["social"]}],
 "ai_image": false, "ai_label": false,
 "reel": null}
```

- `platform`: instagram or facebook. `kind`: value or offer. `format`: carousel, card, reel, story or text (text is for Facebook only).
- `stage` (optional): the target awareness stage, one of `unaware`, `problem-aware`, `solution-aware`, `product-aware`, `most-aware` (`content-system.md` §12). Leave it out when unsure; the checker gives a LOOK only when an `unaware` post is an offer post or asks for a comment keyword.
- `keyword`: null, or on Instagram only the full setup from `content-system.md` §8: `{"word", "resource", "from": "lead-capture" or "builder", "first_dm", "resource_dm", "comment_replies": [...]}`. Never on Facebook.
- `proof`: only Proof Engine stories with `social` scope.
- `reel`: null, or the brief in `reels-brief.md`.

## 3. The page (`social_today.py`)

`social_today.py check POST.json [--log social/log.json]` says whether the page can be built. `social_today.py build POST.json social/Today-<id>.html [--log ...]` builds it.

It refuses, with the FIX line and no file written, when:
- the checker refuses the post (any FIX from `social_check.py`);
- an image is a web address instead of a file on the builder's computer, is outside the `social/` folder, is not a .png, .jpg, .webp or .gif, or is not there yet (render it first);
- the renderer marked an image FAILED or did not pass it, or its `<id>.report.json` beside the images cannot be read.

A bad output path (a folder, or a place that cannot be written) gets one plain message and exit 2, and leaves no half-written file.

LOOK lines do not stop the page. They go in a box at the very top, in plain words for the builder, every possible promise first, with the words each one is about, so the assistant and the builder resolve them before posting. The renderer's notes appear there too. Notes meant only for the assistant (such as adding `--log`) are printed in the command's output, not on the page.

What the page shows, top to bottom:
1. "Draft, edit before posting" (once, here only), the platform, the date and the topic.
2. The lines to resolve before posting (when there are any).
3. "What to do today": a few numbered steps with links down the page (the words, the phone steps, the checklist).
4. "Send these words to your phone": every text the builder copies on the phone (caption, first comment, alt texts, keyword replies, a story's link) in order, in one plain-text block with one "Copy all the words" button, to paste into an email to themselves or a notes app they also have on the phone.
5. "Getting the images onto your phone": which folder the images are in, and plain steps (AirDrop or Nearby Share, emailing them to yourself, or a cloud folder; save them to Photos; pick them in Instagram in slide order; the words from the email or note).
6. The caption with its character count and hashtag count (Instagram: of 2,200 characters and 5 hashtags; Facebook: of 3 hashtags, or none) and a copy button. For Facebook, the plainer post text.
7. For Facebook, the first comment with its own copy button.
8. For an Instagram keyword post, the first DM, the message to send after the person replies, and the public comment replies, each with its own copy button.
9. The carousel slides in order (or the image), each with its file name, its alt text and its own button ("Copy alt text for slide 3").
10. The story frames with their file names and alt text, and the note that Instagram has no alt text field on Stories, so the key words go on the frame itself [Meta official: Instagram accessibility announcement, Nov 28, 2018]. A frame whose words ask for a link, question or poll sticker gets the steps to add it. The words are read as people write them: "link sticker", "tap the link", "swipe up", "ask me a question", "tap an answer", "vote below" and the like; say "link sticker" plainly when in doubt. A link sticker gets the exact address: the frame's own `"link"`, the post's own link, or else the opt-in page in the Studio File, section 7 (or the booking link in section 1). With no address anywhere, the page says so and asks for one.
11. The Reel brief for the Video Director, when there is one, with a copy button. It says what the builder chose: on camera, off camera (voice-over, hands-and-screen, text-on-video), or an avatar only when they chose one.
12. Who would they send this to.
13. The posting checklist, with an open and close arrow. Instagram: add each slide, add each one's alt text under Advanced settings, then Write alt text [Meta official: Instagram Help, alt text, n.d.], paste the caption. Facebook: post the text and the images in order, paste each image's alt text if Facebook offers a field for it, then add the link as the first comment. After posting: answer comments within the hour when possible, check Message Requests, reply to every DM within 24 hours. The AI label reminder when the post uses an AI-made image. The monthly Account Status check is on the scorecard, not here.
14. About this post, in plain words: what it is about, the point it makes, its theme, what it is taken from, the kind of post, and the three first lines with the chosen one marked.

With GoHighLevel (`--log` given, the log's GoHighLevel setting on): a post already in Social Planner (`social/ghl/schedule-<week>.json`) is checked there, not posted again by hand, and its images and caption are not sent to the phone. A story with a sticker frame is never scheduled (Social Planner cannot add a sticker), so it stays on the page as a by-hand story. A keyword post whose texts are in GoHighLevel (`social/ghl/keyword-<keyword>.json`, written by `ghl_social.py keyword --yes`) says the workflow sends the first DM, shows it as the workflow sends it, and never asks for a DM by hand: that would send the person two private messages.

The page is one static file: images by relative path, no web addresses in any link or image, nothing loaded from the internet, and the only script copies text to the clipboard. Every word the builder wrote is escaped, so nothing in a caption can run as code. It works on a phone (390 px wide, and a long word or web address in any field wraps instead of pushing the page sideways) and a desktop, with buttons at least 44 px tall and text at least 16 px, and it prints cleanly without the buttons. The posting checklist always starts open; on a phone a Reel brief attached to another post starts folded. A copy button says "Copied" for a moment, then its own label again, and a hidden status line tells a screen reader what was copied.

## 4. What the page never does

It never posts, never opens Instagram or Facebook, never sends a message, and never promises followers, reach, sales or clients. The builder reads every word as theirs, edits, and posts by hand, or approves the week for their own GoHighLevel Social Planner (`ghl-setup.md`).
