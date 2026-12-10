#!/usr/bin/env python3
"""Command Day planner: fits the day's tasks into the free time, with room to breathe.

The assistant sorts the tasks (references/priorities.md); this script does the time math (references/day-shape.md):
free time inside the work hours, about 70% of it for tasks (rounded down to 5 minutes), a 10-minute buffer after every
block and every meeting, a lunch hold, nothing over an event, the top task in peak hours when a slot fits (or its first
step there when it does not), never a next task in peak hours, and what does not fit in later.

Commands (run from the folder that holds the Business File):
  python3 day_plan.py plan --date 2026-12-15 --tasks command-day/inbox/tasks-2026-12-15.json
        [--calendar command-day/calendar/2026-12-15.json | --calendar none] [--work 09:00-17:00] [--peak 09:00-11:00]
        [--open 16:00-17:00] [--lunch 12:00-12:45 | --lunch none] [--low-energy] [--out command-day/days/2026-12-15.json]
        Without --calendar it uses command-day/calendar/<date>.json, and refuses when no calendar was read for the day
        (--calendar none says the day is truly empty). It then runs day_check.py's plan and writes rules on the result.
  python3 day_plan.py roll --date 2026-12-15          yesterday's open items into today's tasks file, each with its own
                                                     new id and a neutral note; last night's one thing proposed as top
  python3 day_plan.py fresh-start --date 2026-12-15   after days away: everything open goes to later, today starts clean

The tasks file (written by the assistant with its file tool):
  {"tasks": [{"id": "T1", "title": "...", "minutes": 60, "pile": "top|next|later|handoff",
              "payoff": {"text": "...", "source": "§3 | you said"}, "first_step": "...", "place": "...",
              "route": "ai-now|routine|ghl-workflow|ghl-task|build-it|agent-forge" (handoffs only), "note": "..."}],
   "waiting": ["..."], "forgetting": "..."}
The calendar file (written by day_calendar.py): {"date", "source": {"kind", "can_write"}, "events": [...]}.
Work, peak, open and lunch hours come from the flags, else from the log's settings (command-day/log.json), else 09:00-17:00,
09:00-11:00, none and 12:00-12:45. The open window is kept for other people and the lunch hold for lunch, so no task is
planned in either (no lunch hold when the calendar already has a lunch). When this calendar cannot take a block and no
GoHighLevel user id is saved, the blocks are marked "by-hand": the member adds them if they like, and no yes is asked.

Output: FIX lines, LOOK lines, totals, one NEXT line. Exit 0 done (the day file was written; fix any FIX line in it),
1 refused (nothing written), 2 bad command.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
for _s in (sys.stdout, sys.stderr):  # a Windows pipe writes cp1252, which cannot print an emoji in a calendar title
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
import datetime, json  # noqa: E402
from pathlib import Path  # noqa: E402

VERSION = "1.1"
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import day_check as dc  # noqa: E402
except ImportError:
    dc = None
if getattr(dc, "VERSION", None) != VERSION:
    print("day_check.py is missing beside this script, or it is from another version of Command Day. Nothing was changed.")
    print("NEXT: Set up Command Day on this computer again (SKILL.md, Set up on this computer), then run this again.")
    sys.exit(2)

DAYS = "command-day/days"
INBOX = "command-day/inbox"
AWAY = 3  # days with no plan before a fresh start is offered


def out(looks, totals, nxt, code=0, fixes=()):
    for label, text in fixes:
        print("FIX: {}: {}".format(label, text))
    for label, text in looks:
        print("LOOK: {}: {}".format(label, text))
    if totals:
        print("\n" + totals)
    print("NEXT: " + dc.tell(nxt))
    return code


def refuse(msg, nxt):
    print(msg)
    print("NEXT: " + dc.tell(nxt))
    return 1


def opt(args, name, default=None):
    if name in args:
        i = args.index(name)
        return args[i + 1] if i + 1 < len(args) and not args[i + 1].startswith("--") else ""
    return default


def parse_date(s):
    try:
        return datetime.date(*[int(p) for p in str(s).split("-")]) if s and len(str(s)) == 10 else None
    except (ValueError, TypeError):
        return None


# --- the time math ---------------------------------------------------------------------------------------------------

def subtract(free, a, b):
    """Free intervals with [a, b) taken out."""
    res = []
    for s, e in free:
        if b <= s or e <= a:
            res.append((s, e))
            continue
        if s < a:
            res.append((s, a))
        if b < e:
            res.append((b, e))
    return res


def up5(n):
    return n + (-n) % 5


def fit(free, minutes, lo=0, hi=1440):
    """The earliest start where the block and its buffer fit in one free interval, with the block inside [lo, hi]."""
    for s, e in free:
        start = up5(max(s, lo))
        if start + minutes <= hi and start + minutes + dc.BUFFER <= e:
            return start
    return None


def minutes_of(t):
    try:
        m = int(t.get("minutes") or 0)
    except (TypeError, ValueError):
        m = 0
    return m if 5 <= m <= 600 else 30


def settings_from(args):
    """(work, peak, open, the open as written, the defaults used): the flags, else the log's settings, else the defaults."""
    log = dc.load_log()
    st = log.get("settings") if isinstance(log.get("settings"), dict) else {}
    defaults = [name for name, flag in (("work", "--work"), ("peak", "--peak")) if not (opt(args, flag) or st.get(name))]
    work = dc.span(opt(args, "--work") or st.get("work") or "09:00-17:00")
    peak = dc.span(opt(args, "--peak") or st.get("peak") or "09:00-11:00")
    raw_open = opt(args, "--open") or st.get("open") or ""
    opened = dc.span(raw_open) if raw_open else None
    raw_lunch = opt(args, "--lunch") or st.get("lunch") or dc.LUNCH
    lunch = None if raw_lunch == "none" else dc.span(raw_lunch)
    return work, peak, opened, raw_open, defaults, lunch


def longest(free, lo, hi):
    """The longest free stretch inside [lo, hi], in minutes."""
    return max([min(e, hi) - max(s, lo) for s, e in free if min(e, hi) > max(s, lo)] or [0])


def plan(args):
    date = opt(args, "--date")
    d = parse_date(date)
    if not d:
        return dc.usage("Give the day as --date YYYY-MM-DD.", "Run: python3 day_plan.py plan --date 2026-12-15 --tasks command-day/inbox/tasks-2026-12-15.json")
    tp = dc.safe_path(opt(args, "--tasks") or "{}/tasks-{}.json".format(INBOX, date))
    if not tp:
        return dc.usage("The tasks file must be a file inside this folder (the assistant writes it with its file tool).",
                        "Write command-day/inbox/tasks-{}.json, then run plan again.".format(date))
    data, err = dc.load_json(tp)
    if err or not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
        return dc.usage("The tasks file should be {\"tasks\": [...]}: " + (err or "no task list"), "Fix the tasks file, then run plan again.")
    work, peak, opened, raw_open, defaults, lunch = settings_from(args)
    if not work or (opt(args, "--peak") and not peak) or (raw_open and not opened):
        return dc.usage("Write hours as 09:00-17:00.", "Run plan again with --work, --peak and --open written as 09:00-17:00.")
    raw_cal = opt(args, "--calendar")
    if raw_cal is None and (Path.cwd() / "command-day/calendar/{}.json".format(date)).is_file():
        raw_cal = "command-day/calendar/{}.json".format(date)
    if raw_cal is None:
        return refuse("FIX: calendar: No calendar was read for {}, so the plan could put focus blocks on top of meetings. Nothing was written.".format(date),
                      "Read the day (references/calendar-sources.md) or paste it first; if the day is truly empty, run plan again with --calendar none.")
    if raw_cal == "none":
        cal = {"events": [], "source": {"kind": "empty", "can_write": False}}
    else:
        cp = dc.safe_path(raw_cal)
        if not cp:
            return dc.usage("The calendar file must be a file inside this folder.", "Run: python3 day_calendar.py ... first, or give --calendar none for an empty day.")
        c, err = dc.load_json(cp)
        if err:
            return dc.usage(err, "Read the calendar again, then run plan.")
        cal = c if isinstance(c, dict) else {"events": c if isinstance(c, list) else []}
    events = [e for e in cal.get("events") or [] if isinstance(e, dict)]
    low = "--low-energy" in args

    if any(isinstance(t, dict) and t.get("title") is not None and not isinstance(t.get("title"), str) for t in data["tasks"]):
        return dc.usage("Each task's title must be plain words in quotes, not a list or a number.", "Fix the tasks file, then run plan again.")
    tasks = [t for t in data["tasks"] if isinstance(t, dict) and str(t.get("title") or "").strip()]
    ids = [str(t.get("id")) for t in tasks if t.get("id")]
    twice = sorted({i for i in ids if ids.count(i) > 1})
    if twice:
        return refuse("Two tasks share the id {}. Each task needs its own id, so each block and each yes is for one task. Nothing was written.".format(
            ", ".join(twice)), "Give each task in the tasks file its own id, then run plan again.")
    tops = [t for t in tasks if t.get("pile") == "top"]
    if len(tops) != 1:
        return refuse("A plan needs exactly one top task (\"pile\": \"top\"); this file has {}. Nothing was written.".format(len(tops)),
                      "Choose one top task with why it pays (references/priorities.md), mark it \"top\" in the tasks file, and run plan again.")
    looks = []
    if defaults:
        looks.append(("hours", "Using the default {} (9:00 to 17:00 work, 9:00 to 11:00 peak). Confirm them with the member and save "
                      "them with day_log.py init.".format(" and ".join("peak hours" if d == "peak" else "work hours" for d in defaults))))
    top = dict(tops[0])
    nxt = [dict(t) for t in tasks if t.get("pile") == "next"]
    later = [dict(t) for t in tasks if t.get("pile") not in ("top", "next", "handoff")]
    handoffs = [dict(t, status="proposed") for t in tasks if t.get("pile") == "handoff"]
    if low:  # one thing, and at most one handoff: to AI now, never a build or an agent on a tired day
        easy = [h for h in handoffs if h.get("route") == "ai-now"][:1]
        later = nxt + later + [h for h in handoffs if h not in easy]
        nxt, handoffs = [], easy
    elif len(nxt) > 2:
        later = nxt[2:] + later
        nxt = nxt[:2]
        looks.append(("short", "One thing, then two more: the other next tasks wait in later."))

    # free time: the work hours, less events with 10 minutes after each, the open window and the lunch hold
    free = [work]
    for s, e, _ in dc.event_spans(events, date):
        free = subtract(free, s, e + dc.BUFFER)
    if opened:
        free = subtract(free, opened[0], opened[1])
    if lunch and any("lunch" in str(e.get("title") or "").lower() for e in events):
        lunch = None  # the calendar already holds a lunch
    if lunch:
        free = subtract(free, lunch[0], lunch[1])
    free_minutes = sum(e - s for s, e in free)
    cap = int(free_minutes * dc.CAP) // 5 * 5

    def block(task, a, n, part=None):
        b = {"id": "B{}".format(len(blocks) + 1), "task": task.get("id"), "start": dc.hhmm(a), "end": dc.hhmm(a + n),
             "buffer_end": dc.hhmm(a + n + dc.BUFFER), "minutes": n}
        if part:
            b["part"] = part
        blocks.append(b)
        return subtract(free, a, a + n + dc.BUFFER)

    blocks, used, left_out = [], 0, 0
    m = minutes_of(top)
    start = fit(free, m, peak[0], peak[1]) if peak else None
    first = None  # the top task's first step, in peak hours, when the whole task does not fit there
    if start is None and peak:
        room = longest(free, peak[0], peak[1])
        start = fit(free, m, peak[0])  # starts in peak hours and runs on past them, in one piece
        if start is not None and start >= peak[1]:
            start = None
        elif start is not None:
            looks.append(("peak", "Your one thing needs {} minutes and the longest free stretch in your peak hours is {} minutes, so it "
                          "starts at {} and runs past your peak hours.".format(m, room, dc.hhmm(start))))
    if start is None and peak:
        part, at = 0, None
        for a, z in free:
            b = up5(max(a, peak[0]))
            n = (min(peak[1], z - dc.BUFFER) - b) // 5 * 5
            if n > part:
                part, at = n, b
        part = min(part, m - 5)
        if part >= 30:
            rest_at = fit(subtract(free, at, at + part + dc.BUFFER), m - part, at + part)
            if rest_at is not None:
                first = (at, part, rest_at)
        if first:
            looks.append(("peak", "Your one thing needs {} minutes and the longest free stretch in your peak hours is {} minutes, so its first step "
                          "starts at {} for {} minutes and the rest goes on at {}.".format(m, room, dc.hhmm(at), part, dc.hhmm(rest_at))))
        else:
            start = fit(free, m)
            if start is not None:
                looks.append(("peak", "Your one thing needs {} minutes and {}, so it starts at {}{}.{}".format(
                    m, "the longest free stretch in your peak hours is {} minutes".format(room) if room else "your peak hours are taken today",
                    dc.hhmm(start), " and runs past your peak hours" if start < peak[1] else "",
                    " Your peak hours stay open; no other task goes there." if room and not start < peak[1] else "")))
    elif start is None:
        start = fit(free, m)
    if first:
        at, part, rest_at = first
        top.update(start=dc.hhmm(at), end=dc.hhmm(rest_at + m - part))
        free = block(top, at, part, 1)
        free = block(top, rest_at, m - part, 2)
        used = m
    elif start is None:
        looks.append(("room", "There is no free time long enough for your one thing today. Drop or move something, or make its first step smaller."))
    else:
        top.update(start=dc.hhmm(start), end=dc.hhmm(start + m))
        free = block(top, start, m)
        used = m
    kept = []
    for t in nxt:
        m = minutes_of(t)
        outside = subtract(free, peak[0], peak[1]) if peak else free  # peak hours belong to the one thing, never to a next task
        s = fit(outside, m) if used + m <= cap else None
        if s is None:
            left_out += m
            later.insert(0, dict(t, note=t.get("note") or "did not fit today"))
            continue
        t.update(start=dc.hhmm(s), end=dc.hhmm(s + m))
        free = block(t, s, m)
        used += m
        kept.append(t)
    if left_out:
        looks.append(("room", "{} minutes of tasks did not fit today; they are in later.".format(left_out)))
    blocks.sort(key=lambda b: b["start"])

    titles = {t.get("id"): t.get("title") for t in [top] + kept}
    weekday = d.strftime("%A")
    src = cal.get("source") if isinstance(cal.get("source"), dict) else {"kind": "none", "can_write": False}
    by_hand = not (src.get("can_write") or dc.ghl_user_saved())  # no yes can add these, so none is asked for
    writes = []
    for b in blocks:
        title = "Focus: " + str(titles.get(b["task"]) or "")[:60] + (" (start)" if b.get("part") == 1 else " (continued)" if b.get("part") == 2 else "")
        writes.append({"id": "W{}".format(len(writes) + 1), "kind": "create", "calendar": "own", "title": title, "date": date,
                       "start": b["start"], "end": b["end"], "attendees": [], "status": "by-hand" if by_hand else "proposed",
                       "undo": "Delete the block named '{}' at {} on {}.".format(title, b["start"], weekday)})
    day = {
        "date": date, "version": 1, "low_energy": low,
        "settings": {"work": dc.hhmm(work[0]) + "-" + dc.hhmm(work[1]), "peak": dc.hhmm(peak[0]) + "-" + dc.hhmm(peak[1]) if peak else "",
                     "open": dc.hhmm(opened[0]) + "-" + dc.hhmm(opened[1]) if opened else "",
                     "lunch": dc.hhmm(lunch[0]) + "-" + dc.hhmm(lunch[1]) if lunch else ""},
        "source": src, "by_hand": by_hand,
        "events": events, "free_minutes": free_minutes, "cap_minutes": cap, "planned_minutes": used, "left_out_minutes": left_out,
        "breaks_minutes": dc.BUFFER * len(blocks),
        "top": top, "next": kept, "later": later, "handoffs": handoffs, "blocks": blocks, "writes": writes,
        "waiting": [w for w in data.get("waiting") or [] if isinstance(w, str)][:3],
        "forgetting": data.get("forgetting") if isinstance(data.get("forgetting"), str) else "",
        "notes": [text for _, text in looks],
    }
    op = dc.safe_path(opt(args, "--out") or "{}/{}.json".format(DAYS, date), must_exist=False)
    if not op:
        return dc.usage("The day file must go inside this folder.", "Run plan again with --out command-day/days/{}.json.".format(date))
    op.parent.mkdir(parents=True, exist_ok=True)
    op.write_text(json.dumps(day, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rel = op.relative_to(Path.cwd().resolve()).as_posix()
    totals = "Free time {} min; planned {} min ({}%) plus {} min to breathe after the blocks; {} block{}; {} in later.".format(
        free_minutes, used, round(100 * used / free_minutes) if free_minutes else 0, dc.BUFFER * len(blocks), len(blocks),
        "" if len(blocks) == 1 else "s", len(later))
    # The checker's plan and writes rules, run here so the morning needs two fewer commands.
    log = dc.load_log()
    fix, look = dc.check_plan(day, dc.business_file(), log)
    f2, l2 = dc.check_writes(day, log)
    fixes = [(a, "{} [{}]".format(b, c)) for a, b, c in fix + f2]
    looks += [(a, "{} [{}]".format(b, c)) for a, b, c in look + l2]
    if fixes:
        return out(looks, totals, "Fix each FIX line in {}, then run: python3 day_check.py plan {} and python3 day_check.py writes {}".format(
            rel, rel, rel), fixes=fixes)
    if by_hand:
        totals += " This calendar cannot take a block here, so the blocks are the member's to add by hand if they like; no yes is asked."
    return out(looks, totals + " Checked: 0 to fix.", "Show the member the plan, then preview the yes items: python3 day_log.py day --date {}".format(date))


# --- roll and fresh start --------------------------------------------------------------------------------------------

def day_files(before):
    folder = Path.cwd() / DAYS
    found = []
    for p in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        d = parse_date(p.stem)
        if d and d < before:
            found.append((d, p))
    return found


def open_items(path):
    day, _ = dc.load_json(path)
    if not isinstance(day, dict):
        return []
    items = [day.get("top")] + list(day.get("next") or []) + list(day.get("later") or [])
    return [t for t in items if isinstance(t, dict) and str(t.get("title") or "").strip() and not t.get("done")]


def merge(date, items, tomorrow=""):
    """Add carried items to today's tasks file, never the same title twice. Each gets a new id of its own (C1, C2, ...),
    so it never shares an id with today's tasks. Last night's one thing is proposed as the top task when the file has
    none yet. Returns the path."""
    p = Path.cwd() / INBOX / "tasks-{}.json".format(date)
    data, _ = dc.load_json(p) if p.exists() else ({"tasks": []}, None)
    if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
        data = {"tasks": []}
    have = [t for t in data["tasks"] if isinstance(t, dict)]
    ids = {str(t.get("id")) for t in have}
    titles = {str(t.get("title")) for t in have}
    has_top = any(t.get("pile") == "top" for t in have)
    pick = tomorrow.rstrip(". ")  # a long title was cut with "..." when it was recorded

    def new_id():
        n = 1
        while "C{}".format(n) in ids:
            n += 1
        ids.add("C{}".format(n))
        return "C{}".format(n)

    if pick and not any(str(t.get("title") or "").startswith(pick) for t in items) and pick not in titles:
        items = [{"title": tomorrow, "pile": "later", "note": "chosen last night as today's one thing"}] + list(items)
    for t in items:
        if str(t.get("title")) in titles:
            continue
        t = dict(t, id=new_id())
        if pick and str(t.get("title") or "").startswith(pick):
            t["note"] = "chosen last night as today's one thing"
            if not has_top:
                t["pile"], has_top = "top", True
        data["tasks"].append(t)
        titles.add(str(t.get("title")))
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return p.relative_to(Path.cwd())


def clean(t, note):
    keep = {k: v for k, v in t.items() if k in ("id", "title", "minutes", "payoff", "first_step", "place", "route")}
    keep.update(pile="later", note=note)
    return keep


def roll(args):
    d = parse_date(opt(args, "--date"))
    if not d:
        return dc.usage("Give the day as --date YYYY-MM-DD.", "Run: python3 day_plan.py roll --date 2026-12-15")
    found = day_files(d)
    if not found:
        return out([], "", "No earlier plan to carry from. Gather today's tasks and run plan.")
    last, path = found[-1]
    if (d - last).days - 1 >= AWAY:
        return out([("away", "It has been a few days since the last plan. A fresh start keeps the old list out of sight.")], "",
                   "Offer a fresh start; on a yes run: python3 day_plan.py fresh-start --date {}".format(d.isoformat()))
    log = dc.load_log()
    y, w, _ = (d - datetime.timedelta(days=1)).isocalendar()
    if d.weekday() == 0 and "{}-W{:02d}".format(y, w) in (log.get("weeks") or {}):
        return fresh_start(args, "Monday is a fresh start after your weekly review: last week's open items are in later, out of sight, in {}.")
    rec = (log.get("days") or {}).get(last.isoformat()) or {}
    why = {str(r.get("id")): r.get("reason") for r in rec.get("rolled") or [] if isinstance(r, dict)}
    note = "carried from {}".format(last.strftime("%A"))
    items = []
    for t in open_items(path):
        reason = why.get(str(t.get("id")))
        items.append(clean(t, note + ("; " + dc.REASONS[reason] if reason in dc.REASONS and reason != "keep" else "")))
    tomorrow = str(rec.get("tomorrow_top") or "")
    if not items and not tomorrow:
        return out([], "", "Nothing carried from {}. Gather today's tasks and run plan.".format(last.strftime("%A")))
    p = merge(d.isoformat(), items, tomorrow)
    return out([], "Yesterday's open items are in {}, each with a note and its own new id, in later until you choose.{}".format(
        p.as_posix(), " Last night's one thing is proposed as today's top task." if tomorrow else ""),
        "Start from last night's one thing if there is one; sort today's tasks (references/priorities.md), keep one top task, then run plan.")


def fresh_start(args, said="Fresh start: everything from before today is in later, out of sight, in {}."):
    d = parse_date(opt(args, "--date"))
    if not d:
        return dc.usage("Give the day as --date YYYY-MM-DD.", "Run: python3 day_plan.py fresh-start --date 2026-12-15")
    items = [clean(t, "kept for later") for _, p in day_files(d) for t in open_items(p)]
    p = merge(d.isoformat(), items)
    return out([], said.format(p.as_posix()), "Ask the member for today's one thing, mark it top in the tasks file, then run plan.")


def main(argv):
    cmds = {"plan": plan, "roll": roll, "fresh-start": fresh_start}
    if not argv or argv[0] not in cmds:
        return dc.usage("Say what to do: plan, roll or fresh-start.", "Run: python3 day_plan.py plan --date YYYY-MM-DD --tasks FILE")
    return cmds[argv[0]](argv[1:])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
