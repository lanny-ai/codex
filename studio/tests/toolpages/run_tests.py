#!/usr/bin/env python3
"""The finished page of each tool that used to hand over only text: its real fields, its blanks, and what it must never pretend.

Usage:  python3 studio/tests/toolpages/run_tests.py
Everything runs offline. Every business in examples/ is made up. Without Node and Playwright the browser checks are skipped, and say so.
"""
import sys
sys.dont_write_bytecode = True
import copy, html, json, os, re, shutil, subprocess, tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "shared/look"))
import look as lk  # noqa: E402
import show_page as sp  # noqa: E402
EX = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted((HERE / "examples").glob("*.json"))}
KIT = HERE / "kits/fern/Design/System/tokens.json"
SKILL = {n: next(p for p in (ROOT / "skills").iterdir() if p.name.split("-", 1)[1] == n) for n in EX if n != "signature-offer-for-buyers"}
PIC = {"copy-engine": "preview", "signature-offer": "stack", "leadgen": "circle", "ideal-client-avatar": "portrait", "offer-page-copy": "preview", "funnel-map": "flow", "audience-insight": "voices", "positioning-messaging": "map",
       "decision-machine": "campaigns", "lead-capture": "preview", "offer-deep-dive": "bars", "sales-script": "call", "funnel-scorecard": "funnel", "compass": "compass", "proof-engine": "proof"}
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  [{str(detail)[:600]}]" if detail and not ok else ""))


def text(h):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(style|script|title).*?</\1>", "", h, flags=re.S))).split())


def made(d, kit=None):
    fix = sp.check(d)[0]
    assert not fix, fix
    return sp.build(d, None, kit)


def but(name, f):
    """One example with something changed."""
    d = copy.deepcopy(EX[name])
    f(d)
    return d


def wired():
    check("every tool here has an example, and each opens with its own picture", set(SKILL) == set(PIC) and all(EX[n]["picture"]["block"] == p for n, p in PIC.items()), set(SKILL) ^ set(PIC))
    for n, p in SKILL.items():
        s = (p / "SKILL.md").read_text("utf-8")
        at = s.find("references/page-guide.md")
        near = s[at:at + 2300]
        named = {b for b in sp.BLOCKS if f"`{b}`" in near}
        used = {EX[n]["picture"]["block"]} | {b["block"] for b in EX[n]["sections"]}
        check(f"{n}: the page comes after the work is agreed and before the file is closed, names its picture and every section it uses, and covers a chat with no folder",
              s.count("references/page-guide.md") == 1 and f"The picture is `{PIC[n]}`" in near or n == "leadgen" and "`circle`" in near, near[:200])
        check(f"{n}: what it tells Claude to use is what its example uses", used - named <= {"answers"} and "no folder" in near and (p / "scripts/show_page.py").is_file(), (used - named))
        check(f"{n}: the example is ready to build with nothing to fix or question", sp.check(EX[n]) == ([], []), sp.check(EX[n]))


def drafts():
    h = made(EX["offer-page-copy"], dict(lk.brand(KIT), found=True))
    t = text(h)
    check("offer page: it wears the builder's colors and typeface inside the AI Momentum Studio page, and says it is not published", "#2f5d43" in h and "Fraunces" in h and "#5ce1ff" in h and "Draft. Not published" in t)
    check("offer page: the two empty proof slots are marked where they stand, and counted", h.count('<mark class="need">[Client result goes here: get permission first]</mark>') == 2 and "2 things are still to fill in." in t, t[-600:])
    live = made(but("offer-page-copy", lambda d: d["picture"]["screens"][0].update(live="https://example.com/weddings")))
    check("offer page: only a public address makes it say anything else", "Draft. Not published" not in text(live) and "https://example.com/weddings" in live)
    bad = sp.check(but("offer-page-copy", lambda d: d["picture"]["screens"][0].update(live="soon")))[0]
    check("offer page: a word is not an address", any("live" in x and "https://" in x for x in bad), bad)
    check("with no Brand Kit the preview is plain and says why", "there is no Brand Kit yet" in text(made(EX["offer-page-copy"])) and "#2f5d43" not in made(EX["offer-page-copy"]))
    full = re.search(r'id="p00a" data-raw="([^"]*)"', h)
    words = html.unescape(full[1])
    part = EX["offer-page-copy"]["picture"]["screens"][0]["parts"]
    check("offer page: Copy it all holds every word of every section, in order, slots included", all(x in words for p in part for x in [p.get("title"), p.get("text")] if x) and words.count("[Client result goes here") == 2 and "$3,450" in words and words.index("What you get") < words.index("What people ask us"), words[:300])
    t = text(made(EX["copy-engine"]))
    check("copy: the email shows as it arrives, unsent, with its proof slot marked", "Draft. Not sent" in t and "What they see before they open it Nell at Harbor & Pine Still doing the books on Sunday night? One question" in t.replace(" N ", " ") and "2 things are still to fill in" in t, t[:700])
    for k, want in (("text", "Not sent"), ("post", "Not posted"), ("ad", "Not running"), ("letter", "Draft"), ("page", "Not published")):
        x = {"kind": k, "body": "Hello.", "headline": "Hi"}
        t = text(made(but("copy-engine", lambda d: d["picture"].update(screens=[x]))))
        check(f"copy: one {k} is shown the way it appears, and marked as a draft", want in t and "Hello." in t and "still to fill in" not in t, t[:400])
    h = made(EX["lead-capture"], dict(lk.brand(KIT), found=True))
    t = text(h)
    check("lead capture: three screens in order, every one a draft, and what it is not for is not ticked", t.index("They land here") < t.index("Then this") < t.index("Then their inbox") and t.count("Draft. Not published") == 2 and t.count("Draft. Not sent") == 1 and '<ul class="nt2"><li>You want roses' in h, t[:500])


def follow_up():
    h = made(EX["decision-machine"])
    t = text(h)
    check("decision machine: each campaign says what state it is in, and only a live one says it is sending", t.count("Sending now") == 1 and "Written. Not built" in t and t.count("Planned. No messages yet") == 2 and h.count('class="cp live"') == 1)
    check("decision machine: every message, belief and tag is there", all(m["name"] in t for c in EX["decision-machine"]["picture"]["campaigns"] for m in c.get("messages", [])) and all(c.get("belief", "") in t and c["in"] in t for c in EX["decision-machine"]["picture"]["campaigns"]))
    fix = sp.check(but("decision-machine", lambda d: d["picture"]["campaigns"][2].update(status="live")))[0]
    check("decision machine: a campaign with no messages cannot be called live", any("has no messages" in x for x in fix), fix)
    fix = sp.check(but("decision-machine", lambda d: d["picture"]["campaigns"][0]["messages"][0].update(day=30)))[0]
    check("decision machine: messages out of order are caught", any("order they go out" in x for x in fix), fix)


def permission():
    d = but("proof-engine", lambda d: (d["picture"]["stories"][4].update(words="She fixed everything zzdeclined", result="9 zzdeclined"), d["picture"]["stories"].append({"who": "Old story", "permission": "withdrawn", "words": "zzwithdrawn", "places": ["site"]})))
    h = made(d)
    t = text(h)
    check("proof: the permission is said for every story, first", all(x in t for x in ("Use with their name Rosa Delgado", "Use without their name A landscaping company", "Asked. No answer yet Marcus Lee", "No reply. Do not use The two Kims", "They said no. Never use Ida Brandt", "They took it back. Never use Old story")), t[:900])
    check("proof: words from someone who said no, or took it back, are nowhere in the file", "zzdeclined" not in h and "zzwithdrawn" not in h)
    row = lambda who: h[h.index(who):h.index("</li>", h.index(who))]
    check("proof: a place lights only where the client said yes; a place only asked about does not", row("Rosa Delgado").count('class="lg1 on"') == 4 and "Ads<span class=\"vh\">: no" in row("Rosa Delgado") and row("Marcus Lee").count("lg1 on") == 0 and row("Marcus Lee").count("lg1 ask") == 3)
    check("proof: a number with no typical result beside it is held back, in words", "The number stays out until you know what most clients get" in text(row("landscaping company")) and "stays out" not in row("Rosa Delgado"))
    fix = sp.check(but("proof-engine", lambda d: d["picture"]["stories"][0].pop("places")))[0]
    look = sp.check(but("proof-engine", lambda d: d["picture"]["stories"][2].update(placed="Home page")))[1]
    check("proof: a yes with no places is not a yes, and a story in use without permission is pointed out", any("places" in x for x in fix) and any("no permission for it" in x for x in look), (fix, look))


def guesses():
    h = made(EX["ideal-client-avatar"])
    g = [x["words"] for x in EX["ideal-client-avatar"]["sections"][0]["quotes"] if x.get("guess")]
    check("avatar: a guess about how they talk has no quotation marks and says it is a guess", len(g) == 2 and all(f"<blockquote>{html.escape(x)}</blockquote><figcaption>A guess, not something anyone said" in h for x in g) and "\u201cI just <mark>" in h)
    look = sp.check(but("ideal-client-avatar", lambda d: d["picture"].pop("source")))[1]
    check("avatar: a phrase with no source is questioned", any("no source" in x for x in look), look)
    look = sp.check(but("audience-insight", lambda d: d["picture"]["quotes"][0].pop("source")))[1]
    check("audience: a quote with no source is questioned", any("no source" in x for x in look), look)
    t = text(made(but("offer-deep-dive", lambda d: d["picture"]["bars"][3].pop("value"))))
    check("deep dive: an alternative nobody priced says so and gets no bar", t.count("No number yet") == 2 and "$4,788" not in t)
    t = text(made(but("signature-offer", lambda d: [x.pop("worth", None) for x in d["picture"]["layers"]])))
    check("signature offer: with nothing sold alone there is no value and no total", "Bought one at a time" not in t and "$1,850" in t and "$220" not in t.split("What this still rests on")[0])
    t = text(made(but("funnel-scorecard", lambda d: (d["picture"].pop("try"), d["picture"]["stages"][2].pop("count"), d["picture"]["stages"][3].pop("count")))))
    check("scorecard: a stage nobody could read says so, and no rate crosses it", "Not counted yet" in t and "11%" not in t.split("Fix this one first")[0], t[:600])
    t = text(made(but("funnel-map", lambda d: d["sections"][0]["offers"][1].update(what=None, leads_up=None))))
    check("funnel map: a rung that does not exist is shown missing", "Missing The straight answer" in t)
    buyer = sp.build(EX["signature-offer-for-buyers"], lk.brand(KIT))
    check("signature offer for buyers: their brand, no tool name, no AI Momentum Studio, nothing internal", "#2f5d43" in buyer and not re.search("AI Momentum Studio|Signature Offer|assumption|hours per client|#5ce1ff", buyer))


def least():
    """The least each tool may know: nothing optional, no kit. A page, with no empty heading, None or blank left showing."""
    small = {"copy-engine": {"block": "preview", "screens": [{"kind": "email", "subject": "Hi", "body": "Hello."}]}, "leadgen": {"block": "circle", "rings": [{"name": "Past clients"}, {"name": "Friends", "people": [{"name": "Dev"}]}]},
             "offer-page-copy": {"block": "preview", "screens": [{"kind": "page", "headline": "Hi"}]}, "decision-machine": {"block": "campaigns", "campaigns": [{"name": "a", "point": "Did they book?", "status": "mapped"}]},
             "sales-script": {"block": "call", "stages": [{"name": "Open", "lines": [{"you": "Hello."}]}, {"name": "Decide", "lines": [{"note": "Wait."}]}]}, "proof-engine": {"block": "proof", "stories": [{"who": "Rosa", "permission": "pending"}]},
             "compass": {"block": "compass", "toward": "Home", "statement": "You thrive.", "values": ["Truth"], "spark": ["Bread"], "drain": ["Rooms"]}, "ideal-client-avatar": {"block": "portrait", "name": "Rosa", "situation": "Bakes.", "pains": ["Sundays"], "triggers": ["A letter"], "wants": ["Rest"]},
             "signature-offer": {"block": "stack", "layers": [{"obstacle": "a", "name": "b"}, {"obstacle": "c", "name": "d"}]}, "funnel-map": {"block": "flow", "steps": [{"do": "a"}, {"do": "b"}]}, "audience-insight": {"block": "voices", "quotes": [{"words": "Hm.", "source": "call"}]},
             "positioning-messaging": {"block": "map", "across": {"low": "a", "high": "b"}, "up": {"low": "c", "high": "d"}, "points": [{"name": "You", "x": 9, "y": 9, "you": True}, {"name": "Nobody", "x": 1, "y": 1}]},
             "lead-capture": {"block": "preview", "screens": [{"kind": "page", "headline": "a"}, {"kind": "text", "body": "b"}]}, "offer-deep-dive": {"block": "bars", "bars": [{"name": "You", "value": 5}, {"name": "Them"}]}, "funnel-scorecard": {"block": "funnel", "stages": [{"name": "a"}, {"name": "b"}]}}
    bad = {}
    for n, p in small.items():
        for lang in ("en", "es"):
            h = made({"tool": EX[n]["tool"], "business": "B", "date": "2027-01-12", "language": lang, "headline": "It works.", "picture": p})
            b = h[h.index("<body"):]
            if re.search(r">\s*(None|null|undefined)\s*<|<h[123][^>]*>\s*</h|<b>\s*</b>|<ul>\s*</ul>", b):
                bad[n] = re.search(r".{40}(?:>\s*(?:None|null|undefined)\s*<|<h[123][^>]*>\s*</h|<b>\s*</b>|<ul>\s*</ul>).{20}", b, re.S)
    check("the least each tool may know still makes a clean page, in English and Spanish", set(small) == set(PIC) and not bad, bad)
    t = text(made(dict(EX["leadgen"], sections=[], picture=small["leadgen"])))
    check("lead gen: a group with nobody in it says so", "0 Past clients Nobody here yet" in t, t)


def browser(w):
    if not shutil.which("node"):
        print("SKIP  browser checks: no node")
        return
    env = dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip())
    files, kit = {}, dict(lk.brand(KIT), found=True)
    for n, d in EX.items():
        files[n] = w / f"{n}.html"
        files[n].write_text(sp.build(d, kit if d.get("for") == "customer" else None, kit), encoding="utf-8")
    (w / "job.json").write_text(json.dumps({"pages": [str(f) for f in files.values()], "widths": [360, 390, 700, 701, 900, 1200], "contrast": [str(f) for f in files.values()]}))
    r = subprocess.run(["node", str(ROOT / "tests/look/look.cjs"), str(w / "job.json")], capture_output=True, text=True, timeout=500, env=env)
    if "Cannot find module" in r.stderr:
        print("SKIP  browser checks: no Playwright")
        return
    o = json.loads(r.stdout) if r.returncode == 0 else {}
    short = lambda p: Path(p).stem
    check("browser: no page scrolls sideways from 360 to 1200", o and not o["wide"], o.get("wide", r.stderr[-400:]))
    check("browser: no script errors, nothing fetched, white paper with no controls on it", o and not o["errors"] and not o["asked"] and not o["paper"], o and (o["errors"], o["asked"], o["paper"]))
    low = [(short(f), wd, bad) for f, wd, _, bad in o.get("contrast", []) if bad]
    check(f"browser: all text reads at 4.5 to 1, on phone and desktop, inside the previews too ({sum(n for _, _, n, _ in o.get('contrast', []))} lines)", o and not low, low)
    long = {short(k): v for k, v in o.get("pages", {}).items() if v > 4}
    check("browser: every page prints on four Letter sheets or fewer", o and not long, long)
    js = """const {chromium}=require('playwright');(async()=>{const [,call,offer,copy]=process.argv,b=await chromium.launch(),out={};
let c=await b.newContext({viewport:{width:1200,height:900},permissions:['clipboard-read','clipboard-write']}),p=await c.newPage();await p.goto('file://'+call);
const on=()=>p.evaluate(()=>[...document.querySelectorAll('.stg')].map((s,i)=>s.checkVisibility()?i:-1).filter(i=>i>=0));const s=[await on()];await p.keyboard.press('ArrowRight');s.push(await on());await p.click('.rail button:nth-child(5)');s.push(await on());await p.click('.bak');s.push(await on());
await p.click('.go1 button');s.push(await p.evaluate(()=>[document.querySelector('.answer').checkVisibility(),document.querySelector('main').checkVisibility(),document.querySelector('aside').checkVisibility()]));await p.keyboard.press('Tab');await p.emulateMedia({media:'print'});s.push(await on());out.call=s;
p=await c.newPage();await p.goto('file://'+offer);const wd=()=>p.evaluate(()=>[Math.round(document.querySelector('.pvf').getBoundingClientRect().width),document.querySelector('.fold').checkVisibility()]);out.sw=[await wd()];await p.click('.sw2 button:nth-child(2)');await p.waitForTimeout(450);out.sw.push(await wd());
await p.click('.bs button:nth-of-type(3)');await p.waitForTimeout(80);out.part=await p.evaluate(()=>navigator.clipboard.readText());
p=await c.newPage();await p.goto('file://'+copy);out.mail=[];for(const n of [1,2,3]){await p.click('.bs button:nth-of-type('+n+')');await p.waitForTimeout(80);out.mail.push(await p.evaluate(()=>navigator.clipboard.readText()))}
c=await b.newContext({viewport:{width:1200,height:900},javaScriptEnabled:false});p=await c.newPage();await p.goto('file://'+call);out.off=[await p.locator('.stg').count(),await p.locator('.stg').last().isVisible(),await p.locator('.rail').isVisible()];
console.log(JSON.stringify(out));await b.close()})()"""
    r = subprocess.run(["node", "-e", js, str(files["sales-script"]), str(files["offer-page-copy"]), str(files["copy-engine"])], capture_output=True, text=True, timeout=120, env=env)
    o = json.loads(r.stdout) if r.returncode == 0 else {}
    check("sales call: one stage at a time, by arrow key, by name and by button", o and o["call"][:4] == [[0], [1], [4], [3]], o.get("call", r.stderr[-400:]))
    check("sales call: starting the call leaves only the script and the objections, and paper gets all seven stages", o and o["call"][4] == [False, False, True] and o["call"][5] == list(range(7)), o.get("call"))
    check("sales call: with scripts off every stage reads", o and o["off"] == [7, True, False], o.get("off"))
    check("offer page: the phone view is a phone wide and marks about where the first screen ends", o and o["sw"][0][0] > 900 and not o["sw"][0][1] and 380 <= o["sw"][1][0] <= 410 and o["sw"][1][1], o.get("sw"))
    p = EX["offer-page-copy"]["picture"]["screens"][0]["parts"][0]
    check("offer page: one section copies as its title and its words", o and o["part"] == p["title"] + "\n\n" + p["text"], o.get("part"))
    e = EX["copy-engine"]["picture"]["screens"][0]
    check("copy: subject, preview and body each copy exactly, the slot included", o and o["mail"] == [e["subject"], e["preview"], e["body"]], o.get("mail"))


def main():
    w = Path(tempfile.mkdtemp(prefix="br-toolpages-"))
    try:
        wired()
        drafts()
        follow_up()
        permission()
        guesses()
        least()
        browser(w)
    finally:
        shutil.rmtree(w, ignore_errors=True)
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} checks passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
