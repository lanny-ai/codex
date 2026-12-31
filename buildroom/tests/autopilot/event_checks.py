"""A run that starts from a live event's own answers (autopilot.py plan --event). Called by run_tests.py."""
import json, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AP = ROOT / "skills/buildroom-autopilot/scripts/autopilot.py"
BY = "Two Free Days with Lanny Morton"
SEEDED = "discovery answers, not reviewed yet"


def event(text, price=" $500 planned, not yet tested", serve=" Owners of small shops"):
    """The blank template, filled the way the event's app fills it, for a made-up person."""
    parts = re.split(r"\n(?=## \d+\. )", text)
    for i, p in enumerate(parts):
        n = re.match(r"## (\d+)\.", p)
        if not n or int(n.group(1)) not in (1, 2, 3, 4):
            continue
        n = int(n.group(1))
        p = re.sub(r"\*\*Status:\*\* not started · \*\*Updated:\*\* — · \*\*By:\*\* —",
                   f"**Status:** provisional · **Updated:** 2027-01-02 · **By:** {BY}" + (f" ({SEEDED})" if n > 1 else ""), p)
        if n == 1:
            for label, v in (("What I do:", " Second opinions on shop insurance [reviewed draft]"), ("Who I serve (niche + segment):", serve),
                             ("Core result I deliver:", " They know what they are covered for"), ("Current price / price range:", price)):
                p = p.replace(f"- **{label}**", f"- **{label}**{v}")
            p = re.sub(r"(- \*\*What I want first\*\*[^\n]*:)", r"\1 more time", p)
        parts[i] = p
    return "\n".join(parts)


def checks(check):
    tmp = Path(tempfile.mkdtemp())
    tpl = (ROOT / "templates/BUILDROOM_BUSINESS_FILE.md").read_text(encoding="utf-8")

    def go(*a):
        p = subprocess.run([sys.executable, "-B", str(AP), *map(str, a)], cwd=tmp, capture_output=True, text=True, timeout=60)
        return p.returncode, p.stdout + p.stderr
    f = tmp / "file.md"
    f.write_text(event(tpl), encoding="utf-8")
    code, out = go("gate", "--dir", "a", "--business-file", f)
    check("event: the gate knows a file from the live event and starts it, with no interview", code == 7 and out.startswith("EVENT") and "plan --dir a --event" in out, out)
    check("event: preflight says the same", "EVENT" in go("preflight", f)[1])
    check("event: the rest is still never drafted before the review", go("plan", "--dir", "a", "--rest", "--business-file", f)[0] == 6)
    code, out = go("plan", "--dir", "a", "--event", "--business-file", f, "--no-web")
    run = json.loads((tmp / "a/run.json").read_text()) if code == 0 else {"decisions": [], "steps": []}
    got = {x["key"]: x["value"] for x in run["decisions"]}
    check("event: one plan holds the foundation and the rest", code == 0 and run.get("scope") == "event" and len([s for s in run["steps"] if s["stage"] == "auto"]) == 6 and run["approved"] is None, out)
    check("event: what they already answered is carried in their words and never asked again", got.get("price") == "$500 planned, not yet tested" and got.get("goal_90") == "more time" and "Never ask these again" in out, got)
    check("event: a blank in the file is never carried as an answer", not [k for k in ("guarantee", "typical_result", "booking", "retired", "never_claim", "deliverables") if k in got], got)
    code, out = go("next", "--dir", "a")
    check("event: the first step starts at once, with what is known", code == 0 and out.startswith("NEXT  Ideal Client Avatar") and "KNOWN  Price today: $500 planned" in out, out)
    for s in ("ideal-client-avatar", "positioning-messaging", "signature-offer"):
        go("done", "--dir", "a", s, "--status", "drafted", "--outputs", f"autopilot/drafts/{s}.md")
    code, out = go("next", "--dir", "a")
    check("event: there is one stop, the review, and the open questions are asked there together",
          code == 3 and "REVIEW" in out and "Confirm the price. At the event it was: $500 planned" in out and "guarantee:" in out and "free_resource:" in out and "mailing_address:" in out, out)
    check("event: nothing runs past the review without a go-ahead", go("done", "--dir", "a", "offer-page-copy", "--status", "drafted", "--outputs", "autopilot/drafts/x.md")[0] != 0)
    go("decide", "--dir", "a", "--key", "free_resource", "--value", "The five-line cover check")
    code, out = go("approve", "--dir", "a", "--words", "Looks right, go")
    check("event: after the go-ahead it carries on by itself and asks nothing more", code == 0 and "The run can continue" in out and "ASK ONCE" not in out and "Do not ask the member again" in out and "lead-capture" not in out, out)
    check("event: the next step is the offer page", go("next", "--dir", "a")[1].startswith("NEXT  Offer Page Copy"))
    check("event: the report says where the run started", "started from your own answers at the live event" in go("report", "--dir", "a")[1])
    f.write_text(event(tpl, serve=""), encoding="utf-8")
    code, out = go("plan", "--dir", "b", "--event", "--business-file", f)
    check("event: a missing essential is the only thing asked for", code == 2 and "Who I serve" in out and "Core result" not in out and not (tmp / "b/run.json").exists(), out)
    f.write_text(event(tpl).replace(f" ({SEEDED})", ""), encoding="utf-8")
    check("event: a file the owner has reviewed is not an event file", go("plan", "--dir", "c", "--event", "--business-file", f)[0] == 2)
    f.write_text(tpl, encoding="utf-8")
    check("event: a blank file is not an event file", go("plan", "--dir", "c", "--event", "--business-file", f)[0] == 2 and go("gate", "--dir", "c", "--business-file", f)[0] == 6)
    skill = (ROOT / "skills/buildroom-autopilot/SKILL.md").read_text(encoding="utf-8")
    nav = (ROOT / "skills/buildroom-os/SKILL.md").read_text(encoding="utf-8")
    check("event: the skill and the navigator both start it", "Run my plan" in skill and "--event" in skill and "Run my plan" in nav and SEEDED in nav)
