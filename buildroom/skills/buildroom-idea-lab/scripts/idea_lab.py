#!/usr/bin/env python3
"""Build Room OS Idea Lab: compare business ideas honestly and test one before building it.

    idea_lab.py new [--folder IdeaLab] --name "Founder name"
    idea_lab.py check IdeaLab/lab.json        what must change, what to look at, and the one next step
    idea_lab.py sheet IdeaLab/lab.json        IdeaLab/Idea_Lab.html: the ideas side by side, the choice, the tests
    idea_lab.py ready IdeaLab/lab.json        is there enough evidence to write a build brief, and is the brief complete
    idea_lab.py catalog                       the ten scoring questions, the six tests and the evidence labels

It keeps a record and does sums. It never goes online, never contacts anyone and never forecasts money.
A score compares ideas with each other. Passing a test means only that the next small test is worth running.
"""
import argparse, html, json, re, sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE.parent / "assets" / "lab.json").read_text(encoding="utf-8"))
LABELS, CLAIMS = SPEC["labels"], [c[0] for c in SPEC["claims"]]
CRIT, GATES, BRIEF = SPEC["criteria"], SPEC["gates"], SPEC["brief"]
IDEA_FIELDS = ["name"] + CLAIMS + ["why_ai", "founder_advantage", "risks", "cheapest_test"]
LEFTOVER = re.compile(r"\[[^\]]*\]|\{[^}]*\}|\bTBD\b|lorem ipsum|\bXX+\b", re.I)
DASH = re.compile("[–—]")
PROMISE = re.compile(r"\bguarantee[ds]?\b|\$ ?\d[\d,.]* ?(?:k|m|million|billion)\b.{0,40}\b(?:exit|a (?:month|year)|per (?:month|year)|revenue|income)\b|\b(?:exit|revenue|income)\b.{0,30}\$ ?\d[\d,.]* ?(?:k|m|million|billion)\b"
                     r"|\bpassive income\b|\bget rich\b|\bcan(?:not|'t) fail\b|\bsure thing\b|\bwill (?:make|earn) (?:you )?\$|\brisk[- ]free\b|\bovernight success\b", re.I)
EMPTY_AI = re.compile(r"^\W*(?:it uses|uses|using|because of|powered by|with)?\W*(?:the )?(?:latest|newest|cutting[- ]edge|advanced|modern)?\W*(?:ai|a\.i\.|gpt|chatgpt|llms?|artificial intelligence)\W*$", re.I)
COMPLIMENT = re.compile(r"\b(?:cool|great|nice|love(?:d)? (?:it|the idea)|good luck|interesting|sounds good)\b", re.I)


def load(path):
    try:
        kit = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"Cannot read {path}: {e}")
    if not isinstance(kit, dict):
        sys.exit(f"{path} is not an Idea Lab file.")
    return kit


def blank_idea():
    return {**{f: "" for f in IDEA_FIELDS}, "basis": {c: "hypothesis" for c in CLAIMS}, "sources": {}, "scores": {}}


def cmd_new(a):
    folder = Path(a.folder)
    path = folder / "lab.json"
    if path.exists():
        sys.exit(f"{path} already exists. Open it, or choose another --folder.")
    folder.mkdir(parents=True, exist_ok=True)
    kit = {"version": SPEC["version"], "started": date.today().isoformat(),
           "founder": {"name": a.name.strip(), "experience": "", "strengths": "", "constraints": "", "hours_per_week": "", "budget": "",
                       "people_they_can_reach": "", "problems_seen": ""},
           "ideas": [],
           "chosen": {"idea": "", "reason": "", "riskiest_assumption": "", "cheapest_test": "", "stop_if": ""},
           "tests": {"access": {"done": False, "customer": "", "people": 0, "how": ""},
                     "interviews": [],
                     "demand": {"done": False, "what_was_shown": "", "where": "", "shown_to": 0, "acted": 0, "what_counted_as_acting": ""},
                     "delivered": {"done": False, "people": 0, "good_results": 0, "hours_each": "", "what_went_wrong": ""},
                     "price": {"done": False, "price_shown": "", "asked": 0, "committed": 0, "anyone_charged": False, "they_agreed_to_be_charged": False},
                     "prototype": {"done": False, "people": 0, "finished_unaided": 0, "where_they_got_stuck": ""}},
           "decision": {"call": "unknown", "reason": ""},
           "brief": {k: ([] if kind == "list" else "") for k, _, kind in BRIEF}}
    path.write_text(json.dumps(kit, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Started {path}.\nNext: the founder's experience, who they can reach, and the problems they have seen with their own eyes. "
          "Then three to five ideas, each scored.\nAn idea template:\n" + json.dumps(blank_idea(), indent=1))


def txt(v):
    return str(v or "").strip()


def total(idea):
    s = idea.get("scores") or {}
    return sum(s[c["id"]] for c in CRIT if isinstance(s.get(c["id"]), int) and not isinstance(s.get(c["id"]), bool) and 0 <= s[c["id"]] <= 2)


def good_interview(i):
    return isinstance(i, dict) and all(txt(i.get(k)) for k in ("who", "recent_behavior", "what_they_do_instead"))


def passed(kit):
    """Which tests hold up, in order. A later test never makes up for an earlier one."""
    t = kit.get("tests") or {}
    num = lambda d, k: d.get(k) if isinstance(d.get(k), int) and not isinstance(d.get(k), bool) else 0
    a, d, r, p, pr = (t.get(k) or {} for k in ("access", "demand", "delivered", "price", "prototype"))
    ok = {"access": bool(a.get("done")) and txt(a.get("customer")) and num(a, "people") >= 5,
          "interviews": sum(1 for i in t.get("interviews") or [] if good_interview(i)) >= 5,
          "demand": bool(d.get("done")) and num(d, "shown_to") >= 1 and 1 <= num(d, "acted") <= num(d, "shown_to"),
          "delivered": bool(r.get("done")) and num(r, "good_results") >= 3 and num(r, "people") >= num(r, "good_results"),
          "price": bool(p.get("done")) and txt(p.get("price_shown")) and num(p, "asked") >= 1,
          "prototype": bool(pr.get("done")) and num(pr, "finished_unaided") >= 3 and num(pr, "people") >= num(pr, "finished_unaided")}
    out, alive = {}, True
    for g in GATES:
        alive = alive and bool(ok[g["id"]])
        out[g["id"]] = alive
    return out, ok


def problems(kit):
    fix, look = [], []
    f = kit.get("founder") or {}
    ideas = [i for i in kit.get("ideas") or [] if isinstance(i, dict)]
    if not txt(f.get("name")):
        fix.append("founder.name is empty")
    for k, why in (("experience", "ideas are matched to what the founder has done"), ("people_they_can_reach", "an idea nobody can be asked about cannot be tested"),
                   ("problems_seen", "the strongest ideas start from a problem the founder has watched happen")):
        if not txt(f.get(k)):
            fix.append(f"founder.{k} is empty: {why}")
    for k in ("strengths", "constraints", "hours_per_week", "budget"):
        if not txt(f.get(k)):
            look.append(f"founder.{k} is empty. Ask, so the ideas fit the time and money there really is")

    if ideas and not 3 <= len(ideas) <= 5:
        fix.append(f"there are {len(ideas)} ideas. Compare three to five: fewer is not a choice, more is a list nobody finishes")
    names = [txt(i.get("name")).lower() for i in ideas]
    for n, idea in enumerate(ideas, 1):
        tag = f"idea {n} ({txt(idea.get('name')) or 'no name'})"
        for k in IDEA_FIELDS:
            if not txt(idea.get(k)):
                fix.append(f"{tag}: {k} is empty")
        if names.count(txt(idea.get("name")).lower()) > 1 and txt(idea.get("name")):
            fix.append(f"{tag}: two ideas share this name")
        if EMPTY_AI.match(txt(idea.get("why_ai"))):
            fix.append(f"{tag}: why_ai only says it uses AI. Say what the customer gets that they could not get without it. If the answer is nothing, AI is not the point of this idea")
        basis, src = idea.get("basis") or {}, idea.get("sources") or {}
        for c in CLAIMS:
            lab = basis.get(c)
            if lab not in LABELS:
                fix.append(f"{tag}: basis.{c} must be one of {', '.join(LABELS)}. If nothing has been checked, it is a hypothesis")
            elif lab in ("observed", "reported") and not txt(src.get(c)):
                fix.append(f"{tag}: basis.{c} is '{lab}' but sources.{c} is empty. Say what was seen or who said it, or call it a hypothesis")
        s = idea.get("scores") or {}
        for c in CRIT:
            v = s.get(c["id"])
            if not (isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 2):
                fix.append(f"{tag}: scores.{c['id']} must be 0, 1 or 2 ({c['ask']})")
        if all(basis.get(c) == "hypothesis" for c in CLAIMS) and total(idea) >= 16:
            look.append(f"{tag}: scores {total(idea)} out of 20 with nothing checked yet. High scores on guesses are still guesses")
        blob = " ".join(txt(idea.get(k)) for k in IDEA_FIELDS)
        if PROMISE.search(blob):
            fix.append(f"{tag}: it promises money or a sure result ('{PROMISE.search(blob).group(0)}'). Nobody can know that. Describe the customer's result instead")
        if LEFTOVER.search(blob):
            fix.append(f"{tag}: still has a blank or a placeholder ('{LEFTOVER.search(blob).group(0)}')")
        if DASH.search(blob):
            fix.append(f"{tag}: has an em or en dash. Use a comma, a full stop or 'to'")

    ch = kit.get("chosen") or {}
    chosen = next((i for i in ideas if txt(i.get("name")) and txt(i.get("name")).lower() == txt(ch.get("idea")).lower()), None)
    if txt(ch.get("idea")) and not chosen:
        fix.append(f"chosen.idea '{txt(ch.get('idea'))}' is not the name of one of the ideas")
    if chosen:
        for k, why in (("reason", "why this one, in the founder's words"), ("riskiest_assumption", "the one belief that sinks the idea if it is wrong"),
                       ("cheapest_test", "the smallest thing that could prove that belief wrong"), ("stop_if", "what result would make the founder stop or change course, decided now")):
            if not txt(ch.get(k)):
                fix.append(f"chosen.{k} is empty: {why}")
        best = max(ideas, key=total)
        if total(best) > total(chosen):
            look.append(f"the chosen idea scores {total(chosen)} and '{txt(best.get('name'))}' scores {total(best)}. The founder may still be right: make sure chosen.reason says why")
        if (chosen.get("scores") or {}).get("customer_access") == 0:
            fix.append("the chosen idea scores 0 on reaching the customer. With nobody to ask, none of the tests can run. Pick an idea whose customers the founder can reach, or find a way in first")
        if PROMISE.search(" ".join(txt(v) for v in ch.values())):
            fix.append("chosen: it promises money or a sure result. Take it out")

    t = kit.get("tests") or {}
    chain, own = passed(kit)
    started = lambda g: bool((t.get(g) or {}).get("done")) if g != "interviews" else bool(t.get("interviews"))
    if any(started(g["id"]) for g in GATES) and not chosen:
        fix.append("tests have started but no idea is chosen. Choose one first")
    order = [g["id"] for g in GATES]
    for n, g in enumerate(order):
        if started(g) and g != "interviews" and not own[g]:
            fix.append(f"tests.{g} is marked done but does not meet the bar: {GATES[n]['need']}")
        if own[g] and not chain[g]:
            earlier = next(GATES[m]["label"] for m in range(n) if not own[order[m]])
            fix.append(f"tests.{g} is done but an earlier test is not: {earlier}. The tests run in order, and a later one cannot make up for an earlier one")
    weak = [i for i in t.get("interviews") or [] if not good_interview(i)]
    if weak:
        look.append(f"{len(weak)} of the conversations do not count yet: each needs who it was, what they did recently about the problem, and what they do instead")
    for i in t.get("interviews") or []:
        if isinstance(i, dict) and COMPLIMENT.search(txt(i.get("recent_behavior"))) and len(txt(i.get("recent_behavior"))) < 60:
            look.append(f"the conversation with {txt(i.get('who')) or 'someone'} records an opinion, not something they did. Ask what happened the last time the problem came up")
    d = t.get("demand") or {}
    if d.get("done") and not txt(d.get("what_counted_as_acting")):
        fix.append("tests.demand.what_counted_as_acting is empty. Say what a person had to do to be counted (sign up, reply, pay). A compliment does not count")
    if isinstance(d.get("acted"), int) and isinstance(d.get("shown_to"), int) and d.get("acted", 0) > d.get("shown_to", 0):
        fix.append("tests.demand: more people acted than were shown it. Check the counts")
    p = t.get("price") or {}
    if p.get("anyone_charged") and not p.get("they_agreed_to_be_charged"):
        fix.append("tests.price says someone was charged but not that they agreed. Nobody is charged without their clear agreement and clear terms")
    if own["price"] and not (isinstance(p.get("committed"), int) and p.get("committed", 0) >= 1):
        look.append("the price test ran and nobody committed. That is a real result: lower the price, change the promise, or stop")

    dec = kit.get("decision") or {}
    if dec.get("call") not in ("unknown", "continue", "revise", "stop"):
        fix.append("decision.call must be unknown, continue, revise or stop")
    if dec.get("call") in ("continue", "revise", "stop") and not txt(dec.get("reason")):
        fix.append("decision.reason is empty. Say which evidence the call rests on")
    if dec.get("call") == "continue" and not chain["price"]:
        fix.append("decision.call is continue but the first five tests are not all done. 'Continue' is a call made on evidence")
    b = kit.get("brief") or {}
    if any(txt(v) if not isinstance(v, list) else v for v in b.values()) and not chain["prototype"]:
        look.append("the build brief has been started before the tests are done. Fine as notes, but it is not ready to build from")
    if PROMISE.search(json.dumps(b)):
        fix.append("brief: it promises money or a sure result. Take it out")
    return fix, look


def next_step(kit):
    f = kit.get("founder") or {}
    ideas = [i for i in kit.get("ideas") or [] if isinstance(i, dict)]
    ch, t, dec = kit.get("chosen") or {}, kit.get("tests") or {}, kit.get("decision") or {}
    chain, _ = passed(kit)
    if dec.get("call") == "stop":
        return f"The founder stopped this idea: {txt(dec.get('reason')) or 'no reason recorded'}. Go back to the list and choose the next one, or start a new list."
    if not all(txt(f.get(k)) for k in ("experience", "people_they_can_reach", "problems_seen")):
        return "Finish the founder's picture: what they have done, who they can reach, and the problems they have seen with their own eyes."
    if len(ideas) < 3:
        return "Put three to five ideas side by side, each with who it is for, the job that hurts and the cheapest way to test it."
    if not txt(ch.get("idea")):
        return "Score the ideas and choose one. Say why, and name the one belief that would sink it if it were wrong."
    for g in GATES:
        if not chain[g["id"]]:
            n = sum(1 for i in t.get("interviews") or [] if good_interview(i))
            extra = f" {n} of 5 done." if g["id"] == "interviews" else ""
            return f"Run the next test, {g['label'].lower()}: {g['need']}{extra}"
    if dec.get("call") != "continue":
        return "All six tests are recorded. Make the call with the founder: continue, revise or stop, and write down why."
    missing = [label for k, label, kind in BRIEF if not ((kit.get("brief") or {}).get(k))]
    if missing:
        return "Write the build brief: " + ", ".join(missing[:4]) + ("..." if len(missing) > 4 else "") + "."
    return "The brief is complete. Hand it to Build It, or to the Signature Offer session if this is a service."


def cmd_check(a):
    kit = load(a.kit)
    fix, look = problems(kit)
    for line in fix:
        print("FIX:  " + line)
    for line in look:
        print("LOOK: " + line)
    print(f"\n{len(fix)} to fix, {len(look)} to look at.")
    print("NEXT: " + next_step(kit))
    sys.exit(1 if fix else 0)


def cmd_ready(a):
    kit = load(a.kit)
    fix, _ = problems(kit)
    chain, _ = passed(kit)
    why = [f"not yet passed: {g['label']}" for g in GATES if not chain[g["id"]]]
    if (kit.get("decision") or {}).get("call") != "continue":
        why.append("the founder has not made the call to continue")
    why += [f"the brief is missing: {label}" for k, label, kind in BRIEF if not ((kit.get("brief") or {}).get(k))]
    why += [f"must be fixed first: {x}" for x in fix]
    if why:
        print("NOT READY TO BUILD")
        for w in why:
            print("- " + w)
        sys.exit(1)
    print("READY FOR A BUILD BRIEF HANDOFF: the six tests are recorded and the brief is complete.")
    print("This does not prove demand, that people will keep paying, or that the business will work. It means building the smallest version is now a reasonable bet.")


def cmd_catalog(a):
    print(json.dumps({"labels": LABELS, "scoring": [{"id": c["id"], "question": c["ask"], "0": c["anchors"][0], "1": c["anchors"][1], "2": c["anchors"][2]} for c in CRIT],
                      "tests": [{"id": g["id"], "label": g["label"], "bar": g["need"]} for g in GATES], "brief": [b[1] for b in BRIEF], "note": SPEC["note"]}, indent=1))


# ---------------------------------------------------------------- the page
E = lambda s: html.escape(str(s if s is not None else ""), quote=True)
CSS = """
:root{--ink:#0b1020;--mute:#5b6478;--line:#e3e6ee;--bg:#f5f6fa;--card:#fff;--accent:#f97316;--good:#0b7a53;--warn:#b45309;--soft:#fff7ed}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,Helvetica,Arial,sans-serif}
.wrap{max-width:1040px;margin:0 auto;padding:0 20px}
header.top{background:var(--ink);color:#fff;padding:44px 0 36px}
.kicker{font:700 12px/1 inherit;letter-spacing:.14em;text-transform:uppercase;color:var(--accent)}
h1{font-size:clamp(30px,5vw,46px);line-height:1.08;margin:12px 0 10px;letter-spacing:-.02em}
header.top p{color:#c7cbe0;max-width:680px;margin:0}
h2{font-size:24px;letter-spacing:-.01em;margin:44px 0 6px}h2+p.sub{color:var(--mute);margin:0 0 18px;max-width:720px}
.next{background:var(--soft);border:1px solid #fed7aa;border-left:6px solid var(--accent);border-radius:14px;padding:18px 20px;margin-top:-22px;position:relative;box-shadow:0 8px 24px rgba(11,16,32,.08)}
.next b{display:block;font:700 12px/1 inherit;letter-spacing:.12em;text-transform:uppercase;color:var(--warn);margin-bottom:6px}.next span{font-size:18px;font-weight:600}
.ideas{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(290px,1fr))}
.idea{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:20px;display:flex;flex-direction:column;gap:10px}
.idea.pick{border:2px solid var(--accent);box-shadow:0 10px 28px rgba(249,115,22,.14)}
.idea h3{margin:0;font-size:19px}.badge{align-self:flex-start;background:var(--accent);color:#1a0f00;font:700 11px/1 inherit;letter-spacing:.1em;text-transform:uppercase;padding:5px 9px;border-radius:999px}
.score{display:flex;align-items:baseline;gap:8px}.score b{font-size:34px;letter-spacing:-.02em}.score small{color:var(--mute)}
.meter{height:8px;border-radius:999px;background:var(--line);overflow:hidden}.meter i{display:block;height:100%;background:var(--accent)}
dl{margin:0;display:grid;gap:8px}dt{font:700 11px/1.2 inherit;letter-spacing:.08em;text-transform:uppercase;color:var(--mute)}dd{margin:2px 0 0}
.chip{display:inline-block;font:600 11px/1 inherit;padding:3px 7px;border-radius:999px;margin-left:6px;vertical-align:middle;border:1px solid var(--line);color:var(--mute);background:#fff;text-transform:none;letter-spacing:0}
.chip.observed{color:var(--good);border-color:#a7dcc8;background:#effaf5}.chip.reported{color:#1d4ed8;border-color:#bfd3fb;background:#f1f6ff}.chip.hypothesis,.chip.unknown{color:var(--warn);border-color:#fcd9a8;background:#fffaf0}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;font-size:14px}
th,td{padding:9px 10px;text-align:center;border-bottom:1px solid var(--line)}th:first-child,td:first-child{text-align:left}thead th{background:#fafbfe;font-size:12px;color:var(--mute);vertical-align:bottom}
td.s0{color:#b42318}td.s2{color:var(--good);font-weight:700}tr.tot td{font-weight:700;border-bottom:0;background:#fafbfe}col.pick{background:#fff7ed}
.scroll{overflow-x:auto}
.ladder{list-style:none;margin:0;padding:0;display:grid;gap:10px}
.ladder li{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px;display:grid;grid-template-columns:38px 1fr;gap:12px;align-items:start}
.ladder .n{width:38px;height:38px;border-radius:50%;display:grid;place-items:center;font-weight:700;background:var(--line);color:var(--mute)}
.ladder li.done .n{background:var(--good);color:#fff}.ladder li.now{border-color:var(--accent);box-shadow:0 6px 18px rgba(249,115,22,.12)}.ladder li.now .n{background:var(--accent);color:#1a0f00}
.ladder b{display:block}.ladder small{color:var(--mute);display:block}.ladder em{font-style:normal;display:block;margin-top:4px}
.box{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px}
.note{background:#0b1020;color:#c7cbe0;border-radius:14px;padding:18px 20px;margin:36px 0 0}.note b{color:#fff}
footer{color:var(--mute);font-size:13px;padding:26px 0 44px}
@media print{header.top{background:#fff;color:#000;padding:0 0 12px}header.top p{color:#333}.next{box-shadow:none;margin-top:0}.idea,.ladder li,.box{break-inside:avoid}body{background:#fff}}
"""


def render(kit):
    f, ideas, ch, t = kit.get("founder") or {}, [i for i in kit.get("ideas") or [] if isinstance(i, dict)], kit.get("chosen") or {}, kit.get("tests") or {}
    chain, _ = passed(kit)
    pick = txt(ch.get("idea")).lower()
    ranked = sorted(ideas, key=lambda i: (txt(i.get("name")).lower() != pick, -total(i)))
    claim_label = dict(SPEC["claims"])

    def chip(label):
        return '<span class="chip %s">%s</span>' % (E(label), E(label))

    def card(i):
        mine = bool(pick) and txt(i.get("name")).lower() == pick
        basis = i.get("basis") or {}
        rows = "".join("<div><dt>%s%s</dt><dd>%s</dd></div>" % (E(claim_label[c]), chip(basis.get(c, "hypothesis")), E(i.get(c))) for c in CLAIMS)
        rows += "".join("<div><dt>%s</dt><dd>%s</dd></div>" % (lab, E(i.get(k))) for lab, k in (("What AI adds", "why_ai"), ("Cheapest test", "cheapest_test"), ("What could go wrong", "risks")))
        badge = '<span class="badge">Chosen</span>' if mine else ""
        return ('<article class="idea%s">%s<h3>%s</h3><div class="score"><b>%d</b><small>out of 20</small></div><div class="meter"><i style="width:%d%%"></i></div><dl>%s</dl></article>'
                % (" pick" if mine else "", badge, E(i.get("name")), total(i), total(i) * 5, rows))

    head = "".join("<th>%s</th>" % E(i.get("name")) for i in ranked)
    body = ""
    for c in CRIT:
        cells = "".join('<td class="s%s">%s</td>' % ((i.get("scores") or {}).get(c["id"], 0), E((i.get("scores") or {}).get(c["id"], ""))) for i in ranked)
        body += '<tr><td><b>%s</b><br><small style="color:var(--mute)">%s</small></td>%s</tr>' % (E(c["label"]), E(c["ask"]), cells)
    body += '<tr class="tot"><td>Total out of 20</td>%s</tr>' % "".join("<td>%d</td>" % total(i) for i in ranked)

    n_int = sum(1 for i in t.get("interviews") or [] if good_interview(i))
    d, r, p, pr, a = (t.get(k) or {} for k in ("demand", "delivered", "price", "prototype", "access"))
    seen = {"access": f"{E(a.get('people') or 0)} people, {E(a.get('how'))}" if a.get("done") else "",
            "interviews": f"{n_int} of 5 conversations recorded",
            "demand": f"{E(d.get('acted') or 0)} of {E(d.get('shown_to') or 0)} acted ({E(d.get('what_counted_as_acting'))})" if d.get("done") else "",
            "delivered": f"{E(r.get('good_results') or 0)} good results from {E(r.get('people') or 0)} people" if r.get("done") else "",
            "price": f"{E(p.get('committed') or 0)} of {E(p.get('asked') or 0)} committed at {E(p.get('price_shown'))}" if p.get("done") else "",
            "prototype": f"{E(pr.get('finished_unaided') or 0)} of {E(pr.get('people') or 0)} finished without help" if pr.get("done") else ""}
    first_open = next((g["id"] for g in GATES if not chain[g["id"]]), None)
    ladder = ""
    for n, g in enumerate(GATES, 1):
        gid, ok = g["id"], chain[g["id"]]
        cls = "done" if ok else "now" if gid == first_open and pick else ""
        note = "<em>%s</em>" % seen[gid] if seen[gid] and (ok or (gid == "interviews" and n_int)) else ""
        ladder += '<li class="%s"><span class="n">%s</span><div><b>%s</b><small>%s</small>%s</div></li>' % (cls, "&#10003;" if ok else n, E(g["label"]), E(g["need"]), note)
    chosen_box = ""
    if pick:
        rows = "".join("<div><dt>%s</dt><dd>%s</dd></div>" % (lab, E(ch.get(k))) for lab, k in (
            ("Why this one", "reason"), ("The belief that sinks it if wrong", "riskiest_assumption"), ("The smallest test of that belief", "cheapest_test"), ("Stop or change course if", "stop_if")))
        chosen_box = '<h2>The choice</h2><p class="sub">Why this one, and what would change the founder\'s mind.</p><div class="box"><dl>%s</dl></div>' % rows
    dec = kit.get("decision") or {}
    dec_box = ""
    if dec.get("call") in ("continue", "revise", "stop"):
        dec_box = '<h2>The call</h2><div class="box"><b>%s.</b> %s</div>' % (E(dec.get("call")).capitalize(), E(dec.get("reason")))
    b = kit.get("brief") or {}
    brief_rows = "".join("<div><dt>%s</dt><dd>%s</dd></div>" % (E(label), "<br>".join(E(x) for x in b[k]) if isinstance(b[k], list) else E(b[k])) for k, label, kind in BRIEF if b.get(k))
    brief_box = ""
    if brief_rows and chain["prototype"]:
        brief_box = '<h2>The build brief</h2><p class="sub">The smallest version worth building, and nothing more.</p><div class="box"><dl>%s</dl></div>' % brief_rows
    legend = " ".join("%s %s" % (chip(k), E(v)) for k, v in LABELS.items())
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>Idea Lab: {E(f.get('name'))}</title><style>{CSS}</style></head><body>
<header class="top"><div class="wrap"><div class="kicker">Idea Lab</div><h1>{E(f.get('name'))}</h1>
<p>{len(ideas)} ideas compared on the same ten questions, one chosen, and the tests it has to pass before anything is built.</p></div></header>
<div class="wrap"><div class="next"><b>Your next step</b><span>{E(next_step(kit))}</span></div>
<h2>The ideas</h2><p class="sub">Each claim is marked with how well it is known. {legend}</p><div class="ideas">{''.join(card(i) for i in ranked)}</div>
<h2>Side by side</h2><p class="sub">0, 1 or 2 on each question. The total compares these ideas with each other. It is not a forecast.</p>
<div class="scroll"><table><thead><tr><th>Question</th>{head}</tr></thead><tbody>{body}</tbody></table></div>
{chosen_box}
<h2>The tests, in order</h2><p class="sub">Each one is small and cheap. A later test cannot make up for an earlier one, and a failed test is a result, not a defeat.</p><ol class="ladder">{ladder}</ol>
{dec_box}{brief_box}
<div class="note"><b>What this page is.</b> A way to choose between ideas and to find out cheaply whether one is worth building. Scores are the founder's own judgment and the tests are small, so nothing here predicts sales, income or what the business will be worth. Nobody can promise those.</div>
<footer>Started {E(kit.get('started'))}. Updated {date.today().isoformat()}.</footer></div></body></html>"""


def cmd_sheet(a):
    kit = load(a.kit)
    fix, _ = problems(kit)
    if fix:
        sys.exit(f"{len(fix)} thing(s) must change before the page is made. Run: idea_lab.py check {a.kit}")
    if len([i for i in kit.get("ideas") or [] if isinstance(i, dict)]) < 3:
        sys.exit("The page compares ideas. Add at least three first.")
    out = Path(a.kit).parent / "Idea_Lab.html"
    out.write_text(render(kit), encoding="utf-8")
    print(f"Wrote {out}\nNEXT: {next_step(kit)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("new"); s.add_argument("--folder", default="IdeaLab"); s.add_argument("--name", required=True); s.set_defaults(fn=cmd_new)
    for name, fn in (("check", cmd_check), ("sheet", cmd_sheet), ("ready", cmd_ready)):
        s = sub.add_parser(name); s.add_argument("kit"); s.set_defaults(fn=fn)
    sub.add_parser("catalog").set_defaults(fn=cmd_catalog)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
