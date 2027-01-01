#!/usr/bin/env python3
"""Mentor tools check-in log: one line a day for a daily practice, and a count of asks made.

The rule: one entry for each date. Days done are counted and the count only ever goes up. A day that was missed is written
down plainly when the person comes back, an agreed rest day is written down as rest, and nothing is ever wiped out.

Commands (DIR is the tool's folder, for example Mentors/year-plan):
  python3 mentor_log.py init --dir DIR --practice P --start DATE [--rest sat,sun] [--skips 2]
  python3 mentor_log.py checkin --dir DIR --practice P --date DATE --status done|missed [--words-file F]
        F is JSON: {"note": "what happened", "next": "tomorrow's hardest important task", "amount": "...", "declaration": "yes"}
  python3 mentor_log.py amend --dir DIR --practice P --date DATE --status done|missed [--words-file F]
  python3 mentor_log.py status --dir DIR [--practice P]
  python3 mentor_log.py week --dir DIR [--practice P] [--ending DATE]
  python3 mentor_log.py tally --dir DIR --id ID --result asked|yes|no|waiting --date DATE
  python3 mentor_log.py page-json --dir DIR [--practice P] --out FILE --business "..." [--lang es]
  python3 mentor_log.py version

Output ends with exactly one NEXT line. Exit 0 when it worked, 1 when something must be fixed (a FIX line says what),
2 when the command itself is wrong.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import argparse, datetime, json  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mentor_text as mt  # noqa: E402

VERSION = mt.VERSION
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
DONE, NOT_DONE, REST = "done", "not done", "rest"
TITLES = {"year-plan": "My Year Plan Check-ins", "frog": "Frog of the Day Check-ins", "habit": "30-Day Wealth Habit Check-ins"}
ES = {"Days done": "D\u00edas hechos", "Last 7 days": "\u00daltimos 7 d\u00edas", "Check-in log": "Registro diario", "Date": "Fecha",
      "What happened": "Qu\u00e9 pas\u00f3", "Note": "Nota", DONE: "hecho", NOT_DONE: "no hecho", REST: "descanso", "of": "de", "since": "desde",
      "days": "d\u00edas", "days done since": "d\u00edas hechos desde", "One line a day. Days done only ever go up.": "Una l\u00ednea al d\u00eda. Los d\u00edas hechos solo suben.",
      "Tomorrow": "Ma\u00f1ana"}


def day(text):
    return datetime.date.fromisoformat(text)


def ignore_file(folder):
    """One line, *, so nothing in the family folder is ever committed to a repository."""
    home = folder.parent if folder.parent.name == "Mentors" else folder
    home.mkdir(parents=True, exist_ok=True)
    if not (home / ".gitignore").exists():
        (home / ".gitignore").write_text("*\n", encoding="utf-8")


def log_path(a):
    folder = Path(a.dir)
    if getattr(a, "practice", None):
        return folder / "log-{}.json".format(a.practice)
    found = sorted(folder.glob("log-*.json"))
    return found[0] if len(found) == 1 else None


def save(path, log):
    path.write_text(json.dumps(log, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def fail(label, text, nxt):
    print("FIX {}: {}".format(label, text))
    print("NEXT: " + mt.tell(nxt))
    return 1


def run_length(entries):
    """Done days in a row ending at the latest entry. A rest day does not end the run."""
    n = 0
    for d in sorted(entries, reverse=True):
        if entries[d]["status"] == NOT_DONE:
            break
        n += entries[d]["status"] == DONE
    return n


def status_lines(log):
    """What was kept, in plain words. Never a zero, never a word about a broken run."""
    out, e = [], log.get("entries") or {}
    done = sum(1 for v in e.values() if v["status"] == DONE)
    if done:
        last = day(max(e))
        out.append("Days done: {}.".format(done))
        week = [e.get((last - datetime.timedelta(days=i)).isoformat(), {}).get("status") for i in range(7)]
        if len(e) >= 7 and week.count(DONE):
            out.append("Last 7 days: {} of 7.".format(week.count(DONE)))
        rest = sum(1 for v in e.values() if v["status"] == REST)
        out.append("Since {}: {} of {} days{}.".format(log["start"], done, len(e) - rest, ", {} rest days".format(rest) if rest else ""))
        if run_length(e) >= 2:
            out.append("Current run: {} days.".format(run_length(e)))
    elif e:
        out.append("The day is written down. The count of days done starts with the next day you do it.")
    asks = log.get("asks") or {}
    if asks:
        r = [v["result"] for v in asks.values()]
        out.append("Asks made: {}. Yes: {}. No: {}. Waiting: {}.".format(len(r), r.count("yes"), r.count("no"), r.count("asked") + r.count("waiting")))
    return out or ["Nothing is written down yet."]


def words(a):
    if not getattr(a, "words_file", None):
        return {}
    w = json.loads(Path(a.words_file).read_text(encoding="utf-8"))
    return {k: str(w[k]).strip() for k in ("note", "next", "amount", "declaration") if str(w.get(k, "")).strip()}


def cmd_init(a):
    folder, path = Path(a.dir), log_path(a)
    rest = [d.strip().lower()[:3] for d in a.rest.split(",") if d.strip()]
    if any(d not in DAYS for d in rest):
        return mt.usage("Rest days are named mon, tue, wed, thu, fri, sat or sun.", "Run init again with --rest sat,sun")
    ignore_file(folder)
    folder.mkdir(parents=True, exist_ok=True)
    if path.exists():
        print("This log is already set up here; it was kept as it is.")
    else:
        save(path, {"version": 1, "practice": a.practice, "start": day(a.start).isoformat(), "rest": rest, "skips": a.skips, "entries": {}, "asks": {}})
        print("Made {} and a .gitignore, so the log stays on this computer.".format(path.name))
        if rest:
            print("Rest days: {}. A rest day is written down as rest and takes nothing away.".format(", ".join(rest)))
    print("NEXT: " + mt.tell("When the person checks in, run: python3 mentor_log.py checkin --dir {} --practice {} --date DATE --status done".format(a.dir, a.practice)))
    return 0


def cmd_checkin(a, amend=False):
    path = log_path(a)
    if not path or not path.exists():
        return mt.usage("No log here yet.", "Run: python3 mentor_log.py init --dir {} --practice {} --start DATE".format(a.dir, a.practice))
    log, d = json.loads(path.read_text(encoding="utf-8")), day(a.date)
    e, key = log["entries"], d.isoformat()
    if amend and key not in e:
        return fail("date", "{} is not written down yet. Use checkin for a new day.".format(key), "Run checkin for that date.")
    if not amend and key in e:
        return fail("duplicate", '{} is already recorded as {}. Say "amend" to change it.'.format(key, e[key]["status"]),
                    "Show the day as it is recorded. Run amend only when the person asks to change it.")
    if d < day(log["start"]):
        return fail("date", "{} is before the start date {}.".format(key, log["start"]), "Check the date, then run checkin again.")
    filled, at = [], day(max(e)) + datetime.timedelta(days=1) if e else day(log["start"])
    while at < d:  # the days since the last entry, written down plainly
        e[at.isoformat()] = {"status": REST if DAYS[at.weekday()] in log.get("rest", []) else NOT_DONE}
        filled.append("{} {}".format(at.isoformat(), e[at.isoformat()]["status"]))
        at += datetime.timedelta(days=1)
    e[key] = dict(words(a), status=DONE if a.status == "done" else NOT_DONE)
    save(path, log)
    print("Recorded {}: {}.".format(key, e[key]["status"]))
    if filled:
        print("Also written down: {}.".format(", ".join(filled)))
    print("\n".join(status_lines(log)))
    if e[key].get("next"):
        print("Tomorrow's hardest important task: {}".format(e[key]["next"]))
    print("NEXT: Say what was kept, in these words. " + ("Ask one neutral question about what got in the way, then go straight to today." if filled else
                                                        "Name tomorrow's hardest important task if it is not written down yet."))
    return 0


def cmd_status(a):
    path = log_path(a)
    if not path or not path.exists():
        return mt.usage("No single log found here. Name it with --practice.", "Run: python3 mentor_log.py status --dir DIR --practice P")
    print("\n".join(status_lines(json.loads(path.read_text(encoding="utf-8")))))
    print("NEXT: Say these numbers as they are. Lead with days done.")
    return 0


def cmd_week(a):
    path = log_path(a)
    if not path or not path.exists():
        return mt.usage("No single log found here. Name it with --practice.", "Run: python3 mentor_log.py week --dir DIR --practice P")
    e = json.loads(path.read_text(encoding="utf-8"))["entries"]
    if not e:
        print("Nothing is written down yet.")
    else:
        end = day(a.ending) if a.ending else day(max(e))
        span = [(end - datetime.timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
        for d in span:
            if d in e:
                print("{} {}: {}{}".format(d, DAYS[day(d).weekday()], e[d]["status"], ". " + e[d]["note"] if e[d].get("note") else ""))
        got = [e[d]["status"] for d in span if d in e]
        if got.count(DONE):
            print("These seven days: {} done of {}{}.".format(got.count(DONE), len(got) - got.count(REST), ", {} rest days".format(got.count(REST)) if got.count(REST) else ""))
    print("NEXT: Ask what was done, what was missed and why, and one change for the next seven days.")
    return 0


def cmd_tally(a):
    folder = Path(a.dir)
    path = folder / "log-asks.json"
    ignore_file(folder)
    folder.mkdir(parents=True, exist_ok=True)
    log = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"version": 1, "practice": "asks", "start": day(a.date).isoformat(), "rest": [], "entries": {}, "asks": {}}
    log["asks"][a.id] = {"result": a.result, "date": day(a.date).isoformat()}
    save(path, log)
    print("Recorded {}: {}.".format(a.id, a.result))
    print("\n".join(status_lines(log)))
    print("NEXT: Say the count as it is. A no is an ask made. Ask which ask comes next.")
    return 0


def cmd_page(a):
    path = log_path(a)
    if not path or not path.exists():
        return mt.usage("No single log found here. Name it with --practice.", "Run: python3 mentor_log.py page-json --dir DIR --practice P --out FILE --business NAME")
    log = json.loads(path.read_text(encoding="utf-8"))
    e = log["entries"]
    done = [d for d in sorted(e) if e[d]["status"] == DONE]
    if not done:
        return fail("empty", "No day is recorded as done yet, so there is no page to make.", "Make the page after the first done day.")
    t = (lambda s: ES.get(s, s)) if a.lang == "es" else (lambda s: s)
    last, start = day(max(e)), day(log["start"])
    week = [e.get((last - datetime.timedelta(days=i)).isoformat(), {}).get("status") for i in range(7)]
    history = []  # the running total at the end of each seven days, so its last number is the total now
    for d in sorted(e):
        i = (day(d) - start).days // 7
        history += [history[-1] if history else 0] * (i + 1 - len(history))
        history[i] += e[d]["status"] == DONE
    rows = [[d, t(e[d]["status"]) + (". " + e[d]["note"] if e[d].get("note") else ""),
             "; ".join(x for x in ((t("Tomorrow") + ": " + e[d]["next"]) if e[d].get("next") else "", e[d].get("amount", ""),
                                   ("declaration " + e[d]["declaration"]) if e[d].get("declaration") else "") if x)] for d in sorted(e, reverse=True)]
    figures = [{"label": t("Days done"), "value": len(done), "note": "{} {}".format(t("since"), log["start"])}]
    if len(e) >= 7 and week.count(DONE):
        figures.append({"label": t("Last 7 days"), "value": "{} {} 7".format(week.count(DONE), t("of"))})
    page = {"tool": TITLES.get(log["practice"], "Check-ins"), "business": a.business, "language": a.lang, "date": last.isoformat(),
            "headline": "{} {} {}.".format(len(done), t("days done since"), log["start"]), "lede": t("One line a day. Days done only ever go up."),
            "tone": "calm", "figures": figures,
            "picture": {"block": "scores", "scores": [{"name": t("Days done"), "now": len(done), "better": "higher", "unit": t("days"), "history": history[-53:]}]},
            "sections": [{"block": "table", "title": t("Check-in log"), "columns": [t("Date"), t("What happened"), t("Note")], "rows": rows[:200]}]}
    Path(a.out).write_text(json.dumps(page, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Wrote {}.".format(a.out))
    print("NEXT: " + mt.tell("Run: python3 show_page.py check {0}, then build it as \"{1}.html\".".format(a.out, page["tool"])))
    return 0


def main(argv):
    if argv and argv[0] == "version":
        print(VERSION)
        print("NEXT: Compare this with the version in SKILL.md; when they differ, set up this tool on this computer again.")
        return 0
    ap = argparse.ArgumentParser(prog="mentor_log.py", add_help=False)
    sub = ap.add_subparsers(dest="cmd")
    for name in ("init", "checkin", "amend", "status", "week", "tally", "page-json"):
        p = sub.add_parser(name, add_help=False)
        p.add_argument("--dir", required=True)
        if name != "tally":
            p.add_argument("--practice", required=name in ("init", "checkin", "amend"))
        if name == "init":
            p.add_argument("--start", required=True)
            p.add_argument("--rest", default="")
            p.add_argument("--skips", type=int, default=2)
        if name in ("checkin", "amend"):
            p.add_argument("--date", required=True)
            p.add_argument("--status", required=True, choices=("done", "missed"))
            p.add_argument("--words-file")
        if name == "week":
            p.add_argument("--ending")
        if name == "tally":
            p.add_argument("--id", required=True)
            p.add_argument("--result", required=True, choices=("asked", "yes", "no", "waiting"))
            p.add_argument("--date", required=True)
        if name == "page-json":
            p.add_argument("--out", required=True)
            p.add_argument("--business", required=True)
            p.add_argument("--lang", choices=("en", "es"), default="en")
    try:
        a = ap.parse_args(argv)
        if not a.cmd:
            raise SystemExit
        return {"init": cmd_init, "checkin": cmd_checkin, "amend": lambda x: cmd_checkin(x, True), "status": cmd_status, "week": cmd_week,
                "tally": cmd_tally, "page-json": cmd_page}[a.cmd](a)
    except (SystemExit, ValueError) as err:
        return mt.usage("That command was not understood{}.".format(": " + str(err) if isinstance(err, ValueError) else ""),
                        "Run: python3 mentor_log.py init, checkin, amend, status, week, tally, page-json or version. Dates are written 2027-01-04.")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
