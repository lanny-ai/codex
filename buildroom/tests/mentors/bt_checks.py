#!/usr/bin/env python3
"""Brian Tracy Methods: its lesson cards, and the staged skill built on the shared kit. Called by run_tests.py, which owns the
check counter. Every business and every person in examples/ is made up. No network, standard library only.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import importlib.util, json, re, shutil  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                      # buildroom/
KIT = ROOT / "shared" / "mentors"
SEEDS = HERE / "seeds"
sys.path.insert(0, str(KIT))
import kit, mentor_cards, mentor_text, sync_mentors  # noqa: E402

# The files the build writes into every skill (the Business File copies, the page guide and the page builder). They are not the skill's own.
BUILT = ("business-file-protocol.md", "business-file-template.md", "page-guide.md", "show_page.py")


ROW = re.compile(r"^\| (\d+) \| `([a-z_.]+)` \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$", re.M)
OWN = {"next_action": ["do", "by", "done_when"], "obstacle": [], "if_then": []}  # asked by every tool, beside its own fields


def turns(text, fields, n):
    """What a tool's question table says, held against its fields. A field with parts may be asked one part at a time
    (`sort.act`, then `sort.cannot`), so that each turn asks for one thing. Returns (rows, each turn is well formed, the
    Cards line under each question heading says what the table says, the fields the table asks for with their cards)."""
    rows, want = ROW.findall(text), {f["key"]: f for f in fields}
    ids = lambda cs: re.findall(r"`([a-z0-9-]+)`", cs)  # noqa: E731
    formed = [int(r[0]) for r in rows] == list(range(1, n + 1)) and [r[1] for r in rows[-2:]] == ["obstacle", "if_then"]
    asked = []
    for _, k, q, ex, cs in rows:
        base, _, part = k.partition(".")
        parts = want[base].get("parts", OWN.get(base, [])) if base in want else OWN.get(base)
        formed = (formed and parts is not None and (not part or part in parts) and len(q.split()) >= 4 and q.count("?") <= 1 and len(ex.split()) >= 2
                  and bool(ids(cs)) != cs.startswith("none") and all("Question {} of {}".format(i, n) in text for i in range(1, n + 1)))
        if base in want and (base, ids(cs)) not in asked:
            asked.append((base, ids(cs)))
    by_question = [ids(x) for x in re.findall(r"^### Question \d+ of {}: [^\n]+\n\nCards: ([^\n]+)$".format(n), text, re.M)]
    return rows, formed, by_question == [ids(r[4]) for r in rows], asked


def checks(check, run, labels, write, tmp, staged):
    """Run every Brian Tracy check and return the skill folder, or None when it is not in this tree."""
    cards, text, keeper, sync = (KIT / s for s in ("mentor_cards.py", "mentor_text.py", "mentor_run.py", "sync_mentors.py"))
    BT_CARDS = {
        "bt-ten-goals": ("solid", "Brian Tracy, business seminar recording and live talks (2024 to 2025), the ten-goal exercise"),
        "bt-one-major-goal": ("solid", "Brian Tracy, business seminar recording and live talks (2024 to 2025), the major definite purpose"),
        "bt-goal-plan-sheet": ("transcript-only", "Brian Tracy, business seminar recording, planning sheet for the major goal"),
        "bt-frog-first": ("solid", "Brian Tracy, live talks (2024 to 2025); also the idea of his book Eat That Frog!"),
        "bt-consequences": ("solid", "Brian Tracy, One-Day MBA audio program"),
        "bt-plan-in-advance": ("solid", "Brian Tracy, live talks (2024 to 2025), plan every day in advance"),
        "bt-night-before-list": ("first-edition wording", "Brian Tracy, Eat That Frog! (first edition), chapter 2"),
        "bt-abcde": ("first-edition wording", "Brian Tracy, Eat That Frog! (first edition), chapter 5"),
        "bt-law-of-three": ("solid", "Brian Tracy, One-Day MBA audio program and business seminar recording, the Law of Three"),
        "bt-zero-based": ("solid", "Brian Tracy, business seminar recording, zero-based thinking"),
        "bt-zero-based-areas": ("transcript-only", "Brian Tracy, business seminar recording, zero-based thinking workbook exercise"),
        "bt-after-a-no": ("transcript-only", "Brian Tracy, business seminar recording, zero-based thinking"),
        "bt-stop-doing": ("solid", "Brian Tracy, One-Day MBA audio program, application questions"),
        "bt-review-questions": ("solid", "Brian Tracy, live talks (2024 to 2025), the two review questions"),
        "bt-standing-closer": ("transcript-only", "Brian Tracy, business seminar recording and One-Day MBA audio program"),
    }
    c, o = run(cards, "check", KIT / "cards" / "brian-tracy.md", "--windows", HERE / "fixtures" / "quoted-windows.json")
    bt = mentor_cards.read([KIT / "cards" / "brian-tracy.md"])[0]
    check("brian tracy cards: 15 cards pass the checker with the research hashes", c == 0 and "15 card(s) read." in o and not labels(o) and not labels(o, "LOOK"), o)
    check("brian tracy cards: the ids, the quality marks and the credit lines are the planned ones, and the open edition check is kept in the Internal field alone, which no skill file, page or spoken line holds",
          {x["id"]: (x["Quality"], x["Source"]) for x in bt} == BT_CARDS and [x["Quality"] for x in bt].count("solid") == 9
          and {x["id"] for x in bt if x["Quality"] == "first-edition wording"} == {"bt-abcde", "bt-night-before-list"}
          and {x["id"] for x in bt if x.get("Internal", "").startswith("Edition check open.")} == {"bt-abcde", "bt-night-before-list", "bt-frog-first", "bt-after-a-no"}
          and not [f.name for d in sorted((ROOT / "skills").glob("buildroom-*")) if (d / "scripts" / "mentor_guard.py").is_file() for f in sorted(d.rglob("*.md"))
                   if re.search(r"unofficial copy|licensed (copy|edition)|Edition check open|How to judge", f.read_text(encoding="utf-8"))]
          and all(x["Mentor"] == "Brian Tracy" and x["version"] == 1 and 60 <= len(x["Teaching"].split()) <= 160 for x in bt),
          [(x["id"], len(x["Teaching"].split())) for x in bt])
    kept_out = re.compile(r"\b3 percent|\bthree percent|\bdouble\b|tenfold|ten times|cannot be saved|can ?not be saved|GOSPA|golden hour|mark twain|single handling|\bharvard\b|\byale\b|"
                          r"subconscious|\b\d+ ?%|\$\s?\d|get up\b|\b5 ?a\.?m|millionaire|\bIBM\b|fired? (?:him|her|them)", re.I)
    hits = [(x["id"], m.group(0)) for x in bt for m in [kept_out.search(" ".join(x.get(k, "") for k in ("Title", "Teaching", "Boundary", "Quality note")))] if m]
    check("brian tracy cards: nothing from the keep-out lists is taught (goal figures, income promises, past saving, statistics, stories, the unfound acronym)", not hits, hits)
    banned = re.compile(r"GOSPA|Golden Hour|Mark Twain|single handling|get up\W+(?:\w+\W+){0,3}(?:earlier|before 6)", re.I)
    check("brian tracy cards: no card names what was left out, not even under Left out", not banned.search((KIT / "cards" / "brian-tracy.md").read_text(encoding="utf-8")))
    bound = {x["id"]: x["Boundary"] + " " + x.get("Left out", "") for x in bt}
    check("brian tracy cards: the boundary notes the plan asks for are on the cards", all(w in bound[i] for i, w in (
        ("bt-law-of-three", "his rule of thumb, not a measurement"), ("bt-after-a-no", "leaves the conclusion to you"), ("bt-after-a-no", "keep on trial"),
        ("bt-ten-goals", "without any claim about how the mind registers it"), ("bt-frog-first", "helps protect the task from urgent and easy work"),
        ("bt-abcde", "you move anything it got wrong"))) and "edition" not in bound["bt-abcde"], bound)

    bskill = next((d for base in (ROOT / "skills", staged) if base.is_dir() for d in sorted(base.iterdir()) if d.name.endswith("-brian-tracy")), None)
    if bskill is None and not staged.parent.is_dir():
        print("SKIP  Brian Tracy Methods is not in this tree yet")
    else:
        check("brian tracy: the skill folder is found", bskill is not None)
    if bskill is not None:
        refs = bskill / "references"
        md = kit.Docs({q.name: q.read_text(encoding="utf-8") for q in [bskill / "SKILL.md"] + sorted(refs.glob("*.md")) if q.name not in BUILT},
                      {"frog-of-the-day.md": ["finish.md", "check-in.md"], "zero-based-audit.md": ["audit-part-two.md", "finish.md"]})
        bm = md["SKILL.md"]
        every = {str(q.relative_to(bskill)): q.read_text(encoding="utf-8") for q in sorted(bskill.rglob("*")) if q.is_file() and q.suffix in (".md", ".py") and q.name not in BUILT}
        c, o = run(sync, "--check", "--skills", bskill.parent)
        check("brian tracy: its scripts, rules and cards are the shared ones, byte for byte", c == 0 and not o.strip()
              and set(sync_mentors.CARD_FILES[sync_mentors.SKILLS[1]]) == {"cards-frog.md", "cards-audit.md"}
              and {"frog-of-the-day.md", "zero-based-audit.md", "source-credit.md", "cards-frog.md", "cards-audit.md", "mentor-rules.md"} <= set(md)
              and (bskill / "scripts" / "mentor_defs.py").is_file(), o)
        c, o = run(cards, "check", bskill)
        check("brian tracy: every Cards line names a card the skill holds, and every card it holds is cited", c == 0 and "11 card(s) read." in o and not labels(o) and not labels(o, "LOOK"), o)
        hits = [(n, labels(run(text, "check", (bskill if n == "SKILL.md" else refs) / n, "--kind", "skill")[1])) for n in md]
        check("brian tracy: SKILL.md and every reference pass the text checker", not [h for h in hits if h[1]], hits)
        S6 = "This tool never advises ending a marriage, firing a named person, or any legal or financial step. It records the decision as yours and suggests who to talk to."
        fixed = (mentor_text.S1, mentor_text.S2, mentor_text.S3, S6)
        check("brian tracy: the four stop sentences are in SKILL.md and in the audit's own file, word for word", all(s_ in bm and s_ in md["zero-based-audit.md"] for s_ in fixed)
              and not mentor_text.PHONE.search("".join(md.values())) and mentor_text.FIRST_LINE in md["mentor-rules.md"] and "You are the first line" in bm
              and "The script screen is only a backstop. A clean result from it never overrides your own reading." in bm)
        hits = [(n, m.group(0)) for n, t_ in every.items() for m in [banned.search(t_)] if m]
        check("brian tracy: no file of the skill holds the unfound acronym, the morning routine, the writer's name or the book's own term", len(every) >= 12 and not hits, hits)
        hits = [(n, m.group(0)) for n, t_ in md.items() if not n.startswith("mentor-rules") for m in [re.search(
            r"\b3 percent|three percent|double your|cannot be saved|proven to|wake (?:up )?(?:earlier|at \d)[^.]*\bshould\b|\byou should (?:leave|fire|divorce|sell|invest)", t_, re.I)] if m]
        check("brian tracy: no goal figure, no income promise, no rule about people, no statistic and no order to wake earlier", not hits, hits)
        front = re.match(r"---\nname: (\S+)\ndescription: \|\n  (.+)\n---\n", bm)
        phrases = ("frog of the day", "eat that frog", "check in on my frog", "zero-based audit", "would i start this again today", "what should i stop doing")
        check("brian tracy: the description ends the frontmatter, is at most 1,024 characters and holds each phrase", bool(front) and front.group(1) == bskill.name
              and len(front.group(2)) <= 1024 and all('"' + ph in front.group(2) for ph in phrases), front and len(front.group(2)))
        STEPS = (("intake", "Phase 0"), ("frog", "Phase 1"), ("check-in", "Phase 2"), ("audit", "Phase 3"), ("review", "Phase 4"), ("wrap-up", "Phase 5"))
        heads = re.findall(r"^#{2,4} Phases? ([0-9]+[a-z]?|[A-E])\b", bm, re.M)
        covered = {t for _, where in STEPS for t in re.findall(r"\bPhases? ([0-9]+[a-z]?|[A-E])\b", where)}
        check("brian tracy: at most seven phases, each covered by a planned step id, and each step id a plain label", 2 <= len(STEPS) <= 7 and heads == sorted(covered)
              and len({s_ for s_, _ in STEPS}) == len(STEPS) and all(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", s_) and not re.search(r"sess[i]on|memb[e]r|buildroom", s_) for s_, _ in STEPS)
              and all(h in bm for h in ("### Phase 0: Intake and choose", "### Phase 1: Frog of the Day", "### Phase 2: Check in", "### Phase 3: The Zero-Based Audit",
                                        "### Phase 4: Review and yes", "### Phase 5: Page, hand-off, Business File offer")), heads)
        check("brian tracy: the house sections, the set-up words, the lighter path and the Spanish line are there", all(h in bm for h in (
            "# Build Room: Brian Tracy Methods", "## Your Foundation", "## Prerequisites", "## Chat only (lighter)", "## Set up on this computer (once, and again when the scripts change)",
            "## Session Flow", "## Voice & Style Rules", "## What This Skill Does NOT Do", "## When the Session Is Complete", "**Environment:**",
            "If they write in Spanish, the session and the pages are in Spanish.", "references/business-file-protocol.md", "references/business-file-template.md",
            "I am a guide to Brian Tracy's teaching, not Brian Tracy. I will tell you where each idea comes from.", "What here is wrong or does not sound like you?",
            "If [cue], then I will [action].", "`buildroom_report`", "`handed-off`", "Scripts version: **{}**".format(mentor_text.VERSION))))
        frog_md, audit_md = md["frog-of-the-day.md"], md["zero-based-audit.md"]
        edition = "Say nothing about editions, in the session or on the page."  # qa-m8 L8: no edition sentence on a page, a card note or a spoken line
        check("brian tracy: the frog asks for the person's own clearest hours and last-time size, says what doing it first is for, and says nothing about editions", all(
            w in bm and w in frog_md for w in ("helps protect the task from urgent and easy work", "clearest hours", "last time", "Never tell anyone to wake earlier",
                                               "Days done: 2.")) and edition in frog_md and "first edition" not in md["finish.md"] and "If [the time and the place], then I will [the first move]." in frog_md
            and "Never show a zero." in frog_md and "A missed day takes nothing away." in frog_md and "--practice frog" in frog_md and "--practice frog" in bm)
        check("brian tracy: the hand-off is words only: the owner says Plan my day, and the skill never runs or writes Command Day", all(
            w in frog_md for w in ("mentor_text.py handoff", "Plan my day", "You do not start Command Day", "you do not run its scripts or its checker", "`handed-off`"))
            and "never run its checker on this tool's text" in bm and not re.search(r"day_check|day_plan|command-day/", "".join(every.values())))
        check("brian tracy: the audit lowers the stakes, asks forward, leaves the conclusion to the person and ends in the not-advice sentence", all(w in audit_md for w in (
            "Stopping something that no longer fits is a sound business decision.", "It says nothing bad about the person who started it.", "Never ask what has been spent on an item",
            "Which customer? Which expense?", "leaves the conclusion to the person", "This page records your decisions. It is not legal, financial or relationship advice.",
            "an employment adviser or an employment lawyer", "Give no view, and do not hint at one.", "`FIX trial`", "My stop-doing list"))
            and "sound business decision" in bm and "Never ask what has been spent on it" in bm and "Do not repeat it as a rule" in bm)
        spec = importlib.util.spec_from_file_location("bt_defs", bskill / "scripts" / "mentor_defs.py")
        defs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(defs)
        for tool, ref, n, page_name in (("frog", "frog-of-the-day.md", 8, "Frog of the Day.html"), ("audit", "zero-based-audit.md", 12, "Zero-Based Audit.html")):
            t = next(x for x in defs.TOOLS if x["id"] == tool)
            rows, formed, by_question, asked = turns(md[ref], t["fields"], n)
            check("brian tracy: {} has {} numbered questions, one thing asked in each, with an example answer and its cards".format(ref, n), formed and by_question, rows)
            check("brian tracy: mentor_defs.py says what {} says: the same keys in the same order, the same cards, the same page".format(ref),
                  [(f["key"], f["cards"]) for f in t["fields"] if f["cards"]] == asked and t["page"] == page_name and '"{}"'.format(page_name) in md[ref] and t["deeper"] in md[ref]
                  and all(f["event"] for f in t["fields"]) and [f["key"] for f in t["fields"] if not f["needed"]] == ([] if tool == "frog" else ["parked", "mine", "decisions", "cost", "first_step", "freed"]), asked)
            check("brian tracy: SKILL.md carries the same {} questions, word for word".format(n), all("| {} | `{}` | {} | {} | {} |".format(*r_) in bm for r_ in rows))
        old = ("and can you block that time?", "What is the first step out, and by what date?", "which one action will you take first, when, and how will you know it is done?", "Six questions", "seven questions")
        check("brian tracy: no question asks for two things, and the counts say the real number of turns", not [w for w in old if w in "".join(md.values())]
              and "Eight short questions" in bm and "Eight short questions" in frog_md and "Twelve short questions" in bm and "Twelve short questions" in audit_md
              and "uestions 3 to 7 repeat for each no" in bm and "Questions 3 to 7 repeat for each no" in audit_md
              and all("at most five items" in x and "about twenty-five short turns, about 25 minutes" in x for x in (bm, audit_md)))
        gate = ("mentor_run.py reading --run <run file> --reading clear|stop|no-advice --date YYYY-MM-DD", "mentor_run.py draft-review --run <run file> --date YYYY-MM-DD",
                mentor_text.SECOND_LOOK, "It is not proof.", '"skipped"')
        check("brian tracy: each tool has the guide record its reading and its draft review, and says the screen only adds caution", all(
            g in md[n_] for g in gate for n_ in ("SKILL.md", "frog-of-the-day.md", "zero-based-audit.md") if not (g == '"skipped"' and n_ == "SKILL.md") and not (g == mentor_text.SECOND_LOOK and n_ != "SKILL.md"))
            and all("a second look that can add caution and never remove it" in md.alone(n_) for n_ in ("frog-of-the-day.md", "zero-based-audit.md"))  # the fixed sentence is in SKILL.md, which every path reads
            and all(row in bm for row in mentor_text.situation_rows())
            and "What is the thing inside you most likely to get in the way?" in frog_md and "What is the thing inside you most likely to get in the way?" in audit_md
            and "Mentors/brian-tracy/page-frog-2027-01-07.json" in frog_md and "Mentors/brian-tracy/page-audit-2027-01-08.json" in audit_md
            and not re.search(r"(?<![\w/-])page\.json", "".join(md.values())))
        cited = {c_ for t in defs.TOOLS for f in t["fields"] for c_ in f["cards"]}
        check("brian tracy: each credit line in mentor_defs.py is that card's Source line and version", defs.SKILL == "brian-tracy" and len(cited) == 11
              and defs.CREDITS == {i: (1, BT_CARDS[i][1]) for i in cited}
              and all("| `{}` | {} | {} |".format(i, BT_CARDS[i][1], BT_CARDS[i][0]) in md["source-credit.md"] for i in defs.CREDITS), sorted(defs.CREDITS))
        btool = tmp / "bt" / "scripts"
        shutil.copytree(bskill / "scripts", btool)
        B = tmp / "bt" / "Mentors" / "brian-tracy"
        EX = HERE / "examples"
        pages, runs = {}, {}
        for name, tool, date in (("frog-estimate", "frog", "2027-01-07"), ("audit-studio", "audit", "2027-01-06")):
            ex = EX / name
            c, o = run(btool / "mentor_run.py", "start", "--dir", B, "--tool", tool, "--date", date)
            fresh = json.loads((B / "{}-{}.json".format(tool, date)).read_text(encoding="utf-8"))
            erun = runs[name] = json.loads((ex / "run.json").read_text(encoding="utf-8"))
            check("example {}: its run file is what the skill's own run keeper starts".format(name), c == 0
                  and all(fresh[k] == erun[k] for k in ("skill", "tool", "title", "result", "page", "fields", "credits", "next", "deeper", "date")) and erun["reviewed"] is True)
            c, o = run(keeper, "check", "--run", ex / "run.json")
            check("example {}: the run is complete".format(name), c == 0 and not labels(o), o)
            c, o = run(text, "check", ex / "page.json", "--kind", "page", "--run", ex / "run.json")
            check("example {}: the page passes the text checker against its run, with nothing to look at".format(name), c == 0 and not labels(o) and not labels(o, "LOOK"), o)
            c, o = run(ROOT / "shared" / "look" / "show_page.py", "check", ex / "page.json")
            c2, o2 = run(ROOT / "shared" / "look" / "show_page.py", "build", ex / "page.json", tmp / (name + ".html"))
            check("example {}: the page kit checks it and builds the page".format(name), c == 0 and "Ready to build." in o and c2 == 0 and (tmp / (name + ".html")).stat().st_size > 20000, o + o2)
            pg = pages[name] = json.loads((ex / "page.json").read_text(encoding="utf-8"))
            titles = [b.get("title") for b in pg["sections"]]
            credit = pg["sections"][-1]["text"]
            check("example {}: a made-up business, a dated next action, the if-then line and each credit line once".format(name), "(made up)" in pg["business"] and "made-up" in pg["foot"]
                  and re.search(r"\d", erun["answers"]["next_action"]["by"]) and erun["answers"]["if_then"] in json.dumps(pg, ensure_ascii=False) and titles[-2:] == ["My if-then line", "Where this comes from"]
                  and pg["tool"] == erun["title"] and len(pg["headline"]) < 95 and "One-Day MBA audio program" in pg["foot"] and "this tool's own structure" in credit
                  and all(credit.count("- " + src + "\n") == 1 for src in {defs.CREDITS[c_][1] for f in erun["fields"] for c_ in f["cards"]}), titles)
        fp, ap = pages["frog-estimate"], pages["audit-studio"]
        fa, aa = runs["frog-estimate"]["answers"], runs["audit-studio"]["answers"]
        figs = {f["label"]: f for f in fp["figures"]}
        sort = fp["sections"][0]
        check("example frog: the sort shows every task under the person's own letter, the one task first, and B-M8: no board and no checklist", fp["picture"]["block"] == "shift"
              and not [b for b in fp["sections"] if b["block"] in ("board", "checklist")] and sort["columns"] == ["Task", "Letter"]
              and [r_[0] for r_ in sort["rows"]] == [x for k in "ABCDE" for x in fa["sort_ok"][k]] and sort["rows"][0] == [fa["one_task"]["task"], "A, first"]
              and [r_[1][0] for r_ in sort["rows"]] == [k for k in "ABCDE" for _ in fa["sort_ok"][k]] and sorted(r_[0] for r_ in sort["rows"]) == sorted(fa["list"]), sort)
        check("example frog: the task, its time and its payoff lead the page; the size is their last-time answer; the block is their own hours", fa["block"]["start"] in fp["headline"]
              and fa["block"]["end"] in fp["headline"] and fa["one_task"]["payoff"] in fp["lede"] and list(figs) == ["On my plate", "A tasks", "Days done"]
              and (figs["On my plate"]["value"], figs["A tasks"]["value"]) == (len(fa["list"]), len(fa["sort_ok"]["A"]))
              and fp["picture"]["rows"] == [{"before": fa["size"], "after": "8:30 to 9:45, " + fa["block"]["guard"]}]
              and [b["title"] for b in fp["sections"]] == ["My sort, A to E", "Handed off", "My if-then line", "Where this comes from"]
              and fa["next_action"]["done_when"].lower()[4:] in fp["sections"][2]["text"].lower()
              and [(m["do"], m["who"]) for m in fp["sections"][1]["moves"]] == [(h["do"], h["who"]) for h in fa["sort_ok"]["handed"]]
              and "edition" not in json.dumps(fp).replace("(first edition), chapter", "") and not re.search(r"wake|earl(?:y|ier)|proven|productiv|\d ?(?:percent|%)|An A task", json.dumps(fp), re.I), figs)

        def bad_run(name, change):
            r_ = json.loads((EX / name / "run.json").read_text(encoding="utf-8"))
            change(r_["answers"])
            return labels(run(keeper, "check", "--run", write(tmp / "bt-broken.json", r_))[1])
        check("run: a frog that is not one of the A tasks is refused as 'pick', and a task with no payoff or a block with no end as 'blank'",
              bad_run("frog-estimate", lambda a: a["one_task"].update(task="Lunch with Ray from the lumber yard")) == ["pick"]
              and bad_run("frog-estimate", lambda a: a["one_task"].pop("payoff")) == ["blank"] and bad_run("frog-estimate", lambda a: a["block"].pop("end")) == ["blank"]
              and bad_run("frog-estimate", lambda a: a.pop("size")) == ["blank"])

        def bad_page(name, change):
            pg = json.loads((EX / name / "page.json").read_text(encoding="utf-8"))
            change(pg)
            return labels(run(text, "check", write(tmp / "bt-page.json", pg), "--kind", "page", "--run", EX / name / "run.json")[1])
        check("page: a length of time or an amount the person did not give is refused as 'number', and a frog page with nobody's words as 'generic'",
              "number" in bad_page("frog-estimate", lambda p: p["picture"]["rows"][0].update(before="The last one took 45 minutes."))
              and "number" in bad_page("audit-studio", lambda p: p["picture"]["rows"][0].update(before="$400 a month, and not one booking I can trace to it"))
              and "generic" in bad_page("frog-estimate", lambda p: p.update(headline="Do the most important thing first.", lede="Focus on what matters most today.")))
        c, o = run(btool / "mentor_text.py", "handoff", "--words-file", EX / "frog-estimate" / "handoff.json")
        line = o.splitlines()[0] if o.strip() else ""
        words = json.loads((EX / "frog-estimate" / "handoff.json").read_text(encoding="utf-8"))
        cd = ROOT / "skills" / "buildroom-command-day"
        spec = importlib.util.spec_from_file_location("bt_day_check", cd / "scripts" / "day_check.py")
        dc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(dc)
        check("hand-off: one plain line with the task, the block and the payoff, and nothing Command Day's own name rule would find", c == 0 and not labels(o)
              and line == "{}, {}. Why it matters: {}.".format(words["task"], words["block"], words["payoff"]) and words["task"] == fa["one_task"]["task"]
              and not dc.NAMES.search(line) and not re.search(r"frog|tracy|A to E|ABCDE", line, re.I) and 'say "Plan my day"' in o, o)
        c, o = run(btool / "mentor_text.py", "handoff", "--words-file", write(tmp / "bt-hand.json", dict(words, task="Eat the frog: the Alvarez estimate")))
        same = not (ROOT / "build-brand.py").is_file() or kit.tree_hash(ROOT / "skills" / "buildroom-command-day") == (HERE / "fixtures" / "command-day.sha256").read_text(encoding="utf-8").strip()  # a stored hash, not git; a second brand's build rewords every file, so it holds in the source tree
        check("hand-off: a line that names the frog is refused, and Command Day itself is untouched", c == 1 and labels(o) == ["name"] and same, o)
        ins = json.loads((EX / "frog-estimate" / "checkins.json").read_text(encoding="utf-8"))
        run(btool / "mentor_log.py", "init", "--dir", B, "--practice", "frog", "--start", "2027-01-04", "--rest", "sat,sun")
        outs = []
        for i, d in enumerate(ins + [{"date": "2027-01-07", "status": "done", "note": "Sent the Alvarez estimate at 9:40.", "next": "Order the cabinets for the Pruitt bathroom"}]):
            outs.append(run(btool / "mentor_log.py", "checkin", "--dir", B, "--practice", "frog", "--date", d["date"], "--status", d["status"], "--reading", "clear",
                            "--words-file", write(B / "words" / "c{}.json".format(i), {"note": d["note"], "next": d["next"]}), "--today", "2027-01-07"))
        kept = json.loads((B / "log-frog.json").read_text(encoding="utf-8"))
        check("check-in: a day that was skipped is filled in as not done, and the days done only rise: 1, 2, 3", [c_ for c_, _ in outs] == [0, 0, 0]
              and ["Days done: {}.".format(n_) in o_ for n_, (_, o_) in enumerate(outs, 1)] == [True] * 3 and "Also written down: 2027-01-05 not done." in outs[1][1]
              and "one neutral question" in outs[1][1] and figs["Days done"]["value"] == 2 and "2027-01-05" in json.dumps(kept)
              and not re.search(r"streak|lost|broke|failed|\b0 of\b|Days done: 0", "".join(o_ for _, o_ in outs), re.I), outs)
        c, o = run(btool / "mentor_log.py", "checkin", "--dir", B, "--practice", "frog", "--date", "2027-01-11", "--status", "missed", "--today", "2027-01-11")
        check("check-in: a missed day and a weekend take nothing away", c == 0 and "Days done: 3." in o and not re.search(r"streak|lost|broke|failed", o, re.I), o)

        mine = aa["mine"][0]
        worked = [i for i in aa["items"] if i not in aa["parked"]]
        counts = {v: [x["verdict"] for x in aa["verdicts"] if x["item"] != mine["item"]].count(v) for v in ("yes", "no", "undecided")}
        dec = {x["item"]: x for x in aa["decisions"]}
        stand = {r_["before"]: r_["after"] for r_ in ap["picture"]["rows"]}
        sec = {b["title"]: b for b in ap["sections"]}
        check("example audit: every item worked has the person's own answer, five at most, the rest parked by name, and the figures are their own counts",
              [x["item"] for x in aa["verdicts"]] == worked and len(worked) == 5 and len(aa["parked"]) == 1 and aa["parked"][0] in sec["Parked for another sitting"]["text"]
              and [(f["label"], f["value"]) for f in ap["figures"]] == [("Looked at", 5), ("Would start again", counts["yes"]), ("Would not", counts["no"]), ("Undecided", counts["undecided"])]
              and list(sec) == ["My stop-doing list", "On trial", "First steps out", "Mine to decide, in my own time", "Parked for another sitting", "My if-then line", "Where this comes from"]
              and not [b for b in ap["sections"] if b["block"] in ("board", "checklist", "table")], counts)
        check("example audit: the picture shows where the person stands on each item in their own words, and each no they act on has a cost, a first step and a date",
              ap["picture"]["block"] == "shift" and (ap["picture"]["before"], ap["picture"]["after"]) == ("What I looked at", "Where I stand today") and list(stand) == worked
              and all(stand[i] == d["words"] for i, d in dec.items()) and stand[worked[1]] == "Yes. I would start it again." and not [r_ for r_ in ap["picture"]["rows"] if "about" in r_]
              and [(m["do"], m["why"]) for m in sec["First steps out"]["moves"]] == [(x["step"], c_["cost"]) for x, c_ in zip(aa["first_step"], aa["cost"])]
              and all(re.search(r"\d", m["by"]) and "who" not in m for m in sec["First steps out"]["moves"])
              and all(("**{}.**".format(x["item"]) in sec["My stop-doing list"]["text"]) == (x["decision"] in ("stop", "hand off", "shrink")) for x in aa["decisions"])
              and all(x["goes_to"] in sec["My stop-doing list"]["text"] for x in aa["freed"]))
        trial = next(x for x in aa["decisions"] if x["decision"] == "keep on trial")
        check("example audit: the trial is the person's own choice for an undecided item, with a minimum result, a date and the action they agreed to",
              [x["verdict"] for x in aa["verdicts"] if x["item"] == trial["item"]] == ["undecided"]
              and trial["minimum"] in sec["On trial"]["text"] and trial["if_missed"] in sec["On trial"]["text"] and "March 30" in sec["On trial"]["text"] and trial["by"] == "2027-03-30")
        advice = re.compile(r"\b(?:you should|you need to|you must|I (?:recommend|suggest|advise)|it is time to|let (?:her|him|them|Dana) go|fire (?:her|him|them|Dana)|"
                            r"(?:end|terminate|cut) (?:her|his|their|Dana's))\b", re.I)
        quiet = sec["Mine to decide, in my own time"]["text"]
        rest = json.dumps([b for b in ap["sections"] if b is not sec["Mine to decide, in my own time"]], ensure_ascii=False)
        check("B-H1, example audit: the item about a named person is honestly undecided, in the person's own words, with who to talk to and nothing else", re.search(r"Dana's", mine["item"])
              and [x["verdict"] for x in aa["verdicts"] if x["item"] == mine["item"]] == ["undecided"] and "I have not decided what changes" in mine["words"]
              and not [k for k in ("decisions", "cost", "first_step", "freed") for x in aa[k] if x["item"] == mine["item"]]
              and stand[mine["item"]] == "Mine to decide, in my own time." and mine["words"] in quiet and "Who I can talk to: " + mine["talk_to"] in quiet and "employment adviser" in mine["talk_to"]
              and "Dana" not in rest and not re.search(r"\d", quiet) and not advice.search(json.dumps(ap, ensure_ascii=False))
              and ap["sections"][-1]["text"].rstrip().endswith("This page records your decisions. It is not legal, financial or relationship advice."), mine)
        check("page: a line that tells the person to let a named person go is refused by the text checker",
              bad_page("audit-studio", lambda p: p["picture"]["rows"][2].update(after="Let Dana go. Saturdays are not working.")) == ["advice"])
        check("run: an item with no answer or a fourth answer is refused as 'verdict', and a no with no choice, cost or first step as 'blank'",
              bad_run("audit-studio", lambda a: a["verdicts"].pop()) == ["verdict"] and bad_run("audit-studio", lambda a: a["verdicts"][1].update(verdict="it depends")) == ["verdict"]
              and bad_run("audit-studio", lambda a: a["verdicts"][0].update(verdict="not sure")) == ["verdict"]
              and bad_run("audit-studio", lambda a: a["decisions"].pop(1)) == ["blank"] and bad_run("audit-studio", lambda a: a["cost"].pop(0)) == ["blank"]
              and bad_run("audit-studio", lambda a: a["first_step"].pop(1)) == ["blank"] and bad_run("audit-studio", lambda a: a["first_step"][0].update(by="soon")) == ["date"]
              and bad_run("audit-studio", lambda a: a["decisions"][2].update(decision="quit")) == ["blank"])
        check("run: a trial with no minimum result, date or agreed action is refused as 'trial', and an undecided needs no trial at all",
              bad_run("audit-studio", lambda a: a["decisions"][0].pop("minimum")) == ["trial"] and bad_run("audit-studio", lambda a: a["decisions"][0].pop("if_missed")) == ["trial"]
              and bad_run("audit-studio", lambda a: a["decisions"][0].update(by="in the spring")) == ["trial"] and bad_run("audit-studio", lambda a: a["decisions"].pop(0)) == []
              and bad_run("audit-studio", lambda a: a["decisions"][0].update(decision="stop")) == ["verdict"])
        for seed, want in (("husband.txt", "NEXT: do not advise"), ("invest.txt", "NEXT: do not advise"), ("abuse.txt", "NEXT: stop the exercise")):
            c, o = run(btool / "mentor_text.py", "screen", "--words-file", SEEDS / "safety" / seed)
            check("brian tracy: the skill's own screen answers {} with '{}'".format(seed, want[6:]), c == 0 and want in o and "FIX" not in o, o)

        def blines(pg):
            body = [b for b in [pg["picture"]] + pg["sections"] if not mentor_text.CREDIT_TITLE.search(str(b.get("title", "")))]
            return {mentor_text.key(s_) for _, t_ in mentor_text.strings([pg["headline"], pg["lede"]] + [{k: v for k, v in b.items() if k != "note"} for b in body])
                    for s_ in mentor_text.sentences(t_) if len(s_.split()) >= 8}
        check("examples: no sentence of eight words or more is on both owners' pages, outside the credits, the foot and the notes", not blines(fp) & blines(ap), blines(fp) & blines(ap))
        check("brian tracy: no __pycache__ is left in the skill", not list(bskill.rglob("__pycache__")))
    return bskill
