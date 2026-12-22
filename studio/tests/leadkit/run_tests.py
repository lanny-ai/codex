#!/usr/bin/env python3
"""Never Miss a Lead: replies, never adverts; a named person behind every promise; nothing sent and nothing switched on.
GoHighLevel is played by a stand-in; nothing here goes online.

Usage:  python3 studio/tests/leadkit/run_tests.py
"""
import ast, html, http.server, json, os, re, subprocess, sys, tempfile, threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SK = ROOT / "skills/studio-never-miss-a-lead"
KIT, PUSH, LIST = SK / "scripts/lead_kit.py", ROOT / "skills/studio-autopilot/scripts/ghl_push.py", SK / "assets/ghl-values.json"
RESULTS = []

GOOD = {
    "missed_call_text": "Hi, this is Rosa's Bakery. Sorry we missed your call. Text us what you need and we will reply within the hour. Reply STOP to opt out.",
    "after_hours_text": "Hi, this is Rosa's Bakery. We are closed and open again at 6am. Text us what you need. Reply STOP to opt out.",
    "web_form_text": "Hi, this is Rosa's Bakery. We got your message and a person will reply within one working hour. Reply STOP to opt out.",
    "web_form_email_subject": "We got your message",
    "web_form_email_body": "Hello,\n\nThank you for getting in touch with Rosa's Bakery. A person will reply within one working hour.\n\nYou can also start an order here: https://example.com/order\n\nRosa",
    "voicemail_greeting": "Hello, you have reached Rosa's Bakery. Leave your name and what you need, and we will call you back within one working hour.",
    "follow_up_1": "Hi, Rosa's Bakery here. Just checking you got our message. Can we help with anything?",
    "follow_up_2": "Hi, it is Rosa's Bakery. If you still need a hand, reply here.",
    "follow_up_3": "Rosa's Bakery again. This is our last note unless we hear from you.",
    "close_out": "Rosa's Bakery: we are closing your request for now. Reply any time and we will pick it up.",
}


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  — {str(detail)[:400]}" if detail and not ok else ""))


def run(cwd, script, *args, env=None):
    p = subprocess.run([sys.executable, "-B", str(script), *map(str, args)], capture_output=True, text=True, cwd=str(cwd), timeout=120,
                       env={**{k: v for k, v in os.environ.items() if not k.startswith("GHL_")}, "PYTHONDONTWRITEBYTECODE": "1", **(env or {})})
    return p.returncode, p.stdout, p.stderr


def main():
    spec = json.loads(LIST.read_text())
    M = {p["id"]: p for p in spec["placeholders"]}
    w = Path(tempfile.mkdtemp())
    kf = w / "LeadKit/kit.json"

    # ---- the list of messages
    check("list: ten messages and a version, every key under its own br_ prefix", len(M) == 11 and spec["prefix"] == "br_nml_" and all(p["key"].startswith("br_nml_") for p in spec["placeholders"]) and spec["standalone"] is True)
    check("list: the first text to a person is marked so", {k for k, p in M.items() if p["first_contact"]} == {"missed_call_text", "after_hours_text", "web_form_text"})
    check("list: says that loading the words sends nothing", "Nothing here sends a message by itself" in spec["note"])

    # ---- starting
    rc, out, _ = run(w, KIT, "new", "--name", "Rosa's Bakery", "--phone", "(480) 555-0100", "--country", "US")
    k = json.loads(kf.read_text())
    check("new: every message empty, texting rules not yet checked", rc == 0 and all(v == "" for v in k["messages"].values()) and k["texting"]["rules_checked"] is False and k["timing"]["follow_up_days"] == [1, 3, 7])
    rc, _, err = run(w, KIT, "new", "--name", "x", "--phone", "y")
    check("new: an existing kit is not overwritten", rc != 0 and "already exists" in err)
    rc, out, _ = run(w, KIT, "check", kf)
    check("check: an empty kit is refused, starting with who replies", rc != 0 and "standard.who_replies is empty" in out and "A message that promises a reply nobody owns" in out and "texting.rules_checked is not true" in out)
    rc, _, err = run(w, KIT, "sheet", kf)
    check("sheet: no page while something must change", rc != 0 and not (w / "LeadKit/Never_Miss_a_Lead.html").exists())

    def full():
        k = json.loads(kf.read_text())
        k["business"].update(short_name="Rosa's", booking_url="https://example.com/order", hours="Monday to Saturday, 6am to 3pm", reply_promise="within one working hour")
        k["prepared_by"].update(name="Northside Local", accent="#0b6e4f")
        k["texting"].update(rules_checked=True, how_people_agreed="They called us, or they gave a mobile number on the form and ticked the box.")
        k["standard"].update(who_replies="Rosa, or Mia at the counter", during_hours="Within one working hour", after_hours="First thing next morning, by 7am", if_they_are_away="Mia checks at 10am and 1pm")
        k["messages"].update(GOOD)
        return k
    kf.write_text(json.dumps(full()))
    rc, out, _ = run(w, KIT, "check", kf)
    check("check: a complete, honest kit passes", rc == 0 and "0 to fix" in out, out)

    def fixes(mut):
        k = full()
        mut(k)
        t = w / "LeadKit/try.json"
        t.write_text(json.dumps(k, ensure_ascii=False))
        rc, out, _ = run(w, KIT, "check", t)
        t.unlink()
        return rc, out

    def msg(key, text):
        return lambda k: k["messages"].__setitem__(key, text)
    rc, out = fixes(msg("missed_call_text", "Sorry we missed your call. Text us what you need. Reply STOP to opt out."))
    check("check: a text that does not say who it is from is refused", rc != 0 and "missed_call_text does not say who it is from" in out)
    rc, out = fixes(msg("missed_call_text", "Hi, this is Rosa's Bakery. Sorry we missed your call. Text us what you need."))
    check("check: the first text must say how to stop", rc != 0 and "missed_call_text is the first text this person gets" in out)
    rc, out = fixes(msg("follow_up_1", "Hi, Rosa's Bakery here. Did you get our message?"))
    check("check: a later text need not repeat the opt-out", rc == 0)
    rc, out = fixes(msg("missed_call_text", "Hi, this is Rosa's Bakery. Sorry we missed you. 20% off cakes this week! Reply STOP to opt out."))
    check("check: an offer in a reply is refused", rc != 0 and "reads as an advert" in out and "not marketing" in out)
    rc, out = fixes(msg("web_form_text", "Hi {first_name}, this is Rosa's Bakery. We got your message. Reply STOP to opt out."))
    check("check: a name tag is refused", rc != 0 and "still has a blank or a tag" in out)
    rc, out = fixes(msg("follow_up_2", "Hi, it is Rosa's Bakery. See https://bit.ly/abc for more."))
    check("check: a link that is not the business's own is refused", rc != 0 and "not the business's own booking link" in out)
    rc, out = fixes(msg("follow_up_2", "Hi, it is Rosa's Bakery. Order here: https://example.com/order"))
    check("check: the business's own link is fine", rc == 0, out)
    rc, out = fixes(msg("close_out", "Rosa's Bakery: last chance to reply before we close your request."))
    check("check: pressure in the closing message is refused", rc != 0 and "close_out uses pressure" in out)
    rc, out = fixes(msg("follow_up_1", "Rosa's Bakery here. We guarantee the best price in town."))
    check("check: a promise it cannot keep is refused", rc != 0 and "makes a promise it cannot keep" in out)
    rc, out = fixes(msg("follow_up_1", "Rosa's Bakery here — did you get our message?"))
    check("check: a dash is refused", rc != 0 and "em or en dash" in out)
    rc, out = fixes(msg("missed_call_text", "Hi, this is Rosa's Bakery. " + "We are sorry we missed your call today. " * 8 + "Reply STOP to opt out."))
    check("check: a text too long to send is refused", rc != 0 and "the most is 320" in out)
    rc, out = fixes(msg("missed_call_text", "Hi, this is Rosa's Bakery. Sorry we missed your call, we were with a customer. Text us here what you need and we will get back to you within the hour. Reply STOP to opt out."))
    check("check: a text over 160 characters is flagged as two texts, not refused", rc == 0 and "sends as two texts" in out)
    rc, out = fixes(msg("voicemail_greeting", "Hello, you have reached Rosa's Bakery. " + "Please leave a message after the tone. " * 14))
    check("check: a voicemail greeting over half a minute is refused", rc != 0 and "over half a minute aloud" in out)
    rc, out = fixes(msg("voicemail_greeting", "Hello. Leave your name and what you need and we will call you back."))
    check("check: a voicemail greeting must say the business's name", rc != 0 and "voicemail_greeting does not say the business's name" in out)
    rc, out = fixes(lambda k: k["texting"].update(rules_checked=False))
    check("check: texts stay off until the owner has checked the texting rules", rc != 0 and "texting.rules_checked is not true" in out and "This tool cannot check that for them" in out)
    rc, out = fixes(lambda k: (k["texting"].update(rules_checked=False), k["channels"].update(text=False)))
    check("check: with texts off, email and voicemail go ahead without the texting check", rc == 0, out)
    rc, out = fixes(lambda k: k["texting"].update(how_people_agreed=""))
    check("check: it must say why this person can be texted", rc != 0 and "how_people_agreed is empty" in out)
    rc, out = fixes(lambda k: k["timing"].update(follow_up_days=[1, 2, 3, 4]))
    check("check: more than three follow-ups is refused", rc != 0 and "up to three whole days" in out and "closed, not chased" in out)
    rc, out = fixes(lambda k: k["timing"].update(follow_up_days=[3, 1]))
    check("check: follow-up days must rise", rc != 0 and "rising order" in out)
    rc, out = fixes(lambda k: k["timing"].update(follow_up_days=[2, 21]))
    check("check: no follow-up after day 14", rc != 0 and "none past day 14" in out)
    rc, out = fixes(lambda k: (k["timing"].update(follow_up_days=[2]), k["messages"].update(follow_up_2="", follow_up_3="")))
    check("check: one follow-up needs only one follow-up message and the closing one", rc == 0, out)
    rc, out = fixes(lambda k: k["timing"].update(follow_up_days=[2]))
    check("check: a message that will not be used is flagged", "follow_up_3 is written but will not be used" in out)
    rc, out = fixes(lambda k: k["messages"].update(close_out=""))
    check("check: follow-ups need a message that ends them", rc != 0 and "close_out is empty" in out)
    rc, out = fixes(lambda k: k["timing"].update(missed_call_seconds=600))
    check("check: a slow missed-call text is flagged", rc == 0 and "goes after 600 seconds" in out)
    rc, out = fixes(lambda k: k["business"].update(regulated=True))
    check("check: a regulated business is flagged for its own rules", "marked regulated" in out and "reason for calling" in out)
    rc, out = fixes(lambda k: k["standard"].update(who_replies=""))
    check("check: nobody named to reply is refused", rc != 0 and "standard.who_replies is empty" in out)
    rc, out = fixes(lambda k: k["business"].update(booking_url="example.com/order"))
    check("check: the booking link is a full https link", rc != 0 and "full https:// link" in out)

    # ---- the page
    rc, out, _ = run(w, KIT, "sheet", kf)
    page = (w / "LeadKit/Never_Miss_a_Lead.html").read_text()
    check("sheet: the promise is the headline, under the business's name", rc == 0 and "<h1>A person replies within one working hour.</h1>" in page and 0 < page.index("Rosa&#x27;s Bakery</span>") < page.index("<h1>"))
    check("sheet: every message is shown as the customer sees it", len(re.findall(r'<span class="bubble" id="m\d+">', page)) == 7 and len(re.findall(r'<div class="mail"><b>[^<]*</b><span id="m\d+">', page)) == 1 and page.count('class="voice"') == 1 and json.loads(out)["messages"] == 9)
    check("sheet: the timeline runs from the missed call to the close", all(s in page for s in ("60 seconds", "Day 1", "Day 3", "Day 7", "Day 10", "The request is closed, politely")))
    moments = re.findall(r'<button class="stop" type="button" aria-pressed="(true|false)"><i aria-hidden="true"></i><span><b>([^<]+)</b>', page)
    check("sheet: each moment in the picture has its own message, and the first one is showing", [m[0] for m in moments] == ["true"] + ["false"] * 6 and moments[1][1] == "When you are closed"
          and page.count('<div class="pane"') == 7 and page.count('<div class="pane" hidden>') == 6 and html.unescape(re.search(r'<div class="pane"><p class="t0">60 seconds</p><span class="bubble live">([^<]+)', page).group(1)) == GOOD["missed_call_text"])
    check("sheet: prepared for a client, it is light, in the color of the person who prepared it, with their name", "Prepared by Northside Local" in page and "--scheme:light" in page and "#0b6e4f" in page and "#5ce1ff" not in page)
    check("sheet: who replies and by when is on the page", "Rosa, or Mia at the counter" in page and "First thing next morning, by 7am" in page)
    check("sheet: it says nothing sends until it is switched on, and gives a test list", "Nothing sends until you switch it on." in page and "Reply STOP to a text. Did the messages stop?" in page and page.count("<li>") >= 12)
    check("sheet: it is not legal advice and promises no outcome", "This page is not legal advice" in page and "nobody can promise how many calls they will save" in page and "The owner has confirmed" in page)
    check("sheet: names no AI Momentum Studio tool and stays out of search engines", "studio-" not in page and "AI Momentum Studio" not in page and 'content="noindex,nofollow"' in page)
    k = full(); k["business"]["name"] = "Rosa's <script>alert(1)</script>"; k["business"]["short_name"] = "Rosa's"
    (w / "LeadKit/x.json").write_text(json.dumps(k))
    run(w, KIT, "sheet", w / "LeadKit/x.json")
    check("sheet: a business name cannot inject markup", "<script>alert(1)" not in (w / "LeadKit/Never_Miss_a_Lead.html").read_text())
    (w / "LeadKit/x.json").unlink()
    k = full(); k["channels"]["text"] = False; k["texting"]["rules_checked"] = False
    (w / "LeadKit/y.json").write_text(json.dumps(k))
    run(w, KIT, "sheet", w / "LeadKit/y.json")
    notext = (w / "LeadKit/Never_Miss_a_Lead.html").read_text()
    check("sheet: with texts off, no text is shown and the texting section is gone", 'class="bubble"' not in notext and "Before any text is sent" not in notext and 'class="voice"' in notext and "Reply STOP" not in notext)
    (w / "LeadKit/y.json").unlink()
    run(w, KIT, "sheet", kf)

    # ---- loading the words into GoHighLevel
    rc, out, _ = run(w, KIT, "values", kf)
    v = json.loads((w / "LeadKit/ghl/custom_values.json").read_text())
    check("values: one value per message, under the tool's own names", rc == 0 and len(v["values"]) == 11 and v["values"]["br_nml_missed_call_text"] == GOOD["missed_call_text"] and v["complete"] is True)
    check("values: says that loading the words sends nothing", "sends nothing" in out and "--list" in out)
    state = {"values": {}, "n": 0, "calls": []}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, obj):
            b = json.dumps(obj).encode()
            self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

        def _go(self, method):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}") if method in ("POST", "PUT") else None
            state["calls"].append(method)
            if method == "GET" and self.path.endswith("/customValues"):
                return self._send(200, {"customValues": list(state["values"].values())})
            if method == "GET":
                return self._send(200, {"location": {"id": "LOC1234567890", "name": "Test Account"}})
            if method == "POST":
                state["n"] += 1
                x = {"id": f"id{state['n']}", "name": body["name"], "value": body["value"]}
                state["values"][x["id"]] = x
                return self._send(201, {"customValue": x})
            self._send(405, {"message": "no"})

        def do_GET(self): self._go("GET")
        def do_POST(self): self._go("POST")

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    (w / ".env").write_text(f"GHL_TOKEN=pit-test-token\nGHL_LOCATION_ID=LOC1234567890\nGHL_API_BASE=http://127.0.0.1:{srv.server_address[1]}\n")
    rc, out, err = run(w, PUSH, "plan", "LeadKit/ghl", "--list", LIST)
    check("push plan: the GoHighLevel push accepts this tool's own list and changes nothing", rc == 0 and "Would create 11, update 0" in out and "Nothing here sends a message by itself" in out
          and "snapshot is probably not loaded" not in out and all(c == "GET" for c in state["calls"]), out + err)
    rc, out, err = run(w, PUSH, "plan", "LeadKit/ghl")
    check("push plan: without the list, the snapshot's own list refuses these names", rc != 0 and "not a value the snapshot has" in out + err)
    rc, out, err = run(w, PUSH, "push", "LeadKit/ghl", "--list", LIST, "--yes", "--pause", "0")
    got = {x["name"]: x["value"] for x in state["values"].values()}
    check("push: every message is written under its own name, word for word", rc == 0 and got.get("br_nml_voicemail_greeting") == GOOD["voicemail_greeting"] and len(got) == 11, out + err)
    bad = w / "bad-list.json"
    bad.write_text(json.dumps({"prefix": "contact_", "version_key": "x", "placeholders": [{"key": "contact_email", "type": "text"}]}))
    rc, out, err = run(w, PUSH, "plan", "LeadKit/ghl", "--list", bad)
    check("push: a list that is not AI Momentum Studio's own names is refused", rc != 0 and "not a list of AI Momentum Studio values" in out + err)
    srv.shutdown()
    rc, out, _ = run(w, KIT, "catalog")
    check("catalog: lists each message with its limit", rc == 0 and len(json.loads(out)["messages"]) == 10 and json.loads(out)["messages"][0]["max_characters"] == 320)

    # ---- wired into AI Momentum Studio
    skill, guide = (SK / "SKILL.md").read_text(), (ROOT / "connector/guide.html").read_text()
    check("skill: named, and answers to the words on the guide", "name: studio-never-miss-a-lead" in skill and '"never-miss-a-lead","Never Miss a Lead","Never miss a lead"' in guide)
    check("skill: the three rules are in the session", "A message is a promise somebody has to keep" in skill and "These are replies, not marketing" in skill and "You send nothing and switch nothing on" in skill)
    check("skill: never says the owner is compliant, never ticks the box for them", "never tell them they are compliant" in skill and "tick `texting.rules_checked` for them" in skill)
    check("skill: carries the Studio File contract", (SK / "references/business-file-protocol.md").is_file() and (SK / "references/business-file-template.md").is_file())
    road = (ROOT / "skills/studio-os/references/roadmap.md").read_text()
    check("roadmap and docs list it", "`studio-never-miss-a-lead`" in road and 'Never Miss a Lead (anytime) → "Never miss a lead"' in road
          and all("studio-never-miss-a-lead" in (ROOT / p).read_text() for p in ("README.md", "rollout/BUILDER-README.md", "rollout/universal/CLAUDE.md")))
    cat = json.loads((ROOT / "skills/studio-local-presence-audit/assets/findings.json").read_text())
    mc = next(f for f in cat["findings"] if f["id"] == "missed-calls")
    check("audit: a missed-call finding now leads here, and the gap is closed", mc["tool"] == "studio-never-miss-a-lead" and mc["gap"] is None and "never-miss-a-lead" not in cat["gaps"])
    setup = (SK / "references/setup-and-testing.md").read_text()
    check("setup notes: unconfirmed menu names are said to be unconfirmed", "None of this has been confirmed against a live account" in setup and "do not guess" in setup)
    tree = ast.parse(KIT.read_text())
    used = {n.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import) for n in node.names} | {node.module.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    check("lead_kit.py: standard library only, and it never goes online", used <= {"base64", "colorsys", "argparse", "html", "json", "re", "sys", "datetime", "pathlib"} and "urllib" not in KIT.read_text())
    text = skill + (SK / "references/reply-method.md").read_text() + setup
    check("what the builder reads: no dashes, no promised results", "—" not in text and "–" not in text and not re.search(r"will (?:double|triple|increase)", text))

    print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
