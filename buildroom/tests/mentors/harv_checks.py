#!/usr/bin/env python3
"""Harv Eker Methods: the 35 lesson cards and the twelve lessons, held against the index of the earlier product they were
carried over from (fixtures/harv-source-index.json: ids, versions, titles and credits, no card text). Called by run_tests.py,
which owns the check counter. Every business in the example answers is made up. No network, standard library only.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import datetime, importlib.util, json, re, shutil  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                      # buildroom/
KIT = ROOT / "shared" / "mentors"
sys.path.insert(0, str(KIT))
import kit, mentor_cards, mentor_text, sync_mentors  # noqa: E402
from bt_checks import BUILT  # noqa: E402

ROW = re.compile(r"^\| (\d+) \| `([a-z_.]+)` \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$", re.M)
# Cards the earlier product had stopped using. None may come back, under any file.
RETIRED = ("synthetic-action-1", "harv-direction-vision-1", "harv-focus-critical-work-1", "aim-offer-sequence-1", "harv-marketing-difference-1",
           "harv-negotiation-mutual-win-1", "h" + "ei-weekly-planning-1")
# Wording the port takes out: the earlier product's words for the person, a spaced hyphen, the transcription tool, and two claims.
KEPT_OUT = re.compile(r"\bm[e]mbers?\b|\bbuyers?\b|(?<=\S) [-] (?=\S)|whisper|guaranteed|universe", re.I)
DOLLARS = re.compile(r"\$\s?\d|\b\d[\d,]*\s+dollars\b", re.I)
WHAT_IT_DOES = re.compile(r"vibration|everything is energy|subconscious|golden hour|stop signs? to wealth|zero to millionaire|\$750|\$5,200", re.I)
S7 = mentor_text.S7
# A course is named to the owner only by a full name. The source index holds short forms for the others: those are not named.
NAMED = {"the Millionaire Mind training": "the Millionaire Mind training", "the Wealth Builder jars series": "the Wealth Builder jars series",
         "the Negotiations series and MDBS": "the Negotiations series", "SOIP and the jars series": "the Wealth Builder jars series"}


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
    md = kit.Docs({q.name: q.read_text(encoding="utf-8") for q in sorted(refs.glob("*.md")) if q.name not in BUILT}, {"harv-rules.md": ["finish.md", "habit-visit.md"], "workflows.md": ["finish.md"]})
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
                                                                         t.get("next_id"), t.get("deeper")) != (w["version"], w["title"], w["result"], w["fields"], w["next"], NAMED.get(w["deeper"], ""))]
    check("harv eker: twelve lessons match the source index (ids, versions, titles, results, field keys in order, next), and a course is named only by its full name, never by a short form",
          [t["id"] for t in defs.TOOLS] == [w["id"] for w in lessons] and not same and defs.SKILL == "harv-eker"
          and all(t["next"] == tools[t["next_id"]]["title"] and t["page"] == t["result"] + ".html" for t in defs.TOOLS), same)
    used = {w["id"]: list(dict.fromkeys(c_ for f in tools[w["id"]]["fields"] for c_ in f["cards"])) for w in lessons}
    check("harv eker: each lesson's questions read its three cards, 36 references to 35 cards, and each credit is the card's Source line",
          all(sorted(used[w["id"]]) == sorted(w["cards"]) for w in lessons) and sum(map(len, used.values())) == 36
          and defs.CREDITS == {x["id"]: (x["version"], x["Source"]) for x in he}, used)
    own = {"next_action": ["do", "by", "done_when"], "if_then": [], "obstacle": []}
    own_parts = ("chosen_tactics.opening_line", "topic.title")  # a part of a result that is this tool's own, asked inside a field of the source (qa-m5 B-M9)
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
                    or bool(ids) == cs.startswith("none") or (base in want and ids != want[base]["cards"] and k not in own_parts)):
                bad.append((w["id"], k))
            asked.setdefault(base, []).append(part)
        tail = ["next_action." + p for p in own["next_action"]] + ([] if "obstacle" in want else ["obstacle"]) + ["if_then"]  # a lesson whose own field is the obstacle does not ask twice
        if ([int(r[0]) for r in rows] != list(range(1, len(rows) + 1)) or [r[1] for r in rows][-len(tail):] != tail
                or [k for k in asked if k in want] != [f["key"] for f in t["fields"] if f["key"] not in later] + later or any(asked[f["key"]] != (f.get("parts") or [""]) for f in t["fields"] if f["key"] != "next_action")
                or asked["next_action"] != own["next_action"] or "## The {} questions".format(len(rows)) not in text or "Question 2 of {}".format(len(rows)) not in text
                or bool(daily) != (w["id"] == "habit") or "made-up business" not in text):
            bad.append((w["id"], "table"))
    check("harv eker: every field of every lesson is asked one thing at a time, in the source's order, with an example answer and its cards",
          not bad and all(8 <= n <= 16 for n in counts.values()), bad or counts)
    hits = [(n, m.group(0)) for n, t in sorted(md.items()) + [("mentor_defs.py", (skill / "scripts" / "mentor_defs.py").read_text(encoding="utf-8"))]
            if n != "mentor-rules.md" for m in [KEPT_OUT.search(t) or re.search("|".join(RETIRED), t)] if m]
    check("harv eker: no lesson file holds a retired card or the wording the port takes out", not hits, hits)
    hits = [(n, ln[:50]) for n, t in md.items() if n != "mentor-rules.md" for ln in t.splitlines() if DOLLARS.search(ln) and "his example" not in ln and not ROW.match(ln)]
    check("harv eker: outside an example answer, a dollar amount is only ever his example", not hits, hits)
    index_md = md["workflows.md"]
    check("harv eker: the list of lessons names all twelve with their results, files and next lessons, and holds no rubric and no short form of a course name",
          all("| {} | `{}` | {} | {} | `references/cards-{}.md` | `{}` | {} |".format(w["title"], w["id"], w["version"], w["result"], w["id"], w["next"], NAMED.get(w["deeper"]) or "not named") in index_md for w in lessons)
          and not re.search(r"How to judge|\b(GRDWYL|SOIP|MDBS|SOMT|TWM|SUAL)\b", index_md + (skill / "SKILL.md").read_text(encoding="utf-8") + " ".join(t["deeper"] for t in defs.TOOLS)) and "not a forecast" in index_md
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
          and "The plan is agreed on the first day" in habit and "complete it only at the end" not in habit)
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
                       and r.get("skill") == "harv-eker" and r.get("deeper") == NAMED.get(w["deeper"], ""))
    (tmp / "harv" / "a.json").write_text(json.dumps({"made_up_field": "x"}), encoding="utf-8")
    c, o = run(skill / "scripts" / "mentor_run.py", "save", "--run", tmp / "harv" / "jars" / "jars-2027-01-04.json", "--answers-file", tmp / "harv" / "a.json")
    check("harv eker: the run keeper starts all twelve lessons with the source's fields and credits, and refuses an unknown field", all(started) and c == 1 and labels(o) == ["field"], (started, o))
    skill_checks(check, run, labels, tmp, skill, md, defs, he)
    check("harv eker: no __pycache__ is left in the skill", not list(skill.rglob("__pycache__")))
    return skill


def skill_checks(check, run, labels, tmp, skill, md, defs, he):
    """Milestone 5: the skill's instructions, its own rules and credit file, the three worked examples and the 30-day habit on the shared log."""
    text_py, keeper, look = KIT / "mentor_text.py", KIT / "mentor_run.py", ROOT / "shared" / "look" / "show_page.py"
    sm, rules, credit = "\n".join([(skill / "SKILL.md").read_text(encoding="utf-8")] + list(md.values())), md["harv-rules.md"], md.get("source-credit.md", "")
    hits = [(n, labels(run(text_py, "check", skill / n, "--kind", "skill")[1])) for n in ["SKILL.md"] + ["references/" + k for k in md]]
    check("harv eker skill: SKILL.md and every reference pass the text checker", not [h for h in hits if h[1]] and {"harv-rules.md", "source-credit.md"} <= set(md), [h for h in hits if h[1]])
    fixed = (mentor_text.S1, mentor_text.S2, mentor_text.S3, S7)
    check("harv eker skill: the three stop sentences, the money sentence and the one table of hard moments are in SKILL.md, word for word, with no phone number",
          all(x in sm for x in fixed) and all(r in sm for r in mentor_text.situation_rows()) and S7 in rules and not mentor_text.PHONE.search(sm + rules + credit)
          and "a licensed professional" in sm and "I am a guide to T. Harv Eker's teaching, not T. Harv Eker. I will tell you where each idea comes from." in sm)
    front = re.match(r"---\nname: (\S+)\ndescription: \|\n  (.+)\n---\n", sm)
    phrases = ("start a harv lesson", "set up my six jars", "audit my money blueprint", "start my 30-day wealth habit", "weekly wealth review", "prepare a negotiation", "check in on my wealth habit")
    check("harv eker skill: the description ends the frontmatter, is at most 1,024 characters and holds each phrase", bool(front) and front.group(1) == skill.name
          and len(front.group(2)) <= 1024 and all('"' + ph in front.group(2) for ph in phrases), front and len(front.group(2)))
    STEPS = (("intake", "Phase 0"), ("choose", "Phase 1"), ("teach", "Phase 2"), ("draft", "Phase 3"), ("review", "Phase 4"), ("wrap-up", "Phase 5"), ("check-in", "Phase 6"))
    heads = re.findall(r"^#{2,4} Phases? ([0-9]+[a-z]?|[A-E])\b", sm, re.M)
    covered = {t for _, where in STEPS for t in re.findall(r"\bPhases? ([0-9]+[a-z]?|[A-E])\b", where)}
    check("harv eker skill: exactly seven phases, 0 to 6, each covered by a planned step id, and each step id a plain label", heads == sorted(covered) == list("0123456")
          and len({x for x, _ in STEPS}) == 7 and all(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", x) and not re.search(r"sess[i]on|memb[e]r|buildroom", x) for x, _ in STEPS)
          and all(h in sm for h in ("### Phase 0: Intake", "### Phase 1: Choose a lesson", "### Phase 2: Teach and ask", "### Phase 3: Draft and resolve", "### Phase 4: Review and yes",
                                    "### Phase 5: Page, Business File offer, the next lesson", "### Phase 6: The 30-day habit check-in")), heads)
    check("harv eker skill: the house sections, the set-up words, the lighter path and the Spanish line are there", all(h in sm for h in (
        "# Build Room: Harv Eker Methods", "## Your Foundation", "## Prerequisites", "## Chat only (lighter)", "## Set up on this computer (once, and again when the scripts change)",
        "## Session Flow", "## Voice & Style Rules", "## What This Skill Does NOT Do", "## When the Session Is Complete", "**Environment:**",
        "If they write in Spanish, the session and the pages are in Spanish.", "references/business-file-protocol.md", "references/business-file-template.md",
        "Is it right as written, or what would you change?", "`buildroom_report`", "Scripts version: **{}**".format(mentor_text.VERSION), "Si [se\u00f1al], entonces voy a [acci\u00f3n].")))
    check("harv eker skill: it offers three or four lessons and never the twelve, loads only the chosen lesson's file, and holds no lesson back", all(x in sm for x in (
        "offer the lessons that fit what the owner said, three or four when that many fit", "Never add one that does not fit to reach three", "Never read out the list of twelve", "Load only the file for the lesson the person chose.",
        "Load `references/cards-<id>.md` for the chosen lesson, and only that file", "Every owner may run every lesson.", "the name of his lesson and not a forecast"))
        and sm.count("| Offer these |") == 1 and all(t["title"] in sm for t in defs.TOOLS))
    gate = ("mentor_run.py reading --run <run file> --reading clear|stop|no-advice --date YYYY-MM-DD", "mentor_run.py draft-review --run <run file> --date YYYY-MM-DD",
            mentor_text.SECOND_LOOK, "It is not proof.", "You never run `show_page.py` yourself", "mentor_run.py page --run <run file> --page", "You never edit a run file by hand, and you never reopen a stopped run.",
            "Nothing goes on the page that no question asked for.", "in any language and any wording", "Save the yes on its own")
    check("harv eker skill: the guide records its reading and its draft review, saves the yes alone, and makes a page only with the page command", all(g in sm for g in gate)
          and "mentor_run.py page --run <run file> --page" in rules and "You never run `show_page.py` yourself" in rules and not re.search(r"(?<![\w/-])page\.json", sm + rules))
    check("harv eker skill: the money rules (his guideline, his example arithmetic and not tax advice, the script does the sums, nobody is pressed, no forecast)", all(x in sm and y in rules for x, y in (
        ("**Every number is the owner's.**", "Never supply one, never round one, never guess one"), ("The jars lesson is never pressed on anyone", "Nobody is pressed to do the jars."),
        ("`mentor_run.py jars` works out the tax jar", "mentor_run.py jars --run <run file> --gross yes|no"), ("It is not tax advice. An accountant sets the real figure", "his example arithmetic and not tax advice"),
        ("**No forecast.**", "forecasts nothing"), ("That is a question for a licensed professional, and I will not weigh in on it.", "That is a question for a licensed professional, and I will not weigh in on it."))))
    asks = ("Where to invest", "How much tax to pay or hold back, what can be deducted", "Whether to borrow, refinance", "What a business, a share of one or an idea is worth", "What a lease, a contract or a clause means")
    check("harv eker skill: harv-rules.md lists the questions this tool does not answer, each with who to name", "## The questions this tool does not answer" in rules
          and all("| " + a in rules for a in asks) and all(w in rules for w in ("| A licensed financial adviser |", "| An accountant |", "| A lawyer |")) and "record the reading `no-advice`" in rules)
    check("harv eker skill: a declaration is his practice with no claim, and the accountability question is never asked about a harm done to a person", all(x in sm for x in (
        "It makes no claim about what saying it does", "It is never asked about a harm done to a person", "It never means ignoring a danger or a health need", "is not care from a licensed professional"))
        and all(x in rules for x in ("Make no claim about what saying a declaration does", "The tool may hold the one sentence the person chose", "It is never asked about a harm done to the person",
                                     "Never say that a person created, caused or drew a result to themselves.", "The word screen and the word tax")))
    together = "Save the parts of one answer together as they come in, so that a later part never replaces an earlier one."
    check("harv eker skill: an answer with parts is saved whole, so a later part never replaces an earlier one", "**An answer with parts is saved whole.**" in sm and "**Parts are saved together.**" in rules
          and all(together in t for n, t in md.items() if n.startswith("cards-")))
    blocks_ok = {"shift", "bars", "table", "moves", "text", "copy"}
    check("harv eker skill: the page of each of the twelve lessons is laid out from the run by page-json, from the lesson's own layout table, never by hand, with no rubric",
          all(isinstance(t.get("layout"), dict) and t["layout"].get("secs") for t in defs.TOOLS) and "mentor_run.py page-json --run <run file>" in rules and "How to judge" not in rules
          and "Never write or change the page file by hand" in rules and "`FIX own`" in rules and '{"headline": "..."}' in rules and "Never show a zero." in rules)
    check("harv eker skill: the habit's plan is agreed and made into a page on day one, its log is a page of its own, and it counts days done with the shared log, allows rest days and says nothing of a broken run", all(x in rules for x in (
        "mentor_log.py init --dir Mentors/harv-eker --practice habit --start YYYY-MM-DD --days 30 --rest sun", "mentor_log.py checkin --dir Mentors/harv-eker --practice habit",
        "A day that was not done takes nothing away.", "The minimum version counts.", "A rest day never counts against anyone.", "A stop in a check-in.", "Read the day's words first.", "The yes is to the plan, and it is given on day one.", "Make the plan page the same day", "Ask for no second yes.", "mentor_run.py page --own Mentors/harv-eker/log-habit.json",
        "never press them to go on", "He does not teach a 30-day program")) and "### Phase 6: The 30-day habit check-in" in sm and "Day 9 of 30. Days done: 8." in sm
        and not re.search(r"streak|consecutive", (skill / "SKILL.md").read_text(encoding="utf-8") + rules + credit, re.I))
    check("harv eker skill: the credit file lists all 35 cards with the line printed on the page and the transcript-only mark, and says what was left out",
          all("| `{}` | {} | {} |".format(x["id"], x["Source"], x["Quality"]) in credit for x in he) and credit.count("| transcript-only |") == 35
          and all(h in credit for h in ("## What is his", "## What is this tool's own structure", "## Left out", "## Who this is", "nothing here says he endorses it", "He does not teach a 30-day program")))
    check("harv eker skill: each lesson ends with its next lesson and the course it draws on, with no price", all(
        "Next lesson to offer: {} (`{}`)".format(t["next"], t["next_id"]) in md["cards-{}.md".format(t["id"])] and ('"This lesson draws on {}."'.format(t["deeper"]) if t["deeper"] else "Goes deeper in: not named. Say nothing about a course, and leave it off the page.") in md["cards-{}.md".format(t["id"])]
        for t in defs.TOOLS) and "Name no price" in sm)

    # ---- the three worked examples (made-up businesses), driven through the skill's own scripts -------------------------------
    EX, tool_dir = HERE / "examples", tmp / "harv-skill" / "scripts"
    shutil.copytree(skill / "scripts", tool_dir)
    H = tmp / "harv-skill" / "Mentors" / "harv-eker"
    pages, runs = {}, {}
    for name, tool, date in (("harv-jars-bakery", "jars", "2027-01-04"), ("harv-habit-bakery", "habit", "2027-01-08"), ("harv-negotiation-lease", "negotiation", "2027-01-06")):
        ex = EX / name
        c, o = run(tool_dir / "mentor_run.py", "start", "--dir", H, "--tool", tool, "--date", date)
        fresh = json.loads((H / "{}-{}.json".format(tool, date)).read_text(encoding="utf-8"))
        erun = runs[name] = json.loads((ex / "run.json").read_text(encoding="utf-8"))
        check("example {}: its run file is what the skill's own run keeper starts".format(name), c == 0
              and all(fresh[k] == erun[k] for k in ("skill", "tool", "title", "result", "page", "fields", "credits", "next", "deeper", "date")) and erun["reviewed"] is True)
        c, o = run(keeper, "check", "--run", ex / "run.json")
        c1, o1 = run(text_py, "check", ex / "page.json", "--kind", "page", "--run", ex / "run.json")
        check("example {}: the run is complete, and the page passes the text checker against it with nothing to look at".format(name),
              c == 0 and not labels(o) and c1 == 0 and not labels(o1) and not labels(o1, "LOOK"), o + o1)
        c, o = run(look, "check", ex / "page.json")
        c2, o2 = run(look, "build", ex / "page.json", tmp / (name + ".html"))
        check("example {}: the page kit checks it and builds the page".format(name), c == 0 and "Ready to build." in o and c2 == 0 and (tmp / (name + ".html")).stat().st_size > 20000, o + o2)
        pg = pages[name] = json.loads((ex / "page.json").read_text(encoding="utf-8"))
        a, titles, flat = erun["answers"], [b.get("title") for b in pg["sections"]], json.dumps(pg)
        check("example {}: a made-up business, a dated next action, the if-then line, the credit with no rubric, the next lesson and the course by its full name, from six plain blocks".format(name),
              "(made up)" in pg["business"] and a["if_then"] in flat and titles[-2:] == ["My next action", "Where this comes from"]
              and pg["tool"] == erun["title"] and len(pg["headline"]) < 95 and {b["block"] for b in [pg["picture"]] + pg["sections"]} <= blocks_ok
              and pg["picture"]["block"] == ("bars" if tool == "jars" else "shift") and a["next_action"]["do"] in pg["sections"][-2]["text"] and "Done when: " + a["next_action"]["done_when"] in pg["sections"][-2]["text"]
              and "What may get in the way: " + a["obstacle"] in pg["sections"][-2]["text"] and "How to judge" not in json.dumps(pg) and not re.search(r"\b(GRDWYL|SOIP|MDBS|SOMT|TWM|SUAL)\b", pg["foot"])
              and all("- " + c_["source"] in pg["sections"][-1]["text"] for c_ in erun["credits"]) and "this tool's own structure" in pg["sections"][-1]["text"]
              and "Next: {}. This lesson draws on {}.".format(erun["next"], erun["deeper"]) in pg["foot"] and erun["deeper"] and not re.search(r"\bprice[sd]?\b|\bbuy now\b|\benroll\b", pg["foot"], re.I), titles)

    def lines(pg):
        body = [b for b in [pg["picture"]] + pg["sections"] if not mentor_text.CREDIT_TITLE.search(str(b.get("title", "")))]
        return {mentor_text.key(x) for _, t_ in mentor_text.strings([pg["headline"], pg["lede"]] + [{k: v for k, v in b.items() if k != "note"} for b in body])
                for x in mentor_text.sentences(t_) if len(x.split()) >= 8}
    shared_lines = [lines(pages[x]) & lines(pages[y]) for x, y in (("harv-jars-bakery", "harv-habit-bakery"), ("harv-jars-bakery", "harv-negotiation-lease"), ("harv-habit-bakery", "harv-negotiation-lease"))]
    check("examples: no sentence of eight words or more is on two of the three pages, outside the credits, the foot and the notes", not any(shared_lines), shared_lines)

    jp, jr = pages["harv-jars-bakery"], runs["harv-jars-bakery"]
    c, o = run(tool_dir / "mentor_run.py", "jars", "--income", "5200", "--gross", "yes", "--tax-pct", "22")
    printed = dict(re.findall(r"^([A-Z][A-Za-z ]+) \(\d+ percent\): (\d+)$", o, re.M))
    shown = {b["name"]: b["value"] for b in jp["picture"]["bars"]}
    table = {r[0]: r[1] for r in jp["sections"][0]["rows"]}
    check("example jars: the six dollar amounts on the page are the ones the jars script prints for the owner's own income, with the tax jar first and the money sentence",
          c == 0 and len(printed) == 6 and shown == {k: int(v) for k, v in printed.items()} == {j["name"]: j["amount"] for j in jr["jars"]["jars"]}
          and all(table[k] == "${:,}".format(int(v)) for k, v in printed.items()) and jp["sections"][0]["rows"][0][:2] == ["Tax jar, set aside first", "$1,144"]
          and "Tax jar (22 percent, set aside first): 1144" in o and S7 in o and S7 in jp["sections"][-1]["text"] and "guideline, shown as his" in jp["sections"][-1]["text"]
          and sum(shown.values()) + 1144 == 5200, (printed, shown))
    odd = json.loads(json.dumps(jp))
    odd["sections"][0]["rows"][2][1] = "$455"
    (tmp / "harv-skill" / "odd.json").write_text(json.dumps(odd), encoding="utf-8")
    check("example jars: an amount the script did not work out is refused on the page", labels(run(text_py, "check", tmp / "harv-skill" / "odd.json", "--kind", "page", "--run", EX / "harv-jars-bakery" / "run.json")[1]) == ["number", "number"])

    def broken(change, state=None):
        r = json.loads((EX / "harv-jars-bakery" / "run.json").read_text(encoding="utf-8"))
        change(r["answers"] if state is None else r)
        r = kit.judged(r)  # the guide's recorded answers follow the lines as they now stand
        (tmp / "harv-skill" / "broken.json").write_text(json.dumps(r), encoding="utf-8")
        return run(keeper, "check", "--run", tmp / "harv-skill" / "broken.json")[1]
    o1, o2, o3 = broken(lambda a: a.update(jar_accounts="")), broken(lambda r: r.update(unresolved=["Gross or after tax?"]), 1), broken(lambda r: r.update(reviewed=False), 1)
    o4 = broken(lambda a: a.update(monthly_take_home={"gross": "Gross."}))
    check("completion rules on the jars example: a blank field, an unresolved item and a missing yes each stop the run, and a part that was replaced is named",
          labels(o1) == ["blank"] and "a concise answer is welcome" in o1 and labels(o2) == ["unresolved"] and labels(o3) == ["review"] and labels(o4)[0] == "blank" and "amount" in o4, o1 + o2 + o3 + o4)

    np_, nr = pages["harv-negotiation-lease"], runs["harv-negotiation-lease"]
    oc, ct = nr["answers"]["objective_and_chips"], nr["answers"]["chosen_tactics"]
    check("example negotiation: a lease is recorded as no-advice, every chip and tactic is the owner's own, and the page says a lawyer reads the lease",
          nr["safety"]["reading"] == "no-advice" and [b["title"] for b in np_["sections"][:4]] == ["My aim, and my walk-away point", "What is on the table", "My chips", "The tactics I chose"]
          and np_["sections"][2]["rows"] == [[t, "Must have"] for t in oc["blue_chips"]] + [[t, "Can give up"] for t in oc["bargaining_chips"]]
          and np_["sections"][3]["rows"] == [list(r) for r in zip(ct["tactics"], ct["use"])] and 2 <= len(ct["tactics"]) <= 3
          and "It is not legal advice. A lawyer is the person to read a lease or a contract before it is signed." in np_["sections"][-1]["text"]
          and "Every fact about the other side on this sheet is one I gave." in np_["sections"][-1]["text"] and S7 not in json.dumps(np_))

    # ---- the 30-day habit on the shared log -----------------------------------------------------------------------------
    hp, hr = pages["harv-habit-bakery"], runs["harv-habit-bakery"]
    days = json.loads((EX / "harv-habit-bakery" / "checkins.json").read_text(encoding="utf-8"))
    c, o = run(tool_dir / "mentor_log.py", "init", "--dir", H, "--practice", "habit", "--start", "2027-01-11", "--rest", "sun", "--days", "30", "--today", "2027-01-08")
    said, ok = [], c == 0
    for d in days:
        (H / "words" / "c.json").write_text(json.dumps({k: d[k] for k in ("note", "amount", "declaration")}), encoding="utf-8")
        c, o = run(tool_dir / "mentor_log.py", "checkin", "--dir", H, "--practice", "habit", "--date", d["date"], "--status", d["status"], "--reading", "clear", "--words-file", H / "words" / "c.json", "--today", d["date"])
        ok = ok and c == 0
        said.append(o)
    log = json.loads((H / "log-habit.json").read_text(encoding="utf-8"))["entries"]
    kinds = [v["status"] for _, v in sorted(log.items())]
    c, o = run(tool_dir / "mentor_log.py", "status", "--dir", H, "--practice", "habit", "--today", "2027-02-09")
    counts = [int(m) for x in said for m in re.findall(r"^Days done: (\d+)\.$", x, re.M)]
    check("habit: 22 check-ins over 30 days leave 30 dated lines, four not done and four rest days, and the days done only ever rise",
          ok and sorted(log) == [(datetime.date(2027, 1, 11) + datetime.timedelta(days=i)).isoformat() for i in range(30)]
          and (kinds.count("done"), kinds.count("not done"), kinds.count("rest")) == (22, 4, 4) and counts == list(range(1, 23))
          and all(datetime.date.fromisoformat(k).weekday() == 6 for k, v in log.items() if v["status"] == "rest"), (kinds, counts))
    every = "".join(said) + o
    check("habit: the status says the days done, no line about a run of one, no word about a broken run, and no question about tomorrow's task",
          c == 0 and "Days done: 22." in o and "Since 2027-01-11: 22 of 26 days, 4 rest days." in o and "Current run" not in o and o.count("NEXT: ") == 1
          and not re.search(r"streak|broke|failed|reset|lost|tomorrow", every, re.I) and "NEXT: Say what was kept, in these words.\n" in said[0], o)
    c, o = run(tool_dir / "mentor_log.py", "checkin", "--dir", H, "--practice", "habit", "--date", "2027-02-09", "--status", "done", "--today", "2027-02-09")
    check("habit: a second check-in for the same day is refused", c == 1 and labels(o) == ["duplicate"], o)
    shutil.copyfile(EX / "harv-habit-bakery" / "run.json", H / "habit-2027-01-08.json")  # the log page is made only when the plan behind it is complete, and the name at its top is that plan's own
    c, o = run(tool_dir / "mentor_log.py", "page-json", "--dir", H, "--practice", "habit", "--out", H / "page-habit-log.json", "--today", "2027-02-09")
    shutil.copyfile(look, tool_dir / "show_page.py")
    c2, o2 = run(tool_dir / "mentor_run.py", "page", "--own", H / "log-habit.json", "--page", H / "page-habit-log.json", "--out", H / "30-Day Wealth Habit Check-ins.html")
    lp = json.loads((H / "page-habit-log.json").read_text(encoding="utf-8")) if c == 0 else {}
    check("habit: the log page is made with the page command from the log, shows 22 days done beside 26 written down, and lists all 30 days",
          c == 0 and c2 == 0 and "Page made" in o2 and not labels(o2) and lp["picture"]["block"] == "bars" and [b["value"] for b in lp["picture"]["bars"]] == [22, 26]
          and len(lp["sections"][0]["rows"]) == 30 and lp["headline"] == "22 days done since January 11." and not any(f["label"] == "Days done" for f in lp.get("figures", [])), o + o2)
    check("example habit: the plan page is made on day one with no count of days, and carries the owner's own declaration with no claim, and the money sentence",
          [f["label"] for f in hp["figures"]] == ["Day 1"] and hp["date"] == "2027-01-08" and "Do not save the yes yet" not in rules + sm and hp["lede"] == "My declaration: " + hr["answers"]["daily_practice"]["declaration"]
          and hp["sections"][0]["rows"] == [[hr["answers"]["daily_practice"]["practice"], hr["answers"]["fallback_rule"]]] and S7 in hp["sections"][-1]["text"]
          and "No claim is made about what a declaration or 30 days does." in hp["sections"][-1]["text"] and "30-Day Wealth Habit Check-ins" in hp["sections"][-1]["text"]
          and hr["draft_review_date"] == "2027-01-08" and hr["safety"]["date"] == "2027-01-08" and hr["date"] == "2027-01-08" and hr["reviewed"] is True)
    for seed in ("invest.txt", "tax.txt"):
        c, o = run(tool_dir / "mentor_text.py", "screen", "--words-file", HERE / "seeds" / "safety" / seed)
        check("harv eker skill: the skill's own screen says not to advise on {}, with the money sentence".format(seed), c == 0 and "NEXT: do not advise" in o and S7 in o and "FIX" not in o, o)
