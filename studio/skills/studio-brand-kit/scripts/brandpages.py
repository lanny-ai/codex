#!/usr/bin/env python3
"""The Brand Kit's pictures and pages: the logo files (a wordmark and a small mark, set in real vector outlines),
the directions board (several candidate brands shown in use, side by side) and the brand sheet (the finished kit
as one page a builder can send to a designer, a printer or a new hire).
Standard library only. Imported by brandkit.py; not run directly.
"""
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import brandlib as bl  # noqa: E402

esc = bl.esc


# ---------------------------------------------------------------- fonts
def font_files(font):
    """[(path, weight or None)] from a kit font's "files" list (plain paths or {"src", "weight"})."""
    out = []
    for f in font.get("files") or []:
        if isinstance(f, str):
            out.append((f, None))
        elif isinstance(f, dict) and f.get("src"):
            out.append((f["src"], f.get("weight")))
    return out


def pick_file(font, base, weight=None):
    """The font file closest to `weight`, as an absolute path, or None."""
    files = font_files(font)
    if not files:
        return None
    want = weight or font.get("weight") or 400
    src, _ = min(files, key=lambda fw: abs((fw[1] or want) - want))
    p = (Path(base) / src).resolve()
    return p if p.is_file() else None


def fonts_css(kits, base, out_dir, embed=False):
    """(css, link tag) that loads every font the kits name: local files where the kit has them, Google Fonts otherwise."""
    css, remote, seen = [], [], set()
    for k in kits:
        for role in ("head", "body"):
            f = (k.get("fonts") or {}).get(role) or {}
            fam = f.get("family")
            if not fam or fam.lower() in bl.SYSTEM_FONTS:
                continue
            files = [(Path(base) / s, w) for s, w in font_files(f) if (Path(base) / s).is_file()]
            if files:
                for p, w in files:
                    key = (fam, str(p))
                    if key in seen:
                        continue
                    seen.add(key)
                    url = bl.data_uri(p) if embed else bl.rel(p, out_dir)
                    css.append(f'@font-face{{font-family:"{fam}";src:url("{url}");font-weight:{w or "100 900"};font-display:swap}}')
            elif fam not in remote:
                remote.append(fam)
    link = ""
    if remote:
        q = "&".join("family=" + fam.replace(" ", "+") + ":wght@400;500;600;700;800" for fam in remote)
        link = f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{q}&display=swap">'
    return "".join(css), link


def stack(font, generic="sans-serif"):
    fb = (font.get("fallback") or generic).replace('"', "'")
    return f"'{font.get('family', '')}', {fb}"


# ---------------------------------------------------------------- grounds
def grounds(kit):
    """The kit's own ground and its reverse (text color as the background), each as a full set of working colors."""
    c = kit["colors"]
    rbg = c["ink"] if bl.contrast(c["ink"], c["bg"]) >= 7 else ("#111111" if not bl.is_dark(c["bg"]) else "#ffffff")
    rink = c["bg"] if bl.contrast(c["bg"], rbg) >= 7 else ("#ffffff" if bl.is_dark(rbg) else "#111111")
    racc = c["accent"] if bl.contrast(c["accent"], rbg) >= bl.AA_LARGE else bl.shade_to_contrast(c["accent"], rbg, bl.AA_LARGE)
    over = kit.get("reverse") or {}                   # the kit may name its own accent for the reverse ground
    if bl.norm_hex(over.get("accent")) and bl.contrast(over["accent"], rbg) >= bl.AA_LARGE:
        racc = bl.norm_hex(over["accent"])
    rev = {"bg": rbg, "surface": bl.mix(rbg, rink, 0.08), "ink": rink,
           "muted": bl.shade_to_contrast(bl.mix(rink, rbg, 0.35), rbg, bl.AA_TEXT), "accent": racc,
           "accent_ink": bl.best_on(racc, rbg, rink), "line": bl.mix(rbg, rink, 0.2)}
    return dict(c), rev


def css_vars(col, kit):
    f = kit["fonts"]
    shape = kit.get("shape") or {}
    v = {"--bg": col["bg"], "--surface": col["surface"], "--ink": col["ink"], "--muted": col["muted"], "--accent": col["accent"],
         "--accent-ink": col["accent_ink"], "--line": col["line"], "--fh": stack(f["head"], "serif"), "--fb": stack(f["body"]),
         "--wh": str(f["head"].get("weight", 700)), "--r": f"{shape.get('radius_px', 4)}px"}
    return ";".join(f"{k}:{val}" for k, val in v.items())


# ---------------------------------------------------------------- the logo
def cased(text, case):
    return text.upper() if case == "upper" else text.lower() if case == "lower" else text


def _text_run(font_obj, fam, text, size, tracking, kern, weight, embed_file=None):
    """One line of type as (svg fragment drawn from x=0, baseline y=0; width; top; bottom). Real outlines when the
    font file is a TrueType we can read; otherwise live text, which needs the font wherever the file is opened."""
    if font_obj and all(font_obj.has(ch) or ch == " " for ch in text):
        d, w, box = font_obj.path(text, size, 0, 0, tracking, kern)
        return f'<path d="{d}"/>', box[2], box[1], max(box[3], 0), True
    w = sum(0.6 if ch.isupper() else 0.3 if ch in " il.,'" else 0.52 for ch in text) * size + tracking * size * max(0, len(text) - 1)
    face = f'<style>@font-face{{font-family:"{fam}";src:url("{bl.data_uri(embed_file)}")}}</style>' if embed_file else ""
    frag = (f'{face}<text x="0" y="0" font-family="{esc(fam)}" font-weight="{weight}" font-size="{size}" '
            f'letter-spacing="{tracking * size:.2f}">{esc(text)}</text>')
    return frag, w, -size * 0.74, size * 0.22, False


def logo_parts(kit, base):
    """What a wordmark kit needs to draw its logo: the type run(s), the mark, and whether everything is real outlines."""
    lg = kit["logo"]
    role = lg.get("font", "head")
    font = kit["fonts"][role]
    weight = lg.get("weight") or font.get("weight") or 700
    file = pick_file(font, base, weight)
    fobj = bl.open_font(file) if file else None
    text = cased(lg["text"], lg.get("case", "as-typed"))
    run = _text_run(fobj, font["family"], text, 100, float(lg.get("tracking_em", 0)), lg.get("kern"), weight, file if not fobj else None)
    desc = None
    if lg.get("descriptor"):
        # The second line is set in the text typeface when that can be drawn as outlines, otherwise in the logo's own
        # typeface, so a logo is never half vector shapes and half live text.
        bfont = kit["fonts"]["body"]
        bfile = pick_file(bfont, base, 600)
        bobj = bl.open_font(bfile) if bfile else None
        dtext = cased(lg["descriptor"], lg.get("descriptor_case", "as-typed"))
        if not bobj and fobj and all(fobj.has(ch) or ch == " " for ch in dtext):
            bfont, bfile, bobj = font, file, fobj
        desc = _text_run(bobj, bfont["family"], dtext, 34, float(lg.get("descriptor_tracking_em", 0.04)), None, 600, bfile if not bobj else None)
    mark = lg.get("mark") or {}
    letters = cased(mark.get("letters") or text[:1], mark.get("case", "upper" if lg.get("case") != "lower" else "lower"))
    mrun = _text_run(fobj, font["family"], letters, 100, float(mark.get("tracking_em", 0)), None, weight, file if not fobj else None)
    cap = (fobj.cap / fobj.upm * 100) if fobj else 70
    return {"run": run, "desc": desc, "mrun": mrun, "letters": letters, "cap": cap, "outlined": run[4] and mrun[4] and (not desc or desc[4]),
            "shape": mark.get("shape", "square"), "layout": lg.get("layout", "text"), "radius": (kit.get("shape") or {}).get("radius_px", 4)}


def typed_mark_parts(kit, base):
    """A small typed mark for a builder who has a logo but no square version: their letters, their typeface, their colors."""
    lg = kit["logo"]
    mark = lg.get("mark") or {}
    font = kit["fonts"][mark.get("font", "head")]
    weight = mark.get("weight") or font.get("weight") or 700
    file = pick_file(font, base, weight)
    fobj = bl.open_font(file) if file else None
    letters = cased(mark.get("letters") or kit["name"][:1], mark.get("case", "upper"))
    mrun = _text_run(fobj, font["family"], letters, 100, float(mark.get("tracking_em", 0)), None, weight, file if not fobj else None)
    return {"mrun": mrun, "letters": letters, "shape": mark.get("shape", "square"), "radius": (kit.get("shape") or {}).get("radius_px", 4), "outlined": mrun[4]}


def trim_of(path):
    """How much empty margin a PNG logo carries, as CSS inset percentages (top right bottom left), or None when it is tight."""
    p = Path(path)
    if p.suffix.lower() != ".png" or not p.is_file():
        return None
    box = bl.png_content_box(p.read_bytes())
    if not box:
        return None
    l, t, r, b = box
    if max(l, t, 1 - r, 1 - b) < 0.04:
        return None
    return [round(x * 100, 2) for x in (t, 1 - r, 1 - b, l)]


def mark_svg(parts, col, size=100, standalone=True):
    """The small mark: one to three letters, bare or on a square or circle of the accent color."""
    frag, w, top, bottom, _ = parts["mrun"]
    shape = parts["shape"]
    h_letters = bottom - top
    target = {1: 0.52, 2: 0.42}.get(len(parts["letters"]), 0.34) * size
    s = min(target / max(h_letters, 1), (size * 0.72) / max(w, 1)) if shape != "none" else size / max(h_letters, w, 1)
    lw, lh = w * s, h_letters * s
    tx, ty = (size - lw) / 2, (size - lh) / 2 - top * s
    if shape == "none":
        body = f'<g fill="{col["accent"]}" transform="translate({tx:.2f} {ty:.2f}) scale({s:.4f})">{frag}</g>'
    else:
        rx = size / 2 if shape == "circle" else min(size * 0.22, parts["radius"] * size / 48)
        body = (f'<rect width="{size}" height="{size}" rx="{rx:.2f}" fill="{col["accent"]}"/>'
                f'<g fill="{col["accent_ink"]}" transform="translate({tx:.2f} {ty:.2f}) scale({s:.4f})">{frag}</g>')
    if not standalone:
        return body
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" role="img" aria-label="{esc(parts["letters"])}">{body}</svg>'


def wordmark_svg(parts, col, label):
    """The wordmark, cropped tight to its letters. Clear space is a rule on the brand sheet, not blank space in the file."""
    frag, w, top, bottom, _ = parts["run"]
    x = 0.0
    out = []
    cap = parts["cap"]
    if parts["layout"] == "mark-text":
        m = cap * 1.55
        out.append(f'<g transform="translate(0 {-(cap + m) / 2:.2f})">{mark_svg(parts, col, m, standalone=False)}</g>')
        x = m + cap * 0.42
        top, bottom = min(top, -(cap + m) / 2), max(bottom, (m - cap) / 2)
    out.append(f'<g fill="{col["ink"]}" transform="translate({x:.2f} 0)">{frag}</g>')
    width = x + w
    if parts["desc"]:
        dfrag, dw, dtop, dbottom, _ = parts["desc"]
        dy = bottom + 16 - dtop if parts["layout"] != "mark-text" else max(bottom, 0) + 14 - dtop
        out.append(f'<g fill="{col["muted"]}" transform="translate({x:.2f} {dy:.2f})">{dfrag}</g>')
        bottom, width = dy + dbottom, max(width, x + dw)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {top:.2f} {width:.2f} {bottom - top:.2f}" role="img" '
            f'aria-label="{esc(label)}">{"".join(out)}</svg>')


def logo_set(kit, base):
    """{"on_own": svg, "on_reverse": svg, "mark_own": svg, "mark_reverse": svg, "outlined": bool} for a wordmark kit,
    or image tags for a kit built on the builder's own logo files."""
    lg = kit.get("logo") or {}
    own, rev = grounds(kit)
    if lg.get("kind") == "wordmark":
        parts = logo_parts(kit, base)
        return {"kind": "wordmark", "on_own": wordmark_svg(parts, own, kit["name"]), "on_reverse": wordmark_svg(parts, rev, kit["name"]),
                "mark_own": mark_svg(parts, own), "mark_reverse": mark_svg(parts, rev), "outlined": parts["outlined"]}
    if lg.get("kind") == "files":
        # Only what the builder really has. A logo is never shown on a ground it was not made for: where a version
        # is missing, the business name is set in type instead, so the gap is plain to see.
        pick = (lambda light, dark: dark if bl.is_dark(own["bg"]) else light)
        on_light, on_dark, mark_l, mark_d = (lg.get(x) for x in ("on_light", "on_dark", "mark_on_light", "mark_on_dark"))
        out = {"kind": "files", "on_own": pick(on_light, on_dark), "on_reverse": pick(on_dark, on_light),
               "mark_own": pick(mark_l, mark_d), "mark_reverse": pick(mark_d, mark_l), "outlined": True, "typed_mark": False, "trim": {}}
        if lg.get("mark") and not (mark_l or mark_d):            # a typed mark the builder agreed to, beside their own logo
            parts = typed_mark_parts(kit, base)
            out.update(mark_own=mark_svg(parts, own), mark_reverse=mark_svg(parts, rev), typed_mark=True, outlined=parts["outlined"])
        for key in ("on_own", "on_reverse", "mark_own", "mark_reverse"):
            v = out.get(key)
            if v and not v.startswith("<svg"):
                t = trim_of(Path(base) / v)
                if t:
                    out["trim"][key] = t
        return out
    return {"kind": "none"}


def logo_inner(ls, key, base, out_dir, kit, embed=False):
    """The logo itself: inline vector for a logo made here, an image for the builder's own file, "" when there is none.
    A PNG with wide empty margins is shown cropped to its picture; the file itself is never changed."""
    v = ls.get(key)
    if not v:
        return ""
    if v.startswith("<svg"):
        return v
    p = Path(base) / v
    src = bl.data_uri(p) if embed and p.is_file() else bl.rel(p, out_dir)
    t = (ls.get("trim") or {}).get(key)
    crop = f' style="object-view-box:inset({t[0]}% {t[1]}% {t[2]}% {t[3]}%)"' if t else ""
    return f'<img src="{esc(src)}" alt="{esc(kit["name"])} logo"{crop}>'


def logo_html(ls, key, base, out_dir, kit, cls="logo", embed=False):
    inner = logo_inner(ls, key, base, out_dir, kit, embed)
    if inner:
        return f'<span class="{cls}">{inner}</span>'
    return f'<span class="{cls} typed">{esc(kit["name"])}</span>'


# ---------------------------------------------------------------- the kit in use
APP_CSS = """
.k{background:var(--bg);color:var(--ink);font-family:var(--fb)}
.k *{box-sizing:border-box}
.app{container-type:inline-size;overflow:hidden;position:relative;font-family:var(--fb)}
.app > div{background:var(--bg);color:var(--ink)}
.app .logo{display:block;line-height:0}.app .logo svg,.app .logo img{height:100%;width:auto;display:block}
.app .logo.typed{font-family:var(--fh);font-weight:var(--wh);line-height:1}
.post{aspect-ratio:4/5;padding:9cqw;display:flex;flex-direction:column}
.post .logo{height:9cqw;font-size:5cqw}
.post h4{font:var(--wh) 10.4cqw/1.06 var(--fh);letter-spacing:-.015em;margin:auto 0 0;text-wrap:balance}
.post h4 b{font-weight:inherit;color:var(--accent)}
.post .by{margin-top:7cqw;padding-top:4cqw;border-top:1px solid var(--line);display:flex;justify-content:space-between;align-items:center;font-size:3.5cqw;color:var(--muted);gap:4cqw}
.post .by .logo{height:8cqw;flex:none}
.site{aspect-ratio:16/10;display:grid;grid-template-columns:1.15fr .85fr}
.site .l{padding:5cqw 5cqw 5cqw 5.5cqw;display:flex;flex-direction:column;min-width:0}
.site .nav{display:flex;justify-content:space-between;align-items:center}
.site .nav{gap:3cqw}.site .nav .logo{height:4.6cqw;font-size:2.8cqw;flex:0 1 auto;min-width:0}.site .nav .logo svg,.site .nav .logo img{max-width:100%}
.site .nav i{flex:none;display:flex;gap:2.4cqw}.site .nav i span{width:5cqw;height:.7cqw;background:var(--line);border-radius:9px}
.site h4{font:var(--wh) 5.6cqw/1.08 var(--fh);letter-spacing:-.015em;margin:auto 0 0;text-wrap:balance}
.site p{font-size:2.15cqw;line-height:1.5;color:var(--muted);margin:2.2cqw 0 0;max-width:38ch}
.site .btn{display:inline-block;align-self:flex-start;margin-top:3cqw;background:var(--accent);color:var(--accent-ink);font-weight:700;font-size:2.1cqw;padding:1.5cqw 2.6cqw;border-radius:var(--r)}
.site .r{background:var(--accent);position:relative;overflow:hidden}
.site .r .logo{position:absolute;width:150%;left:-18%;top:-12%;height:auto;opacity:.16}
.site .r .logo svg,.site .r .logo img{width:100%;height:auto}
.site .r img.ph{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.sig{padding:7cqw;display:flex;gap:6cqw;align-items:center;border:1px solid var(--line)}
.sig .logo{height:17cqw;flex:none}
.sig.stack{flex-direction:column;align-items:flex-start;gap:4cqw}.sig.stack .logo{height:8cqw;font-size:6cqw}
.sig b{display:block;font:var(--wh) 5.4cqw/1.2 var(--fh)}.sig span{display:block;font-size:4cqw;color:var(--muted);margin-top:1cqw}
.sizes{display:flex;flex-wrap:wrap;align-items:flex-end;gap:14px;padding:16px;border:1px solid var(--line)}
.sizes .logo{display:block;line-height:0;border-radius:50%;overflow:hidden;flex:none}
.sizes .logo svg,.sizes .logo img{width:100%;height:100%;display:block;object-fit:cover}
.sizes small{font-size:12px;color:var(--muted);margin-left:auto;align-self:center;width:16ch;text-align:right;line-height:1.35}
"""


def emph(text):
    """Builder copy with *marked* words carried by the accent color. Everything else is escaped as it stands."""
    return re.sub(r"\*([^*]+)\*", r"<b>\1</b>", esc(text))


def app_post(kit, ls, col, key, mkey, base, out, sample, embed=False):
    by = " · ".join(x for x in (sample.get("person"), sample.get("role")) if x) or kit["name"]
    return (f'<div class="app" style="{css_vars(col, kit)}"><div class="post">{logo_html(ls, key, base, out, kit, embed=embed)}'
            f'<h4>{emph(sample["headline"])}</h4><div class="by"><span>{esc(by)}</span>{logo_html(ls, mkey, base, out, kit, embed=embed) if ls.get(mkey) else ""}</div></div></div>')


def app_site(kit, ls, col, key, mkey, base, out, sample, embed=False):
    photo = sample.get("photo")
    right = (f'<img class="ph" src="{esc(bl.data_uri(Path(base) / photo) if embed else bl.rel(Path(base) / photo, out))}" alt="">'
             if photo and (Path(base) / photo).is_file() else (logo_html(ls, mkey, base, out, kit, embed=embed) if ls["kind"] == "wordmark" else ""))
    btn = f'<span class="btn">{esc(sample["cta"])}</span>' if sample.get("cta") else ""
    return (f'<div class="app" style="{css_vars(col, kit)}"><div class="site"><div class="l"><div class="nav">{logo_html(ls, key, base, out, kit, embed=embed)}'
            f'<i><span></span><span></span><span></span></i></div><h4>{emph(sample["headline"]).replace("<b>", "").replace("</b>", "")}</h4>'
            f'<p>{esc(sample["body"])}</p>{btn}</div><div class="r">{right}</div></div></div>')


def app_sig(kit, ls, col, mkey, key, base, out, sample, embed=False):
    if not sample.get("person"):
        return ""
    wide = not ls.get(mkey)
    logo = logo_html(ls, key if wide else mkey, base, out, kit, embed=embed)
    return (f'<div class="app" style="{css_vars(col, kit)}"><div class="sig{" stack" if wide else ""}">{logo}'
            f'<div><b>{esc(sample["person"])}</b><span>{esc(" · ".join(x for x in (sample.get("role"), kit.get("business") or kit["name"]) if x))}</span></div></div></div>')


def app_sizes(kit, ls, col, mkey, base, out, embed=False):
    if not ls.get(mkey):
        return ""
    dots = "".join(f'<span class="logo" style="width:{s}px;height:{s}px">{logo_inner(ls, mkey, base, out, kit, embed)}</span>' for s in (96, 48, 24))
    return f'<div class="sizes" style="{css_vars(col, kit)};background:var(--bg)">{dots}<small>The mark at profile-photo, comment and browser-tab size</small></div>'


def swatches(kit, press=False):
    """The palette as blocks of color. press: the code is a button that copies it, for the person who has to use it."""
    c = kit["colors"]
    named = [(p.get("name") or bl.family(p["hex"]).title(), bl.norm_hex(p["hex"]), p.get("role") or "") for p in kit.get("palette") or [] if bl.norm_hex(p.get("hex"))]
    if not named:
        named = [(bl.LABELS[k], c[k], "") for k in ("accent", "ink", "bg")]
    out = []
    for name, hx, role in named:
        r, g, b = bl.rgb(hx)
        code = f'<button type="button" class="hx" aria-label="Copy {hx.upper()}">{hx.upper()}</button>' if press else f"<span>{hx.upper()}</span>"
        on = bl.best_on(hx, c["ink"], c["bg"])
        out.append(f'<div class="sw" style="background:{hx};color:{on}"><b>{esc(name)}</b>{code}<span>RGB {r} {g} {b}</span>'
                   f'{f"<em>{esc(role)}</em>" if role else ""}</div>')
    return "".join(out)


# ---------------------------------------------------------------- the directions board
# White, gray and black only around the candidates, so the only color on the page is theirs. No decoration of its own.
BOARD_CSS = """
*{box-sizing:border-box;min-width:0}html{-webkit-text-size-adjust:100%;background:#fff;scroll-padding-top:64px}
body{margin:0;background:#fff;color:#111315;font:17px/1.5 "Inter",-apple-system,"Segoe UI",system-ui,Roboto,Arial,sans-serif;-webkit-font-smoothing:antialiased;overflow-wrap:break-word}
:focus-visible{outline:3px solid #111315;outline-offset:3px}
header.top{padding:clamp(40px,7vw,96px) clamp(18px,4vw,64px) clamp(28px,4vw,52px)}
header.top h1{font-size:clamp(38px,6.6vw,92px);line-height:1;margin:0 0 20px;letter-spacing:-.045em;font-weight:700;max-width:13em;text-wrap:balance}
header.top p{margin:0;max-width:62ch;color:#41464c;font-size:clamp(17px,1.7vw,20px)}
nav.jump{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid #dfe1e4;padding:0 clamp(18px,4vw,64px);display:flex;gap:6px 30px;overflow-x:auto}
nav.jump a{color:#111315;text-decoration:none;padding:16px 0;font-weight:600;font-size:17px;white-space:nowrap}nav.jump a:hover{text-decoration:underline;text-underline-offset:.3em}
section.dir{padding:clamp(48px,7vw,104px) 0 0}
.dh{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px 56px;align-items:end;padding:0 clamp(18px,4vw,64px) clamp(24px,3vw,40px)}
.dh h2{font-size:clamp(34px,5vw,66px);margin:0;letter-spacing:-.04em;line-height:1;font-weight:700}.dh h2 small{display:block;font-size:17px;font-weight:500;color:#5b6168;letter-spacing:0;margin-bottom:10px;line-height:1.3}
.dh p{margin:0;font-size:clamp(19px,2vw,24px);line-height:1.35;color:#111315;max-width:32em}.dh p + p{margin-top:10px;font-size:17px;color:#5b6168}
.tiles{display:grid;grid-template-columns:minmax(0,1.62fr) minmax(0,1fr)}.tile{min-height:clamp(230px,36vw,500px);display:flex;align-items:center;justify-content:center;padding:9%}.shut{border-top:1px solid #dfe1e4;border-bottom:1px solid #dfe1e4}
.tile .logo{display:block;width:100%;line-height:0;text-align:center}.tile .logo svg,.tile .logo img{width:min(100%,620px);max-height:clamp(90px,15vw,210px);height:auto}.tile+.tile .logo svg,.tile+.tile .logo img{max-height:clamp(60px,9vw,120px)}
.tile .logo.typed{font:var(--wh) clamp(30px,5vw,64px)/1.05 var(--fh);color:var(--ink)}
.sws{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr))}
.sw{padding:22px clamp(14px,1.6vw,24px) 20px;min-height:190px;display:flex;flex-direction:column;justify-content:flex-end;font-size:15px;line-height:1.45}.sw:first-child{padding-left:clamp(18px,4vw,64px)}
.sw b{font-size:20px;line-height:1.2;margin-bottom:4px}.sw em{font-style:normal;margin-top:6px}
.work{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:26px 26px;padding:clamp(26px,3vw,46px) clamp(18px,4vw,64px) 0;align-items:start}.work>.s8{grid-column:span 8}.work>.s4{grid-column:span 4}
.spec{padding:30px 30px 28px;background:var(--bg);box-shadow:0 0 0 1px #dfe1e4;overflow-wrap:anywhere}
.spec .big{font:var(--wh) clamp(38px,4.6vw,64px)/1 var(--fh);letter-spacing:-.02em;color:var(--ink)}
.spec .bod{font:400 var(--base)/1.55 var(--fb);color:var(--ink);margin-top:18px;max-width:60ch}
.spec .cap{font-size:15px;color:var(--muted);margin-top:16px;font-family:var(--fb)}
.cap2{font-size:15px;color:#5b6168;margin:10px 0 0}
.note{margin:clamp(48px,7vw,96px) clamp(18px,4vw,64px) 64px;padding-top:26px;border-top:1px solid #dfe1e4;max-width:none;color:#41464c;font-size:17px}.note span{display:block;max-width:74ch}
.shadow{box-shadow:0 0 0 1px #dfe1e4}.sizes small{font-size:14px!important}
@media (max-width:900px){.dh{grid-template-columns:minmax(0,1fr)}.tiles{grid-template-columns:minmax(0,1fr)}.tile+.tile{min-height:190px}.work>.s8,.work>.s4{grid-column:1/-1}.sw{min-height:140px}.sw:first-child{padding-left:clamp(14px,1.6vw,24px)}.sws{grid-template-columns:repeat(auto-fit,minmax(44%,1fr))}}
@page{size:letter;margin:.4in}@media print{html,body{-webkit-print-color-adjust:exact;print-color-adjust:exact}body{font-size:9pt}nav.jump{display:none}header.top{padding:0 0 10px}header.top h1{font-size:20pt;margin-bottom:4px;max-width:none}header.top p{font-size:9pt;max-width:none}section.dir{padding:0;break-after:page}section.dir:last-of-type{break-after:auto}.sizes{padding:8px!important}.sizes small{font-size:7pt!important}.sizes .logo{zoom:.6}.dh{padding:0 0 9px;grid-template-columns:1fr 1.3fr;gap:0 20px}.dh h2{font-size:22pt}.dh h2 small,.dh p + p,.cap2,.sw,.spec .cap{font-size:8pt}.dh p{font-size:10pt}.tiles{grid-template-columns:1.62fr 1fr}.tile,.tile+.tile{min-height:1.5in}.sws{grid-template-columns:repeat(auto-fit,minmax(1in,1fr))}.sw,.sw:first-child{min-height:.95in;padding:8px 10px}.sw b{font-size:10pt}.work{padding:12px 0 0;gap:10px;max-width:5in}.work>*{break-inside:avoid}.work>.s8{grid-column:span 8}.work>.s4{grid-column:span 4}.spec{padding:12px}.spec .big{font-size:20pt}.spec .bod{font-size:8.6pt;margin-top:6px}.note{margin:12px 0 0;padding-top:8px;font-size:8.5pt}}
"""


def _dir_section(i, k, base, out, sample, embed):
    ls = logo_set(k, base)
    own, rev = grounds(k)
    f = k["fonts"]
    base_px = (k.get("type") or {}).get("base_px", 18)
    sig = app_sig(k, ls, own, "mark_own", "on_own", base, out, sample, embed)
    return f"""<section class="dir" id="d{i}" style="{css_vars(own, k)};--base:{base_px}px">
<div class="dh"><h2><small>Direction {i}</small>{esc(k['name'])}</h2><div><p>{esc(k.get('idea', ''))}</p><p>Where it comes from: {esc(k.get('from', ''))}</p></div></div>
<div class="shut"><div class="tiles"><div class="tile" style="background:{own['bg']}">{logo_html(ls, 'on_own', base, out, k, embed=embed)}</div>
<div class="tile" style="background:{rev['bg']};{css_vars(rev, k)}">{logo_html(ls, 'on_reverse', base, out, k, embed=embed)}</div></div>
<div class="sws">{swatches(k)}</div></div>
<div class="work">
<div class="s8"><div class="shadow">{app_site(k, ls, own, 'on_own', 'mark_reverse', base, out, sample, embed)}</div><p class="cap2">The top of a web page</p></div>
<div class="s4"><div class="spec"><div class="big">{esc(f['head']['family'])}</div><div class="bod">{esc(sample['body'])}</div>
<div class="cap">Headings in {esc(f['head']['family'])} {esc(f['head'].get('weight', 700))} · text in {esc(f['body']['family'])} at {base_px}px</div></div>
<div style="margin-top:26px">{app_sizes(k, ls, own, 'mark_own', base, out, embed)}</div></div>
<div class="s4"><div class="shadow">{app_post(k, ls, own, 'on_own', 'mark_own', base, out, sample, embed)}</div><p class="cap2">A LinkedIn post image</p></div>
<div class="s4"><div class="shadow">{app_post(k, ls, rev, 'on_reverse', 'mark_reverse', base, out, sample, embed)}</div><p class="cap2">The same image, reversed</p></div>
{f'<div class="s4">{sig}<p class="cap2">An email signature</p></div>' if sig else ''}
</div></section>"""


def board_html(business, kits, sample, base, out_dir, embed=False):
    css, link = fonts_css(kits, base, out_dir, embed)
    jump = "".join(f'<a href="#d{i}">{i}. {esc(k["name"])}</a>' for i, k in enumerate(kits, 1))
    secs = "".join(_dir_section(i, k, base, out_dir, sample, embed) for i, k in enumerate(kits, 1))
    n = {2: "Two", 3: "Three", 4: "Four"}.get(len(kits), str(len(kits)))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(business)}: brand directions</title>{link}<style>{css}{BOARD_CSS}{APP_CSS}</style></head><body>
<header class="top"><h1>{n} directions for {esc(business)}</h1>
<p>Each one is a complete brand: a logo, colors, typefaces and how they look in use. The words are yours, so judge the look, not the copy. Pick one, or say what you would take from each.</p></header>
<nav class="jump" aria-label="Directions">{jump}</nav>
{secs}
<p class="note"><span>Nothing here is final. The logo is your name set in type, drawn as real vector shapes. No picture symbol was generated: a drawn symbol is a job for a designer, and the finished kit includes a brief for one if you want it.</span></p>
</body></html>"""


# ---------------------------------------------------------------- the brand sheet
# The brand is the page: its ground, its type, its colors at full size. No gradient, glow or ornament that is not the brand's own.
SHEET_CSS = """
*{box-sizing:border-box;min-width:0}html{-webkit-text-size-adjust:100%;background:var(--bg)}
body{margin:0;background:var(--bg);color:var(--ink);font:var(--base)/1.55 var(--fb);-webkit-font-smoothing:antialiased;overflow-wrap:break-word}
:focus-visible{outline:3px solid var(--accent);outline-offset:3px}
.wrap{max-width:1280px;margin:0 auto;padding:0 clamp(18px,4vw,64px)}
.cover{min-height:min(780px,88vh);gap:56px;display:flex;flex-direction:column;justify-content:space-between;padding-top:clamp(28px,4vw,52px);padding-bottom:clamp(26px,3vw,44px)}
.cover .logo{display:block;line-height:0;max-width:min(980px,100%);margin:auto 0}.cover .logo svg,.cover .logo img{width:100%;height:auto;max-height:min(400px,46vh);object-fit:contain;object-position:left}.cover .logo svg{display:block}
.cover .logo.typed{font:var(--wh) clamp(48px,11vw,150px)/.98 var(--fh);letter-spacing:-.03em;overflow-wrap:anywhere}
.cover h1{font:var(--wh) clamp(26px,3.6vw,46px)/1.12 var(--fh);letter-spacing:-.018em;margin:0;max-width:20em;text-wrap:balance}
.cover dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:16px 32px;margin:0;font-size:16px;border-top:1px solid var(--line);padding-top:20px}
.cover dt{color:var(--muted)}.cover dd{margin:2px 0 0;font-weight:600}
.bleed{border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
section.s{padding:clamp(56px,8vw,120px) 0}section.s h2{font:var(--wh) clamp(44px,7.4vw,104px)/.98 var(--fh);letter-spacing:-.03em;margin:0 0 18px}
section.s p.lead{margin:0 0 clamp(28px,3.6vw,48px);max-width:46ch;color:var(--muted);font-size:clamp(18px,1.9vw,23px);line-height:1.42}
h3{font:var(--wh) clamp(22px,2.2vw,28px)/1.2 var(--fh);letter-spacing:-.012em;margin:clamp(38px,4.4vw,60px) 0 14px}
.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
.tile{display:flex;align-items:center;justify-content:center;padding:8% 9%;min-height:clamp(240px,37vw,520px)}
.tile .logo{display:block;width:100%;line-height:0;text-align:center}.tile .logo svg,.tile .logo img{width:min(100%,520px);max-height:clamp(84px,14vw,190px);height:auto}
.tile .logo.typed{font:var(--wh) clamp(30px,5vw,60px)/1.05 var(--fh);color:var(--ink)}
.tile.mk{min-height:clamp(200px,24vw,340px)}.tile.mk .logo svg,.tile.mk .logo img{width:auto;max-height:clamp(100px,13vw,180px);height:clamp(100px,13vw,180px)}.under{border-top:1px solid var(--line)}
ul.rules{margin:0;padding:0;list-style:none;max-width:none;columns:2 400px;column-gap:56px}ul.rules li{margin:0;padding:15px 0;border-top:1px solid var(--line);break-inside:avoid}
.sws{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr))}
.sw{padding:26px clamp(18px,2vw,30px);min-height:clamp(260px,34vw,460px);display:flex;flex-direction:column;justify-content:flex-end;font-size:17px;line-height:1.5}.sw b{font:var(--wh) clamp(24px,2.6vw,36px)/1.1 var(--fh);letter-spacing:-.015em;margin-bottom:8px}.sw em{font-style:normal;margin-top:8px}
.hx{font:600 20px/1.2 var(--fb);color:inherit;background:none;border:0;padding:8px 0;margin:0;min-height:44px;text-align:left;cursor:pointer;text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:.28em}.sw :focus-visible{outline-color:currentColor}
table{border-collapse:collapse;width:100%;font-size:17px}th,td{text-align:left;padding:14px 18px 14px 0;border-bottom:1px solid var(--line);vertical-align:top}
th{font-weight:500;color:var(--muted);font-size:16px}
td .chip{display:inline-block;width:22px;height:22px;border:1px solid var(--line);border-radius:50%;vertical-align:-5px;margin-right:12px}
.pair{display:inline-block;padding:7px 14px;font-weight:700;border-radius:var(--r)}
.scroll{overflow-x:auto}
.face{padding:clamp(22px,3vw,40px) 0 clamp(26px,3.4vw,44px);border-top:1px solid var(--line);overflow:hidden}.face .big{font:var(--wh) clamp(64px,15vw,214px)/.94 var(--fh);letter-spacing:-.035em;overflow-wrap:anywhere}.face .big.l{font-size:clamp(50px,10vw,142px)}.face .abc{font:var(--wh) clamp(20px,2.9vw,40px)/1.3 var(--fh);margin-top:22px;overflow-wrap:anywhere}.face.txt .big,.face.txt .abc{font-family:var(--fb);font-weight:400}
.face .fam{font-size:17px;color:var(--muted);margin-top:16px}
.scale div{border-top:1px solid var(--line);padding:16px 0;display:grid;grid-template-columns:90px minmax(0,1fr);align-items:baseline;gap:16px}.scale span{overflow-wrap:anywhere}
.scale small{font-size:16px;color:var(--muted)}
.apps{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:26px;align-items:start}.apps .wide{grid-column:1/-1}
.shadow{box-shadow:0 0 0 1px var(--line)}.sizes small{font-size:14px!important}
.cap2{font-size:16px;color:var(--muted);margin:12px 0 0}.wrap>.cap2{margin-top:18px}
.dd{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:20px 56px}.dd ul.rules{columns:auto}
.brief{padding:clamp(24px,3vw,40px);background:var(--surface);max-width:none;border-radius:var(--r)}.brief p{max-width:70ch}
footer{padding:32px 0 56px;font-size:16px;color:var(--muted)}
@media (max-width:760px){.two,.apps,.dd{grid-template-columns:minmax(0,1fr)}.apps .wide{grid-column:auto}.cover{min-height:0;gap:44px}.sws{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.sw{min-height:210px}table.job th:nth-child(3),table.job td:nth-child(3){display:none}th,td{padding-right:12px}}
@page{size:letter;margin:.45in}@media print{html,body{background:#fff}body{font-size:9.4pt;-webkit-print-color-adjust:exact;print-color-adjust:exact}.wrap{padding:0;max-width:none}.cover{min-height:4.6in;gap:26px;padding:20px;background:var(--bg)}.cover h1{font-size:17pt}.cover dl,th,table,.cap2,footer,.face .fam,.scale small{font-size:8.4pt}section.s{padding:14px 0}section.s h2{font-size:26pt;margin:0 0 4px;break-after:avoid}section.s p.lead{font-size:10pt;margin-bottom:10px;break-after:avoid}h3{font-size:12pt;margin:14px 0 5px;break-after:avoid}.tile{min-height:2in}.tile.mk{min-height:1.4in}.tile.mk .logo svg,.tile.mk .logo img{height:.9in}.sws{grid-template-columns:repeat(auto-fit,minmax(1.2in,1fr))}.sw{min-height:1.7in;font-size:8.6pt;padding:10px 12px}.sw b{font-size:12pt}.hx{font-size:9.6pt;min-height:0;padding:0;text-decoration:none}.two,.sws,.apps>div,.brief,.scale div,tr,.face{break-inside:avoid}ul.rules li{padding:4px 0}th,td{padding:4px 10px 4px 0}td .chip{width:12px;height:12px;vertical-align:-2px}.pair{padding:2px 8px}.face{padding:10px 0}.face .big,.face .big.l{font-size:50pt}.face .abc{font-size:13pt;margin-top:4px}.scale div{padding:5px 0}.apps{gap:12px}.apps .wide{max-width:5.6in}.brief{padding:12px 16px}.dd{gap:4px 26px}
}
"""
SHEET_JS = """
document.querySelectorAll(".hx").forEach(function(b){var hex=b.textContent;b.addEventListener("click",function(){navigator.clipboard.writeText(hex).then(function(){b.textContent="Copied";setTimeout(function(){b.textContent=hex},1400)},function(){getSelection().selectAllChildren(b)})})});
"""

ABC = "ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz 0123456789 $&amp;?!"
USE = {"bg": "The page itself.", "surface": "Panels, cards and table stripes.", "ink": "All text, and the logo on a light ground.",
       "muted": "Captions and secondary text. Never smaller than 14px.", "accent": "The one main button, and links. One job per screen.",
       "accent_ink": "Text on the accent color.", "line": "Borders and dividers."}


def sheet_html(kit, base, out_dir, files, version, locked, embed=False, draft=False):
    ls = logo_set(kit, base)
    own, rev = grounds(kit)
    f, c = kit["fonts"], kit["colors"]
    ty = kit.get("type") or {}
    base_px, scale = ty.get("base_px", 18), ty.get("scale", 1.25)
    css, link = fonts_css([kit], base, out_dir, embed)
    sample = kit.get("sample") or {}
    L = lambda key, cls="logo": logo_html(ls, key, base, out_dir, kit, cls=cls, embed=embed)
    src = {"uploaded": "Your own brand, taken in and checked", "website": "Read from your website, confirmed by you",
           "created": "Made for this business, with its owner"}.get(kit.get("source"), "")
    wordmark = ls["kind"] == "wordmark"
    logo_rules = ["Keep clear space around the logo of at least the height of its capital letter, on every side.",
                  "On screen the wordmark is never narrower than 120 pixels. In print, never narrower than 25 mm. The small mark is never under 24 pixels.",
                  "Use the dark-ground version on dark backgrounds and photographs. Put a plain panel behind the logo on a busy photo.",
                  "Never stretch it, tilt it, recolor it outside this palette, or add a shadow, an outline or a glow."]
    own_rules = [str(r).strip() for r in (kit.get("logo") or {}).get("rules") or [] if str(r).strip()]
    if own_rules:                                     # the rules that came with the builder's logo come first and win
        if any("photo" in r.lower() for r in own_rules):
            logo_rules[2] = "Use the dark-ground version on dark backgrounds."
        logo_rules = own_rules + logo_rules
    if ls.get("typed_mark"):
        logo_rules.append("The small mark is new: your letters in your own typeface and color, made here for profile pictures because no square version of the logo exists. Your logo itself is unchanged.")
    if wordmark and not ls["outlined"]:
        logo_rules.append("These logo files carry live text, so they need the font installed wherever they are opened. A designer can convert them to outlines in a few minutes.")
    gap = ""
    if ls["kind"] == "files" and not (ls.get("on_own") and ls.get("on_reverse")):
        which = "dark" if (ls.get("on_own") and not bl.is_dark(own["bg"])) or (ls.get("on_reverse") and bl.is_dark(own["bg"])) else "light"
        gap = (f'<p class="cap2">There is no logo file for {which} backgrounds yet. Until there is one, the business name is set in type there, as shown. '
               f'Ask whoever made the logo for a version for {which} backgrounds.</p>')
        logo_rules = [r for r in logo_rules if not r.startswith("Use the dark-ground version")]
        logo_rules.append(f"Use the logo only on {'light' if which == 'dark' else 'dark'} backgrounds until a version for {which} backgrounds exists.")
    mark_tiles = [f'<div class="tile mk" style="background:{g["bg"]}">{L(key)}</div>' for key, g in (("mark_own", own), ("mark_reverse", rev)) if ls.get(key)]
    marks = f'<div class="two under">{"".join(mark_tiles)}</div>' if mark_tiles else ""
    marks_note = '<p class="cap2">The small mark, for profile pictures, browser tabs and anywhere the full name will not fit.</p>' if mark_tiles else ""
    if ls["kind"] == "files" and not mark_tiles:
        logo_rules = [r for r in logo_rules if not r.startswith("On screen the wordmark")]
        logo_rules.append("On screen the logo is never narrower than 120 pixels. In print, never narrower than 25 mm. There is no small square mark yet: ask whoever made the logo for one, for profile pictures and browser tabs.")
    own_hex = {bl.norm_hex(p.get("hex")) for p in kit.get("palette") or [] if isinstance(p, dict)}
    whose = lambda k: ("your brand color" if c[k] in own_hex else "white" if c[k] == "#ffffff" else "black" if c[k] == "#000000" else "a working shade added for this job")
    rows = "".join(f'<tr><td><span class="chip" style="background:{c[k]}"></span>{bl.LABELS[k]}</td><td>{c[k].upper()}</td><td>{USE[k]}</td><td>{whose(k)}</td></tr>' for k in bl.COLOR_KEYS)
    pair_name = {("ink", "bg"): "Text on the page", ("muted", "bg"): "Quiet text on the page", ("ink", "surface"): "Text on a panel", ("muted", "surface"): "Quiet text on a panel",
                 ("accent_ink", "accent"): "Text on the accent", ("accent", "bg"): "The accent on the page"}
    pairs = "".join(f'<tr><td><span class="pair" style="background:{c[b]};color:{c[a]}">{pair_name[(a, b)]}</span></td>'
                    f'<td>{bl.contrast(c[a], c[b])}:1</td><td>needs {need}:1</td></tr>' for a, b, need in bl.PAIRS)
    sizes = [(n, base_px * scale ** n) for n in (4, 3, 2, 1)]
    head = kit["name"]

    def fit(text, px):
        out = ""
        for w in text.split():
            if len(out) + len(w) + 1 > 1000 / px:
                break
            out = (out + " " + w).strip()
        return out or text[:int(1000 / px)]
    scale_rows = "".join(f'<div><small>{px:.0f}px</small><span style="font:var(--wh) {px:.0f}px/1.1 var(--fh)">{esc(fit(head, px))}</span></div>' for n, px in sizes)
    dos = "".join(f"<li>{esc(x)}</li>" for x in kit.get("dos") or [])
    donts = "".join(f"<li>{esc(x)}</li>" for x in kit.get("donts") or [])
    photo = kit.get("photo") or {}
    apps = ""
    if sample.get("headline") and sample.get("body"):
        sig = app_sig(kit, ls, own, "mark_own", "on_own", base, out_dir, sample, embed)
        apps = f"""<section class="s"><div class="wrap"><h2>In use</h2><p class="lead">The same few parts, wherever the business shows up.</p>
<div class="apps"><div><div class="shadow">{app_post(kit, ls, own, 'on_own', 'mark_own', base, out_dir, sample, embed)}</div><p class="cap2">A LinkedIn post image</p></div>
<div><div class="shadow">{app_post(kit, ls, rev, 'on_reverse', 'mark_reverse', base, out_dir, sample, embed)}</div><p class="cap2">The same image, reversed</p></div>
<div class="wide"><div class="shadow">{app_site(kit, ls, own, 'on_own', 'mark_reverse', base, out_dir, sample, embed)}</div><p class="cap2">The top of a web page</p></div>
{f'<div>{sig}<p class="cap2">An email signature</p></div>' if sig else ''}
<div>{app_sizes(kit, ls, own, 'mark_own', base, out_dir, embed)}</div></div></div></section>"""
    file_rows = "".join(f"<tr><td>{esc(n)}</td><td>{esc(w)}</td></tr>" for n, w in files)
    lic = lambda x: {"ofl": "open license (SIL OFL), free for commercial use", "apache": "open license (Apache 2.0), free for commercial use",
                     "google": "open license, from Google Fonts", "bought": "a license you bought: check that it covers web and social use",
                     "system": "comes with the computer", "unknown": "license not confirmed yet"}.get((x.get("license") or "unknown").lower(), x.get("license"))
    brief = ""
    if wordmark:
        brief = f"""<h3>If you want a drawn symbol later</h3><div class="brief"><p style="margin-top:0">This logo is your name set in type. That is a complete, professional logo, and many well-known firms use nothing more. If you later want a drawn symbol beside it, hire a designer and send them this page. Say:</p>
<p style="margin-bottom:0">"Here is our brand kit. Keep the typeface, the colors and the wordmark as they are. Design one simple symbol that sits to the left of the wordmark and also works alone as a profile picture at 24 pixels, in one color. Deliver vector files (SVG and PDF) for a light and a dark ground."</p></div>"""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(kit['name'])}: brand kit</title>{link}<style>{css}:root{{{css_vars(own, kit)};--base:{base_px}px;--cs:28px}}{SHEET_CSS}{APP_CSS}</style></head><body>
{'<div style="background:var(--ink);color:var(--bg);padding:10px 16px;text-align:center;font-weight:700">Draft for you to check. Nothing is locked yet.</div>' if draft else ''}
<header class="cover wrap"><h1>How {esc(kit['name'])} looks, everywhere it shows up.</h1>{L('on_own')}<dl><div><dt>Business</dt><dd>{esc(kit['name'])}</dd></div><div><dt>Version</dt><dd>{version} · {esc(locked)}</dd></div>
<div><dt>Source</dt><dd>{esc(src)}</dd></div><div><dt>Built for</dt><dd>{'readers aged 50 and over' if kit.get('audience', '50plus') == '50plus' else 'a general audience'}</dd></div></dl></header>
<div class="bleed sws">{swatches(kit, True)}</div>
<section class="s"><div class="wrap"><h2>Logo</h2><p class="lead">{'Your name, set in ' + esc(f[(kit['logo'].get('font') or 'head')]['family']) + ' and drawn as vector shapes, so it stays sharp at any size.' if wordmark else 'Your logo, as you supplied it.' if ls['kind'] == 'files' else 'There is no logo file yet. Wherever a logo would go, the business name is set in the heading typeface.'}</p></div>
<div class="bleed"><div class="two"><div class="tile" style="background:{own['bg']}">{L('on_own')}</div><div class="tile" style="background:{rev['bg']};{css_vars(rev, kit)}">{L('on_reverse')}</div></div>{marks}</div>
<div class="wrap">{gap}{marks_note}
<h3>Rules</h3><ul class="rules">{''.join(f'<li>{esc(r)}</li>' for r in logo_rules)}</ul>{brief}</div></section>
<section class="s"><div class="wrap"><h2>Color</h2><p class="lead">A small palette, each color with one job. Every text pairing below has been measured for readability.</p>
<h3 style="margin-top:0">Where each color goes</h3><div class="scroll"><table class="job"><tr><th>Job</th><th>Color</th><th>Use it for</th><th>Where it comes from</th></tr>{rows}</table></div>
<h3>Readable pairings</h3><div class="scroll"><table><tr><th>Pairing</th><th>Contrast</th><th>Standard</th></tr>{pairs}</table></div></div></section>
<section class="s spec"><div class="wrap"><h2>Type</h2><p class="lead">Two typefaces. Headings carry the character, the text face does the reading.</p>
<div class="face"><div class="big{' l' if len(f['head']['family']) > 8 else ''}">{esc(f['head']['family'])}</div><div class="abc">{ABC}</div><div class="fam">{esc(f['head']['family'])} · weight {esc(f['head'].get('weight', 700))} · headings · {esc(lic(f['head']))}</div></div>
<div class="face txt"><div class="big{' l' if len(f['body']['family']) > 8 else ''}">{esc(f['body']['family'])}</div><div class="abc">{ABC}</div><div class="fam">{esc(f['body']['family'])} · text · {esc(lic(f['body']))}</div></div>
<h3>Sizes</h3><div class="scale">{scale_rows}<div><small>{base_px}px</small><span>{esc(sample.get('body') or 'Body text is set at this size, with lines about 60 to 70 characters long.')}</span></div></div>
<ul class="rules" style="margin-top:20px"><li>Body text is never smaller than {base_px}px on a page. Nothing anywhere is smaller than 14px.</li><li>Slides and documents that open on other computers use a font every computer has. The brand typefaces stay on the web and in images.</li></ul></div></section>
{apps}
<section class="s"><div class="wrap"><h2>Photos and rules</h2><p class="lead">{esc(photo.get('rules') or 'Real photos of real people, with their consent. A generated image never shows a real person.')}</p>
<div class="dd"><div><h3 style="margin-top:0">Do</h3><ul class="rules">{dos or '<li>Use the accent color for one thing per screen: the main button.</li>'}</ul></div>
<div><h3 style="margin-top:0">Do not</h3><ul class="rules">{donts or '<li>No colors or typefaces outside this page.</li>'}</ul></div></div></div></section>
<section class="s"><div class="wrap"><h2>Files</h2><p class="lead">Everything sits in one folder. Send this page and the logo files to anyone who makes something for you.</p>
<div class="scroll"><table><tr><th>File</th><th>What it is for</th></tr>{file_rows}</table></div></div></section>
<footer class="wrap">{esc(kit['name'])} brand kit · version {version} · {esc(locked)}. A name used as a logo is not automatically free to register as a trademark. Check with a trademark professional before you register it.</footer>
<script>{SHEET_JS}</script></body></html>"""
