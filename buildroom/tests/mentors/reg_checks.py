#!/usr/bin/env python3
"""Checks that the four mentor tools are where people look for tools: in the skills folder with the page builder beside
their scripts, in the list of tools, in the table of steps, and found by the finder from plain words in English and Spanish.
Called by run_tests.py, which passes its helpers."""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import importlib, json, shutil  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
EX = HERE / "examples"
sys.path.insert(0, str(ROOT / "connector"))

# One finished example for each tool, to build a page from inside the tool's own folder.
EXAMPLE = {"year-plan": "year-plan-event-salon", "brian-tracy": "audit-studio", "jack-canfield": "reframe-late-review", "harv-eker": "harv-jars-bakery"}
STEPS = {
    "year-plan": ("intake", "now-purpose", "goals", "plan", "practice", "wrap-up", "check-in"),
    "brian-tracy": ("intake", "frog", "check-in", "audit", "review", "wrap-up"),
    "jack-canfield": ("intake", "reframe", "ask-list", "tally", "review", "wrap-up"),
    "harv-eker": ("intake", "choose", "teach", "draft", "review", "wrap-up", "check-in"),
}
# What a person might type who has never seen the guide. None of these is a phrase printed on a card.
PLAIN = {
    "year-plan": (("help me plan the year ahead", "I want to set my goals for this year", "what are my goals for next year", "I need a plan for the year",
                   "help me with my new year resolutions", "I want one breakthrough goal", "make my annual plan with me", "I want to plan out my whole year"),
                  ("ayúdame a planear mi año", "quiero fijar mis metas para este año", "necesito un plan para el año", "mis propósitos de año nuevo",
                   "quiero una meta decisiva", "hazme un plan anual", "quiero planear todo el año")),
    "brian-tracy": (("which frog should I eat first", "help me pick my frog for today", "I keep avoiding my frog", "do a zero based audit of my commitments",
                     "knowing what I know now, would I start this again", "help me decide what to stop doing", "the Brian Tracy way to start my day"),
                    ("¿cuál sapo me como primero?", "ayúdame a elegir mi rana de hoy", "hazme una auditoría de base cero", "¿lo volvería a empezar hoy?",
                     "quiero dejar de hacer cosas que ya no sirven", "el método de Brian Tracy para mi día", "sigo evitando mi sapo")),
    "jack-canfield": (("help me reframe a bad week", "something went wrong and I want to change my response", "I am scared to ask for a referral",
                       "I never ask for what I want", "help me write an ask list", "walk me through E + R = O", "the Jack Canfield exercise on asking"),
                      ("ayúdame a replantear una mala semana", "me da pena pedir una recomendación", "tengo miedo de pedir lo que quiero",
                       "quiero hacer una lista de peticiones", "explícame E + R = O", "quiero cambiar mi respuesta a lo que pasó", "el ejercicio de Jack Canfield para pedir")),
    "harv-eker": (("help me split my income into jars", "how do the six jars work", "I want to look at my money blueprint", "start a 30 day wealth habit with me",
                   "walk me through a Harv Eker lesson", "do my weekly wealth review", "teach me the millionaire mind ideas"),
                  ("ayúdame a repartir mis ingresos en frascos", "¿cómo funcionan los seis frascos?", "quiero revisar mi programación del dinero",
                   "empieza conmigo un hábito de riqueza", "dame una lección de Harv Eker", "haz mi revisión semanal de riqueza", "quiero un hábito de dinero de 30 días")),
}
# Words that belonged to another tool before these four came, and still do.
KEPT = ("plan my week", "12 week plan", "plan my content for the year", "decide between two options", "help me plan", "I need a plan",
        "what should I do first today", "will I run out of cash", "planea mi lanzamiento", "write the twelve-month plan")


def checks(check, run, tmp):
    home = ROOT / "skills"
    found = {s: next((d for d in sorted(home.iterdir()) if d.name.endswith("-" + s)), None) for s in STEPS}
    check("home: the four mentor tools are in the skills folder, and the staging folder is gone",
          all(found.values()) and not (ROOT.parent / "builds" / "mentor-sessions" / "stage").exists(), found)
    if not all(found.values()):
        return
    server, usage = importlib.import_module("server"), importlib.import_module("usage")  # the connector's own finder and table of steps
    name = {s: d.name for s, d in found.items()}
    skills = server.Content(home, ROOT / "rollout" / "releases" / "README.md").skills()
    listed = {sk["skill"]: sk for sk in skills}
    check("list: each of the four is in the list of tools with a description", all(len(listed.get(n, {}).get("description", "")) > 200 for n in name.values()),
          [n for n in name.values() if n not in listed])
    check("steps: the table of steps holds each tool's steps in order, and the line a tool starts with names every one",
          all(tuple(i for i, _ in usage.STEPS.get(name[s], ())) == ids and all(i in usage.step_line(name[s]) for i in ids) for s, ids in STEPS.items()),
          {s: usage.STEPS.get(name[s]) for s in STEPS})
    for s, d in found.items():
        heads = [ln.split()[2].rstrip(":") for ln in (d / "SKILL.md").read_text(encoding="utf-8").splitlines() if ln.startswith("### Phase ")]
        check("steps: {} has a step for every phase in its SKILL.md".format(s), heads and [p.split()[1] for _, p in usage.STEPS[name[s]]] == heads, heads)

    said = server.published_commands()

    def first(need):
        got = server.find_sessions(need, skills, server.alike_groups(), server.need_rules(), skips=server.skip_rules())
        return got[0]["skill"] if got else ""
    for s, (en, es) in PLAIN.items():
        for lang, needs in (("English", en), ("Spanish", es)):
            missed = [(n, first(n)) for n in needs if first(n) != name[s]]
            check("finder: {} plain needs in {} lead to {}, and none is a phrase from its card".format(len(needs), lang, s),
                  len(needs) >= 6 and not missed and not [n for n in needs if server.command_key(n) in said], missed)
    phrases = [k for k, v in said.items() if v in name.values()]
    check("finder: every phrase on the four cards leads to its own tool, at least six in each language", len(phrases) >= 48
          and all(sum(1 for v in said.values() if v == n) >= 14 for n in name.values()), len(phrases))
    check("finder: words that belonged to another tool still do", not [(n, first(n)) for n in KEPT if first(n) in name.values()],
          [(n, first(n)) for n in KEPT if first(n) in name.values()])

    for s, d in found.items():
        alone = tmp / "alone" / d.name  # the tool's folder by itself, as a person's computer holds it
        shutil.copytree(d, alone, ignore=shutil.ignore_patterns("__pycache__"))
        work = tmp / "alone" / ("work-" + s)
        work.mkdir()
        for f in ("run.json", "page.json"):
            shutil.copyfile(EX / EXAMPLE[s] / f, work / f)
        kept = json.loads((work / "run.json").read_text(encoding="utf-8"))
        out = work / kept["page"]
        c, o = run(alone / "scripts" / "mentor_run.py", "page", "--run", work / "run.json", "--page", work / "page.json", "--out", out, "--today", kept["date"])
        check("page: {} builds its page from inside its own folder, with the page builder beside its scripts".format(s),
              c == 0 and (alone / "scripts" / "show_page.py").is_file() and out.is_file() and out.stat().st_size > 20000 and "Page made:" in o, o[-500:])
