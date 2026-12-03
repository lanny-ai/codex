#!/usr/bin/env python3
"""Idea Lab: ideas that fit the founder, every claim marked for how well it is known, tests in order, and no promise.
Nothing here goes online.

Usage:  python3 buildroom/tests/idealab/run_tests.py
"""
import ast, copy, json, os, re, subprocess, sys, tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SK = ROOT / "skills/buildroom-idea-lab"
KIT, SPEC = SK / "scripts/idea_lab.py", json.loads((SK / "assets/lab.json").read_text())
RESULTS = []
CLAIMS = [c[0] for c in SPEC["claims"]]
IDS = [c["id"] for c in SPEC["criteria"]]


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  — {str(detail)[:400]}" if detail and not ok else ""))


def run(cwd, *args):
    p = subprocess.run([sys.executable, "-B", str(KIT), *map(str, args)], capture_output=True, text=True, cwd=str(cwd), timeout=120, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    return p.returncode, p.stdout, p.stderr


def idea(name, scores, basis=None, sources=None, **kw):
    d = {"name": name, "customer": "Office managers at small dental practices", "painful_job": "Working the overdue recall list", "current_alternative": "A printed list and a spare hour",
         "recurring_value": "The list refills every month", "how_to_reach": "Two study clubs", "why_ai": "Drafts a personal message for each patient from their last visit notes",
         "founder_advantage": "Twelve years doing this job", "risks": "Patient records are sensitive", "cheapest_test": "Work one practice's list by hand for a week",
         "basis": basis or {c: "hypothesis" for c in CLAIMS}, "sources": sources or {}, "scores": dict(zip(IDS, scores)), "sensitive": ["none"]}
    d.update(kw)
    return d


def main():
    w = Path(tempfile.mkdtemp())
    kf = w / "IdeaLab/lab.json"

    # ---- what the tool knows
    check("spec: ten scoring questions, each with three anchors", len(SPEC["criteria"]) == 10 and all(len(c["anchors"]) == 3 and c["ask"].endswith("?") for c in SPEC["criteria"]))
    check("spec: six tests in order, starting with people the founder can reach", [g["id"] for g in SPEC["gates"]] == ["access", "interviews", "demand", "delivered", "price", "prototype"])
    check("spec: five evidence labels, and a note that a score is not a forecast", list(SPEC["labels"]) == ["observed", "reported", "inferred", "hypothesis", "unknown"] and "never a forecast" in SPEC["note"])

    # ---- starting
    rc, out, _ = run(w, "new", "--name", "Dana Reyes")
    k = json.loads(kf.read_text())
    check("new: an empty file with no ideas, no choice and nothing tested", rc == 0 and k["ideas"] == [] and k["chosen"]["idea"] == "" and k["decision"]["call"] == "unknown" and not k["tests"]["access"]["done"])
    check("new: refuses to overwrite", run(w, "new", "--name", "X")[0] != 0)
    rc, out, _ = run(w, "check", kf)
    check("check: starts with the founder, not the idea", rc != 0 and "founder.problems_seen is empty" in out and "NEXT: Finish the founder's picture" in out)
    check("sheet: no page while something must change", run(w, "sheet", kf)[0] != 0 and not (w / "IdeaLab/Idea_Lab.html").exists())

    def full():
        k = json.loads(kf.read_text())
        k["founder"].update(experience="Twelve years at the front desk of a dental practice.", strengths="Scheduling", constraints="No coding", hours_per_week="8", budget="$500",
                            people_they_can_reach="Forty office managers from two study clubs.", problems_seen="Recall lists nobody works.")
        k["ideas"] = [idea("Recall Rescue", [2, 2, 1, 2, 2, 2, 2, 2, 1, 1], {"customer": "observed", "painful_job": "observed", "current_alternative": "reported", "recurring_value": "hypothesis", "how_to_reach": "observed"},
                           {"customer": "Her own practice", "painful_job": "The list was 300 names long in March", "current_alternative": "Three managers at the April study club", "how_to_reach": "She helps run the group"}),
                      idea("First 30 Days", [2, 1, 0, 0, 1, 2, 2, 2, 1, 2]), idea("Insurance Answers", [2, 2, 1, 2, 1, 0, 1, 2, 1, 0])]
        k["chosen"] = dict(idea="Recall Rescue", reason="I have done this job.", riskiest_assumption="Practices will let an outsider near the list.",
                           cheapest_test="Ask five managers whether they would hand it over for a week.", stop_if="Fewer than two of five say yes.")
        return k

    def fixes(mut, base=None):
        k = copy.deepcopy(base or full())
        mut(k)
        t = w / "IdeaLab/try.json"
        t.write_text(json.dumps(k, ensure_ascii=False))
        rc, out, _ = run(w, "check", t)
        t.unlink()
        return rc, out

    rc, out = fixes(lambda k: None)
    check("check: three honest ideas and a reasoned choice pass", rc == 0 and "0 to fix" in out, out)
    check("check: it gives exactly one next step, the first test not yet passed", out.count("NEXT:") == 1 and "people you can reach" in out)

    # ---- the ideas
    rc, out = fixes(lambda k: k["ideas"].pop())
    check("check: two ideas is not a choice", rc != 0 and "Compare three to five" in out)
    rc, out = fixes(lambda k: k["ideas"].extend([idea("D", [1] * 10), idea("E", [1] * 10), idea("F", [1] * 10)]))
    check("check: six ideas is refused", rc != 0 and "there are 6 ideas" in out)
    rc, out = fixes(lambda k: k["ideas"][1].update(current_alternative=""))
    check("check: every idea says what the customer does today", rc != 0 and "idea 2 (First 30 Days): current_alternative is empty" in out)
    for bad in ("It uses AI", "The latest AI", "GPT", "powered by cutting-edge AI"):
        rc, out = fixes(lambda k: k["ideas"][1].update(why_ai=bad))
        check(f"check: 'what AI adds' cannot be {bad!r}", rc != 0 and "only says it uses AI" in out)
    rc, out = fixes(lambda k: k["ideas"][0]["sources"].pop("painful_job"))
    check("check: a claim marked as seen needs what was seen", rc != 0 and "basis.painful_job is 'observed' but sources.painful_job is empty" in out)
    rc, out = fixes(lambda k: k["ideas"][1]["basis"].update(customer="proven"))
    check("check: only the five labels are allowed", rc != 0 and "basis.customer must be one of" in out)
    rc, out = fixes(lambda k: k["ideas"][1]["scores"].update(pain=3))
    check("check: a score is 0, 1 or 2", rc != 0 and "scores.pain must be 0, 1 or 2" in out)
    rc, out = fixes(lambda k: k["ideas"][1]["scores"].pop("margin"))
    check("check: every idea is scored on every question", rc != 0 and "scores.margin must be 0, 1 or 2" in out)
    rc, out = fixes(lambda k: k["ideas"][1].update(scores=dict(zip(IDS, [2] * 10))))
    check("check: a high score made of guesses is flagged", "scores 20 out of 20 with nothing checked yet" in out)
    for bad in ("This could reach a $100 million exit.", "Guaranteed customers.", "Passive income from day one.", "It will make you $10k a month.", "A risk-free business."):
        rc, out = fixes(lambda k: k["ideas"][1].update(risks=bad))
        check(f"check: a promise is refused ({bad[:28]})", rc != 0 and "promises money or a sure result" in out, out)
    rc, out = fixes(lambda k: k["ideas"][1].update(customer="[who]"))
    check("check: a placeholder is refused", rc != 0 and "blank or a placeholder" in out)
    rc, out = fixes(lambda k: k["ideas"][1].update(customer="Dentists — new ones"))
    check("check: a dash is refused", rc != 0 and "em or en dash" in out)
    rc, out = fixes(lambda k: k["ideas"][1].update(name="Recall Rescue"))
    check("check: two ideas cannot share a name", rc != 0 and "two ideas share this name" in out)

    # ---- the choice
    rc, out = fixes(lambda k: k["chosen"].update(idea="Something Else"))
    check("check: the chosen idea must be on the list", rc != 0 and "is not the name of one of the ideas" in out)
    rc, out = fixes(lambda k: k["chosen"].update(stop_if=""))
    check("check: the stopping point is decided before any test", rc != 0 and "chosen.stop_if is empty" in out and "decided now" in out)
    rc, out = fixes(lambda k: k["chosen"].update(riskiest_assumption=""))
    check("check: the belief that would sink it is named", rc != 0 and "chosen.riskiest_assumption is empty" in out)
    rc, out = fixes(lambda k: k["chosen"].update(idea="First 30 Days"))
    check("check: choosing a lower score is allowed, and questioned", rc == 0 and "The founder may still be right" in out, out)
    rc, out = fixes(lambda k: k["ideas"][0]["scores"].update(customer_access=0))
    check("check: an idea whose customers cannot be reached cannot be chosen", rc != 0 and "none of the tests can run" in out)

    # ---- the tests, in order
    conv = dict(who="Office manager, three dentists", recent_behavior="Printed the list in October and got through 20 names", how_often="Monthly", what_it_cost="60 overdue cleanings", what_they_do_instead="Hygienists call on cancellations")

    def tested(upto):
        k = full()
        t = k["tests"]
        order = ["access", "interviews", "demand", "delivered", "price", "prototype"]
        if upto >= 1: t["access"] = dict(done=True, customer="Office managers at small dental practices", people=40, how="two study clubs")
        if upto >= 2: t["interviews"] = [dict(conv, who=f"Manager {n}") for n in range(5)]
        if upto >= 3: t["demand"] = dict(done=True, what_was_shown="One page with a sign-up", where="The Facebook group", shown_to=120, acted=9, what_counted_as_acting="Left an email for the pilot")
        if upto >= 4: t["delivered"] = dict(done=True, people=3, good_results=3, hours_each="4", what_went_wrong="Two wrong phone numbers")
        if upto >= 5: t["price"] = dict(done=True, price_shown="$300 a month", asked=6, committed=2, anyone_charged=False, they_agreed_to_be_charged=False)
        if upto >= 6: t["prototype"] = dict(done=True, people=4, finished_unaided=3, where_they_got_stuck="Uploading the list")
        return k, order

    for n, want in ((1, "five problem conversations"), (2, "a demand test"), (3, "the result, delivered by hand"), (4, "a price test"), (5, "a first-use test")):
        rc, out = fixes(lambda k: None, tested(n)[0])
        check(f"tests: after test {n}, the next step is {want}", rc == 0 and f"NEXT: Run the next test, {want}" in out, out)
    k3 = tested(3)[0]
    rc, out = fixes(lambda k: k["tests"].update(interviews=k["tests"]["interviews"][:3]), k3)
    check("tests: a demand test cannot make up for missing conversations", rc != 0 and "an earlier test is not: Five problem conversations" in out and "cannot make up for an earlier one" in out)
    rc, out = fixes(lambda k: k["tests"]["interviews"].__setitem__(0, dict(who="A friend", recent_behavior="", what_they_do_instead="")), tested(2)[0])
    check("tests: a conversation with no recent behavior does not count", "1 of the conversations do not count yet" in out and "4 of 5 done" in out)
    rc, out = fixes(lambda k: k["tests"]["interviews"].__setitem__(0, dict(conv, recent_behavior="Said it was a cool idea")), tested(2)[0])
    check("tests: an opinion is not something they did", "records an opinion, not something they did" in out)
    rc, out = fixes(lambda k: k["tests"]["demand"].update(what_counted_as_acting=""), k3)
    check("tests: the demand test says what counted as acting", rc != 0 and "A compliment does not count" in out)
    rc, out = fixes(lambda k: k["tests"]["demand"].update(acted=0), k3)
    check("tests: a demand test nobody acted on is not passed", rc != 0 and "tests.demand is marked done but does not meet the bar" in out)
    rc, out = fixes(lambda k: k["tests"]["demand"].update(acted=500), k3)
    check("tests: more people cannot act than saw it", rc != 0 and "more people acted than were shown it" in out)
    rc, out = fixes(lambda k: k["tests"]["delivered"].update(good_results=2), tested(4)[0])
    check("tests: three good results by hand, not two", rc != 0 and "tests.delivered is marked done but does not meet the bar" in out)
    k5 = tested(5)[0]
    rc, out = fixes(lambda k: k["tests"]["price"].update(anyone_charged=True), k5)
    check("tests: nobody is charged without agreeing", rc != 0 and "Nobody is charged without their clear agreement" in out)
    rc, out = fixes(lambda k: k["tests"]["price"].update(price_shown=""), k5)
    check("tests: a price test shows a specific price", rc != 0 and "tests.price is marked done but does not meet the bar" in out)
    rc, out = fixes(lambda k: k["tests"]["price"].update(committed=0), k5)
    check("tests: nobody committing is a result, said plainly", rc == 0 and "That is a real result" in out)
    rc, out = fixes(lambda k: k["tests"]["access"].update(done=True, customer="Dentists", people=40, how="clubs") or k["chosen"].update(idea=""))
    check("tests: no testing before an idea is chosen", rc != 0 and "tests have started but no idea is chosen" in out)

    # ---- the call and the brief
    rc, out = fixes(lambda k: k["decision"].update(call="continue", reason="Two committed."), tested(3)[0])
    check("call: 'continue' needs the first five tests", rc != 0 and "'Continue' is a call made on evidence" in out)
    rc, out = fixes(lambda k: k["decision"].update(call="continue", reason=""), k5)
    check("call: a call needs its reason", rc != 0 and "decision.reason is empty" in out)
    rc, out = fixes(lambda k: k["decision"].update(call="stop", reason="Nobody would hand over the list."), tested(2)[0])
    check("call: stopping is allowed at any point and sends the founder back to the list", rc == 0 and "NEXT: The founder stopped this idea" in out and "choose the next one" in out)
    k6 = tested(6)[0]
    rc, out = fixes(lambda k: None, k6)
    check("call: with six tests recorded, the next step is the founder's call", "Make the call with the founder: continue, revise or stop" in out)
    k6["decision"] = dict(call="continue", reason="Nine signed up, three results by hand, two committed at $300.")
    (w / "IdeaLab/six.json").write_text(json.dumps(k6))
    rc, out, _ = run(w, "ready", w / "IdeaLab/six.json")
    check("ready: tests passed but no brief is not ready", rc != 0 and "NOT READY TO BUILD" in out and "the brief is missing: One customer" in out)
    kf.write_text(json.dumps(full()))
    rc, out, _ = run(w, "ready", kf)
    check("ready: lists every test not yet passed", rc != 0 and out.count("not yet passed:") == 6 and "has not made the call to continue" in out)
    for key, label, kind in SPEC["brief"]:
        k6["brief"][key] = ["One thing", "Another"] if kind == "list" else "Office managers at small dental practices"
    (w / "IdeaLab/six.json").write_text(json.dumps(k6))
    rc, out, _ = run(w, "ready", w / "IdeaLab/six.json")
    check("ready: a complete record is ready, and says what that does not prove", rc == 0 and "READY FOR A BUILD BRIEF HANDOFF" in out and "does not prove demand" in out and "reasonable bet" in out, out)
    rc, out, _ = run(w, "check", w / "IdeaLab/six.json")
    check("check: when the brief is complete, the next step is the handoff", "Hand it to Build It" in out)
    rc, out = fixes(lambda k: k["brief"].update(promised_result="Guaranteed bookings"), k6)
    check("brief: a promise in the brief is refused", rc != 0 and "brief: it promises money or a sure result" in out)
    rc, out = fixes(lambda k: k["brief"].update(customer="Dentists"))
    check("brief: started early is allowed as notes and said to be notes", rc == 0 and "not ready to build from" in out)

    # ---- the page
    kf.write_text(json.dumps(tested(2)[0]))
    rc, out, _ = run(w, "sheet", kf)
    page = (w / "IdeaLab/Idea_Lab.html").read_text()
    check("page: the founder's name is the headline and one next step is on top", rc == 0 and "<h1>Dana Reyes</h1>" in page and page.count("Your next step") == 1 and "a demand test" in page)
    check("page: the chosen idea comes first, with its score out of 20", page.index("Recall Rescue") < page.index("First 30 Days") and '<span class="badge">Chosen</span>' in page and "<b>17</b><small>out of 20</small>" in page)
    check("page: every claim carries its label", page.count('class="chip observed"') >= 3 and page.count('class="chip hypothesis"') >= 10)
    check("page: the ten questions side by side with totals", all(c["label"] in page.replace("&#x27;", "'") for c in SPEC["criteria"]) and "<td>17</td><td>13</td><td>12</td>" in page)
    check("page: the six tests in order, two done and one current", page.count('<li class="done">') == 2 and page.count('<li class="now">') == 1 and "5 of 5 conversations recorded" in page)
    check("page: says what would change the founder's mind", "Stop or change course if" in page and "Fewer than two of five say yes." in page)
    check("page: promises nothing and names no other tool", "nothing here predicts sales, income" in page and "Nobody can promise those" in page and "buildroom-" not in page and "Build Room" not in page)
    check("page: kept out of search engines", 'content="noindex,nofollow"' in page)
    kx = tested(2)[0]; kx["founder"]["name"] = "Dana <script>alert(1)</script>"
    (w / "IdeaLab/x.json").write_text(json.dumps(kx)); run(w, "sheet", w / "IdeaLab/x.json")
    check("page: a name cannot inject markup", "<script>alert(1)" not in (w / "IdeaLab/Idea_Lab.html").read_text())
    (w / "IdeaLab/six.json").write_text(json.dumps(k6)); run(w, "sheet", w / "IdeaLab/six.json")
    page = (w / "IdeaLab/Idea_Lab.html").read_text()
    check("page: with all tests passed it shows the call and the build brief", page.count('<li class="done">') == 6 and "<h2>The call</h2>" in page and "<h2>The build brief</h2>" in page and "What it leaves out" in page)
    rc, out, _ = run(w, "catalog")
    cat = json.loads(out)
    check("catalog: the questions with what 0, 1 and 2 mean, the tests and the labels", rc == 0 and len(cat["scoring"]) == 10 and set(cat["scoring"][0]) == {"id", "question", "0", "1", "2"} and len(cat["tests"]) == 6)

    # ================================================================ version 2: the data model and the commands around it
    today = date.today().isoformat()
    PAGES = []

    def folder(k=None, *flags):
        """A fresh member folder, holding the given file when there is one."""
        d = Path(tempfile.mkdtemp())
        run(d, "new", "--name", "Dana Reyes", *flags)
        f = d / "IdeaLab/lab.json"
        if k is not None:
            f.write_text(json.dumps(k))
        return d, f

    lab = lambda f: json.loads(f.read_text())
    d0, f0 = folder()

    def base(**kw):
        """A new version 2 file with three honest ideas and a choice, and nothing tested."""
        k, src = lab(f0), full()
        k.update(founder=src["founder"], ideas=src["ideas"], chosen=src["chosen"])
        k.update(kw)
        return k

    def page_of(k):
        d, f = folder(k)
        rc, out, err = run(d, "sheet", f)
        p = d / "IdeaLab/Idea_Lab.html"
        page = p.read_text() if p.exists() else ""
        PAGES.append(page)
        return rc, page, out + err

    # ---- starting a version 2 file
    k = lab(f0)
    check("new: writes a version 2 file on the new path, as a full run", k["version"] == "2.0" and k["path"] == "new" and k["mode"] == "full" and "sells" not in k["founder"] and k["parked"] == [] and k["history"] == [])
    d, f = folder()
    f.unlink()
    rc, out, _ = run(d, "new", "--name", "A", "--path", "existing", "--fast")
    k = lab(f)
    check("new: --path existing --fast writes the path, the mode and the business fields", rc == 0 and k["version"] == "2.0" and k["path"] == "existing" and k["mode"] == "fast" and k["founder"]["sells"] == ""
          and k["founder"]["customers_reachable"] == 0 and k["parked"] == [] and k["history"] == [] and k["kits"] == {} and k["web_search"] == "", k)
    check("new: says what each flag means", "Existing-business path: fill founder.sells, serves, customers, customers_reachable and asked_for from the Business File before asking anything." in out
          and 'Fast mode: three questions, three ideas, the ten scores, a choice and the first step. Run "idea_lab.py deepen" later to make it a full run.' in out and out.startswith("Started "), out)
    check("new: the idea template carries the sensitivity setting, the cost block and the research list", '"sensitive": []' in out and '"cost": {}' in out and '"research": []' in out)
    check("new: an unknown path is refused", run(Path(tempfile.mkdtemp()), "new", "--name", "A", "--path", "nope")[0] != 0)
    rc, out = fixes(lambda k: k.update(path="sideways"), base())
    check("check: a path that is neither new nor existing is refused", rc != 0 and "path must be new or existing" in out)
    rc, out = fixes(lambda k: k.update(mode="quick"), base())
    check("check: a mode that is neither full nor fast is refused", rc != 0 and "mode must be full or fast" in out)

    # ---- files from the earlier version still work
    def v1(version="1.0"):
        k = base()
        for key in ("path", "mode", "parked", "history", "kits", "web_search", "version"):
            k.pop(key)
        if version:
            k = {"version": version, **k}
        for i in k["ideas"]:
            i.pop("sensitive")
        return k

    for ver in ("1.0", ""):
        rc, out = fixes(lambda k: None, v1(ver))
        check(f"v1: a file from the earlier version checks clean (version {ver or 'missing'})", rc == 0 and "0 to fix" in out
              and any(l.startswith("LOOK:") and "sensitive is not set" in l and l.endswith("(this file is from an earlier version)") for l in out.splitlines()), out)
    rc, page, _ = page_of(v1())
    check("v1: the page is still made from an earlier file", rc == 0 and "<h1>Dana Reyes</h1>" in page and "Quick pass" not in page and "Parking lot" not in page and "Timeline" not in page)

    # ---- how sensitive an idea is
    for unset in (lambda i: i.pop("sensitive"), lambda i: i.update(sensitive=[]), lambda i: i.update(sensitive=None)):
        rc, out = fixes(lambda k: unset(k["ideas"][1]), base())
        check("sensitive: every idea in a version 2 file must carry the setting", rc != 0 and "FIX:  idea 2 (First 30 Days): sensitive is not set. Choose any of health, money, legal, children, or none" in out, out)
    rc, out = fixes(lambda k: k["ideas"][1].pop("sensitive"), base(mode="fast"))
    check("sensitive: in a quick pass a missing setting is said, not refused", rc == 0 and "LOOK: idea 2 (First 30 Days): sensitive is not set. Choose any of health, money, legal, children, or none (skipped in the quick pass)" in out, out)
    rc, out = fixes(lambda k: k["ideas"][1].update(sensitive=["health"], risks="Some."), base())
    check("sensitive: an idea that touches health must say what could go wrong", rc != 0 and "it touches health and risks does not say what could go wrong" in out and "who checks it" in out, out)
    rc, out = fixes(lambda k: k["ideas"][1].update(sensitive=["health", "children"], risks="Some."), base(mode="fast"))
    check("sensitive: several categories are named together, and a quick pass does not relax it", rc != 0 and "it touches health and children and risks does not say" in out, out)
    rc, out = fixes(lambda k: k["ideas"][1].update(sensitive=["none", "money"]), base())
    check("sensitive: none cannot sit beside a category", rc != 0 and "sensitive says none and something else. Pick one" in out)
    rc, out = fixes(lambda k: k["ideas"][1].update(sensitive=["pets"]), base())
    check("sensitive: only the four categories or none", rc != 0 and "sensitive has 'pets'. Use only health, money, legal, children, or none" in out)
    kk = base()
    kk["ideas"][0].update(sensitive=["health", "legal"], risks="A wrong reminder could send a patient the wrong date. The dentist checks every message before it goes.")
    kk["ideas"][1].update(sensitive=["money", "children"], risks="A wrong sum could cost a family money. The practice owner checks each one.")
    rc, page, out = page_of(kk)
    check("sensitive: the page carries a plain note for each category", rc == 0 and all(f"<b>Take care: {c}.</b> {SPEC['sensitive'][c]}".replace("'", "&#x27;") in page for c in ("health", "legal", "money", "children")), out)
    check("sensitive: ideas marked none carry no note", page.count('class="risknote"') == 4)
    check("spec: a plain note for each of the four categories", list(SPEC["sensitive"]) == ["health", "money", "legal", "children"] and "hurt someone" in SPEC["sensitive"]["health"] and "professional must check" in SPEC["sensitive"]["health"]
          and "not legal advice" in SPEC["sensitive"]["legal"] and "lawyer must check" in SPEC["sensitive"]["legal"] and "cost someone money" in SPEC["sensitive"]["money"] and "parent or guardian" in SPEC["sensitive"]["children"])

    # ---- the path for a business that already has customers
    def existing(reach=12, **founder):
        k = base(path="existing", web_search="no")  # so the reminder to research is not among the lines counted
        k["founder"].update(people_they_can_reach="", sells="Bookkeeping for dental practices", serves="Owners of small dental practices", customers="About sixty over nine years",
                            asked_for="Help chasing unpaid insurance claims", customers_reachable=reach)
        k["founder"].update(founder)
        return k

    rc, out = fixes(lambda k: None, existing())
    check("existing: test one passes from the customers the business already has", rc == 0 and "0 to fix" in out and "NEXT: Run the next test, five problem conversations" in out, out)
    rc, page, _ = page_of(existing())
    check("existing: the page says test one passed from existing customers", rc == 0 and "Passed from your existing customers: 12 you can reach (Owners of small dental practices)" in page and page.count('<li class="done">') == 1)
    check("existing: the page shows the business as it is today", "<h2>Your business today</h2>" in page and "Bookkeeping for dental practices" in page and "What customers keep asking for that you do not sell" in page)
    rc, page, _ = page_of(base())
    check("new path: the page has no business box", rc == 0 and "Your business today" not in page and "Passed from your existing customers" not in page)
    rc, out = fixes(lambda k: None, existing(3))
    check("existing: fewer than five reachable customers does not pass test one", rc == 0 and "NEXT: Run the next test, people you can reach" in out, out)
    rc, out = fixes(lambda k: k["tests"]["access"].update(done=True, customer="Dental practice owners", people=9, how="A study club"), existing(3))
    check("existing: test one can still be passed the usual way", rc == 0 and "NEXT: Run the next test, five problem conversations" in out, out)
    rc, out = fixes(lambda k: None, existing(sells=""))
    check("existing: what the business sells is required", rc != 0 and "founder.sells is empty: ideas on this path are new things to offer the customers the business already has" in out and "people_they_can_reach" not in out, out)
    rc, out = fixes(lambda k: None, existing(serves=""))
    check("existing: who the business serves is required", rc != 0 and "founder.serves is empty" in out and "NEXT: Finish the founder's picture" in out, out)
    for bad in ("many", 2.5, True, -1):
        rc, out = fixes(lambda k: None, existing(bad))
        check(f"existing: reachable customers must be a whole number, not {bad!r}", rc != 0 and "founder.customers_reachable must be a whole number: how many past and current customers the founder could contact this month" in out, out)
    rc, out = fixes(lambda k: None, existing(asked_for="", customers=""))
    check("existing: what customers ask for is worth asking, not required", rc == 0 and "LOOK: founder.asked_for is empty. What customers already ask for is the best place to look for an idea" in out and "LOOK: founder.customers is empty" in out, out)
    rc, out = fixes(lambda k: None, existing(asked_for="A guaranteed payout on every claim"))
    check("existing: what a real business sells or is asked for may name a guarantee", rc == 0 and "0 to fix, 0 to look at" in out, out)
    rc, out = fixes(lambda k: k.update(mode="fast"), existing(sells=""))
    check("existing: in a quick pass a missing business field is said, not refused", rc == 0 and "LOOK: founder.sells is empty" in out and "(skipped in the quick pass)" in out, out)

    # ---- fast mode
    def fast():
        k = base(mode="fast")
        k["founder"]["problems_seen"] = ""
        k["chosen"].update(stop_if="", riskiest_assumption="")
        return k

    rc, out = fixes(lambda k: None, fast())
    soft = [l for l in out.splitlines() if l.endswith("(skipped in the quick pass)")]
    check("fast: the founder detail and the stopping point become things to look at", rc == 0 and len(soft) == 3 and all(l.startswith("LOOK: ") for l in soft)
          and all(any(x in l for l in soft) for x in ("founder.problems_seen is empty", "chosen.stop_if is empty", "chosen.riskiest_assumption is empty")), out)
    check("fast: the next step moves on without the founder's full picture", "NEXT: Run the next test, people you can reach" in out, out)
    for name, mut, want in (("a promise", lambda k: k["ideas"][1].update(risks="Guaranteed customers."), "promises money or a sure result"),
                            ("a claim marked as seen with nothing seen", lambda k: k["ideas"][1]["basis"].update(customer="observed"), "basis.customer is 'observed' but sources.customer is empty"),
                            ("a made-up label", lambda k: k["ideas"][1]["basis"].update(customer="proven"), "basis.customer must be one of"),
                            ("two ideas", lambda k: k["ideas"].pop(1), "Compare three to five"),
                            ("a forecast", lambda k: k["ideas"][1].update(customer="A market size of 2 billion"), "Idea Lab keeps no forecasts"),
                            ("a dash", lambda k: k["ideas"][1].update(customer="Dentists — new ones"), "em or en dash"),
                            ("a placeholder", lambda k: k["ideas"][1].update(customer="[who]"), "blank or a placeholder"),
                            ("a missing score", lambda k: k["ideas"][1]["scores"].pop("margin"), "scores.margin must be 0, 1 or 2"),
                            ("a choice with no reason", lambda k: k["chosen"].update(reason=""), "chosen.reason is empty"),
                            ("a choice with no first step", lambda k: k["chosen"].update(cheapest_test=""), "chosen.cheapest_test is empty"),
                            ("a founder with no name", lambda k: k["founder"].update(name=""), "founder.name is empty"),
                            ("a chosen idea nobody can be asked about", lambda k: k["ideas"][0]["scores"].update(customer_access=0), "none of the tests can run")):
        rc, out = fixes(mut, fast())
        check(f"fast: a quick pass still refuses {name}", rc != 0 and any(l.startswith("FIX:") and want in l for l in out.splitlines()), out)
    kk = fast()
    kk["ideas"][2].pop("sensitive")
    d, f = folder(kk)
    rc, out, _ = run(d, "sheet", f)
    page = (d / "IdeaLab/Idea_Lab.html").read_text()
    PAGES.append(page)
    check("fast: the page is marked as a quick pass", rc == 0 and '<span class="badge quick">Quick pass</span>' in page and '<span class="badge">Chosen</span>' in page)
    check("fast: the page lists what was skipped and says nothing was tested", "<h2>Skipped in this quick pass</h2>" in page and all(f"<li>{x}</li>" in page for x in (
        "The problems you have seen yourself", "The belief that sinks the idea if wrong", "What would make you stop", "The sensitivity setting for Insurance Answers"))
        and "What you have done for work" not in page and "Nothing here was tested. A quick pass is a first look, not a decision." in page)
    before = lab(f)
    rc, out, _ = run(d, "deepen", f)
    after = lab(f)
    rest = lambda k: {a: b for a, b in k.items() if a not in ("mode", "history")}
    check("deepen: makes it a full run and says what must now change", rc == 0 and out.startswith("Now a full run. Nothing was removed.") and out.count("NEXT:") == 1 and "FIX:  chosen.stop_if is empty" in out and "4 to fix" in out, out)
    check("deepen: nothing but the mode and one history entry changes", rest(before) == rest(after) and before["mode"] == "fast" and after["mode"] == "full" and before["history"] == []
          and len(after["history"]) == 1 and after["history"][0]["event"] == "deepen" and after["history"][0]["date"] == today and after["history"][0]["fix"] == 4)
    rc, out, _ = run(d, "check", f)
    check("deepen: the full rules apply afterwards", rc != 0 and "FIX:  chosen.stop_if is empty" in out and "FIX:  founder.problems_seen is empty" in out and "skipped in the quick pass" not in out, out)
    rc, out, err = run(d, "deepen", f)
    check("deepen: a full run cannot be deepened again", rc != 0 and "already a full run" in err and lab(f) == after)
    after["founder"]["problems_seen"] = "Recall lists nobody works."
    after["chosen"].update(stop_if="Fewer than two of five say yes.", riskiest_assumption="Practices will let an outsider near the list.")
    after["ideas"][2]["sensitive"] = ["none"]
    f.write_text(json.dumps(after))
    rc, out, _ = run(d, "sheet", f)
    page = (d / "IdeaLab/Idea_Lab.html").read_text()
    PAGES.append(page)
    check("deepen: once filled in, the page is no longer a quick pass", rc == 0 and "Quick pass" not in page and "Skipped in this quick pass" not in page and "Timeline" in page and "Made a full run" in page, out)
    rc, page, _ = page_of(base(mode="fast"))
    check("fast: a quick pass with nothing skipped says so", rc == 0 and "Quick pass" in page and "Nothing was skipped. Ask your assistant to make this a full run." in page and "Run deepen" not in page)

    # ---- the parking lot
    blank = lab(f0)
    d, f = folder(base(chosen=blank["chosen"]))
    raw = f.read_bytes()
    rc, out, err = run(d, "park", f, "First 30 Days", "--reason", "No time this year")
    check("park: refused while a choice is still to be made and fewer than three would be left", rc != 0 and "Cannot park 'First 30 Days': only 2 ideas would be left to compare. Add another idea first" in err and f.read_bytes() == raw, err)
    d, f = folder(base())
    raw = f.read_bytes()
    rc, out, err = run(d, "park", f, "First 30 Days")
    check("park: needs a reason", rc != 0 and 'Cannot park without a reason. Use --reason "..."' in err and f.read_bytes() == raw, err)
    rc, out, err = run(d, "park", f, "First 30 Days", "--reason", "   ")
    check("park: a blank reason is no reason", rc != 0 and "Cannot park without a reason" in err and f.read_bytes() == raw)
    rc, out, err = run(d, "park", f, "Tooth Fairy", "--reason", "No time")
    check("park: the idea must be on the list", rc != 0 and "Cannot park 'Tooth Fairy': it is not one of the ideas" in err and f.read_bytes() == raw, err)
    rc, out, err = run(d, "park", f, "Recall Rescue", "--reason", "No time")
    check("park: the chosen idea cannot be parked before a call to stop", rc != 0 and "Cannot park 'Recall Rescue': it is the chosen idea. Make the call to stop it first, or choose another idea" in err and f.read_bytes() == raw, err)
    rc, out, err = run(d, "park", f, "  first 30 days ", "--reason", "No time this year")
    k = lab(f)
    check("park: another idea can be set aside once one is chosen", rc == 0 and "Parked 'First 30 Days': No time this year" in out and out.count("NEXT:") == 1 and [i["name"] for i in k["ideas"]] == ["Recall Rescue", "Insurance Answers"], out + err)
    check("park: the entry keeps the idea, the reason and the date", len(k["parked"]) == 1 and k["parked"][0]["name"] == "First 30 Days" and k["parked"][0]["reason"] == "No time this year" and k["parked"][0]["date"] == today
          and k["parked"][0]["idea"] == base()["ideas"][1] and k["parked"][0]["was_chosen"] is False and "record" not in k["parked"][0])
    check("park: it is written into the history", len(k["history"]) == 1 and k["history"][0]["event"] == "park" and k["history"][0]["note"] == "First 30 Days" and k["history"][0]["parked"] == 1 and k["history"][0]["ideas"] == 2)
    rc, out, _ = run(d, "check", f)
    check("park: two ideas and one parked still check clean", rc == 0 and "0 to fix" in out, out)
    rc, out, _ = run(d, "sheet", f)
    page = (d / "IdeaLab/Idea_Lab.html").read_text()
    PAGES.append(page)
    check("page: the parking lot shows the idea and why it was set aside", rc == 0 and "<h2>Parking lot</h2>" in page and "Set aside, not thrown away." in page and "<b>First 30 Days</b><br>No time this year" in page and today in page)
    k["tests"]["access"] = dict(done=True, customer="Office managers at small dental practices", people=40, how="two study clubs")
    k["decision"] = dict(call="stop", reason="Nobody would hand over the list.")
    f.write_text(json.dumps(k))
    rc, out, err = run(d, "park", f, "Recall Rescue", "--reason", "Stopped after five conversations")
    k2 = lab(f)
    check("park: a stopped idea can be parked, and the board is cleared for the next choice", rc == 0 and k2["chosen"] == blank["chosen"] and k2["tests"] == blank["tests"] and k2["decision"] == blank["decision"] and len(k2["ideas"]) == 1, out + err)
    check("park: the stopped idea keeps its whole record", k2["parked"][1]["was_chosen"] is True and k2["parked"][1]["record"] == {"chosen": k["chosen"], "tests": k["tests"], "decision": k["decision"]}
          and k2["parked"][1]["record"]["tests"]["access"]["people"] == 40)
    check("park: the next step is to choose again", "NEXT: Score the ideas and choose one" in out, out)
    k3 = copy.deepcopy(k2)
    k3["chosen"] = dict(idea="Insurance Answers", reason="The questions come up every day.", riskiest_assumption="Managers trust a written answer.", cheapest_test="Answer ten questions by hand for one practice.", stop_if="The answers are wrong more than once in ten.")
    f.write_text(json.dumps(k3))
    rc, out, _ = run(d, "check", f)
    check("park: another idea can then be chosen", rc == 0 and "0 to fix" in out and "NEXT: Run the next test, people you can reach" in out, out)
    rc, out, err = run(d, "unpark", f, "first 30 days")
    k4 = lab(f)
    check("unpark: brings an idea back to the end of the list", rc == 0 and "Back on the list: 'First 30 Days'" in out and out.count("NEXT:") == 1 and [i["name"] for i in k4["ideas"]] == ["Insurance Answers", "First 30 Days"]
          and [e["name"] for e in k4["parked"]] == ["Recall Rescue"] and k4["history"][-1]["event"] == "unpark" and k4["history"][-1]["note"] == "First 30 Days", out + err)
    raw = f.read_bytes()
    rc, out, err = run(d, "unpark", f, "Tooth Fairy")
    check("unpark: refuses a name that is not parked", rc != 0 and "Cannot unpark 'Tooth Fairy': it is not in the parking lot" in err and f.read_bytes() == raw, err)
    rc, out, err = run(d, "unpark", f, "Recall Rescue")
    k5 = lab(f)
    check("unpark: with another idea chosen, the old record stays with the idea and is not judged", rc == 0 and k5["chosen"]["idea"] == "Insurance Answers" and k5["ideas"][-1]["earlier_record"]["decision"]["call"] == "stop"
          and k5["parked"] == [] and run(d, "check", f)[0] == 0, out + err)
    f.write_text(json.dumps(k2))
    rc, out, err = run(d, "unpark", f, "Recall Rescue")
    k6b = lab(f)
    check("unpark: with nothing chosen since, the stopped idea comes back with its record", rc == 0 and k6b["chosen"] == k["chosen"] and k6b["tests"] == k["tests"] and k6b["decision"]["call"] == "stop" and "NEXT: The founder stopped this idea" in out, out + err)
    five = base()
    five["ideas"] += [idea("D", [1] * 10), idea("E", [1] * 10)]
    five["parked"] = [dict(name="F", reason="Later", date=today, idea=idea("F", [1] * 10), was_chosen=False), dict(name="E", reason="Twice", date=today, idea=idea("E", [1] * 10), was_chosen=False)]
    d, f = folder(five)
    raw = f.read_bytes()
    rc, out, err = run(d, "unpark", f, "F")
    check("unpark: refuses a sixth idea", rc != 0 and "Cannot unpark 'F': there would be 6 ideas. Park one first" in err and f.read_bytes() == raw, err)
    rc, out, err = run(d, "unpark", f, "E")
    check("unpark: refuses a name already on the list", rc != 0 and "Cannot unpark 'E'" in err and "already has this name" in err and f.read_bytes() == raw, err)
    rc, out = fixes(lambda k: k["parked"][0].update(reason="It will make you $10k a month."), five)
    check("park: a promise in a reason is refused", rc != 0 and "parked (F): it promises money or a sure result" in out, out)
    rc, out = fixes(lambda k: k["parked"][0].update(reason="The market size is small"), five)
    check("park: a forecast in a reason is refused", rc != 0 and "parked (F): it estimates a market" in out, out)
    rc, out = fixes(lambda k: k["parked"][0].update(reason=""), five)
    check("park: a parked idea with no reason is refused", rc != 0 and "parked (F): has no reason" in out, out)
    rc, out = fixes(lambda k: k["ideas"].append(idea("G", [1] * 10)), five)
    check("park: parked ideas do not lift the limit of five on the list", rc != 0 and "there are 6 ideas" in out)
    rc, out = fixes(lambda k: k.update(parked="none"), base())
    check("check: parked must be a list", rc != 0 and "parked must be a list" in out)

    # ---- the cost check
    def cost(**c):
        k = base()
        k["ideas"][0]["cost"] = dict(per_use=0.4, uses_per_month=30, other_per_month=5, price_per_month=49, currency="$")
        k["ideas"][0]["cost"].update(c)
        return k

    rc, page, out = page_of(cost())
    check("cost: the page shows what is left for one customer for one month", rc == 0 and "<h2>The cost check</h2>" in page and "<dt>Left per customer per month</dt><dd>$32</dd>" in page and "<dt>Share of the price left</dt><dd>65%</dd>" in page
          and "<dt>Cost of one use</dt><dd>$0.4</dd>" in page and "<dt>Uses per customer per month</dt><dd>30</dd>" in page, out)
    check("cost: the page says the sums are the member's own and not a forecast", "Sums from your own numbers, for one customer for one month." in page and "This is arithmetic, not a forecast. It says nothing about how many customers there will be." in page)
    check("cost: the page never says revenue", "revenue" not in page.lower())
    rc, out = fixes(lambda k: None, cost())
    check("cost: healthy sums raise nothing", rc == 0 and "cost check" not in out, out)
    rc, out = fixes(lambda k: None, cost(price_per_month=15))
    check("cost: nothing left is flagged", rc == 0 and "LOOK: cost check: nothing is left per customer per month (-$2 of a price of $15). The price, the number of uses or the cost of one use has to change" in out, out)
    rc, out = fixes(lambda k: None, cost(price_per_month=20))
    check("cost: little left is flagged", rc == 0 and "LOOK: cost check: little is left per customer per month ($3, 15% of the price). Check the numbers with the member" in out, out)
    for bad in ("cheap", "0.4", True):
        rc, out = fixes(lambda k: None, cost(per_use=bad))
        check(f"cost: a figure must be a number, not {bad!r}", rc != 0 and f"idea 1 (Recall Rescue): cost.per_use must be a number, the member's own figure, not '{bad}'" in out, out)
    rc, out = fixes(lambda k: k["ideas"][0]["cost"].pop("uses_per_month"), cost())
    check("cost: three of four numbers is refused", rc != 0 and "cost.uses_per_month is missing. Fill all four numbers or remove the cost block" in out, out)
    rc, out = fixes(lambda k: None, cost(price_per_month=0))
    check("cost: the price must be more than nothing", rc != 0 and "cost.price_per_month must be more than 0" in out, out)
    rc, page, out = page_of(cost(per_use="", uses_per_month="", other_per_month="", price_per_month=""))
    check("cost: a block with no numbers is no cost check", rc == 0 and "The cost check" not in page, out)
    kk = base()
    kk["ideas"][1]["cost"] = dict(per_use=1, uses_per_month=30, other_per_month=5, price_per_month=20)
    rc, page, out = page_of(kk)
    check("cost: only the chosen idea's sums are shown and flagged", rc == 0 and "The cost check" not in page and "cost check" not in fixes(lambda k: None, kk)[1], out)
    rc, out = fixes(lambda k: k["ideas"][1].update(cost=dict(per_use="x", uses_per_month=1, other_per_month=1, price_per_month=9)), base())
    check("cost: numbers are checked on every idea that has them", rc != 0 and "idea 2 (First 30 Days): cost.per_use must be a number" in out)
    src = KIT.read_text()
    check("cost: the script holds no sum over a number of customers", "revenue" not in src.split("def cost_sums")[1].split("def total")[0].lower() and "customers_reachable *" not in src and "* f[" not in src)

    # ---- check-in and history
    d, f = folder(base(chosen=blank["chosen"], web_search="no"))
    rc, out, _ = run(d, "checkin", f)
    k = lab(f)
    check("checkin: the first one has nothing to compare with", rc == 0 and f"CHECK-IN {today}: Dana Reyes" in out and "Stage: choosing. Tests passed: 0 of 6. The call: unknown." in out and "First check-in. Nothing to compare with yet." in out
          and "0 to fix, 0 to look at." in out and out.count("NEXT:") == 1, out)
    first = k["history"][0]
    check("checkin: writes a dated entry with the stage, the tests passed and the call", len(k["history"]) == 1 and first["date"] == today and first["event"] == "checkin" and first["stage"] == "choosing" and first["tests_passed"] == 0
          and first["call"] == "unknown" and first["chosen"] == "" and first["ideas"] == 3 and first["interviews"] == 0 and first["fix"] == 0 and first["note"] == "", first)
    k.update(chosen=full()["chosen"])
    k["tests"]["access"] = dict(done=True, customer="Office managers at small dental practices", people=40, how="two study clubs")
    k["tests"]["interviews"] = [dict(conv, who="Manager 1")]
    f.write_text(json.dumps(k))
    rc, out, _ = run(d, "checkin", f)
    k = lab(f)
    check("checkin: says what changed since the last one", rc == 0 and f"Since the last check-in ({today}):" in out and "- tests passed: 0 to 1" in out and "- chosen: none to Recall Rescue" in out and "- stage: choosing to testing: interviews" in out
          and "- conversations that count: 0 to 1" in out and "First check-in" not in out and out.count("NEXT:") == 1 and "NEXT: Run the next test, five problem conversations" in out, out)
    check("checkin: earlier entries are left as they were", len(k["history"]) == 2 and k["history"][0] == first and k["history"][1]["tests_passed"] == 1)
    rc, out, _ = run(d, "checkin", f)
    check("checkin: says so when nothing has changed", rc == 0 and "- Nothing has changed." in out and len(lab(f)["history"]) == 3, out)
    rc, out, _ = run(d, "sheet", f)
    page = (d / "IdeaLab/Idea_Lab.html").read_text()
    PAGES.append(page)
    check("page: the timeline shows each check-in, newest first", rc == 0 and "<h2>Timeline</h2>" in page and f"<li>{today}: Check-in. Stage testing: interviews, 1 of 6 tests passed, call unknown.</li>" in page
          and page.index("Stage testing: interviews") < page.index("Stage choosing") and "earlier entries" not in page)
    k = lab(f)
    k["history"] = [dict(first, note=str(n)) for n in range(12)]
    f.write_text(json.dumps(k))
    run(d, "sheet", f)
    page = (d / "IdeaLab/Idea_Lab.html").read_text()
    check("page: the timeline shows the newest eight and counts the rest", page.count("Check-in (") == 8 and "Check-in (11)" in page and "Check-in (3)" not in page and "and 4 earlier entries in lab.json" in page)
    k["chosen"]["reason"] = ""
    f.write_text(json.dumps(k))
    rc, out, _ = run(d, "checkin", f)
    check("checkin: counts what must be fixed without listing it, and still writes the entry", rc == 1 and "1 to fix" in out and "FIX:" not in out and out.count("NEXT:") == 1 and len(lab(f)["history"]) == 13 and lab(f)["history"][-1]["fix"] == 1, out)
    rc, out = fixes(lambda k: k.update(history="none"), base())
    check("check: history must be a list", rc != 0 and "history must be a list" in out)
    d, f = folder(tested(6)[0] | {"decision": dict(call="stop", reason="Nobody finished.")})
    rc, out, _ = run(d, "checkin", f)
    check("checkin: a stopped idea is reported as stopped", "Stage: stopped. Tests passed: 6 of 6. The call: stop." in out, out)

    # ---- no forecasts
    for bad in ("A market size of 2 billion", "The addressable market is every dentist", "A TAM of all dental offices", "Projected revenue from year one", "5,000 customers by year two", "10k users in the first year"):
        rc, out = fixes(lambda k: k["ideas"][1].update(customer=bad), base())
        check(f"forecast: refused in an idea ({bad[:26]})", rc != 0 and "idea 2 (First 30 Days): it estimates a market or forecasts money or customers" in out and "Idea Lab keeps no forecasts. Take it out" in out, out)
    rc, out = fixes(lambda k: k["ideas"][1].update(customer="Tamara's team of five hygienists, and customers in the study club"), base())
    check("forecast: ordinary words are not mistaken for one", rc == 0, out)
    rc, out = fixes(lambda k: k["chosen"].update(reason="The market size is huge."), base())
    check("forecast: refused in the choice", rc != 0 and "chosen: it estimates a market" in out, out)
    rc, out = fixes(lambda k: k["brief"].update(customer="Dentists, with a revenue projection attached"), base())
    check("forecast: refused in the brief", rc != 0 and "brief: it estimates a market" in out, out)

    # ---- nothing a member types can become markup, and nothing calls an idea allowed
    kk = existing(serves="<script>alert(1)</script>")
    kk["founder"]["name"] = "<script>alert(1)</script>"
    kk["ideas"][0]["cost"] = dict(per_use=1, uses_per_month=2, other_per_month=3, price_per_month=40, currency="<script>alert(1)</script>")
    kk["parked"] = [dict(name="<script>alert(1)</script>", reason="<script>alert(1)</script>", date="<script>alert(1)</script>", idea=idea("P", [1] * 10), was_chosen=False)]
    kk["history"] = [dict(first, date="<script>alert(1)</script>", event="<script>alert(1)</script>", note="<script>alert(1)</script>", stage="<script>alert(1)</script>", call="<script>alert(1)</script>")]
    kk["mode"] = "fast"
    kk["ideas"][2].update(name="<script>alert(1)</script>", sensitive=[])
    rc, page, out = page_of(kk)
    check("page: no new field can inject markup", rc == 0 and "<script" not in page and page.count("&lt;script&gt;alert(1)&lt;/script&gt;") >= 12 and "The cost check" in page and "Parking lot" in page and "Timeline" in page, out)
    check("pages and the spec never say an idea is allowed", len(PAGES) >= 12 and all(PAGES) and not re.search(r"\bcompliant\b|\bcompliance\b|\bis legal\b|\bapproved\b", " ".join(PAGES) + json.dumps(SPEC), re.I))
    check("pages carry no dashes", "—" not in " ".join(PAGES) and "–" not in " ".join(PAGES))

    # ---- after the first review: a plain fact is never taken for a forecast
    facts = ("About 200 customers in 2024 and 150 before that", "40 customers in 3 towns", "300 users within 2 miles", "About 1,200 customers by the first of this year")
    for ok in facts:
        rc, out = fixes(lambda k: None, existing(customers=ok))
        check(f"facts: a count of customers is accepted where it is asked for ({ok[:28]})", rc == 0 and "0 to fix" in out, out)
    for ok in facts + ("They ask about TAM airline miles", "About 200 customers in 2024", "We won 200 customers by 2019", "Tam is the office manager, with 40 users in 3 offices"):
        rc, out = fixes(lambda k: k["ideas"][1].update(recurring_value=ok), base())
        check(f"facts: a plain count is not a forecast in an idea ({ok[:28]})", rc == 0 and "0 to fix" in out, out)
    rc, out = fixes(lambda k: None, existing(sells="Bookkeeping, revenue of 2 million in year one", serves="500 paying customers by December", customers="A market size of 2 billion", asked_for="$1m ARR by 2027"))
    check("facts: the four business fields are never read as forecasts", rc == 0 and "0 to fix, 0 to look at" in out, out)
    for ok in ("Roof repairs with a ten year guarantee", "Guaranteed next-day boiler repair", "Money back guarantee on all cleaning", "Risk-free trial lessons", "Bookkeeping for firms with $2m a year revenue"):
        for mode in ("full", "fast"):
            rc, out = fixes(lambda k: k.update(mode=mode), existing(sells=ok))
            check(f"facts: a business may sell a warranty or state its sales, {mode} run ({ok[:24]})", rc == 0 and "0 to fix, 0 to look at" in out, out)
    rc, out = fixes(lambda k: None, existing(sells="Roofs — all kinds", serves="[who]"))
    check("facts: the business fields still refuse a dash and a blank", rc != 0 and "founder: has an em or en dash" in out and "founder: still has a blank or a placeholder" in out, out)

    # ---- and a real forecast or promise is refused
    year = date.today().year + 1
    for bad in ("Revenue of 2 million in year one", "We expect 500 customers next year", "500 paying customers by December", "a 2 billion dollar market", "the market is worth $4bn", "tam of 2 billion",
                "$1m ARR by 2027", "sales forecast: 300 units", "projected profit of 40%", "A 3 billion market", "total addressable market of every clinic", "TAM: 2 billion", "MRR of $20k",
                "10,000 users in year one", f"2,000 subscribers by {year}", "300 customers within 6 months", "2 million in sales by June", f"$400k in revenue by {year}"):
        rc, out = fixes(lambda k: k["ideas"][1].update(recurring_value=bad), base())
        check(f"forecast: refused ({bad[:30]})", rc != 0 and "idea 2 (First 30 Days): it estimates a market or forecasts money or customers" in out, out)
    for bad in ("Makes $5000 per month in income", "income of 10k a month", "Guaranteeing results in 30 days", "100% certain to double your sales", "You will make six figures", "financial freedom in 90 days", "3x return on investment"):
        rc, out = fixes(lambda k: k["ideas"][1].update(recurring_value=bad), base())
        check(f"promise: refused ({bad[:30]})", rc != 0 and "idea 2 (First 30 Days): it promises money or a sure result" in out, out)
    rc, out = fixes(lambda k: k["ideas"][1].update(recurring_value="This idea is fully compliant and legal"), base())
    check("words: an idea cannot be called legal", rc != 0 and "idea 2 (First 30 Days): it says something is legal or within the rules" in out and "Say who will check it" in out, out)
    rc, out = fixes(lambda k: k["ideas"][1].update(risks="Patient records must be kept on a HIPAA compliant service, and a lawyer checks what is legal to send."), base())
    check("words: naming a rule to follow is not calling the idea legal", rc == 0, out)

    # ---- every text the page prints is checked
    kk = base()
    kk["ideas"][1].update(name="Guaranteed Income Machine", recurring_value="passive income of $10k a month, market size 2 billion")
    d, f = folder(kk)
    rc1 = run(d, "check", f)[0]
    rc2, out2, err2 = run(d, "park", f, "Guaranteed Income Machine", "--reason", "Maybe later")
    rc3, out3, _ = run(d, "check", f)
    check("park: parking an idea does not take its promises out of checking", rc1 == 1 and rc2 == 0 and rc3 == 1 and "FIX:  parked idea (Guaranteed Income Machine): it promises money or a sure result" in out3
          and "FIX:  parked idea (Guaranteed Income Machine): it estimates a market" in out3 and run(d, "sheet", f)[0] != 0 and not (d / "IdeaLab/Idea_Lab.html").exists(), out3 + err2)
    rc, out = fixes(lambda k: k["parked"][0]["idea"].update(customer="Dentists — [who]"), five)
    check("park: a parked idea is checked for dashes and blanks too", rc != 0 and "parked idea (F): still has a blank or a placeholder" in out and "parked idea (F): has an em or en dash" in out, out)
    t3 = tested(3)[0]
    for name, mut, tag in (("the reason for the call", lambda k: k.update(decision=dict(call="revise", reason="Guaranteed income of $10k a month, market size 2 billion")), "decision.reason"),
                           ("a note on test one", lambda k: k["tests"]["access"].update(how="They said it is guaranteed income, projected revenue $1m"), "tests.access"),
                           ("what was shown in the demand test", lambda k: k["tests"]["demand"].update(what_was_shown="A page promising passive income, a market size of 2 billion"), "tests.demand"),
                           ("what counted as acting", lambda k: k["tests"]["demand"].update(what_counted_as_acting="Signed up for guaranteed results, we expect 500 customers"), "tests.demand"),
                           ("a history note", lambda k: k.update(history=[dict(first, note="Guaranteed income, TAM of 2 billion")]), "history entry 1")):
        rc, out = fixes(mut, t3)
        check(f"words: a promise and a forecast are refused in {name}", rc != 0 and f"FIX:  {tag}: it promises money or a sure result" in out and f"FIX:  {tag}: it estimates a market" in out, out)
    t6 = tested(6)[0]
    for name, mut, tag in (("what went wrong", lambda k: k["tests"]["delivered"].update(what_went_wrong="Two wrong numbers — [TBD]"), "tests.delivered"),
                           ("where they got stuck", lambda k: k["tests"]["prototype"].update(where_they_got_stuck="Uploading — [TBD]"), "tests.prototype"),
                           ("the reason for the choice", lambda k: k["chosen"].update(reason="Because — [TBD]"), "chosen"),
                           ("the reason for the call", lambda k: k.update(decision=dict(call="revise", reason="Later — [TBD]")), "decision.reason"),
                           ("the brief", lambda k: k["brief"].update(out_of_scope=["Billing — [TBD]"]), "brief"),
                           ("a history note", lambda k: k.update(history=[dict(first, note="Later — [TBD]")]), "history entry 1"),
                           ("a source", lambda k: k["ideas"][0]["sources"].update(customer="Her own practice — [TBD]"), "idea 1 (Recall Rescue): sources")):
        rc, out = fixes(mut, t6)
        check(f"words: a dash and a blank are refused in {name}", rc != 0 and f"FIX:  {tag}: still has a blank or a placeholder ('[TBD]')" in out and f"FIX:  {tag}: has an em or en dash" in out, out)
    rc, out = fixes(lambda k: k["tests"]["price"].update(price_shown="$2k a month, a guaranteed rate"), tested(5)[0])
    check("words: the price shown in the price test is a fact and may name money", rc == 0, out)
    rc, out = fixes(lambda k: k["founder"].update(name="Guaranteed Income Dana"), base())
    check("words: the founder's name is not word-checked", rc == 0, out)
    rc, out = fixes(lambda k: k["founder"].update(name="D" * 81), base())
    check("words: the founder's name has a sensible length", rc != 0 and "founder.name is longer than 80 letters" in out, out)

    # ---- bad data gives a plain line, never a crash
    def calm(k, *cmds):
        """Run each command on the file and return what they printed, with whether the file was left alone."""
        d, f = folder(k)
        raw, said = f.read_bytes(), ""
        for c in cmds:
            rc, out, err = run(d, *((c, f) if isinstance(c, str) else (c[0], f, *c[1:])))
            said += out + err
        return said, f.read_bytes() == raw

    every = ("check", "sheet", "ready", "checkin", "deepen", ("park", "First 30 Days", "--reason", "Later"), ("unpark", "F"))
    held = dict(parked=[dict(name="F", reason="Later", date=today, idea=idea("F", [1] * 10), was_chosen=False)])
    for name, mut, want in (("a cost too large to be real", lambda k: k["ideas"][0].update(cost=dict(per_use=1e308, uses_per_month=1e308, other_per_month=5, price_per_month=49)), "ideas 1.cost.per_use: the number is too large to be real"),
                            ("a whole number of 400 digits as a cost", lambda k: k["ideas"][0].update(cost=dict(per_use=10 ** 400, uses_per_month=3, other_per_month=5, price_per_month=49)), "ideas 1.cost.per_use: the number is too large"),
                            ("a price of 400 digits", lambda k: k["ideas"][0].update(cost=dict(per_use=1, uses_per_month=3, other_per_month=5, price_per_month=10 ** 400)), "ideas 1.cost.price_per_month: the number is too large"),
                            ("a count of people too large to be real", lambda k: k["tests"]["access"].update(done=True, customer="Managers", people=10 ** 12), "tests.access.people: the number is too large"),
                            ("a list inside the sensitivity list", lambda k: k["ideas"][1].update(sensitive=[["health"]]), "sensitive has '[\"health\"]'. Use only"),
                            ("an object inside the sensitivity list", lambda k: k["ideas"][1].update(sensitive=[{"a": 1}]), "Use only health, money, legal, children, or none"),
                            ("ideas that are not a list", lambda k: k.update(ideas="none"), "FIX:  ideas must be a list, not \"none\""),
                            ("an idea that is not a set of fields", lambda k: k["ideas"].append(7), "FIX:  idea 4 must be a set of named fields, not 7"),
                            ("a founder that is text", lambda k: k.update(founder="Dana"), "FIX:  founder must be a set of named fields"),
                            ("a choice that is a list", lambda k: k.update(chosen=["Recall Rescue"]), "FIX:  chosen must be a set of named fields"),
                            ("tests that are text", lambda k: k.update(tests="done"), "FIX:  tests must be a set of named fields"),
                            ("one test that is a number", lambda k: k["tests"].update(demand=4), "FIX:  tests.demand must be a set of named fields"),
                            ("conversations that are not a list", lambda k: k["tests"].update(interviews={"a": 1}), "FIX:  tests.interviews must be a list"),
                            ("a call that is text", lambda k: k.update(decision="continue"), "FIX:  decision must be a set of named fields"),
                            ("a brief that is a list", lambda k: k.update(brief=[1]), "FIX:  brief must be a set of named fields"),
                            ("labels that are text", lambda k: k["ideas"][1].update(basis="hypothesis"), "FIX:  idea 2: basis must be a set of named fields"),
                            ("a label that is a list", lambda k: k["ideas"][1]["basis"].update(customer=["observed"]), "basis.customer must be one of"),
                            ("scores that are a list", lambda k: k["ideas"][1].update(scores=[2] * 10), "FIX:  idea 2: scores must be a set of named fields"),
                            ("sources that are text", lambda k: k["ideas"][1].update(sources="her"), "FIX:  idea 2: sources must be a set of named fields"),
                            ("a parked idea whose scores are text", lambda k: k["parked"][0]["idea"].update(scores="high"), "FIX:  parked idea (F): scores must be a set of named fields"),
                            ("a cost that is a word", lambda k: k["ideas"][1].update(cost="free"), "FIX:  idea 2: cost must be a set of named fields, not \"free\"")):
        kk = base(mode="fast", **held)
        mut(kk)
        said, same = calm(kk, *every)
        shape = "must be a" in want or "too large" in want  # a wrong shape or an absurd number also stops every command that writes
        check(f"bad data: {name} gets a plain line from every command" + (" and the file is left alone" if shape else ""), "Traceback" not in said and want in said and (same or not shape)
              and (not shape or said.count("have the wrong shape, so nothing was changed. Run: idea_lab.py check") == 4), said[-600:])
    kk = base(history=[dict(first, event=["checkin"]), dict(first, event={"a": 1}), "junk", 7])
    said, same = calm(kk, "check", "sheet")
    check("bad data: a history entry with a strange event still makes a page", "Traceback" not in said and "Wrote " in said, said)
    sys.dont_write_bytecode = True
    import importlib.util
    spec = importlib.util.spec_from_file_location("idea_lab_under_test", KIT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    whole_file = tested(6)[0] | dict(path="existing", mode="fast", decision=dict(call="continue", reason="Two of six committed."), **held)
    whole_file["founder"].update(sells="Bookkeeping", serves="Dental practices", customers="Sixty", asked_for="Claims help", customers_reachable=12)
    whole_file["ideas"][0]["cost"] = dict(per_use=0.4, uses_per_month=30, other_per_month=5, price_per_month=49, currency="$")
    whole_file["history"] = [dict(first)]
    whole_file["parked"][0]["record"] = {k: copy.deepcopy(whole_file[k]) for k in ("chosen", "tests", "decision")}
    whole_file["brief"] = {k: (["One thing"] if kind == "list" else "One thing") for k, _, kind in SPEC["brief"]}
    whole_file["web_search"] = "no"
    whole_file["ideas"][0]["research"] = [dict(claim="price", finding="From 99 a month", source="RecallPro pricing page", url="https://example.com/pricing", date="2026-03-14")]
    whole_file["parked"][0]["idea"]["research"] = [dict(claim="complaint", finding="Slow support", source="A forum thread", url="", date="2026-03-14")]
    notes_dir = Path(tempfile.mkdtemp())
    (notes_dir / "notes").mkdir()
    (notes_dir / "notes/01.txt").write_text("We printed the list in October. It comes up every month. Probably sixty cleanings. The hygienists call.")
    whole_file["tests"]["interviews"][0].update(notes_file="notes/01.txt", quotes=dict(recent_behavior=["We printed the list"], how_often="It comes up every month", what_it_cost=["Probably sixty cleanings"], what_they_do_instead=["The hygienists call"]))
    mod.BASE = notes_dir
    wrong = (None, True, 0, -1, 1.5, 10 ** 400, 1e308, float("nan"), float("inf"), "x", "", [], [[]], [None], {}, {"a": 1}, [{"a": [1]}], "\ud800")

    def spots(v, path=()):
        yield path
        for k, x in (v.items() if isinstance(v, dict) else enumerate(v) if isinstance(v, list) else ()):
            yield from spots(x, path + (k,))

    crashed, tried = [], 0
    for path in list(spots(whole_file))[1:]:
        for bad in wrong:
            k = copy.deepcopy(whole_file)
            at = k
            for step in path[:-1]:
                at = at[step]
            at[path[-1]] = bad
            tried += 1
            try:
                mod.SHAPE = mod.tidy(k)
                fix, _ = mod.problems(k)
                mod.next_step(k), mod.snapshot(k), mod.skipped(k)
                page = mod.render(k).encode("utf-8", "replace")
                json.dumps(k, ensure_ascii=False).encode("utf-8", "replace")
            except Exception as e:
                crashed.append((path, repr(bad)[:20], repr(e)[:80]))
    mod.SHAPE = []
    check(f"bad data: every value in a full file swapped for {len(wrong)} wrong ones, and nothing crashes", tried > 3000 and not crashed, (len(crashed), crashed[:4]))

    # ---- the page does not scroll sideways, and small costs are shown
    css = KIT.read_text().split('CSS = """')[1].split('"""')[0]
    check("page: long unbroken text wraps everywhere, and cards fit a narrow phone", "body{margin:0;overflow-wrap:anywhere;" in css and "minmax(min(290px,100%),1fr)" in css and "grid-template-columns:38px minmax(0,1fr)" in css and ".scroll{overflow-x:auto}" in css)
    rc, page, out = page_of(cost(per_use=0.004, uses_per_month=1000))
    check("cost: a cost under one cent is shown, not rounded to nothing", rc == 0 and "<dt>Cost of one use</dt><dd>$0.004</dd>" in page and "<dt>Left per customer per month</dt><dd>$40</dd>" in page, out)
    rc, page, out = page_of(cost(per_use=0.00042, uses_per_month=1, other_per_month=0, price_per_month=0.004))
    check("cost: a tiny price is shown as it is", rc == 0 and "<dd>$0.00042</dd>" in page and "<dt>Price per customer per month</dt><dd>$0.004</dd>" in page and "<dd>$0</dd>" not in page.split("The cost check")[1].split("<h2>")[0].replace("<dd>$0</dd></div><div><dt>Price", ""), out)
    rc, out = fixes(lambda k: None, cost(per_use=0.004, uses_per_month=1000, other_per_month=5, price_per_month=0.004))
    check("cost: a tiny price with nothing left says the real figures", "of a price of $0.004)" in out, out)
    rc, page, out = page_of(cost(currency="US dollars "))
    check("cost: a currency written as a word goes after the figure", rc == 0 and "<dd>0.4 US dollars</dd>" in page and "US dollars0" not in page, out)
    rc, out = fixes(lambda k: None, cost(per_use=1, uses_per_month=141, other_per_month=0, price_per_month=200))
    check("cost: a share just under the line is flagged, and not shown rounded up", "LOOK: cost check: little is left per customer per month ($59, 29% of the price)" in out, out)
    rc, out = fixes(lambda k: None, cost(per_use=-1))
    check("cost: a figure below nothing is refused in plain words", rc != 0 and "idea 1 (Recall Rescue): cost.per_use cannot be less than 0" in out, out)

    # ---- a console that cannot print a letter
    def narrow(cwd, *args, enc="cp1252"):
        q = subprocess.run([sys.executable, "-B", str(KIT), *map(str, args)], capture_output=True, cwd=str(cwd), timeout=120, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": enc, "PYTHONUTF8": "0"})
        return q.returncode, q.stdout.decode(enc, "replace"), q.stderr.decode(enc, "replace")

    kk = base()
    kk["founder"]["name"] = "田中 さくら 🌸"
    kk["ideas"][1]["name"] = "予約リマインダー 🦷"
    for enc in ("cp1252", "ascii"):
        d, f = folder(kk)
        f.write_text(json.dumps(kk, ensure_ascii=False), encoding="utf-8")
        rc1, out1, err1 = narrow(d, "check", f, enc=enc)
        rc2, out2, err2 = narrow(d, "checkin", f, enc=enc)
        rc3, out3, err3 = narrow(d, "park", f, "予約リマインダー 🦷", "--reason", "Later", enc=enc)
        rc4, out4, err4 = narrow(d, "unpark", f, "予約リマインダー 🦷", enc=enc)
        rc5, out5, err5 = narrow(d, "sheet", f, enc=enc)
        after = json.loads(f.read_text(encoding="utf-8"))
        check(f"console: a {enc} console finishes every command and the file is saved as UTF-8", (rc1, rc2, rc3, rc4, rc5) == (0, 0, 0, 0, 0) and "Traceback" not in err1 + err2 + err3 + err4 + err5 and "CHECK-IN" in out2 and "Parked" in out3
              and "Back on the list" in out4 and [e["event"] for e in after["history"]] == ["checkin", "park", "unpark"] and after["ideas"][-1]["name"] == "予約リマインダー 🦷"
              and "予約リマインダー 🦷" in (d / "IdeaLab/Idea_Lab.html").read_text(encoding="utf-8"), err1 + err2 + err3 + err4 + err5)
    src = KIT.read_text()
    check("console: check-in saves before it prints", src.split("def cmd_checkin")[1].index("save(a.kit, kit)") < src.split("def cmd_checkin")[1].index("print("))

    # ---- the smaller things
    kk = tested(6)[0] | dict(mode="fast", decision=dict(call="continue", reason="Two of six committed."))
    kk["brief"] = {k: (["One thing"] if kind == "list" else "One thing") for k, _, kind in SPEC["brief"]}
    kk["chosen"]["stop_if"] = ""
    d, f = folder(kk)
    rc, out, err = run(d, "ready", f)
    run(d, "sheet", f)
    page = (d / "IdeaLab/Idea_Lab.html").read_text()
    PAGES.append(page)
    check("fast: a quick pass is never ready to hand on", rc != 0 and "NOT READY TO BUILD" in out and "this is still a quick pass" in out and "READY FOR" not in out, out + err)
    check("fast: a quick pass with tests passed does not say nothing was tested", "Quick pass" in page and "Nothing here was tested" not in page and "A quick pass is a first look, not a decision." in page
          and "This is still a quick pass. Make it a full run" in page)
    d, f = folder(base())
    raw = f.read_bytes()
    for bad, want in (("Guaranteed income elsewhere", "promises money or a sure result"), ("Later — maybe", "em or en dash"), ("Later [TBD]", "blank or a placeholder"), ("The market size is small", "Idea Lab keeps no forecasts")):
        rc, out, err = run(d, "park", f, "First 30 Days", "--reason", bad)
        check(f"park: a reason the check would refuse is refused at once ({want[:22]})", rc != 0 and "Cannot park 'First 30 Days': the reason" in err and want in err and f.read_bytes() == raw, err)
    rc, out = fixes(lambda k: k["ideas"][1].update(sensitive="health"), base())
    check("sensitive: text where a list belongs is named as the wrong shape", rc != 0 and 'FIX:  idea 2 (First 30 Days): sensitive must be a list, such as ["health"] or ["none"], not "health"' in out and "is not set" not in out, out)
    rc, out = fixes(lambda k: k["ideas"][1].update(sensitive={"health": True}), base(mode="fast"))
    check("sensitive: the wrong shape is refused in a quick pass too", rc != 0 and "sensitive must be a list" in out, out)
    kk = base()
    kk["ideas"][1].update(sensitive=["health", "health"], risks="A wrong reminder could send a patient the wrong date. The dentist checks every message.")
    rc, page, out = page_of(kk)
    check("sensitive: a category named twice shows one note", rc == 0 and page.count('class="risknote"') == 1, out)
    rc, out = fixes(lambda k: k["ideas"][1].pop("sensitive"), base(version="10.0"))
    check("version: 10.0 is not an earlier version", rc != 0 and "FIX:  idea 2 (First 30 Days): sensitive is not set" in out and "earlier version" not in out, out)
    kk = base(history=[dict(first, note=str(n)) for n in range(9)])
    rc, page, out = page_of(kk)
    check("page: one earlier entry is not called entries", rc == 0 and "and 1 earlier entry in lab.json" in page and "1 earlier entries" not in page, out)
    kk = base(history=[dict(first) for n in range(10)] + [dict(first, event="park", note="Old idea")])
    rc, page, out = page_of(kk)
    check("page: check-ins that repeat each other are listed once", rc == 0 and page.count("Check-in. Stage choosing") == 1 and "Set aside (Old idea)" in page and "earlier entr" not in page, out)
    d, f = folder(tested(6)[0] | {"decision": dict(call="stop", reason="Nobody would hand over the list.")})
    rc, out, _ = run(d, "check", f)
    check("wording: a reason that ends with a full stop is not given a second one", "NEXT: The founder stopped this idea: Nobody would hand over the list. Go back" in out and ".." not in out, out)
    rc, out = fixes(lambda k: None, existing(sells=""))
    check("wording: on the existing-business path the next step asks about the business", "NEXT: Finish the founder's picture: what the business sells, who it serves" in out and "who they can reach, and" not in out, out)
    d, f = folder(base())
    run(d, "park", f, "First 30 Days", "--reason", "Later")
    rc, out, _ = run(d, "checkin", f)
    check("wording: after a park, the check-in compares with the last entry, not the last check-in", f"Since the last entry ({today}):" in out and "Since the last check-in" not in out, out)
    kk = base(ideas=[], chosen=blank["chosen"], parked=[dict(name=n, reason="Later", date=today, idea=idea(n, [1] * 10), was_chosen=False) for n in "ABC"])
    d, f = folder(kk)
    rc, out, err = run(d, "sheet", f)
    check("wording: with every idea parked, the page asks for one to be brought back", rc != 0 and "every idea is in the parking lot. Add new ideas or bring one back first." in err, err)

    # ================================================================ research and notes
    row = dict(claim="current_alternative", finding="RecallPro sells a reminder add-on to dental practices", source="RecallPro pricing page", url="https://example.com/pricing", date="2026-03-14")

    def researched(*rows, **kw):
        k = base(**kw)
        k["ideas"][1]["research"] = [dict(r) for r in rows]
        return k

    check("spec: the eight things a research row can be about", SPEC["research_claims"] == CLAIMS + ["competitor", "price", "complaint"])
    rc, out = fixes(lambda k: None, researched(row))
    check("research: a row with a claim, a finding, a source and a date passes", rc == 0 and "0 to fix, 0 to look at" in out, out)
    T = "idea 2 (First 30 Days) research row 1"
    for name, change, want in (("no source", dict(source=""), f"FIX:  {T}: has no source. Record only what was found, with who said it or the page it is on"),
                               ("a source of spaces", dict(source="   "), f"{T}: has no source"),
                               ("no date", dict(date=""), f"FIX:  {T}: has no date. Write the day it was found, as YYYY-MM-DD"),
                               ("a date in words", dict(date="last week"), f"{T}: date 'last week' is not a date like 2026-03-14"),
                               ("a day that does not exist", dict(date="2026-02-30"), f"{T}: date '2026-02-30' is not a date like 2026-03-14"),
                               ("a date written another way", dict(date="20260314"), "is not a date like 2026-03-14"),
                               ("a date that has not come", dict(date="2999-01-01"), f"{T}: date '2999-01-01' has not come yet"),
                               ("the internet as a source", dict(source="the internet"), f"FIX:  {T}: source 'the internet' does not say who or what page. Name the person, the company or the page"),
                               ("an assistant as a source", dict(source="ChatGPT."), "does not say who or what page"),
                               ("a search as a source", dict(source="Google"), "does not say who or what page"),
                               ("a claim nobody keeps", dict(claim="tam"), f"FIX:  {T}: claim 'tam' must be one of customer, painful_job, current_alternative, recurring_value, how_to_reach, competitor, price, complaint"),
                               ("no claim", dict(claim=""), f"{T}: claim '' must be one of"),
                               ("no finding", dict(finding=""), f"FIX:  {T}: finding is empty. Record what was found, in plain words"),
                               ("a link with no http", dict(url="example.com/x"), f"FIX:  {T}: url must start with http:// or https://, or be left empty"),
                               ("a script as a link", dict(url="javascript:alert(1)"), "url must start with http:// or https://"),
                               ("a link with a space in it", dict(url="https://example.com/a b"), "url must start with http:// or https://"),
                               ("a placeholder finding", dict(finding="[what they sell]"), f"{T}: still has a blank or a placeholder"),
                               ("a dash in a source", dict(source="RecallPro — pricing page"), f"{T}: has an em or en dash"),
                               ("a finding that is a number", dict(finding=7), f"FIX:  {T}: finding must be text, not 7"),
                               ("a source that is a list", dict(source=["a"]), f"FIX:  {T}: source must be text, not [\"a\"]"),
                               ("a date that is a number", dict(date=20260314), f"FIX:  {T}: date must be text, not 20260314"),
                               ("a link that is true", dict(url=True), f"FIX:  {T}: url must be text, not true"),
                               ("a claim that is a list", dict(claim=["price"]), f"FIX:  {T}: claim must be text")):
        said, same = calm(researched(dict(row, **change)), "check", "sheet", "ready")
        check(f"research: {name} is refused in plain words", "Traceback" not in said and want in said and "thing(s) must change before the page is made" in said, said[:500])
    for bad, want in ((7, "research row 1: must be a set of named fields (claim, finding, source, url, date), not 7"), ("a note", "must be a set of named fields (claim, finding, source, url, date), not \"a note\""), ([row], "must be a set of named fields"), (None, "must be a set of named fields")):
        k = researched()
        k["ideas"][1]["research"] = [bad]
        said, same = calm(k, *every)
        check(f"research: a row that is {json.dumps(bad)[:12]} gets a plain line from every command", "Traceback" not in said and want in said, said[:400])
    for bad in ("none", {"a": 1}, 7, True):
        k = researched(parked=held["parked"])
        k["ideas"][1]["research"] = bad
        said, same = calm(k, *every)
        check(f"research: rows that are {json.dumps(bad)} are a wrong shape, and the file is left alone", "Traceback" not in said and "FIX:  idea 2: research must be a list" in said and same and said.count("have the wrong shape, so nothing was changed") == 4, said[:400])
    k = researched(parked=[dict(held["parked"][0], idea=idea("F", [1] * 10, research="lots"))])
    said, same = calm(k, *every)
    check("research: a parked idea whose rows are text is a wrong shape too", "Traceback" not in said and "FIX:  parked idea (F): research must be a list" in said and same, said[:400])
    k = researched(parked=[dict(held["parked"][0], idea=idea("F", [1] * 10, research=[dict(row, finding="[fill in]"), 7]))])
    said, same = calm(k, "check", ("unpark", "F"), "check")
    check("research: a parked idea's rows keep the placeholder check, and are checked in full once it is back", "Traceback" not in said and "parked idea (F): research: still has a blank or a placeholder" in said
          and "idea 4 (F) research row 2: must be a set of named fields" in said, said[:600])
    for ok in ("RecallPro says it guarantees a reply in one day and charges $2k a month in revenue share", "Their page says the market size is 2 billion", "A forum post: this will make you $10k"):
        rc, out = fixes(lambda k: None, researched(dict(row, finding=ok)))
        check(f"research: a finding is what someone else wrote, so it may name money ({ok[:24]})", rc == 0 and "0 to fix" in out, out)
    rc, out = fixes(lambda k: k["ideas"][1].update(risks="This will make you $10k a month."), researched(row))
    check("research: a row does not relax the promise rule on the idea itself", rc != 0 and "promises money or a sure result" in out)
    for claim in ("competitor", "price"):
        rc, out = fixes(lambda k: None, researched(dict(row, claim=claim, url="")))
        check(f"research: a {claim} row with no link is worth a look", rc == 0 and f"LOOK: {T}: has no link. Add the page address if there is one" in out, out)
    rc, out = fixes(lambda k: None, researched(dict(row, claim="complaint", url="")))
    check("research: a complaint heard from a person needs no link", rc == 0 and "has no link" not in out, out)

    # ---- a claim can rest on a research row
    def rests(label, *rows):
        k = researched(*rows)
        k["ideas"][1]["basis"]["current_alternative"] = label
        return fixes(lambda k: None, k)

    rc, out = rests("reported", row)
    check("basis: 'reported' backed only by a research row is accepted", rc == 0 and "0 to fix, 0 to look at" in out, out)
    rc, out = rests("reported")
    check("basis: without the row it is refused, and the line says how to put it right", rc != 0 and "FIX:  idea 2 (First 30 Days): basis.current_alternative is 'reported' but sources.current_alternative is empty and no research row backs it. "
          "Say what was seen or who said it, add a research row with its source, or call it a hypothesis" in out, out)
    rc, out = rests("observed", row)
    check("basis: 'observed' on something read gets a look, not a refusal", rc == 0 and "LOOK: idea 2 (First 30 Days): basis.current_alternative is 'observed' on something read, not seen. 'reported' is the honest label" in out, out)
    rc, out = rests("reported", dict(row, claim="price"))
    check("basis: a row about something else does not back the claim", rc != 0 and "no research row backs it" in out, out)
    for name, change in (("no source", dict(source="")), ("no date", dict(date="")), ("a date that is not one", dict(date="soon"))):
        rc, out = rests("reported", dict(row, **change))
        check(f"basis: a row with {name} does not back a claim", rc != 0 and "no research row backs it" in out, out)
    k = researched(row, mode="fast")
    k["ideas"][1]["basis"]["customer"] = "reported"
    rc, out = fixes(lambda k: None, k)
    check("basis: a quick pass relaxes none of this", rc != 0 and "FIX:  idea 2 (First 30 Days): basis.customer is 'reported'" in out and "skipped in the quick pass" not in out.split("basis.customer")[1].split("\n")[0], out)
    rc, out = fixes(lambda k: None, researched(dict(row, source=""), mode="fast"))
    check("research: a quick pass still refuses a row with no source", rc != 0 and "has no source" in out, out)

    # ---- when the web could not be searched
    rc, out = fixes(lambda k: None, base())
    check("research: a full run with nothing looked up is told to look, or to say it could not", rc == 0 and 'LOOK: no research is recorded for any idea. Search where you can, or set web_search to "no" and tell the member' in out, out)
    for name, kk in (("a quick pass", base(mode="fast")), ("a file that says the web could not be searched", base(web_search="no")), ("a file with one row", researched(row)), ("a file from the earlier version", v1())):
        rc, out = fixes(lambda k: None, kk)
        check(f"research: {name} is not given that line", rc == 0 and "no research is recorded" not in out, out)
    rc, out = fixes(lambda k: None, base(web_search="yes"))
    check("research: saying the web was searched does not stand in for a row", "no research is recorded for any idea" in out, out)
    for bad in ("maybe", True, 1, ["no"], {"a": 1}):
        said, same = calm(base(web_search=bad), "check", "sheet", "checkin")
        check(f"research: web_search of {json.dumps(bad)} is refused in plain words", "Traceback" not in said and 'FIX:  web_search must be "yes", "no" or left empty, not ' + json.dumps(bad) in said, said[:300])
    rc, page, out = page_of(base(web_search="no"))
    check("page: says so when the web could not be searched", rc == 0 and "The web could not be searched in this session. Claims without a source stay guesses until someone looks." in page, out)
    rc, page, out = page_of(researched(row, dict(row, claim="price", finding="<b>From 99 a month</b>", source="<b>x</b> & co", url="", date="2026-03-15"), dict(row, claim="complaint", url="https://example.com/?a=\"onmouseover=\"x&b=<i>")))
    card = page.split("First 30 Days</h3>")[1].split("</article>")[0] if rc == 0 else ""
    check("page: an idea shows what was found, with the source and the date", "<dt>What was found</dt>" in card and "RecallPro sells a reminder add-on to dental practices" in card and "RecallPro pricing page, 2026-03-14." in card
          and "<b>What they do about it today.</b>" in card and "<b>Price.</b>" in card and "<b>Complaint.</b>" in card and "The web could not be searched" not in page, out)
    check("page: a link is shown only when it is a web address, and marked not to be followed by robots", card.count("<a ") == 2 and '<a href="https://example.com/pricing" rel="noopener nofollow">source page</a>' in card)
    check("page: what was found is escaped", "&lt;b&gt;x&lt;/b&gt; &amp; co" in card and "&lt;b&gt;From 99 a month&lt;/b&gt;" in card and "<b>x</b>" not in card and "<b>From" not in card and 'onmouseover="x' not in card
          and '<a href="https://example.com/?a=&quot;onmouseover=&quot;x&amp;b=&lt;i&gt;" rel="noopener nofollow">' in card)
    check("page: ideas with nothing found show no empty heading", page.count("<dt>What was found</dt>") == 1)

    # ---- research in the check-in
    d, f = folder(researched(row))
    run(d, "checkin", f)
    k = lab(f)
    k["ideas"][0]["research"] = [dict(row, claim="price"), dict(row, claim="complaint")]
    f.write_text(json.dumps(k))
    rc, out, _ = run(d, "checkin", f)
    check("checkin: counts research rows and says when the count has changed", rc == 0 and lab(f)["history"][0]["research"] == 1 and lab(f)["history"][1]["research"] == 3 and "- research rows: 1 to 3" in out, out)
    k = researched(row, history=[{k: v for k, v in first.items() if k != "research"}])
    d, f = folder(k)
    rc, out, _ = run(d, "checkin", f)
    check("checkin: an entry written before research was counted reads as none", "- research rows: 0 to 1" in out and "none to" not in out.split("research rows")[1].split("\n")[0], out)

    # ---- conversations written up from notes
    NOTE = ("Call with Priya, office manager, three dentists.\nShe said: we printed the   recall list\nin October and got through twenty names.\nIt comes up every month, like clockwork.\n"
            "I’d say we lose about sixty cleanings — it’s a lot.\nThe hygienists call when someone cancels.\nI would totally use that. Sounds cool. Probably weekly.\n<img src=x> was typed in the chat.\n")
    rec = dict(who="Priya, office manager, three dentists", notes_file="notes/01.txt", recent_behavior="Printed the list in October and got through twenty names", how_often="Every month",
               what_it_cost="About sixty cleanings", what_they_do_instead="Hygienists call on cancellations",
               quotes=dict(recent_behavior=["WE PRINTED the recall list in  October"], how_often="It comes up every month", what_it_cost=["we lose about sixty cleanings — it's a lot"],
                           what_they_do_instead=["The hygienists call when someone cancels"]))

    def noted(*recs, notes=NOTE, **kw):
        """A folder whose file has passed test one and holds these conversations, with the notes beside it."""
        k = base(web_search="no", **kw)
        k["tests"]["access"] = dict(done=True, customer="Office managers at small dental practices", people=40, how="two study clubs")
        k["tests"]["interviews"] = [copy.deepcopy(r) for r in recs]
        d, f = folder(k)
        (d / "IdeaLab/notes").mkdir()
        if notes is not None:
            for n in range(1, 6):
                (d / f"IdeaLab/notes/{n:02d}.txt").write_text(notes, encoding="utf-8")
        return d, f

    def said_of(*recs, cmds=("check",), **kw):
        d, f = noted(*recs, **kw)
        out = ""
        for c in cmds:
            rc, o, e = run(d, c, f)
            out += o + e
        return rc, out, d, f

    def change(**kw):
        r = copy.deepcopy(rec)
        for k, v in kw.items():
            if isinstance(v, tuple):  # the field and its quotes together
                r[k], r["quotes"][k] = v
            else:
                r[k] = v
        return r

    I = "interview 1 (Priya, office manager, three dentists)"
    rc, out, d, f = said_of(rec)
    check("notes: a record whose quotes are all in the notes passes and counts", rc == 0 and "0 to fix, 0 to look at" in out and "1 of 5 done" in out, out)
    check("notes: case, spacing, line breaks and curly apostrophes do not matter when a quote is looked up", "does not appear" not in out and "’" in (d / "IdeaLab/notes/01.txt").read_text(encoding="utf-8"))
    rc, out, d, f = said_of(change(recent_behavior=(rec["recent_behavior"], ["We printed the recall list in November"])))
    check("notes: a quote changed by one word is refused", rc != 0 and f"FIX:  {I}: the quote for recent_behavior does not appear in notes/01.txt: 'We printed the recall list in November'. Quotes are copied word for word, never tidied" in out
          and "0 of 5 done" in out, out)
    rc, out, d, f = said_of(change(recent_behavior=(rec["recent_behavior"], ["we printed the recall list", "x" * 200 + " y"])))
    check("notes: a long quote is cut short in the line, and one bad quote among good ones is still refused", rc != 0 and "'" + "x" * 80 + "'. Quotes are copied" in out, out)
    rc, out, d, f = said_of(change(what_it_cost=("About sixty cleanings", [])))
    check("notes: a field with no quote behind it is refused", rc != 0 and f"FIX:  {I}: what_it_cost is filled but has no quote from the notes. Add the words that support it, or leave it empty" in out, out)
    r = copy.deepcopy(rec)
    del r["quotes"]
    rc, out, d, f = said_of(r)
    check("notes: a record with a notes file and no quotes at all is refused field by field", rc != 0 and out.count("is filled but has no quote from the notes") == 4, out)
    rc, out, d, f = said_of(change(how_often=("Every month", ["monthly"])))
    check("notes: a one-word quote is too short to check", rc != 0 and f"FIX:  {I}: the quote for how_often is too short to check. Copy at least two words" in out, out)
    for bad in ("../x.txt", "notes/1.txt", "notes/01.txt/../../lab.json", "/etc/passwd", "notes/01.md", "notes\\01.txt", "notes/001.txt", " notes/01.txt", 7, True, ["notes/01.txt"], {"a": 1}):
        rc, out, d, f = said_of(change(notes_file=bad), cmds=("check", "sheet", "checkin"))
        check(f"notes: a notes file named {json.dumps(bad)} is refused", "Traceback" not in out and f"FIX:  {I}: notes_file must look like notes/01.txt, inside the IdeaLab folder" in out and "0 of 5 done" in out, out[:400])
    rc, out, d, f = said_of(change(notes_file="notes/09.txt"))
    check("notes: a notes file that is not there is refused", rc != 0 and f"FIX:  {I}: notes_file 'notes/09.txt' was not found beside lab.json" in out and "does not appear" not in out, out)
    d, f = noted(rec)
    (d / "IdeaLab/notes/01.txt").unlink()
    (d / "IdeaLab/notes/01.txt").mkdir()
    rc, out, err = run(d, "check", f)
    check("notes: a folder where the notes file should be is refused, not a crash", rc == 1 and "was not found beside lab.json" in out and "Traceback" not in err, out + err)
    d, f = noted(rec)
    (d / "IdeaLab/notes/01.txt").write_bytes(b"\xff\xfe\x00 not text \x80")
    rc, out, err = run(d, "check", f)
    check("notes: a notes file that is not text is read without a crash, and the quotes are not found in it", rc == 1 and "does not appear in notes/01.txt" in out and "Traceback" not in err, out + err)
    rc, out, d, f = said_of(change(how_often=("", []), what_it_cost=("", [])), cmds=("check", "sheet", "checkin"))
    k = lab(f)["tests"]["interviews"][0]
    check("notes: what the notes do not answer is listed and left empty", f"LOOK: {I}: not answered, ask next time: how_often, what_it_cost" in out and "FIX:" not in out and "Wrote " in out and "1 of 5 done" in out
          and k["how_often"] == "" and k["what_it_cost"] == "" and k["quotes"]["how_often"] == [], out)
    check("notes: the script reads the notes and never writes them", (d / "IdeaLab/notes/01.txt").read_text(encoding="utf-8") == NOTE and sorted(p.name for p in (d / "IdeaLab/notes").iterdir()) == ["01.txt", "02.txt", "03.txt", "04.txt", "05.txt"])
    rc, out, d, f = said_of(change(how_often=("", ["It comes up every month"])))
    check("notes: a quote for a field left empty is worth a look", rc == 0 and f"LOOK: {I}: there is a quote for how_often but how_often is empty. Write what it shows, or remove the quote" in out, out)
    rc, out, d, f = said_of(change(what_they_do_instead=("", [])))
    check("notes: a record missing what they do instead does not count", rc == 0 and "not answered, ask next time: what_they_do_instead" in out and "1 of the conversations do not count yet" in out and "0 of 5 done" in out, out)

    # ---- opinions
    opinion = dict(who="Sam, practice owner", notes_file="notes/02.txt", recent_behavior="Would use it", how_often="Weekly", what_it_cost="", what_they_do_instead="Thinks it is a good idea",
                   quotes=dict(recent_behavior=["I would totally use that"], how_often=["Probably weekly"], what_they_do_instead=["Sounds cool"]))
    five = [dict(copy.deepcopy(rec), who=f"Manager {n}", notes_file=f"notes/0{n}.txt") for n in range(1, 6)]
    rc, out, d, f = said_of(*five)
    check("notes: five records that rest on their notes pass the conversations test", rc == 0 and "NEXT: Run the next test, a demand test" in out, out)
    rc, out, d, f = said_of(five[0], opinion, *five[2:])
    check("opinion: a record that is only opinion does not count toward the five", rc == 0 and "LOOK: interview 2 (Sam, practice owner): everything recorded is opinion. It does not count toward the five" in out and "4 of 5 done" in out
          and "1 of the conversations do not count yet" in out and "NEXT: Run the next test, five problem conversations" in out, out)
    check("opinion: each opinion is named with the words that give it away", "LOOK: interview 2 (Sam, practice owner): recent_behavior is an opinion ('I would'), not something they did. Ask what happened the last time" in out
          and "how_often is an opinion ('Probably')" in out and "what_they_do_instead is an opinion ('Sounds')" in out, out)
    mixed = change(how_often=("Weekly, they think", ["Probably weekly"]))
    rc, out, d, f = said_of(mixed, *five[1:])
    check("opinion: one opinion in a record of things they did is flagged, and the record still counts", rc == 0 and f"LOOK: {I}: how_often is an opinion ('Probably')" in out and "everything recorded is opinion" not in out
          and "NEXT: Run the next test, a demand test" in out, out)
    rc, out, d, f = said_of(change(what_it_cost=("About sixty cleanings", ["I’d say we lose about sixty cleanings"])))
    check("opinion: a curly apostrophe does not hide one", rc == 0 and "what_it_cost is an opinion ('I'd')" in out, out)
    rc, out, d, f = said_of(change(how_often=("Every month", ["It comes up every month", "Probably weekly"])))
    check("opinion: a field with one quote of something they did is not an opinion", rc == 0 and "is an opinion" not in out, out)

    # ---- records typed by hand, and shapes that are wrong
    rc, out, d, f = said_of(*[dict(conv, who=f"Manager {n}") for n in range(5)])
    check("notes: records typed by hand with no notes still count as before", rc == 0 and "0 to fix, 0 to look at" in out and "NEXT: Run the next test, a demand test" in out, out)
    rc, out, d, f = said_of(dict(conv, recent_behavior="Said it was a cool idea"))
    check("notes: a hand record keeps the earlier line about opinions", rc == 0 and "the conversation with Office manager, three dentists records an opinion, not something they did" in out and "is an opinion ('" not in out, out)
    rc, out, d, f = said_of(dict(conv, quotes=dict(recent_behavior=["We printed the recall list"])))
    check("notes: quotes with no notes file cannot be checked, so they are refused", rc != 0 and "FIX:  interview 1 (Office manager, three dentists): has quotes but no notes_file. Save the notes as notes/01.txt and name the file here, or remove the quotes" in out, out)
    for name, r, want in (("a placeholder in a hand record", dict(conv, what_it_cost="[ask]"), "interview 1 (Office manager, three dentists): still has a blank or a placeholder"),
                          ("a dash in a record from notes", change(how_often=("Monthly – sometimes more", ["It comes up every month"])), f"{I}: has an em or en dash"),
                          ("quotes that are text", change(quotes="we printed the recall list"), f"FIX:  {I}: quotes must be a set of named fields, with the quotes for each of recent_behavior, how_often, what_it_cost, what_they_do_instead, not \"we printed"),
                          ("quotes that are a list", change(quotes=["we printed the recall list"]), f"{I}: quotes must be a set of named fields"),
                          ("a quote that is a number", change(how_often=("Every month", 7)), f"FIX:  {I}: the quotes for how_often must be text copied from the notes, not 7"),
                          ("a list of quotes holding a number", change(how_often=("Every month", ["It comes up every month", 7])), f"{I}: the quotes for how_often must be text copied from the notes"),
                          ("a quote that is a set of fields", change(how_often=("Every month", {"a": "It comes up"})), f"{I}: the quotes for how_often must be text copied from the notes"),
                          ("quotes under a name nobody keeps", change(quotes=dict(rec["quotes"], mood=["Sounds cool"])), f"FIX:  {I}: quotes has 'mood'. Use only recent_behavior, how_often, what_it_cost, what_they_do_instead"),
                          ("a field that is a number", change(how_often=(7, ["It comes up every month"])), f"FIX:  {I}: how_often must be text, not 7"),
                          ("a field that is a list", change(what_it_cost=(["sixty"], rec["quotes"]["what_it_cost"])), f"FIX:  {I}: what_it_cost must be text, not [\"sixty\"]"),
                          ("a conversation that is text", "Priya said yes", "FIX:  interview 1 must be a set of named fields, not \"Priya said yes\""),
                          ("a conversation that is a number", 7, "FIX:  interview 1 must be a set of named fields, not 7")):
        rc, out, d, f = said_of(r, cmds=("check", "sheet", "ready", "checkin"))
        check(f"bad data: {name} gets a plain line from every command", "Traceback" not in out and want in out and "thing(s) must change before the page is made" in out, out[:500])
    for ok in ("Lost about $2k a month in revenue to no-shows", "Paid $300 a month in income to a temp", "Their old tool was sold as risk-free"):
        rc, out, d, f = said_of(dict(conv, what_it_cost=ok))
        check(f"notes: what a customer did or paid is a fact and may name money ({ok[:20]})", rc == 0 and "0 to fix" in out, out)

    # ---- the conversations on the page
    shown = change(how_often=("", []), what_it_cost=("<i>Sixty</i> cleanings", ["<img src=x> was typed in the chat"]))
    rc, out, d, f = said_of(shown, opinion, dict(conv, who="Lee <script>"), dict(who="A friend", recent_behavior="", what_they_do_instead=""), cmds=("check", "sheet"))
    page = (d / "IdeaLab/Idea_Lab.html").read_text(encoding="utf-8") if (d / "IdeaLab/Idea_Lab.html").exists() else ""
    PAGES.append(page)
    talk = page.split("<h2>The conversations</h2>")[1].split("<h2>")[0] if "<h2>The conversations</h2>" in page else ""
    check("page: the conversations, with how many count", '<p class="sub">What people said they did, in their words. 2 of 5 count.</p>' in talk and talk.count('<div class="box talk">') == 4 and "<b>Priya, office manager, three dentists</b>" in talk, out)
    check("page: each quote is shown as a quote, word for word", "<q>WE PRINTED the recall list in  October</q>" in talk and "<q>The hygienists call when someone cancels</q>" in talk and talk.count("<q>") == 6)
    check("page: what was not answered is listed for records from notes only", "<p>Not answered, ask next time: how often it comes up.</p>" in talk and talk.count("Not answered, ask next time") == 2 and "ask next time: what it cost them.</p>" in talk)
    check("page: opinions are marked and records that do not count say so", talk.count('<span class="chip unknown">opinion</span>') == 3 and talk.count("Does not count yet") == 2)
    check("page: quotes and records are escaped", "&lt;img src=x&gt; was typed in the chat" in talk and "<img" not in page and "&lt;i&gt;Sixty&lt;/i&gt; cleanings" in talk and "<i>Sixty" not in page and "Lee &lt;script&gt;" in talk and "<script" not in page)
    rc, page, out = page_of(base())
    check("page: no conversations section before there is one", rc == 0 and "The conversations" not in page)
    rc, out, d, f = said_of(*five, cmds=("check", "sheet", "checkin"))
    k = lab(f)
    check("notes: check, sheet and check-in leave every quote as it was written", k["tests"]["interviews"] == five and k["history"][-1]["interviews"] == 5 and k["history"][-1]["tests_passed"] == 2, out)
    d, f = noted(*five, decision=dict(call="stop", reason="Nobody would hand over the list"))
    rc, out, err = run(d, "park", f, "Recall Rescue", "--reason", "Stopped after five conversations")
    rc2, out2, err2 = run(d, "unpark", f, "Recall Rescue")
    rc3, out3, err3 = run(d, "check", f)
    check("notes: a stopped idea parked and brought back keeps its conversations and their quotes", rc == 0 and rc2 == 0 and lab(f)["tests"]["interviews"] == five and "Traceback" not in err + err2 + err3, out + err + out2 + err2 + out3)
    src = KIT.read_text()
    check("notes: the script only ever reads a notes file", src.count("NOTES.fullmatch") == 2 and "read_bytes().decode" in src.split("def study")[1].split("def good_interview")[0] and "write" not in src.split("def study")[1].split("def good_interview")[0])

    # ---- nothing of the old name, nothing promised
    skill = (SK / "SKILL.md").read_text()
    text = skill + "".join((SK / "references" / n).read_text() for n in ("idea-method.md", "tests-and-brief.md")) + KIT.read_text() + json.dumps(SPEC)
    check("no Brian Tracy name or the old product names anywhere in the tool", not re.search(r"brian|tracy|launch ?lab|launchpad", text, re.I))
    check("no promise of an exit or of income, and no 'killer' ideas", not re.search(r"\$ ?100|killer|massive (?:exit|success)|nine-figure", text, re.I))
    check("what the member reads has no dashes", "—" not in skill + (SK / "references/idea-method.md").read_text() + (SK / "references/tests-and-brief.md").read_text() and "–" not in skill)
    check("skill: the three rules are in the session", "Fit first." in skill and "Say how well each thing is known." in skill and "Test before building, and promise nothing." in skill)
    check("skill: never invents evidence, never chooses for the member", "never invent an interview" in skill and "Choose for the member" in skill and "Call a compliment demand" in skill)
    check("skill: works with no Business File and writes only the session log", "may have no file" in skill and "writes only a §8 Session Log row" in skill)
    method = (SK / "references/idea-method.md").read_text()
    check("method: the eleven patterns are questions, said to be rules of thumb", len(re.findall(r"^\d+\. \*\*", method, re.M)) == 11 and "rules of thumb, not laws" in method and "can have all eleven and fail" in method)
    tests_md = (SK / "references/tests-and-brief.md").read_text()
    check("tests guide: continue, revise and stop each have a rule, and stopping is called a win", all(f"**{x}**" in tests_md for x in ("Continue", "Revise", "Stop")) and "A stop after two weeks of cheap tests is a win" in tests_md)
    check("tests guide: hands off to the sessions that exist", all((ROOT / "skills" / s / "SKILL.md").exists() for s in ("buildroom-build-it", "buildroom-ideal-client-avatar", "buildroom-signature-offer", "buildroom-lead-capture"))
          and '"Build me an app"' in tests_md)
    tree = ast.parse(KIT.read_text())
    used = {n.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import) for n in node.names} | {node.module.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    check("idea_lab.py: standard library only, and it never goes online", used <= {"argparse", "html", "json", "re", "sys", "datetime", "pathlib"} and "urllib" not in KIT.read_text() and "socket" not in KIT.read_text())

    # ---- wired into Build Room OS
    guide = (ROOT / "connector/guide.html").read_text()
    check("guide: Idea Lab is a tool with the words that start it, and the count is forty-seven", '"idea-lab","Idea Lab","Find me a business idea"' in guide and '<span id="n1">47</span>' in guide and '"Is my idea worth building?"' in guide)
    check("guide: the card does not promise results", "it does not predict sales" in guide)
    check("skill: carries the Business File contract", (SK / "references/business-file-protocol.md").is_file() and (SK / "references/business-file-template.md").is_file())
    road = (ROOT / "skills/buildroom-os/references/roadmap.md").read_text()
    check("roadmap and docs list it", "`buildroom-idea-lab`" in road and 'Idea Lab (anytime) → "Find me a business idea"' in road
          and all("buildroom-idea-lab" in (ROOT / p).read_text() for p in ("README.md", "rollout/MEMBER-README.md", "rollout/universal/CLAUDE.md")))
    sys.path.insert(0, str(ROOT / "connector"))
    import server
    skills = [{"skill": d.name, "description": re.sub(r"\s+", " ", re.search(r"description:\s*\|?\s*\n?\s*(.+?)\n---", (d / "SKILL.md").read_text(), re.S).group(1))} for d in sorted((ROOT / "skills").iterdir()) if (d / "SKILL.md").exists()]
    for need in ("I need a business idea", "what business should I start", "is my idea worth building", "I do not have a business yet", "help me find a startup idea"):
        got = [s["skill"] for s in server.find_sessions(need, skills, server.alike_groups(), server.need_rules())]
        check(f"finder: {need!r} leads to Idea Lab", got[:1] == ["buildroom-idea-lab"], got[:3])
    got = [s["skill"] for s in server.find_sessions("I need to get more customers", skills, server.alike_groups(), server.need_rules())]
    check("finder: other needs still land where they did", got[:1] == ["buildroom-leadgen"], got[:3])

    print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
