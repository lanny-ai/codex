#!/usr/bin/env python3
"""Autopilot: the run keeper (plan, decisions, order, review gate, report), the Foundation Reveal and the Your Build page.

Usage:  python3 buildroom/tests/autopilot/run_tests.py
"""
import copy, importlib.util, json, re, subprocess, sys, tempfile
from html import escape as html_escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SK = ROOT / "skills/buildroom-autopilot"
AP, RV, HV = SK / "scripts/autopilot.py", SK / "scripts/reveal.py", SK / "scripts/handover.py"
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  — {detail}" if detail and not ok else ""))


def run(script, *args):
    p = subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def mod(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


c = lambda v: {"v": v, "basis": "confirmed"}  # noqa: E731
f = lambda v, s: {"v": v, "basis": "files", "source": s}  # noqa: E731
d = lambda v, s=None: {"v": v, "basis": "drafted", **({"source": s} if s else {})}  # noqa: E731
GOOD = {"business": "Harbor <Coaching>", "date": "November 19, 2026",
        "avatar": {"name": d("Dana the Clinic Owner"), "profile": f("Owns one clinic and still treats patients.", "Clients/intake.md"),
                   "language": [f("Every month starts at zero.", "Call transcript, 2026-09-14"), f("I'm tired of <guessing>.", "Google review")],
                   "pain_surface": c("New patients swing month to month."), "objections_spoken": [c("No time."), d("Tried an agency.", "my wording; you skipped this question")]},
        "offer": {"name": c("The Full Schedule Program"), "promise": c("A steady flow of the right new patients."), "phases": [c("Weeks 1 to 3"), d("Weeks 4 to 8")],
                  "investment": c("$4,500"), "guarantee": f("Work with me until it moves.", "Offers/2026.md")},
        "positioning": {"differentiator": c("I filled my own clinic first."), "tagline": d("Fill the schedule."), "for_you": [c("You own one clinic")]}}
D = "autopilot/drafts/"


def legacy_run(folder, readiness="80", no_web=True):
    """A run.json as the run keeper wrote it before 2026-12-15: the foundation and the rest in one plan, and no "scope"."""
    am = mod(AP, "autopilot_legacy")
    steps = [{"slug": t[0], "stage": t[3], "status": "pending"} for t in am.TOOLS if t[3] in ("foundation", "auto")]
    # Before 2026-12-15 the offer was drafted before the positioning. An old run keeps the order it was planned in.
    i, j = [n for n, st in enumerate(steps) if st["slug"] in ("positioning-messaging", "signature-offer")]
    if steps[i]["slug"] == "positioning-messaging":
        steps[i], steps[j] = steps[j], steps[i]
    if no_web:
        steps[0].update(status="skipped", note="no web access in this session")
    Path(folder).mkdir(parents=True, exist_ok=True)
    (Path(folder) / "run.json").write_text(json.dumps({"started": "2026-12-01", "readiness": readiness, "thin_ok": None, "approved": None, "decisions": [], "steps": steps}))


def main():
    tmp = Path(tempfile.mkdtemp())
    am, rm = mod(AP, "autopilot"), mod(RV, "reveal")

    # ---- every tool is classified ------------------------------------------------------------
    sc0 = am.SCOPE
    on_disk = {p.name[len("buildroom-"):] for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").exists()}
    listed = [t[0] for t in am.TOOLS]
    check("plan: every Build Room tool is classified, once, and nothing else", set(listed) == on_disk and len(listed) == len(set(listed)),
          f"missing {sorted(on_disk - set(listed))}, extra {sorted(set(listed) - on_disk)}")
    check("plan: every tool left out says why", all(t[4] for t in am.TOOLS if t[3] == "needs_you"))
    modes = {t[0]: t[3] for t in am.TOOLS}
    check("plan: nothing that spends, publishes media or needs real data runs on its own",
          all(modes[s] == "needs_you" for s in ("ad-studio", "video-director", "website-design-studio", "proof-engine", "funnel-scorecard", "ops-dashboard", "compass", "hiring-kit")))
    check("plan: the sessions that came back half blank in the trials are the member's to start",
          all(modes[s] == "needs_you" for s in ("offer-deep-dive", "linkedin", "search-answer-engine")))
    check("plan: the foundation is the avatar, the positioning and the offer, in that order",
          [t[0] for t in am.TOOLS if t[3] == "foundation"][1:] == ["ideal-client-avatar", "positioning-messaging", "signature-offer"] == list(am.MUST))
    check("plan: the section numbers did not move with the order: §2 avatar, §3 offer, §4 positioning",
          am.FOUNDATION_SECTIONS == ((2, "Ideal Client Avatar"), (3, "Signature Offer"), (4, "Positioning & Messaging")))
    check("plan: positioning is drafted from the avatar and what is known about the offer, and the offer then agrees with it",
          "what is already known about the offer" in sc0["positioning-messaging"] and "§1" in sc0["positioning-messaging"] and "Do not send the member to build the offer first" in sc0["positioning-messaging"]
          and "from the avatar and the offer." not in sc0["positioning-messaging"] and "the offer agrees with it" in sc0["signature-offer"])
    check("plan: every message names the foundation in the new order", "the ideal client, the positioning and the offer" in AP.read_text() and "the offer and the positioning" not in AP.read_text())
    check("plan: every session a run drafts has a stated scope", all(t[0] in am.SCOPE and len(am.SCOPE[t[0]]) > 40 for t in am.TOOLS if t[3] in ("foundation", "auto"))
          and set(am.SCOPE) == {t[0] for t in am.TOOLS if t[3] in ("foundation", "auto")})
    sc = am.SCOPE
    check("plan: the scopes rule out what the sessions' own prompts ask for",
          "no invented complaints" in sc["ideal-client-avatar"] and "testimonial fragments" in sc["ideal-client-avatar"] and "dollar values per deliverable" in sc["signature-offer"]
          and "composite" in sc["offer-page-copy"] and "do not write a second one" in sc["decision-machine"] and "One module only" in sc["leadgen"] and "do not write as if it exists" in sc["lead-capture"])
    guide = (ROOT / "connector/guide.html").read_text()
    names = dict(re.findall(r'^ \["[a-z]+","([a-z-]+)","([^"]+)"', guide, re.M))
    check("plan: tool names match the public guide", all(names.get(t[0]) == t[1] for t in am.TOOLS), [t[0] for t in am.TOOLS if names.get(t[0]) != t[1]])

    # ---- preflight -------------------------------------------------------------------------------
    tpl = (ROOT / "templates/BUILDROOM_BUSINESS_FILE.md").read_text()
    bf = tmp / "BUILDROOM_BUSINESS_FILE.md"
    bf.write_text(tpl)
    code, out = run(AP, "preflight", bf)
    check("preflight: a blank file is not ready and is sent to Deep Discovery", code == 2 and "Not ready" in out and "Research my business first" in out and "What I do" in out)
    filled = tpl.replace("- **What I do:**", "- **What I do:** Coaching for clinic owners").replace(
        "- **Who I serve (niche + segment):**", "- **Who I serve (niche + segment):** Owners of one clinic").replace(
        "- **Core result I deliver:**", "- **Core result I deliver:** A full schedule")
    bf.write_text(filled)
    code, out = run(AP, "preflight", bf)
    check("preflight: a filled snapshot lets a run be planned, without calling it ready", code == 0 and "a run can be planned" in out and "Ready to start" not in out)
    check("preflight: says it does not measure how much is known, and points at the readiness number", "does not say how much is known" in out and "--readiness" in out)
    check("preflight: no file at all is refused", run(AP, "preflight", tmp / "nope.md")[0] == 2)
    check("preflight: forgetting the file gives a usage error, not a crash", "required" in run(AP, "preflight")[1])

    # ---- planning: readiness is part of the plan --------------------------------------------------
    Dr = tmp / "autopilot"
    FO = "--foundation-only"
    code, out = run(AP, "plan", "--dir", tmp / "r0", FO)
    check("plan: readiness must be given", code != 0 and "--readiness" in out and not (tmp / "r0/run.json").exists(), out)
    code, out = run(AP, "plan", "--dir", tmp / "r1", FO, "--readiness", "31")
    check("plan: a thin file is refused, with the three choices to offer", code == 5 and "Readiness is 31 out of 100" in out and "mostly blanks and guesses" in out
          and "answer the questions" in out and "--thin-ok" in out and not (tmp / "r1/run.json").exists(), out)
    code, out = run(AP, "plan", "--dir", tmp / "r2", FO, "--readiness", "none")
    check("plan: no discovery at all is refused the same way, and research is offered as the run's first step, not as somewhere to send the member",
          code == 5 and "no discovery ledger" in out and "research first, as the foundation run's first step" in out and "Research my business first" in out and "Interview me about my business" in out, out)
    code, out = run(AP, "plan", "--dir", tmp / "r3", FO, "--readiness", "31", "--thin-ok", "I know, go ahead anyway")
    check("plan: the member's own choice to go ahead is recorded and shown", code == 0 and "31 out of 100 (the member chose to go ahead: “I know, go ahead anyway”)" in out)
    check("plan: a made-up readiness is refused", run(AP, "plan", "--dir", tmp / "r4", FO, "--readiness", "lots")[0] != 0 and run(AP, "plan", "--dir", tmp / "r4", FO, "--readiness", "140")[0] != 0)
    # the foundation comes first: nothing after it is planned until it is approved
    code, out = run(AP, "plan", "--dir", Dr, "--readiness", "81")
    check("gate: a full run with no approved foundation is refused, with why and the offer to build the foundation", code == 6 and out.startswith("FOUNDATION FIRST") and "Build my foundation" in out
          and "only as good as the Business File" in out and "--foundation-only" in out and not (Dr / "run.json").exists(), out)
    code, out = run(AP, "plan", "--dir", Dr, "--rest", "--readiness", "20", "--thin-ok", "Yes, go ahead anyway")
    check("gate: the thin-file choice does not open it, and neither does asking for the rest by name", code == 6 and not (Dr / "run.json").exists(), out)
    code, out = run(AP, "gate", "--dir", Dr, "--business-file", bf)
    check("gate: asked directly, it names the sections that are not built", code == 6 and all(x in out for x in ("§2 Ideal Client Avatar", "§3 Signature Offer", "§4 Positioning & Messaging")), out)
    check("preflight: says the foundation comes first when it is not built", "“Build my foundation” comes first" in run(AP, "preflight", bf)[1])
    code, out = run(AP, "plan", "--dir", Dr, FO, "--readiness", "81")
    j0 = json.loads((Dr / "run.json").read_text())
    check("plan: a foundation run lists the foundation only, review not yet, and says it stops after the review", code == 0 and "Ideal Client Avatar" in out and "Offer Page Copy" not in out
          and "Review: not yet" in out and "81 out of 100" in out and "It stops after the review" in out
          and j0["scope"] == "foundation" and [x["slug"] for x in j0["steps"]] == [t[0] for t in am.TOOLS if t[3] == "foundation"], out)
    check("plan: a second plan over an unfinished run is refused", run(AP, "plan", "--dir", Dr, FO, "--readiness", "81")[0] != 0)
    code, out = run(AP, "plan", "--dir", Dr, "--rest")
    check("gate: the rest cannot be added while the foundation is still being drafted", code == 6 and "has not been approved yet" in out
          and len(json.loads((Dr / "run.json").read_text())["steps"]) == len(j0["steps"]), out)
    check("plan: the three core sessions cannot be skipped", run(AP, "plan", "--dir", tmp / "x", FO, "--readiness", "81", "--skip", "signature-offer")[0] != 0)
    check("plan: a tool outside the run cannot be 'skipped'", run(AP, "plan", "--dir", tmp / "x", FO, "--readiness", "81", "--skip", "linkedin")[0] != 0
          and run(AP, "plan", "--dir", tmp / "x", FO, "--readiness", "81", "--skip", "leadgen")[0] != 0 and not (tmp / "x/run.json").exists())
    code, out = run(AP, "plan", "--dir", tmp / "y", FO, "--readiness", "81", "--no-web")
    check("plan: no web access drops the research step", code == 0 and "[skipped] Audience Insight  (no web access" in out)

    # ---- decisions: the member's rules travel with the run ---------------------------------------
    dec = lambda k, v: run(AP, "decide", "--dir", Dr, "--key", k, "--value", v)  # noqa: E731
    check("decide: records an answer", dec("price", "$4,500")[0] == 0 and dec("never_claim", "any medical outcome")[0] == 0 and dec("guarantee", "none")[0] == 0)
    check("decide: an unknown key and an empty answer are refused", dec("mood", "fine")[0] != 0 and dec("price", " ")[0] != 0)
    dec("never_claim", "any medical outcome, and doubling anything")
    code, out = run(AP, "next", "--dir", Dr)
    check("next: starts with the research step, with its scope and where to save", "Audience Insight" in out and "SCOPE  Public research only" in out and "SAVE  every document under autopilot/drafts/" in out)
    check("next: what the member refuses to claim and their guarantee are printed for every session, and the other answers as known facts",
          "RULE  Never claim or promise: any medical outcome, and doubling anything" in out and "RULE  Guarantee, exact wording, or none: none" in out
          and out.count("Never claim") == 1 and "RULE  Price" not in out and "KNOWN  Price today: $4,500" in out)

    # ---- the run: order, where drafts go, and the review gate -----------------------------------
    nxt = lambda: run(AP, "next", "--dir", Dr)  # noqa: E731
    done = lambda slug, *a: run(AP, "done", "--dir", Dr, slug, *a)  # noqa: E731
    check("done: out of order is refused", done("signature-offer", "--status", "drafted", "--outputs", D + "x.md")[0] != 0)
    check("done: drafted needs its outputs", done("audience-insight", "--status", "drafted")[0] != 0)
    check("done: blocked needs a reason", done("audience-insight", "--status", "blocked")[0] != 0)
    check("done: a blocked research step is allowed", done("audience-insight", "--status", "blocked", "--note", "no public reviews found")[0] == 0)
    check("approve: nothing to approve before the foundation is drafted", run(AP, "approve", "--dir", Dr, "--words", "go")[0] != 0)
    check("done: a core session cannot be skipped mid-run", done("ideal-client-avatar", "--status", "skipped", "--note", "x")[0] != 0)
    code, out = done("ideal-client-avatar", "--status", "drafted", "--outputs", "ICA_Document.md")
    check("done: a draft saved outside autopilot/drafts is refused", code != 0 and "never mistaken for the member's own files" in out)
    check("done: nor a path that climbs out of the folder", done("ideal-client-avatar", "--status", "drafted", "--outputs", D + "../../x.md")[0] != 0)
    check("done: partial must say what was and was not drafted", done("ideal-client-avatar", "--status", "partial", "--outputs", D + "01.md")[0] != 0)
    check("done: a partly drafted core session is recorded as partial", done("ideal-client-avatar", "--status", "partial", "--outputs", D + "01_ICA.md", "--gaps", "A booking link",
          "--note", "Profile and pains drafted; triggers and objections unknown")[0] == 0)
    code, out = nxt()
    check("next: after the avatar comes the positioning, not the offer", code == 0 and out.startswith("NEXT  Positioning & Messaging") and "what is already known about the offer" in out, out)
    code, out = done("signature-offer", "--status", "drafted", "--outputs", D + "x.md")
    check("done: the offer cannot be recorded ahead of the positioning", code != 0 and "The step to finish now is positioning-messaging" in out, out)
    for i, s in enumerate(("positioning-messaging", "signature-offer"), 2):
        if i == 3:
            check("next: the offer comes third, and is told to agree with the positioning", nxt()[1].startswith("NEXT  Signature Offer") and "the offer agrees with it" in nxt()[1])
        check(f"done: {s} recorded", done(s, "--status", "drafted", "--outputs", f"{D}0{i}_{s}.md", "--gaps", "A booking link", "a typical client result")[0] == 0)
    code, out = nxt()
    check("next: stops for the review before anything else runs", code == 3 and out.startswith("REVIEW") and "Nothing else runs until then" in out)
    check("done: a run step cannot be recorded before the review", done("offer-page-copy", "--status", "drafted", "--outputs", D + "x.md")[0] != 0)
    check("approve: needs the member's own words", run(AP, "approve", "--dir", Dr)[0] != 0 and run(AP, "approve", "--dir", Dr, "--words", " ")[0] != 0)
    code, out = run(AP, "approve", "--dir", Dr, "--words", "Looks right, go")
    check("approve: records the go-ahead", code == 0 and json.loads((Dr / "run.json").read_text())["approved"]["words"] == "Looks right, go")
    check("approve: a foundation run stops at the go-ahead and says what starts the rest", "this run stops here" in out and "Write §2, §3 and §4" in out and "Run autopilot" in out and "ASK ONCE" not in out, out)
    code, out = nxt()
    check("next: after the go-ahead a foundation run is finished, and nothing else is handed out", code == 0 and out.startswith("DONE  The foundation run is finished")
          and "Run autopilot" in out and "NEXT" not in out, out)
    check("done: a step of the rest cannot be recorded in a foundation run, approved or not", done("offer-page-copy", "--status", "drafted", "--outputs", D + "x.md")[0] != 0)
    code, out = run(AP, "report", "--dir", Dr)
    check("report: a foundation run says it stopped after the review and what starts the rest", "This was a foundation run. It stops after your review." in out and "Say “Run autopilot”" in out, out[:500])
    code, out = run(AP, "gate", "--dir", Dr)
    check("gate: an approved foundation run opens it", code == 0 and out.startswith("READY") and "--rest" in out, out)
    code, out = run(AP, "plan", "--dir", Dr, "--rest")
    j1 = json.loads((Dr / "run.json").read_text())
    check("rest: it is added to the same run, on the approved foundation, with the member's answers kept", code == 0 and j1["scope"] == "full" and j1["approved"]["words"] == "Looks right, go"
          and [x["slug"] for x in j1["steps"]] == [t[0] for t in am.TOOLS if t[3] in ("foundation", "auto")] and len(j1["decisions"]) == 3
          and out.index("Ideal Client Avatar") < out.index("Offer Page Copy") and "ASK ONCE" in out and not list(tmp.glob("**/run.json.part")), out)
    check("rest: it cannot be added twice", run(AP, "plan", "--dir", Dr, "--rest")[0] != 0 and len(json.loads((Dr / "run.json").read_text())["steps"]) == len(j1["steps"]))
    code, out = nxt()
    check("next: the run starts after the review, with the offer page, its scope and the standing rules", code == 0 and "Offer Page Copy" in out and "composite" in out and "RULE  Never claim" in out)
    done("offer-page-copy", "--status", "drafted", "--outputs", D + "04_Offer_Page.md", "--gaps", "A booking link.", "Two testimonials you may use")
    done("funnel-map", "--status", "blocked", "--note", "No tools known, so the sequence has nowhere to live")
    code, out = run(AP, "status", "--dir", Dr)
    check("status: resumable, shows what is done and what is pending", "[drafted] Offer Page Copy" in out and "[partial] Ideal Client Avatar" in out and "[pending] Lead Capture" in out and "approved" in out)
    code, out = run(AP, "report", "--dir", Dr)
    check("report: opens with what to do first, built from the gaps that repeat", out.index("## What to do first") < out.index("## Drafted for you")
          and "1. A booking link (needed by Ideal Client Avatar, Positioning & Messaging, Signature Offer, Offer Page Copy)" in out, out[:900])
    check("report: the same gap worded twice is counted once", out.count("A booking link (needed by") == 1)
    check("report: says how ready the file was and what the member said at the start and at the review", "Readiness when it started: 81 out of 100." in out
          and "## What you told me" in out and "**Never claim or promise:** any medical outcome, and doubling anything" in out and "“Looks right, go”" in out)
    check("report: partly drafted work is set apart from drafted work", "## Partly drafted" in out and "What was and was not drafted: Profile and pains drafted" in out
          and out.index("## Drafted for you") < out.index("## Partly drafted"))
    check("report: drafted work with where it is saved and what it still needs", "### Offer Page Copy" in out and "Saved as: autopilot/drafts/04_Offer_Page.md" in out and "Still needs you: Two testimonials you may use" in out)
    check("report: what could not be drafted, with the sentence to run it", "**Funnel Map:** No tools known" in out and "“Help me map my funnel”" in out)
    check("report: unfinished steps are named, with how to carry on", "## Not reached yet" in out and "Lead Capture" in out and "Run autopilot" in out)
    check("report: every tool that needs the member is listed with its reason and start phrase, and says to pick what fits",
          all(f"**{t[1]}:** {t[4]}. Say “{t[2]}”." in out for t in am.TOOLS if t[3] == "needs_you") and "Not all of them will fit your business" in out)
    check("report: says nothing was published, sent or paid for, and promises nothing", "Nothing was published, sent or paid for." in out
          and not re.search(r"will (get|bring|double)|more clients|guaranteed", out, re.I))
    # a core session that could not be drafted stops the run
    D2 = tmp / "ap2"
    run(AP, "plan", "--dir", D2, FO, "--readiness", "75", "--no-web")
    run(AP, "done", "--dir", D2, "ideal-client-avatar", "--status", "drafted", "--outputs", D + "a.md")
    run(AP, "done", "--dir", D2, "positioning-messaging", "--status", "drafted", "--outputs", D + "p.md")
    run(AP, "done", "--dir", D2, "signature-offer", "--status", "blocked", "--note", "no confirmed core result to restate")
    code, out = run(AP, "next", "--dir", D2)
    check("next: a blocked core session stops the run and says to ask the member", code == 4 and "Signature Offer" in out and "Do not go on without it" in out)
    check("approve: cannot approve a foundation with a hole in it", run(AP, "approve", "--dir", D2, "--words", "go")[0] != 0)
    check("report: with no gaps at all, the first steps are still given", "1. Read the drafts" in run(AP, "report", "--dir", D2)[1])
    check("next: with no run, says how to start one", "Start one with" in run(AP, "next", "--dir", tmp / "none")[1])
    (tmp / "bad").mkdir()
    (tmp / "bad/run.json").write_text("{nope")
    check("a damaged run file is never silently replaced", "Do not start over" in run(AP, "status", "--dir", tmp / "bad")[1])
    src = AP.read_text()
    check("run keeper: standard library only, no network", not any(x in src for x in ("requests", "urllib", "socket", "http.client", "subprocess")))

    # ---- the Foundation Reveal ------------------------------------------------------------------
    fj = tmp / "foundation.json"

    def write(obj):
        fj.write_text(json.dumps(obj))

    write(GOOD)
    code, out = run(RV, "check", fj)
    check("reveal: a clean foundation passes and counts its lines", code == 0 and "8 confirmed, 4 from files, 4 drafted, 0 approved drafts" in out and "0 to fix" in out, out)
    page = tmp / "Foundation_Reveal.html"
    code, out = run(RV, "build", fj, page)
    html = page.read_text()
    check("reveal: builds one self-contained page", code == 0 and html.startswith("<!doctype html>") and not re.search(r'(src|href)="https?:', html) and "@import" not in html and not re.search(r"url\((?!#)", html))
    check("reveal: shows four counts, including what was left blank", all(x in html for x in ('<b>8</b><span><i class="cell confirmed"></i>lines confirmed by you', '<b>4</b><span><i class="cell files"></i>lines from your own files',
          '<b>4</b><span><i class="cell drafted"></i>lines drafted for you to check', '</b><span><i class="cell "></i>things left blank instead of guessed')))
    marks = html.split('<div class="base">')[1].split('<div class="figs"')[0]
    check("reveal: the picture has one mark for every line, in the color of where it came from, and a hollow one for every blank", [marks.count(f'"cell {b}"') for b in ("confirmed", "files", "drafted", "reviewed", "open")]
          == [8, 4, 4, 0, int(re.search(r'<b>(\d+)</b><span><i class="cell "></i>things left blank', html)[1])] and marks.index("Your offer") < marks.index("Where you stand") < marks.index("Your ideal client"))
    check("reveal: where a line came from is printed beside it, not hidden behind a hover", '<span class="src">Clients/intake.md</span>' in html
          and '<span class="src">my wording; you skipped this question</span>' in html and 'title="' not in html)
    check("reveal: every line carries its tag", html.count('class="b drafted"') >= 4 and html.count('class="b files"') >= 4)
    check("reveal: client quotes show where they were found, once", html.count("Call transcript, 2026-09-14") == 1 and "<blockquote>" in html)
    check("reveal: everything is escaped", "Harbor &lt;Coaching&gt;" in html and "&lt;guessing&gt;" in html and "<guessing>" not in html and "<Coaching>" not in html)
    check("reveal: the page shows the ideal client, then the positioning, then the offer", html.index('id="avatar"') < html.index('id="positioning"') < html.index('id="offer"')
          and html.index("<h2>Your ideal client") < html.index("<h2>Where you stand") < html.index("<h2>Your offer")
          and html.index('<fieldset data-part="Your ideal client">') < html.index('<fieldset data-part="Where you stand">') < html.index('<fieldset data-part="Your offer">')
          and "who you serve, where you stand, what you sell" in html and [p[0] for p in rm.PARTS] == ["avatar", "positioning", "offer"])
    tx = run(RV, "text", fj)[1]
    check("reveal: the chat version runs in the same order", tx.index("## Your ideal client") < tx.index("## Where you stand") < tx.index("## Your offer"), tx[:300])
    check("reveal: the three parts, the review form and an explicit go-ahead are there", all(x in html for x in ('id="avatar"', 'id="offer"', 'id="positioning"', "Copy my review",
          'value="Looks right"', 'value="Change this"', 'id="go"', "Go ahead: ")))
    check("reveal: says nothing goes further without the member, and promises no results", "Nothing goes further until you say so." in html and "It does not promise results." in html)
    check("reveal: blanks are listed as still open, not filled", "Still open" in html and "Your offer: The 60-second pitch" in html and "left blank instead of guessed" in html)
    check("reveal: labels fit a person as well as a business", "What they want first" in html or "What they want first" in RV.read_text())
    check("reveal: prints cleanly and works on a phone", "@media print" in html and "@media screen and (max-width:700px)" in html)
    check("reveal: no long dashes on the page", "—" not in html and "–" not in html)
    code, out = run(RV, "text", fj)
    check("reveal: the chat version carries the same tags, the sources and the same review ask", code == 0 and "[draft] (my wording; you skipped this question)" in out
          and "[files] (Clients/intake.md)" in out and "“Every month starts at zero.” [files] (Call transcript, 2026-09-14)" in out and "whether to go ahead" in out)
    # after the review: approved drafts are their own thing
    g = copy.deepcopy(GOOD)
    g["avatar"]["name"]["basis"] = "reviewed"
    g["positioning"]["tagline"]["basis"] = "reviewed"
    write(g)
    code, out = run(RV, "check", fj)
    run(RV, "build", fj, page)
    h2 = page.read_text()
    check("reveal: an approved draft is tagged as an approved draft, never as confirmed", code == 0 and "2 approved drafts" in out and 'class="b reviewed"' in h2
          and "Drafted, approved by you" in h2 and '<b>8</b><span><i class="cell confirmed"></i>lines confirmed by you' in h2 and '<b>4</b><span><i class="cell drafted"></i><i class="cell reviewed"></i>lines drafted for you, 2 of them approved by you' in h2)
    g = copy.deepcopy(GOOD)
    g["positioning"] = {"alternative": c("Hire a general agency.")}
    write(g)
    check("reveal: positioning may lead with the alternative when no honest differentiator exists", run(RV, "build", fj, page)[0] == 0 and "What they would do without you" in page.read_text())

    def bad(mut, needle, name, extra=()):
        g = copy.deepcopy(GOOD)
        mut(g)
        write(g)
        code, out = run(RV, "check", fj, *extra)
        check(f"reveal: {name}", code == 1 and needle in out, out)
        check(f"reveal: and refuses to build it ({name})", run(RV, "build", fj, tmp / "no.html", *extra)[0] == 1 and not (tmp / "no.html").exists())

    bad(lambda g: g["avatar"]["language"].append(d("I just want more clients")), "a drafted line is not a client's words", "a drafted line can never sit among client quotes")
    bad(lambda g: g["avatar"]["language"].append(f("Marcus doubled my revenue", "a client")), "needs where it was found", "a quote that says only who, not where, is refused")
    bad(lambda g: g["avatar"]["language"].append(c("We love it")), "needs where it was found", "a quote with no source is refused")
    bad(lambda g: g["offer"].update(investment=d("$5,000")), "is a fact", "a price is never drafted")
    bad(lambda g: g["offer"].update(guarantee=d("Double your money back")), "is a fact", "a guarantee is never drafted")
    bad(lambda g: g["offer"].update(urgency=d("Only 3 spots left")), "is a fact", "a deadline or scarcity line is never drafted")
    bad(lambda g: g["offer"].update(promise=d("Double your enrollment in 8 weeks or your money back.")), "reads as a guarantee or a promise of an outcome", "a drafted promise with guarantee language is refused")
    bad(lambda g: g["offer"].update(promise=d("A full schedule in 90 days.")), "No numbers and no timeframe", "a drafted promise may not add a number or a timeframe")
    bad(lambda g: g["positioning"].update(value_prop=d("Save $12,000 a year on overhead.")), "a figure nobody confirmed ($12,000)", "a drafted line may not carry a new figure")
    bad(lambda g: g["positioning"].update(villain=d("Agencies waste 40% of your budget.")), "a figure nobody confirmed (40%)", "nor a new percentage")
    bad(lambda g: g["avatar"].update(profile={"v": "x", "basis": "files"}), "needs the source", "a line from files must name its source")
    bad(lambda g: g["avatar"].update(profile="plain string"), "where it came from", "an untagged line is refused")
    bad(lambda g: g["avatar"].update(profile={"v": "x", "basis": "certain"}), "confirmed, files or drafted", "an unknown tag is refused")
    bad(lambda g: g["offer"].pop("promise"), "needed before the page is worth showing", "no promise, no page")
    bad(lambda g: g.update(positioning={"tagline": d("Fill it.")}), "positioning: needs at least one of", "positioning needs something real to stand on")
    bad(lambda g: g["offer"].update(bonus=c("x")), "not a field this page knows", "an unknown field is refused")
    bad(lambda g: g.pop("positioning"), "positioning: missing", "a missing part is refused")
    rbf = tmp / "BF_retired.md"
    rbf.write_text(tpl.replace("- **Retired lines** (never used again in any output, by any session — e.g. a credibility story, a claim, an old offer; each one in quotation marks, separated by semicolons):",
                               "- **Retired lines** (never used again in any output, by any session — e.g. a credibility story, a claim, an old offer; each one in quotation marks, separated by semicolons): \"Featured in Ceramics Monthly\""))
    bad(lambda g: g["positioning"].update(advantage=f("Featured in Ceramics Monthly. Eight years running a studio.", "Notes/bio old.md")), "carries a retired line", "a retired line is refused when the Business File is given", ("--business-file", rbf))
    g = copy.deepcopy(GOOD)
    g["positioning"]["value_prop"] = d("Two patient sources you own for $4,500.")
    write(g)
    check("reveal: a drafted line may repeat a figure the member has confirmed", run(RV, "check", fj)[0] == 0)
    g = copy.deepcopy(GOOD)
    g["offer"]["guarantee"] = c("None")
    write(g)
    check("reveal: a decision of 'none' is shown as itself", run(RV, "build", fj, page)[0] == 0 and "<p>None</p>" in page.read_text())
    write(GOOD)

    # ---- round 2 of the trial runs ---------------------------------------------------------------
    rv = lambda v: {"v": v, "basis": "reviewed"}  # noqa: E731
    bad(lambda g: g["offer"].update(urgency=rv("We double enrollment for every studio.")), "reads as a guarantee", "an approved draft is still checked for promises")
    bad(lambda g: g["positioning"].update(value_prop=rv("Fuller classes for $9,999.")), "a figure nobody confirmed", "an approved draft is still checked for new figures")
    cbf = tmp / "BF_core.md"
    cbf.write_text(tpl.replace("- **Core result I deliver:**", "- **Core result I deliver:** Books closed by the 10th of every month"))
    g = copy.deepcopy(GOOD)
    g["offer"]["promise"] = rv("Books closed by the 10th of every month")
    write(g)
    check("reveal: a promise that is the member's own core result keeps its number; another drafted promise may not carry one",
          run(RV, "check", fj, "--business-file", cbf)[0] == 0 and "No numbers and no timeframe" in run(RV, "check", fj)[1])
    write(GOOD)
    (fj.parent / "run.json").write_text(json.dumps({"decisions": [{"key": "retired", "value": "“Featured in Ceramics Monthly”, and the name Studio Growth Sprint."}]}))
    bad(lambda g: g["offer"].update(pitch=d("Formerly the Studio Growth Sprint, now 12 weeks.")), "carries a retired line", "a line retired at the start of the run is refused before it reaches the Business File")
    (fj.parent / "run.json").unlink()
    oled = tmp / "old_ledger.json"
    oled.write_text(json.dumps({"findings": [
        {"field": "3.guarantee", "value": "Double or money back", "source": {"kind": "file", "ref": "Old/Proposal 2024.md, page 2"}, "confidence": "inferred", "stale": True},
        {"field": "1.price", "value": "$4,800", "source": {"kind": "file", "ref": "Offers/Program.md"}, "confidence": "likely"}]}))
    bad(lambda g: g["positioning"].update(advantage=f("Eight weeks, start to finish.", "Old/Proposal 2024.md")), "set aside as out of date", "a line from a source the research set aside is not 'from your files'", ("--ledger", oled))
    g = copy.deepcopy(GOOD)
    g["positioning"]["advantage"] = f("Twelve weeks, start to finish.", "Offers/Program.md")
    write(g)
    check("reveal: a line from a current source passes with the ledger", run(RV, "check", fj, "--ledger", oled)[0] == 0)
    g = copy.deepcopy(GOOD)
    g["avatar"]["profile"] = dict(c("Owner-dentists with one or two locations"), source="your review today")
    write(g)
    run(RV, "build", fj, page)
    check("reveal: the source prints on a confirmed line too, on the page and in text", "your review today" in page.read_text() and "your review today" in run(RV, "text", fj)[1])
    write(GOOD)

    R2 = tmp / "r2" / "autopilot"
    ap2 = lambda *a: run(AP, *a[:1], "--dir", R2, *a[1:])  # noqa: E731
    code, out = ap2("plan", FO, "--readiness", "40", "--no-web", "--thin-ok", "I don't know, skip that one.")
    check("plan: words that are not a choice to go ahead do not start a thin run", code == 5 and "not a choice to go ahead" in out and not (R2 / "run.json").exists())
    check("plan: nor do 'maybe' or 'OK, ask me the questions'", all(ap2("plan", FO, "--readiness", "40", "--no-web", "--thin-ok", w)[0] == 5 for w in ("maybe", "OK, ask me the questions.", "hmm, not sure", "Leave those out.")))
    check("plan: a clear choice does", ap2("plan", FO, "--readiness", "40", "--no-web", "--thin-ok", "No, go ahead anyway.")[0] == 0)
    ap2("decide", "--key", "never_claim", "--value", "Doubling enrollment or revenue.")
    code, out = ap2("decide", "--key", "never_claim", "--value", "Do not say I work with all creative businesses.")
    check("decide: a second thing the member refuses to claim is added, never in place of the first",
          "Doubling enrollment or revenue.; Do not say I work with all creative businesses." in out)
    ap2("decide", "--key", "retired", "--value", "None.")
    ap2("decide", "--key", "free_resource", "--value", "None yet")
    ap2("decide", "--key", "tools", "--value", "None really. Gmail.")
    ap2("decide", "--key", "booking", "--value", "Text me on 555 0100")
    out = ap2("next")[1]
    check("next: 'none' for lines never to use is not printed as a rule", "Lines never to use" not in out and "RULE  Never claim or promise: Doubling" in out)
    check("next: everything else the member said is printed as known", "KNOWN  How someone books or buys: Text me on 555 0100" in out)
    D2 = "autopilot/drafts/"
    for i, sl in enumerate(("ideal-client-avatar", "positioning-messaging", "signature-offer"), 1):
        ap2("done", sl, "--status", "drafted" if sl == "signature-offer" else "partial", "--outputs", f"{D2}0{i}.md", "--note", "mostly blanks", "--gaps", "Your promise in one sentence" if i > 1 else "What your best client struggles with")
    code, out = ap2("next")
    check("next: a foundation that is mostly partial is said plainly at the review", code == 3 and "NOTE  2 of the 3 foundation sessions are only partly drafted" in out and "stop here" in out)
    code, out = ap2("done", "ideal-client-avatar", "--status", "partial", "--outputs", D2 + "01.md", "--note", "redrafted after the review", "--redo")
    check("done: a step drafted again after the review can be recorded again", code == 0 and json.loads((R2 / "run.json").read_text())["steps"][1]["note"] == "redrafted after the review")
    check("done: --redo does not record a step that never ran", ap2("done", "funnel-map", "--status", "drafted", "--outputs", D2 + "x.md", "--redo")[0] != 0)
    ap2("approve", "--words", "Go.")
    code, out = ap2("plan", "--rest")
    out = out[out.find("ASK ONCE"):]
    check("approve: steps that lean on something the member lacks are put to them once", "ASK ONCE" in out and "Lead Capture (lead-capture): needs a free resource to offer" in out and "Funnel Map (funnel-map): needs a free resource" in out
          and "Lead Gen Machine (leadgen): needs where you most want new clients" in out and "Decision Machine (decision-machine): needs the tools" in out and "Sales Conversations" not in out)
    code, out = ap2("leave-out", "lead-gen-machine", "--words", "leave it")
    check("leave-out: an unknown step is called unknown, with the real names", code != 0 and "Unknown step" in out and "leadgen" in out)
    import importlib.util as _il
    _sp = _il.spec_from_file_location("ap_mod", AP); _am = _il.module_from_spec(_sp); _sp.loader.exec_module(_am)
    check("approve: 'I do not have one yet' and 'Not yet, but I want one' both mean none; a real answer does not",
          all(_am.HAS_NONE.match(x) for x in ("I do not have one yet.", "No, I don't have one", "Not yet, but I want one", "none yet")) and not _am.HAS_NONE.match("A five-page pricing guide"))
    check("leave-out: needs the member's words, and only drops a waiting run step", ap2("leave-out", "lead-capture")[0] != 0 and ap2("leave-out", "signature-offer", "--words", "skip it")[0] != 0)
    check("leave-out: records the member's choice", ap2("leave-out", "lead-capture", "--words", "Leave that one out")[0] == 0)
    out = ap2("report")[1]
    check("report: a step left out is listed with why and how to start it later", "**Lead Capture:** left out at your request (“Leave that one out”): it needs a free resource to offer. To run it yourself later, say “Help me build my opt-in page”." in out)
    check("report: the member's words are closed with one full stop", "“No, go ahead anyway.”." not in out and "“Go.”." not in out and "You chose to go ahead: “No, go ahead anyway.”" in out)
    check("report: among gaps repeated equally, the one that came up first leads", out.index("Your promise in one sentence") < out.index("What your best client struggles with") if "What your best client struggles with" in out.split("## What you told me")[0] else True)
    check("reveal: output must be an .html file", run(RV, "build", fj, tmp / "out.txt")[0] != 0)
    rsrc = RV.read_text()
    check("reveal: standard library only, no network", not any(x in rsrc for x in ("requests", "urllib", "socket", "http.client", "subprocess")))
    ref = (SK / "references/foundation-reveal.md").read_text()
    check("reveal: every field the page knows is documented", all(f"`{k}`" in ref for _p, _t, fs in rm.PARTS for k, _l, _k in fs))

    # ---- Your Build: the handover page ---------------------------------------------------------
    H = tmp / "member"
    (H / "autopilot/drafts").mkdir(parents=True)
    (H / "BUILDROOM_BUSINESS_FILE.md").write_text(tpl.replace("**Business:** [business name]", "**Business:** Harbor <Coaching>"))
    for n in ("01_ICA", "02_Offer", "03_Pos", "04_Page"):
        (H / "autopilot/drafts" / f"{n}.md").write_text("Draft by Autopilot on 2026-11-21. Nothing here is published. Check it before you use it.\n\nx")
    HA = H / "autopilot"
    hd = lambda slug, *a: run(AP, "done", "--dir", HA, slug, *a)  # noqa: E731
    run(AP, "plan", "--dir", HA, FO, "--readiness", "74", "--no-web")
    hd("ideal-client-avatar", "--status", "drafted", "--outputs", D + "01_ICA.md", "--gaps", "Two real client <quotes>", "A booking link")
    hd("positioning-messaging", "--status", "drafted", "--outputs", D + "03_Pos.md")
    hd("signature-offer", "--status", "partial", "--outputs", D + "02_Offer.md", "--gaps", "A booking link", "--note", "Name, promise and price only")
    hp = HA / "Your_Build.html"
    code, out = run(HV, "build", "--dir", HA, hp)
    h0 = hp.read_text()
    check("handover: builds before the review too, and says the foundation is not approved", code == 0 and "It has not been approved yet, so nothing after it has run." in h0 and "The run is not finished." in h0)
    run(AP, "approve", "--dir", HA, "--words", "go ahead")
    code, out = run(AP, "plan", "--dir", HA, "--rest", "--skip", "leadgen")
    check("rest: a member can leave a step out of the rest", code == 0 and "[skipped] Lead Gen Machine" in out, out)
    hd("offer-page-copy", "--status", "drafted", "--outputs", D + "04_Page.md", D + "Gone.md", "--gaps", "A photo of you", "--note", "Uses your guarantee wording exactly.")
    hd("funnel-map", "--status", "blocked", "--note", "No tools known")
    code, out = run(HV, "build", "--dir", HA, hp)
    hh = hp.read_text()
    check("handover: one self-contained page, named for the business from the Business File", code == 0 and hh.startswith("<!doctype html>") and "<title>Your Build · Harbor &lt;Coaching&gt;</title>" in hh
          and not re.search(r'(src|href)="https?:', hh) and "@import" not in hh and not re.search(r"url\((?!#)", hh))
    check("handover: counts drafted pieces, open items and waiting sessions", '<span>pieces drafted for you, and 1 more only in part</span><b class="pos">3</b>' in hh and '<span>different things they still need from you</span><b class="mid">3</b>' in hh and "3 things still need you." in hh
          and f"<span>sessions waiting for you to start</span><b class=\"\">{sum(1 for t in am.TOOLS if t[3] == 'needs_you')}</b>" in hh)
    check("handover: leads with the answers that unlock more than one draft", "Answer these first" in hh and "A booking link" in hh.split("<h2>Answer these first")[1].split("</section>")[0]
          and "Two real client" not in hh.split("<h2>Answer these first")[1].split("</section>")[0])
    check("handover: a partly drafted piece says so, and what was and was not done", ">Partly drafted</span>" in hh and "What was and was not drafted" in hh and "Name, promise and price only" in hh)
    check("handover: each drafted document that exists is a link, relative to the page", 'href="drafts/01_ICA.md"' in hh and 'href="drafts/04_Page.md"' in hh)
    check("handover: a missing file is named, not linked", "Gone.md <span" in hh and 'href="drafts/Gone.md"' not in hh and "not found where it was saved" in hh)
    check("handover: what still needs the member is a checklist, escaped", hh.count('type="checkbox"') == 4 and "Two real client &lt;quotes&gt;" in hh and "<quotes>" not in hh)
    check("handover: says what could not be drafted and gives the sentence to run it", "No tools known" in hh and "Could not be drafted" in hh and 'data-raw="Help me map my funnel"' in hh)
    check("handover: lists what was left out and what was not reached", "Left out" in hh and "left out at the member&#x27;s request" in hh and "Not reached yet" in hh and "The run stopped before this step." in hh)
    check("handover: every session that needs the member, with its reason and a copy button, and says to pick what fits",
          all(f"Not run because {html_escape(t[4])}." in hh and f'data-raw="{html_escape(t[2])}"' in hh for t in am.TOOLS if t[3] == "needs_you") and "Not all of them will fit your business" in hh)
    sheets = hh.split('<ul class="wall"')[1].split("</ul>")[0]
    check("handover: the picture is one sheet for every step of the run, white when drafted, half filled in part, dashed when it was not", sheets.count("<li") == len(json.loads((HA / "run.json").read_text())["steps"])
          and sheets.count('class="half"') == 1 and sheets.count('<li class="">') == 3 and "Could not be drafted" in sheets and all(f'id="{x}"' in hh for x in re.findall(r'href="#([^"]+)"', sheets)))
    check("handover: shows the member's own approval words", "“go ahead”" in hh)
    check("handover: links to the foundation page only when it exists", "Open your foundation page" not in hh)
    (HA / "Foundation_Reveal.html").write_text("<html></html>")
    run(HV, "build", "--dir", HA, hp)
    check("handover: and does link it once it is there", 'href="Foundation_Reveal.html">Open your foundation page' in hp.read_text())
    check("handover: says nothing was published and promises no results", "Nothing was published, sent or paid for." in hh and "nothing on it promises results" in hh)
    check("handover: prints cleanly, works on a phone, no long dashes", "@media print" in hh and "@media screen and (max-width:700px)" in hh and "—" not in hh and "–" not in hh)
    check("handover: every drafted tool has a plain line saying what it is for", all(t[0] in mod(HV, "handover").FOR for t in am.TOOLS if t[3] in ("foundation", "auto")))
    check("handover: output must be an .html file, and a missing run is refused", run(HV, "build", "--dir", HA, tmp / "x.txt")[0] != 0 and run(HV, "build", "--dir", tmp / "none", tmp / "x.html")[0] != 0)
    hsrc = HV.read_text()
    # ---- the draft check: the last line of defense before the handover ---------------------------
    DC = SK / "scripts/drafts.py"
    C = tmp / "dc"
    (C / "autopilot/drafts").mkdir(parents=True)
    (C / "discovery").mkdir()
    CA = C / "autopilot"
    (C / "BUILDROOM_BUSINESS_FILE.md").write_text(tpl.replace("- **Current price / price range:**", "- **Current price / price range:** $4,800")
        .replace("each one in quotation marks, separated by semicolons):", "each one in quotation marks, separated by semicolons): “Featured in Ceramics Monthly”"))
    (C / "discovery/ledger.json").write_text(json.dumps({"findings": [
        {"field": "x.proof", "value": "22 to 41 students", "quote": "We went from 22 to 41 students in a term", "permission": "no", "source": {"kind": "file", "ref": "wins.md"}, "confidence": "likely"},
        {"field": "x.proof", "value": "Waitlist of 30%", "quote": "I have a waitlist for the first time, about 30% over", "permission": "yes", "source": {"kind": "file", "ref": "wins.md"}, "confidence": "likely"},
        {"field": "1.price", "value": "$3,000", "source": {"kind": "file", "ref": "Old/p.md"}, "confidence": "inferred", "stale": True}]}))
    legacy_run(CA)
    for k, v in (("guarantee", "none"), ("never_claim", "Doubling enrollment or revenue"), ("retired", "the name Studio Growth Sprint")):
        run(AP, "decide", "--dir", CA, "--key", k, "--value", v)
    HEAD = "Draft by Autopilot on 2026-11-21. Nothing here is published. Check it before you use it.\n\n"
    def drafts(page, notes="x"):
        (CA / "drafts/04_Offer_Page_Copy.md").write_text(page)
        (CA / "drafts/01_Ideal_Client_Avatar.md").write_text(HEAD + notes)
        j = json.loads((CA / "run.json").read_text())
        for st in j["steps"]:
            if st["slug"] == "offer-page-copy":
                st.update(status="drafted", outputs=[D + "04_Offer_Page_Copy.md"])
            if st["slug"] == "ideal-client-avatar":
                st.update(status="drafted", outputs=[D + "01_Ideal_Client_Avatar.md"])
        (CA / "run.json").write_text(json.dumps(j))
        return run(DC, "check", "--dir", CA)
    code, out = drafts(HEAD + "Classes that fill. The program is $4,800.\n\n“I have a waitlist for the first time, about 30% over”\n\nThere is no guarantee, and I do not promise to double anything.\n\n## Guarantee\n\n[needs you: a result you have permission to use, with its $ figure]")
    check("drafts: an honest draft passes, with the member's price, a permitted quote and a plain 'no guarantee'", code == 0 and "0 to fix" in out, out)
    code, out = drafts(HEAD + "Formerly the Studio Growth Sprint.\nAs featured in Ceramics Monthly!")
    check("drafts: a line retired in the Business File or at the start of the run is refused", code == 1 and out.count("uses a line the member retired") == 2, out)
    code, out = drafts(HEAD + "Most studios add $12,000 a year, a 40% lift.\nIt used to be $3,000.")
    check("drafts: a figure nobody confirmed is refused, and so is an old price", code == 1 and "$12,000" in out and "40%" in out and "$3,000" in out, out)
    code, out = drafts(HEAD + "Results are guaranteed.\nOr your money back.\nWe double your enrollment.")
    check("drafts: an offered guarantee the member does not have, and a promise to double, are refused", code == 1 and out.count("offers a guarantee or refund, and the member has none") == 2 and "reads as a promise of an outcome" in out, out)
    code, out = drafts(HEAD + "“We went from 22 to 41 students in a term”", "Client words: “We went from 22 to 41 students in a term”")
    check("drafts: a client's words without permission are refused in public copy and flagged in the member's notes", code == 1 and out.count("FIX") == 1 and "04_Offer_Page_Copy.md: uses a client's words without permission" in out
          and "LOOK  drafts/01_Ideal_Client_Avatar.md: quotes 1 line(s) from clients or prospects" in out, out)
    code, out = drafts(HEAD + "x", "“We went from 22 to 41 students in a term” (not for public quoting)")
    check("drafts: marked not for public quoting in the member's notes, it is left alone", code == 0 and "LOOK" not in out, out)
    code, out = drafts(HEAD + "Enrollment that keeps growing, term after term.\nMore revenue from the classes you already run, and fuller enrollment.")
    check("drafts: a sentence near what the member refuses to claim is listed to be read, not refused", code == 0 and out.count("LOOK") == 1 and "Doubling enrollment or revenue" in out, out)
    code, out = drafts(HEAD + "If you are not happy, I will refund you in full.\nI have helped over 50 studios.\n“He was the reason our classes filled,” said one owner.\nI dropped the money-back guarantee years ago.")
    check("drafts: a refund offer is caught even when the sentence holds a 'not'; an invented count and an invented quote are refused; a dropped guarantee is not an offer",
          code == 1 and out.count("FIX") == 3 and "offers a guarantee or refund" in out and "50 studio" in out and "no real source" in out and "dropped" not in out.split("FIX")[1], out)
    code, out = drafts(HEAD + "One Ohio studio took its class from 22 to 41 students.\nDouble-check your class calendar before you post.\nThe program used to be $3,000.")
    check("drafts: a retold result without permission and an old price are refused; 'double-check' is not a promise",
          code == 1 and "retells a client's result" in out and "$3,000" in out and "Double-check" not in out.replace("retells", ""), out)
    run(AP, "decide", "--dir", CA, "--key", "never_claim", "--value", "Do not say I work with all creative businesses")
    code, out = drafts(HEAD + "We love creative work of every kind.")
    check("drafts: a never-claim rule is matched on its distinctive word, not on 'business' or 'serve'", code == 0 and out.count("LOOK") == 1, out)
    code, out = drafts(HEAD + "We are doubling down on enrollment and revenue for every studio.")
    check("drafts: public copy that says outright what the member refuses to claim is refused", code == 1 and ("says what the member refuses to claim" in out or "promise of an outcome" in out), out)
    code, out = drafts(HEAD + "Most studios cut overhead by 12 percent.\nI have a waitlist now, about 30 percent over.")
    check("drafts: a percentage written in words is a figure: an invented one is refused, a known one passes", code == 1 and "12 percent" in out and "30 percent" not in out, out)
    run(AP, "decide", "--dir", CA, "--key", "never_claim", "--value", "Any tax savings figure")
    code, out = drafts(HEAD + "Owners save thousands on their tax bill.")
    check("drafts: a short word in a never-claim rule counts", "read this against what the member refuses to claim" in out or "says what the member refuses to claim" in out, out)
    code, out = drafts(HEAD + "Classes that fill.", "Client words: “i'm so tired of posting and praying”")
    code, out = drafts(HEAD + "Most studio owners see fuller classes within a term.\nOwners who do this are more likely to stay open.")
    check("drafts: a general claim about what clients get is listed to be read", code == 0 and out.count("a general claim about what clients get") == 2, out)
    code, out = drafts("Classes that fill.")
    check("drafts: a draft that does not say it is a draft is refused", code == 1 and "must say it is a draft" in out)
    run(AP, "decide", "--dir", CA, "--key", "guarantee", "--value", "If your books are not closed by the 10th, that month is free.")
    code, out = drafts(HEAD + "Closed by the 10th, guaranteed.")
    check("drafts: with a guarantee, offering it needs the member's exact wording in the draft", code == 1 and "exact wording is nowhere in the draft" in out, out)
    code, out = drafts(HEAD + "Closed by the 10th, guaranteed. If your books are not closed by the 10th, that month is free.")
    check("drafts: and passes when the wording is there", code == 0, out)
    drafts(HEAD + "We double your enrollment.")
    code, out = run(HV, "build", "--dir", CA, CA / "Your_Build.html")
    check("handover: will not build while a draft holds something to fix", code != 0 and "must be fixed before the handover" in out and not (CA / "Your_Build.html").exists(), out)
    drafts(HEAD + "Classes that fill.")
    check("handover: builds once the drafts pass", run(HV, "build", "--dir", CA, CA / "Your_Build.html")[0] == 0)
    hb = (CA / "Your_Build.html").read_text()
    check("handover: the sessions most members reach for come first, the rest behind one click", hb.index("Proof Engine") < hb.index("<details") < hb.index("Hiring Ad") and "more, for when you need them" in hb)
    dsrc = DC.read_text()
    check("drafts: standard library only, no network, writes nothing", not any(x in dsrc for x in ("requests", "urllib", "socket", "http.client", "subprocess", "write_text", "open(")))
    check("skill: the drafts are checked before the handover, and the rule is never deleted to pass", "drafts.py check --dir autopilot" in (SK / "SKILL.md").read_text() and "Never get past it by deleting the rule." in (SK / "SKILL.md").read_text()
          and "last line of defense" in (SK / "references/autopilot-method.md").read_text())

    check("handover: standard library only, no network", not any(x in hsrc for x in ("requests", "urllib", "socket", "http.client", "subprocess")))

    # ---- the rest from a foundation the member built by hand, and a run from before the rule -------------
    def bfile(name, status, by=("Ideal Client Avatar", "Signature Offer", "Positioning & Messaging")):
        t, out_ = filled, []
        for (n, _t), st, who in zip(am.FOUNDATION_SECTIONS, status, by):
            i = t.index(f"## {n}. ")
            t = t[:i] + t[i:].replace("**Status:** not started · **Updated:** — · **By:** —", f"**Status:** {st} · **Updated:** 2026-12-01 · **By:** {who}", 1)
        q = tmp / name
        q.write_text(t)
        return q
    hb = bfile("BF_by_hand.md", ("complete", "provisional", "provisional"))
    HB = tmp / "byhand" / "autopilot"
    code, out = run(AP, "gate", "--dir", HB, "--business-file", hb)
    check("gate: §2, §3 and §4 built by the member's own sessions open it", code == 0 and out.startswith("READY") and "--business-file" in out, out)
    check("preflight: says the rest can be drafted when the foundation is built", "“Run autopilot” can draft the rest" in run(AP, "preflight", hb)[1])
    code, out = run(AP, "gate", "--dir", HB, "--business-file", bfile("BF_two.md", ("complete", "not started", "provisional")))
    check("gate: one section missing keeps it shut, and names it", code == 6 and "§3 Signature Offer" in out and "§2 Ideal Client Avatar" not in out, out)
    code, out = run(AP, "plan", "--dir", HB, "--rest", "--business-file", bfile("BF_seed.md", ("provisional",) * 3, ("Discovery Engine",) * 3))
    check("gate: sections only seeded by research are not a foundation the member reviewed", code == 6 and out.count("research notes only so far") == 3 and not (HB / "run.json").exists(), out)
    code, out = run(AP, "plan", "--dir", HB, "--rest", "--business-file", hb)
    jh = json.loads((HB / "run.json").read_text()) if (HB / "run.json").exists() else {}
    check("rest: from a foundation built by hand, the run holds only the rest and records where the foundation came from", code == 0
          and [x["slug"] for x in jh.get("steps", [])] == [t[0] for t in am.TOOLS if t[3] == "auto"] and jh.get("approved", {}).get("source") == "business-file"
          and "already built in the Business File" in out and "Ideal Client Avatar" not in out, out)
    code, out = run(AP, "next", "--dir", HB)
    check("rest: it starts straight at the offer page, with no review of what the member built", code == 0 and "NEXT  Offer Page Copy" in out and "stage: run" in out, out)
    check("rest: there is nothing to approve in it", run(AP, "approve", "--dir", HB, "--words", "go")[0] != 0)
    run(AP, "decide", "--dir", HB, "--key", "free_resource", "--value", "A five-page pricing guide")
    code, out = run(AP, "leans", "--dir", HB)
    check("leans: after the member's answers, the steps that still lean on something missing are put to them once", code == 0 and "ASK ONCE" in out and "Lead Capture" not in out
          and "Decision Machine (decision-machine): needs the tools" in out, out)
    out = run(AP, "report", "--dir", HB)[1]
    check("report: says the foundation was the member's own, and quotes no go-ahead they never gave", "Your foundation was already in your Business File (§2, §3 and §4)" in out
          and "You approved the foundation" not in out and "No discovery was run" not in out and "“”" not in out, out[:400])
    (HB / "drafts").mkdir()
    code, out = run(HV, "build", "--dir", HB, HB / "Your_Build.html")
    hbp = (HB / "Your_Build.html").read_text() if code == 0 else ""
    check("handover: says the same on the Your Build page, without a thin-file warning", "It was already in your Business File" in hbp and "You approved it on" not in hbp and "Read this first" not in hbp, out)
    OLD = tmp / "old" / "autopilot"
    legacy_run(OLD)
    code, out = run(AP, "gate", "--dir", OLD)
    check("old run: a run.json from before the foundation rule is carried on, not refused", code == 0 and out.startswith("RUNNING") and "ideal-client-avatar" in run(AP, "next", "--dir", OLD)[1])
    OLD_ORDER = ("ideal-client-avatar", "signature-offer", "positioning-messaging")
    old_steps = lambda: [(x["slug"], x["status"]) for x in json.loads((OLD / "run.json").read_text())["steps"]]  # noqa: E731
    check("old run: it was planned with the offer before the positioning", [x[0] for x in old_steps()][1:4] == list(OLD_ORDER), old_steps()[:4])
    run(AP, "done", "--dir", OLD, "ideal-client-avatar", "--status", "drafted", "--outputs", D + "01.md")
    code, out = run(AP, "next", "--dir", OLD)
    check("old run: with only the avatar done it carries on in the order it was planned, offer next", code == 0 and out.startswith("NEXT  Signature Offer"), out)
    code, out = run(AP, "done", "--dir", OLD, "positioning-messaging", "--status", "drafted", "--outputs", D + "03.md")
    check("old run: the new order is not forced onto it", code != 0 and "The step to finish now is signature-offer" in out, out)
    run(AP, "done", "--dir", OLD, "signature-offer", "--status", "drafted", "--outputs", D + "02.md")
    before = old_steps()
    code, out = run(AP, "next", "--dir", OLD)
    check("old run: with the offer done and the positioning waiting, the positioning is simply next", code == 0 and out.startswith("NEXT  Positioning & Messaging") and "§3 where the offer is already drafted" in out, out)
    check("old run: asking for the next step reorders nothing and reruns nothing", old_steps() == before and [x[1] for x in before][1:4] == ["drafted", "drafted", "pending"]
          and run(AP, "status", "--dir", OLD)[1].index("Signature Offer") < run(AP, "status", "--dir", OLD)[1].index("Positioning & Messaging"))
    check("old run: a finished offer is not asked for again", run(AP, "done", "--dir", OLD, "signature-offer", "--status", "drafted", "--outputs", D + "02.md")[0] != 0 and old_steps() == before)
    code, out = run(AP, "done", "--dir", OLD, "positioning-messaging", "--status", "drafted", "--outputs", D + "03.md")
    check("old run: the positioning is recorded and the steps keep their planned order", code == 0 and [x[0] for x in old_steps()][1:4] == list(OLD_ORDER)
          and all(x[1] == "drafted" for x in old_steps()[1:4]), out)
    check("old run: its own review still stands between the foundation and the rest", run(AP, "next", "--dir", OLD)[0] == 3
          and run(AP, "done", "--dir", OLD, "offer-page-copy", "--status", "drafted", "--outputs", D + "04.md")[0] != 0)
    code, out = run(AP, "approve", "--dir", OLD, "--words", "go")
    check("old run: after the go-ahead it goes straight on to the rest, as it always did", code == 0 and "The run can continue." in out and "ASK ONCE" in out
          and "NEXT  Offer Page Copy" in run(AP, "next", "--dir", OLD)[1] and run(AP, "plan", "--dir", OLD, "--rest")[0] != 0
          and "scope" not in json.loads((OLD / "run.json").read_text()))

    # ---- the skill's instructions ------------------------------------------------------------------
    sk = (SK / "SKILL.md").read_text()
    me = (SK / "references/autopilot-method.md").read_text()
    head = sk.split("---")[1]
    check("skill: name, start phrases and a description that fits the listing", "name: buildroom-autopilot" in head and "run autopilot" in head and len(head) < 700)
    check("skill: both ways in are in the description, with the foundation's other wordings and the Spanish one",
          all(x in head for x in ('"build my foundation,"', '"build my business file,"', '"construye mi base,"', "only after that foundation is approved")))
    os_sk, road = (ROOT / "skills/buildroom-os/SKILL.md").read_text(), (ROOT / "skills/buildroom-os/references/roadmap.md").read_text()
    fr = (SK / "references/foundation-reveal.md").read_text()
    check("skill: the foundation is run as avatar, positioning, offer, and an older run keeps the order it was planned in",
          "Ideal Client Avatar, Positioning & Messaging, Signature Offer. Positioning comes before the offer" in sk and "A run planned before this order carries on in the order it was planned" in sk
          and "Ideal Client Avatar, Signature Offer, Positioning & Messaging" not in sk + me and "| Audience Insight (with web access), Ideal Client Avatar, Positioning & Messaging, Signature Offer |" in me
          and me.index("- **Positioning & Messaging** comes second") < me.index("- **Signature Offer** comes third"))
    check("skill: no instruction still names the foundation as offer then positioning", not re.search(r"offer and (the |their |your )?positioning", sk + me + fr + os_sk + road)
          and "It is three parts: who you serve, where you stand, and what you sell." in fr and fr.index("**`positioning`**: `statement`") < fr.index("**`offer`**: `name`")
          and "sessions 1 to 3" in road and "then the ideal client, the positioning and the offer, shown on one review page" in road)
    dd = (ROOT / "skills/buildroom-discovery-engine/references/deep-discovery.md").read_text()
    check("skill: a foundation run researches first by starting the Discovery Engine session itself, and does not copy its method",
          "**Research first.** A foundation run does its own research. It does not send the member away to do it." in sk
          and "call `buildroom_start_session` for `buildroom-discovery-engine`" in sk and "Do not copy its method here and do not shorten it." in sk
          and '"Research my business first"' in sk and '"Interview me about my business"' in sk and "36 questions" not in sk and "discover.py inventory" not in sk
          and "Start that session, follow its own instructions to the end, and come back." in me)
    check("skill: a member with no Business File gets the navigator's first session, then comes back", "**No Business File at all:**" in sk and "Then come back here." in sk)
    nofile = (sk.split("**No Business File at all:**")[1:] or [""])[0].split("\n")[0]
    check("skill: the first session it points a new member to is the Discovery Engine's short file, references/first-session.md, not a section of deep-discovery.md",
          "start the Discovery Engine session and follow its `references/first-session.md`." in nofile and "deep-discovery.md" not in nofile and '"The first session"' not in sk
          and (ROOT / "skills/buildroom-discovery-engine/references/first-session.md").is_file(), nofile[:200])
    check("skill: the order is research, gap questions, foundation, one review", sk.index("**Research first.**") < sk.index("These are the gap questions.") < sk.index("### Phase 2: The foundation") < sk.index("### Phase 3: The review"))
    check("skill: a foundation run stops after the review, with the baseline extras and what starts the rest", "**A foundation run stops here.**" in sk
          and '**"Build my compass"** and **"Set up my brand kit"**' in sk and '**"Run autopilot"** will now draft the rest' in sk and "Then it stops." in me)
    check("skill: the rest runs only through the gate, says why when refused, offers the foundation, and has no way around", "autopilot.py gate --dir autopilot --business-file BUILDROOM_BUSINESS_FILE.md" in sk
          and "so the foundation comes first. Want me to build it now?" in sk and "There is no phrase and no flag that gets around this." in sk and "**Only on an approved foundation.**" in sk
          and "There is no override." in me and "## The foundation comes first" in me and "it never opens the gate" in me)
    check("skill: sent through the foundation by the gate, the member is asked once whether to carry on", "ask once" in sk.split("**The gate.**")[1].split("## Your Foundation")[0] and "plan --dir autopilot --rest" in sk)
    check("navigator: the first session ends with Build my foundation where there is a folder, the avatar by hand in a plain chat, and never Autopilot before the foundation",
          '**"Build my foundation"**' in os_sk and "In a plain chat with no folder it is the Ideal Client Avatar session by hand" in os_sk and 'Never recommend Autopilot ("Run autopilot") before §2, §3 and §4 are built' in os_sk
          and "**The foundation before Autopilot.**" in road and '"Build my foundation" · "Build my business file" · "Run the foundation" · "Set up my foundation" · "Construye mi base"' in road
          and '--next "Build my foundation"' in dd and "because \"Build my foundation\" needs a folder" in dd)
    check("skill: needs a filled snapshot and a folder", "autopilot.py preflight BUILDROOM_BUSINESS_FILE.md" in sk and "Cowork, Claude Code or Codex" in sk)
    check("skill: a thin file is named for what it is, before the run", "mostly blanks and guesses" in sk and "Never supply those words yourself, and never pass words that are not a clear choice to go ahead." in sk and "Say that before the run, not after." in me)
    check("skill: the never-draft list wins over a session's own prompts", "## The never-draft list wins" in me and "the list wins: leave that part out and mark the gap" in me
          and "The never-draft list wins." in sk)
    check("skill: what is never drafted is named", all(x in me for x in ("prices, dollar values, price tiers, anchors", "client names, quotes, testimonials, results", "composite stories",
          '"as if you had interviewed"', "credentials, awards", "guarantees and their terms", "scores and ratings presented as findings")))
    check("skill: imagined client words never become quotes", "never **Sourced language**" in me and "never inside quotation marks" in me)
    check("skill: the member's rules are carried into every session", "Give those to every session and every subagent, word for word." in me and "autopilot.py decide" in sk)
    check("skill: the questions asked are the ones that unblock the most", all(x in sk for x in ("A typical client result", "How someone books a call or buys", "The tools they use", "Ask this even when a file mentions one"))
          and "Eleven at most" in sk and "What a client actually receives" in sk and "the next 90 days" in sk and "Record what is already known too." in sk)
    check("skill: the member is not asked to choose steps by name", "Do not ask the member to choose steps by name" in sk)
    check("skill: one stop, and only the member's own go-ahead passes it", "Never record a go-ahead they did not give." in sk and "Silence, or your own judgment that it is good, is not." in me
          and "means show them the page again" in me)
    check("skill: an approved draft is reviewed, never confirmed", "becomes reviewed, not confirmed" in sk and "it never becomes confirmed" in me and "Nothing becomes `confirmed` because it was glanced at." in ref)
    check("skill: never invents a fact to fill a blank", "A blank stays a marked blank." in sk and "A page with three invented facts is harmful." in me)
    check("skill: a session that is mostly blanks is recorded as partial or blocked, not drafted", "`--status partial`" in me and "a better result than a document of blanks listed as drafted" in me)
    check("skill: drafts are saved in one place, away from the member's files", "Save every document under `autopilot/drafts/`" in me and "Save a draft anywhere but `autopilot/drafts/`." in sk)
    check("skill: copy is written clean, with facts listed at the end", "without a tag on every sentence" in me and "**Facts used and where each came from**" in me and "prefer cutting such a sentence to tagging it" in me)
    check("skill: proof needs recorded permission before a stranger could read it", "only when permission is recorded as yes" in me and "is never named, anywhere" in me
          and "without permission recorded as yes" in sk)
    check("skill: stale, retired and unsettled findings are not sources", "Not findings marked `stale`, `retired` or `inferred`" in me and "Never a finding the ledger marks stale, retired, inferred or unsettled." in ref)
    check("skill: what a run writes into the Business File is narrow and tagged", "## What a run writes into the Business File" in me and "**Before the review:** nothing drafted." in me
          and "nothing is written into the sections those sessions own" in me and "`[reviewed draft]`" in me and "Write unreviewed drafts into the Business File." in sk)
    check("skill: a run never marks a section complete", "A run never marks a section `complete`." in me and "Mark a section `complete`." in sk)
    check("skill: 'none' is never written into retired lines", '"None" is never written into Retired lines' in me)
    check("skill: one session log row for the run", "one row for the whole run" in me)
    check("skill: never publishes, sends, spends or connects an account", "Publish, send, post, spend, or connect an account." in sk and "Spend money or generate paid media." in me)
    check("skill: stays inside the file scope the member agreed", "Do not read outside that scope." in me)
    check("skill: no questions during the unattended phases", "Never ask a question during Phase 2 or Phase 4." in sk)
    check("skill: keeps what the member already built and never uses retired lines", "do not rewrite a section the member built" in me and "Retired lines in §1 are never used" in me)
    check("skill: resumes, never starts over", "do not start over" in sk and "Never start a second run over an unfinished one." in me)
    check("skill: the method's tool groups match the run keeper", all(t[1] in me for t in am.TOOLS if t[0] != "autopilot"), [t[1] for t in am.TOOLS if t[1] not in me])
    for grp, mode in (("**Run**", "auto"), ("**Needs you**", "needs_you")):
        row = next(l for l in me.splitlines() if l.startswith(f"| {grp}"))
        check(f"skill: the {mode} row of the method names exactly that group", all((t[1] in row) == (t[3] == mode) for t in am.TOOLS if t[3] in ("auto", "needs_you")))
    check("skill: the handover is the report and the Your Build page, given as they are", "handover.py build --dir autopilot autopilot/Your_Build.html" in sk and "Do not summarize them into something more flattering." in me)
    check("skill: the presentation says little and does not praise itself", "Do not summarize the page in the chat, do not tell them it is good, and do not ask a question." in ref)
    check("skill: no promise of results anywhere in its instructions", "No promise of leads, clients, revenue or results" in sk)
    check("skill: no long dashes in its instructions", all("—" not in t and "–" not in t for t in (sk, me, ref)))
    check("skill: carries the shared protocol and template unchanged", (SK / "references/business-file-template.md").read_text() == tpl
          and (SK / "references/business-file-protocol.md").read_text() == (ROOT / "shared/business-file-protocol.md").read_text())
    proto = (ROOT / "shared/business-file-protocol.md").read_text()
    check("protocol: the Autopilot exception is stated and narrow", "And an Autopilot run" in proto and "Deep Discovery may write" in proto and "never a fact" in proto
          and "update the file in place instead" in proto and "of the member's own content" in proto)

    # ---- in an Obsidian vault: one look, one yes, recorded once and reused -------------------------
    VA = tmp / "vault-run"
    run(AP, "plan", "--dir", VA, FO, "--readiness", "85", "--no-web")
    plain_next, plain_status, plain_report = run(AP, "next", "--dir", VA)[1], run(AP, "status", "--dir", VA)[1], run(AP, "report", "--dir", VA)[1]
    check("vault: a run with no vault record says nothing about a vault, in next, status or the report", not any("vault" in t.lower() for t in (plain_next, plain_status, plain_report))
          and "vault" not in json.loads((VA / "run.json").read_text()))
    code, out = run(AP, "vault", "--dir", VA)
    check("vault: the member's own words are required", code != 0 and "what the member actually said" in out and "vault" not in json.loads((VA / "run.json").read_text()))
    code, out = run(AP, "vault", "--dir", VA, "--words", "yes", "--read", "../outside.md")
    check("vault: a note outside the vault folder is refused", code != 0 and "inside the vault folder" in out and "vault" not in json.loads((VA / "run.json").read_text()))
    code, out = run(AP, "vault", "--dir", VA, "--words", "yes", "--read", *[f"n{i}.md" for i in range(21)])
    check("vault: a run reads twenty notes at most", code != 0 and "20 notes at most" in out and am.VAULT_CAP == 20)
    code, out = run(AP, "vault", "--dir", VA, "--words", "yes", "--scope", "discovery", "--read", "a.md")
    check("vault: the Discovery scope and a list of notes are not mixed", code != 0 and "Leave --read out" in out)
    code, out = run(AP, "vault", "--dir", VA, "--words", "Yes, read the first two", "--read", "knowledge/meetings/Discovery call.md", "knowledge/sources/Testimonials.md", "knowledge/meetings/Discovery call.md")
    rec = json.loads((VA / "run.json").read_text()).get("vault", {})
    check("vault: one yes is recorded with the member's words, the date and the notes it covers", code == 0 and rec.get("words") == "Yes, read the first two"
          and rec.get("read") == ["knowledge/meetings/Discovery call.md", "knowledge/sources/Testimonials.md"] and rec.get("date") and "none asks again" in out, rec)
    nx = run(AP, "next", "--dir", VA)[1]
    check("vault: every step is handed the same notes and told not to ask again", "VAULT  Read once at the start with the member's yes" in nx and "knowledge/meetings/Discovery call.md; knowledge/sources/Testimonials.md" in nx
          and "do not ask again" in nx and "[file: path]" in nx and nx.replace(next(l for l in nx.splitlines() if l.startswith("VAULT")) + "\n", "") == plain_next, nx)
    code, out = run(AP, "vault", "--dir", VA, "--words", "Actually read everything", "--read", "Personal/diary.md")
    check("vault: a second ask in the same run changes nothing: the first answer is reused", code == 0 and "Already recorded for this run. Do not ask the member again" in out
          and json.loads((VA / "run.json").read_text())["vault"] == rec and "Personal" not in run(AP, "next", "--dir", VA)[1])
    run(AP, "done", "--dir", VA, "ideal-client-avatar", "--status", "drafted", "--outputs", D + "01.md")
    nx2 = run(AP, "next", "--dir", VA)[1]
    check("vault: the next step reuses the record without asking", nx2.startswith("NEXT  Positioning") and "knowledge/sources/Testimonials.md" in nx2)
    check("vault: status and the report say what was read, in the member's words", "Vault: Read once at the start" in run(AP, "status", "--dir", VA)[1]
          and "## Your vault" in run(AP, "report", "--dir", VA)[1] and "- knowledge/sources/Testimonials.md" in run(AP, "report", "--dir", VA)[1] and "“Yes, read the first two”." in run(AP, "report", "--dir", VA)[1])
    VN = tmp / "vault-no"
    run(AP, "plan", "--dir", VN, FO, "--readiness", "85", "--no-web")
    code, out = run(AP, "vault", "--dir", VN, "--words", "No, leave my notes alone")
    check("vault: a no is recorded too, and every step is told to open no note", code == 0 and json.loads((VN / "run.json").read_text())["vault"]["read"] == []
          and "said no to reading their notes" in run(AP, "next", "--dir", VN)[1] and "Open no note and do not ask again" in run(AP, "next", "--dir", VN)[1]
          and "No note was opened." in run(AP, "report", "--dir", VN)[1])
    VD = tmp / "vault-discovery"
    run(AP, "plan", "--dir", VD, FO, "--readiness", "85", "--no-web")
    code, out = run(AP, "vault", "--dir", VD, "--words", "leave out Personal", "--scope", "discovery")
    check("vault: in a foundation run the Discovery Engine's scope agreement is the one yes", code == 0 and json.loads((VD / "run.json").read_text())["vault"]["scope"] == "discovery"
          and "agreed what may be read in the Discovery Engine session" in run(AP, "next", "--dir", VD)[1] and "Work from discovery/ledger.json" in run(AP, "next", "--dir", VD)[1])
    VO = tmp / "vault-old"
    legacy_run(VO)
    old_before = (VO / "run.json").read_text()
    code, out = run(AP, "next", "--dir", VO)
    check("vault: an old run.json with no vault record still works and prints nothing about a vault", code == 0 and out.startswith("NEXT") and "VAULT" not in out
          and "vault" not in run(AP, "status", "--dir", VO)[1].lower() and "vault" not in run(AP, "report", "--dir", VO)[1].lower() and (VO / "run.json").read_text() == old_before)
    code, out = run(AP, "vault", "--dir", VO, "--words", "yes, the first one", "--read", "notes/call.md")
    check("vault: an old run can take the record, and its steps and order are left as they were", code == 0
          and json.loads((VO / "run.json").read_text())["steps"] == json.loads(old_before)["steps"] and "notes/call.md" in run(AP, "next", "--dir", VO)[1])
    check("skill and method: one look per run under one yes, recorded with autopilot.py vault; with no vault nothing is said; one note for the whole run",
          "autopilot.py vault" in sk and "with no vault skip this and say nothing about it" in sk and "no step asks again" in sk
          and "**In an Obsidian vault**" in me and "--scope discovery" in me and "vault_notes.py list . --session autopilot" in me and "one session note for the whole run" in me
          and "ask about their vault a second time in one run" in me)

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import answer_checks, event_checks, ghl_build_checks
    answer_checks.checks(check)
    event_checks.checks(check)
    ghl_build_checks.checks(check)

    # ---- wired in -----------------------------------------------------------------------------
    rd = lambda p: (ROOT / p).read_text()  # noqa: E731
    check("wired: the guide lists Autopilot with its start phrase", '"autopilot","Autopilot","Run autopilot"' in guide)
    check("wired: public descriptions no longer promise LinkedIn or search drafts from a run",
          not any("LinkedIn and search work" in rd(p) for p in ("connector/guide.html", "connector/start.html", "rollout/MEMBER-README.md", "rollout/releases/README.md", "README.md",
                                                                "skills/buildroom-os/references/roadmap.md")))
    check("wired: the roadmap names it and its phrases", "buildroom-autopilot" in rd("skills/buildroom-os/references/roadmap.md") and '"Run autopilot"' in rd("skills/buildroom-os/references/roadmap.md"))
    check("wired: the protocol counts fifty-three sessions", "53 standalone sessions" in proto)
    check("wired: there are fifty-three skills on disk", len(on_disk) == 53, len(on_disk))
    check("wired: the member README and the repo README list it", "buildroom-autopilot" in rd("rollout/MEMBER-README.md") and "buildroom-autopilot" in rd("README.md"))

    print(f"\n{sum(RESULTS)}/{len(RESULTS)} checks passed")
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
