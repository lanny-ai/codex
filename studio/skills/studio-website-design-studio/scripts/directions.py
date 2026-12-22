#!/usr/bin/env python3
"""Website Design Studio: the three directions, side by side.

A design project lives in the builder's vault at Design/<project>/ (Design/landing-page/ by default).
Each round holds up to three very different takes of the same page, each in its own folder with an
index.html written on the page token contract (dslib.VAR_OF, dslib.SCALAR_VARS, dslib.ATTRS). This
script registers them, builds one side-by-side board, records the builder's pick, and holds the cap
of three rounds so the session never turns into a slot machine.

Usage
  directions.py init   --project Design/landing-page [--deliverable "landing page"] [--audience 50plus|general]
                       [--copy path/to/approved-copy.md]
  directions.py new    --project P --name "Field Guide" --idea "…" --for "…" [--refs T-001,T-004,T-009] [--vault V] [--design sign-painter]
                       [--round N]   a full round is refused: start the next one on purpose with --round N
                       writes directions/r<N>-<slug>/index.html as a starter on the token contract
  directions.py board  --project P [--round N] [--inline] [--out directions.html]
                       --inline puts each page's local images and stylesheets inside the board (one file to share)
  directions.py pick   --project P --name "Field Guide" [--round N] [--mix "the hero of Survey"] [--note "…"]
                       copies the chosen page to page/index.html for the tweak bar
  directions.py remove --project P --name "Front Page" [--round N]   takes a direction out (kept in directions/removed-…)
  directions.py status --project P
Every command prints JSON. Exit 1 on a refusal.
"""
import argparse, base64, html, mimetypes, os, re, shutil, sys, urllib.parse
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dslib  # noqa: E402

CAP_ROUNDS, PER_ROUND = 3, 3
DELIVERABLES = ("landing page", "opt-in page", "sales page", "thank-you page", "webinar slides", "one-pager", "other")

STARTER = """<!doctype html>
<html lang="en" data-eyebrows="off" data-head-italic="off" data-buttons="solid" data-photo="natural"
      data-hero="split" data-texture="none" data-density="regular" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<!-- Direction: {name}. {idea}
     Written on the AI Momentum Studio page token contract: every color, font and size below comes from these
     variables, and the data- attributes on <html> switch the tweak bar's toggles. -->
<style>
:root {{
  --c-bg: #ffffff; --c-surface: #f3f4f6; --c-ink: #161616; --c-muted: #4a4a4a;
  --c-accent: #1d4ed8; --c-accent-ink: #ffffff; --c-line: #d9d9d9;
  --font-head: "Archivo", system-ui, sans-serif; --font-body: "Source Serif 4", Georgia, serif;
  --w-head: 700; --size-base: {base}px; --scale: 1.25; --measure: 66ch; --leading: 1.6;
  --space: 8px; --radius: 6px; --shadow: 0 1px 2px rgba(0,0,0,.08); --motion: 1;
}}
[data-theme="dark"] {{ --c-bg: #121212; --c-surface: #1d1d1d; --c-ink: #f2f2f2; --c-muted: #bdbdbd; --c-line: #333333; }}
@media (prefers-reduced-motion: reduce) {{ :root {{ --motion: 0; }} }}
body {{ margin: 0; background: var(--c-bg); color: var(--c-ink); font: var(--size-base)/var(--leading) var(--font-body); }}
h1, h2, h3 {{ font-family: var(--font-head); font-weight: var(--w-head); line-height: 1.15; }}
</style>
</head>
<body>
<main>
  <!-- [write: hero — the headline and sub from the approved copy, one primary button] -->
  <!-- [write: the sections from the approved copy, in this direction's own layout] -->
</main>
</body>
</html>
"""


def proj(p):
    return Path(p)


def load(p):
    f = proj(p) / "design.json"
    if not f.exists():
        dslib.emit({"ok": False, "error": f"no design project at {p}; run init first"}, 1)
    data = dslib.read_json(f)
    if not isinstance(data, dict) or not isinstance(data.get("rounds", []), list):
        dslib.emit({"ok": False, "error": f"{f} is not a design project file; restore it from a backup"}, 1)
    for key, blank in (("deliverable", "landing page"), ("audience", "50plus"), ("copy", ""), ("rounds", []),
                       ("picked", None), ("cap_rounds", CAP_ROUNDS)):
        data.setdefault(key, blank)
    return data


def save(p, data):
    dslib.write_json(proj(p) / "design.json", data)


def cmd_init(a):
    f = proj(a.project) / "design.json"
    if f.exists():
        return {"ok": True, "project": str(proj(a.project)), "created": False, **status(load(a.project))}
    if a.deliverable not in DELIVERABLES:
        dslib.emit({"ok": False, "error": f"--deliverable must be one of {', '.join(DELIVERABLES)}"}, 1)
    data = {"schema": "studio-design-project/1", "project": proj(a.project).name, "created": str(date.today()),
            "deliverable": a.deliverable, "audience": a.audience, "copy": a.copy or "", "rounds": [],
            "picked": None, "cap_rounds": CAP_ROUNDS}
    proj(a.project).mkdir(parents=True, exist_ok=True)
    save(a.project, data)
    return {"ok": True, "project": str(proj(a.project)), "created": True, "deliverable": a.deliverable,
            "audience": a.audience}


def current_round(data):
    return data["rounds"][-1]["n"] if data["rounds"] else 0


def cmd_new(a):
    data = load(a.project)
    rnd = a.round or (current_round(data) or 1)
    if not a.round and data["rounds"] and len(data["rounds"][-1]["directions"]) >= PER_ROUND:
        dslib.emit({"ok": False, "error": f"round {rnd} already has {PER_ROUND} directions. A new round is one of only "
                    f"{CAP_ROUNDS}: start it on purpose, after the builder asks for more, with --round {rnd + 1}; "
                    "or replace one with directions.py remove"}, 1)
    if rnd > data.get("cap_rounds", CAP_ROUNDS):
        dslib.emit({"ok": False, "error": f"round {rnd} is past the cap of {CAP_ROUNDS} rounds. Pick the closest "
                    "direction and fine-tune it with the tweak bar; say what is still wrong in words."}, 1)
    if rnd > current_round(data) + 1:
        dslib.emit({"ok": False, "error": f"round {current_round(data) + 1} comes next"}, 1)
    if rnd > current_round(data):
        data["rounds"].append({"n": rnd, "started": str(date.today()), "directions": []})
    r = next(x for x in data["rounds"] if x["n"] == rnd)
    slug = dslib.slugify(a.name)
    if any(d["slug"] == slug for d in r["directions"]):
        dslib.emit({"ok": False, "error": f"round {rnd} already has a direction called {a.name}"}, 1)
    if len(r["directions"]) >= PER_ROUND:
        dslib.emit({"ok": False, "error": f"round {rnd} already has {PER_ROUND} directions"}, 1)
    refs = [x.strip().upper() for x in (a.refs or "").split(",") if x.strip()]
    warnings = []
    if len(refs) < 3:
        warnings.append(f"{len(refs)} reference(s) named; each direction should draw on at least three")
    if refs and any(d["refs"][:1] == refs[:1] for d in r["directions"]):
        warnings.append(f"{refs[0]} is already the main reference of another direction in this round")
    if a.vault:
        tj = Path(a.vault) / "Design" / "Taste Vault" / "taste.json"
        known = {x["id"] for x in dslib.read_json(tj).get("refs", [])} if tj.exists() else set()
        missing = [x for x in refs if x not in known]
        if missing:
            dslib.emit({"ok": False, "error": f"not in the taste vault: {', '.join(missing)}"}, 1)
    d = {"name": a.name.strip(), "slug": slug, "idea": a.idea.strip(), "for": a.for_.strip(),
         "refs": refs,
         "dir": f"directions/r{rnd}-{slug}"}
    page = proj(a.project) / d["dir"] / "index.html"
    if not page.exists():
        base = dslib.MIN_BODY_PX_50PLUS if data.get("audience") == "50plus" else dslib.MIN_BODY_PX
        if a.design:
            import homepage
            pages = homepage.library()[1]
            if a.design not in pages:
                dslib.emit({"ok": False, "error": f"no design called {a.design}. The designs are: " + ", ".join(sorted(pages))}, 1)
            dslib.write_atomic(page, pages[a.design])
            (page.parent / "img").mkdir(exist_ok=True)
        else:
            dslib.write_atomic(page, STARTER.format(title=html.escape(a.name), name=html.escape(a.name),
                                                idea=html.escape(a.idea), base=base))
    r["directions"].append(d)
    save(a.project, data)
    return {"ok": True, "round": rnd, "direction": d, "page": str(page), "warnings": warnings,
            "rounds_left_after_this": data.get("cap_rounds", CAP_ROUNDS) - rnd}


WAYS = {1: "one way", 2: "two ways", 3: "three ways"}
# White, gray and black only: the pages in the frames are the picture, and nothing around them may color the choice.
BOARD = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Three Directions</title><style>
:root{{--bg:#ffffff;--ink:#111111;--muted:#5a5a5a;--line:#dcdcdc}}
@media (prefers-color-scheme:dark){{:root{{--bg:#161616;--ink:#f1f1f1;--muted:#adadad;--line:#3a3a3a}}}}
*{{box-sizing:border-box;min-width:0}}html{{color-scheme:light dark;background:var(--bg)}}body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 "Inter",-apple-system,"Segoe UI",system-ui,Roboto,Arial,sans-serif;-webkit-font-smoothing:antialiased;overflow-wrap:break-word}}
main{{padding:0 clamp(18px,3.4vw,64px) 80px}}.top{{padding:clamp(36px,6vw,88px) 0 clamp(26px,3.6vw,50px)}}h1{{margin:0 0 20px;font-size:clamp(38px,6.6vw,100px);line-height:.98;letter-spacing:-.045em;font-weight:700;text-wrap:balance}}.lead{{color:var(--muted);margin:0;max-width:62ch;font-size:clamp(17px,1.6vw,20px)}}
.bar{{position:sticky;top:0;z-index:5;background:var(--bg);display:flex;gap:10px 26px;align-items:center;flex-wrap:wrap;padding:12px 0;border-bottom:1px solid var(--line);margin-bottom:clamp(26px,3vw,44px)}}.bar p{{margin:0;color:var(--muted)}}.bar .seg{{display:flex;gap:0;border:1px solid var(--ink);border-radius:99px;overflow:hidden}}.seg button{{font:inherit;font-weight:600;font-size:16px;color:var(--ink);background:none;border:0;min-height:44px;padding:0 20px;cursor:pointer}}.seg button[aria-pressed=true]{{background:var(--ink);color:var(--bg)}}
.grid{{display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));gap:clamp(40px,4vw,60px) clamp(20px,2.2vw,40px);align-items:start}}.card{{scroll-margin-top:84px}}.card.big{{grid-column:1/-1}}
.card{{display:grid;grid-template-rows:subgrid;grid-row:span 4;row-gap:0}}.card header{{padding-bottom:18px}}h2{{margin:0 0 6px;font-size:clamp(26px,2.7vw,42px);line-height:1.05;letter-spacing:-.035em;font-weight:700;display:flex;gap:.45em}}.num{{color:var(--muted);font-weight:500}}.idea{{margin:0;color:var(--ink);font-size:18px;line-height:1.4;max-width:46ch}}
.frame{{position:relative;width:100%;overflow:hidden;background:#fff;box-shadow:0 0 0 1px var(--line);border-radius:4px}}.frame iframe{{display:block;position:absolute;top:0;left:0;border:0;transform-origin:0 0}}.phone .frame{{max-width:390px;border-radius:22px}}
.actions{{display:flex;gap:10px;flex-wrap:wrap;margin-top:18px}}.btn{{font:inherit;font-weight:600;font-size:16px;display:inline-flex;align-items:center;min-height:46px;padding:0 20px;border-radius:99px;border:1px solid var(--ink);background:none;color:var(--ink);cursor:pointer;text-decoration:none}}.btn:hover{{background:var(--ink);color:var(--bg)}}:focus-visible{{outline:3px solid var(--ink);outline-offset:3px}}
.meta{{margin:22px 0 0}}.meta div{{border-top:1px solid var(--line);padding:11px 0}}.meta dt{{color:var(--muted);font-size:16px}}.meta dd{{margin:1px 0 0;overflow-wrap:anywhere}}
@media(max-width:900px){{.grid{{grid-template-columns:minmax(0,1fr)}}.look{{display:none}}}}
@page{{size:letter landscape;margin:.4in}}@media print{{:root{{--bg:#fff;--ink:#111;--muted:#555;--line:#ccc}}.bar,.actions{{display:none}}main{{padding:0}}.top{{padding:0 0 10px}}h1{{font-size:26pt;margin-bottom:4px}}body{{font-size:9pt}}.lead,.idea{{font-size:9pt}}.grid{{grid-template-columns:repeat(var(--n),minmax(0,1fr));gap:14px}}.card header{{padding-bottom:6px}}h2{{font-size:14pt}}.meta{{margin-top:8px}}.meta div{{padding:3px 0}}.meta dt{{font-size:8pt}}}}
</style></head><body><main><div class="top"><h1>One {thing}, {ways}.</h1>
<p class="lead">Say what you like and what you don't about each, in plain words: "love the photo, hate the green". Then pick one, ask for three more like one of them, or mix two.</p></div>
<div class="bar"><div class="seg" role="group" aria-label="Screen size"><button type="button" data-view="desk" aria-pressed="true">Desktop view</button><button type="button" data-view="phone" aria-pressed="false">Phone view</button></div><p>Round {rnd} of {cap}. Scroll inside a page to see the rest of it.</p></div>
<div class="grid" style="--n:{n}">{cards}</div></main>
<script>
(function(){{var root=document.body,cards=[].slice.call(document.querySelectorAll(".card"));
function fit(paper){{var ph=root.classList.contains("phone");paper=paper===true;cards.forEach(function(c){{var f=c.querySelector(".frame"),i=f.querySelector("iframe"),w=ph?390:1280,s=(paper&&!ph?(970-14*(cards.length-1))/cards.length:f.clientWidth)/w,tall=ph?844:1700;
i.style.width=w+"px";if(!ph){{if(innerWidth<=900&&!paper)tall=960;i.style.height="700px";try{{tall=Math.min(tall,Math.max(700,i.contentDocument.documentElement.scrollHeight))}}catch(e){{}}if(c.classList.contains("big"))tall=Math.min(tall,Math.max(700,(innerHeight-130)/s))}}
i.style.height=tall+"px";i.style.transform="scale("+s+")";f.style.height=tall*s+"px"}})}}
cards.forEach(function(c){{c.querySelector("iframe").addEventListener("load",fit)}});
document.querySelectorAll("[data-view]").forEach(function(b){{b.addEventListener("click",function(){{root.classList.toggle("phone",b.getAttribute("data-view")==="phone");document.querySelectorAll("[data-view]").forEach(function(x){{x.setAttribute("aria-pressed",x===b)}});fit()}})}});
document.querySelectorAll(".look").forEach(function(b){{b.hidden=false;b.addEventListener("click",function(){{var c=b.closest(".card"),on=!c.classList.contains("big");cards.forEach(function(x){{x.classList.remove("big");var k=x.querySelector(".look");k.textContent="See it large";k.setAttribute("aria-pressed","false")}});if(on){{c.classList.add("big");b.textContent="Back to side by side";b.setAttribute("aria-pressed","true")}}fit();c.scrollIntoView({{block:"start"}})}})}});
if(innerWidth<640)document.querySelector("[data-view=phone]").click();addEventListener("resize",fit);addEventListener("beforeprint",function(){{fit(true)}});addEventListener("afterprint",fit);fit()}})();
</script></body></html>"""


LOCAL = re.compile(r"^(https?:|data:|//|#|mailto:|tel:)", re.I)


def _local(base, ref):
    ref = urllib.parse.unquote(re.split(r"[?#]", ref.strip(), 1)[0])
    return (Path(base) / ref).resolve() if ref else None


def inline_assets(page_html, page_dir):
    """Local images (src, srcset, poster), stylesheets and CSS url() made self-contained (data: URIs / <style>).
    A url() inside a linked stylesheet is resolved from that stylesheet's own folder."""
    def data_uri(base, rel):
        if LOCAL.match(rel.strip()):
            return None
        p = _local(base, rel)
        if not p or not p.is_file():
            return None
        mt = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        return f"data:{mt};base64," + base64.b64encode(p.read_bytes()).decode()

    def css_urls(css, base):
        def url(m):
            val = m.group(1).strip().strip("'\"")
            d = data_uri(base, val)
            return f'url("{d}")' if d else m.group(0)
        return re.sub(r"url\(([^)]+)\)", url, css)

    def link(m):
        href = re.search(r'href\s*=\s*["\']([^"\']+)', m.group(0))
        if not href or LOCAL.match(href.group(1)):
            return m.group(0)
        p = _local(page_dir, href.group(1))
        return f"<style>{css_urls(dslib.read_text(p), p.parent)}</style>" if p and p.is_file() else m.group(0)
    out = re.sub(r"<link\b[^>]*rel\s*=\s*[\"']?stylesheet[^>]*>", link, page_html, flags=re.I)

    def src(m):
        d = data_uri(page_dir, m.group(3))
        return f'{m.group(1)}={m.group(2)}{d}{m.group(2)}' if d else m.group(0)
    out = re.sub(r'\b(src|poster)=(["\'])([^"\']+)\2', src, out)

    def srcset(m):
        parts = []
        for item in m.group(3).split(","):
            bits = item.strip().split()
            if bits:
                d = data_uri(page_dir, bits[0])
                parts.append(" ".join([d or bits[0]] + bits[1:]))
        return f'{m.group(1)}={m.group(2)}{", ".join(parts)}{m.group(2)}'
    out = re.sub(r'\b(srcset)=(["\'])([^"\']+)\2', srcset, out)
    return css_urls(out, page_dir)


def cmd_board(a):
    data = load(a.project)
    if not data["rounds"]:
        dslib.emit({"ok": False, "error": "no directions yet: directions.py new …"}, 1)
    rnd = a.round or current_round(data)
    r = next((x for x in data["rounds"] if x["n"] == rnd), None)
    if not r:
        dslib.emit({"ok": False, "error": f"no round {rnd}"}, 1)
    import design_check  # noqa: E402
    cards, problems = [], []
    for i, d in enumerate(r["directions"], 1):
        page = proj(a.project) / d["dir"] / "index.html"
        if not page.exists():
            problems.append(f"{d['name']}: {d['dir']}/index.html is missing")
            continue
        src = dslib.read_text(page)
        if "[write:" in src:
            problems.append(f"{d['name']}: still has [write: …] placeholders")
        tells = design_check.tells(src)
        if a.inline:
            src = inline_assets(src, page.parent)
        else:
            base = f'<base href="{html.escape(d["dir"])}/">'
            hm = re.search(r"<head\b[^>]*>", src, re.I)
            if hm:
                src = src[:hm.end()] + base + src[hm.end():]
            else:
                dm = re.match(r"\s*<!doctype[^>]*>", src, re.I)
                src = (src[:dm.end()] + base + src[dm.end():]) if dm else base + src
        refs = ", ".join(d["refs"]) or "none named"
        t_line = ("no generic tells found" if not tells else
                  f"{len(tells)} generic tell{'s' if len(tells) != 1 else ''}: " + "; ".join(t['name'] for t in tells))
        full = "" if a.inline else f'<a class="btn" href="{html.escape(d["dir"])}/index.html" target="_blank" rel="noopener">Open full size</a>'
        cards.append(f"""<article class="card" id="d{i}">
<header><h2><span class="num">{i}</span>{html.escape(d['name'])}</h2><p class="idea">{html.escape(d['idea'])}</p></header>
<div class="frame"><iframe title="{html.escape(d['name'])}" loading="lazy" srcdoc="{html.escape(src, quote=True)}"></iframe></div>
<div class="actions"><button type="button" class="btn look" aria-pressed="false" hidden>See it large</button>{full}</div>
<dl class="meta"><div><dt>For</dt><dd>{html.escape(d['for'])}</dd></div><div><dt>Draws on</dt><dd>{html.escape(refs)}</dd></div><div><dt>Checked for the generic look</dt><dd>{html.escape(t_line)}</dd></div></dl>
</article>""")
    out = proj(a.project) / (a.out or f"directions-round-{rnd}.html")
    page = BOARD.format(ways=WAYS.get(len(cards), f"{len(cards)} ways"), thing=html.escape(data["deliverable"] if data["deliverable"] != "other" else "page"), rnd=rnd, cap=data.get("cap_rounds", CAP_ROUNDS), n=len(cards), cards="".join(cards))
    dslib.write_atomic(out, page)
    return {"ok": not problems, "board": str(out), "round": rnd, "directions": [d["name"] for d in r["directions"]],
            "problems": problems, "inline": bool(a.inline), "bytes": len(page.encode())}


def cmd_pick(a):
    data = load(a.project)
    d = rnd = None
    for r in sorted(data["rounds"], key=lambda x: -x["n"]):
        if a.round and r["n"] != a.round:
            continue
        d = next((x for x in r["directions"] if x["name"].lower() == a.name.lower() or x["slug"] == dslib.slugify(a.name)), None)
        if d:
            rnd = r["n"]
            break
    if not d:
        where = f"round {a.round}" if a.round else "any round"
        dslib.emit({"ok": False, "error": f"no direction '{a.name}' in {where}"}, 1)
    src = proj(a.project) / d["dir"]
    dest = proj(a.project) / "page"
    if dest.exists():
        keep = proj(a.project) / f"page-before-{date.today()}"
        n = 1
        while keep.exists():
            n += 1
            keep = proj(a.project) / f"page-before-{date.today()}-{n}"
        shutil.move(str(dest), keep)
    shutil.copytree(src, dest)
    fix_relative(dest / "index.html", src, dest)
    data["picked"] = {"name": d["name"], "slug": d["slug"], "round": rnd, "date": str(date.today()),
                      "mix": a.mix or "", "note": a.note or ""}
    save(a.project, data)
    return {"ok": True, "picked": data["picked"], "page": str(dest / "index.html"),
            "next": "tweakbar.py add --page " + str(dest / "index.html")}


def fix_relative(page, old_dir, new_dir):
    """A page moved up a folder: rewrite references that climb out of its folder (../../img.png) so they
    still point at the same files."""
    if not page.is_file():
        return
    txt = dslib.read_text(page)

    def fix(ref):
        r = ref.strip()
        if LOCAL.match(r) or not r.startswith("../"):
            return ref
        target = (Path(old_dir) / urllib.parse.unquote(re.split(r"[?#]", r, 1)[0])).resolve()
        rest = r[len(re.split(r"[?#]", r, 1)[0]):]
        return Path(os.path.relpath(target, Path(new_dir).resolve())).as_posix() + rest

    txt = re.sub(r'\b(src|href|poster)=(["\'])([^"\']+)\2', lambda m: f"{m.group(1)}={m.group(2)}{fix(m.group(3))}{m.group(2)}", txt)
    txt = re.sub(r"url\(([\"']?)([^)\"']+)\1\)", lambda m: f"url({m.group(1)}{fix(m.group(2))}{m.group(1)})", txt)
    dslib.write_atomic(page, txt)


def cmd_remove(a):
    data = load(a.project)
    rnd = a.round or current_round(data)
    r = next((x for x in data["rounds"] if x["n"] == rnd), None)
    d = r and next((x for x in r["directions"] if x["slug"] == dslib.slugify(a.name)), None)
    if not d:
        dslib.emit({"ok": False, "error": f"no direction '{a.name}' in round {rnd}"}, 1)
    r["directions"].remove(d)
    if not r["directions"] and r is data["rounds"][-1]:
        data["rounds"].pop()
    folder = proj(a.project) / d["dir"]
    if folder.exists():
        keep = proj(a.project) / "directions" / f"removed-{folder.name}"
        if keep.exists():
            shutil.rmtree(keep)
        shutil.move(str(folder), keep)
    save(a.project, data)
    return {"ok": True, "removed": d["name"], "round": rnd, "kept_in": str(proj(a.project) / "directions" / f"removed-{folder.name}")}


def status(data):
    return {"deliverable": data["deliverable"], "audience": data["audience"],
            "rounds": [{"n": r["n"], "directions": [d["name"] for d in r["directions"]]} for r in data["rounds"]],
            "rounds_left": data.get("cap_rounds", CAP_ROUNDS) - current_round(data), "picked": data["picked"]}


def cmd_status(a):
    return {"ok": True, **status(load(a.project))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("--project", required=True)
    p.add_argument("--deliverable", default="landing page")
    p.add_argument("--audience", choices=["50plus", "general"], default="50plus")
    p.add_argument("--copy")
    p = sub.add_parser("new"); p.add_argument("--project", required=True); p.add_argument("--name", required=True)
    p.add_argument("--idea", required=True); p.add_argument("--for", dest="for_", required=True)
    p.add_argument("--refs"); p.add_argument("--round", type=int); p.add_argument("--vault"); p.add_argument("--design")
    p = sub.add_parser("remove"); p.add_argument("--project", required=True); p.add_argument("--name", required=True)
    p.add_argument("--round", type=int)
    p = sub.add_parser("board"); p.add_argument("--project", required=True); p.add_argument("--round", type=int)
    p.add_argument("--inline", action="store_true"); p.add_argument("--out")
    p = sub.add_parser("pick"); p.add_argument("--project", required=True); p.add_argument("--name", required=True)
    p.add_argument("--round", type=int); p.add_argument("--mix"); p.add_argument("--note")
    p = sub.add_parser("status"); p.add_argument("--project", required=True)
    a = ap.parse_args()
    out = globals()["cmd_" + a.cmd](a)
    dslib.emit(out, 0 if out.get("ok") else 1)


if __name__ == "__main__":
    main()
