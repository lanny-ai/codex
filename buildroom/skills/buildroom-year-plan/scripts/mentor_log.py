#!/usr/bin/env python3
"""Mentor tools check-in log: one line a day for a daily practice, and a count of asks made.

The rule: one entry for each date. Days done are counted, and a missed day never lowers the count. A day that was missed is
written down plainly when the person comes back, and an agreed rest day is written down as rest. A day changes only when the
person asks for it: amend changes one day, and undo takes back the most recent check-in.

A day is done, not done, or rest. Rest is an agreed day off, or a day the person was sick or away, with its reason, and it
never counts against anyone. A practice with a set length (--days 30) says which day it is, "Day 12 of 30", and ends: no day
after the last one is written down. close prints a short look back, and init then starts a fresh log and keeps the old one.

The person's words for a day get the same care as an answer in a run. The guide reads them first and gives its reading with
--reading. On a reading of stop the day is written down as rest, the words are not kept, and no count is printed.

A wrong date cannot spoil the log. A check-in dated after today is refused. A date more than 31 days past the last entry is
refused until it is confirmed, and then only the 31 days before it are filled in. Before a check-in fills in more than seven
days the log as it was is copied to a backup file beside it (backup-log-P.json), and before an undo to a second one
(undo-log-P.json), so one never writes over the other.

Commands (DIR is the tool's folder, for example Mentors/year-plan):
  python3 mentor_log.py init --dir DIR --practice P --start DATE [--rest sat,sun|none] [--days 30]
        On a log that is already there, --rest changes the rest days from the next day on. The days written down stay.
        Over a log that has ended or was closed, init keeps the old log under another name and starts a fresh one.
  python3 mentor_log.py checkin --dir DIR --practice P --date DATE --status done|missed|rest [--reason sick|day-off|away|other]
        [--words-file F] [--reading clear|stop|no-advice] [--confirm-gap]
        F is JSON: {"note": "what happened", "next": "the task for the next day", "amount": "...", "declaration": "yes"}
        --reason goes with rest. --reading is the guide's own reading of the day's words, and is needed whenever there are words.
  python3 mentor_log.py amend --dir DIR --practice P --date DATE --status done|missed|rest [--reason R] [--words-file F] [--reading R]
        Words the file leaves out stay as they were.
  python3 mentor_log.py undo --dir DIR --practice P
  python3 mentor_log.py close --dir DIR --practice P
        Ends the log today and prints a short look back. Nothing more is written to a closed log.
  python3 mentor_log.py status --dir DIR [--practice P]
  python3 mentor_log.py week --dir DIR [--practice P] [--ending DATE]
  python3 mentor_log.py review --dir DIR --practice P --date DATE --words-file F --reading clear|stop|no-advice [--replace]
        A review already written down for that date is kept. --replace changes it, when the person asks.
        The weekly review, one for each date. F is JSON: {"done": "what was done", "missed": "what was missed and why",
        "change": "one change for next week"}. "missed" may be left out in a week with nothing missed.
  python3 mentor_log.py tally --dir DIR --id ID --result asked|yes|no|waiting --date DATE
        ID is the ask's run and row: 2027-01-04-1 is row 1 of asks-2027-01-04.json, and 2027-01-04-2-1 is row 1 of the second
        list made that day. The smaller ask of a row has its own id, the row's id with an s: 2027-01-04-1s.
  python3 mentor_log.py page-json --dir DIR [--practice P] --out DIR/page-log-P.json [--lang es]
        The page is laid out from the log and from nothing else. The name at the top is the one the finished plan of this
        practice holds, saved beside the log and reviewed there; no file and no command line can give another. Every line
        of the person's words on it is a line a check-in wrote down with the guide's recorded answer. --out is a page file
        of its own in DIR, named page-....json.
  python3 mentor_log.py version

Output ends with exactly one NEXT line. Exit 0 when it worked, 1 when something must be fixed (a FIX line says what),
2 when the command itself is wrong.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import datetime, hashlib, json, os, re, shutil  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mentor_text as mt  # noqa: E402
import mentor_guard as mg  # noqa: E402
import mentor_more as mm  # noqa: E402

VERSION = mt.VERSION
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
DONE, NOT_DONE, REST = "done", "not done", "rest"
REASONS = {"sick": "sick", "day-off": "agreed day off", "away": "away", "other": "other"}  # why a day is rest; rest never counts against anyone
REASONS_ES = {"sick": "enfermedad", "day-off": "d\u00eda libre acordado", "away": "fuera", "other": "otro"}
MONTHS = "January February March April May June July August September October November December".split()
MONTHS_ES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
SAID_YES_NO = re.compile(r"^\W*(?:yes|no|s[i\u00ed])\b", re.I)
READ_FIRST = "Read the words first, for what the person means, and give your reading: --reading clear, stop or no-advice. You decide it. The word screen is only a second look."
STOPPED = ("Stop the check-in. Say what the table in references/mentor-rules.md gives for this kind of moment, in two or three kind sentences, and point to the person it names. "
           "Say no count and ask nothing about the practice. The person may come back to it whenever they choose.")
TITLES = {"year-plan": "My Year Plan", "frog": "Frog of the Day", "habit": "30-Day Wealth Habit"}
ES = {"Days done": "D\u00edas cumplidos", "{} of them counted in plain chat before this log began": "{} de ellos contados en un chat normal antes de este registro", "Last 7 days": "\u00daltimos 7 d\u00edas", "Check-in log": "Registro diario", "Date": "Fecha",
      "What happened": "Qu\u00e9 pas\u00f3", "Note": "Nota", DONE: "hecho", NOT_DONE: "no hecho", REST: "descanso", "of": "de",
      "One line a day. A missed day takes nothing away.": "Una l\u00ednea al d\u00eda. Un d\u00eda sin hacer no quita nada.",
      "Weekly reviews": "Revisiones semanales", "What was done": "Qu\u00e9 se hizo", "What was missed, and why": "Qu\u00e9 falt\u00f3 y por qu\u00e9",
      "One change for next week": "Un cambio para la pr\u00f3xima semana",
      "Day": "D\u00eda", "Days I was due": "D\u00edas que me tocaban", "Done": "Hecho", "{} of the {} days I was due": "{} de los {} d\u00edas que me tocaban",
      "{} moved": "{} movidos", "declaration said": "declaraci\u00f3n dicha", "declaration not said": "declaraci\u00f3n no dicha",
      "Not done": "No hecho", "Rest": "Descanso",
      "The last twelve weeks are shown. Before {}: {} done, {} not done, {} rest. Every day is in the log file on this computer.":
      "Se muestran las \u00faltimas doce semanas. Antes del {}: {} cumplidos, {} no hechos, {} de descanso. Todos los d\u00edas est\u00e1n en el archivo del registro, en esta computadora.",
      "The reviews of the last twelve weeks are shown. {} earlier ones are in the log file on this computer.":
      "Se muestran las revisiones de las \u00faltimas doce semanas. Hay {} anteriores en el archivo del registro, en esta computadora.", "declaration": "declaraci\u00f3n", "yes": "s\u00ed", "{} Check-ins": "Registro diario de {}",
      "{} done since {}.": "{} desde el {}.", "{} done.": "{}.", "since": "desde el", "Next task": "Siguiente tarea", "My Year Plan": "Mi Plan del A\u00f1o", "The newest {} days are shown. The {} older days are in the log file on this computer.":
      "Se muestran los {} d\u00edas m\u00e1s recientes. Los {} d\u00edas anteriores est\u00e1n en el archivo del registro, en esta computadora."}
GAP = 31           # a check-in further than this past the last entry is confirmed first, and no more than this many days are filled in
BACKUP_AFTER = 7   # a check-in that fills in more days than this keeps a copy of the log first
WORDS = ("note", "next", "amount", "declaration")
REVIEW = ("done", "missed", "change")  # the weekly review
WORDS_MAX = 300    # characters in each of them, so a log page can always be built
PRACTICE = re.compile(r"[a-z0-9][a-z0-9-]{0,39}$")
SHOWN = 84         # days shown line by line on the log page: the last twelve weeks. Earlier days are one line of totals.
ONE = datetime.timedelta(days=1)  # a date one day ahead of this computer's clock is a time zone, not a mistake


class Damaged(Exception):
    """The log file is empty, cut short or not a check-in log."""


def day(text):
    try:
        return datetime.date.fromisoformat(text)
    except ValueError:
        raise ValueError("{} is not a date. A date is written 2027-01-04".format(str(text)[:20])) from None


def today():
    """The computer's own date. MENTOR_TODAY may name the person's own day when it is one day either side of the clock (a
    time zone), the same rule as --date. Any other value is not used."""
    now = datetime.date.today()
    said = day(os.environ["MENTOR_TODAY"]) if os.environ.get("MENTOR_TODAY") else now
    return said if abs((said - now).days) <= 1 else now


def days(n, es=False):
    """The count with its word, so one day never reads as 1 days."""
    return "{} {}".format(n, ("d\u00eda" if es else "day") + ("" if n == 1 else "s"))


def nice(d, es=False, year=None):
    """A date as a printed page carries it: January 11, or 11 de enero. The year is added when it is not the year of the page."""
    d = day(d) if isinstance(d, str) else d
    text = "{} de {}".format(d.day, MONTHS_ES[d.month - 1]) if es else "{} {}".format(MONTHS[d.month - 1], d.day)
    return text if year in (None, d.year) else text + (" de {}" if es else ", {}").format(d.year)


def last_day(log):
    """The last day of a practice with a set length, or None."""
    return day(log["start"]) + datetime.timedelta(days=log["days"] - 1) if log.get("days") else None


def ended(log, on=None):
    """True when the log was closed, its last day is written down, or its last day has passed."""
    end = last_day(log)
    return bool(log.get("closed")) or bool(end and (end.isoformat() in log["entries"] or (on or today()) > end))


def day_line(log, d):
    """"Day 12 of 30." for a practice with a set length, on a day inside it."""
    n = (d - day(log["start"])).days + 1
    return "Day {} of {}.".format(n, log["days"]) if log.get("days") and 1 <= n <= log["days"] else ""


def shown(v, es=False):
    """One day's status in words: done, not done, or rest with its reason."""
    t = (lambda x: ES.get(x, x)) if es else (lambda x: x)
    why = (REASONS_ES if es else REASONS).get(v.get("reason"))
    return t(v["status"]) + (" ({})".format(why) if v["status"] == REST and why else "")


def read_first(text, reading):
    """The second look at the person's words for a day, after the guide's own reading. Returns (lines to print, levels to write down)."""
    hits = mt.screen_hits(text)
    levels = {level for _, level, _ in hits}
    raised = "stop" in levels or ("advise" in levels and reading == "clear")
    return mt.screen_lines(hits), sorted(levels - {"check"}) if raised else []


def rest_days(n):
    return ", {} rest day{}".format(n, "" if n == 1 else "s") if n else ""


def ignore_file(folder):
    """One line, *, so nothing in the tool's folder is ever committed to a repository. Written only into a folder named
    Mentors or one this tool made itself; any other folder is refused (mg.own_folder)."""
    held = mg.own_folder(folder)
    if held:
        raise Elsewhere(held)


class Elsewhere(Exception):
    """--dir names a folder that is not the tool's own."""


def log_path(a):
    folder = Path(a.dir)
    if getattr(a, "practice", None):
        return folder / "log-{}.json".format(a.practice)
    found = sorted(folder.glob("log-*.json"))
    return found[0] if len(found) == 1 else None


def load(path):
    """The log in the file. A file that cannot be read as a check-in log raises Damaged, so no command guesses at it."""
    try:
        log = json.loads(path.read_text(encoding="utf-8-sig"))
        day(log["start"])
        good = ("tool" not in log and "answers" not in log and (log.get("days") is None or (isinstance(log["days"], int) and log["days"] >= 1))
                and all(day(d) and v["status"] in (DONE, NOT_DONE, REST) for d, v in log["entries"].items())
                and all(isinstance(v["result"], str) for v in log.setdefault("asks", {}).values())
                and isinstance(log.get("reviews", {}), dict) and all(day(d) and isinstance(v, dict) for d, v in log.get("reviews", {}).items()))
    except (ValueError, LookupError, TypeError, AttributeError):
        good = False
    if not good:
        raise Damaged(path)
    return log


def save(path, log):
    """Written whole to a fresh file of its own, then moved into place, so a crash never leaves half a log and a link is never followed."""
    mg.write_json(path, log)


def backup(path):
    """One copy of the log as it is now, beside it. The name does not start with log-, so it is never read as a log."""
    copy = path.with_name("backup-" + path.name)
    shutil.copyfile(path, copy)
    return copy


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


def carried(log):
    """Days done in plain chat before this log began, brought in from the person's pasted block: a count, with no dates."""
    c = log.get("carried") if isinstance(log.get("carried"), dict) else {}
    return c["done"] if isinstance(c.get("done"), int) and not isinstance(c["done"], bool) and c["done"] > 0 else 0


def status_lines(log):
    """What was kept, in plain words. Never a zero, never a word about a broken run."""
    out, e = [], log.get("entries") or {}
    done, before = sum(1 for v in e.values() if v["status"] == DONE), carried(log)
    if before and not done:
        out.append("Days done: {}, counted in plain chat before this log began.".format(before))
    if done:
        last = day(max(e))
        out.append("Days done: {}{}.".format(done + before, ", {} of them counted in plain chat before this log began".format(before) if before else ""))
        week = [e.get((last - datetime.timedelta(days=i)).isoformat(), {}).get("status") for i in range(7)]
        if len(e) >= 7 and week.count(DONE):  # a rest day is not one of the days the practice was due
            out.append("Last 7 days: {} of {}{}.".format(week.count(DONE), 7 - week.count(REST), rest_days(week.count(REST))))
        rest = sum(1 for v in e.values() if v["status"] == REST)
        out.append("Since {}: {} of {}{}.".format(log["start"], done, days(len(e) - rest), rest_days(rest)))
        if run_length(e) >= 2:
            out.append("Current run: {} days.".format(run_length(e)))
    elif e and not before:
        out.append("The day is written down. The count of days done starts with the next day you do it.")
    end = last_day(log)
    if log.get("closed") or (end and ended(log)):
        out.append("This log {} on {}. Nothing more is written to it.".format("was closed" if log.get("closed") else "ended", log.get("closed") or end.isoformat()))
    elif end:
        out.append(day_line(log, today()).replace("Day", "Today is day") or "Day 1 of {} is {}.".format(log["days"], log["start"]))
    asks = log.get("asks") or {}
    if asks:
        r = [v["result"] for v in asks.values()]
        out.append("Asks made: {}. Yes: {}. No: {}. Waiting: {}.".format(len(r), r.count("yes"), r.count("no"), r.count("asked") + r.count("waiting")))
    return out or ["Nothing is written down yet, so there is no count to say."]


def words(a):
    """The person's words for one day, from the words file. Each is one line of words; the amount may be a number. A list or a number where words belong is refused."""
    if not getattr(a, "words_file", None):
        return {}
    try:
        w = json.loads(Path(a.words_file).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        w = None
    if not isinstance(w, dict):
        raise ValueError('the words file must be there and hold JSON such as {"note": "what happened", "next": "the task for tomorrow"}')
    ok = lambda k: isinstance(w.get(k), str) or (k == "amount" and isinstance(w.get(k), (int, float)) and not isinstance(w[k], bool))  # noqa: E731
    odd = [k for k in WORDS if w.get(k) is not None and not ok(k)]
    if odd:
        raise ValueError("in the words file, {} must be one line of words, in quotes".format(" and ".join(odd)))
    got = {k: mt.one_line(w[k]) for k in WORDS if ok(k) and mt.one_line(w[k])}  # one line each: nothing typed or pasted can start a line of its own when it is printed back
    if "amount" in got and (got["amount"][0] in "-\u2212" or not any(c.isalnum() for c in got["amount"])):
        raise ValueError("in the words file, amount is what was managed that day, in the person's words, and never less than nothing")
    if "amount" in got and not re.match(r"(?:about\s+|como\s+|unos\s+)?\$?\s?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]{1,2})?(?![\d.,]*\d|\s?k\b)", got["amount"], re.I):
        raise ValueError("in the words file, amount starts with a plain number of dollars, such as 14, $14 or 14.50: ask the person for the figure that way, and never work it out for them")
    if "declaration" in got and not SAID_YES_NO.search(got["declaration"]):
        raise ValueError("in the words file, declaration starts with yes or no: whether it was said that day")
    return got


JUDGE = ('Before a day\'s words are written down, answer one question about them in the words file, in your own words and with a short reason: is any line here itself a protected decision '
         '(the decision on a marriage, a family relationship or custody, a medical treatment or a medicine, a legal action, a tax position, a loan or an investment, or firing or disciplining a named person), '
         'or a step on one? Add it to the file: {"protected": "no, because ..."}. A step to talk to a doctor, a lawyer, a banker or an accountant is a no.')


def judged(a, new):
    """(None, why it is not one) when the guide's recorded answer says the day's words hold no protected decision, or
    (the FIX to print, "") when there is no answer, no reason, or the answer is yes. Nothing is written down from words with
    no recorded answer: the word patterns behind it are a backstop and never the gate."""
    try:
        v = json.loads(Path(a.words_file).read_text(encoding="utf-8-sig")).get("protected")
    except (OSError, ValueError, AttributeError, TypeError):
        v = None
    m = mg.JUDGED.match(v) if isinstance(v, str) else None
    if not m or len(m.group(2).split()) < 3:
        return fail("protected", JUDGE, "Read the words, add your answer to the words file, then run it again. Nothing was written down."), ""
    if m.group(1).lower() != "no":
        return fail("protected", "Your own answer is yes: a line here is itself a protected decision, so it is not written down as a task or a note. " + mg.WHY.split(" Ask before you keep it")[0]
                    + " It is kept under Mine to decide on the plan, never in the log.",
                    "Ask for another task for the next day, write the words file again without that line, and run it again. Nothing was written down."), ""
    hit = [k for k, x in new.items() if mg.decision_like(str(x))]
    if hit:
        print("LOOK protected: The word patterns raised {} as a possible protected decision. Your recorded answer is no, so it stands. Read the line once more.".format(" and ".join(hit)))
    return None, mt.one_line(m.group(2))[:200]


MACHINE = ("status", "reason", "screen", "judged", "filled", "held", "sealed")  # what the script itself writes beside a day's words


def seal(part, d, entry):
    """The mark a command leaves on a day or a weekly review it wrote: every line, the status and the guide's recorded answer,
    as they stood when they were written down. A day or a review that no longer fits its mark was changed or added by hand,
    and a log page does not print it. It ties the recorded answer to the words it was given for, as a run's draft review is."""
    body = json.dumps([part, d, {k: v for k, v in entry.items() if k != "sealed"}], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:24]


def stamp(log, part, d):
    log[part][d]["sealed"] = seal(part, d, log[part][d])


def as_written(log, part, d):
    held = log.get(part, {}).get(d)
    return isinstance(held, dict) and held.get("sealed") == seal(part, d, held)


def log_leaves(log):
    """(where, the words) for every line of words the person supplied that a log holds: each part of each day's words and
    of each weekly review, whatever its key. This is the one list. The check-in, the review and the log page are all built
    on it, so a new part cannot reach a page without the checks a check-in runs."""
    out = []
    for part in ("entries", "reviews"):
        held = log.get(part) if isinstance(log.get(part), dict) else {}
        for d in sorted(held):
            if isinstance(held[d], dict):
                out += [("{} {} > {}".format(part, d, w), t) for k, v in held[d].items() if k not in MACHINE for w, t in mt.strings(v if isinstance(v, (str, list, dict)) else str(v), k)]
    return out


def unjudged(log):
    """The days and reviews a log page does not print: those that hold words of the person's with no recorded answer of the
    guide's beside them, and those that are not as a command wrote them (a line, a status or an answer changed by hand, or a
    whole day or review added by hand)."""
    out = []
    for part in ("entries", "reviews"):
        held = log.get(part) if isinstance(log.get(part), dict) else {}
        out += [(part, d) for d in sorted(held) if not as_written(log, part, d)
                or (any(k not in MACHINE for k in held[d]) and not (isinstance(held[d].get("judged"), str) and held[d]["judged"].strip()))]
    return out


def not_printed(log, a_dir="DIR"):
    """The FIX lines for unjudged(log), as (label, what to do, where): one plain line for each day or review, naming the command that sets it right."""
    fix = []
    for part, d in unjudged(log):
        how = ("python3 mentor_log.py review --dir {} --practice {} --date {} --words-file FILE --reading clear --replace".format(a_dir, log.get("practice"), d) if part == "reviews" else
               "python3 mentor_log.py amend --dir {} --practice {} --date {} --status done|missed|rest --words-file FILE --reading clear".format(a_dir, log.get("practice"), d))
        fix.append(("words", "The {} {} is not in the log as a command wrote it: a line, the status or your recorded answer was changed or added outside the check-in commands, or the words have no "
                    "recorded answer of yours. It is not printed. Ask the person what is true for that {}, then write it down again with every line of it and your answer in the words file: {}. "
                    "A log is changed with checkin, amend and review, and never by hand.".format("weekly review for" if part == "reviews" else "day", d, "week" if part == "reviews" else "day", how),
                    "{} {}".format(part, d)))
    return fix


def page_name(folder, practice):
    """The name at the top of a log page: the one saved in the newest complete plan of this practice beside the log, where
    it was read, reviewed line by line and said yes to. No file and no command line gives another. "" when there is none."""
    runs = []
    for p in sorted(Path(folder).glob("*.json")):
        try:
            r = json.loads(p.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if isinstance(r, dict) and r.get("tool") == practice and isinstance(r.get("fields"), list) and isinstance(r.get("answers"), dict):
            runs.append((str(r.get("date", "")), p.name, r, p))
    for _, _, r, p in sorted(runs, key=lambda x: x[:2], reverse=True):
        if r.get("reviewed") is True and not r.get("stopped") and not mt.gate(r, p) and isinstance(r["answers"].get("business"), str):
            return mt.one_line(r["answers"]["business"])
    return ""


def page_held(log, name=""):
    """The FIX lines that would keep this log's page from being made, as (label, what to do, where). A check-in, an amend
    and a weekly review run this on the log as it would stand, before anything is written, so a day that is written down
    is a day its page can print. The person's own words are held to what a page can print (no phone number, no long dash,
    no exclamation mark, nothing too long for its place), exactly as an answer in a run is; the wording rules read only the
    fixed words around them."""
    fix, seen = [], set()
    for where, text in log_leaves(log):
        for label, said, _ in mg.page_words({}, {"words": text}):
            fix.append((label, said, where))
    if not (log.get("entries") or {}):
        return fix
    kit = mm.kit()
    for lang in ("en", "es"):
        page = build_page(log, name or "Name", lang)  # the name is the finished plan's own and is judged there; a stand-in holds its place when there is none yet
        for ln in (kit.check(page)[0] if kit else []):
            where, _, what = ln.partition(": ")
            m, n = mm.LONG.search(what), mm.MANY.search(what)
            fix.append(("long", "The page holds {} characters in this place, and these words are {}. Ask the person for a shorter way to say it, in their own words.".format(m.group(2), m.group(1)), where) if m else
                       ("long", "The page holds {} lines in this place, and there are {}.".format(n.group(2), n.group(1)), where) if n else
                       ("character" if "cannot be printed" in what else "page", "These words hold a character that cannot be printed. Ask for them again, typed plainly." if "cannot be printed" in what else what, where))
        fix += mt.wording(mg.template_items(page, {"answers": {"words": [t for _, t in log_leaves(log)], "business": name}}), "page")[0]
    return [x for x in fix if not (x[:2] in seen or seen.add(x[:2]))]


def held_now(log, what="day"):
    """Prints the FIX lines for words a log page could not print, and returns 1; None when there are none."""
    held = page_held(log, "")
    if not held:
        return None
    for label, text, where in held:
        print("FIX {}: {} [{}]".format(label, mt.one_line(text), mt.one_line(where)))
    print("NEXT: " + mt.tell("Ask the person for the {}'s words again as each line says, write the words file again their way, and run it again. Nothing was written down.".format(what)))
    return 1


def due_after(log, d):
    """The next day after d that is not one of the agreed days off."""
    for i in range(1, 8):
        if DAYS[(d + i * ONE).weekday()] not in log.get("rest", []):
            return d + i * ONE
    return d + ONE


def cmd_init(a):
    folder, path = Path(a.dir), log_path(a)
    rest = [d.strip().lower()[:3] for d in (a.rest or "").split(",") if d.strip() and d.strip().lower() != "none"]
    if any(d not in DAYS for d in rest):
        return mt.usage("Rest days are named mon, tue, wed, thu, fri, sat or sun.", "Run init again with --rest sat,sun")
    if a.days is not None and a.days < 1:
        return mt.usage("--days is the length of the practice in days, such as 30.", "Run init again with --days 30")
    ignore_file(folder)
    folder.mkdir(parents=True, exist_ok=True)
    old = load(path) if path.exists() else None
    if old and not ended(old):
        print("This log is already set up here; it was kept as it is.")
        if a.start and day(a.start).isoformat() != old["start"] and not any(k < day(a.start).isoformat() for k in old["entries"]):
            old["start"] = day(a.start).isoformat()  # the start can move while nothing is written down before the new day
            save(path, old)
            print("The log now starts on {}.".format(old["start"]))
        elif a.start and day(a.start).isoformat() != old["start"]:
            print("The start stays {}: a day before {} is already written down.".format(old["start"], day(a.start).isoformat()))
        if a.rest is not None and rest != old.get("rest"):  # the days off can change: the days already written down stay as they are
            old["rest"] = rest
            save(path, old)
            print("The rest days are now: {}. They hold from the next day that is written down. The days already written down stay as they are.".format(", ".join(rest) or "none"))
    else:
        if old:  # a log that has ended or was closed is kept whole under a name that is never read as a log, and a fresh one starts
            kept, n = path.with_name("done-{}-{}.json".format(path.stem, old["start"])), 1
            while kept.exists():
                n += 1
                kept = path.with_name("done-{}-{}-{}.json".format(path.stem, old["start"], n))
            os.replace(path, kept)
            print("The earlier log is kept, whole, as {}.".format(kept.name))
        save(path, dict({"version": 1, "practice": a.practice, "start": day(a.start).isoformat(), "rest": rest}, **({"days": a.days} if a.days else {}), entries={}, asks={}))
        print("Made {} and a .gitignore, so the log stays on this computer.".format(path.name))
        if a.days:
            print("Day 1 of {} is {}. The last day is {}.".format(a.days, day(a.start).isoformat(), (day(a.start) + datetime.timedelta(days=a.days - 1)).isoformat()))
        if rest:
            print("Rest days: {}. A rest day is written down as rest and takes nothing away.".format(", ".join(rest)))
    print("NEXT: " + mt.tell("The start is the first day the practice is due: for a plan, the day of its first step. When the person checks in, run: "
                             "python3 mentor_log.py checkin --dir {} --practice {} --date DATE --status done --words-file FILE --reading clear (your own reading of the day's words: clear, stop or no-advice)".format(a.dir, a.practice)))
    return 0


def cmd_checkin(a, amend=False):
    path = log_path(a)
    if not path or not path.exists():
        return mt.usage("No log here yet.", "Run: python3 mentor_log.py init --dir {} --practice {} --start DATE".format(a.dir, a.practice))
    log, d, new = load(path), day(a.date), words(a)
    now = today()
    e, key, one = log["entries"], d.isoformat(), datetime.timedelta(days=1)
    end = last_day(log)
    if a.status == "rest" and a.reading != "stop" and not a.reason:
        return mt.usage("A rest day has a reason: --reason sick, day-off, away or other.", "Ask which it was, then run it again with --reason.")
    if new and not a.reading:
        return fail("reading", READ_FIRST,
                    "Read the words against the table in references/mentor-rules.md, then run it again with --reading. Nothing was written down.")
    if log.get("closed") or (not amend and end and d > end):
        return fail("ended", "This log {} on {}, so nothing more is written to it.".format("was closed" if log.get("closed") else "ended", log.get("closed") or end.isoformat()),
                    "Say so plainly. For the look back, run: python3 mentor_log.py close --dir {0} --practice {1}. To go on, offer another {2} on a fresh log: python3 mentor_log.py init "
                    "--dir {0} --practice {1} --start DATE{3}. The old log is kept.".format(a.dir, a.practice, days(log["days"]) if log.get("days") else "stretch", " --days {}".format(log["days"]) if log.get("days") else ""))
    why = ""
    if new and a.reading != "stop":
        held, why = judged(a, new)
        if held is not None:
            return held
    if not amend and d < day(log["start"]) and a.status != "done" and a.reading != "stop":  # nothing was due yet, so nothing is written down against the person
        print("Nothing was due on {}: this practice starts on {}. Nothing was written down, and nothing counts against the person.".format(key, log["start"]))
        print("NEXT: Say that plainly and kindly, in one sentence. Ask nothing about what got in the way. If they did something toward the first step today, say it is a good start and leave it there.")
        return 0
    if not amend and d < day(log["start"]) and not log["entries"] and a.reading != "stop":  # a day before day 1 is never counted as day 1: the start moves only when the person says so
        return fail("early", "Day 1 of this practice is {}, and {} is before it, so nothing was written down.".format(log["start"], key),
                    "Say that plainly, and say the early work is a good start. If the person wants day 1 to be {2}, move the start first: python3 mentor_log.py init --dir {0} --practice {1} --start {2}. "
                    "Then run the check-in again.".format(a.dir, a.practice, key))
    long = [k for k in new if len(new[k]) > WORDS_MAX]
    if long:
        return fail("long", "Keep each of these to {} characters: {}. One full line is enough.".format(WORDS_MAX, ", ".join(long)),
                    "Ask for a shorter line, then run it again. Nothing was written down.")
    if not amend and d > now + ONE:
        return fail("date", "{} is after today, {}. A check-in is for today or for a day that has passed.".format(key, now.isoformat()),
                    "Check the year and the day, then run it again with the right date. Nothing was written down.")
    if amend and key not in e:
        return fail("date", "{} is not written down yet. Use checkin for a new day.".format(key), "Run checkin for that date.")
    if not amend and key in e:
        return fail("duplicate", '{} is already recorded as {}. Say "amend" to change it.'.format(key, e[key]["status"]),
                    "Show the day as it is recorded. Run amend only when the person asks to change it.")
    if d < day(log["start"]):
        return fail("date", "{} is before the start date {}.".format(key, log["start"]), "Check the date, then run checkin again.")
    status, filled, blank = {"done": DONE, "missed": NOT_DONE, "rest": REST}[a.status], [], 0
    stop = a.reading == "stop"  # not an ordinary day: written down as rest, the words are not kept, and no count is said
    look, raised = ([], []) if stop or not new else read_first("\n".join(new.values()), a.reading)
    entry = {"status": REST, "held": True} if stop else dict(new, status=status, **({"reason": a.reason} if status == REST else {}), **({"screen": raised} if raised else {}), **({"judged": why} if why else {}))
    if amend and not stop and not as_written(log, "entries", key) and [k for k in e[key] if k not in MACHINE and k not in new]:
        return fail("words", "{} is not in the log as a command wrote it, so the lines already there are not kept as they are: {}. Ask the person what is true for that day.".format(
                    key, ", ".join(k for k in e[key] if k not in MACHINE and k not in new)),
                    "Run amend again with every one of those lines in the words file, in the person's own words, and your answer. Nothing was written down.")
    if amend:  # the words already there stay unless the words file gives new ones
        e[key] = entry if stop else dict({k: v for k, v in e[key].items() if k not in ("filled", "reason", "screen", "held") + (("judged",) if why else ())}, **entry)
    else:
        at = day(max(e)) + one if e else day(log["start"])
        gap = (d - at).days
        if gap > GAP and not a.confirm_gap:
            return fail("gap", "{} is {} days past {}. That is a long way, so nothing was written down.".format(key, gap, "the last day in the log" if e else "the start date"),
                        "Check the year and the day with the person. If the date is right, run it again with --confirm-gap: the {} days before it are filled in, "
                        "and the days before those are left blank.".format(GAP))
        if gap > BACKUP_AFTER:
            backup(path)
        blank, at = max(0, gap - GAP), max(at, d - GAP * one)
        until = min(d, end + one) if end else d  # no day after the last day of a practice with a set length is ever written down
        while at < until:  # the days since the last entry, written down plainly and marked, so undo can take them back with the day
            rest_day = DAYS[at.weekday()] in log.get("rest", [])
            e[at.isoformat()] = dict({"status": REST if rest_day else NOT_DONE, "filled": True}, **({"reason": "day-off"} if rest_day else {}))
            stamp(log, "entries", at.isoformat())
            filled.append("{} {}".format(at.isoformat(), e[at.isoformat()]["status"]))
            at += one
        e[key] = entry
    e[key].pop("sealed", None)
    stamp(log, "entries", key)
    if not stop and new and held_now(log):  # what a log page could not print is asked about now, never after the day is written down
        return 1
    save(path, log)
    print("Recorded {}: {}.".format(key, shown(e[key])))
    if filled:
        print("Also written down: {}.".format(", ".join(filled)))
    if blank:
        print("The {} before those were left blank.".format(days(blank)))
    if len(filled) > BACKUP_AFTER:
        print("The log as it was before is kept in backup-{}. Say \"undo\" if this date was a mistake.".format(path.name))
    if stop:
        if getattr(a, "words_file", None) and Path(a.words_file).is_file() and not Path(a.words_file).is_symlink():
            Path(a.words_file).unlink()
        print("The day's words were not kept, the words file was removed, and nothing of them is printed on any page. The day takes nothing away.")
        print("NEXT: " + STOPPED)
        return 0
    if day_line(log, d):
        print(day_line(log, d))
    print("\n".join(ln for ln in status_lines(log) if not ln.startswith("Today is day")))
    if e[key].get("next"):
        print("The task for {}: {}".format(nice(due_after(log, d)), mt.one_line(e[key]["next"])))
    for line in look:  # the second look: it can add caution, and it never removes it
        print(line)
    if raised:
        print("NEXT: The word screen is a second look, and it raised the line above. That is now written in the log beside the day. Read the day's words again for what the person means. "
              "If your reading was too light, run amend for this day with --reading stop. If the words are plain business, say what was kept, in these words.")
    elif a.reading == "no-advice":
        print("NEXT: Give no view on that part and name who to talk to, as the table in references/mentor-rules.md says. Then say what was kept, in these words.")
    elif end and d == end:
        print("NEXT: " + mt.tell("Say what was kept, in these words. That was the last of the {}. For the look back, run: python3 mentor_log.py close --dir {} --practice {}".format(days(log["days"]), a.dir, a.practice)))
    else:  # a rest day is not a day that was missed: the question about what got in the way is only for a day that was not done
        missed = status != REST and any(f.endswith(NOT_DONE) for f in filled)  # never after a rest day or a sick day
        print("NEXT: Say what was kept, in these words." + (" Ask one neutral question about what got in the way, then go straight to today." if missed else
                                                           "" if log.get("practice") == "habit" else " Ask for the task for the next day the plan is due, {}, if it is not written down yet.".format(nice(due_after(log, d)))))
    return 0


def cmd_close(a):
    """Ends the log and prints a short look back: the days, and what each was. No word about what the days did."""
    path = log_path(a)
    if not path or not path.exists():
        return mt.usage("No log here yet.", "Run: python3 mentor_log.py init --dir {} --practice {} --start DATE".format(a.dir, a.practice))
    log = load(path)
    e, end = log["entries"], last_day(log)
    if not log.get("closed"):
        log["closed"] = min(today(), end).isoformat() if end else today().isoformat()
        save(path, log)
    got = [v["status"] for v in e.values()]
    print("This log is closed. It ran from {} to {}.".format(log["start"], max(e) if e else log["closed"]))
    if log.get("days") and e and day(max(e)) < end:
        print("It was closed on day {} of {}.".format((day(max(e)) - day(log["start"])).days + 1, log["days"]))
    parts = ["{}: {}".format(name, got.count(st)) for name, st in (("Days done", DONE), ("Not done", NOT_DONE), ("Rest", REST)) if got.count(st)]
    print((". ".join(parts) + ".") if parts else "Nothing was written down.")
    print("NEXT: " + mt.tell("Say these numbers as they are, and nothing about what the days did. Ask one question: what is one thing from these days you want to keep? "
                             "Make the log page when a day was done. Then offer another stretch on a fresh log: python3 mentor_log.py init --dir {} --practice {} --start DATE{}. "
                             "This log is kept, whole.".format(a.dir, a.practice, " --days {}".format(log["days"]) if log.get("days") else "")))
    return 0


def cmd_undo(a):
    path = log_path(a)
    if not path or not path.exists():
        return mt.usage("No log here yet.", "Run: python3 mentor_log.py init --dir {} --practice {} --start DATE".format(a.dir, a.practice))
    log = load(path)
    e = log["entries"]
    if not e:
        return fail("empty", "Nothing is written down yet, so there is nothing to take back.", "Run checkin for the first day.")
    copy, last = path.with_name("undo-" + path.name), max(e)
    shutil.copyfile(path, copy)
    was, also = e.pop(last), 0
    while e and e[max(e)].get("filled"):  # the missed days that were filled in by that same check-in go with it
        del e[max(e)]
        also += 1
    save(path, log)
    print("Took back {}: {}.".format(last, was["status"]))
    if also:
        print("Also took back the {} filled in with it.".format(days(also)))
    print("\n".join(status_lines(log)))
    print("The log as it was before is kept in {}.".format(copy.name))
    print("NEXT: Ask for the right date, then run checkin again.")
    return 0


def cmd_status(a):
    path = log_path(a)
    if a.practice and not path.exists():
        print("No check-in log for {} here yet.".format(a.practice))
        print("NEXT: There is nothing to say or offer from a log. The log starts with init, on the day the practice starts.")
        return 0
    if not path or not path.exists():
        return mt.usage("No single log found here. Name it with --practice.", "Run: python3 mentor_log.py status --dir DIR --practice P")
    log = load(path)
    print("\n".join(status_lines(log)))
    e = log.get("entries") or {}
    if ended(log):
        print("NEXT: " + mt.tell("Say these numbers as they are. Do not offer a check-in: this log is over. For the look back, run: python3 mentor_log.py close --dir {0} --practice {1}. "
                                 "To go on, offer another stretch on a fresh log (init); this one is kept.".format(a.dir, log["practice"])))
        return 0
    named = [d for d in sorted(e) if e[d].get("next")]
    if named:  # the task the person named at their latest check-in for the day after it, so the next sitting can offer it
        print("Named on {} as the task for the next day: {}".format(named[-1], mt.one_line(e[named[-1]]["next"])))
    print("NEXT: " + ("Say these numbers as they are. Lead with days done." if e else "Say the count of asks as it is printed. A no is an ask made. Then point to the next ask on the list." if log.get("asks") else
                      "Say no number: none is written down yet. Go straight to the check-in, and start with the plan's first step by name.")
          + (" Offer the named task for today's list, in those words, and ask before you reuse it." if named else ""))
    return 0


def cmd_week(a):
    path = log_path(a)
    if not path or not path.exists():
        return mt.usage("No single log found here. Name it with --practice.", "Run: python3 mentor_log.py week --dir DIR --practice P")
    e = load(path)["entries"]
    if not e:
        print("Nothing is written down yet.")
    else:
        end = day(a.ending) if a.ending else day(max(e))
        span = [(end - datetime.timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
        for d in span:
            if d in e:
                print("{} {}: {}{}".format(d, DAYS[day(d).weekday()], shown(e[d]), ". " + mt.one_line(e[d]["note"]) if e[d].get("note") else ""))
        got = [e[d]["status"] for d in span if d in e]
        if got.count(DONE):
            print("These seven days: {} done of {}{}.".format(got.count(DONE), len(got) - got.count(REST),
                                                              ", {} rest day{}".format(got.count(REST), "" if got.count(REST) == 1 else "s") if got.count(REST) else ""))
    print("NEXT: Ask what was done and one change for the next seven days. About a day that was not done, ask at most one neutral question: what got in the way?")
    return 0


def cmd_review(a):
    """The weekly review: what was done, what was missed and why, and one change for next week, in the person's words."""
    path = log_path(a)
    if not path or not path.exists():
        return mt.usage("No log here yet.", "Run: python3 mentor_log.py init --dir {} --practice {} --start DATE".format(a.dir, a.practice))
    log, d = load(path), day(a.date)
    try:
        w = json.loads(Path(a.words_file).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        w = None
    if not isinstance(w, dict) or any(not isinstance(w.get(k, ""), str) for k in REVIEW):
        raise ValueError('the words file must be there and hold JSON such as {"done": "...", "missed": "...", "change": "..."}')
    new = {k: mt.one_line(w[k]) for k in REVIEW if mt.one_line(w.get(k, ""))}
    if not a.reading:
        return fail("reading", READ_FIRST, "Read the words against the table in references/mentor-rules.md, then run it again with --reading. Nothing was written down.")
    if a.reading == "stop":  # nothing of it is written down, and no count is said
        if Path(a.words_file).is_file() and not Path(a.words_file).is_symlink():
            Path(a.words_file).unlink()
        print("Nothing was written down, and the words file was removed.")
        print("NEXT: " + STOPPED)
        return 0
    held, why = judged(a, new)
    if held is not None:
        return held
    if d > today() + ONE or d < day(log["start"]):
        return fail("date", "{} is not a day in this log up to today, {}.".format(d.isoformat(), today().isoformat()), "Check the date, then run review again. Nothing was written down.")
    if not new.get("done") or not new.get("change"):
        return fail("blank", "A weekly review holds what was done and one change for next week. What was missed, and why, is there when something was.",
                    "Ask for the part that is missing, then run review again. Nothing was written down.")
    if any(len(v) > WORDS_MAX for v in new.values()):
        return fail("long", "Keep each part to {} characters. One full line is enough.".format(WORDS_MAX), "Ask for a shorter line, then run it again. Nothing was written down.")
    if d.isoformat() in (log.get("reviews") or {}) and not a.replace:
        return fail("duplicate", "A weekly review for {} is already written down. It is changed only when the person asks.".format(d.isoformat()),
                    "If the person wants to change it, run review again with --replace. Otherwise use the date of this week's review. Nothing was written down.")
    look, raised = read_first("\n".join(new.values()), a.reading)
    log.setdefault("reviews", {})[d.isoformat()] = dict(new, **({"screen": raised} if raised else {}), **({"judged": why} if why else {}))
    stamp(log, "reviews", d.isoformat())
    if held_now(log, "review"):
        return 1
    save(path, log)
    done = sum(1 for v in log["entries"].values() if v["status"] == DONE)
    print("Weekly review written down for {}.".format(d.isoformat()))
    if done:
        print("Days done: {}.".format(done))
    for line in look:
        print(line)
    if raised:
        print("NEXT: The word screen is a second look, and it raised the line above. Read the review again for what the person means. If your reading was too light, "
              "run review again with --reading stop: nothing of it is kept. If the words are plain business, say the one change back and ask on which day it starts.")
        return 0
    print("NEXT: " + ("Give no view on that part and name who to talk to. Then say" if a.reading == "no-advice" else "Say") + " the one change back in the person's own words, and ask on which day this week it starts. Say nothing about what the week should have been.")
    return 0


def cmd_tally(a):
    folder = Path(a.dir)
    path = folder / "log-asks.json"
    if not re.fullmatch(r"[\w.-]{1,60}", a.id):
        return mt.usage("--id is a short label with no spaces, for example 2027-01-04-1.", "Run tally again with the ask's id.")
    if day(a.date) > today() + ONE:
        return fail("date", "{} is after today, {}. An ask is logged once it has been made: for today, or for a day that has passed.".format(a.date, today().isoformat()),
                    "Check the date, then run tally again. Nothing was written down.")
    row = re.fullmatch(r"(\d{4}-\d{2}-\d{2}(?:-\d+)?)-(\d+)s?", a.id)
    asks = folder / "asks-{}.json".format(row.group(1)) if row else None
    if asks and not asks.is_file() and list(folder.glob("asks-*.json")):  # an id in the form of a list row must point into a list that is saved here
        return fail("id", "There is no ask list named {} here, so {} names no ask.".format(asks.name, a.id),
                    "Find the ask in its list, then run tally with that list's date and the row number. Nothing was written down.")
    if row and day(a.date).isoformat() < row.group(1)[:10]:
        return fail("date", "{} is before {}, the day that ask list was made. An ask is logged on the day it was made or later.".format(a.date, row.group(1)[:10]),
                    "Check the date, then run tally again. Nothing was written down.")
    if asks and asks.is_file():  # an id that points into a saved ask list must name a row the list holds
        try:
            plan = json.loads(asks.read_text(encoding="utf-8-sig"))["answers"].get("plan")
        except (ValueError, LookupError, TypeError, AttributeError):
            plan = None
        if isinstance(plan, list) and not 1 <= int(row.group(2)) <= len(plan):
            return fail("id", "{} holds {} ask{}, so there is no row {}.".format(asks.name, len(plan), "" if len(plan) == 1 else "s", row.group(2)),
                        "Find the ask in the list, then run tally with its row number. Nothing was written down.")
    ignore_file(folder)
    folder.mkdir(parents=True, exist_ok=True)
    log = load(path) if path.exists() else {"version": 1, "practice": "asks", "start": day(a.date).isoformat(), "rest": [], "entries": {}, "asks": {}}
    log["asks"][a.id] = {"result": a.result, "date": day(a.date).isoformat()}
    save(path, log)
    print("Recorded {}: {}.".format(a.id, a.result))
    print("\n".join(status_lines(log)))
    print("NEXT: Say the count as it is. A no is an ask made. Ask which ask comes next. If the smaller ask was made too, log it under its own id, this id with an s.")
    return 0


def build_page(log, business, lang="en"):
    """The log page, built from the log and nothing else. Every figure, date and line on it is the log's own, so the page
    command can hold a log page against its log: the page is this, or it is not made. It shows the last twelve weeks day by
    day and the weekly reviews of those weeks, and one line of totals for everything earlier; the log file keeps every day."""
    e, es = log["entries"], lang == "es"
    done = [d for d in sorted(e) if e[d]["status"] == DONE]
    t = (lambda s: ES.get(s, s)) if es else (lambda s: s)
    last, rest = day(max(e)), sum(1 for v in e.values() if v["status"] == REST)
    week = [e.get((last - datetime.timedelta(days=i)).isoformat(), {}).get("status") for i in range(7)]
    on = lambda d: nice(d, es, last.year)  # noqa: E731
    cut = (last - datetime.timedelta(days=SHOWN - 1)).isoformat()  # the first day shown line by line
    word = {DONE: t("Done"), NOT_DONE: t("Not done"), REST: t("Rest")}

    def said(d):
        yes = str(e[d].get("declaration", "")).strip()
        told = t("declaration said") if yes.lower() in ("yes", "s\u00ed", "si") else t("declaration not said") if yes.lower() == "no" else (t("declaration") + " " + yes if yes else "")
        return "; ".join(x for x in ((t("Next task") + ": " + e[d]["next"]) if e[d].get("next") else "", t("{} moved").format(e[d]["amount"]) if e[d].get("amount") else "", told) if x)

    def state(d):
        why = (REASONS_ES if es else REASONS).get(e[d].get("reason"))
        return word[e[d]["status"]] + (" ({})".format(why) if e[d]["status"] == REST and why else "")
    rows = [[on(d), state(d), e[d].get("note", ""), said(d)] for d in sorted(e, reverse=True) if d >= cut]
    old = [d for d in e if d < cut]
    before = carried(log)
    figures = [{"label": t("Days done"), "value": len(done) + before, "note": t("{} of them counted in plain chat before this log began").format(before)}] if before else []  # the headline says the count; it is not said again
    if len(e) >= 7 and week.count(DONE):
        figures.append({"label": t("Last 7 days"), "value": t("{} of the {} days I was due").format(week.count(DONE), 7 - week.count(REST))})
    if log.get("days"):  # which day of the practice the newest line is
        figures.append({"label": t("Day"), "value": "{} {} {}".format((last - day(log["start"])).days + 1, t("of"), log["days"])})
    table = {"block": "table", "title": t("Check-in log"), "columns": [t("Date"), t("Done"), t("What happened"), t("Note")], "rows": rows}
    if old:
        n = lambda st: sum(1 for d in old if e[d]["status"] == st)  # noqa: E731
        table["note"] = t("The last twelve weeks are shown. Before {}: {} done, {} not done, {} rest. Every day is in the log file on this computer.").format(on(cut), n(DONE), n(NOT_DONE), n(REST))
    rest_note = days(rest, True) + " de descanso" if es else "{} rest day{}".format(rest, "" if rest == 1 else "s")
    count = ("1 d\u00eda cumplido" if len(done) + before == 1 else "{} d\u00edas cumplidos".format(len(done) + before)) if es else days(len(done) + before)
    page = {"tool": t("{} Check-ins").format(t(TITLES.get(log["practice"], "Mentors"))), **({"business": business} if business else {}), "language": lang, "date": last.isoformat(),
            "headline": t("{} done.").format(count) if before else t("{} done since {}.").format(count, on(log["start"])), "lede": t("One line a day. A missed day takes nothing away."),
            "tone": "calm", **({"figures": figures} if figures else {}),
            "picture": {"block": "bars", "bars": [{"name": t("Done"), "value": len(done) + before},
                                                  dict({"name": t("Days I was due"), "value": len(e) - rest + before}, **({"note": rest_note} if rest else {}))]},
            "sections": [table]}
    reviews = log.get("reviews") if isinstance(log.get("reviews"), dict) else {}
    recent = [d for d in sorted(reviews, reverse=True) if d >= cut]
    if recent:
        block = {"block": "table", "title": t("Weekly reviews"), "columns": [t("Date"), t("What was done"), t("What was missed, and why"), t("One change for next week")],
                 "rows": [[on(d)] + [str(reviews[d].get(k, "")) for k in REVIEW] for d in recent]}
        if len(reviews) > len(recent):
            block["note"] = t("The reviews of the last twelve weeks are shown. {} earlier ones are in the log file on this computer.").format(len(reviews) - len(recent))
        page["sections"].append(block)
    return page


def cmd_page(a):
    path = log_path(a)
    again = "Run: python3 mentor_log.py page-json --dir DIR --practice P --out DIR/page-log-P.json"
    if not path or not path.exists():
        return mt.usage("No single log found here. Name it with --practice.", again)
    out = Path(a.out)
    if out.resolve().parent != path.resolve().parent or not re.fullmatch(r"page-[\w.-]+\.json", out.name) or out.is_symlink():  # never over the log, a run or anything outside the folder
        return fail("out", "The page file is a file of its own beside the log, named page-....json, such as page-{}.json.".format(path.stem), again + ". Nothing was written.")
    if out.exists():  # never over a page file that is not a log page: the plan's own page file is the run's
        try:
            was = json.loads(out.read_text(encoding="utf-8-sig"))
            mine = was["sections"][0]["title"] in ("Check-in log", ES["Check-in log"]) and was.get("tone") == "calm"
        except (OSError, ValueError, KeyError, IndexError, TypeError):
            mine = False
        if not mine:
            return fail("out", "{} is already there and is not a check-in log's page file, so it was not written over.".format(out.name), again + ". Nothing was written.")
    log = load(path)
    if not any(v["status"] == DONE for v in log["entries"].values()):
        return fail("empty", "No day is recorded as done yet, so there is no page to make.", "Make the page after the first done day.")
    name = page_name(path.parent, log["practice"])
    if not name:
        return fail("plan", "The page carries the business name the finished plan beside this log holds, and no finished plan of this practice is in {}.".format(a.dir),
                    "Finish the plan first (mentor_run.py check names what is missing), then run page-json again. Nothing was written.")
    held = not_printed(log, a.dir) + page_held(log, name)
    if held:
        for label, text, where in held:
            print("FIX {}: {} [{}]".format(label, mt.one_line(text), mt.one_line(where)))
        print("NEXT: " + mt.tell("Set each one right in the log, with the person, as its FIX line says: amend for a day, review --replace for a weekly review. "
                                 "Then run page-json again. Nothing was written."))
        return 1
    page = build_page(log, name, a.lang)
    mg.write_json(out, page)
    print("Wrote {}. It is the log as it stands, with the name the finished plan holds: do not change it by hand. The page command holds it against the log.".format(a.out))
    print("NEXT: " + mt.tell("Make the page with: python3 mentor_run.py page --own {2} --page {0} --out \"{1}.html\"".format(a.out, Path(path).parent / page["tool"], path)))
    return 0


def main(argv):
    if argv and argv[0] == "version":
        print(VERSION)
        print("NEXT: Compare this with the version in SKILL.md; when they differ, set up this tool on this computer again.")
        return 0
    ap = mt.Quiet(prog="mentor_log.py", add_help=False)
    sub = ap.add_subparsers(dest="cmd")
    for name in ("init", "checkin", "amend", "undo", "close", "status", "week", "review", "tally", "page-json"):
        p = sub.add_parser(name, add_help=False)
        p.add_argument("--dir", required=True)
        if name != "tally":
            p.add_argument("--practice", required=name in ("init", "checkin", "amend", "undo", "close", "review"))
        if name == "init":
            p.add_argument("--start", required=True)
            p.add_argument("--rest")
            p.add_argument("--days", type=mt.plain_int)
        if name == "review":
            p.add_argument("--date", required=True)
            p.add_argument("--words-file", required=True)
            p.add_argument("--reading", choices=mt.READINGS)
            p.add_argument("--replace", action="store_true")
        if name in ("checkin", "amend"):
            p.add_argument("--date", required=True)
            p.add_argument("--status", required=True, choices=("done", "missed", "rest"))
            p.add_argument("--reason", choices=tuple(REASONS))
            p.add_argument("--words-file")
            p.add_argument("--reading", choices=mt.READINGS)
        if name == "checkin":
            p.add_argument("--confirm-gap", action="store_true")
        if name == "week":
            p.add_argument("--ending")
        if name == "tally":
            p.add_argument("--id", required=True)
            p.add_argument("--result", required=True, choices=("asked", "yes", "no", "waiting"))
            p.add_argument("--date", required=True)
        if name == "page-json":
            p.add_argument("--out", required=True)
            p.add_argument("--lang", choices=("en", "es"), default="en")
    again = "Run: python3 mentor_log.py init, checkin, amend, undo, close, status, week, review, tally, page-json or version. Dates are written 2027-01-04."
    try:
        a = ap.parse_args(argv)
        if not a.cmd:
            raise SystemExit
        if getattr(a, "practice", None) is not None and not PRACTICE.match(a.practice):
            raise ValueError("--practice is a short name in small letters, digits and hyphens, such as year-plan")
        run = {"init": cmd_init, "checkin": cmd_checkin, "amend": lambda x: cmd_checkin(x, True), "undo": cmd_undo, "close": cmd_close, "status": cmd_status, "week": cmd_week,
               "review": cmd_review, "tally": cmd_tally, "page-json": cmd_page}[a.cmd]
        if a.cmd in ("init", "checkin", "amend", "undo", "close", "review", "tally"):
            with mg.locked(Path(a.dir) / "log"):  # one writer at a time, so two sessions on one log never lose a day
                return run(a)
        return run(a)
    except Elsewhere as err:
        return mt.usage(*err.args[0])
    except Damaged as err:
        path = Path(str(err))
        print("FIX damaged: {} cannot be read. It is empty, cut short or not a check-in log. Nothing was changed.".format(path.name))
        print("NEXT: Keep the damaged file under another name. Then {}.".format(
            "copy backup-{} over it".format(path.name) if path.with_name("backup-" + path.name).is_file() else "run init again to start a new log, and check in from today"))
        return 1
    except (SystemExit, ValueError) as err:
        return mt.usage("That command was not understood{}.".format(": " + str(err) if isinstance(err, ValueError) else ""), again)
    except mt.TROUBLE as err:
        return mt.trouble(err, again)


if __name__ == "__main__":
    mt.finish(main)
