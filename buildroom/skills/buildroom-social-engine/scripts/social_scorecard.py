#!/usr/bin/env python3
"""Social Engine weekly scorecard: the member's own numbers, with where each one came from.

Reads the log (social_log.py: posts published, DMs started, calls booked), the numbers the member types, a CSV of post
results the member downloads from Meta, and a results file from GoHighLevel (written by ghl_social.py results). Writes one
markdown card and a JSON beside it for the week, with last week and a four-week trend, targets labeled "a starting point",
and at most one thing to change. Never contacts Instagram, Facebook or GoHighLevel. Follower count is never a goal here.

  social_scorecard.py week [--log social/log.json] [--manual social/manual/2026-W50.json] [--export social/exports/posts.csv]
                           [--ghl social/ghl/results-2026-W50.json] [--week 2026-W50 | --from YYYY-MM-DD | --date YYYY-MM-DD]
                           [--out social/scorecards] [--allow-mismatch] [--dates mdy|dmy] [--file BUILDROOM_BUSINESS_FILE.md]
  social_scorecard.py inspect social/exports/posts.csv [--dates mdy|dmy]     the columns it found and the dates the file covers

The week: --week, or --from its Monday, or by default the last complete Monday to Sunday week before today (or --date).

Typed numbers (social/manual/<week>.json; every key optional):
  {"posts": 3, "reels": 1, "reach": 900, "saves": 14, "shares": 6, "profile_visits": 40, "link_clicks": 5, "dms_started": 4,
   "signups": 2, "calls_booked": 1}
A "followers" key is ignored with a note: follower count is never a goal here.

The Meta CSV: one row per post. Columns are found by name in any order (Date or Publish time, Reach, Saves, Shares,
Profile visits, Link clicks, Permalink, Description), so small changes to Meta's headers still read. Rows outside the week
are left out. A file with no row in the week is refused unless --allow-mismatch. Slash dates (08/12/2026) are read as the
file itself shows (a part over 12); when it never shows, by --dates mdy (month first) or dmy (day first), else month first
when the Business File says the member is in the US or names no country (with a note), day first when it names another
country. A file that writes dates both ways is refused.

The GoHighLevel results file (M6 writes it; this is its shape):
  {"source": "GoHighLevel", "week": "2026-W50", "from": "2026-12-07", "to": "2026-12-13",
   "metrics": {"posts": 3, "reach": 900, "saves": 14, ...}, "not_read": ["profile_visits", "dms_started"]}
A file for another week is refused unless --allow-mismatch.

When the same number comes from more than one place, the member's typed number wins, then the export, then GoHighLevel,
then the log. Standard library only. Exit 0 when written, 2 when refused (nothing is written then).
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402  (keeps __pycache__ out of the installed skill folder)
import argparse, csv, datetime as dt, io, json, re  # noqa: E402
from pathlib import Path  # noqa: E402

# key, label, what "a starting point" is for it ("" for information only)
METRICS = [
    ("posts", "Posts (feed)", "your rhythm"),
    ("reels", "Reels", "your rhythm"),
    ("reach", "Reach (information only)", ""),
    ("saves", "Saves", "above your own four-week average"),
    ("shares", "Shares or sends", "above your own four-week average"),
    ("profile_visits", "Profile visits", "above your own four-week average"),
    ("link_clicks", "Link clicks", "above your own four-week average"),
    ("dms_started", "DMs started", "above your own four-week average"),
    ("answered_24h", "Messages answered within 24 hours", "all of them"),
    ("signups", "Sign-ups", "above your own four-week average"),
    ("calls_booked", "Calls booked", "above your own four-week average"),
]
KEYS = [m[0] for m in METRICS]
TYPED_KEYS = [k for k in KEYS if k != "answered_24h"]
ORDER = ("typed", "export", "GoHighLevel", "log")  # which source wins when two give the same number
# Meta CSV headers, matched after lower-casing and dropping everything but letters and digits.
COLUMNS = {
    "date": ("publishtime", "publishdate", "published", "date", "posttime", "createdtime", "datetime"),
    "reach": ("reach", "accountsreached", "postreach"),
    "saves": ("saves", "saved", "postsaves"),
    "shares": ("shares", "sends", "postshares", "shared"),
    "profile_visits": ("profilevisits", "profilevisit", "profileviews"),
    "link_clicks": ("linkclicks", "websiteclicks", "externallinktaps", "linktaps"),
    "permalink": ("permalink", "postlink", "link", "url"),
    "description": ("description", "caption", "title", "posttext"),
}
NEVER_A_GOAL = "follower count is never a goal here"
# Where each number is found (UX-7). research/ names no tap-by-tap path, so these name the usual places in general terms.
WHERE = [
    ("Posts and Reels", "your profile grid; the log counts the ones you told your assistant you posted."),
    ("Reach, saves, shares or sends, profile visits, link clicks", "in your app's insights, for each post."),
    ("DMs started and messages answered", "the log, from the conversations you logged with your assistant."),
    ("Sign-ups", "your email list, or your contacts in GoHighLevel."),
    ("Calls booked", "your calendar, or the log when you tell your assistant a call was booked."),
    ("The Meta export", "Meta Business Suite or Insights can export your post results as a CSV file. Save it in your social "
     "exports folder and tell your assistant, who checks it first."),
]
DATES = {"mdy": "md", "dmy": "dm"}  # --dates: how the member's Meta export writes 08/12/2026


class Refused(Exception):
    pass


def refuse(msg):
    raise Refused(msg)


def a_date(s, what):
    try:
        return dt.date.fromisoformat(str(s).strip())
    except (TypeError, ValueError):
        refuse("{} must be a real date as year-month-day, like 2026-12-07 (got {!r}).".format(what, s))


def wk(d):
    iso = d.isocalendar()
    return "{}-W{:02d}".format(iso[0], iso[1])


def the_week(a):
    if a.week:
        try:
            if not re.fullmatch(r"\d{4}-W\d{2}", a.week):
                raise ValueError
            monday = dt.datetime.strptime(a.week + "-1", "%G-W%V-%u").date()
            if wk(monday) != a.week:
                raise ValueError   # 2027-W53: 2027 has 52 weeks
            return monday
        except ValueError:
            refuse("--week is a week that exists, like 2026-W50.")
    if a.start:
        d = a_date(a.start, "--from")
        if d.weekday() != 0:
            refuse("--from must be the Monday of the week ({} is not; that week starts {}).".format(d, d - dt.timedelta(days=d.weekday())))
        return d
    on = a_date(a.date, "--date") if a.date else dt.date.today()
    # The last complete Monday to Sunday week: on a Sunday, the week ending today.
    return on - dt.timedelta(days=on.weekday() + (0 if on.weekday() == 6 else 7))


BIG = 100000000   # a weekly count above this is a typing or export mistake


def number(v):
    """(a whole count, None) or (None, why it was left out) for a typed or GoHighLevel value: 14, "1,234", 12.0."""
    if isinstance(v, bool) or v is None:
        return None, "is not a number"
    if isinstance(v, str):
        n, why = count(v)
        return (n, why) if n is not None or why else (None, "is not a number")
    if not isinstance(v, (int, float)) or v != v:
        return None, "is not a number"
    if v < 0:
        return None, "is below zero"
    if v != int(v):
        return None, "is not a whole number"
    if v > BIG:
        return None, "is far too large for a week"
    return int(v), None


def count(cell):
    """(a whole count, None) or (None, why) for one export cell: 1,234 or 1.234 (thousands), 1.5k or 2,3k, 12.0;
    blank is (None, None)."""
    s = re.sub(r"[\s  ']", "", str(cell or ""))
    if s in ("", "-", "--", "n/a", "N/A", "na"):
        return None, None
    neg = s.startswith(("-", "\u2212"))   # a hyphen or the minus sign
    s = s.lstrip("-\u2212")
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)([kKmM])", s)
    if m:
        v = float(m.group(1).replace(",", ".")) * (1000 if m.group(2) in "kK" else 1000000)
    elif re.fullmatch(r"\d{1,3}(?:([.,])\d{3})(?:\1\d{3})*", s):
        v = float(re.sub(r"[.,]", "", s))
    elif re.fullmatch(r"\d+(?:[.,]\d+)?", s):
        v = float(s.replace(",", "."))
    else:
        return None, "is not a number"
    if neg:
        return None, "is below zero"
    if v > BIG:
        return None, "is far too large for a week"
    return int(round(v)), None


DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y", "%d.%m.%Y", "%d.%m.%y")


def cell_date(v, order=None):
    """A date from a cell. Year first, month names and day.month.year read one way. Slash dates (08/12/2026) are read
    month first (order "md") or day first ("dm"), as the whole file decides (date_order)."""
    s = str(v or "").strip()
    parts = {s, s.split("T")[0], s.split(" ")[0], " ".join(s.split(" ")[:3]).rstrip(",")}
    for part in sorted(parts, key=len, reverse=True):
        for fmt in DATE_FORMATS:
            try:
                return dt.datetime.strptime(part, fmt).date()
            except ValueError:
                continue
        m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})", part)
        if m and order:
            a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            y = y + 2000 if y < 100 else y
            try:
                return dt.date(y, a, b) if order == "md" else dt.date(y, b, a)
            except ValueError:
                return None
    return None


US_PLACE = re.compile(r"(?<![\w.])(?:United States(?: of America)?|USA|U\.S\.A?\.?|US)(?!\w)")
DAY_FIRST_PLACE = re.compile(r"\b(?:United Kingdom|UK|England|Scotland|Wales|Ireland|Australia|New Zealand|India|South Africa|"
                             r"Germany|France|Spain|Italy|Netherlands|Mexico|Brazil|London|Manchester|Edinburgh|Dublin|Sydney|"
                             r"Melbourne|Brisbane|Auckland|Wellington|Mumbai|Delhi|Bangalore|Cape Town|Johannesburg|Berlin|Paris|"
                             r"Madrid|Rome|Amsterdam)\b")


def country(path):
    """("md" or "dm", the words found) from the Business File: "md" when it names the US and no day-first country or city,
    "dm" the other way round; (None, "X and Y") when it names both; (None, None) when it names neither, or there is no file."""
    try:
        text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return None, None
    us, other = US_PLACE.search(text), DAY_FIRST_PLACE.search(text)
    if us and not other:
        return "md", us.group(0)
    if other and not us:
        return "dm", other.group(0)
    if us and other:
        return None, "{} and {}".format(us.group(0), other.group(0))
    return None, None


def date_order(cells, path, choice=None, bfile=None, notes=None):
    """How this file writes slash dates: "md" (12/08/2026 is December 8), "dm" (08/12/2026 is 8 December), or None when
    it has none. The file decides first: a first part over 12 means day first, a second part over 12 means month first,
    and a file that shows both is refused. When the file never shows which: the member's --dates (mdy or dmy), else the
    Business File (the US means month first, another named country day first), else month first, with a note."""
    first = second = None
    unclear = None
    for c in cells:
        for m in re.finditer(r"\b(\d{1,2})/(\d{1,2})/(?:\d{4}|\d{2})\b", str(c or "")):
            a, b = int(m.group(1)), int(m.group(2))
            first = first or (m.group(0) if a > 12 else None)
            second = second or (m.group(0) if b > 12 else None)
            if a <= 12 and b <= 12 and a != b:
                unclear = unclear or m.group(0)
    name = Path(path).name
    if first and second:
        refuse("{} mixes two ways of writing dates (some day first, some month first). Download the export again, or set "
               "the date column to year-month-day (2026-12-08) in a spreadsheet and save it as CSV.".format(name))
    shown = "dm" if first else ("md" if second else None)
    if choice and shown and choice != shown:
        refuse("{}: you chose {} first (--dates {}), but the file has {}, which only reads {} first. Run again without --dates, "
               "or with --dates {}.".format(name, "month" if choice == "md" else "day", "mdy" if choice == "md" else "dmy",
                                            first or second, "day" if shown == "dm" else "month", "dmy" if shown == "dm" else "mdy"))
    if shown or not unclear:
        return shown or "md"
    if choice:
        return choice
    notes = notes if notes is not None else []
    found, word = country(bfile) if bfile else (None, None)
    if found == "md":
        notes.append("Slash dates in {} were read month first (12/08/2026 is December 8), because the Business File says you are in "
                     "the US ({}). If they are day first, run again with --dates dmy.".format(name, word))
        return "md"
    if found == "dm":
        notes.append("Slash dates in {} were read day first (08/12/2026 is 8 December), because the Business File names {}. "
                     "If they are month first, run again with --dates mdy.".format(name, word))
        return "dm"
    if word:
        notes.append("Slash dates in {} were read month first, US style (12/08/2026 is December 8): the Business File names both "
                     "{}, so it does not say which. If they are day first, run again with --dates dmy.".format(name, word))
        return "md"
    notes.append("Slash dates in {} were read month first, US style (12/08/2026 is December 8): the Business File gives no "
                 "country. If they are day first, run again with --dates dmy.".format(name))
    return "md"


# --- sources ------------------------------------------------------------------------------------------------------

def from_log(path, start, end, now=None):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        refuse("No log at {}. The scorecard counts posts and messages from it; create it with social_log.py init.".format(path))
    except (ValueError, UnicodeDecodeError, OSError) as e:
        refuse("{} cannot be read as JSON ({}).".format(path, str(e).split(":")[0]))
    if not isinstance(data, dict):
        refuse("{} is not a Social Engine log.".format(path))
    inside = lambda d: start.isoformat() <= str(d)[:10] <= end.isoformat()
    as_list = lambda x: x if isinstance(x, list) else []
    posts = [p for p in as_list(data.get("posts")) if isinstance(p, dict) and inside(p.get("date"))]
    dms = [d for d in as_list(data.get("dms")) if isinstance(d, dict) and as_list(d.get("messages"))
           and all(isinstance(m, dict) for m in d["messages"])]
    # A hostile message is not a lead: it is not counted as a DM started.
    started = [d for d in dms if inside(d["messages"][0].get("at")) and d["messages"][0].get("situation") != "hostile"
               and d.get("situation") != "hostile"]
    answered, due = 0, 0
    now = now or dt.datetime.now()
    for d in started:
        first = d["messages"][0]
        reply = next((m for m in d["messages"] if m.get("from") == "member"), None)
        try:
            gap = ((dt.datetime.fromisoformat(reply["at"]) if reply else now) - dt.datetime.fromisoformat(first["at"])).total_seconds()
        except (TypeError, ValueError):
            due += 1
            continue
        if reply and gap <= 86400:
            answered += 1
            due += 1
        elif reply or gap > 86400:
            due += 1   # answered late, or still waiting after 24 hours; one under 24 hours old is not late yet
    stages = [s for d in as_list(data.get("dms")) if isinstance(d, dict) for s in as_list(d.get("stages")) if isinstance(s, dict)]
    reels = [p for p in posts if p.get("format") == "reel"]
    nums = {"posts": len(posts) - len(reels), "reels": len(reels), "dms_started": len(started)}
    # Calls booked count from the log only when the member moves leads along with dm stage; otherwise "not tracked".
    if any(s.get("stage") in ("resource-sent", "call-booked", "client") for s in stages):
        nums["calls_booked"] = sum(1 for s in stages if s.get("stage") == "call-booked" and inside(s.get("date")))
    if due:
        nums["answered_24h"] = "{} of {}".format(answered, due)
    st = data.get("settings") if isinstance(data.get("settings"), dict) else {}
    return nums, posts, st


def from_manual(path, notes):
    try:
        m = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        refuse("No typed numbers at {}.".format(path))
    except (ValueError, UnicodeDecodeError, OSError) as e:
        refuse("{} cannot be read as JSON ({}). Write it like {{\"saves\": 14, \"dms_started\": 4}}.".format(path, str(e).split(":")[0]))
    if not isinstance(m, dict):
        refuse("{} must be written like {{\"saves\": 14, \"dms_started\": 4}}.".format(path))
    out = {}
    for k, v in m.items():
        key = typed_key(k)
        if key.startswith("follower"):
            notes.append("{} was left out: {}.".format(k, NEVER_A_GOAL))
        elif key not in TYPED_KEYS:
            notes.append("{}: {} is not a scorecard number and was left out (the numbers are {}).".format(Path(path).name, k, ", ".join(TYPED_KEYS)))
        else:
            n, why = number(v)
            if why:
                notes.append("{}: {} {} ({!r}); it was left out. Type a whole number.".format(Path(path).name, k, why, v))
            else:
                out[key] = n
    return out


def typed_key(k):
    """"Profile visits", "profile-visits" and "PROFILE_VISITS " are profile_visits; "sign-ups" is signups."""
    key = re.sub(r"[\s-]+", "_", str(k).strip().casefold())
    return {"sign_ups": "signups", "sign_up": "signups", "calls": "calls_booked", "shares_or_sends": "shares"}.get(key, key)


def read_csv(path):
    """(columns, rows) from a Meta export: UTF-8 with or without a BOM, UTF-16, or a Windows code page; comma, semicolon or
    tab between columns; any line endings. The header is the first row that names a date column."""
    raw = Path(path).read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16")
    elif raw[:200].count(b"\x00") > len(raw[:200]) // 4:
        text = raw.decode("utf-16-le" if raw[1:2] == b"\x00" else "utf-16-be", errors="replace")
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1252", errors="replace")
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    first = ""
    best = None
    for sep in (",", ";", "\t"):
        try:
            rows = list(csv.reader(io.StringIO(text), delimiter=sep))
        except csv.Error:
            continue
        for i, row in enumerate(rows[:10]):
            first = first or ", ".join(x.strip() for x in row if x.strip())[:160]
            found = columns(row)
            if "date" in found and (best is None or len(found) > len(best[0])):
                best = (found, rows[i + 1:])
                break
    if best:
        return best
    refuse("{}: no date column found (looked for Date or Publish time, with commas, semicolons or tabs between columns). "
           "The file starts: {}. If the export is in another language, switch Meta Business Suite to English and download it "
           "again, or rename the columns to Date, Reach, Saves, Shares, Profile visits and Link clicks. Check it with: "
           "social_scorecard.py inspect {}".format(path, first or "(nothing)", path))


def columns(header):
    keys = [re.sub(r"[\W_]", "", h.casefold()) for h in header]
    found = {}
    for name, options in COLUMNS.items():
        for opt in options:
            if opt in keys and name not in found:
                found[name] = keys.index(opt)
    return found


def from_export(path, start, end, allow, notes, choice=None, bfile=None):
    try:
        cols, rows = read_csv(path)
    except OSError:
        refuse("Cannot read {}.".format(path))
    cells = [r[cols["date"]] for r in rows if cols["date"] < len(r)]
    order = date_order(cells, path, choice, bfile, notes)
    dated = [(cell_date(r[cols["date"]], order) if cols["date"] < len(r) else None, r) for r in rows]
    dated = [(d, r) for d, r in dated if d]
    inside = [(d, r) for d, r in dated if start <= d <= end]
    if not inside:
        span = "{} to {}".format(min(d for d, _ in dated), max(d for d, _ in dated)) if dated else "no dates"
        msg = "{} has no post dated {} to {} (it covers {}). Download the posts for this week, or pass --week for the week it covers.".format(
            Path(path).name, start, end, span)
        if not allow:
            refuse(msg)
        notes.append("The export does not cover this week: " + msg)
    if len(inside) < len(dated):
        n = len(dated) - len(inside)
        notes.append("{} row{} of the export fall{} outside this week and {} left out.".format(n, "" if n == 1 else "s", "s" if n == 1 else "",
                                                                                          "was" if n == 1 else "were"))
    nums, top, odd = {}, [], []
    for key in ("reach", "saves", "shares", "profile_visits", "link_clicks"):
        if key in cols:
            vals = []
            for d, r in inside:
                v, why = count(r[cols[key]]) if cols[key] < len(r) else (None, None)
                if why:
                    odd.append("{} on {} {} ({!r})".format(key.replace("_", " "), d, why, r[cols[key]].strip()))
                elif v is not None:
                    vals.append(v)
            if vals:
                nums[key] = sum(vals)
    if odd:
        notes.append("Left out of the export's totals: {}{}.".format("; ".join(odd[:5]), " and {} more".format(len(odd) - 5) if len(odd) > 5 else ""))
    if inside:
        nums["posts"] = len(inside)
    for d, r in inside:
        get = lambda k: r[cols[k]] if k in cols and cols[k] < len(r) else ""
        score = sum(count(get(k))[0] or 0 for k in ("saves", "shares"))
        top.append({"date": d.isoformat(), "saves_and_shares": score, "link": get("permalink").strip(),
                    "about": re.sub(r"\s+", " ", get("description"))[:60].strip()})
    top.sort(key=lambda x: -x["saves_and_shares"])
    return nums, [t for t in top if t["saves_and_shares"] > 0][:3]


def from_ghl(path, week, allow, notes, typed=()):
    try:
        g = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        refuse("No GoHighLevel results at {}. Read them first with ghl_social.py results.".format(path))
    except (ValueError, UnicodeDecodeError, OSError) as e:
        refuse("{} cannot be read as JSON ({}).".format(path, str(e).split(":")[0]))
    if not isinstance(g, dict) or not isinstance(g.get("metrics"), dict):
        refuse("{} is not a GoHighLevel results file (it needs \"metrics\").".format(path))
    if "source" not in g:
        notes.append("{} does not say where it came from; it was read as GoHighLevel results.".format(Path(path).name))
    elif str(g.get("source")).strip().lower() != "gohighlevel":
        refuse("{} says it comes from {!r}, not GoHighLevel. Type those numbers in social/manual/<week>.json instead.".format(
            path, g.get("source")))
    if g.get("week") != week:
        msg = "{} is for {}, not {}.".format(Path(path).name, g.get("week") or "no week", week)
        if not allow:
            refuse(msg + " Read the results for this week with ghl_social.py results --week " + week)
        notes.append("GoHighLevel results for another week: " + msg)
    out = {}
    for k, v in g["metrics"].items():
        if str(k).lower().startswith("follower"):
            notes.append("GoHighLevel's {} number was left out: {}.".format(k, NEVER_A_GOAL))
        elif k in TYPED_KEYS:
            n, why = number(v)
            if why:
                notes.append("GoHighLevel's {} {} ({!r}) and was left out.".format(k, why, v))
            else:
                out[k] = n
    unread = [k for k in (g.get("not_read") if isinstance(g.get("not_read"), list) else []) if k in TYPED_KEYS and k not in out
              and k not in typed]
    if unread:
        notes.append("GoHighLevel did not return: {}. Type these if you have them.".format(", ".join(unread)))
    return out


# --- the card -----------------------------------------------------------------------------------------------------

def fmt(v):
    if v is None:
        return "not counted"
    return "{:,.0f}".format(v) if isinstance(v, (int, float)) else str(v)


def value(card, key):
    if not card:
        return None
    return ((card.get("numbers") or {}).get(key) or {}).get("value")


def avg(cards, key):
    vals = [value(c, key) for c in cards]
    vals = [v for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)]
    return sum(vals) / len(vals) if vals else None


def one_change(n, rhythm, before):
    """At most one thing to change this week: replies first, then the rhythm, then what the numbers say."""
    v = lambda k: (n.get(k) or {}).get("value")
    ans = v("answered_24h")
    if isinstance(ans, str):
        done, of = [int(x) for x in ans.split(" of ")]
        if done < of:
            return ("Reply to every message within 24 hours: {} this week. Each morning, ask your assistant \"who is waiting "
                    "for a reply?\" and check Message Requests.".format(ans))
    if isinstance(v("posts"), (int, float)) and v("posts") < rhythm:
        return "Post {} times a week, the rhythm you chose: {} this week. Capture first, so the drafts are ready.".format(rhythm, v("posts"))
    if len(before) >= 4:
        for key, line in (("shares", "Make the next posts easier to pass on: fill in who would they send this to, and why, before drafting."),
                          ("saves", "Make the next posts worth keeping: one plain checklist or step-by-step a week."),
                          ("dms_started", "Invite a message in each post: one plain question the reader can answer in a DM.")):
            a = avg(before, key)
            if isinstance(v(key), (int, float)) and a and v(key) < a * 0.8:
                return line
    if isinstance(v("dms_started"), (int, float)) and v("dms_started") >= 3 and v("calls_booked") == 0:
        return "Conversations but no calls: after two real exchanges, offer the next step in one plain sentence."
    return "Nothing to change this week. Keep the routine, and save the post that did best as a winner."


def cmd_week(a):
    start = the_week(a)
    end = start + dt.timedelta(days=6)
    week = wk(start)
    notes = []
    sources = {}   # source name -> {key: value}
    on = a_date(a.date, "--date") if a.date else dt.date.today()
    lognums, posts, st = from_log(a.log, start, end, dt.datetime.combine(on, dt.time(23, 59)) if a.date else None)
    sources["log"] = lognums
    top = []
    if a.manual:
        sources["typed"] = from_manual(a.manual, notes)
    if a.export:
        sources["export"], top = from_export(a.export, start, end, a.allow_mismatch, notes, DATES.get(a.dates), a.file)
    if a.ghl:
        sources["GoHighLevel"] = from_ghl(a.ghl, week, a.allow_mismatch, notes, set(sources.get("typed", {})) | set(sources.get("export", {})))
    exported = sources.get("export", {}).pop("posts", None)
    numbers = {}
    for key in KEYS:
        for src in ORDER:
            if key in sources.get(src, {}):
                numbers[key] = {"value": sources[src][key], "source": src}
                break
    logged = lognums["posts"] + lognums["reels"]
    if exported and numbers.get("posts", {}).get("source") == "log" and exported > logged:
        notes.append("The export lists {} posts this week and the log {}; the card counts the export's {}. Log the missing posts "
                     "(social_log.py post) so the offer rotation and the keyword count stay right.".format(exported, logged, exported))
        numbers["posts"] = {"value": exported - lognums["reels"], "source": "export (more posts than the log)"}
    untracked = "calls_booked" not in numbers
    if on < end:
        notes.append("This week is not over yet (it ends {}), so these numbers are partial. Run the scorecard again after {} "
                     "for the real card.".format(end, end))
    if "answered_24h" in numbers and numbers.get("dms_started", {}).get("source") not in (None, "log"):
        notes.append("Messages answered within 24 hours counts only the conversations logged with your assistant, so it can be "
                     "smaller than DMs started.")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    def card(name):
        try:
            c = json.loads((out / name).read_text(encoding="utf-8"))
            return c if isinstance(c, dict) else None
        except (OSError, ValueError):
            return None
    prev = card(wk(start - dt.timedelta(days=7)) + ".json")
    before = [c for c in (card(p.name) for p in sorted(out.glob("*-W*.json")) if p.stem < week) if c][-4:]
    rhythm = st.get("posts_per_week", 3) if isinstance(st.get("posts_per_week"), int) else 3
    no_reels = st.get("reel_style") in ("none", "no")
    change = one_change(numbers, rhythm, before)
    by_id = {p.get("url"): p.get("id") for p in posts if p.get("url")}
    for t in top:
        t["id"] = by_id.get(t["link"])
    rec = {"week": week, "from": start.isoformat(), "to": end.isoformat(), "numbers": numbers, "notes": notes,
           "change": change, "top_posts": top}
    (out / (week + ".json")).write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")

    md = ["# Social scorecard, {} ({} to {})".format(week, start, end), ""]
    md += ["> {}".format(x) for x in notes] + ([""] if notes else [])
    if prev is None:
        md += ["First week, nothing to compare yet: the Last week column fills in from next week.", ""]
    last = (lambda key: "first week") if prev is None else (lambda key: fmt(value(prev, key)))
    md += ["| | This week | Last week | A starting point | Where this number came from |", "|---|---|---|---|---|"]
    for key, label, target in METRICS:
        here = numbers.get(key)
        tgt = ("{} a week (your rhythm)".format(rhythm) if key == "posts" else
               ("none (you chose no Reels)" if no_reels else "1 a week (your rhythm)") if key == "reels" else (target or "information only"))
        if target.startswith("above") and len(before) < 4:
            tgt = "set after four weeks of your own numbers"
        if key == "calls_booked" and untracked:
            md.append("| {} | not tracked | {} | {} | not tracked: type it, or move leads with social_log.py dm stage |".format(
                label, last(key), tgt))
            continue
        md.append("| {} | {} | {} | {} | {} |".format(label, fmt(here and here["value"]), last(key), tgt,
                                                    here["source"] if here else "not counted"))
    trend = before[-3:] + [rec]
    md += ["", "## Four-week trend", "", "| Week | Posts | Saves and shares | Profile visits | DMs started | Sign-ups | Calls booked |",
           "|---|---|---|---|---|---|---|"]
    for c in trend:
        ss = [value(c, "saves"), value(c, "shares")]
        ss = sum(x for x in ss if isinstance(x, (int, float))) if any(isinstance(x, (int, float)) for x in ss) else None
        md.append("| {} | {} | {} | {} | {} | {} | {} |".format(c.get("week"), fmt(value(c, "posts")), fmt(ss), fmt(value(c, "profile_visits")),
                                                              fmt(value(c, "dms_started")), fmt(value(c, "signups")), fmt(value(c, "calls_booked"))))
    md += ["", "## One thing to change", "", change]
    if top:
        md += ["", "## Posts that worked this week", ""]
        for t in top:
            md.append("- {} {}: {} saves and shares{}. Save it: social_log.py winner --id {} --why-file FILE".format(
                t["date"], t["about"] or t["link"] or "a post", t["saves_and_shares"], " ({})".format(t["link"]) if t["link"] else "",
                t["id"] or "<post id>"))
    md += ["", "## Where to find each number", "",
           "General: Instagram and Facebook move their menus, so these are the usual places, not tap-by-tap steps.", ""] + [
        "- **{}:** {}".format(k, v) for k, v in WHERE]
    if start.day <= 7:
        md += ["", "## Once a month", "", "In the Instagram app, check Settings, then Account Status. If anything is marked there, tell "
               "your assistant before you post again."]
    md += ["", "_Targets are a starting point, recalibrate after four weeks of your own numbers. There is no reliable public benchmark "
               "for these, so the card compares you with yourself. Reach is shown for information only, and " + NEVER_A_GOAL + "._"]
    (out / (week + ".md")).write_text("\n".join(md) + "\n", encoding="utf-8")
    print("Scorecard {} written: {}".format(week, out / (week + ".md")))
    for k in KEYS:
        if k in numbers:
            print("  {}: {} ({})".format(k, fmt(numbers[k]["value"]), numbers[k]["source"]))
    if untracked:
        print("  calls_booked: not tracked (type it, or move leads with social_log.py dm stage)")
    for x in notes:
        print("NOTE: " + x)
    print("NEXT: Show the member the card and the one thing to change. " +
          ("Save the post that did best as a winner." if top else "Save a post that did well as a winner: social_log.py winner --id ID --why-file FILE"))
    return 0


def cmd_inspect(a):
    try:
        cols, rows = read_csv(a.csv)
    except OSError:
        refuse("Cannot read {}.".format(a.csv))
    cells = [r[cols["date"]] for r in rows if cols["date"] < len(r)]
    notes = []
    order = date_order(cells, a.csv, DATES.get(a.dates), a.file, notes)
    dates = [d for d in (cell_date(c, order) for c in cells) if d]
    print("Columns found: " + ", ".join(sorted(cols)))
    print("Not found: " + (", ".join(k for k in COLUMNS if k not in cols) or "none"))
    print("Rows with a date: {}; dates {}.".format(len(dates), "{} to {}".format(min(dates), max(dates)) if dates else "none"))
    for x in notes:
        print("NOTE: " + x)
    print("NEXT: Run the week with --export {} for a week inside those dates.".format(a.csv))
    return 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("week")
    s.add_argument("--log", default="social/log.json")
    s.add_argument("--manual")
    s.add_argument("--export")
    s.add_argument("--ghl")
    s.add_argument("--week")
    s.add_argument("--from", "--start", dest="start")
    s.add_argument("--date")
    s.add_argument("--out", default="social/scorecards")
    s.add_argument("--allow-mismatch", action="store_true")
    s.add_argument("--dates", choices=sorted(DATES))
    s.add_argument("--file", default="BUILDROOM_BUSINESS_FILE.md")
    s = sub.add_parser("inspect")
    s.add_argument("csv")
    s.add_argument("--dates", choices=sorted(DATES))
    s.add_argument("--file", default="BUILDROOM_BUSINESS_FILE.md")
    a = ap.parse_args(argv)
    if not a.cmd:
        print("Usage: social_scorecard.py week [...] | inspect FILE.csv (see --help)")
        print("NEXT: Run: python3 social_scorecard.py --help")
        return 2
    try:
        return {"week": cmd_week, "inspect": cmd_inspect}[a.cmd](a)
    except Refused as e:
        print("REFUSED: {}".format(e))
        print("NEXT: Fix that, then run the scorecard again. Nothing was written.")
        return 2
    except (csv.Error, UnicodeError) as e:
        print("REFUSED: the export cannot be read as a CSV ({}). Download it again from Meta, or save it from a spreadsheet as CSV.".format(
            str(e).split(":")[0]))
        print("NEXT: Fix that, then run the scorecard again. Nothing was written.")
        return 2
    except (KeyError, TypeError, AttributeError, ValueError, IndexError) as e:
        print("REFUSED: a file has an entry the scorecard cannot read ({}). Check the log, the typed numbers and the "
              "scorecards folder, or restore a backup.".format(type(e).__name__))
        print("NEXT: Fix that, then run the scorecard again. Nothing was written.")
        return 2


if __name__ == "__main__":
    sys.exit(main())
