#!/usr/bin/env python3
"""Command Day planner: fits the day's tasks into the free time, with room to breathe.

The assistant sorts the tasks (references/priorities.md); this script does the time math (references/day-shape.md):
free time inside the work hours, about 70% of it for tasks (rounded down to 5 minutes), a 10-minute buffer after every
block, nothing over an event, the top task in peak hours when a slot fits, and what does not fit in later.

Commands (run from the folder that holds the Business File):
  python3 day_plan.py plan --date 2026-12-15 --tasks command-day/inbox/tasks-2026-12-15.json
        [--calendar command-day/calendar/2026-12-15.json] [--work 09:00-17:00] [--peak 09:00-11:00] [--open 16:00-17:00]
        [--low-energy] [--out command-day/days/2026-12-15.json]
  python3 day_plan.py roll --date 2026-12-15          yesterday's open items into today's tasks file, with a neutral note
  python3 day_plan.py fresh-start --date 2026-12-15   after days away: everything open goes to later, today starts clean

The tasks file (written by the assistant with its file tool):
  {"tasks": [{"id": "T1", "title": "...", "minutes": 60, "pile": "top|next|later|handoff",
              "payoff": {"text": "...", "source": "§3 | you said"}, "first_step": "...", "place": "...",
              "route": "ai-now|routine|ghl-workflow|ghl-task|build-it|agent-forge" (handoffs only), "note": "..."}],
   "waiting": ["..."], "forgetting": "..."}
The calendar file (written by day_calendar.py): {"date", "source": {"kind", "can_write"}, "events": [...]}.
Work, peak and open hours come from the flags, else from the log's settings (command-day/log.json), else 09:00-17:00,
09:00-11:00 and none. The open window is kept for other people, so no task is planned in it.

Output: LOOK lines, totals, one NEXT line. Exit 0 done, 1 refused (nothing written), 2 bad command.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import datetime, json  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import day_check as dc  # noqa: E402

DAYS = "command-day/days"
INBOX = "command-day/inbox"
AWAY = 3  # days with no plan before a fresh start is offered


def out(looks, totals, nxt, code=0):
    for label, text in looks:
        print("LOOK: {}: {}".format(label, text))
    if totals:
        print("\n" + totals)
    print("NEXT: " + nxt)
    return code


def refuse(msg, nxt):
    print(msg)
    print("NEXT: " + nxt)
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
    log = dc.load_log()
    st = log.get("settings") if isinstance(log.get("settings"), dict) else {}
    work = dc.span(opt(args, "--work") or st.get("work") or "09:00-17:00")
    peak = dc.span(opt(args, "--peak") or st.get("peak") or "09:00-11:00")
    raw_open = opt(args, "--open") or st.get("open") or ""
    opened = dc.span(raw_open) if raw_open else None
    return work, peak, opened, raw_open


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
    work, peak, opened, raw_open = settings_from(args)
    if not work or (opt(args, "--peak") and not peak) or (raw_open and not opened):
        return dc.usage("Write hours as 09:00-17:00.", "Run plan again with --work, --peak and --open written as 09:00-17:00.")
    cal = {"events": [], "source": {"kind": "none", "can_write": False}}
    if opt(args, "--calendar") is not None:
        cp = dc.safe_path(opt(args, "--calendar"))
        if not cp:
            return dc.usage("The calendar file must be a file inside this folder.", "Run: python3 day_calendar.py ... first, or leave --calendar out.")
        c, err = dc.load_json(cp)
        if err:
            return dc.usage(err, "Read the calendar again, then run plan.")
        cal = c if isinstance(c, dict) else {"events": c if isinstance(c, list) else []}
    events = [e for e in cal.get("events") or [] if isinstance(e, dict)]
    low = "--low-energy" in args

    tasks = [t for t in data["tasks"] if isinstance(t, dict) and str(t.get("title") or "").strip()]
    tops = [t for t in tasks if t.get("pile") == "top"]
    if len(tops) != 1:
        return refuse("A plan needs exactly one top task (\"pile\": \"top\"); this file has {}. Nothing was written.".format(len(tops)),
                      "Choose one top task with why it pays (references/priorities.md), mark it \"top\" in the tasks file, and run plan again.")
    looks = []
    top = dict(tops[0])
    nxt = [dict(t) for t in tasks if t.get("pile") == "next"]
    later = [dict(t) for t in tasks if t.get("pile") not in ("top", "next", "handoff")]
    handoffs = [dict(t, status="proposed") for t in tasks if t.get("pile") == "handoff"]
    if low:
        later = nxt + later + handoffs[1:]
        nxt, handoffs = [], handoffs[:1]
    elif len(nxt) > 2:
        later = nxt[2:] + later
        nxt = nxt[:2]
        looks.append(("short", "Only two next tasks are shown with the top one; the others wait in later."))

    # free time: the work hours, less events and the open window
    free = [work]
    for s, e, _ in dc.event_spans(events, date):
        free = subtract(free, s, e)
    if opened:
        free = subtract(free, opened[0], opened[1])
    free_minutes = sum(e - s for s, e in free)
    cap = int(free_minutes * dc.CAP) // 5 * 5

    blocks, used, left_out = [], 0, 0
    m = minutes_of(top)
    start = fit(free, m, peak[0], peak[1]) if peak else None
    if start is None:
        start = fit(free, m)
        if start is not None and peak:
            looks.append(("peak", "Your peak hours are full today, so your one thing starts at the first free time, {}.".format(dc.hhmm(start))))
    if start is None:
        looks.append(("room", "There is no free time long enough for your one thing today. Drop or move something, or make its first step smaller."))
    else:
        top.update(start=dc.hhmm(start), end=dc.hhmm(start + m))
        blocks.append({"id": "B1", "task": top.get("id"), "start": dc.hhmm(start), "end": dc.hhmm(start + m),
                       "buffer_end": dc.hhmm(start + m + dc.BUFFER), "minutes": m})
        free = subtract(free, start, start + m + dc.BUFFER)
        used = m
    kept = []
    for t in nxt:
        m = minutes_of(t)
        s = fit(free, m) if used + m <= cap else None
        if s is None:
            left_out += m
            later.insert(0, dict(t, note=t.get("note") or "did not fit today"))
            continue
        t.update(start=dc.hhmm(s), end=dc.hhmm(s + m))
        blocks.append({"id": "B{}".format(len(blocks) + 1), "task": t.get("id"), "start": dc.hhmm(s), "end": dc.hhmm(s + m),
                       "buffer_end": dc.hhmm(s + m + dc.BUFFER), "minutes": m})
        free = subtract(free, s, s + m + dc.BUFFER)
        used += m
        kept.append(t)
    if left_out:
        looks.append(("room", "{} minutes of tasks did not fit today; they are in later.".format(left_out)))
    blocks.sort(key=lambda b: b["start"])

    titles = {t.get("id"): t.get("title") for t in [top] + kept}
    weekday = d.strftime("%A")
    writes = []
    for b in blocks:
        title = "Focus: " + str(titles.get(b["task"]) or "")[:60]
        writes.append({"id": "W{}".format(len(writes) + 1), "kind": "create", "calendar": "own", "title": title, "date": date,
                       "start": b["start"], "end": b["end"], "attendees": [], "status": "proposed",
                       "undo": "Delete the block named '{}' at {} on {}.".format(title, b["start"], weekday)})
    day = {
        "date": date, "version": 1, "low_energy": low,
        "settings": {"work": dc.hhmm(work[0]) + "-" + dc.hhmm(work[1]), "peak": dc.hhmm(peak[0]) + "-" + dc.hhmm(peak[1]) if peak else "",
                     "open": dc.hhmm(opened[0]) + "-" + dc.hhmm(opened[1]) if opened else ""},
        "source": cal.get("source") if isinstance(cal.get("source"), dict) else {"kind": "none", "can_write": False},
        "events": events, "free_minutes": free_minutes, "cap_minutes": cap, "planned_minutes": used, "left_out_minutes": left_out,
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
    rel = op.relative_to(Path.cwd().resolve())
    totals = "Free time {} min; planned {} min ({}%); {} block{}; {} in later.".format(
        free_minutes, used, round(100 * used / free_minutes) if free_minutes else 0, len(blocks), "" if len(blocks) == 1 else "s", len(later))
    return out(looks, totals, "Run: python3 day_check.py plan {}".format(rel))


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


def merge(date, items):
    """Add items to today's tasks file (by id and title, never twice). Returns the path."""
    p = Path.cwd() / INBOX / "tasks-{}.json".format(date)
    data, _ = dc.load_json(p) if p.exists() else ({"tasks": []}, None)
    if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
        data = {"tasks": []}
    seen = {(str(t.get("id")), str(t.get("title"))) for t in data["tasks"] if isinstance(t, dict)}
    titles = {str(t.get("title")) for t in data["tasks"] if isinstance(t, dict)}
    for t in items:
        if (str(t.get("id")), str(t.get("title"))) in seen or str(t.get("title")) in titles:
            continue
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
    note = "carried from {}".format(last.strftime("%A"))
    items = [clean(t, note) for t in open_items(path)]
    if not items:
        return out([], "", "Nothing carried from {}. Gather today's tasks and run plan.".format(last.strftime("%A")))
    p = merge(d.isoformat(), items)
    return out([], "Yesterday's open items are in {}, each with a note and in later until you choose.".format(p),
               "Sort today's tasks (references/priorities.md), mark one top task, then run plan.")


def fresh_start(args):
    d = parse_date(opt(args, "--date"))
    if not d:
        return dc.usage("Give the day as --date YYYY-MM-DD.", "Run: python3 day_plan.py fresh-start --date 2026-12-15")
    items = [clean(t, "kept for later") for _, p in day_files(d) for t in open_items(p)]
    p = merge(d.isoformat(), items)
    return out([], "Fresh start: everything from before today is in later, out of sight, in {}.".format(p),
               "Ask the member for today's one thing, mark it top in the tasks file, then run plan.")


def main(argv):
    cmds = {"plan": plan, "roll": roll, "fresh-start": fresh_start}
    if not argv or argv[0] not in cmds:
        return dc.usage("Say what to do: plan, roll or fresh-start.", "Run: python3 day_plan.py plan --date YYYY-MM-DD --tasks FILE")
    return cmds[argv[0]](argv[1:])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
