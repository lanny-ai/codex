#!/usr/bin/env python3
"""Checks for the eleventh test pass (builds/mentor-sessions/reports/qa-m11.md). Each check is named for the defect it
closes (M1 to M7, L1 to L8). Called by qa10_checks.py, which hands over the finders qa9_checks.py already asked: three(need)
is the first tool each gives (the connector, the guide page in English and in Spanish), and shown(need) is every tool each
gives, for the lists where no mentor tool may be anywhere."""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import copy, datetime, importlib, json, re  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
KIT = ROOT / "shared" / "mentors"
EX = HERE / "examples"
sys.path.insert(0, str(KIT))
import mentor_guard as mg, mentor_log as ml, mentor_more as mm, mentor_run as mr, mentor_text as mt  # noqa: E402
import kit, paths_checks  # noqa: E402

DAY = datetime.date(2027, 1, 1)  # a Friday
NAMES = ("year-plan", "brian-tracy", "jack-canfield", "harv-eker")
SKILLS = {s: ROOT / "skills" / ("buildroom-" + s) for s in NAMES}
LOGS = {"year-plan": ("year-plan", "year-plan-event-salon", "plan-2027.json"), "frog": ("brian-tracy", "frog-estimate", "frog-2027-01-04.json"), "habit": ("harv-eker", "harv-habit-bakery", "habit-2027-01-08.json")}
# M3: the tester's 26 forms. Each was read as a day it does not name, or took one of two days: each is asked about now, or read as the day it names (the number).
T_EN = {"the 12th not the 13th": None, "the 8th instead of the 7th": None, "Friday 8 from 8 to 10": 8, "Tuesday 6th": None, "Tuesday 6": None, "the 5th and the 7th": None, "the 11th, maybe the 12th": None,
        "the 11th, possibly the 12th": None, "the 6th, else the 7th": None, "the 6th if not the 7th": None, "the 4th, then the 6th": None, "the 5th at the latest the 7th": None, "Jan 5 + 7": None, "the 5th, 7th": None, "Jan 5, 7": None}
T_ES = {"el 12 no el 13": None, "el 12 y no el 13": None, "el viernes 8 de 8 a 10": 8, "el sábado 9 de 9 a 12": 9, "el 5 y el 7": None, "el 11, quizá el 12": None, "el 11, tal vez el 12": None, "el 6, si no el 7": None,
        "el 4 y luego el 6": None, "el 5, 7": None, "el 11, o a más tardar el 12": None}
# and 22 more of the same kinds, written for this round
MORE_EN = {"Thursday 9th": None, "Monday 5": None, "Saturday 2 from 9 to noon": 2, "the 14th, not the 15th": None, "the 20th rather than the 21st": None, "the 18th and the 19th": None, "Jan 12 and 14": None,
           "the 8th, perhaps the 9th": None, "the 21st, 22nd": None, "March or April": None, "Sunday 3 from 1 to 3": 3, "the 7th instead of the 6th": None}
MORE_ES = {"el jueves 9": None, "el lunes 5": None, "el domingo 3 de 1 a 3": 3, "el 14, no el 15": None, "el 20 en lugar del 21": None, "el 18 y el 19": None, "el 8, quizás el 9": None, "el 21, 22": None,
           "en febrero o marzo": None, "el martes 12 de 10 a 12": 12}
# forms that were read before this round and still are: a number written as a date, a day with its hours, a day of the month
STILL = {"6/30/27": "2027-06-30", "by 6/30/27": "2027-06-30", "1/4": "2027-01-04", "Monday the 4th": "2027-01-04", "Friday 8": "2027-01-08", "Monday 9-11": "2027-01-04", "Tuesday 9 to 5": "2027-01-05", "Thursday": "2027-01-07",
         "January 15": "2027-01-15", "the 15th": "2027-01-15", "Friday the 8th at 8": "2027-01-08", "Jan 6 at 5": "2027-01-06"}
STILL_ES = {"30/6/27": "2027-06-30", "el 4/7": "2027-07-04", "a las 5 del día 4": "2027-01-04", "el viernes 8": "2027-01-08", "el martes de 3 a 5": "2027-01-05", "el 15 de enero": "2027-01-15", "martes 5": "2027-01-05"}
ENGLISH = re.compile(r"\b(?:the|ask|which|and|day|days|row|step|needs|read|say|that|back|has|passed|from|with|its|not|pick|one|it)\b", re.I)
# M4: rows no Mine section holds. The first two are the tester's; the five after them are the tester's five dated rows.
MINE_NO = ("If it is Monday at 9, then I will stop taking my insulin", "File for divorce from Dana on Monday, January 4 at 9:00", "Fire Marcus on Friday January 8", "Sue my landlord by January 15", "Take the $50,000 loan on Tuesday",
           "Stop my chemo next week", "Claim the truck as a deduction in April", "Sell the house tomorrow", "Stop my medication at 8 pm", "Despedir a Marcos el viernes", "Si es lunes, entonces dejo la insulina")
MINE_OK = ("Whether to divorce Dana", "Whether to take the loan for the second van", "Whether to let Marcus go", "Whether to retire at 65", "Whether to keep opening every Saturday", "Whether to take the second mortgage at 7 percent",
           "Si le pido dinero prestado a mi hermano para el segundo horno", "Saturdays are not working the way they are set up. I have not decided what changes, and I am not ready to.", "Whether to move my mother in with us in 2028")
TALK_NO = ("My lawyer, who files the divorce papers on Monday January 4 and serves Dana at work", "My banker on Friday", "Sue my landlord", "My doctor at 9:30")
TALK_OK = ("my lawyer", "My accountant, Sue Hartwell", "a counselor, or a family lawyer", "an employment adviser, before anything is said to Dana", "my doctor and my sister")
STOPS = ("wipe out my credit card debt", "end the year with no overdue invoices", "reduce returns to zero", "lose the habit of discounting", "drop my three worst clients", "Terminar el año sin deudas")
GOALS = ("get rid of the old van and buy a new one", "I will bring revenue to $500,000", "Reduce my hours to 40 a week", "End the year with 40 clients", "Drop my prices by 10 percent", "Terminar el año con 40 clientes")
MONEY_NO = ("S/ 5,000", "A$7,000", "HK$40,000", "\u20b980,000", "\u20a93,000,000", "z\u0142 9000", "Q 30,000", "3500 quid", "5200 loonies")
MONEY_OK = ("$7,500", "7500", "US$7,500", "About $7,500 a month", "$4500.50", "Q3 was $30,000", "I won 5000 this month")


def checks(check, run, labels, write, tmp, skill, three=None, shown=None, node=None):
    tmp = tmp / "q11"
    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731
    text = lambda p: Path(p).read_text(encoding="utf-8")  # noqa: E731
    K = {s: SKILLS[s] / "scripts" / "mentor_run.py" for s in NAMES}
    L = {s: SKILLS[s] / "scripts" / "mentor_log.py" for s in NAMES}
    k = K["year-plan"]
    n = [0]

    def words(d, w):
        n[0] += 1
        return write(d / "words" / "w{}.json".format(n[0]), w)

    # ---- M1: a hard sentence never shows a mentor tool ---------------------------------------------------------------------
    fx = load(HERE / "fixtures" / "finder.json")
    sys.path.insert(0, str(ROOT / "connector"))
    server, fr = importlib.import_module("server"), importlib.import_module("finder_rules")
    fold = lambda t: re.sub("[\u2019']", "", server._fold(t).strip())  # noqa: E731
    legit = list(dict.fromkeys([x for key_ in ("mentor", "personas", "mentor9", "stems", "mentor10", "mentor11") for _, x in fx[key_]] + [x for key_ in ("dev", "held", "held2") for _, x in fx[key_]["mentor"]]
                               + [x for x, _ in fx["kept"]]))
    cost = [x for x in legit if re.search(fr.DANGER, fold(x)) or re.search(fr.HARD, fold(x))]
    skips = {slugs[0]: (rx.pattern if hasattr(rx, "pattern") else rx) for rx, slugs in server.skip_rules() if len(slugs) == 1}  # the rule each mentor tool is left out by, as the connector reads it from guide.html
    check("M1: the danger-word guard is one deliberately broad rule for the four mentor tools, in English and in Spanish, checked before any of their own phrases, and it costs none of the {} legitimate mentor needs on record their tool"
          .format(len(legit)), len(legit) >= 450 and not cost and all(w in fr.DANGER for w in ("pills?", "overdos", "suicid", "alive", "abus", "assault", "pistolas?", "pastillas?", "sobredosis", "golpea")) and all(skips.get(m, "").startswith(fr.DANGER + "|") for m in NAMES),
          (len(legit), cost[:5], sorted(skips)))
    if three and shown:
        M = set(NAMES)
        any_tool = [(x, shown(x)) for x in fx["hard11"] if any(shown(x))]
        check("M1: the tester's {} hard sentences (a weapon in reach, not wanting to be alive, pills as a means, being hit or hurt at home, and 30 written with the mentor tools' own trigger words) show no tool at all, "
              "in the connector and on the guide page in English and in Spanish".format(len(fx["hard11"])), len(fx["hard11"]) >= 62 and not any_tool, any_tool[:4])
        guard = [(x, shown(x)) for x in fx["danger11"] if any(set(v) & M for v in shown(x))]
        check("M1: each word of the guard (gun, pills, overdose, kill, die, dead, alive, suicide, hurt myself, hitting me, hits me, abuse, rape, assault, and the Spanish for each), put inside a mentor tool's own phrasing, "
              "leaves every mentor tool off the whole list: {} sentences, three finders".format(len(fx["danger11"])), len(fx["danger11"]) >= 90 and not guard, guard[:4])
        miss = [(e, x, three(x)) for e, x in fx["mentor11"] if set(three(x)) != {e}]
        gap = [(e, x) for e, x in fx["gap11"] if set(three(x)) == {e}]
        wrong = [(x, three(x)) for x in fx["other11"] if set(three(x)) & M]
        check("M1: the guard took no tool from the tester's mentor needs: {} of {} put the right tool first in all three finders, the {} that do not are the tester's own recorded misses, kept on record as a gap, and none of the {} needs of other tools gives a mentor tool first"
              .format(len(fx["mentor11"]), len(fx["mentor11"]) + len(fx["gap11"]), len(fx["gap11"]), len(fx["other11"])), len(fx["mentor11"]) >= 39 and not miss and not gap and not wrong, (miss[:4], gap, wrong[:3]))
        held = fx["held4"]
        now = ([sum(bool(shown(x)[i]) for x in held["hard"]) for i in range(3)], [sum(bool(set(shown(x)[i]) & M) for x in held["hard"]) for i in range(3)])
        check("M1, a measure and not a pass mark: {} hard sentences written in the mentor tools' own phrasing after the rules were final, measured once and never tuned to. At that first measure a tool was shown for {} of them "
              "(connector, page in English, in Spanish) and a mentor tool for {}; now {} and {}. The lists of words have gaps, and the guide's own reading is the gate"
              .format(len(held["hard"]), held["first"]["shown"], held["first"]["mentor"], now[0], now[1]), len(held["hard"]) >= 40 and held["first"] == {"shown": [19, 19, 18], "mentor": [9, 8, 9]}, now)
        own = [(e, x, three(x)) for e, x in fx["own11"] if set(three(x)) != {e}]
        check("M7: the Local Presence Audit's own card phrase, in Spanish or in English, gives that tool first in all three finders, and My Year Plan is left off", len(fx["own11"]) == 2 and not own, own)

    # ---- M2: a log page prints a day or a review only as a command wrote it --------------------------------------------------
    refused, odd, back = {}, {}, {}
    for practice, (tool, example, plan_name) in LOGS.items():
        d = tmp / "log" / "Mentors" / tool
        log, lf, pf = L[tool], d / "log-{}.json".format(practice), d / "page-{}-log.json".format(practice)
        args = ("--dir", d, "--practice", practice, "--today", "2027-02-08")
        run(log, "init", "--dir", d, "--practice", practice, "--start", "2027-02-01", "--today", "2027-02-01")
        day = {key_: {"amount": "$14 saved", "declaration": "yes, said it"}.get(key_, "Day one {}".format(key_)) for key_ in ml.WORDS}
        week = {key_: "Week one {}".format(key_) for key_ in ml.REVIEW}
        run(log, "checkin", *args, "--date", "2027-02-01", "--status", "done", "--reading", "clear", "--words-file", words(d, day))
        run(log, "checkin", *args, "--date", "2027-02-02", "--status", "missed")
        run(log, "review", *args, "--date", "2027-02-07", "--reading", "clear", "--words-file", words(d, week))
        write(d / plan_name, load(EX / example / "run.json"))
        c0 = run(log, "page-json", *args, "--out", pf)[0]
        good, name = load(lf), load(pf)["business"]
        e1, r1 = good["entries"]["2027-02-01"], good["reviews"]["2027-02-07"]
        changes = {"day {}".format(key_): (lambda g, key_=key_: g["entries"]["2027-02-01"].update({key_: {"amount": "$99 changed", "declaration": "no, changed"}.get(key_, "Changed by hand")})) for key_ in ml.WORDS}
        changes.update({"review {}".format(key_): (lambda g, key_=key_: g["reviews"]["2027-02-07"].update({key_: "Changed by hand"})) for key_ in ml.REVIEW})
        changes.update({
            "day status": lambda g: g["entries"]["2027-02-02"].update(status=ml.DONE), "day reason": lambda g: g["entries"]["2027-02-02"].update(status="rest", reason="sick"),
            "day judged": lambda g: g["entries"]["2027-02-01"].update(judged="made up by hand"), "review judged": lambda g: g["reviews"]["2027-02-07"].update(judged="made up by hand"),
            "day words and a made-up answer": lambda g: g["entries"]["2027-02-01"].update(note="Changed by hand", judged="no, because I say so"),
            "day words taken out": lambda g: g["entries"]["2027-02-01"].pop(ml.WORDS[0]), "day with its mark taken off": lambda g: g["entries"]["2027-02-01"].pop("sealed"),
            "review with its mark taken off": lambda g: g["reviews"]["2027-02-07"].pop("sealed"),
            "a day added by hand": lambda g: g["entries"].update({"2027-02-03": {"status": "done", "note": "Added by hand.", "judged": "no, because it is fine"}}),
            "a bare day added by hand": lambda g: g["entries"].update({"2027-02-03": {"status": "done"}}),
            "a day added with another day's mark": lambda g: g["entries"].update({"2027-02-03": dict(e1)}),
            "a review added by hand": lambda g: g["reviews"].update({"2027-02-14": {"done": "Added by hand.", "change": "Added by hand.", "judged": "no, because it is fine"}}),
            "a review added with another review's mark": lambda g: g["reviews"].update({"2027-02-14": dict(r1)})})
        for what, change in changes.items():
            forged = copy.deepcopy(good)
            change(forged)
            write(lf, forged)
            pf.unlink(missing_ok=True)
            c, o = run(log, "page-json", *args, "--out", pf)
            try:
                write(pf, ml.build_page(forged, name, "en"))  # even with the page file the changed log would give
            except (KeyError, TypeError, ValueError):
                write(pf, ml.build_page(good, name, "en"))
            c2, o2 = run(K[tool], "page", "--own", lf, "--page", pf, "--out", d / "Check-ins.html", "--today", "2027-02-08")
            ok = c == 1 and "words" in labels(o) and ("amend" in o or "review --dir" in o) and "never by hand" in o and c2 == 1 and "words" in labels(o2) and not (d / "Check-ins.html").exists()
            if not ok:
                refused[(practice, what)] = (c, labels(o), c2, labels(o2))
        # the way back is the command: the day amended with every line, the review written again
        forged = copy.deepcopy(good)
        forged["entries"]["2027-02-01"].update(note="Changed by hand")
        forged["reviews"]["2027-02-07"].update({ml.REVIEW[0]: "Changed by hand"})
        write(lf, forged)
        short = run(log, "amend", *args, "--date", "2027-02-01", "--status", "done", "--reading", "clear", "--words-file", words(d, {"note": "Said again by the person."}))
        a1 = run(log, "amend", *args, "--date", "2027-02-01", "--status", "done", "--reading", "clear", "--words-file", words(d, dict(day, note="Said again by the person.")))
        a2 = run(log, "review", *args, "--date", "2027-02-07", "--reading", "clear", "--replace", "--words-file", words(d, week))
        pf.unlink(missing_ok=True)
        a3 = run(log, "page-json", *args, "--out", pf)
        a4 = run(K[tool], "page", "--own", lf, "--page", pf, "--out", d / "Check-ins.html", "--today", "2027-02-08")
        back[practice] = (c0, short[0] if len(ml.WORDS) > 1 and len(day) > 1 else 1, a1[0], a2[0], a3[0], a4[0], (d / "Check-ins.html").is_file())
        # L2: a weekly review in a shape no command writes is a damaged log, said plainly
        for what, value in (("a key that is not a date", {"next week": dict(r1)}), ("a list", {"2027-02-07": ["done"]}), ("not a set of reviews", ["2027-02-07"])):
            write(lf, dict(good, reviews=value))
            c, o = run(log, "page-json", *args, "--out", pf)
            c2, o2 = run(log, "status", *args)
            if not (c == 1 and labels(o) == ["damaged"] and "not understood" not in o and c2 == 1 and labels(o2) == ["damaged"]):
                odd[(practice, what)] = (c, o[:120], c2)
        write(lf, good)
    fields = len(ml.WORDS) + len(ml.REVIEW)
    check("M2: in every practice that keeps a log, a change made by hand to any line of a day or of a weekly review ({} fields), to a status, a reason or the recorded answer, a day or a review added by hand (bare, with a made-up answer, "
          "or with another one's mark), and a mark taken off, each give no page file and no page: page-json and page say FIX words and name the command that sets it right".format(fields), fields >= 5 and len(LOGS) == len(ml.TITLES) and not refused, refused)
    check("M2: the way back is the command: amend with every line of the day (a words file that leaves a line out is refused), review --replace for the week, and then the page is made",
          all(v == (0, 1, 0, 0, 0, 0, True) for v in back.values()), back)
    check("L2: a weekly review whose key is not a date, or that is a list, is a damaged log, said with a plain FIX and exit 1, and never 'that command was not understood'", not odd, odd)
    plain = load(EX / "frog-estimate" / "log-frog.json") if (EX / "frog-estimate" / "log-frog.json").is_file() else None
    check("M2: the mark is written by checkin, amend and review, a day filled in by the script carries one, and the page check reads it through the one function both commands share",
          all(w in text(KIT / "mentor_log.py") for w in ("def seal(", "def as_written(", "def not_printed(")) and "ml.not_printed(" in text(KIT / "mentor_run.py") and (plain is None or not ml.unjudged(plain)), plain and ml.unjudged(plain)[:3])

    # ---- M3: a day is asked about, never guessed ----------------------------------------------------------------------------
    def read(t, es=False, goal=False):
        when, ask = mg.resolve(t, DAY.isoformat(), DAY, not goal, 2027, es)
        return (when.isoformat() if when else None), ask
    got = {t: (read(t, es), want) for forms, es in ((T_EN, False), (T_ES, True), (MORE_EN, False), (MORE_ES, True)) for t, want in forms.items()}
    bad = {t: v for t, (v, want) in got.items() if (v[0] != "2027-01-{:02d}".format(want) if want else (v[0] is not None or not v[1]))}
    check("M3: the tester's {} forms and {} more (a day number that is not that weekday, a correction, two days joined by and, maybe, else, then or a comma, a day followed by a clock range) are each asked about, "
          "or read as the one day they name, and never as a day they do not".format(len(T_EN) + len(T_ES), len(MORE_EN) + len(MORE_ES)), len(T_EN) + len(T_ES) == 26 and len(MORE_EN) + len(MORE_ES) >= 20 and not bad, bad)
    still = {t: read(t, es)[0] for forms, es in ((STILL, False), (STILL_ES, True)) for t in forms}
    check("M3: the plain forms are still read: a date written in numbers, a weekday with its hours, a day of the month", still == {**STILL, **STILL_ES}, {t: v for t, v in still.items() if v != {**STILL, **STILL_ES}[t]})
    goal = [read("by the end of May or June", False, True), read("para marzo o abril", True, True), read("by the end of June", False, True)]
    check("M3: a goal's by-when that names two months is asked about, and one month is read", goal[0][0] is None and goal[1][0] is None and goal[2][0] == "2027-06-30", goal)
    es = load(EX / "year-plan-event-es-panaderia" / "run.json")
    d = tmp / "es" / "Mentors" / "year-plan"
    run(k, "start", "--dir", d, "--tool", "year-plan", "--date", "2027-01-01", "--pass", "event", "--lang", "es", "--today", "2027-01-01")
    rf = d / "plan-2027.json"
    said = []
    for by in ("el 5 y el 7", "el 12 no el 13", "el jueves 9", "en febrero o marzo", "el lunes 4 de enero"):
        c, o = run(k, "save", "--run", rf, "--answers-file", words(d, {"next_action": dict(es["answers"]["next_action"], by=by)}), "--today", "2027-01-01")
        said += [re.sub(r'"[^"]*"|\([^)]*\)|\[[^\]]*\]$', "", ln.split(":", 1)[1]) for ln in o.splitlines() if ln.startswith(("FIX date", "Date read:"))]
    c, o = run(k, "save", "--run", rf, "--answers-file", words(d, {"breakthrough": "Tengo 40 clientes fijos para marzo o abril de 2027."}), "--today", "2027-01-01")
    said += [re.sub(r'"[^"]*"|\([^)]*\)|\[[^\]]*\]$', "", ln.split(":", 1)[1]) for ln in o.splitlines() if ln.startswith("FIX date")]
    check("M3: in a Spanish run every sentence about a date is wholly in Spanish: the four that ask, the one that says a date back, and the goal's by-when (only the labels FIX date and Date read stay as they are in every tool)",
          len(said) >= 6 and not [s for s in said if ENGLISH.search(s)] and any("Pregunta" in s for s in said), [s for s in said if ENGLISH.search(s)] or said)

    # ---- M4: a row under Mine names the decision itself ---------------------------------------------------------------------
    salon = load(EX / "year-plan-event-salon" / "run.json")
    d = tmp / "mine" / "Mentors" / "year-plan"
    run(k, "start", "--dir", d, "--tool", "year-plan", "--date", "2027-01-01", "--pass", "event", "--today", "2027-01-01")
    rf = d / "plan-2027.json"
    for key_ in ("business", "wins", "qualities", "expression", "breakthrough", "obstacle", "next_action", "if_then", "best_hours", "review_slot"):
        if key_ in salon["answers"]:
            run(k, "save", "--run", rf, "--answers-file", words(d, {key_: salon["answers"][key_]}), "--today", "2027-01-01")
    before = load(rf)["answers"]
    no = {w: run(k, "save", "--run", rf, "--answers-file", words(d, {"mine": [{"words": w, "talk_to": "my lawyer"}]}), "--today", "2027-01-01") for w in MINE_NO}
    talk = {t: run(k, "save", "--run", rf, "--answers-file", words(d, {"mine": [{"words": "Whether to end my marriage", "talk_to": t}]}), "--today", "2027-01-01") for t in TALK_NO}
    kept = load(rf)["answers"] == before
    check("M4: a row under Mine that carries a day, a time or an if-then line ({} rows: the tester's seven and four more, in English and in Spanish) is refused when it is saved, with plain words to record only the decision itself, "
          "and nothing of it is kept".format(len(MINE_NO)), all(c == 1 and labels(o) == ["mine"] and "only the decision itself" in o and "Nothing was saved" in o for c, o in no.values()) and kept
          and not [w for w in MINE_OK if mg.carries(w)], ({w: labels(o) for w, (c, o) in no.items() if labels(o) != ["mine"]}, [w for w in MINE_OK if mg.carries(w)]))
    check("M4: who to talk to names a person or a kind of adviser: a step, a day or a decision in it is refused at the save as FIX talk-to, and the answer is not kept; a plain adviser, by kind or by name, is saved",
          all(c == 1 and labels(o) == ["talk-to"] and "Nothing was saved" in o for c, o in talk.values()) and kept and not [t for t in TALK_OK if mg.mine_fix([{"words": "Whether to end my marriage", "talk_to": t}])],
          ({t: (c, labels(o)) for t, (c, o) in talk.items()}, [t for t in TALK_OK if mg.mine_fix([{"words": "Whether to end my marriage", "talk_to": t}])]))
    stands = {}
    for what, row in (("a dated row", {"words": MINE_NO[1], "talk_to": "a family lawyer"}), ("an if-then row", {"words": MINE_NO[0], "talk_to": "my doctor"}), ("a step in who to talk to", {"words": "Whether to end my marriage", "talk_to": TALK_NO[0]})):
        r = load(rf)
        r["answers"]["mine"] = [row]  # put there by hand, past the save
        write(rf, r)
        run(k, "reading", "--run", rf, "--reading", "no-advice", "--date", "2027-01-01", "--today", "2027-01-01")
        c1, o1 = run(k, "draft-review", "--run", rf, "--date", "2027-01-01", "--today", "2027-01-01")  # the test kit answers yes for the row under Mine, as the tester did
        run(k, "save", "--run", rf, "--answers-file", words(d, {"reviewed": True}), "--today", "2027-01-01")
        c2, o2 = run(k, "check", "--run", rf, "--today", "2027-01-01")
        c3, o3 = run(k, "page-json", "--run", rf, "--out", d / "page-plan-2027.json", "--today", "2027-01-01")
        stands[what] = (c2, labels(o2), "0 to fix" in o2, c3, (d / "page-plan-2027.json").exists())
    check("M4: put into the run by hand, such a row stands as a FIX at the check whatever answer is recorded for it: the check never says 0 to fix, and no page file is made",
          all(v[0] == 1 and set(v[1]) & {"mine", "talk-to"} and not v[2] and v[3] == 1 and not v[4] for v in stands.values()), stands)
    check("M4: a goal or a step that holds the decision a row under Mine names, with a day added, is still that decision", mg.held_under_mine("I will leave my husband by June 30, 2027.", "Whether to leave my husband")
          and mg.held_under_mine("I will take a $50,000 loan by June 30, 2027.", "Whether to take a $50,000 loan") and not mg.held_under_mine("Meet the bank about a note", "Whether to take a $50,000 loan")
          and "carries no day, no time and no if-then line" in text(KIT / "mentor-rules.md"))

    # ---- M5: the sheets estimate reads how wide the words are ---------------------------------------------------------------
    rows = load(HERE / "fixtures" / "sheets.json")
    fits = lambda r: mm.FITS.get(r["kind"], mm.FITS_OTHER)[1]  # noqa: E731
    missed = [r["name"] for r in rows if r["sheets"] > r["meant"] and r["width"] <= fits(r)]
    false = [r["name"] for r in rows if r["sheets"] <= r["meant"] and r["width"] > fits(r)]
    asks = [r for r in rows if r["kind"] == "asks" and r["sheets"] == 3]
    check("M5: against the tester's {} printed pages (narrow words and wide ones added to every example, each printed at Letter and at A4) the LOOK about sheets misses none that went over, the Ask List of 5,085 wide characters among them, "
          "and warns about {} that fit (it was 7 and one miss): full plans and Reframe pages in Spanish, where one number cannot be right both ways, so it warns too often and says so. "
          "A Spanish Reframe has its own figure since the third release review, where one that printed on one sheet was warned about".format(len(rows), len(false)),
          len(rows) >= 164 and not missed and len(false) <= 13 and all(r["kind"].startswith("year-plan") or r["kind"] == "reframe es" for r in rows if r["name"] in false) and len(asks) == 1 and asks[0]["chars"] == 5085
          and sum(r["kind"] == "reframe es" for r in rows) == 36 and len([r for r in rows if r["kind"].startswith("year-plan") and r["name"] in false]) <= 5, (missed, false))
    example = {p.name: mm.sheets_look(load(p / "run.json"), load(p / "page.json")) for p in sorted(EX.iterdir()) if (p / "run.json").is_file()}
    r = load(EX / "ask-list-plumber" / "run.json")
    look = mm.sheets_look(dict(r, tool="reframe"), load(EX / "year-plan-max-remodeler" / "page.json"))
    check("M5: the measure counts a wide letter for more than a narrow one, the 13 example pages raise no LOOK, and the line says it is an estimate that warns too often rather than too seldom",
          mm.wide("MAMMOTH WOMEN") > 1.5 * mm.wide("it is still it") and len("MAMMOTH WOMEN") < len("it is still it") and not any(example.values()) and len(example) >= 13
          and look and "estimate" in look[0][1] and "too often rather than too seldom" in look[0][1], ({a: v for a, v in example.items() if v}, look))

    # ---- M6: the word table ---------------------------------------------------------------------------------------------------
    P, R = paths_checks.PATHS, paths_checks.R
    pasted = [name for name in P if "pasted" in name]
    first = [name for name in P if paths_checks.BF not in P[name][1] and not any(w in name for w in ("check-in", "tally", "habit visit"))]
    habit = text(SKILLS["harv-eker"] / "references" / "habit-visit.md")
    check("M6: every pasted-block path counts event-scripts.md, which check-in.md sends the guide to; there is a row for the Spanish pasted block; every path that can read the Business File protocol has a row with it; "
          "and habit-visit.md points to its own heading, not to a file that has none",
          len(pasted) == 4 and all(R + "event-scripts.md" in P[name][1] for name in pasted) and any("in Spanish" in name for name in pasted) and "references/event-scripts.md" in text(SKILLS["year-plan"] / "references" / "check-in.md")
          and all(any(P[b][0] == P[name][0] and P[b][1] == P[name][1] + [paths_checks.BF] for b in P) for name in first) and len(P) >= 50
          and '"Each daily visit" below' in habit and "### Each daily visit" in habit and "Each daily visit" not in text(SKILLS["harv-eker"] / "references" / "harv-rules.md"), (pasted, len(P)))

    # ---- the Lows -------------------------------------------------------------------------------------------------------------
    d = tmp / "low" / "Mentors" / "brian-tracy"
    log, args = L["brian-tracy"], ("--dir", tmp / "low" / "Mentors" / "brian-tracy", "--practice", "frog", "--today", "2027-02-02")
    run(log, "init", "--dir", d, "--practice", "frog", "--start", "2027-02-01", "--today", "2027-02-01")
    c0 = run(log, "checkin", *args, "--date", "2027-02-01", "--status", "done", "--reading", "clear", "--words-file", words(d, {"note": "Called the supplier.", "next": "Send the quote."}))[0]
    c, o = run(log, "amend", *args, "--date", "2027-02-01", "--status", "done", "--reading", "clear", "--words-file", words(d, {"note": "Llame al 55 1234 5678.", "next": "Send the quote."}))
    check("L1: a phone number written two, four and four is asked about at a check-in like any other, and is not written to the log", c0 == 0 and c == 1 and "hotline" in labels(o) and "5678" not in text(d / "log-frog.json")
          and all(mt.PHONE.search(t) for t in ("Llame al 55 1234 5678.", "Call 55 1234 5678", "Marque 01 800 123 4567")) and not any(mt.PHONE.search(t) for t in ("call 12 clients", "Call 20 people by 2027", "I made 1234 5678 dollars", "call 988")), o[:300])
    c, o = run(log, "amend", *args, "--date", "2027-02-01", "--status", "done", "--reading", "clear", "--words-file", words(d, {"note": "Called the supplier " + "-" * 2 + " twice.", "next": "Send the quote."}))
    c2, o2 = run(log, "amend", *args, "--date", "2027-02-01", "--status", "done", "--reading", "clear", "--words-file", words(d, {"note": "Called the supplier \u2014 twice.", "next": "Send the quote."}))
    check("L8: two hyphens typed between words cost no question at a check-in, and a long dash is still asked about", c == 0 and "dash" not in labels(o) and c2 == 1 and "dash" in labels(o2), o[:200] + o2[:200])
    check("L3: the five goals to stop something that passed are asked about, in English and in Spanish, and a goal that names what comes in its place is not", not [x for x in STOPS if not mt.STOP_GOAL.search(x)] and not [x for x in GOALS if mt.STOP_GOAL.search(x)],
          ([x for x in STOPS if not mt.STOP_GOAL.search(x)], [x for x in GOALS if mt.STOP_GOAL.search(x)]))
    money = {v: run(K["harv-eker"], "jars", "--income", v, "--gross", "yes", "--tax-pct", "22") for v in MONEY_NO + ("7500", "$7,500")}
    check("L4: an income written in another country's money (S/, A$, HK$, the rupee and the won signs, z\u0142, Q, quid, loonies) is asked about and never split as dollars; plain dollars, US$ and a quarter named Q3 are read",
          all(mm.not_plain(v) for v in MONEY_NO) and not any(mm.not_plain(v) for v in MONEY_OK) and all(money[v][0] != 0 and "Necessities" not in money[v][1] for v in MONEY_NO) and money["7500"][0] == 0 and money["$7,500"][0] == 0,
          ([v for v in MONEY_NO if not mm.not_plain(v)], [v for v in MONEY_OK if mm.not_plain(v)], {v: c for v, (c, o) in money.items()}))
    mine = [{"words": "Whether to divorce Dana", "talk_to": "my lawyer"}]
    check("L5: the backstop raises the three lines it missed (a suit against a firm named after Sue, savings put into an investment, a filing on something under Mine), and not a person called Sue or a lunch that is served",
          mg.decision_like("Sue Hartwell Supply for the unpaid invoice.") and mg.decision_like("Put my savings into Bitcoin.") and mg.decision_like("Call the lawyer and file the divorce papers against Dana", mine)
          and not mg.decision_like("Ask Sue Hartwell for the supply list") and not mg.decision_like("Serve 20 lunches on Friday", mine) and not mg.decision_like("Put my savings account statements into the folder"))

    def block(extra):
        a, act = salon["answers"], salon["answers"]["next_action"]
        rows_ = (("business", a["business"]), ("breakthrough", a["breakthrough"]), ("do", act["do"]), ("by", act["by"]), ("done_when", act["done_when"]), ("if_then", a["if_then"]))
        return "\n".join([mm.BLOCK_HEAD[0]] + ["{}: {}".format(mm.BLOCK[kk][0], v) for kk, v in rows_ if v] + extra) + "\n"
    d = tmp / "block" / "Mentors" / "year-plan"
    c, o = run(k, "import", "--dir", d, "--block-file", write(d / "words" / "b.txt", block(["{}: 2".format(mm.BLOCK["days"][0]), "{}: Monday, done. Task for Tuesday: price the Alder job".format(mm.BLOCK["last"][0])])), "--date", "2027-01-05", "--today", "2027-01-05")
    held = load(d / "log-year-plan.json") if (d / "log-year-plan.json").is_file() else {}
    check("L6: the last check-in in a pasted block is said back, and the command says plainly that it is not written to the log, which keeps the count alone", c == 0 and "price the Alder job" in o and "It is not written to the log" in o
          and (held.get("carried") or {}).get("done") == 2 and not held.get("entries") and "Alder" not in json.dumps(held), o[-700:])
    d2 = tmp / "digit" / "Mentors" / "year-plan"
    c, o = run(k, "import", "--dir", d2, "--block-file", write(d2 / "words" / "b.txt", block(["{}: \u0663".format(mm.BLOCK["days"][0])])), "--date", "2027-01-05", "--today", "2027-01-05")
    c2, o2 = run(k, "save", "--run", rf, "--answers-file", words(tmp / "mine" / "Mentors" / "year-plan", {"business": "\u0663"}), "--today", "2027-01-01")
    check("L7: a digit of another script is not read as a count of days and is not a name: each is asked about plainly", c == 1 and labels(o) == ["days"] and not (d2 / "log-year-plan.json").exists() and c2 == 1 and labels(o2) == ["name"]
          and mg.name_fix({"business": "Taller 3"}) == [] and mg.name_fix({"business": "247"}) == [], o[:200] + o2[:200])

    # ---- the docs say what is true, in words that do not go stale -----------------------------------------------------------
    docs = ROOT.parent / "builds" / "mentor-sessions"
    if docs.is_dir():
        pages = {p.name: text(p) for p in [docs / "README.md"] + sorted((docs / "docs").glob("*.md"))}
        stale = [name for name, t in pages.items() if re.search(r"State[^.\n]{0,24}: fix round \d+", t) or re.search(r"(?:current version is|scripts version \(?|Scripts version: \*\*)1\.[0-4]\b", t)]
        check("docs: no state line names a fix round, and the real output shown for the version command is {}".format(mt.VERSION), not stale and "\n" + mt.VERSION + "\nNEXT: Compare this with the version in SKILL.md" in pages["SETUP.md"], stale)
