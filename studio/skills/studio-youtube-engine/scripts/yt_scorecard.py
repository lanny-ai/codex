#!/usr/bin/env python3
"""YouTube Engine scorecard: the builder's own numbers for a period, each labeled with where it came from. Local only.

Commands (run from the folder that holds the Studio File):
  inspect youtube/exports/<file>.csv
        shows what a YouTube Studio export holds: the columns this script reads, the ones it does not use, the ones it has
        no rule for, and how many rows match a video in the log. It changes nothing. Run it before the first period.
  period --from 2027-01-04 --to 2027-01-31 [--export FILE ...] [--typed youtube/scorecards/typed-<from>-to-<to>.json]
        writes youtube/scorecards/<from>-to-<to>.json and .md.

Typed numbers always work, and they win over an export. The typed file (every key optional; ids are the pack and Short ids,
which are also the utm_content of each tagged link):
  {"videos": {"2027-01-05-kitchen-remodel-cost": {"search_terms": ["kitchen remodel cost"], "views_from_search": 120,
     "impressions": 1200, "click_through": 4.2, "average_view_duration": "3:10", "leaves_at": "02:10, after the price table",
     "engaged_views": 300, "views": 520, "new_viewers": 200, "returning_viewers": 40, "signups": 3, "calls": 1}},
   "channel": {"views_from_search": 300, "click_through": 4.0, "average_view_duration": "2:50"}}
click_through is a percentage (4.2 means 4.2%). average_view_duration is minutes and seconds ("3:10") or seconds.

The export reader is driven by the header row: a column is read only when its header is one this script knows (the COLUMNS
table; the exact headers of a YouTube Studio export are not confirmed, so the table is a list of likely names). A column it
does not know is listed as not read and never guessed. It reads commas, semicolons or tabs, UTF-8 with or without a byte
order mark, UTF-16, any line ending, and leaves a Total row out. A row is tied to a video by its title, its YouTube id (from
the link kept with yt_log.py published) or its pack id; a row that matches nothing is counted and left out.

Numbers are right or absent. "4,2", "4.2%" and "4,2 %" all read as 4.2, whatever separates the columns. Left out, and named
in inspect and in the card, never guessed and never shifted: a row whose cell count differs from the header's (a comma
written without quotes does that); a number that can be read two ways (1,234 seconds: one thousand, or one and a bit);
a cell that is there and is not a number ("1.2K", "4m 12s", a duration with a decimal mark). When a file holds several
rows for one video, one search term or one traffic source (one row per day), the counts are added up where every row
has one, and the rates, durations and viewer counts, which cannot be added up honestly, are left out and named. A cell
a spreadsheet program may have rewritten (a duration over an hour or under five seconds, a click-through under 0.1%
written with its percent sign) is read and named. Two export files that give different numbers for the same video:
neither is kept, and the card says so. Also left out and named, never guessed: digits with a space or an apostrophe
between them that are not groups of three ("1 2", "3 10"; "1 234" and "1'234" are read); a click-through between 0 and 1
with no percent sign (a fraction or a percent); numbers that cannot be true together (more engaged views than views, a
view duration longer than the length in a long video's pack); a column whose header carries a qualifier in parentheses
("Views (%)" is not Views); rows dated outside the period, when the file has a Date column (a row whose day cannot be
read is never added up); everything under a second header row (two tables in one file are never added together). A
Total or Subtotal row that belongs to one video is used in place of its detail rows, only when it equals them added up.

Rules it keeps: every number is labeled typed, export or log. What nobody recorded reads "not recorded", never zero. A video
is compared only with the builder's own earlier videos, by the middle value of them, once three earlier ones exist. Subscriber count is
never a goal here and is never read. Raw views are labeled "counts every start". At most one thing to change.

The card's two files (.json and .md) are written together: when one cannot be written, the other is put back.

Output: lines, then exactly one NEXT line. Exit 0 done, 1 refused (nothing written), 2 bad command.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
for _s in (sys.stdout, sys.stderr):  # a Windows pipe writes cp1252, which cannot print every character in a title
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
import csv, datetime, io, json, math, os, re, statistics  # noqa: E402
from pathlib import Path  # noqa: E402

VERSION = "1.3"
PY = "py" if os.name == "nt" else "python3"
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import yt_check as yc  # noqa: E402
except ImportError:
    yc = None
if getattr(yc, "VERSION", None) != VERSION:
    print("yt_check.py is missing beside this script, or it is from another version of the YouTube Engine. Nothing was changed.")
    print("NEXT: Set up the YouTube Engine on this computer again (SKILL.md, Set up on this computer), then run this again.")
    sys.exit(2)

FOLDER = "youtube"
CARDS = FOLDER + "/scorecards"
NEVER_A_GOAL = "not used; subscriber count is never a goal here"
EVERY_START = "counts every start"
RANGE = ("YouTube reports that half of all channels and videos have an impressions click-through rate between 2% and 10%. "
         "That is what YouTube reports, never a target.")
NOT_ENOUGH = "not enough of your own videos yet"
NOT_RECORDED = "not recorded"
ENOUGH = 3            # earlier videos of the builder's own before a comparison is made
BIG = 100000000       # a count above this for one video is a typing or export mistake
DAY = 12 * 3600       # a view duration above this (seconds) is a mistake
MOST_TERMS, TERM_MAX, NOTE_MAX = 10, 120, 300
# key, label on the card, kind: count, percent, time
METRICS = (("views_from_search", "Views from search", "count"), ("impressions", "Impressions", "count"),
           ("click_through", "Impressions click-through", "percent"), ("average_view_duration", "Average view duration", "time"),
           ("engaged_views", "Engaged views", "count"), ("views", "Views", "count"), ("new_viewers", "New viewers", "count"),
           ("returning_viewers", "Returning viewers", "count"), ("casual_viewers", "Casual viewers", "count"),
           ("regular_viewers", "Regular viewers", "count"), ("signups", "Sign-ups from the tagged link", "count"), ("calls", "Calls from the tagged link", "count"))
KIND = {k: kind for k, _, kind in METRICS}
LABEL = {k: label for k, label, _ in METRICS}
TYPED_ONLY = ("signups", "calls")          # never in a YouTube export: they come from the email or booking tool, by utm_content
COMPARED = ("click_through", "average_view_duration", "engaged_views", "returning_viewers", "views_from_search")
CHANNEL_KEYS = ("views_from_search", "click_through", "average_view_duration")
# Export headers, matched after lower-casing and dropping everything but letters and digits. Not confirmed against a real
# export: these are likely names, and inspect shows which ones a file really has (references/scorecard.md).
COLUMNS = {
    "video": ("content", "video", "videoid", "videotitle", "title", "contenttitle"),
    "search_term": ("searchterm", "searchterms", "youtubesearchterm", "youtubesearchterms"),
    "traffic_source": ("trafficsource", "trafficsources", "trafficsourcetype"),
    "impressions": ("impressions",),
    "click_through": ("impressionsclickthroughrate", "impressionsctr", "clickthroughrate", "ctr"),
    "average_view_duration": ("averageviewduration", "avgviewduration"),
    "engaged_views": ("engagedviews",),
    "views": ("views",),
    "new_viewers": ("newviewers",),
    "returning_viewers": ("returningviewers",),
    "casual_viewers": ("casualviewers",),
    "regular_viewers": ("regularviewers",),
}
SAYS = {"video": "the video", "search_term": "a search term", "traffic_source": "a traffic source", "date": "the day a row is for"}
YT_ID = re.compile(r"(?:[?&]v=|youtu\.be/|/shorts/|/live/)([\w-]{6,})")


class Bad(Exception):
    """A bad command: exit 2."""


class Refused(Exception):
    """Refused: exit 1, nothing written."""


def say(lines, nxt, code=0):
    for x in lines:
        print(x)
    print("NEXT: " + yc.tell(nxt))
    return code


def me(rest=""):
    return (yc.script("yt_scorecard.py") + " " + rest).strip()


def a_date(s, name):
    d = yc.real_date(s)
    if not d:
        raise Bad("Give {} as a real date written 2027-01-05.".format(name))
    return d


def in_folder(name, what, ends=None):
    p = yc.safe_path(name)
    if not p:
        raise Bad(yc.why_not(name))
    if ends and p.suffix.lower() not in ends:
        raise Bad("{} must be a {} file: {}".format(what, " or ".join(ends), name))
    return p


def read_obj(name):
    """The JSON object in a file; None when there is no such file. A file that is there and does not load stops the run
    (yc.Damaged): a damaged log is never read as "no videos"."""
    return yc.json_file(name)


# --- numbers ----------------------------------------------------------------------------------------------------------------

def clean(cell):
    return re.sub(r"[\s\u00a0\u202f]+", " ", str(cell if cell is not None else "")).strip()


TWO_WAYS = object()  # a cell that reads as two different numbers: left out and named, never guessed
SUMMED = ("views", "engaged_views", "impressions")  # counts that can be added up over several rows for one video


def plain_number(cell, kind="count"):
    """A number from a cell: "1,234", "1.234,5", "4.2%", "4,2 %", "1 234". None when the cell is empty or not a number;
    TWO_WAYS when it can be read as two different numbers. The reading never depends on what separates the columns."""
    if isinstance(cell, bool):
        return None
    if isinstance(cell, (int, float)):
        return float(cell)
    t = clean(cell).rstrip("%").strip().replace("\u2019", "'")
    if " " in t or "'" in t:
        # A space or an apostrophe is a thousands mark only in front of a group of three digits, the same mark all the way:
        # "1 234", "1'234 567", "1 234,5". Anything else ("1 2", "12 34", "3 10", "3'10") is not a number this reads.
        m = re.fullmatch(r"(\d{1,3})((?: \d{3})+|(?:'\d{3})+)([.,]\d+)?", t)
        if not m:
            return None
        t = m.group(1) + re.sub(r"[ ']", "", m.group(2)) + (m.group(3) or "")
        if m.group(3):
            return float(t.replace(",", "."))
    if re.fullmatch(r"\d+", t):
        return float(t)
    m = re.fullmatch(r"(\d+)([.,])(\d+)", t)
    if m:  # one mark
        whole, _, frac = m.groups()
        if len(frac) != 3 or whole.startswith("0") or len(whole) > 3:
            return float(whole + "." + frac)          # 4,2 and 4.25: a decimal mark
        if kind == "count":
            return float(whole + frac)                # a count is whole, so 1,234 and 1.234 are one thousand two hundred thirty-four
        if kind == "percent":
            return float(whole + "." + frac)          # a percentage cannot be in the thousands
        return TWO_WAYS                               # seconds: one thousand, or one and a bit
    if "," in t and "." in t:  # both marks: the last one is the decimal mark, the other groups thousands
        last = max(t.rfind(","), t.rfind("."))
        group = "." if t[last] == "," else ","
        head, frac = t[:last], t[last + 1:]
        if not frac.isdigit() or not re.fullmatch(r"\d{1,3}(?:" + re.escape(group) + r"\d{3})+", head):
            return None
        return float(head.replace(group, "") + "." + frac)
    if re.fullmatch(r"\d{1,3}(?:,\d{3})+|\d{1,3}(?:\.\d{3})+", t):
        return float(re.sub(r"[.,]", "", t))
    return None


def seconds(cell):
    """Seconds from "3:10", "0:03:10" or a whole number of seconds; None when it is neither. A duration written with a
    decimal mark ("4.2", "0.0029", which is what a spreadsheet program can make of 4:12) is not read: it is left out and named."""
    m = yc.STAMP.match(clean(cell)) if isinstance(cell, str) else None
    if m and int(m.group(2)) < 60 * (1 if m.group(1) else 100) and int(m.group(3)) < 60:
        return float(int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3)))
    v = plain_number(cell, "time")
    if isinstance(cell, str) and v is not None and v is not TWO_WAYS and re.search(r"[.,]", clean(cell)):
        return None
    return v


def doubt_of(key, cell, v):
    """Why a cell that was read may still be wrong (a spreadsheet program rewrites some cells when a file is saved again),
    or None. The value is kept, and the card names it, so nothing is read literally without a note."""
    kind, t = KIND[key], clean(cell)
    if kind == "time" and v >= 3600:
        return "That is over an hour. A spreadsheet program can turn 4:12 into 4:12:00."
    if kind == "time" and v < 1:
        return "That is no time at all."
    if kind == "time" and v < 5:
        return "That is under five seconds, which is rare for a whole video. A cell may sit under the wrong header in that row."
    if kind == "percent" and v < 0.1 and re.search(r"[1-9]", t):
        return "That is under a tenth of one percent. A spreadsheet program can turn 4.2% into 0.042."
    if kind == "count" and re.fullmatch(r"\d{1,3}\.\d{3}", t):
        return "A point can also be a decimal mark, and then this is a much smaller number."
    return None


def value_of(key, cell, where):
    """The value for a metric; None when the cell holds none; TWO_WAYS when it can be read two ways. A value that is not a
    number at all, below zero or outside what is sane is refused, never trimmed."""
    kind = KIND[key]
    v = seconds(cell) if kind == "time" else plain_number(cell, kind)
    if v is None or v is TWO_WAYS:
        return v
    if not math.isfinite(v):
        raise Refused("{} for {} is not a number ({}). Nothing was written.".format(LABEL[key], where, str(cell)[:20]))
    if v < 0:
        raise Refused("{} for {} is below zero ({}). That reads as a typing mistake. Nothing was written.".format(LABEL[key], where, show_number(v)))
    if kind == "count":
        if v != int(v):
            return TWO_WAYS if isinstance(cell, str) else None
        if v > BIG:
            raise Refused("{} for {} is {:,}, more than this scorecard takes for one video ({:,}). That reads as a typing or export mistake. Nothing was written.".format(
                LABEL[key], where, int(v), BIG))
        return int(v)
    if kind == "percent" and v > 100:
        raise Refused("{} for {} is {}%, and a percentage stops at 100. That reads as a typing or export mistake. Nothing was written.".format(LABEL[key], where, show_number(v)))
    if kind == "time" and v > DAY:
        raise Refused("{} for {} is longer than 12 hours. That reads as a typing or export mistake. Nothing was written.".format(LABEL[key], where))
    return round(v, 2) if kind == "percent" else int(round(v))


def show_number(v):
    return "{:,}".format(int(v)) if float(v) == int(v) else "{:,.2f}".format(v).rstrip("0").rstrip(".")


def show(key, v):
    if KIND[key] == "percent":
        return show_number(v) + "%"
    if KIND[key] == "time":
        v = int(v)
        return "{}:{:02d}:{:02d}".format(v // 3600, v % 3600 // 60, v % 60) if v >= 3600 else "{}:{:02d}".format(v // 60, v % 60)
    return show_number(v)


# --- the export ---------------------------------------------------------------------------------------------------------

def decode(raw):
    if raw[:3] == b"\xef\xbb\xbf":
        return raw[3:].decode("utf-8", "replace")
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", "replace")
    if b"\x00" in raw[:200]:
        return raw.decode("utf-16-le" if raw[1:2] == b"\x00" else "utf-16-be", "replace")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", "replace")


def header_key(h):
    return re.sub(r"[^a-z0-9]+", "", re.sub(r"\([^)]*\)", "", clean(h).lower()))


def qualifier(h):
    """What a header says in parentheses, when that changes what the column holds: "Views (%)", "Views (last 48 hours)",
    "Average view duration (minutes)". The "(%)" on a click-through header says nothing new and is not one."""
    notes = [x.strip().lower() for x in re.findall(r"\(([^)]*)\)", clean(h))]
    return [x for x in notes if x]


DATE_HEADERS = ("date", "day")
ALL_HEADERS = None   # every header name this script knows, filled in below
MONTHS = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}


def row_date(cell):
    """The day a row is for, from "2027-01-05", "2027/01/05", "Jan 5, 2027" or "5 Jan 2027"; None when the cell does not
    read as one day (a date written with numbers only in another order can be read two ways, so it is not read)."""
    t = clean(cell)
    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?:[T ]\S*)?", t)
    if m:
        return yc.real_date("{}-{:02d}-{:02d}".format(m.group(1), int(m.group(2)), int(m.group(3))))
    m = re.fullmatch(r"([A-Za-z]{3,9})\.? (\d{1,2}),? (\d{4})", t) or None
    if m and m.group(1)[:3].lower() in MONTHS:
        return yc.real_date("{}-{:02d}-{:02d}".format(m.group(3), MONTHS[m.group(1)[:3].lower()], int(m.group(2))))
    m = re.fullmatch(r"(\d{1,2}) ([A-Za-z]{3,9})\.?,? (\d{4})", t)
    if m and m.group(2)[:3].lower() in MONTHS:
        return yc.real_date("{}-{:02d}-{:02d}".format(m.group(3), MONTHS[m.group(2)[:3].lower()], int(m.group(1))))
    return None


MAX_EXPORT = 5000000  # bytes


def read_table(path):
    """(header cells, rows, the separator's name) for an export file."""
    if Path(path).stat().st_size > MAX_EXPORT:
        raise Refused("{} is larger than this script reads (5 MB), so nothing was read from it. Export a shorter date range, or type the numbers.".format(yc.shown(path)))
    text = decode(Path(path).read_bytes()).replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    if "\x00" in text or sum(1 for ch in text[:4000] if ord(ch) < 32 and ch not in "\n\t") > 8:
        raise Refused("{} does not read as a text table (it looks like another kind of file). Nothing was read from it.".format(yc.shown(path)))
    lines = [l for l in text.split("\n") if l.strip()]
    if not lines:
        raise Refused("{} is empty. Nothing was read from it.".format(path))
    sep = max((",", ";", "\t"), key=lambda s: lines[0].count(s))
    rows = [[clean(c) for c in r] for r in csv.reader(io.StringIO("\n".join(lines)), delimiter=sep)]
    return rows[0], [r for r in rows[1:] if any(r)], {",": "commas", ";": "semicolons", "\t": "tabs"}[sep]


def columns(header):
    """({what: column index}, [(header, why not used)], [headers with no rule]) for a header row. The first header that fits wins."""
    found, unused, unread = {}, [], []
    for i, h in enumerate(header):
        k = header_key(h)
        if "subscriber" in k:
            unused.append((h, NEVER_A_GOAL))
            continue
        what = next((w for w, names in COLUMNS.items() if k in names), None)
        if what in KIND and [q for q in qualifier(h) if not (q == "%" and KIND[what] == "percent")]:
            unread.append(h)   # "Views (%)" is not views: a qualified column is never read as the plain one
            continue
        if what is None and k in DATE_HEADERS and "date" not in found:
            found["date"] = i
            continue
        if what == "video":
            found.setdefault("video", []).append(i)
        elif what and what not in found:
            found[what] = i
        elif h:
            unread.append(h)
    return found, unused, unread


ALL_HEADERS = {n for names in COLUMNS.values() for n in names} | set(DATE_HEADERS)


def second_header(row, header):
    """True when a row below the first one is a header row again: two tables stacked in one file."""
    keys = [header_key(c) for c in row if c]
    known = [k for k in keys if k in ALL_HEADERS]
    return len(known) >= 2 and not any(re.search(r"\d", c) for c in row) and (len(known) == len(keys) or keys[:2] == [header_key(c) for c in header[:2]])


def said_of(what):
    return SAYS.get(what) or LABEL[what].lower() + (" ({})".format(EVERY_START) if what == "views" else "")


def videos_known():
    """{id: {kind, title, published, keys}} for every pack and Short here. keys are what an export row may call the video."""
    log = yc.log_file(FOLDER + "/log.json") or {}
    out = {}
    for sub, kind in (("packs", "long"), ("shorts", "short")):
        for f in sorted((Path(FOLDER) / sub).glob("*.json")):
            d = read_obj(f)
            if not d or not yc.ID.match(str(d.get("id") or "")):
                continue
            title = (d.get("youtube") or {}).get("title") if kind == "short" and isinstance(d.get("youtube"), dict) else yc.chosen_title(d) if kind == "long" else None
            mins = d.get("length_minutes") if kind == "long" else None
            out[d["id"]] = {"kind": kind, "title": title if isinstance(title, str) else None, "published": None, "keys": {d["id"].casefold()},
                            "length": int(mins * 60) if isinstance(mins, (int, float)) and not isinstance(mins, bool) and 0 < mins <= 720 else None}
            if isinstance(title, str) and title.strip():
                out[d["id"]]["keys"].add(clean(title).casefold())
    for e in yc.lst(log.get("published")):
        if isinstance(e, dict) and e.get("id") in out and yc.real_date(e.get("date")):
            out[e["id"]]["published"] = e["date"]
            m = YT_ID.search(str(e.get("url") or ""))
            if m:
                out[e["id"]]["keys"].add(m.group(1).casefold())
    return out, log


def match(cells, known):
    hits = {vid for vid, v in known.items() for c in cells if c and c.casefold() in v["keys"]}
    return hits.pop() if len(hits) == 1 else None


def named_in(path, known):
    """The video an export file is named for (its id is in the file name), or None for the whole channel."""
    hits = sorted((vid for vid in known if vid in Path(path).name), key=len)
    return hits[-1] if hits else None


TOTAL_WORDS = ("total", "totals", "subtotal", "subtotals", "grandtotal", "sum")


def is_total(cells):
    return any(header_key(c) in TOTAL_WORDS for c in cells)


def read_export(path, known, period=None):
    """What one export file holds: {"kind", "rows": {id: {key: value}}, "terms": [...], "search": n, "for": id, ...}.
    A number is right or it is absent: a row whose cell count differs from the header's is not read; a cell that is there
    and is not a number is left out; several rows for one video, one search term or one traffic source are added up only
    where every row has a readable count. A second header row ends the reading (two tables in one file are never added
    together). With a Date column and a period (first day, last day), rows for other days are left out, and a row whose
    day cannot be read is never added up. A video's own Total row is used in place of its detail rows. Values that cannot
    be true together are left out. Everything left out is counted and named (honest_notes)."""
    header, rows, sep = read_table(path)
    found, unused, unread = columns(header)
    width = len(header)
    info = {"file": str(path), "header": header, "found": found, "unused": unused, "unread": unread, "sep": sep, "count": len(rows),
            "rows": {}, "terms": [], "search": None, "for": named_in(path, known), "unmatched": 0, "total": 0, "kind": None,
            "matched": 0, "repeats": {}, "two_ways": [], "misaligned": 0, "loose": 0, "broken": {}, "left_out": {}, "no_number": {},
            "unread_cells": [], "doubts": [], "search_rows": 0, "search_left": None,
            "second_table": 0, "outside": 0, "undated": 0, "undated_for": set(), "fractions": [], "impossible": [], "own_total": {}, "dated": "date" in found,
            "period": period}
    where = Path(path).name
    for at, r in enumerate(rows):
        if second_header(r, header):
            info["second_table"] = len(rows) - at   # that row and every row under it: another table, not read with these headers
            rows = rows[:at]
            break

    def read_cell(vid, key, cell, got):
        """Reads one cell into got; a cell that cannot be read is noted and its key returned."""
        v = value_of(key, cell, "{} in {}".format(vid, where) if vid else where)
        if v is TWO_WAYS:
            info["two_ways"].append((vid, key, cell))
            return key
        if v is None:
            if cell != "":
                info["unread_cells"].append((vid, key, cell))
            return key
        if KIND[key] == "percent" and 0 < v < 1 and "%" not in str(cell):
            info["fractions"].append((vid, key, cell))   # 0.125 with no percent sign: 12.5% as a fraction, or 0.125%. Never guessed.
            return key
        got[key] = v
        why = doubt_of(key, cell, v)
        if why:
            info["doubts"].append((vid, key, cell, show(key, v), why))
        return None

    def day_of(r):
        """"in", "out" or "unread" for a row, by its Date cell and the period; "in" when there is no Date column or no period."""
        if "date" not in found or period is None:
            return "in"
        d = row_date(r[found["date"]]) if found["date"] < len(r) else None
        if d is None:
            return "unread"
        return "in" if period[0] <= d <= period[1] else "out"

    if "video" in found:
        info["kind"] = "videos"
        per, bad, totals = {}, {}, {}
        for r in rows:
            cells = [r[i] for i in found["video"] if i < len(r)]
            vid = match(cells, known)
            total_row = is_total(r)
            if total_row and (not vid or len(r) != width):   # the table's own Total row (or one that cannot be tied to a video): left out
                info["total"] += 1
                continue
            if len(r) != width:  # an unquoted comma, a cell too many or too few: every cell after it may sit under the wrong header
                info["misaligned"] += 1
                if vid:
                    info["broken"][vid] = info["broken"].get(vid, 0) + 1
                else:
                    info["loose"] += 1
                continue
            if not vid:
                info["unmatched"] += 1
                continue
            if not total_row:
                day = day_of(r)
                if day == "out":
                    info["outside"] += 1
                    continue
                if day == "unread":
                    info["undated"] += 1
                    info["undated_for"].add(vid)
                    continue
            info["matched"] += 1
            got = {}
            for key, i in found.items():
                if key in KIND and read_cell(vid, key, r[i], got):
                    bad.setdefault(vid, set()).add(key)
            wrong = impossible(got, known.get(vid) or {})
            if wrong:
                info["impossible"].append((vid, wrong[1]))
                for key in wrong[0]:
                    got.pop(key, None)
                    bad.setdefault(vid, set()).add(key)
            if total_row:
                totals.setdefault(vid, []).append(got)
            else:
                per.setdefault(vid, []).append(got)
        for vid in info["broken"]:
            info["rows"][vid] = {}   # a row of this video did not line up, so its other rows cannot stand for the video
        for vid in info["undated_for"]:
            info["rows"][vid] = {}   # a row of this video has a day that cannot be read: it may or may not belong to the period
        for vid in set(per) | set(totals):
            if vid in info["broken"] or vid in info["undated_for"]:
                continue
            recs = per.get(vid, [])
            if vid in totals:
                # The video's own Total row is used as it stands and its detail rows are never added to it. It is used only
                # when it can be that: one Total row, and counts that equal the detail rows added up. A Total row that does
                # not match (it may be the whole table's total) leaves the video's numbers out.
                tot = totals[vid][0]
                sums = {k: sum(x[k] for x in recs) for k in SUMMED if recs and all(k in x for x in recs)}
                shared = [k for k in sums if k in tot]
                if len(totals[vid]) > 1:
                    info["own_total"][vid], info["rows"][vid] = -1, {}
                elif recs and (not shared or any(tot[k] != sums[k] for k in shared)):
                    info["own_total"][vid], info["rows"][vid] = -2, {}
                else:
                    info["own_total"][vid], info["rows"][vid] = len(recs), dict(tot)
                continue
            if len(recs) == 1:
                info["rows"][vid] = dict(recs[0])
                continue
            # Several rows for one video (one row per day): counts are added up where every row has one; the rest is left out.
            info["repeats"][vid] = len(recs)
            seen = [k for k, _, _ in METRICS if any(k in x for x in recs) or k in bad.get(vid, ())]
            sums = {} if info["loose"] else {k: sum(x[k] for x in recs) for k in SUMMED if all(k in x for x in recs) and k not in bad.get(vid, ())}
            info["rows"][vid] = sums
            info["left_out"][vid] = [k for k in seen if k not in SUMMED]
            info["no_number"][vid] = [k for k in seen if k in SUMMED and k not in sums]
    elif "search_term" in found or "traffic_source" in found:
        info["kind"] = "terms" if "search_term" in found else "traffic"
        col = found.get("search_term", found.get("traffic_source"))
        groups, order = {}, []
        for r in rows:
            name = r[col] if col < len(r) else ""
            if is_total([name]) or is_total(r[:1]):
                info["total"] += 1
                continue
            if len(r) != width:
                info["misaligned"] += 1
                continue
            if not name:
                continue
            day = day_of(r)
            if day == "out":
                info["outside"] += 1
                continue
            g = groups.get(name.casefold())
            if g is None:
                g = groups[name.casefold()] = {"name": name, "n": 0, "sum": 0, "bad": False}
                order.append(g)
            if day == "unread":
                info["undated"] += 1
                g["bad"] = True   # a row of this term or source may or may not belong to the period: its sum is not known
                g["n"] += 1
                continue
            g["n"] += 1
            if "views" in found:
                got = {}
                if read_cell(None, "views", r[found["views"]], got):
                    g["bad"] = True   # a row of this term or source has no readable count: its sum would be too small
                else:
                    g["sum"] += got["views"]
        if info["kind"] == "terms":
            if info["undated"]:
                order = [g for g in order if not g["bad"]]   # a term with a row of an unknown day is not ranked
            ranked = sorted(range(len(order)), key=lambda i: (-order[i]["sum"], i))
            info["terms"] = [yc.norm(order[i]["name"])[:TERM_MAX] for i in ranked[:MOST_TERMS]]
        else:
            g = next((x for x in order if header_key(x["name"]) == "youtubesearch"), None)
            if g and "views" in found:
                info["search_rows"] = g["n"]
                if info["misaligned"]:
                    info["search_left"] = "a row that did not line up with the headers could be one of its rows"
                elif info["undated"] and g["bad"]:
                    info["search_left"] = "the day of one of its rows cannot be read, so it may or may not belong to this period"
                elif g["bad"]:
                    info["search_left"] = "one of its rows has no number this script can read"
                else:
                    info["search"] = g["sum"]
    return info


def impossible(got, video):
    """([keys to leave out], why) when the numbers of one row cannot be true together, else None: more engaged views than
    views, or (for a long video whose pack gives its length) viewers staying longer on average than the video runs. A row
    like that usually has its cells under the wrong headers."""
    if "engaged_views" in got and "views" in got and got["engaged_views"] > got["views"]:
        return (["engaged_views", "views"], "engaged views ({}) are more than views ({}), which cannot be, so both were left out".format(
            show_number(got["engaged_views"]), show_number(got["views"])))
    length = video.get("length")
    if "average_view_duration" in got and length and got["average_view_duration"] > length:
        return (["average_view_duration"], "average view duration ({}) is longer than the video's length in its pack ({}), so it was left out".format(
            show("average_view_duration", got["average_view_duration"]), show("average_view_duration", length)))
    return None


def search_source(info):
    return "export, added up from {} rows".format(info["search_rows"]) if info["search_rows"] > 1 else "export"


def honest_notes(info, known, name):
    """What an export left out, and why, in plain words: for inspect and for the card."""
    out = []
    called = lambda vid: "\"{}\"".format(known[vid]["title"]) if vid in known and known[vid].get("title") else "one video"  # noqa: E731
    labels = lambda keys: ", ".join(LABEL[k].lower() for k in keys)  # noqa: E731
    was = lambda keys: "was" if len(keys) == 1 else "were"  # noqa: E731
    rows_ = lambda n: "1 row" if n == 1 else "{} rows".format(n)  # noqa: E731
    if info["second_table"]:
        out.append("{}: a second header row was found, so this file holds two tables one under the other. Only the first was read; the {} from the second "
                   "header down {} left out, and nothing is added across the two. Save the second table as a file of its own.".format(
                       name, rows_(info["second_table"]), "was" if info["second_table"] == 1 else "were"))
    if info["outside"]:
        out.append("{}: {} dated outside this period ({} to {}) {} left out.".format(
            name, rows_(info["outside"]), info["period"][0].isoformat(), info["period"][1].isoformat(), "was" if info["outside"] == 1 else "were"))
    if info["undated"]:
        out.append("{}: {} {} a day this script cannot read, so {} could not be checked against the period and nothing was added up from {}. "
                   "Write the day as 2027-01-05, or type the numbers.".format(name, rows_(info["undated"]), "has" if info["undated"] == 1 else "have",
                                                                              "it" if info["undated"] == 1 else "they", "it" if info["undated"] == 1 else "them"))
    elif info["dated"] and info["period"] is None and info["count"] > 1:
        out.append("{}: it has a Date column. When a card is made, rows dated outside the card's period are left out.".format(name))
    for vid, n in sorted(info["own_total"].items()):
        out.append("{}: {} has {}.".format(
            name, called(vid), "a Total row of its own, so that row was used and its {} not added to it".format("1 other row was" if n == 1 else "{} other rows were".format(n)) if n >= 0
            else "more than one Total row, so none of its numbers were read. Type them instead" if n == -1
            else "a Total row that does not match its other rows added up (it may be the total of the whole table), so none of its numbers were read. Type them instead"))
    for vid, why in info["impossible"]:
        out.append("{}: for {}, {}. Cells may sit under the wrong headers in that row. Type those numbers instead.".format(name, called(vid), why))
    for vid, key, cell in info["fractions"]:
        out.append("{}: {} for {} is written \"{}\" with no percent sign. It could be a fraction or a percent ({}% or {}%), so it was left out. "
                   "Type that number instead.".format(name, LABEL[key].lower(), called(vid) if vid else "a row", str(cell)[:20],
                                                      show_number(round(float(plain_number(cell, "percent")) * 100, 2)), show_number(plain_number(cell, "percent"))))
    if info["misaligned"]:
        n = info["misaligned"]
        out.append("{}: {} did not line up with the headers and {} left out (a comma inside a number or a title, written without quotes, does that). "
                   "Nothing is read from a row like that. Type its numbers instead.".format(name, "1 row" if n == 1 else "{} rows".format(n), "was" if n == 1 else "were"))
    for vid in sorted(info["broken"]):
        out.append("{}: a row for {} did not line up with the headers, so none of that video's numbers were read from this file. Type them instead.".format(name, called(vid)))
    for vid, n in sorted(info["repeats"].items()):
        left, none, summed = info["left_out"].get(vid, []), info["no_number"].get(vid, []), sorted(info["rows"].get(vid, {}))
        text = "{}: {} rows for {}, so this file has more than one row per video (one row per day, it seems). ".format(name, n, called(vid))
        text += "The counts were added up" if summed else "Nothing was added up"
        if left:
            text += "; {} cannot be added up honestly and {} left out".format(labels(left), was(left))
        if none and info["loose"]:
            text += "; a row that did not line up could belong to any video, so {} {} left out too".format(labels(none), was(none))
        elif none:
            text += "; {} had a row with no number this script can read, so {} left out too".format(labels(none), "it was" if len(none) == 1 else "they were")
        out.append(text + ". Use the table with one row per video, or type those numbers.")
    for vid, key, cell in info["two_ways"]:
        out.append("{}: {} for {} is written \"{}\", which can be read two ways, so it was left out. Type that number instead.".format(
            name, LABEL[key].lower(), called(vid) if vid else "a row", str(cell)[:20]))
    for vid, key, cell in info["unread_cells"]:
        out.append("{}: {} for {} is written \"{}\", which this script cannot read as a number, so it was left out. Type that number instead.".format(
            name, LABEL[key].lower(), called(vid) if vid else "a row", str(cell)[:20]))
    for vid, key, cell, read_as, why in info["doubts"]:
        out.append("{}: {} for {} is written \"{}\" and was read as {}. {} If that is not what YouTube Studio shows, type the number instead.".format(
            name, LABEL[key].lower(), called(vid) if vid else "a row", str(cell)[:20], read_as, why))
    if info["kind"] == "traffic" and info["search_left"]:
        out.append("{}: views from YouTube search were left out, because {}. Type that number instead.".format(name, info["search_left"]))
    elif info["kind"] == "traffic" and info["search_rows"] > 1:
        out.append("{}: {} rows for YouTube search (one row per day, it seems), so their views were added up.".format(name, info["search_rows"]))
    return out


def cmd_inspect(args):
    if len(args) != 1 or args[0].startswith("--"):
        raise Bad("Give one export file to look at.")
    p = in_folder(args[0], "The export", (".csv", ".tsv", ".txt"))
    known, _ = videos_known()
    info = read_export(p, known)
    lines = ["Looked at {}: {} below the header, columns separated by {}. Nothing was changed.".format(
        args[0], "1 row" if info["count"] == 1 else "{} rows".format(info["count"]), info["sep"])]
    cols = [(info["header"][i], said_of(w)) for w, idx in info["found"].items() for i in (idx if isinstance(idx, list) else [idx])]
    lines.append("Columns it reads:" if cols else "Columns it reads: none.")
    lines += ["  {} : {}".format(h, what) for h, what in cols]
    if info["unused"]:
        lines.append("Columns it does not use:")
        lines += ["  {} : {}".format(h, why) for h, why in info["unused"]]
    if info["unread"]:
        lines.append("Columns it has no rule for (not read; nothing is guessed):")
        lines += ["  {}".format(h) for h in info["unread"]]
    if info["kind"] == "videos":
        lines.append("Rows: {} tied to {} of yours, {} tied to none (left out){}{}.".format(
            info["matched"], "1 video" if len(info["rows"]) == 1 else "{} videos".format(len(info["rows"])), info["unmatched"],
            ", {} that did not line up with the headers (left out)".format(info["misaligned"]) if info["misaligned"] else "",
            ", and the Total row is left out" if info["total"] else ""))
        if info["unmatched"] and not info["rows"]:
            lines.append("A row is tied to a video by its title, its YouTube id (kept when the published link is logged) or its pack id.")
    elif info["kind"] == "terms":
        lines.append("A search terms table, for {}. It holds {}.".format(info["for"] or "the whole channel (no video id in the file name)",
                                                                       "1 term" if len(info["terms"]) == 1 else "{} terms it would keep".format(len(info["terms"]))))
    elif info["kind"] == "traffic":
        lines.append("A traffic source table, for {}. Views from YouTube search: {}.".format(
            info["for"] or "the whole channel (no video id in the file name)",
            "{}{}".format(show_number(info["search"]), " (added up from {} rows)".format(info["search_rows"]) if info["search_rows"] > 1 else "") if info["search"] is not None
            else "left out (see below)" if info["search_left"] else "no row for it"))
    else:
        lines.append("No column here names a video, a search term or a traffic source, so this script would read nothing from the file.")
        return say(lines, "Type the numbers instead (the typed file at the top of yt_scorecard.py); typed numbers always work.", 0)
    lines += ["Left out: " + n.split(": ", 1)[1] for n in honest_notes(info, known, Path(args[0]).name)]
    return say(lines, "If a column you need is listed as not read, type that number instead. Then: {}".format(
        me("period --from <date> --to <date> --export {}".format(args[0]))))


# --- the typed numbers ------------------------------------------------------------------------------------------------------

def typed_strings(v, where, notes):
    out = []
    for x in (v if isinstance(v, list) else [v]):
        if isinstance(x, str) and x.strip():
            f, _ = yc.text_problems(x, where)
            if any(label == "secret" for label, _, _ in f):
                raise Refused("{} holds something shaped like a key or a token. Nothing was written.".format(where))
            out.append(clean(yc.norm(x))[:TERM_MAX])
    if len(out) > MOST_TERMS:
        notes.append("{}: the first {} search terms are kept.".format(where, MOST_TERMS))
    return out[:MOST_TERMS]


def read_typed(name, known, notes):
    """({id: {key: value}}, {id: terms}, {id: note}, channel numbers, channel terms) from the typed file."""
    data = read_obj(name)
    if data is None:
        raise Refused("{} is not a file this script can read as typed numbers (one {{...}} with \"videos\"). Nothing was written.".format(name))
    nums, terms, leaves, chan, chan_terms = {}, {}, {}, {}, []
    if "videos" in data and not isinstance(data["videos"], dict):
        raise Refused("In the typed file, \"videos\" must be written as {...}, with one entry for each video id. Nothing was written.")
    vids = data.get("videos") or {}
    for odd in sorted(set(data) - {"videos", "channel"}):
        notes.append("Typed file: \"{}\" is not read{}.".format(odd, " ({})".format(NEVER_A_GOAL) if "subscriber" in odd.lower() else ""))
    for vid, rec in vids.items():
        if vid not in known:
            raise Refused("The typed file names {}, and there is no pack or Short here with that id. Nothing was written.".format(vid))
        if not isinstance(rec, dict):
            raise Refused("The typed numbers for {} must be written as {{...}}, such as {{\"views\": 520}}. Nothing was written.".format(vid))
        for k, v in rec.items():
            if k in KIND:
                got = value_of(k, v, vid)
                if got is None or got is TWO_WAYS:
                    raise Refused("The typed {} for {} is not a number this script can read ({}). Nothing was written.".format(LABEL[k].lower(), vid, str(v)[:30]))
                nums.setdefault(vid, {})[k] = got
            elif k == "search_terms":
                terms[vid] = typed_strings(v, "search terms for " + vid, notes)
            elif k == "leaves_at" and isinstance(v, str) and v.strip():
                typed_strings(v, "where viewers leave, " + vid, notes)  # refuses anything shaped like a key
                leaves[vid] = clean(yc.norm(v))[:NOTE_MAX]
            elif "subscriber" in k.lower():
                notes.append("Typed file, {}: \"{}\" is {}.".format(vid, k, NEVER_A_GOAL))
            else:
                notes.append("Typed file, {}: \"{}\" is not read (no rule for it).".format(vid, k))
    for k, v in (data.get("channel") if isinstance(data.get("channel"), dict) else {}).items():
        if k in CHANNEL_KEYS:
            got = value_of(k, v, "the channel")
            if got is None or got is TWO_WAYS:
                raise Refused("The typed {} for the channel is not a number this script can read. Nothing was written.".format(LABEL[k].lower()))
            chan[k] = got
        elif k == "search_terms":
            chan_terms = typed_strings(v, "search terms for the channel", notes)
        elif "subscriber" in k.lower():
            notes.append("Typed file, channel: \"{}\" is {}.".format(k, NEVER_A_GOAL))
        else:
            notes.append("Typed file, channel: \"{}\" is not read (no rule for it).".format(k))
    return nums, terms, leaves, chan, chan_terms


# --- the builder's own earlier videos --------------------------------------------------------------------------------------

def earlier_cards(start):
    """Scorecards whose period ended before this one began, oldest first."""
    out = []
    for f in sorted(Path(CARDS).glob("*.json")):
        d = read_obj(f)
        per = d.get("period") if d and isinstance(d.get("period"), dict) else {}
        if isinstance(d.get("videos") if d else None, dict) and yc.real_date(per.get("to")) and yc.real_date(per["to"]) < start:
            out.append((per["to"], d))
    return [d for _, d in sorted(out, key=lambda x: x[0])]


def own_past(cards, videos):
    """{id: {"kind", "published", key: value}}: the latest recorded value of each earlier video, then this card's own."""
    pool = {}
    for d in cards + [{"videos": videos}]:
        for vid, v in d["videos"].items():
            if not isinstance(v, dict) or not yc.real_date(v.get("published")):
                continue
            rec = pool.setdefault(vid, {"kind": v.get("kind"), "published": v["published"]})
            for k, n in (v.get("numbers") or {}).items():
                if k in KIND and isinstance(n, dict) and isinstance(n.get("value"), (int, float)) and not isinstance(n.get("value"), bool):
                    rec[k] = n["value"]
    return pool


def compare(vid, v, pool):
    """{key: {"verdict", "median", "of"}} against the builder's own earlier videos of the same kind; "of" under three says not enough."""
    out = {}
    for k in COMPARED:
        mine = (v["numbers"].get(k) or {}).get("value")
        if mine is None or not v.get("published"):
            continue
        before = [p[k] for other, p in pool.items() if other != vid and p.get("kind") == v["kind"] and p["published"] < v["published"] and k in p]
        if len(before) < ENOUGH:
            out[k] = {"verdict": NOT_ENOUGH, "of": len(before)}
            continue
        mid = statistics.median(before)
        verdict = "above" if mine > mid * 1.1 else "below" if mine < mid * 0.9 else "about the same as"
        out[k] = {"verdict": verdict, "median": round(mid, 2), "of": len(before)}
    return out


def one_change(videos):
    """At most one thing to change, read from the newest long video that has a comparison. None when there is nothing to say."""
    longs = sorted((v["published"], vid) for vid, v in videos.items() if v["kind"] == "long" and v.get("published")
                   and any("median" in c for c in v["compare"].values()))
    if not longs:
        return None
    c = videos[longs[-1][1]]["compare"]
    verdict = lambda k: (c.get(k) or {}).get("verdict")  # noqa: E731
    if verdict("click_through") == "above" and verdict("average_view_duration") == "below":
        return ("On the next video, make the first 30 seconds pay off the title sooner. This one earned the click and viewers left early, and a high click-through with a "
                "low view duration is how YouTube itself describes clickbait.")
    if verdict("click_through") == "below":
        return "On the next video, rewrite the title options and the thumbnail brief: click-through was below your usual."
    if verdict("average_view_duration") == "below":
        return "On the next video, tighten the first 30 seconds: the question, then the direct answer. View duration was below your usual."
    if verdict("views_from_search") == "below":
        return "On the next video, put the buyer's question in the title in their own words: views from search were below your usual."
    return None


# --- period -----------------------------------------------------------------------------------------------------------------

def partly_inside(log, start, end, key):
    """The weeks with this number in the log that overlap the period without lying wholly inside it, as "2027-W05"."""
    out = []
    for w, rec in sorted((log.get("numbers") or {}).items()) if isinstance(log.get("numbers"), dict) else []:
        m = re.fullmatch(r"(\d{4})-W(\d{2})", str(w))
        if not m or not isinstance(rec, dict) or isinstance(rec.get(key), bool) or not isinstance(rec.get(key), int):
            continue
        try:
            monday = datetime.datetime.strptime("{}-1".format(w), "%G-W%V-%u").date()
        except ValueError:
            continue
        sunday = monday + datetime.timedelta(days=6)
        if monday <= end and sunday >= start and not (start <= monday and sunday <= end):
            out.append(w)
    return out


def weeks_inside(start, end):
    d = start + datetime.timedelta(days=(7 - start.weekday()) % 7)
    out = []
    while d + datetime.timedelta(days=6) <= end:
        y, w, _ = d.isocalendar()
        out.append("{}-W{:02d}".format(y, w))
        d += datetime.timedelta(days=7)
    return out


def flags(args):
    got, i = {"--export": []}, 0
    while i < len(args):
        a = args[i]
        if a not in ("--from", "--to", "--export", "--typed"):
            raise Bad("This command does not take {}.".format(a))
        vals = []
        i += 1
        while i < len(args) and not args[i].startswith("--") and (a == "--export" or not vals):
            vals.append(args[i])
            i += 1
        if not vals:
            raise Bad("{} needs a value after it.".format(a))
        if a == "--export":
            got[a] += vals
        else:
            got[a] = vals[0]
    return got


def line_for(key, v):
    n = v["numbers"].get(key)
    if not n:
        return "- {}: {}".format(LABEL[key], NOT_RECORDED)
    text = "- {}: {} ({}{})".format(LABEL[key], show(key, n["value"]), n["source"], "; " + EVERY_START if key == "views" else "")
    c = v["compare"].get(key)
    if c and "median" in c:
        text += ": {} your usual, {} (the middle of your {} earlier {})".format(c["verdict"], show(key, c["median"]), c["of"], "long videos" if v["kind"] == "long" else "Shorts")
    elif c:
        text += ": " + NOT_ENOUGH
    return text


def cmd_period(args):
    got = flags(args)
    start, end = a_date(got.get("--from"), "--from"), a_date(got.get("--to"), "--to")
    if end < start or (end - start).days > 366:
        raise Bad("--to is on or after --from, and a period is at most a year.")
    exports = [in_folder(x, "An export", (".csv", ".tsv", ".txt")) for x in got["--export"]]
    typed_name = got.get("--typed")
    if typed_name:
        in_folder(typed_name, "The typed numbers", (".json",))
    known, log = videos_known()
    if not Path(FOLDER).is_dir():
        raise Refused("There is no youtube/ folder here yet. Nothing was written.")
    today = yc.today()
    if start > today:
        raise Refused("That period has not started yet (it begins {}). A scorecard reads what has happened. Nothing was written.".format(yc.nice_date(start)))
    notes = []
    if end >= today:
        notes.append("This period is not over yet (it runs to {}), so these are part-way numbers. Run it again after that day.".format(yc.nice_date(end)))
    nums, terms, leaves, chan, chan_terms = read_typed(typed_name, known, notes) if typed_name else ({}, {}, {}, {}, [])
    numbers = {vid: {k: {"value": v, "source": "typed"} for k, v in rec.items()} for vid, rec in nums.items()}
    term_src = {vid: {"value": t, "source": "typed"} for vid, t in terms.items() if t}
    channel = {k: {"value": v, "source": "typed"} for k, v in chan.items()}
    channel_terms = {"value": chan_terms, "source": "typed"} if chan_terms else None
    came = {}       # (video id or None for the channel, key) -> (value, file): what the exports gave, to see two files that disagree
    clash = set()

    def from_export(vid, key, value, src, fname, store):
        """Keeps one number read from an export, unless a typed one is there. Two export files that give different numbers
        for the same thing: neither is kept, and the card says so."""
        if (vid, key) in clash or (key in store and not str(store[key]["source"]).startswith("export")):
            return
        if (vid, key) in came and came[(vid, key)][0] != value:
            clash.add((vid, key))
            store.pop(key, None)
            notes.append("{} and {} give different numbers for {} of {} ({} and {}), so it was left out. Type that number instead.".format(
                came[(vid, key)][1], fname, LABEL[key].lower(), "\"{}\"".format(known[vid]["title"]) if vid in known and known[vid].get("title") else (vid or "the channel"),
                show(key, came[(vid, key)][0]), show(key, value)))
            return
        came.setdefault((vid, key), (value, fname))
        store.setdefault(key, {"value": value, "source": src})

    for p, name in zip(exports, got["--export"]):
        info = read_export(p, known, (start, end))
        if not info["kind"]:
            raise Refused("No column in {} names a video, a search term or a traffic source, so nothing in it can be read. Nothing was written.".format(name))
        for h, why in info["unused"]:
            notes.append("{}: the column \"{}\" is {}.".format(Path(name).name, h, why))
        if info["unread"]:
            notes.append("{}: not read (no rule for it; nothing is guessed): {}.".format(Path(name).name, ", ".join("\"{}\"".format(h) for h in info["unread"])))
        if info["unmatched"]:
            notes.append("{}: {} tied to no video of yours and left out.".format(Path(name).name, "1 row was" if info["unmatched"] == 1 else "{} rows were".format(info["unmatched"])))
        if info["total"]:
            notes.append("{}: the Total row was left out.".format(Path(name).name))
        notes += honest_notes(info, known, Path(name).name)
        for vid, rec in info["rows"].items():
            src = "export, added up from {} rows".format(info["repeats"][vid]) if vid in info["repeats"] else "export"
            for k, v in rec.items():
                from_export(vid, k, v, src, Path(name).name, numbers.setdefault(vid, {}))
        if info["kind"] == "terms" and info["terms"]:
            if info["for"]:
                term_src.setdefault(info["for"], {"value": info["terms"], "source": "export"})
            else:
                channel_terms = channel_terms or {"value": info["terms"], "source": "export"}
        if info["kind"] == "traffic" and info["search"] is not None:
            from_export(info["for"], "views_from_search", info["search"], search_source(info), Path(name).name,
                        numbers.setdefault(info["for"], {}) if info["for"] else channel)
    videos = {}
    for vid, k in sorted(known.items()):
        pub = yc.real_date(k["published"])
        inside = bool(pub and start <= pub <= end)
        if not inside and vid not in numbers and vid not in term_src and vid not in leaves:
            continue
        if pub and pub > end:
            notes.append("{} went out after this period, so its numbers are kept but it is not counted as published in it.".format(vid))
        videos[vid] = {"kind": k["kind"], "title": k["title"], "published": k["published"], "in_period": inside, "numbers": numbers.get(vid, {}),
                       "search_terms": term_src.get(vid), "leaves_at": {"value": leaves[vid], "source": "typed"} if vid in leaves else None}
    pool = own_past(earlier_cards(start), videos)
    for vid, v in videos.items():
        v["compare"] = compare(vid, v, pool)
    totals = {"long_videos": {"value": sum(1 for v in videos.values() if v["in_period"] and v["kind"] == "long"), "source": "log"},
              "shorts": {"value": sum(1 for v in videos.values() if v["in_period"] and v["kind"] == "short"), "source": "log"}}
    for key in TYPED_ONLY:
        typed_vals = [v["numbers"][key]["value"] for v in videos.values() if key in v["numbers"]]
        weeks = [log.get("numbers", {}).get(w, {}).get(key) for w in weeks_inside(start, end)] if isinstance(log.get("numbers"), dict) else []
        weeks = [n for n in weeks if isinstance(n, int) and not isinstance(n, bool)]
        if typed_vals:
            totals[key] = {"value": sum(typed_vals), "source": "typed"}
        elif weeks:
            totals[key] = {"value": sum(weeks), "source": "log"}
        part = partly_inside(log, start, end, key)
        if part and not typed_vals:
            notes.append("{} recorded for {} {} only partly inside this period, so {} not counted here. Use a period of whole weeks (Monday to Sunday), "
                         "or type the number.".format("Sign-ups" if key == "signups" else "Calls", "the week" if len(part) == 1 else "the weeks", " and ".join(part) +
                                                      (" is" if len(part) == 1 else " are"), "it is" if len(part) == 1 else "they are"))
    for key in CHANNEL_KEYS:
        if key in channel:
            totals[key] = channel[key]
            continue
        vals = [(v["numbers"][key]["value"], v["numbers"][key]["source"]) for v in videos.values() if v["kind"] == "long" and v["in_period"] and key in v["numbers"]]
        if vals and key == "views_from_search":
            totals[key] = {"value": sum(x for x, _ in vals), "source": vals[0][1] if len({s for _, s in vals}) == 1 else "typed and export", "of": len(vals), "how": "sum"}
        elif vals:
            totals[key] = {"value": round(statistics.median([x for x, _ in vals]), 2), "source": vals[0][1] if len({s for _, s in vals}) == 1 else "typed and export",
                           "of": len(vals), "how": "median"}
    for key, tot in totals.items():
        if key in KIND:
            tot["text"] = show(key, tot["value"])  # as a person reads it; yt_log.py file-lines prints this
    change = one_change(videos)
    if any(str(n.get("source", "")).startswith("export") for v in videos.values() for n in v["numbers"].values()):
        notes.append("Numbers marked export were read from your file by its column names, which are not confirmed against a real YouTube Studio export. "
                     "If one looks wrong, type it instead: a typed number always wins.")
    name = "{}-to-{}".format(start.isoformat(), end.isoformat())
    card = {"period": {"from": start.isoformat(), "to": end.isoformat()}, "videos": videos, "totals": totals, "channel_search_terms": channel_terms,
            "change": change, "notes": notes}

    def total_line(key, label):
        t = totals.get(key)
        if not t:
            return "- {}: {}".format(label, NOT_RECORDED)
        how = ", the {} of {} long videos".format("middle" if t["how"] == "median" else "sum", t["of"]) if t.get("how") and t["of"] > 1 else ""
        return "- {}: {} ({}{})".format(label, show(key, t["value"]) if key in KIND else t["value"], t["source"], how)

    md = ["# YouTube scorecard: {} to {}".format(yc.nice_date(start), yc.nice_date(end)), "",
          "Period: {} to {}. Every number says where it came from: typed, export or log. What nobody recorded reads \"{}\", never zero. "
          "Each video is compared only with your own earlier videos. Nothing here is a target, and subscriber count is never a goal here.".format(
              start.isoformat(), end.isoformat(), NOT_RECORDED), "", "## The period", "",
          total_line("long_videos", "Long videos published"), total_line("shorts", "Shorts published"),
          total_line("signups", "Sign-ups from tagged links"), total_line("calls", "Calls from tagged links"),
          total_line("views_from_search", "Views from search"), total_line("click_through", "Impressions click-through"),
          total_line("average_view_duration", "Average view duration")]
    if channel_terms:
        md.append("- Search terms, whole channel: {} ({})".format(", ".join("\"{}\"".format(x) for x in channel_terms["value"]), channel_terms["source"]))
    md += ["", "## Each video", ""]
    if not videos:
        md += ["No video went out in this period and no number was given for one.", ""]
    for vid, v in sorted(videos.items(), key=lambda x: (x[1]["published"] or "9999", x[0])):
        md.append("### {} ({}{})".format(v["title"] or vid, "long video" if v["kind"] == "long" else "Short",
                                        ", out {}".format(yc.nice_date(v["published"])) if v["published"] else ", not logged as published"))
        md.append("")
        st = v["search_terms"]
        md.append("- Search terms: {}".format("{} ({})".format(", ".join("\"{}\"".format(x) for x in st["value"]), st["source"]) if st else NOT_RECORDED))
        for key, _, _ in METRICS:
            if key in ("casual_viewers", "regular_viewers") and key not in v["numbers"]:
                continue
            md.append(line_for(key, v))
            if key == "average_view_duration":
                md.append("- Where viewers leave: {}".format("{} (typed)".format(v["leaves_at"]["value"]) if v["leaves_at"] else NOT_RECORDED))
        md.append("")
    md += ["## One thing to change", "", change or ("Nothing to change this time. Keep the rhythm." if any("median" in c for v in videos.values() for c in v["compare"].values())
                                                   else "Not enough of your own videos yet to compare, so nothing to change. Keep the rhythm."), "",
           "## Notes", "", "- " + RANGE, "- Views are labeled \"{}\": since August 2026 a view counts from the first frame, so engaged views is the number to read.".format(EVERY_START)]
    md += ["- " + n for n in notes]
    md.append("")
    targets = [yc.safe_path("{}/{}.{}".format(CARDS, name, ext), must_exist=False) for ext in ("json", "md")]
    if not all(targets):
        raise Bad(yc.why_not("{}/{}.json".format(CARDS, name)))
    # both files of a card, or neither: when the second cannot be written, the first is put back
    yc.write_all([(targets[0], json.dumps(card, indent=1, ensure_ascii=False) + "\n", True), (targets[1], "\n".join(md), False)])
    compared = sum(1 for v in videos.values() for c in v["compare"].values() if "median" in c)
    lines = ["Wrote {0}/{1}.md and {0}/{1}.json: {2} for {3} to {4}.".format(CARDS, name, "1 video" if len(videos) == 1 else "{} videos".format(len(videos)),
                                                                           yc.nice_date(start), yc.nice_date(end)),
             "Compared with the builder's own earlier videos: {}.".format("{} of the numbers".format(compared) if compared else NOT_ENOUGH),
             "One thing to change: {}".format(change) if change else "Nothing to change this time."]
    lines += ["Note: " + n for n in notes[:4]]
    if len(notes) > 4:
        lines.append("      and {} more notes in the card.".format(len(notes) - 4))
    return say(lines, "Read the card with the builder, one video at a time. Then print the Studio File lines: {} file-lines".format(yc.script("yt_log.py")))


def card_main(argv):
    try:
        if argv and argv[0] == "inspect":
            return cmd_inspect(argv[1:])
        if argv and argv[0] == "period":
            return cmd_period(argv[1:])
        raise Bad("Say what to do: inspect FILE, or period --from DATE --to DATE.")
    except Bad as e:
        print(str(e))
        print("NEXT: " + yc.tell("Run: {} (see the top of yt_scorecard.py).".format(me("inspect youtube/exports/<file>.csv"))))
        return 2
    except Refused as e:
        return say([str(e)], "Check the number or the file, or type the numbers instead, then run this again. Typed numbers always work.", 1)
    except yc.Unwritten as e:
        return say([yc.unwritten_text(e)], "Check the youtube/ folder can be written to, then run this again.", 1)
    except BrokenPipeError:
        raise
    except OSError as e:
        return say(["A file could not be read or written ({}). Nothing was written.".format(e.strerror or "the folder cannot be used")],
                   "Check the youtube/ folder can be written to, then run this again.", 1)


main = yc.safely(card_main)


if __name__ == "__main__":
    yc.finish(main)
