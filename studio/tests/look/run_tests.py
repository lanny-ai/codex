#!/usr/bin/env python3
"""The page look and show_page.py: what goes in, what comes out, and the pages in a real browser.

Usage:  python3 studio/tests/look/run_tests.py
Everything runs offline. Every business in examples/ is made up. Without Node and Playwright the browser checks are skipped, and say so.
"""
import sys
sys.dont_write_bytecode = True
import atexit, base64, json, os, re, shutil, subprocess, tempfile, threading  # noqa: E402
from http.server import ThreadingHTTPServer  # noqa: E402
from pathlib import Path  # noqa: E402
from urllib import request  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "shared/look"), str(ROOT)]
import look as lk  # noqa: E402
import show_page as sp  # noqa: E402
EX = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted((HERE / "examples").glob("*.json"))}
EX.update({d["picture"]["block"]: d for d in (json.loads(f.read_text(encoding="utf-8")) for f in sorted((ROOT / "tests/toolpages/examples").glob("*.json"))) if d["picture"]["block"] not in {x["picture"]["block"] for x in EX.values()}})      # the pictures one tool uses are shown by that tool
SHOTS = Path(tempfile.mkdtemp(prefix="br-shots-"))          # the made-up screenshots, kept as text in shots.json, as files beside the page
atexit.register(shutil.rmtree, SHOTS, True)
(SHOTS / "shots").mkdir()
for _n, _b in json.loads((HERE / "shots.json").read_text(encoding="utf-8")).items():
    (SHOTS / "shots" / _n).write_bytes(base64.b64decode(_b))
sp.HERE = SHOTS
RESULTS = []
BAD = '<script>alert(1)</script>"\'&'


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  [{str(detail)[:500]}]" if detail and not ok else ""))


def run(*a, cwd=None):
    r = subprocess.run([sys.executable, "-B", str(ROOT / "shared/look/show_page.py"), *map(str, a)], capture_output=True, text=True, cwd=cwd)
    return r.returncode, r.stdout + r.stderr


def base(**k):
    return dict({"tool": "T", "business": "B", "date": "2026-12-22", "headline": "It works.", "picture": {"block": "bars", "bars": [{"name": "a", "value": 1}, {"name": "b", "value": 2}]}}, **k)


def poison(v, key=""):
    """The same page with every free word replaced by markup that must never run."""
    keep = {"block", "kind", "side", "tone", "better", "date", "on", "to", "language", "for", "ground", "mark", "words", "url", "under", "theme", "file", "framing", "device", "shape", "start", "tz", "live"}
    fixed = {"mapped", "written", "built", "verified", "live", "named", "anonymous", "pending", "no answer", "declined", "withdrawn", *sp.PLACES}
    if isinstance(v, dict):
        out = {k: poison(x, k) for k, x in v.items()}
        if out.get("mark"):
            out["words"] = out["mark"] = BAD
        return out
    if isinstance(v, list):
        return [poison(x, key) for x in v]
    return v if not isinstance(v, str) or key in keep or v in fixed else BAD


def data():
    check("examples: every one is ready to build, and every picture has one", all(not sp.check(d)[0] for d in EX.values()) and {d["picture"]["block"] for d in EX.values()} == set(sp.PICTURES), [(n, sp.check(d)[0]) for n, d in EX.items() if sp.check(d)[0]])
    check("every block has a drawing or is a working part", set(sp.BLOCKS) == set(sp.PICTURES) | {"moves", "checklist", "copy", "script", "answers", "table", "text"} and set(sp.DRAW) == set(sp.PICTURES))
    for n, d in EX.items():
        q = poison(d)
        for s in q["picture"].get("seats", []) + [y for x in q.get("sections", []) for y in x.get("seats", [])]:
            s.pop("under", None)
        for i, s in enumerate(q["picture"].get("seats", [])):
            s["name"] = f"{i}{BAD}"
        fix, _ = sp.check(q)
        h = sp.build(q) if not fix else ""
        body = h[h.index("<body>"):] if h else ""
        if fix or "<script>alert" in h or 'alert(1)</script>"' in h or body.count("<script") != body.count("</script>") or body.count("<script") > 1:
            check(f"escaping: {n}", False, fix or "raw markup in the page")
            break
    else:
        check("escaping: markup typed into any field of any example comes out as words", True)
    h = sp.build(base(sections=[{"block": "text", "title": "x", "text": "**<b>**\n\n- <i>", "links": [{"label": "ok", "url": 'https://example.com/?a="><script>'}]}]))
    check("escaping: text marks and links", "<strong>&lt;b&gt;</strong>" in h and "<li>&lt;i&gt;</li>" in h and "a=&quot;&gt;&lt;script&gt;" in h)

    def fixes(d):
        return "\n".join(sp.check(d)[0])
    pic = lambda **k: base(picture=k)
    for name, d, want in (
            ("nothing in it", {}, ["tool: this is needed", "headline: this is needed", "picture: this is needed"]),
            ("a field that does not exist, with the near one named", base(headlin="x"), ['headlin: there is no such field here. Did you mean "headline"?']),
            ("a field deep inside", base(sections=[{"block": "moves", "title": "t", "moves": [{"do": "x", "whi": "y"}]}]), ['sections 1 > moves 1 > whi: there is no such field here. Did you mean "why"?']),
            ("a wrong picture name", pic(block="ladders"), ['Did you mean "ladder"?']),
            ("a working part used as the picture", pic(block="moves", moves=[{"do": "x"}]), ['picture > block: there is no block "moves" here']),
            ("a price written as words where a number belongs", pic(block="funnel", stages=[{"name": "a", "count": "1,200"}, {"name": "b"}]), ["picture > stages 1 > count: make this a plain number"]),
            ("a funnel that grows", pic(block="funnel", stages=[{"name": "a", "count": 5}, {"name": "b", "count": 9}]), ["9 is more than the 5 at stage 1"]),
            ("a control with no counts", pic(block="funnel", **{"try": True}, stages=[{"name": "a", "count": 5}, {"name": "b"}]), ["the control needs a count"]),
            ("prices out of order", pic(block="ladder", offers=[{"name": "a", "price": 50}, {"name": "b", "price": 9}]), ["9 comes after 50"]),
            ("an offer with no price", pic(block="ladder", offers=[{"name": "a"}, {"name": "b", "price": 9}]), ['"missing": true']),
            ("a seat under a seat that is not there", pic(block="seats", seats=[{"name": "Top"}, {"name": "x", "under": "Tip"}]), ['there is no seat called "Tip". Did you mean "Top"?']),
            ("seats in a circle", pic(block="seats", seats=[{"name": "a", "under": "b"}, {"name": "b", "under": "a"}]), ["round in a circle"]),
            ("a goal with no good side", pic(block="scores", scores=[{"name": "a", "now": 1, "goal": 2}]), ['"higher" or "lower"']),
            ("history that disagrees with now", pic(block="scores", scores=[{"name": "a", "now": 1, "history": [3, 4]}]), ["the last number in history is 4"]),
            ("a date the wrong way", base(date="12/22/2026"), ['date: write the date as "2026-12-31"']),
            ("a phase that ends before it starts", pic(block="path", steps=[{"name": "a", "on": "2026-02-02", "to": "2026-01-01"}, {"name": "b", "on": "2026-03-03"}]), ["comes before it"]),
            ("marked words that are not in the quote", pic(block="voices", quotes=[{"words": "I am tired", "mark": "exhausted"}]), ["these exact words are not in the quote"]),
            ("a map with nobody marked as you", pic(block="map", across={"low": "a", "high": "b"}, up={"low": "a", "high": "b"}, points=[{"name": "a", "x": 1, "y": 11}, {"name": "b", "x": 1, "y": 1}]), ["mark exactly one point", "use 0 to 10"]),
            ("scores that do not match the questions", pic(block="spread", questions=["q"], ideas=[{"name": "a", "scores": [1, 2]}, {"name": "b", "scores": [9]}]), ["it has 2, and there are 1 questions", "whole numbers from 1 to 5"]),
            ("a link that is not a web address", base(sections=[{"block": "text", "title": "t", "text": "x", "links": [{"label": "a", "url": "javascript:alert(1)"}]}]), ["start it with https://"]),
            ("a section with no title", base(sections=[{"block": "text", "text": "x"}]), ["sections 1 > title: this is needed"]),
            ("a row with too few cells", base(sections=[{"block": "table", "title": "t", "columns": ["a", "b"], "rows": [["x"]]}]), ["it has 1 cells, and there are 2 columns"]),
            ("two items that ship it", pic(block="cut", items=[{"name": "a", "ship": True}, {"name": "b", "ship": True}]), ['mark one item at most with "ship": true']),
            ("a picture file that is not there", pic(block="screens", screens=[{"file": "nope.png", "name": "x"}]), ['"nope.png" cannot be used']),
            ("a picture file from another folder", pic(block="screens", screens=[{"file": "../look.cjs", "name": "x"}]), ['"../look.cjs" cannot be used']),
            ("training days out of order", pic(block="ramp", rows=[{"name": "a", "watch": 9, "check": 4}]), ["the days go in this order"]),
            ("a training day past the end", pic(block="ramp", days=30, rows=[{"name": "a", "watch": 31}]), ["every day is from 1 to 30"]),
            ("a start time in words", pic(block="clock", start="noon", parts=[{"min": 5, "name": "a"}]), ['write the time as "09:00"']),
            ("a link in a run sheet that is not a web address", pic(block="clock", start="9:00", parts=[{"min": 5, "name": "a", "links": [{"label": "x", "url": "javascript:x"}]}]), ["start it with https://"]),
            ("half a vote", pic(block="board", groups=[{"name": "g", "ideas": [{"name": "a", "votes": 1.5}]}]), ["a whole number of votes"]),
            ("a score above the scale", pic(block="spread", most=3, questions=["q"], ideas=[{"name": "a", "scores": [4]}, {"name": "b", "scores": [1]}]), ["whole numbers from 1 to 3"]),
            ("too many controls", base(picture=EX["funnel"]["picture"], sections=[dict(EX["spread"]["picture"], title="a"), dict(EX["voices"]["picture"], title="b")]), ["3 controls on one page"])):
        got = fixes(d)
        check(f"FIX: {name}", all(w in got for w in want), got)
    check("a missing value is shown as missing, never filled in", "Not counted yet" in sp.build(pic(block="funnel", stages=[{"name": "a", "count": 5}, {"name": "b"}, {"name": "c", "count": 1}])) and "No number yet" in sp.build(pic(block="scores", scores=[{"name": "a"}])) and "No counts yet" in sp.build(pic(block="funnel", stages=[{"name": "a"}, {"name": "b"}])))
    h = sp.build(pic(block="funnel", stages=[{"name": "a", "count": 5}, {"name": "b"}, {"name": "c", "count": 1}]))
    check("no rate is worked out across a step nobody counted", "% " not in h[h.index("<main"):] and "20%" not in h)
    h = sp.build(pic(block="stack", layers=[{"obstacle": "a", "name": "b", "worth": 100}, {"obstacle": "a", "name": "c"}], price=50))
    check("a total is added up only when every layer has a number", "Bought one at a time" not in h and "$915" in sp.build(EX["stack"]))
    h = sp.build(pic(block="cut", items=[{"name": "a", "done": True}, {"name": "b"}, {"name": "c"}, {"name": "d"}], later=[{"name": "z"}]))
    check("cut: the line is lit as far as the work is true, counted from the list", "--p:25.0%" in h and "1 of 4 work" in h and "Nothing. It is ready" not in h and "Nothing. It is ready to ship." in sp.build(pic(block="cut", items=[{"name": "a", "done": True}])))
    h = sp.build(pic(block="ramp", start="2027-01-11", rows=[{"name": "a", "watch": 1, "help": 2, "check": 4, "alone": 5}, {"name": "b"}]))
    check("ramp: a row with no days says so, and nobody is shown as passed until they are signed off", "No day set yet" in h and "Passed" not in h and "a3 un1" in h and "Checkout: Jan 14" in h)
    h = sp.build(pic(block="board", groups=[{"name": "g", "ideas": [{"name": "a", "pick": True}, {"name": "b"}]}]))
    check("board: with no votes, none are drawn or claimed", "One dot is one vote" not in h and "Lit is what you chose." in h and "<i></i>" not in h.split("<main")[0])
    h = sp.build(pic(block="spread", most=3, questions=["q", "r"], ideas=[{"name": "a", "scores": [3, None]}, {"name": "b", "scores": [1, 2]}]))
    check("spread: a scale of 3 counts out of 3, and a blank is left out of the total", "of 3<" in h and "of 6<" in h and "scored 1 to 3" in h)
    h = sp.build(EX["clock"])
    check("clock: start times are worked out from the minutes", all(x in h for x in ("10:35 am", "11:10 am", "12:00 pm")))
    check("a trend is drawn only from two weeks or more", "<path d=\"M" not in sp.build(pic(block="scores", scores=[{"name": "a", "now": 3, "goal": 2, "better": "higher"}])).split("<main")[0])
    check("LOOK: a headline that is only a label, a very long one, and a long dash", any("label" in x for x in sp.check(base(headline="Summary."))[1]) and any("Under 95" in x for x in sp.check(base(headline="x" * 120))[1]) and any("long dash" in x for x in sp.check(base(lede="a \u2014 b"))[1]))
    es = dict(EX["ayuda"], picture=EX["scores"]["picture"], sections=[dict(EX[k]["picture"], title="x", **({"try": False} if "try" in EX[k]["picture"] else {})) for k in ("ladder", "funnel", "seats", "path", "debate", "stack", "portrait", "flow", "spread", "bars", "map", "shift", "preview", "campaigns", "call", "proof", "compass", "circle", *sp.SPECIAL)] + [dict(EX["shots"]["sections"][0])])
    h = re.sub(r"<style>.*?</style>", "", sp.build(es), flags=re.S)
    left = [v for k, v in sp.SAY["en"].items() if len(v) > 6 and v != sp.SAY["es"][k] and f">{v}" in h]
    check("Spanish: none of the page's own words are left in English", not left and 'lang="es"' in h and set(sp.SAY["en"]) == set(sp.SAY["es"]) and set(lk.WORDS["en"]) == set(lk.WORDS["es"]), left)
    check("no long dashes in the words the kit writes", not re.search("[\u2013\u2014]", (ROOT / "shared/look/look.py").read_text("utf-8") + (ROOT / "shared/look/show_page.py").read_text("utf-8") + (ROOT / "shared/look/PAGE-GUIDE.md").read_text("utf-8")))


def commands(w):
    (w / "a.json").write_text(json.dumps(EX["scores"]), encoding="utf-8")
    rc, out = run("build", w / "a.json", w / "new/Page.html")
    shutil.copytree(SHOTS / "shots", w / "shots")
    (w / "s.json").write_text(json.dumps(EX["screens"]), encoding="utf-8")
    rc2, out2 = run("build", w / "s.json", w / "s.html", cwd=w.parent)
    check("build: pictures are found beside the page file from any folder, and go inside the page", rc2 == 0 and (w / "s.html").read_text("utf-8").count("data:image/png;base64,") == 3 and "shots/" not in (w / "s.html").read_text("utf-8"), out2)
    check("build: makes the page and says where", rc == 0 and "Page made" in out and (w / "new/Page.html").read_text("utf-8").startswith("<!doctype html>"), out)
    before = (w / "new/Page.html").read_bytes()
    (w / "b.json").write_text(json.dumps(base(headline="")), encoding="utf-8")
    rc, out = run("build", w / "b.json", w / "new/Page.html")
    check("build: with something to fix it stops and leaves the last page alone", rc == 1 and "FIX   headline" in out and "No page was made" in out and (w / "new/Page.html").read_bytes() == before, out)
    (w / "c.json").write_text('{"tool": "x",\n "a": 1,,}', encoding="utf-8")
    rc, out = run("check", w / "c.json")
    check("a broken file is named with its line, not a traceback", rc == 1 and "near line 2" in out and "Traceback" not in out, out)
    (w / "d.json").write_bytes(b"\xef\xbb\xbf" + json.dumps(EX["bars"]).encode())
    check("a file saved by Notepad (with a byte mark) is read", run("check", w / "d.json")[0] == 0)


def every_field():
    out = "".join(run("fields", b)[1] for b in sp.BLOCKS) + run("fields")[1]
    check("fields: prints every field of the page and of every block, and which are needed", "headline: needed, words" in out and "leads_up: optional" in out and "better: optional, one of: higher, lower" in out and "words: needed" in out and "Traceback" not in out, out[:300])


def borrowed():
    x = sp.picture(EX["ladder"]["picture"], "en")
    h = lk.page("t", lk.hero("B", "T", "today", "It works.", picture=x["html"], key=x["key"]) + '<main class="in">' + lk.footer() + "</main>", "en", x["script"], x["css"])
    try:
        sp.picture({"block": "ladder", "offers": []})
        said = ""
    except ValueError as e:
        said = str(e)
    check("a script with its own page can borrow one picture, and hears what to fix", 'class="ld"' in h and ".ld{" in h and "it takes 2 to 8" in said, said)


def luma(tokens, ground, names, least=4.5):
    return [(n, round(lk.contrast(tokens[n], ground), 2)) for n in names if lk.contrast(tokens[n], ground) < least]


def brands(w):
    kits = {"fern": {"bg": "#fbf8f2", "surface": "#f1ece1", "ink": "#23291f", "muted": "#626a5b", "accent": "#2f5d43", "accent_ink": "#ffffff", "line": "#dcd5c6"},
            "volt": {"bg": "#141210", "surface": "#211e1a", "ink": "#f7f3ea", "muted": "#b3aca0", "accent": "#ffd400", "accent_ink": "#141210", "line": "#3b362f"},
            "faint": {"bg": "#ffffff", "surface": "#fffbe6", "ink": "#777777", "muted": "#bbbbbb", "accent": "#ffe14d", "accent_ink": "#ffffff", "line": "#eeeeee"}}
    text = ["--ink", "--ink2", "--mute", "--cyan", "--gold", "--red", "--mint", *lk.HUES]
    bad = []
    for n, c in kits.items():
        d = w / n / "Design/System"
        d.mkdir(parents=True)
        (d / "logo.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 3"><script>alert(1)</script><path d="M0 0h9v3H0z"/></svg>')
        (d / "tokens.json").write_text(json.dumps({"color": c, "radius_px": 4, "font": {"head": {"family": 'Odd"};x{', "fallback": "Georgia, serif", "weight": 600}, "body": {"family": "Plain", "fallback": "Arial"}, "licence": "Plain: bought"},
                                                   "brand": {"name": f"The {n} co", "palette": [{"hex": "#c25f6a"}], "logo": {"kind": "files", "on_light": "logo.svg", "on_dark": "logo.svg"}, "font_files": {"body": [{"src": "logo.svg", "weight": 400}]}, "reverse": {"bg": c["ink"], "ink": c["bg"], "accent": c["accent"]}}}))
        for ground in ("own", "reverse"):
            t = lk.brand(d / "tokens.json", ground)
            for k in ("screen", "paper"):
                for g in ("--bg", "--bg2"):
                    bad += [(n, ground, k, x) for x in luma(t[k], t[k][g], text)]
                bad += [(n, ground, k, "fill", 0)] if lk.contrast(t[k]["--onfill"], t[k]["--fill"]) < 4.5 else []
    check("brand: every text color reads at 4.5 to 1 on either ground, even from a kit whose own colors do not", not bad, bad[:6])
    bad = [(k, g, luma(lk.HOUSE[k], lk.HOUSE[k][g], text)) for k in ("screen", "paper", "inked") for g in ("--bg", "--bg2") if luma(lk.HOUSE[k], lk.HOUSE[k][g], text)]
    check("the AI Momentum Studio colors read at 4.5 to 1 on screen, on paper and in the printed top", not bad, bad)
    cust = dict(EX["customer-proposal"])
    (w / "fern/page.json").write_text(json.dumps(cust), encoding="utf-8")
    rc, out = run("build", w / "fern/page.json", w / "fern/p.html")
    h = (w / "fern/p.html").read_text("utf-8")
    check("a customer page finds the kit beside it and wears it: name, logo inside the page, colors, typeface named", rc == 0 and "NOTE  brand:" in out and 'alt="The fern co"' in h and "data:image/svg+xml;base64," in h and "#2f5d43" in h and '"Oddx"' in h and "font-face" not in h, out)
    check("a customer page never says AI Momentum Studio or names the tool", "AI Momentum Studio" not in h and cust["tool"] not in h and "#5ce1ff" not in h)
    (w / "alone").mkdir()
    (w / "alone/page.json").write_text(json.dumps(cust), encoding="utf-8")
    rc, out = run("build", w / "alone/page.json", w / "alone/p.html", cwd=w / "alone")
    h = (w / "alone/p.html").read_text("utf-8")
    check("with no kit it is plain, and says so", rc == 0 and "no Brand Kit found" in out and "AI Momentum Studio" not in h and "#5ce1ff" not in h and '<span class="typed">Fern and Hollow Florals</span>' in h, out)
    rc, out = run("build", w / "alone/page.json", w / "alone/p.html", "--brand", w / "a.json")
    check("a file that is not a kit is named, with no traceback", rc == 1 and "is not a Brand Kit file" in out and "Traceback" not in out, out)
    check("an owner page keeps the AI Momentum Studio look even with a kit there", "#5ce1ff" in sp.build(EX["bars"], sp.theme_for(EX["bars"], w / "fern/page.json", None)[0]))


def wired(w):
    look, rd = (ROOT / "shared/look/look.py").read_text("utf-8"), lambda p: (ROOT / p).read_text("utf-8")
    hosts = [p for d in ("shared", "skills") for p in (ROOT / d).rglob("*.py") if "node_modules" not in p.parts and "# BEGIN page look\n" in p.read_text("utf-8")]
    check("the look is the same in every script that carries it", len(hosts) >= 5 and all("# BEGIN page look\n" + look + "# END page look" in p.read_text("utf-8") for p in hosts), [str(p) for p in hosts])
    import importlib.util
    spec = importlib.util.spec_from_file_location("sync_look", ROOT / "sync-look.py")
    sy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sy)
    check("each skill on the list carries the same show_page.py and guide", sy.SHOW and all(rd(f"skills/{s}/scripts/show_page.py") == rd("shared/look/show_page.py") and rd(f"skills/{s}/references/page-guide.md") == rd("shared/look/PAGE-GUIDE.md") for s in sy.SHOW))
    r = subprocess.run([sys.executable, "-B", str(ROOT / "sync-look.py"), "--check"], capture_output=True, text=True)
    check("sync-look.py --check: nothing to copy", r.returncode == 0, r.stderr)
    t = w / "tree"
    (t / "skills/x/scripts").mkdir(parents=True)
    (t / "shared/look").mkdir(parents=True)
    shutil.copy(ROOT / "sync-look.py", t)
    for f in ("look.py", "show_page.py", "PAGE-GUIDE.md"):
        shutil.copy(ROOT / "shared/look" / f, t / "shared/look")
    s = t / "skills/x/scripts/x.py"
    s.write_text("import re\n# BEGIN page look\n# END page look\nprint(page('t', 'b')[:9])\n")
    go = lambda: subprocess.run([sys.executable, "-B", str(t / "sync-look.py")], capture_output=True, text=True)
    a = go()
    b = subprocess.run([sys.executable, "-B", str(s)], capture_output=True, text=True)
    s.write_text("# BEGIN page look\n# END page look\ndef page(x):\n    return x\n")
    c = go()
    check("a script takes the look between two markers and runs alone; a name it defines twice is refused by name", a.returncode == 0 and b.stdout == "<!doctype\n" and c.returncode != 0 and "defines page" in c.stderr, a.stderr + b.stderr + c.stderr)
    check("the build copies it, and Studio takes the same files", "python3 sync-look.py" in rd("build-skills.sh") and (not (ROOT / "brand/studio.json").is_file() or '"studio/sync-look.py"' in rd("brand/studio.json")))          # another brand's tree has no brand folder
    guide = rd("shared/look/PAGE-GUIDE.md")
    bits = [json.loads(x) for x in re.findall(r"`(\{\"block\".*?\})`", guide)]
    ok = [b["block"] for b in bits if not sp.check(base(**({"picture": b} if b["block"] in sp.PICTURES else {"sections": [b]})))[0]]
    check("guide: under 900 words, an example of every picture, and every example is right", len(guide.split()) < 900 and set(sp.PICTURES) - set(sp.SPECIAL) <= set(ok) and len(ok) == len(bits), (len(guide.split()), [b["block"] for b in bits if b["block"] not in ok], set(sp.PICTURES) - set(ok)))
    check("guide: every working part is named, and a chat with no folder is covered", all(f"- `{k}`" in guide for k in set(sp.BLOCKS) - set(sp.PICTURES)) and "A chat with no folder gets the content in chat" in guide)
    check("guide: the pictures made for one tool are named, and that tool shows a right example", all(f"`{k}`" in guide for k in sp.SPECIAL) and "That tool's own instructions show an example" in guide)
    ops = rd("skills/studio-ops-dashboard/SKILL.md")
    check("Ops Dashboard: reads the guide and makes the page at the end, only there", ops.count("references/page-guide.md") == 1 and ops.index("Phase 6") < ops.index("references/page-guide.md") < ops.index("Update the Studio File per the protocol") and "never estimated" in ops and "`scores`" in ops)
    blank = dict(EX["scores"], picture={"block": "scores", "scores": [{"name": "Quotes sent", "goal": 10, "better": "higher", "owner": "Tess"}, {"name": "Redo visits", "goal": 2, "better": "lower", "history": [1, None, 3], "owner": "Marco"}]})
    h = sp.build(blank)
    sell = dict(blank, **{"for": "customer"}, picture={"block": "stack", "price": 3000, "layers": [{"obstacle": "No one to ask", "name": "A weekly call"}, {"obstacle": "Email", "name": "An inbox routine"}]}, sections=[{"block": "text", "title": "How to start", "text": "Call me."}])
    check("a priced page for buyers with no way to say yes is pointed out, and a phone, email or link settles it", any("no way to say yes" in x for x in sp.check(sell)[1])
          and not any("no way to say yes" in x for t in ("Call (614) 555-0148.", "Write to me@example.com.") for x in sp.check(dict(sell, sections=[{"block": "text", "title": "How to start", "text": t}]))[1]))
    check("a buyer's page draws its blocks in the brand's own color, and the owner's page does not", "--slab:" in sp.build(sell, sp.brand()) and "--slab:" not in h)
    check("Ops Dashboard: a first week with blanks is a page too, and the blank stays blank", not sp.check(blank)[0] and h.count("No number yet") == 1 and "10" in h)


def connector(w):
    """The set-up command the connector hands out saves show_page.py on the builder's computer, ready to run."""
    sys.path.insert(0, str(ROOT / "connector"))
    import server
    r = subprocess.run([sys.executable, "-B", str(ROOT / "connector/builders.py"), "--builders", str(w / "m.json"), "--base-url", "https://example.test", "add", "a@example.com"], capture_output=True, text=True)
    key = next(x for x in r.stdout.split() if x.startswith("br_"))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(server.build_app(w / "m.json", ROOT / "skills", ROOT / "rollout/releases/README.md", w / "u.jsonl")))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_port}/mcp"

    def tool(name, **a):
        q = request.Request(url, json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": a}}).encode(), {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Authorization": "Bearer " + key})
        return json.loads(request.urlopen(q, timeout=20).read())["result"]["content"][0]["text"]
    s = "studio-ops-dashboard"
    begin, page = tool("studio_start_build", skill=s), tool("studio_get_file", skill=s, path="references/page-guide.md")
    cmd = next((x for x in page.splitlines() if x.startswith("python3 -c ")), "")
    check("connector: the session lists the script and the guide, and the guide carries the one set-up command", "- scripts/show_page.py" in begin and "- references/page-guide.md" in begin and "show_page.py" in cmd, page[-400:])
    (w / "home").mkdir()
    env = {k: v for k, v in os.environ.items() if "proxy" not in k.lower()}
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=w / "home", env=env) if cmd and shutil.which("python3") else None
    got = w / "home" / s / "scripts/show_page.py"
    (w / "home/p.json").write_text(json.dumps(EX["scores"]), encoding="utf-8")
    r2 = subprocess.run([sys.executable, "-B", str(got), "build", "p.json", "p.html"], capture_output=True, text=True, cwd=w / "home") if got.is_file() else None
    check("connector: that command saves it, and the saved copy makes a page on its own", r and "Saved 1 scripts" in r.stdout and r2 and r2.returncode == 0 and (w / "home/p.html").is_file(), (r and r.stdout + r.stderr, r2 and r2.stdout + r2.stderr))
    httpd.shutdown()


def ugly():
    """Long names, words with no spaces, eight of everything: the page nobody planned for."""
    W, word, T = "W" * 60, "Donaudampfschifffahrtsgesellschaftskapit\u00e4nswitwe", "Every single thing that a long answer could possibly say about it, " * 4
    return dict(tool="Se\u00f1or O'Brien & Daughters <Tool>", business=f"The Exceptionally Long Name of {word}, LLC", language="es", date="2026-12-22", status="Borrador", headline="A headline that runs well past the length anyone should write, because sometimes that happens & more", lede=T,
                figures=[{"label": T[:70], "value": W[:50]}, {"label": "b", "value": -1234567.5, "tone": "bad"}, {"label": "c", "value": "About six weeks"}, {"label": "d", "value": 3}],
                picture={"block": "scores", "scores": [{"name": word, "now": 1234567.89, "goal": 2000000, "better": "higher", "unit": "$", "owner": W[:50], "history": [1, None, 3, 1234567.89], "note": T[:190]}, {"name": "One", "now": -2.5, "goal": 0, "better": "higher", "unit": "points on the scale"}, {"name": "x", "history": [None, None]}]},
                sections=[dict(title=word, **b) for b in (
                    {"block": "ladder", "offers": [{"name": word if i == 2 else f"Offer {i}", "price": ["Free", "$9 to $19 a month", 49, 199, "From $1,200 plus materials", 4800, 12500, 250000][i], "what": T[:250] if i % 3 == 0 else "Short.", "leads_up": T[:150] if i % 2 else None, "missing": i == 4} for i in range(8)]},
                    {"block": "funnel", "stages": [{"name": word if i == 1 else f"Stage {i}", "count": [1234567, 45678, None, 900, 900, 3, 0, 0][i]} for i in range(8)]},
                    {"block": "seats", "seats": [{"name": "Top", "who": word}] + [{"name": f"Seat {i}", "who": ["Ana", "", W[:40]][i % 3], "under": "Top" if i < 8 else f"Seat {i - 8}", "does": [T[:140]]} for i in range(20)]},
                    {"block": "path", "steps": [{"name": word if i == 2 else f"Step {i}", "on": f"2026-12-{10 + i}", "note": T[:200] if i % 3 == 0 else None} for i in range(9)]},
                    {"block": "debate", "voices": [{"who": word, "side": ["for", "against", "unsure"][i % 3], "says": W if i == 3 else T} for i in range(12)]},
                    {"block": "voices", "quotes": [{"words": W if i == 1 else T * 3, "who": word, "source": W} for i in range(3)]}, {"block": "shift", "before": word, "after": word, "rows": [{"before": W, "after": word}]},
                    {"block": "map", "across": {"low": word, "high": word}, "up": {"low": word, "high": word}, "points": [{"name": word if i else "You", "x": 10 - i * 2, "y": i * 2, "you": i == 0} for i in range(6)]},
                    {"block": "stack", "price": "$2,400, or four payments of $650", "layers": [{"obstacle": W, "name": word, "what": T, "worth": "Priceless"}, {"obstacle": "x", "name": "y"}]},
                    {"block": "portrait", "name": word, "situation": T, "facts": [{"label": word, "value": W}] * 3, "pains": [W], "triggers": [T[:200]], "wants": [word]},
                    {"block": "flow", "steps": [{"do": W, "who": word}, {"do": "b", "wait": T[:55], "branch": [{"if": word, "steps": [{"do": "c"}]}, {"if": "No", "ends": True}]}, {"do": "g"}]},
                    {"block": "spread", "questions": [word, "b", "c", "d", "e", "f", "g"], "ideas": [{"name": word, "note": W, "scores": [1, 2, 3, 4, 5, None, 1]}] * 2}, {"block": "bars", "unit": "kilowatt hours", "bars": [{"name": word, "value": -1234567.5}, {"name": "b", "value": 9876543}]},
                    {"block": "preview", "screens": [{"kind": k, "name": word, "when": T[:100], "from": W, "subject": T[:150], "headline": word * 2, "body": W * 2 + "\n[" + word + "]", "button": word, "picture": T, **({"form": [W], "parts": [{"title": word * 2, "text": W, "list": [W], "not": [word], "items": [{"name": word, "what": W}], "questions": [{"q": W, "a": W}], "price": "From $1,200 plus materials"}]} if k == "page" else {})} for k in ("page", "email", "text", "post", "letter")]},
                    {"block": "preview", "screens": [{"kind": "page", "headline": word * 2, "body": W * 3, "parts": [{"title": word, "price": 1234567}]}]}, {"block": "preview", "screens": [{"kind": "letter", "headline": word * 2, "from": W, "body": W * 4}]},
                    {"block": "campaigns", "goal": word, "campaigns": [{"name": word, "point": W, "belief": T, "status": "live", "in": W, "out": W, "no": word, "messages": [{"day": i, "kind": "email", "name": word if i % 2 else W, "note": T[:120]} for i in range(12)]}, {"name": "x", "point": "y", "status": "mapped"}]},
                    {"block": "call", "stages": [{"name": word[:50], "goal": T, "tone": W, "lines": [{"you": W * 2}, {"them": word * 3}, {"note": W}]} for i in range(9)], "objections": [{"q": W, "say": W}], "them": W},
                    {"block": "proof", "stories": [{"id": "P-1234567", "who": word, "permission": p, "places": ["site"], "words": W * 3, "result": W + " 9", "disclose": W, "placed": W, "source": W} for p in ("named", "pending", "declined")]},
                    {"block": "compass", "toward": word * 2, "statement": T * 2, "values": [word] * 4, "spark": [W], "drain": [word] * 3, "genius": W, "blind": [W]},
                    {"block": "circle", "rings": [{"name": word, "say": T[:150], "people": [{"name": word, "note": W}] * 9}, {"name": "b"}, {"name": word}, {"name": "d", "people": [{"name": W}]}, {"name": "e"}]},
                    {"block": "copy", "pieces": [{"kind": k, "name": word, "from": W, "headline": T[:150], "body": W * 2 + "\nhttps://example.com/" + "x" * 90, "button": word, "picture": T} for k in ("email", "text", "post", "ad", "page", "plain")]},
                    {"block": "script", "lines": [{"you": W}, {"them": W}, {"note": W}]}, {"block": "answers", "answers": [{"q": W, "say": W}]}, {"block": "table", "columns": ["Name", word, "C", "D"], "rows": [[word, W, 1, None]]}, {"block": "checklist", "items": [{"do": W, "note": W}]})])


def ugly2():
    """The same for the pictures made for one tool."""
    W, word, T = "W" * 60, "Donaudampfschifffahrtsgesellschaftskapit\u00e4nswitwe", "Every single thing that a long answer could possibly say about it, " * 4
    own = [
                    {"block": "cut", "items": [{"name": W, "note": T[:250]}, {"name": word, "done": True}, {"name": T[:170], "ship": True}], "later": [{"name": W}] * 9}, {"block": "screens", "screens": [{"file": "shots/phone.png", "name": word, "note": W, "device": "phone"}] * 3},
                    {"block": "shots", "shape": "wide", "shots": [{"framing": k, "time": "0 to 2.5 s", "do": W, "line": T, "words": word, "over": W} for k in ("close", "shoulders", "waist", "wide", "detail", "screen", "scene", "card", "card")]}, {"block": "shots", "film": True, "shots": [{"framing": "close", "line": W, "do": W, "takes": 9, "file": W}, {"framing": "close"}]},
                    {"block": "steps", "before": [W], "finish": [W], "phases": [{"name": word, "time": W[:30], "steps": [{"do": W, "tool": W, "who": W, "done": W, "warn": W, "record": True}] * 5}]}, {"block": "ramp", "days": 90, "rows": [{"name": word, "watch": 1, "alone": 90, "note": W}, {"name": W}]},
                    {"block": "clock", "start": "23:50", "parts": [{"min": 1, "name": W, "who": W, "note": W, "links": [{"label": W, "url": "https://example.com/" + "x" * 90}]}, {"min": 300, "name": "b"}] * 9}, {"block": "board", "groups": [{"name": W, "ideas": [{"name": W, "votes": 40, "pick": True}, {"name": word, "votes": 1}, {"name": W}]}] * 3}]
    return dict(ugly(), picture=own[0], sections=[dict(x, title=word) for x in own])


def browser(w):
    if not shutil.which("node"):
        print("SKIP  browser checks: no node")
        return
    files, d, d3 = {}, ugly(), ugly2()
    half = len(d["sections"]) // 2
    d2 = dict(d, sections=d["sections"][half:])
    d = dict(d, sections=d["sections"][:half])
    f = sp.check(d)[0] + sp.check(d2)[0] + sp.check(d3)[0]
    check("the ugliest pages are valid ones", not f, f)
    for n, x in {**EX, "ugly": d, "ugly-more": d2, "ugly-en": dict(d, language="en"), "ugly-more-en": dict(d2, language="en"), "ugly-own": d3}.items():
        files[n] = str(w / f"{n}.html")
        Path(files[n]).write_text(sp.build(x, lk.brand("plain", name=x["business"]) if x.get("for") == "customer" else None), encoding="utf-8")
    everything = dict(EX["path"], **{"for": "customer", "picture": EX["scores"]["picture"], "sections": [dict({k: v for k, v in EX[n]["picture"].items() if k != "try"}, title=EX[n]["headline"][:120]) for n in EX if not EX[n].get("for") and n != "ayuda"]})
    for k in ("fern", "volt", "faint"):
        for ground in ("own", "reverse")[:1 if k == "faint" else 2]:
            files[f"brand-{k}-{ground}"] = str(w / f"brand-{k}-{ground}.html")
            Path(files[f"brand-{k}-{ground}"]).write_text(sp.build(everything, lk.brand(w / k / "Design/System/tokens.json", ground)), encoding="utf-8")
    job = {"pages": [v for k, v in files.items() if not k.startswith("brand-")] + [files["brand-fern-own"]], "widths": [360, 390, 700, 701, 900, 1200, 1600], "contrast": [v for k, v in files.items() if not k.startswith("ugly")],
           "controls": {"funnel": files["funnel"], "spread": files["spread"], "voices": files["voices"], "copy": files["path"], "ticks": files["seats"], "answers": files["ladder"], "scores": files["scores"], "film": files["shots"], "steps": files["steps"], "clock": files["clock"]}}
    (w / "job.json").write_text(json.dumps(job))
    env = dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip())
    r = subprocess.run(["node", str(HERE / "look.cjs"), str(w / "job.json")], capture_output=True, text=True, timeout=500, env=env)
    if "Cannot find module" in r.stderr:
        print("SKIP  browser checks: no Playwright")
        return
    if r.returncode:
        check("browser: the checks ran", False, r.stderr[-600:])
        return
    o = json.loads(r.stdout)
    short = lambda p: Path(p).stem
    check("browser: no page scrolls sideways at 360, 390, 700, 900, 1200 or 1600, the ugliest one included, in English and Spanish", not o["wide"], [(short(a), b, c) for a, b, c in o["wide"]])
    check("browser: no script errors, and nothing is fetched", not o["errors"] and not o["asked"], o["errors"] + o["asked"])
    long = {short(k): v for k, v in o["pages"].items() if v > 2 and "ugly" not in k and "brand" not in k}
    check("browser: every example prints on one or two Letter sheets", not long, long)
    check("browser: paper is white to its edges, and the controls stay off it", not o["paper"], o["paper"])
    low = [(short(f), wd, bad) for f, wd, _, bad in o["contrast"] if bad]
    check(f"browser: all text reads at 4.5 to 1 or better against what is really behind it, on phone and desktop, in AI Momentum Studio look and five brand looks ({sum(n for _, _, n, _ in o['contrast'])} lines measured)", not low, low)
    c = o["c"]
    check("control: the funnel starts at the real count, and a better step carries through at the other steps' own rates", c["funnel"][0] == ["22", "0"] and c["funnel"][1] == [f"{round(22 * .5 / (96 / 622))}", f"+{round(22 * .5 / (96 / 622)) - 22}"] and c["funnel"][2] is False, c["funnel"])
    a, b, top = c["spread"]
    check("control: counting one question double changes totals and order the way the arithmetic says", a[0] == ["Tasting night for ten couples", "23 of 25"] and b[0] == ["Tasting night for ten couples", "28 of 30"] and b[1] == ["Venue swap", "23 of 30"] and dict(b)["Sunday supper club"] == "22 of 30" and dict(b)["Cooking videos"] == "16 of 25" and top == b[0][0] and [x[0] for x in a] != [x[0] for x in b], (a, b))
    check("control: a theme shows only its quotes", c["voices"] == [9, 4, 1], c["voices"])
    p = EX["path"]["sections"][0]["pieces"]
    check("copy: the exact words reach the clipboard, line breaks included, and the button says so", c["copy"] == [p[0]["body"], "Copied"], c["copy"])
    check("copy: a browser with no clipboard gets it the older way", c["old"] == [p[0]["subject"], "Copied"], c["old"])
    check("copy: when nothing works, the words are selected and the page says which keys to press", c["refused"][0] == p[1]["body"] and "Ctrl+C" in c["refused"][1], c["refused"])
    check("ticks: counted, and still there after the page is closed and opened", c["ticks"] == ["1 of 4 done", True, False, "1 of 4 done"], c["ticks"])
    check("answers: closed on screen, all open for paper, then back as they were", c["answers"] == [[False, False], [True, True], [False, False]], c["answers"])
    check("keyboard: an answer opens with Enter, and the focus ring shows", c["key"][0] is True and c["key"][1] == "solid 3px", c["key"])
    check("scripts off: the controls are gone and everything else reads", c["off"] == [False, True, True, False], c["off"])
    check("film mode: one line at a time, it opens at the first line with takes left, a tick stays, and Escape puts the list back", c["film"] == [1, "1 / 6", "2 / 6", "Take 1", True, 6, 1], c["film"])
    check("a procedure: ticks are counted and kept, and a new run clears them", c["steps"] == ["2 of 9 steps done", "2 of 9 steps done", "0 of 9 steps done", 0], c["steps"])
    check("the run sheet: before the day it is a plan, on the day it says what is on now by the room's clock, and it moves when the room runs late", c["clock"] == [True, "Why your thread keeps breaking", "18 min left", "Next: Break, 11:00 am", "Break", "11:07 am", "7 min behind the plan", "11:00 am"], c["clock"])
    check("reduced motion: nothing moves", c["still"] == 0, c["still"])


def main():
    w = Path(tempfile.mkdtemp(prefix="br-look-"))
    try:
        data()
        commands(w)
        every_field()
        borrowed()
        brands(w)
        wired(w)
        connector(w)
        browser(w)
    finally:
        shutil.rmtree(w, ignore_errors=True)
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} checks passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
