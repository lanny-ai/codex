#!/usr/bin/env python3
"""Second Brain page: the member's vault as it really is, drawn as lights.

    vault_page.py VAULT_FOLDER [--links] [--with extra.json] [--business "Name"] [--language en|es] [--today YYYY-MM-DD] [--out FILE.html]

Every light is one note, grouped by folder, brighter when it changed lately. Without --links it only counts files and reads their
dates: no note is opened. --links also opens each note to find its [[links]], and draws them. Use it only when VAULT.md says
"Sessions may read my notes: always", or the member has just said yes. No note's name or words are ever put on the page.

It follows VAULT.md: a folder under "Never read" is not counted, shortcuts are not followed, and when notes are closed to
sessions it stops. extra.json may hold "headline", "lede", "status" and "sections" in show_page.py's format: the rules, the
routines, the one thing it crushed. It changes no note. Writes Your Second Brain.html in the vault. Needs show_page.py beside it.
"""
import argparse, json, math, os, re, sys
from datetime import date, datetime
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

# BEGIN vault policy
"""Embedded in standalone helpers by sync-vault.py. Keep these functions dependency-free."""
import re
from pathlib import Path

SETTING = re.compile(r"^\s*(?:[-*]\s*)?\**\s*(sessions may read my notes|never read|session notes)\s*\**\s*:\s*\**\s*(.*?)\s*$", re.I)


def settings(root):
    out = {"read": "ask", "never": [], "notes": None}
    rules = root / "VAULT.md"
    closed = {"read": "never", "never": [], "notes": "off", "broken": True}  # rules nobody can read: open nothing
    if rules.is_symlink():
        return closed
    try:
        text = rules.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return out
    except (OSError, UnicodeError):
        return closed
    in_code = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = SETTING.match(line)
        if not m:
            if re.match(r"^[\s*#-]*never read\b", line, re.I):
                return closed
            continue
        key, val = m.group(1).lower(), m.group(2).strip().strip("`").strip()
        low = val.lower()
        if key == "sessions may read my notes":
            if low in ("never", "no", "off"):
                out["read"] = "never"
            elif out["read"] != "never":
                out["read"] = "always" if low == "always" else "ask"
        elif key == "never read":
            if not val:
                continue
            for raw in re.split(r"[,;]", val):
                name = raw.strip().strip("`").replace(chr(92), "/").strip("/")
                if name.lower() in ("none", "nothing"):
                    continue
                if not name or ".." in Path(name).parts or any(c in name for c in "*?[]"):
                    return closed
                out["never"].append(Path(name).as_posix())
        elif key == "session notes":
            out["notes"] = "off" if low.startswith(("off", "no", "never")) else "on" if low in ("on", "yes") else None
    return out


def vault_blocked(path, writing=False, work=False):
    """Is this file or folder off limits? Every VAULT.md above it counts, so choosing a subfolder never skips a rule.
    A shortcut (symlink) inside a vault is never followed. A shortcut above the vault is normal (a synced folder such
    as Dropbox can be one), so the rules are read at the real place it leads to.
    work=True is for the member's own Business File, drafts and saved place, named by them or made by a session, never
    for looking through notes: "Sessions may read my notes" and "Session notes" are about notes, so they do not count
    there. A folder under "Never read", a shortcut, and rules that cannot be read still block it."""
    import os
    p = Path(os.path.abspath(path))
    inside = False
    for parent in reversed([p, *p.parents]):
        if inside and parent.is_symlink():
            return True
        inside = inside or parent.is_dir() and any((parent / x).exists() or (parent / x).is_symlink() for x in (".obsidian", "VAULT.md"))
    p = Path(os.path.realpath(p))
    for parent in reversed([p, *p.parents]):
        if not parent.is_dir():
            continue
        rule = parent / "VAULT.md"
        if not rule.exists() and not rule.is_symlink():
            continue
        policy = settings(parent)
        if policy.get("broken") or not work and ((writing and policy["notes"] == "off") or (not writing and policy["read"] == "never")):
            return True
        rel = p.relative_to(parent).as_posix().casefold()
        for item in policy["never"]:
            name = item.casefold()
            if name in rel.split("/") or rel == name or rel.startswith(name + "/"):
                return True
    return p.is_file() and p.stat().st_nlink > 1
# END vault policy

NAME = "Your Second Brain.html"
T = {"en": dict(tool="Second Brain", head="{n} notes, and Claude looks there before it asks you.", one="One note so far. The next one makes it a memory.", none="The vault is ready. It needs its first note.", lede="{a} changed in the last 30 days. {b}", l1="Everything here is a file on your own computer.",
                key="Each light is one note. The bright ones changed in the last 30 days.", keyl="Each light is one note. The bright ones changed in the last 30 days. A line is a link between two notes.", top="Loose notes", other="{n} more folders", notes="Notes", fresh="Changed in 30 days", links="Links between them", alone="{n} notes have no link yet", foot="No note was opened to make this page.", footl="Notes were opened only to find their links. None of their words are here."),
     "es": dict(tool="Segundo cerebro", head="{n} notas, y Claude busca ahí antes de preguntarte.", one="Una nota hasta ahora. La siguiente ya hace memoria.", none="La bóveda está lista. Le falta su primera nota.", lede="{a} cambiaron en los últimos 30 días. {b}", l1="Todo esto son archivos en tu propia computadora.",
                key="Cada luz es una nota. Las más brillantes cambiaron en los últimos 30 días.", keyl="Cada luz es una nota. Las más brillantes cambiaron en los últimos 30 días. Una línea es un enlace entre dos notas.", top="Notas sueltas", other="{n} carpetas más", notes="Notas", fresh="Cambiaron en 30 días", links="Enlaces entre ellas", alone="{n} notas sin enlace todavía", foot="No se abrió ninguna nota para hacer esta página.", footl="Las notas se abrieron solo para buscar sus enlaces. Aquí no hay ninguna de sus palabras.")}
SKIP = {"backups", "node_modules", ".git", ".obsidian", ".trash", "templates", "buildroom-toolkit"}
CSS = """
.sky{position:relative}.sky svg{overflow:visible}.sky text{font:640 17px/1 var(--fh);fill:var(--ink);letter-spacing:-.015em}.sky text tspan{font-weight:400}.sky svg.n text{font-size:13.5px}.sky .dim{fill:var(--c);opacity:.5}.sky .lit{fill:color-mix(in srgb,var(--c) 45%,var(--hi))}.sky .ln3{fill:none;stroke:var(--ink2);stroke-width:.8;opacity:.2}.sky .has{overflow:visible}
@media print{.sky svg.w{display:block!important;height:260px}.sky text{font-size:20px}}
"""


def stop(msg):
    print("STOP  " + msg)
    raise SystemExit(1)


def gather(root, links):
    """[(folder, days since it changed, note key, links out)]. Off-limits folders and shortcuts are passed by."""
    out = []
    for here, dirs, files in os.walk(root, followlinks=False):
        p = Path(here)
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d.lower() not in SKIP and not (p / d).is_symlink() and not vault_blocked(p / d))
        for f in sorted(files):
            q = p / f
            if not f.lower().endswith(".md") or q.is_symlink() or f in ("VAULT.md", "CLAUDE.md", "AGENTS.md", "BUILDROOM_BUSINESS_FILE.md") or vault_blocked(q):
                continue
            rel = q.relative_to(root)
            to = []
            if links:
                try:
                    if q.stat().st_size < 2_000_000:
                        to = [Path(m.replace("\\", "/")).name.strip().casefold() for m in re.findall(r"\[\[([^\]|#\n]+)", q.read_text(encoding="utf-8", errors="replace"))]
                except OSError:
                    to = []
            out.append((rel.parts[0] if len(rel.parts) > 1 else "", (datetime.now() - datetime.fromtimestamp(q.stat().st_mtime)).days, q.stem.strip().casefold(), to))
            if len(out) > 20000:
                return out
    return out


def sky(notes, t, sp, W, H, cls, most):
    """Folders as clusters of lights, the largest nearest the middle, each placed so none covers another."""
    by = {}
    for x in notes:
        by.setdefault(x[0], []).append(x)
    names = sorted(by, key=lambda k: -len(by[k]))
    if len(names) > most:
        rest = names[most - 1:]
        by["\0"] = [x for k in rest for x in by.pop(k)]
        names = names[:most - 1] + ["\0"]
    total = len(notes) or 1
    unit = math.sqrt(W * H * (.2 if cls == "w" else .17) / math.pi / total)            # how far apart two lights sit
    unit = min(unit, 15 if cls == "w" else 10)
    label, per = 34 if cls == "w" else 26, 4.8 if cls == "w" else 3.9
    text = {k: t["top"] if k == "" else t["other"].format(n=len(rest)) if k == "\0" else k.replace("-", " ").replace("_", " ") for k in names}
    text = {k: v if len(v) < 25 else v[:23] + "..." for k, v in text.items()}
    floor = 3.4 if cls == "w" else 2.6
    where = lambda: sorted(((x, y) for x in range(20, W, 14) for y in range(20, H, 14)), key=lambda q: math.hypot((q[0] - W / 2) / W, (q[1] - H / 2) / H))
    unit, spots = max(unit, floor), where()
    while True:                                                                            # every folder has to fit: all draw closer, and past that the sky grows
        put = {}
        for k in names:
            r = max(unit * math.sqrt(len(by[k])) + 6, 18)
            half = max(r, (len(text[k]) + 5) * per)
            put[k] = next(((x, y, r, half) for x, y in spots if x - half > 2 and x + half < W - 2 and y - r > 6 and y + r + label < H - 2
                           and all(abs(x - X) > half + F + 10 or y + r + label < Y - R - 6 or y - r > Y + R + label + 6 for X, Y, R, F in put.values())), None)
            if not put[k]:
                break
        if all(put.values()):
            break
        if unit > floor:
            unit = max(floor, unit * .9)
        else:
            H = round(H * 1.15)
            spots = where()
    o, at = [], {}
    for j, k in enumerate(names):
        x, y, r, _ = put[k]
        g = [f'<g style="--c:var({sp.HUES[j % 6]})">']
        for i, n in enumerate(sorted(by[k], key=lambda n: n[1])):
            a, d = i * 2.39996, unit * math.sqrt(i + .4) * .94
            px, py, new = x + d * math.cos(a), y + d * math.sin(a), n[1] <= 30
            at.setdefault(n[2], (px, py))
            size = min(unit * .4, 6) * (1 if new else .72)
            if new and unit > 5:
                g.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{size * 2.5:.1f}" fill="url(#hz{j % 6}{cls})" style="opacity:var(--gl)"/>')
            g.append(f'<circle class="{"lit" if new else "dim"}" cx="{px:.1f}" cy="{py:.1f}" r="{size:.1f}"/>')
        o.append("".join(g) + f'<text x="{x:.0f}" y="{y + r + (22 if cls == "w" else 18):.0f}" text-anchor="middle">{sp.E(text[k])} <tspan>{len(by[k])}</tspan></text></g>')
    lines = []
    for n in notes:
        for m in dict.fromkeys(n[3]):
            if m in at and n[2] in at and m != n[2] and len(lines) < 900:
                (a, b), (c, d) = at[n[2]], at[m]
                lines.append(f'<path class="ln3" d="M{a:.0f} {b:.0f}Q{(a + c) / 2:.0f} {(b + d) / 2 - abs(c - a) * .12:.0f} {c:.0f} {d:.0f}"/>')
    glow = "".join(f'<radialGradient id="hz{j}{cls}"><stop style="stop-color:var({h})" stop-opacity=".55"/><stop offset="1" style="stop-color:var({h})" stop-opacity="0"/></radialGradient>' for j, h in enumerate(sp.HUES))
    return f'<svg class="{cls}" viewBox="0 0 {W} {H}" aria-hidden="true"><defs>{glow}</defs>{"".join(lines)}{"".join(o)}</svg>'


def main(argv=None):
    for x in (sys.stdout, sys.stderr):
        if hasattr(x, "reconfigure"):
            x.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("vault")
    ap.add_argument("--links", action="store_true")
    ap.add_argument("--with", dest="extra")
    ap.add_argument("--business")
    ap.add_argument("--language", choices=("en", "es"), default="en")
    ap.add_argument("--today")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        import show_page as sp
    except ImportError:
        stop("show_page.py has to be in the same folder as this script. Save it there from this session's files, then run this again.")
    root = Path(a.vault).resolve()
    if not root.is_dir():
        stop(f"there is no folder at {a.vault}.")
    if vault_blocked(root):
        stop("VAULT.md keeps notes closed to sessions, or its rules cannot be read. No page was made, and no note was counted.")
    t, notes = T[a.language], gather(root, a.links)
    n, fresh, joined = len(notes), sum(1 for x in notes if x[1] <= 30), {x[2] for x in notes}
    pairs = {tuple(sorted((x[2], m))) for x in notes for m in x[3] if m in joined and m != x[2]}
    extra = {}
    if a.extra:
        extra, bad = sp.read(a.extra)
        if bad or not isinstance(extra, dict):
            stop("; ".join(bad) or f"{a.extra} has to hold one object.")
        odd = set(extra) - {"headline", "lede", "status", "sections"}
        if odd:
            stop(f"{a.extra} may hold headline, lede, status and sections. It also has: {', '.join(sorted(odd))}.")
    figs = [{"label": t["notes"], "value": n}, {"label": t["fresh"], "value": fresh}]
    if a.links:
        touched = {y for p in pairs for y in p}
        figs.append(dict({"label": t["links"], "value": len(pairs)}, **({"note": t["alone"].format(n=len(joined - touched))} if joined - touched else {})))
    drew = lambda b, lang, today, i: ('<div class="sky">' + sky(notes, t, sp, 1120, 520, "w", 14) + sky(notes, t, sp, 360, 470, "n", 8) + "</div>" if n else "", "", "")
    sp.BLOCKS["sky"], sp.DRAW["sky"], sp.CSS_OF["sky"] = {}, drew, CSS
    sp.PICTURES += ("sky",)
    d = dict({"tool": t["tool"], "business": (a.business or root.name)[:90], "language": a.language, "date": (sp.to_day(a.today) or date.today()).isoformat(), "headline": t["none"] if not n else t["one"] if n == 1 else t["head"].format(n=f"{n:,}"), "lede": t["lede"].format(a=f"{fresh:,}", b=t["l1"]) if n else t["l1"], "tone": "calm" if n else "warn",
                      "figures": figs, "picture": {"block": "sky", "key": t["keyl"] if a.links else t["key"]}, "foot": t["footl"] if a.links else t["foot"]}, **extra)
    fix, _ = sp.check(d)
    if fix:
        stop("; ".join(fix))
    out = Path(a.out) if a.out else root / NAME
    if vault_blocked(out, writing=True):
        stop(f"VAULT.md does not let a session write {out}. Nothing was written. To keep the page somewhere else, add --out.")
    if out.exists() and f"<title>{t['tool']}: " not in out.read_text(encoding="utf-8", errors="replace")[:4000]:
        stop(f"{out} is already there and this page did not make it. Give another name with --out.")
    out.write_text(sp.build(d), encoding="utf-8")
    print(f"Page made: {out}\n{n} notes, {fresh} changed in 30 days" + (f", {len(pairs)} links" if a.links else ", none opened") + ".")
    return 0


if __name__ == "__main__":
    sys.exit(main())
