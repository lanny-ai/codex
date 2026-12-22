# Making the finished page

`show_page.py` turns a JSON file into one finished page: a large headline, one big picture drawn from the owner's own facts, then the parts they work with. You write the words and the facts. The script does all of the design, so write no HTML or CSS.

**When.** At the end, once the content is agreed. A chat with no folder gets the content in chat as today.

**The script.** It needs a terminal and Python 3.9 or later. If it is not on the computer yet, save it once:

Set up on this computer: `scripts/show_page.py`

**How.** Write a JSON file beside the other work, then:

```
python3 <this skill's folder>/scripts/show_page.py check page.json
python3 <this skill's folder>/scripts/show_page.py build page.json "Name of the Page.html"
```

(On Windows, `py`.)

Repair every FIX line and check again: each one says where and how. LOOK lines are yours to judge. Open the page and say in one line what is on it. Do not repeat it in chat.

## The file

```json
{"tool": "Weekly Ops Dashboard", "business": "...", "language": "en", "date": "2026-12-22", "status": "Draft",
 "headline": "Two numbers are off, and late starts are behind both.",
 "lede": "One or two sentences: the reason, or what to do.",
 "tone": "bad",
 "figures": [{"label": "Seats", "value": 24, "note": "two sessions", "tone": "good"}],
 "picture": {"block": "scores", "scores": []},
 "sections": [{"block": "moves", "title": "Do this first", "moves": [{"do": "...", "why": "...", "who": "...", "by": "Friday"}]}],
 "foot": "Any limit or source that belongs at the end."}
```

- **language**: `en` or `es`. Write everything in the owner's language.
- **tone**: `good`, `warn`, `bad` or `calm`. It lights the top, so it has to match the news.
- **figures**: none to four, and only numbers the picture does not already show.
- **sections**: two to four is plenty. Each has a `title`, and may have an `intro` and a `note`.

**The headline** is what you found, as a sentence a friend would say: "Nobody can buy anything between $39 and $1,190." Not "Offer Ladder Summary". Under 95 characters.

**Only what is known.** Leave out a number nobody gave you. The page says it is missing. Never fill a gap to make the picture look better.

## Choose the picture

Pick the one that shows the headline. It opens the page. Any of them can also be a section (add a `title`). If two fit, take the one the owner will act on. If the headline has no picture here, use `shift` or `path`, whichever is truer. The examples show the usual fields; `show_page.py fields ladder` prints every one.

| It is about | Picture |
|---|---|
| Offers from cheap to dear, and the gap | `{"block":"ladder","offers":[{"name":"Trial","price":39,"what":"...","leads_up":"..."},{"name":"Starter","missing":true}]}` |
| Where people drop out | `{"block":"funnel","try":true,"stages":[{"name":"Visit","count":622},{"name":"Send the form","count":96}]}` Mark a stage `"leak": true` to point at it. No counts is fine. |
| Who owns what | `{"block":"seats","seats":[{"name":"Runs it","who":"Dana"},{"name":"Hiring","under":"Runs it","does":["..."]}]}` No `who` lights the seat as open. |
| Weekly numbers | `{"block":"scores","scores":[{"name":"On time","now":81,"goal":95,"better":"higher","unit":"%","owner":"Marco","history":[95,null,81]}]}` Oldest week first. |
| A plan or launch | `{"block":"path","steps":[{"name":"Email the list","on":"2027-02-12","done":true},{"name":"Order clay","on":"2027-02-23","to":"2027-02-26"}]}` Or `"when":"Day 1"` with no date. |
| A decision | `{"block":"debate","question":"...","voices":[{"who":"The money side","side":"for","says":"..."},{"who":"The team","side":"against","says":"..."}],"verdict":{"call":"...","because":"...","unless":"..."}}` Side `unsure` stands in the middle. Overruled? Add `"decision":{"call":"..."}`. |
| What customers say | `{"block":"voices","quotes":[{"words":"My stomach drops.","who":"Stylist","source":"call notes, May 3","mark":"stomach drops","theme":"The letter"}]}` Real words only; `"guess":true` marks one that is not. |
| What changes | `{"block":"shift","rows":[{"about":"First line","before":"...","after":"..."}]}` |
| Where you stand | `{"block":"map","across":{"low":"Slow","high":"Fast"},"up":{"low":"Hourly","high":"Fixed"},"points":[{"name":"You","x":8,"y":9,"you":true},{"name":"Big firm","x":2,"y":1}]}` 0 to 10. |
| What is in an offer | `{"block":"stack","price":795,"layers":[{"obstacle":"We will forget it","name":"Videos","what":"...","worth":120},{"obstacle":"No time","name":"Evening lessons"}]}` `worth` only if it is sold at that price. |
| One ideal client | `{"block":"portrait","name":"Carol","situation":"...","pains":["..."],"triggers":["..."],"wants":["..."],"words":"...","not_for":"..."}` |
| How work moves | `{"block":"flow","steps":[{"do":"...","who":"Phone","auto":true,"branch":[{"if":"They answer","steps":[{"do":"...","who":"Jo"}]},{"if":"No answer","ends":true}]},{"do":"...","who":"Jo"}]}` |
| Ideas compared | `{"block":"spread","try":true,"questions":["Quick","Cheap"],"ideas":[{"name":"...","scores":[4,5]},{"name":"...","scores":[2,null]}]}` 1 to 5, always higher is better, null if unscored. |
| Amounts side by side | `{"block":"bars","unit":"hours","bars":[{"name":"Billing","value":7.5,"tone":"bad"},{"name":"Texts","value":5.5}]}` |
| Words a customer will read | `{"block":"preview","screens":[{"kind":"email","from":"...","subject":"...","preview":"...","body":"..."},{"kind":"page","headline":"...","button":"...","parts":[{"title":"...","text":"..."}]}]}` Also `text`, `post`, `ad`, `letter`. In their Brand Kit. A draft until `live` holds a public address. |
| Follow-up after each no | `{"block":"campaigns","campaigns":[{"name":"...","point":"Did they book?","status":"written","belief":"...","messages":[{"day":0,"kind":"email","name":"..."}],"no":"..."}]}` Status: mapped, written, built, verified, live. |
| A live call | `{"block":"call","stages":[{"name":"Open","lines":[{"you":"..."},{"note":"Wait."}]},{"name":"Decide","lines":[{"you":"..."}]}],"objections":[{"q":"...","say":"..."}]}` |
| Proof you may use | `{"block":"proof","stories":[{"who":"...","permission":"named","places":["site","emails"],"words":"..."}]}` |
| Who someone is | `{"block":"compass","toward":"...","statement":"...","values":["..."],"spark":["..."],"drain":["..."]}` |
| People you know, warmest first | `{"block":"circle","rings":[{"name":"Past clients","people":[{"name":"..."}]},{"name":"Friends"}]}` |

Seven more belong to one kind of tool: `cut`, `screens`, `shots`, `steps`, `ramp`, `clock`, `board`. That tool's own instructions show an example.

`"try": true` adds one control. Two on a page at most.

## Sections that do work

- `moves`: up to five actions, the most important first.
- `checklist`: `items`, or `groups` of them: `{"do":"...","note":"..."}`. Ticks are kept in that browser.
- `copy`: `{"block":"copy","title":"...","pieces":[{"kind":"email","name":"First email","when":"Friday","from":"...","subject":"...","preview":"...","body":"..."}]}`. Kinds: `email`, `text`, `post`, `ad`, `page`, `plain`. Posts, ads and pages also take `headline`, `button` and `picture` (a description).
- `script`: `"lines":[{"stage":"Open"},{"you":"..."},{"them":"..."},{"note":"Wait."}]`
- `answers`: `"answers":[{"q":"...","say":"the exact words","a":"the thinking"}]`
- `table`: `"columns":["..."],"rows":[["...",3]]`
- `text`: `"text":"Paragraphs, - lists and **bold**"`, and `links` the owner gave you.

## Who will see it

Pages for the owner keep the AI Momentum Studio look. If a customer, prospect or audience will see it, add `"for": "customer"`. The script finds the Brand Kit (`Design/System/tokens.json`), or takes it with `--brand PATH`. With no kit the page is plain. `"ground": "reverse"` uses the kit's other background.
