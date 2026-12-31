#!/usr/bin/env python3
"""Autopilot run keeper: the plan, the order, the review gate and the final report.

  autopilot.py preflight BUSINESS_FILE.md
  autopilot.py gate   --dir autopilot [--business-file BUSINESS_FILE.md]     may the rest be drafted yet?
  autopilot.py plan   --dir autopilot --foundation-only --readiness N|none [--thin-ok "the builder's words"] [--no-web]
                                                  "Build my foundation": the foundation, one review, then it stops
  autopilot.py plan   --dir autopilot --rest [--business-file BUSINESS_FILE.md] [--readiness N] [--skip SLUG ...]
                                                  "Run autopilot": the rest, only on an approved foundation
  autopilot.py plan   --dir autopilot --event --business-file BUSINESS_FILE.md [--no-web]
                                                  "Run my plan": a file made from the builder's own answers at a live event.
                                                  No questions first; the foundation, one review, then the rest
  autopilot.py leans  --dir autopilot             steps that lean on something the builder does not have
  autopilot.py decide --dir autopilot --key KEY --value "the builder's answer"
  autopilot.py next   --dir autopilot             the one step to run now, its scope and the standing rules
  autopilot.py done   --dir autopilot SLUG --status drafted|partial|blocked|skipped [--outputs F ...] [--gaps TEXT ...] [--note TEXT] [--redo]
  autopilot.py approve --dir autopilot --words "what the builder said"
  autopilot.py leave-out --dir autopilot SLUG --words "what the builder said"   drop a step whose input they lack
  autopilot.py vault  --dir autopilot --words "what the builder said" [--read NOTE ...] [--scope discovery]
                                                  in an Obsidian vault only: the one yes for the whole run, and the notes it covers
  autopilot.py status --dir autopilot
  autopilot.py report --dir autopilot             the review list, as markdown

The foundation comes first. The rest (offer page, funnel, opt-in page, sales script, follow-up, lead gen) is planned
only when a foundation run in run.json has the builder's go-ahead, or when the Studio File's §2, §3 and §4 are all
provisional or complete from the builder's own sessions. There is no flag that gets around this. A run.json written
before this rule (it has no "scope") carries on as it was.

In an Obsidian vault the look through the builder's notes happens once, at the start, under one yes. `vault` records
it and `next` hands the same notes to every step, so no step asks again. A run with no vault records nothing, and a
run.json with no "vault" in it behaves exactly as before.

It keeps one file, run.json, in the folder it is given. It runs no session itself, goes nowhere online,
and never publishes, sends or spends. Standard library only.
"""
import argparse, json, os, re, sys
from datetime import date
from pathlib import Path

# BEGIN vault policy
"""Embedded in standalone helpers by sync-vault.py. Keep these functions dependency-free."""
import re
from pathlib import Path

SETTING = re.compile(r"^\s*(?:[-*]\s*)?\**\s*(sessions may read my notes|never read|session notes)\s*\**\s*:\s*\**\s*(.*?)\s*$", re.I)


def settings(root):
    out = {"read": "ask", "never": [], "notes": None}
    rules = root / "VAULT.md"
    closed = {"read": "never", "never": [], "notes": "off", "broken": True}  # rules nobody can read: open nothing
    if rules.is_symlink():
        return closed
    try:
        text = rules.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return out
    except (OSError, UnicodeError):
        return closed
    in_code = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = SETTING.match(line)
        if not m:
            if re.match(r"^[\s*#-]*never read\b", line, re.I):
                return closed
            continue
        key, val = m.group(1).lower(), m.group(2).strip().strip("`").strip()
        low = val.lower()
        if key == "sessions may read my notes":
            if low in ("never", "no", "off"):
                out["read"] = "never"
            elif out["read"] != "never":
                out["read"] = "always" if low == "always" else "ask"
        elif key == "never read":
            if not val:
                continue
            for raw in re.split(r"[,;]", val):
                name = raw.strip().strip("`").replace(chr(92), "/").strip("/")
                if name.lower() in ("none", "nothing"):
                    continue
                if not name or ".." in Path(name).parts or any(c in name for c in "*?[]"):
                    return closed
                out["never"].append(Path(name).as_posix())
        elif key == "session notes":
            out["notes"] = "off" if low.startswith(("off", "no", "never")) else "on" if low in ("on", "yes") else None
    return out


def vault_blocked(path, writing=False, work=False):
    """Is this file or folder off limits? Every VAULT.md above it counts, so choosing a subfolder never skips a rule.
    A shortcut (symlink) inside a vault is never followed. A shortcut above the vault is normal (a synced folder such
    as Dropbox can be one), so the rules are read at the real place it leads to.
    work=True is for the builder's own Studio File, drafts and saved place, named by them or made by a session, never
    for looking through notes: "Sessions may read my notes" and "Session notes" are about notes, so they do not count
    there. A folder under "Never read", a shortcut, and rules that cannot be read still block it."""
    import os
    p = Path(os.path.abspath(path))
    inside = False
    for parent in reversed([p, *p.parents]):
        if inside and parent.is_symlink():
            return True
        inside = inside or parent.is_dir() and any((parent / x).exists() or (parent / x).is_symlink() for x in (".obsidian", "VAULT.md"))
    p = Path(os.path.realpath(p))
    for parent in reversed([p, *p.parents]):
        if not parent.is_dir():
            continue
        rule = parent / "VAULT.md"
        if not rule.exists() and not rule.is_symlink():
            continue
        policy = settings(parent)
        if policy.get("broken") or not work and ((writing and policy["notes"] == "off") or (not writing and policy["read"] == "never")):
            return True
        rel = p.relative_to(parent).as_posix().casefold()
        for item in policy["never"]:
            name = item.casefold()
            if name in rel.split("/") or rel == name or rel.startswith(name + "/"):
                return True
    return p.is_file() and p.stat().st_nlink > 1
# END vault policy

# slug, name, the words that start it, mode, why
#   foundation  drafted first, then shown to the builder for review
#   auto        drafted in the run, after the builder approves the foundation
#   needs_you   left out on purpose, with the reason; listed as a next step
#   on_request  a tool the builder reaches for when they need it; not part of a run
TOOLS = [
    ("audience-insight", "Audience Insight", "Find the words my clients actually use", "foundation", "public research; skipped when there is no web access"),
    ("ideal-client-avatar", "Ideal Client Avatar", "Help me build my ideal client avatar", "foundation", ""),
    ("positioning-messaging", "Positioning & Messaging", "Help me position my business", "foundation", ""),
    ("signature-offer", "Signature Offer", "Help me build my signature offer", "foundation", ""),
    ("offer-page-copy", "Offer Page Copy", "Write my offer page", "auto", ""),
    ("funnel-map", "Funnel Map", "Help me map my funnel", "auto", ""),
    ("lead-capture", "Lead Capture", "Help me build my opt-in page", "auto", ""),
    ("sales-script", "Sales Conversations", "Help me with my sales call", "auto", ""),
    ("decision-machine", "Decision Machine", "Build my follow-up system", "auto", ""),
    ("leadgen", "Lead Gen Machine", "Help me get more leads", "auto", ""),
    ("offer-deep-dive", "Offer Deep Dive", "Make my offer a no-brainer", "needs_you", "it is an interview where you do most of the talking, about value, guarantees and numbers that are yours to set"),
    ("linkedin", "LinkedIn Engine", "Build my LinkedIn engine", "needs_you", "it starts from your current profile, your own stories and what you want to be known for"),
    ("social-engine", "Social Engine", "Build my social engine", "needs_you", "it starts from your own stories, photos and what you want to be known for"),
    ("youtube-engine", "YouTube Engine", "Build my YouTube engine", "needs_you", "it starts from the questions your buyers ask you and videos only you can record"),
    ("search-answer-engine", "Search & Answer Engine", "Get found on Google", "needs_you", "it starts from questions only you can answer about where and how you work, and a typical client result"),
    ("local-presence-audit", "Local Presence Audit", "Audit a local business", "needs_you", "it starts from a business that you choose, and what only its owner can tell you"),
    ("never-miss-a-lead", "Never Miss a Lead", "Never miss a lead", "needs_you", "it starts from who replies to a new inquiry and by when, which only the owner can say"),
    ("bring-them-back", "Bring Them Back", "Bring them back", "needs_you", "it starts from a customer list only you hold, and why those people can be contacted"),
    ("customer-care", "Customer Care", "Set up my customer care", "needs_you", "it is built from how you really decided past cases, which only you can tell it"),
    ("cash-check", "Cash Check", "Check my cash", "needs_you", "it needs your bank balance and your bills, which only you can give"),
    ("margin-check", "Margin Check", "Check my margins", "needs_you", "it needs what you pay for what you sell, which only you know"),
    ("idea-lab", "Idea Lab", "Find me a business idea", "needs_you", "it starts from what you have seen and people only you can talk to, and the tests are yours to run"),
    ("compass", "Compass", "Build my compass", "needs_you", "it is an interview about you that only you can answer"),
    ("proof-engine", "Proof Engine", "Capture this win", "needs_you", "it needs a real client win and that client's permission"),
    ("funnel-scorecard", "Funnel Scorecard", "Where is my funnel leaking?", "needs_you", "it needs your real numbers"),
    ("ops-dashboard", "Weekly Ops Dashboard", "What numbers should I be watching every week?", "needs_you", "it needs your real numbers"),
    ("ad-studio", "Ad Studio", "Make me ads", "needs_you", "it spends money on your accounts"),
    ("video-director", "Video Director", "Make me a video", "needs_you", "it uses your face and footage, and paid generation"),
    ("brand-kit", "Brand Kit", "Set up my brand kit", "needs_you", "it starts from the logo and colors you already use, or from your own answers if you have none, so nothing you publish looks machine-made"),
    ("website-design-studio", "Website Design Studio", "Build me a website", "needs_you", "it starts from your own photos and the way you talk about the business"),
    ("company-blueprint", "Company Blueprint", "Build my company blueprint", "needs_you", "it maps who does what in your business, which only you know"),
    ("sop-creator", "SOP Creator", "Help me document my processes", "needs_you", "it documents how you actually do the work"),
    ("hiring-kit", "Hiring Ad + Interview Kit", "Help me hire someone", "needs_you", "it starts from a hiring decision that is yours"),
    ("training-docs", "Team Training Doc Builder", "Help me train my new hire", "needs_you", "it needs your procedures and a hire to train"),
    ("webinar-builder", "Webinar Builder", "Build my webinar", "needs_you", "it needs your stories and a decision to run one"),
    ("event-launcher", "Event Launcher", "Plan my launch", "needs_you", "it needs a date and a decision to launch"),
    ("book-builder", "AI Momentum Labs Book Builder", "Write my book", "needs_you", "it is written from your own stories"),
    ("speaking-engine", "Speaking Engine", "Get me speaking gigs", "needs_you", "it needs your talk and where you are willing to speak"),
    ("boardroom", "C-Suite Boardroom", "Convene the board", "needs_you", "it needs a decision you bring"),
    ("command-day", "Command Day", "Plan my day", "needs_you", "it starts from your own calendar and what you want to get done today"),
    ("os", "AI Momentum Studio Navigator", "What should I work on next?", "on_request", ""),
    ("discovery-engine", "Discovery Engine", "Research my business first", "on_request", ""),
    ("autopilot", "Autopilot", "Run autopilot", "on_request", ""),
    ("copy-engine", "Copy Engine", "Write me ...", "on_request", ""),
    ("brainstorm", "Brainstorm Session", "Let's brainstorm", "on_request", ""),
    ("brainstorm-capture", "Brainstorm Capture", "Capture what we decided", "on_request", ""),
    ("triage", "Triage", "Triage my projects", "on_request", ""),
    ("finish-it", "Finish It", "Finish it", "on_request", ""),
    ("build-it", "Build It", "Build me an app", "on_request", ""),
    ("agent-forge", "Agent Forge", "Make me an agent", "on_request", ""),
    ("obsidian", "Second Brain", "Set up my second brain", "on_request", ""),
    ("source-watcher", "Source Watcher", "Build me a source watcher", "on_request", ""),
    ("continuity", "Continuity System", "Set up the continuity system for this project", "on_request", ""),
]
TOOL = {t[0]: t for t in TOOLS}

# What a run drafts in each session, and what it leaves for the builder. Printed by `next`.
SCOPE = {
    "audience-insight": "Public research only: the words buyers use, each with its source. No interviews.",
    "ideal-client-avatar": "The avatar from what is known. Leave out anything that asks you to imagine clients: no invented complaints, no 'as if you interviewed 50', no testimonial fragments, no revenue or years figures, no imagined scenes (a typical Tuesday, thoughts at 11pm). Guessed phrases go under hypothesis language, never in quotation marks.",
    "positioning-messaging": "Positioning from the avatar and what is already known about the offer: the Business Snapshot (§1), the research and what the builder said at the start, or §3 where the offer is already drafted. Do not send the builder to build the offer first, and do not invent offer details: what is not known is a marked gap. No claims about competitors you have not seen. Taglines and statements are drafts.",
    "signature-offer": "Document the offer as it stands: name, promise, how it runs, phases, deliverables, price, guarantee. Where the positioning is already drafted, the offer agrees with it: the same buyer, the same promise, the same words. Do not set dollar values per deliverable, price tiers, price anchors, cost-of-problem math or new guarantee options. Those are the builder's, in Offer Deep Dive.",
    "offer-page-copy": "The full page as copy. No cost math, no value stack figures, no composite or 'typical' results. Proof only where permission is recorded as yes. Missing proof is a marked gap, not a made-up story.",
    "funnel-map": "The funnel map and the welcome email sequence. Do not write the opt-in page (Lead Capture does) and do not run any CRM build. If the builder has no free resource, there is no opt-in and nobody to welcome: map how people reach them today and how a first call gets booked, write no email sequence, and record the step as partial. Follow-up after a call belongs to Decision Machine.",
    "lead-capture": "The opt-in page copy, the thank-you page and the delivery email. If the free resource does not exist, say so and outline what it would cover; do not write as if it exists. No CRM build, no web application.",
    "sales-script": "The call script and objection answers, using the guarantee wording exactly. No role-play.",
    "decision-machine": "The follow-up after a call and for a no-show only. The welcome sequence belongs to Funnel Map; do not write a second one. No tags built, no CRM build.",
    "leadgen": "One module only: the one that matches where the builder most wants clients from. Record this step as partial and name the module.",
}
# The sessions most builders reach for first after a run.
NEXT_UP = ("brand-kit", "proof-engine", "offer-deep-dive", "compass", "linkedin", "search-answer-engine", "funnel-scorecard")
STATUSES = ("drafted", "partial", "blocked", "skipped")
DONE_OK = ("drafted", "partial")
# The three a run cannot go on without. Audience Insight is helpful, not required.
MUST = ("ideal-client-avatar", "positioning-messaging", "signature-offer")
SNAPSHOT = ("What I do", "Who I serve", "Core result I deliver")
READY_AT = 70
# The sections of the Studio File that are the foundation, and the statuses that count as built.
FOUNDATION_SECTIONS = ((2, "Ideal Client Avatar"), (3, "Signature Offer"), (4, "Positioning & Messaging"))
BUILT = ("provisional", "complete")
BY_HAND = "business-file"
GATE_EXIT = 6
EVENT_EXIT = 7
# How a live event's own app signs §2, §3 and §4: the builder's answers are in them, and nobody has reviewed them yet.
EVENT_BY = re.compile(r"\(discovery answers, not reviewed yet\)", re.I)
# What an event file already answers: decision key, section, the field's label.
EVENT_FACTS = (("price", 1, "Current price"), ("credentials", 1, "Background and credentials"), ("goal_90", 1, "What I want first"),
               ("preferred_source", 1, "Lead sources today"), ("typical_result", 1, "A typical client result"), ("booking", 1, "How someone books or buys"),
               ("never_claim", 1, "Never claim or promise"), ("retired", 1, "Retired lines"), ("deliverables", 3, "Named deliverables"),
               ("guarantee", 3, "Guarantee"))
# What the review asks for in an event run, in one go, instead of questions before the drafting.
EVENT_OPEN = {
    "guarantee": "Do you offer a guarantee? If so, its exact words. (None is written until you say.)",
    "free_resource": "A free resource people can ask for. Show the one you drafted, as a draft, and let them keep it, change it or drop it.",
    "never_claim": "Anything you never want claimed or promised.",
    "credentials_check": "Only if the work needs a license where they are (insurance, law, health, money, building): do they hold it for this offer? Record the answer with the key credentials. Do not guess.",
    "typical_result": "A typical client result, if there is one yet. (None is written until they give one.)",
    "booking": "Your booking link, if you have one.",
    "mailing_address": "The mailing address for the foot of your emails: a street address, a PO box or a registered private mailbox. Marketing email must carry one, and people see it.",
}
WHY_FIRST = ("The offer page, the funnel, the opt-in page, the sales script, the follow-up and the lead gen plan are all written from "
             "the ideal client, the positioning and the offer. Every later draft is only as good as the Studio File it reads.")
DRAFTS = "autopilot/drafts/"
# key: (what it is, whether every later session must be told)
# What a step leans on. When the builder has said there is none, or was never asked, the step would come back
# mostly blank, so the builder is offered the choice to leave it out before the straight run starts.
LEANS_ON = {
    "funnel-map": ("free_resource", "a free resource to offer (without one there is only the path as it stands to map)"),
    "lead-capture": ("free_resource", "a free resource to offer"),
    "decision-machine": ("tools", "the tools you use for email and follow-up"),
    "leadgen": ("preferred_source", "where you most want new clients to come from"),
}
NONE = re.compile(r"\s*((none|no|nothing|n/?a|not yet)( yet| really)?[\s.!]*$|i don'?t (know|have)\b|don'?t (know|have)\b|skip\b)", re.I)
# "I do not have one yet", "No, I don't have one", "Not yet, but I want one": the builder has none, however they put it.
HAS_NONE = re.compile(r"\s*(none|no|nothing|not yet|nope)\b|.{0,25}\b(do not|don'?t|haven'?t|have not) (have|got)\b", re.I)
# Decisions that add up instead of replacing: a second answer never erases the first.
ADDS = ("never_claim", "retired")
DECISIONS = {
    "price": ("Price today", False),
    "guarantee": ("Guarantee, exact wording, or none", True),
    "typical_result": ("A typical client result", False),
    "never_claim": ("Never claim or promise", True),
    "retired": ("Lines never to use", True),
    "booking": ("How someone books or buys", False),
    "tools": ("Email, CRM, website and booking tools", False),
    "free_resource": ("Free resource to offer, or none yet", False),
    "goal_90": ("The one result wanted in the next 90 days", False),
    "preferred_source": ("Where they most want clients from", False),
    "deliverables": ("What a client receives", False),
    "credentials": ("Background and credentials", False),
    "mailing_address": ("Mailing address for the foot of emails", False),
}


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def run_path(d):
    return Path(d) / "run.json"


def load(d):
    p = run_path(d)
    if not p.is_file():
        die(f"No run found in {d}. Start one with: autopilot.py plan --dir {d} --foundation-only --readiness <number or none>")
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        die(f"run.json cannot be read ({e}). Do not start over; fix or restore the file.")


def save(d, run):
    p = run_path(d)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".json.part")
    tmp.write_text(json.dumps(run, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def sections(text):
    """{number: (title, status)} from a Studio File."""
    out = {}
    for m in re.finditer(r"^## (\d+)\. (.+?)\s*$\n+(?:\*\*Status:\*\*\s*([a-z ]+?)\s*·)?", text, re.M):
        out[int(m.group(1))] = (m.group(2), (m.group(3) or "").strip())
    return out


def field(text, label):
    m = re.search(r"^- \*\*" + re.escape(label) + r"[^*]*:\*\*[ \t]*(.*)$", text, re.M)
    v = m.group(1).strip() if m else ""
    return "" if v in ("", "—", "-") or re.fullmatch(r"\[.*\]", v) else v


def cmd_preflight(a):
    p = Path(a.file)
    if not p.is_file():
        die(f"No Studio File at {p}. Say \"I'm new here. Help me get started.\" first.", 2)
    text = p.read_text(encoding="utf-8")
    secs = sections(text)
    missing = [l for l in SNAPSHOT if not field(text, l)]
    print("Studio File sections that matter to a run:")
    for n in (1, 2, 3, 4):
        t, st = secs.get(n, ("missing", "missing"))
        print(f"  §{n} {t}: {st or 'not started'}")
    if missing:
        print("\nNot ready. The Business Snapshot is missing: " + ", ".join(missing) + ".")
        print('Run "Research my business first" (Deep Discovery), or answer the onboarding questions, then come back.')
        sys.exit(2)
    if event_file(p):
        print("\nEVENT  §2, §3 and §4 hold the builder's own answers from a live event, not reviewed yet. No interview is needed: "
              "autopilot.py plan --dir autopilot --event --business-file " + str(p))
        return
    print("\nThe Business Snapshot is filled in, so a run can be planned.")
    print("This check does not say how much is known. If discovery/ledger.json exists, run the Discovery Engine's")
    print("`discover.py ready` on it and give its number to `plan --readiness`. If there is no ledger, say so: `--readiness none`.")
    thin = [n for n in (2, 3, 4) if secs.get(n, ("", ""))[1] in ("", "not started")]
    if thin:
        print(f"§{', §'.join(map(str, thin))} will be drafted from scratch.")
    else:
        print("§2 to §4 hold some content. A run keeps what is there and fills gaps, unless the builder says to redo them.")
    built, missing = by_hand(p)
    if built:
        print("The foundation (§2, §3 and §4) is built, so “Run autopilot” can draft the rest: plan --rest --business-file " + str(p))
    else:
        print("The foundation is not built yet (" + ", ".join(missing) + "). “Build my foundation” comes first: plan --foundation-only. "
              "The rest is never drafted before it.")


def built_by(text):
    """{number: who last set the status line} from a Studio File."""
    return {int(m.group(1)): m.group(2).strip() for m in
            re.finditer(r"^## (\d+)\. .+?\s*$\n+\*\*Status:\*\*[^\n]*?\*\*By:\*\*[ \t]*([^\n]*)$", text, re.M)}


def by_hand(business_file):
    """(built, missing) for the foundation sections of a Studio File. Built means §2, §3 and §4 are all complete, or
    provisional from a session that builds them. What the Discovery Engine seeds into them from research is a running
    start for those sessions, not a foundation the builder has reviewed, so it does not count."""
    p = Path(business_file) if business_file else None
    if not p or not p.is_file():
        return False, [f"§{n} {t}" for n, t in FOUNDATION_SECTIONS]
    text = p.read_text(encoding="utf-8")
    secs, who = sections(text), built_by(text)
    missing = []
    for n, t in FOUNDATION_SECTIONS:
        st = secs.get(n, ("", ""))[1]
        if st == "provisional" and re.search(r"discover", who.get(n, ""), re.I):
            missing.append(f"§{n} {t} (research notes only so far)")
        elif st not in BUILT:
            missing.append(f"§{n} {t}")
    return not missing, missing


def event_file(business_file):
    """The text of a Studio File that a live event's app wrote from the builder's own answers and nobody has reviewed yet, or None."""
    p = Path(business_file) if business_file else None
    if not p or not p.is_file():
        return None
    text = p.read_text(encoding="utf-8")
    secs, who = sections(text), built_by(text)
    seeded = [n for n, _t in FOUNDATION_SECTIONS if secs.get(n, ("", ""))[1] == "provisional" and EVENT_BY.search(who.get(n, ""))]
    built = [n for n, _t in FOUNDATION_SECTIONS if secs.get(n, ("", ""))[1] in BUILT and n not in seeded]
    return text if seeded and not built else None


def section_text(text, n):
    m = re.search(r"^## %d\. .*?(?=^## \d+\. |\Z)" % n, text, re.M | re.S)
    return m.group(0) if m else ""


def event_field(text, n, label):
    """A field of one section, with the colon inside or after the bold label, and a note in brackets between them."""
    m = re.search(r"^- \*\*" + re.escape(label) + r"[^*\n]*?:?\*\*(?:[ \t]*\([^\n]*?\))?:?(?:\*\*)?[ \t]*(.*)$", section_text(text, n), re.M)
    v = re.sub(r"\s*\[(reviewed )?draft\]", "", m.group(1)).strip() if m else ""
    return "" if re.fullmatch(r"[\s—·:$-]*|\[.*\]", v) else v


def event_facts(text):
    """[(decision key, the builder's answer)] from an event file. A tag, or a list of blanks, is never carried as an answer."""
    out = []
    for key, n, label in EVENT_FACTS:
        v = event_field(text, n, label)
        if v:
            out.append((key, v))
    return out


def plan_event(a):
    """A run from an event file: the foundation and the rest in one plan, the review between them, and no questions before it."""
    if run_path(a.dir).is_file():
        die(f"A run already exists in {a.dir}. Use 'next' to carry on, or move that folder aside to start a new one.")
    text = event_file(a.business_file)
    if not text:
        die("This is not a file from a live event waiting for its first run: §2, §3 and §4 must carry the event's answers, not reviewed yet. "
            "Use --foundation-only, or run 'gate' to see where the foundation stands.", 2)
    missing = [l for l in SNAPSHOT if not field(text, l)]
    if missing:
        die("The event file has no answer for: " + ", ".join(missing) + ". Ask the builder only for that, write it into §1, and plan again.", 2)
    steps = []
    for slug, _n, _p, mode, _w in TOOLS:
        if mode == "foundation":
            st = {"slug": slug, "stage": mode, "status": "pending"}
            if slug == "audience-insight" and a.no_web:
                st.update(status="skipped", note="no web access in this session")
            steps.append(st)
    today = date.today().isoformat()
    run = {"started": today, "readiness": "event", "thin_ok": None, "scope": "event", "approved": None,
           "decisions": [{"key": k, "value": v, "date": today, "source": "event"} for k, v in event_facts(text)], "steps": steps + rest_steps([])}
    save(a.dir, run)
    print(f"Plan saved to {run_path(a.dir)}, from the builder's own answers at the event.\n")
    show(run, a.dir)
    print("\nALREADY ANSWERED at the event. Never ask these again; show them on the review:")
    for x in run["decisions"]:
        print(f"  - {DECISIONS[x['key']][0]}: {x['value']}")
    print("\nAsk nothing now. Run 'next' and draft the foundation. What is still open goes on the one review.")


def open_items(run):
    """What an event run still needs from the builder, asked once, on the review."""
    have = {x["key"] for x in run.get("decisions", [])}
    price = next((x["value"] for x in run.get("decisions", []) if x["key"] == "price"), None)
    first = [("price", f"Confirm the price. At the event it was: {price}" if price else "The price today.")]
    return first + [(k, t) for k, t in EVENT_OPEN.items() if k not in have]


def foundation_state(d, business_file=None):
    """Where the foundation stands: (state, detail).
      running   a run that already covers the rest, or one written before the foundation rule: carry on with 'next'
      approved  a foundation run the builder has approved: the rest may be added to it
      waiting   a foundation run that is not approved yet
      by_hand   no run, and §2, §3 and §4 of the Studio File are built
      missing   no run and no built foundation
    """
    if run_path(d).is_file():
        run = load(d)
        if run.get("scope") != "foundation":
            return "running", run
        return ("approved" if run.get("approved") else "waiting"), run
    ok, missing = by_hand(business_file)
    return ("by_hand", None) if ok else ("missing", missing)


def refuse_rest(d, state, detail):
    if state == "waiting":
        die("FOUNDATION FIRST  The foundation in this run has not been approved yet. Carry on with 'next': finish the foundation, show the "
            "builder the review, and record their go-ahead with 'approve'. Nothing else is drafted until then.", GATE_EXIT)
    die("FOUNDATION FIRST  There is no approved foundation yet"
        + (": not built in the Studio File: " + ", ".join(detail) + "." if detail else ".")
        + " " + WHY_FIRST + " Tell the builder this plainly and offer to start “Build my foundation” now. On a yes: "
        f"autopilot.py plan --dir {d} --foundation-only --readiness <number or none>. "
        "Nothing gets around this: the rest is never drafted on a missing foundation.", GATE_EXIT)


def cmd_gate(a):
    state, detail = foundation_state(a.dir, a.business_file)
    if state == "missing" and event_file(a.business_file):
        print("EVENT  This file holds the builder's own answers from a live event, and nobody has reviewed them yet. Do not interview the builder and do not "
              f"research from scratch. Start now: autopilot.py plan --dir {a.dir} --event --business-file {a.business_file}")
        sys.exit(EVENT_EXIT)
    if state == "running":
        print("RUNNING  A run is already in progress in this folder. Carry on with 'next'.")
    elif state == "approved":
        print(f"READY  The builder approved the foundation on {detail['approved']['date']}. The rest can be planned: autopilot.py plan --dir {a.dir} --rest")
    elif state == "by_hand":
        print("READY  §2, §3 and §4 of the Studio File are built, from the builder's own sessions. The rest can be planned: "
              f"autopilot.py plan --dir {a.dir} --rest --business-file {a.business_file}")
    else:
        refuse_rest(a.dir, state, detail)


def rest_steps(skip):
    out = []
    for slug, _n, _p, mode, _w in TOOLS:
        if mode == "auto":
            st = {"slug": slug, "stage": mode, "status": "pending"}
            if slug in skip:
                st.update(status="skipped", note="left out at the builder's request")
            out.append(st)
    return out


def ask_thin(run, d):
    thin = thin_steps(run)
    if thin and run.get("scope") == "event":
        # The review already asked. Nothing is asked twice: these are drafted as far as they honestly go, with the gap marked.
        print("\nNOTE  Do not ask the builder again. These lean on something they do not have yet, so draft what stands without it, mark the gap, and record them as partial:")
        for slug, need in thin:
            print(f"  - {TOOL[slug][1]} ({slug}): {need}")
        return thin
    if thin:
        print("\nASK ONCE, before going on. These steps lean on something the builder does not have yet and would come back mostly blank:")
        for slug, need in thin:
            print(f"  - {TOOL[slug][1]} ({slug}): needs {need}")
        print("Ask the builder whether to run them anyway or leave them out. To leave one out: "
              f"autopilot.py leave-out --dir {d} SLUG --words \"what they said\". This is the last question of the run.")
    return thin


def plan_rest(a):
    """The rest of the build, only on an approved foundation."""
    bad = [s for s in a.skip if s not in TOOL or TOOL[s][3] != "auto"]
    if bad:
        die("Cannot skip (not part of the rest of the build): " + ", ".join(bad)
            + ". The ideal client, the positioning and the offer cannot be skipped. Everything after is built on them.")
    state, detail = foundation_state(a.dir, a.business_file)
    if state == "running":
        die(f"A run already exists in {a.dir}. Use 'next' to carry on, or move that folder aside to start a new one.")
    if state in ("waiting", "missing"):
        refuse_rest(a.dir, state, detail)
    if state == "approved":
        run = detail
        run["scope"] = "full"
        run["steps"] += rest_steps(a.skip)
        save(a.dir, run)
        print(f"The rest of the build is added to {run_path(a.dir)}, on the foundation the builder approved on {run['approved']['date']}.\n")
        show(run, a.dir)
        ask_thin(run, a.dir)
        return
    r = str(a.readiness if a.readiness is not None else "by hand").strip().lower()
    if r not in ("by hand", "none") and not (r.isdigit() and 0 <= int(r) <= 100):
        die("--readiness is the number from the Discovery Engine's `discover.py ready` (0 to 100). Leave it out when there is no discovery ledger.")
    run = {"started": date.today().isoformat(), "readiness": "by hand" if r == "none" else r, "thin_ok": None, "scope": "rest",
           "approved": {"date": date.today().isoformat(), "words": "", "source": BY_HAND}, "decisions": [], "steps": rest_steps(a.skip)}
    save(a.dir, run)
    print(f"Plan saved to {run_path(a.dir)}, on the foundation already built in the Studio File.\n")
    show(run, a.dir)
    print("\nRecord what the builder tells you and what the file already answers with 'decide', then run "
          f"autopilot.py leans --dir {a.dir} before the first step.")


def cmd_plan(a):
    if a.event:
        if a.foundation_only or a.rest:
            die("Choose one: --event, --foundation-only or --rest.")
        return plan_event(a)
    if not a.foundation_only:
        return plan_rest(a)
    if a.rest:
        die("Choose one: --foundation-only (the foundation, then one review) or --rest (the rest, on an approved foundation).")
    if run_path(a.dir).is_file():
        die(f"A run already exists in {a.dir}. Use 'next' to carry on, or move that folder aside to start a new one.")
    if set(a.skip) & set(MUST):
        die("The ideal client, the positioning and the offer cannot be skipped. Everything after is built on them.")
    bad = [s for s in a.skip if s not in TOOL or TOOL[s][3] != "foundation"]
    if bad:
        die("Cannot skip (not part of a foundation run): " + ", ".join(bad))
    if a.readiness is None:
        die("--readiness is the number from the Discovery Engine's `discover.py ready` (0 to 100), or 'none' when there is no discovery ledger.")
    r = str(a.readiness).strip().lower()
    if r != "none" and not (r.isdigit() and 0 <= int(r) <= 100):
        die("--readiness is the number from the Discovery Engine's `discover.py ready` (0 to 100), or 'none' when there is no discovery ledger.")
    thin_ok = (a.thin_ok or "").strip()
    if (r == "none" or int(r) < READY_AT) and len(thin_ok) < 2:
        why = "There is no discovery ledger, so nobody knows how much is known." if r == "none" else f"Readiness is {r} out of 100, below {READY_AT}."
        die(why + " A run now would be mostly blanks and guesses. Tell the builder, and offer: "
            + ("research first, as the foundation run's first step (the Discovery Engine session: \"Research my business first\" if they have files worth reading, "
               "or the short interview, \"Interview me about my business\", about ten minutes), "
               if r == "none" else "answer the questions Discovery still has (only if `discover.py ready` names some), run the one session it names by hand, ")
            + "or go ahead anyway. If they choose to go ahead, "
            "record their words with --thin-ok. Words that are not a clear choice to go ahead (\"I don't know\", \"skip that\") are not one.", 5)
    if thin_ok and (NONE.match(thin_ok) or not re.search(r"\b(yes|yep|yeah|go|ahead|anyway|run it|proceed|do it|start|continue)\b", thin_ok, re.I)
                    or re.search(r"\b(ask me|not sure|maybe|what does)\b", thin_ok, re.I)):
        die(f"“{thin_ok}” is not a choice to go ahead. Do not start a run on it.", 5)
    steps = []
    for slug, _n, _p, mode, _w in TOOLS:
        if mode != "foundation":
            continue
        st = {"slug": slug, "stage": mode, "status": "pending"}
        if slug in a.skip:
            st.update(status="skipped", note="left out at the builder's request")
        elif slug == "audience-insight" and a.no_web:
            st.update(status="skipped", note="no web access in this session")
        steps.append(st)
    run = {"started": date.today().isoformat(), "readiness": r, "thin_ok": thin_ok or None, "scope": "foundation", "approved": None, "decisions": [], "steps": steps}
    save(a.dir, run)
    print(f"Plan saved to {run_path(a.dir)}.\n")
    show(run, a.dir)


def hand_built(run):
    return bool(run.get("approved")) and run["approved"].get("source") == BY_HAND


def show(run, d):
    r = run.get("readiness")
    if r != "by hand":
        print("Readiness: " + ("the builder's own answers from the live event" if r == "event" else "no discovery was run" if r == "none" else f"{r} out of 100")
              + (f" (the builder chose to go ahead: “{run['thin_ok']}”)" if run.get("thin_ok") else ""))
    for stage, title in (("foundation", "First, the foundation (then you review it)"), ("auto", "Then, straight through")):
        rows = [s for s in run["steps"] if s["stage"] == stage]
        if not rows:
            continue
        print(title + ":")
        for s in rows:
            print(f"  [{s['status']:>7}] {TOOL[s['slug']][1]}" + (f"  ({s['note']})" if s.get("note") else ""))
    if hand_built(run):
        print("Foundation: already built in the Studio File (§2, §3 and §4), from the builder's own sessions.")
    else:
        print("Review: " + (f"approved {run['approved']['date']}" if run.get("approved") else "not yet"))
    for line in vault_lines(run, d):
        print("Vault: " + line)
    if run.get("scope") == "foundation":
        print("This is a foundation run. It stops after the review. The rest is drafted when the builder says “Run autopilot”.")


VAULT_CAP = 20  # notes one run may read from the builder's vault, under one yes


def vault_lines(run, d):
    """What every step is told about the builder's vault. Nothing at all when the run recorded no vault look. The builder's
    rules are read again each time: a note put off limits since the yes is never handed on."""
    v = run.get("vault")
    if not v:
        return []
    if v.get("scope") == "discovery":
        return [f"The builder agreed what may be read in the Discovery Engine session ({v['date']}: {said(v['words']).rstrip('.')}). "
                "Work from discovery/ledger.json. Open no other note and do not ask again."]
    if not v.get("read"):
        return [f"The builder said no to reading their notes ({v['date']}: {said(v['words']).rstrip('.')}). Open no note and do not ask again."]
    root = Path(d).absolute().parent
    closed = [n for n in v["read"] if vault_blocked(root / n)]
    if closed:
        rest = [n for n in v["read"] if n not in closed]
        return ["VAULT.md has changed since the builder's yes, and these notes are off limits now. Do not open them: " + "; ".join(closed)
                + (". Use only: " + "; ".join(rest) if rest else ". Open no other note, and work from the Studio File")]
    return [f"Read once at the start with the builder's yes ({v['date']}: {said(v['words']).rstrip('.')}). Use only these notes, tag what you take "
            "from one [file: path], and do not ask again: " + "; ".join(v["read"])]


def cmd_vault(a):
    run = load(a.dir)
    if run.get("vault"):
        print("Already recorded for this run. Do not ask the builder again:")
        for line in vault_lines(run, a.dir):
            print("VAULT  " + line)
        return
    words = (a.words or "").strip()
    if len(words) < 2:
        die("Record what the builder actually said (--words). Whether their notes are read is theirs to decide.")
    notes = list(dict.fromkeys(str(n).replace("\\", "/").strip() for n in (a.read or []) if str(n).strip()))
    if a.scope == "discovery" and notes:
        die("--scope discovery means the Discovery Engine session's own agreement covers the reading. Leave --read out.")
    bad = [n for n in notes if n.startswith(("/", "~")) or ".." in n.split("/") or re.match(r"^[A-Za-z]:", n)]
    if bad:
        die("Name each note by its path inside the vault folder: " + ", ".join(bad))
    closed = [n for n in notes if vault_blocked(Path(a.dir).absolute().parent / n)]
    if closed:
        die("The builder's VAULT.md puts these notes off limits, so they cannot be on the list: " + ", ".join(closed) + ". Record the rest without them.")
    if len(notes) > VAULT_CAP:
        die(f"A run reads {VAULT_CAP} notes at most. {len(notes)} were named. Keep the most useful {VAULT_CAP}.")
    run["vault"] = {"date": date.today().isoformat(), "words": words, "read": notes}
    if a.scope:
        run["vault"]["scope"] = a.scope
    save(a.dir, run)
    print("Recorded once for the whole run. Every step is handed this, and none asks again:")
    for line in vault_lines(run, a.dir):
        print("VAULT  " + line)


def pending(run, stage):
    return [s for s in run["steps"] if s["stage"] == stage and s["status"] == "pending"]


def standing(run):
    """What every session in the run must be told. These are the builder's rules, in their words."""
    out = []
    for dct in run.get("decisions", []):
        if DECISIONS[dct["key"]][1] and not (dct["key"] in ADDS and NONE.match(dct["value"])):
            out.append(f"{DECISIONS[dct['key']][0]}: {dct['value']}")
    return out


def known(run):
    """Everything else the builder said at the start, so each session works from it instead of leaving a blank."""
    return [f"{DECISIONS[x['key']][0]}: {x['value']}" for x in run.get("decisions", []) if not DECISIONS[x["key"]][1]]


def said(words):
    """The builder's words in quotation marks, closed with one full stop however they ended."""
    w = str(words).strip()
    return f"“{w}”" + ("" if w[-1:] in ".!?" else ".")


def thin_steps(run):
    """Pending steps whose main input the builder does not have yet."""
    dec = {x["key"]: x["value"] for x in run.get("decisions", [])}
    out = []
    for s in pending(run, "auto"):
        need = LEANS_ON.get(s["slug"])
        if need and (need[0] not in dec or NONE.match(dec[need[0]]) or HAS_NONE.match(dec[need[0]])):
            out.append((s["slug"], need[1]))
    return out


def cmd_decide(a):
    run = load(a.dir)
    if a.key not in DECISIONS:
        die("Unknown key. Use one of: " + ", ".join(DECISIONS))
    val = (a.value or "").strip()
    if not val:
        die("Record what the builder actually said (--value). If they skipped the question, record nothing.")
    run.setdefault("decisions", [])
    before = [x["value"] for x in run["decisions"] if x["key"] == a.key]
    if a.key in ADDS and before and not NONE.match(before[0]) and before[0].lower() not in val.lower():
        val = before[0] if val.lower() in before[0].lower() else before[0].rstrip("; ") + "; " + val
    run["decisions"] = [x for x in run["decisions"] if x["key"] != a.key] + [{"key": a.key, "value": val, "date": date.today().isoformat()}]
    save(a.dir, run)
    print(f"Recorded: {DECISIONS[a.key][0]}." + (f" Now: {val}" if a.key in ADDS else ""))


def cmd_next(a):
    run = load(a.dir)

    def announce(s, stage):
        print(f"NEXT  {TOOL[s['slug']][1]}  (studio-{s['slug']})  stage: {stage}")
        print("SCOPE  " + SCOPE[s["slug"]])
        print(f"SAVE  every document under {DRAFTS}")
        for line in standing(run):
            print("RULE  " + line)
        for line in known(run):
            print("KNOWN  " + line)
        for line in vault_lines(run, a.dir):
            print("VAULT  " + line)

    f = pending(run, "foundation")
    if f:
        return announce(f[0], "foundation")
    stuck = [s["slug"] for s in run["steps"] if s["slug"] in MUST and s["status"] not in DONE_OK]
    if stuck:
        print("STOP  The foundation is not complete: " + ", ".join(TOOL[s][1] for s in stuck)
              + ". Tell the builder what is missing and ask for it. Do not go on without it.")
        sys.exit(4)
    if not run.get("approved"):
        part = [TOOL[s["slug"]][1] for s in run["steps"] if s["slug"] in MUST and s["status"] == "partial"]
        if len(part) >= 2:
            print(f"NOTE  {len(part)} of the 3 foundation sessions are only partly drafted ({', '.join(part)}). Say so when you show the page, "
                  "and offer the builder the choice to stop here and run the Ideal Client Avatar session by hand instead of going on.")
        if run.get("scope") == "event" and open_items(run):
            print("OPEN  Ask these on the review, together, once. Any they skip stays blank and is never guessed:")
            for k, t in open_items(run):
                print(f"  - {k}: {t}")
        print("REVIEW  The foundation is drafted. Build the Foundation Reveal, show it to the builder, apply their changes, "
              "and record their go-ahead with 'approve'. Nothing else runs until then.")
        sys.exit(3)
    r = pending(run, "auto")
    if r:
        return announce(r[0], "run")
    if run.get("scope") == "foundation":
        print("DONE  The foundation run is finished: the builder approved it. If you have not yet, write §2, §3 and §4 of the Studio File "
              "from foundation.json, then close: the foundation is in the Studio File, and the rest is drafted whenever the builder says "
              f"“Run autopilot” (autopilot.py plan --dir {a.dir} --rest).")
        return
    print("DONE  Every step is finished. Run 'report', build the Your Build page, and give both to the builder.")


def cmd_done(a):
    run = load(a.dir)
    todo = pending(run, "foundation") or (pending(run, "auto") if run.get("approved") else [])
    if a.redo:
        # A step drafted again, for example after the builder's review changed it. Its record is replaced.
        todo = [s for s in run["steps"] if s["slug"] == a.slug and s["status"] in DONE_OK + ("blocked",)]
        if not todo:
            die(f"--redo replaces the record of a step already finished. {a.slug} has not been finished.")
    if not todo:
        die("Nothing is waiting. If the foundation is drafted, the builder has to review it first. To record a step again after redrafting it, add --redo.")
    if todo[0]["slug"] != a.slug:
        die(f"Out of order. The step to finish now is {todo[0]['slug']}, not {a.slug}.")
    outs = [str(o).replace("\\", "/") for o in (a.outputs or [])]
    if a.status in DONE_OK and not outs:
        die(f"A {a.status} step must name what it produced (--outputs).")
    wrong = [o for o in outs if not o.startswith(DRAFTS) or ".." in o.split("/")]
    if wrong:
        die(f"A run saves every document under {DRAFTS} so drafts are never mistaken for the builder's own files. Move: " + ", ".join(wrong))
    if a.status in ("partial", "blocked", "skipped") and not (a.note or "").strip():
        die(f"A {a.status} step must say why (--note)." + (" For partial: what was drafted and what was not." if a.status == "partial" else ""))
    if a.status == "skipped" and a.slug in MUST:
        die("The ideal client, the positioning and the offer cannot be skipped.")
    s = todo[0]
    s.update(status=a.status, outputs=outs, gaps=a.gaps or [], note=(a.note or "").strip(), finished=date.today().isoformat())
    save(a.dir, run)
    print(f"Recorded: {TOOL[a.slug][1]} is {a.status}.")


def cmd_approve(a):
    run = load(a.dir)
    if hand_built(run):
        die("This run started from a foundation already built in the Studio File, so there is nothing to approve.")
    if pending(run, "foundation") or any(s["slug"] in MUST and s["status"] not in DONE_OK for s in run["steps"]):
        die("The foundation is not fully drafted yet, so there is nothing to approve.")
    words = (a.words or "").strip()
    if len(words) < 2:
        die("Record what the builder actually said (--words). Their go-ahead is theirs to give.")
    run["approved"] = {"date": date.today().isoformat(), "words": words}
    save(a.dir, run)
    if run.get("scope") == "foundation":
        print("Recorded the builder's go-ahead. The foundation is approved, and this run stops here. Write §2, §3 and §4 of the Studio File now. "
              f"The rest is drafted when the builder says “Run autopilot”: autopilot.py plan --dir {a.dir} --rest")
        return
    print("Recorded the builder's go-ahead. The run can continue.")
    ask_thin(run, a.dir)


def cmd_leans(a):
    run = load(a.dir)
    if not ask_thin(run, a.dir):
        print("Nothing to ask. Every step still waiting has what it leans on.")


def cmd_leave_out(a):
    run = load(a.dir)
    s = next((s for s in pending(run, "auto") if s["slug"] == a.slug), None)
    if a.slug not in TOOL:
        die(f"Unknown step “{a.slug}”. The steps still waiting are: " + ", ".join(x["slug"] for x in pending(run, "auto")) + ".")
    if not s:
        die(f"{a.slug} is not a step still waiting in the straight run. The ideal client, the positioning and the offer cannot be left out.")
    words = (a.words or "").strip()
    if len(words) < 2:
        die("Record what the builder actually said (--words). Leaving a step out is their choice.")
    need = LEANS_ON.get(a.slug)
    s.update(status="skipped", note=f"left out at your request ({said(words).rstrip('.')})" + (f": it needs {need[1]}" if need else ""), finished=date.today().isoformat())
    save(a.dir, run)
    print(f"Recorded: {TOOL[a.slug][1]} is left out of this run. It is listed in the report with the sentence that starts it.")


def cmd_status(a):
    show(load(a.dir), a.dir)


def rollup(run):
    """Gaps that come up in more than one draft, most repeated first: the few answers that unlock the most."""
    seen = {}
    for s in run["steps"]:
        for g in s.get("gaps") or []:
            k = re.sub(r"[^a-z0-9 ]", "", str(g).lower()).strip()
            if k:
                e = seen.setdefault(k, {"text": str(g), "in": []})
                if TOOL[s["slug"]][1] not in e["in"]:
                    e["in"].append(TOOL[s["slug"]][1])
    # Most repeated first. Ties keep the order they came up in, so a gap in the foundation leads.
    return sorted(seen.values(), key=lambda e: -len(e["in"]))


def cmd_report(a):
    run = load(a.dir)
    by = {st: [s for s in run["steps"] if s["status"] == st] for st in ("drafted", "partial", "blocked", "skipped", "pending")}
    r = run.get("readiness")
    out = ["# Your Autopilot run", "", f"Started {run['started']}."
           + ("" if r == "by hand" else " It started from your own answers at the live event." if r == "event" else " No discovery was run first." if r == "none" else f" Readiness when it started: {r} out of 100.")
           + (f" You chose to go ahead: {said(run['thin_ok'])}" if run.get("thin_ok") else ""),
           ("Your foundation was already in your Studio File (§2, §3 and §4), from your own sessions, so this run started from it." if hand_built(run)
            else f"You approved the foundation on {run['approved']['date']}: {said(run['approved']['words'])}" if run.get("approved") else "The foundation has not been approved yet."), ""]
    if run.get("scope") == "foundation":
        out += ["This was a foundation run. It stops after your review. Say “Run autopilot” when you want the rest drafted.", ""]
    out += ["Everything below is a draft for you to review. Nothing was published, sent or paid for.", ""]
    top = rollup(run)
    if top:
        out += ["## What to do first", "", "These are asked for most across your drafts. Answering them improves several at once.", ""]
        out += [f"{i}. {e['text']}" + (f" (needed by {', '.join(e['in'])})" if len(e["in"]) > 1 else f" (needed by {e['in'][0]})") for i, e in enumerate(top[:5], 1)]
        out += ["", "Then read each draft, fix anything that does not sound like you, and publish only what you have checked.", ""]
    else:
        out += ["## What to do first", "", "1. Read the drafts and fix anything that does not sound like you.", "2. Publish only what you have checked.", ""]
    v = run.get("vault")
    if v:
        out += ["## Your vault", "", f"You were asked once, on {v['date']}, and said: {said(v['words'])}"]
        out += (["The reading you agreed to in the research step was used. No other note was opened."] if v.get("scope") == "discovery"
                else ["These notes were read, and no others:"] + [f"- {n}" for n in v["read"]] if v.get("read") else ["No note was opened."]) + [""]
    if run.get("decisions"):
        out += ["## What you told me", ""] + [f"- **{DECISIONS[x['key']][0]}:** {x['value']}" for x in run["decisions"]] + [""]
    for st, title in (("drafted", "Drafted for you"), ("partial", "Partly drafted")):
        if by[st]:
            out += [f"## {title}", ""]
            for s in by[st]:
                out.append(f"### {TOOL[s['slug']][1]}")
                out += [f"- Saved as: {o}" for o in s.get("outputs", [])]
                out += [f"- Still needs you: {g}" for g in s.get("gaps", [])]
                if s.get("note"):
                    out.append(f"- {'What was and was not drafted' if st == 'partial' else 'Note'}: {s['note']}")
                out.append("")
    if by["blocked"]:
        out += ["## Could not be drafted", ""] + [f"- **{TOOL[s['slug']][1]}:** {s['note']} To run it yourself, say “{TOOL[s['slug']][2]}”." for s in by["blocked"]] + [""]
    if by["skipped"]:
        out += ["## Left out", ""] + [f"- **{TOOL[s['slug']][1]}:** {s.get('note', '')}. To run it yourself later, say “{TOOL[s['slug']][2]}”." for s in by["skipped"]] + [""]
    if by["pending"]:
        out += ["## Not reached yet", ""] + [f"- {TOOL[s['slug']][1]}" for s in by["pending"]] + ["", "Say “Run autopilot” to carry on from here.", ""]
    needs = [t for t in TOOLS if t[3] == "needs_you"]
    out += ["## Needs you, so it was not run", "", "These depend on something only you have. Each one is a session you start with one sentence. Most builders reach for these first:", ""]
    out += [f"- **{t[1]}:** {t[4]}. Say “{t[2]}”." for t in needs if t[0] in NEXT_UP]
    out += ["", "The rest, for when you need them. Not all of them will fit your business; pick what does.", ""]
    out += [f"- **{t[1]}:** {t[4]}. Say “{t[2]}”." for t in needs if t[0] not in NEXT_UP]
    print("\n".join(out))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("preflight"); p.add_argument("file"); p.set_defaults(fn=cmd_preflight)
    p = sub.add_parser("gate"); p.add_argument("--dir", required=True); p.add_argument("--business-file"); p.set_defaults(fn=cmd_gate)
    p = sub.add_parser("plan"); p.add_argument("--dir", required=True); p.add_argument("--readiness")
    p.add_argument("--foundation-only", action="store_true"); p.add_argument("--rest", action="store_true"); p.add_argument("--event", action="store_true"); p.add_argument("--business-file")
    p.add_argument("--thin-ok"); p.add_argument("--skip", nargs="*", default=[]); p.add_argument("--no-web", action="store_true"); p.set_defaults(fn=cmd_plan)
    p = sub.add_parser("decide"); p.add_argument("--dir", required=True); p.add_argument("--key", required=True); p.add_argument("--value"); p.set_defaults(fn=cmd_decide)
    for name, fn in (("next", cmd_next), ("status", cmd_status), ("report", cmd_report), ("leans", cmd_leans)):
        p = sub.add_parser(name); p.add_argument("--dir", required=True); p.set_defaults(fn=fn)
    p = sub.add_parser("done"); p.add_argument("--dir", required=True); p.add_argument("slug"); p.add_argument("--status", required=True, choices=STATUSES)
    p.add_argument("--outputs", nargs="*"); p.add_argument("--gaps", nargs="*"); p.add_argument("--note"); p.add_argument("--redo", action="store_true"); p.set_defaults(fn=cmd_done)
    p = sub.add_parser("leave-out"); p.add_argument("--dir", required=True); p.add_argument("slug"); p.add_argument("--words"); p.set_defaults(fn=cmd_leave_out)
    p = sub.add_parser("approve"); p.add_argument("--dir", required=True); p.add_argument("--words"); p.set_defaults(fn=cmd_approve)
    p = sub.add_parser("vault"); p.add_argument("--dir", required=True); p.add_argument("--words"); p.add_argument("--read", nargs="*")
    p.add_argument("--scope", choices=["discovery"]); p.set_defaults(fn=cmd_vault)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
