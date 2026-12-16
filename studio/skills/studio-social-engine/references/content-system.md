# The content system

Three posts a week a busy expert can keep up for a year, built from their own words, on 3 or 4 topics that point at the offer, plus one real-person Reel a week made with the Video Director. The skill drafts; the builder edits and posts. A builder with a full story bank may choose five or seven a week; three stays the default, and a thin post is never used to fill a day.

Platform facts carry their source type and date (`platform-principles.md` explains the tags). Last checked December 2026. Everything untagged is AI Momentum Studio practice.

## 1. Pillars (3 or 4, held for 90 days)

Viewers can see and edit the topics Instagram thinks they like [press: The Next Web and Social Media Today, Jun 2026], so a builder who posts about everything gives Instagram, and readers, nothing to file them under. Build the pillars from the file:

| Pillar | Comes from | Job |
|---|---|---|
| **Know-how and point of view:** how the builder thinks about the buyer's core problem | §3 method, §4 differentiator | Designed to invite saves and sends |
| **Proof:** client wins, before and after, process breakdowns | §18 proof vault with `social` scope, §3 results | The bridge to a conversation |
| **Personal and values:** lessons, mistakes, why the builder works this way | §17 Compass, §1 story | Trust; makes the builder a person |
| **Behind the scenes** (optional fourth): what working together looks like | §3 delivery, §11 onboarding | Answers "how does it work?" before it is asked |

Name each pillar in the buyer's words, not the builder's ("Finding work after 50", not "Career transition coaching"). The builder confirms or edits. Most of what the pillars post speaks to people who do not know the builder yet, so they lean on naming the reader's situation and the problem (§12). Write them to `social/pillars.md` with the date 90 days out, and to §14.

## 2. Capture before drafting

The builder's specific stories are the one thing no one else can post. So the skill never invents a story, a client, a number or a quote. It collects them.

**The weekly capture (20 minutes, voice or typed):** three prompts, one at a time. Good prompts ask for a specific moment:
- "Tell me about the last time a client [situation from §2]. What happened, what did you do, what changed?"
- "What do most people get wrong about [pillar topic]? When did you first notice?"
- "What is a mistake you made early on that you would stop a younger you from making?"
- "A client asked you [real question from §15 or §2 objections]. What did you say?"
- "Show me a photo from your work this week. What is going on in it?"

Keep a **story bank** (`social/story-bank.md`): each story with the date told, the pillar, the facts (who, when, numbers), whether a client is named, whether the Proof Engine holds `social` permission, any photos the builder owns, and which posts have used it.

## 3. Formats

| Format | When | Size and how it is made |
|---|---|---|
| **Carousel** | The default for teaching: a method, a checklist, mistakes to avoid | 6 to 10 slides (the app takes up to 20 [press: MacRumors, Aug 8, 2024]; scheduling through Meta's API is reportedly capped at 10 [press: MacRumors, Aug 8, 2024; unverified]). 1080x1440 (3:4) by default or 1080x1350 (4:5) [press: 9to5Mac, May 29, 2025]. Rendered by `render_social.mjs`, flat and typographic from the brand kit |
| **Single card** | One sharp idea, a quote from the builder, an announcement | 1080x1440 or 1080x1350 |
| **Real photo** | The builder at work, their space, a moment from the story | The builder's own photo; alt text drafted |
| **Reel** | Once a week: the builder on camera, or off camera (below) | 9:16 at 1080x1920 [Meta official: Instagram creators blog, Jan 2025]; the brief here (`reels-brief.md`), filming and editing by the **Video Director** |
| **Story frames** | Every post day: a teaser, a poll, a link sticker to the opt-in | 1080x1920; keep text out of the top and bottom 250 px (a community convention, not a Meta rule [press: various guides, n.d.]) |
| **Facebook Page post** | The same idea, adapted (`facebook-and-groups.md`) | 1080x1350 (4:5) or 1080x1080 (1:1) |

**Off camera.** A builder who will not appear on camera is never pushed and never offered an avatar. The weekly Reel becomes a **voice-over** Reel (their voice over their own photos or work footage), a **hands-and-screen** Reel (their hands, desk or screen while they explain), or a **text-on-video** Reel with no talking (on-screen text over their own footage). Each is still original and still the builder's own voice or work. Or the builder chooses no Reels, and the calendar puts a carousel in the Reel slot.

**Slide 2 stands on its own.** Instagram may show a carousel again starting from its second slide [press: Uppbeat write-up of an interview with Instagram's head, Nov 3, 2026], so slide 2 has its own headline and makes sense without slide 1.

**Text stays inside the 3:4 safe area.** The profile grid crops thumbnails to 3:4 at the center [press: Business Today, Jan 20, 2025], so a 4:5 image keeps every word inside the center 3:4 crop.

**Readable on a phone:** large type, high contrast, one idea per slide, at most about 12 words in a headline.

**Alt text for every image and every slide** [Meta official: Instagram Help, alt text, n.d.]: one plain sentence that starts with the words on the image, then says what it shows; no "Slide 2:" label (Instagram says which slide it is) and no colors, typefaces or layout, which the checker marks as a LOOK. Stories have no alt text field, so their key words go in the caption [Meta official: Instagram accessibility announcement, Nov 28, 2018].

**No stock photos, no borrowed images, no AI picture by default.** An AI-made picture only when the builder asks and pays (`provider-signup.md`), with the AI label reminder when it looks real (`account-safety.md`).

## 4. Hooks: three options every time

Instagram tells creators to hook the viewer in the first 3 seconds [Meta official: Instagram creators blog, Aug 2022, updated Apr 2023]. For every post, write three hooks at different strengths and let the builder choose:
- **A. The question or curiosity gap:** "Why do good résumés get no replies after 50?"
- **B. The plain bold claim:** "Your résumé is not the problem. Your first line is."
- **C. The story start:** "Last spring a client sent 80 applications and heard nothing."

Each hook works as slide 1, as the Reel's on-screen text, and as the caption's first line. One topic per hook, in the buyer's words.

## 5. The caption

- **The first line restates the chosen hook** with the topic's key words; Instagram says keywords belong in the caption [Meta official: Instagram creators blog, Aug 2022, updated Apr 2023].
- **At most 2,200 characters** (widely reported limit [vendor: Metricool, n.d., a 2026 page]). Most captions are much shorter; a long story caption goes through Halbert.
- **At most 5 hashtags, specific, at the end** [press: Social Media Today, Dec 18, 2025]. Hashtags tell Instagram what a post is about; they are not a reach trick [press: Social Media Today, Feb 2025 and May 2025].
- **No "link below", "link in caption" or "click the link".** Caption links are not clickable for most accounts [press: PetaPixel, Mar 16, 2026]. Say "link in bio", "DM me", or use a Story link sticker. On Facebook the link goes in the first comment, and the caption may say "link in the first comment" only when the first comment holds it; any other "link below" wording is out on both platforms.
- **One call to action, soft,** in most posts: "Save this for your next application", "Send this to a friend who is starting over", "DM me if this is you".
- Written through **Kern** (`kern-framework.md`): one person to one person, specific, calm. Never: capitals for emphasis, urgency, scarcity, countdowns, or anything that reads like a growth creator.
- **Draft label:** every draft carries "draft, edit before posting" and lists the facts it used from the story bank.

## 6. The shareability check

Sends per reach is the signal Instagram's head names most for reaching new people [press: Social Media Today quoting Adam Mosseri, Jan 22, 2025; Uppbeat write-up, Nov 3, 2026]. Every post carries one line: **"Who would they send this to, and why?"** A good answer names a person and a reason: "A friend who just got laid off, because slide 4 is the script for the first call." If there is no good answer, the post is not ready. People pass a post on when it makes them look helpful, says what they already think, settles an argument, or names a feeling they could not put into words.

## 7. Originality and the value-to-offer rotation

**Original only.** Instagram and Facebook hold back accounts that mostly repost others' work [press: TechCrunch, Apr 30, 2026; Meta official: Meta newsroom, Mar 13, 2026]. Every post is built from the builder's own stories, photos, opinions and permitted client wins. Never reposts, quote cards of other people's words, screenshots of other posts, or "via @someone" content.

**Mostly value.** An offer post (a direct invitation to buy or book) goes out at most about one in ten posts unless the builder chooses otherwise; `social_log.py next-kind` keeps the count. The bio and the soft call to action do the selling the rest of the time.

**Winners.** Posts that did well on scorecard day (saves, sends, DMs started) are copied to `social/winners/` with a line on why; the next drafts read them first and borrow the shape, never the words.

## 8. Comment-keyword offers (the policy)

The one rule for the whole AI Momentum Studio on Instagram and Facebook:

- **Instagram only.** Never on Facebook.
- **At most one post in four** carries a keyword ask. The window rolls: in any four Instagram posts in a row, planned or logged, at most one asks for a comment keyword. `social_check.py` checks this against `social/log.json`.
- **Only for a real resource** that exists today, from **Lead Capture** §7 or one the builder already has, named in the post ("my 5-day career change guide").
- **The first DM asks a question or offers a button** ("Want the guide? Tap Yes"). A comment alone does not open the 24-hour messaging window; the person's reply does [Meta official: Instagram Platform, Private Replies, n.d.; GoHighLevel official: Instagram DM action article, n.d.].
- **The resource goes out after the person replies,** within 24 hours of their reply.
- **One private reply per comment, within 7 days** [Meta official: Instagram Platform, Private Replies, n.d.]. No sequences to people who never answered.
- **Tell commenters to check Message Requests:** DMs to people who do not follow the account land there [Meta official: Instagram Platform, Private Replies, n.d.].
- Bait is refused, always: "comment YES if you agree", "tag 3 friends", "type 1 if". Instagram said genuine lead offers are not bait, but asks made only to game reach are [press: Social Media Today quoting Instagram, Jun 2024].

Builders sending by hand follow the same shape: one helpful message, then wait. GoHighLevel builders build the workflow from `ghl-setup.md`.

## 9. Facebook

The same idea, adapted for a Page: a plainer caption, no comment-keyword ask, and the link in the first comment when the post needs one [press: TechCrunch, Dec 17, 2025, on Facebook's link-post test]. Groups mode is for useful answers in groups the builder's buyers already join, never a link drop. Details in `facebook-and-groups.md`.

## 10. The post gate (before the builder sees a draft as ready)

Show the gate filled in under every draft. A draft that fails a line is fixed before the builder sees it. `social_check.py` checks the lines it can read for; it is a backstop, not the gate itself. It catches common shapes; new wording can get past it, so these rules come first. Resolve every `promise` LOOK it prints before the post is approved: reword the line, or confirm in one sentence why it is not a promise of a result.

**Truth and permission**
- [ ] Built on the builder's own story, photo or opinion (named in the draft notes); nothing invented
- [ ] Every number and name traceable to the file or the story bank
- [ ] A client story only with `social` scope in the Proof Engine; any relationship disclosed; a typical result beside a standout one
- [ ] No §18 never-say claim, no §1 retired line or paraphrase, no open offer element unless confirmed this session
- [ ] No promise of followers, reach, income, clients or results
- [ ] Every `promise` LOOK from the checker resolved: reworded, or one sentence on why it is not a promise

**Craft**
- [ ] On one pillar; one topic; the buyer's words
- [ ] Three hooks offered; the chosen one is slide 1 and the caption's first line
- [ ] Slide 2 stands on its own; text inside the 3:4 safe area; readable at phone size
- [ ] Alt text for every image and slide
- [ ] The shareability line filled in
- [ ] Kern checks pass; draft label and facts list present

**Platform**
- [ ] At most 5 hashtags; at most 2,200 characters; no "link below"
- [ ] No bait; a keyword ask only per §8
- [ ] Offer posts within the rotation
- [ ] AI label reminder if a realistic AI picture is used

## 11. The calendar

`social/calendar.md`: four weeks ahead, the chosen number of posts a week plus the weekly Reel (or the carousel in its slot when the builder chose no Reels), each with the pillar, the target awareness stage (§12), the format, the story it uses, value or offer, keyword or not, the planned day, and its status (idea, drafted, approved, posted with link). The builder posts by hand, or approves the week for GoHighLevel Social Planner, then tells the skill "I posted it".

## 12. The awareness stage: who each post is for

Eugene Schwartz's five awareness stages (*Breakthrough Advertising*), used the way Positioning, the Copy Engine and Ad Studio use them. Phase 0 reads §2 *Awareness stage* (where most of the builder's buyers start) and, when §4 holds them, *Belief to move* and *Market sophistication*. The stage never changes a claim; it changes which true thing a post says first.

**Most organic reach is cold.** Most people who see a post do not follow the builder yet, and many do not see their situation as a problem. So the pillars and the weekly plan lean on naming the situation and naming the problem. Followers, story viewers and people already in the DMs are the warmer stages.

| Stage | Where the reader is | The post leads with | What they need to come to believe | Fits |
|---|---|---|---|---|
| Unaware | Does not see the situation as a problem yet | A moment from their own week they recognize, in their words | That the situation is a problem, and it has a name | Know-how, personal; a soft call to action (save, send) |
| Problem-aware | Feels the problem, has not found a way out | The problem in their words, and that it can be solved | That it can be solved, and not by trying harder at what they already do | Know-how, personal; the earliest stage for a keyword post |
| Solution-aware | Knows ways to fix it and is comparing them | Why this way, not the others they tried | That this kind of solution fits them better than the others | Know-how (the method), proof, keyword posts |
| Product-aware | Knows the builder and the offer, not yet sure | Proof, and what working together looks like | That it will work for someone like them, and the risk is covered | Proof, behind the scenes |
| Most aware | Ready, waiting for a reason or the next step | The offer and the next step | That now is the time, and what to do next | Offer posts |

The fourth column is the belief to move, as the Positioning session words it; when §4 holds the builder's own sentence, use it for their main stage.

**The weekly mix, a starting point, not a rule:**
- **Most posts** for unaware and problem-aware readers: name the situation, then the problem and that it can be solved.
- **Some posts** for solution-aware readers: the method, and why it differs from what they tried.
- **Few posts** for product-aware and most aware readers: proof, how working together goes, the offer.
- In a three-post week that is usually two cold posts (unaware or problem-aware) and one warmer post.
- **Offer posts** (§7, about one in ten) are for product-aware and most aware readers. **Comment-keyword posts** (§8) are for readers who already feel the problem and want help: problem-aware at the earliest, usually solution-aware. Neither goes in a post aimed at unaware readers.
- **Story frames** reach mostly followers, so they can be a step warmer than the post: the link sticker to the opt-in is for them.

**Each planned post carries a target stage:** in `calendar.md`, and optionally as `"stage"` in the post file (`todays-post.md` §2). The hook, slide 1 and the caption's first line lead with what that stage needs. The checker never requires the field; a post marked `unaware` that is an offer post or carries a keyword ask gets a `stage` LOOK, and so does a value it does not know.

**§2 has no stage:** never block on it. Plan with the mix above, since organic reach is mostly cold anyway, and once the pillars are on screen ask once: "Where do most of your buyers start: they don't know they have the problem, they know the problem, they're comparing solutions, they know you, or they're ready to buy?" Use the answer for this session, and suggest the **Ideal Client Avatar** session to record it in §2.
