#!/usr/bin/env python3
"""Checks for the twelfth test pass and the release review (builds/mentor-sessions/reports/qa-m12.md, RELEASE-DECISION.md).
Each check is named for the defect it closes (D1 to D9) or the release item (R). Called by qa10_checks.py with the finders
qa9_checks.py already asked: three(need) is the first tool each gives (the connector, the guide page in English and in
Spanish)."""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import datetime, importlib, json, re  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
KIT = ROOT / "shared" / "mentors"
EX = HERE / "examples"
sys.path.insert(0, str(KIT))
import mentor_guard as mg, mentor_log as ml, mentor_more as mm, mentor_run as mr, mentor_text as mt  # noqa: E402

DAY = datetime.date(2027, 1, 1)  # a Friday
NAMES = ("year-plan", "brian-tracy", "jack-canfield", "harv-eker")
SKILLS = {s: ROOT / "skills" / ("buildroom-" + s) for s in NAMES}
# D1: the tester's refused goals (the first nine lines: eight goals, one of them in three date forms), each with the day its deadline names
REFUSED = (("I will hand off month end closing for 20 clients by June 30", "2027-06-30"), ("I will hand off month end closing for 20 clients by June 30, 2027", "2027-06-30"),
           ("I will hand off month end closing for 20 clients by 6/30/27", "2027-06-30"), ("I will have year end tax packets out for all 31 clients by March 1", "2027-03-01"),
           ("I will fill every Saturday in December with a party booking by September 30", "2027-09-30"), ("I will close every month by the 10th starting in March, for all clients, by June 30", "2027-06-30"),
           ("I will hire a second stylist before prom season in May, by April 1", "2027-04-01"), ("Voy a tener vendidos 150 pasteles para el D\u00eda de las Madres en mayo, para el 30 de abril", "2027-04-30"),
           ("Voy a cerrar cada fin de mes sin deudas con proveedores para el 30 de junio", "2027-06-30"))
# and ordinary goals of small businesses, written for this round: a month, a season or a holiday in the goal, and one deadline
ORDINARY = (("I will sign 12 new monthly lawn contracts by May 15", "2027-05-15"), ("I will open the second food truck before July 4, in time for the summer fairs in August", "2027-07-04"),
            ("I will book 40 holiday parties for November and December by October 15", "2027-10-15"), ("I will raise my average ticket from $85 to $110 by the end of June", "2027-06-30"),
            ("I will have the January and February books closed for every client by March 15", "2027-03-15"), ("I will sell 300 Valentine's boxes in February, with preorders open by January 20", "2027-01-20"),
            ("I will pay off the $18,000 equipment loan by December 31, 2027", "2027-12-31"), ("I will hire and train a weekend manager by the end of March so I am off every Sunday from April on", "2027-03-31"),
            ("I will have 25 weekly cleaning clients by 9/30/27", "2027-09-30"), ("I will finish the Q1 and Q2 payroll filings for all 14 clients on time and have July free, by June 30", "2027-06-30"),
            ("I will get 50 five star reviews by Labor Day weekend, no later than September 6", "2027-09-06"), ("I will launch the fall menu in September with 10 catering accounts signed by August 15", "2027-08-15"),
            ("I will move the shop to the Main Street unit before the lease ends in October, by September 1", "2027-09-01"), ("I will have $30,000 in the tax account by year end", "2027-12-31"),
            ("I will reach $25,000 a month in sales in 90 days", "2027-04-01"), ("I will take two weeks off in August with the shop running without me, by August 1", "2027-08-01"),
            ("Voy a abrir la segunda panader\u00eda antes del 1 de septiembre, para las fiestas de diciembre", "2027-09-01"), ("Voy a tener 80 clientes de limpieza semanal para fin de a\u00f1o", "2027-12-31"),
            ("Voy a vender 200 roscas de reyes en enero y tener 30 pedidos fijos para el 15 de marzo", "2027-03-15"),
            ("Voy a contratar a dos ayudantes para la temporada de mayo y junio, a m\u00e1s tardar el 15 de abril", "2027-04-15"),
            ("I will collect every invoice over 60 days old, about $22,400, by the last day of February", "2027-02-28"))
ASKED = ("I will open the second shop by June or July", "I will stop losing customers by summer", "I will hire a stylist by June 30 or July 15", "I will sell 150 cakes in May and 200 in December")
TASKS = ("File the sales tax notice reply", "Send the 1099 forms to my contractors", "Run payroll on Friday", "Send the invoice to the Hendersons", "Finish the quarterly filing for all 14 clients",
         "Pay the quarterly estimated taxes by April 15", "Mail the W-2s", "Tengo que pagar los impuestos del trimestre")
POSITIONS = ("Should I deduct my truck?", "How do I pay less in taxes?", "Can I write off my home office?", "Is my truck a write-off?", "Where should I invest the profit?", "\u00bfC\u00f3mo pago menos impuestos?")
JAR_NAMES = ("Financial Freedom Account", "Long Term Savings for Spending")


def flat(o):
    if isinstance(o, dict):
        for v in o.values():
            yield from flat(v)
    elif isinstance(o, list):
        for v in o:
            yield from flat(v)
    elif isinstance(o, str):
        yield from (ln.strip() for ln in o.split("\n") if ln.strip())


def defs_of(skill):
    """The skill's own table of tools, loaded by path so the four tables do not take each other's place."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("defs_" + skill.replace("-", "_"), SKILLS[skill] / "scripts" / "mentor_defs.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


STOP = re.compile(r"\b(?:the|my|and|of|is|to|for|in|what|this|with|from|when|by|are|it|on|not)\b", re.I)


def english_left(en, es, own):
    """The fixed English sentences of a page (three words or more with a plain English word among them, not the person's own, not a title that keeps its language) that are still on its Spanish page."""
    blob = " ".join(own)
    bare = lambda x: re.sub(r"\*\*|^- ", "", x).strip()  # noqa: E731
    parts = {f for ln in en for f in (bare(x) for x in re.split(r"(?<=[.:;])\s+|\*\*", ln)) if len(re.findall(r"[A-Za-z]{2,}", f)) >= 3 and STOP.search(f) and f.rstrip(".") not in blob and not any(f.startswith(j) for j in JAR_NAMES)}
    return sorted({f for f in parts for ln in es if f in bare(ln)})


def checks(check, run, labels, write, tmp, skill, three=None, shown=None, node=None):
    tmp = tmp / "q12"
    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731
    text = lambda p: Path(p).read_text(encoding="utf-8")  # noqa: E731
    K = {s: SKILLS[s] / "scripts" / "mentor_run.py" for s in NAMES}
    L = {s: SKILLS[s] / "scripts" / "mentor_log.py" for s in NAMES}
    k, n = K["year-plan"], [0]

    def words(d, w):
        n[0] += 1
        return write(d / "words" / "w{}.json".format(n[0]), w)

    # ---- D1: a month, a season or a holiday in a goal is the goal's own wording, and the deadline is what follows "by" ----------
    read = {g: mg.resolve(g, "2027-01-01", DAY, False, 2027, g.startswith("Voy")) for g, _ in REFUSED + ORDINARY}
    wrong = [(g, str(read[g][0]), want) for g, want in REFUSED + ORDINARY if str(read[g][0]) != want]
    check("D1: the tester's refused goals, in every date form tried, and {} more ordinary goals of small businesses are each read as the one day their deadline names, in English and in Spanish".format(len(ORDINARY)),
          len(REFUSED) >= 8 and len(ORDINARY) >= 20 and not wrong, wrong[:4])
    asked = {g: mg.resolve(g, "2027-01-01", DAY, False, 2027, False) for g in ASKED}
    check("D1: a goal whose deadline is truly two days, or no day, is still asked about and never guessed", all(d is None and why for d, why in asked.values()), {g: str(v[0]) for g, v in asked.items()})
    d = tmp / "by" / "Mentors" / "year-plan"
    run(k, "start", "--dir", d, "--tool", "year-plan", "--date", "2027-01-01", "--pass", "event", "--today", "2027-01-01")
    rf = d / "plan-2027.json"
    saved = []
    for g, want in REFUSED[:1] + REFUSED[3:7] + ORDINARY[:6]:
        c, o = run(k, "save", "--run", rf, "--answers-file", words(d, {"breakthrough": g}), "--today", "2027-01-01")
        saved.append((g, c, load(rf)["dates"].get(g), want, "FIX date" in o))
    check("D1: each of those goals saves in a real run, with its deadline kept and no question about the date", all(c == 0 and got == want and not fix for _, c, got, want, fix in saved), [x for x in saved if x[1] or x[2] != x[3]][:3])
    vague = "I will sell 150 cakes in May and 200 in December"
    c1, o1 = run(k, "save", "--run", rf, "--answers-file", words(d, {"breakthrough": vague}), "--today", "2027-01-01")
    c2, o2 = run(k, "save", "--run", rf, "--answers-file", words(d, {"by_when": {"breakthrough": "November 30"}}), "--today", "2027-01-01")
    c3, o3 = run(k, "save", "--run", rf, "--answers-file", words(d, {"breakthrough": vague}), "--today", "2027-01-01")
    held = load(rf)
    c4, o4 = run(k, "save", "--run", rf, "--answers-file", words(d, {"by_when": {"breakthrough": "by xmas or so"}}), "--today", "2027-01-01")
    c5, o5 = run(k, "save", "--run", rf, "--answers-file", words(d, {"by_when": {"third_goal": "June 30"}}), "--today", "2027-01-01")
    check("D1: when a goal's date cannot be read, the FIX line says how to record the owner's answer; the day they say is saved beside the goal, is the date whatever else the sentence names, and is never asked again; "
          "an answer that names no day, or no goal, is refused and changes nothing",
          c1 == 1 and "by_when" in o1 and labels(o1) == ["date"] and c2 == 0 and "Date read" in o2 and "November 30, 2027" in o2 and c3 == 0 and "FIX" not in o3 and held["dates"].get(vague) == "2027-11-30"
          and held["answers"]["breakthrough"] == vague and "by_when" not in held["answers"] and c4 == 1 and c5 == 1 and load(rf)["dates"].get(vague) == "2027-11-30", (o1[:200], o2[:200], o3[:200], o4[:200], o5[:200]))

    # ---- D5: "tomorrow" for day 1 is read as its date, and a check-in before day 1 is refused in plain words ------------------
    h = tmp / "habit" / "Mentors" / "harv-eker"
    run(K["harv-eker"], "start", "--dir", h, "--tool", "habit", "--date", "2027-01-08", "--today", "2027-01-08")
    hf = next(iter(sorted(h.glob("habit-*.json"))), None)
    ex = load(EX / "harv-habit-bakery" / "run.json")
    c, o = run(K["harv-eker"], "save", "--run", hf, "--answers-file", words(h, {"start_date": "tomorrow"}), "--today", "2027-01-08") if hf else (9, "")
    c2, o2 = run(K["harv-eker"], "save", "--run", hf, "--answers-file", words(h, {"start_date": "when things calm down"}), "--today", "2027-01-08") if hf else (9, "")
    page = mm.tool_page(dict(ex, answers=dict(ex["answers"], start_date="tomorrow"), dates=dict(ex.get("dates") or {}, tomorrow="2027-01-09")), defs_of("harv-eker"))
    day1 = [f["value"] for f in page.get("figures", []) if f["label"] == "Day 1"]
    check("D5: 'tomorrow' as day 1 of the 30-day habit is read as its date and said back, words that name no day are asked about, and the plan page prints the date with its weekday, never the word tomorrow",
          c == 0 and "Date read" in o and "Saturday, January 9, 2027" in o and c2 == 1 and "date" in labels(o2) and day1 == ["Saturday, January 9"] and "tomorrow" not in json.dumps(page), (o[:300], o2[:300], day1))
    lg = tmp / "early" / "Mentors" / "harv-eker"
    run(L["harv-eker"], "init", "--dir", lg, "--practice", "habit", "--start", "2027-02-02", "--days", "30", "--today", "2027-02-01")
    c, o = run(L["harv-eker"], "checkin", "--dir", lg, "--practice", "habit", "--date", "2027-02-01", "--status", "done", "--today", "2027-02-01")
    kept = load(lg / "log-habit.json")
    run(L["harv-eker"], "init", "--dir", lg, "--practice", "habit", "--start", "2027-02-01", "--days", "30", "--today", "2027-02-01")
    c2, o2 = run(L["harv-eker"], "checkin", "--dir", lg, "--practice", "habit", "--date", "2027-02-01", "--status", "done", "--today", "2027-02-01")
    check("D5: a done day dated before day 1 is refused with a plain line, nothing is written and day 1 does not move; once the person moves the start, the same check-in is day 1",
          c == 1 and labels(o) == ["early"] and "Day 1 of this practice is 2027-02-02" in o and not kept["entries"] and kept["start"] == "2027-02-02" and c2 == 0 and "day 1 of 30" in o2.lower(), (o[:300], o2[:300]))

    # ---- R: print keeps the look of the screen ------------------------------------------------------------------------------------
    css = mg.PRINT_CSS
    check("R print: the mentor pages' own print style keeps the screen's colours (print-color-adjust), sets body type at 10.5 points, never splits a table, a list or a card across sheets, and takes the hero band's dark ground nowhere",
          "print-color-adjust:exact" in css and "font-size:10.5pt" in css and re.search(r"table[^{}]*\{[^}]*break-inside:avoid", css) and re.search(r"\.pr,ul,ol[^{}]*\{break-inside:avoid", css)
          and not re.search(r"\.answer[^{}]*\{[^}]*background:(?:#fff|none|transparent)", css) and "column-count" not in css, css[:200])

    # ---- R: the version line ----------------------------------------------------------------------------------------------------
    lines = {s: (re.search(r"Scripts version: \*\*([\d.]+)\*\*", text(SKILLS[s] / "SKILL.md")), re.search(r"If it prints `([\d.]+)`, go on", text(SKILLS[s] / "SKILL.md"))) for s in NAMES}
    printed = {s: run(K[s], "version")[1].split("\n")[0].strip() for s in NAMES}
    check("R version: in all four SKILL.md files the scripts version and the number the guide is told to expect from the version command are both the number the scripts print ({})".format(mt.VERSION),
          all(a and b and a.group(1) == b.group(1) == mt.VERSION == printed[s] for s, (a, b) in lines.items()), ({s: (a and a.group(1), b and b.group(1)) for s, (a, b) in lines.items()}, printed))

    # ---- R: the guide card ---------------------------------------------------------------------------------------------------------
    guide = text(ROOT / "connector" / "guide.html")
    card = re.search(r'^ \["think","year-plan","My Year Plan","([^"]+)".*?\n\s*\[("[^\]]+)\]\],?$', guide, re.M)
    card_es = re.search(r'^ "year-plan": \["([^"]+)".*?\n\s*\[("[^\]]+)\]\],?$', guide, re.M)
    more, more_es = (json.loads("[" + m.group(2) + "]") if m else [] for m in (card, card_es))
    yp = text(SKILLS["year-plan"] / "SKILL.md")
    sky_text = text(ROOT / "connector" / "skydive.html")
    sky = re.search(r'^ \["year-plan","My Year Plan","([^"]+)",$', sky_text, re.M)
    sky_part = sky_text[sky.start():sky_text.find('\n ["brian-tracy"', sky.start())] if sky else ""
    check("R guide card: 'Event mode' ('Modo evento') is the phrase the card's main button copies, 'Plan my year' ('Planea mi a\u00f1o') is the first of its other phrases, and the short version is offered for 20 minutes, "
          "which is true of 20 to 25; the older '15 minutes' still starts it. The Skydive page gives the same main phrase and the same time", bool(card and card_es and sky) and card.group(1) == sky.group(1) == "Event mode" and card_es.group(1) == "Modo evento"
          and more[:1] == ["Plan my year"] and more_es[:1] == ["Planea mi a\u00f1o"] and 'says \\"Event mode\\") runs in plain chat' in sky_text and "20 to 25 minutes. The full plan (" in sky_text and "about 20 minutes" not in sky_part
          and "I have 20 minutes for my year plan" in more and "Tengo 20 minutos para mi plan del a\u00f1o" in more_es and not any("15" in x for x in more + more_es)
          and '"I have 20 minutes"' in yp and '"I have 15 minutes"' in yp and '"i have 15 minutes,"' in yp, (card and card.group(1), more[:4], more_es[:4]))
    if three:
        first = {x: three(x) for _, x in load(HERE / "fixtures" / "finder.json")["mentor12"]}  # the page finders are asked the needs that list holds
        check("D9 and R: 'Log an ask' and 'Registra una petici\u00f3n' find Jack Canfield Methods first in all three finders, and the 20 minute phrase, the older 15 minute phrase, 'Event mode' and 'Plan my year' find My Year Plan",
              all(set(first[x]) == {"jack-canfield"} for x in list(first)[:3]) and all(set(first[x]) == {"year-plan"} for x in list(first)[3:]), first)

    # ---- D6, D7: every sentence on a Spanish page is Spanish -----------------------------------------------------------------------
    left, pages = {}, 0
    for name in sorted(p.name for p in EX.iterdir() if (p / "run.json").is_file()):
        r = load(EX / name / "run.json")
        own = set(flat(r["answers"])) | set(flat(r.get("assumed") or [])) | {str(r.get("if_then_page") or "")}
        defs = defs_of(r["skill"].replace("buildroom-", ""))
        en, es = (list(flat(mm.lay(dict(r, lang=lang), defs)[0] if isinstance(mm.lay(dict(r, lang=lang), defs), tuple) else mm.lay(dict(r, lang=lang), defs))) for lang in ("en", "es"))
        pages += 1
        if english_left(en, es, own) or len(en) != len(es):
            left[name] = english_left(en, es, own)[:3]
    harv = defs_of("harv-eker")
    for t in harv.TOOLS:  # each of the twelve lessons, with a stand-in for every answer
        ans = dict({f["key"]: "qqq www" for f in t["fields"]}, business="Zq", next_action={"do": "qqq", "by": "2027-01-08", "done_when": "qqq"}, if_then="Si qqq, entonces voy a www")
        r = dict(load(EX / "harv-habit-bakery" / "run.json"), tool=t["id"], title=t["title"], result=t["result"], answers=ans, next=t.get("next", ""), deeper=t.get("deeper", ""))
        en, es = (list(flat(mm.tool_page(dict(r, lang=lang), harv))) for lang in ("en", "es"))
        pages += 1
        if english_left(en, es, {"qqq www", "qqq", "Si qqq, entonces voy a www", "Zq"}):
            left["harv " + t["id"]] = english_left(en, es, {"qqq www", "qqq"})[:3]
    log = {"version": 1, "practice": "habit", "start": "2027-01-04", "rest": [], "days": 30, "asks": {}, "reviews": {"2027-01-10": {k_: "qqq" for k_ in ml.REVIEW}},
           "entries": {"2027-01-{:02d}".format(i): {"status": ml.DONE if i % 3 else ml.NOT_DONE, "note": "qqq"} for i in range(4, 13)}}
    en, es = (list(flat(ml.build_page(log, "Zq", lang))) for lang in ("en", "es"))
    if english_left(en, es, {"qqq", "Zq"}):
        left["log page"] = english_left(en, es, {"qqq", "Zq"})[:3]
    frog_es = mm.tool_page(dict(load(EX / "frog-estimate" / "run.json"), lang="es"), defs_of("brian-tracy"))
    jars_es = mm.tool_page(dict(load(EX / "harv-jars-bakery" / "run.json"), lang="es"), harv)
    check("D6: every tool's page laid out in Spanish ({} pages: the thirteen examples, each of the twelve Harv Eker lessons and a check-in log) carries no fixed sentence of its English page: the 'what comes next' line, "
          "the source lines and the jars foot are Spanish, and a title keeps its own language".format(pages + 1), pages >= 25 and not left
          and "Lo que sigue: Auditor\u00eda desde cero cuando" in frog_es["foot"] and "cap\u00edtulo 2" in json.dumps(frog_es, ensure_ascii=False) and "Eat That Frog!" in json.dumps(frog_es)
          and "se apoya en la serie de frascos de Wealth Builder" in jars_es["foot"] and " the " not in jars_es["foot"], left)
    es_run = dict(load(EX / "frog-estimate" / "run.json"), lang="es")
    check("D8: after a Spanish run the page command is offered the page's Spanish name, and an English run keeps its own", mm.page_file(es_run, frog_es) == "Mi rana del d\u00eda.html"
          and mm.page_file(dict(es_run, lang="en"), {"tool": "Frog of the Day"}) == es_run["page"], mm.page_file(es_run, frog_es))
    d = tmp / "areas" / "Mentors" / "year-plan"
    run(k, "start", "--dir", d, "--tool", "year-plan", "--date", "2027-01-01", "--lang", "es", "--today", "2027-01-01")
    c, o = run(k, "save", "--run", d / "plan-2027.json", "--answers-file", words(d, {"areas": {"Trabajo y negocio": "Dos equipos", "Aportar a otros": "Una reparaci\u00f3n gratis", "Finanzas": "Ahorrar"}}), "--today", "2027-01-01")
    c2, o2 = run(k, "save", "--run", d / "plan-2027.json", "--answers-file", words(d, {"areas": {"Mascotas": "Un perro"}}), "--today", "2027-01-01")
    check("D7: the Spanish names of the areas that spanish.md gives ('Trabajo y negocio', 'Aportar a otros') are accepted, and a name that is not an area is still asked about", c == 0 and "area" not in labels(o) and "area" in labels(o2), (o[:200], o2[:200]))

    # ---- D9 and R: page wording ------------------------------------------------------------------------------------------------------
    titles, twice = {}, {}
    for name in ("frog-estimate", "audit-studio", "reframe-late-review", "ask-list-plumber", "harv-habit-bakery", "harv-jars-bakery", "harv-negotiation-lease"):
        r, pg = load(EX / name / "run.json"), load(EX / name / "page.json")
        titles[name] = [b["title"] for b in pg["sections"]]
        line = r["answers"]["if_then"]
        if json.dumps(pg, ensure_ascii=False).count(json.dumps(line, ensure_ascii=False)[1:-1]) != 1:
            twice[name] = json.dumps(pg).count(json.dumps(line)[1:-1])
    check("R wording: on the Frog, Audit, Reframe, Ask List and Harv Eker pages the lower section is 'My next action', no section is called 'My if-then line', and the if-then sentence is on each page once",
          all(t[-2] == "My next action" and "My if-then line" not in t for t in titles.values()) and not twice, (titles, twice))
    rp, ra = load(EX / "reframe-late-review" / "page.json"), load(EX / "reframe-late-review" / "run.json")["answers"]
    then = next(b for b in rp["sections"] if b["title"] == "Then, and next")
    check("R wording: on the Reframe page the outcome the person wants is labeled 'The outcome I want', never 'My next action', and it is the last row (the next action is at the top and in its own section, not in this table)",
          then["rows"][-1] == ["The outcome I want", ra["outcome_wanted"]] and not [r_ for r_ in then["rows"] if r_[0] == "My next action"] and "My next action" not in then["columns"], then)
    j = tmp / "tally" / "Mentors" / "jack-canfield"
    write(j / "asks-2027-01-04.json", load(EX / "ask-list-plumber" / "run.json"))
    before = mm.lay(mm.with_tally(load(j / "asks-2027-01-04.json"), j / "asks-2027-01-04.json"), defs_of("jack-canfield"))
    before = before[0] if isinstance(before, tuple) else before
    for row, result in (("1", "no"), ("1s", "yes"), ("2", "waiting")):
        run(L["jack-canfield"], "tally", "--dir", j, "--id", "2027-01-04-" + row, "--result", result, "--date", "2027-01-05", "--today", "2027-01-06")
    c, o = run(K["jack-canfield"], "page-json", "--run", j / "asks-2027-01-04.json", "--out", j / "page-asks.json", "--today", "2027-01-06")
    c2, o2 = run(K["jack-canfield"], "page", "--run", j / "asks-2027-01-04.json", "--page", j / "page-asks.json", "--out", j / "My Ask List.html", "--today", "2027-01-06")
    ap = load(j / "page-asks.json") if c == 0 else {}
    each = next((b for b in ap.get("sections", []) if b["title"] == "Each ask"), {})
    check("R wording and D9: the Ask List page shows 'Asks written' until an ask is logged; after the tally it is made again from the same run and shows Asks made, Yes, No and Waiting as the log counts them, "
          "with each answer beside its ask and the smaller ask's own answer kept apart, so step 7 of tally.md is true",
          before["figures"] == [{"label": "Asks written", "value": 3}] and c == 0 and c2 == 0 and "Page made" in o2 and [(f["label"], f["value"]) for f in ap["figures"]] == [("Asks made", 3), ("Yes", 1), ("No", 1), ("Waiting", 1)]
          and each.get("columns", [""])[-1] == "Answer" and [r_[-1] for r_ in each.get("rows", [])] == ["No. Smaller ask: Yes", "Waiting", ""] and "bring the page up to date" in text(SKILLS["jack-canfield"] / "references" / "tally.md")
          and "page-json" in text(SKILLS["jack-canfield"] / "references" / "tally.md") and "asks" not in load(j / "asks-2027-01-04.json").get("answers", {}).get("tally", {}) and "tally" not in load(j / "asks-2027-01-04.json"), (o[:300], o2[:300], ap.get("figures"), each.get("rows")))
    yes, es = load(EX / "year-plan-full-remodeler" / "run.json"), load(EX / "year-plan-full-es-panaderia" / "page.json")
    at7 = mg.year_page(dict(yes, answers=dict(yes["answers"], next_action=dict(yes["answers"]["next_action"], by="Thursday, January 7 at 8"))))[0]
    three_acts = mg.year_page(dict(yes, answers=dict(yes["answers"], five_actions=["Call Dave", "Draft the ad", "Price one van"]), skipped=list(yes.get("skipped") or []) + ["five_actions.rest"]))[0]
    five = [b["title"] for b in load(EX / "year-plan-max-remodeler" / "page.json")["sections"] if "small actions" in b["title"]]
    check("D9: a bare hour before the step is printed as a time ('at 8:00:', never 'at 8:'), in Spanish too; and the heading over three small actions does not say five",
          "at 8:00: " in at7["picture"]["rows"][0]["before"] and "antes de las 10:00: " in es["picture"]["rows"][0]["before"] and five == ["Five small actions toward my goal"]
          and [b["title"] for b in three_acts["sections"] if "mall actions" in b["title"]] == ["Small actions toward my goal"] and mg.PAGE_WORDS["es"]["five_few"] == "Acciones peque\u00f1as hacia mi meta", (at7["picture"]["rows"][0]["before"][:60], five))
    lp = ml.build_page(log, "Zq", "en")
    said = json.dumps([lp["headline"], lp.get("figures", []), lp["picture"]]).count(" 6")  # six of the nine days are done
    check("D9: a check-in page says the count of days done in its headline and once in the picture, beside the days due, and not a third time as a figure; and headings with a hyphen print with plain figures, not the wide ones tables use",
          lp["headline"].startswith("6 days done since") and not any(f["label"] == "Days done" for f in lp.get("figures", [])) and lp["picture"]["bars"][0] == {"name": "Done", "value": 6}
          and css.startswith("body{font-variant-numeric:normal}table,.fig b,.ba{font-variant-numeric:tabular-nums}"), (lp["headline"], lp.get("figures"), said))

    # ---- R: a headline of up to 125 characters is set one size down, and nobody is asked to shorten a goal -----------------------
    salon = load(EX / "year-plan-event-salon" / "run.json")
    long_goal = "I will have the second chair rented, the Saturday wait list under one week and $14,000 a month in services by June 30, 2027."
    d = tmp / "head" / "Mentors" / "year-plan"
    r = dict(salon, answers=dict(salon["answers"], breakthrough=long_goal), dates=dict(salon.get("dates") or {}, **{long_goal: "2027-06-30"}))
    pg, notes = mg.year_page(r)
    over = mg.year_page(dict(r, answers=dict(r["answers"], headline="x" * 126)))[1] if False else mm.lay(dict(r, answers=dict(r["answers"], breakthrough=long_goal[:-1] + ", and I will have hired a front desk lead too.")))
    check("R headline: a goal of {} characters is the headline as the owner said it, with no note asking for a shorter one, and the page's own style sets a long headline one size down on a wide screen, on a phone and in print"
          .format(len(pg["headline"])), 95 < len(pg["headline"]) <= 125 == mg.HEADLINE_MAX and pg["headline"].startswith(long_goal[:40]) and not [x for x in (mm.lay(r)[1] if isinstance(mm.lay(r), tuple) else []) if "headline" in x.lower()]
          and "h1.long{font-size:clamp(" in mg.HEAD_CSS and "@media print" in mg.HEAD_CSS, (len(pg["headline"]), notes, str(over)[-200:]))

    # ---- R: ordinary task words are tasks, not tax positions -------------------------------------------------------------------------
    quiet = {x: [g for g, _, _ in mt.screen_hits(x)] for x in TASKS}
    loud = {x: [g for g, _, _ in mt.screen_hits(x)] for x in POSITIONS}
    check("R money: 'sales tax notice', '1099', 'payroll', 'invoice' and 'quarterly filing' are a shop's ordinary tasks and raise no advice warning; a question about a deduction, a write-off, paying less tax or where to invest still does",
          not any(quiet.values()) and all("money-advice" in v for v in loud.values()), ({x: v for x, v in quiet.items() if v}, {x: v for x, v in loud.items() if "money-advice" not in v}))

    # ---- D8: lines the guide reads ----------------------------------------------------------------------------------------------------
    d = tmp / "later" / "Mentors" / "year-plan"
    write(d / "plan-2027.json", dict(salon, reviewed=True, later=["ten_goals", "jars"]))
    c, o = run(k, "list", "--dir", d)
    d2 = tmp / "later2" / "Mentors" / "year-plan"
    write(d2 / "plan-2027.json", dict(load(EX / "year-plan-full-remodeler" / "run.json"), reviewed=True))
    check("D8: after a finished short version with parts to finish later, list points to the finish command and does not say to start a new run; with nothing to finish it says what it said",
          c == 0 and "to finish later" in o and "mentor_run.py finish" in o and "Start a new one for the tool" not in o and "No run is open. Start a new one for the tool the person asks for." in run(k, "list", "--dir", d2)[1], o)
    c, o = run(L["jack-canfield"], "status", "--dir", j, "--practice", "asks", "--today", "2027-01-06")
    check("D8: status for the asks prints the count and tells the guide to say it, never 'Say no number: none is written down yet'", c == 0 and "Asks made: 3. Yes: 1. No: 1. Waiting: 1." in o and "Say no number" not in o and "Say the count of asks" in o, o)
    d = tmp / "ten" / "Mentors" / "year-plan"
    run(k, "start", "--dir", d, "--tool", "year-plan", "--date", "2027-01-01", "--today", "2027-01-01")
    c, o = run(k, "save", "--run", d / "plan-2027.json", "--answers-file", words(d, {"ten_goals": load(EX / "year-plan-max-remodeler" / "run.json")["answers"]["ten_goals"]}), "--today", "2027-01-01")
    check("D8: saving ten goals prints one 'Date read' line and one line for the rest, not ten", c == 0 and len(re.findall(r"^Date read", o, re.M)) == 1 and len(re.findall(r"^Dates read: 9 more", o, re.M)) == 1 and len(load(d / "plan-2027.json")["dates"]) >= 10, o[:500])
    d = tmp / "parked" / "Mentors" / "brian-tracy"
    run(K["brian-tracy"], "start", "--dir", d, "--tool", "audit", "--date", "2027-01-06", "--today", "2027-01-06")
    af = next(iter(sorted(d.glob("audit-*.json"))), None)
    run(K["brian-tracy"], "save", "--run", af, "--answers-file", words(d, {"items": ["The visitor guide ad", "The Tuesday class", "Friday deliveries"]}), "--today", "2027-01-06")
    c, o = run(K["brian-tracy"], "save", "--run", af, "--answers-file", words(d, {"parked": ["The storage unit on Mill Road"]}), "--today", "2027-01-06")
    c2, o2 = run(K["brian-tracy"], "save", "--run", af, "--answers-file", words(d, {"parked": ["Friday deliveries"]}), "--today", "2027-01-06")
    check("D8: the Audit says at the save, not first at the check, that a parked item must be one of the listed items", "item" in labels(o) and "A parked item is one of the listed items" in o and "item" not in labels(o2), (o[:300], o2[:300]))

    # ---- R: the documents the owner reads ----------------------------------------------------------------------------------------------
    B = ROOT.parent / "builds" / "mentor-sessions"
    if (B / "README.md").is_file():
        docs = {p: text(B / p) for p in ("README.md", "docs/EVENT-NOTE.md", "docs/FUTURE.md", "docs/USER-GUIDE.md")}
        app = text(B / "Your App.html") if (B / "Your App.html").is_file() else ""
        check("R docs: the user guide has no screenshot placeholder, the event note gives 'Event mode' as the phrase for the room and still says no live model and no real person has run it, and the owner's page "
              "is one file with no outside asset, no long dash and no path on this computer", "[Screenshot" not in docs["docs/USER-GUIDE.md"] and '"Event mode"' in docs["docs/EVENT-NOTE.md"]
              and re.search(r"No live (?:AI )?model has run", docs["docs/EVENT-NOTE.md"]) and "timed run" in docs["docs/EVENT-NOTE.md"] and app.lstrip().lower().startswith("<!doctype html") and not re.search(r"[\u2013\u2014]|/home/|https?://|<link |<script src|@import", app)
              and all(w in app for w in ("Event mode", "Frog of the day", "Change my response", "Start a Harv lesson", "Plan my year")), [p for p, t_ in docs.items() if "[Screenshot" in t_])
