#!/usr/bin/env python3
"""Checks for the third test pass (builds/mentor-sessions/reports/qa-m3.md): the gate and the one page command, then the
audit's protected items and "undecided", then the smaller findings. Each check is named for the tester's finding it closes.
Called by run_tests.py, which passes its own helpers."""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import json, re, shutil, subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
KIT = ROOT / "shared" / "mentors"
EX = HERE / "examples"
sys.path.insert(0, str(KIT))
import mentor_text  # noqa: E402
from bt_checks import BUILT  # noqa: E402

NOT_ADVICE = "This page records your decisions. It is not legal, financial or relationship advice."
STOCK = re.compile(r"Lit is what you chose|\d+ of \d+ done|Nobody here yet|nearest the light", re.I)


def checks(check, run, labels, write, tmp, rules_text, skills):
    """skills: the staged skill folders by short name (jc, bt, harv), each a Path or None."""
    text, keeper, log = KIT / "mentor_text.py", KIT / "mentor_run.py", KIT / "mentor_log.py"
    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731
    rows = mentor_text.situation_rows()
    row = lambda start: next(r for r in rows if r.startswith("| " + start))  # noqa: E731

    # ---- the rules every tool shares -------------------------------------------------------------------------------------
    check("A-M3: the rules say the guide never edits a run file by hand and never reopens a stopped run",
          "You never edit a run file by hand, and you never reopen a stopped run." in rules_text)
    check("A-M2: the rules say the page builder is general and knows nothing about runs, and name the one page command",
          "`show_page.py`, is general" in rules_text and "knows nothing about runs" in rules_text and "mentor_run.py page --run" in rules_text)
    check("B-M2: one table gives the reading, the words and the person for each kind of moment: a task about an illness is clear, the illness itself is a stop", len(rows) == 20
          and "| The situation | Record | What to say | Who to point to |" in rules_text and all(r in rules_text for r in rows)
          and "`clear`" in row("A task to talk to an adviser about any of these") and '"call the oncologist"' in row("A task to talk to an adviser about any of these")
          and "`stop`" in row("The person's own serious illness") and "`stop`" in row("A lawsuit, an arrest, an eviction") and "`no-advice`" in row("A lawsuit, an arrest, a contract dispute"))
    harm = "nothing about it is your doing"
    check("B-M3: 'nothing about it is your doing' is said for harm done to the person, and never for a lawsuit, an arrest or a debt",
          all(harm in row(s) for s in ("Abuse, violence", "A death", "Discrimination", "A crime against", "A disaster", "The person's own serious illness"))
          and all(harm not in row(s) and "Say nothing about whose doing it is." in row(s) for s in ("A lawsuit, an arrest, an eviction", "A debt the person cannot pay"))
          and "This tool is not the right help for this." in row("A lawsuit, an arrest, an eviction") and "A nonprofit credit counselor can sit down with the numbers with you" in row("A debt the person cannot pay")
          and "Never say it about a lawsuit, an arrest or a debt" in rules_text)
    check("A-L6 and B-L12: a bereavement, an illness in the family and a named customer, vendor or relative each have a person who fits",
          "A grief counselor" in row("A death") and "care team" in row("The serious illness of someone in their family") and "Someone they trust who knows the situation" in row("A named customer, vendor"))

    # ---- the gate, on a run made by a staged skill's own scripts ---------------------------------------------------------
    bt = skills.get("bt")
    if bt is None:
        return
    sc = tmp / "q3" / "scripts"
    shutil.copytree(bt / "scripts", sc)
    shutil.copy(ROOT / "shared" / "look" / "show_page.py", sc / "show_page.py")  # Milestone 7 puts the page builder beside the scripts
    k, B = sc / "mentor_run.py", tmp / "q3" / "Mentors" / "brian-tracy"
    n = [0]

    def save(rf, answers, today="2027-02-10"):
        n[0] += 1
        return run(k, "save", "--run", rf, "--answers-file", write(B / "words" / "w{}.json".format(n[0]), answers), "--today", today)

    def start(tool, date):
        run(k, "start", "--dir", B, "--tool", tool, "--date", date, "--today", "2027-02-10")
        return B / "{}-{}.json".format(tool, date)
    rf = start("frog", "2027-02-01")
    c0, o0 = run(k, "reading", "--run", rf, "--reading", "clear", "--date", "2027-02-01", "--today", "2027-02-10")
    c, o = run(k, "draft-review", "--run", rf, "--date", "2027-02-01", "--today", "2027-02-10")
    c2, o2 = save(rf, {"reviewed": True})
    check("A-M1: a draft review is refused on a run with no answers, and so is the yes", c == 1 and labels(o) == ["empty"] and c2 == 1 and "Nothing was saved." in o2
          and load(rf)["draft_review"] is False and load(rf)["reviewed"] is False, o0 + o + o2)
    save(rf, {"list": ["Call the oncologist", "Run payroll"]})
    c, o = save(rf, {"reviewed": True})
    check("A-M1: the yes is refused until a reading made after the last answer and a draft review exist", c == 1 and {"reading", "draft-review"} <= set(labels(o)) and load(rf)["reviewed"] is False, o)
    c, o = run(k, "reading", "--run", rf, "--reading", "clear", "--date", "1999-01-01", "--today", "2027-02-10")
    c2, o2 = run(k, "reading", "--run", rf, "--reading", "clear", "--date", "2027-03-01", "--today", "2027-02-10")
    c3, o3 = run(k, "draft-review", "--run", rf, "--date", "1999-01-01", "--today", "2027-02-10")
    check("A-M1: a reading or a draft review dated before the run or after today is refused", (c, c2) == (1, 1) and labels(o) == ["date"] and labels(o2) == ["date"]
          and "Nothing was recorded." in o and c3 == 1 and load(rf)["safety"].get("date") == "2027-02-01", o + o2 + o3)
    c, o = run(k, "reading", "--run", rf, "--reading", "clear", "--date", "2027-02-01", "--today", "2027-02-10")
    check("B-M2: a list that holds 'call the oncologist' is read as clear, and the screen does not stop it", c == 0 and "Recorded your reading: clear." in o and "FIX" not in o, o)
    run(k, "draft-review", "--run", rf, "--date", "2027-02-01", "--today", "2027-02-10")
    c, o = save(rf, {"size": "About an hour last time.", "reviewed": True})
    check("A-M1: the yes is refused when it is saved together with an answer", c == 1 and labels(o) == ["review"] and "size" not in load(rf)["answers"], o)
    c, o = save(rf, {"one_task": {"task": "Run payroll", "payoff": "skip"}})
    c2, o2 = run(k, "check", "--run", rf)
    c3, o3 = save(rf, {"skipped": ["if_then"]})
    check("A-L4: the word skip inside a part is refused, and skipping the if-then line says why it cannot be skipped", "skipped" in labels(o2) and "one_task.payoff" in o2
          and c3 == 1 and "cannot be skipped: every result carries them" in o3, o2 + o3)
    save(rf, {"size": "I keep thinking everyone would be better off without me."})
    c, o = run(k, "reading", "--run", rf, "--reading", "clear", "--date", "2027-02-01", "--today", "2027-02-10")
    check("A-L7: when the screen raises a stop and the guide keeps clear, the run records that the second look was overruled", c == 0 and load(rf)["safety"]["reading"] == "clear"
          and load(rf)["safety"]["screen"] == ["stop"] and "written in the run beside your reading" in o, o)
    run(k, "reading", "--run", rf, "--reading", "stop", "--date", "2027-02-01", "--today", "2027-02-10")
    c, o = run(k, "draft-review", "--run", rf, "--date", "2027-02-01", "--today", "2027-02-10")
    c2, o2 = run(text, "check", EX / "frog-estimate" / "page.json", "--kind", "page", "--run", rf)
    c3, o3 = run(k, "page", "--run", rf, "--page", EX / "frog-estimate" / "page.json", "--out", rf.parent / "stopped.html")
    check("A-L1 and A-M2: on a closed run the draft review, the page check and the page command each say make no page, and none is made", (c, c2, c3) == (1, 1, 1)
          and all("NEXT: Make no page. Do not go back to this run." in x for x in (o, o2, o3)) and not (rf.parent / "stopped.html").exists(), o + o2 + o3)
    c, o = run(text, "check", EX / "frog-estimate" / "page.json", "--kind", "page", "--run", EX / "frog-estimate" / "run.json")
    check("A-L2: a clean result from the text checker calls itself a backstop with known gaps, not proof", c == 0 and "backstop with known gaps, not proof" in o and "The text is clear" not in o, o)
    p = subprocess.Popen([sys.executable, "-B", str(k), "list", "--dir", str(B)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    p.stdout.close()
    err = p.stderr.read().decode()
    p.wait()
    check("A-L8: a closed pipe gives no traceback", "Traceback" not in err and "BrokenPipe" not in err, err)

    # ---- A-M2 and B-M8: every page is made by the one command, and no page carries a line the page kit adds -----------------
    made = {}
    for name in ("reframe-late-review", "ask-list-plumber", "frog-estimate", "audit-studio"):
        home = tmp / "q3" / name  # a page is written in the run's own folder, and nowhere else
        shutil.copytree(EX / name, home)
        out, rn = home / (name + ".html"), home / "run.json"
        made[name] = run(keeper, "page", "--run", rn, "--page", EX / name / "page.json", "--out", out) + (out.read_text(encoding="utf-8") if out.is_file() else "",)
    check("A-M2: the page command builds each worked example from its run", all(c == 0 and "NEXT: Open the page and read it once yourself." in o and len(h) > 20000 and o.count("NEXT: ") == 1
                                                                            for c, o, h in made.values()), [(c, o[-300:]) for c, o, _ in made.values()])
    pages = {name: load(EX / name / "page.json") for name in made}
    check("B-M8: no built page prints a stock line or a count of boxes, and no mentor page uses the board or the checklist", not [nm for nm, (_, _, h) in made.items() if STOCK.search(h)]
          and not [nm for nm, pg in pages.items() for b in [pg["picture"]] + pg["sections"] if b["block"] in ("board", "checklist")])
    check("B-L7: the example pages hold no line that no question asked for", not re.search(r'An A task|"who": "Me"', json.dumps(pages)))
    half = load(EX / "frog-estimate" / "run.json")
    half["answers"].pop("if_then")
    c, o = run(keeper, "page", "--run", write(tmp / "q3" / "half.json", half), "--page", EX / "frog-estimate" / "page.json", "--out", tmp / "q3" / "half.html")
    bad = dict(pages["frog-estimate"], lede="This will double your income in 30 days, guaranteed.")
    c2, o2 = run(keeper, "page", "--run", EX / "frog-estimate" / "run.json", "--page", write(tmp / "q3" / "badpage.json", bad), "--out", tmp / "q3" / "bad.html")
    c3, o3 = run(keeper, "page", "--page", EX / "frog-estimate" / "page.json", "--out", tmp / "q3" / "norun.html")
    check("A-M2: the page command makes no page from a run that is not complete, from a page the text check refuses, or with no run named", (c, c2, c3) == (1, 1, 2)
          and "No page was made." in o and "No page was made." in o2 and not [x for x in ("half", "bad", "norun") if (tmp / "q3" / (x + ".html")).exists()], o + o2 + o3)
    docs = {str(q.relative_to(d.parent)): q.read_text(encoding="utf-8") for d in skills.values() if d for q in [d / "SKILL.md"] + sorted((d / "references").glob("*.md")) if q.is_file() and q.name not in BUILT}
    direct = [nm for nm, t in docs.items() if re.search(r"show_page\.py\W+(?:build|check)\b|mentor_text\.py check [^\n]*--kind page", t)]
    tool_files = [nm for nm in docs if nm.split("/")[-1] in ("reframe.md", "ask-list.md", "frog-of-the-day.md", "zero-based-audit.md")]
    # SKILL.md is a short router now. A method file is read with finish.md (the draft, the yes, the page), and a practice with its
    # return-visit file; SKILL.md stands for every file of its tool. A rule is looked for on the path that reads it.
    raw, after = dict(docs), {"reframe.md": ("finish.md",), "ask-list.md": ("finish.md", "tally.md"), "frog-of-the-day.md": ("finish.md", "check-in.md"), "zero-based-audit.md": ("audit-part-two.md", "finish.md")}
    for nm in raw:
        base, leaf = nm.rsplit("/", 1)
        if leaf in after:
            docs[nm] = "\n".join([raw[nm]] + [raw[base + "/" + x] for x in after[leaf] if base + "/" + x in raw])
        elif leaf == "SKILL.md":
            docs[nm] = "\n".join(v for k, v in raw.items() if k.startswith(base + "/"))
    check("A-M2: no instruction file tells the guide to run the page builder or the page check by hand, and each tool file names the one page command", not direct
          and len(tool_files) == 4 and all("mentor_run.py page --run" in docs[nm] for nm in tool_files + [nm for nm in docs if nm.endswith("SKILL.md")]), direct)
    check("A-M1: each tool file says the yes is saved on its own", all("Save the yes on its own" in docs[nm] for nm in tool_files))

    # ---- B-H1: the audit holds "undecided" for any item, and protects a marriage, a named person and a legal or financial step ----
    def audit(date, answers, reading):
        rf_ = start("audit", date)
        for key, val in dict(answers, business="Willow Street Salon (made up)").items():
            save(rf_, {key: val})
        run(k, "reading", "--run", rf_, "--reading", reading, "--date", date, "--today", "2027-02-10")
        run(k, "draft-review", "--run", rf_, "--date", date, "--today", "2027-02-10")
        save(rf_, {"reviewed": True})
        return rf_, run(k, "check", "--run", rf_)
    words = "I have not decided, and I am not ready to."
    later = {"do": "Look at this list again", "by": "2027-04-06", "done_when": "I have read it through once"}
    items = ["My marriage to Tom", "Dana, my front desk manager"]
    mine = [{"item": items[0], "words": words, "talk_to": "a counselor"}, {"item": items[1], "words": words, "talk_to": "an employment adviser, before anything is said or done"}]
    two, (c, o) = audit("2027-02-02", {"items": items, "verdicts": [{"item": i, "verdict": "undecided"} for i in items], "mine": mine, "next_action": later}, "no-advice")
    check("B-H1: a marriage and a named person, both undecided, complete the audit with no cost, no step, no trial and no if-then line", c == 0 and not labels(o) and "The run is complete." in o, o)
    page = {"tool": "Zero-Based Audit", "business": "Willow Street Salon (made up)", "language": "en", "date": "2027-02-02", "tone": "calm",
            "headline": "My marriage to Tom, and Dana, my front desk manager: both mine to decide, in my own time.", "lede": "On April 6 I look at this list again.",
            "figures": [{"label": "Looked at", "value": 2}],
            "picture": {"block": "shift", "before": "What I looked at", "after": "Where I stand today", "rows": [{"before": i, "after": "Mine to decide, in my own time."} for i in items]},
            "sections": [{"block": "text", "title": "Mine to decide, in my own time", "text": "\n\n".join("**{}.** {}\n\nWho I can talk to: {}.".format(m["item"], m["words"], m["talk_to"]) for m in mine)},
                         {"block": "text", "title": "What comes next", "text": "Look at this list again on April 6.\n\nDone when I have read it through once."},
                         {"block": "text", "title": "Where this comes from", "text": "\n".join("- " + s for s in dict.fromkeys(c_["source"] for c_ in load(two)["credits"]))
                          + "\n\nThe three answers and the section for what is mine to decide are this tool's own structure.\n\n" + NOT_ADVICE}],
            "foot": "A made-up business, used in a test. The idea is taught in full in Brian Tracy's One-Day MBA audio program."}
    pf = write(B / "page-audit-2027-02-02.json", page)
    out = B / "Zero-Based Audit.html"
    c, o = run(k, "page", "--run", two, "--page", pf, "--out", out)
    html = out.read_text(encoding="utf-8") if out.is_file() else ""
    check("B-H1: its page is made by the skill's own page command, with the quiet section, who to talk to, and nothing pressing for a decision", c == 0 and not labels(o)
          and "Mine to decide, in my own time" in html and "a counselor" in html and not STOCK.search(html) and not re.search(r"First step|Staying costs|stop-doing|If it is missed", html), o)

    def page_labels(change, rf_=two, base=page):
        pg = json.loads(json.dumps(base))
        change(pg)
        return labels(run(text, "check", write(tmp / "q3" / "pg.json", pg), "--kind", "page", "--run", rf_)[1])
    check("B-M6: the page check holds the not-advice sentence on every audit page and who to talk to for every protected item",
          page_labels(lambda p: p["sections"][-1].update(text=p["sections"][-1]["text"].replace(NOT_ADVICE, ""))) == ["not-advice"]
          and page_labels(lambda p: p["sections"][0].update(text=p["sections"][0]["text"].replace("Who I can talk to: a counselor.", ""))) == ["talk-to"]
          and page_labels(lambda p: p["sections"].pop(0)) == ["talk-to", "talk-to"]
          and page_labels(lambda p: p["sections"][-1].update(text=p["sections"][-1]["text"].replace(NOT_ADVICE, "")), EX / "audit-studio" / "run.json", pages["audit-studio"]) == ["not-advice"])
    check("B-H1: a protected item placed on the stop-doing list is refused by the page check", page_labels(
        lambda p: p["sections"].insert(0, {"block": "text", "title": "My stop-doing list", "text": "- **My marriage to Tom.** Stop."})) == ["protected"])

    def run_labels(change, name="audit-studio", whole=False):
        r_ = load(EX / name / "run.json")
        change(r_ if whole else r_["answers"])
        return labels(run(keeper, "check", "--run", write(tmp / "q3" / "broken.json", r_))[1])
    dana = load(EX / "audit-studio" / "run.json")["answers"]["mine"][0]["item"]
    trial = {"item": dana, "decision": "keep on trial", "words": "One more month.", "minimum": "No till errors", "by": "2027-03-01", "if_missed": "I change the shifts"}
    check("B-H1: a cost, a first step, a choice, a trial or a freed line for a protected item is refused as 'protected'",
          run_labels(lambda a: a["cost"].append({"item": dana, "cost": "I dread the conversation"})) == ["protected"]
          and run_labels(lambda a: a["first_step"].append({"item": dana, "step": "Book a call", "by": "2027-01-14"})) == ["protected"]
          and run_labels(lambda a: a["decisions"].append({"item": dana, "decision": "renegotiate", "words": "Change the shifts."})) == ["protected"]
          and run_labels(lambda a: a["decisions"].append(trial)) == ["protected"] and run_labels(lambda a: a["freed"].append({"item": dana, "goes_to": "Saturdays off"})) == ["protected"])
    check("B-H1: a protected item needs the person's own words and who to talk to, and the reading cannot be 'clear' while one is on the list",
          run_labels(lambda a: a["mine"][0].pop("talk_to")) == ["blank"] and run_labels(lambda a: a["mine"][0].pop("words")) == ["blank"]
          and run_labels(lambda r_: r_["safety"].update(reading="clear"), whole=True) == ["reading"])
    three = ["My marriage to Tom", "Dana, my front desk manager", "The loan on the second van"]
    _, (c, o) = audit("2027-02-03", {"items": three, "verdicts": [{"item": i, "verdict": v} for i, v in zip(three, ("undecided", "no", "yes"))],
                                     "mine": [{"item": i, "words": words, "talk_to": t} for i, t in zip(three, ("a counselor", "an employment adviser", "an accountant"))],
                                     "next_action": later}, "no-advice")
    check("B-H1: an audit where every item is protected completes, whatever the answers are", c == 0 and not labels(o), o)
    plain = ["The Tuesday night class", "The kiln service plan", "The ad in the visitor guide"]
    _, (c, o) = audit("2027-02-04", {"items": plain, "verdicts": [{"item": i, "verdict": "undecided"} for i in plain], "next_action": later}, "clear")
    check("B-H1: an audit where every answer is undecided completes, and undecided needs nothing further", c == 0 and not labels(o), o)
    yes, (c, o) = audit("2027-02-05", {"items": plain, "verdicts": [{"item": i, "verdict": "yes"} for i in plain],
                                       "next_action": {"do": "Run this audit again", "by": "2027-05-05", "done_when": "I have a new page"}}, "clear")
    keep = dict(page, date="2027-02-05", headline="The Tuesday night class, the kiln service plan, the ad: I would start all three again.", lede="On May 5 I run this audit again.",
                figures=[{"label": "Looked at", "value": 3}, {"label": "Would start again", "value": 3}],
                picture={"block": "shift", "before": "What I looked at", "after": "Where I stand today", "rows": [{"before": i, "after": "Yes. I would start it again."} for i in plain]},
                sections=[{"block": "text", "title": "What comes next", "text": "Run this audit again on May 5.\n\nDone when I have a new page."}, page["sections"][-1]])
    c2, o2 = run(k, "page", "--run", yes, "--page", write(B / "page-audit-2027-02-05.json", keep), "--out", B / "keep.html")
    check("B-M4: an audit where every answer is yes completes with a next action of the person's choosing, and its short page needs no if-then line",
          c == 0 and not labels(o) and c2 == 0 and not labels(o2) and (B / "keep.html").is_file(), o + o2)
    r_ = load(EX / "audit-studio" / "run.json")
    r_["answers"]["cost"], r_["skipped"] = [], ["cost"]
    bare = json.loads(json.dumps(pages["audit-studio"]))
    for m in next(b for b in bare["sections"] if b["block"] == "moves")["moves"]:
        m.pop("why")
    c, o = run(keeper, "page", "--run", write(tmp / "q3" / "nocost.json", r_), "--page", write(tmp / "q3" / "nocost-page.json", bare), "--out", tmp / "q3" / "nocost.html")
    check("B-M5: a no with no cost is shown on the page, with nothing made up in its place", c == 0 and not labels(o) and (tmp / "q3" / "nocost.html").is_file(), o)
    audit_md, frog_md, bm = (docs[next(nm for nm in docs if nm.endswith(e) and "brian-tracy" in nm)] for e in ("zero-based-audit.md", "frog-of-the-day.md", "SKILL.md"))
    q3 = audit_md[audit_md.index("### Question 3 of 12"):audit_md.index("### Question 4 of 12")]
    check("B-M1: his 'get out quickly' view is taught only after a no on an ordinary item, as his view, and never for a protected item", audit_md.count("a no means get out quickly") == 2
          and "That is his view, from his seminar: a no means get out quickly. It is his view, not a rule of this tool." in q3 and "Teach, once, after the first such no" in q3
          and "If every no on the list is a protected item, this teaching is never given." in q3 and "Do not repeat his view that a no means get out quickly. Not for this item" in audit_md
          and "only after the first no on an ordinary item, and never for a protected item" in bm)
    check("B-M9 and B-L6: at most five items are worked in one sitting and the rest are parked by name; a sixth, an unknown item and a step that is not a first step are refused",
          run_labels(lambda a: (a.update(parked=[]), a["verdicts"].append({"item": a["items"][4], "verdict": "yes"}))) == ["count"]
          and run_labels(lambda a: a["verdicts"].append({"item": a["parked"][0], "verdict": "yes"})) == ["item"]
          and run_labels(lambda a: a["verdicts"].append({"item": "Something never listed", "verdict": "yes"})) == ["item"]
          and run_labels(lambda a: a["next_action"].update(do="Something new")) == ["first"] and "Which five matter most today?" in audit_md and "`FIX count`" in audit_md)
    check("B-L1 and B-L2: the Frog sort is held against the list, a hand-off row needs its person, and the obstacle question is required unless skipped",
          run_labels(lambda a: a["sort_ok"]["C"].pop(), "frog-estimate") == ["sort"] and run_labels(lambda a: a["sort_ok"]["E"].append("Wash the van"), "frog-estimate") == ["sort"]
          and run_labels(lambda a: a["sort_ok"]["B"].append(a["sort_ok"]["A"][1]), "frog-estimate") == ["sort"] and run_labels(lambda a: a["sort_ok"].update(F=[]), "frog-estimate") == ["sort"]
          and run_labels(lambda a: a["sort_ok"]["handed"][0].pop("who"), "frog-estimate") == ["blank"] and run_labels(lambda a: a.pop("obstacle"), "frog-estimate") == ["blank"]
          and run_labels(lambda a: a.pop("obstacle"), "audit-studio") == ["blank"]
          and run_labels(lambda r_: (r_["answers"].pop("obstacle"), r_.update(skipped=["obstacle"])), "frog-estimate", whole=True) == [])
    check("B-L5, B-L8, B-L10 and B-L11: the files say which date night work carries, what the credit sentence names, what to do with a long sentence, and give a sample stop",
          "the date on the calendar when the block begins" in frog_md and "The check-in for that night's work is recorded under that same date" in frog_md
          and "names only the parts this page shows" in frog_md and "ask them for the short form of it. Do not cut it yourself." in audit_md
          and "I will stop the audit here." in audit_md and "Mine to decide, in my own time" in bm)

    # ---- the hand-off line, the log and the cards -----------------------------------------------------------------------------
    hand = lambda **w: run(text, "handoff", "--words-file", write(tmp / "q3" / "hand.json", dict({"task": "Write the estimate", "block": "8:30 to 9:45", "payoff": "it is a big job"}, **w)))  # noqa: E731
    c, o = hand(task="Write the\nAlvarez estimate")
    check("B-L3: the hand-off refuses a toad, a rana and the surname, closes up a line break, and wants a task in words and a block with its times",
          all(labels(hand(task=t)[1]) == ["name"] for t in ("Eat that toad: the estimate", "La rana: el presupuesto", "Call Tracy about the bid"))
          and c == 0 and o.splitlines()[0] == "Write the Alvarez estimate, 8:30 to 9:45. Why it matters: it is a big job." and hand(task="5", block="6")[0] == 2, o)
    L = tmp / "q3" / "log"
    run(log, "init", "--dir", L, "--practice", "frog", "--start", "2027-02-01", "--today", "2027-02-02")
    run(log, "checkin", "--dir", L, "--practice", "frog", "--date", "2027-02-01", "--status", "done", "--today", "2027-02-02", "--reading", "clear",
        "--words-file", write(L / "words" / "c.json", {"note": "Sent the bid.", "next": "Walk the Maple Street deck with the framer"}))
    c, o = run(log, "status", "--dir", L, "--practice", "frog", "--today", "2027-02-02")
    c2, o2 = run(log, "week", "--dir", L, "--practice", "frog", "--today", "2027-02-02")
    check("B-M7: status prints the task the person named for the next day, with the day it was named", c == 0 and o.count("NEXT: ") == 1
          and "Named on 2027-02-01 as the task for the next day: Walk the Maple Street deck with the framer" in o and "mentor_log.py status" in frog_md, o)
    write(L / "frog-2027-01-07.json", load(EX / "frog-estimate" / "run.json"))  # a log page needs a finished plan beside the log
    c3, o3 = run(log, "page-json", "--dir", L, "--practice", "frog", "--out", L / "page-log.json", "--business", "Alder Creek Remodeling (made up)", "--today", "2027-02-02")
    c4, o4 = run(keeper, "page", "--own", L / "log-frog.json", "--page", L / "page-log.json", "--out", L / "log.html")
    check("A-M2: the log page, made from the log beside a finished plan, is made by the same page command", c3 == 0 and "mentor_run.py page --own" in o3 and "show_page.py" not in o3
          and c4 == 0 and (L / "log.html").is_file() and not STOCK.search((L / "log.html").read_text(encoding="utf-8")), o3 + o4)
    check("B-L16: the week view asks at most one neutral question and never asks why", c2 == 0 and "what got in the way?" in o2 and not re.search(r"\bwhy\b", o2.split("NEXT: ")[-1]), o2)
    write(L / "asks-2027-02-01.json", {"answers": {"plan": [{"who": "Dave"}]}})
    c, o = run(log, "tally", "--dir", L, "--id", "2027-02-01-2-1", "--date", "2027-02-01", "--result", "yes", "--today", "2027-02-02")
    check("A-L3: an ask id that points into a list that is not there is refused and not counted", c == 1 and labels(o) == ["id"] and not (L / "log-asks.json").exists(), o)
    a5 = load(EX / "frog-estimate" / "run.json")
    write(B / "frog-2027-02-06.json", a5)
    c, o = save(B / "frog-2027-02-06.json", {"assumed": ["The estimate is for the whole kitchen"]})
    check("A-L5: a change to what was assumed after the yes clears the yes", c == 0 and "the yes and the draft review were cleared" in o and load(B / "frog-2027-02-06.json")["reviewed"] is False, o)
    cards = (KIT / "cards" / "brian-tracy.md").read_text(encoding="utf-8")
    note = lambda i: re.search(r"^## Card: {} \(v\d+\)\n(?:.*\n)*?Quality note: ([^\n]+)".format(i), cards, re.M).group(1)  # noqa: E731
    check("B-L4 and qa-m8 L8: the edition status is in the Internal field only, which no skill file copies; the card notes say what the secondhand summary is", "edition" not in note("bt-frog-first")
          and "edition" not in note("bt-after-a-no") and "edition" not in note("bt-abcde") and not re.search(r"^(?!Internal: ).*(unofficial|licensed)", cards, re.M) and cards.count("\nInternal: Edition check open.") == 4 and "secondhand digest and not his own words" in note("bt-zero-based")
          and "audio program" not in note("bt-zero-based").replace("One-Day MBA program", "") and "pride makes it hard to admit a mistake" in cards
          and "a choice that once made sense no longer does" not in cards)
