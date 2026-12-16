# Facebook: the Page and groups

Facebook comes up more often than Instagram among our builders, and its audience skews older, which fits many builders and their local clients (evidence below). This file covers two things: adapting a post for a Facebook Page, and groups mode. Page setup (name, intro, action button, website field) is in `profile-playbook.md` §6.

Platform facts carry their source type and date (`platform-principles.md` explains the tags). Last checked December 2026. Everything untagged is AI Momentum Studio practice.

## 1. Adapting a post for a Page

The builder's own post, shared to both platforms, is still their own work. Adapt it rather than paste it:

- **A plainer caption.** Facebook readers skim less and read more like a letter: a clear first line, short paragraphs, the point said plainly. Hashtags are optional: at most 3 specific ones, or none. Facebook has no hashtag cap but gives hashtags no stated reach benefit (evidence below), so the checker refuses more than 3 on a Facebook post and the page counts them "of 3".
- **No comment-keyword ask, ever.** Comment-keyword offers are for Instagram only (`content-system.md` §8). On Facebook the post offers the resource with a link in the first comment, or invites a message.
- **The link goes in the first comment** when the post needs one, and the caption may say "link in the first comment" only when the first comment holds it. Any other "link below" wording is refused by the checker.
- **Messages come through the Page inbox and Messenger.** Requests from people the builder is not connected with can land in message requests; check them every day.
- **Images:** 1080x1350 (4:5) or 1080x1080 (1:1), rendered with `render_social.mjs` (`fb-post` layout), with alt text like every image.
- **Video:** every new Facebook video is a Reel; the builder's own Reel can go to the Page as well (`reels-brief.md`).
- **No bait.** "Comment YES", "tag a friend" and "share if you agree" are refused on both platforms.

A new Facebook post goes through Today's post (`todays-post.md`) with `"platform": "facebook"` and is checked and built into the same one-page draft. The page shows the plainer post text and the first comment, each with its own copy button.

## 2. Groups mode

Many of the builder's buyers already spend time in Facebook groups (a writers' group, a local business group, a group for people changing careers). Groups mode helps the builder be useful there, in their own words, by hand.

**How it works:**
1. **Pick two or three groups** the builder's buyers already join, where the builder is allowed to answer questions. Read each group's rules first; the builder follows them.
2. **Find one real question** a week the builder can answer well, from the group itself (the builder pastes it).
3. **Draft the answer** in the builder's voice: say what they would do and why, with one specific example from their own experience. Long enough to be useful on its own; no teaser that holds the real answer back.
4. **Check it:** save `{"group": "...", "question": "...", "answer": "..."}` as `social/groups/<date>.json` and run `social_check.py group social/groups/<date>.json`.
5. **The builder posts it by hand,** labeled "draft, edit before posting" until they do.

**What the group check refuses, and what it asks you to read:** you read every answer first; the check is a backstop.
- `group-link`, read by the shape of the sentence rather than a list of phrases. A FIX for:
  - any web address or bare domain (a word.word ending in two or more letters, like `example.ca` or `firstline.co.uk`; "e.g." and file names like `notes.pdf` do not count), an email address, or one spelled out ("dot com");
  - an ask to contact the builder or move the conversation: DM, message, inbox, ping, "hit me up", "reach out", "email me", "text me", "call me", booking a call, Zoom, "chat privately", "follow me", "check out my", "work with me";
  - the builder's own named offer ("my Back on the Road package", "Our Run Strong 6-week course"), the business or offer name from the Studio File, the builder's own price ("I do reviews for $99") or a promo code;
  - any comment, tag or type ask ("Comment GUIDE", "Tag a friend", "Type YES"), the engagement bait Meta demotes.

  A LOOK ("Is this an invitation to your business?") for words that are often good advice: a visit or booking ("come see me", "swing by", "stop by", "pop into", "book in with me", "look me up", "Google" a name), a discount ("half off", "20% off", "twenty percent off", "a free 15-minute check") or a plain "my program", "my 1:1 coaching", "I offer". Sending someone to a physio or a running shop is help; inviting them to the builder's studio is not.
- `health`: a cure, a promise that relief is certain, or pain-free by a time next to a body word is a FIX; heal, fix, reverse, "for good", "never ... again", say goodbye to, end your, eliminate, relieves or no more next to one is a LOOK: read it as a promise.

  Honest mentions pass: someone else's price ("Canva costs about $15 a month"), "my free time", "my program director", "my website was a mess". The answer helps in the group itself. Anyone who wants more can find the builder from their profile, which is why the profile is a landing page (`profile-playbook.md`).
- `group-community`: any suggestion to move clients, builders or a client community into a Facebook group, or to join the builder's own group ("I have a group just for this").
- `promise` and `dashes`, as for posts. Only the builder's answer is read: the group's name and the question are someone else's words, pasted as they are.

**If someone asks for more** (in a reply or a message), the builder answers that person directly, one question at a time (`conversation-playbook.md`). That is a conversation they asked for, not a link drop.

## 3. Never move a client community onto Facebook

The builder's paying clients, course builders or community never move into a Facebook group. Facebook owns that space and its data, can limit what the builder posts there, and can change the rules at any time. Client communities live somewhere the builder controls. This is an AI Momentum Studio owner decision, and the group check refuses any answer that suggests otherwise.

## Evidence: Facebook

- Facebook is used by about 70% of US adults and Instagram by about 50%, but Instagram by only 19% of those 65 and over; 54% of people aged 50 to 64 use Facebook daily [research: Pew Research Center, Nov 20, 2025].
- Facebook prioritizes original content in Feed and Reels; reposts, reaction videos, stitched clips, borders, added captions and speed changes count as unoriginal, and accounts that keep posting mostly unoriginal content can become "non-recommendable" [Meta official: Meta newsroom, Mar 13, 2026].
- Meta does not address cross-posting the builder's own content to both platforms [Meta official: Meta newsroom, Mar 13, 2026, silent on cross-posting].
- Since June 2025 every new Facebook video is a Reel, with no fixed length or orientation limit [press: Engadget, Jun 2025].
- Some Pages and Professional-mode profiles were limited in a test to 2 organic link posts a month unless they paid for Meta Verified; links in comments were not limited. Whether the test still runs in December 2026 is unknown [press: TechCrunch, Dec 17, 2025].
- A builder was told by Facebook that she had posted too many posts with outside links and would have to pay for Meta Verified [AI Momentum Studio research, Dec 2026: builder conversation].
- Meta has demoted engagement bait such as "comment YES" and "tag a friend" on Facebook since 2017, and its Content Distribution Guidelines still list it [Meta official: Content Distribution Guidelines, engagement bait, n.d.].
- We found no Facebook statement like Instagram's 2024 note that keyword lead offers are not bait, so Facebook may be stricter [AI Momentum Studio research, Dec 2026: no source found]. The skill keeps comment-keyword offers to Instagram.
- Facebook has no hashtag cap and gives hashtags no stated reach benefit [AI Momentum Studio research, Dec 2026: no source found for a benefit]. Our rule from this: at most 3 specific hashtags on Facebook, or none.
- We found no 2025 or 2026 primary source on how Facebook group posts are ranked [AI Momentum Studio research, Dec 2026: no source found]. Do not invent one.
- Our owner's position: own your audience; a client group on Facebook means Facebook holds the builders' data [AI Momentum Studio research, Dec 2026: owner remarks in builder sessions].
