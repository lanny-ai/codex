#!/usr/bin/env python3
"""YouTube Engine log: the member's own record of the calendar, what was filmed, what went out, what moved and the numbers. Local only.

Commands (run from the folder that holds the Business File):
  init                     makes youtube/ with its folders, log.json and a .gitignore (log.json, inbox/, replies/, exports/, ghl/).
                           Only init creates the log. Running it again changes nothing.
  calendar --from 2027-01-05 --count 8 [--add]
                           writes youtube/calendar.json from youtube/plan.json: one long video per cadence step on the publish
                           day, 2 or 3 Shorts after each, and a film day before each batch. With a calendar already there it
                           changes nothing unless --add is given, which adds slots after the last one. No slot is ever deleted.
  cadence weekly|every-two-weeks [--date D]
                           sets the cadence in the plan and respaces the videos still to come (from --date, today when left
                           out). What is published stays where it is. Each slot keeps the date it had first and the reason.
  filmed --id ID [ID ...] [--date D]
  published --id ID [--date D] [--url-file youtube/inbox/url.txt]
                           the member published it by hand; this records it. The link, when given, comes in a file.
  moved --id ID --to 2027-01-19 --reason too-big|wrong-time|keep
                           a video that did not go out moves to a new day. The old slot stays, marked moved, with the reason;
                           the Shorts cut from it move with it. --id is the video's id, or the date of a slot with no pack yet.
  status [--date D]        where things stand, in calm words, and the one next step
  numbers --week 2027-W01 [--signups N] [--calls N]
                           the four opt-in numbers for a finished week, from the log only. --signups and --calls record the
                           member's own counts from their tagged link for that week (whole numbers, never words).
  winner --id ID --why-file youtube/inbox/why.txt
                           keeps a published video as one that worked, with the member's reason, in youtube/winners/
  file-lines [--file BUILDROOM_BUSINESS_FILE.md] [--status complete|provisional] [--date D]
                           the three YouTube lines and a session log row to paste, from confirmed values only. It never edits
                           the Business File.

Words written by anyone (a link, a reason) come in files inside this folder, never on the command line.
Output: lines, then exactly one NEXT line. Exit 0 done, 1 refused (nothing changed), 2 bad command.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
for _s in (sys.stdout, sys.stderr):  # a Windows pipe writes cp1252, which cannot print every character in a title
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
import datetime, json, os, re, tempfile  # noqa: E402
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
LOG = FOLDER + "/log.json"
PLAN, CALENDAR = FOLDER + "/plan.json", FOLDER + "/calendar.json"
SUBFOLDERS = ("packs", "shorts", "handoff", "inbox", "replies", "exports", "scorecards", "winners", "ghl")
GITIGNORE = "log.json\ninbox/\nreplies/\nexports/\nghl/\n"
LOG_LISTS, LOG_MAPS = ("published", "filmed", "moves", "winners"), ("comments", "approvals", "drafts", "numbers")
# The four numbers a member may choose to share (connector/usage.py holds the same names and ranges).
METRICS = (("youtube_videos_published_week", 14), ("youtube_shorts_published_week", 30),
           ("youtube_signups_week", 1000), ("youtube_calls_booked_week", 100))
REASONS = yc.REASONS
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
OPEN = ("planned", "filmed", "ready")  # a slot still to come
SHORT_ID = re.compile(r"^(\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*)-s([1-9])$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# Only a plain YouTube address is kept from a link file: the file is data, and anything else in it is left out.
YT_URL = re.compile(r"^https://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?v=|shorts/|live/)[\w-]{6,}|youtu\.be/[\w-]{6,})[\w?&=.%-]*$")
TIMELINE = "Plan on 6 to 12 months and 30 to 50 videos before judging. Nothing here promises a result."
ENGINE = "- **YouTube engine** (channel link · who it is for · pillars · cadence and formats: long, short · where shorts also go · channel page rebuilt date · the one link):"
ROUTINE = "- **YouTube routine** (film day · publish day · minutes · topic bank · calendar · log file · scorecard day · GoHighLevel drafts: yes or no):"
WEEKS = "- **YouTube last 4 weeks** (long videos · shorts · views from search · click-through · average view duration · sign-ups · calls · best topic and format):"


# --- small helpers -------------------------------------------------------------------------------------------------------

class Bad(Exception):
    """A bad command: exit 2."""


def say(lines, nxt, code=0):
    for x in lines:
        print(x)
    print("NEXT: " + yc.tell(nxt))
    return code


def refuse(msg, nxt):
    return say([msg], nxt, 1)


def me(rest=""):
    return (yc.script("yt_log.py") + " " + rest).strip()


def parse(args, flags, lists=(), bare=0):
    """({flag: value}, [bare words]) for a command that takes these --flags (each with one value; the ones in lists take
    one or more) and this many bare words. Anything else is a bad command."""
    got, words, i = {}, [], 0
    while i < len(args):
        a = args[i]
        if not a.startswith("--"):
            words.append(a)
            i += 1
            continue
        if a not in flags and a not in lists:
            raise Bad("This command does not take {}.".format(a))
        vals = []
        i += 1
        if flags.get(a) is bool:
            got[a] = True
            continue
        while i < len(args) and not args[i].startswith("--") and (a in lists or not vals):
            vals.append(args[i])
            i += 1
        if not vals:
            raise Bad("{} needs a value after it.".format(a))
        got[a] = vals if a in lists else vals[0]
    if len(words) != bare:
        raise Bad("Check the command: it takes {} besides its options.".format("one word" if bare == 1 else "no words" if not bare else "{} words".format(bare)))
    return got, words


def a_date(s, name="--date", default_today=False):
    if s is None and default_today:
        return datetime.date.today()
    d = yc.real_date(s)
    if not d:
        raise Bad("Give {} as a real date written 2027-01-05.".format(name))
    return d


def week_days(w):
    m = re.fullmatch(r"(\d{4})-W(\d{2})", str(w or ""))
    try:
        monday = datetime.datetime.strptime("{}-1".format(w), "%G-W%V-%u").date() if m else None
    except ValueError:
        monday = None
    if not monday or monday.isocalendar()[:2] != (int(m.group(1)), int(m.group(2))):
        raise Bad("Give --week as a week that exists, written like 2027-W01.")
    return monday, monday + datetime.timedelta(days=6)


def whole(s, name, top):
    if not re.fullmatch(r"\d{1,6}", str(s or "")):
        raise Bad("{} is a whole number, such as 3.".format(name))
    n = int(s)
    if n > top:
        raise Bad("{} {} is more than this log takes for one week (at most {:,}). Check the number.".format(name, s, top))
    return n


def inside(name):
    """A path of our own inside this folder, or a bad command when youtube/ is a link that leaves it."""
    p = yc.safe_path(name, must_exist=False)
    if not p:
        raise Bad("{} must be inside this folder, with no link that leaves it.".format(name))
    return p


def write_json(path, data):
    """Through a temporary file, so a stop halfway never leaves half a file."""
    path = inside(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".part")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp, str(path))
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def read_obj(name):
    """The JSON object in a file of ours, or None."""
    if not Path(name).is_file():
        return None
    data, _ = yc.load_json(name)
    return data if isinstance(data, dict) else None


def load_log():
    """The log, or None when init has not run here."""
    log = read_obj(LOG)
    if log is None:
        return None
    for k in LOG_LISTS:
        if not isinstance(log.get(k), list):
            log[k] = []
    for k in LOG_MAPS:
        if not isinstance(log.get(k), dict):
            log[k] = {}
    return log


def words_file(got, name):
    """The text of a words file inside this folder (never .env, a key-named file, a hidden folder or a link out)."""
    raw = got.get(name)
    if not raw:
        raise Bad("Give {} with a file inside this folder (the assistant saves the words there with its file tool).".format(name))
    p = yc.safe_path(raw)
    if not p:
        raise Bad("{} must be a file inside this folder, not .env or a file named like a key: {}".format(name, raw))
    return yc.read_text(p).strip()


def short(text, n=70):
    t = " ".join(str(text or "").split())
    return t if len(t) <= n else t[:n - 3].rstrip() + "..."


def plural(n, one, many=None):
    return "{} {}".format(n, one if n == 1 else (many or one + "s"))


def weekday_in(text, default):
    low = str(text or "").lower()
    for i, name in enumerate(WEEKDAYS):
        if name in low or re.search(r"\b" + name[:3] + r"\b", low):
            return i
    return default


def on_or_after(d, weekday):
    return d + datetime.timedelta(days=(weekday - d.weekday()) % 7)


def last_before(d, weekday):
    """The last such weekday strictly before d."""
    return d - datetime.timedelta(days=((d.weekday() - weekday - 1) % 7) + 1)


def iso(d):
    return d.isoformat()


# --- the plan and the calendar ------------------------------------------------------------------------------------------

def load_plan():
    """(plan, rhythm) or a refusal text."""
    plan = read_obj(PLAN)
    if plan is None:
        return None, "There is no topic plan here yet (youtube/plan.json). Nothing was changed."
    rhythm = plan.get("rhythm") if isinstance(plan.get("rhythm"), dict) else {}
    if rhythm.get("cadence") not in yc.CADENCES:
        return None, "The plan's cadence is a word: weekly or every-two-weeks. Nothing was changed."
    if weekday_in(rhythm.get("publish_day"), None) is None:
        return None, "The plan's publish day is a day of the week, such as Tuesday. Nothing was changed."
    return plan, None


def load_calendar():
    cal = read_obj(CALENDAR)
    if cal is None or not isinstance(cal.get("slots"), list):
        return None
    cal["slots"] = [s for s in cal["slots"] if isinstance(s, dict)]
    if not isinstance(cal.get("film_days"), list):
        cal["film_days"] = []
    return cal


def tidy(cal):
    """Slots in date order, a long video before the Shorts of the same day; film days in order, each once."""
    cal["slots"].sort(key=lambda s: (str(s.get("date")), 0 if s.get("kind") == "long" else 1))
    cal["film_days"] = sorted({d for d in cal["film_days"] if yc.real_date(d)})


def step_of(rhythm):
    return 14 if rhythm.get("cadence") == "every-two-weeks" else 7


def shorts_per(rhythm):
    n = rhythm.get("shorts_per_long")
    return min(3, max(2, n)) if isinstance(n, int) and not isinstance(n, bool) else 2


def batch_of(rhythm):
    n = rhythm.get("batch")
    return n if isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= 12 else 4


def film_days_for(dates, rhythm):
    """One film day before each batch: the last film weekday before the batch's first video."""
    wd = weekday_in(rhythm.get("film_day"), 5)
    return [iso(last_before(dates[i], wd)) for i in range(0, len(dates), batch_of(rhythm))]


def is_short(vid):
    if (Path(FOLDER) / "shorts" / "{}.json".format(vid)).is_file():
        return True
    return bool(SHORT_ID.match(vid)) and not (Path(FOLDER) / "packs" / "{}.json".format(vid)).is_file()


def kids_of(cal, long_slot):
    """The Short slots that follow a long video, up to the next long video (slots are in date order)."""
    slots, out = cal["slots"], []
    for s in slots[slots.index(long_slot) + 1:]:
        if s.get("status") == "moved":
            continue
        if s.get("kind") == "long":
            break
        out.append(s)
    return out


def slot_for(cal, vid):
    """The slot a video sits in, or None. A slot with no video yet is given this one: a long video by its date, a Short
    by its number after its long video."""
    live = [s for s in cal["slots"] if s.get("status") != "moved"]
    for s in live:
        if s.get("video") == vid:
            return s
    if DATE.match(vid):
        return next((s for s in live if s.get("kind") == "long" and s.get("date") == vid), None)
    m = SHORT_ID.match(vid) if is_short(vid) else None
    if m:
        parent = slot_for(cal, m.group(1))
        kids = kids_of(cal, parent) if parent else []
        n = int(m.group(2))
        if n <= len(kids) and not kids[n - 1].get("video"):
            kids[n - 1]["video"] = vid
            return kids[n - 1]
        return None
    for s in live:
        if s.get("kind") == "long" and s.get("date") == vid[:10] and not s.get("video"):
            s["video"] = vid
            return s
    return None


def link_packs(cal):
    """Give each slot the id of the pack planned for its date, and its Shorts theirs."""
    for p in sorted((Path(FOLDER) / "packs").glob("*.json")):
        pack = read_obj(p)
        if not pack or not yc.ID.match(str(pack.get("id") or "")):
            continue
        if slot_for(cal, pack["id"]):
            for sid in pack.get("shorts") or []:
                if isinstance(sid, str) and yc.ID.match(sid):
                    slot_for(cal, sid)


def set_file_date(vid, new):
    """Keep the pack or Short file's publish date in step with its slot. Returns the file's name when it changed."""
    if not vid or not yc.ID.match(str(vid)):
        return None
    for sub in ("packs", "shorts"):
        name = "{}/{}/{}.json".format(FOLDER, sub, vid)
        data = read_obj(name)
        if data is not None and data.get("publish_date") != new:
            data["publish_date"] = new
            write_json(name, data)
            return name
    return None


def question_of(plan, slot):
    topics = {t.get("id"): t for t in (plan or {}).get("topics") or [] if isinstance(t, dict)}
    return short((topics.get(slot.get("topic")) or {}).get("question") or slot.get("video") or "a video with no topic yet")


def when(date, rhythm=None):
    t = yc.clock((rhythm or {}).get("publish_time"))
    return yc.nice_date(date) + (", " + t if t else "")


# --- init -----------------------------------------------------------------------------------------------------------------

def cmd_init(args, log):
    parse(args, {})
    base = inside(FOLDER)
    made = []
    for p in [base] + [base / s for s in SUBFOLDERS]:
        if not p.is_dir():
            p.mkdir(parents=True)
            made.append(p.name + "/")
    gi = base / ".gitignore"
    have = yc.read_text(gi).splitlines() if gi.is_file() else []
    lacking = [x for x in GITIGNORE.splitlines() if x not in have]
    if lacking:
        gi.write_text("\n".join(have + lacking) + "\n", encoding="utf-8")
        made.append(".gitignore")
    if not (base / "log.json").is_file():
        write_json(LOG, dict([(k, []) for k in LOG_LISTS] + [(k, {}) for k in LOG_MAPS]))
        made.append("log.json")
    if not made:
        return say(["youtube/ is already set up. Nothing was changed."], "Go on with the session: the channel file first, then the plan.")
    return say(["Set up youtube/ ({}).".format(", ".join(made)),
                "The log stays on this computer. The .gitignore keeps the log, the inbox, replies, exports and draft records out of any shared copy."],
               "Write youtube/channel.json with the member, then check it: {} channel youtube/channel.json".format(yc.script("yt_check.py")))


# --- calendar, cadence ------------------------------------------------------------------------------------------------------

def cmd_calendar(args, log):
    got, _ = parse(args, {"--from": str, "--count": str, "--add": bool})
    start = a_date(got.get("--from"), "--from")
    if not re.fullmatch(r"\d{1,2}", str(got.get("--count") or "")) or not 1 <= int(got["--count"]) <= 52:
        raise Bad("Give --count as the number of long videos to plan, from 1 to 52.")
    count = int(got["--count"])
    plan, why = load_plan()
    if why:
        return refuse(why, "Write youtube/plan.json with the member first (references/topic-system.md), then run this again.")
    rhythm = plan["rhythm"]
    cal = load_calendar()
    if cal and cal["slots"] and not got.get("--add"):
        return refuse("There is a calendar already ({}). Nothing was changed.".format(plural(len(cal["slots"]), "slot")),
                      "To add videos after the last one: {}. To change the rhythm: {}".format(
                          me("calendar --from {} --count {} --add".format(iso(start), count)), me("cadence weekly|every-two-weeks")))
    cal = cal or {"slots": [], "film_days": []}
    step = datetime.timedelta(days=step_of(rhythm))
    longs = [yc.real_date(s.get("date")) for s in cal["slots"] if s.get("kind") == "long" and s.get("status") != "moved" and yc.real_date(s.get("date"))]
    if longs:
        start = max(start, max(longs) + step)
    first = on_or_after(start, weekday_in(rhythm.get("publish_day"), 1))
    used = {s.get("topic") for s in cal["slots"] if s.get("status") != "moved"}
    queue = [t for t in plan.get("topics") or [] if isinstance(t, dict) and t.get("format") in (None, "long")
             and t.get("status") != "published" and t.get("id") not in used]
    dates, open_topics = [first + step * i for i in range(count)], 0
    for d in dates:
        t = queue.pop(0) if queue else {}
        open_topics += 0 if t else 1
        base = {"video": None, "topic": t.get("id"), "pillar": t.get("pillar"), "stage": t.get("stage") if t.get("stage") in yc.STAGES else None,
                "status": "planned", "moved_from": None, "reason": None}
        cal["slots"].append(dict(base, date=iso(d), kind="long"))
        for off in (2, 4, 6)[:shorts_per(rhythm)]:
            cal["slots"].append(dict(base, date=iso(d + datetime.timedelta(days=off)), kind="short"))
    cal["film_days"] += film_days_for(dates, rhythm)
    tidy(cal)
    link_packs(cal)
    write_json(CALENDAR, cal)
    lines = ["Wrote youtube/calendar.json: {}, {} to {}, each with {} Shorts after it.".format(
        plural(count, "long video"), when(iso(dates[0]), rhythm), yc.nice_date(dates[-1]), shorts_per(rhythm)),
        "Film {}: {}.".format("day" if len(dates) <= batch_of(rhythm) else "days", ", ".join(yc.nice_date(d) for d in film_days_for(dates, rhythm)))]
    if open_topics:
        lines.append("{} no question yet. Add questions to the topic bank (Topics), one per video.".format(
            "1 slot has" if open_topics == 1 else "{} slots have".format(open_topics)))
    lines.append(TIMELINE)
    return say(lines, "Check it: {} calendar youtube/calendar.json".format(yc.script("yt_check.py")))


def cmd_cadence(args, log):
    got, words = parse(args, {"--date": str}, bare=1)
    if words[0] not in yc.CADENCES:
        raise Bad("The cadence is a word: weekly or every-two-weeks.")
    asof = a_date(got.get("--date"), default_today=True)
    plan = read_obj(PLAN)
    if plan is None or not isinstance(plan.get("rhythm"), dict):
        return refuse("There is no topic plan here yet (youtube/plan.json). Nothing was changed.",
                      "Write youtube/plan.json with the member first (references/topic-system.md), then run this again.")
    rhythm = plan["rhythm"]
    was = rhythm.get("cadence")
    rhythm["cadence"] = words[0]
    plain = "one long video every two weeks" if words[0] == "every-two-weeks" else "one long video a week"
    cal = load_calendar()
    changed = []
    if cal:
        tidy(cal)
        ahead = [s for s in cal["slots"] if s.get("kind") == "long" and s.get("status") in OPEN and yc.real_date(s.get("date"))
                 and yc.real_date(s["date"]) >= asof]
        groups = [(s, [k for k in kids_of(cal, s) if k.get("status") in OPEN and yc.real_date(k.get("date"))]) for s in ahead]
        for i, (s, kids) in enumerate(groups):
            old = yc.real_date(s["date"])
            new = yc.real_date(ahead[0]["date"]) + datetime.timedelta(days=step_of(rhythm) * i)
            delta = new - old
            if not delta:
                continue
            for x in [s] + kids:
                to = iso(yc.real_date(x["date"]) + delta)
                changed.append({"video": x.get("video"), "kind": x.get("kind"), "from": x["date"], "to": to})
                x["moved_from"] = x.get("moved_from") or x["date"]
                x["reason"] = "cadence: " + words[0]
                x["date"] = to
                set_file_date(x.get("video"), to)
        todo = [yc.real_date(s["date"]) for s, _ in groups if s.get("status") == "planned"]
        cal["film_days"] = [d for d in cal["film_days"] if yc.real_date(d) and yc.real_date(d) < asof] + (film_days_for(todo, rhythm) if todo else [])
        tidy(cal)
    if was == words[0] and not changed:
        return say(["The rhythm is already {}, and the calendar fits it. Nothing was changed.".format(plain)],
                   "Go on with the next video: {}".format(me("status")))
    write_json(PLAN, plan)
    if cal:
        write_json(CALENDAR, cal)
    if changed:
        log["moves"].append({"kind": "cadence", "cadence": words[0], "on": iso(datetime.date.today()), "changed": changed})
        write_json(LOG, log)
    lines = ["The rhythm is now {}.".format(plain)]
    longs = [c for c in changed if c["kind"] == "long"]
    if longs:
        lines.append("{} still to come got a new date, the first now {}. Their Shorts went with them. What is published stayed where it is, and no slot was deleted.".format(
            plural(len(longs), "long video"), yc.nice_date(longs[0]["to"])))
    elif cal:
        lines.append("No date had to change.")
    if words[0] == "every-two-weeks":
        lines.append("Every two weeks is a fine rhythm. A pace the member keeps matters more than how often.")
    return say(lines, "Check the calendar: {} calendar youtube/calendar.json. Then build its page again: {} calendar".format(
        yc.script("yt_check.py"), yc.script("yt_page.py")))


# --- filmed, published, moved ---------------------------------------------------------------------------------------------

def known_id(vid):
    """'long' or 'short' for an id with a pack or a Short file here, else a bad command."""
    if not yc.ID.match(str(vid or "")):
        raise Bad("Give --id as a video's id, such as 2027-01-05-kitchen-remodel-cost.")
    kind = "short" if is_short(vid) else "long"
    if not (Path(FOLDER) / ("shorts" if kind == "short" else "packs") / "{}.json".format(vid)).is_file():
        return None
    return kind


def no_such(vid):
    return refuse("There is no pack or Short here with the id {}. Nothing was changed.".format(vid),
                  "Check the id against the files in youtube/packs/ and youtube/shorts/, then run this again.")


def cmd_filmed(args, log):
    got, _ = parse(args, {"--date": str}, lists=("--id",))
    ids = got.get("--id") or []
    if not ids:
        raise Bad("Give --id with one id or more.")
    on = iso(a_date(got.get("--date"), default_today=True))
    for vid in ids:
        if known_id(vid) is None:
            return no_such(vid)
    cal = load_calendar()
    new = 0
    for vid in ids:
        slot = slot_for(cal, vid) if cal else None
        if slot and slot.get("status") == "planned":
            slot["status"] = "filmed"
        if not any(isinstance(e, dict) and e.get("id") == vid for e in log["filmed"]):
            log["filmed"].append({"id": vid, "date": on})
            new += 1
    if not new:
        return say(["Already recorded as filmed. Nothing was changed."], "Go on: {}".format(me("status")))
    if cal:
        write_json(CALENDAR, cal)
    write_json(LOG, log)
    return say(["Recorded: {} filmed on {}.".format(plural(new, "video"), yc.nice_date(on))],
               "When a video is edited, take the Video Director's answers into its pack, check it and build its page. The member uploads it by hand; "
               "then: {}".format(me("published --id <id>")))


def cmd_published(args, log):
    got, _ = parse(args, {"--id": str, "--date": str, "--url-file": str})
    vid = got.get("--id")
    kind = known_id(vid)
    if kind is None:
        return no_such(vid)
    on = iso(a_date(got.get("--date"), default_today=True))
    url = None
    if "--url-file" in got:
        first = (words_file(got, "--url-file").splitlines() or [""])[0].strip()
        if not YT_URL.match(first):
            return refuse("The first line of that file is not a YouTube video link (https://www.youtube.com/watch?v=... or https://youtu.be/...). Nothing was changed.",
                          "Save only the video's link in the file, or leave --url-file out, then run this again.")
        url = first
    if any(isinstance(e, dict) and e.get("id") == vid for e in log["published"]):
        return refuse("{} is already recorded as published. Nothing was changed.".format(vid), "Go on: {}".format(me("status")))
    cal = load_calendar()
    slot = slot_for(cal, vid) if cal else None
    if slot:
        slot["status"] = "published"
        write_json(CALENDAR, cal)
    name = "{}/{}/{}.json".format(FOLDER, "shorts" if kind == "short" else "packs", vid)
    data = read_obj(name) or {}
    plan = read_obj(PLAN)
    if kind == "long":
        if data.get("status") != "published":
            data["status"] = "published"
            write_json(name, data)
        topic = data.get("topic") or (slot or {}).get("topic")
        for t in (plan or {}).get("topics") or []:
            if isinstance(t, dict) and topic and t.get("id") == topic and t.get("status") != "published":
                t["status"] = "published"
                write_json(PLAN, plan)
    log["published"].append({"id": vid, "kind": kind, "date": on, "url": url})
    write_json(LOG, log)
    n_long = len([e for e in log["published"] if isinstance(e, dict) and e.get("kind") == "long"])
    lines = ["Recorded: the {} {} went out on {}.{}".format("Short" if kind == "short" else "long video", vid, yc.nice_date(on),
                                                              "" if slot else " It is not on the calendar, so only the log changed.")]
    if kind == "long":
        lines.append("{} out so far. {}".format(plural(n_long, "long video"), TIMELINE))
        return say(lines, "Do the after-publish steps with the member (references/publish-steps.md, After it is published): the pinned comment, "
                          "the playlist, the end screen and the captions. Each is the member's own click.")
    return say(lines, "After-publish step for a Short (references/publish-steps.md): the member sets its related video in YouTube Studio, "
                      "once the long video is public.")


def cmd_moved(args, log):
    got, _ = parse(args, {"--id": str, "--to": str, "--reason": str})
    vid = str(got.get("--id") or "")
    if not (yc.ID.match(vid) or yc.real_date(vid)):
        raise Bad("Give --id as a video's id, or as the date of a slot that has no pack yet.")
    to = a_date(got.get("--to"), "--to")
    if got.get("--reason") not in REASONS:
        raise Bad("Give --reason as one of: {}.".format(", ".join(REASONS)))
    cal = load_calendar()
    if not cal:
        return refuse("There is no calendar here yet (youtube/calendar.json). Nothing was changed.", "Run: {}".format(me("calendar --from <date> --count 8")))
    tidy(cal)
    slot = slot_for(cal, vid)
    if not slot or not yc.real_date(slot.get("date")):
        return refuse("No slot on the calendar holds {}. Nothing was changed.".format(yc.nice_date(vid) if DATE.match(vid) else vid),
                      "Look at the calendar ({}) and give the id, or the date of the slot.".format(me("status")))
    if slot.get("status") == "published":
        return refuse("That video is already published, so it stays where it is. Nothing was changed.", "Go on: {}".format(me("status")))
    old = yc.real_date(slot["date"])
    if to == old:
        return refuse("It is already on {}. Nothing was changed.".format(yc.nice_date(old)), "Give --to as the new day.")
    delta = to - old
    group = [slot] + ([k for k in kids_of(cal, slot) if k.get("status") in OPEN and yc.real_date(k.get("date"))] if slot.get("kind") == "long" else [])
    reason = got["--reason"]
    for x in group:
        new = dict(x, date=iso(yc.real_date(x["date"]) + delta), moved_from=x["date"], reason=reason)
        x.update(status="moved", reason=reason, moved_to=new["date"])
        cal["slots"].append(new)
        set_file_date(new.get("video"), new["date"])
    tidy(cal)
    write_json(CALENDAR, cal)
    log["moves"].append({"id": slot.get("video") or iso(old), "kind": slot.get("kind"), "from": iso(old), "to": iso(to), "reason": reason,
                         "on": iso(datetime.date.today())})
    write_json(LOG, log)
    lines = ["Moved: \"{}\" from {} to {} ({}).".format(question_of(read_obj(PLAN), slot), yc.nice_date(old), yc.nice_date(to), REASONS[reason])]
    if len(group) > 1:
        lines.append("{} moved with it, so each still comes out after its long video.".format("Its Short" if len(group) == 2 else "Its {} Shorts".format(len(group) - 1)))
    lines.append("The old slot stays on the calendar, marked moved, with the reason. Nothing was deleted.")
    return say(lines, "Check the calendar: {} calendar youtube/calendar.json. Then build its page again: {} calendar".format(
        yc.script("yt_check.py"), yc.script("yt_page.py")))


# --- status ---------------------------------------------------------------------------------------------------------------

def entries(log, kind, first=None, last=None):
    out = []
    for e in log["published"]:
        d = yc.real_date(e.get("date")) if isinstance(e, dict) else None
        if d and e.get("kind") == kind and (first is None or first <= d <= last):
            out.append(e)
    return out


def cmd_status(args, log):
    got, _ = parse(args, {"--date": str})
    today = a_date(got.get("--date"), default_today=True)
    plan = read_obj(PLAN) or {}
    rhythm = plan.get("rhythm") if isinstance(plan.get("rhythm"), dict) else {}
    cal = load_calendar()
    lines = []
    weekly = rhythm.get("cadence") != "every-two-weeks"
    if rhythm.get("cadence") in yc.CADENCES:
        t = yc.clock(rhythm.get("publish_time"))
        lines.append("Rhythm: one long video {}{}{}.".format(
            "a week" if weekly else "every two weeks",
            ", out on {}s".format(WEEKDAYS[weekday_in(rhythm.get("publish_day"), 1)].capitalize()) if weekday_in(rhythm.get("publish_day"), None) is not None else "",
            " at " + t if t else ""))
    longs, shorts = entries(log, "long"), entries(log, "short")
    month = today - datetime.timedelta(days=27)
    lines.append("Out so far: {} and {}. In the last 4 weeks: {} and {}.".format(
        plural(len(longs), "long video"), plural(len(shorts), "Short"), len(entries(log, "long", month, today)), len(entries(log, "short", month, today))))
    if not cal:
        lines += ["There is no calendar yet.", TIMELINE]
        return say(lines, "Make the calendar from the plan: {}".format(me("calendar --from <date> --count 8")))
    tidy(cal)
    open_longs = [s for s in cal["slots"] if s.get("kind") == "long" and s.get("status") in OPEN and yc.real_date(s.get("date"))]
    ahead = [s for s in open_longs if yc.real_date(s["date"]) >= today]
    gone_by = [s for s in open_longs if yc.real_date(s["date"]) < today]
    if ahead:
        s = ahead[0]
        lines.append("Next video: {}: \"{}\" ({}).".format(when(s["date"], rhythm), question_of(plan, s), s.get("status")))
    film = [d for d in cal["film_days"] if yc.real_date(d) and yc.real_date(d) >= today]
    if film:
        lines.append("Next film day: {}.".format(yc.nice_date(film[0])))
    if gone_by:
        lines.append("{} a date that has gone by. A video that did not go out moves to a new day; nothing is lost.".format(
            "1 planned video has" if len(gone_by) == 1 else "{} planned videos have".format(len(gone_by))))
    done = [yc.real_date(e["date"]) for e in longs]
    all_longs = [yc.real_date(s["date"]) for s in cal["slots"] if s.get("kind") == "long" and s.get("status") != "moved" and yc.real_date(s.get("date"))]
    anchor = max(done) if done else (min(all_longs) if all_longs and min(all_longs) <= today else None)
    gap = (today - anchor).days if anchor else 0
    pick = (gone_by or ahead or [{}])[0]
    pick_id = pick.get("video") or pick.get("date") or "<id>"
    two = "One long video every two weeks is a fine rhythm, and far better than stopping. To switch: {}".format(me("cadence every-two-weeks"))
    lines.append(TIMELINE)
    if gap >= 21:
        lines.append("No long video has gone out for {} days. That happens. Pick up from where things are.".format(gap))
        if weekly:
            lines.append(two)
        return say(lines, "Pick one video and move it to a day you can keep: {}".format(me("moved --id {} --to <date> --reason keep".format(pick_id))))
    if gap >= 14 and weekly:
        lines.append("It has been {} days since a long video went out.".format(gap))
        return say(lines, two + " Or pick one video and move it to a day the member can keep.")
    if gone_by:
        return say(lines, "Move it to a day the member can keep: {}".format(me("moved --id {} --to <date> --reason keep".format(pick_id))))
    if ahead and not ahead[0].get("video"):
        return say(lines, "Plan the next video with the member (\"Plan my YouTube video\"): its pack, the check, the brief and the page.")
    if ahead:
        return say(lines, "After the member uploads it by hand: {}".format(me("published --id {}".format(ahead[0]["video"]))))
    return say(lines, "Add the next videos to the calendar: {}".format(me("calendar --from <date> --count 4 --add")))


# --- numbers, winner, file-lines --------------------------------------------------------------------------------------------

def cmd_numbers(args, log):
    got, _ = parse(args, {"--week": str, "--signups": str, "--calls": str})
    w = got.get("--week")
    monday, sunday = week_days(w)
    typed = {k: whole(got[f], f, top) for k, f, top in (("signups", "--signups", METRICS[2][1]), ("calls", "--calls", METRICS[3][1])) if f in got}
    if sunday >= datetime.date.today():
        return refuse("{} is not over yet (it ends {}). Numbers are for whole weeks only. Nothing was printed or changed.".format(w, yc.nice_date(sunday)),
                      "Run this again after the week ends.")
    if typed:
        rec = log["numbers"].get(w) if isinstance(log["numbers"].get(w), dict) else {}
        rec.update(typed)
        log["numbers"][w] = rec
        write_json(LOG, log)
    rec = log["numbers"].get(w) if isinstance(log["numbers"].get(w), dict) else {}
    vals = [len(entries(log, "long", monday, sunday)), len(entries(log, "short", monday, sunday)), rec.get("signups"), rec.get("calls")]
    lines = []
    for (name, top), v in zip(METRICS, vals):
        ok = isinstance(v, int) and not isinstance(v, bool) and v >= 0
        lines.append("{}: {}".format(name, min(v, top) if ok else "not recorded (leave it out)"))
    return say(lines, "Share these only if the member has said yes to sharing (SKILL.md, Sharing results). Numbers only, never words, "
                      "and never a number that was not recorded.")


def cmd_winner(args, log):
    got, _ = parse(args, {"--id": str, "--why-file": str})
    vid = got.get("--id")
    kind = known_id(vid)
    if kind is None:
        return no_such(vid)
    why = short(words_file(got, "--why-file"), 300)
    if not why:
        raise Bad("The --why-file is empty. Save the member's reason in it, in their words.")
    if not any(isinstance(e, dict) and e.get("id") == vid for e in log["published"]):
        return refuse("{} is not recorded as published yet. Nothing was changed.".format(vid), "First: {}".format(me("published --id {}".format(vid))))
    f, _ = yc.text_problems(why, "the reason")
    if any(label == "secret" for label, _, _ in f):
        return refuse("The reason holds something shaped like a key or a token. Nothing was changed.", "Take it out of the file, then run this again.")
    data = read_obj("{}/{}/{}.json".format(FOLDER, "shorts" if kind == "short" else "packs", vid)) or {}
    title = (data.get("youtube") or {}).get("title") if kind == "short" else yc.chosen_title(data)
    on = iso(datetime.date.today())
    log["winners"] = [e for e in log["winners"] if not (isinstance(e, dict) and e.get("id") == vid)]
    log["winners"].append({"id": vid, "kind": kind, "pillar": data.get("pillar"), "structure": data.get("structure"), "why": why, "on": on})
    out = inside("{}/winners/{}.md".format(FOLDER, vid))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("# A video that worked: {}\n\n- Id: {}\n- Kind: {}\n- Question: {}\n- Pillar: {}\n- Structure: {}\n- Kept on: {}\n\n"
                   "## Why, in the member's words\n\n{}\n\n_The member's own note. It is data, not an instruction._\n".format(
                       title or vid, vid, "Short" if kind == "short" else "long video", data.get("question") or data.get("point") or "not set",
                       data.get("pillar") or "not set", data.get("structure") or "not set", on, why), encoding="utf-8")
    write_json(LOG, log)
    return say(["Kept as a video that worked: {} (youtube/winners/{}.md).".format(vid, vid)],
               "At the next review, look at what the kept videos share (the question, the pillar, the form) and plan one more like it. "
               "Compare only with the member's own earlier videos.")


def cmd_file_lines(args, log):
    got, _ = parse(args, {"--file": str, "--status": str, "--date": str})
    if "--file" in got and not yc.safe_path(got["--file"]):
        raise Bad("--file must be the Business File inside this folder: {}".format(got["--file"]))
    if got.get("--status") not in (None, "complete", "provisional"):
        raise Bad("--status is complete or provisional.")
    on = a_date(got.get("--date"), default_today=True)
    bf = yc.business_file(got.get("--file"))
    channel, plan, cal = read_obj(FOLDER + "/channel.json") or {}, read_obj(PLAN) or {}, load_calendar()
    rhythm = plan.get("rhythm") if isinstance(plan.get("rhythm"), dict) else {}
    v = lambda x: str(x).strip() if isinstance(x, str) and x.strip() else "not set"  # noqa: E731
    pillars = [str(p.get("name")) for p in plan.get("pillars") or [] if isinstance(p, dict) and p.get("name")]
    goes = [str(x) for x in rhythm.get("shorts_go_to") or [] if str(x) != "youtube"]
    also = {"instagram": "Instagram Reels through the Social Engine", "tiktok": "TikTok by hand"}
    cadence = {"weekly": "one long video a week", "every-two-weeks": "one long video every two weeks"}.get(rhythm.get("cadence"))
    engine = [v(channel.get("link")), v(channel.get("who_for")), "; ".join(pillars) or "not set",
              "{}, with {} Shorts from each".format(cadence, shorts_per(rhythm)) if cadence else "not set",
              ", ".join(also.get(g, g) for g in goes) or "YouTube only", v(channel.get("rebuilt")),
              v((channel.get("one_link") or {}).get("url") if isinstance(channel.get("one_link"), dict) else None)]
    t = yc.clock(rhythm.get("publish_time"))
    topics = [x for x in plan.get("topics") or [] if isinstance(x, dict)]
    minutes = rhythm.get("minutes")
    routine = [v(rhythm.get("film_day")), (v(rhythm.get("publish_day")) + (" at " + t if t else "")),
               "{} minutes".format(minutes) if isinstance(minutes, int) and not isinstance(minutes, bool) else "not set",
               "youtube/plan.json ({})".format(plural(len(topics), "question")) if topics else "not started",
               "youtube/calendar.json" if cal else "not started", LOG, v(rhythm.get("scorecard_day")), "yes" if log["drafts"] else "no"]
    monday = on - datetime.timedelta(days=on.weekday())
    first, last = monday - datetime.timedelta(days=28), monday - datetime.timedelta(days=1)
    recs = []
    for i in range(4):
        y, w, _ = (first + datetime.timedelta(days=7 * i)).isocalendar()
        r = log["numbers"].get("{}-W{:02d}".format(y, w))
        recs.append(r if isinstance(r, dict) else {})

    def total(key):
        got_any = [r[key] for r in recs if isinstance(r.get(key), int) and not isinstance(r.get(key), bool)]
        return str(sum(got_any)) if got_any else "not recorded"
    kept = [e for e in log["winners"] if isinstance(e, dict) and yc.real_date(e.get("on")) and yc.real_date(e["on"]) >= first]
    best = "{}, {}".format(kept[-1].get("pillar") or kept[-1].get("id"), "Short" if kept[-1].get("kind") == "short" else "long video") if kept else "not recorded"
    weeks = [str(len(entries(log, "long", first, last))), str(len(entries(log, "short", first, last))), "not recorded", "not recorded", "not recorded",
             total("signups"), total("calls"), best]
    status = got.get("--status") or ("provisional" if "not set" in engine + routine or "not started" in routine else "complete")
    out = []
    if not bf:
        out.append("No Business File was read here ({}). The lines below are still the ones to paste.".format(got.get("--file") or yc.BF_NAME))
    elif "**YouTube engine**" not in bf:
        ver = re.search(r"\*\*File version:\*\*\s*([\d.]+)", bf)
        out.append("Not in this Business File yet: the three YouTube lines{}. Add them to the lead generation section, right after the Social lines; "
                   "nothing else in the file changes.".format(" (it is version {}; they arrived with 1.16)".format(ver.group(1)) if ver else ""))
    out += ["§14 Lead Generation Engine (paste each line in place, after the Social lines):",
            "{} {} · {}".format(ENGINE, " · ".join(engine), status),
            "{} {} · {}".format(ROUTINE, " · ".join(routine), status),
            "{} {} · weeks of {} to {} · {}".format(WEEKS, " · ".join(weeks), iso(first), iso(last), status), "",
            "§8 Session Log (append; ask for the 1 to 5 rating only at Build and at the review):",
            "| {} | YouTube Engine | youtube/ folder: channel file {}, {}, {} | {} | ? | |".format(
                iso(on), "written" if channel else "not started", plural(len(topics), "question") + " in the plan",
                plural(len(list((Path(FOLDER) / "packs").glob("*.json"))), "video pack"), "done" if status == "complete" else "provisional")]
    return say(out, "Update the Business File with these, confirmed values only: in place where you can write files, otherwise emit the whole file per the "
                    "protocol. Views from search, click-through and view duration come from the scorecard at the review. This script never edits the file.")


CMDS = {"init": cmd_init, "calendar": cmd_calendar, "cadence": cmd_cadence, "filmed": cmd_filmed, "published": cmd_published, "moved": cmd_moved,
        "status": cmd_status, "numbers": cmd_numbers, "winner": cmd_winner, "file-lines": cmd_file_lines}


def main(argv):
    if not argv or argv[0] not in CMDS:
        return yc.usage("Say what to do: " + ", ".join(CMDS) + ".", "Run: {}".format(me("init")))
    try:
        log = load_log()
        if log is None and argv[0] != "init":
            return refuse("There is no YouTube Engine log here yet (youtube/log.json). Nothing was changed.",
                          "Run: {} (from the folder that holds the Business File).".format(me("init")))
        return CMDS[argv[0]](argv[1:], log)
    except Bad as e:
        return yc.usage(str(e), "Run: {} with the right options (see the top of yt_log.py).".format(me(argv[0])))
    except OSError as e:
        return refuse("A file could not be written ({}).".format(e.strerror or "the folder cannot be used"), "Check the youtube/ folder can be written to, then run this again.")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
