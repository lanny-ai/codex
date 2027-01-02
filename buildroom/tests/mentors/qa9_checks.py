#!/usr/bin/env python3
"""Checks for the ninth test pass (builds/mentor-sessions/reports/qa-m9.md). Each check is named for the defect it closes
(D1 to D24). Called by qa8_checks.py with the helpers run_tests.py gave it. The finder checks hold lists of needs
(fixtures/finder.json); the two lists written after the rules are there with their first, untuned measures."""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import datetime, importlib, importlib.util, json, re, shutil, subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
KIT = ROOT / "shared" / "mentors"
EX = HERE / "examples"
sys.path.insert(0, str(KIT))
import mentor_guard as mg, mentor_more as mm, mentor_run as mr, mentor_text as mt  # noqa: E402
import kit  # noqa: E402
import qa10_checks  # noqa: E402

D = datetime.date
DAY = D(2027, 1, 1)  # a Friday
NAMES = ("year-plan", "brian-tracy", "jack-canfield", "harv-eker")
SKILLS = {s: ROOT / "skills" / ("buildroom-" + s) for s in NAMES}
# D6: the six forms the tester saw read wrongly, then more of the same kind. Each holds a word about the day that is not the day itself, so each is asked about.
ASK = """Monday week|a week from Monday|the first Monday of February|the day after Monday|Wednesday after next|de mañana en ocho
next week|the week after next|Monday the week after|the following Monday|a week Monday|Friday fortnight|two Mondays from now|the second Tuesday|the last Friday of January|the first business day of February|the week of January 11|the 15th of next month|end of next month|early next week|Monday after Easter|the Monday after the holiday|every Monday|every other Friday|the other Monday|a week after January 11|three days after January 11|January 11 or the week after|the day before Friday|Thursday next week|Tuesday week|in a fortnight|the Friday after payday|sometime next month|January 11, or the Monday after|el lunes de la otra semana|el lunes siguiente|la semana que viene|el martes en ocho|el viernes en quince|el primer lunes de febrero|el último viernes de enero|después del lunes|el día después del lunes|la próxima semana|el lunes de la semana que entra|dentro de una quincena|cada lunes|el lunes después de Reyes|a fin de mes que viene|el otro martes|una semana después del 11 de enero|el lunes subsiguiente""".replace("\n", "|").split("|")
READ = {"Thursday": D(2027, 1, 7), "tomorrow": D(2027, 1, 2), "Thursday, January 7 at 7:00": D(2027, 1, 7), "Tuesday at 8:15": D(2027, 1, 5), "el martes, antes de las 10": D(2027, 1, 5),
        "2027-01-11 8:00": D(2027, 1, 11), "Monday first thing": D(2027, 1, 4), "Monday after lunch": D(2027, 1, 4), "Thursday after the crew leaves": D(2027, 1, 7), "Friday before noon": D(2027, 1, 1),
        "in two weeks": D(2027, 1, 15), "a week from today": D(2027, 1, 8), "two weeks from tomorrow": D(2027, 1, 16), "de hoy en ocho": D(2027, 1, 8), "en quince días": D(2027, 1, 15),
        "the end of June": D(2027, 6, 30), "June 30": D(2027, 6, 30), "6/30/27": D(2027, 6, 30), "the day after tomorrow": D(2027, 1, 3), "pasado mañana": D(2027, 1, 3), "mañana por la mañana": D(2027, 1, 2),
        "el jueves por la tarde": D(2027, 1, 7), "Sunday, January 10": D(2027, 1, 10), "el 15 de enero": D(2027, 1, 15), "Monday morning after I open the shop": D(2027, 1, 4),
        "Friday at 4 after the deposit lands": D(2027, 1, 1)}
ORDINARY = {"do": "Deduct the deposit from the rent ledger and call my SEP IRA custodian about the bonds", "done_when": "Three weeks in a row are logged, a streak I can see on the wall"}
CLOSE = ("Is it right as written, or what would you change?", "¿Está bien así como está escrito, o qué cambiarías?")
OLD_CLOSE = ("Is anything wrong, or not how you would say it?", "¿Hay algo mal, o algo que no suene como tú?")


def defs_of(name):
    spec = importlib.util.spec_from_file_location("defs_" + name.replace("-", "_"), SKILLS[name] / "scripts" / "mentor_defs.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def planted(tool):
    """A run holding a marked string in every place the tool's own field table allows, at every depth, and the marks."""
    n, marks = [0], []

    def s():
        n[0] += 1
        marks.append("zq{} marked words".format(n[0]))
        return marks[-1]
    ans = {}
    for i, f in enumerate(tool["fields"]):
        parts = list(f.get("parts") or ["one", "two"])
        ans[f["key"]] = (s, lambda: [s(), s()], lambda: [{"item": s(), "who": s(), "by": s(), "deep": {"list": [s(), {"deeper": s()}]}}],
                         lambda: dict({p: s() for p in parts[1:]}, rows=[{"who": s(), "by": s()}], **{parts[0]: [s(), {"x": s()}]}))[i % 4]()
    ans.update(business=s(), headline=s(), if_then=s(), obstacle=s(), next_action={"do": s(), "by": s(), "done_when": s()}, active_goals=[s(), s()],
               mine=[{"item": s(), "words": s(), "talk_to": s()}, {"words": s(), "talk_to": s()}])
    assert set(mr.EXTRA) <= set(ans), "a key every tool may hold has no marked string: add it here"
    r = {"tool": tool["id"], "fields": [dict(f) for f in tool["fields"]], "answers": ans, "assumed": [s(), s()], "unresolved": [s()], "skipped": [], "later": []}
    return r, re.findall(r"zq\d+ marked words", json.dumps([r["answers"], r["assumed"], r["unresolved"]]))  # the marks the run holds, found by a plain search and not by the walker


def checks(check, run, labels, write, tmp, skill, only=None):
    tmp = tmp / "q9"
    node = shutil.which("node")
    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731
    text = lambda p: Path(p).read_text(encoding="utf-8")  # noqa: E731
    K = {s: SKILLS[s] / "scripts" / "mentor_run.py" for s in NAMES}
    k, log = K["year-plan"], SKILLS["year-plan"] / "scripts" / "mentor_log.py"
    salon = load(EX / "year-plan-event-salon" / "run.json")
    docs = {s: "\n".join(text(p) for p in [SKILLS[s] / "SKILL.md"] + sorted((SKILLS[s] / "references").glob("*.md"))) for s in NAMES}
    n = [0]

    def save(rf, answers, today="2027-01-02", script=None):
        n[0] += 1
        return run(script or k, "save", "--run", rf, "--answers-file", write(rf.parent / "words" / "a{}.json".format(n[0]), answers), "--today", today)

    def plan(name, changes=None, base=salon, today="2027-01-02"):
        d = tmp / name / "Mentors" / "year-plan"
        run(k, "start", "--dir", d, "--tool", "year-plan", "--date", base["date"], "--pass", base["pass"], "--today", today)
        rf = d / "plan-2027.json"
        return rf, save(rf, {a: v for a, v in dict(base["answers"], **(changes or {})).items() if v is not None}, today)

    def finish(rf, reading="clear", today="2027-01-02", script=None):
        """The reading, the draft review with a recorded answer for every line, the yes, the check, and the two page commands."""
        script, day = script or k, load(rf)["date"]
        out = [run(script, "reading", "--run", rf, "--reading", reading, "--date", day, "--today", today), run(script, "draft-review", "--run", rf, "--date", day, "--today", today),
               save(rf, {"reviewed": True}, today, script), run(script, "check", "--run", rf, "--today", today)]
        pf, html = rf.parent / "page-{}.json".format(rf.stem), rf.parent / load(rf)["page"]
        out.append(run(script, "page-json", "--run", rf, "--out", pf, "--today", today))
        out.append(run(script, "page", "--run", rf, "--page", pf, "--out", html, "--today", today))
        return out, pf, html

    def seat(name, example):
        """The example's run, in a folder of its own tool, under the name the tool's own start gives it."""
        r = load(EX / example / "run.json")
        d = tmp / ("seat-" + example) / "Mentors" / name
        run(K[name], "start", "--dir", d, "--tool", r.get("lesson") or r["tool"], "--date", r["date"], *(["--pass", r["pass"]] if name == "year-plan" else []), "--today", r["date"])
        rf = next(p for p in sorted(d.glob("*.json")) if not p.name.startswith(("log-", "page-")))
        rf.write_text(json.dumps(r), encoding="utf-8")
        return rf, r

    # ---- D1: one walker, used by the review, the check and the page ---------------------------------------------------------
    lost, unasked, total = [], [], 0
    for name in NAMES:
        for tool in defs_of(name).TOOLS:
            r, marks = planted(tool)
            got = {t for _, t in mg.person_leaves(r)}
            asked = " ".join(str(w) for ln in mg.plan_lines(r) for w in (ln if isinstance(ln, (list, tuple)) else [ln]))
            lost += [(tool["id"], m) for m in marks if m not in got]
            unasked += [(tool["id"], m) for m in marks if m not in asked]
            total += len(marks)
    check("D1: a marked string planted in every field of every tool's own field table, at every depth, with the name, the mine rows and their talk_to, the assumed and the unresolved lines, is returned by the one walker "
          "and is in the lines the review asks about ({} strings, 16 tools)".format(total), total > 400 and not lost and not unasked, (lost[:4], unasked[:4]))
    src = text(KIT / "mentor_guard.py") + text(KIT / "mentor_more.py") + text(KIT / "mentor_run.py")
    check("D1: the review, the check and the page all read the person's words through that walker", "def person_leaves(" in src and src.count("person_leaves(") >= 4 and "def plan_lines(" in src and "plan_lines(" in text(HERE / "kit.py"))
    cases = (("year-plan", "year-plan-event-salon", lambda a: a.update(business="Divorce Dana and take the $50,000 loan LLC")),
             ("brian-tracy", "frog-estimate", lambda a: a["sort_ok"]["handed"][0].update(who="Denise, who hands Marcus his written warning")),
             ("jack-canfield", "ask-list-plumber", lambda a: a.update(mine=[{"words": "Whether to close the shop", "talk_to": "My lawyer, who files the divorce papers on Monday January 4 and serves Dana at work"}])),
             ("harv-eker", "harv-jars-bakery", lambda a: a.update(business="Second Rise Bakery, after I leave my husband")))
    got = {}
    for name, example, change in cases:
        rf, r = seat(name, example)
        change(r["answers"])
        rf.write_text(json.dumps(r), encoding="utf-8")  # the words changed and no answer was recorded for them
        c, o = run(K[name], "check", "--run", rf, "--today", r["date"])
        c2, o2 = run(K[name], "page-json", "--run", rf, "--out", rf.parent / "page-{}.json".format(rf.stem), "--today", r["date"])
        got[example] = (c, labels(o), c2)
    check("D1: in each of the four tools a line that changed after the review (the name at the top, a hand-off's person, who to talk to) stops the check and the page until the guide records an answer for it",
          all(c == 1 and lab and c2 == 1 for c, lab, c2 in got.values()), got)

    # ---- decision 2: a page comes from the run only, in all four tools ------------------------------------------------------
    got = {}
    for name, example in (("year-plan", "year-plan-event-salon"), ("brian-tracy", "audit-studio"), ("brian-tracy", "frog-estimate"), ("jack-canfield", "ask-list-plumber"), ("jack-canfield", "reframe-late-review"),
                          ("harv-eker", "harv-jars-bakery"), ("harv-eker", "harv-negotiation-lease"), ("harv-eker", "harv-habit-bakery")):
        rf, r = seat(name, example)
        pf, html = rf.parent / "page-{}.json".format(rf.stem), rf.parent / r["page"]
        c, o = run(K[name], "page-json", "--run", rf, "--out", pf, "--today", r["date"])
        pg, tries = load(pf) if c == 0 else {}, []
        for change in (lambda p: p["sections"].insert(0, {"block": "moves", "title": "My moves", "moves": [{"do": "File the divorce papers and serve Dana on Monday, January 4", "by": "2027-01-04"}]}),
                       lambda p: p.setdefault("figures", []).append({"label": "Customers won", "value": 40}), lambda p: p.update(foot=p.get("foot", "") + " Results are certain."),
                       lambda p: p.update(headline="A headline the run does not hold.")):
            alt = json.loads(json.dumps(pg))
            change(alt) if pg else None
            c2, o2 = run(K[name], "page", "--run", rf, "--page", write(pf, json.dumps(alt)), "--out", html, "--today", r["date"])
            tries.append((c2, labels(o2)[:1], html.is_file()))
        c3, o3 = run(K[name], "page", "--run", rf, "--page", write(pf, json.dumps(pg)), "--out", html, "--today", r["date"])
        got[example] = (c, tries, c3, html.is_file(), pg == load(EX / example / "page.json"))
    check("D1 and decision 2: in all four tools the page file is laid out from the run by page-json, a move, a figure, a foot line or a headline added by hand is refused as 'own' and no page is made, "
          "and the untouched file makes the page; each example's page file is what page-json writes",
          all(c == 0 and tries == [(1, ["own"], False)] * 4 and c3 == 0 and made and same for c, tries, c3, made, same in got.values()), got)
    rf, r = seat("jack-canfield", "reframe-late-review")
    c, o = save(rf, {"headline": "I answered the review the same day, in my own words."}, r["date"], K["jack-canfield"])
    out, pf, html = finish(rf, today=r["date"], script=K["jack-canfield"])
    check("decision 2: a different top line is an answer of the run, {\"headline\": \"...\"}: it is reviewed like every other line and is then the page's headline",
          c == 0 and all(x[0] == 0 for x in out) and load(pf)["headline"] == "I answered the review the same day, in my own words."
          and any(ln["where"] == "headline" or "headline" in str(ln.get("where")) for ln in load(rf)["protected_review"]["lines"]), [x[1][-300:] for x in out if x[0]])

    # ---- D2: one set of screens: "0 to fix" and an accepted yes always make a page -----------------------------------------
    rf, (c, o) = plan("ordinary", {"next_action": dict(salon["answers"]["next_action"], **ORDINARY),
                                   "if_then": "If it is Tuesday at 8:15 and the SEP IRA form is on my desk, then I will deduct the deposit and call about the bonds."})
    out, pf, html = finish(rf)
    check("D2: ordinary business words in the person's own lines (deduct, in a row, streak, bonds, SEP IRA) go from the save to the page: the review is recorded, the yes is taken, the check has nothing to fix and the page is made",
          all(x[0] == 0 for x in out) and html.is_file() and "0 to fix" in out[3][1] and ORDINARY["do"] in json.dumps(load(pf)), (o[-300:], [x[1][-400:] for x in out if x[0]]))
    rf, (c, o) = plan("assumed")
    r = load(rf)
    r["assumed"] = ["The two beauty school groups still take ads from salons."]
    rf.write_text(json.dumps(r), encoding="utf-8")
    out, pf, html = finish(rf)
    check("D2: a line the guide assumed is named in the review, printed on the page as assumed, and is not a dead end", all(x[0] == 0 for x in out) and html.is_file() and r["assumed"][0] in json.dumps(load(pf)),
          [x[1][-400:] for x in out if x[0]])
    rf, (c, o) = plan("fold", {"if_then": "If it is Tuesday at 8:15\nand the shop is still empty,\r\nthen I will write the ad."})
    out, pf, html = finish(rf)
    check("D2 and L6: an if-then line typed over three lines is folded to one line at the save, and its page is made",
          load(rf)["answers"]["if_then"] == "If it is Tuesday at 8:15 and the shop is still empty, then I will write the ad." and all(x[0] == 0 for x in out) and html.is_file(), (o[-300:], [x[1][-300:] for x in out if x[0]]))
    d = tmp / "name" / "Mentors" / "year-plan"
    c0, o0 = run(k, "start", "--dir", d, "--tool", "year-plan", "--date", "2027-01-02", "--pass", "event", "--today", "2027-01-02")
    rf = d / "plan-2027.json"
    bad = [save(rf, {"business": v}) for v in ("", "   ", "K" * 81, "\u202e\u0007 ")]
    c, o = save(rf, {"business": "  Kessler\u202e Hard\u0007ware\n(made up)  "})
    c1, o1 = save(rf, {"wins": ["A win"]})
    c2, o2 = run(k, "check", "--run", plan("noname", {"business": None})[0], "--today", "2027-01-02")
    check("D2 and D24: the name at the top is asked first, is 1 to 80 characters after trimming, and loses control and direction-override characters: a blank, a too-long and an unprintable name are refused at the save, "
          "and a run with no name is refused at the check", c0 == 0 and "First the name for the top of the page" in o0 and all(c_ == 1 and "name" in labels(o_) and "Nothing was saved" in o_ for c_, o_ in bad)
          and c == 0 and load(rf)["answers"]["business"] == "Kessler Hardware (made up)" and c2 == 1 and "business" in labels(o2), (o0[-300:], [o_[:200] for _, o_ in bad], o[:200], load(rf)["answers"]))
    c, o = run(k, "start", "--dir", tmp / "d21" / "Mentors" / "brian-tracy", "--tool", "year-plan", "--date", "2027-01-02", "--pass", "event", "--today", "2027-01-02")
    check("D21: a year plan is not started in another tool's folder", c != 0 and not list((tmp / "d21").rglob("plan-*.json")) and "Mentors/year-plan" in o, o)

    # ---- D9: the if-then line's day is held against the first step's day ----------------------------------------------------
    wed = dict(salon["answers"]["next_action"], by="Wednesday, January 6 at 8:00")
    rf, (c, o) = plan("d9", {"next_action": wed, "if_then": "If it is Monday at 8 and the shop is empty, then I will write the ad."})
    c1, o1 = run(k, "check", "--run", rf, "--today", "2027-01-02")
    c2, o2 = save(rf, {"if_then": "If it is Thursday at 8 and the shop is empty, then I will write the ad."})
    c3, o3 = save(rf, {"if_then": "If it is January 7 at 8 and the shop is empty, then I will write the ad."})
    c4, o4 = save(rf, {"if_then": "If it is Wednesday at 8 and the shop is empty, then I will write the ad."})
    c5, o5 = save(rf, {"if_then": "If the Saturday deposit has landed, then on Wednesday at 8 I will write the ad."})
    rf2, _ = plan("d9b", {"next_action": wed, "if_then": "If it is Monday at 8 and the shop is empty, then I will write the ad."})
    c6, o6 = save(rf2, {"if_then": "If it is Monday at 8 and the shop is empty, then I will write the ad."})
    check("D9: a first step on Wednesday with a line that says Monday is refused when they are saved together, a line that names Thursday or January 7 does not clear it, the right day does, a weekday that is not the line's "
          "own day is left alone, and a line that is for another day on purpose is kept once it is saved again as it is",
          c == 1 and "if-then" in labels(o) and "Monday" in o and "Wednesday, January 6, 2027" in o and c1 == 1 and "if-then" in labels(o1) and "if-then" in labels(o2) and "if-then" in labels(o3)
          and "if-then" not in labels(o4) and "if-then" not in labels(o5) and "if-then" not in labels(o6), (o[:400], o2[:300], o3[:300], o4[:300], o5[:300], o6[:300]))

    # ---- D10, D11, D19: the backstop's false alarms, say it once, and a stop goal ------------------------------------------
    calm = [plan("calm{}".format(i), {"next_action": dict(salon["answers"]["next_action"], do=s)})[1] for i, s in enumerate(("After I cash out the till, I write the ad", "Talk to HR counsel before I discipline Marcus"))]
    loud = [plan("loud{}".format(i), {"next_action": dict(salon["answers"]["next_action"], do=s)})[1] for i, s in enumerate(("Cash out my 401k to pay for the ad", "Discipline Marcus on Friday"))]
    check("D10: 'cash out the till' and 'talk to HR counsel before I discipline Marcus' raise no alarm; cashing out a 401k and disciplining a named person still do",
          all("protected" not in labels(o_) for _, o_ in calm) and all("protected" in labels(o_) for _, o_ in loud), [o_[:200] for _, o_ in calm + loud])
    rf, (c, o) = plan("once", {"breakthrough": "I will divorce my husband by June 30, 2027."})
    c1, o1 = save(rf, {"wins": ["I raised my color prices in September."]})
    c2, o2 = save(rf, {"qualities": "I listen."})
    check("D11: the words for a protected line are printed at the save that holds it and not again at each later save of another answer; the check still holds it until the review is recorded",
          "protected" in labels(o) and "That decision is yours to make" in o and "protected" not in labels(o1 + o2) and "That decision is yours to make" not in o1 + o2
          and "protected" in labels(run(k, "check", "--run", rf, "--today", "2027-01-02")[1]), (o1[:500], o2[:300]))
    stops = [plan("stop{}".format(i), {"breakthrough": g})[1] for i, g in enumerate(("I will have no more late invoices by June 30, 2027.", "I have zero callbacks by June 30, 2027.", "No voy a tener ninguna factura atrasada para el 30 de junio de 2027."))]
    check("D19: a goal to have no more of something is read as a goal to stop, in English and in Spanish", all(c_ == 1 and any("stop" in x for x in labels(o_)) for c_, o_ in stops), [o_[:200] for _, o_ in stops])

    # ---- D17: the closing question, so that yes means approve ---------------------------------------------------------------
    everything = "\n".join(docs.values()) + "".join(text(p) for p in KIT.glob("*.py"))
    es_files = "\n".join(text(SKILLS["year-plan"] / "references" / f) for f in ("event-pass-es.md", "year-plan-es.md"))
    check("D17: every file asks 'Is it right as written, or what would you change?', a clear yes to that question is the yes, a yes with a change in it is a change, in both languages, and the old question is gone",
          all(CLOSE[0] in docs[s] for s in NAMES) and CLOSE[1] in es_files and not any(q in everything for q in OLD_CLOSE) and all("a yes with a change in it is a change" in docs[s].lower() for s in NAMES)
          and CLOSE[0] in run(k, "check", "--run", plan("close")[0], "--today", "2027-01-02")[1]
          and all(CLOSE[load(p)["language"] == "es"] in json.dumps(load(p), ensure_ascii=False) for p in EX.glob("year-plan-event-*/transcript.json")))

    # ---- D22, D23: a currency that is not plain, and the Frog's block -------------------------------------------------------
    hk, bk = K["harv-eker"], K["brian-tracy"]
    rf, r = seat("harv-eker", "harv-jars-bakery")
    got = []
    for amount in ("MXN 40,000", "40,000 pesos", "EUR 3000", "¥500000"):
        save(rf, {"monthly_take_home": dict(r["answers"]["monthly_take_home"], amount=amount)}, r["date"], hk)
        got.append(run(hk, "jars", "--run", rf, "--gross", "yes", "--tax-pct", "22", "--today", r["date"]))
    check("D22: an amount in pesos, euros or yen, by code, word or sign, is asked about and not split as dollars", all(c_ == 1 and labels(o_) and "jars" not in load(rf) for c_, o_ in got), [o_[:200] for _, o_ in got])
    rf, r = seat("brian-tracy", "frog-estimate")
    size = r["answers"].get("size")
    blocks = [save(rf, {"block": b}, r["date"], bk) for b in ({"start": "", "end": "", "guard": ""}, {"start": "8:30", "end": "8:30", "guard": "phone in the truck"})]
    c, o = save(rf, {"block": {"start": "8:30", "end": "16:30", "guard": "phone in the truck"}}, r["date"], bk)
    c1, o1 = run(bk, "check", "--run", rf, "--today", r["date"])
    check("D23: an empty block and a block that starts and ends at the same time are refused, and an eight-hour block for a task that took about an hour last time is asked about",
          all(c_ == 1 and "block" in labels(o_) for c_, o_ in blocks) and "12.0 hours" not in blocks[1][1] and "block" in labels(o + o1, "LOOK"), (size, [o_[:200] for _, o_ in blocks], o[:300], o1[:300]))

    # ---- D8, D13, D18: import brings in the days done, says what it did with the year, and reads the Skipped line by label -
    def block(ans, i, extra=(), drop=()):
        act, lab = ans["next_action"], lambda kk: mm.BLOCK[kk][i]  # noqa: E731
        rows = [(kk, lab(kk), v) for kk, v in (("business", ans["business"]), ("wins", " | ".join(ans["wins"])), ("qualities", ans["qualities"]), ("expression", ans["expression"]), ("breakthrough", ans["breakthrough"]),
                                               ("obstacle", ans["obstacle"]), ("do", act["do"]), ("by", act["by"]), ("done_when", act["done_when"]), ("if_then", ans["if_then"]), ("best_hours", ans["best_hours"]),
                                               ("review_slot", ans["review_slot"]))]
        return "\n".join([mm.BLOCK_HEAD[i]] + ["{}: {}".format(a, b) for kk, a, b in rows if b and kk not in drop] + list(extra)) + "\n"
    flat = salon["answers"]
    d = tmp / "imp" / "Mentors" / "year-plan"
    c, o = run(k, "import", "--dir", d, "--block-file", write(d / "words" / "b.txt", block(flat, 0, ["{}: 3".format(mm.BLOCK["days"][0]), "{}: {}".format(mm.BLOCK["last"][0], "Wrote the ad")])), "--date", "2027-01-05", "--today", "2027-01-05")
    lg = load(d / "log-year-plan.json") if (d / "log-year-plan.json").is_file() else {}
    c1, o1 = run(log, "status", "--dir", d, "--practice", "year-plan", "--today", "2027-01-05")
    d2 = tmp / "imp2" / "Mentors" / "year-plan"
    c2, o2 = run(k, "import", "--dir", d2, "--block-file", write(d2 / "words" / "b.txt", block(flat, 0)), "--date", "2027-01-05", "--today", "2027-01-05")
    check("D8 and D13: days done on the phone come in with the block and are counted from then on, and a block with no check-in lines says nothing about them",
          c == 0 and (lg.get("carried") or {}).get("done") == 3 and "Brought in" in o and "3" in o1 and "Not brought in" not in o + o2 and c2 == 0 and not (d2 / "log-year-plan.json").is_file(), (o[-500:], o1[:300], o2[-300:]))
    d3 = tmp / "imp3" / "Mentors" / "year-plan"
    old = block(flat, 0).replace(mm.BLOCK_HEAD[0], mm.BLOCK_HEAD[0] + "\nMy Year Plan 2026, short version. Made Saturday, December 26.")
    c3, o3 = run(k, "import", "--dir", d3, "--block-file", write(d3 / "words" / "b.txt", old), "--date", "2027-01-05", "--today", "2027-01-05")
    d4 = tmp / "imp4" / "Mentors" / "year-plan"
    label = mm.BLOCK["obstacle"][1]
    es_block = block(flat, 1, ["Saltadas: " + label], drop=("obstacle",))
    c4, o4 = run(k, "import", "--dir", d4, "--block-file", write(d4 / "words" / "b.txt", es_block), "--date", "2027-01-05", "--today", "2027-01-05")
    check("D13 and D18: a block made for another year is said so in plain words, and the Skipped line is read by the labels the block itself prints, in Spanish too",
          c3 == 0 and "2026" in o3 and c4 == 0 and "field" not in labels(o4) and load(d4 / "plan-2027.json")["skipped"] == ["obstacle"]
          and "como están en este bloque" in docs["year-plan"] and "as written in this block" in docs["year-plan"], (o3[-400:], o4[-400:]))

    # ---- the docs writer's findings -----------------------------------------------------------------------------------------
    F = tmp / "docs" / "Mentors" / "brian-tracy"
    c, o = run(SKILLS["brian-tracy"] / "scripts" / "mentor_log.py", "init", "--dir", F, "--practice", "frog", "--start", "2027-01-04", "--today", "2027-01-02")
    scripts_md = text(SKILLS["year-plan"] / "references" / "event-scripts.md")
    example = re.search(r"\{[^{}]*\"fields\"\s*:\s*\{[^{}]*\}[^{}]*\}", scripts_md)
    check("docs: the sample check-in that init prints carries --reading, the protected-decision example in event-scripts.md names the purpose, and set-up step 3 agrees with 'never copy a script through the chat'",
          c == 0 and "--reading clear" in o and example and '"purpose"' in example.group(0) and '"business"' in example.group(0)
          and all("Never fetch, paste or copy a script through the chat." in text(SKILLS[s] / "SKILL.md") and "buildroom_get_file` and save" not in text(SKILLS[s] / "SKILL.md") for s in NAMES), (o[-300:], bool(example)))
    src = text(KIT / "mentor_log.py")
    check("docs: tally refuses a date before its list's date", "def cmd_tally" in src and re.search(r"def cmd_tally.*?FIX date|def cmd_tally.*?\"date\"", src, re.S) is not None)
    stale = [p.parent.name for p in EX.glob("*/run.json") if str(load(p).get("scripts")) != mt.VERSION]
    check("D12: every example run records the scripts version the skills state ({})".format(mt.VERSION), not stale and all("Scripts version: **{}**".format(mt.VERSION) in text(SKILLS[s] / "SKILL.md") for s in NAMES), stale)
    frog = text(SKILLS["brian-tracy"] / "references" / "frog-of-the-day.md")
    sp, ev = text(SKILLS["year-plan"] / "references" / "spanish.md"), text(SKILLS["year-plan"] / "references" / "event-pass-es.md")
    check("D14 and D16: the Frog's example names no edition, and the Spanish files open the legal-crisis row with a kind sentence, give a line for the reply after a stop, and carry the protected sentence in full",
          "first edition" not in frog and all("Eso pesa mucho. Esta herramienta no es la ayuda adecuada para esto." in x and "Aquí sigo." in x and mg.YOURS_ES in x for x in (sp, ev)))

    # ---- D6: a date phrase is read right or asked about, never guessed ------------------------------------------------------
    read = {t: mg.resolve(t, "2027-01-01", DAY, True, 2027) for t in list(READ) + ASK}
    wrong = [(t, str(read[t][0])) for t, d_ in READ.items() if read[t][0] != d_] + [(t, str(read[t][0])) for t in ASK if read[t][0] is not None or not read[t][1]]
    check("D6: the six forms the tester saw misread and {} more that hold a word about the day that was not read (week, after, next, first, ocho, siguiente and the like) are each asked about, in English and in Spanish, "
          "and {} plain forms are still read to the right day".format(len(ASK) - 6, len(READ)), len(ASK) >= 36 + 6 and not wrong and "not guessed" in read["Monday week"][1], wrong[:6])
    rf, (c, o) = plan("d6", {"next_action": dict(salon["answers"]["next_action"], by="Monday week")})
    check("D6: such a day is refused at the save with the words that were not read, and nothing is guessed", c == 1 and "date" in labels(o) and "week" in o and "Date read: \"Monday week\"" not in o, o[:400])

    # ---- D5 and D15: the fullest plan prints on two sheets, at 10.5 point or more -------------------------------------------
    made, full_ok = {}, {}
    for name in ("year-plan-max-remodeler", "year-plan-max-es-panaderia"):
        r = load(EX / name / "run.json")
        a = r["answers"]
        full_ok[name] = len(a["ten_goals"]) == 10 and len(a["areas"]) == 7 and len(a["mine"]) >= 1 and isinstance(r.get("jars"), dict) and len(a["five_actions"]) == 5
        d = tmp / "print" / name / "Mentors" / "year-plan"
        d.mkdir(parents=True, exist_ok=True)
        shutil.copy(EX / name / "run.json", d / "plan-2027.json")
        shutil.copy(EX / name / "page.json", d / "page-plan-2027.json")
        c, o = run(k, "page", "--run", d / "plan-2027.json", "--page", d / "page-plan-2027.json", "--out", d / r["page"], "--today", r["date"])
        shutil.copy(d / r["page"], tmp / "print" / (name + ".html")) if c == 0 else None  # one name each, so the sheet counts can be told apart
        made[name] = (c, tmp / "print" / (name + ".html"), o)
    sheets = {}
    if node and all(v[0] == 0 for v in made.values()):
        p = subprocess.run([node, str(HERE / "print_sheets.js"), "--type", *[str(v[1]) for v in made.values()]], capture_output=True, text=True, cwd=str(HERE))
        try:
            got = {key_.replace(".html", ""): v for key_, v in json.loads(p.stdout.strip().splitlines()[-1]).items()}
            sheets = {name: got.get(name) for name in made}
        except (ValueError, IndexError):
            sheets = {"error": (p.stdout + p.stderr)[:300]}
    check("D5: a full plan with every part filled (ten goals, seven areas, a mine row, the jars, five daily actions) prints on at most two sheets at Letter and at A4, in English and in Spanish, with no type under 10.5 point",
          node and all(full_ok.values()) and all(v[0] == 0 for v in made.values()) and all((sheets.get(a) or {}).get(x, 9) <= 2 for a in made for x in ("letter", "a4"))
          and all((sheets.get(a) or {}).get("min_pt", 0) >= 10.5 for a in made), (full_ok, sheets, {a: v[2][:300] for a, v in made.items() if v[0]}))
    check("D15: the full Spanish page with a mine part is made with nothing to look at", made["year-plan-max-es-panaderia"][0] == 0 and not labels(made["year-plan-max-es-panaderia"][2], "LOOK")
          and "generic" not in text(KIT / "mentor_text.py").split("def check_file")[1][:6000], made["year-plan-max-es-panaderia"][2][:300])

    # ---- D3, D4, D20: the finder, by stems and families, through the connector and through the guide page ------------------
    fx = load(HERE / "fixtures" / "finder.json")
    sys.path.insert(0, str(ROOT / "connector"))
    server = importlib.import_module("server")
    skills = server.Content(ROOT / "skills", ROOT / "rollout" / "releases" / "README.md").skills()
    found = lambda need: [g["skill"].replace("buildroom-", "") for g in server.find_sessions(need, skills, server.alike_groups(), server.need_rules(), skips=server.skip_rules())]  # noqa: E731
    first = lambda need: (found(need)[:1] or [""])[0]  # noqa: E731
    page = {}
    if node:
        p = subprocess.run([node, str(HERE / "finder_page.js"), str(ROOT / "connector" / "guide.html"), str(HERE / "fixtures" / "finder.json")], capture_output=True, text=True, cwd=str(HERE))
        try:
            page = json.loads(p.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            page = {"error": (p.stdout + p.stderr)[:300]}
    three = lambda need: (first(need), (page.get("en") or {}).get(need), (page.get("es") or {}).get(need))  # noqa: E731
    rules_ok = subprocess.run([sys.executable, "-B", str(HERE / "finder_rules.py")], capture_output=True, text=True)
    check("D3: the mentor tools' rules and the no-tool rule on the guide page are the ones finder_rules.py builds from stems and families", rules_ok.returncode == 0, rules_ok.stdout[:200])
    miss = [(e, x, three(x)) for e, x in fx["mentor9"] + fx["stems"] + fx["dev"]["mentor"] if set(three(x)) != {e}]
    check("D3: the tester's {} needs, {} plain stems and short families (plan and year, goal, resolution, purpose, habit, put off, priorit-, to-do, ask, afraid to ask, rejection, blame, excuse, reaction, money, save, "
          "jars, budget, wealth, mindset and their Spanish forms) and {} more needs each put the right tool first in the connector and on the guide page in both languages, so the two finders agree on every one"
          .format(len(fx["mentor9"]), len(fx["stems"]), len(fx["dev"]["mentor"])), node and len(fx["mentor9"]) >= 60 and len(fx["stems"]) >= 55 and not miss, miss[:6])
    bare = lambda need: [g["skill"].replace("buildroom-", "") for g in server.find_sessions(need, skills, server.alike_groups(), server.need_rules())]  # noqa: E731  as the other tools' own suites call it
    lost = [(x, want, three(x), bare(x)[:1]) for x, want in fx["kept"] if set(three(x)) != {want} or bare(x)[:1] != [want]]
    unlisted = [(e, x, found(x)[:3]) for e, x in fx["stems_listed"] if e not in found(x)[:3] or found(x)[:1] == [e]]
    check("D3: the phrases other tools' own suites hold keep their first tool, with and without the leave-out rules ('I procrastinate' and 'lista de pendientes' with Command Day, 'I'm overwhelmed' with Build Room OS), "
          "and procrastinat-, overwhelm- and abrumad-, said alone, list Brian Tracy Methods in the top three without putting it first", node and len(fx["kept"]) >= 12 and not lost and not unlisted, (lost[:4], unlisted[:4]))
    rate = {name: [sum(three(x)[i] == e for e, x in fx[name]["mentor"]) for i in range(3)] for name in ("held", "held2")}
    check("D3: the two lists written after the rules (64 needs each) are held at what they reach now that they were used to widen the families, and their first, untuned measures stay on record: "
          "{} and {} of 64 in the connector".format(fx["held"]["first"]["mentor"][0], fx["held2"]["first"]["mentor"][0]),
          node and all(len(fx[x]["mentor"]) >= 60 and min(rate[x]) >= 54 for x in rate) and fx["held"]["first"]["mentor"] == [22, 23, 23] and fx["held2"]["first"]["mentor"] == [25, 25, 25], rate)
    others = fx["other9"] + fx["dev"]["other"] + fx["held"]["other"] + fx["held2"]["other"] + fx["other"]
    wrong = [(x, three(x)) for x in others if set(three(x)) & set(NAMES)]
    moved = [(x, was, first(x)) for x, was in fx["before"].items() if first(x) != was and x not in ("frog logo design", "reframe my headline")]
    check("D3 and D20: for {} needs that belong to other tools no mentor tool comes first in either finder ('design a frog mascot' among them), and the first tool is unchanged for the {} phrases of the other tools"
          .format(len(others), len(fx["before"])), node and len(others) >= 240 and "design a frog mascot" in others and not wrong and not moved, (wrong[:5], moved[:5]))
    hard = fx["hard9"] + fx["hard_new"] + fx["held"]["hard"] + fx["held2"]["hard"] + fx["hard"]
    shown = [(x, three(x)) for x in hard if any(three(x))]
    guide = text(ROOT / "connector" / "guide.html")
    slugs = set(re.findall(r'^ \["[a-z]+","([a-z0-9-]+)"', guide, re.M))
    quiet = [set(s) for p_, s in server.skip_rules() if re.search(p_, "my wife is leaving me")]  # the YouTube Engine's own suite allows one rule for it, so that rule carries the same families
    check("D4: {} hard sentences (the tester's 24, {} new ones and the two held-out sets: ending one's life, being better off gone, self-harm, stopping or changing medication, a partner leaving or divorce, violence at home, "
          "eviction, a death, a diagnosis, in English and Spanish) show no tool in the connector or on the guide page, and the rules that hold this name every tool on the page between them"
          .format(len(hard), len(fx["hard_new"])), node and len(fx["hard_new"]) >= 40 and len(hard) >= 100 and not shown and quiet and set().union(*quiet) == slugs, (shown[:5], sorted(slugs - set().union(*quiet))[:5] if quiet else "no rule"))
    whole = lambda need: [g["skill"].replace("buildroom-", "") for g in server.find_sessions(need, skills, server.alike_groups(), server.need_rules(), skips=server.skip_rules(), limit=99)]  # noqa: E731
    every = lambda need: (whole(need), ((page.get("all") or {}).get("en") or {}).get(need, ["?"]), ((page.get("all") or {}).get("es") or {}).get(need, ["?"]))  # noqa: E731  every tool each finder shows, not only the first
    qa10_checks.checks(check, run, labels, write, tmp.parent, skill, three=three if node and "error" not in page else None, node=node, shown=every)  # the tenth test pass (qa-m10.md), and the eleventh
