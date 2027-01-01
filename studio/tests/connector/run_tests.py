#!/usr/bin/env python3
"""Tests for AI Momentum Studio connector (pilot MCP server).

Usage:  python3 studio/tests/connector/run_tests.py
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
    return subprocess.run([sys.executable, "-B", str(CON / "builders.py"), "--builders", str(path), "--base-url", "https://example.test", *args],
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
    if not (isinstance(resp, dict) and isinstance(resp.get("result"), dict)):  # an error or an HTTP refusal: reported as a failed check, never a crash
        return json.dumps(resp)[:300] if resp else "", True
    return resp["result"]["content"][0]["text"], resp["result"]["isError"]


def main():
    tmp = Path(tempfile.mkdtemp(prefix="br-connector-"))
    mf, log = tmp / "builders.json", tmp / "usage.jsonl"
    try:
        # ---- builders.py ------------------------------------------------------------
        p = members_cli(mf, "add", "Pilot@Example.com", "--until", (date.today() + timedelta(days=30)).isoformat(), "--name", "Pat")
        key = next((w for w in p.stdout.split() if w.startswith("br_")), None)
        check("builders add: prints a key once, with both connection forms", p.returncode == 0 and key and f"/mcp/{key}" in p.stdout and f"Bearer {key}" in p.stdout, p.stdout)
        stored = mf.read_text()
        check("builders.json keeps only the key's sha256, never the key", key not in stored and server.key_hash(key) in stored)
        check("builders.json is private to the owner (mode 600)", (mf.stat().st_mode & 0o077) == 0)
        check("email stored lower-case", '"pilot@example.com"' in stored)
        check("adding the same builder twice is refused", members_cli(mf, "add", "pilot@example.com").returncode == 1)
        lapsed_key = next(w for w in members_cli(mf, "add", "gone@example.com").stdout.split() if w.startswith("br_"))
        members_cli(mf, "lapse", "gone@example.com")
        old_key = next(w for w in members_cli(mf, "add", "old@example.com", "--until", (date.today() - timedelta(days=30)).isoformat()).stdout.split() if w.startswith("br_"))
        grace_key = next(w for w in members_cli(mf, "add", "grace@example.com", "--until", (date.today() - timedelta(days=3)).isoformat()).stdout.split() if w.startswith("br_"))
        check("builders list shows status without keys", "gone@example.com" in members_cli(mf, "list").stdout and "br_" not in members_cli(mf, "list").stdout)
        check("builders.py rejects a bad date", members_cli(mf, "add", "x@example.com", "--until", "next week").returncode != 0)

        # ---- the server ---------------------------------------------------------------
        app = server.build_app(mf, ROOT / "skills", ROOT / "rollout/releases/README.md", log)
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(app))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{httpd.server_port}"
        url = base + "/mcp"

        s, r, h = post(url, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}, key)
        check("initialize: 200, server info, tools capability, instructions", s == 200 and r["result"]["serverInfo"]["name"] == "studio"
              and "tools" in r["result"]["capabilities"] and "Studio File" in r["result"]["instructions"], r)
        check("initialize: echoes a supported protocol version, issues a session id", r["result"]["protocolVersion"] == "2025-06-18" and h.get("Mcp-Session-Id"))
        s, r, _ = post(url, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "1999-01-01"}}, key)
        check("initialize: an unknown version gets the newest supported", r["result"]["protocolVersion"] == server.PROTOCOL_VERSIONS[0])
        s, r, _ = post(url, {"jsonrpc": "2.0", "method": "notifications/initialized"}, key)
        check("notification: 202 with no body", s == 202 and r is None, s)
        s, r, _ = post(url, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, key)
        names = [t["name"] for t in r["result"]["tools"]]
        check("tools/list: the nine AI Momentum Studio tools", names == ["studio_status", "studio_list_builds", "studio_find_tool", "studio_start_build", "studio_get_file", "studio_whats_new",
                                                                  "studio_report", "studio_sharing", "studio_benchmarks"], names)
        check("ping answers", post(url, {"jsonrpc": "2.0", "id": 3, "method": "ping"}, key)[1]["result"] == {})
        check("unknown method: JSON-RPC -32601", post(url, {"jsonrpc": "2.0", "id": 4, "method": "nope"}, key)[1]["error"]["code"] == -32601)

        # ---- access ---------------------------------------------------------------------
        check("no key: 401", post(url, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})[0] == 401)
        s_, r_, _ = post(url, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}, "br_wrong")
        t_, e_ = text(call(url, "br_wrong", "studio_start_build", {"skill": "studio-os"})[1])
        check("unknown key: it connects, and every tool call says what to do instead of a bare 401 (a new link at /join, or the help line), serving nothing",
              s_ == 200 and "result" in r_ and e_ and "This AI Momentum Studio link is not working" in t_ and "studio.aimomentumlabs.com/join" in t_
              and "Contact the AI Momentum Studio team." in t_ and "# AI Momentum Studio" not in t_ and "@" not in t_, t_)
        t, err = text(call(url, key, "studio_status")[1])
        check("current builder: status says current", not err and "current (pilot@example.com)" in t, t)
        s, r, _ = post(f"{url}/{key}", {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "studio_status", "arguments": {}}})
        check("key in the URL works (Claude desktop custom connectors)", s == 200 and not r["result"]["isError"])
        t, err = text(call(url, lapsed_key, "studio_start_build", {"skill": "studio-os"})[1])
        check("lapsed builder: refused politely, told their files stay with them, and where to get help", err and "not current" in t and "stay with you" in t
              and "Need help? Contact the AI Momentum Studio team." in t and "Contact the AI Momentum Studio team to reactivate" not in t, t)
        check("lapsed builder can still connect (so they see why)", post(url, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}, lapsed_key)[0] == 200)
        t, err = text(call(url, old_key, "studio_list_builds")[1])
        check("expired past the grace period: refused", err and "expired" in t, t)
        t, err = text(call(url, grace_key, "studio_list_builds")[1])
        check("expired 3 days ago, inside the 7-day grace: allowed", not err, t)
        members_cli(mf, "reactivate", "gone@example.com")
        check("reactivate takes effect without a restart", not text(call(url, lapsed_key, "studio_status")[1])[1])
        new = next(w for w in members_cli(mf, "new-key", "pilot@example.com").stdout.split() if w.startswith("br_"))
        check("new-key: the old key stops at once (its calls say the link is not working), the new one works",
              text(call(url, key, "studio_status")[1])[1] and "not working" in text(call(url, key, "studio_status")[1])[0] and not text(call(url, new, "studio_status")[1])[1])
        key = new

        # ---- content ----------------------------------------------------------------------
        t, err = text(call(url, key, "studio_list_builds")[1])
        n_skills = len([d for d in (ROOT / "skills").iterdir() if (d / "SKILL.md").exists()])
        check(f"list_sessions: all {n_skills} builds with descriptions", t.count("\n- studio-") == n_skills and "studio-continuity:" in t, t[:200])
        t, err = text(call(url, key, "studio_start_build", {"skill": "studio-search-answer-engine"})[1])
        skill_md = (ROOT / "skills/studio-search-answer-engine/SKILL.md").read_text()
        check("start_session: the exact SKILL.md, then its file list", t.startswith(skill_md) and "references/answer-standard.md" in t and "scripts/publish.py" in t)
        check("start_session: says the Studio File stays on the builder's computer", "Studio File on their computer only" in t)
        t, err = text(call(url, key, "studio_get_file", {"skill": "studio-search-answer-engine", "path": "references/answer-standard.md"})[1])
        check("get_file: a listed reference, byte for byte", t == (ROOT / "skills/studio-search-answer-engine/references/answer-standard.md").read_text())
        for bad in ("../../../etc/passwd", "references/../SKILL.md", "/etc/passwd", "references/nope.md", "SKILL.md", "references\\..\\x"):
            check(f"get_file refuses {bad!r}", text(call(url, key, "studio_get_file", {"skill": "studio-os", "path": bad})[1])[1])
        # a build's scripts read files from assets/, and some references sit in a folder: all of it must be reachable
        t, _ = text(call(url, key, "studio_start_build", {"skill": "studio-local-presence-audit"})[1])
        check("start_session: lists the audit's checklist file and says to keep the folder layout", "- assets/findings.json" in t and "scripts/ beside assets/" in t)
        t, err = text(call(url, key, "studio_get_file", {"skill": "studio-local-presence-audit", "path": "assets/findings.json"})[1])
        check("get_file: an assets file, byte for byte", not err and t == (ROOT / "skills/studio-local-presence-audit/assets/findings.json").read_text())
        t, err = text(call(url, key, "studio_get_file", {"skill": "studio-video-director", "path": "references/playbooks/ad.md"})[1])
        check("get_file: a reference inside a folder", not err and t == (ROOT / "skills/studio-video-director/references/playbooks/ad.md").read_text())
        missing, odd = [], []
        for sk in sorted((ROOT / "skills").iterdir()):
            if not (sk / "SKILL.md").exists():
                continue
            listed = text(call(url, key, "studio_start_build", {"skill": sk.name})[1])[0]
            for sub in ("references", "scripts", "assets"):
                for f in (sk / sub).rglob("*") if (sk / sub).is_dir() else []:
                    if f.is_file() and "__pycache__" not in f.parts and f"- {f.relative_to(sk).as_posix()}\n" not in listed + "\n":
                        missing.append(f"{sk.name}/{f.relative_to(sk).as_posix()}")
            odd += [f"{sk.name}/{x.name}" for x in sk.iterdir() if x.is_dir() and x.name not in ("references", "scripts", "assets")]
        check("every file of every build is on its list, so none is out of a builder's reach", not missing, missing[:8])
        binary = [f"{sk.name}/{f.relative_to(sk).as_posix()}" for sk in (ROOT / "skills").iterdir() if (sk / "SKILL.md").exists()
                  for sub in ("references", "scripts", "assets") for f in ((sk / sub).rglob("*") if (sk / sub).is_dir() else [])
                  if f.is_file() and "__pycache__" not in f.parts and f.suffix not in server.FILE_TYPES]
        check("every build file is a text file the connector serves (no pictures or other binary files)", not binary, binary[:8])
        check("no build keeps files in a folder the connector does not serve", not odd, odd[:8])
        import tempfile as _tf, subprocess as _sp
        got = Path(_tf.mkdtemp()) / "studio-local-presence-audit"
        listed = text(call(url, key, "studio_start_build", {"skill": "studio-local-presence-audit"})[1])[0]
        for rel in re.findall(r"^- ((?:scripts|assets)/\S+)$", listed, re.M):
            (got / rel).parent.mkdir(parents=True, exist_ok=True)
            (got / rel).write_text(text(call(url, key, "studio_get_file", {"skill": "studio-local-presence-audit", "path": rel})[1])[0])
        r = _sp.run([sys.executable, "-B", str(got / "scripts/audit.py"), "catalog"], capture_output=True, text=True, timeout=60)
        check("the audit script runs from files fetched through the connector alone", r.returncode == 0 and "profile-claimed" in r.stdout, r.stderr[-300:])
        # the finder: a builder says what they need in their own words, and never has to know a tool's name
        def found(need):
            t, err = text(call(url, key, "studio_find_tool", {"need": need})[1])
            return [l[2:].split(":")[0].replace("studio-", "") for l in t.splitlines() if l.startswith("- studio-")], t, err
        for need, want in (("I need to get more customers", "leadgen"), ("people call and nobody rings them back", "never-miss-a-lead"),
                           ("my old customers stopped coming in", "bring-them-back"), ("what should I charge", "signature-offer"),
                           ("I have too many half done projects", "triage"), ("I need to write down how we close the shop at night so my new guy can do it without calling me", "sop-creator"), ("write down how I open the store", "sop-creator"), ("how do I close a sale", "sales-script"), ("check a local business for a client", "local-presence-audit"),
                           ("I do not know where to start", "os"), ("my website looks bad", "website-design-studio"),
                           ("here are my interview notes", "idea-lab"), ("prepare my interview questions", "idea-lab"), ("new product for my existing customers", "idea-lab"),
                           ("interview questions for a new hire", "hiring-kit"), ("I am hiring an assistant", "hiring-kit"), ("get more customers", "leadgen"),
                           ("job interview questions", "hiring-kit"), ("candidate interview notes", "hiring-kit"), ("for my new hire, here are my interview notes", "hiring-kit"), ("interview questions for staff", "hiring-kit"),
                           ("interview questions for my receptionist opening", "hiring-kit"), ("my interview notes for the open position", "hiring-kit"), ("prepare interview questions to vet a contractor", "hiring-kit"),
                           ("here are my notes from interviewing a candidate", "hiring-kit"), ("help me interview potential customers about their problem", "idea-lab"), ("a new service for clients I already have", "idea-lab"),
                           ("here is a transcript of my call with a customer", "idea-lab"), ("what else could I sell to my current customers", "idea-lab"), ("my customers keep asking for something I do not sell", "idea-lab"),
                           ("I interviewed three salon owners yesterday, what next", "idea-lab"),
                           ("questions for interviewing a nanny", "hiring-kit"), ("interview scorecard for a sales rep", "hiring-kit"),
                           ("build my foundation", "autopilot"), ("fill in my studio file", "autopilot"), ("set up my foundation", "autopilot"), ("run the foundation", "autopilot"),
                           ("build my studio file", "autopilot"), ("where do I start", "os"),
                           ("get started", "os"), ("help me get started", "os"), ("I'm new here. Help me get started.", "os"), ("how do I start", "os"),
                           ("build me a website", "website-design-studio"), ("make a web page for my bakery", "website-design-studio"), ("my website looks like AI made it", "website-design-studio"), ("Hazme un sitio web", "website-design-studio"),
                           ("I just need a better email to send to people who asked about my coaching", "copy-engine"), ("I want to get clients from YouTube videos", "youtube-engine")):
            got, _, err = found(need)
            check(f"find_tool: {need!r} leads to {want}", not err and got[:1] == [want], got[:4])
        got, _, _ = found("I just need a better email to send to people who asked about my coaching")
        check("find_tool: the better email to people who asked offers the Decision Machine second, not Bring Them Back first", got[:2] == ["copy-engine", "decision-machine"], got[:4])
        for need, want in (("I want to start a new business", "idea-lab"), ("get started with LinkedIn", "linkedin")):
            got, _, _ = found(need)
            check(f"find_tool: getting started with something else still goes to that ({need!r} leads to {want})", got[:1] == [want], got[:4])
        for need, want in (("hirng someone", "hiring-kit"), ("make a vidoe", "video-director"), ("webnar", "webinar-builder"), ("posisioning", "positioning-messaging")):
            got, _, _ = found(need)
            check(f"find_tool: a typo still finds it ({need!r})", want in got[:2], got[:4])
        for need, want in (("quiero conseguir más clientes", "leadgen"), ("escribir mi libro", "book-builder"), ("guion de ventas", "sales-script"), ("quiero anotar como cerramos la tienda", "sop-creator"),
                           ("página de ventas", "offer-page-copy"), ("¿cuánto debo cobrar?", "signature-offer"), ("contratar a alguien", "hiring-kit"),
                           ("construye mi base", "autopilot"), ("quiero llenar mi studio file", "autopilot"), ("¿dónde empiezo?", "os"),
                           ("Soy nuevo aquí. Ayúdame a empezar.", "os")):
            got, _, err = found(need)
            check(f"find_tool in Spanish: {need!r} leads to {want}", not err and got[:1] == [want], got[:4])
        got, t, err = found("zzzqqq")
        check("find_tool: no match says to read the full list before saying nothing fits", not err and not got and "studio_list_builds" in t and "does not mean none fits" in t)
        got, t, _ = found("I need to get more customers")
        check("find_tool: at most six, and it tells the assistant to judge by meaning", 1 <= len(got) <= 6 and "judge by meaning" in t)
        for bad in ("", "   ", None, 7):
            check(f"find_tool refuses need {bad!r}", text(call(url, key, "studio_find_tool", {"need": bad})[1])[1])
        guide_html = (ROOT / "connector/guide.html").read_text()
        slugs = set(re.findall(r'^ \["[a-z]+","([a-z0-9-]+)"', guide_html, re.M))
        rules = server.need_rules()
        check("finder: the guide and the connector read the same word groups and situation rules", len(server.alike_groups()) >= 20 and len(rules) >= 10)
        check("finder: every situation rule names real tools, and each pattern is valid", all(set(sl) <= slugs and (ROOT / "skills" / f"studio-{sl[0]}").is_dir() and re.compile(pt) for pt, sl in rules),
              [sl for _, sl in rules if not set(sl) <= slugs])
        rows = re.findall(r'^ \["([a-z]+)","([a-z0-9-]+)","([^"]+)","([^"]+)","([^"]+)"', guide_html, re.M)
        cats = re.findall(r'^  \["([a-z]+)", "([^"]+)", "([^"]+)"', guide_html, re.M)
        check("guide: the foundation is the first area, named for what it does, with why it comes first", cats[:2] == [
              ("foundation", "Build your foundation", "These fill your Studio File, which every other tool reads. Do them first, in this order."),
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
              and "If you already built your ideal client, positioning and offer in their own builds" in start_html
              and "Tu base es tu cliente ideal, tu posicionamiento y tu oferta." in start_html and "Tu cliente ideal, tu posicionamiento y tu oferta, con cada línea" in start_html
              and "Si ya creaste tu cliente ideal, tu posicionamiento y tu oferta en sus propias sesiones" in start_html)
        check("guide: Autopilot is not in the foundation area; it starts the next one, with the navigator, the offer page, the funnel and lead capture",
              [r[1] for r in rows if r[0] == "start"] == ["os", "autopilot", "offer-page-copy", "funnel-map", "lead-capture"], [r[1] for r in rows if r[0] == "start"])
        auto_row = next(r for r in rows if r[1] == "autopilot")
        auto_line = next(l for l in guide_html.splitlines() if l.startswith(' ["start","autopilot"')) + guide_html.split(' ["start","autopilot"')[1].split("\n")[1]
        check("guide: Autopilot's card says it runs after the foundation, and the foundation command has one home, the area's heading", auto_row[3] == "Run autopilot"
              and auto_row[4].startswith("After your foundation is approved, drafts your offer page") and "offers to build it first" in auto_row[4]
              and "Build my foundation" not in auto_line and guide_html.count('"Build my foundation"') == 1 and guide_html.count('"Construye mi base"') == 1, auto_row[4][:90])
        check("guide: the one command and its line are written for both languages, and say it needs a folder", '["Build my foundation", "Runs all of this in one go: research first, a few questions to fill the gaps, then your ideal client, positioning and offer for you to review. It needs Cowork, Claude Code or Codex, because it saves its work in a folder."]' in guide_html
              and 'foundation:["Construye tu base","Estas llenan tu Studio File, que todas las demás herramientas leen. Hazlas primero, en este orden.",' in guide_html
              and '["Construye mi base","Hace todo esto de una sola vez: primero investiga,' in guide_html and "Necesita Cowork, Claude Code o Codex, porque guarda su trabajo en una carpeta.\"]]," in guide_html and 'start:["Empieza a construir","Cuando tu base ya está lista."]' in guide_html
              and 'const UPDATED = "2026-12-23"' in guide_html)
        check("guide: the search asks for the builder's own words and offers the finder phrase", "Describe what you need" in guide_html and '"Find me a tool for"' in guide_html and "It reads what you mean, not the exact words" in guide_html)
        nav = (ROOT / "skills/studio-os/SKILL.md").read_text()
        check("navigator: has the tool finder, matches by meaning and never asks the builder to rephrase", "Tool finder" in nav and "Match by meaning, not by words" in nav and "never ask them to rephrase" in nav
              and "find me a tool for" in nav.split("---")[1])
        cat = lambda n: json.loads((ROOT / "connector/guide.html").read_text(encoding="utf-8").split(f"const {n} = ", 1)[1].split(";\n", 1)[0])  # noqa: E731
        es, miss = cat("TOOLS_ES"), []
        for row in cat("TOOLS"):
            for phrase in (row[3], es[row[1]][0], *(row[7] if len(row) > 7 else []), *(es[row[1]][3] if len(es[row[1]]) > 3 else [])):
                if f"best first:\n- studio-{row[1]}:" not in text(call(url, key, "studio_find_tool", {"need": phrase})[1])[0]:
                    miss.append((phrase, row[1]))
        check("find_tool: the phrase on every card in the guide, in English and Spanish, leads to that card's tool", not miss, miss)
        check("instructions: the assistant is told the builder never needs an exact phrase", "studio_find_tool" in server.INSTRUCTIONS and server.INSTRUCTIONS[:512].startswith("AI Momentum Studio: the current version"))
        # ---- a new builder: the first sentence is the check, the fast path, and only a little reading before the first question ----
        # (what an older connector lacks reads as empty, so against it these checks fail one by one instead of stopping the run)
        import join as J
        rd_ = lambda p_: p_.read_text(encoding="utf-8") if p_.is_file() else ""  # noqa: E731
        LIST_FIRST, REF_ES, MSGS = getattr(server, "LIST_FIRST", "\x00"), getattr(server, "REFUSALS_ES", {}), getattr(J, "MESSAGES", {})
        jpage = lambda l_: J.join_page(l_) if hasattr(J, "join_page") else J.JOIN_PAGE  # noqa: E731
        lpage = lambda l_: J.link_page(l_) if hasattr(J, "link_page") else J.LINK_PAGE  # noqa: E731
        helpt = lambda l_: J.help_text(l_) if hasattr(J, "help_text") else ""  # noqa: E731
        ins = server.INSTRUCTIONS
        check("instructions: a builder who is new or asks how to start goes straight to the navigator, said in the first 512 characters, which keep the privacy line",
              "If the builder is new or asks how to start, call studio_start_build for studio-os at once, no list." in ins[:512]
              and "never send it here" in ins[:512] and "studio_list_builds" in ins[:512], ins[:512])
        check("instructions: with a new builder, the check for old copies waits until after their first answer", "With a new builder, check after their first answer, not before." in ins)
        t, err = text(call(url, key, "studio_list_builds")[1])
        first_line = t.split("\n")[0]
        check("list_sessions: opens by telling the assistant not to show the list to a builder with no goal yet, but to say they are connected and start the navigator",
              not err and t.startswith(LIST_FIRST) and "do not show them this list" in first_line and "AI Momentum Studio is connected" in first_line
              and "studio_start_build for studio-os" in first_line and t.count("\n- studio-") == n_skills, first_line)
        osk = (ROOT / "skills/studio-os/SKILL.md").read_text(encoding="utf-8")
        dsk = (ROOT / "skills/studio-discovery-engine/SKILL.md").read_text(encoding="utf-8")
        fsr = rd_(ROOT / "skills/studio-discovery-engine/references/first-session.md")
        ddr = (ROOT / "skills/studio-discovery-engine/references/deep-discovery.md").read_text(encoding="utf-8")
        case3 = (osk.split("### Case 3")[1:] or [""])[0].split("### Case 4")[0]
        check("navigator: a brand-new builder is welcomed and asked one question about their website, with nothing read first",
              "**A brand-new builder**" in osk.split("## Prerequisites")[0] and "read nothing else first" in osk and "Do not read the roadmap, the protocol or the template first" in case3
              and "do not call `studio_list_builds` or `studio_find_tool`" in case3 and '"Do you have a website for your business? Paste the address, or say you have nothing online."' in case3
              and "Read these reference files before any builder-facing work" not in osk and "weekly" not in osk, case3[:300])
        check("navigator: after the first answer it does the old-copies check, reports the hand-over (handed-off, step handoff), starts the Discovery Engine and loads first-session.md only",
              -1 < case3.find("After their answer, and not before") < case3.find("connector-cleanup.md") < case3.find("`studio_report` with skill `studio-os`, event `handed-off` and step `handoff`")
              < case3.find("`studio_start_build` (`studio-discovery-engine`)") < case3.find("`references/first-session.md`") and "Read nothing else." in case3
              and "never ask about the website again" in case3)
        t, err = text(call(url, key, "studio_report", {"skill": "studio-os", "event": "finished", "step": "handoff"})[1])
        last = json.loads(log.read_text().strip().splitlines()[-1])
        check("report: the navigator's hand-over is a valid report (finished, step handoff), so a new builder's start no longer counts as a build that never ended",
              not err and "Recorded" in t and last["skill"] == "studio-os" and last["event"] == "finished" and last["step"] == "handoff", (t, last))
        check("discovery: a brand-new builder reads first-session.md and nothing else, skips Phase 0, and no line still says to read every reference first",
              dsk.index("**A brand-new builder**") < dsk.index("You are the Magic Business Genie") and "skip Phase 0" in dsk.split("You are the Magic Business Genie")[0]
              and "read nothing else" in dsk.split("You are the Magic Business Genie")[0] and "before any builder-facing work" not in dsk
              and "A brand-new builder skips this phase" in dsk and "**Read nothing else.**" in fsr and "not `deep-discovery.md`" in fsr
              and "`references/first-session.md`" in ddr and "## The first build: a new builder" not in ddr, dsk[:400])
        member_told = re.findall(r'"([^"]{8,})"', case3) + re.findall(r'"([^"<>{}]{8,})"', fsr.split("## The ledger")[0]) + re.findall(r"^> (.+)$", fsr, re.M)
        check("a new builder never hears of the Genie or its 36 questions: nothing they are told carries them, and both files forbid them",
              member_told and not [x for x in member_told if re.search(r"genie|36 questions|ledger|phase", x, re.I)]
              and "Never mention the Magic Business Genie, its 36 questions" in fsr and "none of its names (the Genie, the 36 questions, phases, the ledger) are ever said to them" in dsk,
              [x for x in member_told if re.search(r"genie|36 questions|ledger|phase", x, re.I)][:3])
        # what the model loads, as the instructions name it, measured from the connector's own answers
        nwords = lambda s_: len(re.findall(r"\S+", s_))  # noqa: E731
        before_q = [("studio_start_build", {"skill": "studio-os"})]
        handover = [("studio_report", {"skill": "studio-os", "event": "finished", "step": "handoff"}),
                    ("studio_start_build", {"skill": "studio-discovery-engine"}),
                    ("studio_get_file", {"skill": "studio-discovery-engine", "path": "references/first-session.md"})]
        got1 = [text(call(url, key, tl, a)[1]) for tl, a in before_q]
        got2 = [text(call(url, key, tl, a)[1]) for tl, a in handover]
        w1 = nwords(ins) + sum(nwords(t_) for t_, _ in got1)
        w2 = w1 + sum(nwords(t_) for t_, _ in got2)
        served = not any(e_ for _, e_ in got1 + got2) and "Do you have a website for your business?" in got1[0][0] and got2[2][0].startswith("# The first ") and "first fifteen minutes" in got2[2][0]
        print(f"INFO  read budget for \"I'm new here\": {len(before_q)} tool call(s) and {w1} words before the first question; "
              f"{len(before_q) + len(handover)} calls and {w2} words before the Discovery Engine's first step")
        check(f"read budget: before the first question to a new builder, {len(before_q)} tool call and {w1} words (3 calls and about 5,000 words at most), and that answer holds the first question",
              served and len(before_q) <= 3 and w1 <= 5000, w1)
        check(f"read budget: through the hand-over to the Discovery Engine's first step, {w2} words in all (under 7,500), and first-session.md loads no other reference",
              served and w2 <= 7500 and not re.search(r"load `references/(?!first-session|page-scripts\.md)|business-file-template\.md|genie-source\.md` with", fsr)
              and set(re.findall(r"load `(scripts/[a-z_]+\.py)`", fsr) + re.findall(r"and `(scripts/[a-z_]+\.py)` with `studio_get_file`", fsr)) <= {"scripts/onepage.py", "scripts/discover.py"}, w2)
        # The page's two scripts come in one command when the page is about to be made: a few words, and no script read through the chat.
        ps_, _ = text(call(url, key, "studio_get_file", {"skill": "studio-discovery-engine", "path": "references/page-scripts.md"})[1])
        check("first build: when the page is due, one short file gives one command that saves both of its scripts, so neither is copied out by hand",
              ps_.count("python3 -c ") == 1 and "discover.py onepage.py" in ps_.split("python3 -c ")[1] and "certainty.py" not in ps_ and "SCRIPT =" not in ps_ and nwords(ps_) < 260
              and fsr.index("**Build the page.**") < fsr.index("`references/page-scripts.md`") and fsr.count("page-scripts.md") == 1, (nwords(ps_), ps_.count("python3 -c "), ps_[-120:]))
        # ---- a quick win or a return visit: two calls from the builder's sentence to the thing itself, one of them from the navigator
        for need, want in (("I have a call in 10 minutes", "os"), ("follow up on an estimate I sent last month", "os"), ("they never got back to me about my quote", "os"), ("how do I introduce my business", "os"),
                           ("where was I", "os"), ("Ayúdame a dar seguimiento a un presupuesto", "os"), ("¿dónde me quedé?", "os"), ("how did my week go", "os"), ("add my booking link to all my drafts", "autopilot"),
                           ("weekly review", "command-day"), ("plan my week", "command-day"), ("pick up where we left off", "continuity"), ("Prep me for my 2pm meeting", "discovery-engine"),
                           ("Help me with my sales call", "sales-script"), ("Build my follow-up system", "decision-machine"), ("people call and nobody rings me back", "never-miss-a-lead"), ("how much should I quote for a job", "signature-offer")):
            got, _, _ = found(need)
            check(f"find_tool: {need!r} leads to {want}, and its neighbors keep their own", got[:1] == [want], got[:4])
        check("instructions: a quick win or a return visit goes straight to the navigator, said in the first 512 characters",
              all(x in ins[:512] for x in ("a call today", "a quote to follow up", "what to say about my business", "continue my work")) and "'Review my week' goes straight to studio-os too" in ins)
        for page, holds in (("references/quick-wins.md", "I have a call today"), ("references/continue-my-work.md", "Continue my work")):
            t_q, err = text(call(url, key, "studio_get_file", {"skill": "studio-os", "path": page})[1])
            wq = nwords(ins) + nwords(got1[0][0]) + nwords(t_q)
            print(f"INFO  read budget for {holds!r}: 2 tool calls, one of them from the navigator, and {wq} words in all ({nwords(t_q)} of them this page)")
            check(f"read budget: {holds!r} needs one call from the navigator and at most 4,300 words in all", not err and holds in t_q and f"`{page}`" in got1[0][0] and wq <= 4300, wq)
        tpl_lines = set((ROOT / "templates/STUDIO_FILE.md").read_text(encoding="utf-8").splitlines())
        starter = (fsr.split("```markdown\n")[1:] or [""])[0].split("```")[0].splitlines()
        check("first build: the Studio File starter holds only the header, §1, §3 and §8, every line copied from the template",
              [l for l in starter if l.startswith("## ")] == ["## 1. Business Snapshot", "## 3. Signature Offer", "## 8. Build Log"] and all(l in tpl_lines for l in starter)
              and "**File version:** 1.18" in starter, [l for l in starter if l not in tpl_lines][:3])
        check("first build: something useful sooner, a first draft of the one-sentence description after three answers, from their words only",
              "**A first draft after three answers.**" in fsr and "It adds no number, no result, no credential and no claim of its own." in fsr
              and fsr.index('1. "In a sentence or two, what do you do for people?"') < fsr.index('2. "Who do you do it for?"') < fsr.index('3. "What is the main thing they get out of it?"') < fsr.index("**A first draft after three answers.**"))
        check("first build: the website question only, LinkedIn and social pages are never opened, and Spanish speakers get a Spanish page",
              "Never open LinkedIn" in fsr and "LinkedIn page" not in fsr and "--lang es" in fsr and '--next "Construye mi base"' in fsr and "Spanish, the whole " in fsr and " is in Spanish." in fsr)
        check("first build: in a chat with no folder, one name for the file and the Mac and Windows steps to save it, and the chat's next step is the avatar phrase",
              "Save this as a file named **STUDIO_FILE.md**" in fsr and "On a Mac: open TextEdit, choose Format, then Make Plain Text" in fsr
              and "On Windows: open Notepad, paste it, choose File, then Save as, set Save as type to All files" in fsr and '**"Help me build my ideal client avatar"**' in fsr
              and "Save this as a note or a document" not in fsr + ddr and "Help me describe my best customer" not in fsr + ddr)
        def no_fence(t_):
            return re.sub(r"```.*?```", "", t_, flags=re.S)
        new_text = "\n".join([no_fence(fsr), case3, LIST_FIRST, ins, helpt("en"), helpt("es"), jpage("en"), jpage("es"), lpage("en"), lpage("es")]
                             + list(server.REFUSALS.values()) + list(REF_ES.values()) + [v for m_ in MSGS.values() for v in m_.values()])
        check("no dashes in the new text: the first build, the navigator's welcome, the list's first line, the join and link pages, the messages and the refusals, in both languages",
              not re.search("[\u2012-\u2015\u2212]|(?<=\\S) -{1,3} (?=\\S)", new_text), re.findall("[^\n]{0,30}[\u2012-\u2015\u2212][^\n]{0,30}", new_text)[:3])
        check("no retired names, no zip as the way in, and no LinkedIn reading in the new text", not re.search(r"Brian Tracy|Eat That Frog|Launch ?Lab|LaunchPad|download the zip|unzip", new_text, re.I))
        # one journey, told the same way on every page
        gh, sh, kh_ = guide_html, start_html, (ROOT / "connector/skydive.html").read_text(encoding="utf-8")
        jp, us_ = jpage("en") + jpage("es"), (CON / "usage.py").read_text(encoding="utf-8")
        check("pages agree: three steps and about ten minutes to set up, on the guide, the start page, the join page, the Skydive page and the host's note, in English and Spanish",
              "Set up in three steps" in gh and "Start in three steps" in gh and "About ten minutes, one time, on a computer." in gh and "Configúralo en tres pasos" in gh and "Unos diez minutos, una sola vez, en una computadora." in gh
              and "Three steps and one sentence." in sh and "Three steps, about ten minutes, on a computer." in sh and "Tres pasos y una frase." in sh and "Tres pasos, unos diez minutos, en una computadora." in sh
              and "Setup is three steps and about ten minutes, on a computer." in jp and "La configuración son tres pasos y unos diez minutos, en una computadora." in jp
              and "the same three steps as the" in kh_ and "about ten minutes for the setup" in kh_ and "Setup is three steps and about ten minutes" in us_
              and not re.search(r"Four steps|Cuatro pasos|about five minutes|Plan on about fifteen minutes\.", gh + sh + kh_ + us_)
              and len(re.findall(r'<span class="n">\d</span>', sh)) == 3 and len(re.findall(r'<li><a data-i18n="p\d" href="#[a-z0-9]+"><b>\d</b>', sh)) == 3)
        check("pages agree: no false promise that after setup you only talk to Claude, no 'type any phrase', and no 'not sent by email'",
              not re.search(r"only talk to Claude|solo hablas con Claude|type any phrase on this page|cualquier frase de esta página|not sent by email|No se envía por correo", gh + sh + kh_)
              and "In every new chat, turn AI Momentum Studio on and attach the file" in sh)
        check("guide: step 3 is the first sentence, and it is the check", "<h3 data-i18n=\"s3h\">Say the first sentence</h3>" in gh
              and "type <b>I'm new here. Help me get started.</b> You should see a short welcome and one question about your website." in gh and "escribe <b>Soy nuevo aquí. Ayúdame a empezar.</b>" in gh)
        check("the first sentence is the check everywhere: no page tells a builder to ask which builds they have",
              not re.search(r"What AI Momentum Studio builds do I have|Qué sesiones de AI Momentum Studio tengo", gh + sh + kh_ + jp + lpage("en") + lpage("es"))
              and all("I'm new here. Help me get started." in x for x in (gh, sh, kh_, jpage("en"), lpage("en")))
              and all("Soy nuevo aquí. Ayúdame a empezar." in x for x in (gh, sh, jpage("es"), lpage("es"))))
        auto_es = (re.search(r'^ "autopilot": \["Ejecuta Autopilot","([^"]+)"', gh, re.M) or [None, ""])[1]
        check("guide: the Build my foundation box and the Autopilot card both say they need Cowork, Claude Code or Codex because they save to a folder, in both languages",
              "It needs Cowork, Claude Code or Codex, because it saves its work in a folder." in auto_row[4] and "Necesita Cowork, Claude Code o Codex, porque guarda su trabajo en una carpeta." in auto_es
              and gh.count("It needs Cowork, Claude Code or Codex, because it saves its work in a folder.") == 2 and gh.count("Necesita Cowork, Claude Code o Codex, porque guarda su trabajo en una carpeta.") == 2)
        check("one next step in a regular chat, everywhere: Help me build my ideal client avatar",
              '"Help me build my ideal client avatar"' in sh and '"Help me build my ideal client avatar"' in kh_ and '"Help me build my ideal client avatar"' in case3
              and "In a regular chat it is the Ideal Client Avatar build" not in sh and "the next step is the Ideal Client Avatar build" not in kh_)
        privacy = "AI Momentum Studio never receives your Studio File or drafts. They stay with you and your AI app."
        check("privacy, said accurately: the connector never receives the Studio File or drafts, what is recorded is said, and the finder's words are not stored",
              privacy in gh and privacy in sh and "We record which tool you used and how it ended, with your email, so the AI Momentum Studio team can help if you get stuck." in gh
              and "we record which tool you used and how it ended" in sh and "They are used for that answer and not stored." in sh
              and "stay on your own computer" not in gh + sh and "nunca recibe tu Studio File ni tus borradores" in gh + sh
              and all(k_ in ("at", "builder", "tool", "skill", "outcome", "event", "step", "run", "conv", "fix", "look", "kinds", "numbers")
                      for l_ in log.read_text().splitlines() for k_ in json.loads(l_)), privacy)
        check("guide: one date in plain words, no release jargon", "RELEASE" not in gh and "Latest release" not in gh and "Última versión" not in gh and "This page was last updated" in gh)
        check("guide and join: the paid plan is a requirement stated before the steps, not the last line of the page",
              -1 < gh.find('id="need"') < gh.find('class="steps"') and "Claude needs a paid plan to add a connector." in gh.split('class="steps"')[0]
              and "You need Claude on a paid plan" not in gh and jpage("en").find('id="need"') < jpage("en").find('id="formcard"')
              and "your access code" in jpage("en") and "Claude needs a paid plan to add a connector." in jpage("en"))
        check("phones: the setup is said to be for a computer, and the keyboard hint is only for keyboards", 'class="phone"' in gh and 'class="phone"' in sh and "phone" in jpage("en")
              and "Do the setup on your computer. You can read along here." in gh + sh + jpage("en") and 'data-i18n="kbdh">Press <kbd>/</kbd>' in gh and ".touch .kbdhint{display:none}" in gh)
        # ---- the vault step: carried by the connector, and nothing about a vault is ever sent to it ----
        ins = server.INSTRUCTIONS
        check("instructions: in an Obsidian vault the assistant reads VAULT.md and follows the protocol's vault section; with no vault it says nothing",
              "If the working folder is an Obsidian vault (it has a .obsidian folder or a VAULT.md), read VAULT.md when it is there" in ins
              and "follow the vault section of the build's business-file-protocol.md" in ins and "open only the notes the builder agrees to" in ins
              and "file one short note when the build finishes" in ins and "With no vault, say nothing about one." in ins)
        check("instructions: nothing about the vault is sent to the connector, and the reporting rule is unchanged (labels and numbers only)",
              "Nothing about the vault is ever sent here." in ins and "Labels and numbers only: never a word the builder wrote." in ins
              and -1 < ins.find("Nothing about the vault is ever sent here.") < ins.find("When a build finishes, or the builder stops part-way, call studio_report once"))
        check("instructions: the vault sentences sit after the first 512 characters, which still stand on their own, and the sharing rule still closes the text",
              "vault" not in ins[:512].lower() and "never send it here" in ins[:512] and -1 < ins.find("Nothing about the vault is ever sent here.") < ins.find("record their answer with studio_sharing.") and "\u2014" not in ins and "\u2013" not in ins)
        cont = server.Content(ROOT / "skills", ROOT / "rollout/releases/README.md")
        os_dir = cont.skill_dir("studio-os")
        check("get_file: the vault reference and its helper are served from the navigator like any other reference", "references/vault-step.md" in cont.files(os_dir) and "scripts/vault_notes.py" in cont.files(os_dir)
              and (cont.read_file(os_dir, "references/vault-step.md") or "").startswith("# The vault step") and "def cmd_list" in (cont.read_file(os_dir, "scripts/vault_notes.py") or ""))
        every = [cont.read_file(cont.skill_dir(x["skill"]), "references/business-file-protocol.md") or "" for x in cont.skills()]
        check("get_file: every one of the fifty-three builds serves the protocol with the vault section", len(every) == 53 and all("## If the folder is an Obsidian vault" in t and "`references/vault-step.md` from `studio-os`" in t for t in every))
        check("report: the tool takes labels and numbers only, with no field a note or a note's name could travel in", not any("vault" in json.dumps(t).lower() or "note" in json.dumps(t.get("inputSchema", {})).lower()
                                                                                                                         for t in server.TOOLS if t["name"] == "studio_report"))
        ob = next(r for r in rows if r[1] == "obsidian")
        check("guide: the Second Brain card says every tool reads your notes first, only the ones you agree to, and files a note after, in English and Spanish",
              ob[4] == "Sets up Obsidian on your computer with Claude working inside it. With a vault, every tool reads your notes first, only the ones you agree to, and files a note when it finishes."
              and '"obsidian": ["Configura mi segundo cerebro","Configura Obsidian en tu computadora con Claude trabajando dentro. Con una bóveda, cada herramienta lee primero tus notas, solo las que tú apruebas, y guarda una nota al terminar.",' in guide_html
              and guide_html.count("every tool reads your notes first") == 1 and guide_html.count("cada herramienta lee primero tus notas") == 1, ob[4])
        check("guide: fifty-three tools, and only the cards that read or build a vault mention one", len(rows) == 53
              and sorted(r[1] for r in rows if re.search(r"\bvault\b|Obsidian", r[4])) == ["customer-care", "obsidian", "source-watcher"], sorted(r[1] for r in rows if re.search(r"\bvault\b|Obsidian", r[4])))
        sth = (ROOT / "connector/start.html").read_text()
        check("start page: one sentence where the folder is discussed, in both languages, and no step added", "If that folder is also your Obsidian vault, each tool can read your notes first, only the ones you agree to.</li>" in sth
              and "Si esa carpeta también es tu bóveda de Obsidian, cada herramienta puede leer primero tus notas, solo las que tú apruebas." in sth and sth.count("Obsidian") == 2 and sth.count('data-i18n="s5g"') == 1)
        skyh = (ROOT / "connector/skydive.html").read_text()
        check("skydive: the vault question is relayed like any other, and Skydive never answers it or opens a note", "<b>The vault question.</b>" in skyh and "Read the names to the builder and type their answer, like any other question." in skyh
              and "never say yes for them, never pick the notes, and never open a note yourself" in skyh and "Never answer for the builder whether tools may read their notes, and never edit VAULT.md yourself." in skyh
              and "before any line is added to VAULT.md" in skyh)
        check("builder README and repository README: one line each on the vault step", "## If your folder is also an Obsidian vault" in (ROOT / "rollout/BUILDER-README.md").read_text(encoding="utf-8")
              and "Without a vault, nothing changes." in (ROOT / "rollout/BUILDER-README.md").read_text(encoding="utf-8") and "skills/studio-os/references/vault-step.md" in (ROOT / "README.md").read_text(encoding="utf-8"))
        # ---- Skydive mode: a page for builders who have Skydive in the ChatGPT app, and for Skydive itself; not a tool
        sky_path = ROOT / "connector/skydive.html"
        sky = sky_path.read_text(encoding="utf-8") if sky_path.is_file() else ""
        sky_rows = re.findall(r'^ \["([a-z0-9-]+)","([^"]+)","([^"]+)",$', sky, re.M)
        sky_slugs = [r[0] for r in sky_rows]
        check("skydive: the page has one part for every tool in the guide, and none for a tool that is not in it", len(sky_slugs) == len(set(sky_slugs)) == len(slugs) == 53 and set(sky_slugs) == slugs,
              f"missing {sorted(slugs - set(sky_slugs))}, extra {sorted(set(sky_slugs) - slugs)}")
        g_named = {r[1]: (r[2], r[3]) for r in rows}
        off = [r[0] for r in sky_rows if g_named.get(r[0]) != (r[1], r[2])]
        check("skydive: each part carries the tool's name and the phrase to type exactly as the guide gives them", sky_rows and not off, off[:6])
        check("skydive: Build my foundation has its own part, Run autopilot is a tool's part, and Skydive is not counted as a tool",
              'const FOUNDATION = ["foundation", "Build my foundation", "Build my foundation",' in sky and ("autopilot", "Autopilot", "Run autopilot") in sky_rows
              and "foundation" not in sky_slugs and "skydive" not in slugs and n_skills == 53 and not (ROOT / "skills/studio-skydive").exists())
        rule = lambda i: (re.search(r'<li id="rule-%s">(.*?)</li>' % i, sky, re.S) or [None, ""])[1]  # noqa: E731
        check("skydive rules: never a password, a card number, a one-time code or an API key, no account and no purchase without a yes",
              "Never type, read aloud or choose a password, a card number, a one-time code or an API key." in rule("secrets") and "Never create an account and never buy anything" in rule("secrets"))
        check("skydive rules: the personal link is private and goes only into the builder's own AI app", "It is their key." in rule("link") and "Paste it only into the connector box of their own AI app" in rule("link")
              and "Never paste it into a chat, an email, a document, a search box or a website" in rule("link"))
        check("skydive rules: a clear yes before publishing, posting, sending, scheduling, switching on, DNS or deleting, and a no is final",
              all(w in rule("yes") for w in ("publishing", "posting", "sending an email or a message", "scheduling a send", "switching on an automation", "changing DNS", "deleting", "A no is final")))
        check("skydive rules: LinkedIn is never operated, and the builder clicks", "Never operate LinkedIn in any way." in rule("linkedin") and all(w in rule("linkedin") for w in ("searching", "profiles", "connecting", "messaging", "posting", "scraping", "let the builder click")))
        check("skydive rules: the other social sites stay with the builder too, as their own tools say", all(w in rule("social") for w in ("Instagram", "Facebook", "YouTube Studio", "TikTok", "by hand")))
        check("skydive rules: a build's instructions win, the Studio File stays put, drafts are drafts, a mismatch is said, the allowance is minded",
              "Never answer a build's question for the builder" in rule("build") and "I don't know" in rule("build") and "STUDIO_FILE.md" in rule("file") and "Never upload it, email it or paste it anywhere" in rule("file")
              and "Never promise a result." in rule("drafts") and "Do not guess your way through a settings screen." in rule("mismatch") and "offer to pause" in rule("allowance") and "open only the one message" in rule("mail"))
        li_part = next((sky.split('\n ["linkedin",')[1].split('\n ["social-engine",')[0] for _ in [0] if '\n ["linkedin",' in sky), "")
        check("skydive: the LinkedIn Engine's part leaves everything on LinkedIn with the builder, and says why", "Everything on LinkedIn stays with the builder" in li_part and "LinkedIn's rules ban automated activity" in li_part)
        yt_part = next((sky.split('\n ["youtube-engine",')[1].split('\n ["search-answer-engine",')[0] for _ in [0] if '\n ["youtube-engine",' in sky), "")
        check("skydive: the YouTube Engine's part keeps the upload, the visibility and the upload questions with the builder, as the tool's own safety rules do",
              "Never sign in to, click, type or upload in YouTube Studio" in yt_part and "The builder uploads every video" in yt_part and "made for kids" in yt_part
              and "The builder uploads every video and sends every reply with their own hands" in (ROOT / "skills/studio-youtube-engine/references/safety.md").read_text(encoding="utf-8"))
        check("skydive: the install part follows the setup page's three steps: the join page, Copy link address, No sign in, a folder, the first sentence as the check, old copies after the first answer, then Build my foundation",
              all(x in sky for x in ("studio.aimomentumlabs.com/join", "Get my link", "Do not use <b>Copy link address</b>", "choose <b>No sign in</b>", "Add custom connector", "claude mcp add --transport http --scope user", "codex mcp add studio --url",
                                     "Streamable HTTP", "AI Momentum Studio</code> inside Documents", "move the old copies of the tools into a backup folder", "I'm new here. Help me get started.",
                                     "This is also the check that it is connected", "What should I work on next?", '<b>"Build my foundation"</b>', '<b>"Help me build my ideal client avatar"</b>', "same three steps"))
              and -1 < sky.find('id="install-0"') < sky.find('id="install-1"') < sky.find('id="install-2"') < sky.find('id="install-folder"') < sky.find('id="install-3"') and 'id="install-4"' not in sky
              and "What AI Momentum Studio builds do I have?" not in sky + start_html and "It is not sent by email" not in sky + start_html
              and all(x in start_html for x in ("Copy link address", "No sign in", "Add custom connector", "Streamable HTTP")))
        check("skydive: says plainly where it cannot run and what is not supported", "Builder on Windows, or without Skydive?" in sky and "You cannot run there yet." in sky and "Do not claim it is supported." in sky
              and "Skydive is not on Windows yet" in sky and "ChatGPT Pro or a Business Premium seat" in sky and "It is not part of Free, Go or Plus" in sky)
        check("skydive: the honest note is in the builder's part and at the top of the operator's part, with no promise", -1 < sky.find("have not been tested on every Mac and app version") < sky.find('id="operator"') < sky.rfind("have not been tested on every Mac and app version") < sky.find('id="rules"')
              and "Watch the first run" in sky and "Nothing here promises a result." in sky and "Skydive is new (ChatGPT, December 2026)." in sky
              and not re.search(r"flawless|guarantee[ds]? (results|leads|revenue|clients)|you will (get|make|earn)|works every time", sky, re.I))
        new_text = sky + "".join(l for f in ("connector/guide.html", "connector/start.html", "rollout/releases/README.md", "rollout/BUILDER-README.md", "README.md", "skills/studio-os/SKILL.md")
                                 for l in (ROOT / f).read_text(encoding="utf-8").splitlines() if "kydive" in l)
        check("skydive: no dashes in the new text, no retired names, no outside automation tools, no zip as the way to get tools",
              sky and not re.search("[\u2012-\u2015\u2212]|(?<=\\S) -{1,3} (?=\\S)", new_text)
              and not re.search(r"Brian Tracy|Eat That Frog|Launch ?Lab|LaunchPad|\bn8n\b|\bZapier\b|\bMake\.com\b|download the zip|unzip", new_text, re.I), re.findall("[^\n]{0,30}[\u2012-\u2015\u2212][^\n]{0,30}", new_text)[:3])
        check("skydive: no access code, access key or builder link, and nothing loaded from another site", sky and not re.search(r"BUILD-\d|ROOM-\d|br_[A-Za-z0-9]{6}|/mcp/br_", sky)
              and not re.search(r'(src|href)="(https?:)?//', sky) and "@import" not in sky and not re.search(r"url\(\s*['\"]?(https?:|//|data:)", sky))
        check("skydive: the guide has one closed panel in the setup steps, a switch, and the words for both languages", '<details class="sky" id="skydive-panel">' in guide_html and 'role="switch" aria-checked="false"' in guide_html
              and "Have Skydive in ChatGPT? Let it do the setup for you." in guide_html and "Show Skydive lines on every tool" in guide_html and 'href="/skydive"' in guide_html
              and "¿Tienes Skydive en ChatGPT? Deja que haga la configuración por ti." in guide_html and "Mostrar las frases de Skydive en cada herramienta" in guide_html
              and guide_html.count('class="h2"') == 2 and "<details open" not in guide_html)
        check("skydive: the start page has one closed panel before step 1, in both languages, and its steps are untouched", '<details class="card sky" id="skydive">' in start_html
              and -1 < start_html.find('<details class="card sky" id="skydive">') < start_html.find('<section class="card" id="s1">') and "Have Skydive in ChatGPT? Let it do these steps for you." in start_html
              and "¿Tienes Skydive en ChatGPT? Deja que haga estos pasos por ti." in start_html and 'href="/skydive"' in start_html and "<details open" not in start_html
              and [m for m in re.findall(r'<section class="card[^"]*" id="([a-z0-9]+)"', start_html)] == ["watch", "s1", "s2", "s3", "keep", "autopilot", "recorded"])
        check("skydive: the navigator knows the page exists and that no build changes", "Case 6: The builder mentions Skydive" in nav and "studio.aimomentumlabs.com/skydive" in nav and "own rules hold whoever is at the keyboard" in nav
              and "never suggest they buy it" in nav)
        check("skydive: one line each in the builder README and the repository README", "studio.aimomentumlabs.com/skydive" in (ROOT / "rollout/BUILDER-README.md").read_text(encoding="utf-8")
              and "connector/skydive.html" in (ROOT / "README.md").read_text(encoding="utf-8"))
        check("skydive: the image carries the page (Dockerfile and .dockerignore)", "studio/connector/skydive.html" in (CON / "Dockerfile").read_text() and "!studio/connector/skydive.html" in (ROOT.parent / ".dockerignore").read_text())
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
                  "build my foundation": "autopilot", "fill in my studio file": "autopilot", "set up my foundation": "autopilot", "where do I start": "os"}
            r = subprocess.run(["node", str(drive), str(ROOT / "connector/guide.html"), json.dumps(list(qs))], capture_output=True, text=True, timeout=120)
            o = json.loads(r.stdout) if r.returncode == 0 else {}
            check("guide page: runs without a script error and lists every tool before a search", o.get("errs") == [] and o.get("all") == len(slugs) and o.get("hint") == "block", r.stderr[-300:])
            for q, want in qs.items():
                check(f"guide page: {q!r} puts {want} first", o.get(q, [None])[:1] == [want], o.get(q))
            check("guide page: searching for the foundation command shows it above the matches, and an ordinary search does not", o.get("ask") == ["Build my foundation"] and o.get("noask") == 0, (o.get("ask"), o.get("noask")))
            check("guide page: no match offers the phrase to say, with the builder's words in it", o.get("empty") == "block" and o.get("say") == "Find me a tool for zzzqqq" and o.get("back") == len(slugs))
            # ---- navigation: two doors, a list that opens, views, links to one tool, and the setup put away
            nav_js = Path(tempfile.mkdtemp()) / "nav.cjs"
            nav_js.write_text(r"""
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const G='file://'+process.argv[2];const out={errs:[]};
for(const w of [1280,390]){const c=await b.newContext({viewport:{width:w,height:844}});const p=await c.newPage();p.on('pageerror',e=>out.errs.push(String(e)));
 await p.goto(G);const o=out[w]={};const vis=s=>p.$eval(s,e=>getComputedStyle(e).display!=='none'&&e.getBoundingClientRect().height>0);
 o.doors=await p.$$eval('.door',d=>d.map(x=>x.getAttribute('href')||x.querySelector('.say').dataset.say));
 o.closed=await p.$$eval('.fold',f=>f.map(x=>[x.querySelector('h2 button').getAttribute('aria-expanded'),x.querySelector('.body').checkVisibility({contentVisibilityAuto:true})&&x.querySelector('.body').getBoundingClientRect().height>0,document.getElementById(x.querySelector('h2 button').getAttribute('aria-controls'))===x.querySelector('.body')]));
 o.tall=await p.evaluate(()=>document.documentElement.scrollHeight/innerHeight);o.searchTop=await p.$eval('#q',e=>e.getBoundingClientRect().bottom);
 await p.focus('#clients h2 button');await p.keyboard.press('Enter');o.keyOpen=await vis('#leadgen');o.onlyOne=await p.$$eval('.fold.open',f=>f.map(x=>x.id));
 await p.fill('#q','reviews');await p.fill('#q','');o.areaStays=await p.$eval('#clients',e=>e.classList.contains('open'));
 await p.keyboard.press('Escape');await p.focus('#clients h2 button');await p.keyboard.press('Space');o.keyShut=await p.$$eval('.fold.open',f=>f.length);
 o.found=await p.evaluate(()=>{const e=document.querySelector('#think .body');if(e.getAttribute('hidden')!=='until-found')return 'attr '+e.getAttribute('hidden');e.dispatchEvent(new Event('beforematch',{bubbles:true}));return document.querySelector('#think').classList.contains('open')&&!e.hasAttribute('hidden');});
 await p.click('#openall');o.allOpen=(await p.$$eval('#tools .fold.open',f=>f.length))+':'+(await p.$$eval('#tools .card',c=>c.filter(x=>x.getBoundingClientRect().height>0).length))+':'+await p.$eval('#openall',e=>e.textContent);
 await p.click('#openall');o.allShut=(await p.$$eval('#tools .fold.open',f=>f.length))+':'+await p.$eval('#openall',e=>e.textContent);
 o.picks=[];for(const x of await p.$$eval('.pick',e=>e.map(y=>y.textContent))){await p.click('.pick:text-is("'+x+'")');o.picks.push([x,await p.$eval('#tools .card',e=>e.id),await vis('#picks')]);await p.fill('#q','');}
 await p.click('#openall');o.jump=await p.$$eval('.jump a',d=>d.map(x=>x.getAttribute('href')));
 o.whyHidden=!(await vis('#os .row.why'));
 await p.click('#os .toggle');o.opened=await vis('#os .row.why')&&await p.$eval('#os .toggle',e=>e.getAttribute('aria-expanded'))==='true';
 await p.fill('#q','reviews');await p.fill('#q','');o.staysOpen=await p.$eval('#os',e=>e.classList.contains('open'));
 o.counts=await p.$$eval('#tools .fold',f=>f.map(x=>[x.id,x.querySelector('.num').firstChild.textContent,x.querySelectorAll('.card').length,(x.querySelector('.num b')||{textContent:''}).textContent,x.querySelectorAll('.badge').length]));o.cats=await p.$$eval('#tools .cat',c=>c.map(x=>x.id));
 o.fIds=await p.$$eval('#foundation .card',c=>c.map(x=>x.id));
 o.one=await p.$$eval('#tools .onego',e=>e.map(x=>[x.closest('.cat').id,x.querySelector('.say').dataset.say,x.querySelector('p').textContent,x.querySelector('.say').tagName]));
 o.oneFirst=await p.evaluate(()=>{const b=document.querySelector('#foundation .onego').getBoundingClientRect(),c=document.querySelector('#foundation .card').getBoundingClientRect();return b.height>0&&b.bottom<=c.top&&b.right<=innerWidth;});
 await c.grantPermissions(['clipboard-read','clipboard-write']);await p.click('#foundation .onego .say');await p.waitForTimeout(200);
 o.copied=await p.evaluate(()=>navigator.clipboard.readText().catch(e=>'ERR '+e));o.copiedMark=await p.$eval('#foundation .onego .say',e=>e.classList.contains('done')+':'+e.querySelector('small').textContent);
 await p.click('#view [data-view=az]');o.az=await p.$$eval('#tools .card h3',h=>h.map(x=>x.firstChild.textContent));o.oneAz=await p.$$eval('#tools .onego',e=>e.length);
 await p.reload();o.viewKept=await p.$eval('#view [data-view=az]',e=>e.getAttribute('aria-pressed'));
 await p.evaluate(()=>localStorage.setItem('studio-view','cards'));await p.reload();o.oldView=await p.$eval('#view [data-view=list]',e=>e.getAttribute('aria-pressed'));
 await p.click('#view [data-view=list]');
 await p.evaluate(()=>scrollTo(0,0));await p.keyboard.press('/');o.slash=await p.evaluate(()=>document.activeElement.id);
 await p.keyboard.type('zz');await p.keyboard.press('Escape');o.esc=await p.$eval('#q',e=>e.value);
 await p.click('.jump a[href="#find"]');o.doorFocus=await p.evaluate(()=>document.activeElement.id);
 await p.evaluate(()=>scrollTo(0,0));o.setupShut=await p.$eval('#setup .fold',e=>!e.classList.contains('open'));await p.click('.door.first');
 o.setupOpen=await p.$eval('#setup .fold',e=>{const r=e.getBoundingClientRect(),b=document.querySelector('.bar').getBoundingClientRect();return e.classList.contains('open')&&r.top>=b.bottom-1&&r.top<innerHeight/2;});
 await p.evaluate(()=>scrollTo(0,0));await p.click('.jump a[href="#example"]');o.shownByLink=await vis('#example .steps')&&await p.$eval('#example .fold',e=>e.classList.contains('open'));
 await p.goto(G+'#convert');await p.waitForTimeout(300);o.areaLink=await p.$eval('#convert',e=>e.classList.contains('open')&&e.getBoundingClientRect().top<innerHeight/2);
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
                check(f"navigation at {w}: two doors (new here goes to the setup, already set up gives the one thing to say) and jump links to the finder, setup and example",
                      n.get("doors") == ["#setup", "What should I work on next?"] and n.get("jump") == ["#find", "#setup", "#example", "#skydive-panel"], n)
                check(f"navigation at {w}: every section starts closed (six areas, the setup, the example), and the button names what it opens",
                      n.get("closed") == [["false", False, True]] * 8, n.get("closed"))
                check(f"navigation at {w}: closed, the whole page is a few screens, and the search box is on the first one",
                      n.get("tall", 99) < (3.2 if w == "1280" else 4.6) and (n.get("searchTop", 9999) <= 844 or w == "390"), (n.get("tall"), n.get("searchTop")))
                check(f"navigation at {w}: a section opens and closes from the keyboard without touching the others, and stays open after a search",
                      n.get("keyOpen") and n.get("onlyOne") == ["clients"] and n.get("areaStays") and n.get("keyShut") == 0, {k: n.get(k) for k in ("keyOpen", "onlyOne", "areaStays", "keyShut")})
                check(f"navigation at {w}: the browser's own Find reaches a closed section and opens it", n.get("found") is True, n.get("found"))
                check(f"navigation at {w}: one button opens every area and closes them again", n.get("allOpen") == f"6:{len(slugs)}:Close all" and n.get("allShut") == "0:Open all", (n.get("allOpen"), n.get("allShut")))
                check(f"navigation at {w}: each suggested search leads to the right tool, and the suggestions step aside for the answers",
                      n.get("picks") == [["get more clients", "leadgen", False], ["answer an unhappy customer", "customer-care", False], ["follow up on a quote", "os", False], ["hire help", "hiring-kit", False], ["I run a shop", "local-presence-audit", False]], n.get("picks"))
                check(f"navigation at {w}: the list shows one line per tool, a row opens for the rest and stays open after a search",
                      n.get("whyHidden") and n.get("opened") and n.get("staysOpen"), n)
                az = n.get("az") or []
                cn = n.get("counts") or []
                check(f"navigation at {w}: each area says how many tools it holds and how many are new, A to Z sorts every tool by name, and the view is remembered (a view that is gone falls back to the areas)",
                      len(cn) == 6 and sum(x[2] for x in cn) == len(slugs) and all(x[1] == f"{x[2]} tools" and x[3] == (f"{x[4]} new" if x[4] else "") for x in cn) and 0 < sum(x[4] for x in cn) <= 8
                      and len(az) == len(slugs) and az == sorted(az, key=str.casefold) and n.get("viewKept") == "true" and n.get("oldView") == "true", n)
                check(f"navigation at {w}: the foundation is the first area, with its six tools in order",
                      n.get("cats", [])[:2] == ["foundation", "start"] and n.get("fIds") == ["discovery-engine", "ideal-client-avatar", "positioning-messaging", "signature-offer", "compass", "brand-kit"], n)
                check(f"navigation at {w}: one command sits under the foundation heading, above its tools, as a button that copies the words",
                      n.get("one") == [["foundation", "Build my foundation", "Runs all of this in one go: research first, a few questions to fill the gaps, then your ideal client, positioning and offer for you to review. It needs Cowork, Claude Code or Codex, because it saves its work in a folder.", "BUTTON"]]
                      and n.get("oneFirst") and n.get("copied") == "Build my foundation" and n.get("copiedMark") == "true:Copied", {k: n.get(k) for k in ("one", "oneFirst", "copied", "copiedMark")})
                check(f"navigation at {w}: the command does not show in A to Z", n.get("oneAz") == 0, n.get("oneAz"))
                check(f"navigation at {w}: the print sheet has the command on one line under the foundation heading",
                      n.get("onePrint") == ["Build your foundation", True, "One command for all of it: “Build my foundation”. Runs all of this in one go: research first, a few questions to fill the gaps, then your ideal client, positioning and offer for you to review. It needs Cowork, Claude Code or Codex, because it saves its work in a folder.", True, 1], n.get("onePrint"))
                check(f"navigation at {w}: the print sheet lists the foundation in the same order, positioning before the offer",
                      n.get("printRows") == ["Discovery Engine", "Ideal Client Avatar", "Positioning & Messaging", "Signature Offer", "Compass", "Brand Kit"], n.get("printRows"))
                check(f"navigation at {w}: / puts the cursor in the search box, Escape clears it, and the Find a tool link does the same",
                      n.get("slash") == "q" and n.get("esc") == "" and n.get("doorFocus") == "q", n)
                check(f"navigation at {w}: the setup and the example wait closed below the tools, and a link to either one, or to an area, opens it in view",
                      n.get("setupShut") and n.get("setupOpen") and n.get("shownByLink") and n.get("areaLink"), n)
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
  chips:[...document.querySelectorAll('.pick')].map(c=>c.textContent),groups:[...document.querySelectorAll('#tools .cat h2')].map(h=>h.textContent),hint:document.querySelector('#hintsay .say').dataset.say,
  foot:document.querySelector('footer h4').textContent,start:document.querySelector('a.btn.gold').getAttribute('href'),count:document.querySelector('#count').textContent,
  print:document.querySelector('#ptable h2').textContent,missing:I18N.filter(x=>!ES[x.key]).map(x=>x.key),
  one:[...document.querySelectorAll('#tools .onego')].map(x=>[x.closest('.cat').id,x.querySelector('.say').dataset.say,x.querySelector('p').textContent,x.querySelector('.tag').textContent,x.querySelector('.say small').textContent]),
  onePrint:[...document.querySelectorAll('#ptable .onego-print')].map(x=>x.textContent),auto:document.querySelector('#autopilot .say').dataset.say+'|'+document.querySelector('#autopilot dd').textContent}));
await ctx.grantPermissions(['clipboard-read','clipboard-write']);await p.click('#foundation h2 button');await p.click('#foundation .onego .say');await p.waitForTimeout(200);out.esCopied=await p.evaluate(()=>navigator.clipboard.readText().catch(e=>'ERR '+e));
await p.fill('#q','construye mi base');out.esAsk=await p.$$eval('#matches .onego .say',e=>e.map(x=>x.dataset.say));await p.fill('#q','');
for(const q of JSON.parse(process.argv[4])){await p.fill('#q',q);out.q[q]=await p.$$eval('#tools .card',c=>c.map(x=>x.id).slice(0,3));}
await p.fill('#q','zzzqqq');out.esEmpty=await p.$eval('#emptysay .say',e=>e.dataset.say);await p.fill('#q','');
await p.reload();out.remembered=(await snap()).lang;
await p.click('#lang button[data-lang=en]');out.back=await snap();
await p.goto(G+'?lang=es');out.urlEs=(await snap()).lang;
await p.goto(S);out.sEn=await snap();
await p.click('#lang button[data-lang=es]');out.sEs=await snap();
out.sBits=await p.evaluate(()=>({first:document.querySelector('#q-new').textContent,test:!!document.querySelector('#q-test'),copy:document.querySelector('[data-copy]').textContent,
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
                    "construye mi base": "autopilot", "llenar mi studio file": "autopilot", "¿dónde empiezo?": "os"}
            r = subprocess.run(["node", str(drive), str(ROOT / "connector/guide.html"), str(ROOT / "connector/start.html"), json.dumps(list(es_q), ensure_ascii=False)],
                               capture_output=True, text=True, timeout=180)
            o = json.loads(r.stdout) if r.returncode == 0 else {}
            en, es, eb = o.get("en", {}), o.get("es", {}), o.get("esBits", {})
            check("language: no script error on either page while switching", o.get("errs") == [], (o.get("errs"), r.stderr[-300:]))
            check("language: an EN | ES switch in the header, labelled Language / Idioma, English by default", o.get("toggle") == {"label": "Language / Idioma", "role": "group", "btns": ["EN", "ES"]}
                  and en.get("lang") == "en" and en.get("pressed") == "en:true es:false" and en.get("title", "").startswith("AI Momentum Studio Quick Start Guide"))
            check("language: Spanish by keyboard sets lang, title, description and the search box", es.get("lang") == "es" and es.get("pressed") == "en:false es:true"
                  and es.get("title", "").startswith("Guía de inicio rápido") and es.get("desc", "").startswith("Todas las herramientas") and es.get("ph", "").startswith("Describe lo que necesitas"), {k: es.get(k) for k in ("lang", "title", "ph")})
            check("language: the header, hero, sections, buttons, groups, footer and print sheet read in Spanish", eb.get("pdf") == "Exportar como PDF" and "Una sola conexión" in eb.get("h1", "")
                  and eb.get("h2") == ["Empieza en tres pasos", "Mira lo que obtienes"] and eb.get("chips") == ["conseguir más clientes", "contestar a un cliente molesto", "dar seguimiento a una cotización", "contratar ayuda", "tengo una tienda"] and eb.get("groups", [])[:3] == ["Construye tu base", "Empieza a construir", "Consigue clientes"]
                  and eb.get("hint") == "Encuéntrame una herramienta para" and eb.get("foot") == "Lo que AI Momentum Studio hace y lo que no hace" and eb.get("count") == ""
                  and eb.get("print") == "Construye tu base" and eb.get("missing") == [] and "Export as PDF" not in es.get("text", "") and "What it does" not in es.get("text", ""), eb)
            es_line = "Hace todo esto de una sola vez: primero investiga, luego unas pocas preguntas para llenar los vacíos, y después tu cliente ideal, tu posicionamiento y tu oferta para que los revises. Necesita Cowork, Claude Code o Codex, porque guarda su trabajo en una carpeta."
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
                  and se.get("title", "").startswith("Empieza aquí") and sb.get("first") == "Soy nuevo aquí. Ayúdame a empezar." and sb.get("test") is False
                  and sb.get("copy") == "Copiar" and sb.get("missing") == [] and "Ejecuta Autopilot" in se.get("text", "") and "Construye mi base" in se.get("text", "")
                  and se.get("text", "").index("Construye mi base") < se.get("text", "").index("Ejecuta Autopilot") and "Si algo sale mal" in se.get("text", ""), sb)
            check("start page in Spanish: commands and the connector address are unchanged, and the warnings are kept", sb.get("code") == 'codex mcp add studio --url "YOUR-PERSONAL-LINK"'
                  and "https://studio.aimomentumlabs.com/mcp/" in se.get("text", "") and "No sign in" in se.get("text", "") and "Copy link address" in se.get("text", "") and "dirección de Google" in se.get("text", ""))
            check("start page: the choice is shared with the guide, links keep it, and switching back restores English exactly", o.get("shared") == "es" and sb.get("guide") == "/guide?lang=es"
                  and all(o.get("sBack", {}).get(k) == o.get("sEn", {}).get(k) for k in ("lang", "title", "text", "html", "desc")) and o.get("sUrlEs") == "es")
            lay = o.get("layout", {})
            check("language: the switch sits top right, visible, with no overlap and no sideways scroll, at 390 and 1280 px on both pages in both languages",
                  len(lay) == 8 and all(v["visible"] and not v["overlap"] and v["topRight"] and not v["scroll"] for v in lay.values()), lay)
            check("language: the switch is hidden in print", lay and all(v.get("print") == "none" for v in lay.values()))
            # ---- Skydive mode in the browser: invisible until chosen, one line per tool when on, and a page Skydive can find its way around
            sky_js = Path(tempfile.mkdtemp()) / "sky.cjs"
            sky_js.write_text(r"""
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const G='file://'+process.argv[2],S='file://'+process.argv[3],K='file://'+process.argv[4];const out={errs:[]};
const MAC='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';
const c=await b.newContext({viewport:{width:1280,height:900},locale:'en-US',userAgent:MAC});const p=await c.newPage();p.on('pageerror',e=>out.errs.push(String(e)));
const shown=s=>p.$$eval(s,e=>e.filter(x=>x.checkVisibility()&&x.getClientRects().length).length);
await p.goto(K);
out.ids=await p.$$eval('[id]',e=>e.map(x=>x.id));out.tools=await p.$$eval('#tools section.tool',e=>e.map(x=>x.id));
out.parts=await p.$$eval('#tools section.tool',e=>e.map(x=>[x.id,[...x.querySelectorAll('dt')].map(d=>d.textContent).join('|'),[...x.querySelectorAll('dl>dd')].every(d=>d.textContent.trim().length>8)||x.querySelector('dd.type').textContent.length>3,x.querySelectorAll('dd li').length]));
out.index=await p.$$eval('#operator .index a',a=>a.map(x=>x.getAttribute('href')));
out.kEn=await p.evaluate(()=>({lang:document.documentElement.lang,op:document.querySelector('#operator').innerHTML,builder:document.querySelector('#builder').innerText,body:document.body.innerHTML,title:document.title,oplang:document.querySelector('#operator').lang}));
await p.click('#lang button[data-lang=es]');
out.kEs=await p.evaluate(()=>({lang:document.documentElement.lang,op:document.querySelector('#operator').innerHTML,builder:document.querySelector('#builder').innerText,title:document.title,missing:I18N.filter(x=>!ES[x.key]).map(x=>x.key),
  say:document.querySelector('#q-install').textContent,copy:document.querySelector('[data-copy]').textContent,guide:document.querySelector('#say a.btn').getAttribute('href'),start:document.querySelector('#what a[href^="/start"]').getAttribute('href')}));
await p.click('#lang button[data-lang=en]');out.kBack=await p.evaluate(()=>document.body.innerHTML);
await c.grantPermissions(['clipboard-read','clipboard-write']);await p.click('[data-copy=q-install]');await p.waitForTimeout(150);out.kCopied=await p.evaluate(()=>navigator.clipboard.readText().catch(e=>'ERR '+e));
await p.goto(K+'#offer-page-copy');await p.waitForTimeout(300);out.deep=await p.$eval('#offer-page-copy',e=>{const r=e.getBoundingClientRect();return r.top>=-2&&r.top<innerHeight/2;});
out.deepType=await p.$eval('#offer-page-copy dd.type',e=>e.textContent);
// the guide, never switched on
await p.goto(G);await p.click('#openall');await p.click('#setup h2 button');
out.off={lines:await p.$$eval('.skyline',e=>e.length),open:await p.$eval('#skydive-panel',e=>e.open),inner:await shown('#skydive-panel .in'),pill:await shown('#sky-pill'),
  said:(await p.evaluate(()=>document.body.innerText)).split('Skydive').length-1,summary:await p.$eval('#skydive-panel summary',e=>e.textContent),sw:await p.$eval('#sky-switch',e=>e.getAttribute('aria-checked'))};
const snap=()=>p.evaluate(()=>({html:document.body.innerHTML,text:document.body.innerText,h:document.querySelector('#tools').getBoundingClientRect().height,bar:document.querySelector('.bar').offsetHeight}));
await p.evaluate(()=>scrollTo(0,0));await p.waitForTimeout(200);const before=await snap();
await p.click('#skydive-panel summary');out.opened={open:await p.$eval('#skydive-panel',e=>e.open),say:await p.$eval('#skysay .say',e=>e.dataset.say),link:await p.$eval('#skydive-panel a',e=>e.getAttribute('href')),
  text:await p.$eval('#skydive-panel',e=>e.innerText)};
await p.click('#skysay .say');await p.waitForTimeout(150);out.installCopied=await p.evaluate(()=>navigator.clipboard.readText().catch(e=>'ERR '+e));await p.waitForTimeout(1700);
await p.focus('#sky-switch');await p.keyboard.press('Enter');
out.on={sw:await p.$eval('#sky-switch',e=>e.getAttribute('aria-checked')),cards:await p.$$eval('#tools .card',e=>e.length),perCard:await p.$$eval('#tools .card',e=>e.every(x=>x.querySelectorAll('.skyline').length===1)),
  lines:await p.$$eval('#tools .skyline',e=>e.length),vis:await shown('#tools .skyline'),one:await p.$$eval('#tools .onego .skyline',e=>e.map(x=>[x.querySelector('.say').dataset.say,x.querySelector('a').getAttribute('href')])),
  links:await p.$$eval('#tools .card .skyline a',e=>e.map(x=>[x.closest('.card').id,x.getAttribute('href'),x.textContent])),
  says:await p.$$eval('#tools .card .skyline .say',e=>e.map(x=>[x.closest('.card').id,x.closest('.card').querySelector('h3').firstChild.textContent,x.dataset.say])),
  first:await p.$$eval('#tools .card',e=>e.every(x=>x.querySelector('.say')&&!x.querySelector('.say').closest('.skyline'))),pill:await shown('#sky-pill'),pillText:await p.$eval('#sky-pill',e=>e.textContent)};
await p.click('#tools .card .skyline .say');await p.waitForTimeout(150);out.lineCopied=await p.evaluate(()=>navigator.clipboard.readText().catch(e=>'ERR '+e));await p.waitForTimeout(1700);
await p.click('#view [data-view=az]');out.onAz=await p.$$eval('#tools .skyline',e=>e.length);await p.click('#view [data-view=list]');
await p.fill('#q','reviews');out.onSearch=await p.$$eval('#tools .card',e=>e.length&&e.every(x=>x.querySelectorAll('.skyline').length===1));await p.fill('#q','');
await p.reload();out.kept=await p.$$eval('#tools .skyline',e=>e.length);
await p.click('#lang button[data-lang=es]');out.es={say:await p.$eval('#offer-page-copy .skyline .say',e=>e.dataset.say),what:await p.$eval('#offer-page-copy .skyline a',e=>e.textContent+'|'+e.getAttribute('href')),
  one:await p.$eval('#tools .onego .skyline .say',e=>e.dataset.say),pill:await p.$eval('#sky-pill',e=>e.textContent),panel:await p.$eval('#skydive-panel summary',e=>e.textContent),link:await p.$eval('#skydive-panel a',e=>e.getAttribute('href')),
  missing:I18Nmissing=await p.evaluate(()=>I18N.filter(x=>!ES[x.key]).map(x=>x.key)),tMissing:await p.evaluate(()=>Object.keys(T.en).filter(k=>!(k in T.es)))};
await p.click('#lang button[data-lang=en]');
out.hid={panel:await shown('#skydive-panel')};
await p.click('#sky-pill');out.hid.pillOff=(await p.$$eval('#tools .skyline',e=>e.length))+':'+(await shown('#sky-pill'));
await p.click('#openall');await p.click('#setup h2 button');
// switched off again, and the panel closed: the page is what it was before anyone touched the switch
await p.$eval('#skydive-panel',e=>{e.open=false;});await p.evaluate(()=>scrollTo(0,0));await p.waitForTimeout(200);
const after=await snap();out.restored={html:after.html===before.html,text:after.text===before.text,h:after.h===before.h,bar:after.bar===before.bar};
await p.reload();out.offKept=await p.$$eval('.skyline',e=>e.length);
const c2=await b.newContext({viewport:{width:1280,height:900},userAgent:MAC});const p2=await c2.newPage();await p2.goto(G+'?skydive=1');
out.url={lines:await p2.$$eval('#tools .skyline',e=>e.length),sw:await p2.$eval('#sky-switch',e=>e.getAttribute('aria-checked')),open:await p2.$eval('#skydive-panel',e=>e.open)};
await p2.goto(G+'#skydive-panel');out.hash=await p2.$eval('#skydive-panel',e=>e.open);await c2.close();
// the start page
await p.goto(S);out.st={open:await p.$eval('#skydive',e=>e.open),inner:await shown('#skydive .in'),summary:await p.$eval('#skydive summary',e=>e.textContent)};
await p.click('#skydive summary');out.st.opened=await shown('#skydive .in');await p.click('[data-copy=q-sky]');await p.waitForTimeout(150);out.st.copied=await p.evaluate(()=>navigator.clipboard.readText().catch(e=>'ERR '+e));
out.st.link=await p.$eval('#skydive a',e=>e.getAttribute('href'));
// nothing scrolls sideways with the mode on, and nothing spills out of a card
out.layout={};
for(const w of [390,1280])for(const l of ['en','es']){const cx=await b.newContext({viewport:{width:w,height:844},userAgent:MAC});const pg=await cx.newPage();pg.on('pageerror',e=>out.errs.push(String(e)));
  const wide=()=>pg.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
  const spill=()=>pg.evaluate(()=>[...document.querySelectorAll('.skyline,.skyline .say,.skyline a,#skydive-panel .in>*,#sky-pill')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&(r.left<-1||r.right>innerWidth+1);}).length);
  await pg.goto(G+'?skydive=1&lang='+l);await pg.click('#openall');await pg.click('#setup h2 button');await pg.click('#skydive-panel summary');const o=out.layout[l+' '+w]={list:await wide(),spill:await spill(),lines:await pg.$$eval('#tools .skyline',e=>e.filter(x=>x.getClientRects().length).length)};
  await pg.click('#os .toggle');o.openRow=await pg.$eval('#os',e=>{const k=e.querySelector('.skyline').getBoundingClientRect(),d=e.querySelector('dl').getBoundingClientRect();return k.height>0&&k.top>=d.bottom-1;});
  o.noOverlap=await pg.$$eval('#tools .card',cs=>cs.every(x=>{const k=x.querySelector('.skyline').getBoundingClientRect();return [...x.children].filter(y=>!y.classList.contains('skyline')&&y.getClientRects().length).every(y=>{const r=y.getBoundingClientRect();return r.bottom<=k.top+1||r.top>=k.bottom-1||r.right<=k.left+1||r.left>=k.right-1;});}));
  await pg.click('#view [data-view=az]');o.az=await wide();o.spill2=await spill();
  await pg.goto(K+'?lang='+l);o.sky=await wide();o.skyTop=await pg.evaluate(()=>{const r=e=>e.getBoundingClientRect(),t=r(document.querySelector('#lang'));return t.width>0&&t.right<=innerWidth&&![...document.querySelectorAll('.top>*:not(#lang)')].some(e=>{const q=r(e);return q.left<t.right&&t.left<q.right&&q.top<t.bottom&&t.top<q.bottom;});});
  await pg.goto(S+'?lang='+l);await pg.click('#skydive summary');o.start=await wide();await cx.close();}
console.log(JSON.stringify(out));await b.close();})();
""")
            r = subprocess.run(["node", str(sky_js), str(ROOT / "connector/guide.html"), str(ROOT / "connector/start.html"), str(ROOT / "connector/skydive.html")], capture_output=True, text=True, timeout=300)
            o = json.loads(r.stdout) if r.returncode == 0 else {}
            check("skydive in the browser: no script error on the guide, the start page or the Skydive page", o.get("errs") == [], (o.get("errs"), r.stderr[-400:]))
            k_ids = set(o.get("ids") or [])
            check("skydive page: one part on the page for each of the 53 tools, plus Build my foundation, each with its five lines filled in",
                  sorted(o.get("tools") or []) == sorted(list(slugs) + ["foundation"]) and all(x[1] == "Type|Have ready|You do|Stop for a yes|Never" and x[2] and x[3] >= 1 for x in o.get("parts") or [[0, "", 0, 0]]), [x for x in (o.get("parts") or []) if not (x[2] and x[3])][:4])
            check("skydive page: every link in the operator's index lands on a part that exists, and every tool is in the index",
                  o.get("index") and all(h.startswith("#") and h[1:] in k_ids for h in o["index"]) and slugs <= {h[1:] for h in o["index"]}
                  and {"#rules", "#install", "#run", "#foundation", "#autopilot"} <= set(o["index"]), [h for h in (o.get("index") or []) if h[1:] not in k_ids])
            ke, ks = o.get("kEn", {}), o.get("kEs", {})
            check("skydive page: the builder's part reads in Spanish, with every key translated, and the operator's part stays in English", ke.get("lang") == "en" and ks.get("lang") == "es" and ks.get("missing") == []
                  and ks.get("title", "").startswith("Modo Skydive") and "Qué es Skydive" in ks.get("builder", "") and "What Skydive is" not in ks.get("builder", "") and ks.get("op") == ke.get("op") and ke.get("op") and ke.get("oplang") == "en"
                  and ks.get("say") == "Abre studio.aimomentumlabs.com/skydive, léelo y configura AI Momentum Studio por mí." and ks.get("copy") == "Copiar", {k: ks.get(k) for k in ("lang", "missing", "say", "copy")})
            check("skydive page: its links keep the language and keep the guide's Skydive lines on, switching back restores English exactly, and the sentence copies",
                  ks.get("guide") == "/guide?skydive=1&lang=es" and ks.get("start") == "/start?lang=es" and o.get("kBack") == ke.get("body") and ke.get("body")
                  and o.get("kCopied") == "Open studio.aimomentumlabs.com/skydive, read it, and set up AI Momentum Studio for me.", (ks.get("guide"), ks.get("start"), o.get("kCopied")))
            check("skydive page: a link to one tool lands on that tool's part, with the phrase to type", o.get("deep") is True and o.get("deepType") == "Write my offer page", (o.get("deep"), o.get("deepType")))
            f = o.get("off", {})
            check("guide, Skydive never switched on: no Skydive line anywhere, the panel is closed with its contents hidden, and the only mentions on the page are the panel's one heading and the link to it at the top",
                  f.get("lines") == 0 and f.get("open") is False and f.get("inner") == 0 and f.get("pill") == 0 and f.get("said") == 2 and f.get("sw") == "false"
                  and f.get("summary") == "Have Skydive in ChatGPT? Let it do the setup for you.", f)
            op = o.get("opened", {})
            check("guide: the opened panel says who can use it, the sentence to say, what stays with the builder, how to stop it, and links to the Skydive page",
                  op.get("open") is True and op.get("say") == "Open studio.aimomentumlabs.com/skydive, read it, and set up AI Momentum Studio for me." and o.get("installCopied") == op.get("say") and op.get("link") == "/skydive"
                  and all(x in op.get("text", "") for x in ("ChatGPT Pro or a Business Premium seat", "not on Windows yet", "sign in to your own accounts", "say yes when it pauses", "press Stop, press Esc twice, or move your mouse",
                                                            "have not been tested on every Mac and app version", "Show Skydive lines on every tool", "works the same without it")), op)
            n = o.get("on", {})
            links, says = n.get("links") or [], n.get("says") or []
            check("guide, switched on by keyboard: every tool card gains exactly one Skydive line, and so does the Build my foundation box", n.get("sw") == "true" and n.get("cards") == len(slugs) and n.get("perCard") is True
                  and n.get("lines") == len(slugs) + 1 and n.get("vis") == len(slugs) + 1 and n.get("first") is True and n.get("pill") == 1 and n.get("pillText", "").startswith("Skydive lines: on"), {k: n.get(k) for k in ("sw", "cards", "perCard", "lines", "vis", "pill", "pillText")})
            check("guide: each Skydive line links to that tool's own part of the Skydive page, and every one of those parts exists",
                  len(links) == len(slugs) and all(h == f"/skydive#{i}" and i in k_ids and t == "What Skydive does for this" for i, h, t in links)
                  and n.get("one") == [["Open studio.aimomentumlabs.com/skydive, find “Build my foundation”, and run it with me.", "/skydive#foundation"]] and "foundation" in k_ids, [x for x in links if x[1] != f"/skydive#{x[0]}" or x[0] not in k_ids][:4])
            check("guide: each Skydive line is a sentence to say that names the tool, and it copies", len(says) == len(slugs) and all(sy == f"Open studio.aimomentumlabs.com/skydive, find “{nm}”, and run it with me." for _, nm, sy in says)
                  and o.get("lineCopied") == (says[0][2] if says else None), says[:2])
            check("guide: the lines show in A to Z and in search results, and the choice is remembered", o.get("onAz") == len(slugs) and o.get("onSearch") is True and o.get("kept") == len(slugs) + 1,
                  {k: o.get(k) for k in ("onAz", "onSearch", "kept")})
            e = o.get("es", {})
            check("guide in Spanish: the Skydive lines, the panel and the switch read in Spanish, every key is translated, and the link keeps the language",
                  e.get("say") == "Abre studio.aimomentumlabs.com/skydive, busca “Offer Page Copy” y ejecútalo conmigo." and e.get("what") == "Qué hace Skydive en esta|/skydive?lang=es#offer-page-copy"
                  and e.get("one") == "Abre studio.aimomentumlabs.com/skydive, busca “Build my foundation” y ejecútalo conmigo." and e.get("pill", "").startswith("Frases de Skydive: activadas")
                  and e.get("panel") == "¿Tienes Skydive en ChatGPT? Deja que haga la configuración por ti." and e.get("link") == "/skydive?lang=es" and e.get("missing") == [] and e.get("tMissing") == [], e)
            hd = o.get("hid", {})
            check("guide: with the setup closed, the pill in the search bar still turns the lines off", hd.get("panel") == 0 and hd.get("pillOff") == "0:0", hd)
            check("guide: switched off again, the page is exactly what it was before: the same words, the same markup, the same height, and it stays off",
                  o.get("restored") == {"html": True, "text": True, "h": True, "bar": True} and o.get("offKept") == 0, o.get("restored"))
            check("guide: ?skydive=1 turns the lines on without opening the panel, and a link to the panel opens it", o.get("url") == {"lines": len(slugs) + 1, "sw": "true", "open": False} and o.get("hash") is True, (o.get("url"), o.get("hash")))
            st = o.get("st", {})
            check("start page: the Skydive panel is closed until asked for, then gives the sentence to copy and the link to the Skydive page",
                  st.get("open") is False and st.get("inner") == 0 and st.get("summary") == "Have Skydive in ChatGPT? Let it do these steps for you." and st.get("opened") == 1
                  and st.get("copied") == "Open studio.aimomentumlabs.com/skydive, read it, and set up AI Momentum Studio for me." and st.get("link") == "/skydive", st)
            lay = o.get("layout", {})
            check("skydive layout: at 390 and 1280 px, in English and Spanish, nothing scrolls sideways on the guide (areas open, A to Z), the start page or the Skydive page with the mode on",
                  len(lay) == 4 and all(not v[k] for v in lay.values() for k in ("list", "az", "sky", "start")) and all(v["spill"] == 0 and v["spill2"] == 0 and v["skyTop"] for v in lay.values()), lay)
            check("skydive layout: every Skydive line shows, sits below the rest of an opened row, and overlaps nothing in its card", lay and all(v["lines"] == len(slugs) + 1 and v["openRow"] and v["noOverlap"] for v in lay.values()),
                  {k: (v.get("lines"), v.get("openRow"), v.get("noOverlap")) for k, v in lay.items()})
        for bad in ("../skills", "studio-os/../x", "nope", "", None):
            check(f"start_session refuses skill {bad!r}", text(call(url, key, "studio_start_build", {"skill": bad})[1])[1])
        t, _ = text(call(url, key, "studio_whats_new")[1])
        wn = t.splitlines()
        check("whats_new: the newest release first: Customer Care, fifty-three tools, connector only, and what is not confirmed said plainly",
              wn[0].startswith("| `AI_Momentum_Studio_2026-12-23` (connector only, no download)") and "Fifty-three tools" in wn[0] and '"Answer this customer"' in wn[0] and '"Set up my customer care"' in wn[0]
              and "never sends without your yes" in wn[0] and "has not been run on a real GoHighLevel account" in wn[0] and "not legal advice" in wn[0] and "there is no new download" in wn[0] and ".zip" not in wn[0].split("|")[1]
              and len(wn) == 4 and not re.search("[\u2012-\u2015\u2212]| - ", wn[0]) and not re.search(r"guarantee|you will (get|make|earn)", wn[0], re.I), wn[0][:80])
        check("whats_new: then Cash Check, Margin Check and the local path, still fifty-two tools in its own row",
              wn[1].startswith("| `AI_Momentum_Studio_2026-12-22` (connector only, no download)") and "Fifty-two tools" in wn[1] and '"Check my cash"' in wn[1] and '"Check my margins"' in wn[1] and '"I run a shop"' in wn[1]
              and "have not been checked against a real download" in wn[1] and "Neither tool gives tax, legal or lending advice" in wn[1] and "there is no new download" in wn[1] and ".zip" not in wn[1].split("|")[1]
              and not re.search("[\u2012-\u2015\u2212]", wn[1]) and not re.search(r"guarantee|you will (get|make|earn)", wn[1], re.I), wn[1][:80])
        rel_rows = (ROOT / "rollout/releases/README.md").read_text(encoding="utf-8").splitlines()
        wn = wn[2:] + [l for d in ("15", "14") for l in rel_rows if l.startswith("| `AI_Momentum_Studio_2026-12-" + d + "`")]
        t = "\n".join(wn)
        check("whats_new: after it the vault step (connector only, still fifty tools), Skydive mode and Build my foundation; the YouTube Engine row is kept in the notes and is past the four shown",
              t.startswith("| `AI_Momentum_Studio_2026-12-17` (connector only, no download)") and "Still fifty tools" in wn[0] and "no new tool" in wn[0] and "Obsidian vault" in wn[0]
              and "looks in your vault first and files a note after" in wn[0] and "reads only the ones you say yes to" in wn[0] and "eight notes at most" in wn[0]
              and "Without a vault nothing changes" in wn[0] and "never leave your computer" in wn[0] and "It has not been run on a large real vault" in wn[0]
              and "there is no new download" in wn[0] and ".zip" not in wn[0].split("|")[1]
              and len(wn) == 4 and wn[1].startswith("| `AI_Momentum_Studio_2026-12-16` (connector only, no download)") and "Skydive mode" in wn[1]
              and "studio.aimomentumlabs.com/skydive" in wn[1] and "Without Skydive nothing changes" in wn[1] and "not to act on LinkedIn at all" in wn[1]
              and "have not been tested on every Mac and app version" in wn[1] and "It is not on Windows yet" in wn[1]
              and wn[2].startswith("| `AI_Momentum_Studio_2026-12-15` (connector only, no download)") and '"Build my foundation"' in wn[2]
              and "only after your foundation is approved" in wn[2] and wn[3].startswith("| `AI_Momentum_Studio_2026-12-14` (connector only, no download)") and "YouTube Engine" in wn[3]
              and not any(re.search("[\u2012-\u2015\u2212]| - ", r) for r in wn[:2]) and not any(re.search(r"guarantee|you will (get|make|earn)", r, re.I) for r in wn[:2]), t[:60])
        rel_tmp = tmp / "releases.md"
        row = lambda name: "| `AI_Momentum_Studio_{}` | x | notes |".format(name)  # noqa: E731
        for rows, want, why in (([row("5"), row("4.zip"), row("3.zip")], 2, "a download in the second row: two rows, as before"),
                                ([row("5.zip"), row("4.zip"), row("3.zip")], 2, "a download in the first row: still two rows"),
                                ([row("5"), row("4"), row("3.zip"), row("2.zip")], 3, "two connector-only releases: down to the newest download"),
                                ([row("6"), row("5"), row("4"), row("3"), row("2.zip")], 4, "never more than four rows"),
                                ([row("5"), row("4"), row("3")], 2, "no download at all: two rows"), ([row("5")], 1, "one row only")):
            rel_tmp.write_text("# Releases\n\n| File | Built | What changed |\n|---|---|---|\n" + "\n".join(rows) + "\n", encoding="utf-8")
            got = server.Content(ROOT / "skills", rel_tmp).whats_new().splitlines()
            check("whats_new: " + why, got == rows[:want], got)
        check("whats_new: no release notes file is said plainly", server.Content(ROOT / "skills", tmp / "none.md").whats_new() == "No release notes found.")
        check("unknown tool: JSON-RPC -32602", call(url, key, "studio_delete_everything")[1]["error"]["code"] == -32602)

        # ---- the flywheel: how builds end, what the checks catch, and results a builder chose to share ----
        import usage as U
        R = lambda **a: text(call(url, key, "studio_report", a)[1])  # noqa: E731
        t, bad = R(skill="studio-brand-kit", event="finished", step="phase-4", fix=3, look=5, kinds={"colors": 2, "logo": 1})
        last = json.loads(log.read_text().strip().splitlines()[-1])
        check("report: how a build ended is recorded as labels and counts", not bad and "Recorded" in t and last["tool"] == "studio_report" and last["outcome"] == "ok"
              and last["event"] == "finished" and last["step"] == "phase-4" and last["fix"] == 3 and last["kinds"] == {"colors": 2, "logo": 1} and "numbers" not in last, last)
        n_before = len(log.read_text().splitlines())
        for name, a in (("free text in a new field", dict(skill="studio-brand-kit", event="finished", note="Dana said her price is $1,450")),
                        ("a sentence as the step", dict(skill="studio-brand-kit", event="stopped", step="she wants to think about it")),
                        ("a sentence as a kind", dict(skill="studio-brand-kit", event="finished", kinds={"Dana Whitfield's logo": 1})),
                        ("text where a count belongs", dict(skill="studio-brand-kit", event="finished", fix="three")),
                        ("an unknown build", dict(skill="studio-nope", event="finished")),
                        ("an unknown ending", dict(skill="studio-brand-kit", event="won a client"))):
            t, bad = R(**a)
            check(f"report refuses {name}, and stores none of it", bad and "Not recorded" in t)
        tail = "\n".join(log.read_text().splitlines()[n_before:])
        check("report: a refused report leaves no trace of what it carried", "Dana" not in tail and "1,450" not in tail and "think about it" not in tail and '"outcome": "refused"' in tail, tail[:300])
        t, bad = R(skill="studio-linkedin", event="finished", numbers={"linkedin_calls_booked_week": 2})
        check("report: results are refused until the builder has switched sharing on, and the build is told exactly what to say", bad and "has not switched sharing on" in t
              and "only numbers from a fixed list" in t and "Never their words" in t and "five or more builders" in t, t)
        t, _ = text(call(url, key, "studio_sharing", {"share": "status"})[1])
        check("sharing: off until the builder says yes", "Sharing results is OFF" in t)
        check("sharing: a made-up setting is refused", text(call(url, key, "studio_sharing", {"share": "always"})[1])[1])
        t, _ = text(call(url, key, "studio_sharing", {"share": "on"})[1])
        t2, bad2 = R(skill="studio-linkedin", event="finished", numbers={"linkedin_calls_booked_week": 2, "optin_rate_pct": 31.26})
        last = json.loads(log.read_text().strip().splitlines()[-1])
        check("sharing: once on, a result from the list is recorded as a number", "Sharing results is ON" in t and not bad2 and last["numbers"] == {"linkedin_calls_booked_week": 2.0, "optin_rate_pct": 31.3}, last)
        check("report: a result that is not on the list is refused, and so is one out of range", R(skill="studio-linkedin", event="finished", numbers={"revenue_dollars": 90000})[1]
              and R(skill="studio-linkedin", event="finished", numbers={"optin_rate_pct": 140})[1] and R(skill="studio-linkedin", event="finished", numbers={"clients_won_month": "many"})[1])
        t, _ = text(call(url, key, "studio_sharing", {"share": "off"})[1])
        check("sharing: switching it off works, and results are refused again", "Sharing results is OFF" in t and R(skill="studio-linkedin", event="finished", numbers={"clients_won_month": 1})[1])
        t, bad = text(call(url, key, "studio_benchmarks")[1])
        check("benchmarks: with too few builders there is nothing to show, and the build is told not to fill the gap", not bad and "nothing to show yet" in t and "at least 5 builders" in t
              and "do not fill the gap" in t, t)
        # combined figures, worked out from records
        now = datetime.now(timezone.utc)
        mk = lambda who, days, **nums: {"at": (now - timedelta(days=days)).isoformat(), "builder": who, "tool": "studio_report", "skill": "studio-linkedin", "outcome": "ok", "event": "finished", "numbers": nums}  # noqa: E731
        recs = [mk(f"m{i}@example.com", 3, calls_booked_month=v, close_rate_pct=20 + i) for i, v in enumerate((2, 4, 6, 8, 30))]
        recs += [mk("m0@example.com", 1, calls_booked_month=3), mk("old@example.com", 200, calls_booked_month=99), mk("off@example.com", 2, calls_booked_month=50),
                 mk("solo@example.com", 2, show_rate_pct=80)]
        on = {f"m{i}@example.com": {"on": True} for i in range(5)}
        on.update({"old@example.com": {"on": True}, "off@example.com": {"on": False}, "solo@example.com": {"on": True}})
        bm = {b["metric"]: b for b in U.benchmarks(recs, on, now)}
        check("benchmarks: the middle builder's figure, from each builder's latest number only", bm["calls_booked_month"]["builders"] == 5 and bm["calls_booked_month"]["middle"] == 6
              and bm["calls_booked_month"]["from"] == 4 and bm["calls_booked_month"]["to"] == 8, bm.get("calls_booked_month"))
        check("benchmarks: a result with fewer than five builders behind it is never shown to builders", "show_rate_pct" not in bm and "close_rate_pct" in bm)
        check("benchmarks: a builder who switched sharing off, and a number too old to count, are left out", 50 not in U.shared_results(recs, on, now)["calls_booked_month"]
              and 99 not in U.shared_results(recs, on, now)["calls_booked_month"])
        on4 = dict(on); on4["m4@example.com"] = {"on": False}
        check("benchmarks: when a builder switches off and the group falls under five, the figure disappears", "calls_booked_month" not in {b["metric"] for b in U.benchmarks(recs, on4, now)})
        sk = [{"skill": "studio-linkedin"}, {"skill": "studio-brand-kit"}]
        ev = lambda tool, skill, days=1, **x: {"at": (now - timedelta(days=days)).isoformat(), "builder": "a@example.com", "tool": tool, "skill": skill, "outcome": "ok", **x}  # noqa: E731
        ins = U.insights([ev("studio_start_build", "studio-brand-kit") for _ in range(4)]
                         + [ev("studio_report", "studio-brand-kit", event="stopped", step="phase-2", fix=4, kinds={"logo": 3, "colors": 1}),
                            ev("studio_report", "studio-brand-kit", event="stopped", step="phase-2", fix=2, kinds={"logo": 2}),
                            ev("studio_report", "studio-brand-kit", event="finished", step="phase-4", fix=0)] + recs, on, sk, now)
        bk = next(x for x in ins["tools"] if x["skill"] == "studio-brand-kit")
        check("insights: the host sees where builds stop and what the checks keep catching", bk["starts"] == 4 and bk["finished"] == 1 and bk["stopped"] == 2 and bk["stopped_at"][0] == ("phase-2", 2)
              and bk["finish_rate"] == 0.25 and bk["fixes_per_report"] == 2.0 and ins["caught"][0] == {"skill": "studio-brand-kit", "kind": "logo", "count": 5}, (bk, ins["caught"][:2]))
        solo = next(x for x in ins["shared"] if x["metric"] == "show_rate_pct")
        check("insights: the host sees every shared result with how many builders are behind it, marked when builders cannot see it", solo["builders"] == 1 and solo["shown_to_members"] is False
              and next(x for x in ins["shared"] if x["metric"] == "calls_booked_month")["shown_to_members"] is True and ins["sharing_on"] == 7)
        check("the list of results holds numbers only: rates, counts, nothing about money or people", all(isinstance(v[0], int) and isinstance(v[1], int) for v in U.METRICS.values())
              and not any(w in k for k in U.METRICS for w in ("revenue", "dollar", "price", "name", "email")))
        inst = server.INSTRUCTIONS
        check("instructions: the first 512 characters still stand on their own, and reporting is labels and numbers only", "studio_start_build" in inst[:512]
              and "studio_report once" in inst and "never a word the builder wrote" in inst and "only if the builder has said yes" in inst)
        t, _ = text(call(url, key, "studio_start_build", {"skill": "studio-os"})[1])
        check("start_session: every build is told to report how it ended", "call studio_report once (labels and numbers only)" in t)
        sp = (ROOT / "connector/start.html").read_text()
        dh = (ROOT / "connector/dashboard.html").read_text()
        check("start page: builders are told what is recorded, what never is, and how to switch sharing off", "What AI Momentum Studio records, and what it never does" in sp
              and "Stop sharing my results" in sp and "five or more builders" in sp and "not a forecast" in sp and "\u2014" not in sp)
        check("dashboard: where builds stop, what the checks catch, and shared results", all(x in dh for x in ("Where builds stop", "What the checks keep catching", "Results builders chose to share", "not a forecast")))

        # ---- runs: one run, one id; more end states; resumes; fixed step ids; test accounts ----------------
        def post_h(u, obj, k, headers):
            rq_ = urllib.request.Request(u, data=json.dumps(obj).encode(), method="POST", headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                                                                                                  "Authorization": "Bearer " + k, **headers})
            with urllib.request.urlopen(rq_, timeout=10) as r_:
                return json.loads(r_.read()), dict(r_.headers)
        lines_ = lambda: [json.loads(l_) for l_ in log.read_text().splitlines()]  # noqa: E731
        tcall = lambda name, args, hdr=None: post_h(url, {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": name, "arguments": args}}, key, hdr or {})[0]  # noqa: E731
        rep_tool = next(t_ for t_ in server.TOOLS if t_["name"] == "studio_report")
        props = rep_tool["inputSchema"]["properties"]
        check("report schema: four end states, finished and stopped kept, and an optional run field", props["event"]["enum"] == ["finished", "paused", "handed-off", "stopped"]
              and props["run"]["type"] == "string" and rep_tool["inputSchema"]["required"] == ["skill", "event"] and "before any write-up" in rep_tool["description"], props["event"])
        _, hh = post_h(url, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}}, key, {})
        sid = hh.get("Mcp-Session-Id")
        st_text = tcall("studio_start_build", {"skill": "studio-brand-kit"}, {"Mcp-Session-Id": sid})["result"]["content"][0]["text"]
        rid = (re.search(r"Its run id: ([0-9a-f]{8})\. ", st_text) or [None, None])[1]
        start_line = lines_()[-1]
        check("run: start_session hands out a short run id, says it once, and logs it on the start line", rid and st_text.count(rid) == 1 and start_line["tool"] == "studio_start_build"
              and start_line["run"] == rid and start_line["skill"] == "studio-brand-kit", (rid, start_line))
        check("run: the start line carries a 12-character tag of the client's Mcp-Session-Id, never the id itself", sid and start_line.get("conv") == server.conv_tag(sid)
              and re.fullmatch(r"[0-9a-f]{12}", start_line.get("conv") or "") and sid not in log.read_text(), start_line)
        check("run: a conversation tag is a hash, the same for the same id and different for another, and nothing for a missing or odd header",
              server.conv_tag(sid) == server.conv_tag(" " + sid) and server.conv_tag(sid) != server.conv_tag(sid + "x") and server.conv_tag(None) is None and server.conv_tag("") is None
              and server.conv_tag("two words") is None and server.conv_tag("x" * 201) is None)
        check("steps: start_session gives the build its step ids from the one table, and says which one to send",
              U.step_line("studio-brand-kit") in st_text and "way-in (Phase 0)" in st_text and "send the last one this build reached as step" in st_text
              and st_text.index("call studio_report once (labels and numbers only)") < st_text.index("Its run id"))
        rr = tcall("studio_report", {"skill": "studio-brand-kit", "event": "paused", "step": "create", "run": rid}, {"Mcp-Session-Id": sid})
        rep_line = lines_()[-1]
        check("run: the report takes the run id back and logs it with the same conversation tag, and paused is an end state", not rr["result"]["isError"] and rep_line["run"] == rid
              and rep_line["conv"] == start_line["conv"] and rep_line["event"] == "paused" and rep_line["step"] == "create" and rep_line["outcome"] == "ok", rep_line)
        t, bad = R(skill="studio-os", event="handed-off", step="handoff")
        check("report: handed-off is an end state, and a client that sends no Mcp-Session-Id gets no tag on its line", not bad and lines_()[-1]["event"] == "handed-off" and "conv" not in lines_()[-1], lines_()[-1])
        t, bad = R(skill="studio-brand-kit", event="stopped", step="a-label-nobody-listed")
        check("report: a step id not on the build's list is still accepted, and the views count it as other", not bad and lines_()[-1]["step"] == "a-label-nobody-listed"
              and U.step_group("studio-brand-kit", "a-label-nobody-listed") == "other")
        n_before = len(lines_())
        for name, a in (("a run id with words in it", dict(skill="studio-brand-kit", event="finished", run="Dana's run")), ("a run id of the wrong length", dict(skill="studio-brand-kit", event="finished", run="1234")),
                        ("a run id that is a number", dict(skill="studio-brand-kit", event="finished", run=12345678)), ("an end state that is not on the list", dict(skill="studio-brand-kit", event="abandoned"))):
            t, bad = R(**a)
            check(f"report refuses {name}, and stores none of it", bad and "Not recorded" in t, t)
        tail = "\n".join(log.read_text().splitlines()[n_before:])
        check("report: a refused run id leaves no trace", "Dana" not in tail and '"run"' not in tail and '"outcome": "refused"' in tail, tail[:200])
        check("instructions: report first, before any write-up, with the run id and the four end states, and the first 512 characters unchanged",
              "call studio_report once, before any write-up, with the build name, its run id, the event (finished; paused when the builder says they will come back; handed-off when it starts another build; or stopped), the step id it ended at" in server.INSTRUCTIONS
              and server.INSTRUCTIONS[:512].startswith("AI Momentum Studio: the current version of every AI Momentum Studio build. If the builder is new or asks how to start"))

        # the step ids: one table, every build, ids that match each build's own phases
        on_disk = sorted(d_.name for d_ in (ROOT / "skills").iterdir() if (d_ / "SKILL.md").exists())
        check("steps: the one table has a list for every build and none for a build that does not exist", sorted(U.STEPS) == on_disk, sorted(set(on_disk) ^ set(U.STEPS)))
        badids = [(sk_, sid_) for sk_, st_ in U.STEPS.items() for sid_, _ in st_ if not U.SLUG.fullmatch(sid_) or re.search(r"sess[i]on|memb[e]r|studio", sid_.replace("first-session", ""))]
        check("steps: every list is short, its ids unique and plain labels (no word Studio rewords)", all(2 <= len(st_) <= 7 and len({x[0] for x in st_}) == len(st_) for st_ in U.STEPS.values()) and not badids, badids)
        missing_phase, uncovered, missing_place = [], [], []
        for sk_, st_ in U.STEPS.items():
            body = (ROOT / "skills" / sk_ / "SKILL.md").read_text(encoding="utf-8")
            alias = U._phase_aliases(st_)
            for sid_, where in st_:
                toks = re.findall(r"\bPhases? ([0-9]+[a-z]?|[A-E])\b(?:-([0-9]+))?", where)
                for a_, b_ in toks:
                    for t_ in ([a_] + ([b_] if b_ else [])):
                        if not re.search(r"\bPhases? (?:[0-9]+[a-z]?[\u2013-])?" + t_ + r"\b", body):
                            missing_phase.append((sk_, sid_, t_))
                if not toks:
                    place = re.sub(r"^the |s(?= \d)|,.*$", "", where)
                    if place.lower() not in body.lower():
                        missing_place.append((sk_, sid_, place))
            for h_ in re.findall(r"^#{2,4} Phases? ([0-9]+[a-z]?|[A-E])\b", body, re.M):
                if "phase-" + h_.lower() not in alias:
                    uncovered.append((sk_, h_))
        check("steps: every phase a step id names is a phase that build has", not missing_phase, missing_phase[:6])
        check("steps: every other place a step id names is in that build's instructions", not missing_place, missing_place[:6])
        check("steps: every phase heading of every build is covered by one of its step ids", not uncovered, uncovered[:6])
        named = {}
        for sk_ in on_disk:
            txt = (ROOT / "skills" / sk_ / "SKILL.md").read_text(encoding="utf-8")
            if sk_ == "studio-discovery-engine":
                txt += (ROOT / "skills" / sk_ / "references/first-session.md").read_text(encoding="utf-8")
            for m_ in re.finditer(r"studio_report[^\n]*?step `([a-z0-9-]+)`|step `([a-z0-9-]+)`[^\n]*?studio_report|with the step `([a-z0-9-]+)`", txt):
                named.setdefault(sk_, set()).add(next(g_ for g_ in m_.groups() if g_))
        off_list = [(sk_, x) for sk_, xs in named.items() for x in xs if x not in {sid_ for sid_, _ in U.STEPS[sk_]}]
        check("steps: every step a build's own text tells it to report is on that build's list", named.get("studio-copy-engine") == {"draft", "intake"}
              and named.get("studio-os") == {"handoff"} and "first-session" in named.get("studio-discovery-engine", set()) and "bible" in named.get("studio-positioning-messaging", set())
              and not off_list, (off_list, named))
        check("steps: an older phase-N label counts as the id that covers that phase, and anything else as other",
              U.step_group("studio-brand-kit", "phase-2") == "create" and U.step_group("studio-ideal-client-avatar", "phase-3") == "build" and U.step_group("studio-finish-it", "phase-c") == "plan"
              and U.step_group("studio-ops-dashboard", "phase-5b") == "routine" and U.step_group("studio-lead-capture", "phase-2a") == "form" and U.step_group("studio-brand-kit", None) == "other"
              and U.step_group("studio-brand-kit", "lock") == "lock" and U.step_group("studio-nope", "intake") == "other")

        # rebuilding runs from usage lines
        nowr = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)
        at_ = lambda h: (nowr - timedelta(hours=h)).isoformat()  # noqa: E731
        S_ = lambda who, skill, h, **x: {"at": at_(h), "builder": who, "tool": "studio_start_build", "skill": skill, "outcome": "ok", **x}  # noqa: E731
        P_ = lambda who, skill, h, event, **x: {"at": at_(h), "builder": who, "tool": "studio_report", "skill": skill, "outcome": "ok", "event": event, **x}  # noqa: E731
        BK, OS, DE = "studio-brand-kit", "studio-os", "studio-discovery-engine"
        def one(recs_, who):
            rs_, _ = U.runs(recs_, nowr)
            return [(r_["skill"], U.run_state(r_, nowr), r_["resumes"], r_["nested"]) for r_ in rs_ if r_["builder"] == who]
        check("runs: a second start of the same build within 48 hours with no report between is a resume, not a new dropped run",
              one([S_("a", BK, 100), S_("a", BK, 80), P_("a", BK, 79, "finished")], "a") == [(BK, "finished", 1, False)] and U.RESUME_HOURS == 48)
        check("runs: after 48 hours with no report it is a new run, and the first one has no report",
              one([S_("b", BK, 120), S_("b", BK, 60)], "b") == [(BK, "no-report", 0, False), (BK, "no-report", 0, False)])
        check("runs: a start after a report is a new run", one([S_("c", BK, 100), P_("c", BK, 99, "stopped", step="create"), S_("c", BK, 98)], "c") == [(BK, "stopped", 0, False), (BK, "no-report", 0, False)])
        check("runs: a paused run is resumed by a start within 14 days of the pause, and then ends as its next report says",
              one([S_("d", BK, 240), P_("d", BK, 239, "paused"), S_("d", BK, 72), P_("d", BK, 71, "finished")], "d") == [(BK, "finished", 1, False)]
              and one([S_("e", BK, 240), P_("e", BK, 239, "paused")], "e") == [(BK, "paused", 0, False)]
              and one([S_("e2", BK, 400), P_("e2", BK, 399, "paused"), S_("e2", BK, 30)], "e2") == [(BK, "paused", 0, False), (BK, "no-report", 0, False)] and U.PAUSE_DAYS == 14)
        check("runs: a build that starts another in the same conversation hands over, and only the inner one can be a drop-off",
              one([S_("f", OS, 100, conv="aaa"), S_("f", DE, 99.95, conv="aaa")], "f") == [(OS, "handed-off", 0, True), (DE, "no-report", 0, False)])
        check("runs: a start in another conversation hands nothing over", one([S_("g", OS, 100, conv="aaa"), S_("g", DE, 99.95, conv="bbb")], "g") == [(OS, "no-report", 0, False), (DE, "no-report", 0, False)])
        check("runs: older lines with no conversation tag hand over only when the next start comes within 10 minutes",
              one([S_("h", OS, 100), S_("h", DE, 100 - 5 / 60)], "h")[0] == (OS, "handed-off", 0, True) and one([S_("h2", OS, 100), S_("h2", DE, 99.5)], "h2")[0] == (OS, "no-report", 0, False)
              and U.NEST_GUESS_MINUTES == 10)
        check("runs: a hand-over seen from a nested start ends the run for a start from another conversation, and is resumed by one back in the same conversation",
              one([S_("f3", OS, 100, conv="a1"), S_("f3", DE, 99.95, conv="a1"), S_("f3", OS, 80, conv="a2")], "f3") == [(OS, "handed-off", 0, True), (DE, "no-report", 0, False), (OS, "no-report", 0, False)]
              and one([S_("f4", "studio-brand-kit", 100, conv="a1"), S_("f4", "studio-copy-engine", 99.9, conv="a1"), S_("f4", "studio-brand-kit", 99.8, conv="a1"),
                       P_("f4", "studio-brand-kit", 99, "finished", conv="a1")], "f4")[0] == ("studio-brand-kit", "finished", 1, False))
        check("runs: a later report from the outer build still says how it really ended", one([S_("f2", "studio-autopilot", 100, conv="c"), S_("f2", DE, 99.9, conv="c"),
              P_("f2", DE, 99, "finished"), P_("f2", "studio-autopilot", 98, "finished", conv="c")], "f2") == [("studio-autopilot", "finished", 0, False), (DE, "finished", 0, False)])
        check("runs: the navigator's older hand-over (finished, step handoff) counts as handed off; finished at another step stays finished",
              one([S_("i", OS, 100), P_("i", OS, 99.9, "finished", step="handoff")], "i") == [(OS, "handed-off", 0, False)]
              and one([S_("i2", OS, 100), P_("i2", OS, 99.9, "finished", step="progress")], "i2") == [(OS, "finished", 0, False)]
              and one([S_("i3", "studio-idea-lab", 100), P_("i3", "studio-idea-lab", 99, "finished", step="handoff")], "i3") == [("studio-idea-lab", "finished", 0, False)])
        check("runs: a report goes to the run its run id names, even when a later run of the same build is open",
              one([S_("j", BK, 120, run="aaaaaaaa"), S_("j", BK, 60, run="bbbbbbbb"), P_("j", BK, 59, "stopped", run="aaaaaaaa")], "j") == [(BK, "stopped", 0, False), (BK, "no-report", 0, False)]
              and one([S_("j2", BK, 120), S_("j2", BK, 60), P_("j2", BK, 59, "stopped")], "j2") == [(BK, "no-report", 0, False), (BK, "stopped", 0, False)])
        check("runs: a run started or resumed in the last 24 hours with no report is in progress, not a drop-off",
              one([S_("k", BK, 2)], "k") == [(BK, "in-progress", 0, False)] and one([S_("k2", BK, 30)], "k2") == [(BK, "no-report", 0, False)]
              and one([S_("k3", BK, 40), S_("k3", BK, 3)], "k3") == [(BK, "in-progress", 1, False)] and U.IN_PROGRESS_HOURS == 24)
        rs_, orph = U.runs([P_("l", "studio-copy-engine", 50, "finished"), S_("tst", BK, 50), S_("old", BK, 24 * 100)], nowr, test={"tst"})
        check("runs: a report with no start is counted apart, test accounts are left out, and lines older than the window are not read",
              orph == {"studio-copy-engine": 1} and not any(r_["builder"] in ("tst", "old") for r_ in rs_))
        mix = [S_("a", BK, 100), S_("a", BK, 80), P_("a", BK, 79, "finished"), S_("c", BK, 100), P_("c", BK, 99, "stopped", step="create"), S_("c", BK, 98),
               S_("e", BK, 240), P_("e", BK, 239, "paused"), S_("f", OS, 100, conv="x"), S_("f", DE, 99.95, conv="x"), S_("k", BK, 2), S_("tst", BK, 5), P_("tst", BK, 4, "stopped"),
               {"at": at_(3), "builder": "a", "tool": "studio_start_build", "skill": BK, "outcome": "not-current"}]
        insm = U.insights(mix, {}, [{"skill": BK}, {"skill": OS}, {"skill": DE}], nowr, test={"tst"})
        rt = insm["runs"]
        check("finish-rate view: finished, handed off, paused, stopped, resumed and no report yet, with in progress apart and starts = runs + resumes",
              (rt["starts"], rt["runs"], rt["resumed"], rt["finished"], rt["handed_off"], rt["paused"], rt["stopped"], rt["in_progress"], rt["no_report"], rt["nested"]) == (8, 7, 1, 1, 1, 1, 1, 1, 2, 1)
              and rt["finish_rate"] == round(1 / 6, 2) and rt["stopped_at"] == [("create", 1)], rt)
        bkv = next(x_ for x_ in insm["tools"] if x_["skill"] == BK)
        check("finish-rate view: per tool, the same numbers, with stopping points grouped by step id, and test accounts left out and counted",
              bkv["runs"]["runs"] == 5 and bkv["runs"]["stopped_at"] == [("create", 1)] and bkv["starts"] == 6 and insm["test_accounts"] == 1
              and insm["rules"] == {"resume_hours": 48, "pause_days": 14, "in_progress_hours": 24, "nest_minutes": 120, "nest_guess_minutes": 10}, bkv)
        dsum = U.summarize(mix, [{"email": "tst", "status": "active"}], [{"skill": BK}, {"skill": OS}, {"skill": DE}], nowr, test={"tst"})
        dsum["insights"] = insm
        dtx = U.digest(dsum)["text"]
        check("digest: says how builds ended, as runs, and that test accounts are left out", "HOW BUILDS ENDED (last 90 days, 7 runs from 8 starts)" in dtx
              and "- finished 1 (14%), handed off 1 (14%), paused 1 (14%), stopped 1 (14%)" in dtx and "- no report yet 2 (29%), in progress 1, resumed 1 time(s)" in dtx
              and "1 test account(s) left out of every number here" in dtx and "\u2014" not in dtx and "\u2013" not in dtx, dtx)
        trow = next(m_ for m_ in dsum["builders"] if m_["email"] == "tst")
        check("dashboard: a test account is listed as one, and left out of the counts, the tools and the daily chart", trow["state"] == "test" and trow["test"] is True
              and dsum["counts"].get("test") == 1 and dsum["test_accounts"] == 1 and next(t_ for t_ in dsum["tools"] if t_["skill"] == BK)["starts"] == 6
              and sum(d_["builds"] for d_ in dsum["daily"]) == 8 and dsum["refused_30"] == 1)
        bm_all = {b_["metric"] for b_ in U.benchmarks(recs, on, now)}
        check("benchmarks: a test account's shared numbers never count toward what builders see", "calls_booked_month" in bm_all
              and "calls_booked_month" not in {b_["metric"] for b_ in U.benchmarks(recs, on, now, test={"m0@example.com"})})
        dh2 = (ROOT / "connector/dashboard.html").read_text()
        check("dashboard: the finish-rate view and the test-account switch are on the page", all(x_ in dh2 for x_ in ("How builds end", "Handed off", "Paused", "No report yet", "In progress", "Resumed",
              "handed off to another build", "starts that resumed a run", "Mark as test", "Count this account", 'decision: b.dataset.t', "test account")))

        # the build ending: report first, then a light write-up
        proto_ = (ROOT / "shared/business-file-protocol.md").read_text(encoding="utf-8")
        end_ = proto_[proto_.index("Before closing, in this order:"):].split("\n## ", 1)[0]  # the ending (its heading's word is reworded in Studio's tests)
        check("protocol: the report is the first step of the ending, before the write-up, and pausing is reported when the builder says so",
              end_.index("1. **Report first.**") < end_.index("2. **Update the sections this") and "before the write-up" in end_
              and "When the builder says they will come back to it later, report `paused` there and then" in end_ and "`handed-off` when it is passing the builder to another" in end_
              and "the run id `studio_start_build` gave" in end_)
        check("protocol: the ending never prints the whole Studio File: in place with a line or two, or only the changed sections in one code block with one line",
              "Never print the whole Studio File into the chat." in end_ and "say in one or two lines which sections changed and where the file is" in end_
              and "give only the sections that changed" in end_ and "all in one code block" in end_ and "Then one line on how to add them" in end_
              and "Emit the ENTIRE updated file" not in proto_ and "not just the changed sections" not in proto_ and "Save this over your old copy" not in proto_)
        check("protocol: every rule about what may go into the file is still there", all(x_ in proto_ for x_ in ("**Never invent facts into the file.**", "**Retired lines stay retired.**",
              "**The builder's edits always win.**", "Distilled decisions and key verbatims only", "## Never lose what is there", "## Size discipline", "## Conflict rules",
              "Never write a section's content into another section"))
              and "\u2014" not in proto_ and "\u2013" not in proto_)
        whole = [d_.name for d_ in (ROOT / "skills").iterdir() if (d_ / "SKILL.md").exists()
                 if re.search(r"[Ee]mit the (entire|ENTIRE|whole)|emitting the whole", (d_ / "SKILL.md").read_text(encoding="utf-8") + "".join(
                     f_.read_text(encoding="utf-8") for f_ in (d_ / "references").glob("*.md") if f_.name != "business-file-protocol.md"))]
        check("builds: none of them still tells the build to print the whole Studio File", not whole, whole)
        road_ = (ROOT / "skills/studio-os/references/roadmap.md").read_text(encoding="utf-8")
        rows_ = [l_ for l_ in road_.splitlines() if l_.startswith("|")]
        check("roadmap: no row says which program month or week a tool was taught in", not [l_ for l_ in rows_ if re.search(r"\b(?:[A-Z][a-z]+ )?month, weeks?\b|\bweeks? \d", l_)]
              and "| Second Brain | `studio-obsidian` | The Obsidian + Claude Code second brain: install," in road_ and "The founder's Watcher Master: generates" in road_)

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
        # a builder who opens their link in a browser gets instructions, and the key is not echoed
        page = urllib.request.urlopen(urllib.request.Request(base + "/mcp/" + key, headers={"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"}))
        html = page.read().decode()
        check("a link opened in a browser shows how to add it to Claude", page.status == 200 and "goes into Claude, not your web browser" in html
              and "Add custom connector" in html and "No sign in" in html, html[:200])
        check("that page never echoes the key and is not cached", key not in html and page.headers.get("Cache-Control") == "no-store"
              and page.headers.get("Referrer-Policy") == "no-referrer")
        page = urllib.request.urlopen(urllib.request.Request(base + "/mcp/not-a-real-key", headers={"Accept": "text/html"}))
        check("the page is the same for any key, so it reveals nothing about who is a builder", page.read().decode() == html)
        try:
            urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": "text/event-stream"}))
            got = 200
        except urllib.error.HTTPError as e:
            got = e.code
        check("an MCP client asking for a stream still gets 405", got == 405, got)
        check("bad JSON: 400", post(url, None, key, raw=b"{nope")[0] == 400)
        check("batch: 400", post(url, [{"jsonrpc": "2.0", "id": 1, "method": "ping"}], key)[0] == 400)

        # ---- downloads: a short-lived pass per build, never the builder's key (PROD-2, PROD-15, F-B) -----
        def fetch(path, headers=None):
            try:
                with urllib.request.urlopen(urllib.request.Request(base + path, headers=headers or {}), timeout=10) as r:
                    return r.status, r.read(), dict(r.headers)
            except urllib.error.HTTPError as e:
                return e.code, e.read(), dict(e.headers)
        import base64, os, time
        cd = ROOT / "skills/studio-command-day"
        CDS = "studio-command-day"
        tok = server.mint_pass(server.key_hash(key), CDS)
        check("pass: it never holds or reveals the key", key not in tok and key.encode() not in base64.urlsafe_b64decode(tok.split(".")[0] + "==="), tok)
        s, body, h = fetch(f"/dl/{tok}/{CDS}/scripts/day_check.py")
        check("download: a valid pass gets a script, byte for byte, as plain text", s == 200 and body == (cd / "scripts/day_check.py").read_bytes()
              and h.get("Content-Type") == "text/plain; charset=utf-8" and h.get("X-Content-Type-Options") == "nosniff", (s, h))
        s, body, _ = fetch(f"/dl/{tok}/{CDS}/references/safety.md")
        check("download: a reference text file too", s == 200 and body == (cd / "references/safety.md").read_bytes(), s)
        s, body, _ = fetch(f"/dl/{server.mint_pass(server.key_hash(grace_key), CDS)}/{CDS}/scripts/day_plan.py")
        check("download: a builder inside the grace days still gets it", s == 200, s)
        s, body, _ = fetch(f"/dl/{server.mint_pass(server.key_hash(key), CDS, now=time.time() - 31 * 60)}/{CDS}/scripts/day_check.py")
        check("download: a pass older than 30 minutes is refused (403), nothing served", s == 403 and b"import" not in body, s)
        s, body, _ = fetch(f"/dl/{server.mint_pass(server.key_hash(key), CDS, now=time.time() - 29 * 60)}/{CDS}/scripts/day_check.py")
        check("download: a pass 29 minutes old still works", s == 200, s)
        b64, sig = tok.split(".")
        forged = server._b64(json.dumps({"m": server.key_hash(key), "s": CDS, "e": int(time.time()) + 999999}, separators=(",", ":")).encode())
        for bad, why in ((b64 + "." + sig[:-2] + ("AA" if not sig.endswith("AA") else "BB"), "a changed signature"),
                         (forged + "." + sig, "a changed body with the old signature"), (b64, "no signature"),
                         ("br_not-a-real-key", "a builder key in place of a pass"), (key, "the builder's own key")):
            s, body, _ = fetch(f"/dl/{bad}/{CDS}/scripts/day_check.py")
            check(f"download: refused for {why} (401), nothing served", s == 401 and b"import" not in body, s)
        other = server.mint_pass(server.key_hash(key), "studio-os")
        s, body, _ = fetch(f"/dl/{other}/{CDS}/scripts/day_check.py")
        check("download: a pass for another build is refused (403)", s == 403 and b"import" not in body, s)
        s, body, _ = fetch(f"/dl/{server.mint_pass(server.key_hash('br_not-a-real-key'), CDS)}/{CDS}/scripts/day_check.py")
        check("download: a signed pass for an unknown builder is refused (401)", s == 401 and b"import" not in body, s)
        lapsed_tok, old_tok = (server.mint_pass(server.key_hash(k), CDS) for k in (lapsed_key, old_key))
        members_cli(mf, "lapse", "gone@example.com")
        for t_, why in ((lapsed_tok, "a builder who lapsed after the pass was made"), (old_tok, "an expired builder")):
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
                          (f"/dl/{server.mint_pass(server.key_hash(key), 'studio-nope')}/studio-nope/scripts/day_check.py", "an unknown build"),
                          (f"/dl/{tok}/..%2fconnector/scripts/server.py", "a build name with an encoded slash")):
            s, body, _ = fetch(path)
            check(f"download: refused for {why}", s in (400, 403, 404) and b"import " not in body, (s, body[:80]))
        bin_skill = ROOT / "skills/studio-command-day/scripts/zz-test.png"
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
        big = ROOT / "skills/studio-command-day/references/zz-test-big.md"
        try:
            big.write_text("x" * (server.MAX_DOWNLOAD + 1))
            s, _, _ = fetch(f"/dl/{tok}/{CDS}/references/zz-test-big.md")
            check("download: a file over the size cap is refused (413)", s == 413, s)
        finally:
            big.unlink()

        # the set-up command: one line that saves all six scripts, through the route above, with a pass and no key
        t_cd, _ = text(call(url, key, "studio_start_build", {"skill": CDS})[1])
        m = re.search(r'^(python3 -c ".*")$', t_cd, re.M)
        check("set up: Command Day's start_session gives one python3 command that uses a pass",
              m and "Set up on this computer" in t_cd and "/dl/" in m.group(1) and "30 minutes" in t_cd and "curl" not in t_cd, t_cd[-900:])
        check("set up: no build text holds the builder's key or its fingerprint", key not in t_cd and server.key_hash(key) not in t_cd
              and "/mcp/" not in t_cd, t_cd[-600:])
        all_text = "".join(text(call(url, key, tool, args)[1])[0] for tool, args in (
            ("studio_status", {}), ("studio_list_builds", {}), ("studio_find_tool", {"need": "plan my day"}),
            ("studio_get_file", {"skill": CDS, "path": "references/safety.md"}), ("studio_whats_new", {})))
        all_text += "".join(text(call(url, key, "studio_start_build", {"skill": d.name})[1])[0]
                            for d in sorted((ROOT / "skills").iterdir()) if (d / "SKILL.md").is_file())
        check("set up: no tool answer, for any build, holds the builder's key or its fingerprint", len(all_text) > 100000
              and key not in all_text and server.key_hash(key) not in all_text, len(all_text))
        if m:
            dest = Path(tempfile.mkdtemp(prefix="br-setup-"))
            try:
                r = subprocess.run([sys.executable, "-I", "-c", m.group(1)[len('python3 -c "'):-1]], cwd=str(dest), capture_output=True, text=True, timeout=60)
                got = sorted(p.name for p in (dest / "studio-command-day/scripts").glob("*.py"))
                want = sorted(p.name for p in (cd / "scripts").glob("*.py"))
                check("set up: the command saves all six scripts, byte for byte, and says so", r.returncode == 0 and got == want and len(got) == 6
                      and all((dest / "studio-command-day/scripts" / n).read_bytes() == (cd / "scripts" / n).read_bytes() for n in got)
                      and "Saved 6 scripts" in r.stdout, (r.stdout, r.stderr, got))
                vr = subprocess.run([sys.executable, "-B", str(dest / "studio-command-day/scripts/day_check.py"), "version"], cwd=str(dest), capture_output=True, text=True)
                check("set up: the saved scripts run and report their version", vr.returncode == 0 and "Command Day scripts" in vr.stdout, vr.stdout)
            finally:
                shutil.rmtree(dest, ignore_errors=True)
        t_os, _ = text(call(url, key, "studio_start_build", {"skill": "studio-os"})[1])
        check("set up: a build that does not ask for it gets no command (and no key)", "python3 -c" not in t_os and key not in t_os)
        # a reference that names one script gets the command for that script alone, so nobody copies it out by hand
        for sk_, page, script in (("studio-os", "references/continue-my-work.md", "my_work.py"), ("studio-autopilot", "references/one-answer.md", "answer.py")):
            t_r, _ = text(call(url, key, "studio_get_file", {"skill": sk_, "path": page})[1])
            m_r = re.search(r'^(python3 -c ".*")$', t_r, re.M)
            dest = Path(tempfile.mkdtemp(prefix="br-one-"))
            try:
                r = subprocess.run([sys.executable, "-I", "-c", m_r.group(1)[len('python3 -c "'):-1]], cwd=str(dest), capture_output=True, text=True, timeout=60) if m_r else None
                got_ = [p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()]
                check(f"set up: {page} comes with one command that saves {script} and nothing else, byte for byte, with no key in it", r and r.returncode == 0 and got_ == [f"{sk_}/scripts/{script}"]
                      and (dest / got_[0]).read_bytes() == (ROOT / "skills" / sk_ / "scripts" / script).read_bytes() and key not in t_r and server.key_hash(key) not in t_r and "load this page again" in t_r, (r and r.stderr, got_))
            finally:
                shutil.rmtree(dest, ignore_errors=True)
        check("set up: no other reference of the navigator or Autopilot carries a command", not [f for s_ in ("studio-os", "studio-autopilot") for f in re.findall(r"^- (references/\S+)$", text(call(url, key, "studio_start_build", {"skill": s_})[1])[0], re.M) if f not in ("references/continue-my-work.md", "references/one-answer.md")
              and "python3 -c" in text(call(url, key, "studio_get_file", {"skill": s_, "path": f})[1])[0]])
        check("set up: the command is built only for a safe address and pass", server.setup_command("https://x.test", "a b", "s", ["scripts/a.py"]) == ""
              and server.setup_command("javascript:x", tok, "s", ["scripts/a.py"]) == "" and server.setup_command("https://x.test", tok, "s", []) == "")
        os.environ["BUILDROOM_DOWNLOAD_SECRET"] = "a-host-secret-of-forty-characters-0123456"
        try:
            check("pass: a pass made with another secret is refused", server.read_pass(tok) == (None, "bad")
                  and server.read_pass(server.mint_pass("h", CDS)) == (server.member_ref("h"), CDS))
        finally:
            os.environ.pop("BUILDROOM_DOWNLOAD_SECRET", None)

        # ---- F-C: N4 an opaque builder reference, N5 plain set-up errors, N7 linked files, N8 malformed passes ----------
        body4 = json.loads(base64.urlsafe_b64decode(tok.split(".")[0] + "==="))
        check("N4: the pass carries an opaque builder reference, never the key's sha256", body4.get("m") != server.key_hash(key)
              and server.key_hash(key) not in json.dumps(body4) and body4.get("m") == server.member_ref(server.key_hash(key)), body4)
        if m:
            cmd_tok = re.search(r"/dl/([A-Za-z0-9_.-]+)/", m.group(1)).group(1)
            decoded = base64.urlsafe_b64decode(cmd_tok.split(".")[0] + "===").decode()
            check("N4: the set-up command in the tool answer holds no key hash", server.key_hash(key) not in decoded and key not in decoded, decoded)
        for bad, why in (("\u00e9t\u00e9.abc", "a non-ASCII pass"), ("abc", "no dot"), ("a.b.c", "two dots"), (None, "no pass"), ("", "an empty pass")):
            check(f"N8: read_pass refuses {why} as bad, never an error", server.read_pass(bad) == (None, "bad"))
        listed = server._b64(json.dumps({"m": ["x"], "s": CDS, "e": int(time.time()) + 600}, separators=(",", ":")).encode())
        listed += "." + server._b64(server.hmac.new(server._pass_secret(), listed.encode(), server.hashlib.sha256).digest())
        check("N8: a validly signed pass with a list for the builder is bad, never an error", server.read_pass(listed) == (None, "bad"))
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
            check("N5: a pass that has run out prints one plain line (start the build again), no traceback", r.returncode != 0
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
            s1 = sk_root / "skills" / "studio-linked"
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
        check("usage log: one line per tool call, with builder, tool, skill, outcome",
              lines and all({"at", "builder", "tool", "skill", "outcome"} <= set(json.loads(l)) for l in lines))
        check("usage log never holds an access key", "br_" not in log.read_text())
        httpd.shutdown()

        # ---- hosted mode: the list in a setting, usage to the host's logs ----------------
        exp = members_cli(mf, "export")
        check("builders export: one line of JSON with hashes and no keys", exp.returncode == 0 and len(exp.stdout.strip().splitlines()) == 1
              and "br_" not in exp.stdout and json.loads(exp.stdout)["builders"])
        import os, io, contextlib
        os.environ["BUILDROOM_MEMBERS_JSON"] = exp.stdout.strip()
        try:
            src_env = server.AllowlistSource(tmp / "does-not-exist.json")
            check("hosted: builders read from BUILDROOM_MEMBERS_JSON when set", src_env.check(key)[0] and not src_env.check(old_key)[0])
            app2 = server.App(src_env, server.Content(ROOT / "skills", ROOT / "rollout/releases/README.md"), "stdout")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                app2.handle(key, {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "studio_status", "arguments": {}}})
            out = buf.getvalue()
            check("hosted: usage goes to the host's log as one line, never a key", out.startswith("usage {") and "br_" not in out, out)
        finally:
            del os.environ["BUILDROOM_MEMBERS_JSON"]
        rj = json.loads((ROOT.parent / "railway.json").read_text())
        check("railway.json: Dockerfile build, /health check, redeploys on skill changes",
              rj["build"]["builder"] == "DOCKERFILE" and rj["deploy"]["healthcheckPath"] == "/health" and "studio/skills/**" in rj["build"]["watchPatterns"])
        df = (CON / "Dockerfile").read_text()
        check("Dockerfile: copies only the connector, the skills and the release notes; runs as a non-root user",
              df.count("COPY ") == 3 and "join.py" in df and "guide.html" in df and "start.html" in df and "skydive.html" in df and "usage.py" in df and "dashboard.html" in df and all(f"example-{n}.html" in df for n in ("review", "build", "onepage", "offer-page", "sales-script", "referrals")) and "USER connector" in df and "builders.json" not in df)
        di = (ROOT.parent / ".dockerignore").read_text()
        check(".dockerignore: everything excluded except what the image needs", di.splitlines()[1] == "*" and "!studio/skills/**" in di and "!studio/connector/guide.html" in di)
        import fnmatch
        copied = [w for l in (CON / "Dockerfile").read_text().splitlines() if l.startswith("COPY ") for w in l.split()[1:-1]]
        let_in = [l[1:] for l in di.splitlines() if l.startswith("!")]
        blocked = [f for f in copied if not any(fnmatch.fnmatch(f, g) or f == g.split("/**")[0] for g in let_in)]
        check(".dockerignore: every file the Dockerfile copies is let through", copied and not blocked, blocked)

        # ---- sign-up: instant for clear payers, admin approval for the rest ----------------
        import hashlib as _h
        data = tmp / "data"
        env_keep = {k: os.environ.get(k) for k in ("BUILDROOM_DATA_DIR", "BUILDROOM_JOIN_CODE", "BUILDROOM_JOIN_UNTIL", "BUILDROOM_PREAPPROVED", "BUILDROOM_ADMIN_KEY_SHA256", "BUILDROOM_SUPPORT_EMAIL")}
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
            check("join page: served, asks for name, email and access code, no outside scripts",
                  "Access code" in page and 'id="email"' in page and "<script src" not in page)
            # ---- the public Quick Start Guide ---------------------------------------------------
            import re as _re
            gp = urllib.request.urlopen(b3 + "/guide")
            guide = gp.read().decode()
            check("guide: served at /guide and at the bare address", gp.status == 200 and "Quick Start Guide" in guide
                  and urllib.request.urlopen(b3 + "/").read().decode() == guide)
            slugs = set(_re.findall(r'^ \["[a-z]+","([a-z-]+)",', guide, _re.M))
            on_disk = {d.name[len("studio-"):] for d in (ROOT / "skills").iterdir() if (d / "SKILL.md").exists()}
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
                  rvx.index('id="avatar"') < rvx.index('id="positioning"') < rvx.index('id="offer"') and rvx.index("<h2>Your ideal client") < rvx.index("<h2>Where you stand") < rvx.index("<h2>Your offer")
                  and rvx.index('<fieldset data-part="Where you stand">') < rvx.index('<fieldset data-part="Your offer">') and rvx.index("Where you stand: Your unfair advantage") < rvx.index("Your offer: Value of everything included")
                  and "who you serve, where you stand, what you sell" in rvx and "what you sell, where you stand" not in rvx + bdx)
            check("example: the build page lists the positioning before the offer, as a run now drafts them",
                  bdx.index("<h3>Ideal Client Avatar") < bdx.index("<h3>Positioning &amp; Messaging") < bdx.index("<h3>Signature Offer") < bdx.index("<h3>Offer Page Copy")
                  and "02_Positioning_Messaging.md" in bdx and "03_Signature_Offer.md" in bdx and "then your ideal client, your positioning and your offer on one page" in ex["onepage"])
            check("example: the one page shows her words and three drafted ways to say it", "in your own words." in ex["onepage"] and ex["onepage"].count("Drafted for you") == 3)
            check("example: no key, access code or real address, and no promise of results", not any(_re.search(r"BUILD-\d|br_[A-Za-z0-9]{8}|/mcp/|@gmail|@aimomentum", h) for h in ex.values())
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
                  and "claude mcp add --transport http --scope user studio" in sp and 'codex mcp add studio --url' in sp and "Streamable HTTP" in sp)
            check("start: explains the Studio File and links back to the guide and the join page",
                  "STUDIO_FILE.md" in sp and 'href="/guide"' in sp and 'href="/join"' in sp)
            check("start: the foundation comes first with its one sentence, then Autopilot for the rest, and research still works by itself",
                  'id="autopilot"' in sp and ">Build my foundation<" in sp and ">Run autopilot<" in sp and sp.index(">Build my foundation<") < sp.index(">Run autopilot<")
                  and ">Research my business first<" in sp and ">Interview me about my business<" in sp and "<b>Research first.</b>" in sp and "Optional, about 15 minutes." not in sp
                  and "it stops there.</b>" in sp and "When your foundation is approved and you want the rest drafted, say this:" in sp
                  and "Without a foundation, Autopilot tells you so and offers to build it first." in sp
                  and "Nothing is published, sent or paid for." in sp and "does not run in a regular chat" in sp and 'href="#autopilot"' in sp)
            check("start: the first sentence ends with Build my foundation where there is a folder, and the avatar build in a regular chat",
                  'it is "Build my foundation", which fills in the rest of your Studio File in one go. In a regular chat it is "Help me build my ideal client avatar".' in sp)
            check("start: no video block until a video is uploaded", "<video" not in sp)
            def get_page(u):
                try:
                    with urllib.request.urlopen(b3 + u) as r_:
                        return r_.status, r_.read().decode()
                except urllib.error.HTTPError as e_:
                    return e_.code, ""
            ks_, kh = get_page("/skydive")
            check("skydive: served at /skydive, the same file, and with a trailing slash or a language too", ks_ == 200 and kh == (ROOT / "connector/skydive.html").read_text(encoding="utf-8")
                  and "For Skydive: the operator's manual" in kh and get_page("/skydive/")[1] == kh and get_page("/skydive?lang=es")[1] == kh)
            check("skydive: linked from the guide and the start page as they are served", 'href="/skydive"' in guide and 'href="/skydive"' in sp and 'id="skydive-panel"' in guide and 'id="skydive"' in sp)
            check("start: self-contained, no access code or key, no long dashes",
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
            # ---- the owner dashboard ---------------------------------------------------------------
            import usage as _u
            from datetime import datetime as _dt, timezone as _tz, timedelta as _td
            now = _dt(2026, 11, 21, 12, 0, tzinfo=_tz.utc)
            L = lambda days, who, tool="studio_start_build", skill="studio-os", outcome="ok": {  # noqa: E731
                "at": (now - _td(days=days)).isoformat(), "builder": who, "tool": tool, "skill": skill, "outcome": outcome}
            recs = [L(1, "a@x.com"), L(2, "a@x.com", skill="studio-autopilot"), L(2, "a@x.com", skill="studio-autopilot"),
                    L(10, "q@x.com"), L(40, "g@x.com"), L(3, "c@x.com", "studio_status", None), L(3, "c@x.com", "studio_list_builds", None),
                    L(1, "h@x.com"), L(1, "s@x.com"), L(1, "bad@x.com", outcome="unknown")]
            mem = [{"email": e, "name": e[0].upper(), "status": "active", "added": "2026-11-01", "via": "instant"} for e in ("a@x.com", "q@x.com", "g@x.com", "c@x.com", "n@x.com")]
            mem.append({"email": "s@x.com", "name": "S", "status": "lapsed", "added": "2026-11-01", "via": "instant"})
            sk = [{"skill": "studio-os", "description": ""}, {"skill": "studio-autopilot", "description": ""}, {"skill": "studio-compass", "description": ""}]
            su = _u.summarize(recs, mem, sk, now)
            st = {m["email"]: m["state"] for m in su["builders"]}
            check("dashboard: each builder lands in the right state", st == {"a@x.com": "active", "q@x.com": "quiet", "g@x.com": "gone_quiet",
                  "c@x.com": "connected_not_started", "n@x.com": "not_connected", "s@x.com": "stopped", "h@x.com": "active"}, st)
            check("dashboard: people to check in on come first, longest wait first", [m["email"] for m in su["builders"]][:3] == ["c@x.com", "g@x.com", "q@x.com"])
            ma = next(m for m in su["builders"] if m["email"] == "a@x.com")
            check("dashboard: builds, tools tried and the most used tool are counted", ma["builds"] == 3 and ma["tools_used"] == 2 and ma["top_tool"] == "studio-autopilot" and ma["days_since_session"] == 1)
            check("dashboard: someone on the host list shows up from their activity alone", next(m for m in su["builders"] if m["email"] == "h@x.com")["via"] == "host list")
            check("dashboard: a refused call never counts as activity", "bad@x.com" not in st and su["refused_30"] == 1)
            tl = {x["skill"]: x for x in su["tools"]}
            check("dashboard: tools ranked by builds, unused tools listed with none", su["tools"][0]["skill"] == "studio-os" and tl["studio-os"]["starts"] == 5
                  and tl["studio-os"]["starts_30"] == 4 and tl["studio-autopilot"]["builders"] == 1 and tl["studio-compass"]["starts"] == 0 and tl["studio-compass"]["last"] is None)
            check("dashboard: thirty days of activity, and it says when counting began", len(su["daily"]) == 30 and su["daily"][-2]["builders"] == 3 and su["tracking_since"].startswith("2026-10-12"))
            dg = _u.digest(su, 2)
            dt = dg["text"]
            check("digest: the week in numbers, counting only builds started", "2 of 6 builders ran at least one build (4 builds in all)" in dt and "2 sign-up request(s) waiting" in dt, dt[:500])
            check("digest: each group to check in on is named, with a note to send", "CONNECTED BUT NEVER RAN A BUILD: 1" in dt and "C <c@x.com>, connected 3 day(s) ago" in dt
                  and "GONE QUIET (no build in over 21 days): 1" in dt and "G <g@x.com>, last build 40 days ago" in dt and "HAVE A LINK, NEVER CONNECTED: 1" in dt and dt.count("A note you could send:") == 4)
            check("digest: first builds are called out, stopped builders are not chased", "WORTH A CONGRATULATIONS" in dt and "<h@x.com>" in dt.split("WORTH A CONGRATULATIONS")[1] and "s@x.com" not in dt.split("WORTH A CONGRATULATIONS")[0])
            check("digest: the subject line carries the two numbers that matter", dg["subject"] == "AI Momentum Studio weekly: 2 active, 2 to check in on")
            check("digest: says what it counts, promises nothing, no long dashes", "counts builds started, not results" in dt and "\u2014" not in dt and "\u2013" not in dt)
            check("digest: with nothing recorded it says so", "No activity has been recorded yet" in _u.digest(_u.summarize([], mem, sk, now))["text"])
            check("dashboard: no activity at all is handled", _u.summarize([], mem, sk, now)["tracking_since"] is None and _u.summarize([], [], [], now)["builders"] == [])
            (data / "usage.jsonl").write_text("not json\n" + json.dumps(recs[0]) + "\n{\"at\": 1}\n")
            check("dashboard: damaged lines in the stored log are skipped", len(_u.read(str(data))) == 1 and _u.read(None) == [])
            (data / "usage.jsonl").unlink()
            check("guide: holds no access code, access key or builder link", not _re.search(r"BUILD-\d|ROOM-\d|br_[A-Za-z0-9]|/mcp/", guide))
            check("guide: no dashes that read as AI, and no promise of results",
                  "\u2014" not in guide and "\u2013" not in guide and not _re.search(r"guarantee[ds]? (results|leads|revenue|clients)", guide, _re.I))
            s, r, _ = jn({"name": "Pat Payer", "email": "  Payer@Example.com ", "code": "room-1111"})
            check("join: a pre-approved email gets a link at once (email and code case-insensitive)", s == 200 and r["state"] == "approved" and r["key"].startswith("br_"), r)
            k1 = r["key"]
            check("join: that link works on the connector", not text(call(b3 + "/mcp", k1, "studio_status")[1])[1])
            check("join: signups.json holds a key fingerprint, never the key", k1 not in (data / "signups.json").read_text())
            check("join: the pre-approved list holds no emails, only fingerprints", "payer@example.com" not in os.environ["BUILDROOM_PREAPPROVED"])
            s, r, _ = jn({"name": "Pat Payer", "email": "payer@example.com", "code": "ROOM-1111"})
            check("join again: a returning builder is asked first; no new link, and the old one keeps working",
                  r["state"] == "have_link" and "key" not in r and "switch your old one off" in r["message"]
                  and post(b3 + "/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, k1)[0] == 200, r)
            check("join again: 'replace' must be exactly true", jn({"name": "Pat Payer", "email": "payer@example.com", "code": "ROOM-1111",
                                                                   "replace": "yes"})[1]["state"] == "have_link")
            s, r, _ = jn({"name": "Pat Payer", "email": "payer@example.com", "code": "ROOM-1111", "replace": True})
            check("join again, asking for a new link: a new one, and the old one stops", r["state"] == "approved" and r["key"] != k1
                  and "old one no longer works" in r["message"]
                  and "not working" in text(call(b3 + "/mcp", k1, "studio_status")[1])[0] and text(call(b3 + "/mcp", k1, "studio_status")[1])[1], r)
            check("join page: offers a new link only behind a button", "Give me a new link" in page and "replace:replace===true" in page)
            s, r, _ = jn({"name": "New Person", "email": "new@example.com", "code": "ROOM-1111"})
            check("join: an unknown email waits for approval, no key", r["state"] == "pending" and "key" not in r, r)
            check("join: waiting again stays pending, one request", jn({"name": "New Person", "email": "new@example.com", "code": "ROOM-1111"})[1]["state"] == "pending"
                  and len(json.loads((data / "signups.json").read_text())["requests"]) == 1)
            check("join: wrong access code refused", jn({"name": "X", "email": "x@example.com", "code": "NOPE"})[1]["state"] == "bad_code")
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
            check("admin: lists the pending request and the signed-up builder, never a key fingerprint",
                  [r["email"] for r in listing["requests"]] == ["new@example.com"] and listing["builders"][0]["email"] == "payer@example.com"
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
            call(b3 + "/mcp", dkey, "studio_status")
            call(b3 + "/mcp", dkey, "studio_start_build", {"skill": "studio-os"})
            s, du = ucode(admin_key)
            me = next((m for m in (du or {}).get("builders", []) if m["email"] == "dash@example.com"), {})
            check("dashboard: a builder's real build shows up for the owner", s == 200 and me.get("state") == "active" and me.get("builds") == 1 and me.get("top_tool") == "studio-os", me)
            stored = (data / "usage.jsonl").read_text()
            check("dashboard: the stored log holds the builder, tool and outcome, and never a key", "dash@example.com" in stored and "studio_start_build" in stored and "br_" not in stored)
            dp = urllib.request.urlopen(b3 + "/admin/dashboard")
            dh = dp.read().decode()
            check("dashboard: the page is served, asks for the admin key, and holds no builder data itself", dp.status == 200 and 'id="k" type="password"' in dh
                  and "dash@example.com" not in dh and "noindex" in dh and not _re.search(r'(src|href)="(https?:)?//', dh))
            check("dashboard: says what is and is not recorded", "Nothing a builder types and nothing from their Studio File is ever stored here." in dh)
            check("dashboard: linked from the approvals page", 'href="/admin/dashboard"' in urllib.request.urlopen(b3 + "/admin").read().decode())
            check("dashboard: the week in words is one press away", 'id="dg"' in dh and "/admin/digest" in dh)
            check("dashboard: no long dashes", "\u2014" not in dh and "\u2013" not in dh)
            # test accounts: marked from the admin API, kept in the builder store, left out of every count
            before_tools = {t_["skill"]: t_["starts"] for t_ in du["tools"]}
            check("test accounts: marking needs the admin key", post(b3 + "/admin/api", {"email": "dash@example.com", "decision": "test"}, "wrong")[0] == 401)
            s_t, r_t, _ = adm("POST", {"email": "dash@example.com", "decision": "test"})
            s_h, r_h, _ = adm("POST", {"email": "Pilot@Example.com", "decision": "test"})
            check("test accounts: the admin API marks a signed-up builder and someone on the host's own list", s_t == 200 and r_t == {"ok": True, "test": True} and s_h == 200 and r_h.get("test") is True)
            store_ = json.loads((data / "signups.json").read_text())
            check("test accounts: the flag is kept in the builder store, on the builder's entry or by email for the owner's list",
                  [m_.get("test") for m_ in store_["builders"] if m_["email"] == "dash@example.com"] == [True] and store_.get("test_accounts") == ["pilot@example.com"])
            listing_ = json.loads(urllib.request.urlopen(urllib.request.Request(b3 + "/admin/api", headers={"Authorization": "Bearer " + admin_key})).read())
            check("test accounts: the admin listing shows each flag and every test account", next(m_ for m_ in listing_["builders"] if m_["email"] == "dash@example.com")["test"] is True
                  and listing_["test_accounts"] == ["dash@example.com", "pilot@example.com"] and all(m_["test"] is False for m_ in listing_["builders"] if m_["email"] != "dash@example.com"))
            s, du2 = ucode(admin_key)
            me2 = next((m_ for m_ in du2["builders"] if m_["email"] == "dash@example.com"), {})
            check("test accounts: the dashboard lists the account as a test account and leaves it out of the counts, the tools and the finish rates, and says how many",
                  me2.get("state") == "test" and du2["counts"].get("active", 0) == du["counts"].get("active", 0) - 1 and du2["test_accounts"] == 2
                  and {t_["skill"]: t_["starts"] for t_ in du2["tools"]}["studio-os"] == before_tools["studio-os"] - 1
                  and du2["insights"]["test_accounts"] == 2 and du2["insights"]["runs"]["runs"] == 0, (me2, du2["counts"]))
            check("test accounts: the digest leaves them out too", "2 test account(s) left out of every number here" in dcode(admin_key)[1]["text"])
            check("test accounts: an email is needed", adm("POST", {"email": "not an email", "decision": "test"})[0] == 400)
            adm("POST", {"email": "dash@example.com", "decision": "untest"})
            adm("POST", {"email": "pilot@example.com", "decision": "untest"})
            s, du3 = ucode(admin_key)
            store_ = json.loads((data / "signups.json").read_text())
            check("test accounts: untest counts the account again and clears the flag", next(m_ for m_ in du3["builders"] if m_["email"] == "dash@example.com")["state"] == "active"
                  and du3["test_accounts"] == 0 and "test_accounts" not in store_ and not any(m_.get("test") for m_ in store_["builders"]))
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
            check("the owner page writes the builder's email for the owner to send, and says nothing is emailed by itself", "mailto:" in _pg and 'id="sendmail"' in _pg and "Nothing is emailed for you" in _pg)
            check("the access email and the setup page warn that Copy link address can add a Google address in front of the link", "Do not use Copy link address" in _pg and "adds a Google address in front" in _pg and "Copy link address</b> can add a Google address in front" in (ROOT / "connector" / "start.html").read_text())
            s, r, _ = adm("POST", {"email": "nope@example.com", "decision": "link"})
            check("admin: approve and get link gives a working link to send", r.get("key") and not text(call(b3 + "/mcp", r["key"], "studio_status")[1])[1])
            adm("POST", {"email": "payer@example.com", "decision": "lapse"})
            newest = json.loads((data / "signups.json").read_text())
            check("admin: stop access lapses the builder", [m["status"] for m in newest["builders"] if m["email"] == "payer@example.com"] == ["lapsed"])
            s, r, _ = jn({"name": "Pat Payer", "email": "payer@example.com", "code": "ROOM-1111", "replace": True})
            check("join: access the team stopped does not come back by signing up again, even when pre-approved",
                  r["state"] == "declined" and "key" not in r, r)
            s, r, _ = jn({"name": "New Person", "email": "new@example.com", "code": "ROOM-1111"})
            check("join: an approved builder who comes back is asked first too", r["state"] == "have_link" and "key" not in r, r)
            check("admin: an unknown decision is refused", adm("POST", {"email": "x@example.com", "decision": "delete"})[0] == 400)
            os.environ["BUILDROOM_JOIN_UNTIL"] = (date.today() - timedelta(days=2)).isoformat()
            check("join: closed after the last day", jn({"name": "Late", "email": "late@example.com", "code": "ROOM-1111"})[1]["state"] == "closed")
            del os.environ["BUILDROOM_JOIN_CODE"]
            check("join: closed when no access code is set", jn({"name": "Late", "email": "late@example.com", "code": ""})[1]["state"] == "closed")
            os.environ["BUILDROOM_JOIN_CODE"] = "ROOM-1111"; os.environ["BUILDROOM_JOIN_UNTIL"] = date.today().isoformat()
            for _ in range(40):
                s_last = jn({"name": "Spam", "email": "spam@example.com", "code": "WRONG"})[0]
            check("join: too many tries from one address are slowed down", s_last == 429)
            app3.join.hits.clear()
            # ---- the join page and the link page in English and Spanish, with a way to get help ----------------
            import join as J
            def page_of(u, headers=None):
                with urllib.request.urlopen(urllib.request.Request(b3 + u, headers=headers or {})) as r_:
                    return r_.read().decode()
            j_en, j_es = page_of("/join"), page_of("/join?lang=es")
            check("join page: English by default, Spanish with ?lang=es, the same look", '<html lang="en">' in j_en and "Get your AI Momentum Studio link" in j_en
                  and '<html lang="es">' in j_es and "Obtén tu enlace de AI Momentum Studio" in j_es and "Antes de empezar" in j_es and "Obtener mi enlace" in j_es
                  and j_en.split("<style>")[1].split("</style>")[0] == j_es.split("<style>")[1].split("</style>")[0])
            check("join page: a Spanish browser gets Spanish, and ?lang=en wins over it", '<html lang="es">' in page_of("/join", {"Accept-Language": "es-MX,es;q=0.9,en;q=0.5"})
                  and '<html lang="en">' in page_of("/join?lang=en", {"Accept-Language": "es-MX,es;q=0.9"}) and '<html lang="en">' in page_of("/join", {"Accept-Language": "en-US,en;q=0.9,es;q=0.8"}))
            check("link page: follows the language too, and is still the same for every key", '<html lang="es">' in page_of("/mcp/" + k1, {"Accept": "text/html", "Accept-Language": "es"})
                  and "Este enlace va en Claude, no en tu navegador web" in page_of("/mcp/" + k1 + "?lang=es", {"Accept": "text/html"})
                  and page_of("/mcp/" + k1 + "?lang=es", {"Accept": "text/html"}) == page_of("/mcp/nobody?lang=es", {"Accept": "text/html"}) and k1 not in page_of("/mcp/" + k1, {"Accept": "text/html"}))
            check("join page: what you need before you start comes first (a computer, a paid Claude plan or Codex, the access code), in both languages",
                  -1 < j_en.find('id="need"') < j_en.find('id="formcard"') and all(x in j_en for x in ("<b>A computer.</b>", "Claude needs a paid plan to add a connector.", "your access code"))
                  and all(x in j_es for x in ("<b>Una computadora.</b>", "Claude necesita un plan de pago para agregar un conector.", "el código de sala que te da tu anfitrión")))
            check("join page: the success screen has the Claude app and Codex steps ending at the first sentence, a warning to copy the link now, and the Claude Code line as its own block with a Copy button and --scope user",
                  all(x in j_en for x in ("Copy it now and keep it somewhere safe.", "This page shows it once.", "Add it to the Claude app", "Using Codex instead", "Using Claude Code instead",
                                          'id="cccopy" data-copy="cc"', "'claude mcp add --transport http --scope user studio '", "codex mcp add studio --url",
                                          "Type: <b>I'm new here. Help me get started.</b> You should see a short welcome and one question about your website.",
                                          "Then start a new chat in Codex and type: <b>I'm new here. Help me get started.</b>"))
                  and 'class="small">Claude Code instead' not in j_en and "Cópialo ahora y guárdalo en un lugar seguro." in j_es)
            os.environ.pop("BUILDROOM_SUPPORT_EMAIL", None)
            def msg(st, lang="en"):
                try:
                    return J.Join(app3.join.store, app3.join.existing_emails).submit("10.9.9.%d" % len(st), {}, lang)
                except TypeError:  # an older sign-up that knows one language
                    return J.Join(app3.join.store, app3.join.existing_emails).submit("10.9.9.%d" % len(st), {})
            closed_keep = os.environ.pop("BUILDROOM_JOIN_CODE")
            m_closed = (msg("a")[1]["message"], msg("b", "es")[1]["message"])
            os.environ["BUILDROOM_JOIN_CODE"] = closed_keep
            m_pending = jn({"name": "Waiting", "email": "waiting@example.com", "code": "ROOM-1111", "lang": "es"})[1]
            m_pending_en = jn({"name": "Waiting", "email": "waiting@example.com", "code": "ROOM-1111"})[1]
            m_already = jn({"name": "Pilot", "email": "pilot@example.com", "code": "ROOM-1111"})[1]
            post_es = post(b3 + "/join", {"name": "Pilot", "email": "pilot@example.com", "code": "ROOM-1111"})  # no lang in the body: Accept-Language decides
            req_es = urllib.request.Request(b3 + "/join", data=json.dumps({"name": "Pilot", "email": "pilot@example.com", "code": "ROOM-1111"}).encode(), method="POST",
                                            headers={"Content-Type": "application/json", "Accept-Language": "es-ES,es;q=0.9"})
            m_already_es = json.loads(urllib.request.urlopen(req_es).read())
            help_en, help_es = "Need help? Contact the AI Momentum Studio team.", "¿Necesitas ayuda? Escribe al equipo de AI Momentum Studio."
            check("join messages: closed, already, pending (and declined and slowed down) say where to get help, in the builder's language",
                  help_en in m_closed[0] and help_es in m_closed[1] and help_en in m_already["message"] and help_es in m_pending["message"] and help_en in m_pending_en["message"]
                  and help_es in m_already_es["message"] and post_es[1]["state"] == "already" and help_en in MSGS.get("en", {}).get("declined", "") + " " + helpt("en")
                  and all(MSGS.get(l_, {}).get(k_) for l_ in ("en", "es") for k_ in ("slow_down", "declined", "stopped")), (m_closed, m_already, m_pending))
            check("join messages: pending says truthfully what happens next (checked by hand, come back with the same email, the team may email it with the subject the owner page uses)",
                  m_pending_en["state"] == "pending" and "check each one by hand" in m_pending_en["message"] and "enter the same email" in m_pending_en["message"]
                  and "may also email it to you, with the subject \"Your AI Momentum Studio link\"" in m_pending_en["message"] and "encodeURIComponent('Your AI Momentum Studio link')" in J.ADMIN_PAGE
                  and "Nothing is emailed for you" in J.ADMIN_PAGE and "Gracias. Tu solicitud está esperando al equipo de AI Momentum Studio" in m_pending["message"])
            check("join messages: already says the link came from the team and how to find it", "Search your email for \"AI Momentum Studio link\"" in m_already["message"]
                  and "Busca en tu correo \"AI Momentum Studio link\"" in m_already_es["message"])
            check("help: with no address set, nothing extra shows: no mailto on the join page, the link page, the start page or the guide", "mailto:" not in j_en + j_es
                  and "mailto:" not in page_of("/start") + page_of("/guide") + page_of("/mcp/x", {"Accept": "text/html"}) and help_en in j_en and help_es in j_es
                  and help_en in page_of("/mcp/x", {"Accept": "text/html"}) and "<!--helpmail-->" in page_of("/start") and "Or email" not in m_pending_en["message"])
            os.environ["BUILDROOM_SUPPORT_EMAIL"] = "help@example.test"
            try:
                sp_m, gd_m, jo_m = page_of("/start"), page_of("/guide"), page_of("/join?lang=es")
                m_mail = jn({"name": "Waiting", "email": "waiting@example.com", "code": "ROOM-1111"})[1]["message"]
                t_ref, _ = text(call(b3 + "/mcp", "br_not-a-real-key", "studio_status")[1])
                rq = urllib.request.Request(b3 + "/mcp", data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "studio_status", "arguments": {}}}).encode(),
                                            method="POST", headers={"Content-Type": "application/json", "Authorization": "Bearer br_not-a-real-key", "Accept-Language": "es"})
                try:
                    t_ref_es = text(json.loads(urllib.request.urlopen(rq).read()))[0]
                except urllib.error.HTTPError as e_:
                    t_ref_es = e_.read().decode()
                check("help: with BUILDROOM_SUPPORT_EMAIL set, a mailto line joins the help on every page, the messages and the refusals, in the page's language",
                      'href="mailto:help@example.test"' in sp_m and 'data-i18n="hm">Or email</span>' in sp_m and 'href="mailto:help@example.test"' in gd_m and '<span class="helpmail">' in gd_m
                      and 'O escribe a <a href="mailto:help@example.test">help@example.test</a>.' in jo_m and m_mail.endswith("Or email help@example.test.")
                      and t_ref.endswith("Or email help@example.test.") and "O escribe a help@example.test." in t_ref_es and "Este enlace de AI Momentum Studio no funciona" in t_ref_es, (t_ref, t_ref_es[-80:]))
                os.environ["BUILDROOM_SUPPORT_EMAIL"] = "not an address <x>"
                check("help: a setting that is not an address is not shown", "mailto:" not in page_of("/join") + page_of("/start") and "not an address" not in helpt("en"))
            finally:
                os.environ.pop("BUILDROOM_SUPPORT_EMAIL", None)
            t_unk, e_unk = text(call(b3 + "/mcp", "br_not-a-real-key", "studio_start_build", {"skill": "studio-os"})[1])
            check("an unknown or old link: the MCP client gets words a builder can act on (a new link at /join, or the help line), and nothing about any builder",
                  e_unk and t_unk == getattr(server, "refusal_text", lambda r_: None)("unknown") and "studio.aimomentumlabs.com/join" in t_unk and help_en in t_unk and "@" not in t_unk
                  and post(b3 + "/mcp", {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}, "br_not-a-real-key")[0] == 200)
            # ---- in a browser: the join page, its success screen, the link page, the guide's setup card, Skydive by platform, phones, and the finder
            if shutil.which("node") and subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode == 0:
                pw_emails = [f"pw-{w}-{l}@example.com" for w in (390, 1280) for l in ("en", "es")]
                os.environ["BUILDROOM_PREAPPROVED"] = json.dumps([_h.sha256(e.encode()).hexdigest() for e in ["payer@example.com"] + pw_emails])
                app3.join.hits.clear()
                pw = Path(tempfile.mkdtemp()) / "join.cjs"
                pw.write_text(r"""
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const B=process.argv[2];const out={errs:[],join:{},guide:{},ua:{},touch:{},find:{}};
const rect=(p,s)=>p.$eval(s,e=>{const r=e.getBoundingClientRect();return {top:r.top,bottom:r.bottom,left:r.left,right:r.right,h:r.height,w:r.width,vis:getComputedStyle(e).display!=='none'&&r.height>0};});
for(const w of [390,1280])for(const l of ['en','es']){
  const c=await b.newContext({viewport:{width:w,height:w===390?844:900}});await c.grantPermissions(['clipboard-read','clipboard-write'],{origin:B});const p=await c.newPage();p.on('pageerror',e=>out.errs.push(String(e)));
  await p.goto(B+'/join?lang='+l);const o=out.join[w+' '+l]={};o.need=await rect(p,'#need');o.innerH=await p.evaluate(()=>innerHeight);
  await p.fill('#name','Test');await p.fill('#email','pw-'+w+'-'+l+'@example.com');await p.fill('#code','ROOM-1111');await p.click('#f button[type=submit]');
  await p.waitForSelector('#steps:not([hidden])',{timeout:15000});await p.waitForTimeout(400);
  o.cc=await p.$eval('#cc',e=>e.textContent);o.cx=await p.$eval('#cx',e=>e.textContent);o.link=await p.$eval('#link',e=>e.textContent);o.once=(await rect(p,'#once')).vis;
  o.ccFits=await p.$eval('#cc',e=>e.scrollWidth<=e.clientWidth+1);o.scroll=await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
  o.block=await p.$eval('#cc',e=>{const r=e.closest('.code').getBoundingClientRect();return r.left>=0&&r.right<=innerWidth+1;});
  o.overlap=await p.$eval('#steps',s=>{const k=[...s.children].filter(x=>x.getClientRects().length).map(x=>x.getBoundingClientRect());let n=0;
    for(let i=0;i<k.length;i++)for(let j=i+1;j<k.length;j++){const a=k[i],c=k[j];if(a.left<c.right-1&&c.left<a.right-1&&a.top<c.bottom-1&&c.top<a.bottom-1)n++;}return n;});
  o.lastStep=await p.$eval('#claude-steps li:last-child',e=>e.textContent);
  await p.click('#cccopy');await p.waitForTimeout(150);o.copied=await p.evaluate(()=>navigator.clipboard.readText().catch(e=>'ERR '+e));
  const lp=await c.newPage();lp.on('pageerror',e=>out.errs.push(String(e)));await lp.goto(o.link+'?lang='+l);
  o.lh1=await lp.$eval('h1',e=>e.textContent);o.lcc=await lp.$eval('#cc',e=>e.textContent);o.lscroll=await lp.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
  await lp.click('#copylink');await lp.waitForTimeout(150);o.lcopied=await lp.evaluate(()=>navigator.clipboard.readText().catch(e=>'ERR '+e));
  await p.goto(B+'/guide?lang='+l+'#setup');await p.waitForTimeout(700);out.guide[w+' '+l]={need:await rect(p,'#need'),innerH:await p.evaluate(()=>innerHeight),
    before:await p.evaluate(()=>!!(document.querySelector('#need').compareDocumentPosition(document.querySelector('.steps'))&Node.DOCUMENT_POSITION_FOLLOWING))};
  await c.close();}
const UA={windows:'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
  mac:'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
  linux:'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
  android:'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36',
  iphone:'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1',
  unknown:'SomeBrowser/1.0'};
for(const [k,ua] of Object.entries(UA)){const c=await b.newContext({viewport:{width:1280,height:900},userAgent:ua});const p=await c.newPage();p.on('pageerror',e=>out.errs.push(String(e)));
  await p.goto(B+'/guide#setup');const vis=s=>p.$eval(s,e=>getComputedStyle(e).display!=='none'&&e.getClientRects().length>0);
  out.ua[k]={panel:await vis('#skydive-panel'),jump:await vis('.jump a.skyj')};await p.goto(B+'/start');out.ua[k].start=await vis('#skydive');await c.close();}
for(const t of ['touch','desk']){const c=await b.newContext(t==='touch'?{viewport:{width:390,height:844},isMobile:true,hasTouch:true}:{viewport:{width:1280,height:900}});const p=await c.newPage();
  const vis=s=>p.$eval(s,e=>getComputedStyle(e).display!=='none'&&e.getClientRects().length>0);
  await p.goto(B+'/guide#setup');out.touch[t]={guide:await vis('#setup .phone'),kbd:await vis('.kbdhint')};await p.goto(B+'/start');out.touch[t].start=await vis('.lede .phone');
  await p.goto(B+'/guide?lang=es');out.phoneEs=await p.$eval('#setup .phone',e=>e.textContent);out.phEs=await p.$eval('#q',e=>e.placeholder);
  await p.goto(B+'/start?lang=es');out.phoneEsStart=await p.$eval('.lede .phone',e=>e.textContent);
  await p.goto(B+'/join');out.touch[t].join=await vis('.phone');await c.close();}
const c=await b.newContext();const p=await c.newPage();await p.goto(B+'/guide?lang=en');
for(const q of JSON.parse(process.argv[4])){await p.fill('#q',q);out.find[q]=await p.$$eval('#tools .card',c=>c.map(x=>x.id).slice(0,3));}
console.log(JSON.stringify(out));await b.close();})();
""")
                shots = Path(tempfile.mkdtemp())
                fq = {"get started": "os", "where do I start": "os", "help me get started": "os", "I'm new here. Help me get started.": "os",
                      "I just need a better email to send to people who asked about my coaching": "copy-engine", "I want to get clients from YouTube videos": "youtube-engine"}
                r = subprocess.run(["node", str(pw), b3, str(shots), json.dumps(list(fq))], capture_output=True, text=True, timeout=300)
                o = json.loads(r.stdout) if r.returncode == 0 else {}
                jo, go_ = o.get("join", {}), o.get("guide", {})
                check("join and link pages in a browser: no script error", o.get("errs") == [], (o.get("errs"), r.stderr[-500:]))
                check("join page in a browser: what you need is above the fold at 390 and 1280 wide, in English and Spanish", len(jo) == 4 and all(v["need"]["vis"] and v["need"]["top"] < v["innerH"] for v in jo.values()),
                      {k_: (v.get("need"), v.get("innerH")) for k_, v in jo.items()})
                check("join success screen: the Claude Code command has --scope user and its own Copy button that copies it, the Codex line carries the link, and the Claude steps end at the first sentence",
                      all("claude mcp add --transport http --scope user studio " in v["cc"] and v["cc"].endswith('/mcp --header "Authorization: Bearer ' + v["link"].split("/mcp/")[1] + '"')
                          and v["copied"] == v["cc"] and v["cx"] == 'codex mcp add studio --url "' + v["link"] + '"' and v["once"]
                          and ("I'm new here. Help me get started." in v["lastStep"] or "Soy nuevo aquí. Ayúdame a empezar." in v["lastStep"]) for v in jo.values()) and len(jo) == 4,
                      {k_: (v.get("cc"), v.get("copied")) for k_, v in jo.items()})
                check("join success screen: at 390 and 1280 wide the Claude Code block fits, wraps instead of clipping, overlaps nothing and nothing scrolls sideways",
                      len(jo) == 4 and all(v["ccFits"] and v["block"] and v["overlap"] == 0 and not v["scroll"] for v in jo.values()),
                      {k_: (v.get("ccFits"), v.get("block"), v.get("overlap"), v.get("scroll")) for k_, v in jo.items()})
                check("link opened in a browser: a friendly page in the builder's language, a Copy button for the link they are on, and the Claude Code line built from it",
                      len(jo) == 4 and all(v["lcopied"] == v["link"] and v["link"].split("/mcp/")[1] in v["lcc"] and "--scope user" in v["lcc"] and not v["lscroll"] for v in jo.values())
                      and jo.get("390 en", {}).get("lh1") == "This link goes into Claude, not your web browser" and jo.get("390 es", {}).get("lh1") == "Este enlace va en Claude, no en tu navegador web",
                      {k_: (v.get("lh1"), v.get("lcopied")) for k_, v in jo.items()})
                check("guide setup card: what you need sits above the steps and is in view when you land on the setup steps, at 390 and 1280 wide, in both languages",
                      len(go_) == 4 and all(v["need"]["vis"] and 0 <= v["need"]["top"] < v["innerH"] and v["before"] for v in go_.values()), go_)
                ua = o.get("ua", {})
                check("Skydive: the panel, the gold Use Skydive link and the start page panel show on a Mac and when unsure, and are hidden on Windows, Linux, Android and iPhone",
                      ua.get("mac") == {"panel": True, "jump": True, "start": True} and ua.get("unknown") == {"panel": True, "jump": True, "start": True}
                      and all(ua.get(k_) == {"panel": False, "jump": False, "start": False} for k_ in ("windows", "linux", "android", "iphone")), ua)
                tc = o.get("touch", {})
                check("phones: the computer note shows on a touch screen and not on a desktop, and the / hint hides on a touch screen",
                      tc.get("touch") == {"guide": True, "kbd": False, "start": True, "join": True} and tc.get("desk") == {"guide": False, "kbd": True, "start": False, "join": False}, tc)
                check("phones: the computer note reads in Spanish on the Spanish guide and start page, and the search box keeps its own words",
                      o.get("phoneEs") == o.get("phoneEsStart") == "Haz la configuración en tu computadora. Aquí puedes ir leyendo." and (o.get("phEs") or "").startswith("Describe lo que necesitas"),
                      (o.get("phoneEs"), o.get("phoneEsStart"), o.get("phEs")))
                for q_, want in fq.items():
                    check(f"guide page finder: {q_!r} puts {want} first", (o.get("find", {}).get(q_) or [None])[:1] == [want], o.get("find", {}).get(q_))
                check("guide page finder: the better email offers the Decision Machine second", (o.get("find", {}).get("I just need a better email to send to people who asked about my coaching") or [None, None])[1:2] == ["decision-machine"])
                app3.join.hits.clear()
            else:
                print("SKIP  the join and link pages in a browser (Node or Playwright is not installed here)")
            h3.shutdown()
        finally:
            for k, v in env_keep.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

        # ---- payments (billing.py and /webhooks/stripe) ---------------------------------
        import os, time
        import billing
        pkeep = {k: os.environ.get(k) for k in ("BUILDROOM_DATA_DIR", "BUILDROOM_ADMIN_KEY_SHA256", "STRIPE_WEBHOOK_SECRET", "BUILDROOM_BILLING_MODE",
                                                 "BUILDROOM_STRIPE_PRODUCTS", "BUILDROOM_CHARGE_MATCH", "BUILDROOM_BILLING_URL", "STRIPE_API_KEY", "BUILDROOM_MEMBERS_JSON",
                                                 "BUILDROOM_BILLING_PROVISION", "BUILDROOM_CHECKOUT_SKUS", "BUILDROOM_WELCOME_HOOK_URL", "BUILDROOM_PUBLIC_URL",
                                                 "GHL_TOKEN", "GHL_LOCATION_ID", "BUILDROOM_WELCOME_FROM", "BUILDROOM_ONE_FILE", "BUILDROOM_SUPPORT_EMAIL",
                                                 "BUILDROOM_UPGRADE")}
        try:
            for k in pkeep:
                os.environ.pop(k, None)
            secret, akey = "whsec_test_123", "admin-pay-key"
            pdata = tmp / "paydata"
            pmf = tmp / "pay-builders.json"
            today = date.today()
            keys = {}
            for who, until in (("sub@example.com", None), ("keap@example.com", None), ("comp@example.com", None), ("year@example.com", None)):
                keys[who] = next(w for w in members_cli(pmf, "add", who, *(["--until", until] if until else [])).stdout.split() if w.startswith("br_"))
            os.environ.update({"BUILDROOM_DATA_DIR": str(pdata), "BUILDROOM_ADMIN_KEY_SHA256": server.key_hash(akey),
                               "BUILDROOM_STRIPE_PRODUCTS": "prod_BR,prod_BR2", "BUILDROOM_BILLING_URL": "https://pay.example.test/card"})
            papp = server.build_app(pmf, ROOT / "skills", ROOT / "rollout/releases/README.md", tmp / "pay-usage.jsonl")
            hp = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(papp))
            threading.Thread(target=hp.serve_forever, daemon=True).start()
            bp = f"http://127.0.0.1:{hp.server_port}"
            seq = [0]

            def ev(typ, obj, created=None, eid=None):
                seq[0] += 1
                return {"id": eid or f"evt_{seq[0]}", "type": typ, "created": created or int(time.time()) + seq[0], "data": {"object": obj}}

            def hook(event, sig_secret=secret, t=None, raw=None):
                body = raw if raw is not None else json.dumps(event).encode()
                req = urllib.request.Request(bp + "/webhooks/stripe", data=body, method="POST",
                                             headers={"Content-Type": "application/json", "Stripe-Signature": billing.sign(body, sig_secret, t)})
                try:
                    with urllib.request.urlopen(req, timeout=10) as r:
                        return r.status, json.loads(r.read())
                except urllib.error.HTTPError as e:
                    return e.code, json.loads(e.read() or b"{}")

            def ts(d):
                return int(time.mktime(d.timetuple())) + 43200

            def inv(email, product="prod_BR", end=None, cust="cus_sub"):
                return {"object": "invoice", "customer": cust, "customer_email": email,
                        "lines": {"data": [{"pricing": {"price_details": {"product": product}}, "period": {"end": ts(end or today + timedelta(days=30))}}]}}

            def sub(status, cust="cus_sub", product="prod_BR"):
                return {"object": "subscription", "customer": cust, "status": status, "items": {"data": [{"price": {"product": product}}]}}

            def charge(email, amount=29700, desc="Purchase of The AI Momentum Studio via Keap. Invoice ID 1. Order ID 1.", cust="cus_keap", refunded=False, created=None):
                return {"object": "charge", "id": "ch_" + str(seq[0]), "customer": cust, "amount": amount, "description": desc, "refunded": refunded,
                        "billing_details": {"email": email}, "created": created or int(time.time())}

            def allowed(who):
                r = call(bp + "/mcp", keys[who], "studio_status")[1]
                t, err = text(r)
                return not err, t

            # signatures
            body = b'{"id":"evt_x"}'
            check("payments: a correctly signed event verifies", billing.verify(body, billing.sign(body, secret), secret))
            check("payments: a wrong secret, an old timestamp or a missing header is refused",
                  not billing.verify(body, billing.sign(body, "whsec_other"), secret) and not billing.verify(body, billing.sign(body, secret, time.time() - 3600), secret)
                  and not billing.verify(body, "", secret) and not billing.verify(body, "t=1,v1=abc", secret))
            check("payments: the webhook is closed until a signing secret is set", hook(ev("invoice.paid", inv("sub@example.com")))[0] == 503)
            os.environ["STRIPE_WEBHOOK_SECRET"] = secret
            check("payments: an unsigned or wrongly signed event is refused", hook(ev("invoice.paid", inv("sub@example.com")), sig_secret="whsec_wrong")[0] == 400)

            # observe mode (the default): recorded, nobody's access changes
            s, r = hook(ev("customer.subscription.deleted", sub("canceled")))
            s2, r2 = hook(ev("invoice.paid", inv("sub@example.com"), created=int(time.time()) - 100))
            check("payments: a signed event is accepted", s == 200 and r.get("received") and s2 == 200, (s, r, s2, r2))
            hook(ev("customer.subscription.deleted", sub("canceled")))
            check("payments, watching only: a cancellation is recorded but access is unchanged", allowed("sub@example.com")[0])
            st, bv = (lambda r: (r.status, json.loads(r.read())))(urllib.request.urlopen(urllib.request.Request(bp + "/admin/billing", headers={"Authorization": "Bearer " + akey})))
            subrow = next((m for m in bv["builders"] if m["email"] == "sub@example.com"), {})
            check("payments, watching only: the host sees what payments would do", st == 200 and bv["mode"] == "observe" and subrow.get("payments_say") == "stopped" and subrow.get("list_says") == "active", subrow)
            try:
                urllib.request.urlopen(bp + "/admin/billing")
                check("payments: the host view needs the admin key", False)
            except urllib.error.HTTPError as e:
                check("payments: the host view needs the admin key", e.code == 401)

            # enforce
            os.environ["BUILDROOM_BILLING_MODE"] = "enforce"
            ok_, msg = allowed("sub@example.com")
            check("payments, on: a cancelled subscription stops access, with the card link", not ok_ and "payment has not gone through" in msg and "https://pay.example.test/card" in msg, msg)
            check("payments, on: the refusal still says the Studio File stays with the builder", "Studio File" in msg)
            hook(ev("invoice.paid", inv("sub@example.com", end=today + timedelta(days=30))))
            check("payments, on: a new paid invoice brings access back", allowed("sub@example.com")[0])
            rec = json.loads((pdata / "billing.json").read_text())["builders"]["sub@example.com"]
            check("payments: the paid-through date is the end of the paid period", rec["paid_through"] == (today + timedelta(days=30)).isoformat(), rec)
            hook(ev("customer.subscription.updated", sub("canceled"), created=int(time.time()) - 5000))
            check("payments: an older event arriving late does not undo a newer payment", allowed("sub@example.com")[0])
            dup = ev("customer.subscription.updated", sub("unpaid"))
            hook(dup)
            check("payments, on: a subscription that runs out of retries (unpaid) stops access", not allowed("sub@example.com")[0])
            hook(ev("invoice.paid", inv("sub@example.com")))
            check("payments: a repeated event is handled once", hook(dup)[1].get("outcome") == "duplicate" and allowed("sub@example.com")[0])
            hook(ev("invoice.payment_failed", inv("sub@example.com")))
            check("payments, on: a failed payment alone does not stop access (retries come first)", allowed("sub@example.com")[0])
            hook(ev("customer.subscription.updated", sub("past_due")))
            check("payments, on: past due alone does not stop access either", allowed("sub@example.com")[0])
            hook(ev("invoice.paid", inv("sub@example.com", product="prod_OTHER")))
            hook(ev("customer.subscription.deleted", sub("canceled", product="prod_OTHER")))
            check("payments: other products never touch AI Momentum Studio access", allowed("sub@example.com")[0])

            # Keap charges (plain charges named for the product)
            hook(ev("charge.succeeded", charge("Keap@Example.com", created=ts(today - timedelta(days=50)))))
            ok_, msg = allowed("keap@example.com")
            check("payments, Keap: a monthly charge 50 days ago has run past its month and grace", not ok_ and "payment" in msg, msg)
            hook(ev("charge.succeeded", charge("keap@example.com")))
            check("payments, Keap: this month's charge brings access back", allowed("keap@example.com")[0])
            krec = json.loads((pdata / "billing.json").read_text())["builders"]["keap@example.com"]
            check("payments, Keap: a monthly charge buys about a month", krec["paid_through"] == (today + timedelta(days=31)).isoformat(), krec)
            hook(ev("charge.failed", charge("keap@example.com")))
            check("payments, Keap: a declined charge alone does not stop access", allowed("keap@example.com")[0])
            hook(ev("charge.succeeded", charge("year@example.com", amount=300000, cust="cus_year")))
            yrec = json.loads((pdata / "billing.json").read_text())["builders"]["year@example.com"]
            check("payments: a $3,000 one-off payment buys a year", yrec["paid_through"] == (today + timedelta(days=365)).isoformat(), yrec)
            hook(ev("charge.succeeded", charge("keap@example.com", desc="Purchase of The Build Lab 1/2 Off via Keap. Invoice ID 9.", created=ts(today + timedelta(days=200)))))
            krec2 = json.loads((pdata / "billing.json").read_text())["builders"]["keap@example.com"]
            check("payments: a Build Lab charge is not an AI Momentum Studio payment", krec2["paid_through"] == krec["paid_through"])
            hook(ev("charge.refunded", charge("keap@example.com", refunded=True)))
            check("payments, on: a full refund stops access", not allowed("keap@example.com")[0])
            hook(ev("charge.dispute.created", {"object": "dispute", "charge": charge("year@example.com", amount=300000, cust="cus_year")}))
            check("payments, on: a dispute stops access", not allowed("year@example.com")[0])

            # people the list does not know, links, and Manual
            hook(ev("invoice.paid", inv("stranger@example.com", cust="cus_stranger")))
            bv = json.loads(urllib.request.urlopen(urllib.request.Request(bp + "/admin/billing", headers={"Authorization": "Bearer " + akey})).read())
            check("payments: a payment from someone not on the list waits for the owner, and gives no access",
                  any(r["customer"] == "cus_stranger" for r in bv["review"]) and "stranger@example.com" not in [m["email"] for m in bv["builders"]])
            check("payments: the host can link a Stripe customer to a builder", post(bp + "/admin/billing", {"action": "link", "customer": "cus_comp", "email": "comp@example.com"}, akey)[0] == 200)
            hook(ev("customer.subscription.deleted", sub("canceled", cust="cus_comp")))
            check("payments: a linked customer's cancellation reaches the right builder", not allowed("comp@example.com")[0])
            post(bp + "/admin/billing", {"action": "manual", "email": "comp@example.com", "on": True}, akey)
            check("payments: a builder marked Manual is not changed by payments", allowed("comp@example.com")[0])
            post(bp + "/admin/billing", {"action": "manual", "email": "comp@example.com", "on": False}, akey)
            check("payments: switching Manual off follows payments again", not allowed("comp@example.com")[0])
            check("payments: host actions need the admin key", post(bp + "/admin/billing", {"action": "manual", "email": "comp@example.com", "on": True}, "nope")[0] == 401)
            check("payments: an unknown host action is refused", post(bp + "/admin/billing", {"action": "delete", "email": "comp@example.com"}, akey)[0] == 400)
            # ---- new buyers: a first payment makes the access and hands over the link -----------
            def build(email, sku="studio_month", sid="cs_test_new1", cust="cus_new", paid="paid", name="Pat Buyer"):
                return {"object": "checkout.session", "id": sid, "customer": cust, "payment_status": paid, "metadata": {"offer_sku": sku},
                        "customer_details": {"email": email, "name": name}}

            def claim(sid, replace=False):
                return post(bp + "/welcome/claim", {"session_id": sid, "replace": replace})[1]

            def works(key):
                st, r, _ = call(bp + "/mcp", key, "studio_status")
                return st == 200 and not text(r)[1]

            def wait_for(cond, secs=3.0):
                end = time.time() + secs
                while time.time() < end and not cond():
                    time.sleep(0.05)
                return cond()

            brec = lambda e: json.loads((pdata / "billing.json").read_text())["builders"].get(e) or {}
            sent = []
            papp.billing.send = lambda url, payload: (sent.append((url, payload)), True)[1]
            os.environ["BUILDROOM_CHECKOUT_SKUS"] = "studio_month:31,studio_annual:365"
            r = hook(ev("checkout.session.completed", build("stranger@example.com", sid="cs_test_off", cust="cus_off")))[1]
            check("new buyers, switched off: a payment from someone new waits for the owner and makes no access",
                  r.get("outcome") == "review" and "stranger@example.com" not in papp.source.all_members())
            os.environ.update({"BUILDROOM_BILLING_PROVISION": "on", "BUILDROOM_WELCOME_HOOK_URL": "https://mail.example.test/hook",
                               "BUILDROOM_PUBLIC_URL": "https://studio.example.test"})
            check("new buyers: an unpaid build, or one for another product, is ignored",
                  hook(ev("checkout.session.completed", build("np@example.com", paid="unpaid", sid="cs_test_np")))[1].get("outcome") == "ignored"
                  and hook(ev("checkout.session.completed", build("np@example.com", sku="a_book", sid="cs_test_bk")))[1].get("outcome") == "ignored"
                  and "np@example.com" not in papp.source.all_members())
            r = hook(ev("checkout.session.completed", build("new@example.com")))[1]
            check("new buyers: a first payment creates the builder", r.get("outcome") == "pay" and r.get("new_buyer") is True
                  and papp.source.all_members().get("new@example.com", {}).get("via") == "payment", r)
            check("new buyers: the welcome hook gets the email, the link and the start page", wait_for(lambda: len(sent) == 1)
                  and sent[0][0] == "https://mail.example.test/hook" and sent[0][1].get("email") == "new@example.com"
                  and sent[0][1].get("link", "").startswith("https://studio.example.test/mcp/br_") and sent[0][1].get("start_url") == "https://studio.example.test/start", sent[:1])
            nkey = sent[0][1]["link"].rsplit("/", 1)[1] if sent else ""
            check("new buyers: the link works at once", works(nkey))
            check("new buyers: paid through a month ahead, and marked as emailed", wait_for(lambda: brec("new@example.com").get("delivery") == "sent")
                  and brec("new@example.com").get("paid_through") >= (today + timedelta(days=30)).isoformat(), brec("new@example.com"))
            r = hook(ev("invoice.paid", {**inv("new@example.com", cust="cus_new"), "customer_name": "Pat Buyer"}))[1]
            check("new buyers: the invoice for the same payment makes no second link", r.get("outcome") == "pay" and not r.get("new_buyer") and len(sent) == 1 and works(nkey))
            c = claim("cs_test_new1")
            check("welcome page: a link that was already emailed is not replaced without asking",
                  c.get("state") == "sent" and "key" not in c and c.get("email") == "ne***@example.com" and works(nkey), c)
            c = claim("cs_test_new1", True)
            check("welcome page: asking for a new link gives one and stops the old one",
                  c.get("state") == "ok" and c.get("key", "").startswith("br_") and works(c["key"]) and not works(nkey), c.get("state"))
            wp = urllib.request.urlopen(bp + "/welcome").read().decode()
            check("welcome page: no video block until a welcome video is uploaded", "<video" not in wp and "<!--video-->" not in wp)
            check("welcome page: it offers Skydive instructions that carry the link, the setup steps and a no-passwords rule",
                  "Copy instructions for Skydive" in wp and "'+$('link').textContent" in wp and "No sign in" in wp.split("function skyText")[1]
                  and "Do not type any password" in wp and "only on your own Mac" in wp)
            def up(name, body):
                rq = urllib.request.Request(bp + "/admin/media/" + name, data=body, method="PUT", headers={"Authorization": "Bearer " + akey})
                return urllib.request.urlopen(rq).status
            up("welcome.mp4", b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 64)
            wp = urllib.request.urlopen(bp + "/welcome").read().decode()
            check("welcome page: once the welcome video is uploaded it shows, without a poster until one is uploaded",
                  '<source src="/media/welcome.mp4"' in wp and "poster=" not in wp and urllib.request.urlopen(bp + "/media/welcome.mp4").status == 200)
            up("welcome.jpg", b"\xff\xd8\xff\xe0" + b"\x00" * 64)
            check("welcome page: with a poster uploaded the video uses it", 'poster="/media/welcome.jpg"' in urllib.request.urlopen(bp + "/welcome").read().decode())
            (pdata / "media" / "welcome.mp4").unlink()
            (pdata / "media" / "welcome.jpg").unlink()
            wjs = re.findall(r"<script>(.*?)</script>", urllib.request.urlopen(bp + "/welcome").read().decode(), re.S)[-1]
            check("welcome page: its script keeps the apostrophe in the Skydive steps escaped, so the page does not stop at 'Confirming your payment'",
                  "type: I\\'m new here" in wjs)
            if shutil.which("node"):
                for pg in ("/welcome", "/join", "/admin"):
                    pjs = re.findall(r"<script>(.*?)</script>", urllib.request.urlopen(bp + pg).read().decode(), re.S)[-1]
                    with tempfile.TemporaryDirectory() as jd:
                        jp = Path(jd) / "page.js"
                        jp.write_text(pjs, encoding="utf-8")
                        nr = subprocess.run(["node", "--check", str(jp)], capture_output=True, text=True)
                    check(pg + " page: its script parses (node --check), so the page is not stuck", nr.returncode == 0, nr.stderr[-300:])
            wp = urllib.request.urlopen(bp + "/welcome").read().decode()
            check("welcome page: the designed page is served, with the tool count and support filled in and no dashes",
                  "Welcome to the Studio" in wp and "{{" not in wp and "<!--support-->" not in wp and "<!--nosupport-->" not in wp
                  and "\u2014" not in wp and "\u2013" not in wp and "Payment received" in wp and "Try again" in wp)
            check("welcome page: an unknown or malformed build gets nothing",
                  claim("cs_test_nobody").get("state") == "unknown" and claim("").get("state") == "unknown" and claim(["x"]).get("state") == "unknown"
                  and claim("cs_test_off").get("state") == "stopped")
            # no mail tool set: the buyer gets the link on the page they land on after paying
            os.environ["BUILDROOM_WELCOME_HOOK_URL"] = ""
            r = hook(ev("invoice.paid", {**inv("page@example.com", cust="cus_page"), "customer_name": "Sam Page"}))[1]
            check("new buyers, no mail tool: the builder is made and the link waits", r.get("new_buyer") is True and len(sent) == 1
                  and wait_for(lambda: brec("page@example.com").get("delivery") == "waiting"), brec("page@example.com"))
            check("welcome page: before Stripe's build arrives it says the payment is being confirmed", claim("cs_test_page").get("state") == "unknown")
            hook(ev("checkout.session.completed", build("page@example.com", sid="cs_test_page", cust="cus_page")))
            c = claim("cs_test_page")
            check("welcome page: the buyer gets their link straight after paying", c.get("state") == "ok" and works(c.get("key", "")) and brec("page@example.com").get("delivery") == "shown", c.get("state"))
            check("welcome page: the page itself is served and asks for no email or code",
                  (lambda h: "session_id" in h and "/welcome/claim" in h and '<input' not in h)(urllib.request.urlopen(bp + "/welcome").read().decode()))
            wget = lambda: urllib.request.urlopen(bp + "/welcome").read().decode()  # noqa: E731
            wp = wget()
            check("welcome page: with neither link set it says nothing about the live event or a GoHighLevel account",
                  "Run my plan" not in wp and "Go High Level" not in wp and "_URL}}" not in wp and "<!--ghl-->" not in wp and "<!--event-->" not in wp)
            os.environ["BUILDROOM_GHL_OFFER_URL"] = "http://sale.example.test/ghl"
            check("welcome page: a GoHighLevel link that is not https does not show", "Go High Level" not in wget())
            os.environ["BUILDROOM_GHL_OFFER_URL"] = "https://sale.example.test/ghl?a=1&b=2"
            wp = wget()
            check("welcome page: with the GoHighLevel link set, its terms stand beside its button: free days, price, renewal, its own subscription",
                  'href="https://sale.example.test/ghl?a=1&amp;b=2"' in wp and "It's $0 today with a card. After 60 days it's $47 a month until you cancel." in wp
                  and "cost extra as you use them, even during the free days" in wp and "canceling one doesn't cancel the other" in wp and "lanny@aimomentumlabs.com</a> before your 60 days end" in wp and "Run my plan" not in wp)
            check("free days: the card starts hidden, and promises no reminder", 'id="ghl" aria-labelledby="gh" hidden' in wp and "a week before" not in wp and "reminder" not in wp)
            end = int(billing.GHL_OFFER_END.timestamp())
            check("free days: a buyer who paid in time gets the offer, someone who has not paid does not",
                  end == 1799654400 and claim("cs_test_page").get("free_days") is True and "free_days" not in claim("cs_test_nobody"))
            for who, at, want in (("intime", end - 1, True), ("late", end, None)):
                hook(ev("checkout.session.completed", build(who + "@example.com", sid="cs_test_" + who, cust="cus_" + who), created=at))
                check(f"free days: paid {'one second before' if want else 'at'} the end of January 10, Pacific: {'offered' if want else 'not offered, and still a full builder'}",
                      claim("cs_test_" + who).get("free_days") is want and claim("cs_test_" + who).get("state") == "sent")
            os.environ["BUILDROOM_EVENT_FILE_URL"] = "https://event.example.test/my-file"
            fcheck = lambda x: post(bp + "/event-file/check", {"pass": x})[:2]  # noqa: E731
            wp = wget()
            check("welcome page: with the event link set, it gives the file, where to save it and the three words that start it",
                  'href="https://event.example.test/my-file"' in wp and "Run my plan" in wp and wp.index("Run my plan") < wp.index("60 days") and not re.search("[\u2013\u2014]", wp))
            check("welcome page: the event card starts hidden, and the page holds no pass", 'id="event" hidden' in wp and "#1." not in wp)
            c2 = claim("cs_test_page")
            fm = re.fullmatch(r"https://event\.example\.test/my-file#1\.(\d{10})\.([0-9a-f]{32})\.([0-9a-f]{64})", c2.get("file", ""))
            check("event file: a paid buyer's page gets a pass, also when the link was already shown", c2.get("state") == "sent" and bool(fm), c2.get("file"))
            fpass = c2.get("file", "#").split("#")[1]
            check("event file: the pass lasts seven days, and this server says it is good", bool(fm) and abs(int(fm[1]) - time.time() - 7 * 86400) < 30
                  and fcheck(fpass) == (200, {"state": "ok", "purchase": fm[2]}), fcheck(fpass))
            kf = pdata / "event-file.key"
            check("event file: the server made its own key, only it can read the file, and no page or answer holds it",
                  len(kf.read_bytes()) == 32 and (kf.stat().st_mode & 0o077) == 0 and kf.read_bytes().hex() not in wp + json.dumps(c2) and [x.name for x in pdata.glob("event-file.*")] == ["event-file.key"])
            bad = [None, "", 7, [fpass], fpass[:-1] + ("0" if fpass[-1] != "0" else "1"), re.sub(r"^1\.\d{10}", "1.9999999999", fpass), fpass.replace(fm[2], "a" * 32) if fm else "x", fpass + "0" * 500]
            check("event file: a made-up, altered or oversized pass is refused", all(fcheck(x) == (200, {"state": "no"}) for x in bad), [fcheck(x) for x in bad])
            old = f"1.{int(time.time()) - 5}.{fm[2] if fm else ''}"
            check("event file: a pass past its end time says so", fcheck(old + "." + billing.file_sign(old)) == (200, {"state": "again"}))
            keep_key = kf.read_bytes()
            check("event file: the key stays the same from one buyer to the next", billing.file_link("cs_test_page") and kf.read_bytes() == keep_key)
            kf.unlink()
            again = claim("cs_test_page").get("file", "#").split("#")[1]
            check("event file: if the key is ever lost, old passes stop, the server makes a new key, and one more press gives a pass that works",
                  fcheck(fpass)[1] == {"state": "no"} and fcheck(again)[1].get("state") == "ok" and len(kf.read_bytes()) == 32 and kf.read_bytes() != keep_key)
            fpass = again
            check("event file: the pass names no email and no payment, and is not the fingerprint the server keeps its claims under",
                  bool(fm) and "page" not in c2["file"].split("#")[1] and "cs_" not in c2["file"] and fm[2] not in json.dumps(json.loads((pdata / "billing.json").read_text())))
            check("event file: the same purchase always gives the same fingerprint, another purchase another one",
                  bool(fm) and billing.file_link("cs_test_page").split(".")[-2] == fm[2] and billing.file_link("cs_test_other").split(".")[-2] != fm[2])
            check("event file: someone who has not paid gets no pass", claim("cs_test_nobody").get("state") == "unknown" and "file" not in claim("cs_test_nobody") and "file" not in claim(None))
            stop_check = lambda: "file" not in claim("cs_test_page")  # noqa: E731
            for k in ("BUILDROOM_GHL_OFFER_URL",):
                os.environ.pop(k, None)
            hook(ev("customer.subscription.deleted", sub("canceled", cust="cus_page")))
            check("new buyers: cancelling stops access, and the welcome page gives no new link",
                  not works(c.get("key", "")) and claim("cs_test_page", True).get("state") == "stopped")
            check("event file: cancelling stops new passes, and a pass already handed out", stop_check() and fcheck(fpass) == (200, {"state": "no"}))
            os.environ.pop("BUILDROOM_EVENT_FILE_URL", None)
            check("event file: with no event link set, the question has no answer here", fcheck(fpass)[0] == 404)
            papp.join.hits.clear()  # these checks asked the page often; the next ones start with a clean count
            # ---- the welcome email, through GoHighLevel -----------------------------------------
            calls = []

            def fake_ghl(answers):
                def call(path, body, token, version):
                    calls.append((path, body, token, version))
                    return answers(path, body, version)
                return call
            ok_ghl = fake_ghl(lambda path, body, version: (201, {"new": True, "contact": {"id": "c_1"}}) if path == "/contacts/upsert" else (200, {"messageId": "m_1"}))
            check("welcome email: without a GoHighLevel token nothing is sent", billing.ghl_send("a@example.com", "https://x.test/mcp/br_k", "https://x.test/start", ok_ghl) == (False, "GoHighLevel is not set up") and not calls)
            os.environ.update({"GHL_TOKEN": "pit-test-token", "GHL_LOCATION_ID": "loc_test_1"})
            got = billing.ghl_send("a@example.com", "https://x.test/mcp/br_k", "https://x.test/start", ok_ghl)
            up, msg = (calls + [None, None])[:2]
            check("welcome email: the contact is found or made by email, and its tags are left alone",
                  got == (True, None) and up[0] == "/contacts/upsert" and up[1] == {"locationId": "loc_test_1", "email": "a@example.com", "source": "payment"} and up[2] == "pit-test-token")
            check("welcome email: it carries the link, the setup steps and the start page",
                  msg[0] == "/conversations/messages" and msg[1]["type"] == "Email" and msg[1]["contactId"] == "c_1" and msg[1]["subject"] == "Your AI Momentum Studio link"
                  and "https://x.test/mcp/br_k" in msg[1]["html"] and "Add custom connector" in msg[1]["html"] and "https://x.test/start" in msg[1]["html"]
                  and "No sign in" in msg[1]["html"] and "emailFrom" not in msg[1])
            sub_h, body_h = billing.welcome_email("https://x.test/mcp/br_k", "https://x.test/start")
            check("welcome email: plain wording, no dashes, no name taken from a card",
                  not any(c in sub_h + body_h for c in "—–") and body_h.startswith("<p>Hi,</p>") and "guarantee" not in body_h.lower())
            check("welcome email: a link with odd characters cannot break the page", "<script>" not in billing.welcome_email('https://x.test/mcp/"><script>', "https://x.test/start")[1])
            del calls[:]
            os.environ["BUILDROOM_WELCOME_FROM"] = "studio@example.test"
            newer = fake_ghl(lambda path, body, version: (201, {"contact": {"id": "c_2"}}) if path == "/contacts/upsert" else ((200, {}) if version == "v3" and body.get("status") else (422, {"message": "status is required"})))
            check("welcome email: an account on the newer API version is retried the way it asks, from the sender that is set",
                  billing.ghl_send("b@example.com", "https://x.test/mcp/br_k2", "https://x.test/start", newer) == (True, None) and len(calls) == 3
                  and calls[2][3] == "v3" and calls[2][1].get("status") == "pending" and calls[1][1].get("emailFrom") == "studio@example.test")
            os.environ["BUILDROOM_WELCOME_FROM"] = ""
            check("welcome email: a refused contact or a refused email is reported, never raised",
                  billing.ghl_send("c@example.com", "l", "s", fake_ghl(lambda p_, b_, v_: (401, {})))[0] is False
                  and billing.ghl_send("c@example.com", "l", "s", fake_ghl(lambda p_, b_, v_: (201, {"contact": {"id": "c"}}) if p_ == "/contacts/upsert" else (500, {})))[0] is False)
            mailed = []
            papp.billing.mail = lambda email, link, start: (mailed.append((email, link, start)), (True, None))[1]
            os.environ["BUILDROOM_WELCOME_HOOK_URL"] = "https://mail.example.test/hook"
            n_hook = len(sent)
            r = hook(ev("checkout.session.completed", build("mail@example.com", sid="cs_test_mail", cust="cus_mail")))[1]
            check("welcome email: a new buyer is emailed their link, and the hook is not also called", r.get("new_buyer") is True and wait_for(lambda: len(mailed) == 1)
                  and mailed[0][0] == "mail@example.com" and mailed[0][1].startswith("https://studio.example.test/mcp/br_") and works(mailed[0][1].rsplit("/", 1)[1])
                  and wait_for(lambda: brec("mail@example.com").get("delivery") == "sent") and len(sent) == n_hook, (mailed[:1], len(sent), n_hook))
            papp.billing.mail = lambda email, link, start: (False, "the email was refused (status 500)")
            r = hook(ev("checkout.session.completed", build("fall@example.com", sid="cs_test_fall", cust="cus_fall")))[1]
            check("welcome email: if GoHighLevel refuses, the hook is tried", r.get("new_buyer") is True and wait_for(lambda: len(sent) == n_hook + 1) and sent[-1][1].get("email") == "fall@example.com")
            os.environ["BUILDROOM_WELCOME_HOOK_URL"] = ""
            papp.billing.mail = lambda email, link, start: (mailed.append((email, link, start)), (True, None))[1]
            old = mailed[0][1].rsplit("/", 1)[1]
            st, rj, _ = post(bp + "/admin/billing", {"action": "resend", "email": "mail@example.com"}, akey)
            check("owner page: Email a new link sends a fresh link and stops the old one", st == 200 and len(mailed) == 2 and mailed[1][0] == "mail@example.com"
                  and works(mailed[1][1].rsplit("/", 1)[1]) and not works(old), (st, rj))
            check("owner page: resend needs the admin key, a real builder, and GoHighLevel set up",
                  post(bp + "/admin/billing", {"action": "resend", "email": "mail@example.com"}, "nope")[0] == 401
                  and post(bp + "/admin/billing", {"action": "resend", "email": "nobody@example.com"}, akey)[0] == 400 and len(mailed) == 2)
            os.environ["GHL_TOKEN"] = ""
            now_key = mailed[1][1].rsplit("/", 1)[1]
            st, rj, _ = post(bp + "/admin/billing", {"action": "resend", "email": "mail@example.com"}, akey)
            check("owner page: with no mail set up, resend changes nothing and the working link keeps working", st == 400 and "GoHighLevel is not set up" in rj.get("error", "") and works(now_key))
            check("payments: billing.json and the log still hold no access key", "br_" not in (pdata / "billing.json").read_text())
            os.environ["BUILDROOM_BILLING_MODE"] = "observe"
            r = hook(ev("checkout.session.completed", build("watch@example.com", sid="cs_test_watch", cust="cus_watch")))[1]
            check("new buyers: watch-only mode never makes a builder", r.get("outcome") == "review" and "watch@example.com" not in papp.source.all_members()
                  and claim("cs_test_watch").get("state") == "unknown")
            check("new buyers: the welcome hook refuses an address that is not https", billing.post_hook("http://mail.example.test/hook", {"a": 1}) is False)
            os.environ["BUILDROOM_BILLING_MODE"] = "enforce"
            os.environ["BUILDROOM_BILLING_MODE"] = "off"
            check("payments, off: events are acknowledged and ignored", hook(ev("charge.refunded", charge("sub@example.com", refunded=True)))[1].get("outcome") == "off"
                  and allowed("keap@example.com")[0])
            stored = (pdata / "billing.json").read_text()
            check("payments: billing.json holds no access key", not any(k in stored for k in keys.values()) and "br_" not in stored)
            ah = urllib.request.urlopen(bp + "/admin").read().decode()
            check("payments: the approvals page has a Payments section", 'id="pay"' in ah and "/admin/billing" in ah)
            # ---- the one-time upgrade after the trial (BUILDROOM_UPGRADE, upgrade.json) -------------
            ucfg = json.loads((CON / "upgrade.json").read_text())
            now_t = int(time.time())
            card = {"id": "pm_card", "type": "card", "card": {"brand": "mastercard", "last4": "4242"}}
            fake_sessions = {
                "cs_test_up1aaaaaaaa": {"id": "cs_test_up1aaaaaaaa", "status": "complete", "payment_status": "paid", "created": now_t - 60, "customer": "cus_up1",
                                        "metadata": {"offer_sku": ucfg["after"][0]}, "customer_details": {"email": "up1@example.com"},
                                        "subscription": {"id": "sub_up1", "default_payment_method": card}},
                "cs_test_up2aaaaaaaa": {"id": "cs_test_up2aaaaaaaa", "status": "complete", "payment_status": "paid", "created": now_t - 60, "customer": "cus_up2",
                                        "metadata": {"offer_sku": ucfg["after"][0]}, "customer_details": {"email": "up2@example.com"},
                                        "subscription": {"id": "sub_up2", "default_payment_method": card}},
                "cs_test_up3aaaaaaaa": {"id": "cs_test_up3aaaaaaaa", "status": "complete", "payment_status": "paid", "created": now_t - 60, "customer": "cus_up3",
                                        "metadata": {"offer_sku": ucfg["after"][0]}, "customer_details": {"email": "up3@example.com"},
                                        "subscription": {"id": "sub_up3", "default_payment_method": card}},
                "cs_test_monthaaaaaa": {"id": "cs_test_monthaaaaaa", "status": "complete", "payment_status": "paid", "created": now_t - 60, "customer": "cus_m",
                                        "metadata": {"offer_sku": "studio_month"}, "customer_details": {"email": "m@example.com"}},
                "cs_test_oldaaaaaaaa": {"id": "cs_test_oldaaaaaaaa", "status": "complete", "payment_status": "paid", "created": now_t - (ucfg["hours"] + 1) * 3600,
                                        "customer": "cus_old", "metadata": {"offer_sku": ucfg["after"][0]}, "customer_details": {"email": "old@example.com"}},
            }
            posts, pi_reply = [], {"mode": "ok"}

            def fake_get(path, params=None):
                return fake_sessions.get(path.split("/")[-1]) if path.startswith("checkout/" + "sess" + "ions/") else None  # split so the brand cannot rename Stripe's real path

            def fake_post(path, params, idem=None):
                posts.append((path, params, idem))
                if path == "payment_intents":
                    if pi_reply["mode"] == "ok":
                        return 200, {"id": "pi_" + str(len(posts)), "status": "succeeded"}
                    if pi_reply["mode"] == "auth":
                        return 402, {"error": {"type": "card_error", "code": "authentication_required"}}
                    return 401, {"error": {"type": "invalid_request_error", "message": "bad key"}}
                if path == "checkout/" + "sess" + "ions":
                    fake_sessions["cs_test_paidupgrade"] = {"id": "cs_test_paidupgrade", "payment_status": "paid", "payment_intent": "pi_c",
                                                            "metadata": dict(params["metadata"])}
                    return 200, {"id": "cs_test_paidupgrade", "url": "https://checkout.stripe.test/pay/cs_test_paidupgrade"}
                if path.startswith("subscriptions/"):
                    return 200, {"id": path.split("/")[1], "cancel_at_period_end": True}
                return 404, {}
            papp.billing.fetch, papp.billing.post = fake_get, fake_post

            class NoRedirect(urllib.request.HTTPRedirectHandler):
                def redirect_request(self, *a, **k):
                    return None
            nr = urllib.request.build_opener(NoRedirect)

            def where(path):
                try:
                    r = nr.open(bp + path)
                    return r.status, ""
                except urllib.error.HTTPError as e:
                    return e.code, e.headers.get("Location") or ""

            def offer(sid, paid=None):
                q = "session_id=" + sid + ("&paid=" + paid if paid else "")
                return json.loads(urllib.request.urlopen(bp + "/upgrade/offer?" + q).read())

            def buy(sid):
                return post(bp + "/upgrade/buy", {"session_id": sid})[1]
            check("upgrade: off by default, the welcome page shows as before", where("/welcome?session_id=cs_test_up1aaaaaaaa") == (200, "")
                  and where("/upgrade?session_id=cs_test_up1aaaaaaaa") == (302, "/welcome?session_id=cs_test_up1aaaaaaaa&next=1")
                  and offer("cs_test_up1aaaaaaaa")["state"] == "off")
            os.environ["BUILDROOM_UPGRADE"] = "on"
            check("upgrade: on but with no Stripe key it stays off", offer("cs_test_up1aaaaaaaa")["state"] == "off" and where("/welcome?session_id=cs_test_up1aaaaaaaa") == (200, ""))
            os.environ["STRIPE_API_KEY"] = "rk_test_upgrade"
            check("upgrade: a buyer lands on the upgrade before their welcome page", where("/welcome?session_id=cs_test_up1aaaaaaaa") == (302, "/upgrade?session_id=cs_test_up1aaaaaaaa")
                  and where("/welcome?session_id=cs_test_up1aaaaaaaa&next=1") == (200, "") and where("/welcome") == (200, ""))
            check("upgrade: an odd session id is not echoed into the redirect", where("/welcome?session_id=cs_x%0d%0aSet-Cookie:a") == (200, ""))
            up = urllib.request.urlopen(bp + "/upgrade?session_id=cs_test_up1aaaaaaaa").read().decode()
            dollars = "${:,}".format(ucfg["cents"] // 100)
            check("upgrade page: shows the price in upgrade.json and the one-time notice", dollars in up and "one time" in up and "/upgrade/buy" in up)
            check("upgrade page: no video block until one is uploaded", "/media/upgrade.mp4" not in up)
            check("upgrade page: says the trial ends without charge only when upgrade.json ends it", ("ends on its own date" in up) == bool(ucfg.get("end_trial")))
            check("upgrade page: no long dashes", "\u2014" not in up and "\u2013" not in up)
            o1 = offer("cs_test_up1aaaaaaaa")
            check("upgrade: a paid trial checkout is offered the upgrade, with the card it used", o1.get("state") == "offer" and o1.get("card") == "Mastercard ending 4242"
                  and o1.get("cents") == ucfg["cents"])
            check("upgrade: a reload right away still shows it", offer("cs_test_up1aaaaaaaa").get("state") == "offer")
            check("upgrade: other purchases, old purchases and unknown builds are not offered it",
                  offer("cs_test_monthaaaaaa")["state"] == "not_offered" and offer("cs_test_oldaaaaaaaa")["state"] == "gone"
                  and offer("cs_test_nopeaaaaaaa")["state"] == "unknown" and offer("bad")["state"] == "unknown")
            r = buy("cs_test_up1aaaaaaaa")
            pis = [x for x in posts if x[0] == "payment_intents"]
            check("upgrade: one click charges the saved card once, off build, for the price in upgrade.json",
                  r.get("state") == "paid" and len(pis) == 1 and pis[0][1]["amount"] == ucfg["cents"] and pis[0][1]["payment_method"] == "pm_card"
                  and pis[0][1]["customer"] == "cus_up1" and pis[0][1]["off_session"] is True and pis[0][1]["confirm"] is True
                  and pis[0][1]["description"] == ucfg["name"] and pis[0][2], r)
            subs = [x for x in posts if x[0].startswith("subscriptions/")]
            check("upgrade: the trial it came from is set to end without charging", (len(subs) == 1 and subs[0][0] == "subscriptions/sub_up1"
                  and subs[0][1] == {"cancel_at_period_end": True}) if ucfg.get("end_trial") else not subs)
            check("upgrade: a second click does not charge again", buy("cs_test_up1aaaaaaaa").get("state") == "done"
                  and len([x for x in posts if x[0] == "payment_intents"]) == 1 and offer("cs_test_up1aaaaaaaa").get("state") == "done")
            bj = json.loads((pdata / "billing.json").read_text())
            check("upgrade: recorded for the owner without a card number or key", len(bj["upgrades"]) == 1 and list(bj["upgrades"].values())[0]["email"] == "up1@example.com"
                  and "4242" not in json.dumps(bj["upgrades"]) and "cs_test_up1" not in json.dumps(bj))
            bv = json.loads(urllib.request.urlopen(urllib.request.Request(bp + "/admin/billing", headers={"Authorization": "Bearer " + akey})).read())
            check("upgrade: the owner's payments view lists it", [u["email"] for u in bv.get("upgrades", [])] == ["up1@example.com"])
            check("upgrade: no thanks means the offer does not come back", offer("cs_test_up2aaaaaaaa")["state"] == "offer"
                  and post(bp + "/upgrade/decline", {"session_id": "cs_test_up2aaaaaaaa"})[0] == 200 and offer("cs_test_up2aaaaaaaa")["state"] == "gone"
                  and buy("cs_test_up2aaaaaaaa")["state"] == "gone")
            bj = json.loads((pdata / "billing.json").read_text())
            bj["upgrade_seen"][billing.session_hash("cs_test_up3aaaaaaaa")] = "2020-01-01T00:00:00+00:00"
            (pdata / "billing.json").write_text(json.dumps(bj))
            check("upgrade: once seen and left, it is gone on a later visit", offer("cs_test_up3aaaaaaaa")["state"] == "gone")
            bj["upgrade_seen"].pop(billing.session_hash("cs_test_up3aaaaaaaa"))
            (pdata / "billing.json").write_text(json.dumps(bj))
            pi_reply["mode"] = "refused"
            r = buy("cs_test_up3aaaaaaaa")
            check("upgrade: when Stripe refuses the key nothing is recorded and the buyer is told nothing was charged",
                  r.get("state") == "error" and "Nothing was charged" in r.get("message", "") and len(json.loads((pdata / "billing.json").read_text())["upgrades"]) == 1)
            pi_reply["mode"] = "auth"
            r = buy("cs_test_up3aaaaaaaa")
            cs = [x for x in posts if x[0] == "checkout/" + "sess" + "ions"]
            check("upgrade: when the bank wants the buyer to confirm, they go to Stripe's page for the same price",
                  r.get("state") == "checkout" and r.get("url", "").startswith("https://") and cs and cs[-1][1]["line_items"][0]["price_data"]["unit_amount"] == ucfg["cents"]
                  and "paid={CHECKOUT_SESSION_ID}" in cs[-1][1]["success_url"] and cs[-1][1]["customer"] == "cus_up3", r)
            check("upgrade: a paid session for something else does not count as the upgrade", offer("cs_test_up3aaaaaaaa", "cs_test_up1aaaaaaaa")["state"] == "offer")
            check("upgrade: coming back from Stripe's page records it", offer("cs_test_up3aaaaaaaa", "cs_test_paidupgrade")["state"] == "done"
                  and sorted(u["via"] for u in json.loads((pdata / "billing.json").read_text())["upgrades"].values()) == ["checkout", "one click"])
            check("upgrade: the form encoding Stripe needs", billing.stripe_form({"a": 1, "m": {"k": "v"}, "l": [{"p": {"q": 2}}], "t": True, "n": None})
                  == [("a", "1"), ("m[k]", "v"), ("l[0][p][q]", "2"), ("t", "true")])
            os.environ.pop("BUILDROOM_UPGRADE", None)
            os.environ.pop("STRIPE_API_KEY", None)
            papp.billing.fetch, papp.billing.post = billing.stripe_get, billing.stripe_post
            # ---- one business per subscription (BUILDROOM_ONE_FILE) ---------------------------
            okeep = {k: os.environ.get(k) for k in ("BUILDROOM_DATA_DIR", "BUILDROOM_BILLING_MODE", "BUILDROOM_ONE_FILE", "BUILDROOM_SUPPORT_EMAIL")}
            ho = None
            try:
                omf, odata, okeys = tmp / "one-builders.json", tmp / "onedata", {}
                for who in ("one@example.com", "two@example.com"):
                    okeys[who] = next(w for w in members_cli(omf, "add", who).stdout.split() if w.startswith("br_"))
                os.environ.update({"BUILDROOM_DATA_DIR": str(odata), "BUILDROOM_BILLING_MODE": "off"})
                os.environ.pop("BUILDROOM_ONE_FILE", None)
                os.environ.pop("BUILDROOM_SUPPORT_EMAIL", None)
                oapp = server.build_app(omf, ROOT / "skills", ROOT / "rollout/releases/README.md", tmp / "one-usage.jsonl")
                ho = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(oapp))
                threading.Thread(target=ho.serve_forever, daemon=True).start()
                bo = f"http://127.0.0.1:{ho.server_port}/mcp"
                k1, k2 = okeys["one@example.com"], okeys["two@example.com"]
                tool = lambda key, name, args=None: (lambda r: (True, "") if "result" not in r else (bool(r["result"].get("isError")), r["result"]["content"][0]["text"]))(call(bo, key, name, args)[1])
                names = lambda: {x["name"]: x for x in post(bo, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, k1)[1]["result"]["tools"]}
                start = lambda key, fid=None: tool(key, "studio_start_build", {"skill": "studio-os", **({"file_id": fid} if fid is not None else {})})
                check("one business, switched off: no File ID tool, and a build starts as it always has",
                      "studio_file_id" not in names() and not start(k1)[0] and "One business." not in start(k1)[1] and tool(k1, "studio_file_id")[0])
                os.environ["BUILDROOM_ONE_FILE"] = "on"
                ns = names()
                init = post(bo, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}, k1)[1]
                check("one business: the client is told about the File ID, and starting a build asks for it",
                      "studio_file_id" in ns and ns["studio_start_build"]["inputSchema"]["required"] == ["skill", "file_id"]
                      and "file_id" in ns["studio_start_build"]["inputSchema"]["properties"] and "covers one business" in init["result"]["instructions"])
                e, m = start(k1)
                check("one business: a build will not start before the subscription has a File ID", e and "no File ID yet" in m and "studio_file_id" in m, m[:200])
                check("one business: the other tools still work without one", not tool(k1, "studio_status")[0] and not tool(k1, "studio_list_builds")[0])
                e, m = tool(k1, "studio_file_id")
                fid1 = (re.search(r"sf_[0-9a-f]{24}", m) or [""])[0]
                check("one business: the first ask makes a File ID and says where to write it", not e and fid1 and "**File ID:** " + fid1 in m, m[:200])
                check("one business: asked again in the first days, it gives the same ID, not a second one", fid1 in tool(k1, "studio_file_id")[1])
                e, m = start(k1, fid1)
                check("one business: with the File ID the build starts, and says it is for the one business", not e and "One business." in m and "client's business" in m)
                check("one business: a made-up ID or another file's ID is refused, and so is something that is not an ID",
                      start(k1, "sf_" + "0" * 24)[0] and "not the one this subscription was set up with" in start(k1, "sf_" + "0" * 24)[1]
                      and start(k1, "my file")[0] and "needs the File ID" in start(k1, "my file")[1] and start(k1)[0])
                fid2 = (re.search(r"sf_[0-9a-f]{24}", tool(k2, "studio_file_id")[1]) or [""])[0]
                check("one business: each subscription has its own File ID, and one builder's file does not work on another's subscription",
                      fid2 and fid2 != fid1 and start(k2, fid1)[0] and not start(k2, fid2)[0] and start(k1, fid2)[0])
                check("one business: the refusal says to contact the team when no support address is set", "contact the AI Momentum Studio team" in start(k1, fid2)[1])
                os.environ["BUILDROOM_SUPPORT_EMAIL"] = "help@example.test"
                check("one business: with a support address set, the refusal gives it", "email help@example.test to be allowed a new file" in start(k1, fid2)[1])
                os.environ["BUILDROOM_SUPPORT_EMAIL"] = "not an address <x>"
                check("one business: a support setting that is not an address is not shown", "not an address" not in start(k1, fid2)[1] and "contact the AI Momentum Studio team" in start(k1, fid2)[1])
                os.environ["BUILDROOM_SUPPORT_EMAIL"] = "help@example.test"
                bj = json.loads((odata / "billing.json").read_text())
                bj["files"]["one@example.com"]["issued"] = (datetime.now(timezone.utc) - timedelta(days=8)).isoformat(timespec="seconds")
                (odata / "billing.json").write_text(json.dumps(bj))
                e, m = tool(k1, "studio_file_id")
                check("one business: after the first days the ID is no longer given out, only read from the builder's file",
                      e and "sf_" not in m and "already has a Studio File" in m and "help@example.test" in m, m[:200])
                check("one business: from then on only a fingerprint of the ID is kept, and the file still works",
                      fid1 not in (odata / "billing.json").read_text() and not start(k1, fid1)[0])
                os.environ["BUILDROOM_ADMIN_KEY_SHA256"] = server.key_hash(akey)
                ob = bo[:-4]
                bv = json.loads(urllib.request.urlopen(urllib.request.Request(ob + "/admin/billing", headers={"Authorization": "Bearer " + akey})).read())
                row = next((r for r in bv["builders"] if r["email"] == "one@example.com"), {})
                check("one business: the owner page lists a builder's file, even one with no payment on record", bv.get("one_file") is True and bool(row.get("file")))
                check("one business: only the owner can allow a new file", post(ob + "/admin/billing", {"action": "new_file", "email": "one@example.com"}, "wrong-key")[0] == 401
                      and not start(k1, fid1)[0])
                st = post(ob + "/admin/billing", {"action": "new_file", "email": "one@example.com"}, akey)[0]
                e, m = start(k1, fid1)
                fid3 = (re.search(r"sf_[0-9a-f]{24}", tool(k1, "studio_file_id")[1]) or [""])[0]
                check("one business: when the owner allows a new file, the old file stops and a new ID is made",
                      st == 200 and e and "no File ID yet" in m and fid3 and fid3 != fid1 and not start(k1, fid3)[0] and start(k1, fid1)[0])
                check("one business: allowing a new file for someone who has none changes nothing", post(ob + "/admin/billing", {"action": "new_file", "email": "nobody@example.com"}, akey)[0] == 400)
                check("one business: the owner page has the button", "Allow a new file" in urllib.request.urlopen(ob + "/admin").read().decode())
            finally:
                if ho:
                    ho.shutdown()
                for k, v in okeep.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v

            # ---- the private community follows the payment (community.py) ---------------------
            import community
            from datetime import datetime as _dt, timezone as _tz
            ckeys = ("COMMUNITY_TEST", "COMMUNITY_URL", "COMMUNITY_IN_HOOK", "COMMUNITY_OUT_HOOK", "REFUND_CONTACT", "BONUS_SKUS", "BONUS_PRICES", "BUILDROOM_PLAN_MONTH_URL", "BUILDROOM_PLAN_YEAR_URL", "BUILDROOM_GHL_OFFER_URL", "BUILDROOM_EVENT_FILE_URL",
                     "BUILDROOM_BILLING_MODE", "BUILDROOM_BILLING_PROVISION", "BUILDROOM_CHECKOUT_SKUS")
            ckeep = {k: os.environ.get(k) for k in ckeys}
            try:
                for k in ckeys:
                    os.environ.pop(k, None)
                os.environ.update(BONUS_SKUS="all", BONUS_PRICES="12700,99700", BUILDROOM_BILLING_MODE="enforce", BUILDROOM_BILLING_PROVISION="on",
                                  BUILDROOM_CHECKOUT_SKUS="studio_month:31,studio_annual:365")
                wpage = lambda: urllib.request.urlopen(bp + "/welcome", timeout=10).read().decode()  # noqa: E731
                told, works_now = [], [True]
                door = papp.door
                door.send = lambda url, body: (told.append((url.rsplit("/", 1)[1], dict(body))), works_now[0])[1]
                IN, OUT = "https://crm.example.test/hook/in", "https://crm.example.test/hook/out"

                def order(who, cents=12700, sid=None, at=None):
                    o = build(who + "@example.com", sid=sid or "cs_test_c" + who, cust="cus_c" + who, name="Pat Lee Buyer")
                    o["amount_subtotal"] = cents
                    hook(ev("checkout.session.completed", o, created=at))

                def said(who):
                    return [u for u, b in told if b["email"] == who + "@example.com"]
                order("early")
                check("community, off: nothing is sent and the page after paying says nothing about it",
                      door.sync() == (0, 0) and not told and "community" not in claim("cs_test_cearly") and "5 Minutes to Freedom" not in wpage() and "<!--five-->" not in wpage())
                os.environ.update(COMMUNITY_URL="https://club.example.test/login-with-code?redirect=/communities/groups/five/home", COMMUNITY_IN_HOOK=IN)
                check("community: one address missing, or one that is not https, and it stays off", not community.on() and (os.environ.update(COMMUNITY_OUT_HOOK="http://crm.example.test/out") or not community.on()))
                os.environ["COMMUNITY_OUT_HOOK"] = OUT
                door.sync()
                check("community: someone who paid before it was switched on is let in the moment it is, with their name", said("early") == ["in"]
                      and next(b for u, b in told if b["email"] == "early@example.com") == {"email": "early@example.com", "first_name": "Pat", "last_name": "Lee Buyer", "access": "in"}, told[:3])
                n = len(told)
                door.sync()
                check("community: nobody is told twice", len(told) == n)
                order("old", 4700)
                door.sync()
                check("community: another price does not open it, and that page stays as it was", not said("old") and "community" not in claim("cs_test_cold"))
                order("year", 99700)
                works_now[0] = False
                r1 = door.sync()
                works_now[0] = True
                r2 = door.sync()
                check("community: a message that did not get through goes again", r1 == (0, 1) and r2 == (1, 0) and said("year") == ["in", "in"], (r1, r2))
                c = claim("cs_test_cyear")
                check("community: their page after paying opens with it, and shows only part of their email", c.get("community") is True and c.get("state") == "ok" and c.get("email") == "ye***@example.com", c)
                csub = lambda who, st, typ="deleted": hook(ev("customer.subscription." + typ, {"object": "subscription", "customer": "cus_c" + who, "status": st, "items": sub("x")["items"]}))  # noqa: E731
                csub("early", "active", "updated")
                door.sync()
                check("community: a cancel set for the end of the month changes nothing today", said("early") == ["in"])
                csub("early", "canceled")
                door.sync()
                check("community: canceled at once, they still keep the days they paid for", brec("early@example.com").get("status") == "lapsed" and said("early") == ["in"])
                real_today = door.today
                door.today = lambda: real_today() + timedelta(days=40)
                os.environ["COMMUNITY_URL"] = os.environ["COMMUNITY_URL"]
                door.sync()
                check("community: when those days are over they come out", said("early") == ["in", "out"], said("early"))
                door.today = real_today
                hook(ev("charge.refunded", {"object": "charge", "customer": "cus_cyear", "refunded": True, "amount": 99700, "description": "Subscription creation", "billing_details": {"email": "year@example.com"}}))
                told_year = len(said("year"))
                door.sync()
                check("community: a full refund takes them out right away", said("year")[told_year:] == ["out"] and "community" not in claim("cs_test_cyear"), said("year"))
                order("year", 12700, sid="cs_test_cyear2", at=int(time.time()) + 9000)
                door.sync()
                check("community: if they buy again they are let in again", said("year")[-1] == "in")
                post(bp + "/admin/billing", {"action": "manual", "email": "year@example.com", "on": True}, akey)
                n = len(told)
                csub("year", "canceled")
                door.sync()
                check("community: someone set by hand is left to the hand", len(told) == n)
                for i in range(60):
                    order("room%d" % i)
                n = len(told)
                got = door.sync()
                check("community: a full room buying at once all get in, each told once", got == (60, 0) and len(told) - n == 60 and len({b["email"] for _, b in told[n:]}) == 60, got)
                # the pages
                os.environ.update(BUILDROOM_GHL_OFFER_URL="https://sale.example.test/ghl", BUILDROOM_EVENT_FILE_URL="https://event.example.test/my-file",
                                  BUILDROOM_PLAN_MONTH_URL="https://buy.example.test/month", BUILDROOM_PLAN_YEAR_URL="https://buy.example.test/year")
                real_before = community.before_start
                community.before_start = lambda now=None: True
                wp, pl = wpage(), urllib.request.urlopen(bp + "/plans", timeout=10).read().decode()
                check("community: the page after paying goes community, set up, then wait for January 11, and the Go High Level button says to wait",
                      0 < wp.index('id="community" hidden') < wp.index('id="steps" hidden') < wp.index('id="dayone" hidden') < wp.index('id="ghl"') and "Wait for Monday, January 11 to press this." in wp
                      and "On January 11, start my 60 free days" in wp and 'href="https://club.example.test/login-with-code?redirect=/communities/groups/five/home"' in wp and "{{" not in wp)
                check("community: no private address and no dash on any page", "hook/" not in wp + pl and not re.search("[\u2013\u2014]", wp + pl))
                check("plans page: the program and its start day show, and the guarantee waits for an address to write to",
                      "5 Minutes to Freedom is part of Studio" in pl and "Everyone starts together on Monday, January 11" in pl and "money back" not in pl)
                os.environ["REFUND_CONTACT"] = "refunds@example.test"
                pl = urllib.request.urlopen(bp + "/plans", timeout=10).read().decode()
                check("plans page: with that address, his guarantee stands under both buy buttons, beside the prices and in the questions",
                      pl.count("30-day, no questions asked, no hassle, money back guarantee") == 5 and "counts from the day you join" in pl and "mailto:refunds@example.test" in pl and "{{" not in pl)
                community.before_start = lambda now=None: False
                wp, pl = wpage(), urllib.request.urlopen(bp + "/plans", timeout=10).read().decode()
                check("community: from January 11 on, nothing tells a new buyer to wait for a day that has passed", "January 11" not in wp and "January 11" not in pl and "5 Minutes to Freedom" in wp and "5 Minutes to Freedom" in pl)
                community.before_start = real_before
                edge = _dt(2027, 1, 11, 8, tzinfo=_tz.utc)
                check("community: the waiting ends at midnight Pacific on January 11", community.before_start(edge - timedelta(seconds=1)) and not community.before_start(edge))
                n, naps = len(told), []
                os.environ["COMMUNITY_TEST"] = "pat@example.com 600 240"
                check("community: with the community on, a made-up buyer is never sent", door.rehearse(naps.append) == 0 and len(told) == n)
                os.environ.pop("COMMUNITY_URL")
                check("community: before it is on, one made-up buyer goes in, out, in and out, then it stops", door.rehearse(naps.append) == 4 and naps == [2, 2, 600, 240]
                      and [u for u, _ in told[n:]] == ["in", "out", "in", "out"] and {b["email"] for _, b in told[n:]} == {"pat@example.com"} and door.sync() == (0, 0))
                os.environ["COMMUNITY_TEST"] = "someone@real-person.test 600 240"
                check("community: a real address is never used for that", door.rehearse(naps.append) == 0)
            finally:
                for k, v in ckeep.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v

            # ---- the public plans page (plans.html) ------------------------------------------
            def page(path):
                try:
                    return urllib.request.urlopen(bp + path, timeout=10).read().decode()
                except urllib.error.HTTPError as e:
                    return "HTTP %d" % e.code
            is_guide = lambda h: "Quick Start Guide" in h and "const TOOLS = [" in h
            for k in ("BUILDROOM_PLAN_TRIAL_URL", "BUILDROOM_PLAN_MONTH_URL", "BUILDROOM_PLAN_YEAR_URL"):
                os.environ.pop(k, None)
            check("plans page: not set up, the root is still the guide and /plans is not found", is_guide(page("/")) and page("/plans") == "HTTP 404")
            def art(name):
                try:
                    r = urllib.request.urlopen(bp + "/plans/art/" + name, timeout=10)
                    return r.headers.get("Content-Type"), r.read()
                except urllib.error.HTTPError as e:
                    return "HTTP %d" % e.code, b""
            check("plans page: not set up, its pictures are not served either", art("hero.jpg")[0] == "HTTP 404")
            os.environ["BUILDROOM_PLAN_MONTH_URL"] = "https://buy.example.test/month"
            check("plans page: one checkout link alone does not show it", is_guide(page("/")) and page("/plans") == "HTTP 404")
            os.environ["BUILDROOM_PLAN_YEAR_URL"] = "http://buy.example.test/year"
            check("plans page: a checkout link that is not https does not show it", is_guide(page("/")) and page("/plans") == "HTTP 404")
            os.environ["BUILDROOM_PLAN_YEAR_URL"] = "https://buy.example.test/year?a=1&b=2"
            pl = page("/")
            n_tools = len(papp.content.skills())
            check("plans page: set up, the root and /plans show it with both checkout links",
                  pl == page("/plans") and not is_guide(pl) and pl.count('href="https://buy.example.test/month"') == 2
                  and pl.count('href="https://buy.example.test/year?a=1&amp;b=2"') == 2 and "{{" not in pl)
            check("plans page: the guide keeps its own address", is_guide(page("/guide")))
            check("plans page: it says a subscription covers one business, and who to contact to change it",
                  "A subscription covers one business." in pl and "for one business</li>" in pl and "contact the AI Momentum Studio team<!--/nosupport--> and we will set you up" in pl and "{{SUPPORT}}" not in pl)
            os.environ["BUILDROOM_SUPPORT_EMAIL"] = "help@example.test"
            check("plans page: with a support address set, it gives the address", "email help@example.test<!--/support--> and we will set you up" in page("/plans"))
            os.environ.pop("BUILDROOM_SUPPORT_EMAIL", None)
            used = sorted(set(re.findall(r'src="/plans/art/([^"]+)"', pl)))
            check("plans page: it shows three pictures, each served as a JPEG, each with words for a screen reader or marked as decoration",
                  used == ["desk.jpg", "file.jpg", "hero.jpg"] and all(art(n)[0] == "image/jpeg" and art(n)[1][:3] == b"\xff\xd8\xff" for n in used)
                  and len(re.findall(r'<img [^>]*alt="', pl)) == 3, used)
            check("plans page: no other file can be asked for through the picture address",
                  art("../server.py")[0] == "HTTP 404" and art("plans.html")[0] == "HTTP 404" and art("nothing.jpg")[0] == "HTTP 404")
            check("plans page: both prices, no trial, and it says plainly that both plans renew",
                  pl.index("$997 <small>for the year</small>") < pl.index("$127 <small>a month</small>") and "Cancel any time." in pl and "There is no free trial." in pl
                  and "every month after that until you cancel" in pl and "every year after that until you cancel" in pl
                  and not re.search(r"\$(1|47|67|497)\b(?!,)", pl) and "12 months at $127 is $1,524, so the year saves you <b>$527</b>." in pl and 12 * 127 - 997 == 527 and "{{TRIAL_URL}}" not in pl)
            check("plans page: the tool count is the live one", ("adds %d guided tools" % n_tools) in pl and ("All %d tools" % n_tools) in pl, n_tools)
            guide_names = set(re.findall(r'\n \["\w+","[\w-]+","([^"]+)"', page("/guide")))
            named = re.findall(r'<b class="t">([^<]+)</b>', pl)
            check("plans page: every tool it names is a real tool in the guide", len(named) >= 12 and not [n for n in named if n.replace("&amp;", "&") not in guide_names],
                  [n for n in named if n.replace("&amp;", "&") not in guide_names])
            check("plans page: no dashes, no promised results",
                  not re.search("[\u2013\u2014]", pl) and not re.search(r"guarantee[ds]? (you|results|leads)|you will (get|earn|make) ", pl, re.I))
            check("plans page: the cancel answer links to the billing page when one is set",
                  'href="https://pay.example.test/card"' in pl and "Contact the" not in pl and "<!--manage-->" in pl)
            was_url = os.environ.pop("BUILDROOM_BILLING_URL", None)
            pl2 = page("/plans")
            if was_url:
                os.environ["BUILDROOM_BILLING_URL"] = was_url
            check("plans page: with no billing page it says who to contact instead", "pay.example.test" not in pl2 and "{{MANAGE_URL}}" not in pl2 and "Contact the" in pl2)

            # the $1 trial: its link alone shows the page, and the page then leads with it
            for k in ("BUILDROOM_PLAN_MONTH_URL", "BUILDROOM_PLAN_YEAR_URL"):
                os.environ.pop(k, None)
            os.environ["BUILDROOM_PLAN_TRIAL_URL"] = "http://buy.example.test/trial"
            check("plans page: a trial link that is not https does not show it", is_guide(page("/")) and page("/plans") == "HTTP 404")
            os.environ["BUILDROOM_PLAN_TRIAL_URL"] = "https://buy.example.test/trial"
            tp = page("/")
            check("plans page: the trial link alone shows it at the root and /plans; the top button goes to the terms, every other button to the trial",
                  tp == page("/plans") and not is_guide(tp) and tp.count('href="https://buy.example.test/trial"') == 5 and 'href="#offer">See the $1 offer and terms</a>' in tp
                  and "buy.example.test/month" not in tp and "buy.example.test/year" not in tp and "{{" not in tp)
            check("plans page: with only the trial it shows no monthly or yearly card and no empty link",
                  'id="buy-trial"' in tp and 'id="buy-month"' not in tp and 'id="buy-year"' not in tp and 'href=""' not in tp)
            check("plans page: the trial terms are plain: $1 today, $47 a month after 30 days, until you cancel",
                  "$1 <small>for 30 days</small>" in tp and "After 30 days it becomes $47 a month, until you cancel." in tp
                  and "After 30 days, $47 is charged and then every month after that until you cancel." in tp
                  and "you are not charged the $47" in tp and "There is no free trial." not in tp and "a year</small>" not in tp)
            check("plans page: it makes no promise about how or when the link arrives (delivery is not yet proven end to end)",
                  not [w for w in ("right after", "After checkout you get", "your personal link is shown", "help you get it") for h in (tp, pl) if w in h])
            check("plans page: with the trial, no dashes and no promised results",
                  not re.search("[\u2013\u2014]", tp) and not re.search(r"guarantee[ds]? (you|results|leads)|you will (get|earn|make) ", tp, re.I))
            named_t = re.findall(r'<b class="t">([^<]+)</b>', tp)
            check("plans page: with the trial, every tool it names is a real tool in the guide", named_t and not [n for n in named_t if n.replace("&amp;", "&") not in guide_names],
                  [n for n in named_t if n.replace("&amp;", "&") not in guide_names])
            os.environ["BUILDROOM_PLAN_MONTH_URL"] = "https://buy.example.test/month"
            tp = page("/plans")
            check("plans page: trial and monthly links set, both offers show and the yearly does not",
                  'id="buy-trial"' in tp and 'id="buy-month"' in tp and 'id="buy-year"' not in tp and "a year</small>" not in tp)
            os.environ["BUILDROOM_PLAN_YEAR_URL"] = "https://buy.example.test/year"
            tp = page("/plans")
            check("plans page: all three links set, all three offers show and it still leads with the trial",
                  'id="buy-trial"' in tp and 'id="buy-month"' in tp and 'id="buy-year"' in tp and "There is no free trial." not in tp
                  and tp.index('id="buy-trial"') < tp.index('id="buy-month"') and "The yearly plan renews every year at $997." in tp)

            # the pre-launch sale: only with the trial, only before a real end date with its UTC offset
            os.environ.pop("BUILDROOM_PROMO_ENDS", None)
            check("plans page: the sticky bar and the mid-page band show the recurring terms next to their button",
                  '<p><b>$1 today</b>, then $47 a month until you cancel</p><a class="btn gold small" href="https://buy.example.test/trial">' in tp
                  and "<b>$1 today</b>, then $47 a month until you cancel. Cancel before the 30 days are up" in tp)
            check("pre-launch sale: no end date set, no sale on the page", "custom GPT" not in tp and "$97" not in tp and 'class="clock"' not in tp)
            os.environ["BUILDROOM_PROMO_ENDS"] = "preview"
            tp = page("/plans")
            check("pre-launch sale: preview shows it with a labeled placeholder and no countdown end",
                  "For our custom GPT buyers: seven-day pre-launch sale" in tp and "[END DATE, TIME AND TIME ZONE NOT SET]" in tp and 'data-end=""' in tp
                  and "then $47 a month until you cancel." in tp and "the planned price is $97 a month, or $997 a year." in tp
                  and "not a custom GPT. Its setup steps are for the Claude desktop app or ChatGPT" in tp)
            os.environ["BUILDROOM_PROMO_ENDS"] = "2099-01-15T23:59:00-07:00"
            tp = page("/plans")
            check("pre-launch sale: a real end date shows the date, time and offset, and the countdown runs to that one moment",
                  "Thursday, January 15, 2099 at 11:59 PM (UTC-07:00)" in tp and 'data-end="2099-01-15T23:59:00-07:00"' in tp
                  and "[END DATE" not in tp and "{{" not in tp, re.findall(r"Sale ends</span><span class=\"cd\">[^<]*", tp))
            check("pre-launch sale: no dashes, no promised results, no rate lock",
                  not re.search("[\u2013\u2014]", tp) and not re.search(r"lock(ed)? in|forever|for life|price (is )?guaranteed", tp, re.I))
            os.environ["BUILDROOM_PROMO_ENDS"] = "2099-12-23T23:59:00-08:00"
            check("pre-launch sale: a Pacific Standard Time end is named as such",
                  "Wednesday, December 23, 2099 at 11:59 PM (Pacific Standard Time, UTC-08:00)" in page("/plans"))
            for bad in ("2000-01-01T00:00:00-07:00", "2099-01-15T23:59:00", "next friday"):
                os.environ["BUILDROOM_PROMO_ENDS"] = bad
                check("pre-launch sale: hidden for a past date, a date with no offset, or a value that is not a date (%s)" % bad,
                      "custom GPT" not in page("/plans"))
            os.environ["BUILDROOM_PROMO_ENDS"] = "preview"
            os.environ.pop("BUILDROOM_PLAN_TRIAL_URL", None)
            check("pre-launch sale: never shown without the trial link", "custom GPT" not in page("/plans"))
            os.environ.pop("BUILDROOM_PROMO_ENDS", None)

            hp.shutdown()

            # the one-off sync against Stripe, with Stripe's answers faked
            import io, contextlib
            now_ts = int(time.time())
            fake = {"invoices": [{"id": "in_1", "created": now_ts - 86400, "customer": "cus_s", "customer_email": "sub@example.com",
                                  "lines": {"data": [{"price": {"product": "prod_BR"}, "period": {"end": ts(today + timedelta(days=20))}}]}}],
                    "subscriptions": [],
                    "charges": [{"id": "ch_k", "status": "succeeded", "created": now_ts - 86400 * 60, "customer": "cus_k", "amount": 29700,
                                 "description": "Purchase of The AI Momentum Studio via Keap. Invoice ID 2.", "billing_details": {"email": "keap@example.com"}, "refunded": False}]}
            real_get = billing.stripe_get
            billing.stripe_get = lambda path, params=None: {"data": fake.get(path.split("/")[0], []), "has_more": False}
            os.environ["STRIPE_API_KEY"] = "rk_test_fake"
            sdir = tmp / "syncdata"
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = billing.main(["sync", "--builders", str(pmf), "--data-dir", str(sdir)])
            o = out.getvalue()
            check("sync: a dry run lists what payments say and writes nothing",
                  rc == 0 and "sub@example.com" in o and "allowed" in o and "Dry run" in o and not (sdir / "billing.json").exists(), o[-600:])
            check("sync: an old monthly Keap charge shows as stopped, and builders with no payment are listed for Manual",
                  any(l.startswith("keap@example.com") and "stopped" in l for l in o.splitlines()) and "comp@example.com" in o.split("no AI Momentum Studio payment")[1])
            with contextlib.redirect_stdout(io.StringIO()):
                rc = billing.main(["sync", "--builders", str(pmf), "--data-dir", str(sdir), "--apply"])
            check("sync: --apply writes billing.json", rc == 0 and "sub@example.com" in (sdir / "billing.json").read_text())
            billing.stripe_get = real_get
        finally:
            for k in ("BUILDROOM_PLAN_TRIAL_URL", "BUILDROOM_PLAN_MONTH_URL", "BUILDROOM_PLAN_YEAR_URL", "BUILDROOM_PROMO_ENDS"):
                os.environ.pop(k, None)
            for k, v in pkeep.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

        src = (CON / "server.py").read_text()
        check("usage: standard library only", all(l.split()[1].split(".")[0] in {"json", "re", "datetime", "pathlib"}
              for l in (CON / "usage.py").read_text().splitlines() if l.startswith(("import ", "from "))))
        check("server: no third-party imports (runs on any Python host)",
              all(m.strip().split(".")[0] in {"argparse", "base64", "functools", "hashlib", "hmac", "json", "os", "re", "secrets", "sys", "threading", "time", "datetime", "http", "pathlib", "join", "usage", "bonus_check", "community", "billing"}
                  for l in src.splitlines() if l.startswith(("import ", "from "))
                  for m in (l.split()[1:2] if l.startswith("from ") else l.split("#")[0][7:].split(","))))
        check("server: the request log is silenced (paths can carry keys)", "def log_message" in src)
        check("server: access source is swappable (allowlist now, GoHighLevel later)", "BUILDROOM_MEMBER_SOURCE" in src and "gohighlevel" in src)
        df = (CON / "Dockerfile").read_text()
        check("Dockerfile ships every Python file the server imports", all(f"studio/connector/{m}.py" in df for m in ("server", "join", "usage", "billing", "builders")))
        gi = (CON / ".gitignore").read_text()
        check(".gitignore keeps builders.json and usage.jsonl out of git", "builders.json" in gi and "usage.jsonl" in gi)
        check("no em dashes in the connector", not any("—" in p.read_text() for p in CON.glob("*") if p.is_file() and p.suffix != ".jpg"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    passed = sum(RESULTS)
    print(f"\n{passed}/{len(RESULTS)} checks passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
