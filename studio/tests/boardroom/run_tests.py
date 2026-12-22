#!/usr/bin/env python3
"""The boardroom: the minutes file, its page, the list of meetings, and the words that make it a room the builder can argue in.

Usage:  python3 studio/tests/boardroom/run_tests.py
Everything runs offline in a temporary folder. The clinic is made up. Without Node and Playwright the browser checks are skipped, and say so.
"""
import sys
sys.dont_write_bytecode = True
import html, json, os, re, shutil, subprocess, tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SK = ROOT / "skills/studio-boardroom"
BM = SK / "scripts/board_minutes.py"
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  [{str(detail)[:600]}]" if detail and not ok else ""))


def run(w, *a, send=None):
    r = subprocess.run([sys.executable, "-B", str(BM), *map(str, a)], capture_output=True, text=True, cwd=w, input=json.dumps(send) if isinstance(send, dict) else send)
    return r.returncode, r.stdout + r.stderr


SAYS = {"CEO": "Nobody in this town owns the weekend. The thesis is right, so start.", "CFO": "Four hours costs $610. A visit is $94. That is seven visits, and I have no Saturday number.",
        "CMO": "Nine people booked somewhere else. They did not complain. They just left.", "CSO": "It depends on who moves first, and nothing in your file says."}


def start(sides=("for", "against", "for", "depends"), **k):
    return dict({"date": "2026-12-22", "language": "en", "business": "Foxglove Veterinary Care", "builder": "Dana", "short_name": "saturdays", "question": "Should we open on Saturdays?",
                 "facts": [{"fact": "Nine people booked somewhere else", "from": "front desk notes"}, {"fact": "Route 9 is closed on Saturdays", "from": "assumption"}],
                 "positions": dict(zip(("CEO", "CFO", "CMO", "CSO"), sides)), "turns": [{"who": s, "says": t} for s, t in SAYS.items()] + [{"who": "CFO", "says": "Dana, does the front desk write down everyone who asks?"}]}, **k)


CALL = {"headline": "Open Saturdays, for eight weeks first.", "call": {"call": "Run Saturdays from February 6 to March 27.", "because": "The clients are already leaving.", "unless": "Fewer than seven visits, three Saturdays in a row."}}
ODD = "no they dont!! \"fridays\" nobody writes <b>anything</b> down & i counted 23 calls"
TO = ("--to", "2026-12-22 saturdays.json")


def text(h):
    return html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(style|script).*?</\1>", "", h, flags=re.S)))


def meeting(w):
    """One whole meeting, saved the way the session saves it: an exchange at a time."""
    rc, out = run(w, "save", "-", send=start())
    f = w / "Boardroom/2026-12-22 saturdays.json"
    check("save: the first save starts a meeting, names its file by date and short name, and says where it is", rc == 0 and f.is_file() and "2026-12-22 saturdays.json" in out, out)
    rc, out = run(w, "save", "-", *TO, send={"turns": [{"who": "Builder", "to": "CFO", "says": ODD}, {"who": "CFO", "says": "You're right, it is not one a week."}],
                                             "facts": [{"fact": "23 calls about Saturday in two weeks", "from": "you, today"}], "moves": [{"who": "CFO", "to": "for", "because": "Your count of 23 calls is far above the notes."}]})
    m = json.loads(f.read_text("utf-8"))
    check("save: an exchange is added at the end, and the builder's words are kept exactly as said", rc == 0 and len(m["turns"]) == 7 and m["turns"][5]["says"] == ODD and len(m["facts"]) == 3, out)
    run(w, "save", "-", *TO, send=CALL)
    rc, out = run(w, "save", "-", *TO, send={"turns": [{"who": "Builder", "to": "Chair", "says": "ok thats the decision"}], "decision": {"agrees": True}, "first_action": "Ask the team who wants Saturdays", "owner": "Dana", "check": "2027-03-29", "date": "2026-12-22"})
    rc, out = run(w, "page", "saturdays")
    h = f.with_suffix(".html").read_text("utf-8") if f.with_suffix(".html").is_file() else ""
    t = " ".join(text(h).split())
    check("page: the headline is what stands, and the chair's call says it is the one that stands", rc == 0 and "<h1>Open Saturdays, for eight weeks first.</h1>" in h and "The chairperson's call You agreed, so this one stands." in t and "What would change it: Fewer than seven visits" in t, t[:900])
    check("page: the lights read CEO, CFO, CMO and CSO, and each argument carries that seat's name", all(f">{s}</text>" in h for s in SAYS) and all(f"{s}, {n}" in t for s, n in (("CEO", "The Architect"), ("CFO", "The Scorekeeper"), ("CMO", "The Advocate"), ("CSO", "The Strategist"))))
    check("page: a moved seat shows where it started, where it is now and why, on the scale and in the discussion", "Started against. Now for. Your count of 23 calls" in t and "CFO, The Scorekeeper changed position: against to for." in t and 'stroke-dasharray="3 6"' in h, t[:1500])
    d = t[t.index("The discussion"):]
    order = [d.find(x) for x in ("Nobody in this town", "Dana, does the front desk", "nobody writes <b>anything</b> down", "it is not one a week", "changed position", "Run Saturdays from February 6", "ok thats the decision", "You decided")]
    check("page: the whole exchange is there, in order, with the builder's words under their own name", -1 not in order and order == sorted(order) and "Dana to CFO" in d and "<b>anything</b>" not in h, order)
    check("page: facts carry their source, an assumption is called one, and the next step has its owner and check date", "Route 9 is closed on Saturdays assumption" in t and "Ask the team who wants Saturdays Dana" in t and "March 29, 2027" in t)
    check("page: one file that fetches nothing", not re.search(r'(src|href)="https?:', h) and "<link" not in h)
    return f


def shapes(root):
    w = root / "shapes"
    w.mkdir()

    def made(name, *ups, lang="en"):
        d = w / name
        d.mkdir()
        for n, u in enumerate(ups):
            rc, out = run(d, "save", "-", *(TO if n else ()), send=u)
            if rc:
                return out, ""
        rc, out = run(d, "page")
        h = next((d / "Boardroom").glob("2026*.html")).read_text("utf-8")
        return " ".join(text(h).split()), h
    t, h = made("tie", start(("for", "against", "for", "against")), CALL)
    check("a tie: two and two is said plainly, the beam is level, and nobody is moved to break it", "2 for, 2 against. Nobody changed position." in t and "The beam is level" in t and "No decision recorded yet" in t, t[:700])
    t, h = made("depends", start(("for", "depends", "depends", "against")), CALL)
    check("a seat that says it depends stands over the middle, on neither side", "It depends 2" in t and "A light over the middle has not picked a side." in t and "For 1" in t and "Against 1" in t, t[:900])
    t, h = made("over", start(), CALL, {"objection": "You are spending wages before anyone has booked.", "headline": "Open every Saturday, no trial.", "decision": {"call": "were opening every saturday, no trial", "because": "i already told clients"}, "watch": "Fewer than five visits by March."})
    check("an overruled chair: both are shown, the chair's is marked, and the builder's is the one that stands", "The chairperson's call Overruled Run Saturdays" in t and "Your decision. This is the one that stands. were opening every saturday, no trial" in t and "<h1>Open every Saturday, no trial.</h1>" in h, t[:2500])
    check("an overruled chair: the strongest reason is there once, and the check is the builder's own, not the chair's", t.count("You are spending wages before anyone has booked.") == 1 and "Look at this again" not in t and 'class="ver was"' in h)
    t, h = made("skip", dict(start(), skipped=True), CALL)
    check("a skipped question: the page says it was skipped because they asked", "The question was skipped, at your request." in t)
    long_ = "This is a point worth making slowly, because it has a number in it: 23. " * 30
    t, h = made("long", start(), *[{"turns": [{"who": "Builder", "to": "CFO", "says": f"{n}. {long_}"}, {"who": "CFO", "says": f"{n}. No."}]} for n in range(12)], CALL)
    check("a long argument: every one of 29 turns is on the page, whole", h.count('class="tn ') == 29 and t.count("a number in it: 23.") == 360, h.count('class="tn '))
    t, h = made("open", start())
    check("a meeting left before the call: it says there is no call, and invents none", "The board has not made its call yet." in t and "The chairperson's call" not in t)
    t, h = made("parked", start(), CALL, {"headline": "Waiting for the January numbers.", "decision": {"parked": True, "because": "The January numbers come first."}})
    check("a parked decision is called parked, not decided", "Parked" in t and "Decided" not in t and "You agreed" not in t, t[:400])
    es = start(language="es", question="¿Abrimos los sábados?", builder="")
    del es["builder"]
    t, h = made("es", es, {"turns": [{"who": "Builder", "to": "CFO", "says": "no es cierto"}], "moves": [{"who": "CFO", "to": "depends", "because": "Contaste 23 llamadas."}]}, dict(CALL, headline="Abre los sábados, primero ocho semanas."), {"decision": {"agrees": True}, "date": "2026-12-22"})
    left = [x for x in ("The discussion", "changed position", "Started", "Decided", "Everyone", "What the board", "The chairperson", "for,", "against", "undecided", "You", "Boardroom<", "The call") if x in t.replace("Nobody in this town", "").replace("your file", "").replace("You", "", 0)]
    check("Spanish: the page's own words are Spanish, with accents, and none are left in English", 'lang="es"' in h and "La conversación" in t and "CFO, El Guardián de los Números cambió de posición: antes en contra, ahora sin decidir." in t and "Tú a CFO" in t and "Decidido el 22 de diciembre" in t and not left, (left, t[:700]))


def rules(root):
    """What cannot be saved, and what is said about it. The file on disk is the same after every refusal."""
    w = root / "rules"
    w.mkdir()
    run(w, "save", "-", send=start())
    f = w / "Boardroom/2026-12-22 saturdays.json"
    was = f.read_bytes()
    for name, up, want in (
            ("a seat moved with no reason", {"moves": [{"who": "CFO", "to": "for"}]}, "Being asked again is not a reason"),
            ("a seat moved to where it is", {"moves": [{"who": "CEO", "to": "for", "because": "x"}]}, "CEO is already for"),
            ("a starting position rewritten later", {"positions": {"CFO": "for"}}, "goes in moves"),
            ("a fact with no source", {"facts": [{"fact": "Everyone wants it"}]}, "\"from\""),
            ("a turn by someone who is not in the room", {"turns": [{"who": "COO", "says": "hi"}]}, "CEO, CFO, CMO, CSO, Chair, Builder"),
            ("a call with nothing that would change it", {"headline": "x", "call": {"call": "Do it."}}, "unless"),
            ("agreeing before there is a call", {"decision": {"agrees": True}}, "once there is a call"),
            ("a call with no headline", {"call": CALL["call"]}, "headline"),
            ("a field that does not exist", {"postions": {}}, "no field called postions"),
            ("a check date in another shape", {"check": "3/29/2027"}, "2026-12-31")):
        rc, out = run(w, "save", "-", *TO, send=up)
        check(f"refused: {name}", rc == 1 and want in out and "Traceback" not in out and f.read_bytes() == was, out)
    rc, out = run(w, "save", "-", *TO, send='{"turns": [}')
    check("refused: an update that is not JSON, with its line, and nothing changes", rc == 1 and "near line 1" in out and f.read_bytes() == was, out)
    # two meetings on one day, and one question asked twice
    run(w, "save", "-", send=start(short_name="prices", question="Should I raise my prices?"))
    rc, out = run(w, "save", "-", send=start())
    names = sorted(p.name for p in (w / "Boardroom").glob("*.json"))
    check("two meetings on one day: each has its own file, even on the same question", names == ["2026-12-22 prices.json", "2026-12-22 saturdays-2.json", "2026-12-22 saturdays.json"] and f.read_bytes() == was, names)
    rc, out = run(w, "show", "saturdays")
    check("a name that fits two meetings is asked about, never guessed", rc == 1 and "2 meetings match" in out and "saturdays-2" in out, out)
    old = json.loads(f.read_text("utf-8"))
    old["calls"] = [dict(CALL["call"], at=5)]
    f.write_text(json.dumps(old), encoding="utf-8")
    rc, out = run(w, "show", "2026-12-22 saturdays.json")
    check("an older file that lacks only what a page needs is still opened", rc == 0 and "Call: Run Saturdays" in out, out)
    f.write_bytes(was)
    # a damaged file
    run(w, "save", "-", *TO, send={"turns": [{"who": "Chair", "says": "Go on."}]})
    broken = f.read_text("utf-8")[:-200]
    f.write_text(broken, encoding="utf-8")
    rc, out = run(w, "save", "-", *TO, send={"turns": [{"who": "Chair", "says": "Again."}]})
    check("a damaged file: named with its line, left as it is, and the copy before it is offered", rc == 1 and "is damaged near line" in out and ".before" in out and f.read_text("utf-8") == broken and (w / "Boardroom/.before" / f.name).read_bytes() == was, out)
    rc, out = run(w, "list")
    check("a damaged file: the list still shows the other meetings, and says which one it could not read", rc == 0 and "DAMAGED  2026-12-22 saturdays.json" in out and "Should I raise my prices?" in out, out)
    rc, out = run(w, "page", "--today", "2027-04-01")
    ix = (w / "Boardroom/Board_Minutes.html").read_text("utf-8")
    check("a damaged file: the list page shows it as unreadable, and makes no page for it", rc == 0 and "This file cannot be read" in ix and not f.with_suffix(".html").exists() and 'href="2026-12-22%20prices.html"' in ix, out)


def later(w, f):
    rc, out = run(w, "save", "-", send=start(date="2026-11-03", short_name="bookkeeper", question="Should I hire a bookkeeper?"))
    run(w, "save", "-", "--to", "bookkeeper", send=dict(CALL, headline="Hire a bookkeeper after the holidays.", decision={"agrees": True}, check="2026-12-15"))
    rc, out = run(w, "list")
    check("list: newest first, with question, decision and check date", rc == 0 and out.index("2026-12-22") < out.index("2026-11-03") and "check: 2026-12-15" in out and "agreed: Run Saturdays" in out, out)
    rc, out = run(w, "list", "calls")
    check("list: finds a meeting by a word anyone said", "Saturdays?" in out and "bookkeeper" not in out, out)
    rc, out = run(w, "list", "parking")
    check("list: says so when nothing matches", "No meeting mentions that" in out, out)
    rc, out = run(w, "show", "Saturdays")
    check("show: gives each seat's last position and why it moved, to reopen from", "CFO: for (began against; moved because: Your count" in out and "CSO: depends" in out and "Would change it:" in out, out)
    was = json.loads(f.read_text("utf-8"))
    rc, out = run(w, "save", "-", "--to", "saturdays", send={"date": "2027-01-29", "new": "17 visits are booked for the first two Saturdays.", "moves": [{"who": "CSO", "to": "for", "because": "17 bookings."}], "turns": [{"who": "CSO", "says": "Then we go."}]})
    m = json.loads(f.read_text("utf-8"))
    rc2, _ = run(w, "page", "saturdays", "--today", "2027-01-30")
    t = " ".join(text(f.with_suffix(".html").read_text("utf-8")).split())
    check("reopen: carries on in the same file from the last position, and everything said before is still there", rc == 0 and m["turns"][:len(was["turns"])] == was["turns"] and m["date"] == "2026-12-22" and "Reopened January 29. New since then: 17 visits are booked" in t and "CSO, The Strategist changed position: undecided to for." in t, out)
    ix = (w / "Boardroom/Board_Minutes.html").read_text("utf-8")
    t = " ".join(text(ix).split())
    check("index: every meeting with its question, what stands and its check date; one past its date is marked", "2 decisions on the record. One is due for a second look." in t and "Check date passed: December 15, 2026" in t and "Check on March 29, 2027" in t and "You took the chair's call: Hire a bookkeeper after the holidays." in t, t[:900])
    links = re.findall(r'<a href="([^"]+)"', ix)
    from urllib.parse import unquote
    check("index: every link opens a page that is there", len(links) == 2 and all((w / "Boardroom" / unquote(x)).is_file() for x in links), links)


def vault(root):
    w = root / "vault"
    (w / ".obsidian").mkdir(parents=True)
    (w / "VAULT.md").write_text("- Never read: Boardroom\n", encoding="utf-8")
    rc, out = run(w, "save", "-", send=start())
    check("vault: a folder the builder closed gets no minutes, and says so", rc == 1 and "off limits in VAULT.md" in out and not (w / "Boardroom").exists(), out)
    (w / "VAULT.md").write_text("- Session notes: off\n", encoding="utf-8")
    check("vault: session notes off means none are kept there", run(w, "save", "-", send=start())[0] == 1 and not (w / "Boardroom").exists())
    (w / "VAULT.md").write_text("- Sessions may read my notes: never\n", encoding="utf-8")
    ok = run(w, "save", "-", send=start())[0] == 0 and run(w, "list")[0] == 0
    check("vault: otherwise the builder's own minutes can be kept and reopened", ok)
    (w / "Boardroom/2026-12-22 Private.md").write_text("zzsecret", encoding="utf-8")
    (w / "Boardroom/notes.json").write_text('{"question": "zzsecret"}', encoding="utf-8")
    (w / "diary.json").write_text('{"question": "zzsecret"}', encoding="utf-8")
    (w / "Boardroom/2026-12-23 link.json").symlink_to(w / "diary.json")
    rc, out = run(w, "list", "zzsecret")
    rc2, out2 = run(w, "show", "../diary.json")
    check("vault: it opens the minutes it made and nothing else, a shortcut in the folder included", "zzsecret" not in out + out2 and "shortcut" in out and rc2 == 1, out + out2)


def words():
    sk, room = (SK / "SKILL.md").read_text("utf-8"), (SK / "references/the-room.md").read_text("utf-8")
    p1, p2 = sk.index("### Phase 1"), sk.index("### Phase 2")
    check("skill: one executive asks the builder one question before the call, the chair waits, and it can be skipped", "asks one pointed question" in sk[p1:p2] and sk[p1:p2].index("asks one pointed question") < sk[p1:p2].index("THE CHAIRPERSON'S CALL") and "just give me the call" in sk[p1:p2])
    check("skill: the ways in after the call are offered in English and Spanish", all(x in sk for x in ("Argue with one of them", "Make two of them argue", "Give a new fact", "Overrule the chair", "Discute con uno", "Haz que dos discutan", "Da un dato nuevo", "Decide otra cosa")))
    check("skill: the detail is in one reference, loaded when the builder argues", sk.count("references/the-room.md") >= 3 and len(sk.encode()) < 11600 and "One exchange per message" in room, len(sk.encode()))
    check("room: only a new fact or an unanswered argument moves a seat; saying it again does not", "It moves only on" in room and "a new fact" in room and "an argument it has not answered" in room and "Saying it again" in room and "is not a reason" in room)
    check("room: an overruled chair objects once, then helps", "**once**, in two sentences" in room and "helps carry it out" in room and "No second warning" in room)
    check("room: the minutes are saved after every exchange, stay on the computer, and never reach the report", "Save after every exchange" in room and "stay on the builder's computer" in room and "goes in `studio_report`" in room.replace("studio_report", "studio_report"))
    check("room: a chat with no folder is covered, and so are the three ways to find a meeting", "In a chat with no folder" in room and all(x in room for x in ("Show me the board minutes", "What did the board say about", "Reopen the board on")))
    j = json.loads(re.search(r"```json\n(.*?)```", room, re.S).group(1))
    sys.path.insert(0, str(SK / "scripts"))
    import board_minutes as bm
    check("room: every field in its example is one the script takes", not set(j) - set(bm.LISTS) - set(bm.WHOLE) - {"date", "positions", "call", "decision", "objection", "new"}, set(j))
    check("no long dashes in what this adds", not re.search("[\u2013\u2014]", room + BM.read_text("utf-8")))
    src = BM.read_text("utf-8")
    check("the script goes nowhere: no network, no shell", not re.search(r"\b(urllib\.request|urlopen|socket|requests|subprocess|os\.system)\b", src))
    sys.path.insert(0, str(ROOT / "connector"))
    import server
    sks = [{"skill": d.name, "description": " ".join(re.search(r"description: \|\n(.*)", (d / "SKILL.md").read_text("utf-8").split("---")[1], re.S).group(1).split())} for d in sorted((ROOT / "skills").iterdir()) if (d / "SKILL.md").is_file()]
    first = lambda n: ([x["skill"].split("-", 1)[1] for x in server.find_sessions(n, sks, server.alike_groups(), server.need_rules(), skips=server.skip_rules())] or [""])[0]
    for n in ("Show me the board minutes", "board minutes", "Reopen the board on Saturdays", "What did the board say about pricing?", "argue with the board", "Muéstrame las actas de la junta", "Reabre la junta sobre los sábados", "¿Qué dijo la junta sobre los precios?"):
        check(f"finder: {n!r} leads to the boardroom", first(n) == "boardroom", first(n))
    for n, want in (("should I raise my prices", "boardroom"), ("prepare interview questions", "idea-lab"), ("what should I charge", "signature-offer")):
        got = first(n)
        check(f"finder: {n!r} is not pulled in by the new phrases", got == want or n.startswith("should I raise") and got in ("margin-check", "boardroom"), got)


def browser(w):
    if not shutil.which("node"):
        print("SKIP  browser checks: no node")
        return
    env = dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip())
    word = "Donaudampfschifffahrtsgesellschaftskapit\u00e4nswitwe"
    u = w / "ugly"
    u.mkdir()
    up = start(question="W" * 60 + "?", builder=word, business=word, agree=word * 3, disagree="x " * 100)
    up["turns"] += [{"who": "Builder", "to": "Chair", "says": "W" * 300}, {"who": "CMO", "says": word * 4}]
    run(u, "save", "-", send=up)
    run(u, "save", "-", *TO, send=dict(CALL, decision={"call": "W" * 90}, first_action="W" * 80, check="2027-01-01"))
    run(u, "page")
    pages = [str(p) for d in (w / "one", w / "shapes/over", w / "shapes/es", u) for p in sorted((d / "Boardroom").glob("*.html"))]
    (w / "job.json").write_text(json.dumps({"pages": pages, "widths": [360, 390, 700, 701, 1200], "contrast": [p for p in pages if "/ugly/" not in p]}))
    r = subprocess.run(["node", str(ROOT / "tests/look/look.cjs"), str(w / "job.json")], capture_output=True, text=True, timeout=400, env=env)
    if "Cannot find module" in r.stderr:
        print("SKIP  browser checks: no Playwright")
        return
    o = json.loads(r.stdout) if r.returncode == 0 else {}
    check("browser: no page scrolls sideways, even with words that never break", o and not o["wide"], o.get("wide", r.stderr[-400:]))
    check("browser: no script errors, nothing fetched, white paper", o and not o["errors"] and not o["asked"] and not o["paper"], o and (o["errors"], o["asked"], o["paper"]))
    low = [(Path(f).name, wd, bad) for f, wd, _, bad in o.get("contrast", []) if bad]
    check("browser: all text reads at 4.5 to 1", o and not low, low)
    page = str(w / "one/Boardroom/2026-12-22 saturdays.html")
    js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage();await p.goto('file://'+encodeURI(process.argv[1]));
const vis=()=>p.evaluate(()=>[...document.querySelectorAll('.bm>*')].filter(e=>e.checkVisibility()).map(e=>e.className.split(' ').pop()));const all=(await vis()).length;
await p.focus('#seats button:nth-of-type(3)');await p.keyboard.press('Enter');const cfo=await vis();await p.emulateMedia({media:'print'});const paper=(await vis()).length;
console.log(JSON.stringify([all,cfo,paper]));await b.close()})()"""
    r = subprocess.run(["node", "-e", js, page], capture_output=True, text=True, env=env, timeout=90)
    n, cfo, paper = json.loads(r.stdout) if r.returncode == 0 else (0, [], 0)
    check("filter: a seat shows what it said and what was said to it, by keyboard, and all of it still prints", n > 8 and cfo.count("CFO") == 3 and cfo.count("Builder") == 1 and "CEO" not in cfo and paper == n, (n, cfo, paper, r.stderr[-300:]))


def main():
    w = Path(tempfile.mkdtemp(prefix="br-board-"))
    try:
        (w / "one").mkdir()
        f = meeting(w / "one")
        shapes(w)
        rules(w)
        later(w / "one", f)
        vault(w)
        words()
        browser(w)
    finally:
        shutil.rmtree(w, ignore_errors=True)
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} checks passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
