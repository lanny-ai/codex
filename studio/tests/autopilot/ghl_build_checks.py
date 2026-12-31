"""The GoHighLevel build (scripts/ghl_build.py) against a local stand-in for the account. Called by run_tests.py.

The stand-in answers the endpoints the script uses, in the shapes GoHighLevel's documentation gives (December 2026), and
refuses anything else: a publish, a change or a delete is recorded as a problem. The email step, the tag trigger, the
connector's wrapping of an answer and the refusal of a post without an account are as a real account gave them on
December 31, 2026. The list of people and of connected social accounts follows the documentation only."""
import copy, http.server, json, os, re, subprocess, sys, tempfile, threading, urllib.parse
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/studio-autopilot/scripts/ghl_build.py"
TOKEN, LOC = "pit-made-up-token", "LocMadeUp000000001"
EMAIL = {"kind": "action", "type": "email", "name": "Send email", "fields": [
    {"field": "from_name", "fieldType": "string", "required": False}, {"field": "from_email", "fieldType": "string", "required": False},
    {"field": "subject", "fieldType": "string", "required": True}, {"field": "html", "fieldType": "string", "required": False}]}
TRIGGER = {"kind": "trigger", "type": "contact_tag", "name": "Contact tag", "fields": [], "triggerFilters": {"filtersComplete": False,
    "assetFields": [{"field": "form.id", "assetType": "form"}], "mandatory": [], "definitions": [
        {"field": "tagsAdded", "label": "Tag added", "operators": [{"value": "index-of-true", "label": "Tag added"}]},
        {"field": "tagsRemoved", "label": "Tag removed", "operators": [{"value": "index-of-true", "label": "Tag removed"}]}]}}
OTHERS = [{"kind": "action", "type": "contact_email_verification", "fields": []}, {"kind": "action", "type": "add_contact_tag", "fields": [{"field": "tags", "required": True}]}]
OPS = {"get-workflow-step-types": ("GET", "/workflows/step-types"), "get-location-tags": ("GET", "/locations/{}/tags"), "create-tag": ("POST", "/locations/{}/tags"),
       "get-pipelines": ("GET", "/opportunities/pipelines"), "create-pipeline": ("POST", "/opportunities/pipelines"), "get-workflow": ("GET", "/workflows/"),
       "create-workflow": ("POST", "/workflows/"), "get-posts": ("POST", "/social-media-posting/{}/posts/list"), "create-post": ("POST", "/social-media-posting/{}/posts"),
       "get-account": ("GET", "/social-media-posting/{}/accounts"), "get-location": ("GET", "/locations/{}"), "search-users": ("GET", "/users/search")}
BUILD = {
    "business": "Harbor Books", "from_name": "Dana at Harbor Books", "approved": "Yes, load them", "mailing_address": "Harbor Books <LLC>\nPO Box 0000, Sampletown, AZ 85000",
    "pipeline": {"name": "New clients", "stages": ["New", "Talking", "Call booked", "Client", "Not now"]},
    "sequences": [
        {"name": "Welcome", "tag": "asked-for-checklist", "messages": [
            {"channel": "email", "subject": "Your checklist, {{contact.first_name}}", "body": "Hi {{contact.first_name}},\n\nHere it is: https://harbor.example.com/list.\nRead it <today>.\n\nDana"},
            {"wait": {"value": 2, "unit": "days"}, "channel": "text", "body": "Hi {{contact.first_name}}, it's Dana at Harbor Books. Did the checklist open? Reply STOP to opt out."},
            {"wait": {"value": 1, "unit": "days"}, "channel": "email", "subject": "One question", "body": "What is the part you put off?"}]},
        {"name": "After a call", "tag": "had-a-call", "stop_on_reply": True, "messages": [
            {"wait": {"value": 1, "unit": "hours"}, "channel": "email", "subject": "What we talked about", "body": "Thank you for your time today."}]}],
    "social": [{"text": "Three receipts people lose every month."}, {"text": "What a bookkeeper looks at first."}]}


class Account:
    """One made-up GoHighLevel account, kept in memory."""

    def __init__(self, types=(*OTHERS, EMAIL, TRIGGER), labs=True, social=True, people=1):
        self.social = [{"id": "acc_ig", "name": "Harbor IG", "platform": "instagram"}, {"id": "acc_old", "platform": "facebook", "isExpired": True}, {"id": "acc_fb", "name": "Harbor Books", "platform": "facebook"}] if social else []
        self.people = [{"id": f"person{n}", "name": f"Dana {n}", "roles": {"locationIds": [LOC]}} for n in range(people)] + [{"id": "stranger", "name": "Someone else", "roles": {"locationIds": ["AnotherAccount0001"]}}]
        self.types, self.labs = list(types), labs
        self.tags, self.pipes, self.flows, self.posts = [{"id": "t0", "name": "vip"}], [], [], []
        self.calls, self.problems, self.lose, self.fail, self.live, self.n = [], [], set(), [], False, 0
        acct = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def go(self, method):
                raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                u = urllib.parse.urlparse(self.path)
                code, obj = acct.answer(method, u.path, dict(urllib.parse.parse_qsl(u.query)), json.loads(raw) if raw else None, self.headers)
                data = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            do_GET = lambda self: self.go("GET")  # noqa: E731
            do_POST = lambda self: self.go("POST")  # noqa: E731
            do_PUT = lambda self: self.go("PUT")  # noqa: E731
            do_DELETE = lambda self: self.go("DELETE")  # noqa: E731
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"

    def stop(self):
        self.srv.shutdown()
        self.srv.server_close()

    def made(self):
        return [c for c in self.calls if c[0] == "POST" and not c[1].endswith(("/validate", "/list"))]

    def judge(self, d):
        errs = []
        for k in ("name", "source", "triggers", "actions", "edges"):
            if k not in (d or {}):
                errs.append(k + " is required")
        if errs:
            return errs
        ids = [a["id"] for a in d["actions"]]
        if len(ids) != len(set(ids)):
            errs.append("action ids repeat")
        errs += [f"edge to {e['to']} goes nowhere" for e in d["edges"] if e["from"] not in ids or e["to"] not in ids]
        if len(d["edges"]) != max(0, len(ids) - 1):
            errs.append("a step is not connected")
        for a in d["actions"]:
            at = a.get("attributes") or {}
            if a["type"] == "sms" and not at.get("body"):
                errs.append("sms needs body")
            elif a["type"] == "wait" and not (at.get("type") == "time" and set(at.get("startAfter") or {}) == {"when", "type", "value"}):
                errs.append("wait needs startAfter")
            elif a["type"] == "email" and not (at.get("subject") and at.get("html")):
                errs.append("email needs subject and html")
            elif a["type"] not in ("sms", "wait", "email"):
                errs.append("unknown step " + a["type"])
        return errs

    def answer(self, method, path, q, body, headers):
        self.calls.append((method, path, body))
        self.n += 1
        if headers.get("Authorization") != "Bearer " + TOKEN:
            return 401, {"statusCode": 401, "message": "Invalid JWT"}
        if headers.get("Version") != "v3":
            self.problems.append("version " + str(headers.get("Version")))
        if self.fail:
            code = self.fail.pop(0)
            return code, {"statusCode": code, "message": "made-up trouble"}
        if method in ("PUT", "DELETE") or path.endswith("/status"):
            self.problems.append(f"{method} {path}")
            return 405, {"statusCode": 405, "message": "refused"}
        if path == f"/locations/{LOC}":
            return 200, {"location": {"id": LOC, "companyId": "Agency1", "name": "Harbor Books test"}}
        if path == f"/social-media-posting/{LOC}/accounts":
            return 200, {"results": {"accounts": self.social, "groups": []}}
        if path == "/users/search":
            if q.get("companyId") != "Agency1":
                self.problems.append("no companyId")
            return 200, {"users": self.people, "count": len(self.people)}
        if path == f"/locations/{LOC}/tags":
            if method == "GET":
                return 200, {"tags": self.tags}
            self.tags.append({"id": f"t{self.n}", "name": body["name"].lower()})
            return 201, {"tag": self.tags[-1]}
        if path == "/opportunities/pipelines":
            if method == "GET":
                return 200, {"pipelines": self.pipes}
            self.pipes.append({"id": f"p{self.n}", **body})
            return 201, {"pipeline": self.pipes[-1]}
        if path == f"/social-media-posting/{LOC}/posts/list":
            return 201, {"results": {"posts": self.posts}}
        if path == f"/social-media-posting/{LOC}/posts":
            if body.get("status") != "draft":
                self.problems.append("a post that is not a draft")
            if not body.get("accountIds") or not body.get("userId"):
                self.problems.append("a post without an account")
                return 422, {"statusCode": 422, "message": ["accountIds should not be empty", "userId should not be empty"]}
            self.posts.append({"_id": f"s{self.n}", "status": "draft", "summary": body["summary"]})
            return 201, {"results": {"post": self.posts[-1]}}
        if path.startswith("/workflows/"):
            if not self.labs:
                return 403, {"statusCode": 403, "message": "off", "code": "WORKFLOW_API_NOT_ENABLED_FOR_LOCATION"}
            if q.get("locationId") != LOC:
                self.problems.append("no locationId")
            if path == "/workflows/step-types":
                return 200, {"locationId": LOC, "total": len(self.types), "stepTypes": self.types}
            if path == "/workflows/definition/validate":
                errs = self.judge(body)
                return 200, {"valid": not errs, "errors": [{"message": e, "stage": "shape"} for e in errs], "warnings": []}
            if path == "/workflows/" and method == "GET":
                return 200, {"workflows": [{"id": w["id"], "name": w["name"], "status": w["status"]} for w in self.flows]}
            if path == "/workflows/" and method == "POST":
                if self.judge(body):
                    return 422, {"statusCode": 422, "message": self.judge(body)}
                self.flows.append({"id": f"w{self.n}", "status": "published" if self.live else "draft", **body})
                if body["name"] in self.lose:
                    self.lose.discard(body["name"])
                    return 502, {"message": "bad gateway"}
                return 201, {"workflowId": self.flows[-1]["id"], "status": self.flows[-1]["status"], "definition": body}
        self.problems.append(f"unknown {method} {path}")
        return 404, {"statusCode": 404, "message": "Cannot " + method + " " + path}


def checks(check):
    tmp = Path(tempfile.mkdtemp())

    def folder(name, build=BUILD):
        d = tmp / name / "autopilot/ghl"
        d.mkdir(parents=True)
        (d / "build.json").write_text(json.dumps(build))
        return d / "build.json"

    def go(*args, env=None, stdin=None):
        e = {k: v for k, v in os.environ.items() if not k.startswith("GHL_")}
        p = subprocess.run([sys.executable, "-B", str(SCRIPT), *map(str, args)], capture_output=True, text=True, env={**e, "GHL_BUILD_WAIT": "0.01", **(env or {})}, input=stdin, timeout=60, cwd=tmp)
        return p.returncode, p.stdout + p.stderr

    key = lambda acct: {"GHL_TOKEN": TOKEN, "GHL_LOCATION_ID": LOC, "GHL_API_BASE": acct.url}  # noqa: E731
    push = lambda f, acct, *x: go("push", f, "--pause", "0", *x, env=key(acct))  # noqa: E731

    # ---- what may be loaded ----
    def fixed(name, change):
        b = copy.deepcopy(BUILD)
        change(b)
        return go("check", folder("c-" + name, b))
    code, out = go("check", folder("ok"))
    check("ghl build: a good build file passes, and says texts need a number and approval first", code == 0 and "carrier approval" in out, out)
    for name, want, change in (
            ("dash", "long dash", lambda b: b["sequences"][0]["messages"][0].update(body="Here \u2014 it is")),
            ("blank", "blank or a tag", lambda b: b["sequences"][0]["messages"][0].update(body="Book here: [needs you: A booking link]")),
            ("merge", "blank or a tag", lambda b: b["sequences"][0]["messages"][0].update(body="Hi {{first name}}")),
            ("stop", "Reply STOP", lambda b: b["sequences"][0]["messages"][1].update(body="Harbor Books here. Did it open?")),
            ("who", "name the business", lambda b: b["sequences"][0]["messages"][1].update(body="Did it open? Reply STOP to opt out.")),
            ("long", "Keep it under", lambda b: b["sequences"][0]["messages"][1].update(body="Harbor Books. " + "word " * 80 + "Reply STOP to opt out.")),
            ("subject", "no subject", lambda b: b["sequences"][0]["messages"][0].pop("subject")),
            ("together", "no wait", lambda b: b["sequences"][0]["messages"][1].pop("wait")),
            ("twice", "already starts another", lambda b: b["sequences"][1].update(tag="asked-for-checklist")),
            ("post", "long dash", lambda b: b["social"][0].update(text="A \u2013 B")),
            ("later-text", "every text must say how to stop", lambda b: b["sequences"][0]["messages"].append({"wait": {"value": 1, "unit": "days"}, "channel": "text", "body": "Dana here. Shall I look at yours? Reply YES."})),
            ("no-address", "a street address, a PO box", lambda b: b.pop("mailing_address")),
            ("blank-address", "a street address, a PO box", lambda b: b.update(mailing_address="  ")),
            ("tag-address", "a placeholder", lambda b: b.update(mailing_address="{{location.full_address}}")),
            ("made-up-address", "a placeholder", lambda b: b.update(mailing_address="123 Main Street, Anytown, AZ 85000")),
            ("asked-address", "a placeholder", lambda b: b.update(mailing_address="[needs you: a mailing address], AZ 85000")),
            ("email-address", "does not look like a full address", lambda b: b.update(mailing_address="dana@harborbooks.org, 85000")),
            ("town-only", "does not look like a full address", lambda b: b.update(mailing_address="Sampletown, Arizona")),
            ("own-unsubscribe", "take the unsubscribe tag out", lambda b: b["sequences"][0]["messages"][0].update(body="Hi. {{email.unsubscribe_link}}"))):
        code, out = fixed(name, change)
        check(f"ghl build: refuses {name}: {want}", code == 1 and "FIX" in out and want in out, out[:200])
    for v, name in (("", "no words"), ("for review", "a note that is not a yes")):
        b = copy.deepcopy(BUILD)
        b["approved"] = v
        f = folder("ok-" + (v or "none").replace(" ", ""), b)
        a0 = Account()
        code, out = go("push", f, "--yes", env={"GHL_TOKEN": TOKEN, "GHL_LOCATION_ID": LOC, "GHL_API_BASE": a0.url})
        check(f"ghl build: {name} never loads anything, though it can be checked and shown", code == 1 and "approved" in out and not a0.calls and go("check", f)[0] == 0 and go("page", f, f.parent / "p.html")[0] == 0, out)
        a0.stop()
    f = folder("rules")
    (f.parent.parent / "run.json").write_text(json.dumps({"scope": "event", "steps": [], "decisions": [{"key": "never_claim", "value": "that I can lower anyone's premium"}, {"key": "guarantee", "value": "No guarantee yet"}]}))
    for body, want in (("I can lower your premium.", "refuses to claim"), ("I will refund you in full.", "guarantee or refund"), ("My clients tell me it helps.", "clients the builder has not said"),
                       ("Trusted by hundreds of owners.", "clients the builder has not said"), ("You save 30%.", "figure nobody confirmed")):
        b = copy.deepcopy(BUILD)
        b["sequences"][1]["messages"][0]["body"] = body
        f.write_text(json.dumps(b))
        code, out = go("check", f)
        check(f"ghl build: held to the builder's own rules: “{body}”", code == 1 and want in out, out)
    f.write_text(json.dumps(BUILD))
    check("ghl build: honest copy passes those rules", go("check", f)[0] == 0, go("check", f)[1])
    code, out = go("plan", folder("plan"))
    check("ghl build: the plan counts everything in plain words and changes nothing", code == 0 and "2 automations holding 3 emails and 1 text, 2 social posts, and one pipeline" in out and "Nothing was changed" in out, out)
    f = folder("page")
    code, out = go("page", f, f.parent / "p.html")
    pg = (f.parent / "p.html").read_text() if code == 0 else ""
    check("ghl build: the page shows every message in full, safely, before anything is loaded",
          code == 0 and all(m["body"].split("\n")[-1] in pg.replace("&#x27;", "'") for s in BUILD["sequences"] for m in s["messages"]) and "&lt;today&gt;" in pg and "switched off" in pg)

    # ---- with the saved key ----
    b = copy.deepcopy(BUILD)
    b.pop("mailing_address")
    acct, f = Account(), folder("noaddress", b)
    code, out = push(f, acct, "--yes")
    n1, _o = go("next", f, "--location", LOC)
    check("ghl build: with no mailing address nothing is loaded, by the key or the connector, and no call is made", code == 1 and n1 == 1 and "mailing_address" in out and not acct.calls, out)
    code, out = go("page", f, f.parent / "p.html")
    pg = (f.parent / "p.html").read_text() if code == 0 else ""
    check("ghl build: the page can still be shown, and says the address is needed", code == 0 and pg.count("Your mailing address goes here.") == 3, out)
    acct.stop()
    b["sequences"] = [{"name": "Only texts", "tag": "text-me", "messages": [{"channel": "text", "body": "Harbor Books here. Reply STOP to opt out."}]}]
    check("ghl build: a build with no email needs no address", go("check", folder("onlytexts", b))[0] == 0)
    acct, f = Account(), folder("push")
    code, out = push(f, acct)
    check("ghl build: without the builder's go-ahead nothing is made, and the account is named", code == 1 and "Harbor Books test" in out and not acct.made(), out[-200:])
    code, out = push(f, acct, "--yes")
    check("ghl build: a push makes the tags, the pipeline, both automations and both posts", code == 0 and len(acct.flows) == 2 and len(acct.posts) == 2 and len(acct.pipes) == 1 and {"asked-for-checklist", "had-a-call"} <= {t["name"] for t in acct.tags}, out)
    check("ghl build: everything is a draft, and nothing was published, changed or deleted", not acct.problems and all(w["status"] == "draft" for w in acct.flows) and all(p["status"] == "draft" for p in acct.posts), acct.problems)
    w = acct.flows[0]
    check("ghl build: the automation runs wait, message, wait, message in order", [a["type"] for a in w["actions"]] == ["email", "wait", "sms", "wait", "email"] and len(w["edges"]) == 4)
    check("ghl build: it starts on its own tag only", w["triggers"][0]["conditions"] == [{"field": "tagsAdded", "operator": "index-of-true", "value": "asked-for-checklist"}])
    h = w["actions"][0]["attributes"]
    check("ghl build: an email keeps its name field, links its address and escapes the rest",
          "Hi {{contact.first_name}}," in h["html"] and '<a href="https://harbor.example.com/list">' in h["html"] and "&lt;today&gt;" in h["html"] and set(h) == {"subject", "html"} and "senderAddress" not in w["settings"], h)
    mails = [a["attributes"]["html"] for x in acct.flows for a in x["actions"] if a["type"] == "email"]
    check("ghl build: every email ends with the business, its address and one unsubscribe link, after the builder's own words",
          len(mails) == 3 and all(x.count("{{email.unsubscribe_link}}") == 1 and x.endswith(">Unsubscribe</a></p>") and '<a href="{{email.unsubscribe_link}}" ' in x
                                  and ">Harbor Books &lt;LLC&gt;, PO Box 0000, Sampletown, AZ 85000<br>" in x and x.index("</p>") < x.index("PO Box") for x in mails), mails)
    texts = [a["attributes"]["body"] for x in acct.flows for a in x["actions"] if a["type"] == "sms"]
    check("ghl build: every text says how to stop, and carries no email footer", texts and all("STOP" in x and "PO Box" not in x and "unsubscribe" not in x for x in texts), texts)
    check("ghl build: one person gets a sequence once, unless the build says it may repeat", w["settings"]["allowReEntry"] is False)
    check("ghl build: the posts belong to a connected account and to the one person who works there",
          [c[2]["accountIds"] == ["acc_fb"] and c[2]["userId"] == "person0" for c in acct.calls if c[1].endswith("/posts")] == [True, True])
    st = acct.pipes[0]["stages"]
    check("ghl build: a no is worth nothing in the forecast, and the pipeline shows in the reports", [x["stageWinProbability"] for x in st] == [25, 50, 75, 100, 0] and acct.pipes[0]["showInFunnel"] is True, st)
    check("ghl build: messages go out in the day, and a reply stops them", (w["settings"]["window"]["start"], w["settings"]["window"]["end"]) == ("08:00", "20:00") and w["settings"]["stopOnResponse"] is True)
    rep = (f.parent / "GHL_Build_Report.md").read_text()
    check("ghl build: the report says it is all off and what only the builder can do", "Nothing has been sent or posted" in rep and "Publish" in rep and "carrier registration" in rep and "you may see two" in rep and "add what starts it" not in rep and "Form Submitted" in rep)
    check("ghl build: the key is in no file and no output", TOKEN not in out and not [p for p in f.parent.iterdir() if TOKEN in p.read_text()])
    n = len(acct.made())
    code, _o = push(f, acct, "--yes")
    check("ghl build: running it again makes nothing twice", code == 0 and len(acct.made()) == n)
    (f.parent / "build_state.json").unlink()
    code, out = push(f, acct, "--yes")
    check("ghl build: even with its own notes lost, it finds what is there and makes nothing twice", code == 0 and len(acct.made()) == n and "was already there" in out, out[-300:])
    acct.stop()

    # ---- trouble ----
    acct, f = Account(), folder("lost")
    acct.lose = {"Harbor Books: Welcome"}
    code, out = push(f, acct, "--yes")
    check("ghl build: an answer lost on the way is checked in the account, never sent again", code == 0 and len(acct.flows) == 2, out[-300:])
    acct.stop()
    acct, f = Account(), folder("busy")
    acct.fail = [429, 503]
    code, out = push(f, acct, "--yes")
    check("ghl build: too busy is waited out", code == 0 and len(acct.flows) == 2 and len(acct.posts) == 2, out[-300:])
    acct.stop()
    acct, f = Account(labs=False), folder("labs")
    code, out = push(f, acct, "--yes")
    check("ghl build: with the Labs switch off it says where the switch is and makes nothing", code == 4 and "Workflows API & MCP" in out and "Labs" in out and not acct.made(), out)
    acct.stop()
    acct, f = Account(), folder("key")
    code, out = go("push", f, "--yes", env={**key(acct), "GHL_TOKEN": "wrong"})
    check("ghl build: a key that is not accepted stops it in plain words", code == 4 and "did not accept the token" in out and not acct.made(), out)
    acct.stop()
    acct, f = Account(), folder("live")
    acct.live = True
    code, out = push(f, acct, "--yes")
    check("ghl build: if the account ever made one that is on, it stops at once and says to switch it off", code == 6 and "STOP" in out and len(acct.flows) == 1 and "Switch these off now" in go("report", f)[1], out)
    acct.stop()
    unclear = {"kind": "trigger", "type": "contact_tag", "name": "Contact tag"}
    acct, f = Account(types=(EMAIL, unclear)), folder("unclear")
    code, out = push(f, acct, "--yes")
    check("ghl build: when the account does not say how to name one tag, the automation gets no trigger and the builder is told how to add it",
          code == 0 and all(w["triggers"] == [] for w in acct.flows) and "add what starts it" in out and "`had-a-call`" in out, out[-400:])
    acct.stop()
    odd = copy.deepcopy(EMAIL)
    odd["fields"].append({"field": "templateId", "required": True})
    acct, f = Account(types=(odd, TRIGGER)), folder("odd")
    code, out = push(f, acct, "--yes")
    check("ghl build: when the email step needs something unknown, nothing is made", code == 3 and "templateId" in out and not acct.made(), out)
    acct.stop()

    # ---- through GoHighLevel's own connector: the script says each call, the session makes it ----
    acct, f = Account(), folder("connector")
    code, out = go("next", f)
    check("ghl build: through the connector it asks which account first", code == 1 and "Which account" in out)

    def talk(f, acct, whole=False):
        """What a session does with the connector: hand over each call as it stands, and record the answer."""
        for rounds in range(60):
            code, out = go("next", f, "--location", LOC)
            if code or out.startswith("DONE"):
                return rounds, code, out
            c = json.loads(out)
            x = c["execute_operation"]
            method, path = OPS[x["operationId"]]
            if x["locationId"] != LOC or "locationId" in json.dumps(x["params"]) or (x["params"].get("body") and not x.get("idempotencyKey")):
                acct.problems.append("a call that is not held to the account: " + x["operationId"])
            status, ans = acct.answer(method, path.format(LOC), {"locationId": LOC, **x["params"].get("query", {})}, x["params"].get("body"), {"Authorization": "Bearer " + TOKEN, "Version": "v3"})
            ans = {"success": status < 400, "status": status, "operationId": x["operationId"], "data": ans, "nextStep": "Return the operation result to the user."}
            if c["key"] == "shapes":
                (f.parent / "types.json").write_text(json.dumps(ans))
                code, out = go("shapes", f, "--from", f.parent / "types.json")
            elif c["key"].startswith("workflow:") and not whole:
                code, out = go("did", f, c["key"], "--id", ans["data"]["workflowId"], "--status", ans["data"]["status"])
            else:
                code, out = go("did", f, c["key"], "--answer", "-", stdin=json.dumps(ans))
            if code:
                return rounds, code, out
        return rounds, 9, "never done"
    rounds, code, out = talk(f, acct)
    check("ghl build: through the connector the same things are made, one call at a time, all drafts",
          out.startswith("DONE") and len(acct.flows) == 2 and len(acct.posts) == 2 and len(acct.pipes) == 1 and not acct.problems, (rounds, out[-300:], acct.problems))
    check("ghl build: through the connector it takes few calls: the account checks each automation as it makes it", rounds <= 17 and not [c for c in acct.calls if c[1].endswith("/validate")], rounds)
    code, out = go("next", f, "--location", "AnotherAccount0001")
    check("ghl build: one build never goes to two accounts", code == 1 and "another account" in out)
    acct.stop()
    acct, f = Account(social=False), folder("nosocial")
    _r, code, out = talk(f, acct, whole=True)
    rep = go("report", f)[1]
    check("ghl build: with no social account connected the rest goes in, and the posts wait with the reason",
          code == 0 and "social posts wait" in out and len(acct.flows) == 2 and not acct.posts and not acct.problems and "not loaded yet" in rep and "Load my posts" in rep and "Not finished" not in rep, (out, rep, acct.problems))
    acct.social, n = Account().social, len(acct.flows)
    go("recheck", f)
    _r, code, out = talk(f, acct)
    check("ghl build: “Load my posts” later brings in only the posts", code == 0 and len(acct.posts) == 2 and len(acct.flows) == n and "not loaded yet" not in go("report", f)[1], out)
    acct.stop()
    acct, f = Account(social=False), folder("nosocial-key")
    code, out = push(f, acct, "--yes")
    check("ghl build: the same with a saved key", code == 0 and len(acct.flows) == 2 and not acct.posts and "Load my posts" in out, out[-300:])
    acct.stop()
    acct, f = Account(people=2), folder("two")
    _r, code, out = talk(f, acct)
    check("ghl build: with two people in the account it asks which one, and never names someone from another account", code == 3 and "Dana 0" in out and "Dana 1" in out and "Someone else" not in out and not acct.posts, out)
    code, out = push(folder("two-key"), acct, "--yes", "--user", "person1")
    check("ghl build: told which person, the posts go in under them", code == 0 and [c[2]["userId"] for c in acct.calls if c[1].endswith("/posts")] == ["person1", "person1"], out[-300:])
    acct.stop()
    acct, f = Account(), folder("sender", {**BUILD, "from_email": "dana@harbor.example.com", "sequences": [{**BUILD["sequences"][1], "repeat": True}]})
    code, out = push(f, acct, "--yes")
    w = acct.flows[0]["settings"] if acct.flows else {}
    check("ghl build: a sending address already set up goes in with the name, in one place", w.get("senderAddress") == {"from_email": "dana@harbor.example.com", "from_name": "Dana at Harbor Books"} and w.get("allowReEntry") is True, w)
    acct.stop()
    acct, f = Account(), folder("spanish", {**BUILD, "language": "es"})
    push(f, acct, "--yes")
    check("ghl build: the foot of a Spanish build is in Spanish", acct.flows and all("¿Prefieres no recibir estos correos?" in a["attributes"]["html"] and ">Darme de baja</a></p>" in a["attributes"]["html"] for x in acct.flows for a in x["actions"] if a["type"] == "email"))
    acct.stop()
    code, out = go("did", folder("nostatus"), "workflow:had-a-call", "--id", "w-made-up-1")
    check("ghl build: an automation is never recorded without the status the account gave", code == 1 and "--status" in out, out)
    f = folder("on")
    go("next", f, "--location", LOC)
    code, out = go("did", f, "workflow:had-a-call", "--id", "w-made-up-1", "--status", "published")
    check("ghl build: one that comes back switched on stops everything", code == 6 and "STOP" in out, out)
    f.write_text(json.dumps({**BUILD, "from_email": "Dana"}))
    check("ghl build: a sending address must be an address", go("check", f)[0] == 1)
    src = SCRIPT.read_text()
    check("ghl build: the script has no way to publish, change or delete", not re.search(r'"(PUT|DELETE|PATCH)"', src) and "published" not in src and "/status" not in src)
