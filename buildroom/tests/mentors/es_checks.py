#!/usr/bin/env python3
"""Checks for the second and the third release review (builds/mentor-sessions/RELEASE-DECISION-2.md and RELEASE-DECISION-3.md). Called by qa10_checks.py.

The review found that three tools could not finish in Spanish: the page printed its source lines in Spanish and the credit
check wanted them in English. No test had driven a Spanish run of those tools to a page. So this file drives every kind of
tool to a finished page through the real commands (start, save, jars, reading, draft-review, the yes, check, page-json,
page), in English and in Spanish, and every check-in or tally page after it. Nothing here writes a run file by hand.

Where a worked example exists its answers are replayed. The Harv Eker lessons with no worked example get stand-in answers:
plain sentences of a made-up yard care business, one for each question. Every business and person is made up.

    python3 -B tests/mentors/es_checks.py            this file alone
    python3 -B tests/mentors/es_checks.py --write    make the six Spanish examples again from their answers, through the commands
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import importlib.util, json, re, shutil, subprocess, tempfile, threading  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
EX = HERE / "examples"
sys.path.insert(0, str(ROOT / "shared" / "mentors"))
import mentor_guard as mg, mentor_more as mm  # noqa: E402

SKILLS = {s: ROOT / "skills" / ("buildroom-" + s) / "scripts" for s in ("year-plan", "brian-tracy", "jack-canfield", "harv-eker")}
# the worked example of each kind of tool, in English and in Spanish; a Harv Eker lesson that is not here gets stand-in answers
WORKED = {("year-plan", "year-plan", "full"): ("year-plan-full-remodeler", "year-plan-full-es-panaderia"), ("year-plan", "year-plan", "event"): ("year-plan-event-salon", "year-plan-event-es-panaderia"),
          ("brian-tracy", "frog", ""): ("frog-estimate", "frog-es-contabilidad"), ("brian-tracy", "audit", ""): ("audit-studio", "audit-es-floreria"),
          ("jack-canfield", "reframe", ""): ("reframe-late-review", "reframe-es-taller"), ("jack-canfield", "asks", ""): ("ask-list-plumber", "ask-list-es-estetica"),
          ("harv-eker", "jars", ""): ("harv-jars-bakery", "harv-jars-es-jardineria"), ("harv-eker", "habit", ""): ("harv-habit-bakery", "harv-habit-es-jardineria"),
          ("harv-eker", "negotiation", ""): ("harv-negotiation-lease", None)}
SPANISH = ("frog-es-contabilidad", "audit-es-floreria", "reframe-es-taller", "ask-list-es-estetica", "harv-jars-es-jardineria", "harv-habit-es-jardineria")
DAY = "2027-01-04"  # a Monday: the day of every stand-in run
# A goal of 130 characters for each short plan: two numbers and a date, as an owner writes one (RELEASE-DECISION-2.md, defect 2)
GOAL_130 = {"en": "I will have a second stylist renting my empty chair for $900 a month and 40 color clients on a six week booking by April 30, 2027.",
            "es": "Voy a vender 120 panes al d\u00eda a tres cafeter\u00edas del barrio y tener $6,000 al mes en ventas de mayoreo para el 30 de junio de 2027."}
# the practices that keep a check-in log: (skill, tool, pass) and the name of the log page in each language
LOGS = {"year-plan": (("year-plan", "year-plan", "event"), ("My Year Plan Check-ins.html", "Mi Plan del A\u00f1o Registro.html")), "frog": (("brian-tracy", "frog", ""), ("Frog Check-ins.html", "Mi rana Registro.html")),
        "habit": (("harv-eker", "habit", ""), ("Habit Check-ins.html", "Mi h\u00e1bito Registro.html"))}
DAYS = {"en": [{"status": "done", "note": "Did the first step before the first client came in.", "next": "Answer everyone who writes about the ad"}],
        "es": [{"status": "done", "note": "Hice el primer paso antes de abrir el mostrador.", "next": "Pasar por la cafeter\u00eda a preguntar qu\u00e9 les pareci\u00f3"}]}
TALLY = [{"row": "1", "result": "no", "date": "2027-01-05"}, {"row": "1s", "result": "yes", "date": "2027-01-05"}, {"row": "2", "result": "waiting", "date": "2027-01-05"}]
# Stand-in answers: one plain sentence for each question, in order. No figure, so no jar amount and no date is read from one.
POOL = {"en": """We mow and edge yards for homeowners on the east side of town.
My father said a steady job beats a business of your own.
I went the other way and started the route with one mower.
The crew leads still wait for me to say yes to every change.
I want the Saturday crew to run without me by the summer.
Keep every yard on the route looking cared for, week after week.
A second truck, and a lead who opens the shed on his own.
Quoting new yards is the job I keep putting off.
I tell myself the price will be wrong and the owner will laugh.
Walk the yard with the owner and say the price out loud.
My mother kept cash in an envelope and never spoke of it.
We fought about money at the kitchen table every spring.
I hold on to cash in the slow months and spend it fast in the busy ones.
Homeowners who travel and want the yard kept while they are away.
The grass is knee high when they come home, and the neighbors complain.
A weekly visit with a photo sent the same day.
A spring cleanup sold to every weekly customer.
A flyer on the doors of the streets we already work.
A short class for new homeowners on keeping a lawn alive in a dry summer.
The three crew leads, on the slow morning of the week.
Ask each lead which yard takes too long, and why.
Tell the leads who decides what when I am not there.
I did the deposits on the day the checks came in.
I skipped the review on the week of the storm.""".split("\n"),
        "es": """Cortamos y orillamos jardines para familias del lado oriente de la ciudad.
Mi padre decía que un empleo fijo vale más que un negocio propio.
Yo hice lo contrario y empecé la ruta con una sola podadora.
Los encargados todavía esperan a que yo diga que sí a cada cambio.
Quiero que la cuadrilla del sábado trabaje sin mí para el verano.
Mantener cada jardín de la ruta bien cuidado, semana tras semana.
Una segunda camioneta, y un encargado que abra la bodega por su cuenta.
Cotizar jardines nuevos es el trabajo que sigo dejando para después.
Me digo que el precio va a estar mal y que el dueño se va a reír.
Recorrer el jardín con el dueño y decir el precio en voz alta.
Mi madre guardaba el efectivo en un sobre y nunca hablaba de eso.
Discutíamos por dinero en la mesa de la cocina cada primavera.
Guardo el efectivo en los meses lentos y lo gasto rápido en los buenos.
Familias que viajan y quieren el jardín cuidado mientras no están.
El pasto les llega a la rodilla cuando vuelven, y los vecinos se quejan.
Una visita semanal con una foto enviada el mismo día.
Una limpieza de primavera vendida a cada cliente semanal.
Un volante en las puertas de las calles donde ya trabajamos.
Una clase corta para dueños nuevos sobre cómo cuidar el pasto en un verano seco.
Los tres encargados, en la mañana tranquila de la semana.
Preguntar a cada encargado qué jardín tarda de más, y por qué.
Decir a los encargados quién decide qué cuando yo no estoy.
Hice los depósitos el día que llegaron los cheques.
Me salté el repaso la semana de la tormenta.""".split("\n")}
LAST = {"en": {"business": "Eastside Yard Care (made up)", "next_action": {"do": "Walk the Calloway yard with the owner and say the price out loud", "by": "Friday, January 8", "done_when": "The owner has heard the price from me"},
               "obstacle": "I will say I am too busy with the route to stop and quote.", "if_then": "If I park at the Calloway house on Friday, then I will walk the yard with the owner before I unload the mower."},
        "es": {"business": "Jardines del Oriente (inventado)", "next_action": {"do": "Recorrer el jardín de los Calderón con el dueño y decir el precio en voz alta", "by": "viernes 8 de enero", "done_when": "El dueño ya escuchó el precio de mi boca"},
               "obstacle": "Voy a decir que la ruta no me deja tiempo para parar y cotizar.", "if_then": "Si me estaciono en la casa de los Calderón el viernes, entonces voy a recorrer el jardín con el dueño antes de bajar la podadora."}}
# the few answers a stand-in cannot be: a date, a count or a set of words the lesson's own rules read
OWN = {"en": {"focus": {"action": {"action": "Walk the Calloway yard with the owner and say the price out loud", "by": "Friday, January 8"}},
              "weekly": {"jar_deposits": {"income": "The route brought in what it does in a usual week.", "deposits": "I moved the share to each jar on the day the checks came in."}}},
       "es": {"focus": {"action": {"action": "Recorrer el jardín de los Calderón con el dueño y decir el precio en voz alta", "by": "viernes 8 de enero"}},
              "weekly": {"jar_deposits": {"income": "La ruta dejó lo de una semana normal.", "deposits": "Pasé la parte de cada frasco el día que llegaron los cheques."}}}}


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def defs_of(skill):
    spec = importlib.util.spec_from_file_location("defs_es_" + skill.replace("-", "_"), SKILLS[skill] / "mentor_defs.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def stand_in(tool, lang):
    """The saves of a Harv Eker lesson with no worked example: the name, then one sentence of the pool for each question."""
    pool, own, saves = iter(POOL[lang]), OWN[lang].get(tool["id"], {}), [{"business": LAST[lang]["business"]}]
    for f in tool["fields"]:
        if f["key"] != "next_action" and f.get("needed"):
            saves.append({f["key"]: own.get(f["key"]) or ({p: next(pool) for p in f["parts"]} if f.get("parts") else next(pool))})
    return saves + [{k: LAST[lang][k]} for k in ("next_action", "obstacle", "if_then") if not any(k in s for s in saves)]  # Get unstuck asks for the obstacle as its own first question


def replay(example):
    """The saves of a worked example, in the order they were made: a year plan's own turns, or else one answer at a time."""
    r = load(EX / example / "run.json")
    turns = load(EX / example / "transcript.json")["turns"] if (EX / example / "transcript.json").is_file() else []
    saves = [t["save"] for t in turns if t.get("save") and "reviewed" not in t["save"]] or [{k: v} for k, v in r["answers"].items()]
    left = {k: v for k, v in r["answers"].items() if not any(k in s for s in saves)}  # what a transcript's turns did not save by name
    return r, saves + ([left] if left else []) + ([{"assumed": r["assumed"]}] if r.get("assumed") else []) + ([{"skipped": r["skipped"]}] if r.get("skipped") else [])


def drive(run, write, d, skill, tool, lang, date, saves, reading="clear", jars=None, kind=""):
    """One run through the real commands, from start to the finished page: (the run file, the page file or None, the
    output of each step that did not end with exit 0). The guide's answers at the draft review are kit.py's, as for any
    ordinary business plan."""
    k, t, bad = SKILLS[skill] / "mentor_run.py", ["--today", date], []

    def step(*args):
        c, o = run(k, *args)
        if c:
            bad.append((" ".join(str(a) for a in args[:1]), o[-700:]))
        return o
    step("start", "--dir", d, "--tool", tool, "--date", date, *(["--lang", "es"] if lang == "es" else []), *(["--pass", kind] if kind else []))
    found = sorted(p for p in Path(d).glob("*.json") if not p.name.startswith(("page-", "log-", "judged-")))
    if not found:
        return None, None, bad
    rf = found[-1]
    for n, s in enumerate(saves):  # an answer is saved even when its save prints a line to settle at the draft review, so only the steps after the answers must end with exit 0
        run(k, "save", "--run", rf, "--answers-file", write(Path(d) / "words" / "s{}.json".format(n), json.dumps(s, ensure_ascii=False)), *t)
    if jars:  # the jar amounts are the script's own, worked out once the income answer and the tax share are in
        step("jars", "--run", rf, *jars, *t)
    step("reading", "--run", rf, "--reading", reading, "--date", date, *t)
    step("draft-review", "--run", rf, "--date", date, *t)
    step("save", "--run", rf, "--answers-file", write(Path(d) / "words" / "yes.json", json.dumps({"reviewed": True})), *t)
    step("check", "--run", rf, *t)
    pj = Path(d) / ("page-" + rf.name)
    step("page-json", "--run", rf, "--out", pj, *t)
    if bad or not pj.is_file():
        return rf, None, bad
    out = Path(d) / mm.page_file(load(rf), load(pj))
    step("page", "--run", rf, "--page", pj, "--out", out, *t)
    return rf, (out if out.is_file() and not bad else None), bad


def jar_args(r):
    j = r.get("jars") if isinstance(r.get("jars"), dict) else None
    if not j:
        return None
    give = next((x["percent"] for x in j["jars"] if x["name"] == "Give"), 5)
    return ["--gross", "yes" if j.get("gross") else "no", "--give", str(give)] + (["--tax-pct", "unknown" if j.get("tax_pct") is None else "{:g}".format(j["tax_pct"])] if j.get("gross") else [])


def kinds():
    """Every kind of tool: (skill, tool id, pass, title). My Year Plan is two kinds, the full plan and the short version."""
    out = [("year-plan", "year-plan", "full", "My Year Plan, full plan"), ("year-plan", "year-plan", "event", "My Year Plan, short version")]
    for skill in ("brian-tracy", "jack-canfield", "harv-eker"):
        out += [(skill, t["id"], "", t["title"]) for t in defs_of(skill).TOOLS]
    return out


def log_page(run, write, rf, practice, lang, days, name):
    """The check-in log of a finished run and its page, through the real commands: (the page or None, the steps that failed)."""
    d, r, bad = rf.parent, load(rf), []
    log = SKILLS[r["skill"].replace("buildroom-", "")] / "mentor_log.py"
    first = mg.run_day(r, r["answers"].get("start_date") or r["answers"]["next_action"]["by"])[0].isoformat()
    days = [dict(x, date=x.get("date") or first) for x in days]
    last = max(x["date"] for x in days)

    def step(script, *args):
        c, o = run(script, *args)
        if c:
            bad.append((args[0], o[-700:]))
    step(log, "init", "--dir", d, "--practice", practice, "--start", min(first, days[0]["date"]), *(["--days", "30"] if practice == "habit" else []), "--today", days[0]["date"])
    for n, x in enumerate(days):
        words = {k: v for k, v in x.items() if k not in ("date", "status") and v}
        step(log, "checkin", "--dir", d, "--practice", practice, "--date", x["date"], "--status", x["status"], "--reading", "clear", "--words-file", write(d / "words" / "day{}.json".format(n), json.dumps(words, ensure_ascii=False)), "--today", x["date"])
    pf = d / "page-log-{}.json".format(practice)
    step(log, "page-json", "--dir", d, "--practice", practice, "--out", pf, *(["--lang", "es"] if lang == "es" else []), "--today", last)
    step(SKILLS[r["skill"].replace("buildroom-", "")] / "mentor_run.py", "page", "--own", d / "log-{}.json".format(practice), "--page", pf, "--out", d / name, "--today", last)
    return (d / name if (d / name).is_file() and not bad else None), bad


def tally_page(run, rf, lang, rows):
    """An Ask List with asks logged, made again from the same run: (the page file's figures, the steps that failed)."""
    d, bad, last = rf.parent, [], max(x["date"] for x in rows)
    for x in rows:
        c, o = run(SKILLS["jack-canfield"] / "mentor_log.py", "tally", "--dir", d, "--id", "{}-{}".format(load(rf)["date"], x["row"]), "--result", x["result"], "--date", x["date"], "--today", x["date"])
        bad += [("tally", o[-500:])] if c else []
    pj = d / ("page-" + rf.name)
    for args in (("page-json", "--run", rf, "--out", pj), ("page", "--run", rf, "--page", pj, "--out", d / mm.page_file(load(rf), load(pj)))):
        c, o = run(SKILLS["jack-canfield"] / "mentor_run.py", *args, "--today", last)
        bad += [(args[0], o[-500:])] if c else []
    return [(f["label"], f["value"]) for f in load(pj).get("figures") or []], bad


def long_goal_pages(run, write, tmp):
    """The short plan of each language with a goal of 130 characters, through the real commands: {name: (the page or None,
    what page-json and page printed, the steps that failed)}. The sheet-count check in qa8_checks.py prints these."""
    out = {}
    for n, lang in enumerate(("en", "es")):
        r, saves = replay(WORKED[("year-plan", "year-plan", "event")][n])
        saves = [dict(s, breakthrough=GOAL_130[lang]) if "breakthrough" in s else s for s in saves]
        said = []
        rf, page, bad = drive(lambda *a: (lambda c, o: (said.append(o) if a[1] in ("page-json", "page") else None, (c, o))[1])(*run(*a)), write,
                              Path(tmp) / "goal130" / lang / "Mentors" / "year-plan", "year-plan", "year-plan", lang, r["date"], saves, r["safety"]["reading"], None, "event")
        name = "short-plan-130-" + lang
        if page:
            shutil.copy(page, Path(tmp) / "goal130" / (name + ".html"))  # one name each, so the sheet counts can be told apart
        out[name] = (Path(tmp) / "goal130" / (name + ".html") if page else None, "\n".join(said), bad)
    return out


def checks(check, run, labels, write, tmp, three=None):
    tmp = Path(tmp) / "es"
    harv = {t["id"]: t for t in defs_of("harv-eker").TOOLS}
    made, laid, failed, stood, gate = {}, {}, {}, [], threading.Semaphore(6)

    def one(skill, tool, kind, title, n, lang):
        example = (WORKED.get((skill, tool, kind)) or (None, None))[n]
        d = tmp / "{}-{}-{}".format(tool, kind or "one", lang) / "Mentors" / skill
        with gate:
            if example:
                r, saves = replay(example)
                rf, page, bad = drive(run, write, d, skill, tool, lang, r["date"], saves, r["safety"]["reading"], jar_args(r), kind)
            else:
                stood.append((tool, lang))
                rf, page, bad = drive(run, write, d, skill, tool, lang, DAY, stand_in(harv[tool], lang))
        made[(title, lang)] = (rf, page, example)
        laid[(title, lang)] = load(rf.with_name("page-" + rf.name)) if page else None  # as page-json wrote it, before an ask is logged
        if not page or page.stat().st_size < 20000 or (load(rf).get("lang") == "es") != (lang == "es"):
            failed["{} ({})".format(title, lang)] = bad[:2]
    threads = [threading.Thread(target=one, args=(*k_, n, lang)) for k_ in kinds() for n, lang in enumerate(("en", "es"))]  # side by side, six at a time, to keep the suite short
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    check("R2-1: every kind of tool is driven through the real commands to a finished page in English and in Spanish: the full plan and the short version of My Year Plan, Frog of the Day, the Zero-Based Audit, the Reframe, "
          "the Ask List and each of the twelve Harv Eker lessons ({} runs, {} on stand-in answers)".format(len(made), len(stood)), len(made) == 36 and len(stood) == 19 and not failed, failed)
    # ---- the check-in and tally pages after a finished run, in both languages
    pages, off = {}, {}
    for practice, (kind, names) in LOGS.items():
        for n, lang in enumerate(("en", "es")):
            rf, page, example = made[(next(t for s_, t_, k_, t in kinds() if (s_, t_, k_) == kind), lang)]
            days = load(EX / example / "checkins.json") if page and (EX / example / "checkins.json").is_file() else DAYS[lang]
            pages[(practice, lang)], bad = log_page(run, write, rf, practice, lang, days, names[n]) if page else (None, [("no finished run", "")])
            if not pages[(practice, lang)]:
                off["{} ({})".format(practice, lang)] = bad[:2]
    counts = {}
    for n, lang in enumerate(("en", "es")):
        rf, page, example = made[("The Ask List", lang)]
        counts[lang], bad = tally_page(run, rf, lang, load(EX / example / "tally.json") if (EX / example / "tally.json").is_file() else TALLY) if page else ([], [("no finished run", "")])
        if bad or len(counts[lang]) != 4 or counts[lang][0][1] < 3:
            off["asks ({})".format(lang)] = bad[:2] or counts[lang]
    check("R2-1: after those runs the check-in log page of My Year Plan, of Frog of the Day and of the 30-day habit, and the Ask List page with its count of asks made, are each made through the real commands in English and in Spanish",
          len(pages) == 6 and all(pages.values()) and not off and counts["es"][0][0] == "Peticiones hechas" and counts["en"][0][0] == "Asks made", (off, counts))

    # ---- the six Spanish worked examples are what the commands make, and each page credits its cards in Spanish
    drift, credit = {}, {}
    for (skill, tool, kind), (_, name) in WORKED.items():
        if name not in SPANISH:
            continue
        title = next(t for s_, t_, k_, t in kinds() if (s_, t_, k_) == (skill, tool, kind))
        rf, page, _ = made[(title, "es")]
        kept, pg = load(EX / name / "run.json"), load(EX / name / "page.json")
        now = load(rf) if rf else {}
        if not page or any(now.get(k) != kept.get(k) for k in ("lang", "tool", "answers", "dates", "jars", "reviewed", "scripts")) or laid[(title, "es")] != pg:
            drift[name] = [k for k in ("lang", "tool", "answers", "dates", "jars", "reviewed", "scripts") if now.get(k) != kept.get(k)] or "page.json"
        lines = [ln[2:] for b in pg["sections"] if b["title"] == "De d\u00f3nde viene esto" for ln in b["text"].splitlines() if ln.startswith("- ")]
        owed = list(dict.fromkeys(c["source"] for c in mg.due_credits(kept)))
        if kept.get("lang") != "es" or lines != [mm.source_es(x) for x in owed] or lines == owed or not re.search(r"\(inventad[ao]\)", pg["business"]) or pg["language"] != "es":
            credit[name] = lines[:2]
    check("R2-1: the six Spanish worked examples (Frog of the Day, the Zero-Based Audit, the Reframe, the Ask List, the Six Jars lesson and the 30-day habit, each a made-up business) are the run and the page file the real commands "
          "leave from their answers, and each page credits its cards with the Spanish source lines", not drift and not credit, (drift, credit))
    text = SKILLS["brian-tracy"] / "mentor_text.py"
    frog = EX / "frog-es-contabilidad"
    fp = load(frog / "page.json")

    def credited(change):
        pg = json.loads(json.dumps(fp))
        sec = next(b for b in pg["sections"] if b["title"] == "De d\u00f3nde viene esto")
        sec["text"] = change(sec["text"])
        return labels(run(text, "check", write(tmp / "credit" / "page.json", json.dumps(pg, ensure_ascii=False)), "--kind", "page", "--run", frog / "run.json")[1])
    first = mg.due_credits(load(frog / "run.json"))[0]["source"]
    check("R2-1: the credit check accepts a card's source line as the Spanish page prints it and as the card gives it in English, and still refuses a page that leaves a card out or rewords its line",
          mm.source_es(first) != first and credited(lambda t: t) == [] and credited(lambda t: t.replace(mm.source_es(first), first)) == []
          and credited(lambda t: t.replace("- " + mm.source_es(first) + "\n", "")) == ["credit"] and credited(lambda t: t.replace(mm.source_es(first), mm.source_es(first) + " y m\u00e1s")) == ["credit"],
          (first, mm.source_es(first)))

    # ---- the smaller items of the same review
    rows = {name: [r_[0] for b in load(EX / name / "page.json")["sections"] if b["title"] in ("Then, and next", "Entonces, y ahora") for r_ in b["rows"]] for name in ("reframe-late-review", "reframe-es-taller")}
    check("R2-3: the Reframe table reads in order: my response then, the outcome I got, the outcome I want, and the next action is not a row of it",
          rows == {"reframe-late-review": ["My response then", "The outcome I got", "The outcome I want"], "reframe-es-taller": ["Mi respuesta entonces", "El resultado que tuve", "El resultado que quiero"]}, rows)
    handed = {name: [r_[2] for b in load(EX / name / "page.json")["sections"] if b["title"] in ("Handed off", "Delegado") for r_ in b["rows"]] for name in ("frog-estimate", "frog-es-contabilidad")}
    said = load(frog / "run.json")["answers"]["sort_ok"]["handed"][0]["by"]
    check("R2-6: under Handed off the Frog page prints a real date: 'hoy a las 3:00' in a run of January 7 is printed as that Thursday, and a day already written as a date stays as the owner typed it",
          said == "hoy a las 3:00" and handed == {"frog-estimate": ["Thursday, January 7, 2:00"], "frog-es-contabilidad": ["Jueves 7 de enero a las 3:00"]}, handed)
    label = {name: load(EX / name / "page.json")["figures"][0]["label"] for name in ("harv-jars-bakery", "harv-jars-es-jardineria")}
    usual = load(EX / "harv-jars-bakery" / "run.json")
    usual["answers"]["monthly_take_home"]["amount"] = "About $5,200 in a typical month from the bakery."
    check("R2-8: the first figure of the Six Jars page is labeled a typical month when the owner's own words call the month typical or normal, and 'My monthly income' when they do not",
          label == {"harv-jars-bakery": "My monthly income", "harv-jars-es-jardineria": "Un mes t\u00edpico"} and "normal" in load(EX / "harv-jars-es-jardineria" / "run.json")["answers"]["monthly_take_home"]["amount"]
          and mm.tool_page(usual, defs_of("harv-eker"))["figures"][0]["label"] == "A typical month", label)

    # ---- the third release review (RELEASE-DECISION-3.md): four small defects
    every = {s_: defs_of(s_) for s_ in SKILLS}
    words = {s_: dict(mm.ES, **(getattr(d, "ES", None) or {})) for s_, d in every.items()}
    rows = [(s_, t["id"], f) for s_, d in every.items() for t in d.TOOLS for f in t["fields"]]
    bare = ["{} {}: {}".format(s_, t, f["label"]) for s_, t, f in rows if not re.search(r"[a-z\u00e1\u00e9\u00ed\u00f3\u00fa\u00f1]", str(f.get("es") or words[s_].get(f["label"]) or ""))
            or (f.get("es") or words[s_][f["label"]]) == f["label"] or re.search("[\u2013\u2014]", f.get("es") or words[s_][f["label"]])]
    english = {f["label"] for s_, _, f in rows if words[s_].get(f["label"], f.get("es")) != f["label"]}
    stray = {"{} ({})".format(title, lang): [b["title"] for b in pg["sections"] if b["title"] in english] for (title, lang), pg in laid.items() if lang == "es" and pg and any(b["title"] in english for b in pg["sections"])}
    audit = load(EX / "audit-es-floreria" / "run.json")["answers"]
    kept = next((r_["item"] for r_ in audit["decisions"] if r_["decision"] == "renegotiate"), "")
    sec = [b["text"] for b in load(EX / "audit-es-floreria" / "page.json")["sections"] if b["title"] == "Ad\u00f3nde va lo liberado"]
    check("R3-1: every row of the four tools ({} rows) has its label in Spanish, so a Spanish page that prints an answer under its own question prints no English heading; none is printed on the {} Spanish pages made above; "
          "and the Spanish Audit example has a renegotiated item whose freed time is printed under the Spanish heading, beside the item's name".format(len(rows), sum(lang == "es" for _, lang in laid)),
          len(rows) >= 90 and not bare and not stray and kept and any(kept == r_["item"] for r_ in audit["freed"]) and len(sec) == 1 and "**{}.**".format(kept) in sec[0], (bare[:6], stray, sec))
    heads = {}
    for name in ("audit-studio", "audit-es-floreria"):
        r = load(EX / name / "run.json")
        later = r["answers"]["first_step"][1]  # the owner picks the second first step, which is not the earliest
        r["answers"]["next_action"] = dict(r["answers"]["next_action"], do=later["step"], by=later["by"])
        pg = mm.tool_page(r, every["brian-tracy"])
        heads[name] = (pg["headline"], pg["lede"], load(EX / name / "page.json")["headline"])
    check("R3-2: the Audit headline names the day of the action the owner chose to come first, not the earliest first step, so the headline and the line under it name one day",
          "is for Wednesday, January 13." in heads["audit-studio"][0] and heads["audit-studio"][1].startswith("Wednesday, January 13:") and "Monday, January 11" in heads["audit-studio"][2]
          and "es el mi\u00e9rcoles 13 de enero." in heads["audit-es-floreria"][0] and heads["audit-es-floreria"][1].startswith("Mi\u00e9rcoles 13 de enero:") and "lunes 11 de enero" in heads["audit-es-floreria"][2], heads)
    sort = {lang: next((b for b in (laid.get(("E + R = O Reframe", lang)) or {}).get("sections", []) if b.get("block") == "table" and len(b["columns"]) == 2 and b["columns"][1] in ("I cannot change", mm.ES["I cannot change"])), None) for lang in ("en", "es")}
    html = {lang: made[("E + R = O Reframe", lang)][1].read_text(encoding="utf-8") if made[("E + R = O Reframe", lang)][1] else "" for lang in ("en", "es")}
    check("R3-3: on a phone the Reframe's sort is set as two lists, each under its own label, by the mentor tools' own style: the style is for screens up to 700 wide only (print is untouched), it finds the table by its "
          "second label in English or Spanish, both made pages carry it, and each page's table has that label",
          all(sort.values()) and mg.SORT_CSS.startswith("@media screen and (max-width:700px){") and mg.SORT_CSS.count("@media") == 1 and "print" not in mg.SORT_CSS
          and 'td[data-l="I cannot change"]' in mg.SORT and 'td[data-l="{}"]'.format(mm.ES["I cannot change"]) in mg.SORT and all(mg.SORT_CSS in h and 'data-l="{}"'.format(sort[lang]["columns"][1]) in h for lang, h in html.items()),
          {k: v and v["columns"] for k, v in sort.items()})
    if three:
        names = load(HERE / "fixtures" / "finder.json")["names13"]
        nexts = [(s_, t["id"], n_) for s_, d in every.items() if s_ != "year-plan" for t in d.TOOLS for n_ in (t["next"], words[s_].get(t["next"], ""))]  # a year plan's own Next line names no tool
        left = {}
        for s_, t, n_ in nexts:
            rest = n_
            for _, name in sorted(names, key=lambda x: -len(x[1])):
                rest = rest.replace(name, " ")
            if not n_ or rest == n_ or set(re.findall(r"\b[A-Z\u00c1\u00c9\u00cd\u00d3\u00da]\w*", rest)) - {"The"}:
                left["{} {}".format(s_, t)] = rest
        unused = [name for _, name in names if not any(name in n_ for _, _, n_ in nexts)]
        first = {name: three(name) for _, name in names}
        wrong = {name: first[name] for tool, name in names if set(first[name]) != {tool}}
        check("R3-4: every tool or lesson name a page prints after Next (Lo que sigue), in English and in Spanish ({} names in the {} next lines of the Brian Tracy, Jack Canfield and Harv Eker tools), finds its own tool first in the "
              "connector's finder and on the guide page in both languages; the Spanish Audit has one name on the card and on its pages".format(len(names), len(nexts)),
              len(names) >= 31 and len(nexts) == 32 and not left and not unused and not wrong and mm.ES["Zero-Based Audit"] == "Auditor\u00eda base cero"
              and "Auditor\u00eda base cero" in (ROOT / "connector" / "guide.html").read_text(encoding="utf-8") and "desde cero cuando" not in json.dumps(mm.ES, ensure_ascii=False), (left, unused, wrong))
    return made


def write_examples(run, write, tmp):
    """Make each Spanish example again from the answers its run.json holds: the run and the page file the commands leave."""
    for (skill, tool, kind), (_, name) in WORKED.items():
        if name in SPANISH:
            r, saves = replay(name)
            rf, page, bad = drive(run, write, Path(tmp) / name / "Mentors" / skill, skill, tool, "es", r["date"], saves, r["safety"]["reading"], jar_args(r), kind)
            if not page:
                print("NOT MADE  {}: {}".format(name, json.dumps(bad, ensure_ascii=False, indent=1).replace("\\n", "\n")))
                continue
            for src, to in ((rf, "run.json"), (rf.with_name("page-" + rf.name), "page.json")):
                (EX / name / to).write_text(json.dumps(load(src), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            print("made  {}: {}".format(name, page.name))


if __name__ == "__main__":  # this file alone: the same helpers the suite hands over, written out here
    import os
    import kit
    results = []

    def run_(script, *args):
        args, today = kit.prep(args)
        p = subprocess.run([sys.executable, "-B", str(HERE / "clock.py"), str(script), *args], capture_output=True, text=True,
                           env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONWARNINGS="ignore", MENTOR_TODAY=today, MENTOR_SUITE_CLOCK=today))
        return p.returncode, p.stdout + p.stderr

    def write_(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def check_(name, ok, detail=""):
        results.append(bool(ok))
        print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else "   [{}]".format(str(detail)[:3000])))
    tmp = Path(tempfile.mkdtemp(prefix="mentors-es-"))
    try:
        if sys.argv[1:] == ["--write"]:
            write_examples(run_, write_, tmp)
        else:
            checks(check_, run_, lambda out, kind="FIX": re.findall(r"^{} ([a-z-]+):".format(kind), out, re.M), write_, tmp)
            print("\n{}/{} checks passed".format(sum(results), len(results)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(0 if all(results) else 1)
