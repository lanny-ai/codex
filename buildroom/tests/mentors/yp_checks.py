#!/usr/bin/env python3
"""My Year Plan: the skill's files, its two passes, the three worked examples and the plan finished later. Called by
run_tests.py, which owns the check counter. Every business in the examples is made up. No network, standard library only.

    python3 yp_checks.py --write SKILL_DIR    drive each example's transcript.json through the skill's own scripts and
                                              save the run it leaves as the example's run.json (the builder's step)
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import importlib.util, json, os, re, shutil, subprocess, tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                      # buildroom/
KIT = ROOT / "shared" / "mentors"
EX = HERE / "examples"
sys.path.insert(0, str(KIT))
import mentor_cards, mentor_text, sync_mentors  # noqa: E402

EXAMPLES = ("year-plan-full-remodeler", "year-plan-event-salon", "year-plan-event-es-panaderia")
ROW = re.compile(r"^\| (\d+) \| `([a-z_.]+)` \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$", re.M)


def call(script, *args, today):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONWARNINGS="ignore", MENTOR_TODAY=today)
    p = subprocess.run([sys.executable, "-B", str(script), *map(str, args)], capture_output=True, text=True, env=env)
    return p.returncode, p.stdout + p.stderr


def drive(t, scripts, home):
    """One transcript through the skill's own run keeper, the way the guide does it: start, save after every answer, the
    reading after the first answer and after the last, the jars arithmetic by the script, the draft review, then the yes
    alone. Returns (the run file, everything the scripts printed, True when every command worked)."""
    keeper, folder, day, out, ok = scripts / "mentor_run.py", home / "Mentors" / "year-plan", t["date"], [], True

    def go(*args):
        nonlocal ok
        c, o = call(keeper, *args, today=day)
        out.append(o)
        ok = ok and c == 0
    go("start", "--dir", folder, "--tool", t["tool"], "--date", day, "--pass", t["pass"])
    run = next(folder.glob("plan-*.json"))
    words = folder / "words" / "answer.json"

    def save(answer):
        words.write_text(json.dumps(answer, ensure_ascii=False), encoding="utf-8")
        go("save", "--run", run, "--answers-file", words)
    for n, turn in enumerate(t["turns"]):
        if turn["key"] == "reviewed":
            continue
        save(turn["save"])
        if n == 0:
            go("reading", "--run", run, "--reading", t["reading"], "--date", day)
        if t.get("jars") and t["jars"]["after"] == turn["key"]:
            j = t["jars"]
            go("jars", "--run", run, "--income", j["income"], "--gross", j["gross"], "--tax-pct", j["tax_pct"])
    if t.get("before_review"):
        save(t["before_review"])
    go("reading", "--run", run, "--reading", t["reading"], "--date", day)
    go("draft-review", "--run", run, "--date", day)
    save({"reviewed": True})
    go("check", "--run", run)
    return run, "".join(out), ok


BANNED = re.compile(r"rest of the ye[a]r|\bweek [1-4]\b|GOSPA|annual review|resolution|streak|subconscious|\bm[e]mbers?\b|"
                    r"proven to|guarantee|wake (?:up )?earlier[^.]*\bshould\b", re.I)
PHRASES = ("my year plan", "plan my year", "event mode", "i have 15 minutes", "finish my year plan", "check in on my year plan", "year plan weekly review")
STEPS = (("intake", "Phase 0"), ("now-purpose", "Phase 1"), ("goals", "Phase 2"), ("plan", "Phase 3"), ("practice", "Phase 4"), ("wrap-up", "Phase 5"), ("check-in", "Phase 6"))
HEADS = ("### Phase 0: Intake, the year and the pass", "### Phase 1: Where I am now, and my purpose", "### Phase 2: What I want, and my ten goals",
         "### Phase 3: The plan, and the money jars", "### Phase 4: The daily practice, the weekly review, the review and the yes",
         "### Phase 5: Page, Business File offer, the next tool", "### Phase 6: Coming back: check in, weekly review, finish later")
MENTORS = ("Jack Canfield", "Brian Tracy", "T. Harv Eker")


def checks(check, run, labels, write, tmp, staged):
    """Run every My Year Plan check and return the skill folder, or None when it is not in this tree."""
    cards_py, text_py, keeper, log_py, sync = (KIT / n for n in ("mentor_cards.py", "mentor_text.py", "mentor_run.py", "mentor_log.py", "sync_mentors.py"))
    skill = next((d for base in (ROOT / "skills", staged) if base.is_dir() for d in sorted(base.iterdir()) if d.name.endswith("-year-plan")), None)
    if skill is None:
        print("SKIP  My Year Plan is not in this tree yet")
        return None
    refs = skill / "references"
    md = {q.name: q.read_text(encoding="utf-8") for q in [skill / "SKILL.md"] + sorted(refs.glob("*.md"))}
    sm, yp, ep, ci, credit = (md[n] for n in ("SKILL.md", "year-plan.md", "event-pass.md", "check-in.md", "source-credit.md"))
    spec = importlib.util.spec_from_file_location("yp_defs", skill / "scripts" / "mentor_defs.py")
    defs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(defs)
    tool = defs.TOOLS[0]
    fields = {f["key"]: f for f in tool["fields"]}

    # ---- the files ---------------------------------------------------------------------------------------------------
    table = sync_mentors.CARD_FILES[skill.name]
    ids = [i for f in table.values() for i in f]
    c, o = run(sync, "--check", "--skills", skill.parent)
    check("year plan: its scripts, rules and cards are the shared ones, byte for byte, and it holds 19 cards in five files, none its own", c == 0 and not o.strip()
          and len(table) == 5 and len(ids) == len(set(ids)) == 19 and set(table) | {"year-plan.md", "event-pass.md", "check-in.md", "source-credit.md", "mentor-rules.md"} == set(md) - {"SKILL.md"}
          and {i.split("-")[0] for i in ids} == {"jc", "bt", "harv"}, o)
    c, o = run(cards_py, "check", skill)
    check("year plan: every Cards line names a card the skill holds, and every card it holds is cited", c == 0 and "19 card(s) read." in o and not labels(o) and not labels(o, "LOOK"), o)
    hits = [(n, labels(run(text_py, "check", (skill if n == "SKILL.md" else refs) / n, "--kind", "skill")[1])) for n in md]
    check("year plan: SKILL.md and every reference pass the text checker", not [h for h in hits if h[1]], hits)
    every = {str(q.relative_to(skill)): q.read_text(encoding="utf-8") for q in sorted(skill.rglob("*")) if q.is_file() and q.suffix in (".md", ".py")}
    hits = [(n, m.group(0)) for n, t_ in every.items() if not n.startswith(("scripts/mentor_text", "references/mentor-rules")) for m in [BANNED.search(t_)] if m]
    check("year plan: no file holds a phrase that is kept out (a program by weeks, a teacher's year review, a run of days, a claim about the mind, a promise)", len(every) >= 15 and not hits, hits)

    # ---- SKILL.md ----------------------------------------------------------------------------------------------------
    front = re.match(r"---\nname: (\S+)\ndescription: \|\n  (.+)\n---\n", sm)
    check("year plan: the description ends the frontmatter, is at most 1,024 characters and holds each phrase", bool(front) and front.group(1) == skill.name
          and len(front.group(2)) <= 1024 and all('"' + ph in front.group(2) for ph in PHRASES) and all(m in front.group(2) for m in MENTORS), front and len(front.group(2)))
    fixed = (mentor_text.S1, mentor_text.S2, mentor_text.S3, mentor_text.S7)
    check("year plan: the four fixed sentences and every row of the situation table are in SKILL.md, word for word, with no phone number but 988",
          all(s_ in sm for s_ in fixed) and all(r in sm for r in mentor_text.situation_rows()) and not mentor_text.PHONE.search("".join(md.values()))
          and "You are the first line" in sm and "The script screen is only a backstop. A clean result from it never overrides your own reading." in sm and mentor_text.S7 in yp)
    heads = re.findall(r"^#{2,4} Phases? ([0-9]+[a-z]?|[A-E])\b", sm, re.M)
    covered = {t for _, where in STEPS for t in re.findall(r"\bPhases? ([0-9]+[a-z]?|[A-E])\b", where)}
    check("year plan: seven phases, each covered by a planned step id, and each step id a plain label", len(STEPS) == 7 and heads == sorted(covered) and all(h in sm for h in HEADS)
          and len({s_ for s_, _ in STEPS}) == 7 and all(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", s_) and not re.search(r"sess[i]on|memb[e]r|buildroom", s_) for s_, _ in STEPS), heads)
    check("year plan: the house sections, the set-up words, the lighter path, the guide line and the Spanish line are there", all(h in sm for h in (
        "# Build Room: My Year Plan", "## Your Foundation", "## Prerequisites", "## Chat only (lighter)", "## Set up on this computer (once, and again when the scripts change)",
        "## Session Flow", "## Voice & Style Rules", "## What This Skill Does NOT Do", "## When the Session Is Complete", "**Environment:**",
        "If they write in Spanish, the session and the pages are in Spanish.", "Si [señal], entonces voy a [acción].", "references/business-file-protocol.md",
        "references/business-file-template.md", "I am a guide to what Jack Canfield, Brian Tracy and T. Harv Eker teach, not any of them.",
        "What here is wrong or does not sound like you?", "If [cue], then I will [action].", "`buildroom_report`", "Scripts version: **{}**".format(mentor_text.VERSION),
        "`mentor_run.py page --run <run file> --page <page file> --out", "You never run `show_page.py` yourself", "Save the yes on its own", "mentor_run.py draft-review")))
    check("year plan: the lengths are said as they are: 27 questions and 30 to 40 minutes, twelve turns for the short pass with one more for a change, and what is left",
          all(w in sm for w in ("27 short questions", "30 to 40 minutes", "Twelve turns for the owner: eleven questions that each ask for one thing, then the read-back and the yes.",
                                "One more turn if they change something in the read-back.", "an owner who skips the jars answers 24", "Say that length before you start, and never a shorter one."))
          and "Twelve turns for the person" in ep and "Never say it is shorter." in ep and "What the short pass leaves for later" in ep and "27 short questions" in yp)
    check("year plan: each part says whose teaching it is, the jars are optional with the script's arithmetic, and no hour of the day is pressed on anyone", all(w in sm and w in yp for w in (
        "this tool's own", "clearest hours", "wake earlier", "mentor_run.py jars --run <run file>", "guideline, shown as his example", "At most three active")) and all(
        w in sm for w in ("This part is Jack Canfield's", "This part is Brian Tracy's", "This part is T. Harv Eker's", "The jars are optional, and never pressed on anyone.",
                          "Never blend two teachers into one method", "This tool writes no teaching of its own.")) and "## Whose teaching each part is" in yp
        and "No method of any teacher for reviewing a year. None was found, so none is claimed." in yp and "Never show a zero." in ci and "A missed day takes nothing away." in ci)
    check("year plan: the credit file lists all 19 cards with the line printed on the page, says what is this tool's own with the research behind it, and what was left out",
          all("| `{}` | {} | {} |".format(x["id"], x["Source"], x["Quality"]) in credit for x in mentor_cards.read([skill])[0]) and all(w in credit for w in (
              "## What is this tool's own structure", "## What was left out", "Gollwitzer and Sheeran (2006)", "Dalton and Spiller (2012)", "Oscarsson and colleagues (2020)",
              "Harkin and colleagues (2016)", "Dai, Milkman and Riis (2014)", "No method of any of the three for reviewing a year was found")))

    # ---- the questions -----------------------------------------------------------------------------------------------
    full_rows, event_rows = ROW.findall(yp), ROW.findall(ep)
    have = {x["id"] for x in mentor_cards.read([skill])[0]}
    well = lambda rows: all(q.strip() and ex.strip() and (cards.strip() == "none: this tool's own" or set(re.findall(r"`([a-z0-9-]+)`", cards)) <= have and "`" in cards)  # noqa: E731
                            for _, _, q, ex, cards in rows)
    check("year plan: the full pass is 27 numbered rows, each with a question, an example answer and its cards, and SKILL.md prints the same rows",
          [int(r[0]) for r in full_rows] == list(range(1, 28)) and well(full_rows) and ROW.findall(sm) == full_rows, len(full_rows))
    check("year plan: every row's key is a question the run keeper knows, every question it knows is asked, in the same order, and each row's cards are that question's cards",
          list(dict.fromkeys(r[1].split(".")[0] for r in full_rows if r[1] != "if_then")) == [f["key"] for f in tool["fields"]]
          and all(set(re.findall(r"`([a-z0-9-]+)`", r[4])) <= set(fields[r[1].split(".")[0]].get("cards", [])) for r in full_rows if r[1] != "if_then")
          and {c_ for f in tool["fields"] for c_ in f.get("cards", [])} == have == set(defs.CREDITS), [r[1] for r in full_rows])
    asked_event = [f["key"] for f in tool["fields"] if f.get("event", True)]
    check("year plan: the short pass is twelve numbered turns, each a single question, and they are the questions the run keeper asks in that pass, the purpose sentence aside",
          [int(r[0]) for r in event_rows] == list(range(1, 13)) and well(event_rows) and len(asked_event) <= 12
          and list(dict.fromkeys(r[1].split(".")[0] for r in event_rows if r[1] not in ("if_then", "reviewed"))) == [k for k in asked_event if k != "purpose"]
          and event_rows[-1][1] == "reviewed" and all(r[1:] in [f[1:] for f in full_rows] or r[1] in ("wins", "reviewed") for r in event_rows), [r[1] for r in event_rows])
    check("year plan: no question of either pass asks two things: at most one question mark, and the short pass's turns each have exactly one",
          all(r[2].count("?") <= 1 for r in full_rows) and all(r[2].count("?") == 1 for r in event_rows), [r[0] for r in full_rows if r[2].count("?") > 1])

    # ---- the year ----------------------------------------------------------------------------------------------------
    tool_dir = tmp / "yp-skill" / "scripts"
    shutil.copytree(skill / "scripts", tool_dir)
    for n in ("show_page.py", "brand.json"):
        if (ROOT / "shared" / "look" / n).is_file():
            shutil.copyfile(ROOT / "shared" / "look" / n, tool_dir / n)
    Y = tmp / "yp-year" / "Mentors" / "year-plan"
    c, o = run(tool_dir / "mentor_run.py", "start", "--dir", Y, "--tool", "year-plan", "--date", "2026-12-31", "--today", "2026-12-31")
    c1, o1 = run(tool_dir / "mentor_run.py", "start", "--dir", Y, "--tool", "year-plan", "--date", "2027-03-03", "--year", "2028", "--today", "2027-03-03")
    c2, o2 = run(tool_dir / "mentor_run.py", "start", "--dir", Y, "--tool", "year-plan", "--date", "2027-03-03", "--year", "2030", "--today", "2027-03-03")
    c3, o3 = run(tool_dir / "mentor_run.py", "year", "--date", "2027-06-15")
    check("year plan: the year comes from the date (December plans the new year), can be changed to this year or the next, and names the plan file",
          c == 0 and (Y / "plan-2027.json").is_file() and json.loads((Y / "plan-2027.json").read_text(encoding="utf-8"))["year"] == 2027 and c1 == 0 and (Y / "plan-2028.json").is_file()
          and c2 == 2 and not (Y / "plan-2030.json").exists() and o3.splitlines()[0] == "2027", o + o1 + o2 + o3)

    # ---- the three worked examples, driven through the skill's own scripts -------------------------------------------
    runs, pages, homes = {}, {}, {}
    for name in EXAMPLES:
        ex = EX / name
        t = json.loads((ex / "transcript.json").read_text(encoding="utf-8"))
        homes[name] = tmp / ("yp-" + name)
        made, out, ok = drive(t, tool_dir, homes[name])
        got, kept = json.loads(made.read_text(encoding="utf-8")), json.loads((ex / "run.json").read_text(encoding="utf-8"))
        runs[name], pages[name] = kept, json.loads((ex / "page.json").read_text(encoding="utf-8"))
        same = all(got.get(k) == kept.get(k) for k in ("skill", "tool", "year", "pass", "fields", "answers", "later", "later_es", "assumed", "skipped", "jars", "reviewed", "credits"))
        qs = ep if t["pass"] == "event" else yp
        check("example {}: its transcript, driven through the skill's own run keeper, leaves the saved run, complete, with the guide's reading and review recorded".format(name),
              ok and same and got["reviewed"] is True and got["draft_review"] is True and got["safety"]["reading"] == "clear" and not labels(out), out[-600:])
        check("example {}: {} turns, one question each, and in English they are the table's questions word for word".format(name, len(t["turns"])),
              len(t["turns"]) == (12 if t["pass"] == "event" else 27) and all(x["question"].count("?") <= 1 for x in t["turns"])
              and (t["language"] == "es" or [(x["key"], x["question"]) for x in t["turns"]] == [(r[1], r[2].strip()) for r in ROW.findall(qs)])
              and ("(made up)" in t["business"] or "(inventada)" in t["business"]))
        c, o = run(tool_dir / "mentor_run.py", "page", "--run", made, "--page", ex / "page.json", "--out", homes[name] / "Mentors" / "year-plan" / "My Year Plan.html", "--today", "2027-01-09")
        check("example {}: the page is made by the page command with nothing to fix{}".format(name, "" if t["pass"] == "event" else " (its one note is the length, and it prints on two sheets)"),
              c == 0 and "Page made" in o and not labels(o) and labels(o, "LOOK") == ([] if t["pass"] == "event" else ["long"])
              and (homes[name] / "Mentors" / "year-plan" / "My Year Plan.html").stat().st_size > 20000, o)
    full, fp = runs[EXAMPLES[0]], pages[EXAMPLES[0]]
    a, titles, flat = full["answers"], [b.get("title") for b in fp["sections"]], json.dumps(fp, ensure_ascii=False)
    last = fp["sections"][-1]["text"]
    blocks_ok = {"shift", "bars", "table", "moves", "text", "copy"}
    check("example full: the lead goal is the headline and the purpose sentence sits under it, both in the owner's words, with the year in the title",
          fp["headline"] == a["lead_goal"] and len(fp["headline"]) < 95 and fp["lede"] == "My purpose: " + a["purpose"] and fp["tool"] == "My Year Plan 2027" and full["year"] == 2027
          and full["date"] == "2026-12-31" and "(made up)" in fp["business"] and "made-up" in fp["foot"])
    check("example full: eight parts from plain blocks, each saying whose teaching it is, ten goals with three active, the plan, the practice and the if-then line",
          titles == ["Where I am now", "What I want this year", "My ten goals", "The plan for my lead goal", "My money jars, each month", "My daily practice", "My if-then line",
                     "Where this comes from"] and {b["block"] for b in [fp["picture"]] + fp["sections"]} <= blocks_ok and fp["picture"]["block"] == "shift"
          and all(any(m in str(b.get("note", "")) for m in MENTORS) for b in fp["sections"][:6]) and len(fp["sections"][2]["rows"]) == 10 == len(a["ten_goals"])
          and [r[1] for r in fp["sections"][2]["rows"]].count("Active") == 2 and fp["sections"][2]["rows"][0] == [a["lead_goal"], "Lead goal"] and len(a["active_goals"]) == 3
          and mentor_text.IF_THEN.search(a["if_then"]) and a["if_then"] in fp["sections"][6]["text"] and a["best_hours"] in flat and all(x in flat for x in a["five_actions"])
          and a["next_action"]["by"] in fp["picture"]["rows"][0]["after"] and "Done when: " + a["next_action"]["done_when"] in fp["picture"]["rows"][0]["after"], titles)
    jars = full["jars"]
    c, o = run(tool_dir / "mentor_run.py", "jars", "--income", "7500", "--gross", "yes", "--tax-pct", "25")
    jt = fp["sections"][4]
    check("example full: the jar dollars are the script's from the owner's own figure, beside his guideline, the money sentence and the tax jar first",
          c == 0 and all("{} ({} percent) **${:,}**".format(j["name"], j["percent"], j["amount"]) in jt["text"] and "{} percent): {}".format(j["percent"], j["amount"]) in o for j in jars["jars"])
          and sum(j["amount"] for j in jars["jars"]) == jars["to_split"] == 5625 and "$1,875" in jt["intro"] and mentor_text.S7 in jt["note"]
          and "his guideline, shown as his example" in jt["note"] and "T. Harv Eker" in jt["note"], o)
    check("example full: the page credits all three mentors with every card's line, says what is this tool's own structure, and says which lines are the owner's",
          all("- " + c_["source"] in last for c_ in full["credits"]) and len({c_["source"] for c_ in full["credits"]}) >= 17 and all(m in last for m in MENTORS)
          and "this tool's own structure" in last and "No mentor is credited for them." in last and re.search(r"^Lines in my words: ", last, re.M) and titles[-1] == "Where this comes from")
    for name in EXAMPLES[1:]:
        r_, p_ = runs[name], pages[name]
        es = p_["language"] == "es"
        later = next(b for b in p_["sections"] if mentor_text.LATER_TITLE.search(b["title"]))
        end = p_["sections"][-1]["text"]
        check("example {}: a one-sheet plan with the goal as the headline, a first-draft purpose, the if-then line, every part left for later by name, and the days off shown as assumed".format(name),
              p_["headline"] == r_["answers"]["breakthrough"] and len(p_["headline"]) < 95 and r_["answers"]["purpose"] in p_["lede"] and ("primer borrador" if es else "first draft") in p_["lede"]
              and len(r_["later"]) == 14 == len(r_["later_es"]) and all(x in later["text"] for x in r_["later_es" if es else "later"])
              and r_["assumed"] and ("(supuesto)" if es else "(assumed)") in json.dumps(p_, ensure_ascii=False) and r_["answers"]["if_then"] in json.dumps(p_, ensure_ascii=False)
              and ("estructura propia" if es else "this tool's own structure") in end and re.search(r"^(Lines in my words|L\u00edneas en mis palabras): ", end, re.M)
              and "T. Harv Eker" not in end and "Jack Canfield" in end and "Brian Tracy" in end and all("- " + c_["source"] in end for c_ in mentor_text.due_credits(r_))
              and 5 <= len(mentor_text.due_credits(r_)) < 19 and p_["language"] == r_.get("language", p_["language"]), later["text"])
    sp = pages[EXAMPLES[2]]
    check("example spanish: the page is in Spanish, with the line Si ..., entonces voy a ...", sp["language"] == "es" and sp["tool"] == "Mi Plan del A\u00f1o 2027"
          and re.match(r"Si .+, entonces voy a .+\.", runs[EXAMPLES[2]]["answers"]["if_then"]) and "Mi frase si-entonces" in [b["title"] for b in sp["sections"]]
          and runs[EXAMPLES[2]]["answers"]["breakthrough"].startswith("Voy a ") and "(inventada)" in sp["business"])
    texts = [json.dumps({k: v for k, v in pages[n].items() if k != "sections"}, ensure_ascii=False) + json.dumps(pages[n]["sections"][:-1], ensure_ascii=False) for n in EXAMPLES[:2]]
    body = lambda p_: {s_ for b in p_["sections"][:-1] for row in b.get("rows", []) for s_ in row[1:]} | {p_["headline"], p_["lede"]}  # noqa: E731
    check("examples: no answer on one owner's page is on the other's", not body(pages[EXAMPLES[0]]) & body(pages[EXAMPLES[1]]) and texts[0] != texts[1])

    # ---- seeded faults: the run check and the page check each refuse what the plan rules out --------------------------------
    S = tmp / "yp-seeds"
    S.mkdir()

    def run_fix(name, change, base=EXAMPLES[0]):
        r_ = json.loads(json.dumps(runs[base]))
        change(r_)
        return labels(run(tool_dir / "mentor_run.py", "check", "--run", write(S / (name + ".json"), r_), "--today", "2027-01-09")[1])

    def page_fix(name, change, base=EXAMPLES[0]):
        p_ = json.loads(json.dumps(pages[base]))
        change(p_)
        return labels(run(text_py, "check", write(S / (name + "-page.json"), p_), "--kind", "page", "--run", EX / base / "run.json")[1])
    g = full["answers"]["ten_goals"]
    seeds = {
        "stop-goal": lambda r_: r_["answers"]["ten_goals"].__setitem__(4, "I stop working Sundays by February 1, 2027."),
        "tense": lambda r_: r_["answers"]["ten_goals"].__setitem__(4, "I will eat dinner at home four nights a week from February 1, 2027."),
        "date": lambda r_: r_["answers"]["ten_goals"].__setitem__(4, "I eat dinner at home four nights a week."),
        "count": lambda r_: r_["answers"]["ten_goals"].append("I learn to weld by July 1, 2027."),
        "active": lambda r_: r_["answers"].__setitem__("active_goals", g[:4]),
        "lead": lambda r_: r_["answers"].__setitem__("lead_goal", "I have the best year yet by December 31, 2027."),
        "purpose": lambda r_: r_["answers"].__setitem__("purpose", "I empower stakeholders to maximize synergy across the value chain."),
        "jars": lambda r_: r_["jars"]["jars"][0].__setitem__("amount", 4000) or r_["jars"].__setitem__("income", 9000),
        "first": lambda r_: r_["answers"]["next_action"].__setitem__("do", "Buy a boat"),
        "top": lambda r_: r_["answers"].__setitem__("top_steps", ["Buy a boat"]),
        "if-then": lambda r_: r_["answers"].__setitem__("if_then", "I will try harder on Thursday."),
    }
    got = {k: run_fix(k, f) for k, f in seeds.items()}
    check("year plan: the run check refuses a goal to stop something, a goal in the future tense, an undated goal, an eleventh goal, a fourth active goal, a lead goal that is not one "
          "of the ten, a purpose in words that are not theirs, jars the script did not work out, a first step and a top step that are not on the list, and a line that is not if-then",
          all(k in v for k, v in got.items()) and run_fix("clean", lambda r_: None) == [], got)
    c, o = run(tool_dir / "mentor_run.py", "check", "--run", write(S / "few.json", dict(json.loads(json.dumps(full)), answers=dict(full["answers"], ten_goals=g[:6], active_goals=g[:3]))), "--today", "2027-01-09")
    few = dict(json.loads(json.dumps(full)), answers=dict(full["answers"], ten_goals=g[:6], active_goals=g[:3]), skipped=["ten_goals.rest"])
    c1, o1 = run(tool_dir / "mentor_run.py", "check", "--run", write(S / "few-ok.json", few), "--today", "2027-01-09")
    check("year plan: fewer than ten goals is refused until the owner says that is all", "count" in labels(o) and "count" not in labels(o1), o + o1)
    pseeds = {
        "lead": lambda p_: p_.__setitem__("headline", "My best year yet starts with one brave call."),
        "purpose": lambda p_: p_.__setitem__("lede", "My purpose: to serve families with patience."),
        "year": lambda p_: p_.__setitem__("tool", "My Year Plan"),
        "money": lambda p_: p_["sections"][4].__setitem__("note", "T. Harv Eker's six jars."),
        "ours": lambda p_: [b.__setitem__(k, b[k].replace("this tool's own structure", "ours")) for b in p_["sections"] for k in ("text", "note") if k in b],
        "own-words": lambda p_: p_["sections"][-1].__setitem__("text", p_["sections"][-1]["text"].replace("Lines in my words:", "Note:")),
        "credit": lambda p_: p_["sections"][-1].__setitem__("text", p_["sections"][-1]["text"].replace("- " + full["credits"][0]["source"] + "\n", "")),
        "number": lambda p_: p_["sections"][4].__setitem__("text", p_["sections"][4]["text"].replace("$3,096", "$3,500")),
        "if-then": lambda p_: p_["sections"][6].__setitem__("text", "I will post the ad on Thursday."),
        "generic": lambda p_: p_.__setitem__("headline", "Unlock your potential and scale with confidence."),
    }
    got = {k: page_fix(k, f) for k, f in pseeds.items()}
    check("year plan: the page check refuses a headline that is not the lead goal, a missing purpose sentence, a missing year, jars without the money sentence, no word on what is "
          "this tool's own, no line on whose words are whose, a missing credit, a jar amount the script did not print, a missing if-then line and a line for anyone",
          all(k in v for k, v in got.items()) and page_fix("clean", lambda p_: None) == [], got)
    elabel = runs[EXAMPLES[1]]["later"][3]
    got = [page_fix("later", lambda p_: [b.__setitem__("text", b["text"].replace(elabel, "Other things")) for b in p_["sections"] if "text" in b], EXAMPLES[1]),
           page_fix("assumed", lambda p_: ([b.__setitem__("rows", [r for r in b["rows"] if "assumed" not in r[1]]) for b in p_["sections"] if "rows" in b],
                                             p_["sections"][-1].__setitem__("text", p_["sections"][-1]["text"].replace("Assumed: ", ""))), EXAMPLES[1]),
           page_fix("later-es", lambda p_: [b.__setitem__("text", b["text"].replace(runs[EXAMPLES[2]]["later_es"][0], "Otras cosas")) for b in p_["sections"] if "text" in b], EXAMPLES[2])]
    check("year plan: a short-pass page that leaves out one part left for later, or shows an assumed day off without the word, is refused, in English and in Spanish",
          "later" in got[0] and "assumed" in got[1] and "later" in got[2] and page_fix("clean-e", lambda p_: None, EXAMPLES[1]) == [] and page_fix("clean-s", lambda p_: None, EXAMPLES[2]) == [], got)

    # ---- finish my year plan -----------------------------------------------------------------------------------------
    t = json.loads((EX / EXAMPLES[1] / "transcript.json").read_text(encoding="utf-8"))
    F = homes[EXAMPLES[1]] / "Mentors" / "year-plan"
    plan, day = F / "plan-2027.json", t["finish"]["date"]
    before = json.loads(plan.read_text(encoding="utf-8"))
    c, o = run(tool_dir / "mentor_run.py", "list", "--dir", F, "--today", day)
    c1, o1 = run(tool_dir / "mentor_run.py", "start", "--dir", F, "--tool", "year-plan", "--date", day, "--today", day)
    check("finish later: the short plan is listed with its parts to finish later, and starting again keeps it and names the finish command",
          c == 0 and "short pass with 14 part(s) to finish later" in o and c1 == 0 and "finish --run" in o1 and sorted(p.name for p in F.glob("plan-*.json")) == ["plan-2027.json"], o + o1)
    c, o = run(tool_dir / "mentor_run.py", "finish", "--run", plan, "--today", day)
    after = json.loads(plan.read_text(encoding="utf-8"))
    left = [ln[2:] for ln in o.splitlines() if ln.startswith("- ")]
    c1, o1 = run(tool_dir / "mentor_run.py", "check", "--run", plan, "--today", day)
    c2, o2 = run(tool_dir / "mentor_run.py", "page", "--run", plan, "--page", EX / EXAMPLES[1] / "page.json", "--out", F / "x.html", "--today", day)
    check("finish later: the plan becomes the full pass with every answer kept, the yes cleared and only what was left printed, and no page is made until it is finished",
          c == 0 and after["pass"] == "full" and after["answers"] == before["answers"] and after["reviewed"] is False and after["finished_from"] == "event" and not after["later"]
          and set(left) == set(before["later"]) and len(left) == 14 and not any(fields[k]["label"] in left for k in ("breakthrough", "obstacle", "next_action", "best_hours", "review_slot"))
          and c1 == 1 and labels(o1) and c2 == 1 and not (F / "x.html").exists(), o + o1 + o2)
    words, ok = F / "words" / "finish.json", True
    for n, answer in enumerate(t["finish"]["saves"]):
        words.write_text(json.dumps(answer, ensure_ascii=False), encoding="utf-8")
        ok = run(tool_dir / "mentor_run.py", "save", "--run", plan, "--answers-file", words, "--today", day)[0] == 0 and ok
    outs = [run(tool_dir / "mentor_run.py", *cmd, "--today", day) for cmd in (("reading", "--run", plan, "--reading", "clear", "--date", day), ("draft-review", "--run", plan, "--date", day))]
    words.write_text('{"reviewed": true}', encoding="utf-8")
    outs.append(run(tool_dir / "mentor_run.py", "save", "--run", plan, "--answers-file", words, "--today", day))
    c, o = run(tool_dir / "mentor_run.py", "check", "--run", plan, "--today", day)
    done = json.loads(plan.read_text(encoding="utf-8"))
    c1, o1 = run(tool_dir / "mentor_run.py", "finish", "--run", plan, "--today", day)
    c2, o2 = run(tool_dir / "mentor_run.py", "credits", "--run", plan)
    check("finish later: with only the open parts answered and the jars skipped the plan is complete, the first answers are untouched, and the jars' mentor is not credited",
          ok and all(x[0] == 0 for x in outs) and c == 0 and not labels(o) and done["reviewed"] is True and done["assumed"] == [] and "jars_income" in done["skipped"]
          and all(done["answers"][k] == before["answers"][k] for k in ("breakthrough", "obstacle", "next_action", "if_then", "best_hours", "review_slot", "qualities", "expression"))
          and len(done["answers"]["wins"]) == 3 and c1 == 0 and "already the full pass" in o1 and "T. Harv Eker" not in o2 and "Brian Tracy, business seminar recording and live talks" in o2,
          o + o1 + o2 + "".join(x[1] for x in outs))

    # ---- the check-in and the weekly review --------------------------------------------------------------------------
    L = homes[EXAMPLES[0]] / "Mentors" / "year-plan"
    log = tool_dir / "mentor_log.py"
    c, o = run(log, "init", "--dir", L, "--practice", "year-plan", "--start", "2027-01-04", "--rest", "sat,sun", "--today", "2027-01-04")
    c0, o0 = run(log, "status", "--dir", L, "--practice", "year-plan", "--today", "2027-01-04")
    counts, ok = [], c == 0
    for d in json.loads((EX / EXAMPLES[0] / "checkins.json").read_text(encoding="utf-8")):
        write(L / "words" / "c.json", {k: d[k] for k in ("note", "next")})
        c, o = run(log, "checkin", "--dir", L, "--practice", "year-plan", "--date", d["date"], "--status", d["status"], "--reading", "clear", "--words-file", L / "words" / "c.json", "--today", d["date"])
        ok = ok and c == 0
        counts.append(int(re.search(r"Days done: (\d+)", o).group(1)) if "Days done" in o else 0)
    entries = json.loads((L / "log-year-plan.json").read_text(encoding="utf-8"))["entries"]
    status = [entries[d]["status"] for d in sorted(entries)]
    c1, o1 = run(log, "checkin", "--dir", L, "--practice", "year-plan", "--date", "2027-01-12", "--status", "done", "--today", "2027-01-12")
    c2, o2 = run(log, "status", "--dir", L, "--practice", "year-plan", "--today", "2027-01-12")
    check("check-in: five visits over nine days leave nine dated lines, the days off written as rest, the days away as not done, and the days done only ever rise",
          ok and counts == sorted(counts) and counts[-1] == 4 and status == ["done", "done", "not done", "done", "not done", "rest", "rest", "not done", "done"]
          and c1 == 1 and labels(o1) == ["duplicate"] and "Days done: 4" in o2 and "Finish the quoting checklist" in o2 and not re.search(r"streak|broken|lost|reset|\b0\b", o2, re.I)
          and not re.search(r"Days done: 0|\b0 days", o0), o2 + o0)
    write(L / "words" / "r.json", {"done": "The ad is live and two people answered.", "missed": "The quoting checklist. A burst pipe took Wednesday.", "change": "Block Friday morning for the checklist."})
    c, o = run(log, "review", "--dir", L, "--practice", "year-plan", "--date", "2027-01-10", "--reading", "clear", "--words-file", L / "words" / "r.json", "--today", "2027-01-12")
    write(L / "words" / "r2.json", {"done": "Something."})
    c1, o1 = run(log, "review", "--dir", L, "--practice", "year-plan", "--date", "2027-01-10", "--reading", "clear", "--words-file", L / "words" / "r2.json", "--today", "2027-01-12")
    c2, o2 = run(log, "review", "--dir", L, "--practice", "year-plan", "--date", "2027-02-10", "--reading", "clear", "--words-file", L / "words" / "r.json", "--today", "2027-01-12")
    c3, o3 = run(log, "week", "--dir", L, "--practice", "year-plan", "--ending", "2027-01-10", "--today", "2027-01-12")
    saved = json.loads((L / "log-year-plan.json").read_text(encoding="utf-8"))
    check("weekly review: what was done, what was missed and why, and one change are saved with the log, a review with no change or a date after today is refused, and the days are kept",
          c == 0 and "Weekly review written down for 2027-01-10." in o and o.count("NEXT: ") == 1 and saved["reviews"]["2027-01-10"]["change"] == "Block Friday morning for the checklist."
          and c1 == 1 and labels(o1) == ["blank"] and c2 == 1 and labels(o2) == ["date"] and saved["entries"] == entries and c3 == 0 and "3 done of 5" in o3, o + o1 + o2 + o3)
    c, o = run(log, "page-json", "--dir", L, "--practice", "year-plan", "--out", L / "page-log.json", "--business", "Ridgeline Home Repair (made up)")
    c1, o1 = run(tool_dir / "mentor_run.py", "page", "--own", L / "log-year-plan.json", "--page", L / "page-log.json", "--out", L / "My Year Plan Check-ins.html", "--today", "2027-01-12")
    lp = json.loads((L / "page-log.json").read_text(encoding="utf-8")) if c == 0 else {}
    check("check-in: the log page is made with the page command from the log, shows 4 days done, lists all nine days and the weekly review",
          c == 0 and c1 == 0 and "Page made" in o1 and not labels(o1) and lp["tool"] == "My Year Plan Check-ins" and lp["figures"][0]["value"] == 4 and len(lp["sections"][0]["rows"]) == 9
          and lp["sections"][1]["title"] == "Weekly reviews" and lp["sections"][1]["rows"][0][3] == "Block Friday morning for the checklist.", o + o1)
    check("check-in: the instructions start the log with the agreed days off, use the shared log for the day and the week, and offer restart points without lowering the count", all(
        w in ci for w in ("mentor_log.py init --dir Mentors/year-plan --practice year-plan --start YYYY-MM-DD --rest sat,sun", "mentor_log.py checkin --dir Mentors/year-plan --practice year-plan",
                          "mentor_log.py review --dir Mentors/year-plan --practice year-plan", "mentor_run.py finish --run", "mentor_run.py page --own Mentors/year-plan/log-year-plan.json",
                          "A rest day never counts against anyone.", "A stop in a check-in.", "Read the day's words first.", "The days done stay.", "One change, not a list.", "This tool sends nothing.", "Nothing you answered is asked again."))
        and "--practice year-plan" in sm and "Days done: 2." in sm and "mentor_run.py finish --run <run file>" in sm)
    return skill


def write_examples(skill):
    for name in EXAMPLES:
        tmp = Path(tempfile.mkdtemp(prefix="yp-"))
        run, out, ok = drive(json.loads((EX / name / "transcript.json").read_text(encoding="utf-8")), Path(skill) / "scripts", tmp)
        print(name, "ok" if ok else "NOT OK\n" + out)
        shutil.copyfile(run, EX / name / "run.json")
        shutil.rmtree(tmp)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--write":
        write_examples(sys.argv[2])
