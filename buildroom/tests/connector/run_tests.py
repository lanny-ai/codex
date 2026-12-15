#!/usr/bin/env python3
"""Tests for the Build Room connector (pilot MCP server).

Usage:  python3 buildroom/tests/connector/run_tests.py
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import json, re, shutil, subprocess, tempfile, threading, urllib.error, urllib.request  # noqa: E402
from datetime import date, datetime, timedelta, timezone  # noqa: E402
from http.server import ThreadingHTTPServer  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
CON = ROOT / "connector"
sys.path.insert(0, str(CON))
import server  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    ok = bool(ok)
    RESULTS.append(ok)
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   [{detail}]"))


def members_cli(path, *args):
    return subprocess.run([sys.executable, "-B", str(CON / "members.py"), "--members", str(path), "--base-url", "https://example.test", *args],
                          capture_output=True, text=True)


def post(url, obj, key=None, raw=None):
    data = raw if raw is not None else json.dumps(obj).encode()
    req = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
    if key:
        req.add_header("Authorization", "Bearer " + key)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            body = r.read()
            return r.status, (json.loads(body) if body else None), dict(r.headers)
    except urllib.error.HTTPError as e:
        body = e.read()
        return e.code, (json.loads(body) if body else None), dict(e.headers)


def call(url, key, tool, args=None, mid=1):
    return post(url, {"jsonrpc": "2.0", "id": mid, "method": "tools/call", "params": {"name": tool, "arguments": args or {}}}, key)


def text(resp):
    return resp["result"]["content"][0]["text"], resp["result"]["isError"]


def main():
    tmp = Path(tempfile.mkdtemp(prefix="br-connector-"))
    mf, log = tmp / "members.json", tmp / "usage.jsonl"
    try:
        # ---- members.py ------------------------------------------------------------
        p = members_cli(mf, "add", "Pilot@Example.com", "--until", (date.today() + timedelta(days=30)).isoformat(), "--name", "Pat")
        key = next((w for w in p.stdout.split() if w.startswith("br_")), None)
        check("members add: prints a key once, with both connection forms", p.returncode == 0 and key and f"/mcp/{key}" in p.stdout and f"Bearer {key}" in p.stdout, p.stdout)
        stored = mf.read_text()
        check("members.json keeps only the key's sha256, never the key", key not in stored and server.key_hash(key) in stored)
        check("members.json is private to the owner (mode 600)", (mf.stat().st_mode & 0o077) == 0)
        check("email stored lower-case", '"pilot@example.com"' in stored)
        check("adding the same member twice is refused", members_cli(mf, "add", "pilot@example.com").returncode == 1)
        lapsed_key = next(w for w in members_cli(mf, "add", "gone@example.com").stdout.split() if w.startswith("br_"))
        members_cli(mf, "lapse", "gone@example.com")
        old_key = next(w for w in members_cli(mf, "add", "old@example.com", "--until", (date.today() - timedelta(days=30)).isoformat()).stdout.split() if w.startswith("br_"))
        grace_key = next(w for w in members_cli(mf, "add", "grace@example.com", "--until", (date.today() - timedelta(days=3)).isoformat()).stdout.split() if w.startswith("br_"))
        check("members list shows status without keys", "gone@example.com" in members_cli(mf, "list").stdout and "br_" not in members_cli(mf, "list").stdout)
        check("members.py rejects a bad date", members_cli(mf, "add", "x@example.com", "--until", "next week").returncode != 0)

        # ---- the server ---------------------------------------------------------------
        app = server.build_app(mf, ROOT / "skills", ROOT / "rollout/releases/README.md", log)
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(app))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{httpd.server_port}"
        url = base + "/mcp"

        s, r, h = post(url, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}, key)
        check("initialize: 200, server info, tools capability, instructions", s == 200 and r["result"]["serverInfo"]["name"] == "buildroom"
              and "tools" in r["result"]["capabilities"] and "Business File" in r["result"]["instructions"], r)
        check("initialize: echoes a supported protocol version, issues a session id", r["result"]["protocolVersion"] == "2025-06-18" and h.get("Mcp-Session-Id"))
        s, r, _ = post(url, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "1999-01-01"}}, key)
        check("initialize: an unknown version gets the newest supported", r["result"]["protocolVersion"] == server.PROTOCOL_VERSIONS[0])
        s, r, _ = post(url, {"jsonrpc": "2.0", "method": "notifications/initialized"}, key)
        check("notification: 202 with no body", s == 202 and r is None, s)
        s, r, _ = post(url, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, key)
        names = [t["name"] for t in r["result"]["tools"]]
        check("tools/list: the nine Build Room tools", names == ["buildroom_status", "buildroom_list_sessions", "buildroom_find_tool", "buildroom_start_session", "buildroom_get_file", "buildroom_whats_new",
                                                                  "buildroom_report", "buildroom_sharing", "buildroom_benchmarks"], names)
        check("ping answers", post(url, {"jsonrpc": "2.0", "id": 3, "method": "ping"}, key)[1]["result"] == {})
        check("unknown method: JSON-RPC -32601", post(url, {"jsonrpc": "2.0", "id": 4, "method": "nope"}, key)[1]["error"]["code"] == -32601)

        # ---- access ---------------------------------------------------------------------
        check("no key: 401", post(url, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})[0] == 401)
        check("unknown key: 401 at connection time", post(url, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}, "br_wrong")[0] == 401)
        t, err = text(call(url, key, "buildroom_status")[1])
        check("current member: status says current", not err and "current (pilot@example.com)" in t, t)
        s, r, _ = post(f"{url}/{key}", {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "buildroom_status", "arguments": {}}})
        check("key in the URL works (Claude desktop custom connectors)", s == 200 and not r["result"]["isError"])
        t, err = text(call(url, lapsed_key, "buildroom_start_session", {"skill": "buildroom-os"})[1])
        check("lapsed member: refused politely, told their files stay on their computer", err and "not current" in t and "stay on your computer" in t, t)
        check("lapsed member can still connect (so they see why)", post(url, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}, lapsed_key)[0] == 200)
        t, err = text(call(url, old_key, "buildroom_list_sessions")[1])
        check("expired past the grace period: refused", err and "expired" in t, t)
        t, err = text(call(url, grace_key, "buildroom_list_sessions")[1])
        check("expired 3 days ago, inside the 7-day grace: allowed", not err, t)
        members_cli(mf, "reactivate", "gone@example.com")
        check("reactivate takes effect without a restart", not text(call(url, lapsed_key, "buildroom_status")[1])[1])
        new = next(w for w in members_cli(mf, "new-key", "pilot@example.com").stdout.split() if w.startswith("br_"))
        check("new-key: the old key stops at once, the new one works",
              post(url, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, key)[0] == 401 and not text(call(url, new, "buildroom_status")[1])[1])
        key = new

        # ---- content ----------------------------------------------------------------------
        t, err = text(call(url, key, "buildroom_list_sessions")[1])
        n_skills = len([d for d in (ROOT / "skills").iterdir() if (d / "SKILL.md").exists()])
        check(f"list_sessions: all {n_skills} sessions with descriptions", t.count("\n- buildroom-") == n_skills and "buildroom-continuity:" in t, t[:200])
        t, err = text(call(url, key, "buildroom_start_session", {"skill": "buildroom-search-answer-engine"})[1])
        skill_md = (ROOT / "skills/buildroom-search-answer-engine/SKILL.md").read_text()
        check("start_session: the exact SKILL.md, then its file list", t.startswith(skill_md) and "references/answer-standard.md" in t and "scripts/publish.py" in t)
        check("start_session: says the Business File stays on the member's computer", "Business File on their computer only" in t)
        t, err = text(call(url, key, "buildroom_get_file", {"skill": "buildroom-search-answer-engine", "path": "references/answer-standard.md"})[1])
        check("get_file: a listed reference, byte for byte", t == (ROOT / "skills/buildroom-search-answer-engine/references/answer-standard.md").read_text())
        for bad in ("../../../etc/passwd", "references/../SKILL.md", "/etc/passwd", "references/nope.md", "SKILL.md", "references\\..\\x"):
            check(f"get_file refuses {bad!r}", text(call(url, key, "buildroom_get_file", {"skill": "buildroom-os", "path": bad})[1])[1])
        # a session's scripts read files from assets/, and some references sit in a folder: all of it must be reachable
        t, _ = text(call(url, key, "buildroom_start_session", {"skill": "buildroom-local-presence-audit"})[1])
        check("start_session: lists the audit's checklist file and says to keep the folder layout", "- assets/findings.json" in t and "scripts/ beside assets/" in t)
        t, err = text(call(url, key, "buildroom_get_file", {"skill": "buildroom-local-presence-audit", "path": "assets/findings.json"})[1])
        check("get_file: an assets file, byte for byte", not err and t == (ROOT / "skills/buildroom-local-presence-audit/assets/findings.json").read_text())
        t, err = text(call(url, key, "buildroom_get_file", {"skill": "buildroom-video-director", "path": "references/playbooks/ad.md"})[1])
        check("get_file: a reference inside a folder", not err and t == (ROOT / "skills/buildroom-video-director/references/playbooks/ad.md").read_text())
        missing, odd = [], []
        for sk in sorted((ROOT / "skills").iterdir()):
            if not (sk / "SKILL.md").exists():
                continue
            listed = text(call(url, key, "buildroom_start_session", {"skill": sk.name})[1])[0]
            for sub in ("references", "scripts", "assets"):
                for f in (sk / sub).rglob("*") if (sk / sub).is_dir() else []:
                    if f.is_file() and "__pycache__" not in f.parts and f"- {f.relative_to(sk).as_posix()}\n" not in listed + "\n":
                        missing.append(f"{sk.name}/{f.relative_to(sk).as_posix()}")
            odd += [f"{sk.name}/{x.name}" for x in sk.iterdir() if x.is_dir() and x.name not in ("references", "scripts", "assets")]
        check("every file of every session is on its list, so none is out of a member's reach", not missing, missing[:8])
        binary = [f"{sk.name}/{f.relative_to(sk).as_posix()}" for sk in (ROOT / "skills").iterdir() if (sk / "SKILL.md").exists()
                  for sub in ("references", "scripts", "assets") for f in ((sk / sub).rglob("*") if (sk / sub).is_dir() else [])
                  if f.is_file() and "__pycache__" not in f.parts and f.suffix not in server.FILE_TYPES]
        check("every session file is a text file the connector serves (no pictures or other binary files)", not binary, binary[:8])
        check("no session keeps files in a folder the connector does not serve", not odd, odd[:8])
        import tempfile as _tf, subprocess as _sp
        got = Path(_tf.mkdtemp()) / "buildroom-local-presence-audit"
        listed = text(call(url, key, "buildroom_start_session", {"skill": "buildroom-local-presence-audit"})[1])[0]
        for rel in re.findall(r"^- ((?:scripts|assets)/\S+)$", listed, re.M):
            (got / rel).parent.mkdir(parents=True, exist_ok=True)
            (got / rel).write_text(text(call(url, key, "buildroom_get_file", {"skill": "buildroom-local-presence-audit", "path": rel})[1])[0])
        r = _sp.run([sys.executable, "-B", str(got / "scripts/audit.py"), "catalog"], capture_output=True, text=True, timeout=60)
        check("the audit script runs from files fetched through the connector alone", r.returncode == 0 and "profile-claimed" in r.stdout, r.stderr[-300:])
        # the finder: a member says what they need in their own words, and never has to know a tool's name
        def found(need):
            t, err = text(call(url, key, "buildroom_find_tool", {"need": need})[1])
            return [l[2:].split(":")[0].replace("buildroom-", "") for l in t.splitlines() if l.startswith("- buildroom-")], t, err
        for need, want in (("I need to get more customers", "leadgen"), ("people call and nobody rings them back", "never-miss-a-lead"),
                           ("my old customers stopped coming in", "bring-them-back"), ("what should I charge", "signature-offer"),
                           ("I have too many half done projects", "triage"), ("check a local business for a client", "local-presence-audit"),
                           ("I do not know where to start", "os"), ("my website looks bad", "website-design-studio"),
                           ("here are my interview notes", "idea-lab"), ("prepare my interview questions", "idea-lab"), ("new product for my existing customers", "idea-lab"),
                           ("interview questions for a new hire", "hiring-kit"), ("I am hiring an assistant", "hiring-kit"), ("get more customers", "leadgen"),
                           ("job interview questions", "hiring-kit"), ("candidate interview notes", "hiring-kit"), ("for my new hire, here are my interview notes", "hiring-kit"), ("interview questions for staff", "hiring-kit"),
                           ("interview questions for my receptionist opening", "hiring-kit"), ("my interview notes for the open position", "hiring-kit"), ("prepare interview questions to vet a contractor", "hiring-kit"),
                           ("here are my notes from interviewing a candidate", "hiring-kit"), ("help me interview potential customers about their problem", "idea-lab"), ("a new service for clients I already have", "idea-lab"),
                           ("here is a transcript of my call with a customer", "idea-lab"), ("what else could I sell to my current customers", "idea-lab"), ("my customers keep asking for something I do not sell", "idea-lab"),
                           ("I interviewed three salon owners yesterday, what next", "idea-lab"),
                           ("questions for interviewing a nanny", "hiring-kit"), ("interview scorecard for a sales rep", "hiring-kit"),
                           ("build my foundation", "autopilot"), ("fill in my business file", "autopilot"), ("set up my foundation", "autopilot"), ("run the foundation", "autopilot"),
                           ("build my business file", "autopilot"), ("where do I start", "os")):
            got, _, err = found(need)
            check(f"find_tool: {need!r} leads to {want}", not err and got[:1] == [want], got[:4])
        for need, want in (("hirng someone", "hiring-kit"), ("make a vidoe", "video-director"), ("webnar", "webinar-builder"), ("posisioning", "positioning-messaging")):
            got, _, _ = found(need)
            check(f"find_tool: a typo still finds it ({need!r})", want in got[:2], got[:4])
        for need, want in (("quiero conseguir más clientes", "leadgen"), ("escribir mi libro", "book-builder"), ("guion de ventas", "sales-script"),
                           ("página de ventas", "offer-page-copy"), ("¿cuánto debo cobrar?", "signature-offer"), ("contratar a alguien", "hiring-kit"),
                           ("construye mi base", "autopilot"), ("quiero llenar mi business file", "autopilot"), ("¿dónde empiezo?", "os")):
            got, _, err = found(need)
            check(f"find_tool in Spanish: {need!r} leads to {want}", not err and got[:1] == [want], got[:4])
        got, t, err = found("zzzqqq")
        check("find_tool: no match says to read the full list before saying nothing fits", not err and not got and "buildroom_list_sessions" in t and "does not mean none fits" in t)
        got, t, _ = found("I need to get more customers")
        check("find_tool: at most six, and it tells the assistant to judge by meaning", 1 <= len(got) <= 6 and "judge by meaning" in t)
        for bad in ("", "   ", None, 7):
            check(f"find_tool refuses need {bad!r}", text(call(url, key, "buildroom_find_tool", {"need": bad})[1])[1])
        guide_html = (ROOT / "connector/guide.html").read_text()
        slugs = set(re.findall(r'^ \["[a-z]+","([a-z0-9-]+)"', guide_html, re.M))
        rules = server.need_rules()
        check("finder: the guide and the connector read the same word groups and situation rules", len(server.alike_groups()) >= 20 and len(rules) >= 10)
        check("finder: every situation rule names real tools, and each pattern is valid", all(set(sl) <= slugs and (ROOT / "skills" / f"buildroom-{sl[0]}").is_dir() and re.compile(pt) for pt, sl in rules),
              [sl for _, sl in rules if not set(sl) <= slugs])
        rows = re.findall(r'^ \["([a-z]+)","([a-z0-9-]+)","([^"]+)","([^"]+)","([^"]+)"', guide_html, re.M)
        cats = re.findall(r'^  \["([a-z]+)", "([^"]+)", "([^"]+)"', guide_html, re.M)
        check("guide: the foundation is the first area, named for what it does, with why it comes first", cats[:2] == [
              ("foundation", "Build your foundation", "These fill your Business File, which every other tool reads. Do them first, in this order."),
              ("start", "Start building", "Once your foundation is in place.")] and [c[0] for c in cats] == ["foundation", "start", "clients", "convert", "run", "think"], cats[:2])
        f_order = ["discovery-engine", "ideal-client-avatar", "positioning-messaging", "signature-offer", "compass", "brand-kit"]
        check("guide: the foundation area holds research, the three foundation tools, Compass and Brand Kit, and states that order", sorted(r[1] for r in rows if r[0] == "foundation") == sorted(f_order)
              and "    " + json.dumps(f_order) + "]," in guide_html, [r[1] for r in rows if r[0] == "foundation"])
        check("guide: positioning comes before the offer in the stated order, and the tool rows themselves were not moved (the finder's tie-breaks depend on them)",
              f_order.index("positioning-messaging") < f_order.index("signature-offer")
              and [r[1] for r in rows if r[0] == "foundation" and r[1] in ("signature-offer", "positioning-messaging")] == ["signature-offer", "positioning-messaging"], [r[1] for r in rows if r[0] == "foundation"])
        check("guide: no line still names the foundation as offer then positioning, in either language",
              not re.search(r"offer and positioning|offer and (your |the )positioning|oferta y (tu |su )?posicionamiento", guide_html)
              and "Her ideal client, positioning and offer." in guide_html and "Su cliente ideal, su posicionamiento y su oferta." in guide_html)
        start_html = (ROOT / "connector/start.html").read_text()
        check("start page: the foundation is named as ideal client, positioning and offer, in English and Spanish",
              not re.search(r"offer and positioning|offer and (your |the )positioning|oferta y (tu |su )?posicionamiento", start_html)
              and "Your foundation is your ideal client, your positioning and your offer." in start_html and "Your ideal client, positioning and offer, with every line" in start_html
              and "If you already built your ideal client, positioning and offer in their own sessions" in start_html
              and "Tu base es tu cliente ideal, tu posicionamiento y tu oferta." in start_html and "Tu cliente ideal, tu posicionamiento y tu oferta, con cada línea" in start_html
              and "Si ya creaste tu cliente ideal, tu posicionamiento y tu oferta en sus propias sesiones" in start_html)
        check("guide: Autopilot is not in the foundation area; it starts the next one, with the navigator, the offer page, the funnel and lead capture",
              [r[1] for r in rows if r[0] == "start"] == ["os", "autopilot", "offer-page-copy", "funnel-map", "lead-capture"], [r[1] for r in rows if r[0] == "start"])
        auto_row = next(r for r in rows if r[1] == "autopilot")
        auto_line = next(l for l in guide_html.splitlines() if l.startswith(' ["start","autopilot"')) + guide_html.split(' ["start","autopilot"')[1].split("\n")[1]
        check("guide: Autopilot's card says it runs after the foundation, and the foundation command has one home, the area's heading", auto_row[3] == "Run autopilot"
              and auto_row[4].startswith("After your foundation is approved, drafts your offer page") and "offers to build it first" in auto_row[4]
              and "Build my foundation" not in auto_line and guide_html.count('"Build my foundation"') == 1 and guide_html.count('"Construye mi base"') == 1, auto_row[4][:90])
        check("guide: the one command and its line are written for both languages", '["Build my foundation", "Runs all of this in one go: research first, a few questions to fill the gaps, then your ideal client, positioning and offer for you to review."]' in guide_html
              and 'foundation:["Construye tu base","Estas llenan tu Business File, que todas las demás herramientas leen. Hazlas primero, en este orden.",' in guide_html
              and '["Construye mi base","Hace todo esto de una sola vez: primero investiga,' in guide_html and 'start:["Empieza a construir","Cuando tu base ya está lista."]' in guide_html
              and 'const UPDATED = "2026-12-15"' in guide_html)
        check("guide: the search asks for the member's own words and offers the finder phrase", "Describe what you need" in guide_html and '"Find me a tool for"' in guide_html and "It reads what you mean, not the exact words" in guide_html)
        nav = (ROOT / "skills/buildroom-os/SKILL.md").read_text()
        check("navigator: has the tool finder, matches by meaning and never asks the member to rephrase", "Tool finder" in nav and "Match by meaning, not by words" in nav and "never ask them to rephrase" in nav
              and "find me a tool for" in nav.split("---")[1])
        check("instructions: the assistant is told the member never needs an exact phrase", "buildroom_find_tool" in server.INSTRUCTIONS and server.INSTRUCTIONS[:512].startswith("Build Room OS: the current version"))
        if shutil.which("node") and subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode == 0:
            drive = Path(tempfile.mkdtemp()) / "drive.cjs"
            drive.write_text(r"""
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:900}});
const errs=[];p.on('pageerror',e=>errs.push(String(e)));
await p.goto('file://'+process.argv[2]);const out={};
out.all=await p.$$eval('#tools h3',h=>h.length);out.hint=await p.$eval('#hint',e=>getComputedStyle(e).display);
for(const q of JSON.parse(process.argv[3])){await p.fill('#q',q);out[q]=await p.$$eval('#tools .card',c=>c.map(x=>x.id).slice(0,3));}
await p.fill('#q','build my foundation');out.ask=await p.$$eval('#matches .onego .say',e=>e.map(x=>x.dataset.say));
await p.fill('#q','get more customers');out.noask=await p.$$eval('#matches .onego',e=>e.length);
await p.fill('#q','zzzqqq');out.empty=await p.$eval('#empty',e=>getComputedStyle(e).display);out.say=await p.$eval('#emptysay .say',e=>e.dataset.say);
await p.fill('#q','');out.back=await p.$$eval('#tools h3',h=>h.length);
out.errs=errs;console.log(JSON.stringify(out));await b.close();})();
""")
            qs = {"get more customers": "leadgen", "nobody calls back": "never-miss-a-lead", "hirng someone": "hiring-kit", "old customers stopped coming": "bring-them-back",
                  "what should I charge": "signature-offer", "facebook ads": "ad-studio", "i dont know what to do next": "os", "make a vidoe": "video-director", "leads": "leadgen",
                  "here are my interview notes": "idea-lab", "prepare my interview questions": "idea-lab", "new product for my existing customers": "idea-lab", "interview questions for a new hire": "hiring-kit",
                  "build my foundation": "autopilot", "fill in my business file": "autopilot", "set up my foundation": "autopilot", "where do I start": "os"}
            r = subprocess.run(["node", str(drive), str(ROOT / "connector/guide.html"), json.dumps(list(qs))], capture_output=True, text=True, timeout=120)
            o = json.loads(r.stdout) if r.returncode == 0 else {}
            check("guide page: runs without a script error and lists every tool before a search", o.get("errs") == [] and o.get("all") == len(slugs) and o.get("hint") == "block", r.stderr[-300:])
            for q, want in qs.items():
                check(f"guide page: {q!r} puts {want} first", o.get(q, [None])[:1] == [want], o.get(q))
            check("guide page: searching for the foundation command shows it above the matches, and an ordinary search does not", o.get("ask") == ["Build my foundation"] and o.get("noask") == 0, (o.get("ask"), o.get("noask")))
            check("guide page: no match offers the phrase to say, with the member's words in it", o.get("empty") == "block" and o.get("say") == "Find me a tool for zzzqqq" and o.get("back") == len(slugs))
            # ---- navigation: two doors, a list that opens, views, links to one tool, and the setup put away
            nav_js = Path(tempfile.mkdtemp()) / "nav.cjs"
            nav_js.write_text(r"""
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const G='file://'+process.argv[2];const out={errs:[]};
for(const w of [1280,390]){const c=await b.newContext({viewport:{width:w,height:844}});const p=await c.newPage();p.on('pageerror',e=>out.errs.push(String(e)));
 await p.goto(G);const o=out[w]={};const vis=s=>p.$eval(s,e=>getComputedStyle(e).display!=='none'&&e.getBoundingClientRect().height>0);
 o.doors=await p.$$eval('.door',d=>d.map(x=>x.getAttribute('href')));o.jump=await p.$$eval('.jump a',d=>d.map(x=>x.getAttribute('href')));
 o.list=await p.$eval('#tools',e=>e.classList.contains('list'));o.whyHidden=!(await vis('#os .row.why'));
 await p.click('#os .toggle');o.opened=await vis('#os .row.why')&&await p.$eval('#os .toggle',e=>e.getAttribute('aria-expanded'))==='true';
 await p.fill('#q','reviews');await p.fill('#q','');o.staysOpen=await p.$eval('#os',e=>e.classList.contains('open'));
 o.counts=await p.$$eval('.chip',c=>c.map(x=>x.dataset.n).join(','));
 o.chipCats=await p.$$eval('.chip',c=>c.map(x=>x.dataset.cat+':'+x.dataset.n));o.cats=await p.$$eval('#tools .cat',c=>c.map(x=>x.id));
 o.fIds=await p.$$eval('#foundation .card',c=>c.map(x=>x.id));
 o.one=await p.$$eval('#tools .onego',e=>e.map(x=>[x.closest('.cat').id,x.querySelector('.say').dataset.say,x.querySelector('p').textContent,x.querySelector('.say').tagName]));
 o.oneFirst=await p.evaluate(()=>{const b=document.querySelector('#foundation .onego').getBoundingClientRect(),c=document.querySelector('#foundation .card').getBoundingClientRect();return b.height>0&&b.bottom<=c.top&&b.right<=innerWidth;});
 await c.grantPermissions(['clipboard-read','clipboard-write']);await p.click('#foundation .onego .say');await p.waitForTimeout(200);
 o.copied=await p.evaluate(()=>navigator.clipboard.readText().catch(e=>'ERR '+e));o.copiedMark=await p.$eval('#foundation .onego .say',e=>e.classList.contains('done')+':'+e.querySelector('small').textContent);
 await p.click('.chip[data-cat=new]');o.oneNew=await p.$$eval('#tools .onego',e=>e.length);
 await p.click('.chip[data-cat=foundation]');o.oneOnly=(await p.$$eval('#tools .onego',e=>e.length))+':'+(await p.$$eval('#tools .card',e=>e.length));await p.click('.chip[data-cat=all]');
 await p.click('#view [data-view=az]');o.az=await p.$$eval('#tools .card h3',h=>h.map(x=>x.firstChild.textContent));o.oneAz=await p.$$eval('#tools .onego',e=>e.length);
 await p.click('#view [data-view=cards]');o.cards=!(await p.$eval('#tools',e=>e.classList.contains('list')))&&await vis('#os .row.why');o.oneCards=await vis('#foundation .onego .say');
 await p.reload();o.viewKept=await p.$eval('#view [data-view=cards]',e=>e.getAttribute('aria-pressed'));
 await p.click('#view [data-view=list]');
 await p.evaluate(()=>scrollTo(0,0));await p.keyboard.press('/');o.slash=await p.evaluate(()=>document.activeElement.id);
 await p.keyboard.type('zz');await p.keyboard.press('Escape');o.esc=await p.$eval('#q',e=>e.value);
 await p.click('.door[href="#find"]');o.doorFocus=await p.evaluate(()=>document.activeElement.id);
 await p.click('#hide-setup');o.hidden=!(await vis('#setup'))&&!(await vis('#example'))&&!(await vis('.doors'))&&await vis('#setup-slim');o.startCat=await vis('#start');
 await p.reload();o.hiddenKept=!(await vis('#setup'));
 await p.click('.jump a[href="#example"]');o.shownByLink=await vis('#example');
 await p.click('#hide-setup');await p.click('#show-setup');o.shown=await vis('#setup');
 await p.goto(G+'#youtube-engine');await p.waitForTimeout(900);
 o.deep=await p.$eval('#youtube-engine',e=>{const r=e.getBoundingClientRect(),bar=document.querySelector('.bar').getBoundingClientRect();return e.classList.contains('open')&&r.top>=bar.bottom-1&&r.top<innerHeight;});
 await p.goto(G+'?q=facebook%20ads');o.q=await p.$$eval('#tools .card',c=>c[0]&&c[0].id);
 o.scroll=await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
 await p.emulateMedia({media:'print'});o.onePrint=await p.evaluate(()=>{const e=document.querySelector('#ptable .onego-print'),h=document.querySelector('#ptable h2');
   return [h.textContent,h.nextElementSibling===e,e.textContent,getComputedStyle(e).display!=='none'&&e.getBoundingClientRect().height>0,document.querySelectorAll('#ptable .onego-print').length];});
 o.printRows=await p.$$eval('#ptable table',t=>[...t[0].querySelectorAll('tbody tr td:first-child')].map(x=>x.firstChild.textContent));
 o.print=await p.evaluate(()=>['.jump','.doors','#totop','#view'].every(s=>{const e=document.querySelector(s);return !e.offsetParent&&getComputedStyle(e).position!=='fixed'||getComputedStyle(e).display==='none'||!e.getClientRects().length;}));
 await c.close();}
console.log(JSON.stringify(out));await b.close();})();
""")
            r = subprocess.run(["node", str(nav_js), str(ROOT / "connector/guide.html")], capture_output=True, text=True, timeout=180)
            o = json.loads(r.stdout) if r.returncode == 0 else {}
            check("navigation: no script error", o.get("errs") == [], (o.get("errs"), r.stderr[-300:]))
            for w in ("1280", "390"):
                n = o.get(w, {})
                check(f"navigation at {w}: two doors (new here, already set up) and jump links to setup, example, finder and tools",
                      n.get("doors") == ["#setup", "#find"] and n.get("jump") == ["#setup", "#example", "#find", "#tools"], n)
                check(f"navigation at {w}: the list shows one line per tool, a row opens for the rest and stays open after a search",
                      n.get("list") and n.get("whyHidden") and n.get("opened") and n.get("staysOpen"), n)
                az = n.get("az") or []
                check(f"navigation at {w}: area buttons carry counts, A to Z sorts every tool by name, full cards show everything, and the view is remembered",
                      n.get("counts", "").split(",")[0] == str(len(slugs)) and sum(int(x) for x in n.get("counts", "0").split(",")[2:]) == len(slugs)
                      and len(az) == len(slugs) and az == sorted(az, key=str.casefold) and n.get("cards") and n.get("viewKept") == "true", n)
                check(f"navigation at {w}: the foundation is the first area, with its six tools in order and its own area button",
                      n.get("cats", [])[:2] == ["foundation", "start"] and n.get("fIds") == ["discovery-engine", "ideal-client-avatar", "positioning-messaging", "signature-offer", "compass", "brand-kit"]
                      and n.get("chipCats", [])[:4] == [f"all:{len(slugs)}", n.get("chipCats", ["", ""])[1], "foundation:6", "start:5"], n)
                check(f"navigation at {w}: one command sits under the foundation heading, above its tools, as a button that copies the words",
                      n.get("one") == [["foundation", "Build my foundation", "Runs all of this in one go: research first, a few questions to fill the gaps, then your ideal client, positioning and offer for you to review.", "BUTTON"]]
                      and n.get("oneFirst") and n.get("copied") == "Build my foundation" and n.get("copiedMark") == "true:Copied", {k: n.get(k) for k in ("one", "oneFirst", "copied", "copiedMark")})
                check(f"navigation at {w}: the command shows in the list, in full cards and when its own area is picked; not in A to Z or under New",
                      n.get("oneCards") is True and n.get("oneOnly") == "1:6" and n.get("oneAz") == 0 and n.get("oneNew") == 0, {k: n.get(k) for k in ("oneCards", "oneOnly", "oneAz", "oneNew")})
                check(f"navigation at {w}: the print sheet has the command on one line under the foundation heading",
                      n.get("onePrint") == ["Build your foundation", True, "One command for all of it: “Build my foundation”. Runs all of this in one go: research first, a few questions to fill the gaps, then your ideal client, positioning and offer for you to review.", True, 1], n.get("onePrint"))
                check(f"navigation at {w}: the print sheet lists the foundation in the same order, positioning before the offer",
                      n.get("printRows") == ["Discovery Engine", "Ideal Client Avatar", "Positioning & Messaging", "Signature Offer", "Compass", "Brand Kit"], n.get("printRows"))
                check(f"navigation at {w}: / puts the cursor in the search box, Escape clears it, and the second door does the same",
                      n.get("slash") == "q" and n.get("esc") == "" and n.get("doorFocus") == "q", n)
                check(f"navigation at {w}: someone set up can put the steps and example away, it is remembered, and a link or the button brings them back",
                      n.get("hidden") and n.get("startCat") and n.get("hiddenKept") and n.get("shownByLink") and n.get("shown"), n)
                check(f"navigation at {w}: a link to one tool opens it below the search bar, ?q= fills the search, nothing scrolls sideways, and the print sheet has none of it",
                      n.get("deep") and n.get("q") == "ad-studio" and n.get("scroll") is False and n.get("print"), n)
            # ---- English and Spanish: a switch at the top of the guide and the Start Here page, remembered between them
            drive.write_text(r"""
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const out={errs:[],q:{}};
const G='file://'+process.argv[2],S='file://'+process.argv[3];
const ctx=await b.newContext({viewport:{width:1280,height:900},locale:'en-US'});const p=await ctx.newPage();p.on('pageerror',e=>out.errs.push(String(e)));
const snap=()=>p.evaluate(()=>({lang:document.documentElement.lang,title:document.title,text:document.body.innerText,html:document.body.innerHTML,
  desc:document.querySelector('meta[name=description]').content,ph:(document.querySelector('#q')||{}).placeholder||'',
  pressed:[...document.querySelectorAll('#lang button')].map(x=>x.dataset.lang+':'+x.getAttribute('aria-pressed')).join(' ')}));
const cards=()=>p.$$eval('#tools .card',c=>c.map(x=>[x.id,x.querySelector('.say').dataset.say,[...x.querySelectorAll('dd')].map(d=>d.textContent).join('|'),[...x.querySelectorAll('.more .say')].map(s=>s.dataset.say).join('|')]));
await p.goto(G);out.en=await snap();
out.toggle=await p.evaluate(()=>{const g=document.querySelector('header #lang');return g?{label:g.getAttribute('aria-label'),role:g.getAttribute('role'),btns:[...g.querySelectorAll('button')].map(x=>x.textContent.trim())}:null;});
out.enCards=await cards();
await p.focus('#lang button[data-lang=es]');await p.keyboard.press('Enter');
out.es=await snap();out.esCards=await cards();
out.esBits=await p.evaluate(()=>({pdf:document.querySelector('#pdf').innerText.trim(),h1:document.querySelector('h1').innerText,h2:[...document.querySelectorAll('.h2')].map(h=>h.textContent),
  chips:[...document.querySelectorAll('.chip')].map(c=>c.textContent),groups:[...document.querySelectorAll('#tools .cat h2')].map(h=>h.textContent),hint:document.querySelector('#hintsay .say').dataset.say,
  foot:document.querySelector('footer h4').textContent,start:document.querySelector('a.btn.gold').getAttribute('href'),count:document.querySelector('#count').textContent,
  print:document.querySelector('#ptable h2').textContent,missing:I18N.filter(x=>!ES[x.key]).map(x=>x.key),
  one:[...document.querySelectorAll('#tools .onego')].map(x=>[x.closest('.cat').id,x.querySelector('.say').dataset.say,x.querySelector('p').textContent,x.querySelector('.tag').textContent,x.querySelector('.say small').textContent]),
  onePrint:[...document.querySelectorAll('#ptable .onego-print')].map(x=>x.textContent),auto:document.querySelector('#autopilot .say').dataset.say+'|'+document.querySelector('#autopilot dd').textContent}));
await ctx.grantPermissions(['clipboard-read','clipboard-write']);await p.click('#foundation .onego .say');await p.waitForTimeout(200);out.esCopied=await p.evaluate(()=>navigator.clipboard.readText().catch(e=>'ERR '+e));
await p.fill('#q','construye mi base');out.esAsk=await p.$$eval('#matches .onego .say',e=>e.map(x=>x.dataset.say));await p.fill('#q','');
for(const q of JSON.parse(process.argv[4])){await p.fill('#q',q);out.q[q]=await p.$$eval('#tools .card',c=>c.map(x=>x.id).slice(0,3));}
await p.fill('#q','zzzqqq');out.esEmpty=await p.$eval('#emptysay .say',e=>e.dataset.say);await p.fill('#q','');
await p.reload();out.remembered=(await snap()).lang;
await p.click('#lang button[data-lang=en]');out.back=await snap();
await p.goto(G+'?lang=es');out.urlEs=(await snap()).lang;
await p.goto(S);out.sEn=await snap();
await p.click('#lang button[data-lang=es]');out.sEs=await snap();
out.sBits=await p.evaluate(()=>({first:document.querySelector('#q-new').textContent,test:document.querySelector('#q-test').textContent,copy:document.querySelector('[data-copy]').textContent,
  guide:document.querySelector('a.btn.ghost').getAttribute('href'),code:document.querySelector('#c-codex').textContent,missing:I18N.filter(x=>!ES[x.key]).map(x=>x.key),toggle:!!document.querySelector('header #lang')}));
await p.goto(G);out.shared=(await snap()).lang;
await p.goto(S);await p.click('#lang button[data-lang=en]');out.sBack=await snap();
await p.goto(S+'?lang=es');out.sUrlEs=(await snap()).lang;await p.goto(G+'?lang=en');out.urlEn=(await snap()).lang;
const c2=await b.newContext({locale:'es-MX'});const p2=await c2.newPage();await p2.goto(G);out.browserEs=await p2.evaluate(()=>document.documentElement.lang);
out.layout={};
for(const w of [390,1280])for(const [n,u] of [['guide',G],['start',S]])for(const l of ['en','es']){
  const c=await b.newContext({viewport:{width:w,height:844}});const pg=await c.newPage();await pg.goto(u+'?lang='+l);
  out.layout[n+' '+l+' '+w]=await pg.evaluate(()=>{const r=e=>e.getBoundingClientRect(),t=r(document.querySelector('#lang'));
    const hit=[...document.querySelectorAll('.top>*:not(#lang)')].some(e=>{const o=r(e);return o.left<t.right&&t.left<o.right&&o.top<t.bottom&&t.top<o.bottom;});
    const right=[...document.querySelectorAll('.top>*')].every(e=>r(e).right<=t.right+1)&&t.top<=r(document.querySelector('.brand')).bottom;
    return {visible:t.width>0&&t.left>=0&&t.right<=innerWidth,overlap:hit,topRight:right,scroll:document.documentElement.scrollWidth>innerWidth};});
  await pg.emulateMedia({media:'print'});out.layout[n+' '+l+' '+w].print=await pg.$eval('#lang',e=>getComputedStyle(e).display);await c.close();}
console.log(JSON.stringify(out));await b.close();})();
""")
            es_q = {"quiero conseguir más clientes": "leadgen", "publicaciones para Instagram": "social-engine", "escribir mi libro": "book-builder", "guion de ventas": "sales-script",
                    "correo de seguimiento": "decision-machine", "página de ventas": "offer-page-copy", "¿cuánto debo cobrar?": "signature-offer", "precio": "signature-offer",
                    "conferencias": "speaking-engine", "anuncios en Facebook": "ad-studio", "publicar en Instagram": "social-engine", "contratar a alguien": "hiring-kit",
                    "no sé por dónde empezar": "os", "mis clientes antiguos ya no vienen": "bring-them-back", "llamadas perdidas": "never-miss-a-lead", "clientes": "leadgen",
                    "conseguir clientes": "leadgen", "libro": "book-builder", "anuncios": "ad-studio", "reseñas en Google": "search-answer-engine",
                    "tengo demasiados proyectos sin terminar": "triage", "mi sitio web se ve mal": "website-design-studio",
                    "construye mi base": "autopilot", "llenar mi business file": "autopilot", "¿dónde empiezo?": "os"}
            r = subprocess.run(["node", str(drive), str(ROOT / "connector/guide.html"), str(ROOT / "connector/start.html"), json.dumps(list(es_q), ensure_ascii=False)],
                               capture_output=True, text=True, timeout=180)
            o = json.loads(r.stdout) if r.returncode == 0 else {}
            en, es, eb = o.get("en", {}), o.get("es", {}), o.get("esBits", {})
            check("language: no script error on either page while switching", o.get("errs") == [], (o.get("errs"), r.stderr[-300:]))
            check("language: an EN | ES switch in the header, labelled Language / Idioma, English by default", o.get("toggle") == {"label": "Language / Idioma", "role": "group", "btns": ["EN", "ES"]}
                  and en.get("lang") == "en" and en.get("pressed") == "en:true es:false" and en.get("title", "").startswith("Build Room OS Quick Start Guide"))
            check("language: Spanish by keyboard sets lang, title, description and the search box", es.get("lang") == "es" and es.get("pressed") == "en:false es:true"
                  and es.get("title", "").startswith("Guía de inicio rápido") and es.get("desc", "").startswith("Todas las herramientas") and es.get("ph", "").startswith("Describe lo que necesitas"), {k: es.get(k) for k in ("lang", "title", "ph")})
            check("language: the header, hero, sections, buttons, groups, footer and print sheet read in Spanish", eb.get("pdf") == "Exportar como PDF" and "Una sola conexión" in eb.get("h1", "")
                  and eb.get("h2") == ["Empieza en tres pasos", "Mira lo que obtienes"] and eb.get("chips", [])[:4] == ["Todas", "Nuevas", "Construye tu base", "Empieza a construir"] and eb.get("groups", [])[:3] == ["Construye tu base", "Empieza a construir", "Consigue clientes"]
                  and eb.get("hint") == "Encuéntrame una herramienta para" and eb.get("foot") == "Lo que Build Room OS hace y lo que no hace" and eb.get("count") == f"{len(slugs)} herramientas"
                  and eb.get("print") == "Construye tu base" and eb.get("missing") == [] and "Export as PDF" not in es.get("text", "") and "What it does" not in es.get("text", ""), eb)
            es_line = "Hace todo esto de una sola vez: primero investiga, luego unas pocas preguntas para llenar los vacíos, y después tu cliente ideal, tu posicionamiento y tu oferta para que los revises."
            check("language: the foundation command reads in Spanish under its heading, copies the Spanish words, shows above a Spanish search for it, and is on the print sheet",
                  eb.get("one") == [["foundation", "Construye mi base", es_line, "Un solo comando para todo", "Copiar"]] and o.get("esCopied") == "Construye mi base" and o.get("esAsk") == ["Construye mi base"]
                  and eb.get("onePrint") == ["Un solo comando para todo: “Construye mi base”. " + es_line], (eb.get("one"), o.get("esCopied"), o.get("esAsk"), eb.get("onePrint")))
            check("language: Autopilot's card says in Spanish that it runs after the foundation is approved", eb.get("auto", "").startswith("Ejecuta Autopilot|Después de que apruebas tu base, redacta tu página de oferta")
                  and "te ofrece construirla primero" in eb.get("auto", ""), eb.get("auto"))
            check("language: in Spanish the foundation keeps the same order, positioning before the offer",
                  [c[0] for c in o.get("esCards", [])][:6] == ["discovery-engine", "ideal-client-avatar", "positioning-messaging", "signature-offer", "compass", "brand-kit"], [c[0] for c in o.get("esCards", [])][:6])
            enc, esc_ = {c[0]: c[1:] for c in o.get("enCards", [])}, {c[0]: c[1:] for c in o.get("esCards", [])}
            same = [k for k in enc if k not in esc_ or esc_[k][0] == enc[k][0] or esc_[k][1] == enc[k][1] or (enc[k][2] and esc_[k][2] == enc[k][2])]
            check("language: every tool card has its phrase, description and extra phrases in Spanish", len(enc) == len(slugs) and len(esc_) == len(slugs) and not same, same[:6])
            for q, want in es_q.items():
                check(f"guide page in Spanish: {q!r} puts {want} first", o.get("q", {}).get(q, [None])[:1] == [want], o.get("q", {}).get(q))
            check("guide page in Spanish: no match offers the phrase to say in Spanish", o.get("esEmpty") == "Encuéntrame una herramienta para zzzqqq", o.get("esEmpty"))
            check("language: the choice is remembered, and switching back restores the English page exactly", o.get("remembered") == "es" and all(o.get("back", {}).get(k) == en.get(k) for k in ("lang", "title", "text", "html", "desc", "ph"))
                  and en.get("html") and eb.get("start") == "/start?lang=es")
            check("language: ?lang=es and ?lang=en win over what was remembered, and a Spanish browser gets Spanish", o.get("urlEs") == "es" and o.get("urlEn") == "en" and o.get("browserEs") == "es")
            se, sb = o.get("sEs", {}), o.get("sBits", {})
            check("start page: the same switch, and Spanish sets lang, title and the phrases to copy", sb.get("toggle") and o.get("sEn", {}).get("lang") == "en" and se.get("lang") == "es"
                  and se.get("title", "").startswith("Empieza aquí") and sb.get("first") == "Soy nuevo aquí. Ayúdame a empezar." and sb.get("test") == "¿Qué sesiones de Build Room tengo?"
                  and sb.get("copy") == "Copiar" and sb.get("missing") == [] and "Ejecuta Autopilot" in se.get("text", "") and "Construye mi base" in se.get("text", "")
                  and se.get("text", "").index("Construye mi base") < se.get("text", "").index("Ejecuta Autopilot") and "Si algo sale mal" in se.get("text", ""), sb)
            check("start page in Spanish: commands and the connector address are unchanged, and the warnings are kept", sb.get("code") == 'codex mcp add buildroom --url "YOUR-PERSONAL-LINK"'
                  and "https://guide.aimomentumlabs.com/mcp/" in se.get("text", "") and "No sign in" in se.get("text", "") and "Copy link address" in se.get("text", "") and "dirección de Google" in se.get("text", ""))
            check("start page: the choice is shared with the guide, links keep it, and switching back restores English exactly", o.get("shared") == "es" and sb.get("guide") == "/guide?lang=es"
                  and all(o.get("sBack", {}).get(k) == o.get("sEn", {}).get(k) for k in ("lang", "title", "text", "html", "desc")) and o.get("sUrlEs") == "es")
            lay = o.get("layout", {})
            check("language: the switch sits top right, visible, with no overlap and no sideways scroll, at 390 and 1280 px on both pages in both languages",
                  len(lay) == 8 and all(v["visible"] and not v["overlap"] and v["topRight"] and not v["scroll"] for v in lay.values()), lay)
            check("language: the switch is hidden in print", lay and all(v.get("print") == "none" for v in lay.values()))
        for bad in ("../skills", "buildroom-os/../x", "nope", "", None):
            check(f"start_session refuses skill {bad!r}", text(call(url, key, "buildroom_start_session", {"skill": bad})[1])[1])
        t, _ = text(call(url, key, "buildroom_whats_new")[1])
        check("whats_new: the newest release first (Build my foundation, connector only, still fifty tools), then YouTube Engine, then Command Day, then the 2026-11-21 download",
              t.startswith("| `BuildRoom_OS_2026-12-15` (connector only, no download)") and "Still fifty tools" in t.splitlines()[0] and '"Build my foundation"' in t.splitlines()[0]
              and "only after your foundation is approved" in t.splitlines()[0] and "no new tool" in t.splitlines()[0]
              and "YouTube Engine" in t and "Fifty tools" in t and "Command Day" in t and "Plan my day" in t and "BuildRoom_OS_2026-11-21.zip" in t and "Forty-nine tools" in t
              and len(t.splitlines()) == 4 and t.splitlines()[1].startswith("| `BuildRoom_OS_2026-12-14` (connector only, no download)")
              and t.splitlines()[2].startswith("| `BuildRoom_OS_2026-12-10` (connector only, no download)"), t[:60])
        rel_tmp = tmp / "releases.md"
        row = lambda name: "| `BuildRoom_OS_{}` | x | notes |".format(name)  # noqa: E731
        for rows, want, why in (([row("5"), row("4.zip"), row("3.zip")], 2, "a download in the second row: two rows, as before"),
                                ([row("5.zip"), row("4.zip"), row("3.zip")], 2, "a download in the first row: still two rows"),
                                ([row("5"), row("4"), row("3.zip"), row("2.zip")], 3, "two connector-only releases: down to the newest download"),
                                ([row("6"), row("5"), row("4"), row("3"), row("2.zip")], 4, "never more than four rows"),
                                ([row("5"), row("4"), row("3")], 2, "no download at all: two rows"), ([row("5")], 1, "one row only")):
            rel_tmp.write_text("# Releases\n\n| File | Built | What changed |\n|---|---|---|\n" + "\n".join(rows) + "\n", encoding="utf-8")
            got = server.Content(ROOT / "skills", rel_tmp).whats_new().splitlines()
            check("whats_new: " + why, got == rows[:want], got)
        check("whats_new: no release notes file is said plainly", server.Content(ROOT / "skills", tmp / "none.md").whats_new() == "No release notes found.")
        check("unknown tool: JSON-RPC -32602", call(url, key, "buildroom_delete_everything")[1]["error"]["code"] == -32602)

        # ---- the flywheel: how sessions end, what the checks catch, and results a member chose to share ----
        import usage as U
        R = lambda **a: text(call(url, key, "buildroom_report", a)[1])  # noqa: E731
        t, bad = R(skill="buildroom-brand-kit", event="finished", step="phase-4", fix=3, look=5, kinds={"colors": 2, "logo": 1})
        last = json.loads(log.read_text().strip().splitlines()[-1])
        check("report: how a session ended is recorded as labels and counts", not bad and "Recorded" in t and last["tool"] == "buildroom_report" and last["outcome"] == "ok"
              and last["event"] == "finished" and last["step"] == "phase-4" and last["fix"] == 3 and last["kinds"] == {"colors": 2, "logo": 1} and "numbers" not in last, last)
        n_before = len(log.read_text().splitlines())
        for name, a in (("free text in a new field", dict(skill="buildroom-brand-kit", event="finished", note="Dana said her price is $1,450")),
                        ("a sentence as the step", dict(skill="buildroom-brand-kit", event="stopped", step="she wants to think about it")),
                        ("a sentence as a kind", dict(skill="buildroom-brand-kit", event="finished", kinds={"Dana Whitfield's logo": 1})),
                        ("text where a count belongs", dict(skill="buildroom-brand-kit", event="finished", fix="three")),
                        ("an unknown session", dict(skill="buildroom-nope", event="finished")),
                        ("an unknown ending", dict(skill="buildroom-brand-kit", event="won a client"))):
            t, bad = R(**a)
            check(f"report refuses {name}, and stores none of it", bad and "Not recorded" in t)
        tail = "\n".join(log.read_text().splitlines()[n_before:])
        check("report: a refused report leaves no trace of what it carried", "Dana" not in tail and "1,450" not in tail and "think about it" not in tail and '"outcome": "refused"' in tail, tail[:300])
        t, bad = R(skill="buildroom-linkedin", event="finished", numbers={"linkedin_calls_booked_week": 2})
        check("report: results are refused until the member has switched sharing on, and the session is told exactly what to say", bad and "has not switched sharing on" in t
              and "only numbers from a fixed list" in t and "Never their words" in t and "five or more members" in t, t)
        t, _ = text(call(url, key, "buildroom_sharing", {"share": "status"})[1])
        check("sharing: off until the member says yes", "Sharing results is OFF" in t)
        check("sharing: a made-up setting is refused", text(call(url, key, "buildroom_sharing", {"share": "always"})[1])[1])
        t, _ = text(call(url, key, "buildroom_sharing", {"share": "on"})[1])
        t2, bad2 = R(skill="buildroom-linkedin", event="finished", numbers={"linkedin_calls_booked_week": 2, "optin_rate_pct": 31.26})
        last = json.loads(log.read_text().strip().splitlines()[-1])
        check("sharing: once on, a result from the list is recorded as a number", "Sharing results is ON" in t and not bad2 and last["numbers"] == {"linkedin_calls_booked_week": 2.0, "optin_rate_pct": 31.3}, last)
        check("report: a result that is not on the list is refused, and so is one out of range", R(skill="buildroom-linkedin", event="finished", numbers={"revenue_dollars": 90000})[1]
              and R(skill="buildroom-linkedin", event="finished", numbers={"optin_rate_pct": 140})[1] and R(skill="buildroom-linkedin", event="finished", numbers={"clients_won_month": "many"})[1])
        t, _ = text(call(url, key, "buildroom_sharing", {"share": "off"})[1])
        check("sharing: switching it off works, and results are refused again", "Sharing results is OFF" in t and R(skill="buildroom-linkedin", event="finished", numbers={"clients_won_month": 1})[1])
        t, bad = text(call(url, key, "buildroom_benchmarks")[1])
        check("benchmarks: with too few members there is nothing to show, and the session is told not to fill the gap", not bad and "nothing to show yet" in t and "at least 5 members" in t
              and "do not fill the gap" in t, t)
        # combined figures, worked out from records
        now = datetime.now(timezone.utc)
        mk = lambda who, days, **nums: {"at": (now - timedelta(days=days)).isoformat(), "member": who, "tool": "buildroom_report", "skill": "buildroom-linkedin", "outcome": "ok", "event": "finished", "numbers": nums}  # noqa: E731
        recs = [mk(f"m{i}@example.com", 3, calls_booked_month=v, close_rate_pct=20 + i) for i, v in enumerate((2, 4, 6, 8, 30))]
        recs += [mk("m0@example.com", 1, calls_booked_month=3), mk("old@example.com", 200, calls_booked_month=99), mk("off@example.com", 2, calls_booked_month=50),
                 mk("solo@example.com", 2, show_rate_pct=80)]
        on = {f"m{i}@example.com": {"on": True} for i in range(5)}
        on.update({"old@example.com": {"on": True}, "off@example.com": {"on": False}, "solo@example.com": {"on": True}})
        bm = {b["metric"]: b for b in U.benchmarks(recs, on, now)}
        check("benchmarks: the middle member's figure, from each member's latest number only", bm["calls_booked_month"]["members"] == 5 and bm["calls_booked_month"]["middle"] == 6
              and bm["calls_booked_month"]["from"] == 4 and bm["calls_booked_month"]["to"] == 8, bm.get("calls_booked_month"))
        check("benchmarks: a result with fewer than five members behind it is never shown to members", "show_rate_pct" not in bm and "close_rate_pct" in bm)
        check("benchmarks: a member who switched sharing off, and a number too old to count, are left out", 50 not in U.shared_results(recs, on, now)["calls_booked_month"]
              and 99 not in U.shared_results(recs, on, now)["calls_booked_month"])
        on4 = dict(on); on4["m4@example.com"] = {"on": False}
        check("benchmarks: when a member switches off and the group falls under five, the figure disappears", "calls_booked_month" not in {b["metric"] for b in U.benchmarks(recs, on4, now)})
        sk = [{"skill": "buildroom-linkedin"}, {"skill": "buildroom-brand-kit"}]
        ev = lambda tool, skill, days=1, **x: {"at": (now - timedelta(days=days)).isoformat(), "member": "a@example.com", "tool": tool, "skill": skill, "outcome": "ok", **x}  # noqa: E731
        ins = U.insights([ev("buildroom_start_session", "buildroom-brand-kit") for _ in range(4)]
                         + [ev("buildroom_report", "buildroom-brand-kit", event="stopped", step="phase-2", fix=4, kinds={"logo": 3, "colors": 1}),
                            ev("buildroom_report", "buildroom-brand-kit", event="stopped", step="phase-2", fix=2, kinds={"logo": 2}),
                            ev("buildroom_report", "buildroom-brand-kit", event="finished", step="phase-4", fix=0)] + recs, on, sk, now)
        bk = next(x for x in ins["tools"] if x["skill"] == "buildroom-brand-kit")
        check("insights: the host sees where sessions stop and what the checks keep catching", bk["starts"] == 4 and bk["finished"] == 1 and bk["stopped"] == 2 and bk["stopped_at"][0] == ("phase-2", 2)
              and bk["finish_rate"] == 0.25 and bk["fixes_per_report"] == 2.0 and ins["caught"][0] == {"skill": "buildroom-brand-kit", "kind": "logo", "count": 5}, (bk, ins["caught"][:2]))
        solo = next(x for x in ins["shared"] if x["metric"] == "show_rate_pct")
        check("insights: the host sees every shared result with how many members are behind it, marked when members cannot see it", solo["members"] == 1 and solo["shown_to_members"] is False
              and next(x for x in ins["shared"] if x["metric"] == "calls_booked_month")["shown_to_members"] is True and ins["sharing_on"] == 7)
        check("the list of results holds numbers only: rates, counts, nothing about money or people", all(isinstance(v[0], int) and isinstance(v[1], int) for v in U.METRICS.values())
              and not any(w in k for k in U.METRICS for w in ("revenue", "dollar", "price", "name", "email")))
        inst = server.INSTRUCTIONS
        check("instructions: the first 512 characters still stand on their own, and reporting is labels and numbers only", "buildroom_start_session" in inst[:512]
              and "buildroom_report once" in inst and "never a word the member wrote" in inst and "only if the member has said yes" in inst)
        t, _ = text(call(url, key, "buildroom_start_session", {"skill": "buildroom-os"})[1])
        check("start_session: every session is told to report how it ended", "call buildroom_report once (labels and numbers only)" in t)
        sp = (ROOT / "connector/start.html").read_text()
        dh = (ROOT / "connector/dashboard.html").read_text()
        check("start page: members are told what is recorded, what never is, and how to switch sharing off", "What Build Room OS records, and what it never does" in sp
              and "Stop sharing my results" in sp and "five or more members" in sp and "not a forecast" in sp and "\u2014" not in sp)
        check("dashboard: where sessions stop, what the checks catch, and shared results", all(x in dh for x in ("Where sessions stop", "What the checks keep catching", "Results members chose to share", "not a forecast")))

        # ---- transport edge cases ---------------------------------------------------------
        import http.client
        def chunked(path, obj, chunks=3):
            body = json.dumps(obj).encode()
            c = http.client.HTTPConnection("127.0.0.1", httpd.server_port, timeout=10)
            step = max(1, len(body) // chunks)
            c.putrequest("POST", path)
            for k, v in (("Content-Type", "application/json"), ("Accept", "application/json, text/event-stream"),
                         ("Authorization", f"Bearer {key}"), ("Transfer-Encoding", "chunked")):
                c.putheader(k, v)
            c.endheaders()
            for i in range(0, len(body), step):
                part = body[i:i + step]
                c.send(f"{len(part):x}\r\n".encode() + part + b"\r\n")
            c.send(b"0\r\n\r\n")
            r = c.getresponse()
            data = r.read()
            c.close()
            return r.status, (json.loads(data) if data else None)
        s, r = chunked("/mcp", {"jsonrpc": "2.0", "id": 9, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}})
        check("chunked request body (no Content-Length) is read: initialize 200", s == 200 and r["result"]["protocolVersion"] == "2025-03-26", (s, r))
        s, r = chunked("/mcp", {"jsonrpc": "2.0", "id": 10, "method": "tools/list"}, chunks=7)
        check("chunked tools/list in seven pieces: 200 with the tools", s == 200 and len(r["result"]["tools"]) == 9, s)
        s, r, h = post(url, {"jsonrpc": "2.0", "id": 11, "method": "tools/list"}, key)
        check("responses ask proxies not to compress or re-chunk them (no-transform, identity)",
              "no-transform" in h.get("Cache-Control", "") and h.get("Content-Encoding") == "identity"
              and h.get("Content-Length") == str(len(json.dumps(r).encode())), dict(h))
        s, r, _ = post(url, {"jsonrpc": "2.0", "id": 5, "result": {}}, key)
        check("a client's JSON-RPC reply (no method): 202, nothing sent back", s == 202 and r is None, s)
        check("GET /mcp: 405", urllib.request.urlopen(urllib.request.Request(base + "/health")).status == 200
              and post(base + "/nowhere", {}, key)[0] == 404)
        try:
            urllib.request.urlopen(url)
            got = 200
        except urllib.error.HTTPError as e:
            got = e.code
        check("GET /mcp answers 405 (no server-sent stream in the pilot)", got == 405, got)
        # a member who opens their link in a browser gets instructions, and the key is not echoed
        page = urllib.request.urlopen(urllib.request.Request(base + "/mcp/" + key, headers={"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"}))
        html = page.read().decode()
        check("a link opened in a browser shows how to add it to Claude", page.status == 200 and "goes into Claude, not your browser" in html
              and "Add custom connector" in html and "No sign in" in html, html[:200])
        check("that page never echoes the key and is not cached", key not in html and page.headers.get("Cache-Control") == "no-store"
              and page.headers.get("Referrer-Policy") == "no-referrer")
        page = urllib.request.urlopen(urllib.request.Request(base + "/mcp/not-a-real-key", headers={"Accept": "text/html"}))
        check("the page is the same for any key, so it reveals nothing about who is a member", page.read().decode() == html)
        try:
            urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": "text/event-stream"}))
            got = 200
        except urllib.error.HTTPError as e:
            got = e.code
        check("an MCP client asking for a stream still gets 405", got == 405, got)
        check("bad JSON: 400", post(url, None, key, raw=b"{nope")[0] == 400)
        check("batch: 400", post(url, [{"jsonrpc": "2.0", "id": 1, "method": "ping"}], key)[0] == 400)

        # ---- downloads: a short-lived pass per session, never the member's key (PROD-2, PROD-15, F-B) -----
        def fetch(path, headers=None):
            try:
                with urllib.request.urlopen(urllib.request.Request(base + path, headers=headers or {}), timeout=10) as r:
                    return r.status, r.read(), dict(r.headers)
            except urllib.error.HTTPError as e:
                return e.code, e.read(), dict(e.headers)
        import base64, os, time
        cd = ROOT / "skills/buildroom-command-day"
        CDS = "buildroom-command-day"
        tok = server.mint_pass(server.key_hash(key), CDS)
        check("pass: it never holds or reveals the key", key not in tok and key.encode() not in base64.urlsafe_b64decode(tok.split(".")[0] + "==="), tok)
        s, body, h = fetch(f"/dl/{tok}/{CDS}/scripts/day_check.py")
        check("download: a valid pass gets a script, byte for byte, as plain text", s == 200 and body == (cd / "scripts/day_check.py").read_bytes()
              and h.get("Content-Type") == "text/plain; charset=utf-8" and h.get("X-Content-Type-Options") == "nosniff", (s, h))
        s, body, _ = fetch(f"/dl/{tok}/{CDS}/references/safety.md")
        check("download: a reference text file too", s == 200 and body == (cd / "references/safety.md").read_bytes(), s)
        s, body, _ = fetch(f"/dl/{server.mint_pass(server.key_hash(grace_key), CDS)}/{CDS}/scripts/day_plan.py")
        check("download: a member inside the grace days still gets it", s == 200, s)
        s, body, _ = fetch(f"/dl/{server.mint_pass(server.key_hash(key), CDS, now=time.time() - 31 * 60)}/{CDS}/scripts/day_check.py")
        check("download: a pass older than 30 minutes is refused (403), nothing served", s == 403 and b"import" not in body, s)
        s, body, _ = fetch(f"/dl/{server.mint_pass(server.key_hash(key), CDS, now=time.time() - 29 * 60)}/{CDS}/scripts/day_check.py")
        check("download: a pass 29 minutes old still works", s == 200, s)
        b64, sig = tok.split(".")
        forged = server._b64(json.dumps({"m": server.key_hash(key), "s": CDS, "e": int(time.time()) + 999999}, separators=(",", ":")).encode())
        for bad, why in ((b64 + "." + sig[:-2] + ("AA" if not sig.endswith("AA") else "BB"), "a changed signature"),
                         (forged + "." + sig, "a changed body with the old signature"), (b64, "no signature"),
                         ("br_not-a-real-key", "a member key in place of a pass"), (key, "the member's own key")):
            s, body, _ = fetch(f"/dl/{bad}/{CDS}/scripts/day_check.py")
            check(f"download: refused for {why} (401), nothing served", s == 401 and b"import" not in body, s)
        other = server.mint_pass(server.key_hash(key), "buildroom-os")
        s, body, _ = fetch(f"/dl/{other}/{CDS}/scripts/day_check.py")
        check("download: a pass for another session is refused (403)", s == 403 and b"import" not in body, s)
        s, body, _ = fetch(f"/dl/{server.mint_pass(server.key_hash('br_not-a-real-key'), CDS)}/{CDS}/scripts/day_check.py")
        check("download: a signed pass for an unknown member is refused (401)", s == 401 and b"import" not in body, s)
        lapsed_tok, old_tok = (server.mint_pass(server.key_hash(k), CDS) for k in (lapsed_key, old_key))
        members_cli(mf, "lapse", "gone@example.com")
        for t_, why in ((lapsed_tok, "a member who lapsed after the pass was made"), (old_tok, "an expired member")):
            s, body, _ = fetch(f"/dl/{t_}/{CDS}/scripts/day_check.py")
            check(f"download: {why} is refused (403), nothing served", s == 403 and b"import" not in body, s)
        members_cli(mf, "reactivate", "gone@example.com")
        s, _, _ = fetch(f"/mcp/{key}/file/{CDS}/scripts/day_check.py")
        check("download: the old key-bearing route is gone (404)", s == 404, s)
        for path, why in ((f"/dl/{tok}/{CDS}/scripts/../SKILL.md", "a .. step"),
                          (f"/dl/{tok}/{CDS}/scripts/%2e%2e/SKILL.md", "an encoded .. step"),
                          (f"/dl/{tok}/{CDS}//etc/passwd", "an absolute path"),
                          (f"/dl/{tok}/{CDS}/SKILL.md", "a file outside scripts/ and references/"),
                          (f"/dl/{tok}/{CDS}/assets/demo/README.md", "an assets/ file"),
                          (f"/dl/{tok}/{CDS}/scripts", "a folder (no listing)"),
                          (f"/dl/{tok}/{CDS}/scripts/", "a folder with a slash (no listing)"),
                          (f"/dl/{tok}/{CDS}/scripts/nope.py", "a file that is not there"),
                          (f"/dl/{server.mint_pass(server.key_hash(key), 'buildroom-nope')}/buildroom-nope/scripts/day_check.py", "an unknown session"),
                          (f"/dl/{tok}/..%2fconnector/scripts/server.py", "a session name with an encoded slash")):
            s, body, _ = fetch(path)
            check(f"download: refused for {why}", s in (400, 403, 404) and b"import " not in body, (s, body[:80]))
        bin_skill = ROOT / "skills/buildroom-command-day/scripts/zz-test.png"
        try:
            bin_skill.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00")
            s, body, _ = fetch(f"/dl/{tok}/{CDS}/scripts/zz-test.png")
            check("download: a binary file is never served", s in (404, 415) and not body.startswith(b"\x89PNG"), s)
            bin_skill.write_bytes(b"\xff\xfe\x00binary")
            bin_skill2 = bin_skill.with_suffix(".txt")
            bin_skill.rename(bin_skill2)
            s, body, _ = fetch(f"/dl/{tok}/{CDS}/scripts/zz-test.txt")
            check("download: a text-named file that is not text is refused (415)", s == 415, s)
            bin_skill2.unlink()
        finally:
            if bin_skill.exists():
                bin_skill.unlink()
        big = ROOT / "skills/buildroom-command-day/references/zz-test-big.md"
        try:
            big.write_text("x" * (server.MAX_DOWNLOAD + 1))
            s, _, _ = fetch(f"/dl/{tok}/{CDS}/references/zz-test-big.md")
            check("download: a file over the size cap is refused (413)", s == 413, s)
        finally:
            big.unlink()

        # the set-up command: one line that saves all six scripts, through the route above, with a pass and no key
        t_cd, _ = text(call(url, key, "buildroom_start_session", {"skill": CDS})[1])
        m = re.search(r'^(python3 -c ".*")$', t_cd, re.M)
        check("set up: Command Day's start_session gives one python3 command that uses a pass",
              m and "Set up on this computer" in t_cd and "/dl/" in m.group(1) and "30 minutes" in t_cd and "curl" not in t_cd, t_cd[-900:])
        check("set up: no session text holds the member's key or its fingerprint", key not in t_cd and server.key_hash(key) not in t_cd
              and "/mcp/" not in t_cd, t_cd[-600:])
        all_text = "".join(text(call(url, key, tool, args)[1])[0] for tool, args in (
            ("buildroom_status", {}), ("buildroom_list_sessions", {}), ("buildroom_find_tool", {"need": "plan my day"}),
            ("buildroom_get_file", {"skill": CDS, "path": "references/safety.md"}), ("buildroom_whats_new", {})))
        all_text += "".join(text(call(url, key, "buildroom_start_session", {"skill": d.name})[1])[0]
                            for d in sorted((ROOT / "skills").iterdir()) if (d / "SKILL.md").is_file())
        check("set up: no tool answer, for any session, holds the member's key or its fingerprint", len(all_text) > 100000
              and key not in all_text and server.key_hash(key) not in all_text, len(all_text))
        if m:
            dest = Path(tempfile.mkdtemp(prefix="br-setup-"))
            try:
                r = subprocess.run([sys.executable, "-I", "-c", m.group(1)[len('python3 -c "'):-1]], cwd=str(dest), capture_output=True, text=True, timeout=60)
                got = sorted(p.name for p in (dest / "buildroom-command-day/scripts").glob("*.py"))
                want = sorted(p.name for p in (cd / "scripts").glob("*.py"))
                check("set up: the command saves all six scripts, byte for byte, and says so", r.returncode == 0 and got == want and len(got) == 6
                      and all((dest / "buildroom-command-day/scripts" / n).read_bytes() == (cd / "scripts" / n).read_bytes() for n in got)
                      and "Saved 6 scripts" in r.stdout, (r.stdout, r.stderr, got))
                vr = subprocess.run([sys.executable, "-B", str(dest / "buildroom-command-day/scripts/day_check.py"), "version"], cwd=str(dest), capture_output=True, text=True)
                check("set up: the saved scripts run and report their version", vr.returncode == 0 and "Command Day scripts" in vr.stdout, vr.stdout)
            finally:
                shutil.rmtree(dest, ignore_errors=True)
        t_os, _ = text(call(url, key, "buildroom_start_session", {"skill": "buildroom-os"})[1])
        check("set up: a session that does not ask for it gets no command (and no key)", "python3 -c" not in t_os and key not in t_os)
        check("set up: the command is built only for a safe address and pass", server.setup_command("https://x.test", "a b", "s", ["scripts/a.py"]) == ""
              and server.setup_command("javascript:x", tok, "s", ["scripts/a.py"]) == "" and server.setup_command("https://x.test", tok, "s", []) == "")
        os.environ["BUILDROOM_DOWNLOAD_SECRET"] = "a-host-secret-of-forty-characters-0123456"
        try:
            check("pass: a pass made with another secret is refused", server.read_pass(tok) == (None, "bad")
                  and server.read_pass(server.mint_pass("h", CDS)) == (server.member_ref("h"), CDS))
        finally:
            os.environ.pop("BUILDROOM_DOWNLOAD_SECRET", None)

        # ---- F-C: N4 an opaque member reference, N5 plain set-up errors, N7 linked files, N8 malformed passes ----------
        body4 = json.loads(base64.urlsafe_b64decode(tok.split(".")[0] + "==="))
        check("N4: the pass carries an opaque member reference, never the key's sha256", body4.get("m") != server.key_hash(key)
              and server.key_hash(key) not in json.dumps(body4) and body4.get("m") == server.member_ref(server.key_hash(key)), body4)
        if m:
            cmd_tok = re.search(r"/dl/([A-Za-z0-9_.-]+)/", m.group(1)).group(1)
            decoded = base64.urlsafe_b64decode(cmd_tok.split(".")[0] + "===").decode()
            check("N4: the set-up command in the tool answer holds no key hash", server.key_hash(key) not in decoded and key not in decoded, decoded)
        for bad, why in (("\u00e9t\u00e9.abc", "a non-ASCII pass"), ("abc", "no dot"), ("a.b.c", "two dots"), (None, "no pass"), ("", "an empty pass")):
            check(f"N8: read_pass refuses {why} as bad, never an error", server.read_pass(bad) == (None, "bad"))
        listed = server._b64(json.dumps({"m": ["x"], "s": CDS, "e": int(time.time()) + 600}, separators=(",", ":")).encode())
        listed += "." + server._b64(server.hmac.new(server._pass_secret(), listed.encode(), server.hashlib.sha256).digest())
        check("N8: a validly signed pass with a list for the member is bad, never an error", server.read_pass(listed) == (None, "bad"))
        import socket
        hp = base.split("//")[1]
        with socket.create_connection((hp.split(":")[0], int(hp.split(":")[1])), timeout=10) as sk:
            sk.sendall(b"GET /dl/\xc3\xa9abc.def/" + CDS.encode() + b"/scripts/day_check.py HTTP/1.0\r\nHost: x\r\n\r\n")
            raw = b""
            while True:
                chunk = sk.recv(65536)
                if not chunk:
                    break
                raw += chunk
        check("N8: a non-ASCII pass on the wire gets 401, the connection is answered", raw.startswith(b"HTTP/1.0 401") or raw.startswith(b"HTTP/1.1 401"), raw[:60])
        os.environ["BUILDROOM_DOWNLOAD_SECRET"] = "x" * 10
        try:
            import io, contextlib
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                short = server._pass_secret()
                server._pass_secret()
            check("N8: a BUILDROOM_DOWNLOAD_SECRET shorter than 32 characters is not used, with one warning",
                  short == server._PASS_SECRET and (err.getvalue().count("shorter than 32") == 1 or server._WARNED), err.getvalue())
        finally:
            os.environ.pop("BUILDROOM_DOWNLOAD_SECRET", None)
        if (CON / "README.md").is_file():  # a branded build ships the connector without its README
            check("N8: the connector README documents BUILDROOM_DOWNLOAD_SECRET (32 characters or more)",
                  "BUILDROOM_DOWNLOAD_SECRET" in (CON / "README.md").read_text() and "32" in (CON / "README.md").read_text())
        # N5: any error in the set-up command prints one plain line, never a traceback
        bad_cmd = server.setup_command(base, server.mint_pass(server.key_hash(key), CDS, now=time.time() - 3600), CDS, ["scripts/day_check.py"])
        dest = Path(tempfile.mkdtemp(prefix="br-setup-bad-"))
        try:
            r = subprocess.run([sys.executable, "-I", "-c", bad_cmd[len('python3 -c "'):-1]], cwd=str(dest), capture_output=True, text=True, timeout=60)
            check("N5: a pass that has run out prints one plain line (start the session again), no traceback", r.returncode != 0
                  and r.stdout.startswith("Set up stopped: the set-up pass has run out") and "Traceback" not in r.stdout + r.stderr, (r.stdout, r.stderr))
            r = subprocess.run([sys.executable, "-I", "-c", server.setup_command("http://127.0.0.1:9", tok, CDS, ["scripts/day_check.py"])[len('python3 -c "'):-1]],
                               cwd=str(dest), capture_output=True, text=True, timeout=60)
            check("N5: any other stop prints one plain line naming the copy-out way, no traceback", r.returncode != 0
                  and r.stdout.startswith("Set up stopped: the scripts could not be saved") and "copy-out" in r.stdout
                  and "Traceback" not in r.stdout + r.stderr, (r.stdout, r.stderr))
        finally:
            shutil.rmtree(dest, ignore_errors=True)
        check("N5: a certificate problem names Install Certificates on a Mac and the copy-out way", "Install Certificates" in bad_cmd
              and "'CERTIFICATE' in str(v)" in bad_cmd and not re.search(r"[$`%&|<>^!]", bad_cmd) and bad_cmd.count('"') == 2)
        # N7: a linked scripts/ folder or a hard link is never served
        sk_root = Path(tempfile.mkdtemp(prefix="br-n7-"))
        try:
            outside = sk_root / "outside"
            outside.mkdir()
            (outside / "secret.py").write_text("print('outside')\n")
            s1 = sk_root / "skills" / "buildroom-linked"
            s1.mkdir(parents=True)
            (s1 / "SKILL.md").write_text("---\nname: x\ndescription: x\n---\n")
            (s1 / "references").mkdir()
            (s1 / "references" / "ok.md").write_text("fine\n")
            os.symlink(str(outside), str(s1 / "scripts"))
            (s1 / "assets").mkdir()
            os.link(str(outside / "secret.py"), str(s1 / "assets" / "hard.py"))
            fl = server.Content(sk_root / "skills", ROOT / "rollout/releases/README.md").files(s1)
            check("N7: a scripts/ folder that is a link to an outside folder serves nothing", not [f for f in fl if f.startswith("scripts/")], fl)
            check("N7: a file with a second name (a hard link) is never on the list", "assets/hard.py" not in fl and "references/ok.md" in fl, fl)
        finally:
            shutil.rmtree(sk_root, ignore_errors=True)
        check("set up: the key never reaches the usage log", key not in log.read_text())

        # ---- logs and secrets ---------------------------------------------------------------
        lines = log.read_text().splitlines()
        check("usage log: one line per tool call, with member, tool, skill, outcome",
              lines and all({"at", "member", "tool", "skill", "outcome"} <= set(json.loads(l)) for l in lines))
        check("usage log never holds an access key", "br_" not in log.read_text())
        httpd.shutdown()

        # ---- hosted mode: the list in a setting, usage to the host's logs ----------------
        exp = members_cli(mf, "export")
        check("members export: one line of JSON with hashes and no keys", exp.returncode == 0 and len(exp.stdout.strip().splitlines()) == 1
              and "br_" not in exp.stdout and json.loads(exp.stdout)["members"])
        import os, io, contextlib
        os.environ["BUILDROOM_MEMBERS_JSON"] = exp.stdout.strip()
        try:
            src_env = server.AllowlistSource(tmp / "does-not-exist.json")
            check("hosted: members read from BUILDROOM_MEMBERS_JSON when set", src_env.check(key)[0] and not src_env.check(old_key)[0])
            app2 = server.App(src_env, server.Content(ROOT / "skills", ROOT / "rollout/releases/README.md"), "stdout")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                app2.handle(key, {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "buildroom_status", "arguments": {}}})
            out = buf.getvalue()
            check("hosted: usage goes to the host's log as one line, never a key", out.startswith("usage {") and "br_" not in out, out)
        finally:
            del os.environ["BUILDROOM_MEMBERS_JSON"]
        rj = json.loads((ROOT.parent / "railway.json").read_text())
        check("railway.json: Dockerfile build, /health check, redeploys on skill changes",
              rj["build"]["builder"] == "DOCKERFILE" and rj["deploy"]["healthcheckPath"] == "/health" and "buildroom/skills/**" in rj["build"]["watchPatterns"])
        df = (CON / "Dockerfile").read_text()
        check("Dockerfile: copies only the connector, the skills and the release notes; runs as a non-root user",
              df.count("COPY ") == 3 and "join.py" in df and "guide.html" in df and "start.html" in df and "usage.py" in df and "dashboard.html" in df and all(f"example-{n}.html" in df for n in ("review", "build", "onepage", "offer-page", "sales-script", "referrals")) and "USER connector" in df and "members.json" not in df)
        di = (ROOT.parent / ".dockerignore").read_text()
        check(".dockerignore: everything excluded except what the image needs", di.splitlines()[1] == "*" and "!buildroom/skills/**" in di and "!buildroom/connector/guide.html" in di)

        # ---- sign-up: instant for clear payers, admin approval for the rest ----------------
        import hashlib as _h
        data = tmp / "data"
        env_keep = {k: os.environ.get(k) for k in ("BUILDROOM_DATA_DIR", "BUILDROOM_JOIN_CODE", "BUILDROOM_JOIN_UNTIL", "BUILDROOM_PREAPPROVED", "BUILDROOM_ADMIN_KEY_SHA256")}
        admin_key = "admin-test-key-123"
        os.environ.update({"BUILDROOM_DATA_DIR": str(data), "BUILDROOM_JOIN_CODE": "ROOM-1111",
                           "BUILDROOM_JOIN_UNTIL": (date.today() + timedelta(days=1)).isoformat(),
                           "BUILDROOM_PREAPPROVED": json.dumps([_h.sha256(b"payer@example.com").hexdigest()]),
                           "BUILDROOM_ADMIN_KEY_SHA256": _h.sha256(admin_key.encode()).hexdigest()})
        try:
            app3 = server.build_app(mf, ROOT / "skills", ROOT / "rollout/releases/README.md", log)
            h3 = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(app3))
            threading.Thread(target=h3.serve_forever, daemon=True).start()
            b3 = f"http://127.0.0.1:{h3.server_port}"
            jn = lambda body: post(b3 + "/join", body)
            page = urllib.request.urlopen(b3 + "/join").read().decode()
            check("join page: served, asks for name, email and room code, no outside scripts",
                  "Room code" in page and 'id="email"' in page and "<script src" not in page)
            # ---- the public Quick Start Guide ---------------------------------------------------
            import re as _re
            gp = urllib.request.urlopen(b3 + "/guide")
            guide = gp.read().decode()
            check("guide: served at /guide and at the bare address", gp.status == 200 and "Quick Start Guide" in guide
                  and urllib.request.urlopen(b3 + "/").read().decode() == guide)
            slugs = set(_re.findall(r'^ \["[a-z]+","([a-z-]+)",', guide, _re.M))
            on_disk = {d.name[len("buildroom-"):] for d in (ROOT / "skills").iterdir() if (d / "SKILL.md").exists()}
            check("guide: lists every tool in the release, and nothing that is not in it", slugs == on_disk,
                  f"missing {sorted(on_disk - slugs)}, extra {sorted(slugs - on_disk)}")
            check("guide: has the Export as PDF button and a print layout", 'id="pdf"' in guide and "window.print()" in guide and "@media print" in guide)
            check("guide: more commands for the book, speaking, blueprint and design tools",
                  all(c in guide for c in ("Write the next chapter", "Find me places to speak", "Make my org chart", "Set up my taste vault")))
            check("guide: self-contained (no outside scripts, styles, fonts or images)",
                  not _re.search(r'(src|href)="(https?:)?//', guide) and "@import" not in guide and not _re.search(r"url\(\s*['\"]?(https?:|//|data:)", guide))
            # ---- the Start Here page and its setup video ------------------------------------
            sp = urllib.request.urlopen(b3 + "/start").read().decode()
            # ---- the finished example ------------------------------------------------------------
            ex = {}
            for n in ("review", "build", "onepage", "offer-page", "sales-script", "referrals"):
                r = urllib.request.urlopen(b3 + "/example/" + n)
                ex[n] = r.read().decode()
            check("example: every page is served and says plainly that the business is made up", all("everyone named here are made up" in h and 'href="/guide#example"' in h for h in ex.values()))
            check("example: self-contained, and its links stay on the site", all(not _re.search(r'(src|href)="https?:', h) and "@import" not in h for h in ex.values())
                  and all(l.startswith("/example/") or l == "/guide#example" for h in ex.values() for l in _re.findall(r'href="([^"#][^"]*)"', h)), [l for h in ex.values() for l in _re.findall(r'href="([^"#][^"]*)"', h)][:8])
            check("example: the build page links to the review page and the three drafts", all(f'href="/example/{n}"' in ex["build"] for n in ("review", "offer-page", "sales-script", "referrals")))
            check("example: the review page tags its lines and the drafts show their blanks", "Drafted, approved by you" in ex["review"] and "From your files" in ex["review"] and "Needs you:" in ex["offer-page"])
            rvx, bdx = ex["review"], ex["build"]
            check("example: the review page shows the ideal client, then the positioning, then the offer, in its parts, its open list and its review form",
                  rvx.index('id="avatar"') < rvx.index('id="positioning"') < rvx.index('id="offer"') and "Part two</div><h2>Where you stand" in rvx and "Part three</div><h2>Your offer" in rvx
                  and rvx.index('<fieldset data-part="Where you stand">') < rvx.index('<fieldset data-part="Your offer">') and rvx.index("Where you stand: Your unfair advantage") < rvx.index("Your offer: Value of everything included")
                  and "who you serve, where you stand, what you sell" in rvx and "what you sell, where you stand" not in rvx + bdx)
            check("example: the build page lists the positioning before the offer, as a run now drafts them",
                  bdx.index("<h3>Ideal Client Avatar") < bdx.index("<h3>Positioning &amp; Messaging") < bdx.index("<h3>Signature Offer") < bdx.index("<h3>Offer Page Copy")
                  and "02_Positioning_Messaging.md" in bdx and "03_Signature_Offer.md" in bdx and "then your ideal client, your positioning and your offer on one page" in ex["onepage"])
            check("example: the one page shows her words and three drafted ways to say it", "in your own words." in ex["onepage"] and ex["onepage"].count("Drafted for you") == 3)
            check("example: no key, room code or real address, and no promise of results", not any(_re.search(r"BUILD-\d|br_[A-Za-z0-9]{8}|/mcp/|@gmail|@aimomentum", h) for h in ex.values())
                  and not any(_re.search(r"guaranteed results|you will (get|make|earn)", h, _re.I) for h in ex.values()))
            try:
                urllib.request.urlopen(b3 + "/example/../server.py"); bad = True
            except urllib.error.HTTPError:
                bad = False
            try:
                urllib.request.urlopen(b3 + "/example/secret"); bad2 = True
            except urllib.error.HTTPError:
                bad2 = False
            check("example: only the listed pages are served", not bad and not bad2)
            check("guide: shows a finished example before asking for anything", 'id="example"' in guide and "See what you get" in guide and guide.count('href="/example/') == 6
                  and "An example shows the work, not a result" in guide)
            check("guide: has a clear call to action to the Start Here page", guide.count('href="/start"') >= 2 and "Brand new?" in guide)
            check("start: served, with the first sentence and all three ways to connect",
                  "I'm new here. Help me get started." in sp and "Add custom connector" in sp
                  and "claude mcp add --transport http buildroom" in sp and 'codex mcp add buildroom --url' in sp and "Streamable HTTP" in sp)
            check("start: explains the Business File and links back to the guide and the join page",
                  "BUILDROOM_BUSINESS_FILE.md" in sp and 'href="/guide"' in sp and 'href="/join"' in sp)
            check("start: the foundation comes first with its one sentence, then Autopilot for the rest, and research still works by itself",
                  'id="autopilot"' in sp and ">Build my foundation<" in sp and ">Run autopilot<" in sp and sp.index(">Build my foundation<") < sp.index(">Run autopilot<")
                  and ">Research my business first<" in sp and ">Interview me about my business<" in sp and "<b>Research first.</b>" in sp and "Optional, about 15 minutes." not in sp
                  and "it stops there.</b>" in sp and "When your foundation is approved and you want the rest drafted, say this:" in sp
                  and "Without a foundation, Autopilot tells you so and offers to build it first." in sp
                  and "Nothing is published, sent or paid for." in sp and "does not run in a regular chat" in sp and 'href="#autopilot"' in sp)
            check("start: the first sentence ends with Build my foundation where there is a folder, and the avatar session in a regular chat",
                  'it is "Build my foundation", which fills in the rest of your Business File in one go. In a regular chat it is the Ideal Client Avatar session.' in sp)
            check("start: no video block until a video is uploaded", "<video" not in sp)
            check("start: self-contained, no room code or key, no long dashes",
                  not _re.search(r'(src|href)="(https?:)?//', sp) and not _re.search(r"BUILD-\d|ROOM-\d|br_[A-Za-z0-9]", sp)
                  and "\u2014" not in sp and "\u2013" not in sp)
            def put(name, body, k=None):
                rq = urllib.request.Request(b3 + "/admin/media/" + name, data=body, method="PUT")
                if k:
                    rq.add_header("Authorization", "Bearer " + k)
                try:
                    return urllib.request.urlopen(rq).status
                except urllib.error.HTTPError as e:
                    return e.code
            clip = bytes(range(256)) * 40
            check("media: upload refused without the admin key", put("setup.mp4", clip) == 401 and put("setup.mp4", clip, "wrong") == 401)
            check("media: only the two known file names are accepted", put("../signups.json", clip, admin_key) == 400 and put("x.mp4", clip, admin_key) == 400)
            check("media: the owner can upload the video", put("setup.mp4", clip, admin_key) == 200 and (data / "media" / "setup.mp4").read_bytes() == clip)
            mr = urllib.request.urlopen(b3 + "/media/setup.mp4")
            check("media: served whole with its type and Accept-Ranges", mr.read() == clip and mr.headers["Content-Type"] == "video/mp4" and mr.headers["Accept-Ranges"] == "bytes")
            rq = urllib.request.Request(b3 + "/media/setup.mp4", headers={"Range": "bytes=100-199"})
            mr = urllib.request.urlopen(rq)
            check("media: a byte range gets 206 and exactly those bytes", mr.status == 206 and mr.read() == clip[100:200] and mr.headers["Content-Range"] == f"bytes 100-199/{len(clip)}")
            mr = urllib.request.urlopen(urllib.request.Request(b3 + "/media/setup.mp4", headers={"Range": "bytes=-10"}))
            check("media: a suffix range gets the last bytes", mr.status == 206 and mr.read() == clip[-10:])
            def code(u, h=None):
                try:
                    return urllib.request.urlopen(urllib.request.Request(b3 + u, headers=h or {})).status
                except urllib.error.HTTPError as e:
                    return e.code
            check("media: a range past the end gets 416; other files are not served", code("/media/setup.mp4", {"Range": "bytes=999999-"}) == 416
                  and code("/media/signups.json") == 404 and code("/media/setup.jpg") == 404)
            check("start: the video block appears once the video is there", "<video" in urllib.request.urlopen(b3 + "/start").read().decode())
            # ---- the host dashboard ---------------------------------------------------------------
            import usage as _u
            from datetime import datetime as _dt, timezone as _tz, timedelta as _td
            now = _dt(2026, 11, 21, 12, 0, tzinfo=_tz.utc)
            L = lambda days, who, tool="buildroom_start_session", skill="buildroom-os", outcome="ok": {  # noqa: E731
                "at": (now - _td(days=days)).isoformat(), "member": who, "tool": tool, "skill": skill, "outcome": outcome}
            recs = [L(1, "a@x.com"), L(2, "a@x.com", skill="buildroom-autopilot"), L(2, "a@x.com", skill="buildroom-autopilot"),
                    L(10, "q@x.com"), L(40, "g@x.com"), L(3, "c@x.com", "buildroom_status", None), L(3, "c@x.com", "buildroom_list_sessions", None),
                    L(1, "h@x.com"), L(1, "s@x.com"), L(1, "bad@x.com", outcome="unknown")]
            mem = [{"email": e, "name": e[0].upper(), "status": "active", "added": "2026-11-01", "via": "instant"} for e in ("a@x.com", "q@x.com", "g@x.com", "c@x.com", "n@x.com")]
            mem.append({"email": "s@x.com", "name": "S", "status": "lapsed", "added": "2026-11-01", "via": "instant"})
            sk = [{"skill": "buildroom-os", "description": ""}, {"skill": "buildroom-autopilot", "description": ""}, {"skill": "buildroom-compass", "description": ""}]
            su = _u.summarize(recs, mem, sk, now)
            st = {m["email"]: m["state"] for m in su["members"]}
            check("dashboard: each member lands in the right state", st == {"a@x.com": "active", "q@x.com": "quiet", "g@x.com": "gone_quiet",
                  "c@x.com": "connected_not_started", "n@x.com": "not_connected", "s@x.com": "stopped", "h@x.com": "active"}, st)
            check("dashboard: people to check in on come first, longest wait first", [m["email"] for m in su["members"]][:3] == ["c@x.com", "g@x.com", "q@x.com"])
            ma = next(m for m in su["members"] if m["email"] == "a@x.com")
            check("dashboard: sessions, tools tried and the most used tool are counted", ma["sessions"] == 3 and ma["tools_used"] == 2 and ma["top_tool"] == "buildroom-autopilot" and ma["days_since_session"] == 1)
            check("dashboard: someone on the host list shows up from their activity alone", next(m for m in su["members"] if m["email"] == "h@x.com")["via"] == "host list")
            check("dashboard: a refused call never counts as activity", "bad@x.com" not in st and su["refused_30"] == 1)
            tl = {x["skill"]: x for x in su["tools"]}
            check("dashboard: tools ranked by sessions, unused tools listed with none", su["tools"][0]["skill"] == "buildroom-os" and tl["buildroom-os"]["starts"] == 5
                  and tl["buildroom-os"]["starts_30"] == 4 and tl["buildroom-autopilot"]["members"] == 1 and tl["buildroom-compass"]["starts"] == 0 and tl["buildroom-compass"]["last"] is None)
            check("dashboard: thirty days of activity, and it says when counting began", len(su["daily"]) == 30 and su["daily"][-2]["members"] == 3 and su["tracking_since"].startswith("2026-10-12"))
            dg = _u.digest(su, 2)
            dt = dg["text"]
            check("digest: the week in numbers, counting only sessions started", "2 of 6 members ran at least one session (4 sessions in all)" in dt and "2 sign-up request(s) waiting" in dt, dt[:500])
            check("digest: each group to check in on is named, with a note to send", "CONNECTED BUT NEVER RAN A SESSION: 1" in dt and "C <c@x.com>, connected 3 day(s) ago" in dt
                  and "GONE QUIET (no session in over 21 days): 1" in dt and "G <g@x.com>, last session 40 days ago" in dt and "HAVE A LINK, NEVER CONNECTED: 1" in dt and dt.count("A note you could send:") == 4)
            check("digest: first sessions are called out, stopped members are not chased", "WORTH A CONGRATULATIONS" in dt and "<h@x.com>" in dt.split("WORTH A CONGRATULATIONS")[1] and "s@x.com" not in dt.split("WORTH A CONGRATULATIONS")[0])
            check("digest: the subject line carries the two numbers that matter", dg["subject"] == "Build Room OS weekly: 2 active, 2 to check in on")
            check("digest: says what it counts, promises nothing, no long dashes", "counts sessions started, not results" in dt and "\u2014" not in dt and "\u2013" not in dt)
            check("digest: with nothing recorded it says so", "No activity has been recorded yet" in _u.digest(_u.summarize([], mem, sk, now))["text"])
            check("dashboard: no activity at all is handled", _u.summarize([], mem, sk, now)["tracking_since"] is None and _u.summarize([], [], [], now)["members"] == [])
            (data / "usage.jsonl").write_text("not json\n" + json.dumps(recs[0]) + "\n{\"at\": 1}\n")
            check("dashboard: damaged lines in the stored log are skipped", len(_u.read(str(data))) == 1 and _u.read(None) == [])
            (data / "usage.jsonl").unlink()
            check("guide: holds no room code, access key or member link", not _re.search(r"BUILD-\d|ROOM-\d|br_[A-Za-z0-9]|/mcp/", guide))
            check("guide: no dashes that read as AI, and no promise of results",
                  "\u2014" not in guide and "\u2013" not in guide and not _re.search(r"guarantee[ds]? (results|leads|revenue|clients)", guide, _re.I))
            s, r, _ = jn({"name": "Pat Payer", "email": "  Payer@Example.com ", "code": "room-1111"})
            check("join: a pre-approved email gets a link at once (email and code case-insensitive)", s == 200 and r["state"] == "approved" and r["key"].startswith("br_"), r)
            k1 = r["key"]
            check("join: that link works on the connector", not text(call(b3 + "/mcp", k1, "buildroom_status")[1])[1])
            check("join: signups.json holds a key fingerprint, never the key", k1 not in (data / "signups.json").read_text())
            check("join: the pre-approved list holds no emails, only fingerprints", "payer@example.com" not in os.environ["BUILDROOM_PREAPPROVED"])
            s, r, _ = jn({"name": "Pat Payer", "email": "payer@example.com", "code": "ROOM-1111"})
            check("join again: a returning member is asked first; no new link, and the old one keeps working",
                  r["state"] == "have_link" and "key" not in r and "switch your old one off" in r["message"]
                  and post(b3 + "/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, k1)[0] == 200, r)
            check("join again: 'replace' must be exactly true", jn({"name": "Pat Payer", "email": "payer@example.com", "code": "ROOM-1111",
                                                                   "replace": "yes"})[1]["state"] == "have_link")
            s, r, _ = jn({"name": "Pat Payer", "email": "payer@example.com", "code": "ROOM-1111", "replace": True})
            check("join again, asking for a new link: a new one, and the old one stops", r["state"] == "approved" and r["key"] != k1
                  and "old one no longer works" in r["message"]
                  and post(b3 + "/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, k1)[0] == 401, r)
            check("join page: offers a new link only behind a button", "Give me a new link" in page and "replace:replace===true" in page)
            s, r, _ = jn({"name": "New Person", "email": "new@example.com", "code": "ROOM-1111"})
            check("join: an unknown email waits for approval, no key", r["state"] == "pending" and "key" not in r, r)
            check("join: waiting again stays pending, one request", jn({"name": "New Person", "email": "new@example.com", "code": "ROOM-1111"})[1]["state"] == "pending"
                  and len(json.loads((data / "signups.json").read_text())["requests"]) == 1)
            check("join: wrong room code refused", jn({"name": "X", "email": "x@example.com", "code": "NOPE"})[1]["state"] == "bad_code")
            check("join: bad email refused", jn({"name": "X", "email": "not-an-email", "code": "ROOM-1111"})[1]["state"] == "bad_email")
            check("join: someone already on the host list is told to use their own link", jn({"name": "Pilot", "email": "pilot@example.com", "code": "ROOM-1111"})[1]["state"] == "already")
            adm = lambda m, body=None: post(b3 + "/admin/api", body or {}, admin_key) if m == "POST" else None
            req = urllib.request.Request(b3 + "/admin/api", headers={"Authorization": "Bearer wrong"})
            try:
                urllib.request.urlopen(req); bad = 200
            except urllib.error.HTTPError as e:
                bad = e.code
            check("admin: a wrong admin key is refused", bad == 401)
            req = urllib.request.Request(b3 + "/admin/api", headers={"Authorization": "Bearer " + admin_key})
            listing = json.loads(urllib.request.urlopen(req).read())
            check("admin: lists the pending request and the signed-up member, never a key fingerprint",
                  [r["email"] for r in listing["requests"]] == ["new@example.com"] and listing["members"][0]["email"] == "payer@example.com"
                  and "key_sha256" not in json.dumps(listing))
            check("admin page: served, asks for the admin key", "Admin key" in urllib.request.urlopen(b3 + "/admin").read().decode())
            def ucode(k=None):
                rq = urllib.request.Request(b3 + "/admin/usage", headers={"Authorization": "Bearer " + k} if k else {})
                try:
                    r = urllib.request.urlopen(rq)
                    return r.status, json.loads(r.read())
                except urllib.error.HTTPError as e:
                    return e.code, None
            check("dashboard: the numbers need the admin key", ucode()[0] == 401 and ucode("wrong")[0] == 401)
            def dcode(k=None):
                rq = urllib.request.Request(b3 + "/admin/digest", headers={"Authorization": "Bearer " + k} if k else {})
                try:
                    r = urllib.request.urlopen(rq)
                    return r.status, json.loads(r.read())
                except urllib.error.HTTPError as e:
                    return e.code, None
            check("digest: needs the admin key, and comes back as a subject and plain text", dcode()[0] == 401 and dcode(admin_key)[0] == 200
                  and set(dcode(admin_key)[1]) == {"subject", "text"} and "THE WEEK IN NUMBERS" in dcode(admin_key)[1]["text"])
            dkey = post(b3 + "/admin/api", {"email": "dash@example.com", "decision": "link"}, admin_key)[1].get("key")
            call(b3 + "/mcp", dkey, "buildroom_status")
            call(b3 + "/mcp", dkey, "buildroom_start_session", {"skill": "buildroom-os"})
            s, du = ucode(admin_key)
            me = next((m for m in (du or {}).get("members", []) if m["email"] == "dash@example.com"), {})
            check("dashboard: a member's real session shows up for the host", s == 200 and me.get("state") == "active" and me.get("sessions") == 1 and me.get("top_tool") == "buildroom-os", me)
            stored = (data / "usage.jsonl").read_text()
            check("dashboard: the stored log holds the member, tool and outcome, and never a key", "dash@example.com" in stored and "buildroom_start_session" in stored and "br_" not in stored)
            dp = urllib.request.urlopen(b3 + "/admin/dashboard")
            dh = dp.read().decode()
            check("dashboard: the page is served, asks for the admin key, and holds no member data itself", dp.status == 200 and 'id="k" type="password"' in dh
                  and "dash@example.com" not in dh and "noindex" in dh and not _re.search(r'(src|href)="(https?:)?//', dh))
            check("dashboard: says what is and is not recorded", "Nothing a member types and nothing from their Business File is ever stored here." in dh)
            check("dashboard: linked from the approvals page", 'href="/admin/dashboard"' in urllib.request.urlopen(b3 + "/admin").read().decode())
            check("dashboard: the week in words is one press away", 'id="dg"' in dh and "/admin/digest" in dh)
            check("dashboard: no long dashes", "\u2014" not in dh and "\u2013" not in dh)
            check("admin: approve", adm("POST", {"email": "new@example.com", "decision": "approve"})[1].get("ok"))
            s, r, _ = jn({"name": "New Person", "email": "new@example.com", "code": "ROOM-1111"})
            check("join after approval: the link is given", r["state"] == "approved" and r["key"].startswith("br_"), r)
            jn({"name": "Nope", "email": "nope@example.com", "code": "ROOM-1111"})
            adm("POST", {"email": "nope@example.com", "decision": "decline"})
            check("join after decline: told to contact the team, no key", jn({"name": "Nope", "email": "nope@example.com", "code": "ROOM-1111"})[1]["state"] == "declined")
            check("the owner page offers a new link for someone already approved", "New link (stops the old one)" in (ROOT / "connector/join.py").read_text())
            check("the owner page can give access back to someone whose access was stopped", "Give access back (new link)" in (ROOT / "connector/join.py").read_text())
            _pg = (ROOT / "connector/join.py").read_text()
            check("the link to send shows above the lists and scrolls into view", _pg.index('id="sent"') < _pg.index('id="reqs"') and "scrollIntoView" in _pg and 'id="sendcopy"' in _pg)
            check("the owner page writes the member's email for the owner to send, and says nothing is emailed by itself", "mailto:" in _pg and 'id="sendmail"' in _pg and "Nothing is emailed for you" in _pg)
            check("the access email and the setup page warn that Copy link address can add a Google address in front of the link", "Do not use Copy link address" in _pg and "adds a Google address in front" in _pg and "Copy link address</b> can add a Google address in front" in (ROOT / "connector" / "start.html").read_text())
            s, r, _ = adm("POST", {"email": "nope@example.com", "decision": "link"})
            check("admin: approve and get link gives a working link to send", r.get("key") and not text(call(b3 + "/mcp", r["key"], "buildroom_status")[1])[1])
            adm("POST", {"email": "payer@example.com", "decision": "lapse"})
            newest = json.loads((data / "signups.json").read_text())
            check("admin: stop access lapses the member", [m["status"] for m in newest["members"] if m["email"] == "payer@example.com"] == ["lapsed"])
            s, r, _ = jn({"name": "Pat Payer", "email": "payer@example.com", "code": "ROOM-1111", "replace": True})
            check("join: access the team stopped does not come back by signing up again, even when pre-approved",
                  r["state"] == "declined" and "key" not in r, r)
            s, r, _ = jn({"name": "New Person", "email": "new@example.com", "code": "ROOM-1111"})
            check("join: an approved member who comes back is asked first too", r["state"] == "have_link" and "key" not in r, r)
            check("admin: an unknown decision is refused", adm("POST", {"email": "x@example.com", "decision": "delete"})[0] == 400)
            os.environ["BUILDROOM_JOIN_UNTIL"] = (date.today() - timedelta(days=2)).isoformat()
            check("join: closed after the last day", jn({"name": "Late", "email": "late@example.com", "code": "ROOM-1111"})[1]["state"] == "closed")
            del os.environ["BUILDROOM_JOIN_CODE"]
            check("join: closed when no room code is set", jn({"name": "Late", "email": "late@example.com", "code": ""})[1]["state"] == "closed")
            os.environ["BUILDROOM_JOIN_CODE"] = "ROOM-1111"; os.environ["BUILDROOM_JOIN_UNTIL"] = date.today().isoformat()
            for _ in range(40):
                s_last = jn({"name": "Spam", "email": "spam@example.com", "code": "WRONG"})[0]
            check("join: too many tries from one address are slowed down", s_last == 429)
            h3.shutdown()
        finally:
            for k, v in env_keep.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

        src = (CON / "server.py").read_text()
        check("usage: standard library only", all(l.split()[1].split(".")[0] in {"json", "re", "datetime", "pathlib"}
              for l in (CON / "usage.py").read_text().splitlines() if l.startswith(("import ", "from "))))
        check("server: no third-party imports (runs on any Python host)",
              all(m.strip().split(".")[0] in {"argparse", "base64", "hashlib", "hmac", "json", "os", "re", "secrets", "sys", "threading", "time", "datetime", "http", "pathlib", "join", "usage"}
                  for l in src.splitlines() if l.startswith(("import ", "from "))
                  for m in (l.split()[1:2] if l.startswith("from ") else l.split("#")[0][7:].split(","))))
        check("server: the request log is silenced (paths can carry keys)", "def log_message" in src)
        check("server: membership source is swappable (allowlist now, GoHighLevel later)", "BUILDROOM_MEMBER_SOURCE" in src and "gohighlevel" in src)
        gi = (CON / ".gitignore").read_text()
        check(".gitignore keeps members.json and usage.jsonl out of git", "members.json" in gi and "usage.jsonl" in gi)
        check("no em dashes in the connector", not any("—" in p.read_text() for p in CON.glob("*") if p.is_file()))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    passed = sum(RESULTS)
    print(f"\n{passed}/{len(RESULTS)} checks passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
