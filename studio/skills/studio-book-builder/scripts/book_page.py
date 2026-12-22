#!/usr/bin/env python3
"""AI Momentum Labs Book Builder pages: the shape of the book, and a chapter to read in comfort.

    book_page.py shape --book book/<slug> [--language en|es] [--out FILE.html]
        Every section as a book on a shelf: as tall as it is planned to be, lit as far as it is written, from the measured
        words in manuscript/. Then the promise, what each chapter is for, the stages and what is waiting on the author.
    book_page.py read --book book/<slug> [--section "Chapter 4"] [--edition v2] [--out FILE.html]
        One section, or the whole manuscript without --section, set for reading: larger or smaller type, day or night.

It reads the book's own files and changes none of them. Pages go in book/<slug>/pages/. Needs booklib.py, manuscript.py,
book_plan.py and show_page.py beside it. Standard library only.
"""
import argparse, sys
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import booklib as bl  # noqa: E402
import book_plan as bp  # noqa: E402
import manuscript as ms  # noqa: E402
import issues as iss  # noqa: E402

DONE = ("ready", "approved", "done", "passed", "waived", "go")
T = {"en": dict(tool="Book Builder", h_none="The book has a shape. Now it needs its first chapter.", h_plan="The book needs its outline before it needs a chapter.", h_part="{a} of {b} chapters are written. Next is {c}.", h_short="{a} of {b} chapters are written, {s} started. Next is {c}.", begun="{s} more started", h_thin="Every chapter is started. {c} is the thinnest.", h_all="Every chapter is written. Now it gets better.",
                h_go="Your book passed every check.", so="{a} words so far, of about {b} planned.", words="Words written", of="of about {b}", chapters="Chapters", open_="Problems still open", block="{n} have to be fixed first", key="Each book is one part of yours. Its height is how long you plan it to be. The light is how much is written, counted from your files.",
                parts="What each chapter is for", col=("Chapter", "The one idea", "Words"), stages="Where the book is", now="Now", promise="The promise", asks="Only you can answer these", none="Not written yet", short="Short so far", stage={"intake": "Your answers", "outline": "The outline", "draft": "The draft", "memo": "The big-picture memo", "sample": "Your sample chapter", "edit": "The line edit", "review": "Independent review", "facts": "Fact check", "readers": "Test readers", "copyedit": "Copyedit", "regression": "Final check of the fixes", "gate": "Ready or not"},
                waived="You went ahead with few real readers", untitled="Your book", bigger="Larger", smaller="Smaller", night="Night", day="Day", minutes="About {n} minutes", contents="Contents", no="There is no section called \"{s}\" in the manuscript. It has: {l}", empty="There is nothing to read yet. Write a chapter first.", by="By"),
     "es": dict(tool="Creador de libros", h_none="El libro ya tiene forma. Le falta su primer capítulo.", h_plan="El libro necesita su esquema antes que un capítulo.", h_part="{a} de {b} capítulos están escritos. Sigue {c}.", h_short="{a} de {b} capítulos escritos, {s} en marcha. Sigue {c}.", begun="{s} más en marcha", h_thin="Todos los capítulos están en marcha. {c} es el más corto.", h_all="Todos los capítulos están escritos. Ahora toca mejorarlo.",
                h_go="Tu libro pasó todas las revisiones.", so="{a} palabras hasta hoy, de unas {b} planeadas.", words="Palabras escritas", of="de unas {b}", chapters="Capítulos", open_="Problemas abiertos", block="{n} van primero", key="Cada libro es una parte del tuyo. La altura es lo largo que planeas que sea. La luz es cuánto está escrito, contado en tus archivos.",
                parts="Para qué sirve cada capítulo", col=("Capítulo", "La idea", "Palabras"), stages="En qué etapa está", now="Ahora", promise="La promesa", asks="Solo tú puedes responder esto", none="Sin escribir", short="Corto por ahora", stage={"intake": "Tus respuestas", "outline": "El esquema", "draft": "El borrador", "memo": "La nota general", "sample": "Tu capítulo de muestra", "edit": "La edición", "review": "Revisión independiente", "facts": "Revisión de datos", "readers": "Lectores de prueba", "copyedit": "Corrección", "regression": "Revisión de los arreglos", "gate": "Listo o no"},
                waived="Seguiste con pocos lectores reales", untitled="Tu libro", bigger="Más grande", smaller="Más chico", night="Noche", day="Día", minutes="Unos {n} minutos", contents="Contenido", no="No hay una sección llamada \"{s}\" en el manuscrito. Tiene: {l}", empty="Todavía no hay nada que leer. Escribe un capítulo primero.", by="De")}

SHELF = """
.bk{padding-top:26px}.bk ol{list-style:none;margin:0;padding:0;display:flex;align-items:flex-end;gap:clamp(3px,.7vw,9px);height:400px;border-bottom:7px solid color-mix(in srgb,var(--mute) 48%,transparent)}.bk li{position:relative;flex:1 1 0;height:var(--h);border-radius:5px 5px 0 0;overflow:hidden;border:1.5px dashed color-mix(in srgb,var(--mute) 75%,transparent);border-bottom:0}.bk li.on{border:0;background:color-mix(in srgb,var(--fill) 13%,transparent)}.bk li>i{position:absolute;inset:auto 0 0 0;height:var(--f);background:linear-gradient(180deg,var(--fill),var(--fill2));box-shadow:0 0 50px -6px color-mix(in srgb,var(--cyan) var(--gl),transparent)}.bk li.nx{border:2.5px solid var(--gold);border-bottom:0}.bk li.sm{flex-grow:.66}
.bk .t1{position:absolute;inset:14px 0 12px;writing-mode:vertical-rl;transform:rotate(180deg);display:flex;align-items:center;justify-content:flex-start;gap:12px;padding:0;overflow:hidden;font-family:var(--fh);font-weight:640;font-size:clamp(14px,1.45vw,18px);line-height:1.12;letter-spacing:-.012em;color:var(--ink)}.bk .t1 b{font-size:1.5em;font-weight:720;letter-spacing:-.04em;flex:none}.bk .t1 span{max-height:100%;overflow:hidden}.bk li.full .t1{color:var(--onfill)}.bk li.part .t1{text-shadow:0 0 7px var(--bg2),0 0 7px var(--bg2),0 0 3px var(--bg2)}.bk li.lo .t1{bottom:auto;top:12px;height:calc(100% - var(--f) - 20px)}
@media screen and (max-width:900px){.bk ol{display:grid;gap:5px;height:auto;border:0}.bk li,.bk li.nx{height:46px;width:max(44%,var(--h));border-radius:0 7px 7px 0;border-bottom:1.5px dashed color-mix(in srgb,var(--mute) 75%,transparent)}.bk li.nx{border:2.5px solid var(--gold)}.bk li.on{border:0}.bk li>i{inset:0 auto 0 0;height:auto;width:var(--f);background:linear-gradient(90deg,var(--fill2),var(--fill))}.bk .t1{writing-mode:horizontal-tb;transform:none;inset:0 12px;font-size:16px}.bk li.lo .t1{inset:0 12px 0 calc(var(--f) + 10px);height:auto}.bk .t1 span{white-space:nowrap;text-overflow:ellipsis}}
@media print{.bk{padding-top:5px}.bk ol{height:158px;gap:3px;border-bottom-width:3px}.bk .t1{font-size:6.8pt;inset:5px 0 4px;gap:4px}.bk li.lo .t1{top:4px;height:calc(100% - var(--f) - 7px)}.bk li>i{box-shadow:none}}
"""

READ = """
:root{--sz:1}body{font-family:var(--fb)}.rd1{max-width:min(92vw,calc(37em * var(--sz)));margin:0 auto;padding:0 18px 90px;font:400 calc(20px * var(--sz))/1.62 "Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",Georgia,serif;color:var(--ink);overflow-wrap:break-word;hyphens:auto}.rd1 p{margin:0;text-indent:1.4em}.rd1 h1+p,.rd1 h2+p,.rd1 h3+p,.rd1 .num+p{text-indent:0}.rd1 h1{font:700 clamp(38px,calc(2.6em),70px)/1.06 var(--serif);letter-spacing:-.02em;margin:0 0 1.1em;text-wrap:balance}.rd1 h2{font:700 1.18em/1.3 var(--serif);letter-spacing:-.008em;margin:2em 0 .55em}.rd1 .num{font:600 16px/1.3 var(--fs);color:var(--mute);margin:clamp(60px,14vh,150px) 0 12px;text-indent:0}
.rd1 h1+p.cap:first-letter{font-size:3.35em;line-height:.8;float:left;padding:.08em .09em 0 0;font-weight:700}.barr{position:sticky;top:0;z-index:4;display:flex;gap:8px 14px;align-items:center;flex-wrap:wrap;padding:10px max(16px,4vw);background:color-mix(in srgb,var(--bg) 95%,transparent);color:var(--mute);font:500 15px/1.3 var(--fs)}.barr>span{margin-right:auto}.barr .btn{font-family:var(--fs);border-color:var(--line)}.barr .btn[aria-pressed=true]{background:var(--ink);color:var(--bg)}.toc{list-style:none;margin:0 auto;max-width:min(92vw,37em);padding:8vh 18px 0;font:500 18px/1.4 var(--fs)}.toc a{display:block;padding:11px 0;border-bottom:1px solid var(--line);color:var(--ink);text-decoration:none}.toc a:hover{color:var(--cyan)}
html.dk{background:#12110f;--bg:#12110f;--ink:#d9d3c7;--mute:#9d968a;--line:#34312b;--glass:#1d1b18;--cyan:#d8b98a}html.dk body{background:#12110f}
@media screen and (max-width:700px){.rd1{font-size:calc(19px * var(--sz))}}
@media print{.barr,.toc{display:none}.rd1{font-size:11.5pt;max-width:4.9in;padding:0;line-height:1.5}.rd1 h1{font-size:25pt}.rd1 .num{font-size:9pt;margin-top:.7in}.rd1 section+section{break-before:page}.rd1 h2{break-after:avoid}.rd1 p{orphans:2;widows:2}}
"""
READ_JS = """{const R=document.documentElement,q=s=>document.querySelector(s),K='reading',Z=[.85,1,1.15,1.32,1.55];let S={z:1,d:0};try{S=Object.assign(S,JSON.parse(localStorage.getItem(K)))}catch(e){}
const go=()=>{R.style.setProperty('--sz',Z[S.z]);R.classList.toggle('dk',!!S.d);q('#dn').setAttribute('aria-pressed',!!S.d);q('#up').disabled=S.z>3;q('#dw').disabled=!S.z;try{localStorage.setItem(K,JSON.stringify(S))}catch(e){}};
q('#up').onclick=()=>{S.z=Math.min(4,S.z+1);go()};q('#dw').onclick=()=>{S.z=Math.max(0,S.z-1);go()};q('#dn').onclick=()=>{S.d=1-S.d;go()};document.querySelectorAll('.barr .btn').forEach(b=>b.hidden=false);if(!(S.z in Z))S.z=1;go()}"""


def stop(msg):
    print("STOP  " + msg)
    raise SystemExit(1)


def kit():
    try:
        import show_page
        return show_page
    except ImportError:
        stop("show_page.py has to be in the same folder as this script. Save it there from this session's files, then run this again.")


def split(title):
    """("Chapter 4", "The First Client") from "Chapter 4: The First Client"."""
    a, _, b = title.partition(":")
    return (a.strip(), b.strip()) if bl.CHAPTER_RE.match(bl.section_key(title)) else ("", title.strip())


def shelf(rows, nxt, sp):
    """The picture: one book for each planned part, its height the plan and its light the count."""
    most = max([r["target"] or 0 for r in rows] + [r["words"] for r in rows] + [1])
    o = []
    for r in rows:
        plan = max(r["target"] or r["words"], 1)
        full = min(1, r["words"] / plan)
        num, name = split(r["section"])
        n = num.split()[-1] if num else ""
        size = max(plan, r["words"]) / most
        cls = ("on " if r["words"] else "") + ("full" if full > .93 else "part" if full > .45 else "lo" if full else "") + (" nx" if r["section"] == nxt else "") + ("" if num else " sm")
        o.append(f'<li class="{cls}" style="--h:{34 + 66 * size:.1f}%;--f:{100 * full:.1f}%"><i></i><div class="t1">' + (f"<b>{sp.E(n)}</b>" if n else "") + f'<span>{sp.E(name or num)}</span></div><span class="vh">{r["words"]:,} / {plan:,}</span></li>')
    return f'<div class="bk"><ol>{"".join(o)}</ol></div>'


def shape(book, lang, today):
    sp, t = kit(), T[lang]
    data = bl.load_book(book)
    plan = bl.read_json(Path(book) / "plan.json", {}) or {}
    st, prog = ms.status(data, book), bp.status(data, book)
    rows = [dict(r) for r in st["sections"] if r["section"] != "Title Page"]
    chs = [r for r in rows if bl.CHAPTER_RE.match(bl.section_key(r["section"]))]
    wrote = [r for r in chs if r["state"] in ("written", "thin")]
    short = sum(r["state"] == "thin" for r in chs)          # started, and well under its planned length: never counted as written
    nxt = next((r for r in chs if r["state"] in ("missing", "empty")), None)
    thin = min((r for r in chs if r["state"] == "thin"), key=lambda r: r["words"] / (r["target"] or 1), default=None)
    name = lambda r: split(r["section"])[1] and f'{split(r["section"])[0].replace("Chapter", "capítulo" if lang == "es" else "chapter")}, {split(r["section"])[1]}' or split(r["section"])[0].replace("Chapter", "Capítulo" if lang == "es" else "Chapter")
    if prog["stages"].get("gate") == "go" and st["complete"]:
        head, tone = t["h_go"], "good"
    elif not plan.get("chapters") and not wrote:
        head, tone = t["h_plan"], "warn"
    elif not wrote:
        head, tone = t["h_none"], "calm"
    elif nxt:
        head, tone = t["h_short" if short else "h_part"].format(a=len(wrote) - short, b=len(chs), s=short, c=name(nxt)), "calm"
    elif thin:
        head, tone = t["h_thin"].format(c=name(thin)[0].upper() + name(thin)[1:]), "warn"
    else:
        head, tone = t["h_all"], "good"
    goal = sum(r["target"] or 0 for r in rows)
    figs = [{"label": t["words"], "value": f'{st["total_words"]:,}', "note": t["of"].format(b=f"{goal:,}")}, dict({"label": t["chapters"], "value": f"{len(wrote) - short} / {len(chs)}"}, **({"note": t["begun"].format(s=short)} if short else {}))]
    asks = []
    if (Path(book) / "edit/issues.json").is_file():
        q = iss.summary(iss.load(book))
        n = sum(q["open"].values())
        figs.append(dict({"label": t["open_"], "value": n, "tone": "warn" if n else "good"}, **({"note": t["block"].format(n=len(q["blocking"]))} if q["blocking"] else {})))
        asks = [x.split(": ", 1)[1] for x in q["author_questions"]]
    draw = lambda b, lg, td, i: (shelf(rows, nxt["section"] if nxt else None, sp), "", "")
    sp.BLOCKS["shelf"], sp.DRAW["shelf"], sp.CSS_OF["shelf"] = {}, draw, SHELF
    sp.PICTURES += ("shelf",)
    secs, cut = [], lambda s, n: s if len(s) <= n else s[:n - 1].rsplit(" ", 1)[0] + "..."
    if asks:
        secs.append({"block": "moves", "title": t["asks"], "moves": [{"do": cut(x, 198)} for x in asks[:12]]})
    if plan.get("chapters"):
        cells = []
        for r, c in zip(chs, plan["chapters"]):
            state = {"missing": t["none"], "empty": t["none"], "thin": f'{r["words"]:,}. {t["short"]}'}.get(r["state"], f'{r["words"]:,}')
            cells.append([cut(". ".join(x for x in (split(r["section"])[0].split()[-1], c.get("title", "")) if x), 890), cut(c.get("idea") or c.get("brief") or "", 890) or None, state])
        secs.append({"block": "table", "title": t["parts"], "columns": list(t["col"]), "rows": cells})
    steps = []
    for n in bl.STAGES:
        s = prog["stages"][n]
        ok, now = s in DONE, n == prog["next"]
        steps.append(dict({"name": t["stage"].get(n, n), "when": str(len(steps) + 1)}, **({"done": True} if ok else {}), **({"now": True} if now else {}), **({"note": t["waived"]} if s == "waived" else {})))
    secs.append({"block": "path", "title": t["stages"], "steps": steps})
    return {"tool": t["tool"], "business": cut(plan.get("title") or data.get("working_title") or t["untitled"], 90), "language": lang, "date": today.isoformat(), "headline": head[:200],
            "lede": cut(plan.get("promise") or t["so"].format(a=f'{st["total_words"]:,}', b=f"{goal:,}"), 598), "tone": tone, "figures": figs, "picture": {"block": "shelf", "key": t["key"]}, "sections": secs, **({"foot": f'{t["by"]} {cut(data["author"], 200)}.'} if data.get("author") else {})}


def reading(book, want, edition, lang):
    """A section, or all of them, set like a printed page. (the page, its file name)"""
    sp, t = kit(), T[lang]
    data = bl.load_book(book)
    plan = bl.read_json(Path(book) / "plan.json", {}) or {}
    if edition:
        p = Path(book) / "editions" / Path(edition).name / "manuscript.md"
        if not p.is_file():
            stop(f"there is no edition called {edition}.")
        secs = [{"title": a, "paras": b} for a, b in bl.parse_sections(bl.read_text(p))]
    else:
        secs = bl.read_manuscript(book)
    secs = [s for s in secs if bl.section_words(s) and bl.section_key(s["title"]) != "Title Page"]
    if not secs:
        stop(t["empty"])
    if want:
        got = [s for s in secs if bl.section_key(s["title"]).lower() == bl.section_key(want).lower()]
        if not got:
            stop(t["no"].format(s=want, l=", ".join(bl.section_key(s["title"]) for s in secs)))
        secs = got
    o = []
    for n, s in enumerate(secs):
        num, name = split(s["title"])
        num = num.replace("Chapter", "Capítulo") if lang == "es" else num
        o.append(f'<section id="s{n}"><p class="num">{sp.E(num) or "&nbsp;"}</p><h1>{sp.E(name or num)}</h1>' + "".join(f"<h2>{sp.E(p[3:].strip())}</h2>" if bl.is_subhead(p) else f'<p{" class=cap" if k == 0 and len(p) > 170 and p[0].isalpha() else ""}>{sp.E(p)}</p>' for k, p in enumerate(s["paras"])) + "</section>")
    title = plan.get("title") or data.get("working_title") or t["untitled"]
    mins = max(1, round(sum(bl.section_words(s) for s in secs) / 230))
    toc = f'<nav aria-label="{t["contents"]}"><ol class="toc">' + "".join(f'<li><a href="#s{n}">{sp.E(s["title"])}</a></li>' for n, s in enumerate(secs)) + "</ol></nav>" if len(secs) > 1 else ""
    bar = f'<div class="barr"><span>{sp.E(title)}. {t["minutes"].format(n=mins)}</span>' + "".join(f'<button type="button" class="btn" id="{i}" hidden{x}>{t[k]}</button>' for i, k, x in (("dw", "smaller", ""), ("up", "bigger", ""), ("dn", "night", ' aria-pressed="false"'))) + "</div>"
    th = sp.brand("plain", name=title)
    paper = {"--bg": "#fbf7ee", "--bg2": "#fbf7ee", "--ink": "#25211b", "--mute": "#6b6357", "--line": "#ddd4c2", "--glass": "#f3ecdd", "--cyan": "#7a4b16"}
    th = dict(th, screen=dict(th["screen"], **paper))
    css = ':root{--serif:"Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",Georgia,serif;--fs:' + sp.SYSTEM + "}" + READ
    one = secs[0]["title"] if want else title
    slug = bl.slugify(bl.section_key(secs[0]["title"])) if want else "whole-book"
    return sp.page(f"{one}: {title}" if want else title, f'{bar}{toc}<main class="rd1">{"".join(o)}</main>', lang, READ_JS, css, th), slug


def main(argv=None):
    for x in (sys.stdout, sys.stderr):
        if hasattr(x, "reconfigure"):
            x.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("shape", "read"):
        q = sub.add_parser(n)
        q.add_argument("--book")
        q.add_argument("--language", choices=("en", "es"), default="en")
        q.add_argument("--out")
        q.add_argument("--today")
        if n == "read":
            q.add_argument("--section")
            q.add_argument("--edition")
    a = ap.parse_args(argv)
    book = Path(bl.find_book(a.book))
    if bl.vault_blocked(book, work=True) or bl.vault_blocked(book / "manuscript", work=True):
        stop(f"{book} is off limits: VAULT.md says never to read it, or it is a shortcut. Nothing was read.")
    if a.cmd == "shape":
        sp = kit()
        d = shape(book, a.language, sp.to_day(a.today) or date.today())
        fix, _ = sp.check(d)
        if fix:
            stop("the book's files hold something this page cannot show: " + "; ".join(fix))
        h, name = sp.build(d), "shape.html"
    else:
        h, slug = reading(book, a.section, a.edition, a.language)
        name = f"read-{slug}.html"
    out = Path(a.out) if a.out else book / "pages" / name
    if bl.vault_blocked(out, writing=True, work=True):
        stop(f"{out} is in a place VAULT.md keeps closed. Nothing was written.")
    bl.write_atomic(out, h)
    print(f"Page made: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
