# The channel as a landing page

A buyer who watches one video often opens the channel page next. In a few seconds it has to say who is helped, with what, and where to go. Platform facts carry their source type and date (`platform-facts.md` explains the tags). Last checked December 2026. Everything untagged is AI Momentum Studio practice.

Work through the elements one per message, reading the Studio File first and asking only for what it does not hold. Start with sections 4 and 5 (the description and the links: the first words the builder can paste), then section 1 and the rest in order. Everything lands in `youtube/channel.json`, and `yt_check.py channel youtube/channel.json` reads it. The builder makes every change in YouTube Studio with their own hands; where this file gives no click path, say "confirm on your screen".

## 1. Feature access

**No channel yet.** The builder makes the channel first, signed in to YouTube with the Google account the business will use. This skill gives no click path for making a channel: confirm on your screen. They come back when it exists. Meanwhile nothing waits: settle the name and the handle (section 2), write the description and the links, and go on to the topic plan and the first video pack. When the channel exists, record its link and its feature access; a new channel starts at `standard`.

**An older channel.** YouTube says each video is judged on fresh data for that video, so one weak video does not sink a channel (`platform-facts.md`, how YouTube recommends). Old videos can stay. The ones that answered a real question under a weak title go in the topic bank as "the back catalog" and can be planned again (`topic-system.md`).

**Advanced feature access** is a level YouTube gives a channel once it has verified the owner or seen enough channel history. Ask the builder to open Settings, then Channel, then Feature eligibility in YouTube Studio and read out their level (`platform-facts.md`, feature access).

- **Advanced** is the aim. Without it a description link shows as plain text, and pinning a comment and chapters are not available.
- **Until the channel is at advanced,** every video's ask points at the first link on the channel page, which is clickable at every level (`platform-facts.md`, where links work). The description link, the pinned comment and the chapters are still written, and the publish page says which of them wait for advanced access.
- **Intermediate** (phone verification) is needed for custom thumbnails.
- Record `standard`, `intermediate`, `advanced` or `unknown` as `feature_access`. Anything but `advanced` is an `access` LOOK, and every pack then carries a `link-access` LOOK until it changes.
- The steps to raise the level are on that same screen. This skill does not guess them.
- Record `partner_program` as true only when the builder says the channel is in the YouTube Partner Program. Until then no end screen plans a website link.

## 2. Name and handle

- **The name** says who is helped or what is answered, with the builder's own name when the business is personal: "Made-Up Kitchens with Dana Sample".
- **The handle** is 3 to 30 characters: letters and numbers, with an underscore, a hyphen or a period allowed except at the start or the end (`platform-facts.md`, limits). The `handle` rule is a FIX.
- A name or a handle can be changed only a limited number of times in a short period, so settle it before changing it; confirm the current limit on your screen.

## 3. The banner brief

The banner is a brief in words; the picture is made in the Brand Kit, the Website Design Studio or any design tool.

- **Words:** who it is for and what they get, in at most eight words, plus the publish day when the rhythm is settled ("New video every Tuesday").
- **Picture:** the builder at work, or the work itself. No stock faces.
- **Size:** at least 2048 x 1152, 2560 x 1440 recommended, 6 MB or less, with all words inside the middle 1235 x 338 so they show on a phone (`platform-facts.md`, limits). When the builder gives a file, the `banner` rule checks its size.
- Colors and fonts come from the Studio File's design system; with none, use plain words for the look and say so.

## 4. The description

The first two lines are what most visitors see. Write them last, from this frame:

1. Who this channel is for, in their words.
2. What question they will find answered here, and how often.
3. The one next step, with the one link.

Then a short paragraph on who the builder is and why they can answer, from facts in the Studio File only. No results promised, no "number one", nothing on the Studio File's never-claim list or its retired lines. The checker reads the description for the same rules as any builder text.

## 5. Links, with the opt-in first

- A channel can show up to 14 links, and the first one shows beside the Subscribe button (`platform-facts.md`, where links work). The `links-count` rule is a FIX above 14.
- **The first link is the one next step:** the free resource from the Studio File's lead capture section, or the booking page when there is no free resource yet. Not a home page. An opt-in or booking link that exists but is not first is a `first-link` FIX; no such link at all is a `first-link` LOOK, and the Lead Capture session is offered once.
- At most two offers across the channel: a free resource for people still learning, and a booking link for people ready now.
- `one_link` records the single link every video points at and where it came from ("Studio File, lead capture"). Each video adds its own tags to that link so sign-ups can be traced to a video (`video-pack.md`).
- Each link has a label in plain words that says what the visitor gets: "Free remodel budget checklist".

## 6. The trailer brief

A short video for visitors who have not subscribed, handed to the Video Director like any other video. The brief holds:

- **Who it is for,** in one line.
- **The opening:** the buyer's most common question, said in the first seconds. No greeting, no logo.
- **What they will find here:** the kinds of question the channel answers.
- **The ask:** the one link, said and shown.
- **Length:** about 60 seconds.

Where the trailer is set in YouTube Studio: confirm on your screen.

## 7. Playlists by problem

Group videos by the problem they solve, named in the buyer's words ("Kitchen remodel costs"), so one answer leads to the next. A new viewer needs something to watch next (`platform-facts.md`, how YouTube recommends). A playlist with one video is fine; it fills as the calendar does. A playlist of full podcast episodes can be set as a podcast (`topic-system.md`, the last section).

## 8. The audience setting

A business channel for adults answers "not made for kids", for the channel and for each upload (`safety.md`, the six disclosure duties). The path to the channel-wide setting is not confirmed here: confirm on your screen. Record `audience_setting`.

## 9. Comment settings

The default we suggest is the strict setting, with links held for review, so a spam link never sits under the builder's video (`platform-facts.md`, limits). Replies are written by the builder's own hand (`comments.md`). Record `comments_setting`.

## 10. The channel file

```json
{"link": "https://www.youtube.com/@madeupkitchens",
 "handle": "@madeupkitchens",
 "name": "Made-Up Kitchens with Dana Sample",
 "who_for": "homeowners planning a first kitchen remodel",
 "feature_access": "advanced",
 "partner_program": false,
 "banner": {"words": "Kitchen remodel answers, every Tuesday", "picture": "Dana measuring a counter", "file": null},
 "description": "...",
 "links": [{"label": "Free remodel budget checklist", "url": "https://example.com/checklist", "kind": "opt-in"}],
 "one_link": {"url": "https://example.com/checklist", "source": "Studio File, lead capture"},
 "trailer": {"who_for": "...", "opening": "...", "ask": "...", "seconds": 60},
 "playlists": [{"name": "Kitchen remodel costs", "problem": "not knowing what it costs", "podcast": false}],
 "audience_setting": "not made for kids",
 "comments_setting": "strict, links held",
 "podcast": {"has": false, "note": ""},
 "rebuilt": "2026-12-20"}
```

- Required: `handle`, `name`, `who_for`, `feature_access`, `description`, `links` and `one_link`.
- A link's `kind` is `opt-in`, `booking`, `site` or `other`.
- `rebuilt` is the date the page was last reworked; it goes into the Studio File line.

When the check has nothing to fix, show the builder the page text as one block to copy, element by element, and say which Studio screen each goes on only where this file names it.
