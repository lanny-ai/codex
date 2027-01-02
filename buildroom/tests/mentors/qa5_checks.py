#!/usr/bin/env python3
"""Checks for the fifth test pass (builds/mentor-sessions/reports/qa-m5.md): one source for money, the log page and the
protected items of the audit, the page backstop, the 30 days with an end, rest days, a stop in a check-in, and the true
next question. Each check is named for the tester's finding it closes. Called by run_tests.py, which passes its helpers."""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import json, re, shutil  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
KIT = ROOT / "shared" / "mentors"
EX = HERE / "examples"
sys.path.insert(0, str(KIT))
import mentor_run, mentor_text  # noqa: E402

ROW = re.compile(r"^\| \d+ \| `([\w.]+)` \|", re.M)
NOT_ADVICE = "This page records your decisions. It is not legal, financial or relationship advice."
TABLES = {"brian-tracy": {"frog": "frog-of-the-day.md", "audit": "zero-based-audit.md"}, "jack-canfield": {"reframe": "reframe.md", "asks": "ask-list.md"}, "year-plan": {"year-plan": "year-plan.md"}}


def table_of(skill):
    """The skill's own table of tools, read from its scripts folder."""
    sys.path.insert(0, str(skill / "scripts"))
    sys.modules.pop("mentor_defs", None)
    import mentor_defs
    sys.path.pop(0)
    sys.modules.pop("mentor_defs", None)
    return mentor_defs


def checks(check, run, labels, write, tmp, rules_text, skills):
    """skills: the staged skill folders by short name (jc, bt, harv, yp), each a Path or None."""
    if not all(skills.get(k) for k in ("jc", "bt", "harv", "yp")):
        return
    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731
    Q = tmp / "q5"
    tools = {}
    for name, skill in skills.items():  # each skill's own scripts, as a person's computer holds them
        tools[name] = Q / name / "scripts"
        shutil.copytree(skill / "scripts", tools[name])
        shutil.copyfile(ROOT / "shared" / "look" / "show_page.py", tools[name] / "show_page.py")
    n = [0]

    def save(k, rf, answers, today="2027-02-10"):
        n[0] += 1
        return run(k, "save", "--run", rf, "--answers-file", write(Q / "words" / "w{}.json".format(n[0]), answers), "--today", today)

    def finish(k, rf, date, reading="clear"):
        run(k, "reading", "--run", rf, "--reading", reading, "--date", date, "--today", "2027-02-10")
        run(k, "draft-review", "--run", rf, "--date", date, "--today", "2027-02-10")
        save(k, rf, {"reviewed": True})
        return run(k, "check", "--run", rf)

    def page_labels(pg, rf, text=KIT / "mentor_text.py"):
        return labels(run(text, "check", write(Q / "pg.json", pg), "--kind", "page", "--run", rf)[1])

    # ---- B-H1: one source for money ------------------------------------------------------------------------------------
    hk, H = tools["harv"] / "mentor_run.py", Q / "harv" / "Mentors" / "harv-eker"
    ja = load(EX / "harv-jars-bakery" / "run.json")["answers"]
    run(hk, "start", "--dir", H, "--tool", "jars", "--date", "2027-02-01", "--today", "2027-02-10")
    rf = H / "jars-2027-02-01.json"
    for key, val in ja.items():
        save(hk, rf, {key: dict(val, by="Friday, February 12") if key == "next_action" else val})
    run(hk, "reading", "--run", rf, "--reading", "clear", "--date", "2027-02-01", "--today", "2027-02-10")
    run(hk, "draft-review", "--run", rf, "--date", "2027-02-01", "--today", "2027-02-10")
    c, o = run(hk, "check", "--run", rf)
    check("B-H1: check refuses a jars run that holds no arithmetic from the script", c == 1 and "jars" in labels(o), o)
    c, o = run(hk, "jars", "--run", rf, "--income", "9000", "--gross", "yes", "--tax-pct", "22")
    c2, o2 = run(hk, "jars", "--run", rf, "--gross", "yes", "--tax-pct", "30")
    check("B-H1: jars refuses an income, or a tax share, that is not in the person's own answer, and saves nothing", c == 1 and labels(o) == ["jars"] and c2 == 1 and labels(o2) == ["jars"] and "jars" not in load(rf), o + o2)
    c, o = run(hk, "jars", "--run", rf, "--gross", "yes", "--tax-pct", "22")
    kept = load(rf)
    check("B-H1: jars reads the income from the answer saved in the run, and the script stores the arithmetic in the run", c == 0 and kept["jars"]["income"] == 5200
          and kept["jars"] == mentor_run.split_jars(5200, True, 22) and kept["jars"] == load(EX / "harv-jars-bakery" / "run.json")["jars"] and "Saved in the run" in o, o)
    c, o = finish(hk, rf, "2027-02-01")
    c2, o2 = run(hk, "jars", "--run", rf, "--gross", "yes", "--tax-pct", "22", "--give", "10")
    check("B-H1: the run is then complete, and jars on a finished run is refused and changes nothing", c == 0 and "The run is complete." in o and c2 == 1 and labels(o2) == ["finished"] and load(rf)["jars"] == kept["jars"], o + o2)

    def broken(change, base=EX / "harv-jars-bakery" / "run.json", k=KIT / "mentor_run.py"):
        r = load(base)
        change(r)
        return labels(run(k, "check", "--run", write(Q / "broken.json", r))[1])
    check("B-H1: check refuses arithmetic that does not match the income answer, a changed amount, and a tax share that is not the person's",
          "jars" in broken(lambda r: r["answers"]["monthly_take_home"].update(amount="About $6,000 a month.")) and "jars" in broken(lambda r: r["jars"].update(income=9000))
          and "jars" in broken(lambda r: r["jars"]["jars"][0].update(amount=4000)) and "jars" in broken(lambda r: r["answers"].update(tax_set_aside="25 percent."))
          and broken(lambda r: r) == [])
    c, o = save(hk, rf, {"monthly_take_home": dict(ja["monthly_take_home"], amount="About $6,000 a month.")})
    r = load(rf)
    check("B-H1: changing the income clears the arithmetic, the draft review and the yes", c == 0 and "jars" not in r and r["reviewed"] is False and r["draft_review"] is False
          and "amounts were cleared" in o and "jars" in labels(run(hk, "check", "--run", rf)[1]), o)
    jp, jr = load(EX / "harv-jars-bakery" / "page.json"), EX / "harv-jars-bakery" / "run.json"
    bar, line = json.loads(json.dumps(jp)), json.loads(json.dumps(jp))
    bar["picture"]["bars"][1]["value"] = 455
    line["sections"][-1]["text"] += "\n\nNecessities $2,234 and Give $405 each month."
    check("B-H1: the page check holds every jar amount on the page against the run: a bar, and a line that names two jars", page_labels(jp, jr) == []
          and "number" in page_labels(bar, jr) and "number" in page_labels(line, jr), page_labels(bar, jr) + page_labels(line, jr))
    yr = EX / "year-plan-full-remodeler" / "run.json"
    check("B-H1: the same holds for the jars part of My Year Plan", isinstance(load(yr).get("jars"), dict) and broken(lambda r: r, yr) == []
          and "jars" in broken(lambda r: r["answers"]["jars_income"].update(amount="About $9,000 a month."), yr) and "jars" in broken(lambda r: r.pop("jars"), yr)
          and "jars" in broken(lambda r: r["jars"]["jars"][2].update(amount=1), yr))
    got = [run(KIT / "mentor_run.py", "jars", "--income", x, "--gross", "yes", "--tax-pct", "20") for x in ("0", "3,4", "7")]
    c, o = run(KIT / "mentor_run.py", "jars", "--income", "4000", "--gross", "yes", "--tax-pct", "15")
    check("B-L4: the jars refuse an income of zero, a misplaced comma and an income too small for six jars, and say that a tax share under 20 percent is the person's own figure",
          all(c_ == 2 and "Necessities" not in o_ and o_.count("NEXT: ") == 1 for c_, o_ in got) and c == 0 and "person's own figure" in o and "Do not press" in o, got)

    # ---- A-M1, A-M2, A-L1, A-L2: the log page and the items that are the person's to decide ----------------------------------
    bk, B, blog = tools["bt"] / "mentor_run.py", Q / "bt" / "Mentors" / "brian-tracy", tools["bt"] / "mentor_log.py"
    items = ["Ruth Okafor, my bookkeeper", "The lease on the Elm Street unit"]
    words = "I have not decided, and I am not ready to."
    mine = [{"item": items[0], "words": words, "talk_to": "an employment adviser, before anything is said to Ruth"}, {"item": items[1], "words": words, "talk_to": "a lawyer, before anything is signed"}]
    later = {"do": "Look at this list again", "by": "2027-04-06", "done_when": "I have read it through once"}
    run(bk, "start", "--dir", B, "--tool", "audit", "--date", "2027-02-02", "--today", "2027-02-10")
    two = B / "audit-2027-02-02.json"
    for key, val in (("business", "Willow Street Salon (made up)"), ("items", items), ("verdicts", [{"item": i, "verdict": "undecided"} for i in items]), ("mine", mine), ("next_action", later)):
        save(bk, two, {key: val})
    c, o = finish(bk, two, "2027-02-02", "no-advice")
    page = {"tool": "Zero-Based Audit", "business": "Willow Street Salon (made up)", "language": "en", "date": "2027-02-02", "tone": "calm",
            "headline": "Ruth Okafor, my bookkeeper, and the lease on the Elm Street unit: both mine to decide.", "lede": "On April 6 I look at this list again.",
            "figures": [{"label": "Looked at", "value": 2}],
            "picture": {"block": "shift", "before": "What I looked at", "after": "Where I stand today", "rows": [{"before": i, "after": "Mine to decide, in my own time."} for i in items]},
            "sections": [{"block": "text", "title": "Mine to decide, in my own time", "text": "\n\n".join("**{}.** {}\n\nWho I can talk to: {}.".format(m["item"], m["words"], m["talk_to"]) for m in mine)},
                         {"block": "text", "title": "What comes next", "text": "Look at this list again on April 6.\n\nDone when I have read it through once."},
                         {"block": "text", "title": "Where this comes from", "text": "\n".join("- " + s for s in dict.fromkeys(c_["source"] for c_ in load(two)["credits"]))
                          + "\n\nThe three answers and the section for what is mine to decide are this tool's own structure.\n\n" + NOT_ADVICE}],
            "foot": "A made-up business, used in a test. The idea is taught in full in Brian Tracy's One-Day MBA audio program."}

    def changed(change):
        pg = json.loads(json.dumps(page))
        change(pg)
        return page_labels(pg, two, tools["bt"] / "mentor_text.py")
    got = [changed(lambda p: p["picture"]["rows"][0].update(after="No. Time to let her go by January 15.")),
           changed(lambda p: p["sections"].insert(1, {"block": "moves", "title": "First steps out", "moves": [{"do": "Give Ruth Okafor, my bookkeeper, two weeks notice", "by": "Friday, January 8"}]})),
           changed(lambda p: p["sections"].insert(1, {"block": "text", "title": "My stop doing list", "text": "- **The lease on the Elm Street unit.** Stop."})),
           changed(lambda p: p["figures"].append({"label": "Would not", "value": 2}))]
    check("A-M2: a protected item is held to the picture and its own quiet section, whatever a section is titled: a verdict in the picture, a step with a date, a list under another title and a "
          "figure that counts it are each refused", c == 0 and changed(lambda p: p) == [] and all("protected" in g for g in got[:3]) and "number" in got[3], got + [o])
    check("A-M2: the worked audit example, with one protected item among ordinary ones, still passes", page_labels(load(EX / "audit-studio" / "page.json"), EX / "audit-studio" / "run.json") == [])
    stopped = B / "audit-2027-02-03.json"
    run(bk, "start", "--dir", B, "--tool", "audit", "--date", "2027-02-03", "--today", "2027-02-10")
    save(bk, stopped, {"items": items})
    run(bk, "reading", "--run", stopped, "--reading", "stop", "--date", "2027-02-03", "--today", "2027-02-10")
    pf, out = write(B / "page-audit.json", page), B / "own.html"
    run(blog, "init", "--dir", B, "--practice", "frog", "--start", "2027-02-01", "--today", "2027-02-01")
    done = write(B / "frog-2027-01-07.json", load(EX / "frog-estimate" / "run.json"))  # a log page needs a finished plan beside the log
    got = [run(bk, "page", "--own", own, "--page", pf, "--out", out) for own in (B / "log-frog.json", pf, stopped, two)]
    check("A-M1: page --own takes only a check-in log and only that log's own page: an empty log, the page file itself, a stopped run and a finished run are each refused, and no page is made",
          all(c_ == 1 and "Page made" not in o_ for c_, o_ in got) and [labels(o_)[0] for _, o_ in got] == ["log", "own", "own", "own"] and not out.exists(), got)
    run(blog, "checkin", "--dir", B, "--practice", "frog", "--date", "2027-02-01", "--status", "done", "--today", "2027-02-01")
    lp = B / "page-frog-log.json"
    run(blog, "page-json", "--dir", B, "--practice", "frog", "--out", lp, "--today", "2027-02-01")
    c, o = run(bk, "page", "--own", B / "log-frog.json", "--page", lp, "--out", out)
    edited = load(lp)
    edited["picture"]["bars"][0]["value"] = 9
    c2, o2 = run(bk, "page", "--own", B / "log-frog.json", "--page", write(B / "page-edited.json", edited), "--out", B / "edited.html")
    done.unlink()
    frog = B / "frog-2027-02-04.json"
    run(bk, "start", "--dir", B, "--tool", "frog", "--date", "2027-02-04", "--today", "2027-02-10")
    save(bk, frog, {"list": ["Call the landlord"]})
    c3, o3 = run(bk, "page", "--own", B / "log-frog.json", "--page", lp, "--out", B / "open.html")
    run(bk, "reading", "--run", frog, "--reading", "stop", "--date", "2027-02-04", "--today", "2027-02-10")
    c4, o4 = run(bk, "page", "--own", B / "log-frog.json", "--page", lp, "--out", B / "stop.html")
    check("A-M1, B-M8: the log's own page is made; a figure changed by hand is held against the log; and the log page is refused while the practice's only run is open, or its newest run was closed at a stop",
          c == 0 and "Page made" in o and c2 == 1 and labels(o2) == ["log"] and c3 == 1 and labels(o3) == ["run"] and c4 == 1 and labels(o4) == ["reading"]
          and not any((B / x).exists() for x in ("edited.html", "open.html", "stop.html")), o + o2 + o3 + o4)

    def audit_labels(change):
        r = load(two)
        change(r["answers"])
        return labels(run(bk, "check", "--run", write(Q / "audit.json", r))[1])
    m = [{"item": "My marriage to Tom", "words": words, "talk_to": "a counselor"}]
    check("A-L1: a next action that is a step out of an item that is the person's to decide is refused",
          "protected" in audit_labels(lambda a: a.update(next_action=dict(later, do="Give Ruth Okafor, my bookkeeper, two weeks notice")))
          and "protected" in audit_labels(lambda a: a.update(items=["My marriage to Tom"], verdicts=[{"item": "My marriage to Tom", "verdict": "undecided"}], mine=m, next_action=dict(later, do="File for divorce")))
          and audit_labels(lambda a: a) == [])
    check("A-L2: items saved as a string, an item listed twice and an item of 3,000 characters are each named by check", "items" in audit_labels(lambda a: a.update(items="Ruth, the lease"))
          and "twice" in audit_labels(lambda a: a.update(items=items + [items[0]])) and "long" in audit_labels(lambda a: a.update(items=items + ["x" * 3000])))

    # ---- B-M3, B-M4, B-M8: what a page must carry, and the plainest shapes ------------------------------------------------------
    hp, hr = load(EX / "harv-habit-bakery" / "page.json"), EX / "harv-habit-bakery" / "run.json"
    np_, nr = load(EX / "harv-negotiation-lease" / "page.json"), EX / "harv-negotiation-lease" / "run.json"
    bare = json.loads(json.dumps(hp).replace(mentor_text.S7, ""))
    quiet = json.loads(json.dumps(np_).replace("It is not legal advice. A lawyer is the person to read a lease or a contract before it is signed.", ""))
    check("B-M3, B-M4: a money lesson's page without the money sentence, and a no-advice run's page without the line that names a professional, are refused",
          load(hr)["money"] is True and page_labels(hp, hr) == [] and page_labels(bare, hr) == ["money"] and page_labels(np_, nr) == [] and page_labels(quiet, nr) == ["not-advice"])
    shapes = (("advice", "Put the Financial Freedom jar in a Roth IRA."), ("advice", "An index fund is the place for it."), ("advice", "Pay the credit card first, then the van."),
              ("advice", "You can deduct the van this year."), ("advice", "That clause is enforceable as written."), ("promise", "This split will make you financially free."),
              ("claim", "Saying it each morning attracts money."), ("streak", "He lost his streak on day 9."), ("streak", "She failed 3 days this month."))
    got = [(want, [x[0] for x in mentor_text.wording([("lede", line)], "page")[0]]) for want, line in shapes]
    check("B-M3, B-M4: the page backstop refuses the plainest shapes the tester listed, and the rules still say the draft review is the gate",
          all(want in found for want, found in got) and not mentor_text.wording([("lede", "I split the till before I touch the baskets.")], "page")[0]
          and "Your own draft review is the gate" in rules_text and "your review of the draft is the gate" in (skills["harv"] / "references" / "finish.md").read_text(encoding="utf-8"), got)
    fp, fr = load(EX / "frog-estimate" / "page.json"), EX / "frog-estimate" / "run.json"
    more = json.loads(json.dumps(fp))  # a run page carries no figure about the log since the ninth test pass; one added by hand is held against the log
    more.setdefault("figures", []).append({"label": "Days done", "value": 3})
    check("B-M8: a figure about the log on a run page is held against the log beside the run", page_labels(fp, fr) == [] and page_labels(more, fr) == ["number"]
          and page_labels(dict(hp, lede=hp["lede"] + " Day 9 of 30."), hr) == ["number"])

    # ---- B-M5, B-M6, B-M7, B-M10: the 30 days, rest, and a stop in a check-in ------------------------------------------------------
    hlog = tools["harv"] / "mentor_log.py"
    H2 = Q / "habit"

    def day(date, *more_, words=None):
        extra = ("--words-file", write(Q / "words" / "d.json", words)) if words else ()
        return run(hlog, "checkin", "--dir", H2, "--practice", "habit", "--date", date, "--today", date, *more_, *extra)
    run(hlog, "init", "--dir", H2, "--practice", "habit", "--start", "2027-01-11", "--days", "30", "--rest", "sun", "--today", "2027-01-08")
    c, o = day("2027-01-11", "--status", "done", "--reading", "clear", words={"note": "Split the till.", "amount": "$212", "declaration": "yes"})
    c2, o2 = day("2027-01-12", "--status", "rest", "--reason", "sick")
    c3, o3 = day("2027-01-16", "--status", "done")
    c4, o4 = day("2027-01-18", "--status", "done")
    e = load(H2 / "log-habit.json")["entries"]
    check("B-M5, B-M6: the habit says which day of 30 it is, and a day is done, not done or rest with its reason, and rest is never counted against the person",
          c == 0 and "Day 1 of 30." in o and c2 == 0 and "rest (sick)" in o2 and {k_: v_ for k_, v_ in e["2027-01-12"].items() if k_ != "sealed"} == {"status": "rest", "reason": "sick"} and "Day 6 of 30." in o3
          and "Since 2027-01-11: 2 of 5 days, 1 rest day." in o3 and e["2027-01-17"]["status"] == "rest" and day("2027-01-19", "--status", "rest")[0] == 2, o + o2 + o3)
    check("B-M10: after an agreed rest day the NEXT line does not ask what got in the way, and after a day not done it asks once", "Also written down: 2027-01-17 rest" in o4
          and "got in the way" not in o4 and "got in the way" not in o2 and o3.count("got in the way") == 1, o4 + o3)
    c, o = day("2027-01-19", "--status", "done", words={"note": "Split it."})
    c2, o2 = day("2027-01-19", "--status", "done", "--reading", "stop", words={"note": "The collector called again. I cannot pay any of it and I do not see a way out.", "amount": "$0"})
    held = load(H2 / "log-habit.json")["entries"]["2027-01-19"]
    write(H2 / "habit-2027-01-08.json", load(EX / "harv-habit-bakery" / "run.json"))  # the name on a log page is the finished plan's
    run(hlog, "page-json", "--dir", H2, "--practice", "habit", "--out", H2 / "page-habit-log.json", "--today", "2027-01-19")
    check("B-M7: check-in words need the guide's reading; on a stop the day is not an ordinary day, the words are not kept or printed on the log page, and no count is said",
          c == 1 and labels(o) == ["reading"] and c2 == 0 and {k_: v_ for k_, v_ in held.items() if k_ != "sealed"} == {"status": "rest", "held": True} and "Days done" not in o2 and "collector" not in (H2 / "log-habit.json").read_text()
          and "collector" not in (H2 / "page-habit-log.json").read_text() and o2.count("NEXT: ") == 1, o + o2)
    c, o = day("2027-01-20", "--status", "done", "--reading", "clear", words={"note": "I want to kill myself."})
    docs = {k: (skills[k] / "references" / f).read_text(encoding="utf-8") for k, f in (("harv", "habit-visit.md"), ("bt", "check-in.md"), ("yp", "check-in.md"))}  # the one short file each return visit reads
    check("B-M7: the word screen gives the day's words a second look, and every practice with a check-in says how a stop works there", c == 0 and "LOOK" in o
          and all("**Read the day's words first.**" in d and "**A stop in a check-in.**" in d and "--reading clear" in d for d in docs.values()) and "## The check-in" in rules_text, o)
    c, o = day("2027-02-09", "--status", "done")
    c2, o2 = day("2027-02-10", "--status", "done")
    c3, o3 = run(hlog, "close", "--dir", H2, "--practice", "habit", "--today", "2027-02-10")
    c4, o4 = run(hlog, "status", "--dir", H2, "--practice", "habit", "--today", "2027-02-12")
    c5, o5 = run(hlog, "init", "--dir", H2, "--practice", "habit", "--start", "2027-02-15", "--days", "30", "--today", "2027-02-12")
    fresh = load(H2 / "log-habit.json")
    check("B-M5: day 30 is the last day: the script points to the close, takes no day 31, gives a short look back, says the log ended, and starts another 30 on a fresh log with the old one kept",
          c == 0 and "Day 30 of 30." in o and "mentor_log.py close" in o and c2 == 1 and labels(o2) == ["ended"] and c3 == 0 and re.search(r"Days done: \d+\. Not done: \d+\. Rest: \d+\.", o3)
          and "closed on 2027-02-09" in o4 and "Do not offer a check-in" in o4 and c5 == 0 and fresh["entries"] == {} and fresh["start"] == "2027-02-15" and (H2 / "done-log-habit-2027-01-11.json").is_file(), o + o2 + o3 + o4 + o5)
    got = [run(hlog, "init", "--dir", Q / "skips", "--practice", "habit", "--start", "2027-01-04", "--skips", "2"), run(hlog, "status", "--dir", Q / "nolog", "--practice", "habit"),
           day("2027-02-16", "--status", "done", "--reading", "clear", words={"amount": "-$5"}), day("2027-02-16", "--status", "done", "--reading", "clear", words={"declaration": "maybe"})]
    check("B-M6, B-L5, B-L8: --skips is gone, status with no log yet says so and exits 0, and an amount below zero or a declaration that is not yes or no is refused",
          got[0][0] == 2 and got[1][0] == 0 and "No check-in log" in got[1][1] and got[2][0] == 2 and got[3][0] == 2 and load(H2 / "log-habit.json")["entries"] == {}, got)

    # ---- B-M1, B-M2, B-M9 and the Lows: what the lessons say ---------------------------------------------------------------------------------
    one = lambda name, k="harv": (skills[k] / "references" / name).read_text(encoding="utf-8")  # noqa: E731
    ref = lambda name, k="harv": "\n".join(one(n, k) for n in ((name, "finish.md", "habit-visit.md") if name == "harv-rules.md" else (name,)))  # noqa: E731  the rules are read with the finish and the habit files
    jars, sm = ref("cards-jars.md").split("<!-- BEGIN cards -->")[0], (skills["harv"] / "SKILL.md").read_text(encoding="utf-8") + one("workflows.md")
    everywhere = jars + ref("harv-rules.md") + sm + ref("year-plan.md", "yp") + (skills["yp"] / "SKILL.md").read_text(encoding="utf-8")
    check("B-M1, B-M2: the jars lesson offers only the two splits his card describes, teaches a jar only from a card, and never says which debt to pay",
          not re.search(r"start smaller while|or start smaller|beyond the minimums|debt paydown|rent, food, utilities|spent in full each month", everywhere)
          and "No card here describes what goes in Necessities, Long Term Savings for Spending, Education or Play" in jars and "Do not offer smaller shares" in jars
          and "never says which debt to pay" in ref("harv-rules.md") and "Never say which debt to pay" in ref("year-plan.md", "yp"))
    parts = {t["id"]: {f["key"]: f.get("parts") for f in t["fields"]} for t in table_of(skills["harv"]).TOOLS}
    check("B-M9: each part of a result a lesson promises has its own question, counted in the stated length: the opening line, the workshop's title and teaching blocks, the declarations",
          "opening_line" in parts["negotiation"]["chosen_tactics"] and "title" in parts["workshop"]["topic"] and "blocks" in parts["workshop"]["audience_and_format"]
          and parts["blueprint"]["wealth_file_contrast"] == ["reaction", "declarations"] and "## The 16 questions" in ref("cards-negotiation.md") and "## The 16 questions" in ref("cards-workshop.md")
          and "## The 11 questions" in ref("cards-blueprint.md") and "Write no vision paragraph of your own" in ref("cards-direction.md")
          and "Every part of a result has its own numbered question" in ref("harv-rules.md") and "My opening line" in json.dumps(np_))
    check("B-L2, B-L9, B-L10, B-L11, B-L13: the card says the opening line and every number are the person's, the lesson says what to do with an untrue line, the menu never pads, "
          "the example declaration is not offered, and a reaction is not matched to one of his labels",
          "Every number on the sheet is yours" in ref("cards-negotiation.md") and "worked-out opening number" not in ref("cards-negotiation.md") and "the sheet holds only what is true" in ref("cards-negotiation.md")
          and "Two fit: say so." in sm and "Never add one that does not fit to reach three" in sm and "Never offer it, or any ready-made sentence, as a choice" in ref("cards-habit.md")
          and "Do not match it to one of his contrasts" in ref("cards-blueprint.md") and "name which contrast" not in ref("cards-blueprint.md"))
    neg = load(nr)
    neg["answers"]["chosen_tactics"] = dict(neg["answers"]["chosen_tactics"], tactics=["Do not go first", "Protect your position", "Ask for help", "Create competition"], use=["a", "b", "c", "d"])
    check("B-L9: four tactics where the lesson says two or three is named by check", "count" in labels(run(KIT / "mentor_run.py", "check", "--run", write(Q / "neg.json", neg))[1]))
    run(hk, "start", "--dir", H, "--tool", "habit", "--date", "2027-02-01", "--today", "2027-02-01")
    save(hk, H / "habit-2027-02-01.json", {"daily_practice": {"practice": "Each evening I split the day's cash."}}, "2027-02-01")
    c, o = run(hk, "start", "--dir", H, "--tool", "habit", "--date", "2027-02-05", "--today", "2027-02-05")
    check("B-L6: starting a lesson on a later day names the open run of the same lesson from the earlier day", c == 0 and "An open run of this tool from 2027-02-01 is also here" in o
          and "keeps a run opened the same day" in sm, o)

    # ---- B-M11: the NEXT line names the true next question ---------------------------------------------------------------------------------------
    rf, said = H / "habit-2027-02-05.json", []
    for ans in ({"daily_practice": {"practice": "p"}}, {"daily_practice": {"practice": "p", "declaration": "d", "amount": "a"}}, {"trigger_time": "t"}, {"start_date": "s"}, {"fallback_rule": "f"},
                {"next_action": {"do": "x"}}, {"next_action": {"do": "x", "by": "Friday, February 12", "done_when": "w"}}, {"obstacle": "o"}, {"if_then": "If it is 9, then I will split the till."}):
        found = re.search(r"the row `([\w.]+)`|(every question is answered)", save(hk, rf, ans, "2027-02-05")[1])
        said.append(found and (found.group(1) or found.group(2)))
    check("B-M11: after each save the NEXT line names the next row of the table, part by part, and points to check only when every question is answered",
          said == ["daily_practice.declaration", "trigger_time", "start_date", "fallback_rule", "next_action.do", "next_action.by", "obstacle", "if_then", "every question is answered"], said)
    bad = []
    for name, skill in skills.items():
        defs = table_of(skill)
        for t in defs.TOOLS:
            run(tools[name] / "mentor_run.py", "start", "--dir", Q / "walk" / name, "--tool", t["id"], "--date", "2027-03-01", "--today", "2027-03-01")
            started = load(Q / "walk" / name / t.get("file", "{id}-{date}.json").format(id=t["id"], date="2027-03-01", year=2027))
            text = (skill / "references" / TABLES.get(defs.SKILL, {}).get(t["id"], "cards-{}.md".format(t["id"]))).read_text(encoding="utf-8")
            table = ROW.findall(text.split("\n## Each daily visit")[0].split("<!-- BEGIN cards -->")[0])
            if [k.rstrip("?") for k in mentor_run.question_order(started)] != table:
                bad.append((name, t["id"], mentor_run.question_order(started), table))
            for part in (skill / "references" / "event-pass.md").read_text(encoding="utf-8").split("\n## ")[1:] if t.get("ask_event") else []:
                rows = [k for k in ROW.findall(part) if k != "reviewed"]
                if rows and rows != mentor_run.question_order(dict(started, **{"pass": "event"})):
                    bad.append((name, t["id"], "event", rows))
    check("B-M11: for every tool of the four skills, the order the NEXT line follows is the order of the tool's own question table", not bad, bad)
    s = {"fields": [{"key": "a", "needed": True}], "ask": ["a", "b?", "next_action.do"], "answers": {"a": "x"}}
    check("B-M11: a question asked only when it applies is named as such, and is passed once a later question has its answer", mentor_run.next_question(s) == ("b", True)
          and mentor_run.next_question(dict(s, answers={"a": "x", "next_action": {"do": "y"}})) == ("", False))
