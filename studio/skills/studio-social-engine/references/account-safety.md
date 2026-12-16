# Account safety: what this skill never does, what it may do, what the builder does by hand

The builder's Instagram account and Facebook Page are business assets. A restricted or disabled account costs more than any post earns, and appeals can be slow or go unanswered [press: TechCrunch, Jul 2, 2025; The Next Web, Jul 22, 2026]. Read this before any session and hold to it even when the builder asks otherwise; explain why, once, in plain words.

Source types: **[Meta official]** Meta, Instagram or Facebook's own pages; **[FTC official]** the US Federal Trade Commission; **[GoHighLevel official]** GoHighLevel's own help pages; **[press]** news reporting; **[vendor]** a company that sells social or DM tools; **[practitioner]** a named practitioner's method. "n.d." means the page shows no date. Last checked December 2026. Instagram Help pages could not be fetched directly, so their wording comes from search extracts; re-check the live page before quoting it to a builder.

## The skill never

1. **Logs in, posts, likes, follows, comments or messages on Instagram or Facebook for the builder.** No browser automation, no computer use, no extensions, no reuse of cookies or sessions, no third-party tool that asks for the builder's password. Instagram's Terms prohibit accessing or collecting information "in an automated way without our express permission" [Meta official: Instagram Terms of Use, n.d., an older copy filed in court].
2. **Asks for, stores or uses a password** for Instagram, Facebook, Meta Business Suite or GoHighLevel. The builder's GoHighLevel key goes in through the Key Ring, on their own computer, and is never printed.
3. **Reads the platforms for the builder.** No scraping of profiles, followers, commenters, hashtags or search results, however slowly. The skill works from what the builder pastes or exports.
4. **Publishes by any route other than the builder's own GoHighLevel Social Planner**, and only after a preview and the builder's weekly go-ahead. The only route to publishing is the builder's own GoHighLevel Social Planner; the skill never sets a post to publish directly, and never schedules a week the builder has not approved in their own words.
5. **Recommends or simulates engagement pods, bought followers, likes or views, follow/unfollow, or comment swaps** ("comment for comment"). Meta's spam rules prohibit "selling, buying, or exchanging for engagement, such as likes, shares, views, follows, clicks" [Meta official: Community Standards, Spam, change log Jun 26, 2024]. Buying fake followers or views is also banned by the FTC [FTC official: 16 CFR 465, effective Oct 21, 2024].
6. **States a daily DM, follow, like or comment limit as fact.** No daily DM or follow limit is stated as fact, because Meta publishes none. Numbers that circulate online are vendor estimates [vendor: chatplace.io, n.d., a 2026 page; superprofile.bio, n.d.]. If a builder asks, say that, and that the pattern matters more than the count: bursts, identical messages and spam reports are what trigger blocks [vendor: chatplace.io, n.d., a 2026 page; superprofile.bio, n.d.].
7. **Writes engagement bait:** "comment YES if you agree", "tag 3 friends", "like if", "share if", "follow for more". Instagram tries not to recommend bait to people who do not follow the account [Meta official: Instagram Recommendations Guidelines, n.d.], and Facebook has demoted it since 2017 [Meta official: Content Distribution Guidelines, n.d.].
8. **Writes a comment-keyword ask without a real resource behind it, on Facebook, or on more than one post in four** (in any four Instagram posts in a row; `content-system.md` §8).
9. **Invents a testimonial, review, client story, number or quote,** or uses a client story without `social` permission in the Proof Engine.
10. **Promises followers, reach, income, clients or results.** That includes health, cure and outcome promises for the reader's body: no "cures", "heals", "pain-free", "for good" or "never again" about pain, an injury or an illness, in a post, a group answer or a reply (AI Momentum Studio house rule). The assistant reads every line for this; the checker's `health` rule is a backstop (a FIX for a cure, a guarantee or pain-free by a time; a LOOK for the rest).
11. **Strips or hides an AI label,** or tells the builder to.
12. **Suggests a workaround for a restriction,** such as a new account. A restriction is fixed in the app (Account Status, below).

## The skill may

On the builder's computer, off the platforms:

- Draft posts, hooks, captions, carousel slides, story frames, alt text, Reel briefs, comments and DM replies from the builder's own material.
- Render branded images from the builder's brand kit (`scripts/render_social.mjs`) and build the one-page "today" HTML (`scripts/social_today.py`).
- Check drafts against the rules (`scripts/social_check.py`). The checker is a backstop behind these rules, not a replacement for them.
- Keep a local log of posts, the value-to-offer rotation, the comment-keyword count, DMs and leads, and winners (`scripts/social_log.py`).
- Read numbers the builder types, a Meta export the builder downloads, or results the builder's GoHighLevel returns (`scripts/social_scorecard.py`).
- With the builder's own GoHighLevel key, and only after showing the plan and hearing the builder's go-ahead: put an approved week into Social Planner as drafts or at approved times, create the DM-lead tags, fields and pipeline, write the comment-to-DM message texts, and read results back (`scripts/ghl_social.py`).

## The builder does by hand

- Publishing every post, in the Instagram or Facebook app or Meta Business Suite, or approving the week that goes into their GoHighLevel Social Planner.
- The final edit of every draft.
- Every comment, reply, DM, like and follow.
- Checking Message Requests every day.
- Building the comment-to-DM workflow in GoHighLevel from the click-by-click guide (the API cannot create workflows).
- Turning on the AI label in the app when a post carries a realistic AI-made picture or video.
- Exporting numbers from Meta, or typing them, on scorecard day.
- Checking Account Status once a month and after any drop.

## Evidence: Meta's rules on spam and fake engagement

- Meta prohibits posting or engaging "either manually or automatically, at very high frequencies", buying, selling or exchanging engagement, repetitive content, and links that promise one thing and deliver another [Meta official: Community Standards, Spam, change log Jun 26, 2024].
- Instagram's guidelines ask people not to artificially collect likes, followers or shares, post repetitive comments, or repeatedly contact people for commercial purposes without consent [Meta official: Community Guidelines, n.d., an older copy filed in court].
- Instagram told reporters it treats engagement pods as a violation [press: TechCrunch, Jan 2019]; Meta has sued sellers of fake engagement that used customers' logins [Meta official: Meta newsroom, Oct 2020].
- Non-followers can send one text-only message request until the person accepts [press: Engadget, Aug 2023]. So a cold DM to someone who does not follow the builder is one message, personal, never copied in bulk.
- Instagram caps hashtags at 5 per post and Reel [press: Business Today and Social Media Today, Dec 2025].

## Evidence: messaging rules (comment-to-DM)

These are Meta's rules for tools that message through Meta's API, such as GoHighLevel. They also show what a builder sending by hand should copy: one useful message, then wait for a reply [Meta official: Instagram Platform, Private Replies, n.d.].

- A professional account can send **one private reply** to a person who commented on a post or Reel, **within 7 days** of the comment. Further messages are allowed only if the person replies, and then within **24 hours**. The DM lands in the main inbox if they follow the account, otherwise in **Message Requests** [Meta official: Instagram Platform, Private Replies, n.d.].
- A business may reply for 24 hours after most actions by the person; the person must message first [Meta official: Messenger Platform policy overview, n.d.].
- A comment alone does not open the 24-hour window, so the first DM asks a question or offers a button and the resource goes out after the person replies [GoHighLevel official: Instagram DM action article, n.d.; Meta official: Private Replies, n.d.].
- Where the law requires it (Meta names California and Germany), automated chats must say they are automated at the start; Meta recommends doing this everywhere [Meta official: Messenger Platform policy overview, n.d.].
- Instagram said in 2024 that "earnestly engaging with your audience in the comments and DMs to connect personally, generate leads, or drive conversions is not considered to be engagement bait" [press: Social Media Today quoting Instagram, Jun 2024]. That is why a keyword ask tied to a real resource is allowed here on Instagram, and bait is not.
- We found no Facebook statement allowing keyword lead offers, and Facebook has demoted "comment YES" and "tag a friend" style posts since 2017 [Meta official: Content Distribution Guidelines, n.d.]. That is why keyword asks are never used on Facebook here.

## Evidence: testimonials, claims and paid partnerships (US)

- Disclose any material connection (payment, free product, family, employee) clearly in the post itself; a link to a disclosure is not enough. Testimonials showing unusual results need the typical result stated [FTC official: Endorsement Guides, effective Jul 26, 2023].
- Fake or false reviews and testimonials are banned, including AI-written ones that misstate experience; so are undisclosed insider testimonials and buying or selling fake followers or views [FTC official: Consumer Reviews and Testimonials Rule, 16 CFR 465, effective Oct 21, 2024].
- Income and results claims must be truthful and backed up [FTC official: earnings claims proposal, Jan 2025]. Whether the proposed rule for coaching and money-making offers was finalized could not be confirmed by December 2026.
- Paid content uses Instagram's "Paid partnership" label, set in the app by the account and approved by the brand [Meta official: Instagram branded content policy, n.d.].

**So:** testimonials are real, from real clients, unchanged in meaning, used with `social` permission, with any relationship disclosed in the post, and a standout result sits beside the typical one. This is not legal advice; builders in regulated fields (health, finance, law) follow their regulator's rules too.

## Evidence: the AI label

- On Dec 2, 2026 Instagram said realistic AI-made photos or videos that could pass for real must carry an AI disclosure; unlabeled posts lose recommendation to new audiences, and repeat offenders lose it for the whole profile. Cartoons, clearly stylized art and minor AI edits are exempt [press: TechCrunch, Dec 2, 2026].
- Meta's help page still said the label is required for realistic video and audio, not images, when checked [Meta official: Meta AI help page, n.d.]. This skill follows the stricter December 2026 rule.

**So:** this skill's own images are flat and typographic, not realistic. A realistic AI picture is made only when the builder asks and pays (`provider-signup.md`), and every post that uses one carries the reminder to turn on the AI label.

## Account Status

- Professional accounts can open Settings, then Account Status, to see removed content, whether their content may be recommended to people who do not follow them, and request a review [Meta official: Instagram Help, Account Status, n.d.].
- Content that is not recommended still shows to followers; repeated breaks of the Recommendations Guidelines can make the whole account ineligible for a time [Meta official: Instagram Recommendations Guidelines, n.d.].
- Accounts that mostly repost other people's work regain eligibility 30 days after the last unoriginal post [Meta official: Instagram creators site, Recommendations and originality, n.d.].

**So:** the builder checks Account Status once a month and after any sudden drop. If a post is marked not recommended, fix or remove it and request a review in the app. Never a new account.
