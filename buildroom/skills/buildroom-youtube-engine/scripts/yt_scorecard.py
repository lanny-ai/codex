#!/usr/bin/env python3
"""YouTube Engine scorecard: the member's own numbers for a period, each labeled with where it came from. Local only.

Commands (run from the folder that holds the Business File):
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

Rules it keeps: every number is labeled typed, export or log. What nobody recorded reads "not recorded", never zero. A video
is compared only with the member's own earlier videos, by their median, once three earlier ones exist. Subscriber count is
never a goal here and is never read. Raw views are labeled "counts every start". At most one thing to change.

Output: lines, then exactly one NEXT line. Exit 0 done, 1 refused (nothing written), 2 bad command.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
for _s in (sys.stdout, sys.stderr):  # a Windows pipe writes cp1252, which cannot print every character in a title
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
import csv, datetime, io, json, os, re, statistics, tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

VERSION = "1.0"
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
ENOUGH = 3            # earlier videos of the member's own before a comparison is made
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
SAYS = {"video": "the video", "search_term": "a search term", "traffic_source": "a traffic source"}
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
    if not p or (ends and p.suffix.lower() not in ends):
        raise Bad("{} must be a {}file inside this folder, not .env or a file named like a key: {}".format(what, "{} ".format(" or ".join(ends)) if ends else "", name))
    return p


def read_obj(name):
    if not Path(name).is_file():
        return None
    data, _ = yc.load_json(name)
    return data if isinstance(data, dict) else None


def write_text(name, text):
    """Through a temporary file, so a stop halfway never leaves half a file."""
    path = yc.safe_path(name, must_exist=False)
    if not path:
        raise Bad("{} must be inside this folder, with no link that leaves it.".format(name))
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".part")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, str(path))
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


# --- numbers ----------------------------------------------------------------------------------------------------------------

def clean(cell):
    return re.sub(r"[\s\u00a0\u202f]+", " ", str(cell if cell is not None else "")).strip()


def plain_number(cell, comma_decimal=False):
    """A number from a cell ("1,234", "4.2%", "1 234"), or None when the cell is empty or not a number. Never a guess."""
    if isinstance(cell, bool):
        return None
    if isinstance(cell, (int, float)):
        return float(cell)
    t = clean(cell).rstrip("%").replace(" ", "")
    t = t.replace(".", "").replace(",", ".") if comma_decimal else t.replace(",", "")
    return float(t) if re.fullmatch(r"\d+(?:\.\d+)?", t) else None


def seconds(cell, comma_decimal=False):
    """Seconds from "3:10", "0:03:10" or a number of seconds; None when it is neither."""
    m = yc.STAMP.match(clean(cell)) if isinstance(cell, str) else None
    if m and int(m.group(2)) < 60 * (1 if m.group(1) else 100) and int(m.group(3)) < 60:
        return float(int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3)))
    return plain_number(cell, comma_decimal)


def value_of(key, cell, where, comma_decimal=False):
    """The value for a metric, or None when the cell holds none. A value outside what is sane is refused, never trimmed."""
    kind = KIND[key]
    v = seconds(cell, comma_decimal) if kind == "time" else plain_number(cell, comma_decimal)
    if v is None:
        return None
    if kind == "count":
        if v != int(v):
            return None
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


def read_table(path):
    """(header cells, rows, the separator's name, True when a comma is the decimal mark) for an export file."""
    text = decode(Path(path).read_bytes()[:5000000]).replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    lines = [l for l in text.split("\n") if l.strip()]
    if not lines:
        raise Refused("{} is empty. Nothing was read from it.".format(path))
    sep = max((",", ";", "\t"), key=lambda s: lines[0].count(s))
    rows = [[clean(c) for c in r] for r in csv.reader(io.StringIO("\n".join(lines)), delimiter=sep)]
    return rows[0], [r for r in rows[1:] if any(r)], {",": "commas", ";": "semicolons", "\t": "tabs"}[sep], sep == ";"


def columns(header):
    """({what: column index}, [(header, why not used)], [headers with no rule]) for a header row. The first header that fits wins."""
    found, unused, unread = {}, [], []
    for i, h in enumerate(header):
        k = header_key(h)
        if "subscriber" in k:
            unused.append((h, NEVER_A_GOAL))
            continue
        what = next((w for w, names in COLUMNS.items() if k in names), None)
        if what == "video":
            found.setdefault("video", []).append(i)
        elif what and what not in found:
            found[what] = i
        elif h:
            unread.append(h)
    return found, unused, unread


def said_of(what):
    return SAYS.get(what) or LABEL[what].lower() + (" ({})".format(EVERY_START) if what == "views" else "")


def videos_known():
    """{id: {kind, title, published, keys}} for every pack and Short here. keys are what an export row may call the video."""
    log = read_obj(FOLDER + "/log.json") or {}
    out = {}
    for sub, kind in (("packs", "long"), ("shorts", "short")):
        for f in sorted((Path(FOLDER) / sub).glob("*.json")):
            d = read_obj(f)
            if not d or not yc.ID.match(str(d.get("id") or "")):
                continue
            title = (d.get("youtube") or {}).get("title") if kind == "short" and isinstance(d.get("youtube"), dict) else yc.chosen_title(d) if kind == "long" else None
            out[d["id"]] = {"kind": kind, "title": title if isinstance(title, str) else None, "published": None, "keys": {d["id"].casefold()}}
            if isinstance(title, str) and title.strip():
                out[d["id"]]["keys"].add(clean(title).casefold())
    for e in log.get("published") or []:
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


def is_total(cells):
    return any(header_key(c) in ("total", "totals") for c in cells)


def read_export(path, known):
    """What one export file holds: {"kind", "rows": {id: {key: value}}, "terms": [...], "search": n, "for": id, ...}."""
    header, rows, sep, comma_decimal = read_table(path)
    found, unused, unread = columns(header)
    info = {"file": str(path), "header": header, "found": found, "unused": unused, "unread": unread, "sep": sep, "count": len(rows),
            "rows": {}, "terms": [], "search": None, "for": named_in(path, known), "unmatched": 0, "total": 0, "kind": None}
    if "video" in found:
        info["kind"] = "videos"
        for r in rows:
            cells = [r[i] for i in found["video"] if i < len(r)]
            if is_total(cells):
                info["total"] += 1
                continue
            vid = match(cells, known)
            if not vid:
                info["unmatched"] += 1
                continue
            for key, i in found.items():
                if key in KIND and i < len(r):
                    v = value_of(key, r[i], "{} in {}".format(vid, Path(path).name), comma_decimal)
                    if v is not None:
                        info["rows"].setdefault(vid, {})[key] = v
    elif "search_term" in found or "traffic_source" in found:
        info["kind"] = "terms" if "search_term" in found else "traffic"
        col = found.get("search_term", found.get("traffic_source"))
        ranked = []
        for n, r in enumerate(rows):
            name = r[col] if col < len(r) else ""
            if not name or is_total([name]):
                info["total"] += 1 if name else 0
                continue
            v = value_of("views", r[found["views"]], Path(path).name, comma_decimal) if "views" in found and found["views"] < len(r) else None
            ranked.append((-(v or 0), n, name, v))
        if info["kind"] == "terms":
            info["terms"] = [yc.norm(name)[:TERM_MAX] for _, _, name, _ in sorted(ranked)[:MOST_TERMS]]
        else:
            info["search"] = next((v for _, _, name, v in ranked if header_key(name) == "youtubesearch" and v is not None), None)
    return info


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
        lines.append("Rows: {} tied to a video of yours, {} tied to none (left out){}.".format(
            len(info["rows"]), info["unmatched"], ", and the Total row is left out" if info["total"] else ""))
        if info["unmatched"] and not info["rows"]:
            lines.append("A row is tied to a video by its title, its YouTube id (kept when the published link is logged) or its pack id.")
    elif info["kind"] == "terms":
        lines.append("A search terms table, for {}. It holds {}.".format(info["for"] or "the whole channel (no video id in the file name)",
                                                                       "1 term" if len(info["terms"]) == 1 else "{} terms it would keep".format(len(info["terms"]))))
    elif info["kind"] == "traffic":
        lines.append("A traffic source table, for {}. Views from YouTube search: {}.".format(
            info["for"] or "the whole channel (no video id in the file name)", show_number(info["search"]) if info["search"] is not None else "no row for it"))
    else:
        lines.append("No column here names a video, a search term or a traffic source, so this script would read nothing from the file.")
        return say(lines, "Type the numbers instead (the typed file at the top of yt_scorecard.py); typed numbers always work.", 0)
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
    vids = data.get("videos") if isinstance(data.get("videos"), dict) else {}
    for odd in sorted(set(data) - {"videos", "channel"}):
        notes.append("Typed file: \"{}\" is not read{}.".format(odd, " ({})".format(NEVER_A_GOAL) if "subscriber" in odd.lower() else ""))
    for vid, rec in vids.items():
        if vid not in known:
            raise Refused("The typed file names {}, and there is no pack or Short here with that id. Nothing was written.".format(vid))
        for k, v in (rec if isinstance(rec, dict) else {}).items():
            if k in KIND:
                got = value_of(k, v, vid)
                if got is None:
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
            if got is None:
                raise Refused("The typed {} for the channel is not a number this script can read. Nothing was written.".format(LABEL[k].lower()))
            chan[k] = got
        elif k == "search_terms":
            chan_terms = typed_strings(v, "search terms for the channel", notes)
        elif "subscriber" in k.lower():
            notes.append("Typed file, channel: \"{}\" is {}.".format(k, NEVER_A_GOAL))
        else:
            notes.append("Typed file, channel: \"{}\" is not read (no rule for it).".format(k))
    return nums, terms, leaves, chan, chan_terms


# --- the member's own earlier videos --------------------------------------------------------------------------------------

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
    """{key: {"verdict", "median", "of"}} against the member's own earlier videos of the same kind; "of" under three says not enough."""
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
        return "On the next video, rewrite the title options and the thumbnail brief: click-through was below your own median."
    if verdict("average_view_duration") == "below":
        return "On the next video, tighten the first 30 seconds: the question, then the direct answer. View duration was below your own median."
    if verdict("views_from_search") == "below":
        return "On the next video, put the buyer's question in the title in their own words: views from search were below your own median."
    return None


# --- period -----------------------------------------------------------------------------------------------------------------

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
        text += ": {} your own median of {} ({} earlier {})".format(c["verdict"], show(key, c["median"]), c["of"], "long videos" if v["kind"] == "long" else "Shorts")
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
    notes = []
    nums, terms, leaves, chan, chan_terms = read_typed(typed_name, known, notes) if typed_name else ({}, {}, {}, {}, [])
    numbers = {vid: {k: {"value": v, "source": "typed"} for k, v in rec.items()} for vid, rec in nums.items()}
    term_src = {vid: {"value": t, "source": "typed"} for vid, t in terms.items() if t}
    channel = {k: {"value": v, "source": "typed"} for k, v in chan.items()}
    channel_terms = {"value": chan_terms, "source": "typed"} if chan_terms else None
    for p, name in zip(exports, got["--export"]):
        info = read_export(p, known)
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
        for vid, rec in info["rows"].items():
            for k, v in rec.items():
                numbers.setdefault(vid, {}).setdefault(k, {"value": v, "source": "export"})
        if info["kind"] == "terms" and info["terms"]:
            if info["for"]:
                term_src.setdefault(info["for"], {"value": info["terms"], "source": "export"})
            else:
                channel_terms = channel_terms or {"value": info["terms"], "source": "export"}
        if info["kind"] == "traffic" and info["search"] is not None:
            if info["for"]:
                numbers.setdefault(info["for"], {}).setdefault("views_from_search", {"value": info["search"], "source": "export"})
            else:
                channel.setdefault("views_from_search", {"value": info["search"], "source": "export"})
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
    name = "{}-to-{}".format(start.isoformat(), end.isoformat())
    card = {"period": {"from": start.isoformat(), "to": end.isoformat()}, "videos": videos, "totals": totals, "channel_search_terms": channel_terms,
            "change": change, "notes": notes}

    def total_line(key, label):
        t = totals.get(key)
        if not t:
            return "- {}: {}".format(label, NOT_RECORDED)
        how = ", the {} of {}".format(t["how"], "1 long video" if t["of"] == 1 else "{} long videos".format(t["of"])) if t.get("how") else ""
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
        md.append("### {} ({}, {}{})".format(v["title"] or vid, vid, "long video" if v["kind"] == "long" else "Short",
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
    write_text("{}/{}.json".format(CARDS, name), json.dumps(card, indent=1, ensure_ascii=False) + "\n")
    write_text("{}/{}.md".format(CARDS, name), "\n".join(md))
    compared = sum(1 for v in videos.values() for c in v["compare"].values() if "median" in c)
    lines = ["Wrote {0}/{1}.md and {0}/{1}.json: {2} for {3} to {4}.".format(CARDS, name, "1 video" if len(videos) == 1 else "{} videos".format(len(videos)),
                                                                           yc.nice_date(start), yc.nice_date(end)),
             "Compared with the member's own earlier videos: {}.".format("{} of the numbers".format(compared) if compared else NOT_ENOUGH),
             "One thing to change: {}".format(change) if change else "Nothing to change this time."]
    lines += ["Note: " + n for n in notes[:4]]
    if len(notes) > 4:
        lines.append("      and {} more notes in the card.".format(len(notes) - 4))
    return say(lines, "Read the card with the member, one video at a time. Then print the Business File lines: {} file-lines".format(yc.script("yt_log.py")))


def main(argv):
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
    except OSError as e:
        return say(["A file could not be read or written ({}). Nothing was written.".format(e.strerror or "the folder cannot be used")],
                   "Check the youtube/ folder can be written to, then run this again.", 1)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
