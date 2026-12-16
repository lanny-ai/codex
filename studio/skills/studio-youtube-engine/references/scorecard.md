# The scorecard: the builder's own numbers, every four weeks

The review answers one question: are buyers' questions finding these videos, and are viewers taking the one step? It reads the builder's own numbers for a period, says where each came from, and compares each video only with the builder's own earlier videos. Platform facts carry their source type and date (`platform-facts.md` explains the tags). Last checked December 2026. Everything untagged is AI Momentum Studio practice.

## 1. What it reads, per video

| Number | Why it is here | Where it comes from |
|---|---|---|
| Search terms | Are buyers' questions finding the video | Typed, or a search terms export |
| Views from search | The same, as a count | Typed, or a traffic source export |
| Impressions and impressions click-through | Is the title and thumbnail earning the click | Typed, or the export |
| Average view duration, and where viewers leave | Did the video deliver, and did viewers reach the ask | Typed, or the export; the place they leave is a typed note read off the retention graph |
| Engaged views | The honest count of people who watched | Typed, or the export |
| Views | Shown, labeled "counts every start" | Typed, or the export |
| New and returning viewers | Is an audience coming back | Typed, or the export |
| Sign-ups and calls from the tagged link | The result that counts | Typed. They are not in YouTube: the builder counts them in their email or booking tool, by `utm_content`, which is the pack id, when that tool shows it |

- **Counting sign-ups and calls.** Whether the builder's email or booking tool shows the tag on a link is not something this skill knows: confirm on your screen. Where it does not, the fallback is to ask: the builder adds one question to the booking form or asks on the call, "Where did you find us?", and types the count. Never say the tag will show up there.
- Every number on the card is labeled `typed`, `export` or `log`. The log supplies what was published and when.
- What nobody recorded reads "not recorded". It is never shown as zero.
- **Subscriber count is never a goal here.** A subscribers column or key is listed as "not used; subscriber count is never a goal here" and is never read into the card.
- Where each number sits in YouTube Studio: the page is called Insights or Analytics, and a video has its own page under Content. The tab names change, so confirm on your screen [AI Momentum Studio research, Dec 2026: tab names not pinned; the builder trusts the screen].

## 2. Typed numbers always work

The builder reads the numbers off the screen and says them; write them to `youtube/scorecards/typed-<from>-to-<to>.json`. Every key is optional.

```json
{"videos": {"2027-01-05-kitchen-remodel-cost": {
   "search_terms": ["kitchen remodel cost", "how much is a new kitchen"],
   "views_from_search": 120, "impressions": 1200, "click_through": 4.2,
   "average_view_duration": "3:10", "leaves_at": "02:10, right after the price table",
   "engaged_views": 300, "views": 520, "new_viewers": 200, "returning_viewers": 40,
   "signups": 3, "calls": 1}},
 "channel": {"views_from_search": 300, "click_through": 4.0, "average_view_duration": "2:50"}}
```

`click_through` is a percentage (4.2 means 4.2%). `average_view_duration` is minutes and seconds, or seconds. `channel` holds the whole-channel figures for the period, for the Studio File line. A typed number wins over an export. A value that is not a number, is below zero or is above any sane ceiling is refused calmly as a typing or export mistake, and nothing is written.

## 3. The export

The builder can download a table from YouTube Studio and drop it in `youtube/exports/`. The exact header names of that file are **not confirmed**: no real export was available when this was written, so the reader has never been run against one. It is a tolerant reader: it is driven by the header row and guesses nothing. Say this to the builder before the first export, and remind them that typed numbers always work.

- Run `python3 <skill>/scripts/yt_scorecard.py inspect youtube/exports/<file>.csv` first. It lists the columns it reads, the columns it does not use, the columns it has no rule for, and how many rows it can tie to a video. It changes nothing.
- A column is read only when its header is one the script knows. The names it knows are likely ones, listed in `COLUMNS` at the top of `yt_scorecard.py`: a column naming the video (Content, Video, Video title, Title), Impressions, Impressions click-through rate, Average view duration, Engaged views, Views, New viewers, Returning viewers, Search term, Traffic source.
- A column it does not know is reported as not read. Type that number instead.
- A row is tied to a video by its title, its YouTube id (kept when the link is logged with `yt_log.py published --url-file`), or its pack id. A row that matches nothing is counted and left out. The table's Total row is left out. A Total or Subtotal row that belongs to one video (it carries the video's title or id) is used in place of that video's other rows, which are never added to it, and only when its counts equal those rows added up; when they do not match, none of that video's numbers are read from the file.
- A search terms table or a traffic source table belongs to one video when the file name holds that video's id (`youtube/exports/2027-01-05-kitchen-remodel-cost-search.csv`); otherwise it is read for the whole channel.
- It reads commas, semicolons or tabs, any line ending, and the encodings spreadsheets save.
- **A number is right or it is absent.** "4,2", "4.2%" and "4,2 %" all read as 4.2, whatever separates the columns. Left out, and named in `inspect` and in the card: a number that can be read two ways (a duration written 1,234); a cell that is there and is not a number ("1.2K", "4m 12s", a duration with a decimal mark); and every row whose cell count differs from the header's (a comma written without quotes does that), which reads "N rows did not line up with the headers and were left out". No row is ever shifted to fit. Nothing is guessed: type that number instead.
- **A cell a spreadsheet program may have rewritten is read and named:** a duration over an hour (4:12 saved again as 4:12:00), a duration under five seconds, a click-through under 0.1% written with its percent sign, a count written 1.000. When the card names one, compare it with YouTube Studio and type the number if it differs.
- **Digits with a space or an apostrophe between them** are a number only when the mark sits in front of groups of three digits: "1 234", "1'234", "1 234,5". "1 2", "12 34", "4 2" and "3 10" are left out and named, never joined.
- **A click-through between 0 and 1 with no percent sign** ("0.125" under "Impressions click-through rate (%)") could be a fraction or a percent, 12.5% or 0.125%. It is left out and named. With its percent sign ("0.5%") it is read.
- **Numbers that cannot be true together are left out and named:** more engaged views than views in one row, a click-through above 100 (the file is refused), and, for a long video whose pack gives `length_minutes`, an average view duration longer than that length. A row like that usually has its cells under the wrong headers.
- **A header with a qualifier in parentheses is not the plain column.** "Views (%)", "Views (last 48 hours)" and "Average view duration (minutes)" are listed as not read. Only "(%)" on the click-through header is taken as part of its name.
- **A Date column is read.** When a card is made, rows dated outside the card's period are left out, counted and named. A row whose day cannot be read (write it 2027-01-05) is never added up: the numbers that depend on it are left out and named.
- **Two tables in one file.** A second header row ends the reading. Only the first table is read, the rows from the second header down are counted and named, and nothing is ever added across the two. Save the second table as a file of its own.
- **One row per video.** When a file holds several rows for one video (one row per day), `inspect` says so. The counts (views, engaged views, impressions) are added up where every row has a readable number; click-through, view duration and viewer counts cannot be added up honestly, so they are left out and named. The same goes for a search terms table and a traffic source table with one row per day: the views of each term or source are added up, and views from YouTube search are left out and named when one of its rows cannot be read. Use the table with one row per video, or type those numbers.
- **Two export files that disagree.** When two files give different numbers for the same video, neither is kept and the card says so. A typed number always wins.
- The export's own date range is not read, apart from a Date column on its rows. Export the same dates as the period.
- A period that is not over is written with a note that says so; one that has not started is refused. Weekly sign-ups in the log count only for weeks that lie wholly inside the period; a week that is only partly inside is named in the card.

## 4. Running it

`python3 <skill>/scripts/yt_scorecard.py period --from 2027-01-04 --to 2027-01-31 --typed youtube/scorecards/typed-2027-01-04-to-2027-01-31.json` (add `--export FILE` for each export). It writes `youtube/scorecards/2027-01-04-to-2027-01-31.md` and `.json`. Read the card with the builder one video at a time.

## 5. Compared only with the builder's own videos

- Each video is set beside the middle value of the builder's own earlier videos of the same kind, long with long and Shorts with Shorts. The card calls it "your usual"; it never uses a statistics word.
- A comparison is made only once three earlier videos have that number. Until then the card says "not enough of your own videos yet".
- No outside benchmark is used. No reputable one exists for retention, description clicks or views that become leads (`platform-facts.md`, the honest timeline).
- The one outside figure on the card is the click-through range, worded as what YouTube reports and never as a target.
- Plan on 6 to 12 months and 30 to 50 videos before judging. Nothing here promises a result.

## 6. At most one thing to change

The card names one change or none, read from the newest long video that has a comparison:

- Click-through above the builder's usual and view duration below it: make the first 30 seconds pay off the title sooner.
- Click-through below it: rewrite the title options and the thumbnail brief on the next video.
- View duration below it: tighten the first 30 seconds.
- Views from search below it: put the buyer's question in the title in their own words.

Otherwise the card says there is nothing to change and to keep the rhythm. Leave alone what is working. A video the builder is glad of is kept with `yt_log.py winner --id <id> --why-file youtube/inbox/why.txt`.

## 7. The Studio File line

`yt_log.py file-lines` reads the newest scorecard for the *YouTube last 4 weeks* line: views from search, click-through and average view duration. When the scorecard's dates are not the same four weeks, the value is printed with the scorecard's own dates. A value nobody recorded prints "not recorded", never zero. The script never edits the Studio File.

## Evidence: the numbers

- Since August 24, 2026 a view counts from the first frame on every format, and the older, stricter number is called engaged views [YouTube official: YouTube blog, Engaged views explained, Aug 19, 2026].
- Half of all channels and videos have an impressions click-through rate between 2% and 10%; small and new channels swing more widely [YouTube official: Help, Impressions and click-through rate, read Dec 2026].
- High click-through with a low average view duration is how YouTube itself describes clickbait [YouTube official: Help, Impressions and click-through rate, read Dec 2026].
- Subscriber count is not the active audience [YouTube official: Help, Recommendations myths, read Dec 2026].
- The desktop Analytics page in YouTube Studio was renamed Insights on November 13, 2026 [YouTube official: Help, YouTube Studio Insights, read Dec 2026].
- The header names of a YouTube Studio export were not checked against a real file [AI Momentum Studio research, Dec 2026: not confirmed; run inspect and confirm on your screen].

**So:** engaged views over views, the click-through range only as what YouTube reports, never as a target, and the builder's own earlier videos as the only comparison.
