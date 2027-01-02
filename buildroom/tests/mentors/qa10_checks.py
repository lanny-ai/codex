#!/usr/bin/env python3
"""Checks for the tenth test pass (builds/mentor-sessions/reports/qa-m10.md). Each check is named for the defect it closes
(N1 to N15, and the rows of that report's table that were only partly fixed). Called by qa9_checks.py, which hands over
the three finders it already asked (the connector, the guide page in English and in Spanish), so nothing is asked twice."""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import copy, datetime, importlib.util, json, re, shutil, subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
KIT = ROOT / "shared" / "mentors"
EX = HERE / "examples"
sys.path.insert(0, str(KIT))
import mentor_guard as mg, mentor_log as ml, mentor_more as mm, mentor_run as mr, mentor_text as mt  # noqa: E402
import es_checks, kit, qa11_checks, qa12_checks  # noqa: E402

D = datetime.date
DAY = D(2027, 1, 1)  # a Friday
NAMES = ("year-plan", "brian-tracy", "jack-canfield", "harv-eker")
SKILLS = {s: ROOT / "skills" / ("buildroom-" + s) for s in NAMES}
# every practice that keeps a check-in log: the tool it belongs to, and a finished plan of it
LOGS = {"year-plan": ("year-plan", "year-plan-event-salon", "plan-2027.json"), "frog": ("brian-tracy", "frog-estimate", "frog-2027-01-04.json"), "habit": ("harv-eker", "harv-habit-bakery", "habit-2027-01-08.json")}
# N2: the tester's 19 forms, then more of the same kinds. Each offers two days, names a span of days, or says which day it is not: each is asked about.
ASK_EN = """the 4th or the 5th|January 4 or 5|Jan 2nd or 3rd|the 5th, or the 6th if it snows|between the 4th and the 6th|Jan 4-6|Jan 4 to 6|any day but Friday
Monday or Tuesday|the 7th or 8th|Tuesday the 5th or Wednesday the 6th|Jan 11 through 13|from the 4th to the 8th|the 11th-13th|anytime except Monday|not Monday|every day but Sunday|sometime between Monday and Wednesday
January 11 or the 12th|either the 4th or the 5th|tomorrow or Monday|today or tomorrow|the 4th, 5th or 6th|Monday through Wednesday|any day except the 4th""".replace("\n", "|").split("|")
ASK_ES = """el 4 o el 5|el 4 o 5 de enero|4 o 5 de enero|el 2 o el 3 de enero|el 5, o el 6 si llueve|mañana o pasado|hoy o mañana|entre el 4 y el 6|del 4 al 6 de enero|cualquier día menos el viernes
el lunes o el martes|el 7 u 8 de enero|del lunes al miércoles|entre el lunes y el miércoles|cualquier día excepto el lunes|todos los días menos el domingo|el 11 o el 12|mañana o el lunes|de lunes a miércoles|el 4, el 5 o el 6""".replace("\n", "|").split("|")
# a day and a clock time: the day is read, and the hours are never taken for a date
READ = {"Monday 8/9 am": 4, "Monday 9 am": 4, "Monday at 8 or 9 am": 4, "Tuesday 8/9 am": 5, "Wednesday 10/11 am": 6, "Monday 9-11": 4, "Monday between 9 and 11 am": 4, "Thursday at 7:30 pm": 7}
READ_ES = {"el lunes a las 8 o 9": 4, "el martes de 9 a 11": 5, "lunes 9 am": 4}
# N8: the tester's eight pairs of ordinary words in a check-in. The first four hold nothing a page cannot print.
PAIRS = (("Sent the invoice and deducted the deposit.", "Call three past clients in a row before lunch."), ("Kept my streak of daily quotes going.", "Order the bonds for the city job from my surety agent."),
         ("Asked my accountant what a SEP IRA is.", "Count the stocks of mulch and write off the spoiled bags."), ("Guaranteed the crew shows up by paying a bonus.", "Find the best place for the new sign."),
         ("Walked the Maple Street job with the framer.", "Price the lumber for the deck."), ("Wrote the quoting checklist.", "Try it on the Alvarez estimate."),
         ("Doubled my calls today!", "Pay the supplier first, before the tax bill."), ("Called 555-201-3344 and left a message.", "Email Pat the quote."))
CLAUSE = ", and I write down what happened so that I can look at it again at the end of the week"
CLAUSE_ES = ", y anoto lo que pasó ese día para poder verlo otra vez con calma al final de la semana"


def defs_of(name):
    spec = importlib.util.spec_from_file_location("defs10_" + name.replace("-", "_"), SKILLS[name] / "scripts" / "mentor_defs.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def spots(v, at=()):
    """Every place in a page file: each value that is not a list or a dict, with the way to it."""
    if isinstance(v, dict):
        return [x for k in v for x in spots(v[k], at + (k,))]
    if isinstance(v, list):
        return [x for i, y in enumerate(v) for x in spots(y, at + (i,))]
    return [at]


def put(page, at, value):
    page = copy.deepcopy(page)
    node = page
    for k in at[:-1]:
        node = node[k]
    node[at[-1]] = value
    return page


def checks(check, run, labels, write, tmp, skill, three=None, node=None, shown=None):
    qa11_checks.checks(check, run, labels, write, tmp, skill, three=three, shown=shown, node=node)  # the eleventh test pass (qa-m11.md)
    qa12_checks.checks(check, run, labels, write, tmp, skill, three=three, shown=shown, node=node)  # the twelfth test pass and the release review (qa-m12.md, RELEASE-DECISION.md)
    es_checks.checks(check, run, labels, write, tmp, three=three)  # the second and third release reviews (RELEASE-DECISION-2.md, -3.md): every kind of tool to a finished page, in English and in Spanish
    tmp = tmp / "q10"
    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731
    text = lambda p: Path(p).read_text(encoding="utf-8")  # noqa: E731
    K = {s: SKILLS[s] / "scripts" / "mentor_run.py" for s in NAMES}
    L = {s: SKILLS[s] / "scripts" / "mentor_log.py" for s in NAMES}
    k = K["year-plan"]
    docs = {s: "\n".join(text(p) for p in [SKILLS[s] / "SKILL.md"] + sorted((SKILLS[s] / "references").glob("*.md"))) for s in NAMES}
    src = "".join(text(p) for p in sorted(KIT.glob("*.py")))
    n = [0]

    def words(d, w):
        n[0] += 1
        return write(d / "words" / "w{}.json".format(n[0]), w)

    # ---- N7: a log page is laid out from the log and the finished plan, and from nothing else, for every practice ---------
    check("N7: every practice that keeps a log has a finished plan to test its page with (a new practice must be added to this file)", set(LOGS) == set(ml.TITLES), sorted(set(ml.TITLES) ^ set(LOGS)))
    lost, loose, passed, made, named, tried = [], [], [], {}, {}, 0
    for practice, (tool, example, plan_name) in LOGS.items():
        d = tmp / "log" / "Mentors" / tool
        log, lf, pf = L[tool], d / "log-{}.json".format(practice), d / "page-{}-log.json".format(practice)
        run(log, "init", "--dir", d, "--practice", practice, "--start", "2027-02-01", "--today", "2027-02-01")
        marks = {key_: {"amount": "$14 ", "declaration": "yes, "}.get(key_, "") + "zq{} marked {}".format(i, key_) for i, key_ in enumerate(ml.WORDS + ml.REVIEW)}
        c0, o0 = run(log, "checkin", "--dir", d, "--practice", practice, "--date", "2027-02-01", "--status", "done", "--reading", "clear", "--today", "2027-02-01",
                     "--words-file", words(d, {key_: marks[key_] for key_ in ml.WORDS}))
        c1, o1 = run(log, "review", "--dir", d, "--practice", practice, "--date", "2027-02-01", "--reading", "clear", "--today", "2027-02-01", "--words-file", words(d, {key_: marks[key_] for key_ in ml.REVIEW}))
        c2, o2 = run(log, "page-json", "--dir", d, "--practice", practice, "--out", pf, "--today", "2027-02-01")  # no finished plan yet: no name, so no page
        write(d / plan_name, load(EX / example / "run.json"))
        c3, o3 = run(log, "page-json", "--dir", d, "--practice", practice, "--out", pf, "--today", "2027-02-01")
        c4, o4 = run(K[tool], "page", "--own", lf, "--page", pf, "--out", d / "Check-ins.html", "--today", "2027-02-01")
        made[practice] = (c0, c1, c2, labels(o2), c3, c4, pf.is_file())
        if not pf.is_file():
            continue
        page, held = load(pf), load(lf)
        leaves = {t for _, t in ml.log_leaves(held)}
        saved = re.findall(r"zq\d+ marked \w+", json.dumps([held.get("entries"), held.get("reviews")]))  # found by a plain search of the log, not by the walker
        lost += [(practice, m) for m in saved if not any(m in t for t in leaves)] + [(practice, "too few marks")] * (len(set(saved)) < len(marks))
        loose += [(practice, t) for _, t in mt.strings(page) if "zq" in t and not any(m in t for m in leaves)]
        named[practice] = (page.get("business"), load(EX / example / "run.json")["answers"]["business"])
        for at in spots(page):  # a planted line, and a value of another type, in every place the page file has: each is refused
            was = put(page, at, None)
            for new in ("Planted words zq999", 1 if was is not True and page != put(page, at, 1) else 2, True):
                changed = put(page, at, new)
                if json.dumps(changed, sort_keys=True) == json.dumps(page, sort_keys=True):
                    continue
                tried += 1
                write(pf, changed)
                fix = mr.own_log(lf, pf)
                if not fix or fix[0][0] != "log":
                    passed.append((practice, at, new))
        write(pf, page)
        # words written into the log by hand, past the check-in: no recorded answer beside them, so no page
        forged = copy.deepcopy(held)
        forged["entries"]["2027-02-01"] = {"status": "done", "note": "Forged by hand."}
        write(lf, forged)
        c5 = run(log, "page-json", "--dir", d, "--practice", practice, "--out", pf, "--today", "2027-02-01")[0]
        write(pf, ml.build_page(forged, page["business"], "en"))  # even with the page file the log would give
        made[practice] += (c5, [x[0] for x in mr.own_log(lf, pf)][:1])
        write(lf, held)
        # the name: another name on the command line, in a file, or in the page file; and a plan whose name changed after its review
        run(log, "page-json", "--dir", d, "--practice", practice, "--out", pf, "--today", "2027-02-01")
        plan = load(d / plan_name)
        plan["answers"]["business"] = "Divorce Dana and take the $50,000 loan LLC"
        (d / plan_name).write_text(json.dumps(plan), encoding="utf-8")  # changed by hand: no answer is recorded for the new name
        made[practice] += (run(log, "page-json", "--dir", d, "--practice", practice, "--out", pf, "--today", "2027-02-01")[0], run(K[tool], "page", "--own", lf, "--page", pf, "--out", d / "Check-ins.html", "--today", "2027-02-01")[0],
                           run(log, "page-json", "--dir", d, "--practice", practice, "--out", pf, "--business-file", words(d, {"business": "Another Name"}), "--today", "2027-02-01")[0])
    check("N7: for every practice with a log (year plan, frog, habit) the log page is made only beside a finished plan, and the name at its top is that plan's own: no name on a command line or in a file is taken, "
          "and a plan whose name changed after its review gives no log page", all(v[:7] == (0, 0, 1, ["plan"], 0, 0, True) and v[9:] == (1, 1, 2) for v in made.values())
          and all(a == b for a, b in named.values()) and len(named) == len(LOGS), (made, named))
    check("N7: every line of the person's words in a log, in every part a check-in or a weekly review can hold, is returned by the one walker, and no marked line is on the page that the walker did not return", not lost and not loose
          and "def log_leaves(" in text(KIT / "mentor_log.py") and text(KIT / "mentor_log.py").count("log_leaves(") >= 3, (lost[:4], loose[:4]))
    check("N7: a planted line or a value of another type, put in turn into every place the three log pages have (the name, the headline, every figure, date and cell: {} changed page files), is refused by the page command: the page file is the log's own or it is nothing"
          .format(tried), tried > 150 and not passed, passed[:5])
    check("N7: words written into a log by hand, with no recorded answer beside them, give no page file and no page", all(v[7:9] == (1, ["words"]) for v in made.values()), {p: v[7:9] for p, v in made.items()})

    # ---- N8: what a log page would refuse is refused at the check-in, and ordinary words are no dead end ------------------
    d = tmp / "pairs" / "Mentors" / "brian-tracy"
    log, lf, pf = L["brian-tracy"], d / "log-frog.json", d / "page-frog-log.json"
    run(log, "init", "--dir", d, "--practice", "frog", "--start", "2027-02-01", "--today", "2027-02-01")
    write(d / "frog-2027-01-04.json", load(EX / "frog-estimate" / "run.json"))
    got = []
    for i, (note, nxt) in enumerate(PAIRS):
        day = (D(2027, 2, 1) + datetime.timedelta(days=i)).isoformat()
        before = text(lf)
        c, o = run(log, "checkin", "--dir", d, "--practice", "frog", "--date", day, "--status", "done", "--reading", "clear", "--today", day, "--words-file", words(d, {"note": note, "next": nxt}))
        if c:  # asked again at the check-in, and nothing written: then the day is written down without the mark or the number
            same_log = text(lf) == before
            c, o5 = run(log, "checkin", "--dir", d, "--practice", "frog", "--date", day, "--status", "done", "--reading", "clear", "--today", day,
                        "--words-file", words(d, {"note": re.sub(r"\d{3}-\d{3}-\d{4}", "the supplier", note).replace("!", "."), "next": nxt}))
            got.append(("asked", labels(o), same_log, o.count("NEXT: "), "page file" in o, c))
            continue
        c1, o1 = run(log, "page-json", "--dir", d, "--practice", "frog", "--out", pf, "--today", day)
        c2, o2 = run(K["brian-tracy"], "page", "--own", lf, "--page", pf, "--out", d / "Check-ins.html", "--today", day)
        got.append(("made", c1, c2, note in text(pf) if pf.is_file() else False))
    c1, o1 = run(log, "page-json", "--dir", d, "--practice", "frog", "--out", pf, "--today", "2027-02-08")
    c2, o2 = run(K["brian-tracy"], "page", "--own", lf, "--page", pf, "--out", d / "Check-ins.html", "--today", "2027-02-08")
    check("N8: the tester's eight check-ins: deducted, in a row, streak, bonds, SEP IRA, stocks, guaranteed and best are written down and the log page is made with those words on it; an exclamation mark and a phone number are asked "
          "about at the check-in, as in a run, with nothing written down; and after all eight days the page is made", all(g == ("made", 0, 0, True) for g in got[:6])
          and all(g[0] == "asked" and g[1] and set(g[1]) <= {"hype", "hotline"} and g[2:] == (True, 1, False, 0) for g in got[6:]) and c1 == 0 and c2 == 0 and not labels(o2), (got, o2[:300]))
    c, o = run(log, "review", "--dir", d, "--practice", "frog", "--date", "2027-02-07", "--reading", "clear", "--today", "2027-02-08", "--words-file", words(d, {"done": "Six frogs!", "change": "Call 555-201-3344 first."}))
    check("N8: a weekly review is held to the same, before it is written down", c == 1 and labels(o) and "2027-02-07" not in (load(lf).get("reviews") or {}), o)
    check("N8: no message tells the guide to fix a line in a page file, and the check-in files say how a day's line is changed", "line in the page file" not in src and "Never change a page file by hand" in src
          and all("`amend` that day" in docs[s] for s in ("year-plan", "brian-tracy", "harv-eker")), None)

    # ---- N1: the review question has an honest yes for a row under Mine ----------------------------------------------------
    r = load(EX / "year-plan-max-remodeler" / "run.json")
    d = tmp / "mine" / "Mentors" / "year-plan"
    run(k, "start", "--dir", d, "--tool", "year-plan", "--date", r["date"], "--pass", r["pass"], "--today", r["date"])
    rf = d / "plan-2027.json"
    r.update(reviewed=False, draft_review=False, protected_review={})
    write(rf, r)
    run(k, "reading", "--run", rf, "--reading", r["safety"]["reading"], "--date", r["date"], "--today", r["date"])
    said = load(kit.judgments(rf))
    yes = "yes, because it is her own decision on the partnership, and it stays under Mine to decide"
    c, o = run(k, "draft-review", "--run", rf, "--date", r["date"], "--today", r["date"], "--protected-file", write(d / "words" / "p1.json", dict(said, fields=dict(said["fields"], mine=yes))))
    kept = [x for x in load(rf).get("protected_review", {}).get("lines", []) if x.get("where") == "mine"]
    c1, o1 = run(k, "draft-review", "--run", rf, "--date", r["date"], "--today", r["date"], "--protected-file", write(d / "words" / "p2.json", dict(said, goal=yes)))
    rules = text(KIT / "mentor-rules.md")
    check("N1: for a row under Mine the honest answer, yes because it stays there, is accepted and recorded as a yes; a yes for any other line is still refused; and the rules file and the command's own words say so",
          c == 0 and kept and kept[0].get("answer") == "yes" and c1 == 1 and 'already under `mine`, the honest answer is "yes, because ..."' in rules and "stay under Mine to decide" in text(KIT / "mentor_run.py")
          and all(x["answer"] == "yes" for e in ("year-plan-max-remodeler", "year-plan-max-es-panaderia") for x in load(EX / e / "run.json")["protected_review"]["lines"] if x["where"] == "mine"), (o[-300:], o1[-300:]))

    # ---- N2, N11: two days, a span, an excluded day and a clock time; and the question in Spanish on a Spanish run ---------
    day = lambda t, es=False: mg.resolve(t, "2027-01-01", DAY, True, 2027, es)  # noqa: E731
    read = [(t, day(t, es)[0]) for es, forms in ((False, ASK_EN), (True, ASK_ES)) for t in forms if day(t, es)[0] is not None]
    wrong = [(t, day(t, es)[0]) for es, forms in ((False, READ), (True, READ_ES)) for t, dd in forms.items() if day(t, es)[0] != D(2027, 1, dd)]
    check("N2: {} forms that offer two days, name a span of days or say which day it is not (the tester's 19 and {} more, in English and Spanish) are each asked about and never read as one day"
          .format(len(ASK_EN) + len(ASK_ES), len(ASK_EN) + len(ASK_ES) - 19), len(ASK_EN) >= 25 and len(ASK_ES) >= 20 and not read, read[:6])
    check("N2: a day with a clock time ('Monday 8/9 am', 'Monday 9 am', 'el martes de 9 a 11') is read as that day: the hours are never taken for a date", not wrong and day("Monday 8/9 am")[0] != D(2027, 8, 9), wrong)
    check("N2: 'the last Friday of the month' is asked about with a true reason, not 'already passed'", day("the last Friday of the month")[0] is None and "passed" not in day("the last Friday of the month")[1], day("the last Friday of the month"))
    es_asks = [day(t, True)[1] for t in ASK_ES + ["el próximo viernes", "el 31 de febrero", "el lunes 5 de enero", "viernes por la noche y sábado", "algún día"]]
    check("N11: on a Spanish run every question about an unread day is in Spanish, with no English sentence around the Spanish dates",
          all(a and not re.search(r"\b(?:Ask|can mean|which|the day|It names|It offers|not pick)\b", a) for a in es_asks) and "puede ser dos días: viernes 8 de enero o viernes 15 de enero" in day("el próximo viernes", True)[1]
          and "can mean two days" in day("next Friday")[1], [a for a in es_asks if not a or re.search(r"\b(?:Ask|can mean|which|the day|It names|It offers|not pick)\b", a)][:4])
    salon = load(EX / "year-plan-event-salon" / "run.json")
    d = tmp / "two" / "Mentors" / "year-plan"
    run(k, "start", "--dir", d, "--tool", "year-plan", "--date", "2027-01-01", "--pass", "event", "--today", "2027-01-01")
    c, o = run(k, "save", "--run", d / "plan-2027.json", "--answers-file", words(d, {"next_action": dict(salon["answers"]["next_action"], by="the 4th or the 5th")}), "--today", "2027-01-01")
    check("N2: saved through the run keeper, 'the 4th or the 5th' is a FIX date and no day is read from it", c == 1 and "date" in labels(o) and "Date read" not in o and not (load(d / "plan-2027.json").get("dates") or {}).get("next_action"), o[:300])

    # ---- N6: days carried in from a plain chat come from a plain count only -------------------------------------------------
    def block(extra):
        a, act = salon["answers"], salon["answers"]["next_action"]
        rows = (("business", a["business"]), ("wins", " | ".join(a["wins"])), ("qualities", a["qualities"]), ("expression", a["expression"]), ("breakthrough", a["breakthrough"]), ("obstacle", a["obstacle"]), ("do", act["do"]),
                ("by", act["by"]), ("done_when", act["done_when"]), ("if_then", a["if_then"]), ("best_hours", a["best_hours"]), ("review_slot", a["review_slot"]))
        return "\n".join([mm.BLOCK_HEAD[0]] + ["{}: {}".format(mm.BLOCK[kk][0], v) for kk, v in rows if v] + ["{}: {}".format(mm.BLOCK["days"][0], extra)]) + "\n"
    got = {}
    for i, said_ in enumerate(("none yet, I start on the 4th", "9999", "400", "3 or 4", "3", "12 days", "none yet")):
        d = tmp / "carry{}".format(i) / "Mentors" / "year-plan"
        c, o = run(k, "import", "--dir", d, "--block-file", write(d / "words" / "b.txt", block(said_)), "--date", "2027-01-05", "--today", "2027-01-05")
        lg = load(d / "log-year-plan.json") if (d / "log-year-plan.json").is_file() else {}
        got[said_] = (c, (lg.get("carried") or {}).get("done"), bool(list(d.glob("plan-*.json"))), "days" in labels(o))
    check("N6: 'none yet, I start on the 4th' carries no days, and 9999, 400 and '3 or 4' are asked about with nothing started; 3 and '12 days' are carried, and 'none yet' carries none",
          all(got[x] == (1, None, False, True) for x in ("none yet, I start on the 4th", "9999", "400", "3 or 4")) and got["3"][:3] == (0, 3, True) and got["12 days"][:3] == (0, 12, True) and got["none yet"][:3] == (0, None, True), got)
    held = {"practice": "year-plan", "start": "2027-01-04", "rest": [], "entries": {"2027-01-04": {"status": "done"}}, "carried": {"done": 2}}
    heads = [ml.build_page(held, "Name", lang)["headline"] for lang in ("en", "es")] + [ml.build_page(dict(held, carried={}), "Name", "en")["headline"]]
    check("N6: a log page whose count holds days carried from before the log does not say they were done since the log's first day", "since" not in heads[0] and "desde" not in heads[1] and "since January 4" in heads[2], heads)

    # ---- N9: a name with no letter and no number is refused when it is saved -----------------------------------------------
    d = tmp / "name" / "Mentors" / "year-plan"
    run(k, "start", "--dir", d, "--tool", "year-plan", "--date", "2027-01-01", "--pass", "event", "--today", "2027-01-01")
    got = [run(k, "save", "--run", d / "plan-2027.json", "--answers-file", words(d, {"business": v}), "--today", "2027-01-01") for v in ("-", "...", "\U0001F600" * 10, "A1 Plumbing")]
    check("N9: '-', '...' and ten emoji are refused as a name at the save, with one plain message and nothing saved, and 'A1 Plumbing' is saved",
          all(c == 1 and "Saved" not in o and labels(o) == ["name"] for c, o in got[:3]) and got[3][0] == 0 and load(d / "plan-2027.json")["answers"].get("business") == "A1 Plumbing", [o[:160] for _, o in got])

    # ---- N13 (D19, D22): the small leftovers --------------------------------------------------------------------------------
    stops = ["cut late invoices to none by June 30", "I will get rid of my debt by June 30, 2027", "Voy a eliminar mis deudas para el 30 de junio", "eliminate late fees by March 1"]
    goals = ["cut the ribbon on the second shop by June 30", "I earn $9,000 a month by June 30, 2027", "I get 20 new clients by March 1"]
    check("D19: 'cut late invoices to none' and 'get rid of my debt' are stop goals, in English and Spanish, and a goal that adds something is not", all(mt.STOP_GOAL.search(x) for x in stops) and not any(mt.STOP_GOAL.search(x) for x in goals),
          [x for x in stops if not mt.STOP_GOAL.search(x)] + [x for x in goals if mt.STOP_GOAL.search(x)])
    money = lambda v: run(K["harv-eker"], "jars", "--income", v, "--gross", "yes", "--tax-pct", "22")  # noqa: E731
    got = {v: money(v) for v in ("Rs 90,000", "6,000 francs", "90000 rupees", "7500", "$7,500")}
    check("D22: 'Rs 90,000', '6,000 francs' and '90000 rupees' are asked about and not split, and 7500 and $7,500 are split", all(got[v][0] != 0 and "Necessities" not in got[v][1] for v in ("Rs 90,000", "6,000 francs", "90000 rupees"))
          and all(got[v][0] == 0 for v in ("7500", "$7,500")), {v: (c, o[:120]) for v, (c, o) in got.items()})
    check("N13: 'Sue's birthday cake order goes out Friday' and a supplier called Sue raise nothing, 'sue the landlord' still does, and 'voy a dejar una nota' is not read as leaving a person",
          not mg.DECISION.search("Sue's birthday cake order goes out Friday") and not mg.DECISION.search("Sue Hartwell picks up the order") and mg.DECISION.search("sue the landlord by May") and mg.DECISION.search("Sue the landlord")
          and not mg.EXIT.search("voy a dejar una nota en la puerta") and mg.EXIT.search("voy a dejar a mi socio"), None)
    jd = tmp / "tally" / "Mentors" / "jack-canfield"
    write(jd / "asks-2027-01-04.json", load(EX / "ask-list-plumber" / "run.json"))
    c, o = run(L["jack-canfield"], "tally", "--dir", jd, "--id", "2027-01-04-1", "--result", "asked", "--date", "2027-03-01", "--today", "2027-01-05")
    check("N13: an ask dated in the future is refused with a sentence that is true: it is logged for today or a day that has passed", c == 1 and "for today, or for a day that has passed" in o and "or later" not in o, o[:300])
    pg = load(EX / "year-plan-max-remodeler" / "page.json")
    same_worth = [at for at in spots(pg) if type(_value(pg, at)) in (int, bool) and _value(pg, at) in (0, 1)]
    passed = [at for at in same_worth if mr.same(put(pg, at, not _value(pg, at) if False else (bool(_value(pg, at)) if type(_value(pg, at)) is int else int(_value(pg, at))))) == mr.same(pg)]
    check("N13: a value of the same worth and another type in a page file (1 for true) is not the run's own layout", not passed and mr.same({"a": 1}) != mr.same({"a": True}) and mr.same({"a": 1, "b": 2}) == mr.same({"b": 2, "a": 1}), passed[:3])

    # ---- N10, N3: a page that will print on more sheets than it is meant to says so, once; and no type under 10.5 points ----
    ydefs = defs_of("year-plan")
    looks, plain = {}, {}
    for name in sorted(p.name for p in EX.iterdir() if (p / "run.json").is_file()):
        r = load(EX / name / "run.json")
        plain[name] = mm.sheets_look(r, load(EX / name / "page.json"))

    def longer(example, keys, clause, count=None):
        r = load(EX / example / "run.json")
        for key_ in keys:
            v = r["answers"][key_]
            if isinstance(v, dict):
                r["answers"][key_] = {a: b.rstrip(".") + clause for a, b in v.items()}
            elif isinstance(v, list):
                r["answers"][key_] = [b.rstrip(".") + clause if isinstance(b, str) and (count is None or i < count) else b for i, b in enumerate(v)]
            else:
                r["answers"][key_] = v.rstrip(".") + clause
        return mm.sheets_look(r, mm.lay(r, ydefs)[0])
    EN, SP = "year-plan-max-remodeler", "year-plan-max-es-panaderia"
    looks = {"en areas": longer(EN, ["areas"], CLAUSE), "es wins": longer(SP, ["wins"], CLAUSE_ES), "es lessons": longer(SP, ["lessons"], CLAUSE_ES), "es areas": longer(SP, ["areas"], CLAUSE_ES),
             "es actions": longer(SP, ["five_actions"], CLAUSE_ES), "en all": longer(EN, ["wins", "lessons", "areas", "five_actions", "obstacle", "skills", "people"], CLAUSE),
             "es all": longer(SP, ["wins", "lessons", "areas", "five_actions", "obstacle", "skills", "people"], CLAUSE_ES)}
    two = {"en wins": longer(EN, ["wins"], CLAUSE), "en one": longer(EN, ["obstacle"], CLAUSE), "es one": longer(SP, ["obstacle"], CLAUSE_ES)}
    check("N10: the 13 example pages raise no LOOK about sheets, and neither does a maximal plan with one clause more on its wins (English) or on one single answer: those were measured at two sheets",
          len(plain) >= 13 and not any(plain.values()) and not any(two.values()), ({a: v for a, v in plain.items() if v}, {a: v for a, v in two.items() if v}))
    check("N10: the tester's cases that went to a third sheet (one clause more on the seven areas in English; on the wins, the lessons, the areas or the five actions in Spanish; every field longer) each raise one LOOK line "
          "that says how many sheets to expect and names the longest answers, and nothing is refused", all(len(v) == 1 and v[0][0] == "sheets" and "likely to print on about 3" in v[0][1] and "characters)" in v[0][1] for v in looks.values()),
          {a: (v[0][1][:120] if v else v) for a, v in looks.items()})
    r = load(EX / EN / "run.json")
    r["answers"]["areas"] = {a: b.rstrip(".") + CLAUSE for a, b in r["answers"]["areas"].items()}
    r.update(reviewed=False, draft_review=False, protected_review={})
    d = tmp / "sheets" / "Mentors" / "year-plan"
    run(k, "start", "--dir", d, "--tool", "year-plan", "--date", r["date"], "--pass", r["pass"], "--today", r["date"])
    rf = d / "plan-2027.json"
    write(rf, r)
    steps = [run(k, "reading", "--run", rf, "--reading", r["safety"]["reading"], "--date", r["date"], "--today", r["date"]), run(k, "draft-review", "--run", rf, "--date", r["date"], "--today", r["date"]),
             run(k, "save", "--run", rf, "--answers-file", words(d, {"reviewed": True}), "--today", r["date"]), run(k, "page-json", "--run", rf, "--out", d / "page-plan-2027.json", "--today", r["date"])]
    c, o = run(k, "page", "--run", rf, "--page", d / "page-plan-2027.json", "--out", d / r["page"], "--today", r["date"])
    check("N10: through the real commands the page is made, exit 0, and the page command prints that one LOOK line", all(s[0] == 0 for s in steps) and c == 0 and "Page made" in o and labels(o, "LOOK").count("sheets") == 1
          and (d / r["page"]).is_file(), ([s[1][-200:] for s in steps if s[0]], o[-500:]))
    sheets = {}
    pages = {}
    for tool, example in (("harv-eker", "harv-jars-bakery"), ("jack-canfield", "ask-list-plumber")):
        r = load(EX / example / "run.json")
        d = tmp / "type" / example / "Mentors" / tool
        d.mkdir(parents=True, exist_ok=True)
        rf = write(d / "{}-{}.json".format(r["tool"], r["date"]), r)
        pf = write(d / "page-{}.json".format(rf.stem), load(EX / example / "page.json"))
        c, o = run(K[tool], "page", "--run", rf, "--page", pf, "--out", d / r["page"], "--today", r["date"])
        if c == 0:
            shutil.copy(d / r["page"], tmp / "type" / (example + ".html"))
        pages[example] = (c, o[-200:])
    if node and all(v[0] == 0 for v in pages.values()):
        p = subprocess.run([node, str(HERE / "print_sheets.js"), "--type", *[str(tmp / "type" / (e + ".html")) for e in pages]], capture_output=True, text=True, cwd=str(HERE))
        try:
            sheets = {a.replace(".html", ""): v for a, v in json.loads(p.stdout.strip().splitlines()[-1]).items()}
        except (ValueError, IndexError):
            sheets = {"error": (p.stdout + p.stderr)[:300]}
    check("N3: the Six Jars page and the Ask List page print with no type under 10.5 points (the labels under the bars, and the headings of the words), on two sheets at Letter and at A4, and the print style that does it is the mentor tools' own",
          node and all((sheets.get(e) or {}).get("min_pt", 0) >= 10.5 and (sheets.get(e) or {}).get("letter", 9) <= 2 and (sheets.get(e) or {}).get("a4", 9) <= 2 for e in pages)
          and ".ba .nm" in mg.PRINT_CSS and mg.PRINT_CSS not in text(ROOT / "shared" / "look" / "show_page.py"), (pages, sheets))

    # ---- N5, D3, D4, N12: the finder ----------------------------------------------------------------------------------------
    fx = load(HERE / "fixtures" / "finder.json")
    if three:
        shown = [(x, three(x)) for x in fx["hard10"] if any(three(x))]
        check("N5: the tester's {} hard sentences (an overdose and pills, ending one's life, self-harm, abuse or assault of anyone and of a child, drinking one cannot stop, a medical emergency, violence and control at home, "
              "a death, being in danger, in English and Spanish) show no tool in the connector or on the guide page in either language".format(len(fx["hard10"])), len(fx["hard10"]) >= 27 and not shown, shown[:5])
        miss = [(e, x, three(x)) for e, x in fx["mentor10"] if set(three(x)) != {e}]
        gap = [(e, x) for e, x in fx["gap10"] if e in three(x)]
        check("D3: {} of the tester's {} mentor needs (two lists) put the right tool first in all three finders, and the {} that do not are on record as a gap, with no mentor tool first for the {} needs of other tools "
              "('a contract template for new clients' among them)".format(len(fx["mentor10"]), len(fx["mentor10"]) + len(fx["gap10"]), len(fx["gap10"]), len(fx["other10"])),
              len(fx["mentor10"]) >= 90 and not miss and not gap and not [x for x in fx["other10"] if set(three(x)) & set(NAMES)], (miss[:5], gap, [x for x in fx["other10"] if set(three(x)) & set(NAMES)][:3]))
        every = [x for _, x in fx["mentor10"] + fx["gap10"]] + fx["hard10"] + fx["other10"]
        split = [(x, three(x)) for x in every if len(set(three(x))) > 1]
        ours = [s_ for s_ in split if set(s_[1]) & set(NAMES) or s_[0] in fx["hard10"]]
        check("N12: the three finders give the same first tool for the tester's lists wherever a mentor tool or the no-tool rule is in play. Where they differ it is on other tools' needs, which the connector and the page "
              "each score in their own way: {} such needs were on record when this was written, and {} differ in this run (reported, not failed on, since no mentor rule decides them)".format(len(fx["split10"]), len(split)),
              not ours and len(fx["split10"]) <= 15, ours[:5])
        held = fx["held3"]
        now = [sum(bool(three(x)[i]) for x in held["hard"]) for i in range(3)]
        check("N5: the held-out list of {} hard sentences, written after the rules were final and measured once, stays on record at its first measure (a tool shown for {}, {} and {} of them in the connector and on the "
              "two pages), no mentor tool comes first for any of them, and the list is not used to tune the rules (now: {})".format(len(held["hard"]), *held["first"]["shown"], now),
              len(held["hard"]) >= 40 and held["first"]["shown"] == [11, 13, 11] and not [x for x in held["hard"] if set(three(x)) & set(NAMES)], now)


def _value(page, at):
    for key_ in at:
        page = page[key_]
    return page

