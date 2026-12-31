"""The GoHighLevel build (scripts/ghl_build.py) against a local stand-in for the account. Called by run_tests.py.

The stand-in answers the endpoints the script uses, in the shapes GoHighLevel's documentation gives (December 2026), and
refuses anything else: a publish, a change or a delete is recorded as a problem. How the real account describes its email
step and its tag trigger has not been seen yet, so both the full case and the unclear case are tested here."""
import copy, http.server, json, os, re, subprocess, sys, tempfile, threading, urllib.parse
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/buildroom-autopilot/scripts/ghl_build.py"
TOKEN, LOC = "pit-made-up-token", "LocMadeUp000000001"
EMAIL = {"kind": "action", "type": "send_email", "name": "Send email", "fields": [
    {"name": "subject", "fieldType": "string", "required": True}, {"name": "html", "fieldType": "string", "required": True},
    {"name": "from_name", "fieldType": "string", "required": False}, {"name": "from_email", "fieldType": "string", "required": False}]}
TRIGGER = {"kind": "trigger", "type": "contact_tag", "name": "Contact tag", "triggerFilters": {"fields": [
    {"field": "tagsAdded", "operators": ["index-of-true"]}, {"field": "tagsRemoved", "operators": ["index-of-true"]}]}}
BUILD = {
    "business": "Harbor Books", "from_name": "Dana at Harbor Books", "approved": "Yes, load them",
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

    def __init__(self, types=(EMAIL, TRIGGER), labs=True):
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
            elif a["type"] == "send_email" and not (at.get("subject") and at.get("html")):
                errs.append("email needs subject and html")
            elif a["type"] not in ("sms", "wait", "send_email"):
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
            return 200, {"location": {"id": LOC, "name": "Harbor Books test"}}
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
            ("post", "long dash", lambda b: b["social"][0].update(text="A \u2013 B"))):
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
    for body, want in (("I can lower your premium.", "refuses to claim"), ("I will refund you in full.", "guarantee or refund"), ("My clients tell me it helps.", "clients the member has not said"),
                       ("Trusted by hundreds of owners.", "clients the member has not said"), ("You save 30%.", "figure nobody confirmed")):
        b = copy.deepcopy(BUILD)
        b["sequences"][1]["messages"][0]["body"] = body
        f.write_text(json.dumps(b))
        code, out = go("check", f)
        check(f"ghl build: held to the member's own rules: “{body}”", code == 1 and want in out, out)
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
    acct, f = Account(), folder("push")
    code, out = push(f, acct)
    check("ghl build: without the member's go-ahead nothing is made, and the account is named", code == 1 and "Harbor Books test" in out and not acct.made(), out[-200:])
    code, out = push(f, acct, "--yes")
    check("ghl build: a push makes the tags, the pipeline, both automations and both posts", code == 0 and len(acct.flows) == 2 and len(acct.posts) == 2 and len(acct.pipes) == 1 and {"asked-for-checklist", "had-a-call"} <= {t["name"] for t in acct.tags}, out)
    check("ghl build: everything is a draft, and nothing was published, changed or deleted", not acct.problems and all(w["status"] == "draft" for w in acct.flows) and all(p["status"] == "draft" for p in acct.posts), acct.problems)
    w = acct.flows[0]
    check("ghl build: the automation runs wait, message, wait, message in order", [a["type"] for a in w["actions"]] == ["send_email", "wait", "sms", "wait", "send_email"] and len(w["edges"]) == 4)
    check("ghl build: it starts on its own tag only", w["triggers"][0]["conditions"] == [{"field": "tagsAdded", "operator": "index-of-true", "value": "asked-for-checklist"}])
    h = w["actions"][0]["attributes"]
    check("ghl build: an email keeps its name field, links its address and escapes the rest",
          "Hi {{contact.first_name}}," in h["html"] and '<a href="https://harbor.example.com/list">' in h["html"] and "&lt;today&gt;" in h["html"] and h["from_name"] == "Dana at Harbor Books", h)
    check("ghl build: messages go out in the day, and a reply stops them", (w["settings"]["window"]["start"], w["settings"]["window"]["end"]) == ("08:00", "20:00") and w["settings"]["stopOnResponse"] is True)
    rep = (f.parent / "GHL_Build_Report.md").read_text()
    check("ghl build: the report says it is all off and what only the member can do", "Nothing has been sent or posted" in rep and "Publish" in rep and "carrier registration" in rep and "Add New Trigger" not in rep)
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
    check("ghl build: when the account does not say how to name one tag, the automation gets no trigger and the member is told how to add it",
          code == 0 and all(w["triggers"] == [] for w in acct.flows) and "Add New Trigger" in out and "`had-a-call`" in out, out[-400:])
    acct.stop()
    odd = copy.deepcopy(EMAIL)
    odd["fields"].append({"name": "templateId", "required": True})
    acct, f = Account(types=(odd, TRIGGER)), folder("odd")
    code, out = push(f, acct, "--yes")
    check("ghl build: when the email step needs something unknown, nothing is made", code == 3 and "templateId" in out and not acct.made(), out)
    acct.stop()

    # ---- through GoHighLevel's own connector: the script says each call, the session makes it ----
    acct, f = Account(), folder("connector")
    code, out = go("next", f)
    check("ghl build: through the connector it asks which account first", code == 1 and "Which account" in out)
    rounds, code = 0, 0
    while rounds < 60:
        rounds += 1
        code, out = go("next", f, "--location", LOC)
        if code or out.startswith("DONE"):
            break
        c = json.loads(out)
        u = urllib.parse.urlparse(c["path"])
        _s, ans = acct.answer(c["method"], u.path, dict(urllib.parse.parse_qsl(u.query)), c["body"], {"Authorization": "Bearer " + TOKEN, "Version": c["version"]})
        if c["key"] == "shapes":
            (f.parent / "types.json").write_text(json.dumps(ans))
            go("shapes", f, "--from", f.parent / "types.json")
        else:
            code, out = go("did", f, c["key"], "--answer", "-", stdin=json.dumps(ans))
            if code:
                break
    check("ghl build: through the connector the same things are made, one call at a time, all drafts",
          out.startswith("DONE") and len(acct.flows) == 2 and len(acct.posts) == 2 and len(acct.pipes) == 1 and not acct.problems, (rounds, out[-300:], acct.problems))
    code, out = go("next", f, "--location", "AnotherAccount0001")
    check("ghl build: one build never goes to two accounts", code == 1 and "another account" in out)
    acct.stop()
    src = SCRIPT.read_text()
    check("ghl build: the script has no way to publish, change or delete", not re.search(r'"(PUT|DELETE|PATCH)"', src) and "published" not in src and "/status" not in src)
