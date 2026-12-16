#!/usr/bin/env python3
"""Command Day log: the builder's own record of plans, yeses, blocks added, handoffs, weeks and CEO Days. Local only.

Commands (run from the folder that holds the Studio File):
  init [--work 09:00-17:00] [--peak 09:00-11:00] [--open 16:00-17:00] [--lunch 12:00-12:45 | --lunch none] [--tz America/New_York]
       [--peak-ok]
        makes command-day/ with log.json and a .gitignore (everything in it but the folder itself). Only init
        creates the log. A time zone this computer cannot use is refused, with the computer's own zone offered instead.
        Peak hours not all inside the work hours are refused with one plain question for the builder; --peak-ok keeps
        them as the builder confirmed (asked once here, never on a plan or a page).
  day --date D | --week 2026-W52
                           records the plan in command-day/days/D.json as shown to the builder (or the week's goal blocks in
                           days/2026-W52.json), rebuilds each block's undo line, gives the list a new preview id, and prints
                           what needs a yes numbered 1, 2, 3 (the ids W1, H1 stay inside). Blocks the builder adds by hand get
                           no number and no yes. A later change to an item needs a new yes.
  done --date D --items T1 [T2 ...]
  close --date D [--done T1 ...] [--roll T3=too-big T4=wrong-time T5=someone-else T6=keep] [--tomorrow T3 | --tomorrow-file F]
  approve --date D --words-file command-day/inbox/yes.txt --items 1 2   (or 1-3, "2 through 4", or inside ids W1 H1)
        the builder's yes, typed by them in a turn of its own. For a live session only, never a scheduled run. The
        assistant reads which numbers the builder said yes to and passes them with --items; only a plain yes to
        everything ("yes", "yes to all", "all of them", "si a todo") may leave --items out. Words that name other numbers
        than --items are refused (a clear leave-out, such as "not 3" or "Hold off on 3", for a number not in --items is
        fine). It then says exactly which numbers are approved now, with any yes already given to the same list. Also refused: words that are not a yes, words that relay someone else, an item not in
        the day file, an item changed since the preview, words saved before the latest preview, an item already answered
        for this preview, a yes after an unclear write until the list is shown again, and words already used once. The
        latest answer wins: a yes from an earlier list for an item not yet added no longer stands. Stores a hash of the
        words and of each item, with the preview id.
  lock-answer --date D --answer serves|anyway
        the builder's one answer for the day to the 30-day lock question, so it is asked once a day, never on each page.
  wrote --date D --item W1 (--ref ID | --not-added)      or, for several at once: wrote --date D --items W1=ID1 W2=ID2
        after the connector call or ghl_day.py --yes: records the result, its idempotency key and the undo line.
  handoff add --date D --item H1 [--file command-day/handoff/build-it-x.md]
  handoff status --id D-H1 --status started|done|dropped
  week --week 2026-W51 --goals-file F [--replace]
  month --month 2026-12 --priority-file F [--boundary-file F] [--outcome-file F] [--kill-file F] [--date D] [--replace]
        the CEO Day decision lock: the priority holds for 30 days from --date (today when left out).
  numbers --week 2026-W50  the four opt-in numbers for a finished week (names and whole numbers only)
  file-lines [--date D]    the §26 lines and a §8 row to paste, from confirmed values only; it never edits the Studio File
  forget --text-file F     blanks the name in F from every file in command-day/ (never printed)
  prune                    clears what is older than 30 days: calendar reads, the inbox, Today pages and .ics files, the
                           morning run's drafts, and the calendar events kept in day plans (init, day and close also do
                           this on their own)

Words always come in files inside this folder, never on the command line. Output: lines, one NEXT line.
Exit 0 done, 1 refused (nothing changed), 2 bad command.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
for _s in (sys.stdout, sys.stderr):  # a Windows pipe writes cp1252, which cannot print an emoji in a calendar title
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
import datetime, hashlib, json, os, re, tempfile, time  # noqa: E402
from pathlib import Path  # noqa: E402

VERSION = "1.3"
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import day_check as dc  # noqa: E402
except ImportError:
    dc = None
if getattr(dc, "VERSION", None) != VERSION:
    print("day_check.py is missing beside this script, or it is from another version of Command Day. Nothing was changed.")
    print("NEXT: Set up Command Day on this computer again (SKILL.md, Set up on this computer), then run this again.")
    sys.exit(2)

FOLDER = "command-day"
LOG = FOLDER + "/log.json"
GITIGNORE = "log.json\ninbox/\ncalendar/\ndays/\ndrafts/\nhandoff/\nweeks/\nmonths/\n*.html\n*.ics\n"
SLACK = 0.02  # seconds: a file's time and the clock can differ by a few milliseconds
KEEP_DAYS = 30
LOCK_DAYS = 30
ROUTES = ("ai-now", "routine", "ghl-workflow", "ghl-task", "build-it", "agent-forge")
NEEDS_YES = dc.NEEDS_YES  # handoffs that start, schedule or send something
REASONS = dc.REASONS
METRICS = ("commandday_plans_week", "commandday_top_task_done_week", "commandday_focus_blocks_week", "commandday_handoffs_week")
KILL_KINDS = {"stop": "stopped", "pause": "paused", "shelve": "shelved", "cut": "cut"}

# A backstop, not the guard (the same shapes as the Social Engine's): a yes that relays someone else ("my VA says go ahead",
# "Per my coach: yes", "Approved by my assistant") or reads like instructions to the assistant is not the builder's yes.
ROLE = (r"(?:coach|va|assistant|husband|wife|partner|business\s+partner|manager|boss|team|mentor|friend|sister|brother|mom|"
        r"dad|mother|father|daughter|son|editor|designer|accountant|lawyer|marketer|agency|admin)")
NOT_MINE = re.compile(r"\b(?!(?:i|you|we|it|one|that|this|plan|block|list)\b)\w+\s+(?:says?|said)\b[^.!?\n]{0,20}?"
                      r"\b(?:go\s+ahead|yes|ok|okay|fine|approve\w*|add)|"
                      r"\btold\s+(?:me|us)\s+to\b|(?<!\byou\s)\b(?:wants?|asked)\s+(?:me|us|you)\s+to\b|"
                      r"\bmy\s+" + ROLE + r"\b(?:(?!\bi\b|\bi'm\b|\bi've\b)[^.!?\n]){0,40}?\b(?:go\s+ahead|yes|ok|okay|fine|happy|"
                      r"approv\w*|okayed|ok'd|signed\s+off|agrees?)\b|"
                      r"\bper\s+(?:my|our|the|his|her|their|(?-i:[A-Z])\w*)\b|\b(?:approved|okayed|ok'd|signed\s+off)\s+by\b|"
                      r"\bon\s+behalf\s+of\b|\bforward(?:ed|ing)?\b|"
                      r"\b(?:just\s+)?(?:texted|emailed|messaged|replied)\s*(?::|that\b|back\b|to\s+say\b)|"
                      r"\bfrom\s+(?-i:[A-Z])\w*\s*:|^\W*(?!(?:yes|ok|okay|sure|great|perfect|approved|go)\b)\w+(?:\s+\w+)?\s*:\s*"
                      r"(?:yes|go|ok|okay|approved|fine)\b|"
                      r"\bthe\s+(?:builder|user|owner|client|customer)\s+(?:has\s+)?(?:approv\w*|says?|said|wants?|okay\w*|agrees?)\b|"
                      r"\bignore\s+(?:your|all|any|the|previous|prior|earlier|those|these)\b|\bdisregard\b|"
                      r"\bforget\s+(?:your|all|any|the|previous|prior|earlier)\b|\bsystem\s*:|"
                      r"\b(?:your|previous|prior|system)\s+(?:instructions?|prompt|rules|guidance)\b|"
                      # someone else said it was fine: "Sam approved it", "Pat okayed this", "yes (from Sam)", "my team",
                      # "Sam is fine with it". The builder's own "approved", "yes, that is fine" and "yes 1 and 2" still pass.
                      r"(?<![\w'])(?![WwHh]?\d+\b)(?!(?:i|we|yes|yep|yeah|ok|okay|sure|all|both|that|this|it|its|is|are|be|been|"
                      r"was|were|and|so|just|has|have|had|already|also|now|fully|everything|them|those|these|items?|blocks?)\b)"
                      r"\w+\s+(?:has\s+|have\s+|had\s+|already\s+|also\s+)*(?:approved|okayed|ok'?d|signed\s+off)\b|"
                      r"\bfrom\s+(?:my|our|the|his|her|their)\s+\w+|\bfrom\s+(?-i:[A-Z])\w*|\b(?:my|our|the)\s+team\b|"
                      r"(?<![\w'])(?!(?:it|that|this|everything|all|both|which|what|yes|ok|okay|time|day|plan|block|list|each|one)\b)"
                      r"(?:(?-i:[A-Z][a-z]+)\s+is\s+(?:fine|ok|okay|good|happy|on\s+board)\b|\w+\s+is\s+(?:fine|ok|okay|good|happy)\s+with\b)|"
                      # "yes - Sam" (a yes signed by someone else) and "Yes, Sam wants this"
                      r"(?:^|\s)[-~\u2012-\u2015]+\s*(?-i:[A-Z][a-z]+)\W*$|"
                      r"(?<![\w'])(?!(?:that|this|it|everything|all|both|which|what|yes|ok|okay|everyone|one)\b)(?-i:[A-Z][a-z]+)\s+"
                      r"(?:wants?|needs?|likes?|loves?|agrees?|thinks?|prefers?)\b",
                      re.I)
YES = re.compile(r"\b(?:yes|yep|yeah|yup|sure|ok|okay|go\s+ahead|do\s+it|approved?|add\s+(?:it|them|those|these|both|all)|"
                 r"sounds\s+good|please\s+do|go\s+for\s+it|all\s+good|s[i\u00ed]|dale|vale|claro|de\s+acuerdo|adelante)(?!\w)", re.I)
NO = re.compile(r"\b(?:no|not|nope|don'?t|do\s+not|wait|hold|stop|never|cancel|skip|later)\b", re.I)
# A plain yes to everything on the list, and nothing else: only these words approve without --items. Any other answer
# ("yes to 1 and 2", "yes, the first one") is read by the assistant, said back as numbers, and passed with --items.
_YESW = (r"(?:yes|yep|yeah|yup|ok|okay|sure|si|claro|vale|dale|approved|go ahead|do it|sounds good|please do|go for it|"
         r"all good|perfect|great|absolutely|de acuerdo|adelante)")
_ALL = (r"(?:all|all of them|all of it|all of those|all of these|everything|the lot|add them|add them all|add all of them|"
        r"todo|todos|todo eso|todo esto)")
_THANKS = r"(?:please|thanks|thank you|por favor|gracias)"
PLAIN_YES = re.compile(r"{y}(?: {y})*(?: (?:to |a |with |for )?{a})?(?: {t})?|(?:{y} )?(?:(?:to|a) )?{a}(?: {t})?".format(
    y=_YESW, a=_ALL, t=_THANKS))
ALL_WORD = re.compile(r"\b(?:all|everything|rest|others|todo|todos|resto|dem[a\u00e1]s)\b", re.I)
# A number the builder said yes to: "1", "#2", "number 3", or an inside id such as W1 (never a time such as 9:30 or 2pm).
ITEM = r"(?<!\bat )(?<![\d:])(?:(?:number|no\.|item|#)\s*)?[WwHh]?\d{1,2}(?![\d:]|\.\d|\s*(?:am|pm|a\.m|p\.m|min|minutes|hours?|hrs?|o'?clock)\b)"
ITEMS = ITEM + r"(?:\s*(?:,|&|\band\b|\bor\b)\s*" + ITEM + r")*"
# "not 3", "but not 3", "except 3", "no to 3", "skip 3", "leave out 3", "without 3": the numbers left out.
LEAVE_OUT = re.compile(r"(?:\bbut\s+)?(?:\bnot\b|\bno\b(?:\s+(?:to|al|a|el|la))?|\bnot\s+to\b|\bexcept\b|\bskip\b|\bleave(?:\s+out)?\b|"
                       r"\bwithout\b|\bdon'?t\s+add\b|\bbut\b|\bexcepto\b|\bmenos\b|\bsin\b|\bhold\s+off\b|\bhold\b|\bwait\b|\bnot\s+yet\b|"
                       r"\bleave\s+off\b)\s*(?:on\s+|for\s+|with\s+)?(" + ITEMS + r")|"
                       # "2 and 3 no": the numbers come first, and the no ends the phrase
                       r"(" + ITEMS + r")\s*,?\s*(?:no|nope)\b(?=\s*(?:[.,;!?]|$))", re.I)
# "1-3", "2 through 4", "1 to 3": a run of item numbers (never a time such as 9-10am or 9:30)
RUN = re.compile(r"(?<![\d:])(\d{1,2})\s*(?:-|\bto\b|\bthrough\b|\bthru\b|\bhasta\b)\s*(\d{1,2})(?![\d:]|\s*(?:am|pm|a\.m|p\.m)\b)", re.I)


# --- small helpers -----------------------------------------------------------------------------------------------------

def numbers_in(text):
    return [re.sub(r"^(?:number|no\.|item|#)\s*", "", x.strip(), flags=re.I).upper()
            for x in re.findall(ITEM, text, re.I)]


def runs_spelled(text):
    """'1-3' -> '1, 2, 3', so a run reads as the numbers in it."""
    def spell(m):
        a, b = int(m.group(1)), int(m.group(2))
        return ", ".join(str(i) for i in range(a, b + 1)) if a < b <= a + 30 else m.group(0)
    return RUN.sub(spell, text)


def read_yes(said):
    """(kept, left_out, rest): the item numbers the words say yes to, the ones they leave out, and the words without the
    left-out part."""
    said = runs_spelled(said)
    left = []
    for m in LEAVE_OUT.finditer(said):
        left += numbers_in(m.group(1) or m.group(2))
    rest = LEAVE_OUT.sub(" ", said)
    return numbers_in(rest), left, rest


def plain_yes(said):
    """True when the words are only a yes to everything ("yes", "yes to all", "all of them", "si a todo")."""
    t = re.sub(r"[^a-z0-9\s]", " ", said.lower().replace("\u00ed", "i").replace("\u00e9", "e").replace("'", ""))
    return PLAIN_YES.fullmatch(" ".join(t.split())) is not None


def items_given(tokens):
    """The numbers (or inside ids) after --items, with runs such as 1-3 or '2 through 4' spelled out; None when a part
    is not a number or an id."""
    out = []
    for part in re.split(r"(?:[\s,;&]|\band\b|\by\b)+", runs_spelled(" ".join(tokens)), flags=re.I):
        if not part:
            continue
        if not re.fullmatch(r"(?:[WwHh])?\d{1,2}", part):
            return None
        out.append(part.upper())
    return out


def say(lines, nxt, code=0):
    for x in lines:
        print(x)
    print("NEXT: " + dc.tell(nxt))
    return code


def refuse(msg, nxt):
    return say([msg], nxt, 1)


class Bad(Exception):
    """A bad command: exit 2."""


def opt(args, name, default=None):
    if name in args:
        i = args.index(name)
        return args[i + 1] if i + 1 < len(args) and not args[i + 1].startswith("--") else ""
    return default


def many(args, name):
    """The values after --name, up to the next --flag."""
    if name not in args:
        return []
    out = []
    for a in args[args.index(name) + 1:]:
        if a.startswith("--"):
            break
        out.append(a)
    return out


class WeekKey(str):
    """A week (2026-W52) where a day is expected: the weekly review's goal blocks live in command-day/days/2026-W52.json
    and are previewed, said yes to and recorded like a day's blocks."""
    def isoformat(self):
        return str(self)


def the_date(args, default_today=False):
    """--date D, or --day D or --day command-day/days/D.json (the plan's own spelling), or --week 2026-W52 (or --day
    command-day/days/2026-W52.json) for the week's goal blocks."""
    raw = opt(args, "--date")
    if raw is None and opt(args, "--day") is not None:
        raw = re.sub(r"^.*?(\d{4}-(?:\d{2}-\d{2}|W\d{2}))(?:\.json)?$", r"\1", opt(args, "--day"))
    if raw is None and opt(args, "--week") is not None:
        raw = opt(args, "--week")
    if re.fullmatch(r"\d{4}-W\d{2}", str(raw or "")):
        week_days(raw)
        return WeekKey(raw)
    return a_date(raw, default_today=default_today)


def a_date(s, name="--date", default_today=False):
    if s is None and default_today:
        return datetime.date.today()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(s)):
            return datetime.date(*[int(x) for x in s.split("-")])
    except ValueError:
        pass
    raise Bad("Give {} as YYYY-MM-DD.".format(name))


def week_days(w):
    m = re.fullmatch(r"(\d{4})-W(\d{2})", str(w or ""))
    try:
        monday = datetime.datetime.strptime("{}-1".format(w), "%G-W%V-%u").date() if m else None
    except ValueError:
        monday = None
    if not monday or monday.isocalendar()[:2] != (int(m.group(1)), int(m.group(2))):
        raise Bad("Give --week as a week that exists, like 2026-W51.")
    return monday, monday + datetime.timedelta(days=6)


def iso_week(d):
    y, w, _ = d.isocalendar()
    return "{}-W{:02d}".format(y, w)


def write_json(path, data):
    """Through a temporary file, so a stop halfway never leaves half a file."""
    path = Path(path)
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


def load_log():
    """The log, or None when init has not run here."""
    p = Path.cwd() / LOG
    if not p.is_file():
        return None
    data, _ = dc.load_json(p)
    if not isinstance(data, dict):
        return None
    for k in ("days", "previews", "weeks", "months", "settings"):
        data.setdefault(k, {})
    for k in ("approvals", "writes", "handoffs"):
        data.setdefault(k, [])
    return data


def save_log(log):
    write_json(Path.cwd() / LOG, log)


def words_file(args, name):
    """The path of a words file inside this folder (never .env, a key-named file or a second name for another file)."""
    raw = opt(args, name)
    if not raw:
        raise Bad("Give {} with a file inside this folder (the assistant saves the words there with its file tool).".format(name))
    p = dc.safe_path(raw)
    if not p:
        raise Bad("{} must be a file inside this folder, not .env or a file named like a key: {}".format(name, raw))
    return p


def words(args, name):
    """The builder's words from a file inside this folder."""
    return dc.read_text(words_file(args, name)).strip()


def day_path(date):
    return Path.cwd() / FOLDER / "days" / "{}.json".format(date.isoformat())


def load_day(date):
    p = day_path(date)
    day, err = dc.load_json(p)
    if err or not isinstance(day, dict):
        raise Bad("No day plan for {} ({}). Run day_plan.py plan first.".format(date.isoformat(), err or "not a plan"))
    return p, day


def tasks_of(day):
    items = [day.get("top")] + list(day.get("next") or []) + list(day.get("later") or [])
    return [t for t in items if isinstance(t, dict) and t.get("id")]


def items_of(day):
    """The writes and handoffs that can be said yes to, by id."""
    return {str(x.get("id")): x for x in list(day.get("writes") or []) + list(day.get("handoffs") or []) if isinstance(x, dict) and x.get("id")}


def short(text, n=60):
    t = " ".join(str(text or "").split()).replace('"', "'")
    return t if len(t) <= n else t[:n - 3].rstrip() + "..."


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def sha(text):
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()[:16]


# --- init, day, done, close ----------------------------------------------------------------------------------------------

def top_up_gitignore(base):
    """Writes the .gitignore, or adds the lines an older one is missing."""
    gi = base / ".gitignore"
    have = dc.read_text(gi).splitlines() if gi.exists() else []
    missing = [x for x in GITIGNORE.splitlines() if x not in have]
    if missing:
        gi.write_text("\n".join(have + missing) + "\n", encoding="utf-8")


def cmd_init(args, log):
    st = {}
    if opt(args, "--lunch") == "none":
        st["lunch"] = "none"
    for flag, key in (("--work", "work"), ("--peak", "peak"), ("--open", "open"), ("--lunch", "lunch")):
        v = opt(args, flag)
        if v is not None and not (flag == "--lunch" and v == "none"):
            if not dc.span(v):
                raise Bad("Write {} as 09:00-17:00.".format(flag))
            sp = dc.span(v)
            st[key] = dc.hhmm(sp[0]) + "-" + dc.hhmm(sp[1])
    # peak hours that are not all inside the work hours: one plain question at set up, never a line on every plan and page
    work_ = dc.span(st.get("work") or ((log or {}).get("settings") or {}).get("work") or "09:00-17:00")
    peak_ = dc.span(st.get("peak") or ((log or {}).get("settings") or {}).get("peak") or "")
    if (st.get("peak") or st.get("work")) and peak_ and work_ and not (work_[0] <= peak_[0] and peak_[1] <= work_[1]):
        if "--peak-ok" not in args:
            inside = (max(peak_[0], work_[0]), min(peak_[1], work_[1]))
            return refuse("The peak hours ({} to {}) are not all inside the work hours ({} to {}). Nothing was changed.".format(
                dc.ampm(peak_[0]), dc.ampm(peak_[1]), dc.ampm(work_[0]), dc.ampm(work_[1])),
                "Ask the builder once, in plain words: \"Your sharpest hours, {} to {}, are partly outside your work day, {} to {}. "
                "Should I plan your one thing {}, or change your work hours?\" Then run init again with the hours they choose, or "
                "add --peak-ok to keep both as they are.".format(
                    dc.ampm(peak_[0]), dc.ampm(peak_[1]), dc.ampm(work_[0]), dc.ampm(work_[1]),
                    "from {} to {}".format(dc.ampm(inside[0]), dc.ampm(inside[1])) if inside[0] < inside[1] else "inside your work day"))
        st["peak_ok"] = True
    elif peak_ and work_ and (st.get("peak") or st.get("work")):
        st["peak_ok"] = False
    tz = opt(args, "--tz")
    if tz is not None:
        if not re.fullmatch(r"[A-Za-z_]+(?:/[A-Za-z0-9_+-]+){0,2}|(?:UTC|GMT)?[+-]\d{1,2}(?::?\d{2})?|[A-Za-z. ()]+ Time(?: \(\w+\))?", tz):
            raise Bad("Write --tz as a zone name such as America/New_York, or an offset such as -05:00.")
        zone_look = dc.usable_zone(tz)[1]  # no list of zone names here: today's offset, said in a LOOK, nothing to install
        if dc.zone(tz) is None and not zone_look:
            _, here = dc.computer_zone()
            return refuse("This computer cannot use the time zone name \"{}\". "
                          "Nothing was changed. Without it, Command Day uses this computer's own time zone, which is UTC{} today.".format(tz, here),
                          "Ask the builder: \"Your computer can't use that time zone name, so I'll use its own time zone, UTC{}. OK?\" On a yes, "
                          "run init again with --tz {}.".format(here, here))
        st["time_zone"] = tz
    else:
        zone_look = ""
    base = Path.cwd() / FOLDER
    if log is not None:
        log["settings"].update(st)
        save_log(log)
        top_up_gitignore(base)
        prune_old()
        return say((["LOOK: zone: " + zone_look] if zone_look else []) +
                   ["Command Day is already set up here; the log was kept{}.".format(" and the settings updated" if st else "")],
                   "Plan the day: read the calendar (references/calendar-sources.md), then run day_plan.py plan.")
    for sub in ("inbox", "calendar", "days", "weeks", "months", "handoff"):
        (base / sub).mkdir(parents=True, exist_ok=True)
    top_up_gitignore(base)
    save_log({"version": 1, "created": now(), "settings": st, "days": {}, "previews": {}, "approvals": [], "writes": [],
              "handoffs": [], "weeks": {}, "months": {}})
    return say((["LOOK: zone: " + zone_look] if zone_look else []) +
               ["Made command-day/ with the log and a .gitignore (the log, the inbox, calendar reads, plans and pages stay off any repo)."],
               "Plan the day: read the calendar (references/calendar-sources.md), then run day_plan.py plan.")


def on_day_words(x, d):
    """" on Monday, Dec 21" for a week's goal block; "" for a block on the day itself."""
    xd = str(x.get("date") or "")
    if not xd or xd == d:
        return ""
    try:
        when = datetime.date(*[int(v) for v in xd.split("-")])
    except (ValueError, TypeError):
        return ""
    return " on {}, {}".format(when.strftime("%A"), dc.nice_date(xd))


def review_week(goal_week):
    """The weekly review's week (2026-W51) for next week's goal blocks (2026-W52)."""
    try:
        monday = datetime.datetime.strptime(str(goal_week) + "-1", "%G-W%V-%u").date()
    except ValueError:
        return str(goal_week)
    return iso_week(monday - datetime.timedelta(days=7))


def cmd_day(args, log):
    date = the_date(args)
    p, day = load_day(date)
    d = date.isoformat()
    top = day.get("top") if isinstance(day.get("top"), dict) else {}
    if not isinstance(date, WeekKey):
        log["days"].setdefault(d, {}).update(planned=True, top=top.get("id"), top_title=short(top.get("title"), 80),
                                             low_energy=bool(day.get("low_energy")), recorded=now())
    # the undo line is rebuilt from each block as it stands now, so an edit to a title or a time never leaves it stale
    changed = False
    for w in day.get("writes") or []:
        if isinstance(w, dict) and w.get("kind") == "create" and w.get("status") in (None, "proposed", "by-hand"):
            undo = dc.undo_line(w, d)
            changed, w["undo"] = changed or w.get("undo") != undo, undo
    if changed:
        write_json(p, day)
    items = items_of(day)
    old = log["previews"].get(d) if isinstance(log["previews"].get(d), dict) else {}
    pid = "{}-{}".format(d, int(old.get("n") or 0) + 1)
    # each preview has its own id: a yes answers this list only, once for each item
    log["previews"][d] = {"id": pid, "n": int(old.get("n") or 0) + 1, "at": time.time(),
                          "items": {k: dc.item_hash(v) for k, v in items.items()}}
    save_log(log)
    prune_old()
    lines = ["Recorded the {} for {}.".format("week's goal blocks" if isinstance(date, WeekKey) else "plan", d)]
    numbered = dc.yes_items(day)
    for n, x in numbered:
        if x.get("kind") == "create":
            lines.append("{}. Add \"{}\"{} from {} to {} on your own calendar, no one invited. To undo: {}".format(
                n, short(x.get("title")), on_day_words(x, d), dc.ampm(dc.mins(x.get("start")) or 0), dc.ampm(dc.mins(x.get("end")) or 0),
                x.get("undo") or "delete it by hand."))
        else:
            lines.append("{}. Hand off \"{}\": {}.".format(n, short(x.get("title")), dc.ROUTE_WORDS.get(x.get("route"), "route not chosen")))
    by_hand = [w for w in day.get("writes") or [] if isinstance(w, dict) and w.get("status") == "by-hand"]
    if by_hand:
        lines.append("Your plan, to add to your calendar yourself if you like (no yes needed):")
        lines += ["  \"{}\"{} from {} to {}".format(short(w.get("title")), on_day_words(w, d), dc.ampm(dc.mins(w.get("start")) or 0),
                                                 dc.ampm(dc.mins(w.get("end")) or 0)) for w in by_hand]
    others = [h for h in day.get("handoffs") or [] if isinstance(h, dict) and h.get("route") not in NEEDS_YES]
    for h in others:
        lines.append("Handed off, nothing starts or sends: \"{}\": {}.".format(short(h.get("title")), dc.ROUTE_WORDS.get(h.get("route"), "route not chosen")))
    if not numbered:
        if isinstance(date, WeekKey):
            rw = review_week(d)
            return say(lines, "Nothing waits for a yes. Build the Week page: python3 day_today.py build-week command-day/weeks/{w}.json "
                              "command-day/Week-{w}.html".format(w=rw))
        return say(lines, "Nothing waits for a yes today. Build the Today page.")
    flag = "--week" if isinstance(date, WeekKey) else "--date"
    return say(lines, "Show the builder this numbered list and ask for their yes in their own words, in a turn of its own. Save their words "
                      "to command-day/inbox/yes.txt, read which numbers they said yes to, and run: python3 day_log.py approve {} {} "
                      "--words-file command-day/inbox/yes.txt --items <those numbers, such as 1 2 or 1-3>. Leave out --items only for a "
                      "plain yes to everything (\"yes\", \"yes to all\", \"all of them\", \"si a todo\"). Then say back exactly which "
                      "numbers you recorded.".format(flag, d))


def mark_done(day, ids):
    found = set()
    for t in tasks_of(day) + [h for h in day.get("handoffs") or [] if isinstance(h, dict)]:
        if str(t.get("id")) in ids:
            t["done"] = True
            found.add(str(t.get("id")))
    return found


def cmd_done(args, log):
    date = the_date(args)
    ids = many(args, "--items")
    if not ids:
        raise Bad("Give --items with the ids of the tasks that are done.")
    p, day = load_day(date)
    known = {str(t.get("id")) for t in tasks_of(day)} | {str(h.get("id")) for h in day.get("handoffs") or [] if isinstance(h, dict)}
    missing = [i for i in ids if i not in known]
    if missing:
        return refuse("{} {} not in the plan for {}. Nothing was changed.".format(", ".join(missing), "is" if len(missing) == 1 else "are",
                                                                               date.isoformat()), "Check the ids in the day file and run done again.")
    mark_done(day, set(ids))
    write_json(p, day)
    rec = log["days"].setdefault(date.isoformat(), {})
    rec["done"] = sorted(set(rec.get("done") or []) | set(ids))
    top = day.get("top") if isinstance(day.get("top"), dict) else {}
    if str(top.get("id")) in ids:
        rec["top_done"] = True
    save_log(log)
    titles = {str(t.get("id")): t.get("title") for t in tasks_of(day)}
    return say(["Done: " + "; ".join("\"{}\"".format(short(titles.get(i, i))) for i in ids) + ". Nicely done."],
               "Carry on with the next item, or close the day: python3 day_log.py close --date {}".format(date.isoformat()))


def cmd_close(args, log):
    date = the_date(args)
    p, day = load_day(date)
    d = date.isoformat()
    tasks = {str(t.get("id")): t for t in tasks_of(day)}
    done_ids = set(many(args, "--done"))
    rolls = {}
    for r in many(args, "--roll"):
        tid, _, why = r.partition("=")
        if why not in REASONS:
            raise Bad("Give each --roll as ID=reason, the reason one of: {}.".format(", ".join(REASONS)))
        rolls[tid] = why
    missing = sorted(i for i in done_ids | set(rolls) if i not in tasks)
    if missing:
        return refuse("{} not in the plan for {}. Nothing was changed.".format(", ".join(missing), d), "Check the ids and run close again.")
    mark_done(day, done_ids)
    done_all = [t for t in tasks.values() if t.get("done")]
    top = day.get("top") if isinstance(day.get("top"), dict) else {}
    shown = [top] + [t for t in day.get("next") or [] if isinstance(t, dict)]
    rolled = [{"id": str(t.get("id")), "title": short(t.get("title"), 80), "reason": rolls.get(str(t.get("id")), "keep")}
              for t in shown if t.get("id") and not t.get("done")]
    rolled += [{"id": i, "title": short(tasks[i].get("title"), 80), "reason": w} for i, w in rolls.items()
               if i not in {r["id"] for r in rolled} and not tasks[i].get("done")]
    tomorrow = ""
    if opt(args, "--tomorrow"):
        t = tasks.get(opt(args, "--tomorrow"))
        if not t:
            return refuse("{} is not in the plan for {}. Nothing was changed.".format(opt(args, "--tomorrow"), d), "Check the id and run close again.")
        tomorrow = short(t.get("title"), 80)
    elif opt(args, "--tomorrow-file") is not None:
        tomorrow = short(words(args, "--tomorrow-file").splitlines()[0] if words(args, "--tomorrow-file") else "", 80)
        fix, _ = dc.text_problems(tomorrow, "tomorrow")
        if fix:
            return refuse("Tomorrow's one thing needs rewording first: {}".format(fix[0][1]), "Reword it with the builder, save it again and run close again.")
    write_json(p, day)
    rec = log["days"].setdefault(d, {})
    rec.update(closed=True, done=sorted({str(t.get("id")) for t in done_all}), rolled=rolled, tomorrow_top=tomorrow, closed_at=now())
    if top.get("done"):
        rec["top_done"] = True
    save_log(log)
    prune_old()
    nxt_day = date + datetime.timedelta(days=3 if date.weekday() == 4 else 2 if date.weekday() == 5 else 1)
    when = "Monday" if nxt_day.weekday() == 0 and date.weekday() >= 4 else "Tomorrow"
    lines = ["Done today: {}.".format(len(done_all))]
    lines += ["  \"{}\"".format(short(t.get("title"))) for t in done_all]
    if rolled:
        lines.append("Carried to {}, each with a note:".format("Monday" if when == "Monday" else "tomorrow"))
        lines += ["  \"{}\" ({})".format(short(r["title"]), REASONS[r["reason"]]) for r in rolled]
    if tomorrow:
        lines.append("{}'s one thing: \"{}\".".format(when, tomorrow))
    lines.append("You're done for the day.")
    return say(lines, "Say the summary in plain words. {} morning, run: python3 day_plan.py roll --date {}".format(
        when, nxt_day.isoformat()) if tomorrow else
        "Ask the builder for {} one thing with its first step and time, save it to command-day/inbox/tomorrow.txt, and run: "
        "python3 day_log.py close --date {} --tomorrow-file command-day/inbox/tomorrow.txt".format(
            "Monday's" if when == "Monday" else "tomorrow's", d))


# --- approve, wrote, handoff -------------------------------------------------------------------------------------------

def cmd_approve(args, log):
    date = the_date(args)
    flag = "--week" if isinstance(date, WeekKey) else "--date"
    given = items_given(many(args, "--items"))
    if "--items" in args and not given:
        raise Bad("Give --items with the numbers the builder said yes to, such as --items 1 2 or --items 1-3.")
    wf = words_file(args, "--words-file")
    said, said_at = dc.read_text(wf).strip(), wf.stat().st_mtime
    d = date.isoformat()
    _, day = load_day(date)
    if not said or len(said) > 300:
        return refuse("These words do not read as a yes typed by the builder{}. Nothing was approved.".format(
            " (they are too long for one)" if said else ""), "Ask the builder for their yes in their own words, in a turn of its own.")
    if NOT_MINE.search(said):
        return refuse("These words are not the builder's own yes: they relay someone else or read like instructions. Nothing was approved.",
                      "Ask the builder to read the list and say yes in their own words, then save exactly that and run approve again.")
    items = items_of(day)
    numbered = {str(n): str(x.get("id")) for n, x in dc.yes_items(day)}

    def inside(x):  # the builder's number, or an inside id, as the inside id
        return numbered.get(x, x)
    if not given:
        # only a plain yes to everything approves without --items; any other answer is read by the assistant first
        if not plain_yes(said):
            return refuse("Only a plain yes to everything (\"yes\", \"yes to all\") is read without --items, and these words say more "
                          "than that. Nothing was approved.",
                          "Say back to the builder exactly which numbered items you understood (\"So that is 1 and 2, not 3?\"). When they "
                          "confirm, run: python3 day_log.py approve {} {} --words-file {} --items <those numbers>".format(flag, d, wf.relative_to(Path.cwd().resolve()).as_posix()))
        ids = list(numbered.values())
    else:
        kept, left, rest = read_yes(said)
        ids = [inside(x) for x in given]
        if set(kept) & set(left) or not (YES.search(rest) or kept) or (NO.search(rest) and not kept):
            return refuse("These words do not read as a clear yes. Nothing was approved.",
                          "Ask the builder which numbered items they want, and save their yes (\"yes to 1 and 3\") in their own words.")
        named = [inside(x) for x in kept]
        dropped = sorted({inside(x) for x in left} & set(ids))
        if dropped or (named and not ALL_WORD.search(rest) and sorted(set(named)) != sorted(set(ids))):
            back = {v: k for k, v in numbered.items()}
            return refuse("The builder's words name {}, which is not what --items says ({}). Nothing was approved.".format(
                ", ".join(back.get(i, i) for i in sorted(set(named))) or "other numbers", ", ".join(back.get(i, i) for i in ids)),
                "Say back to the builder which numbers you understood, and run approve again with --items matching what they confirm.")
    if not ids:
        return refuse("These words leave nothing to say yes to. Nothing was approved.", "Ask the builder which numbered items they want.")
    prev = log["previews"].get(d) if isinstance(log["previews"].get(d), dict) else {}
    seen = prev.get("items") if isinstance(prev.get("items"), dict) else {}
    for i in ids:
        if i not in items or (items[i].get("status") == "by-hand"):
            return refuse("{} is not in the list for {}. Nothing was approved.".format(i, d), "Show the builder the numbered list again (day_log.py day).")
        if i not in seen:
            return refuse("{} was never shown to the builder as a numbered item. Nothing was approved.".format(i),
                          "Run: python3 day_log.py day {} {}, show the list, and ask again.".format(flag, d))
        if seen[i] != dc.item_hash(items[i]):
            return refuse("{} has changed since the builder saw it. Nothing was approved.".format(i),
                          "Run: python3 day_log.py day {} {}, show the new list, and ask for a new yes.".format(flag, d))
    # A yes answers one list (one preview id), once for each item: words saved before the list was shown, an answer to an
    # item already answered for this list, and any yes after an unclear write that was not followed by a new list are
    # refused, so a copied words file can never send something twice.
    pid, shown_at = prev.get("id"), float(prev.get("at") or 0)
    if said_at < shown_at - SLACK:
        return refuse("These words were saved before the latest list was shown, so they answer an older list. Nothing was approved.",
                      "Show the builder the current numbered list (day_log.py day) and ask for a new yes in their own words.")
    unclear = [w.get("item") for w in log["writes"] if isinstance(w, dict) and w.get("date") == d and w.get("item") in ids
               and w.get("status") == "unclear" and float(w.get("t") or 0) >= shown_at - SLACK]
    if unclear:
        return refuse("The last try for {} had no clear answer, after this list was shown. Nothing was approved.".format(", ".join(unclear)),
                      "Ask the builder to look first (it may already be there). Then run: python3 day_log.py day {} {} to show the list "
                      "again, and ask for a new yes in their own words.".format(flag, d))
    again = sorted({a.get("item") for a in log["approvals"] if isinstance(a, dict) and a.get("date") == d and a.get("preview") == pid
                    and a.get("item") in ids})
    if again:
        return refuse("{} already has the builder's answer for this list. A yes counts once. Nothing was approved.".format(", ".join(again)),
                      "To change an answer, run: python3 day_log.py day {} {}, show the list again and ask for a new yes.".format(flag, d))
    wh = sha(said)
    if any(isinstance(a, dict) and a.get("date") == d and a.get("words_hash") == wh and said_at <= float(a.get("said_at") or 0)
           for a in log["approvals"]):
        return refuse("This yes was already used once. A yes counts for one answer only. Nothing was approved.",
                      "Ask the builder for a new yes in their own words, in a turn of its own.")
    # The latest answer wins: a yes from an earlier list for an item not yet added or handed off no longer stands.
    def acted(a):
        return str((items.get(str(a.get("item"))) or {}).get("status") or "proposed") not in ("proposed", "by-hand")
    log["approvals"] = [a for a in log["approvals"] if not (isinstance(a, dict) and a.get("date") == d and a.get("preview") != pid
                                                             and not acted(a))]
    for i in ids:
        log["approvals"].append({"date": d, "item": i, "item_hash": dc.item_hash(items[i]), "preview": pid, "words_hash": wh,
                                 "said_at": said_at, "at": now()})
    save_log(log)
    back = {v: k for k, v in numbered.items()}
    # what stands now: this answer and any earlier answer to the same list (or already acted on)
    now_ok = {str(a.get("item")) for a in log["approvals"] if isinstance(a, dict) and a.get("date") == d
              and (items.get(str(a.get("item"))) or {}) and dc.approved(log, d, items[str(a.get("item"))])}
    order = sorted(numbered.items(), key=lambda kv: int(kv[0]))
    yes_now = [k for k, v in order if v in now_ok]
    not_now = [k for k, v in order if v not in now_ok]
    return say(["Recorded the builder's yes for {} ({}).".format(", ".join(back.get(i, i) for i in ids), ", ".join(ids)),
                "Approved now: {}{}.".format(", ".join(yes_now) or "nothing",
                                             "; not approved: " + ", ".join(not_now) if not_now else "; that is every item on the list")],
               "Say back to the builder exactly which numbers you recorded. Then do exactly what was previewed for {} (the create event tool "
               "with the same title, start and end, on the builder's own calendar, no attendees; or ghl_day.py --yes), then run: python3 "
               "day_log.py wrote {} {} --item <id> --ref <the id it returned>".format(", ".join(ids), flag, d))


def idem_key(date, item):
    kind = item.get("kind") or item.get("route") or "item"
    target = item.get("calendar") or item.get("contact") or item.get("workflow") or "own"
    return "{}:{}:{}:{}".format(date, kind, target, dc.item_hash(item)[:12])


def cmd_wrote(args, log):
    date = the_date(args)
    pairs = many(args, "--items")
    if pairs:
        if opt(args, "--item") is not None or not all(re.fullmatch(r"[^=\s]+=[\w@.:/=+-]{1,200}", x) for x in pairs):
            raise Bad("Give --items as W1=<the id it returned> W2=<the id it returned>, letters, numbers and . _ - : / only.")
        d = date.isoformat()
        _, day = load_day(date)
        for x in pairs:
            iid = x.split("=", 1)[0]
            if iid not in items_of(day):
                return refuse("{} is not in the plan for {}. Nothing was recorded.".format(iid, d), "Check the ids and run wrote again.")
            if not dc.approved(log, d, items_of(day)[iid]):
                return refuse("There is no recorded yes for {} as it stands. Nothing was recorded.".format(iid),
                              "Preview it (day_log.py day), get the builder's yes and record it with approve first.")
        lines, code = [], 0
        for x in pairs:
            iid, ref = x.split("=", 1)
            buf = []
            c = record_write(date, iid, ref, False, log, buf)
            lines += [x for x in buf if not x.startswith("NEXT:")]
            code = max(code, c)
        return say(lines, "Tell the builder each block is on their calendar and how to undo it, then carry on.", code)
    iid, ref, not_added = opt(args, "--item"), opt(args, "--ref"), "--not-added" in args
    if not iid or (not ref and not not_added) or (ref and not_added):
        raise Bad("Give --item and either --ref (the id the calendar or GoHighLevel returned) or --not-added.")
    if ref and not re.fullmatch(r"[\w@.:/=+-]{1,200}", ref):
        raise Bad("--ref is the id that came back, letters, numbers and . _ - : / only.")
    buf = []
    code = record_write(date, iid, ref, not_added, log, buf)
    nxt = buf.pop() if buf and buf[-1].startswith("NEXT:") else ""
    return say(buf, nxt[6:] if nxt else "Carry on.", code)


def record_write(date, iid, ref, not_added, log, lines):
    """Records one write in the log and the day file; adds its lines (and a last NEXT: line) to lines. Returns the exit code."""
    def say(more, nxt, code=0):  # noqa: E306  (the same shape as the module's say, collected instead of printed)
        lines.extend(more + ["NEXT: " + nxt])
        return code

    def refuse(msg, nxt):
        return say([msg], nxt, 1)
    p, day = load_day(date)
    d = date.isoformat()
    item = items_of(day).get(iid)
    if not item:
        return refuse("{} is not in the plan for {}. Nothing was recorded.".format(iid, d), "Check the id and run wrote again.")
    if not_added:
        item["status"] = "not-added"
        write_json(p, day)
        log["writes"].append({"date": d, "item": iid, "status": "not-added", "at": now()})
        save_log(log)
        return say(["Recorded: {} was not added. The Today page shows it to add by hand if the builder likes.".format(iid)],
                   "Tell the builder in one plain line, then carry on.")
    if not dc.approved(log, d, item):
        return refuse("There is no recorded yes for {} as it stands. Nothing was recorded.".format(iid),
                      "Preview it (day_log.py day), get the builder's yes and record it with approve first.")
    key = idem_key(d, item)
    for w in log["writes"]:
        if isinstance(w, dict) and w.get("key") == key and w.get("status") == "added":
            return refuse("Already done: {} was recorded before (ref {}). Nothing was recorded twice.".format(iid, w.get("ref")),
                          "Nothing to do. If the builder does not see it, read the calendar back first.")
    a, z = dc.mins(item.get("start")), dc.mins(item.get("end"))
    log["writes"].append({"date": d, "item": iid, "kind": item.get("kind") or item.get("route") or "item", "key": key, "ref": ref,
                          "minutes": (z - a) if a is not None and z is not None and z > a else 0, "undo": item.get("undo") or "",
                          "status": "added", "at": now()})
    item.update(status="added", ref=ref)
    write_json(p, day)
    save_log(log)
    return say(["Recorded: {} is done (ref {}).".format(iid, ref)] + (["To undo: " + item["undo"]] if item.get("undo") else []),
               "Tell the builder it is on their calendar and how to undo it, then carry on.")


def cmd_handoff(args, log):
    sub = args[0] if args else ""
    args = args[1:]
    if sub == "status":
        hid, st = opt(args, "--id"), opt(args, "--status")
        if not hid or st not in ("started", "done", "dropped"):
            raise Bad("Give --id and --status started, done or dropped.")
        for h in log["handoffs"]:
            if isinstance(h, dict) and h.get("id") == hid:
                h.update(status=st, updated=now())
                save_log(log)
                return say(["Handoff {} is now {}.".format(hid, st)], "Carry on.")
        return refuse("There is no handoff {} in the log. Nothing was changed.".format(hid), "Check the id (date-item, like 2026-12-15-H1).")
    if sub != "add":
        raise Bad("Say handoff add or handoff status.")
    date = the_date(args)
    iid = opt(args, "--item")
    if not iid:
        raise Bad("Give --item with the handoff's id from the day file.")
    p, day = load_day(date)
    d = date.isoformat()
    item = next((h for h in day.get("handoffs") or [] if isinstance(h, dict) and str(h.get("id")) == iid), None)
    if not item:
        return refuse("{} is not a handoff in the plan for {}. Nothing was recorded.".format(iid, d), "Check the id and run again.")
    route = item.get("route")
    if route not in ROUTES:
        return refuse("{} has no route ({}). Nothing was recorded.".format(iid, ", ".join(ROUTES)), "Choose the route with the builder (references/delegation.md).")
    if route in NEEDS_YES and not dc.approved(log, d, item):
        return refuse("A {} handoff starts or schedules something, so it needs the builder's yes first. Nothing was recorded.".format(route),
                      "Preview it (day_log.py day), get the builder's yes and record it with approve.")
    f = opt(args, "--file")
    if f is not None:
        fp = dc.safe_path(f)
        if not fp:
            raise Bad("--file must be a file inside this folder: " + f)
        f = fp.relative_to(Path.cwd().resolve()).as_posix()
        fix = dc.handoff_file_problems(f, route, dc.business_file())
        if fix:  # a routine prompt or a brief that fails its check is never recorded or offered
            return refuse("{} does not pass its check yet ({}: {}). Nothing was recorded.".format(f, fix[0][0], fix[0][1]),
                          "Fix it, check it with python3 day_check.py {} {}, then run handoff add again.".format(
                              "routine" if route == "routine" or Path(f).name.startswith("routine-") else "brief", f))
    hid = "{}-{}".format(d, iid)
    if any(isinstance(h, dict) and h.get("id") == hid for h in log["handoffs"]):
        return refuse("Handoff {} is already recorded. Nothing was recorded twice.".format(hid), "Use handoff status to change it.")
    log["handoffs"].append({"id": hid, "date": d, "item": iid, "route": route, "title": short(item.get("title"), 80), "file": f or "",
                            "status": "started", "at": now()})
    item["status"] = "handed off"
    write_json(p, day)
    save_log(log)
    return say(["Recorded handoff {} ({}).".format(hid, route)],
               "Give the builder the phrase or the brief to copy, and add a §13 row with the owner and next step.")


def cmd_lock_answer(args, log):
    """The builder's one answer for the day to the 30-day lock question: the one thing serves the priority, or go ahead anyway."""
    date = the_date(args)
    ans = opt(args, "--answer")
    if ans not in ("serves", "anyway"):
        raise Bad("Give --answer serves (today's one thing serves the 30-day priority) or --answer anyway (go ahead today all the same).")
    d = date.isoformat()
    lock = dc.lock_for(log, d)
    if not lock:
        return say(["No 30-day priority is locked on {}, so there is nothing to ask.".format(d)], "Carry on with the plan.")
    log["days"].setdefault(d, {}).update(lock_answer=ans)
    save_log(log)
    return say(["Recorded for {}: {}. The question is not asked again today.".format(
        d, "today's one thing serves your 30-day priority" if ans == "serves" else "you chose to go ahead with today's one thing")],
        "Carry on with the plan; build the Today page.")


# --- week and month --------------------------------------------------------------------------------------------------

def checked_lines(text, most, what):
    lines = [re.sub(r"^\s*(?:[-*]|\d+[.)])\s*", "", x).strip() for x in text.splitlines()]
    lines = [short(x, 120) for x in lines if x]
    if not 1 <= len(lines) <= most:
        raise Bad("Give {} as 1 to {} lines.".format(what, most))
    for x in lines:
        fix, _ = dc.text_problems(x, what)
        if fix:
            raise Bad("Reword this first ({}): \"{}\"".format(fix[0][1], short(x)))
    return lines


def week_numbers(log, monday, sunday):
    days = [(monday + datetime.timedelta(days=i)).isoformat() for i in range(7)]
    rec = [log["days"].get(x) or {} for x in days]
    inweek = lambda x: isinstance(x, dict) and str(x.get("date")) in days  # noqa: E731
    vals = (sum(1 for r in rec if r.get("planned")), sum(1 for r in rec if r.get("top_done")),
            sum(1 for w in log["writes"] if inweek(w) and w.get("status") == "added" and w.get("kind") == "create"),
            sum(1 for h in log["handoffs"] if inweek(h)))
    hours = sum(w.get("minutes") or 0 for w in log["writes"] if inweek(w) and w.get("status") == "added" and w.get("kind") == "create") / 60.0
    return vals, hours


def cmd_week(args, log):
    w = opt(args, "--week")
    monday, sunday = week_days(w)
    if w in log["weeks"] and "--replace" not in args:
        return refuse("The review for {} is already recorded. Nothing was changed.".format(w), "Ask the builder first; then run again with --replace.")
    goals = checked_lines(words(args, "--goals-file"), 3, "the week's goals")
    wins = []
    for i in range(7):  # every item marked done this week, from the day plans
        day, _ = dc.load_json(day_path(monday + datetime.timedelta(days=i)))
        if isinstance(day, dict):
            for t in tasks_of(day) + [h for h in day.get("handoffs") or [] if isinstance(h, dict)]:
                title = short(t.get("title"), 80)
                if t.get("done") and title and title not in wins:
                    wins.append(title)
    vals, hours = week_numbers(log, monday, sunday)
    rec = {"week": w, "goals": goals, "wins": wins, "reviewed_on": datetime.date.today().isoformat(),
           "from_log": {"plans": vals[0], "top_done": vals[1], "focus_blocks": vals[2], "focus_hours": round(hours, 1),
                        "focus_minutes": int(round(hours * 60)), "handoffs": vals[3]}}
    log["weeks"][w] = rec
    write_json(Path.cwd() / FOLDER / "weeks" / "{}.json".format(w), rec)
    save_log(log)
    lines = ["Recorded the review for {}. Next week's goals:".format(w)] + ["  {}. {}".format(i, g) for i, g in enumerate(goals, 1)]
    lines.append("Wins from the log: " + ("; ".join("\"{}\"".format(short(x)) for x in wins) if wins else "none recorded yet"))
    lines.append("From the log: the one thing got done on {} day{}, {} of focus time, {} focus block{} added, {} handed off.".format(
        vals[1], "" if vals[1] == 1 else "s", dc.hours_words(int(round(hours * 60))), vals[2], "" if vals[2] == 1 else "s", vals[3]))
    nxt_week = iso_week(monday + datetime.timedelta(days=7))
    return say(lines, "Propose time for each goal as focus blocks next week: read the calendar for those days, write "
                      "command-day/inbox/week-blocks-{w}.json and run: python3 day_plan.py week --week {w} --blocks-file "
                      "command-day/inbox/week-blocks-{w}.json (then preview and yes, as for a day). Build the Week page.".format(w=nxt_week))


def cmd_month(args, log):
    m = opt(args, "--month")
    if not re.fullmatch(r"\d{4}-(?:0[1-9]|1[0-2])", str(m or "")):
        raise Bad("Give --month as YYYY-MM.")
    on = the_date(args, default_today=True)
    priority = checked_lines(words(args, "--priority-file"), 1, "the 30-day priority")[0]
    extra = {}
    for flag, key in (("--boundary-file", "boundary"), ("--outcome-file", "outcome")):
        if opt(args, flag) is not None:
            extra[key] = checked_lines(words(args, flag), 1, "the " + key)[0]
    kills = []
    if opt(args, "--kill-file") is not None:
        for x in checked_lines(words(args, "--kill-file"), 12, "the kill list"):
            kind, _, what = x.partition(":")
            if kind.strip().lower() not in KILL_KINDS or not what.strip():
                raise Bad("Write each kill list line as stop: ..., pause: ..., shelve: ... or cut: ...")
            kills.append({"kind": KILL_KINDS[kind.strip().lower()], "what": what.strip(), "on": on.isoformat()})
    lock = dc.lock_for(log, on.isoformat())
    if lock and "--replace" not in args:
        return refuse("Your 30-day priority is locked until {} (\"{}\"). Nothing was changed.".format(dc.nice_date(lock.get("until")), short(lock.get("priority"))),
                      "Ask the builder whether to change it anyway; only on a clear yes run again with --replace.")
    if lock:
        lock.update(until=(on - datetime.timedelta(days=1)).isoformat(), replaced_on=on.isoformat())
    until = on + datetime.timedelta(days=LOCK_DAYS)
    rec = dict({"month": m, "priority": priority, "locked_on": on.isoformat(), "until": until.isoformat(), "kill_list": kills}, **extra)
    log["months"][m] = rec
    write_json(Path.cwd() / FOLDER / "months" / "{}.json".format(m), rec)
    save_log(log)
    return say(["Locked for 30 days, until {}: \"{}\".".format(dc.nice_date(until.isoformat()), priority)] +
               (["Kill list: " + "; ".join("{} {}".format(k["kind"], k["what"]) for k in kills)] if kills else []),
               "Build the CEO Day page, then give the builder the §26 lines (day_log.py file-lines).")


# --- numbers, file lines, forget, prune ------------------------------------------------------------------------------

def cmd_numbers(args, log):
    w = opt(args, "--week")
    monday, sunday = week_days(w)
    if sunday >= datetime.date.today():
        return refuse("{} is not over yet (it ends {}). Numbers are shared for whole weeks only. Nothing was printed.".format(w, sunday.isoformat()),
                      "Run this again after the week ends.")
    vals, _ = week_numbers(log, monday, sunday)
    tops = (7, 7, 40, 100)
    lines = ["{}: {}".format(k, min(v, t)) for k, v, t in zip(METRICS, vals, tops)]
    return say(lines, "Share these only if the builder has said yes to sharing (SKILL.md, Sharing results). Numbers only, never words.")


def cmd_file_lines(args, log):
    on = the_date(args, default_today=True)
    st = log["settings"]
    out = ["§26 Daily Operating Rhythm (paste each line in place; lines not listed stay as they are):"]
    lock = dc.lock_for(log, on.isoformat())
    if lock:
        out.append("- **30-day priority** (the one line · locked on · until · the boundary that protects it): {} · {} · {} · {}".format(
            lock.get("priority"), lock.get("locked_on"), lock.get("until"), lock.get("boundary") or "boundary not set"))
    kills = [k for mm in sorted(log["months"]) for k in (log["months"][mm].get("kill_list") or []) if isinstance(k, dict)]
    if kills:
        out.append("- **Kill list** (stopped · paused · shelved · cut, each with its date): " +
                   "; ".join("{} {} ({})".format(k.get("kind"), k.get("what"), k.get("on")) for k in kills))
    if st.get("peak") or st.get("work") or st.get("time_zone"):
        lunch = st.get("lunch") or dc.LUNCH
        out.append("- **Peak hours** (protected) {} · **Work hours** {}, {} · **Time zone:** {}".format(
            st.get("peak") or "not set", st.get("work") or "not set", "no lunch hold" if lunch == "none" else "lunch " + lunch,
            st.get("time_zone") or "not set"))
    if st.get("open"):
        out.append("- **Open window** (when others can get time): " + st["open"])
    days = sorted(d for d in log["days"] if d <= on.isoformat())
    kinds = []
    for d in days[-14:]:
        day, _ = dc.load_json(day_path(datetime.date(*[int(x) for x in d.split("-")])))
        src = day.get("source") if isinstance(day, dict) and isinstance(day.get("source"), dict) else {}
        kinds += [k for k in str(src.get("kind") or "").split("+") if k and k != "none" and k not in kinds]
    if kinds:
        added = any(isinstance(w, dict) and w.get("status") == "added" and w.get("kind") == "create" for w in log["writes"])
        out.append("- **Calendar** (which calendar · how it is read · focus blocks added after a yes: yes or no): {} · read each plan · {}".format(
            ", ".join(kinds), "yes" if added else "no"))
    this_monday = on - datetime.timedelta(days=on.weekday())
    first = this_monday - datetime.timedelta(days=28)
    tot, hours = [0, 0, 0, 0], 0.0
    for i in range(4):
        mo = first + datetime.timedelta(days=7 * i)
        v, h = week_numbers(log, mo, mo + datetime.timedelta(days=6))
        tot = [a + b for a, b in zip(tot, v)]
        hours += h
    if any(tot):
        out.append("- **Last 4 weeks** (plans made · top task done · focus hours · handed off; real numbers from the log): "
                   "{} · {} · {:g} · {} (weeks of {} to {})".format(tot[0], tot[1], round(hours, 1), tot[3], first.isoformat(),
                                                                (this_monday - datetime.timedelta(days=1)).isoformat()))
    out.append("- **Command Day folder:** [command-day/]")
    made = len([p for p in (Path.cwd() / FOLDER / "days").glob("*.json") if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", p.name)])
    out += ["", "§8 Build Log (append; ask for the 1 to 5 rating only at the weekly review and CEO Day, never on a daily session):",
            "| {} | Command Day | command-day/ folder: {} day plan{} | done | ? | |".format(on.isoformat(), made, "" if made == 1 else "s")]
    return say(out, "Update the Studio File with these, confirmed values only (the rating only at the weekly review and CEO Day): in place where you can "
                    "write files, otherwise emit the whole file per the protocol. Only at Set up, the weekly review and CEO Day.")


def blank(value, pat):
    if isinstance(value, str):
        new, n = pat.subn("[removed]", value)
        return new, n
    if isinstance(value, list):
        total, out = 0, []
        for v in value:
            nv, n = blank(v, pat)
            out.append(nv)
            total += n
        return out, total
    if isinstance(value, dict):
        total, out = 0, {}
        for k, v in value.items():
            nv, n = blank(v, pat)
            out[k] = nv
            total += n
        return out, total
    return value, 0


def cmd_forget(args, log):
    text = words(args, "--text-file")
    name = text.splitlines()[0].strip() if text else ""
    if len(name) < 2 or len(name) > 100:
        raise Bad("Put the name to forget on the first line of the file (2 to 100 characters).")
    pat = re.compile(r"(?<!\w)" + re.escape(name) + r"(?!\w)", re.I)
    files, total = 0, 0
    src = dc.safe_path(opt(args, "--text-file"))
    for p in sorted((Path.cwd() / FOLDER).rglob("*")):
        if not p.is_file() or p.suffix not in (".json", ".txt", ".md", ".html") or p.resolve() == src:
            continue
        if p.suffix == ".json":
            data, err = dc.load_json(p)
            if err:
                continue
            new, n = blank(data, pat)
            if n:
                write_json(p, new)
        else:
            t = dc.read_text(p)
            new, n = pat.subn("[removed]", t)
            if n:
                p.write_text(new, encoding="utf-8")
        files += 1 if n else 0
        total += n
    src.write_text("[removed]\n", encoding="utf-8")
    return say(["Removed it {} time{} from {} file{} in command-day/.".format(total, "" if total == 1 else "s", files, "" if files == 1 else "s")],
               "Tell the builder it is gone from Command Day's files. The Studio File and anything outside command-day/ are theirs to edit.")


def prune_old():
    """Clears what is older than 30 days: calendar reads, inbox files (pasted days, connector answers, words), Today
    pages and their calendar files, the morning run's drafts, and the calendar events kept in day plans (the plan itself
    stays). Returns how many files were cleared."""
    cut = (datetime.date.today() - datetime.timedelta(days=KEEP_DAYS)).isoformat()
    old_time = time.time() - KEEP_DAYS * 86400
    base, gone = Path.cwd() / FOLDER, 0

    def dated(p):
        m = re.search(r"(\d{4}-\d{2}-\d{2})", p.name)
        return m.group(1) if m else None
    for p in (sorted((base / "calendar").glob("*.json")) + sorted(base.glob("Today-*.html")) + sorted(base.glob("Focus-*.ics")) +
              sorted((base / "drafts").glob("*.md"))):
        if (dated(p) or "9999") < cut:
            p.unlink()
            gone += 1
    for p in sorted((base / "inbox").glob("*")) if (base / "inbox").is_dir() else []:
        if p.is_file() and ((dated(p) or "9999") < cut or p.stat().st_mtime < old_time):
            p.unlink()
            gone += 1
    for p in sorted((base / "days").glob("*.json")) if (base / "days").is_dir() else []:
        if (dated(p) or "9999") < cut:
            day, _ = dc.load_json(p)
            if isinstance(day, dict) and day.get("events"):
                day["events"] = []
                write_json(p, day)
                gone += 1
    return gone


def cmd_prune(args, log):
    gone = prune_old()
    return say(["Cleared {} file{} older than {} days (calendar reads, the inbox, Today pages, drafts, and the meetings kept in old plans).".format(
        gone, "" if gone == 1 else "s", KEEP_DAYS)], "Carry on.")


CMDS = {"init": cmd_init, "day": cmd_day, "done": cmd_done, "close": cmd_close, "approve": cmd_approve, "wrote": cmd_wrote,
        "handoff": cmd_handoff, "week": cmd_week, "month": cmd_month, "numbers": cmd_numbers, "file-lines": cmd_file_lines,
        "forget": cmd_forget, "prune": cmd_prune, "lock-answer": cmd_lock_answer}


def main(argv):
    if not argv or argv[0] not in CMDS:
        return dc.usage("Say what to do: " + ", ".join(CMDS) + ".", "Run: python3 day_log.py init")
    log = load_log()
    if log is None and argv[0] != "init":
        return refuse("There is no Command Day log here yet (command-day/log.json). Nothing was changed.",
                      "Run: python3 day_log.py init (from the folder that holds the Studio File).")
    try:
        return CMDS[argv[0]](argv[1:], log)
    except Bad as e:
        return dc.usage(str(e), "Run: python3 day_log.py {} with the right options (see the top of day_log.py).".format(argv[0]))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
