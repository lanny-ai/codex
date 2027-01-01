#!/usr/bin/env python3
"""Harv Eker Methods: the 35 lesson cards and the twelve lessons, held against the index of the earlier product they were
carried over from (fixtures/harv-source-index.json: ids, versions, titles and credits, no card text). Called by run_tests.py,
which owns the check counter. Every business in the example answers is made up. No network, standard library only.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import importlib.util, json, re  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                      # buildroom/
KIT = ROOT / "shared" / "mentors"
sys.path.insert(0, str(KIT))
import mentor_cards, mentor_text, sync_mentors  # noqa: E402

ROW = re.compile(r"^\| (\d+) \| `([a-z_.]+)` \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$", re.M)
# Cards the earlier product had stopped using. None may come back, under any file.
RETIRED = ("synthetic-action-1", "harv-direction-vision-1", "harv-focus-critical-work-1", "aim-offer-sequence-1", "harv-marketing-difference-1",
           "harv-negotiation-mutual-win-1", "h" + "ei-weekly-planning-1")
# Wording the port takes out: the earlier product's words for the person, a spaced hyphen, the transcription tool, and two claims.
KEPT_OUT = re.compile(r"\bm[e]mbers?\b|\bbuyers?\b|(?<=\S) [-] (?=\S)|whisper|guaranteed|universe", re.I)
DOLLARS = re.compile(r"\$\s?\d|\b\d[\d,]*\s+dollars\b", re.I)
WHAT_IT_DOES = re.compile(r"vibration|everything is energy|subconscious|golden hour|stop signs? to wealth|zero to millionaire|\$750|\$5,200", re.I)
S7 = mentor_text.S7


def checks(check, run, labels, tmp, staged):
    """Run every Harv Eker check and return the skill folder, or None when it is not in this tree."""
    cards_py, text_py, keeper, sync = (KIT / s for s in ("mentor_cards.py", "mentor_text.py", "mentor_run.py", "sync_mentors.py"))
    index = json.loads((HERE / "fixtures" / "harv-source-index.json").read_text(encoding="utf-8"))
    lessons, source = index["lessons"], {c["id"]: c for c in index["cards"]}
    shared = KIT / "cards" / "harv-eker.md"
    c, o = run(cards_py, "check", shared, "--windows", HERE / "fixtures" / "quoted-windows.json")
    he = mentor_cards.read([shared])[0]
    check("harv eker cards: 35 cards pass the checker", c == 0 and "35 card(s) read." in o and not labels(o) and not labels(o, "LOOK"), o)
    check("harv eker cards: the source index holds twelve lessons, 35 cards in use and 36 card references, with the first jars card used twice",
          len(lessons) == 12 and len(source) == 35 and sum(len(w["cards"]) for w in lessons) == 36
          and [i for i in source if sum(i in w["cards"] for w in lessons) != 1] == ["harv-jars-1"]
          and all(w["fields"][-1] == "next_action" and len(w["cards"]) == 3 for w in lessons) and not set(RETIRED) & set(source))
    got = {x["id"]: (x["version"], x.get("Title"), x.get("Source", "").startswith(source.get(x["id"], {}).get("attribution", "?") + ", ")) for x in he}
    check("harv eker cards: the same 35 ids, versions, titles and credits as the source, in the same order",
          [x["id"] for x in he] == list(source) and got == {i: (s["version"], s["title"], True) for i, s in source.items()},
          [i for i in source if got.get(i) != (source[i]["version"], source[i]["title"], True)])
    check("harv eker cards: every card has a source, a kind, the transcript-only mark with its note, and a boundary",
          all(x.get("Mentor") == "T. Harv Eker" and x.get("Kind") == "course transcript paraphrase, not a quotation" and x.get("Quality") == "transcript-only"
              and x.get("Quality note") == "Paraphrase of a course transcript, reviewed. The original audio was not checked."
              and len(x.get("Boundary", "").split()) >= 12 and 60 <= len(x["Teaching"].split()) <= 200 for x in he),
          [(x["id"], len(x["Teaching"].split())) for x in he])
    check("harv eker cards: each boundary says what is his teaching and what is this tool's", all(re.search(r"\bhis (?:teaching|lesson)\b", x["Boundary"]) and "this tool" in x["Boundary"].lower() for x in he),
          [x["id"] for x in he if not (re.search(r"\bhis (?:teaching|lesson)\b", x["Boundary"]) and "this tool" in x["Boundary"].lower())])
    taught = {x["id"]: " ".join(x.get(k, "") for k in ("Title", "Teaching", "Boundary")) for x in he}
    hits = [(i, m.group(0)) for i, t in taught.items() for m in [WHAT_IT_DOES.search(t)] if m]
    check("harv eker cards: no card teaches what a declaration does, and his income stories are left out", not hits
          and all("makes no claim about what a declaration does" in taught[i] for i in ("harv-declarations-mm-1", "harv-declarations-1", "harv-declarations-2")), hits)
    hits = [(x["id"], ln[:60]) for x in he for ln in x["text"].splitlines() if DOLLARS.search(ln) and "his example" not in ln]
    check("harv eker cards: a dollar amount is on a card only where the line says it is his example", not hits
          and [x["id"] for x in he if DOLLARS.search(x["Teaching"])] == ["harv-jars-1", "harv-offer-1", "harv-negotiation-1"]
          and "Ten dollars is his example of an amount, not a rule." in taught["harv-habit-1"], hits)
    check("harv eker cards: his coined word is on one card, once, in quotation marks", [x["id"] for x in he if re.search("mindfrick", x["Teaching"])] == ["harv-mindfrick-1"]
          and taught["harv-mindfrick-1"].count("mindfrick") == 1 and '"mindfrick"' in taught["harv-mindfrick-1"])
    check("harv eker cards: the money cards say what is outside the tool (a tax figure, a choice of investments, a forecast)",
          all(w in taught[i] for i, w in (("harv-jars-1", "not tax advice; an accountant sets the real figure"), ("harv-jars-2", "a question for a licensed professional"),
                                          ("harv-offer-3", "does not predict sales or earnings"), ("harv-idea-1", "does not forecast sales"),
                                          ("harv-accountability-1", "never about a harm done to you"), ("harv-negotiation-1", "never invents a fact about the other side"))))
    hits = [(p.name, m.group(0)) for p in sorted(KIT.rglob("*")) if p.is_file() and p.suffix in (".md", ".py") for m in [re.search("|".join(RETIRED), p.read_text(encoding="utf-8"))] if m]
    check("harv eker cards: no retired card is anywhere in shared/mentors", not hits, hits)
    hits = [m.group(0) for m in [KEPT_OUT.search(shared.read_text(encoding="utf-8"))] if m]
    check("harv eker cards: none of the wording the port takes out is in the card file", not hits, hits)

    skill = next((d for base in (ROOT / "skills", staged) if base.is_dir() for d in sorted(base.iterdir()) if d.name.endswith("-harv-eker")), None)
    if skill is None and not staged.parent.is_dir():
        print("SKIP  Harv Eker Methods is not in this tree yet")
        return None
    check("harv eker: the skill folder is found", skill is not None)
    if skill is None:
        return None
    refs = skill / "references"
    md = {q.name: q.read_text(encoding="utf-8") for q in sorted(refs.glob("*.md"))}
    spec = importlib.util.spec_from_file_location("harv_defs", skill / "scripts" / "mentor_defs.py")
    defs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(defs)
    tools = {t["id"]: t for t in defs.TOOLS}
    files = {"cards-{}.md".format(w["id"]) for w in lessons}
    c, o = run(sync, "--check", "--skills", skill.parent)
    check("harv eker: its scripts, rules and cards are the shared ones, byte for byte, one card file for each lesson", c == 0 and not o.strip()
          and set(sync_mentors.CARD_FILES[sync_mentors.SKILLS[3]]) == files and files | {"workflows.md", "mentor-rules.md"} <= set(md), o)
    check("harv eker: the card files carry each lesson's three cards in the source's order",
          all(sync_mentors.CARD_FILES[sync_mentors.SKILLS[3]]["cards-{}.md".format(w["id"])] == w["cards"]
              and [x["id"] for x in mentor_cards.read([refs / "cards-{}.md".format(w["id"])])[0]] == w["cards"] for w in lessons))
    c, o = run(cards_py, "check", skill)
    check("harv eker: every card a question names is held by the skill, and every card it holds is cited", c == 0 and "35 card(s) read." in o and not labels(o) and not labels(o, "LOOK"), o)
    same = [w["id"] for w in lessons for t in [tools.get(w["id"], {})] if (t.get("version"), t.get("title"), t.get("result"), [f["key"] for f in t.get("fields", [])],
                                                                         t.get("next_id"), t.get("deeper")) != (w["version"], w["title"], w["result"], w["fields"], w["next"], w["deeper"])]
    check("harv eker: twelve lessons match the source index (ids, versions, titles, results, field keys in order, next, the course named)",
          [t["id"] for t in defs.TOOLS] == [w["id"] for w in lessons] and not same and defs.SKILL == "harv-eker"
          and all(t["next"] == tools[t["next_id"]]["title"] and t["page"] == t["result"] + ".html" for t in defs.TOOLS), same)
    used = {w["id"]: list(dict.fromkeys(c_ for f in tools[w["id"]]["fields"] for c_ in f["cards"])) for w in lessons}
    check("harv eker: each lesson's questions read its three cards, 36 references to 35 cards, and each credit is the card's Source line",
          all(sorted(used[w["id"]]) == sorted(w["cards"]) for w in lessons) and sum(map(len, used.values())) == 36
          and defs.CREDITS == {x["id"]: (x["version"], x["Source"]) for x in he}, used)
    own = {"next_action": ["do", "by", "done_when"], "if_then": [], "obstacle": []}
    bad, counts = [], {}
    for w in lessons:
        text, t = md["cards-{}.md".format(w["id"])], tools[w["id"]]
        want = {f["key"]: f for f in t["fields"]}
        tables = [ROW.findall(block) for block in text.split("\n## ") if ROW.search(block)]
        rows, daily = tables[0], [r for tb in tables[1:] for r in tb]
        counts[w["id"]] = len(rows)
        asked, later = {}, list(dict.fromkeys(r[1].split(".")[0] for r in daily))  # the habit's check-in is asked on each daily visit, after the first sitting
        for _, k, q, ex, cs in rows + daily:
            base, _, part = k.partition(".")
            parts = want[base].get("parts", []) if base in want and base != "next_action" else own.get(base)
            ids = re.findall(r"`([a-z0-9-]+)`", cs)
            if (parts is None or (part or None) not in (parts or [None]) or len(q.split()) < 4 or q.count("?") != 1 or len(ex.split()) < 2
                    or bool(ids) == cs.startswith("none") or (base in want and ids != want[base]["cards"])):
                bad.append((w["id"], k))
            asked.setdefault(base, []).append(part)
        tail = ["next_action." + p for p in own["next_action"]] + ([] if "obstacle" in want else ["obstacle"]) + ["if_then"]  # a lesson whose own field is the obstacle does not ask twice
        if ([int(r[0]) for r in rows] != list(range(1, len(rows) + 1)) or [r[1] for r in rows][-len(tail):] != tail
                or [k for k in asked if k in want] != [f["key"] for f in t["fields"] if f["key"] not in later] + later or any(asked[f["key"]] != (f.get("parts") or [""]) for f in t["fields"] if f["key"] != "next_action")
                or asked["next_action"] != own["next_action"] or "## The {} questions".format(len(rows)) not in text or "Question 2 of {}".format(len(rows)) not in text
                or bool(daily) != (w["id"] == "habit") or "made-up business" not in text):
            bad.append((w["id"], "table"))
    check("harv eker: every field of every lesson is asked one thing at a time, in the source's order, with an example answer and its cards",
          not bad and all(8 <= n <= 15 for n in counts.values()), bad or counts)
    hits = [(n, m.group(0)) for n, t in sorted(md.items()) + [("mentor_defs.py", (skill / "scripts" / "mentor_defs.py").read_text(encoding="utf-8"))]
            if n != "mentor-rules.md" for m in [KEPT_OUT.search(t) or re.search("|".join(RETIRED), t)] if m]
    check("harv eker: no lesson file holds a retired card or the wording the port takes out", not hits, hits)
    hits = [(n, ln[:50]) for n, t in md.items() for ln in t.splitlines() if DOLLARS.search(ln) and "his example" not in ln and not ROW.match(ln)]
    check("harv eker: outside an example answer, a dollar amount is only ever his example", not hits, hits)
    index_md = md["workflows.md"]
    check("harv eker: the list of lessons names all twelve with their results, files and next lessons, and the four lines a page is judged by",
          all("| {} | `{}` | {} | {} | `references/cards-{}.md` | `{}` | {} |".format(w["title"], w["id"], w["version"], w["result"], w["id"], w["next"], w["deeper"]) in index_md for w in lessons)
          and all("\n- {}: ".format(x) in index_md for x in ("Specific", "Usable", "Grounded", "Recoverable")) and "not a forecast" in index_md
          and "Never read out the whole list of twelve" in index_md)
    jars, weekly, habit = md["cards-jars.md"], md["cards-weekly.md"], md["cards-habit.md"]
    check("harv eker: the jars lesson shows his split as his guideline, sends the arithmetic to the script and carries the money sentence",
          all(x in jars for x in ("Necessities 55 percent", "Financial Freedom Account 10 percent", "Long Term Savings for Spending 10 percent", "Education 10 percent",
                                  "Play 10 percent", "Give 5 percent", "a minimum of 20 percent of gross", "mentor_run.py jars", "his guideline"))
          and all(S7 in md["cards-{}.md".format(i)] for i in ("jars", "weekly", "habit", "blueprint")))
    check("harv eker: the weekly review asks what the person did or did not do, and never how they created a result",
          "what did you do or not do that led to it?" in weekly and not re.search(r"how did you create|you created", weekly, re.I)
          and "It is never written as a failure" in weekly and "never asked about a harm done to them" in weekly)
    check("harv eker: the habit counts days done with the check-in script and says nothing of a broken run",
          "Days done are never taken away" in habit and "mentor_log.py" in habit and not re.search(r"streak|consecutive|reset", habit, re.I)
          and "complete it only at the end, after the person has read the full log" in habit)
    check("harv eker: each lesson keeps its own guard (no invented fact about the other side, no forecast from a score, a deliverable and not an outcome, no care claim)",
          all(x in md["cards-{}.md".format(i)] for i, x in (("negotiation", "Every fact about the other side comes from the person. Never invent one"), ("idea", "not a forecast"),
                                                            ("offer", "is not worded as a result the customer is sure to get"), ("focus", "is not care from a licensed professional"),
                                                            ("blueprint", "is not care from a licensed professional"), ("marketing", "It sends nothing, posts nothing and contacts no one"),
                                                            ("leadership", "give no view"), ("focus", "A reframe is simply another practical way to view the obstacle."))))
    started = []
    for w in lessons:  # the run keeper starts each lesson from the skill's own table, and refuses a field the lesson does not have
        c, o = run(skill / "scripts" / "mentor_run.py", "start", "--dir", tmp / "harv" / w["id"], "--tool", w["id"], "--date", "2027-01-04")
        f = tmp / "harv" / w["id"] / "{}-2027-01-04.json".format(w["id"])
        r = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
        started.append(c == 0 and [x["key"] for x in r.get("fields", [])] == w["fields"] and [x["id"] for x in r.get("credits", [])] == used[w["id"]]
                       and r.get("skill") == "harv-eker" and r.get("deeper") == w["deeper"])
    (tmp / "harv" / "a.json").write_text(json.dumps({"made_up_field": "x"}), encoding="utf-8")
    c, o = run(skill / "scripts" / "mentor_run.py", "save", "--run", tmp / "harv" / "jars" / "jars-2027-01-04.json", "--answers-file", tmp / "harv" / "a.json")
    check("harv eker: the run keeper starts all twelve lessons with the source's fields and credits, and refuses an unknown field", all(started) and c == 1 and labels(o) == ["field"], (started, o))
    check("harv eker: no __pycache__ is left in the skill", not list(skill.rglob("__pycache__")))
    return skill
