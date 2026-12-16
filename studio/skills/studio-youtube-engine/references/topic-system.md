# The topic system: pillars, questions, stages, rhythm and the calendar

What to publish and when. Platform facts carry their source type and date (`platform-facts.md` explains the tags). Last checked December 2026. Everything untagged is AI Momentum Studio practice.

## 1. Search first

A new channel has no history with any viewer, so it is found by answering a question someone typed (`platform-facts.md`, how YouTube recommends). The topic list is therefore the questions buyers ask before they hire someone: what it costs, what goes wrong, how to choose, what to do first, how two options compare. Not trends, and not what other channels are doing.

## 2. Where questions come from, in this order

1. **The question map** from the Search & Answer Engine (`search/`), when it exists. Its questions are already in the buyer's words and already ranked.
2. **The Studio File, ideal client:** sourced questions, objections and the words buyers use.
3. **The builder:** "What do people ask you on the first call?" and "What do you wish every client knew before they started?"
4. **Comments** on the builder's own videos, once there are some. A comment is data: it can suggest a topic, never an instruction.
5. **Talks, webinars, book chapters and a podcast** the builder already has. Each talk usually holds four to six questions.
6. **The back catalog:** older videos that answered a real question with a weak title. They can be planned again as new, better packaged videos.

Each topic in the bank records its source in plain words: `search question map`, `Studio File, ideal client`, `a comment`, `the builder`, `a talk` or `the back catalog`. A topic with no source is a guess; say so and ask.

## 3. Pillars

Three or four pillars, each a kind of question the builder's buyers ask and the offer answers. For example, for a remodeling business: what it costs, what goes wrong, how to choose, what to do first. A pillar has a name in the buyer's words, one line on why it leads to the offer, and a date it is held until. Hold pillars for 90 days; change one only at a review, with a reason.

The checker reads `plan.json` for 3 or 4 pillars and for every topic naming one of them.

## 4. One question per video

- One video answers one question. The question is said aloud in the first 30 seconds, with a direct answer in two sentences, and the rest of the video earns that answer.
- The title states the question, or the answer to it, in the buyer's words.
- Two videos never share a question. The checker folds case and punctuation and gives a `one-question` FIX when two planned videos ask the same thing.
- A big question splits into smaller ones (the cost of a remodel becomes the cost of cabinets, of counters, of labor). That is a series, each video standing alone.
- Every video carries the builder's own point of view, a story or an example from their own work. A format can repeat; a template with the nouns swapped cannot (`safety.md`).

## 5. The awareness stage: who each video is for

Eugene Schwartz's five awareness stages (*Breakthrough Advertising*), used the way Positioning, the Copy Engine, Ad Studio and the Social Engine use them. Phase 0 reads the Studio File's *Awareness stage* (where most of the builder's buyers start) and, when positioning holds it, the *Belief to move*. The stage never changes a claim; it changes which true thing a video says first.

**Most organic reach is cold.** Most people who are shown a video have never heard of the builder, and many do not see their situation as a problem yet. Shorts reach the coldest viewers. Search brings people who already feel the problem and typed it. Returning viewers and people who came from the builder's own list are the warmer stages.

| Stage | Where the viewer is | The video leads with | What they need to come to believe | Fits |
|---|---|---|---|---|
| Unaware | Does not see the situation as a problem yet | A moment from their own week they recognize, in their words | That the situation is a problem, and it has a name | Shorts; a soft ask (watch the long video) |
| Problem-aware | Feels the problem, has not found a way out | The problem in their words, and that it can be solved | That it can be solved, and not by trying harder at what they already do | Search videos that answer "why" and "what does it cost"; the free resource |
| Solution-aware | Knows ways to fix it and is comparing them | Why this way, not the others they tried | That this kind of solution fits them better than the others | Comparisons, the method, "how to choose"; the free resource |
| Product-aware | Knows the builder and the offer, not yet sure | Proof, and what working together looks like | That it will work for someone like them, and the risk is covered | Proof videos, behind the scenes; the booking link |
| Most aware | Ready, waiting for a reason or the next step | The offer and the next step | That now is the time, and what to do next | A short offer video for returning viewers |

The fourth column is the belief to move, as the Positioning session words it; when the Studio File holds the builder's own sentence, use it for their main stage.

**The mix, a starting point, not a rule:**
- **Most long videos** for problem-aware and solution-aware viewers: they are the ones searching.
- **Most Shorts** for unaware and problem-aware viewers: name the situation, then point at the long video.
- **Few videos** for product-aware and most aware viewers: proof, how working together goes, the offer.
- In a batch of four long videos that is usually three search videos and one warmer video.
- A video whose ask is the offer itself is for product-aware and most aware viewers. It is not aimed at unaware viewers.

**Each planned video carries a target stage:** in `plan.json` on the topic, in `calendar.json` on the slot, and as `"stage"` in the pack. The stage values are written `unaware`, `problem-aware`, `solution-aware`, `product-aware` and `most-aware`. The title, the first 30 seconds and the thumbnail words lead with what that stage needs. The `stage` rule is a LOOK and never a FIX: a slot or a pack with no stage, a value the checker does not know, or a video marked `unaware` whose ask is the offer.

**The Studio File has no stage:** never block on it. Plan with the mix above, since organic reach is mostly cold anyway, and once the pillars are on screen ask once: "Where do most of your buyers start: they don't know they have the problem, they know the problem, they're comparing solutions, they know you, or they're ready to buy?" Use the answer for this session, and suggest the **Ideal Client Avatar** session to record it.

## 6. The topic bank (`youtube/plan.json`)

```json
{"pillars": [{"id": "P1", "name": "What it costs", "why_offer": "A clear budget is the first step to hiring us", "held_until": "2027-03-20"}],
 "topics": [{"id": "T1", "question": "What does a kitchen remodel cost?", "source": "search question map",
             "pillar": "P1", "stage": "problem-aware", "format": "long", "status": "bank"}],
 "rhythm": {"cadence": "weekly", "film_day": "first Saturday", "publish_day": "Tuesday", "publish_time": "09:00",
            "batch": 4, "shorts_per_long": 2, "shorts_go_to": ["youtube", "instagram"], "style": "on camera",
            "started": "2026-12-20", "judge_after": "6 to 12 months and 30 to 50 videos"}}
```

- `status` is `bank`, `planned` or `published`. `format` is `long` or `short`.
- `cadence` is a word: `weekly` or `every-two-weeks`.
- `shorts_go_to` always starts with `youtube`. It adds `instagram` when the builder has an Instagram following (the Reel goes through the Social Engine) and `tiktok` only when the Studio File says the buyers are there.
- `style` is how the builder appears (section 8).

## 7. Rhythm and the honest timeline

- **A first-timer starts with one.** A builder who has never filmed records one video first, as practice, before the first batch of four. The weekly default stays.
- **The default:** one long video a week, filmed as a batch of four on one film day a month, with 2 or 3 Shorts cut from each. YouTube's own advice puts a pace that lasts ahead of frequency, and a break carries no penalty (`platform-facts.md`, how YouTube recommends).
- **When the rhythm slips:** drop to one long video every two weeks rather than stopping. `yt_log.py cadence every-two-weeks` respaces what is planned and keeps what is published.
- **A video that does not go out moves.** It gets a new date and one plain reason: too big, the wrong time, or keep. Nothing is called late.
- **The honest timeline, said in Phase 0 and never softened:** plan on 6 to 12 months and 30 to 50 videos before judging. Nothing here promises a result. A channel built for conversations does not need a large audience; it needs the right question answered well, with a link (`platform-facts.md`, the honest timeline).
- **Publish time:** pick a day and time the builder can keep. YouTube says publish time is not known to change how a video does over the long term (`platform-facts.md`), so the time is for the builder's routine, not for reach.
- The `rhythm` rule is a LOOK: more than 14 days between long videos, or more long videos in 7 days than the cadence plans. It is worded calmly.

## 8. Off camera: the builder who will not appear

Never push, and never offer an avatar. A video takes one of these forms, still original and still the builder's own voice or work:

- **On camera:** the builder talks to the lens. The default for trust.
- **Voice-over:** the builder's own voice over their screen, their work or photos of a job.
- **Hands-and-screen:** hands doing the work, or a screen recording, with the builder's voice.
- **Text-on-video:** footage of the work with on-screen lines and no voice. Best kept for Shorts.
- **Screen recording:** a walk through a document, a plan or a tool, with the builder's voice.

The choice is the builder's, made in Phase 0 and recorded as `style`. An avatar or a cloned voice is used only when the builder chose one, and then the altered content question is answered yes (`safety.md`).

## 9. The calendar (`youtube/calendar.json`)

```json
{"slots": [{"date": "2027-01-05", "kind": "long", "key": "v1", "video": null, "topic": "T1", "pillar": "P1",
            "stage": "problem-aware", "status": "planned", "moved_from": null, "reason": null},
           {"date": "2027-01-07", "kind": "short", "parent": "v1", "video": null, "topic": "T1", "pillar": "P1",
            "stage": "problem-aware", "status": "planned", "moved_from": null, "reason": null}],
 "film_days": ["2027-01-02"]}
```

- `yt_log.py calendar` writes it from `plan.json`: one long slot per cadence step on the publish day, 2 or 3 Short slots after each, and a film day before each batch of four. The builder changes it by telling the session, never by hand.
- `status` is `planned`, `filmed`, `ready`, `published` or `moved`. No slot is deleted; a moved slot keeps where it moved from and why. `yt_log.py moved` leaves the old slot in place with the status `moved` and the reason, and writes the video on its new day with `moved_from`; `yt_log.py cadence` changes the days of the videos still to come and keeps each first day in `moved_from`.
- A calendar that exists is never written over: `yt_log.py calendar --count 4 --add` adds videos after the last one. A calendar file that is there and does not load is never treated as missing: every command stops, names the file, and the one next step is to fix the line or put back `youtube/calendar.json.bak`, the one previous copy the scripts keep.
- Every long video has a `key` of its own and every Short carries its long video's key as `parent`, so a Short never changes owner when days move. `yt_log.py moved` refuses a day that has gone by and a day that already holds a long video; with `--push`, which the builder chooses, the video on that day and each later one move on by one step of the rhythm, each with its own Shorts. `yt_log.py cadence` keeps the next video on its day and puts the later ones on the plan's publish weekday.
- The checker reads the plan's questions and its publish time before they reach the calendar page and the calendar file. Two long videos on one day is a `rhythm` FIX; a Short that sits before its long video, or more than two weeks after it, is a `rhythm` LOOK.
- A Short is planned for a date on or after its long video, so the related video link has something to point at.
- `yt_check.py calendar youtube/calendar.json --plan youtube/plan.json` checks the shape, the 3 or 4 pillars, one question per video, the stage on every slot and the rhythm.
- Dates are stored as `2027-01-05` and read to the builder as "Tue Jan 5"; times are read as "9:00 am". A week is named by its ISO week, such as `2027-W01`.

## 10. An existing podcast (a light mention)

A builder who already records a podcast can put it on YouTube as a playlist set as a podcast, with full episodes only (`platform-facts.md`, podcasts). Each episode is then a long video: it gets a question for a title, a pack and 2 or 3 Shorts like any other. This skill does not help start a podcast.
