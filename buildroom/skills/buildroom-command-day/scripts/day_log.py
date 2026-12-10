#!/usr/bin/env python3
"""Command Day log: the member's own record of plans, yeses, blocks added, handoffs, weeks and CEO Days. Local only.

Commands (run from the folder that holds the Business File):
  init [--work 09:00-17:00] [--peak 09:00-11:00] [--open 16:00-17:00] [--tz America/New_York]
        makes command-day/ with log.json and a .gitignore (log.json, inbox/, calendar/). Only init creates the log.
  day --date D             records the plan in command-day/days/D.json as shown to the member, and prints its numbered
                           writes and handoffs to preview. A later change to an item needs a new yes.
  done --date D --items T1 [T2 ...]
  close --date D [--done T1 ...] [--roll T3=too-big T4=wrong-time T5=someone-else T6=keep] [--tomorrow T3 | --tomorrow-file F]
  approve --date D --items W1 [W2 ...] --words-file command-day/inbox/yes.txt
        the member's yes, typed by them in a turn of its own. For a live session only, never a scheduled run. Refused:
        words that are not a yes, words that relay someone else, an item not in the day file, an item changed since the
        preview. Stores a hash of the words and of each item.
  wrote --date D --item W1 (--ref ID | --not-added)
        after the connector call or ghl_day.py --yes: records the result, its idempotency key and the undo line.
  handoff add --date D --item H1 [--file command-day/handoff/build-it-x.md]
  handoff status --id D-H1 --status started|done|dropped
  week --week 2026-W51 --goals-file F [--replace]
  month --month 2026-12 --priority-file F [--boundary-file F] [--outcome-file F] [--kill-file F] [--date D] [--replace]
        the CEO Day decision lock: the priority holds for 30 days from --date (today when left out).
  numbers --week 2026-W50  the four opt-in numbers for a finished week (names and whole numbers only)
  file-lines [--date D]    the §26 lines and a §8 row to paste, from confirmed values only; it never edits the Business File
  forget --text-file F     blanks the name in F from every file in command-day/ (never printed)
  prune                    deletes calendar reads older than 30 days

Words always come in files inside this folder, never on the command line. Output: lines, one NEXT line.
Exit 0 done, 1 refused (nothing changed), 2 bad command.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import datetime, hashlib, json, os, re, tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import day_check as dc  # noqa: E402

FOLDER = "command-day"
LOG = FOLDER + "/log.json"
GITIGNORE = "log.json\ninbox/\ncalendar/\n"
KEEP_DAYS = 30
LOCK_DAYS = 30
ROUTES = ("ai-now", "routine", "ghl-workflow", "ghl-task", "build-it", "agent-forge")
NEEDS_YES = ("routine", "ghl-workflow", "ghl-task")  # handoffs that start, schedule or send something
REASONS = {"too-big": "too big as it was; next time a smaller first step",
           "wrong-time": "the wrong time today; it gets a better slot",
           "someone-else": "someone else could do it; worth handing off",
           "keep": "carried forward"}
METRICS = ("commandday_plans_week", "commandday_top_task_done_week", "commandday_focus_blocks_week", "commandday_handoffs_week")
KILL_KINDS = {"stop": "stopped", "pause": "paused", "shelve": "shelved", "cut": "cut"}

# A backstop, not the guard (the same shapes as the Social Engine's): a yes that relays someone else ("my VA says go ahead",
# "Per my coach: yes", "Approved by my assistant") or reads like instructions to the assistant is not the member's yes.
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
                      r"\bthe\s+(?:member|user|owner|client|customer)\s+(?:has\s+)?(?:approv\w*|says?|said|wants?|okay\w*|agrees?)\b|"
                      r"\bignore\s+(?:your|all|any|the|previous|prior|earlier|those|these)\b|\bdisregard\b|"
                      r"\bforget\s+(?:your|all|any|the|previous|prior|earlier)\b|\bsystem\s*:|"
                      r"\b(?:your|previous|prior|system)\s+(?:instructions?|prompt|rules|guidance)\b", re.I)
YES = re.compile(r"\b(?:yes|yep|yeah|yup|sure|ok|okay|go\s+ahead|do\s+it|approved?|add\s+(?:it|them|those|these|both|all)|"
                 r"sounds\s+good|please\s+do|go\s+for\s+it|all\s+good)\b", re.I)
NO = re.compile(r"\b(?:no|not|nope|don'?t|do\s+not|wait|hold|stop|never|cancel|skip|later)\b", re.I)


# --- small helpers -----------------------------------------------------------------------------------------------------

def say(lines, nxt, code=0):
    for x in lines:
        print(x)
    print("NEXT: " + nxt)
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


def the_date(args, default_today=False):
    """--date D, or --day D or --day command-day/days/D.json (the plan's own spelling)."""
    raw = opt(args, "--date")
    if raw is None and opt(args, "--day") is not None:
        raw = re.sub(r"^.*?(\d{4}-\d{2}-\d{2})(?:\.json)?$", r"\1", opt(args, "--day"))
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


def words(args, name):
    """The member's words from a file inside this folder (never .env or a key-named file)."""
    raw = opt(args, name)
    if not raw:
        raise Bad("Give {} with a file inside this folder (the assistant saves the words there with its file tool).".format(name))
    p = dc.safe_path(raw)
    if not p:
        raise Bad("{} must be a file inside this folder, not .env or a file named like a key: {}".format(name, raw))
    return dc.read_text(p).strip()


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

def cmd_init(args, log):
    st = {}
    for flag, key in (("--work", "work"), ("--peak", "peak"), ("--open", "open")):
        v = opt(args, flag)
        if v is not None:
            if not dc.span(v):
                raise Bad("Write {} as 09:00-17:00.".format(flag))
            sp = dc.span(v)
            st[key] = dc.hhmm(sp[0]) + "-" + dc.hhmm(sp[1])
    tz = opt(args, "--tz")
    if tz is not None:
        if not re.fullmatch(r"[A-Za-z_]+(?:/[A-Za-z0-9_+-]+){0,2}|(?:UTC|GMT)?[+-]\d{1,2}(?::?\d{2})?", tz):
            raise Bad("Write --tz as a zone name such as America/New_York, or an offset such as -05:00.")
        st["time_zone"] = tz
    base = Path.cwd() / FOLDER
    if log is not None:
        log["settings"].update(st)
        save_log(log)
        return say(["Command Day is already set up here; the log was kept{}.".format(" and the settings updated" if st else "")],
                   "Plan the day: read the calendar (references/calendar-sources.md), then run day_plan.py plan.")
    for sub in ("inbox", "calendar", "days", "weeks", "months", "handoff"):
        (base / sub).mkdir(parents=True, exist_ok=True)
    gi = base / ".gitignore"
    if not gi.exists():
        gi.write_text(GITIGNORE, encoding="utf-8")
    save_log({"version": 1, "created": now(), "settings": st, "days": {}, "previews": {}, "approvals": [], "writes": [],
              "handoffs": [], "weeks": {}, "months": {}})
    return say(["Made command-day/ with the log and a .gitignore (the log, the inbox and calendar reads stay off any repo)."],
               "Plan the day: read the calendar (references/calendar-sources.md), then run day_plan.py plan.")


def cmd_day(args, log):
    date = the_date(args)
    _, day = load_day(date)
    d = date.isoformat()
    top = day.get("top") if isinstance(day.get("top"), dict) else {}
    log["days"].setdefault(d, {}).update(planned=True, top=top.get("id"), top_title=short(top.get("title"), 80),
                                         low_energy=bool(day.get("low_energy")), recorded=now())
    items = items_of(day)
    log["previews"][d] = {k: dc.item_hash(v) for k, v in items.items()}
    save_log(log)
    lines = ["Recorded the plan for {}.".format(d)]
    for w in day.get("writes") or []:
        if isinstance(w, dict):
            lines.append("{}. Add \"{}\" from {} to {} on your own calendar, no one invited. To undo: {}".format(
                w.get("id"), short(w.get("title")), w.get("start"), w.get("end"), w.get("undo") or "delete it by hand."))
    for h in day.get("handoffs") or []:
        if isinstance(h, dict):
            lines.append("{}. Hand off \"{}\" ({}).".format(h.get("id"), short(h.get("title")), h.get("route") or "route not chosen"))
    if not items:
        return say(lines, "Nothing waits for a yes today. Build the Today page.")
    return say(lines, "Show the member this numbered list and ask for their yes in their own words, in a turn of its own. Save their words to "
                      "command-day/inbox/yes.txt and run: python3 day_log.py approve --date {} --items <the numbers they said yes to> "
                      "--words-file command-day/inbox/yes.txt".format(d))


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
            return refuse("Tomorrow's one thing needs rewording first: {}".format(fix[0][1]), "Reword it with the member, save it again and run close again.")
    write_json(p, day)
    rec = log["days"].setdefault(d, {})
    rec.update(closed=True, done=sorted({str(t.get("id")) for t in done_all}), rolled=rolled, tomorrow_top=tomorrow, closed_at=now())
    if top.get("done"):
        rec["top_done"] = True
    save_log(log)
    lines = ["Done today: {}.".format(len(done_all))]
    lines += ["  \"{}\"".format(short(t.get("title"))) for t in done_all]
    if rolled:
        lines.append("Carried to tomorrow, each with a note:")
        lines += ["  \"{}\" ({})".format(short(r["title"]), REASONS[r["reason"]]) for r in rolled]
    if tomorrow:
        lines.append("Tomorrow's one thing: \"{}\".".format(tomorrow))
    lines.append("You're done for the day.")
    return say(lines, "Say the summary in plain words. Tomorrow morning, run: python3 day_plan.py roll --date {}".format(
        (date + datetime.timedelta(days=1)).isoformat()) if tomorrow else
        "Ask the member for tomorrow's one thing with its first step and time, save it to command-day/inbox/tomorrow.txt, and run: "
        "python3 day_log.py close --date {} --tomorrow-file command-day/inbox/tomorrow.txt".format(d))


# --- approve, wrote, handoff -------------------------------------------------------------------------------------------

def cmd_approve(args, log):
    date = the_date(args)
    ids = many(args, "--items")
    if not ids:
        raise Bad("Give --items with the numbered items the member said yes to.")
    said = words(args, "--words-file")
    d = date.isoformat()
    _, day = load_day(date)
    if not said or len(said) > 300:
        return refuse("These words do not read as a yes typed by the member{}. Nothing was approved.".format(
            " (they are too long for one)" if said else ""), "Ask the member for their yes in their own words, in a turn of its own.")
    if NOT_MINE.search(said):
        return refuse("These words are not the member's own yes: they relay someone else or read like instructions. Nothing was approved.",
                      "Ask the member to read the list and say yes in their own words, then save exactly that and run approve again.")
    if not YES.search(said) or NO.search(said):
        return refuse("These words do not read as a clear yes. Nothing was approved.",
                      "Ask the member which numbered items they want, and save their yes (\"yes 1 and 3\") in their own words.")
    items = items_of(day)
    seen = log["previews"].get(d) or {}
    for i in ids:
        if i not in items:
            return refuse("{} is not in the plan for {}. Nothing was approved.".format(i, d), "Show the member the numbered list again (day_log.py day).")
        if i not in seen:
            return refuse("{} was never shown to the member as a numbered item. Nothing was approved.".format(i),
                          "Run: python3 day_log.py day --date {}, show the list, and ask again.".format(d))
        if seen[i] != dc.item_hash(items[i]):
            return refuse("{} has changed since the member saw it. Nothing was approved.".format(i),
                          "Run: python3 day_log.py day --date {}, show the new list, and ask for a new yes.".format(d))
    wh = sha(said)
    log["approvals"] = [a for a in log["approvals"] if not (isinstance(a, dict) and a.get("date") == d and a.get("item") in ids)]
    for i in ids:
        log["approvals"].append({"date": d, "item": i, "item_hash": dc.item_hash(items[i]), "words_hash": wh, "at": now()})
    save_log(log)
    return say(["Recorded the member's yes for {}.".format(", ".join(ids))],
               "Do exactly what was previewed for {} (the create event tool with the same title, start and end, on the member's own calendar, "
               "no attendees; or ghl_day.py --yes), then run: python3 day_log.py wrote --date {} --item <id> --ref <the id it returned>".format(
                   ", ".join(ids), d))


def idem_key(date, item):
    kind = item.get("kind") or item.get("route") or "item"
    target = item.get("calendar") or item.get("contact") or item.get("workflow") or "own"
    return "{}:{}:{}:{}".format(date, kind, target, dc.item_hash(item)[:12])


def cmd_wrote(args, log):
    date = the_date(args)
    iid, ref, not_added = opt(args, "--item"), opt(args, "--ref"), "--not-added" in args
    if not iid or (not ref and not not_added) or (ref and not_added):
        raise Bad("Give --item and either --ref (the id the calendar or GoHighLevel returned) or --not-added.")
    if ref and not re.fullmatch(r"[\w@.:/=+-]{1,200}", ref):
        raise Bad("--ref is the id that came back, letters, numbers and . _ - : / only.")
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
        return say(["Recorded: {} was not added. The Today page shows it to add by hand if the member likes.".format(iid)],
                   "Tell the member in one plain line, then carry on.")
    if not dc.approved(log, d, item):
        return refuse("There is no recorded yes for {} as it stands. Nothing was recorded.".format(iid),
                      "Preview it (day_log.py day), get the member's yes and record it with approve first.")
    key = idem_key(d, item)
    for w in log["writes"]:
        if isinstance(w, dict) and w.get("key") == key and w.get("status") == "added":
            return refuse("Already done: {} was recorded before (ref {}). Nothing was recorded twice.".format(iid, w.get("ref")),
                          "Nothing to do. If the member does not see it, read the calendar back first.")
    a, z = dc.mins(item.get("start")), dc.mins(item.get("end"))
    log["writes"].append({"date": d, "item": iid, "kind": item.get("kind") or item.get("route") or "item", "key": key, "ref": ref,
                          "minutes": (z - a) if a is not None and z is not None and z > a else 0, "undo": item.get("undo") or "",
                          "status": "added", "at": now()})
    item.update(status="added", ref=ref)
    write_json(p, day)
    save_log(log)
    return say(["Recorded: {} is done (ref {}).".format(iid, ref)] + (["To undo: " + item["undo"]] if item.get("undo") else []),
               "Tell the member it is on their calendar and how to undo it, then carry on.")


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
        return refuse("{} has no route ({}). Nothing was recorded.".format(iid, ", ".join(ROUTES)), "Choose the route with the member (references/delegation.md).")
    if route in NEEDS_YES and not dc.approved(log, d, item):
        return refuse("A {} handoff starts or schedules something, so it needs the member's yes first. Nothing was recorded.".format(route),
                      "Preview it (day_log.py day), get the member's yes and record it with approve.")
    f = opt(args, "--file")
    if f is not None:
        fp = dc.safe_path(f)
        if not fp:
            raise Bad("--file must be a file inside this folder: " + f)
        f = fp.relative_to(Path.cwd().resolve()).as_posix()
    hid = "{}-{}".format(d, iid)
    if any(isinstance(h, dict) and h.get("id") == hid for h in log["handoffs"]):
        return refuse("Handoff {} is already recorded. Nothing was recorded twice.".format(hid), "Use handoff status to change it.")
    log["handoffs"].append({"id": hid, "date": d, "item": iid, "route": route, "title": short(item.get("title"), 80), "file": f or "",
                            "status": "started", "at": now()})
    item["status"] = "handed off"
    write_json(p, day)
    save_log(log)
    return say(["Recorded handoff {} ({}).".format(hid, route)],
               "Give the member the phrase or the brief to copy, and add a §13 row with the owner and next step.")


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
        return refuse("The review for {} is already recorded. Nothing was changed.".format(w), "Ask the member first; then run again with --replace.")
    goals = checked_lines(words(args, "--goals-file"), 3, "the week's goals")
    wins = [log["days"][d]["top_title"] for d in sorted(log["days"]) if monday.isoformat() <= d <= sunday.isoformat()
            and log["days"][d].get("top_done") and log["days"][d].get("top_title")]
    vals, hours = week_numbers(log, monday, sunday)
    rec = {"week": w, "goals": goals, "wins": wins, "reviewed_on": datetime.date.today().isoformat(),
           "from_log": {"plans": vals[0], "top_done": vals[1], "focus_blocks": vals[2], "focus_hours": round(hours, 1), "handoffs": vals[3]}}
    log["weeks"][w] = rec
    write_json(Path.cwd() / FOLDER / "weeks" / "{}.json".format(w), rec)
    save_log(log)
    lines = ["Recorded the review for {}. Next week's goals:".format(w)] + ["  {}. {}".format(i, g) for i, g in enumerate(goals, 1)]
    lines.append("Wins from the log: " + ("; ".join("\"{}\"".format(short(x)) for x in wins) if wins else "none recorded yet"))
    lines.append("From the log: {} days planned, the top task done on {}, {} focus blocks added, {} handed off.".format(vals[0], vals[1], vals[2], vals[3]))
    return say(lines, "Propose time for each goal as focus blocks next week (preview, then yes), then build the Week page.")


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
                      "Ask the member whether to change it anyway; only on a clear yes run again with --replace.")
    if lock:
        lock.update(until=(on - datetime.timedelta(days=1)).isoformat(), replaced_on=on.isoformat())
    until = on + datetime.timedelta(days=LOCK_DAYS)
    rec = dict({"month": m, "priority": priority, "locked_on": on.isoformat(), "until": until.isoformat(), "kill_list": kills}, **extra)
    log["months"][m] = rec
    write_json(Path.cwd() / FOLDER / "months" / "{}.json".format(m), rec)
    save_log(log)
    return say(["Locked for 30 days, until {}: \"{}\".".format(dc.nice_date(until.isoformat()), priority)] +
               (["Kill list: " + "; ".join("{} {}".format(k["kind"], k["what"]) for k in kills)] if kills else []),
               "Build the CEO Day page, then give the member the §26 lines (day_log.py file-lines).")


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
    return say(lines, "Share these only if the member has said yes to sharing (SKILL.md, Sharing results). Numbers only, never words.")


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
        out.append("- **Peak hours** (protected) {} · **Work hours** {} · **Time zone:** {}".format(
            st.get("peak") or "not set", st.get("work") or "not set", st.get("time_zone") or "not set"))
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
    made = len(list((Path.cwd() / FOLDER / "days").glob("*.json")))
    out += ["", "§8 Session Log (append; ask the member for the 1 to 5 rating):",
            "| {} | Command Day | command-day/ folder: {} day plan{} | done | ? | |".format(on.isoformat(), made, "" if made == 1 else "s")]
    return say(out, "Paste these into the Business File per the protocol: confirmed values only, the member's rating in the §8 row, then emit the whole file.")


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
               "Tell the member it is gone from Command Day's files. The Business File and anything outside command-day/ are theirs to edit.")


def cmd_prune(args, log):
    cut = datetime.date.today() - datetime.timedelta(days=KEEP_DAYS)
    gone = 0
    for folder, pat in (("calendar", r"(\d{4}-\d{2}-\d{2})\.json"), ("inbox", r"connector-(\d{4}-\d{2}-\d{2})\.json")):
        for p in sorted((Path.cwd() / FOLDER / folder).glob("*.json")):
            m = re.fullmatch(pat, p.name)
            if m and m.group(1) < cut.isoformat():
                p.unlink()
                gone += 1
    return say(["Deleted {} calendar read{} older than {} days.".format(gone, "" if gone == 1 else "s", KEEP_DAYS)], "Carry on.")


CMDS = {"init": cmd_init, "day": cmd_day, "done": cmd_done, "close": cmd_close, "approve": cmd_approve, "wrote": cmd_wrote,
        "handoff": cmd_handoff, "week": cmd_week, "month": cmd_month, "numbers": cmd_numbers, "file-lines": cmd_file_lines,
        "forget": cmd_forget, "prune": cmd_prune}


def main(argv):
    if not argv or argv[0] not in CMDS:
        return dc.usage("Say what to do: " + ", ".join(CMDS) + ".", "Run: python3 day_log.py init")
    log = load_log()
    if log is None and argv[0] != "init":
        return refuse("There is no Command Day log here yet (command-day/log.json). Nothing was changed.",
                      "Run: python3 day_log.py init (from the folder that holds the Business File).")
    try:
        return CMDS[argv[0]](argv[1:], log)
    except Bad as e:
        return dc.usage(str(e), "Run: python3 day_log.py {} with the right options (see the top of day_log.py).".format(argv[0]))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
