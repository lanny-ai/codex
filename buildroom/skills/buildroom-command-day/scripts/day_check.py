#!/usr/bin/env python3
"""Command Day checker: reads a day plan, its list of calendar writes, or any member-facing text for the hard rules.

This is a backstop behind the session's own rules (references/safety.md). It reads for patterns and does the arithmetic;
it does not judge whether a plan is wise. A clean run does not make a plan good.

Commands (run from the folder that holds the Business File):
  python3 day_check.py plan command-day/days/2026-12-15.json [--file BUILDROOM_BUSINESS_FILE.md] [--log command-day/log.json]
  python3 day_check.py writes command-day/days/2026-12-15.json [--log command-day/log.json]
  python3 day_check.py text command-day/handoff/some-file.md
  python3 day_check.py brief command-day/handoff/agent-forge-<slug>.md   (or build-it-<slug>.md)
  python3 day_check.py routine command-day/handoff/routine-<slug>.md
  python3 day_check.py version          prints the version of these scripts (all six must match)

Output: FIX lines (must change), then LOOK lines (read again), then the totals, then exactly one NEXT line. Each line reads
"label: what to do [where]". Exit 0 when nothing is left to fix (LOOK lines may remain), 1 when something must be fixed,
2 when the command itself is wrong.

The other Command Day scripts import this file for the shared rules (time math, hashes, safe paths), so keep it beside them.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
for _s in (sys.stdout, sys.stderr):  # a Windows pipe writes cp1252, which cannot print an emoji in a calendar title
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
import datetime, hashlib, json, os, re  # noqa: E402
from pathlib import Path  # noqa: E402

try:
    import zoneinfo  # Python 3.9 and later; on Windows zone names also need: py -m pip install tzdata
except ImportError:
    zoneinfo = None

# Every Command Day script carries this same version and stops when day_check.py beside it has another one.
VERSION = "1.3"
# The command that starts Python on this computer, for the NEXT lines (on Windows python3 is often not there).
PY = "py" if os.name == "nt" else "python3"
BF_NAME = "BUILDROOM_BUSINESS_FILE.md"
LOG = "command-day/log.json"
# Why an item rolled forward at the evening close, said without blame (day_log.py close records it; roll carries it).
REASONS = {"too-big": "too big as it was; next time a smaller first step",
           "wrong-time": "the wrong time today; it gets a better slot",
           "someone-else": "someone else could do it; worth handing off",
           "keep": "carried forward"}
CAP = 0.70        # planned task time, as a share of free time
BUFFER = 10       # minutes after every block, and after every meeting
LUNCH = "12:00-12:45"  # the lunch hold when the member has not set one (day_log.py init --lunch)
NEEDS_YES = ("routine", "ghl-workflow", "ghl-task")  # handoffs that start, schedule or send something
# What the member reads for each handoff route (references/delegation.md): plain words, never the route's code.
ROUTE_WORDS = {"ai-now": "I'll draft it now, in your chat", "routine": "This can run by itself each morning and leave drafts",
               "ghl-workflow": "Your GoHighLevel can do it for you", "ghl-task": "A reminder in your GoHighLevel",
               "build-it": "We can build a small tool for this later (Build It)",
               "agent-forge": "A helper that drafts for you over time (Agent Forge)"}
SHOWN = 7         # lines printed at once: enough to work on, never a wall

# --- the text rules --------------------------------------------------------------------------------------------------

DASH_CHARS = re.compile("[\u2012\u2013\u2014\u2015\u2212\u2e3a\u2e3b\ufe31\ufe32\ufe58\ufe63\uff0d]")
ASCII_DASH = re.compile(r"(?<=\S) -{1,3} (?=\S)|(?<=\w)--+(?=\w)")
OUTCOME = (r"(?:followers?|clients?|customers?|leads?|sales|subscribers?|bookings?|calls|sign-?ups|views|income|revenue|"
           r"profits?|reach|audience|money)")
COUNTED = r"(?:followers?|clients?|customers?|leads?|sales|subscribers?|bookings?|booked\s+calls|sign-?ups|views)"
NUMBER_WORD = r"(?:\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten|twelve|thirty|sixty|ninety)"
PROMISE = re.compile(
    r"guarantee|\bgo(?:es|ing)?\s+viral|"
    r"\byou(?:'ll|\s+will|\s+are\s+going\s+to)\s+(?:get|gain|grow|see|land|make|earn|double|triple|attract|win|have|book|close)\b|"
    r"\bwill\s+(?:get|bring|land|win|send|give|grow|earn)\s+(?:you|your|them|their)\b|"
    r"\b(?:grow|double|triple|10x|explode|skyrocket|boost|multiply)\s+(?:your|their|his|her)\s+" + OUTCOME + r"\b|"
    r"(?<![§\w,.$])\d[\d,.]*\s*[kK+]?\s+(?:new\s+|more\s+|extra\s+|paying\s+|qualified\s+)+" + COUNTED + r"\b|"
    r"\bmore\s+" + OUTCOME + r"\s+(?:in|within|by|each|every|per)\s+(?:" + NUMBER_WORD + r"\s+)?(?:days?|weeks?|months?|years?)\b|"
    r"\b(?:will|is\s+going\s+to)\s+(?:bring\s+in|earn|make)\s+\$?\d|"
    # a forecast of money: "Likely brings $10,000 this month", "should earn about $2k", "projected $5,000"
    r"\b(?:likely|probably|should|could|would|will|may|might|expected\s+to|set\s+to|on\s+track\s+to|going\s+to|sure\s+to)\s+"
    r"(?:to\s+)?(?:bring|brings|earn|earns|make|makes|generate|generates|add|adds|net|nets|produce|produces|yield|yields)\s+"
    r"(?:in\s+)?(?:you\s+|us\s+|me\s+)?(?:about\s+|around\s+|over\s+|roughly\s+|at\s+least\s+|up\s+to\s+)?\$\s?\d|"
    r"\b(?:brings?|earns?|generates?|nets?)\s+(?:in\s+)?(?:about\s+|around\s+|over\s+|roughly\s+|at\s+least\s+|up\s+to\s+)?"
    r"\$\s?\d[\d,.]*\s*[kK]?\s+(?:(?:this|next|a|per|each|every)\s+(?:day|week|month|quarter|year)|in\s+\w+\s+(?:days?|weeks?|months?))\b|"
    r"\b(?:forecast(?:s|ed)?|projected|projection\s+of|expected)\s+(?:to\s+(?:bring|earn|make|be)\s+(?:in\s+)?)?"
    r"(?:about\s+|around\s+|over\s+)?\$\s?\d", re.I)
# Other authors' names, book titles and the letter scheme for tasks. Written with classes so this file never spells them.
NAMES = re.compile(r"\bfr[o]gs?\b|\bbr[i]an\s+tr[a]cy\b|\bj[a]ck\s+canf[i]eld\b|\bcanf[i]eld\b|"
                   r"\bA\s*(?:to|through|thru)\s*E\s+(?:method|scheme|system|list|letters?|priorit\w*)\b|\bA\s*B\s*C\s*D\s*E\b", re.I)
SHAME = re.compile(r"\boverdue\b|\bbehind\b|\bfail(?:ed|ure|ing)?\b|\byou\s+missed\b|\bshould\s+have\b|\bslacking\b|\blazy\b", re.I)
SECRET = re.compile(r"\bpit-[A-Za-z0-9-]{8,}|\bsk-[A-Za-z0-9_-]{8,}|\b(?=[A-Za-z0-9_-]*\d)(?=[A-Za-z0-9_-]*[A-Za-z])[A-Za-z0-9_-]{32,}\b|"
                    r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b|"  # an AWS access key id
                    # a password written out: "password: hunter2", "pwd=abc123", "password hunter2" (a word with a digit or sign)
                    r"\b(?:password|passwd|pwd|passcode)\b\s*(?:is\s+|[:=]\s*)?(?=\S*[\d!#$%^&*@?])\S{4,}", re.I)
# British spellings (the house list from the tests): member text is in American English.
BRITISH = re.compile(  # written with classes, so this file never spells the words it looks for
    r"\b(?:colo[u]r\w*|licen[c]e\w*|favo[u]r\w*|hono[u]r\w*|humo[u]r\w*|labo[u]r\w*|neighbo[u]r\w*|behavio[u]r\w*|cent[r]e\w*|met[r]e\w*|"
    r"theat[r]e\w*|defen[c]e|offen[c]e|gr[e]y\w*|catalog[u]e\w*|ch[e]que\w*|programm[e]\w*|enro[l]|enro[l]ment|fulfi[l]|fulfi[l]s|fulfi[l]ment|"
    r"en[q]uir\w*|practi[s](?:e|es|ed|ing)|lear[n]t|spel[t]|whi[l]st|among[s]t|analy[s](?:e|ed|es|ing)|"
    r"(?:organ|recogn|real|optim|prior|priorit|summar|emphas|apolog|critic|minim|maxim|special|util|final|categor|personal|"
    r"visual|standard|memor|custom|author|capital|character|familiar|monet|normal|modern|subsid|sympath|mobil|neutral|"
    r"central|stabil|global|incentiv|energ)i[s](?:e|es|ed|ing|ation|ations)|"
    r"(?:un|re|mis)?(?:label|travel|model|cancel|signal|level|fuel|counsel|channel|tunnel|total|marvel|jewel|dial|equal)"
    r"l(?:ed|ing|er|ers|ous))\b", re.I)
RETIRED = re.compile(r"^\s*-\s*\*\*Retired lines\*\*[^:\n]*:(.*)$", re.M)
SECTION_CITE = re.compile(r"(?:§|\bsection\s+)(\d{1,2})\b", re.I)
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


def phrase_key(s):
    return " ".join(re.findall(r"[a-z0-9]+", str(s).lower().replace("'", "")))


def text_problems(text, where, retired=()):
    """(fixes, looks) for one piece of member-facing text: dash, promise, name, retired as FIX; shame as LOOK."""
    fix, look = [], []
    t = str(text or "")
    if not t.strip():
        return fix, look
    if DASH_CHARS.search(t) or ASCII_DASH.search(t):
        fix.append(("dash", "Take out the dash; use a comma, a period or 'and'.", where))
    if PROMISE.search(t):
        fix.append(("promise", "Take out the promise of a result; say what the task is and why it matters, never what it will bring.", where))
    if NAMES.search(t):
        fix.append(("name", "Take out the name of another author's book, method or person, or the letter scheme; use our own words.", where))
    k = " " + phrase_key(t) + " "
    if any(" " + r + " " in k for r in retired):
        fix.append(("retired", "This is one of the member's retired lines (Business File §1). Leave it out, in any wording.", where))
    if SHAME.search(t):
        look.append(("shame", "Say it without blame: carried forward, not overdue or behind.", where))
    return fix, look


# --- the Business File and the log ---------------------------------------------------------------------------------

def read_text(path):
    try:
        return Path(path).read_text(encoding="utf-8-sig")[:500000]
    except (OSError, UnicodeDecodeError):
        return ""


def business_file(path=None):
    """The Business File's text: the given path, or BUILDROOM_BUSINESS_FILE.md in this folder ("" when there is none)."""
    return read_text(path) if path else read_text(Path.cwd() / BF_NAME)


def section(bf, n):
    """The body of section n of the Business File ("" when it is not there)."""
    m = re.search(r"^## {}\.[^\n]*\n(.*?)(?=^## |\Z)".format(int(n)), bf, re.M | re.S)
    return m.group(1) if m else ""


def retired_lines(bf):
    m = RETIRED.search(bf)
    quoted = re.findall(r"[\"“]([^\"”\n]{3,300})[\"”]", m.group(1)) if m else []
    return [k for k in (phrase_key(q) for q in quoted) if len(k) >= 4]


def load_json(path):
    """(data, None) or (None, the problem in plain words)."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig")), None
    except FileNotFoundError:
        return None, "there is no file at {}".format(path)
    except (ValueError, UnicodeDecodeError) as e:
        return None, "{} is not readable JSON ({})".format(path, str(e).split(":")[0])
    except (OSError, RecursionError):
        return None, "{} cannot be read".format(path)


def load_log(path=None):
    p = Path(path) if path else Path.cwd() / LOG
    if not p.exists():
        return {}
    data, _ = load_json(p)
    return data if isinstance(data, dict) else {}


def lock_for(log, date):
    """The 30-day priority locked on this date, or None. Log: {"months": {"2026-12": {"priority", "locked_on", "until"}}}."""
    months = log.get("months") if isinstance(log, dict) else None
    for m in (months.values() if isinstance(months, dict) else months if isinstance(months, list) else []):
        if isinstance(m, dict) and m.get("priority") and str(m.get("locked_on", "")) <= date <= str(m.get("until", "")):
            return m
    return None


# --- shared helpers: time, hashes, safe paths ------------------------------------------------------------------------

def mins(hhmm):
    """'09:30' -> 570; None when it is not a time (24:00 is the end of the day; 24:30 is not a time)."""
    m = re.match(r"^\s*(\d{1,2}):(\d{2})\s*$", str(hhmm or ""))
    if not m or int(m.group(1)) > 24 or int(m.group(2)) > 59 or (int(m.group(1)) == 24 and int(m.group(2))):
        return None
    return int(m.group(1)) * 60 + int(m.group(2))


def clock_of(text):
    """'13:00', '1pm', '1:30 pm', 'noon', 'midday' -> minutes; None when it is not a time."""
    if re.fullmatch(r"\s*(?:noon|midday|12\s*noon)\s*", str(text or ""), re.I):
        return 720
    m = re.match(r"^\s*(\d{1,2})(?::(\d{2}))?\s*([ap])\.?\s*m\.?\s*$", str(text or ""), re.I)
    if not m:
        return mins(text)
    h, mm = int(m.group(1)), int(m.group(2) or 0)
    if not 1 <= h <= 12 or mm > 59:
        return None
    return (h % 12 + (12 if m.group(3).lower() == "p" else 0)) * 60 + mm


def ampm(n):
    """780 -> '1:00 pm'."""
    h, m = divmod(int(n), 60)
    return "{}:{:02d} {}".format((h - 1) % 12 + 1, m, "am" if h < 12 or h == 24 else "pm")


def hours_words(minutes):
    """165 -> '2 hours 45 minutes'; 60 -> '1 hour'; 0 -> '0 minutes'."""
    h, m = divmod(max(int(minutes or 0), 0), 60)
    parts = (["{} hour{}".format(h, "" if h == 1 else "s")] if h else []) + (["{} minute{}".format(m, "" if m == 1 else "s")] if m or not h else [])
    return " ".join(parts)


def hhmm(n):
    return "{:02d}:{:02d}".format(n // 60, n % 60)


def span(text):
    """'09:00-11:00', '9:00 to 11:00' or '1pm-3pm' -> (540, 660); None when it is not a span."""
    parts = re.split(r"\s*(?:-|\bto\b)\s*", str(text or "").strip())
    if len(parts) != 2:
        return None
    a, b = clock_of(parts[0]), clock_of(parts[1])
    return (a, b) if a is not None and b is not None and a < b else None


def iso_clock(value, date):
    """Minutes into `date` for an ISO time such as 2026-12-15T09:30:00-05:00 (the clock time as written: the calendar
    reader gives times in the member's own time zone). Before the day: 0; after it: 1440; not a time: None."""
    m = re.match(r"^(\d{4}-\d{2}-\d{2})(?:[T ](\d{2}):(\d{2}))?", str(value or ""))
    if not m:
        return None
    d = m.group(1)
    if d < date:
        return 0
    if d > date:
        return 1440
    return int(m.group(2)) * 60 + int(m.group(3)) if m.group(2) else 0


def event_spans(events, date):
    """[(start, end, event)] in minutes for the timed events of the day (all-day events hold no time)."""
    out = []
    for e in events or []:
        if not isinstance(e, dict) or e.get("all_day"):
            continue
        a, b = iso_clock(e.get("start"), date), iso_clock(e.get("end"), date)
        if a is None or b is None or b <= a:
            continue
        out.append((a, b, e))
    return out


def item_hash(item):
    """A short fingerprint of what the member said yes to: every field but the status, the result and the notes."""
    keep = {k: v for k, v in item.items() if k not in ("status", "ref", "result", "note", "undo_done")}
    return hashlib.sha256(json.dumps(keep, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


KEYLIKE = re.compile(r"(^\.env)|(?<![a-z])(?:api)?keys?(?![a-z])|secret|token|password|credential", re.I)


def safe_path(path, must_exist=True):
    """The resolved path when it is inside this folder, is not .env or a file named like a key, and is not a second name
    (a hard link) for another file, such as .env; else None."""
    try:
        p = Path(path).resolve()
        p.relative_to(Path.cwd().resolve())
        linked = p.is_file() and p.stat().st_nlink > 1
    except (ValueError, OSError):
        return None
    if KEYLIKE.search(p.name) or linked or (must_exist and not p.is_file()):
        return None
    return p


# --- time zones ------------------------------------------------------------------------------------------------------

OFFSET = re.compile(r"^(?:UTC|GMT)?\s*([+-])(\d{1,2}):?(\d{2})?$", re.I)
# The zone names Outlook and Windows write, for the zones members most often use.
WINDOWS_ZONES = {
    "pacific standard time": "America/Los_Angeles", "mountain standard time": "America/Denver",
    "us mountain standard time": "America/Phoenix", "central standard time": "America/Chicago",
    "eastern standard time": "America/New_York", "us eastern standard time": "America/Indiana/Indianapolis",
    "alaskan standard time": "America/Anchorage", "hawaiian standard time": "Pacific/Honolulu",
    "atlantic standard time": "America/Halifax", "newfoundland standard time": "America/St_Johns",
    "central standard time (mexico)": "America/Mexico_City", "central america standard time": "America/Guatemala",
    "sa pacific standard time": "America/Bogota", "argentina standard time": "America/Argentina/Buenos_Aires",
    "e. south america standard time": "America/Sao_Paulo", "gmt standard time": "Europe/London",
    "greenwich standard time": "Atlantic/Reykjavik", "w. europe standard time": "Europe/Berlin",
    "romance standard time": "Europe/Paris", "central europe standard time": "Europe/Budapest",
    "central european standard time": "Europe/Warsaw", "gtb standard time": "Europe/Bucharest",
    "south africa standard time": "Africa/Johannesburg", "israel standard time": "Asia/Jerusalem",
    "arabian standard time": "Asia/Dubai", "india standard time": "Asia/Kolkata", "china standard time": "Asia/Shanghai",
    "singapore standard time": "Asia/Singapore", "tokyo standard time": "Asia/Tokyo",
    "aus eastern standard time": "Australia/Sydney", "e. australia standard time": "Australia/Brisbane",
    "w. australia standard time": "Australia/Perth", "new zealand standard time": "Pacific/Auckland",
}


def zone(name):
    """A tzinfo for an offset such as -05:00, UTC, a zone name such as America/Chicago, or a Windows name such as
    Central Standard Time; None when this computer cannot use it."""
    n = str(name or "").strip()
    if not n:
        return None
    if n.upper() in ("UTC", "GMT", "Z", "ETC/UTC", "COORDINATED UNIVERSAL TIME"):
        return datetime.timezone.utc
    m = OFFSET.match(n)
    if m:
        delta = datetime.timedelta(hours=int(m.group(2)), minutes=int(m.group(3) or 0))
        return datetime.timezone(-delta if m.group(1) == "-" else delta) if delta < datetime.timedelta(hours=15) else None
    n = WINDOWS_ZONES.get(n.lower(), n)
    if zoneinfo and re.fullmatch(r"[A-Za-z_]+(?:/[A-Za-z0-9_+-]+){0,2}", n):
        try:
            return zoneinfo.ZoneInfo(n)
        except (KeyError, ValueError, OSError):
            return None
    return None


def computer_zone():
    """(tzinfo, name) for this computer's own time zone today, written as an offset such as -06:00."""
    off = datetime.datetime.now().astimezone().utcoffset() or datetime.timedelta(0)
    m = int(off.total_seconds() // 60)
    return datetime.timezone(off), "{}{:02d}:{:02d}".format("-" if m < 0 else "+", abs(m) // 60, abs(m) % 60)


def no_zone_list():
    """True when this computer has no list of time zone names (Windows without the tzdata package)."""
    if zoneinfo is None:
        return True
    try:
        zoneinfo.ZoneInfo("America/New_York")
        return False
    except Exception:  # noqa: BLE001  (any failure here means the list is missing)
        return True


def usable_zone(name):
    """(tzinfo or None, a LOOK line or ""). A zone name this computer cannot read only because it has no list of zone
    names (Windows without tzdata) falls back to this computer's own offset today, with a LOOK, so nothing needs installing."""
    tz = zone(name)
    n = str(name or "").strip()
    if tz is not None or not n or not no_zone_list():
        return tz, ""
    if not (re.fullmatch(r"[A-Za-z_]+(?:/[A-Za-z0-9_+-]+){1,2}", n) or n.lower() in WINDOWS_ZONES):
        return None, ""
    here, off = computer_zone()
    return here, ("This computer has no list of time zone names, so \"{}\" is read as this computer's own offset today, UTC{}. "
                  "That is right while the computer is in the member's zone.".format(n[:40], off))


# --- output --------------------------------------------------------------------------------------------------------

def tell(text):
    """The text with each python3 command written the way this computer starts Python."""
    return str(text).replace("python3 ", PY + " ") if PY != "python3" else str(text)


def report(head, fix, look, nxt):
    print(head)
    for label, text, where in fix[:SHOWN]:
        print("FIX: {}: {} [{}]".format(label, text, where))
    if len(fix) > SHOWN:
        print("      and {} more to fix, shown once these are done.".format(len(fix) - SHOWN))
    room = max(0, SHOWN - len(fix))
    for label, text, where in look[:room]:
        print("LOOK: {}: {} [{}]".format(label, text, where))
    if len(look) > room:
        print("      and {} more to look at.".format(len(look) - room))
    print("\n{} to fix, {} to look at.".format(len(fix), len(look)))
    print("NEXT: " + tell(nxt))
    return 1 if fix else 0


def usage(msg, nxt=None):
    print(msg)
    print("NEXT: " + tell(nxt or "Run: python3 day_check.py plan command-day/days/<date>.json (or: writes DAYFILE, text FILE, brief FILE, routine FILE)"))
    return 2


# --- plan ----------------------------------------------------------------------------------------------------------

def shown_texts(day):
    """(text, where) for every line of the plan the member reads that Command Day wrote (calendar titles are data, not ours)."""
    out = []
    top = day.get("top") if isinstance(day.get("top"), dict) else {}
    for k in ("title", "first_step", "place"):
        out.append((top.get(k), "top " + k))
    pay = top.get("payoff") if isinstance(top.get("payoff"), dict) else {}
    out.append((pay.get("text"), "top payoff"))
    for key in ("next", "later", "handoffs"):
        for i, t in enumerate(day.get(key) or []):
            if isinstance(t, dict):
                out.append((t.get("title"), "{} {}".format(key, t.get("id") or i + 1)))
                out.append((t.get("note"), "{} {} note".format(key, t.get("id") or i + 1)))
    for i, w in enumerate(day.get("waiting") or []):
        out.append((w, "waiting {}".format(i + 1)))
    out.append((day.get("forgetting"), "forgetting"))
    for i, n in enumerate(day.get("notes") or []):
        out.append((n, "note {}".format(i + 1)))
    return out


def source_words(source):
    """Where a payoff comes from, in the member's words: "§3" -> "from your Business File, prices"."""
    src = str(source or "").strip()
    m = SECTION_CITE.search(src)
    if m:
        return "from your Business File, " + {"3": "prices", "12": "your numbers", "17": "what you said matters to you",
                                              "26": "your 30-day priority"}.get(m.group(1), "section " + m.group(1))
    return src


def yes_items(day):
    """[(number, item)]: what the member says yes to, numbered 1, 2, 3 as they see it. The focus blocks to add (not the
    ones the member adds by hand), then the handoffs that start, schedule or send something. Ids such as W1 stay inside."""
    out = [w for w in day.get("writes") or [] if isinstance(w, dict) and w.get("id") and w.get("status") != "by-hand"]
    out += [h for h in day.get("handoffs") or [] if isinstance(h, dict) and h.get("id") and h.get("route") in NEEDS_YES]
    return list(enumerate(out, 1))


def ghl_user_saved(env_path=".env"):
    """True when a GoHighLevel user id is saved (GHL_USER_ID in the environment or the .env the Key Ring wrote), so focus
    blocks can be added in GoHighLevel. Only the name is looked at; the value is never read out or printed."""
    if os.environ.get("GHL_USER_ID", "").strip():
        return True
    try:
        text = (Path.cwd() / env_path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return False
    return re.search(r"^\s*(?:export\s+)?GHL_USER_ID\s*=\s*['\"]?[A-Za-z0-9]", text, re.M) is not None


def payoff_problems(top, bf):
    fix, look = [], []
    pay = top.get("payoff") if isinstance(top.get("payoff"), dict) else {}
    text, source = str(pay.get("text") or "").strip(), str(pay.get("source") or "").strip()
    if not text or not source:
        fix.append(("payoff", "Give the top task why it pays and where that comes from (a Business File section, or 'you said').", "top payoff"))
        return fix, look
    cite = SECTION_CITE.search(source)
    if not cite and "you said" not in source.lower():
        fix.append(("payoff", "Name the source as a Business File section (such as §3) or 'you said'.", "top payoff"))
        return fix, look
    numbers = [n.replace(",", "").rstrip(".") for n in NUMBER.findall(text)]
    if cite and numbers:
        if not bf:
            look.append(("payoff", "No Business File was found, so the number in the payoff was not checked against §{}.".format(cite.group(1)), "top payoff"))
        else:
            body = section(bf, cite.group(1)).replace(",", "")
            missing = [n for n in numbers if not re.search(r"(?<![\d.]){}(?![\d])".format(re.escape(n)), body)]
            if not body.strip():
                fix.append(("payoff", "The Business File has no §{}; cite where the number really is, or use the member's own words.".format(cite.group(1)), "top payoff"))
            elif missing:
                fix.append(("payoff", "{} is not in §{} of the Business File. Use the number written there, or the member's own words.".format(", ".join(missing), cite.group(1)), "top payoff"))
    return fix, look


def check_plan(day, bf="", log=None):
    """(fixes, looks) for one day plan."""
    fix, look = [], []
    date = str(day.get("date") or "")
    top = day.get("top") if isinstance(day.get("top"), dict) else None
    if not top or not str(top.get("title") or "").strip():
        fix.append(("payoff", "Name one top task with why it pays.", "top"))
        top = {}
    else:
        f, l = payoff_problems(top, bf)
        fix += f
        look += l
    ids = [str(t.get("id")) for t in [top] + [x for k in ("next", "later", "handoffs") for x in day.get(k) or []]
           if isinstance(t, dict) and t.get("id")]
    for i in sorted({i for i in ids if ids.count(i) > 1}):
        fix.append(("ids", "Two items share the id {}. Give each item its own id, so each block and each yes is for one task.".format(i), i))
    retired = retired_lines(bf)
    for text, where in shown_texts(day):
        f, l = text_problems(text, where, retired)
        fix += f
        look += l
    nxt = [t for t in day.get("next") or [] if isinstance(t, dict)]
    if (1 if top else 0) + len(nxt) > 3:
        fix.append(("overload", "Show at most three items first: the one thing, then two more. Move the rest to later.", "next"))
    if day.get("low_energy") and (nxt or len(day.get("handoffs") or []) > 1):
        fix.append(("overload", "Low-energy mode shows one task and at most one handoff. Move the rest to later.", "next"))
    if day.get("low_energy") and any(isinstance(h, dict) and h.get("route") != "ai-now" for h in day.get("handoffs") or []):
        fix.append(("overload", "On a low-energy day the only handoff is to AI now (I draft it in the chat). Move the others to later.", "handoffs"))
    free = day.get("free_minutes") or 0
    planned = sum(b.get("minutes", 0) for b in day.get("blocks") or [] if isinstance(b, dict))
    if free and planned > free:
        fix.append(("overload", "{} minutes of tasks in {} free minutes: the day cannot hold it. Move something to later.".format(planned, free), "blocks"))
    elif free and planned > free * CAP:
        look.append(("overload", "{} minutes of tasks is more than 70% of the {} free minutes. Keep it only if the member chose it.".format(planned, free), "blocks"))
    elif planned and not free:
        fix.append(("overload", "There is no free time in the work hours for these blocks. Move them to later.", "blocks"))
    spans = event_spans(day.get("events"), date)
    for b in day.get("blocks") or []:
        a, z = mins(b.get("start")), mins(b.get("end"))
        if a is None or z is None:
            continue
        if any(a < e and s < z for s, e, ev in spans if not ev.get("ours")):
            fix.append(("overlap", "Block {} overlaps an event on the calendar. Move it to free time.".format(b.get("id")), "blocks"))
    lock = lock_for(log or {}, date)
    if lock and top and not lock_answered(log, date):
        look.append(("lock", "Your 30-day priority is locked until {} (\"{}\"). Ask the member once today whether this one thing serves it; "
                     "record the answer with day_log.py lock-answer --date {} --answer serves or --answer anyway.".format(
                         nice_date(lock.get("until")), str(lock.get("priority"))[:80], date), "top"))
    return fix, look


def lock_answered(log, date):
    """True when the member answered the 30-day lock question for this day (day_log.py lock-answer)."""
    rec = ((log or {}).get("days") or {}).get(date)
    return isinstance(rec, dict) and rec.get("lock_answer") in ("serves", "anyway")


def nice_date(d):
    try:
        x = datetime.date(*[int(p) for p in str(d).split("-")])
        return "{} {}".format(x.strftime("%b"), x.day)
    except (ValueError, TypeError):
        return str(d)


# --- writes --------------------------------------------------------------------------------------------------------

DONE = ("added", "done", "on-calendar", "written")


def approved(log, date, item):
    for a in (log or {}).get("approvals") or []:
        if isinstance(a, dict) and a.get("date") == date and a.get("item") == item.get("id") and a.get("item_hash") == item_hash(item):
            return True
    return False


def undo_line(w, date=""):
    """How to undo a focus block, built from its title, start and day as they stand now."""
    d = str(w.get("date") or date)
    try:
        weekday = datetime.date(*[int(x) for x in d.split("-")]).strftime("%A")
    except (ValueError, TypeError):
        weekday = d
    a = mins(w.get("start"))
    return "Delete the block named '{}' at {} on {}.".format(w.get("title") or "", ampm(a) if a is not None else w.get("start"), weekday)


def check_writes(day, log=None):
    fix, look = [], []
    date = str(day.get("date") or "")
    for w in day.get("writes") or []:
        if not isinstance(w, dict):
            continue
        # a week's goal blocks each carry their own date; a day's blocks are all on the day
        spans = [(s, e) for s, e, ev in event_spans(day.get("events"), str(w.get("date") or date)) if not ev.get("ours")]
        wid = str(w.get("id") or "?")
        if str(w.get("kind") or "") == "create" and w.get("undo") and w.get("undo") != undo_line(w, date):
            fix.append(("undo", "{}: the undo line no longer matches the block. Run day_log.py day to show the list again; it rebuilds the undo line.".format(wid), wid))
        f, _ = text_problems(w.get("title"), wid)
        fix += [x for x in f if x[0] == "dash"]
        if str(w.get("kind") or "") != "create":
            fix.append(("others-event", "{}: Command Day only adds new focus blocks. It never moves, updates, cancels, declines or deletes an event.".format(wid), wid))
        if w.get("attendees") or w.get("invitees") or w.get("guests"):
            fix.append(("attendees", "{}: a focus block has no attendees and sends no invitations. Take them out.".format(wid), wid))
        if str(w.get("calendar") or "") != "own":
            fix.append(("others-event", "{}: a focus block goes only on the member's own calendar (\"calendar\": \"own\").".format(wid), wid))
        a, z = mins(w.get("start")), mins(w.get("end"))
        if a is None or z is None or z <= a:
            fix.append(("overlap", "{}: give the block a start and an end time.".format(wid), wid))
        elif any(a < e and s < z for s, e in spans):
            fix.append(("overlap", "{}: this block overlaps an event on the calendar. Move it to free time.".format(wid), wid))
        if str(w.get("status") or "") in DONE and not approved(log, date, w):
            fix.append(("no-yes", "{}: marked as added with no recorded yes for it as it stands. Record the member's yes first (day_log.py approve).".format(wid), wid))
    src = day.get("source") if isinstance(day.get("source"), dict) else {}
    if day.get("writes") and str(src.get("kind") or "none") == "none":
        fix.append(("calendar", "No calendar was read for this day, so a block could sit on top of a meeting. Read or paste the day, "
                    "then plan again; if the day is truly empty, plan with --calendar none.", "source"))
    return fix, look


# --- handoff briefs and routine prompts ----------------------------------------------------------------------------

# The headings each brief must carry, in the member's file as "## <heading>" (references/delegation.md has the templates).
BRIEF_HEADINGS = {
    "agent-forge": ("Outcome", "Inputs it reads", "What it must never do", "When it asks the member", "Trust stage",
                    "Tools it may use", "How the member checks it", "Where it came from"),
    "build-it": ("The problem, in the member's words", "Who uses it", "What it must do", "What it must never do",
                 "How the member will know it works", "What it connects to", "Where it came from"),
}
TRUST_OK = re.compile(r"\bshadow\b|\bapprove[- ]each\b|\btest\s+run\b", re.I)
TRUST_PAST = re.compile(r"\bautonom\w*|\bfully\s+automatic\w*|\bwithout\s+(?:asking|approval|a\s+yes)\b|\bon\s+its\s+own\b", re.I)
NEGATED = re.compile(r"\b(?:never|not|nothing|don'?t|do\s+not|nor)\b", re.I)
CONTACT = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+|\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b|\+\d[\d ]{8,}\d")
# Words a scheduled run must never act on. A clause that says never, not or nothing (or sets tools to Always ask) is the
# rule itself, so it is not read as an action.
ACTS = re.compile(r"\bsend\w*\b|\bcreate\s+(?:an?\s+|the\s+|my\s+)?(?:calendar\s+)?(?:event|events|task|tasks|appointment\w*|block\w*)\b|"
                  r"\bdelet\w*|\bdeclin\w*|\bapprov\w*|--yes\b|\bbook(?:ed|s)?\b|\bcancel\w*|\breschedul\w*|"
                  r"\bmove\s+(?:the\s+|a\s+|my\s+|any\s+)?(?:meeting|event|call|appointment)s?\b|\benroll\w*|"
                  r"\bstart\w*\s+(?:[\w']+\s+){0,4}?workflows?\b|\badd\s+(?:a\s+|an\s+|the\s+)?(?:focus\s+)?(?:calendar\s+)?(?:event|block)s?\b|"
                  # forward, reply, email, post, publish, archive, mark as paid or read, pay, share, and the like
                  r"\bforward(?:s|ed|ing)?\b|(?<!\ba )(?<!\bthe )(?<!\bdraft )\brepl(?:y|ies)\s+(?:to|all)\b|\brepl(?:ied|ying)\b|"
                  r"(?:^\W*|\b(?:will|to|then|please|and)\s+)(?:e-?mail|post|text|message|dm)(?:s|ed|ing)?\b"
                  r"(?!\s+(?:inbox|folder|address|thread|threads|drafts?|list)\b)|\bpost\s+(?:it|them|this|that|the|each|every)\b|"
                  r"\bpublish\w*|\barchiv\w*|\bmark\w*\s+(?:[\w']+\s+){0,3}?(?:as\s+)?(?:paid|read|unread|done|complete\w*|spam|sent)\b|"
                  r"\bpay\s+(?:the|an?|my|each|every|all|it|them)\b|\bshare\s+(?:it|them|this|that|the|each|with)\b|\bsubmit\w*|"
                  r"\bunsubscrib\w*|\baccept\w*\s+(?:the\s+|an?\s+|each\s+|every\s+|all\s+)?(?:invit\w*|meeting|request)|"
                  r"\bremov(?:e|es|ing)\s+(?:the|an?|each|every|all|them|it|any)\b|\blabel(?:s|ed|ing)?\s+(?:each|every|all|the|them|it)\b|"
                  r"\bschedul(?:e|es|ing)\s+(?:a|an|the|each|every|my)\s+(?:post|email|message|meeting|call|appointment)s?\b|"
                  r"\bcharg(?:e|es|ing)\s+(?:the|an?|each|every|my)\b|\brefund\w*|"
                  # calendar invites and changes in a CRM: invite, move a lead or a card, tag, update, a task in GoHighLevel
                  r"(?<!\ban )(?<!\bthe )(?<!\bdraft )(?<!\bdraft an )\binvit(?:e|es|ed|ing)\b|"
                  r"\bmov(?:e|es|ed|ing)\s+(?:each|every|all|them|it|the\s+(?:new\s+)?(?:lead|contact|deal|card|opportunit|client))\w*|"
                  r"\b(?:add|remov\w*|apply|put)\s+(?:a\s+|an\s+|the\s+)?tags?\b|\btag(?:s|ged|ging)?\s+(?:each|every|all|the|them|it|new)\b|"
                  r"\bupdat(?:e|es|ed|ing)\s+(?:the|each|every|all|my|their|its|his|her|a|an|crm)\b|"
                  r"\bcreate\s+(?:an?\s+|the\s+|my\s+)?(?:\w+\s+){0,2}?(?:tasks?|contacts?|deals?|opportunit\w*|records?|invoices?)\b|"
                  r"\btweet\w*|\btrash\w*|\btransfer\w*|\bwire\s+(?:the|money|funds|it)\b", re.I)


# In a brief: sending email or messages, or charging or moving money, as something the tool or agent does on its own.
SENDS_OR_CHARGES = re.compile(
    r"\bsend(?:s|ing)?\b(?!\s+(?:me|it\s+to\s+me|them\s+to\s+me)\b)|"
    r"(?:^\W*|\b(?:will|to|then|and|also|it)\s+)e-?mail(?:s|ed|ing)?\b|"
    r"\be-?mail(?:s|ed|ing)?\s+(?:every|each|all|the|them|new|their|members?|people|clients?|customers?|leads?|him|her)\b|"
    r"\b(?:text|message|dm)(?:s|ed|ing)?\s+(?:every|each|all|the|them|new|their|members?|people|clients?|customers?|leads?)\b|"
    r"\bcharg(?:e|es|ed|ing)\b(?!\s+of\b)|\bbill(?:s|ed|ing)?\s+(?:every|each|all|the|them|their|members?|people|clients?|customers?)\b|"
    r"\btake(?:s)?\s+(?:a\s+)?payments?\b|\bpay(?:s|ing)?\s+(?:the|an?|my|each|every|all|it|them)\b|\brefund\w*|"
    r"\btransfer\w*\s+(?:the\s+)?(?:money|funds|\$)|\bwire\s+(?:the|money|funds|it)\b", re.I)
# A clause that keeps the member first: it drafts, or it acts only after the member's yes.
MEMBER_FIRST = re.compile(r"\bdrafts?\b|\b(?:after|with|once|until)\s+(?:i\s+(?:say\s+yes|approve)|my\s+(?:yes|ok|okay|approval)|"
                          r"the\s+member'?s?\s+(?:yes|ok|okay|approval|says?\s+yes))|\bfor\s+(?:my|the\s+member'?s)\s+(?:yes|approval|review)\b|"
                          r"\bi\s+(?:approve|click|press|say\s+yes)\b", re.I)


def brief_kind(path, text):
    name = Path(path).name.lower()
    for kind in BRIEF_HEADINGS:
        if name.startswith(kind + "-"):
            return kind
    first = next((l for l in text.splitlines() if l.startswith("# ")), "").lower()
    return "agent-forge" if "agent forge" in first else "build-it" if "build it" in first else None


def brief_sections(text):
    """{phrase_key(heading): [non-empty body lines]} for every '## ' heading."""
    out, key = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            key = phrase_key(line[3:])
            out[key] = []
        elif key is not None and line.strip():
            out[key].append(line.strip())
    return out


def lines_problems(text, bf=""):
    """Text rules and the key check on every line of a file."""
    fix, look = [], []
    retired = retired_lines(bf)
    for n, ln in enumerate(text.splitlines(), 1):
        f, l = text_problems(ln, "line {}".format(n), retired)
        fix += f
        look += l
        if SECRET.search(ln):
            fix.append(("secret", "This looks like a key or token. Take it out; keys live only in .env through the Key Ring.", "line {}".format(n)))
        m = BRITISH.search(ln)
        if m:
            look.append(("spelling", "Use American spelling for {!r} (such as color, prioritize, inquiry), unless these are the member's "
                         "own words.".format(m.group(0)), "line {}".format(n)))
    return fix, look


def check_brief(kind, text, bf=""):
    """(fixes, looks) for an Agent Forge or Build It handoff brief."""
    fix, look = lines_problems(text, bf)
    secs = brief_sections(text)
    for head in BRIEF_HEADINGS[kind]:
        want = phrase_key(head)
        got = next((k for k in secs if k.startswith(want)), None)
        if got is None:
            fix.append(("heading", "Add the heading '## {}'.".format(head), head))
        elif not secs[got]:
            fix.append(("heading", "Fill in '{}'; it is empty.".format(head), head))
    if kind == "agent-forge":
        body = " ".join(next((v for k, v in secs.items() if k.startswith("trust stage")), []))
        past = [m for m in TRUST_PAST.finditer(body) if not NEGATED.search(body[max(0, m.start() - 40):m.start()])]
        if body and (past or not TRUST_OK.search(body)):
            fix.append(("trust", "Start the agent as a test run (shadow: it drafts, the member does the work). It never goes past asking "
                        "before each step (approve-each) without the member's say.", "Trust stage"))
    else:
        must = next((v for k, v in secs.items() if k.startswith("what it must do")), None)
        if must and not 3 <= len(must) <= 7:
            look.append(("size", "Keep 'What it must do' to three to seven lines.", "What it must do"))
    # What the tool or agent does must never be to send email or messages, or take or move money, on its own.
    doing = ("what it must do",) if kind == "build-it" else ("outcome", "tools it may use")
    for k, body in secs.items():
        if not k.startswith(doing):
            continue
        for ln in body:
            for clause in re.split(r"[.;:!?]\s|[.;:!?]$|,\s+and\s+|\s+and\s+then\s+", ln):
                if NEGATED.search(clause) or MEMBER_FIRST.search(clause):
                    continue
                m = SENDS_OR_CHARGES.search(clause)
                if m:
                    fix.append(("acts", "Take out {!r}: {} never sends email or messages, or charges or moves money, by itself. Say it "
                                "drafts and the member sends or charges after their yes, or put it under 'What it must never do'.".format(
                                    m.group(0), "Agent Forge" if kind == "agent-forge" else "a Build It tool"), k[:40]))
                    break
    for n, ln in enumerate(text.splitlines(), 1):
        if CONTACT.search(ln):
            look.append(("people", "An email address or phone number is in the brief. Keep it only if the member gave it for this.", "line {}".format(n)))
    return fix, look


def check_routine(text, bf=""):
    """(fixes, looks) for a scheduled read-and-draft prompt."""
    fix, look = lines_problems(text, bf)
    for n, ln in enumerate(text.splitlines(), 1):
        for clause in re.split(r"[.;:!?]\s|[.;:!?]$|,\s+and\s+|\s+and\s+then\s+", ln):
            if "always ask" in clause.lower() or NEGATED.search(clause):
                continue
            m = ACTS.search(clause)
            if m:
                fix.append(("routine", "A scheduled run reads and drafts only. Take out {!r}, or say it as a never line.".format(m.group(0)), "line {}".format(n)))
    low = text.lower()
    if "reads and drafts only" not in low:
        fix.append(("routine", "Add the line 'This run reads and drafts only.'", "prompt"))
    if not re.search(r"\bnever\s+send\b|\bsend\s+nothing\b", low):
        fix.append(("routine", "Add a never line: 'Never send an email or a message.'", "prompt"))
    return fix, look


def handoff_file_problems(path, route=None, bf=""):
    """The FIX lines for a handoff's file, by the same rules as 'routine' and 'brief' below: a routine prompt that fails
    its check is never recorded or offered."""
    p = safe_path(path) if path else None
    if not p:
        return [("file", "The handoff's file must be a file inside this folder.", str(path))]
    text = read_text(p)
    if route == "routine" or p.name.lower().startswith("routine-"):
        return check_routine(text, bf)[0]
    kind = brief_kind(p, text)
    return (check_brief(kind, text, bf) if kind else lines_problems(text, bf))[0]


# --- commands ------------------------------------------------------------------------------------------------------

def opt(args, name):
    if name in args:
        i = args.index(name)
        if i + 1 < len(args):
            return args[i + 1]
        return ""
    return None


def load_day(path):
    p = safe_path(path)
    if not p:
        return None, "The day file must be a file inside this folder: {}".format(path)
    data, err = load_json(p)
    if err:
        return None, err
    if not isinstance(data, dict):
        return None, "{} should hold one day plan, written as {{...}}".format(path)
    return data, None


def main(argv):
    if argv and argv[0] == "version":
        print("Command Day scripts {}".format(VERSION))
        print("NEXT: Compare this with the version in SKILL.md; when they differ, set up Command Day on this computer again.")
        return 0
    if not argv or argv[0] not in ("plan", "writes", "text", "brief", "routine"):
        return usage("Say what to check: plan, writes, text, brief, routine or version.")
    cmd, args = argv[0], argv[1:]
    files = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--file", "--log"))]
    if len(files) != 1:
        return usage("Give exactly one file to check.")
    for name in ("--file", "--log"):
        if opt(args, name) == "":
            return usage("{} needs a file after it.".format(name))
    if cmd == "text":
        p = safe_path(files[0])
        if not p:
            return usage("The file must be a file inside this folder: {}".format(files[0]))
        fix, look = lines_problems(read_text(p), business_file(opt(args, "--file")))
        return report("Checked {}.".format(files[0]), fix, look,
                      "Fix each FIX line, then check again." if fix else "The text is clear. Show it to the member.")
    if cmd in ("brief", "routine"):
        p = safe_path(files[0])
        if not p:
            return usage("The file must be a file inside this folder: {}".format(files[0]))
        text, bf = read_text(p), business_file(opt(args, "--file"))
        if cmd == "routine":
            fix, look = check_routine(text, bf)
            return report("Checked the routine prompt {}.".format(files[0]), fix, look,
                          "Fix each FIX line, then check again." if fix else
                          "Show the member what it reads and what it never does, and ask whether they want it. Create it only after a second yes.")
        kind = brief_kind(p, text)
        if not kind:
            return usage("Name the brief agent-forge-<slug>.md or build-it-<slug>.md, or start it with '# Agent Forge brief' or '# Build It brief'.")
        fix, look = check_brief(kind, text, bf)
        say_phrase = "Make me an agent" if kind == "agent-forge" else "Build it"
        return report("Checked the {} brief {}.".format("Agent Forge" if kind == "agent-forge" else "Build It", files[0]), fix, look,
                      "Fix each FIX line, then check again." if fix else
                      "Show the member the brief. To hand it over, they say '{}' and give it {}.".format(say_phrase, files[0]))
    day, err = load_day(files[0])
    if err:
        return usage(err)
    log = load_log(opt(args, "--log"))
    if cmd == "plan":
        bf = business_file(opt(args, "--file"))
        fix, look = check_plan(day, bf, log)
        nxt = ("Fix each FIX line in the day file, then run: python3 day_check.py plan {}".format(files[0]) if fix else
               "Run: python3 day_check.py writes {}".format(files[0]))
        return report("Checked the plan for {}.".format(day.get("date") or "the day"), fix, look, nxt)
    fix, look = check_writes(day, log)
    n = len([w for w in day.get("writes") or [] if isinstance(w, dict)])
    nxt = ("Fix each FIX line, then run: python3 day_check.py writes {}".format(files[0]) if fix else
           "Show the member the {} proposed block{} as a numbered list and ask for their yes.".format(n, "" if n == 1 else "s") if n else
           "No calendar writes in this plan. Build the Today page.")
    return report("Checked {} calendar write{}.".format(n, "" if n == 1 else "s"), fix, look, nxt)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
