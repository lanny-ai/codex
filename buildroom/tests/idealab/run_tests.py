#!/usr/bin/env python3
"""Idea Lab: ideas that fit the founder, every claim marked for how well it is known, tests in order, and no promise.
Nothing here goes online.

Usage:  python3 buildroom/tests/idealab/run_tests.py
"""
import ast, copy, json, os, re, subprocess, sys, tempfile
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
         "basis": basis or {c: "hypothesis" for c in CLAIMS}, "sources": sources or {}, "scores": dict(zip(IDS, scores))}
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
