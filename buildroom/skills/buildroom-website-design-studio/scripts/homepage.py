#!/usr/bin/env python3
"""Website Design Studio: a finished homepage in one sitting, and the gate it has to pass before the member sees it.

  homepage.py designs                                   the eight designs to start from: what each one is, who it suits, the photos it needs
  homepage.py start --design sign-painter --out Design/website [--facts Design/website/facts.md]
                                                    writes page/index.html from that design, and look.json to keep the record
  homepage.py look  --out Design/website                (or --page some.html, which keeps no record)  takes pictures of the page (computer, tablet and phone) and measures it. LOOK AT THE PICTURES.
  homepage.py judge --out Design/website --file judge.json
                                                    records what you saw. judge.json:
      {"is": "the door of the work truck", "only_theirs": ["three things no competitor could put on their page"],
       "scores": {"stops": 4, "theirs": 5, "pictures": 4, "type": 4, "rhythm": 3, "words": 4, "phone": 4, "finish": 3},
       "weakest": ["five things, worst first"], "fixed": ["from the last look, what changed"], "eyes": "who looked: a helper who had not seen it, or only you"}
  homepage.py done  --out Design/website [--business-file F]
                                                    SHOW IT or NOT YET, with what is left. Nothing goes to the member before SHOW IT.
      --chosen everywhere_font="their brand kit"   on look or done: something the member's own brand or world really has. Say why, once; it is remembered

Two looks at least, with real changes between them, and every score 4 or 5 on the last one. Prints JSON; exit 1 for NOT YET.
Pictures need Playwright, or Chrome, Edge or Chromium installed. With neither, it says so and the look is done with the member.
"""
import argparse, hashlib, html, json, os, re, shutil, subprocess, sys, tempfile
from html.parser import HTMLParser
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import design_check  # noqa: E402
import dslib  # noqa: E402

SCORES = {"stops": "a stranger would stop on the first screen", "theirs": "it could only be this business", "pictures": "large, real and well cropped, or a drawing that earns its place",
          "type": "one voice, a big jump in size, nothing timid", "rhythm": "no two neighboring sections are built the same way", "words": "specific, spoken, no filler",
          "phone": "as strong on a phone as on a computer", "finish": "nothing misaligned, crowded, empty or left over"}
EVERYWHERE = {"inter", "roboto", "poppins", "montserrat", "open sans", "lato", "playfair display", "space grotesk", "instrument serif", "fraunces", "dm sans", "dm serif display", "bricolage grotesque",
              "plus jakarta sans", "manrope", "outfit", "sora", "arial", "helvetica", "system-ui"}


def library():
    """The designs, from the packed copy beside this script, or from assets/ when the whole session folder is here."""
    here = Path(__file__).resolve().parent
    if (here / "designs.py").is_file():
        import designs
        return json.loads(designs.INDEX), designs.PAGES
    d = here.parent / "assets/designs"
    return json.loads((d / "designs.json").read_text(encoding="utf-8")), {p.stem: p.read_text(encoding="utf-8") for p in d.glob("*.html")}


class Words(HTMLParser):
    """Every run of words a visitor or a search engine reads."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip, self.out = 0, []

    def handle_starttag(self, tag, attrs):
        self.skip += tag in ("style", "script")
        a = dict(attrs)
        self.out += [a[k] for k in ("alt", "aria-label") if a.get(k)] + ([a["content"]] if tag == "meta" and a.get("name") == "description" and a.get("content") else [])

    def handle_endtag(self, tag):
        self.skip -= tag in ("style", "script") and self.skip > 0

    def handle_data(self, d):
        if not self.skip and d.strip():
            self.out.append(" ".join(d.split()))


def words(src):
    w = Words()
    w.feed(src)
    return w.out


MEASURE = r"""() => {
  const W = innerWidth, H = innerHeight, vis = e => { const c = getComputedStyle(e), r = e.getBoundingClientRect(); return c.display !== 'none' && c.visibility !== 'hidden' && r.width > 1 && r.height > 1 };
  const all = [...document.body.querySelectorAll('*')].filter(vis), own = e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()), px = e => parseFloat(getComputedStyle(e).fontSize), top = scrollY;
  const box = e => { const r = e.getBoundingClientRect(); return {x: r.left, y: r.top + top, w: r.width, h: r.height} };
  const text = all.filter(own), h1 = all.find(e => e.tagName === 'H1'), big = Math.max(0, ...text.map(px)), body = px(document.body);
  const firstBig = Math.max(0, ...text.filter(e => box(e).y < H).map(px));
  const pics = all.filter(e => e.tagName === 'IMG' || e.tagName === 'VIDEO' || (e.tagName.toLowerCase() === 'svg' && box(e).w > 120)), seen = e => { const b = box(e); return Math.max(0, Math.min(b.x + b.w, W) - Math.max(b.x, 0)) * Math.max(0, Math.min(b.y + b.h, H) - Math.max(b.y, 0)) / (W * H) };
  const broken = pics.filter(e => e.tagName === 'IMG' && e.complete && !e.naturalWidth).map(e => e.getAttribute('src'));
  const bent = pics.filter(e => e.tagName === 'IMG' && e.naturalWidth && getComputedStyle(e).objectFit === 'fill' && Math.abs(box(e).w / box(e).h / (e.naturalWidth / e.naturalHeight) - 1) > .04).map(e => e.getAttribute('src'));
  const soft = pics.filter(e => e.tagName === 'IMG' && e.naturalWidth && Math.max(box(e).w / e.naturalWidth, box(e).h / e.naturalHeight) > 1.5).map(e => e.getAttribute('src'));
  const rgb = v => { const m = (v || '').match(/[\d.]+/g); return m && (m.length < 4 || +m[3] > .5) ? m.slice(0, 3).map(Number) : null };
  const field = [document.body, ...all].filter(e => { const c = rgb(getComputedStyle(e).backgroundColor); return c && (Math.max(...c) - Math.min(...c) > 45 || Math.max(...c) < 70) }).reduce((m, e) => Math.max(m, seen(e)), 0);
  const secs = [...document.querySelectorAll('body > header, body > section, body > footer, main > *, body > div > header, body > div > main > *')].filter(vis).filter(e => box(e).h > 90);
  const pair = s => { const h = [...s.querySelectorAll('h2,h3')].find(vis); if (!h || s.querySelector('img,svg,video')) return false; const b = box(h), t = [...s.querySelectorAll('p,ol,ul,dl,table')].filter(vis).map(box).filter(c => c.x > b.x + 60 && Math.abs(c.y - b.y) < 90 && c.x > W * .28); return b.x < W * .34 && t.length > 0 };
  let run = 0, longest = 0; for (const s of secs) { run = pair(s) ? run + 1 : 0; longest = Math.max(longest, run) }
  let cards = ''; for (const e of all) { const k = [...e.children].filter(vis); if (k.length < 3) continue; const b = k.map(box); if (b.every(c => Math.abs(c.w - b[0].w) < 3 && Math.abs(c.y - b[0].y) < 3 && c.w < W * .45 && c.w > 120) && k.every(c => c.querySelector('h3,h4,strong,b,h2') && c.querySelector('p,span') && (() => { const s = getComputedStyle(c); return parseFloat(s.borderRadius) > 2 || s.boxShadow !== 'none' || parseFloat(s.borderTopWidth) > 0 && parseFloat(s.borderLeftWidth) > 0 || rgb(s.backgroundColor) })())) { cards = (e.className || e.tagName).toString().slice(0, 40); break } }
  const ws = [...pics, ...text].map(box), wide = Math.max(0, ...[...all].filter(e => e.tagName === 'IMG' || own(e) || rgb(getComputedStyle(e).backgroundColor)).map(e => box(e).w)) / W;
  const mid = text.filter(e => ['H1', 'H2', 'H3', 'P', 'BLOCKQUOTE'].includes(e.tagName)), centered = mid.length ? mid.filter(e => getComputedStyle(e).textAlign === 'center').length / mid.length : 0;
  const round = all.filter(e => { const s = getComputedStyle(e), b = box(e); return parseFloat(s.borderRadius) >= 8 && b.w > 140 && b.h > 70 && !['IMG', 'BUTTON', 'A'].includes(e.tagName) && (s.boxShadow !== 'none' || rgb(s.backgroundColor)) && parseFloat(s.borderRadius) < b.w * .4 }).length;
  const runs = e => [...e.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim()).flatMap(n => { const r = document.createRange(); r.selectNodeContents(n); return [...r.getClientRects()] }).filter(r => r.width > 1);
  const cut = [], faint = []; for (const e of text) { if (e.closest('[aria-hidden=true]')) continue; let L = 0, R = W, free = false, a = e;
    while (a && a !== document.documentElement) { const s = getComputedStyle(a); if (/auto|scroll/.test(s.overflowX)) { free = true; break } if (/hidden|clip/.test(s.overflowX) && a !== document.body) { const r = a.getBoundingClientRect(); L = Math.max(L, r.left); R = Math.min(R, r.right) } a = a.parentElement }
    const said = e.textContent.trim().replace(/\s+/g, ' ').slice(0, 40), rs = runs(e); if (!free && rs.some(r => r.right > R + 3 || r.left < L - 3)) cut.push(said);
    if (e.closest('svg')) continue; let g = e, bg = null, unsure = false; while (g) { const s = getComputedStyle(g); if (s.backgroundImage !== 'none' || +s.opacity < 1 || s.mixBlendMode !== 'normal') { unsure = true; break } if (bg = rgb(s.backgroundColor)) break; g = g.parentElement }
    const ink = rgb(getComputedStyle(e).color), b = box(e); if (unsure || !ink || all.some(q => (['IMG', 'VIDEO', 'svg'].includes(q.tagName) || !q.contains(e) && !e.contains(q) && ['absolute', 'fixed', 'sticky'].includes(getComputedStyle(q).position)) && !e.contains(q) && (() => { const o = box(q); return o.x < b.x + b.w && o.x + o.w > b.x && o.y < b.y + b.h && o.y + o.h > b.y })())) continue;
    const lum = c => c.map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4).reduce((t, v, i) => t + v * [.2126, .7152, .0722][i], 0), hi = Math.max(lum(ink), lum(bg || [255, 255, 255])), lo = Math.min(lum(ink), lum(bg || [255, 255, 255])), ratio = (hi + .05) / (lo + .05), size = px(e), big3 = size >= 24 || size >= 18.6 && +getComputedStyle(e).fontWeight >= 700;
    if (ratio < (big3 ? 3 : 4.5)) faint.push(said + ' (' + ratio.toFixed(1) + ':1)') }
  const ys = ws.filter(b => b.h < 3000).sort((a, b) => a.y - b.y); let gap = 0, at = 0, low = 0; for (const b of ys) { if (b.y - low > gap && low > 0) { gap = b.y - low; at = low } low = Math.max(low, b.y + b.h) }
  return {w: W, h: H, height: document.documentElement.scrollHeight, over: document.documentElement.scrollWidth - W, h1: h1 ? px(h1) : 0, h1y: h1 ? box(h1).y : -1, h1b: h1 ? box(h1).y + box(h1).h : -1, big, firstBig, body, pic: pics.reduce((m, e) => Math.max(m, seen(e)), 0), field, broken, bent, soft, cut, faint, pair: longest, cards, wide, centered, round, gap: Math.round(gap), gapAt: Math.round(at),
    fonts: [...new Set(text.map(e => getComputedStyle(e).fontFamily.split(',')[0].replace(/["']/g, '').trim().toLowerCase()))], sections: secs.length, pictures: pics.length, small: Math.min(...text.map(px))}
}"""

SHOOT = r"""
const {chromium} = require('playwright'); const [url, dir, fn] = process.argv.slice(2);
(async () => { const b = await chromium.launch(), out = {};
  for (const [name, w, h] of [['computer', 1440, 900], ['phone', 390, 844], ['tablet', 900, 1100]]) { const p = await b.newPage({viewport: {width: w, height: h}, reducedMotion: 'reduce'});
    await p.goto(url, {waitUntil: 'load', timeout: 40000}); await p.waitForLoadState('networkidle', {timeout: 8000}).catch(() => {}); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(250);
    out[name] = await p.evaluate('(' + fn + ')()'); await p.screenshot({path: dir + '/' + name + '-1-first-screen.png'});
    if (name === 'tablet') { await p.close(); continue } const full = out[name].height, step = name === 'phone' ? 2400 : 2000; let n = 2; for (let y = 0; y < full && n < 9; y += step, n++) await p.screenshot({path: dir + '/' + name + '-' + n + '.png', fullPage: true, clip: {x: 0, y, width: w, height: Math.min(step, full - y)}});
    await p.close(); }
  console.log(JSON.stringify(out)); await b.close(); })().catch(e => console.log(JSON.stringify({error: String(e).slice(0, 300)})));
"""
BROWSERS = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "chrome", "msedge", "brave-browser")
INSTALLED = ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
             "/Applications/Chromium.app/Contents/MacOS/Chromium", r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
             r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")


def with_playwright(page, into):
    node = shutil.which("node")
    if not node or os.environ.get("BUILDROOM_NO_PLAYWRIGHT"):
        return None
    env = dict(os.environ)
    npm = shutil.which("npm")
    try:
        root = subprocess.run([npm, "root", "-g"], capture_output=True, text=True, timeout=20).stdout.strip() if npm else ""
        env["NODE_PATH"] = os.pathsep.join(x for x in (env.get("NODE_PATH", ""), root) if x)
        with tempfile.TemporaryDirectory() as td:
            s = Path(td) / "shoot.cjs"
            s.write_text(SHOOT, encoding="utf-8")
            r = subprocess.run([node, str(s), Path(page).resolve().as_uri(), str(into), MEASURE], capture_output=True, text=True, timeout=150, env=env)
        out = json.loads((r.stdout or "").strip().splitlines()[-1])
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None
    return None if "error" in out else out


def with_browser(page, into):
    """Chrome or Edge on their computer, with nothing to install. The page is copied beside itself, moved up a screen at a time, and the copies are removed."""
    exe = os.environ.get("BUILDROOM_BROWSER") or next((shutil.which(b) for b in BROWSERS if shutil.which(b)), None) or next((p for p in INSTALLED if Path(p).is_file()), None)
    if not exe:
        return None
    page, out, src = Path(page).resolve(), {}, Path(page).read_text(encoding="utf-8", errors="replace")
    tmp = page.with_name(".look-copy.html")
    root = ["--no-sandbox"] if hasattr(os, "geteuid") and os.geteuid() == 0 else []

    def go(extra, more, w, h):
        tmp.write_text(src.replace("</body>", extra + "</body>") if "</body>" in src else src + extra, encoding="utf-8")
        with tempfile.TemporaryDirectory() as prof:
            return subprocess.run([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-prefers-reduced-motion", *root, f"--user-data-dir={prof}", f"--window-size={w},{h}", "--virtual-time-budget=6000", *more, tmp.as_uri()],
                                  capture_output=True, text=True, timeout=90)
    try:
        for name, w, h in (("computer", 1440, 900), ("phone", 500, 900), ("tablet", 900, 1100)):          # an installed browser will not open narrower than about 500
            r = go("<script>addEventListener('load',()=>setTimeout(()=>{const p=document.createElement('pre');p.id='br-look';p.textContent=JSON.stringify((" + MEASURE.replace("</", "<\\/") + ")());document.documentElement.append(p)},900))</script>", ["--dump-dom"], w, h)
            m = re.search(r'<pre id="br-look">(.*?)</pre>', r.stdout or "", re.S)
            if not m:
                return None
            out[name] = json.loads(html.unescape(m[1]))
            for n in range(1 if name == "tablet" else min(7, 1 + (int(out[name]["height"]) - 1) // h)):
                go(f"<style>html{{overflow:hidden!important}}body{{position:relative!important;top:-{n * h}px!important}}</style>" if n else "", [f"--screenshot={into / f'{name}-{n + 1}' }.png"], w, h)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    finally:
        tmp.unlink(missing_ok=True)
    return out


def findings(src, page, m, design, sample):
    """(what must change, what to look at twice) from the page itself and from the measuring."""
    fix, look = [], []
    if sample:
        mine, theirs = words(src), {w for w in words(sample) if len(w.split()) >= 4 or re.search(r"\d{3}.\d{4}|@", w)}
        left = [w for w in mine if w in theirs]
        names = [n for n in design["names"] if any(re.search(rf"\b{re.escape(n)}\b", w) for w in mine)]
        if left:
            fix.append(("sample_words", f"{len(left)} lines are still the sample's: " + "; ".join(x[:60] for x in left[:4])))
        if len(names) > 1 or names and left:
            fix.append(("sample_names", "names from the sample are on the page: " + ", ".join(names)))
        root = lambda s: {k: v for k, v in dslib.root_vars(dslib._strip_comments("".join(re.findall(r"<style>(.*?)</style>", s, re.S)))).items() if k in ("--c-surface", "--c-accent", "--c-ink", "--c-bg")}      # noqa: E731
        a, b = root(src), root(sample)
        if a and sum(a.get(k) == b.get(k) for k in b) >= 3:
            fix.append(("sample_colors", "it still wears the sample's colors. Take theirs from a photo, the truck, the sign, the uniform, the building"))
    left = re.findall(r"data-shot=\"", src)
    missing = [s for s in re.findall(r"<img[^>]*src=\"([^\"]+)\"", src) if not re.match(r"https?:|data:", s) and not (Path(page).parent / s).is_file()]
    if missing:
        fix.append(("missing_pictures", "pictures the page asks for are not there: " + ", ".join(missing[:4]) + ". Use theirs, draw something, or take the slot out"))
    if left:
        look.append(("shot_notes", f"{len(left)} data-shot notes are for you. Take them out before it goes live"))
    if not m:
        return fix, look
    c, p = m["computer"], m["phone"]
    if c["broken"]:
        fix.append(("broken_pictures", "pictures that do not load: " + ", ".join(map(str, c["broken"][:4]))))
    if c["bent"] or p["bent"]:
        fix.append(("bent_pictures", "pictures squashed or stretched: " + ", ".join(map(str, (c["bent"] or p["bent"])[:4])) + ". Give them object-fit: cover"))
    t = m.get("tablet") or c
    for name, k in (("computer", c), ("tablet", t), ("phone", p)):
        if k["cut"]:
            fix.append(("cut_words", f"words run off the edge on the {name}: " + "; ".join(k["cut"][:3])))
    faint = list(dict.fromkeys(c["faint"] + t["faint"] + p["faint"]))
    if faint:
        fix.append(("faint_words", "words too close in color to what is behind them: " + "; ".join(faint[:4])))
    if c["firstBig"] < 64:
        fix.append(("timid", f"the largest words on the first screen are {c['firstBig']:.0f}px. On a computer the name or the headline should be 72px or more, often far more"))
    if c["pic"] < .22 and c["field"] < .3 and c["firstBig"] < 130:
        fix.append(("nothing_to_see", "the first screen has no large picture, no field of color and no huge type. A stranger has nothing to stop for"))
    if c["pair"] >= 3:
        fix.append(("same_section", f"{c['pair']} sections in a row are a heading on the left and words on the right. Rebuild at least two: a full-width picture, one huge line, a list set like a menu, a price board"))
    if c["cards"]:
        fix.append(("cards", f"a row of matching boxes ({c['cards']}). Set it as a list with rules, a menu, a table, or one large and two small"))
    if c["wide"] < .9:
        fix.append(("narrow", f"nothing on the page is wider than {c['wide']:.0%} of the screen. Let one picture or one field of color run edge to edge"))
    if c["round"] >= 4:
        fix.append(("boxes", f"{c['round']} rounded panels. Let space and lines do the separating"))
    if c["centered"] > .6:
        look.append(("centered", f"{c['centered']:.0%} of the headings and paragraphs are centered. Usually that is a default, not a decision"))
    common = sorted(set(c["fonts"]) & EVERYWHERE)
    if common:
        fix.append(("everywhere_font", "the typeface half the internet uses: " + ", ".join(common) + ". Choose one with a voice"))
    if c["gap"] > 520:
        look.append(("hole", f"{c['gap']}px with nothing in it, starting {c['gapAt']}px down"))
    if c["pictures"] == 0:
        fix.append(("no_pictures", "not one picture or drawing. With no photos, draw one thing from their world in a few plain shapes (paperback and daybook show how)"))
    if c["soft"]:
        look.append(("soft_pictures", "pictures shown larger than they are, so they may look soft: " + ", ".join(map(str, c["soft"][:3]))))
    if t["over"] > 1:
        fix.append(("sideways_tablet", f"the page slides sideways on a tablet by {t['over']:.0f}px"))
    if p["over"] > 1:
        fix.append(("sideways", f"the page slides sideways on a phone by {p['over']:.0f}px"))
    if p["small"] < 14:
        look.append(("tiny", f"words at {p['small']:.0f}px on a phone"))
    if p["w"] and p["firstBig"] < 34:
        fix.append(("timid_phone", f"the largest words on a phone's first screen are {p['firstBig']:.0f}px"))
    return fix, look


def record(out):
    p = Path(out) / "look.json"
    r = dslib.read_json(p)
    if not isinstance(r, dict):
        dslib.emit({"ok": False, "error": f"no {p}. Run homepage.py start first"}, 2)
    page = Path(out) / "page/index.html"
    if not page.is_file():
        dslib.emit({"ok": False, "error": f"no {page}"}, 2)
    return p, r, page, page.read_text(encoding="utf-8", errors="replace")


def plain(k):
    return k.replace("tell_", "")


def keep_chosen(r, a):
    """What the member's own brand really has, with the reason, kept in look.json so it is said once."""
    r["chosen"] = {**r.get("chosen", {}), **{plain(k): v.strip() for k, v in (x.split("=", 1) for x in a.chosen or [] if "=" in x) if v.strip()}}
    return r["chosen"]


def mark(page, src):
    """The page and its pictures, as one fingerprint: a look counts only for the page it looked at."""
    h = hashlib.sha256(src.encode())
    for s in re.findall(r"<img[^>]*src=\"([^\"]+)\"", src):
        f = page.parent / s
        h.update(f"{s}{f.stat().st_size if f.is_file() else 0}".encode())
    return h.hexdigest()[:16]


def cmd_designs(a):
    idx, _ = library()
    dslib.emit({"ok": True, "designs": [{k: d[k] for k in ("id", "is", "for", "photos", "needs", "feels")} for d in idx["designs"]],
                "next": "Choose by what the member's page could BE, not only by trade. Then: homepage.py start --design <id> --out Design/website"})


def cmd_start(a):
    idx, pages = library()
    d = next((x for x in idx["designs"] if x["id"] == a.design), None)
    if not d:
        dslib.emit({"ok": False, "error": f"no design called {a.design}. The designs are: " + ", ".join(x["id"] for x in idx["designs"])}, 2)
    page = Path(a.out) / "page/index.html"
    if page.exists() and not a.again:
        dslib.emit({"ok": False, "error": f"{page} is already there. Add --again to start over from a design; the old page is kept beside it"}, 1)
    if page.exists():
        n = next(i for i in range(1, 99) if not page.with_name(f"index-before-{i}.html").exists())
        page.replace(page.with_name(f"index-before-{n}.html"))
    dslib.write_atomic(page, pages[d["id"]])
    (page.parent / "img").mkdir(exist_ok=True)
    dslib.write_json(Path(a.out) / "look.json", {"schema": "buildroom-look/1", "design": d["id"], "facts": a.facts or "", "looks": []})
    shots = re.findall(r"src=\"([^\"]+)\"[^>]*data-shot=\"([^\"]+)\"", pages[d["id"]])
    dslib.emit({"ok": True, "page": str(page), "design": d["id"], "it_is": d["is"], "pictures": [{"file": f, "shot": html.unescape(s)} for f, s in shots],
                "next": "Read the page, decide what theirs IS, then rewrite it: their words, their colors, their pictures, and at least one part this design does not have. Then homepage.py look"})


def cmd_look(a):
    if a.page:
        page = Path(a.page)
        if not page.is_file():
            dslib.emit({"ok": False, "error": f"no {page}"}, 2)
        into = page.parent / "look"
        into.mkdir(exist_ok=True)
        for old in [*into.glob("computer-*.png"), *into.glob("phone-*.png")]:
            old.unlink()
        src = page.read_text(encoding="utf-8", errors="replace")
        m = with_playwright(page, into.resolve()) or with_browser(page, into.resolve())
        fix, look = findings(src, page, m, {"names": []}, "")
        fix += [("tell_" + t["id"], f"{t['name']} ({t['where']})") for t in design_check.tells(src, page.parent) if t["id"] != "three_cards"]
        dslib.emit({"ok": not fix, "pictures": sorted(str(x) for x in into.glob("*.png")), "must_change": [f"{k}: {t}" for k, t in fix], "look_twice": [f"{k}: {t}" for k, t in look]}, 1 if fix else 0)
    if not a.out:
        dslib.emit({"ok": False, "error": "give --out Design/website, or --page and one page"}, 2)
    p, r, page, src = record(a.out)
    idx, pages = library()
    d = next((x for x in idx["designs"] if x["id"] == r["design"]), None)
    n = len(r["looks"]) + 1
    into = Path(a.out) / f"look-{n}"
    into.mkdir(exist_ok=True)
    for old in into.glob("*.png"):
        old.unlink()
    m = with_playwright(page, into.resolve()) or with_browser(page, into.resolve())
    fix, look = findings(src, page, m, d, pages.get(r["design"], ""))
    fix += [("tell_" + t["id"], f"{t['name']} ({t['where']})") for t in design_check.tells(src, page.parent) if t["id"] != "three_cards"]
    ok = keep_chosen(r, a)
    look += [(k, t + " (kept: " + ok[plain(k)] + ")") for k, t in fix if plain(k) in ok]
    fix = [(k, t) for k, t in fix if plain(k) not in ok]
    r["looks"].append({"n": n, "mark": mark(page, src), "seen": bool(m), "fix": [list(x) for x in fix], "measured": {k: {q: m[k][q] for q in ("h1", "firstBig", "pic", "field", "wide", "pair")} for k in m} if m else {}})
    dslib.write_json(p, r)
    dslib.emit({"ok": True, "look": n, "pictures": sorted(str(x) for x in into.glob("*.png")), "must_change": [f"{k}: {t}" for k, t in fix], "look_twice": [f"{k}: {t}" for k, t in look],
                "next": ("Open every picture and look at it as a stranger would. Then write judge.json: five weakest things, worst first, and honest scores. " if m else
                         "No browser here could take pictures. Ask the member to open the page and send you a screenshot of the top on a computer and on a phone, and judge from those. ") + "Then homepage.py judge"})


def cmd_judge(a):
    p, r, page, src = record(a.out)
    j = dslib.read_json(a.file)
    if not isinstance(j, dict):
        dslib.emit({"ok": False, "error": f"{a.file} is not a JSON file"}, 2)
    if not r["looks"] or r["looks"][-1]["mark"] != mark(page, src):
        dslib.emit({"ok": False, "error": "the page changed since the last look, or was never looked at. Run homepage.py look, look at the pictures, then judge"}, 1)
    s, bad = j.get("scores") or {}, []
    bad += [f"scores: {k} is missing ({SCORES[k]})" for k in SCORES if not isinstance(s.get(k), int) or not 1 <= s[k] <= 5]
    said = lambda k: [x for x in j.get(k) or [] if isinstance(x, str) and len(x.split()) >= 3]      # noqa: E731
    if len(str(j.get("is") or "").split()) < 2:
        bad.append('is: what the page IS, in a few words ("the door of the work truck"). If you cannot say, it is not one thing yet')
    if len(said("only_theirs")) < 3:
        bad.append("only_theirs: three things on the page that no competitor could put on theirs")
    if len(said("weakest")) < 5:
        bad.append("weakest: five things, worst first. There are always five")
    before = [x for x in r["looks"][:-1] if x.get("judge")]
    need = 3 if len(before) == 1 else 1 if before else 0          # the first round of fixing is a real one; after that a single change is fine
    if len(said("fixed")) < need:
        bad.append(f"fixed: at least {'three things' if need == 3 else 'one thing'} that changed since the last look")
    if bad:
        dslib.emit({"ok": False, "error": "the judging is not finished", "missing": bad}, 1)
    r["looks"][-1]["judge"] = {k: j.get(k) for k in ("is", "only_theirs", "scores", "weakest", "fixed", "eyes")}
    dslib.write_json(p, r)
    low = [f"{k} {s[k]}: {SCORES[k]}" for k in SCORES if s[k] < 4]
    dslib.emit({"ok": True, "low": low, "next": "Fix the five weakest and everything under must_change, then homepage.py look again. The first page is never the one to show." if len([x for x in r["looks"] if x.get("judge")]) < 2 or low else "homepage.py done"})


def cmd_done(a):
    p, r, page, src = record(a.out)
    judged = [x for x in r["looks"] if x.get("judge")]
    left, watch = [], []
    if not r["looks"] or r["looks"][-1]["mark"] != mark(page, src):
        left.append("the page changed since the last look. Look again")
    elif not r["looks"][-1].get("judge"):
        left.append("the last look was never judged. Judge it")
    if len({x["mark"] for x in judged}) < 2:
        left.append(f"{len(judged)} look judged. It takes two at least, with real changes between them")
    last = judged[-1]["judge"]["scores"] if judged else {}
    left += [f"{k} scored {last[k]}: {SCORES[k]}" for k in SCORES if k in last and last[k] < 4]
    chosen = keep_chosen(r, a)
    if r["looks"]:
        for k, t in r["looks"][-1]["fix"]:
            (watch if plain(k) in chosen else left).append(t)
    facts = a.business_file or r.get("facts")
    ns = argparse.Namespace(page=str(page), business_file=facts if facts and Path(facts).is_file() else None, copy=r.get("facts") if r.get("facts") and Path(r["facts"]).is_file() else None, images=None, tokens=None, vault=None,
                            audience=a.audience, render=False, out=None)
    out, _ = design_check.check(ns)
    measured = bool(r["looks"] and r["looks"][-1].get("seen"))
    for i in out.get("items", []):
        if i["id"].startswith("contrast_") and measured:          # the pictures were measured word by word, which beats guessing from the color names
            continue
        if i["level"] == "FIX":
            left.append(f"{i['message']}" + (f" ({i['fix']})" if i["fix"] else ""))
        elif i["id"] in ("numbers", "small_text", "one_action"):
            watch.append(i["message"])
    r["shown"] = not left
    dslib.write_json(p, r)
    dslib.emit({"ok": not left, "verdict": "SHOW IT" if not left else "NOT YET", "left": left, "mention": watch, "page": str(page), "looks": len(r["looks"])}, 0 if not left else 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("designs").set_defaults(go=cmd_designs)
    s = sub.add_parser("start")
    s.add_argument("--design", required=True); s.add_argument("--out", required=True); s.add_argument("--facts"); s.add_argument("--again", action="store_true"); s.set_defaults(go=cmd_start)
    s = sub.add_parser("look")
    s.add_argument("--out"); s.add_argument("--page"); s.add_argument("--chosen", action="append"); s.set_defaults(go=cmd_look)
    s = sub.add_parser("judge")
    s.add_argument("--out", required=True); s.add_argument("--file", required=True); s.set_defaults(go=cmd_judge)
    s = sub.add_parser("done")
    s.add_argument("--out", required=True); s.add_argument("--business-file"); s.add_argument("--audience", choices=["50plus", "general"], default="50plus"); s.add_argument("--chosen", action="append"); s.set_defaults(go=cmd_done)
    a = ap.parse_args()
    a.go(a)


if __name__ == "__main__":
    main()
