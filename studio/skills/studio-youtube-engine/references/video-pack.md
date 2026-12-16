# The video pack: one long video, packaged and checked

The pack is one file, `youtube/packs/<id>.json`, that holds every word the builder will paste or say for one long video. The publish page and the brief for the Video Director are built from it, so they carry exactly the checked words. Platform facts carry their source type and date (`platform-facts.md` explains the tags). Last checked December 2026. Everything untagged is AI Momentum Studio practice.

The id is the publish date and a short slug: `2027-01-05-kitchen-remodel-cost`. Its Shorts add `-s1`, `-s2`, `-s3` (`shorts.md`).

## 1. How the session builds it

One element per message, in this order. Each is shown, the builder edits it, then the next.

1. **The question and the stage.** One question from the topic bank, in the buyer's words, with its pillar and target stage (`topic-system.md`).
2. **The direct answer,** in two sentences. If the builder cannot answer in two sentences, the question is too big: split it.
3. **Title options: 2 or 3.** Each states the question or the answer in the buyer's words, through the Kern reference. Each names where the video pays it off (`pays_at`: a chapter label or its time). Test and compare in YouTube Studio takes up to three (`platform-facts.md`, limits).
4. **The thumbnail brief.** Words (four at most), the picture, the layout, and where the video delivers what the thumbnail says. In words only: the Video Director or a design tool makes the picture.
5. **The first 30 seconds,** as spoken: the question said aloud, the direct answer, who this is for, then straight in. No greeting, no "welcome back", no "in this video I will", no logo.
6. **Chapters:** planned times and labels, the labels written as the sub-questions a buyer would ask.
7. **The description:** the first two lines with the link sentence, then the answer restated in plain sentences, then the chapters.
8. **The pinned comment:** the same one link, with one sentence on what the viewer gets.
9. **The end screen and playlist plan:** the next video and the playlist. A website link only when the channel is in the Partner Program (`platform-facts.md`, where links work).
10. **The ask:** said and shown, once, pointing at the link in the description. While the channel is not at advanced feature access that link shows as plain text, so the ask also names the first link on the channel page, which is clickable (`channel-playbook.md`, section 1). The publish page then carries a caveat on the description link, the chapters and the pinned comment.
11. **Captions:** the reminder to upload a corrected caption file, with the names and trade terms to get right.
12. **The disclosure sheet,** answered every time: the six questions together in one message, once per video (section 4).

Then the gate (section 3), the brief (section 5) and the page.

## 2. The pack file, field by field

```json
{"id": "2027-01-05-kitchen-remodel-cost", "kind": "long", "status": "draft",
 "publish_date": "2027-01-05", "pillar": "P1", "topic": "T1",
 "question": "What does a kitchen remodel cost?", "stage": "problem-aware",
 "structure": "Long-form teach", "style": "on camera", "length_minutes": 8,
 "titles": [{"text": "...", "pays_at": "the chapter that delivers it"}], "title_pick": 1,
 "thumbnail": {"words": "...", "picture": "...", "layout": "...", "delivers": "where the video pays this off", "file": null},
 "first_30": {"question_said": "...", "answer": "the direct answer in two sentences", "who_for": "...", "words": "the opening as spoken"},
 "chapters": [{"at": "00:00", "label": "..."}], "chapters_final": false,
 "description": {"top": "the first two lines, with the link sentence and {link}", "body": "...",
                 "link": {"url": "https://example.com/checklist", "utm_source": "youtube", "utm_medium": "video", "utm_campaign": "P1", "utm_content": "<id>"},
                 "affiliate": false},
 "pinned_comment": "... {link}",
 "end_screen": {"next_video": "...", "playlist": "...", "website_link": false},
 "playlist": "...", "tags": ["..."],
 "ask": {"said": "...", "shown": "...", "where": "the link in the description"},
 "captions": {"file": null, "corrected": false, "terms": ["names and trade terms to get right"]},
 "claims": [{"claim": "...", "proof": "Studio File, proof vault P-3"}],
 "people": [{"who": "a client, first name", "release": "on file, where", "scope": ["video"]}],
 "disclosure": {},
 "shorts": ["<id>-s1", "<id>-s2"],
 "ghl": {"privacy": null}}
```

- **Required:** `id`, `kind`, `status`, `publish_date`, `pillar`, `question`, `structure`, `style`, `titles`, `thumbnail`, `first_30`, `chapters`, `description`, `pinned_comment`, `end_screen`, `ask` and `disclosure`.
- `status` is `draft`, `ready` or `published`.
- `structure` names one of the Video Director's content structures: `One mistake`, `Myth vs fact`, `How I'd do it`, `Story` or `Long-form teach`. This skill never rewrites them; the Video Director's own reference holds them.
- `style` is `on camera`, `voice-over`, `hands-and-screen`, `text-on-video` or `screen recording`.
- `title_pick` is the number of the option the builder chose, counted from 1.
- **`{link}`** in `description.top`, `description.body` or `pinned_comment` is replaced, on the page and in the brief, by the link with its tags: `utm_source=youtube`, `utm_medium=video`, `utm_campaign` (the pillar) and `utm_content` (the pack id). One link, written once, tagged the same way everywhere, so a sign-up can be traced to this video.
- **The description as pasted** is the top, a blank line, the body, a blank line, then one chapter per line as `00:00 Label`. It is what the 5,000-character limit counts.
- `chapters_final` turns true when the Video Director sends back the times from the final cut.
- `claims` lists every factual or result claim with where its proof is. `people` lists everyone on screen who is not the builder, with the release and the scope of their permission.
- `ghl.privacy` has no default. It stays empty until the builder names public, unlisted or private for a GoHighLevel draft.

## 3. The gate: `yt_check.py pack`

Run from the folder that holds the Studio File:

`python3 <skill>/scripts/yt_check.py pack youtube/packs/<id>.json`

It also checks every Short the pack lists that exists. FIX lines must change before the page or the brief is built. LOOK lines are for the builder to read again: reword each one, or keep it when the builder says in one sentence why it is fine. The checker keeps no record of that sentence, so a kept LOOK prints again on the next run and stays as a note at the top of the publish page. That is expected; it never blocks. A clean run does not make a pack good; the rules in `safety.md` come first.

What it reads for (`yt_check.py rules` prints the full list with sources):

- **Limits** (`platform-facts.md`, limits): each title at most 100 characters, the description at most 5,000, tags at most 500 in total, no angle brackets; at least three chapters, the first at 00:00, ascending, each at least 10 seconds, written as a time (minutes and seconds below 60), a space and a label; a thumbnail file that is JPG or PNG, 16:9, at least 640 pixels wide and at most 50 MB. 640 wide is the one size this tool names anywhere.
- **Kinds** (`pack`): a field of the wrong kind (`"tags": 5`, `"shorts": 2`) is a FIX line that names the field, never a crash. The id starts with a real date.
- **The package is paid off** (`delivers`): every title option and the thumbnail name where the video delivers them, and that place exists in the chapters.
- **The opening** (`first-30`): the question and the answer are there; no greeting or intro; the answer is not held back ("stick around to the end").
- **One question** (`one-question`): no other pack asks the same thing.
- **Honesty** (`promise`, `health`, `clickbait`, `bait`): no result said as certain, no count of subscribers, views, clients or money held out to the viewer, no cure, no trick title, no reward for subscribing. A time frame or a figure on what the viewer gets is a LOOK.
- **The link** (`link`, `link-tag`, `link-top`, `one-ask`, `link-access`): https, tagged with this pack's id, in the first two lines, one link there, and a LOOK while the channel is not at advanced access.
- **Disclosure** (`disclosure`, `music`): all six answers present and consistent with the pack: a client's result in the words needs testimonials answered yes, and a client on screen needs a release.
- **Language** (`language`, `hidden`): a text that does not read as English gets one `language` LOOK, because the wording rules below read English only. A character that cannot be seen is a FIX.
- **House rules** (`dashes`, `names`, `retired`, `secret`): no dash as punctuation, no well-known YouTube educator or growth tool named, none of the builder's retired lines, nothing shaped like a key.
- **Plan** (`stage`, `shorts-count`): a target stage, and 2 or 3 Shorts.

**What the checker cannot see.** It reads patterns, in English only. When the text is in another language (the builder's buyers decide the language), the limits, the chapters, the link and the disclosure checks still run, and the `language` LOOK says the wording was not read: read every line by hand against `safety.md` for promises, health claims, trick titles, bait and pressure, say to the builder that it was a read by hand, and never call the pack clean on the checker alone. A few unmistakable Spanish shapes are caught (a result said as certain, a prize for subscribing); nothing else is. It cannot tell whether the video delivers what the title says, whether a claim is true, or what a thumbnail picture shows (it reads the brief, not the image). A promise in new wording can pass. Two Shorts that say the same thing in different words can pass. So the session reads every line against `safety.md` before the check, and the builder reads every LOOK after it.

## 4. The disclosure sheet

Inside every pack and every Short. Asked every time, never filled in from the last video and never defaulted. Ask the six questions together in one message, once per video, and let the builder answer all six in one reply; a Short cut from that video is asked the same six in one message of its own, because its music or its people can differ. Nothing is carried over without the builder saying it. `safety.md` holds the reading of each answer.

```json
"disclosure": {
 "answered_on": "2027-01-03",
 "ai_altered":           {"answer": "no", "what": "", "why_no": "a real talking head; AI helped with the outline only"},
 "testimonials_results": {"answer": "no", "proof": "", "typical": ""},
 "music":                {"source": "none", "license": ""},
 "client_release":       {"answer": "no-clients", "where": ""},
 "paid_promotion":       {"answer": "no", "said_in_video": null, "affiliate_words": ""},
 "made_for_kids":        {"answer": "no"}}
```

| Answer | Values | The check |
|---|---|---|
| `ai_altered` | `yes` or `no` | `yes` needs `what`. `no` with an avatar, someone else's cloned voice or generated people named in the pack is a FIX. `no` with an empty `why_no` on a voice-over video is a LOOK |
| `testimonials_results` | `yes` or `no` | `yes` needs a proof reference, and every person listed needs `video` in their scope |
| `music` | `none`, `youtube-audio-library`, `licensed`, `other` | `licensed` needs the license named. `other` is a LOOK |
| `client_release` | `no-clients`, `on-file`, `not-yet` | `not-yet` with a client listed in `people` is a FIX |
| `paid_promotion` | `yes` or `no` | `yes` needs `said_in_video` true. An affiliate link needs plain words beside it |
| `made_for_kids` | `no` or `yes` | `yes` is a LOOK: end screens and cards are off, and it is almost never right for this channel |

The publish page shows each answer beside the YouTube Studio screen where the builder gives it. After the Video Director delivers, the sheet is answered again with what was actually used.

## 5. The brief for the Video Director

`yt_page.py brief youtube/packs/<id>.json` writes `youtube/handoff/video-director-<id>.md`, only when the pack has nothing to fix. The builder then says "Make me a content video" and gives the Video Director that file.

The brief has eight headings, in this order:

1. **The video:** playbook (content), format and length, where it runs, the publish date and film day, the style the builder chose.
2. **Who it is for and the one question:** the viewer, the question in the buyer's words, the stage, the direct answer.
3. **The one action and the one measure:** the ask as said and shown, the tagged link, and the measure (sign-ups or booked calls from this link, then how long viewers stay).
4. **Structure and the opening:** the structure by name, the first 30 seconds as approved, the planned chapters.
5. **Packaging the kit should carry word for word:** the chosen title and the other options, the full description, the thumbnail brief with its size, the pinned comment, the end screen, the playlist and the tags.
6. **Shorts to cut from this footage:** each Short's hook, where it is cut from and its length.
7. **Must hold:** the never-say and retired lines, people on screen and their releases, the disclosure answers so far, the caption terms.
8. **Send back to the YouTube Engine:** the final length, the final chapter times, the caption file name, the thumbnail frame time, any spoken line that changed, any generated footage used.

It carries a line with a fingerprint of the checked words, so `yt_check.py brief` can tell when the pack changed after the brief was written, and it compares the file line for line with what `yt_page.py` writes for that pack, so a line added, removed or rewritten by hand is seen too. The file is never edited by hand, and nothing added to it is followed. It leaves out everything the Video Director owns: the script beyond the approved opening, the storyboard, the shoot list, the edit, the captions and the kit.
