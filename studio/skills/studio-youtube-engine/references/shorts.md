# Short-video mode: Shorts first, Reels second, TikTok only if the buyers are there

Two or three Shorts cut from each long video. A Short is a doorway to that one long video, not a small copy of it. Platform facts carry their source type and date (`platform-facts.md` explains the tags). Last checked December 2026. Everything untagged is AI Momentum Studio practice.

## 1. Who short video is for

Shorts reach people who have never heard of the builder and would never search: the cold stages (`topic-system.md`, the awareness stage). Long videos carry the links and the trust. For a buyer over 55 the long search video matters more, and the Search & Answer Engine treats Shorts as optional cut-downs; both are true, and the Studio File's ideal client section decides the mix:

- **YouTube Shorts first:** same channel, and the one place a Short can link to the long video.
- **Instagram Reels second,** when the builder already has an Instagram following. This skill hands the Social Engine a file; the Social Engine writes the caption and the cover.
- **TikTok only when the Studio File says the buyers are there.** The same clean file, uploaded by hand, and the first thing to drop when time is short.

Whether Shorts help or hurt a channel's long videos is not settled (`platform-facts.md`, Shorts beside long videos). Say so if the builder asks.

## 2. The rules every Short follows

- **One idea that stands alone.** A viewer who never sees the long video still gets something whole. Never "part 2", never "as I said in the last video". The `stand-alone` rule is a LOOK.
- **The hook in the first two seconds, said and on screen.** A Short should work with the sound off, so the first words are also the first text.
- **Length: 30 to 60 seconds.** YouTube allows a Short up to 3 minutes (`platform-facts.md`, limits); one idea rarely needs more than a minute. The checker gives a FIX above 180 seconds and a LOOK outside 30 to 60.
- **Shape: 9:16,** with the face and all text clear of the top, the bottom third and the right edge, where each app puts its buttons (`platform-facts.md`, Shorts beside long videos; our own working rule).
- **The ask in the last 5 seconds, said and shown,** pointing at the long video: "The full answer is in the video linked right here." YouTube's own guide says the last 5 seconds (`platform-facts.md`, Shorts beside long videos). A Short with no spoken or no shown ask is a `cta-end` FIX; an ask more than 10 seconds from the end is a LOOK.
- **The related video is set.** In YouTube Studio the builder sets the long video as the Short's related video (`publish-steps.md`). A Short with no `related_video`, or one naming a pack that does not exist, is a `related` FIX. Plan the Short for a date on or after the long video, so the link has something to point at.
- **Never say a link is clickable where it is not.** Links in a Short's description and comments are not clickable (`platform-facts.md`, where links work). A Short never says "link in the description", "link below" or "link in the comments". The two honest routes are the related video and the first link on the channel page. The `link-claim` rule is a FIX.
- **No near-duplicates.** Each Short has its own hook and its own point. The checker compares hooks, spoken and on-screen words, and the range each is cut from, across this video's Shorts and the last twelve in the log. Nearly the same words is a `duplicate` FIX. Mass-produced, near-identical uploads are what YouTube's spam policy describes (`platform-facts.md`, Shorts beside long videos).
- **Music:** none, or a track from the YouTube Audio Library (`safety.md`, the six disclosure duties). A Short over one minute with other music and no license named is a `music` FIX.
- **Original and real.** The builder's own footage. No avatar unless the builder chose one, and then the altered content question is answered yes.

## 3. One clean master, uploaded natively

The Video Director exports one clean 9:16 file with no app's mark on it. The builder uploads that same file to each app with their own hands. Never download a video from one app to post it on another: Instagram and TikTok both hold back content that is visibly recycled (`platform-facts.md`, Shorts beside long videos). `master.from_app` true is a `master` FIX.

Each platform gets its own words, because the link rules differ:

| Where | What this skill writes | The ask |
|---|---|---|
| YouTube Shorts | The title and the description | The related long video, or the first link on the channel page |
| Instagram Reels | Nothing: a hand-off file for the Social Engine | The Social Engine decides, by its own rules |
| TikTok (optional) | One caption, and the reminder to turn on the "Your brand" label | The link on the profile; confirm on your screen whether the account can show one |

## 4. The Short file (`youtube/shorts/<id>.json`)

```json
{"id": "2027-01-05-kitchen-remodel-cost-s1", "kind": "short", "from": "2027-01-05-kitchen-remodel-cost",
 "publish_date": "2027-01-07", "seconds": 45, "ratio": "9:16", "style": "on camera",
 "point": "the one idea, which stands alone",
 "hook": {"said": "...", "on_screen": "..."},
 "beats": ["..."], "on_screen": ["..."],
 "cut": {"from_at": "03:10", "to_at": "03:55"},
 "cta": {"said": "...", "shown": "...", "seconds_from_end": 5, "route": "related-video"},
 "related_video": "2027-01-05-kitchen-remodel-cost",
 "youtube": {"title": "...", "description": "..."},
 "reels": {"handoff": "Social Engine"},
 "tiktok": null,
 "master": {"file": null, "from_app": false},
 "disclosure": {}}
```

- **Required:** `id`, `kind`, `from`, `seconds`, `ratio`, `point`, `hook`, `beats`, `cta`, `related_video`, `youtube` and `disclosure`.
- `ratio` is `9:16` or `1:1`. `cta.route` is `related-video` or `channel-link`.
- `cut` is where in the long video the Short comes from, when it is a cut and not filmed apart.
- `reels` holds only the hand-off. A Short file that carries an Instagram caption or cover is a `reels` FIX: the Social Engine writes those.
- `tiktok` is empty unless the buyers are there; then it is `{"caption": "...", "your_brand_label": true}`. A TikTok caption never says "link below".
- `disclosure` is the same six-answer sheet as a pack's, answered again for this Short (`video-pack.md`).

`python3 <skill>/scripts/yt_check.py short youtube/shorts/<id>.json` checks one Short; checking the pack checks all of its Shorts together. The text rules for a pack (`promise`, `health`, `clickbait`, `bait`, `dashes`, `names`, `retired`, `secret`) apply to every line of a Short too.

## 5. The hand-off to the Social Engine for Reels

`yt_page.py reel youtube/shorts/<id>.json` writes `youtube/handoff/social-engine-<id>.md`: the point, the seconds, the style, the hook for the first 3 seconds as on-screen text, the beats, the on-screen lines, a cover suggestion in a few words, and the note that the video is the same clean master file. The builder says "Write my Reel" in the Social Engine and gives it that file. `yt_check.py brief` on that file tells when the Short changed after it was written; then write it again. Until the file exists, a Short whose plan lists Instagram carries a `reels` LOOK.

## 6. How the session plans them

After the pack is checked: read the chapters and pick the 2 or 3 moments that each hold one whole idea. For each, one element per message: the point, the hook (said and on screen), three to five beats, the on-screen lines, the ask and its route, the YouTube title and description, then the disclosure sheet. A long video with fewer than 2 or more than 3 Shorts planned is a `shorts-count` LOOK, not a rule: one good Short beats three thin ones.
