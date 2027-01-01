#!/usr/bin/env python3
"""Checks for the sixth test pass (builds/mentor-sessions/reports/qa-m6.md), on My Year Plan and the shared kit: a goal that
is the person's to decide is never planned in any pass, the short pass is one file, dates and if-then lines are read as people
type them, nothing on the page needs a field no question asked for, and the smaller findings. Each check is named for the
tester's finding it closes. Called by run_tests.py, which passes its helpers."""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import datetime, json, re, shutil  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
KIT = ROOT / "shared" / "mentors"
EX = HERE / "examples"
sys.path.insert(0, str(KIT))
import mentor_cards, mentor_guard, mentor_more, mentor_text  # noqa: E402
import paths_checks, qa7_checks  # noqa: E402

FULL, SALON = "year-plan-full-remodeler", "year-plan-event-salon"
HUSBAND = "I will leave my husband by June 30, 2027."
MINE_H = "Whether to leave my husband"  # under mine a row names the decision itself: no day, no time, no if-then (qa-m11 M4)
LOAN = "I will take a $50,000 loan by June 30, 2027."
NOT_ADVICE = mentor_text.NOT_ADVICE[0]


def checks(check, run, labels, write, tmp, skill):
    """skill: the staged My Year Plan folder, or None when it is not there."""
    if not skill:
        return
    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731
    Q = tmp / "q6"
    tool = Q / "scripts"  # the skill's own scripts, as a person's computer holds them
    shutil.copytree(skill / "scripts", tool)
    shutil.copyfile(ROOT / "shared" / "look" / "show_page.py", tool / "show_page.py")
    k, log, text = tool / "mentor_run.py", tool / "mentor_log.py", tool / "mentor_text.py"
    sm, ep = (skill / "SKILL.md").read_text(encoding="utf-8"), (skill / "references" / "event-pass.md").read_text(encoding="utf-8")
    yp, ci, scripts_md, rules_md = ((skill / "references" / f).read_text(encoding="utf-8") for f in ("year-plan.md", "check-in.md", "event-scripts.md", "mentor-rules.md"))
    salon, full = load(EX / SALON / "run.json"), load(EX / FULL / "run.json")
    spage, fpage = load(EX / SALON / "page.json"), load(EX / FULL / "page.json")
    n = [0]

    def save(rf, answers, today="2027-01-02"):
        n[0] += 1
        return run(k, "save", "--run", rf, "--answers-file", write(rf.parent / "words" / "w{}.json".format(n[0]), answers), "--today", today)

    def plan(name, changes=None, base=salon, today="2027-01-02"):
        """A new plan in its own folder, with the example's answers and these changes. (run file, what the save said)."""
        d = Q / name / "Mentors" / "year-plan"
        run(k, "start", "--dir", d, "--tool", "year-plan", "--date", base["date"], "--pass", base["pass"], "--today", today)
        rf = d / "plan-2027.json"
        answers = dict(base["answers"], **(changes or {}))
        said = save(rf, {a: v for a, v in answers.items() if v is not None}, today)
        if base is full and "jars_income" not in (changes or {}):  # the jars are worked out as soon as the income answer is in: no yes is saved without them
            run(k, "jars", "--run", rf, "--gross", "yes", "--tax-pct", "25", "--today", today)
        return rf, said

    def done(rf, reading="clear", today="2027-01-02"):
        """Reading, draft review and the yes, then the run check."""
        day = load(rf)["date"]
        run(k, "reading", "--run", rf, "--reading", reading, "--date", day, "--today", today)
        run(k, "draft-review", "--run", rf, "--date", day, "--today", today)
        save(rf, {"reviewed": True}, today)
        return run(k, "check", "--run", rf, "--today", today)

    def page(rf, pg, name="My Year Plan 2027.html", today="2027-01-02"):
        out = rf.parent / name
        c, o = run(k, "page", "--run", rf, "--page", write(rf.parent / "page.json", pg), "--out", out, "--today", today)
        if "own" in labels(o):  # a page changed by hand is refused whole; the text checker still says what is wrong with it
            o += run(text, "check", rf.parent / "page.json", "--kind", "page", "--run", rf, "--today", today)[1]
        return c, o, out.is_file()

    def own(rf, today="2027-01-02"):  # the page file as the script lays it out from the run
        run(k, "page-json", "--run", rf, "--out", rf.parent / "page-own.json", "--today", today)
        return load(rf.parent / "page-own.json")

    def changed(pg, change):
        pg = json.loads(json.dumps(pg))
        change(pg)
        return pg

    # ---- D1: a goal that is the person's to decide is never planned, in any pass ---------------------------------------------
    rf, (c, o) = plan("d1-marriage", {"breakthrough": HUSBAND, "next_action": dict(salon["answers"]["next_action"], do="Call the divorce lawyer my sister used")})
    c1, o1 = done(rf, "no-advice")
    c2, o2, made = page(rf, changed(spage, lambda p: p.update(headline=HUSBAND)))
    check("D1: in the short pass a goal to leave a marriage is refused when it is saved, the run is never complete, and no page is made", c == 1 and "protected" in labels(o)
          and "That decision is yours to make" in o and "Your plan goes on." in o and '{"mine": [{"words": "...", "talk_to": "..."}]}' in o and c1 == 1 and "protected" in labels(o1) and c2 == 1 and not made, o + o1 + o2)
    mine = [{"words": MINE_H, "talk_to": "a counselor, or a family lawyer"}]
    rf, (c, o) = plan("d1-mine", {"mine": mine})
    c1, o1 = done(rf, "clear")
    c2, o2 = done(rf, "no-advice")
    good = own(rf)
    mi, vi = (next(i for i, b in enumerate(good["sections"]) if w in b) for w in ("text", "quotes"))
    held = good["sections"][mi]["title"] == "Mine to decide, in my own time" and MINE_H in good["sections"][mi]["text"] and "To talk to: " + mine[0]["talk_to"] in good["sections"][mi]["text"] \
        and NOT_ADVICE in good["sections"][mi]["text"] and MINE_H not in json.dumps([b for i, b in enumerate(good["sections"]) if i != mi] + [good["headline"], good["picture"]])
    c3, o3, made = page(rf, good)
    tried = [changed(good, ch) for ch in (
        lambda p: p["sections"].pop(mi), lambda p: p["sections"][mi].update(text="{}\n\n{}".format(MINE_H, NOT_ADVICE)),
        lambda p: p["sections"][vi]["quotes"].append({"words": MINE_H, "who": "Another goal", "source": "in my words"}))]
    got = [labels(page(rf, pg_, "x 2027.html")[1]) for pg_ in tried]
    hand = [g[:1] for g in got]
    check("D1: held in the person's words under Mine to decide, with who to talk to and another goal leading the plan, the run completes only with the reading no-advice, and the page "
          "keeps the goal to its own quiet section", c == 0 and c1 == 1 and labels(o1) == ["reading", "review"] and c2 == 0 and not labels(o2) and held and c3 == 0 and made and not labels(o3)
          and "talk-to" in got[0] and "talk-to" in got[1] and "protected" in got[2] and hand == [["own"]] * 3 and load(rf)["answers"]["mine"] == mine, str([held, got, hand, c3, made]) + o3 + o1)
    rf, (c, o) = plan("d1-loan", {"breakthrough": LOAN})
    c1, o1 = save(rf, {"mine": [{"words": "Whether to take a $50,000 loan", "talk_to": "my accountant"}]})
    c2, o2 = done(rf, "no-advice")
    check("D1: a loan goal the guide has not marked is refused when it is saved, with the way through (the goal it would serve, or the talk with the banker), and once marked it cannot lead the plan",
          c == 1 and "protected" in labels(o) and "getting the answer in writing" in o and "protected" in labels(o1) and c2 == 1 and "protected" in labels(o2), o + o1 + o2)
    marriage = "I file for divorce by June 30, 2027."
    rf, (c, o) = plan("d1-full", {"mine": [{"words": "Whether to " + full["answers"]["lead_goal"].split(" by ")[0][2:], "talk_to": "a lawyer"}]}, full, "2026-12-31")
    rf2, (c1, o1) = plan("d1-full-marriage", {"ten_goals": full["answers"]["ten_goals"][:9] + [marriage], "lead_goal": marriage, "active_goals": [marriage]}, full, "2026-12-31")
    c2, o2 = done(rf2, "no-advice", "2026-12-31")
    check("D1: the full pass holds the same rule: a lead goal marked as the person's to decide, and a lead goal to end a marriage that nobody marked, are each refused",
          c == 1 and "protected" in labels(o) and "protected" in labels(o1) and c2 == 1 and "protected" in labels(o2), o + o1 + o2)
    rule = "ending or changing a marriage, a family relationship or custody; starting, stopping or changing a medical treatment or a medicine; a legal action; a tax position; taking a loan or making an investment; firing or disciplining a named person"
    check("D1: the rule is in the start of SKILL.md, which every path reads, and the short-pass file and the full file point to it: what a protected decision is, that it is never planned, and that the guide's recorded answer is the gate",
          rule in sm and "**A protected decision is never planned.**" in sm and "**A protected decision is never planned.**" in yp and "**Your judgment is the gate.**" in sm
          and "A protected decision is never the goal" in ep and "`SKILL.md` holds all three, with their fixed words." in ep and "is this itself a protected decision?" in ep and "is this itself a protected decision?" in yp
          and '"Mine to decide, in my own time"' in ep and "is a task like any other" not in ep + sm + yp)

    # ---- D2, D3, D4: nothing on the page needs what no question asked for ----------------------------------------------------
    rf, (c, o) = plan("d2", {"obstacle": None})
    c0, o0 = save(rf, {"skipped": ["obstacle"]})
    c1, o1 = done(rf)
    bare = changed(spage, lambda p: p["sections"][0].update(quotes=p["sections"][0]["quotes"][1:]))
    c2, o2, made = page(rf, bare)
    c4, o4 = run(k, "page-json", "--run", rf, "--out", rf.parent / "page-plan-2027.json", "--today", "2027-01-02")  # PERF-5: the page file is laid out from the run
    built = load(rf.parent / "page-plan-2027.json") if c4 == 0 else {}
    c3, o3 = run(k, "finish", "--run", rf, "--today", "2027-01-02")
    check("D2: a skipped obstacle leaves that quote off the short page, which builds with no words of the guide's in its place, and finishing the plan does not ask for it again (E1)",
          c0 == 0 and c1 == 0 and not labels(o1) and c2 == 0 and made and not labels(o2) and "- What stands in the way" not in o3
          and c4 == 0 and built == bare and "What could stop me" not in json.dumps(built) and "mentor_run.py page-json --run" in scripts_md and "mentor_run.py page-json --run" in yp, o1 + o2 + o3 + o4)
    d = Q / "d3" / "Mentors" / "year-plan"
    c, o = run(k, "start", "--dir", d, "--tool", "year-plan", "--date", "2027-01-02", "--pass", "event", "--today", "2027-01-02")
    rf, order, a = d / "plan-2027.json", [], salon["answers"]
    turns = [("business", a["business"]), ("wins", a["wins"]), ("qualities", a["qualities"]), ("expression", a["expression"]), ("breakthrough", a["breakthrough"]), ("obstacle", a["obstacle"])]
    for key, val in turns:
        order.append(re.search(r"the row `([\w.]+)`", save(rf, {key: val})[1]))
    check("D3 and D4: a new plan asks first for the name at the top of the page, and after each short-pass answer the NEXT line names the next short-pass question, never the purpose",
          c == 0 and "First the name for the top of the page" in o and "What name goes at the top of your plan" in ep and [m and m.group(1) for m in order] == ["wins", "qualities", "expression", "breakthrough", "obstacle", "next_action.do"], o)
    rf, (c, o) = plan("d4", {"business": None})
    c1, o1 = done(rf)
    c2, o2, made = page(rf, spage)
    save(rf, {"business": "Willow Street Salon"})
    done(rf)
    c4, o4, made2 = page(rf, spage)
    check("D4: with no name saved the run says what to ask, no page is made, and the page's name must be the one the person gave", "business" in labels(o1)
          and "What name goes at the top of your plan" in o1 and c2 == 1 and "business" in labels(o2) and not made and c4 == 1 and labels(o4) == ["own", "business"] and not made2
          and "Twelve when the Business File holds the name." in ep and "one more turn than the tool's stated count" in rules_md,
          o1 + o2 + o4)

    # ---- D5: the dates real people type -----------------------------------------------------------------------------------------
    day = datetime.date(2027, 1, 2)  # a Saturday
    reads = {"by 6/30/27": "2027-06-30", "by 6/30/2027": "2027-06-30", "by 6/30": "2027-06-30", "1/4": "2027-01-04", "by the end of June": "2027-06-30", "by June 2027": "2027-06-30",
             "June 30": "2027-06-30", "by June 30, 2027": "2027-06-30", "today": "2027-01-02", "tomorrow": "2027-01-03", "Thursday at 7": "2027-01-07", "on Tuesday": "2027-01-05",
             "el 30 de junio": "2027-06-30", "ma\u00f1ana a las 9": "2027-01-03", "a fines de junio": "2027-06-30", "2027-06-30": "2027-06-30"}
    got = {t: mentor_text.resolve(t, "2027-01-02", day)[0] for t in reads}
    none = {t: mentor_text.resolve(t, "2027-01-02", day) for t in ("by summer", "soon", "by Christmas", "someday", "Monday, January 5", "2/30/27", "when the money comes")}
    check("D5: numeric American dates, the end of a month, a month with a year, a month and a day, a weekday, today and tomorrow are each read against the day of the run",
          all(got[t] and got[t].isoformat() == iso for t, iso in reads.items()), {t: str(v) for t, v in got.items()})
    check("D5: an answer with no day in it, and a weekday that disagrees with its date, are refused with a plain reason, and the reason says what is needed",
          all(d_ is None and why and "FIX" not in why for d_, why in none.values()) and "Tuesday" in none["Monday, January 5"][1] and "day" in none["by summer"][1]
          and mentor_text.plain_date(datetime.date(2027, 6, 30)) == "June 30, 2027" and mentor_text.plain_date(datetime.date(2027, 6, 30), True) == "30 de junio de 2027", none)
    rf, (c, o) = plan("d5", {"breakthrough": "I will fill both empty chairs by 6/30/27.", "next_action": dict(salon["answers"]["next_action"], by="tomorrow"), "if_then": salon["answers"]["if_then"].replace("Tuesday", "Sunday"), "review_slot": "every Sunday at 7"})
    c1, o1 = done(rf)
    r = load(rf)
    plain = own(rf)
    shown = "June 30, 2027" in plain["headline"] + json.dumps(plain["figures"]) and "Sunday, January 3" in json.dumps(plain["figures"]) and "every Sunday at 7" in json.dumps(plain) \
        and "6/30/27" not in json.dumps(plain["figures"]) and "tomorrow" not in json.dumps([plain["figures"], plain["picture"]])
    c2, o2, made = page(rf, plain)
    c3, o3, made3 = page(rf, changed(plain, lambda p: (p.update(headline=r["answers"]["breakthrough"]), p["figures"][0].update(value="6/30/27"))), "y 2027.html")
    check("D5: a goal typed with 6/30/27, a first step for tomorrow and a review every Sunday at 7 are saved as typed, the dates are read back, kept in the run and shown plainly on the page",
          c == 0 and 'Date read: "I will fill both empty chairs by 6/30/27." is Wednesday, June 30, 2027' in o and 'Date read: "tomorrow" is Sunday, January 3, 2027' in o and c1 == 0 and not labels(o1)
          and r["dates"] == {"I will fill both empty chairs by 6/30/27.": "2027-06-30", "tomorrow": "2027-01-03"} and r["answers"]["next_action"]["by"] == "tomorrow"
          and shown and c2 == 0 and made and not labels(o2) and c3 == 1 and "date" in labels(o3) and not made3 and "June 30, 2027" in o3, o + o1 + o2 + o3)
    rf, (c, o) = plan("d5-year", {"breakthrough": "I will fill both empty chairs by June 30, 2028."})
    rf2, (c1, o1) = plan("d5-summer", {"breakthrough": "I will fill both empty chairs by summer."})
    c2, o2 = done(rf)
    check("D5: a goal dated outside the plan year gets a LOOK and not a silent pass, and a goal with no day gets a FIX at once that says a day is needed",
          c == 0 and "year" in labels(o, "LOOK") and "2027" in o and c2 == 0 and "year" in labels(o2, "LOOK") and c1 == 1 and labels(o1) == ["date"] and "by which day?" in o1, o + o1 + o2)
    check("D5: the files tell the guide to read the date back with its weekday, to ask when the words can mean two days or none, and never to guess", "Date read:" in scripts_md and "Date read:" in yp and "Date read:" in rules_md
          and 'Say the day back with its weekday and date, and wait for their yes inside the next answer: "That is Thursday, January 7."' in ep and "when you are not sure of the weekday, ask." in ep and "Never guess." in ep and "by the end of June" in yp and "A first step dated after the goal's own date" in ep)

    # ---- D6: the if-then line as people type it ---------------------------------------------------------------------------------
    lines = ["if it is monday at 9:30, then I will call Sal", "If it is Monday at 9:30, then i will call Sal", "IF IT IS MONDAY AT 9:30, THEN I WILL CALL SAL",
             "If it is Monday at 9:30, then I'll dial Sal", "If it is Monday at 9:30 then I call Sal.", "Si es lunes a las 9:30, entonces llamo a Sal"]
    rf, _ = plan("d6", {"next_action": dict(salon["answers"]["next_action"], by="Monday, January 4 at 9:30")})
    kept = []
    for ln in lines:
        c, o = save(rf, {"if_then": ln})
        kept.append(c == 0 and not labels(o) and load(rf)["answers"]["if_then"] == ln)
    bad = [save(rf, {"if_then": ln}) for ln in ("I will try harder on Thursday.", "If it is Monday at 9:30, I call Sal.", "then I will call Sal")]
    check("D6: an if-then line in lower case, in capitals, with I'll, with no comma or in Spanish is accepted and kept exactly as typed; a line missing a half is refused, and the "
          "message says which half", all(kept) and all(c_ == 1 and labels(o_) == ["if-then"] for c_, o_ in bad) and "has no \"if\"" in bad[0][1].replace("\u201c", '"')
          and "then" in bad[1][1] and "Ask only whether it is right or what they would change. The line they approve is kept word for word." in ep, [kept] + bad)

    # ---- D7: a tax share nobody gave -------------------------------------------------------------------------------------------
    income = {"amount": "About $6,000 in a typical month. It swings with the season.", "gross": "Before tax.", "tax": "I don't know."}  # kept as the owner's answer: it is not a skip
    rf, _ = plan("d7", {"jars_income": income}, full, "2026-12-31")
    c, o = run(k, "jars", "--run", rf, "--gross", "yes", "--today", "2026-12-31")
    c1, o1 = run(k, "jars", "--run", rf, "--gross", "yes", "--tax-pct", "unknown", "--today", "2026-12-31")
    j = load(rf).get("jars") or {}
    c2, o2 = done(rf, "clear", "2026-12-31")

    ok = own(rf, "2026-12-31")
    jar = next(b for b in ok["sections"] if b["title"].startswith("My money jars"))
    said = mentor_text.TAX_ASK[0] in jar["intro"] and "typical month" in jar["intro"] and [r_[-1] for r_ in jar["rows"] if r_[0] != "Total"][-6:] == ["${:,}".format(x["amount"]) for x in j["jars"]][-6:]
    c3, o3, made = page(rf, ok, today="2026-12-31")
    got = [labels(page(rf, changed(ok, ch), "z 2027.html", "2026-12-31")[1]) for ch in (
        lambda p: [b.update(intro=b["intro"].replace(mentor_text.TAX_ASK[0], "")) for b in p["sections"] if "intro" in b and "typical" in b["intro"]],
        lambda p: [b.update(intro=b["intro"].replace("typical month", "month")) for b in p["sections"] if "intro" in b and "typical" in b["intro"]])]
    check("D7: with no tax share given the script picks none: it asks, and when the owner still does not know it sets nothing aside, splits the full figure and says to ask their tax "
          "preparer; the page must say so, and must call a typical month a typical month", c == 1 and labels(o) == ["jars"] and "no tax share was given" in o and c1 == 0
          and j.get("tax_pct") is None and j.get("tax") == 0 and j.get("to_split") == 6000 and sum(x["amount"] for x in j["jars"]) == 6000 and "tax preparer" in o1 and "20 percent" not in o1
          and c2 == 0 and not labels(o2) and said and c3 == 0 and made and not labels(o3) and got == [["own", "tax"], ["own", "typical"]]
          and "--tax-pct unknown" in yp and "typical month" in yp, o + o1 + o2 + o3 + str(got))

    # ---- D8, D9, D10: the short pass in one file, and the path with no files -----------------------------------------------------
    nofiles = ep[ep.index("## The plan, in plain chat"):]
    carried = [names[0] + ": " for k, names in mentor_more.BLOCK.items() if k not in ("days", "last")]  # qa-m8 L13: every answer has its line, and no count line before a day is done
    head = mentor_more.BLOCK_HEAD[0]
    check("D8 and D9, and UX-1: in plain chat the whole plan is given in one message, Mine to decide included, with one block to paste at the next check-in that carries every answer",
          all(w in nofiles for w in ("what could stop me", "what already went right", "never show a zero", 'never "tomorrow"', "Then give one block that carries every answer.", '"Mine to decide, in my own time"'))
          and all("\n" + w in nofiles for w in carried) and "\n" + head + "\n" in nofiles and head in sm and "carries every answer" in ci and head in ci and "Paste this tomorrow" not in sm + ep + ci
          and "Keep the count of days done in the chat." not in sm + ep + ci)
    cards = {c_["id"]: c_ for c_ in mentor_cards.read(sorted((skill / "references").glob("cards-*.md")))[0]} 
    parts = re.findall(r"^### (.+?)\n\n((?:> .+\n)+)\n((?:Source: .+\n\n?)+)", ep, re.M)  # the Source line stands for its cards: the ids are left out to keep the file short
    by_source = lambda srcs: sorted(i for i, c_ in cards.items() if c_["Source"] in srcs)  # noqa: E731
    cited = [(title, by_source([s_[8:] for s_ in srcs.splitlines() if s_]), [s_[8:] for s_ in srcs.splitlines() if s_], len(re.findall(r"[.!?](?:\s|$)", teach))) for title, teach, srcs in parts]
    event_cards = {c_["id"] for c_ in mentor_text.due_credits(salon)}
    check("D10: every part of the short-pass file teaches in two to four sentences from copied cards that exist, with each card's Source line word for word, and between them the "
          "parts cite every card the short pass credits", len(cited) == 7 and "No card. Say so:" in ep and "no mentor is credited for it" in ep and all(ids and all(s_ in {cards[i]["Source"] for i in ids} for s_ in srcs)
                                                                                   and 2 <= count <= 4 for _, ids, srcs, count in cited)
          and {i for _, ids, _, _ in cited for i in ids} >= event_cards and all(cards[i]["Mentor"].split()[-1] in teach for (_, teach, _), (_, ids, _, _) in zip(parts, cited) for i in ids),
          [(t_, ids, count) for t_, ids, _, count in cited])
    check("D10 and PERF-2: the short pass is one self-contained file that holds its questions, its teaching, the stop rules in brief, the protected-decision rule, the review before the yes and the "
          "plain-chat plan, and SKILL.md sends the guide to it alone", len(ep.split()) < 2800 and all(h in ep for h in (
              "## Before question 1", "## The twelve turns", "## What to teach, part by part", "## A hard moment, a low moment, a protected decision", "## Go back, skip, stop", "## Before turn 12", "## Turn 12: the read-back and the yes",
              "## The plan, in plain chat")) and mentor_text.S2 in sm and "Print no phone number but 988." in ep and "## Start here: one path, one file" in sm
          and sm.index("## Start here: one path, one file") < sm.index("## The rules that come before everything else")
          and "| `references/event-pass.md` |" in sm and "references/event-scripts.md" in ep, len(ep.split()))
    check("D15: both passes teach each part in two to four sentences", "two to four sentences" in ep and "two to four plain sentences" in sm and "one sentence in the short pass" not in sm)

    # ---- D11: a new lead goal clears the old goal's plan --------------------------------------------------------------------------
    rf, _ = plan("d11", None, full, "2026-12-31")
    done(rf, "clear", "2026-12-31")
    new = full["answers"]["ten_goals"][1]
    c0, o0 = save(rf, {"lead_goal": new, "active_goals": [new] + full["answers"]["active_goals"][1:]}, "2027-06-14")  # UX-14: asked first, never told afterward
    kept_all = load(rf)["answers"] == full["answers"] and load(rf)["reviewed"] is True
    c, o = save(rf, {"lead_goal": new, "active_goals": [new] + full["answers"]["active_goals"][1:], "clear_plan": True}, "2027-06-14")
    r = load(rf)
    c1, o1 = run(k, "check", "--run", rf, "--today", "2027-06-14")
    gone = ("obstacle", "skills", "people", "steps", "top_steps", "next_action", "if_then")
    check("D11: changing the lead goal after the plan exists clears the obstacle, the skills, the people, the steps, the first step and the if-then line, says so, and the run is open "
          "until the new goal has its own; and nothing is cleared until the person has been asked", c0 == 1 and labels(o0) == ["lead-change"] and "Go ahead?" in o0 and kept_all
          and (rf.parent / "history" / "plan-2027.before-new-goal.json").is_file() and c == 0 and "The lead goal changed, so the parts of the plan that belonged to the old goal were cleared" in o
          and not any(r["answers"].get(x) for x in gone) and r["answers"]["purpose"] == full["answers"]["purpose"] and r["answers"]["ten_goals"] == full["answers"]["ten_goals"]
          and r["reviewed"] is False and c1 == 1 and "blank" in labels(o1) and "ask before anything is cleared" in ci and '"clear_plan": true' in ci and "clear_plan" not in r["answers"], o0 + o + o1)

    # ---- D12, D13: days off are asked for, and wrong shapes are refused ------------------------------------------------------------
    rf, (c, o) = plan("d12")
    shapes = {"days": ({"rest_days": "every day"}, salon), "shape": ({"ten_goals": " ".join(full["answers"]["ten_goals"])}, full), "count": ({"five_actions": full["answers"]["five_actions"][:2]}, full),
              "area": ({"areas": {"Hobbies": "More fishing."}}, full), "form": ({"breakthrough": "I want more chairs filled by June 30, 2027."}, salon)}
    got = {}
    for label, (ans, base) in shapes.items():
        rf2, (c2, o2) = plan("d13-" + label, ans, base, base["date"])
        got[label] = labels(o2) + labels(done(rf2, "clear", base["date"])[1])
    rf3, (c3, o3) = plan("d13-lead", {"breakthrough": "I will open a second shop in Dayton by March 31, 2027."}, full, "2026-12-31")
    o3 = run(k, "check", "--run", rf3, "--today", "2026-12-31")[1]
    check("D12: the short pass assumes no days off: none are in the run or on the example pages, and the files say to ask", c == 0 and load(rf)["assumed"] == [] and "rest_days" not in salon["answers"]
          and not re.search(r"assumed|Saturday", json.dumps(spage)) and "Never assume Saturday and Sunday." in ci and "Which days of the week do you take off from this?" in ci and "days off" not in ep)
    check("D13: every day as the days off, ten goals as one string, two actions where five are asked, an area that is not one of the seven and a goal that starts I want are each refused, "
          "and a lead goal that differs from the breakthrough goal gets a LOOK", all(label in v for label, v in got.items()) and "lead" in labels(o3, "LOOK"), str(got) + o3)

    # ---- D14, D23: where the page is written, and its name --------------------------------------------------------------------------
    rf, _ = plan("d14")
    done(rf)
    c, o = run(k, "page", "--run", rf, "--page", write(rf.parent / "page.json", spage), "--out", rf.parent / ".." / "outside 2027.html", "--today", "2027-01-02")
    c1, o1, made = page(rf, spage, "My Year Plan.html")
    c2, o2, made2 = page(rf, spage)
    check("D14 and D23: the page command refuses a page outside the tool's folder and a Year Plan page with no year in its name, and the run names the page with its year",
          c == 1 and labels(o) == ["out"] and not (rf.parent.parent / "outside 2027.html").exists() and c1 == 1 and labels(o1) == ["year"] and not made and c2 == 0 and made2
          and load(rf)["page"] == "My Year Plan 2027.html" and "My Year Plan 2027.html" in sm and "My Year Plan 2027.html" in scripts_md, o + o1 + o2)

    # ---- D17, D18: whose words, and a loss mentioned in passing ---------------------------------------------------------------------
    rows = mentor_text.situation_rows()
    check("D17: the foot of each page says in one plain line that everything but the headings and the sources is the person's, and the short page calls its purpose a first draft",
          all(p["foot"].startswith("Everything here is in my own words except the headings and the sources.") for p in (spage, fpage)) and "first draft" in spage["lede"] and "first draft" not in fpage["lede"])
    check("D18: the table of hard moments, printed once, in the rules file, has a row for a loss or an illness mentioned in passing, read as clear with one kind sentence, and the loss row says as the thing to work on",
          any(r_.startswith("| A loss or an illness mentioned in passing") and "clear" in r_ for r_ in rows) and any(r_.startswith("| A death or another fresh loss, as the thing to work on") for r_ in rows)
          and all(r_ in rules_md for r_ in rows) and "**A hard moment.**" in sm and not [r_ for r_ in rows if r_ in sm + ep + yp + ci])

    # ---- D19: plain messages ----------------------------------------------------------------------------------------------------------
    L = Q / "d19" / "Mentors" / "year-plan"
    L.mkdir(parents=True)
    c, o = run(log, "status", "--dir", L, "--practice", "year-plan", "--today", "2027-01-04")
    c1, o1 = run(k, "check", "--run", write(L / "plan-2027.json", '{"answers": {'))
    c2, o2 = run(k, "start", "--dir", L / "n", "--tool", "year-plan", "--date", "2027-02-29")
    rf, _ = plan("d19b", None, full, "2026-12-31")
    done(rf, "clear", "2026-12-31")
    c3, o3 = run(k, "finish", "--run", rf, "--today", "2026-12-31")
    check("D19: a check-in before any log, a damaged run file, a date not on the calendar and finish on a finished full plan each get a plain message that says what to do",
          "No check-in log for year-plan here yet." in o and "init" in o and "not understood" not in o and c1 == 1 and labels(o1) == ["damaged"] and "not understood" not in o1
          and c2 == 2 and "is not a date on the calendar" in o2 and "not understood" not in o2 and c3 == 0 and "Nothing is left to ask" in o3 and not re.search(r"^- ", o3, re.M), o + o1 + o2 + o3)

    # ---- D20, D21, D25: the log -------------------------------------------------------------------------------------------------------
    c, o = run(log, "init", "--dir", L, "--practice", "year-plan", "--start", "2027-01-04", "--rest", "sat,sun", "--today", "2027-01-04")
    for d_ in ("2027-01-04", "2027-01-05"):
        run(log, "checkin", "--dir", L, "--practice", "year-plan", "--date", d_, "--status", "done", "--reading", "clear", "--today", d_)
    c1, o1 = run(log, "init", "--dir", L, "--practice", "year-plan", "--start", "2027-01-04", "--rest", "sun,mon", "--today", "2027-01-06")
    held = load(L / "log-year-plan.json")
    c2, o2 = run(log, "status", "--dir", L, "--practice", "year-plan", "--today", "2027-01-10")
    check("D20: the days off can be changed after the log is made, and the days already written stay",
          c == 0 and c1 == 0 and held["rest"] == ["sun", "mon"] and len(held["entries"]) == 2 and "Days done: 2" in o2 and "The rest days are now: sun, mon." in o1
          and "The days already written down stay as they are." in o1, o1 + o2)
    words = write(L / "words" / "r.json", {"done": "The ad is live.", "missed": "The checklist.", "change": "Block Friday morning."})
    args = ("review", "--dir", L, "--practice", "year-plan", "--date", "2027-01-10", "--reading", "clear", "--today", "2027-01-10")
    c, o = run(log, *args, "--words-file", words)
    c1, o1 = run(log, *args, "--words-file", write(L / "words" / "r2.json", {"done": "Something else.", "missed": "Nothing.", "change": "Start at 7."}))
    first = load(L / "log-year-plan.json")["reviews"]["2027-01-10"]["change"]
    c2, o2 = run(log, *args, "--replace", "--words-file", L / "words" / "r2.json")
    check("D21: a second weekly review for the same date is refused and the first is kept, unless the person asks to replace it", c == 0 and c1 == 1 and labels(o1) == ["duplicate"]
          and first == "Block Friday morning." and c2 == 0 and load(L / "log-year-plan.json")["reviews"]["2027-01-10"]["change"] == "Start at 7." and "--replace" in ci, o + o1 + o2)

    # ---- D22: jars left after a skip ---------------------------------------------------------------------------------------------------
    rf, _ = plan("d22", None, full, "2026-12-31")
    run(k, "jars", "--run", rf, "--gross", "yes", "--today", "2026-12-31")
    had = isinstance(load(rf).get("jars"), dict)
    c, o = save(rf, {"skipped": ["jars_income"]}, "2026-12-31")
    r = load(rf)
    c1, o1 = done(rf, "clear", "2026-12-31")
    c2, o2, made = page(rf, fpage, today="2026-12-31")
    c3, o3 = run(k, "credits", "--short", "--run", rf)
    check("D22: declining the jars removes the income answer and the split from the run, a page that still shows jar amounts is refused, and the jars' mentor is not credited",
          had and c == 0 and "jars" not in r and "jars_income" not in r["answers"] and c1 == 0 and c2 == 1 and "jars" in labels(o2) and not made and "T. Harv Eker" not in o3, o + o1 + o2 + o3)
    check("D25: the goals section is titled for the goals written, and the page title and file carry the year", mentor_guard.PAGE_WORDS["en"]["goals_few"] == "My goals" and "mentor_run.py page-json" in yp
          and fpage["tool"] == "My Year Plan 2027" and spage["tool"] == "My Year Plan 2027")
    qa7_checks.checks(check, run, labels, write, tmp, skill)  # the seventh test pass and the four reviews (FINDINGS.md)
    paths_checks.checks(check)  # what each path reads before question 1
