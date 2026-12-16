# The weekly scorecard

Once a week, on the builder's scorecard day, the skill counts what happened and names at most one thing to change. It counts conversations, sign-ups and calls, not followers. Follower count is never a goal here, and no follower target is ever set.

Platform facts carry their source type and date (`platform-principles.md` explains the tags). Last checked December 2026. Everything untagged is AI Momentum Studio practice.

## 1. What it counts

| Number | What it is | Where it usually comes from |
|---|---|---|
| Posts (feed) | feed posts published this week, Reels not included | the log (`social_log.py post`); the Meta export when it lists more posts than the log, labeled "export (more posts than the log)" |
| Reels | Reels published this week, counted on their own row | the log (a post logged with `--format reel`), or typed as `reels` |
| Reach | accounts that saw the posts; information only, never a target | the Meta export, GoHighLevel, or typed |
| Saves | times the posts were saved | the Meta export, or typed |
| Shares or sends | times the posts were shared or sent in a DM | the Meta export, GoHighLevel, or typed |
| Profile visits | visits to the profile from the posts | the Meta export, or typed |
| Link clicks | taps on the bio link or a story link | the Meta export, or typed |
| DMs started | new conversations this week | the log (`social_log.py dm add`), or typed |
| Messages answered within 24 hours | of the conversations started this week | the log |
| Sign-ups | people who joined the opt-in from social | typed (from the email list or the contacts in GoHighLevel) |
| Calls booked | calls booked from a social conversation | the log (`dm stage ID call-booked`), or typed; "not tracked" when the builder does not move leads with `dm stage` |

## 2. Where each number comes from

Every number on the card says where it came from, in its own column:
- **typed:** the builder typed it into `social/manual/<week>.json`, from what Instagram or Facebook shows on screen.
- **export:** a CSV of post results the builder downloaded from Meta and saved in `social/exports/`. The scorecard finds the columns by name (Date or Publish time, Reach, Saves, Shares, Profile visits, Link clicks, Permalink, Description), in any order, and reads only the rows dated in the week. Meta's export screens and column names change, so check a new file first with `social_scorecard.py inspect social/exports/<file>.csv`. A file with no post in the week is refused.
  - It reads commas, semicolons or tabs between columns; UTF-8 with or without a byte order mark, UTF-16, or a Windows code page; and any line endings. Column names in another language are not read: switch Meta Business Suite to English, or rename the columns.
  - Dates: year-month-day (2026-12-08), month names (Dec 8, 2026) and day.month.year (08.12.2026) read one way. Slash dates are read the way the file itself shows: a first number over 12 means day first, a second number over 12 means month first. When nothing in the file shows which (08/12/2026 could be August 12 or 8 December), the builder can say with `--dates mdy` (month first, US style) or `--dates dmy` (day first). Without it, the scorecard reads month first when the Studio File says the builder is in the US, day first when it names another country, and month first with a note when it names no country; the note says how to switch. A file that writes dates both ways, or a `--dates` choice the file contradicts, is refused with a plain message: set the date column to year-month-day in a spreadsheet and save it as CSV.
  - Numbers: 1,234 and 1.234 are thousands; 1.5k and 2,3k are 1,500 and 2,300. A negative number or a cell that is not a number is left out of the totals, with a note naming it.
- **GoHighLevel:** the results file `ghl_social.py results` writes (`ghl-setup.md`). It lists every number GoHighLevel did not return, for the builder to type. A results file that says it came from another tool is refused; type those numbers instead.
- **log:** counted from `social/log.json`.

GoHighLevel (beta) returns only posts, reach and shares. Everything else is typed, exported or counted from the log.

### Where to find each number

The card prints this same list under "Where to find each number", so the builder sees it where they type. These are the usual places, marked general: Instagram and Facebook move their screens often, and the research names no tap-by-tap path, so look in your app's insights rather than following exact taps.
- **Posts and Reels:** your profile grid; the log counts the ones you told your assistant you posted.
- **Reach, saves, shares or sends, profile visits, link clicks:** in your app's insights, for each post.
- **DMs started and messages answered:** the log, from the conversations you logged with your assistant.
- **Sign-ups:** your email list, or your contacts in GoHighLevel.
- **Calls booked:** your calendar, or the log when you tell your assistant a call was booked.
- **The Meta export:** Meta Business Suite or Insights can export your post results as a CSV file. Save it in your social exports folder and tell your assistant, who checks it first.

The assistant moves leads along with `social_log.py dm stage` and checks an export with `social_scorecard.py inspect social/exports/<file>.csv` before using it.

When two places give the same number, the typed one wins, then the export, then GoHighLevel, then the log. One exception: posts come from the log unless the export lists more posts that week, and then the note says to log the missing ones. A number nobody counted shows "not counted", never a zero; in the first week the Last week column says "first week" (nothing to compare yet); calls booked show "not tracked" until the builder moves leads with `dm stage`.

Typed numbers look like this (every key optional):

```json
{"saves": 14, "shares": 6, "profile_visits": 40, "link_clicks": 5, "dms_started": 4, "signups": 2, "calls_booked": 1}
```

Key names may be written in any case or with spaces ("Profile visits"). Each value is a whole number; a fraction, a negative or a word is left out with a note. A "followers" key is left out, with the note "follower count is never a goal here".

## 3. Running it

```
python3 social_scorecard.py week --week 2026-W50 --manual social/manual/2026-W50.json \
    --export social/exports/posts.csv --ghl social/ghl/results-2026-W50.json
```

Only `--log` (default `social/log.json`) is needed; the rest are added when the builder has them. Without `--week`, the card is for the last complete Monday to Sunday week (on a Sunday, the week ending that day). It writes `social/scorecards/<week>.md` and a `.json` beside it, with last week and a four-week trend, the "Where to find each number" list above, and, in the first week of a month, the monthly Account Status check (it is not on the daily checklist).

## 4. Targets: a starting point

There is no reliable public benchmark for these numbers (evidence below), so the card compares the builder with themselves:
- **Posts:** the rhythm the builder chose (3, 5 or 7 a week).
- **Messages answered within 24 hours:** all of them.
- **Everything else:** above the builder's own four-week average, set once there are four weeks of numbers.
- **Reach:** information only.

Targets are a starting point, recalibrated after four weeks. Never present a number as what the builder will get.

## 5. One thing to change

The card names at most one change, in this order: unanswered messages first, then the posting rhythm, then a number well below the builder's own four-week average (shares, then saves, then DMs started), then conversations with no calls. When nothing stands out: change nothing, keep the routine.

## 6. Winners

The card lists the posts with the most saves and shares this week. The builder picks the ones that worked, and the skill saves each to `social/winners/` with a few words on why:

```
python3 social_log.py winner --id 2026-12-08-ig --why-file social/inbox/why.txt   # why.txt: many saves; a plain checklist
```

Before drafting, Today's post reads `social_log.py winners` and starts from the pillar, format or kind of hook that worked, with new material from the story bank. A winner is never reposted as it was.

## 7. Sharing

Only with the builder's yes, and only the four numbers the SKILL.md sharing section names, from a real full week.

## Evidence: benchmarks

- Instagram's head advised watching average watch time, likes per reach and sends per reach [press: Social Media Today quoting Adam Mosseri, Jan 22, 2025].
- Hard evidence on how well comment-keyword offers convert is weak, and one vendor concludes there is no standard benchmark because vendors define conversion differently [vendor: Planoly, n.d.].
- We found no rigorous public study connecting Instagram posting patterns to booked calls for service businesses [AI Momentum Studio research, Dec 2026: no source found]. What converts is a test the builder runs and tracks.
