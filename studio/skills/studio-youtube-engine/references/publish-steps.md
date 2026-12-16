# Publishing by hand: the YouTube Studio steps

The builder uploads, publishes and pins every video with their own hands. This file holds the steps the publish page shows, in the order of the real upload screens, and the steps that come after. Read it when the page is built (Video and Shorts) and, in Log, only section 4.

Platform facts carry their source type and date (`platform-facts.md` explains the tags). Last checked December 2026. YouTube Studio changes its screens often: when a screen does not match a step, the builder trusts the screen, and the step is worded "confirm on your screen".

## 1. The page

`python3 <skill>/scripts/yt_page.py build youtube/packs/<id>.json` writes `youtube/Publish-<id>.html`; the same command takes a Short file. It runs the checker first and writes nothing while a FIX line is left. Every LOOK line still open is shown at the top of the page in plain words, with no rule label.

The page is labeled "Draft, edit before publishing." It holds a copy button for each title option, the description (with the chapters and the tagged link), the tags, the pinned comment and each caption, and the same button again inside each "Paste the ..." step, so the builder does not scroll back up for the words; the thumbnail brief with its one size (16:9, at least 640 pixels wide); the six disclosure answers, each beside the screen where the builder gives it; the steps below; and a last line: then tell your assistant "I published it on YouTube". It is one column with large buttons, so it reads on a phone, and it prints with no buttons. It is a file on the builder's computer and it calls nothing. When the video already has a draft in GoHighLevel Social Planner (`ghl-setup.md`, beta), the page says so in one note: the draft is only a draft, and the altered content answer, the audience setting and paid promotion are still set in YouTube Studio by hand.

Every step line on the page comes from the `STEPS` table in `yt_page.py`, and every entry there carries a source tag from the evidence section below. Never add a step from memory.

## 2. A long video, in screen order

1. **Create, then Upload videos.** Choose the finished video file.
2. **Details.** Paste the title. Paste the description; the chapters and the link are already in it. Upload the thumbnail. Add the video to its playlist. Under Audience, answer the made for kids question.
3. **Show more.** Paid promotion: tick the box only when a third party paid for or gave something toward the video. Altered content: answer yes or no from what is true of the finished video. Paste the tags. Check the comment setting.
4. **Video elements.** Add the caption file. Add the end screen: the next video or a playlist.
5. **Checks.** Read what the screen says about copyright. If it names a claim, the builder stops and tells the session; never suggest a way around a claim (`safety.md`).
6. **Visibility.** Public now, or Schedule with the planned day and time, read as "Tue Jan 5 at 9:00 am". The choice and the click are the builder's.

The disclosure answers on the page are the ones in the pack. The builder still gives each answer on the screen, every time; nothing is carried over for them.

## 3. A Short

The same screens, with these differences:

- The file is the one clean vertical master from the Video Director. A square or vertical video of up to 3 minutes becomes a Short by itself.
- The description holds no web address: a link there is not clickable. The page never says it is.
- There is no thumbnail step, no tags step and no end screen step on a Short's page.

## 4. After it is published

Run `yt_log.py published --id <id>` when the builder says "I published it on YouTube", then walk these, each the builder's own click:

- **The pinned comment.** The builder pastes it as a comment on their own video, then pins it. Where the pin control sits: confirm on your screen. Pinning needs advanced feature access, a level YouTube gives a channel once it has verified the owner or seen enough history (the builder's level is under Settings, Channel, Feature eligibility). Until then the comment is posted without pinning, and a link in it shows as plain text.
- **A channel below advanced access.** The page adds two caveats to the upload steps: the description link shows as plain text, so the video also names the first link on the channel page; and the chapter lines may show only as a plain list of times (confirm on your screen).
- **The playlist.** Check the video sits in it.
- **The end screen.** Play the last 20 seconds once and check it shows what was chosen.
- **A Short's related video.** In YouTube Studio the builder opens Content, opens the Short, and sets Related video to the long video it was cut from, once that long video is public. This needs advanced feature access.
- **The captions.** Read them once and correct names and trade terms.

## 5. The same Short elsewhere

- **Instagram:** the page shows one line: say "Write my Reel" in the Social Engine and give it the hand-off file (`yt_page.py reel`). This skill writes no Instagram caption.
- **TikTok,** only when the Short file holds a TikTok caption: the builder uploads the same clean file in the app by hand and pastes the caption. A business posting about its own offer turns on the commercial content setting and picks "Your brand". Where it sits in the app: confirm on your screen.

## 6. What is not confirmed

Each of these is worded "confirm on your screen" on the page, with no click path:

- Where the channel-wide audience setting sits in YouTube Studio.
- Where the pin control sits on a comment.
- Every tap path inside the TikTok and Instagram apps.
- Whether a link in a pinned comment is clickable (`platform-facts.md`, where links work).

## 7. The calendar page

`yt_page.py calendar` writes `youtube/Calendar.html` and one calendar file, `youtube/YouTube-<yyyy-mm>.ics`, which the builder opens. The file holds the publish days and the film days still to come, with no attendee, no organizer and no alarm, and times with no zone, so each calendar reads them as local time (with no publish time in the plan, a publish day is an all-day entry). Each entry keeps its id when a day moves. Whether a calendar app adds the file on opening or needs an import, and whether a newer file updates the days or adds them again: confirm on your screen. It writes to no calendar. The page is built only when the calendar check has nothing to fix, and that check reads the plan's questions and its publish time too.

## Evidence: the upload screens

- The upload starts at Create, then Upload videos, and runs through four screens: Details, Video elements, Checks and Visibility [YouTube official: Help, Upload videos, read Dec 2026].
- Details holds the title, the description, the thumbnail, the playlist and the audience question; Show more holds paid promotion, altered content, tags, and comments and ratings [YouTube official: Help, Upload videos, read Dec 2026].
- Video elements holds subtitles, the end screen and cards; Checks runs a copyright check; Visibility offers Private, Unlisted, Public and Schedule, and a scheduled video stays private until its time [YouTube official: Help, Upload videos, read Dec 2026].
- Chapters come from timestamps in the description: the first at 00:00, at least three, each at least 10 seconds [YouTube official: Help, Video chapters, read Dec 2026].
- A long video's thumbnail is 16:9, at least 640 pixels wide, JPG or PNG, at most 50 MB [YouTube official: Help, Add video thumbnails, read Dec 2026].
- Custom thumbnails need intermediate access (phone verification); pinning a comment, the related video on a Short and chapters need advanced access, which comes with channel history or with ID or video verification [YouTube official: Help, Feature access, read Dec 2026].
- A long video's description link is clickable only once the channel has advanced feature access, and so are links in comments on a long video [YouTube official: Help, External links, read Dec 2026].
- The altered content answer is given in the upload flow [YouTube official: Help, Disclosing altered or synthetic content, read Dec 2026].
- The paid promotion box is for a video a third party paid for or gave something toward [YouTube official: Help, Paid product placements and endorsements, read Dec 2026].
- Every upload is marked made for kids or not [YouTube official: Help, Made for kids, read Dec 2026].
- An end screen shows in the last 5 to 20 seconds of a video of at least 25 seconds [YouTube official: Help, End screens, read Dec 2026].
- A plain `.srt` caption file is accepted [YouTube official: Help, Supported subtitle files, read Dec 2026].
- A Short's related video is set under Content in YouTube Studio, on the Short itself [YouTube official: Help, Related video on Shorts, read Dec 2026].
- A square or vertical video of up to 3 minutes is a Short, with no setting to switch [YouTube official: Help, Three-minute Shorts, read Dec 2026].
- Links in a Short's description and comments are not clickable [YouTube official: Help, External links, read Dec 2026].
- Comment settings per video are None, Basic, Strict and Hold all [YouTube official: Help, Comment settings, read Dec 2026].
- On TikTok a business posting about its own offer turns on the commercial content setting and picks "Your brand" [TikTok official: Content Sharing Guidelines, read Dec 2026].
- A connection to a brand is said in the video itself, not only in the description [FTC official: Endorsement Guides, What People Are Asking, read Dec 2026].
- The channel-wide audience setting path, where the pin control sits, and every TikTok and Instagram tap path were not verified [AI Momentum Studio research, Dec 2026: not confirmed; confirm on your screen].
- Checking the playlist, replaying the last 20 seconds and reading the captions once are our own after-publish habits [AI Momentum Studio research, Dec 2026: practice].
