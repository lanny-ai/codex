#!/usr/bin/env python3
"""Continuity System page: where a long project stands and the next step, read from its own files.

    project_page.py PROJECT_FOLDER [--phase N] [--language en|es] [--today YYYY-MM-DD] [--out FILE.html]

It reads continuity/PROJECT.md, STATE.md and DECISIONS.md (or claude/STATE.md and codex/STATE.md on a two-tool project) and
writes continuity/Where It Stands.html beside them. It never changes those files, and shows only what they say: a part that
is empty or still a <placeholder> is shown as missing. Needs show_page.py beside it. Standard library only.
"""
import argparse, re, sys
from datetime import date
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

NAME = "Where It Stands.html"
T = {"en": dict(tool="Continuity System", next="Next", nothing="The next step is not written down yet.", ask="Say what comes next, and it goes in STATE.md before anything else.", last="Last finished:", focus="Working on:", now="now", doing="Next step", done="Last finished", goal="The goal",
                old="Last updated {n} days ago. Check it against the files", undated="No date on this. Check it against the files", days="Last worked on", ago="{n} days ago", today="Today", yesterday="Yesterday", decided="Decisions on record", waiting="Waiting on you", wait_i="The work stops here until you answer.",
                why="Decided, and why", why_i="Newest first. A changed decision gets a new line. Nothing is erased.", rejected="Turned down:", no_why="The reason was not written down.", lately="What happened lately", day="Day", what_="What happened", what="What this is", inn="In", out="Out", good="It is good when", rules="Rules", where="Where the real things live", say="To carry on in a new chat, say", words="pick up where we left off", key="The lit part is behind you.", key0="The files do not say which phase you are in, so nothing is lit.", mine="{t}: next"),
     "es": dict(tool="Sistema de continuidad", next="Sigue", nothing="El próximo paso todavía no está escrito.", ask="Di qué sigue y se guarda en STATE.md antes que nada.", last="Lo último terminado:", focus="Trabajando en:", now="ahora", doing="Próximo paso", done="Lo último terminado", goal="La meta",
                old="Actualizado hace {n} días. Compáralo con los archivos", undated="No tiene fecha. Compáralo con los archivos", days="Última vez", ago="hace {n} días", today="Hoy", yesterday="Ayer", decided="Decisiones guardadas", waiting="Esperando tu respuesta", wait_i="El trabajo se detiene aquí hasta que respondas.",
                why="Lo que se decidió y por qué", why_i="Lo más nuevo primero. Un cambio se agrega como línea nueva. Nada se borra.", rejected="Se descartó:", no_why="No se anotó el motivo.", lately="Lo que pasó últimamente", day="Día", what_="Qué pasó", what="Qué es esto", inn="Incluye", out="No incluye", good="Está bien cuando", rules="Reglas", where="Dónde está lo original", say="Para seguir en un chat nuevo, di", words="sigue donde nos quedamos", key="La parte iluminada ya quedó atrás.", key0="Los archivos no dicen en qué fase estás, así que nada está iluminado.", mine="{t}: sigue")}


def stop(msg):
    print("STOP  " + msg)
    raise SystemExit(1)


def real(s):
    """The words, or "" when the line is empty, a <placeholder> or "none"."""
    s = re.sub(r"\s+", " ", re.sub(r"\*\*|`", "", s or "")).strip(" -")
    return "" if not s or "§<n>" in s or re.fullmatch(r"<[^>]*>\.?", s) or s.lower().strip(".") in ("none", "ninguno", "n/a", "tbd", "<...>") else s


def parts(text):
    """{heading in lower case: its lines}. A bold line that ends with a colon (**In:**) counts as a heading inside its section."""
    out, at = {"": []}, ""
    for ln in text.splitlines():
        m = re.match(r"#{1,6}\s+(.*)", ln)
        b = re.match(r"\*\*([^*]+):\*\*\s*$", ln.strip())
        if m or b:
            at = (m or b).group(1).strip().lower()
            out.setdefault(at, [])
            if m and ln.startswith("# "):
                out["title"] = [m.group(1)]
        elif not ln.startswith(">"):
            out[at].append(ln)
    return out


def items(lines):
    """Bullets or numbers, each with the lines that continue it."""
    out = []
    for ln in lines or []:
        m = re.match(r"\s{0,3}(?:[-*]|\d+[.)])\s+(.*)", ln)
        if m:
            out.append(m.group(1))
        elif ln.strip():
            out.append(ln.strip()) if not out else out.__setitem__(-1, out[-1] + " " + ln.strip())
    return [x for x in map(real, out) if x]


def body(p, *names):
    for n in names:
        for k, v in p.items():
            if k.startswith(n):
                return real(" ".join(v))
    return ""


def pick(p, *names):
    return next((v for n in names for k, v in p.items() if k.startswith(n)), [])


def day_of(s):
    m = re.search(r"\b(20\d\d)-(\d\d)-(\d\d)\b", s or "")
    try:
        return date(*map(int, m.groups())) if m else None
    except ValueError:
        return None


def decisions(text):
    """Dated entries: what was decided, why, and what was turned down."""
    out = []
    for blk in re.split(r"\n(?=\s*(?:[-*]|#+)\s*\**\s*(?:<|20\d\d-))", "\n" + text):
        m = re.search(r"DECISION:?\s*(.+?)(?=\n\s*\**(?:WHY|REJECTED)|\Z)", blk, re.S | re.I)
        d = day_of(blk[:40])
        what = real(m.group(1) if m else re.sub(r"^\s*[-*#]+\s*\**\s*20\d\d-\d\d-\d\d\**[:.]?\s*", "", blk.split("\n  ")[0].strip()) if d else "")
        if not d or not what:
            continue
        why, no = (re.search(rf"{k}:?\**\s*(.+?)(?=\n\s*\**(?:WHY|REJECTED|DECISION)|\Z)", blk, re.S | re.I) for k in ("WHY", "REJECTED"))
        out.append((d, what, real(why.group(1)) if why else "", real(no.group(1)) if no else ""))
    return sorted(out, key=lambda x: x[0], reverse=True)


def fit(s, n):
    """Whole sentences up to n characters, and what is left over."""
    if len(s) <= n:
        return s, ""
    cut = max((m.end() for m in re.finditer(r"[.;:!?](?=\s)", s[:n])), default=0)
    if not cut:
        cut = s.rfind(" ", 0, n)
        cut = cut if cut > 0 else n
    return s[:cut].rstrip(" ;:,"), s[cut:].strip()


def gather(folder):
    c = folder / "continuity"
    if not c.is_dir():
        stop(f"there is no continuity folder in {folder}. Say \"set up the continuity system for this project\" first.")

    def read(p):
        if vault_blocked(p, work=True):
            stop(f"{p} is off limits: VAULT.md says never to read it, or it is a shortcut. Nothing was read.")
        try:
            return p.read_text(encoding="utf-8-sig") if p.is_file() else ""
        except (OSError, UnicodeError):
            stop(f"{p} could not be read as text.")
    states = [("", c / "STATE.md")] if (c / "STATE.md").is_file() else [(n.capitalize(), folder / n / "STATE.md") for n in ("claude", "codex") if (folder / n / "STATE.md").is_file()]
    if not states:
        stop(f"there is no STATE.md in {c}. That is the bookmark this page is drawn from.")
    st = [(n, parts(read(p)), day_of(re.search(r"Last updated:?\s*(.*)", read(p) or "", re.I).group(1) if re.search(r"Last updated", read(p), re.I) else "")) for n, p in states]
    st.sort(key=lambda x: x[2] or date.min, reverse=True)                                         # the tool that worked last leads
    return parts(read(c / "PROJECT.md")), st, decisions(read(c / "DECISIONS.md"))


def compose(folder, lang, today, when, phase=None):
    """The page, as show_page.py takes it. when: its way of writing a date."""
    t, (pr, st, dec) = T[lang], gather(folder)
    who, s, on = st[0]
    title = real(re.sub(r"(?i)^project:\s*", "", (pr.get("title") or [""])[0])) or folder.name
    nxt, last, focus = body(s, "next action", "próximo"), body(s, "last finished"), body(s, "current focus")
    head, rest = fit(nxt, 110) if nxt else (t["nothing"], t["ask"])
    head = f'{t["next"]}: {head[0].lower() + head[1:] if head[1:2].islower() and head.split()[0] not in ("I",) else head}' if nxt else head
    lede = " ".join(x for x in (rest and rest + ("" if rest[-1:] in ".!?" else "."), f'{t["last"]} {last}' if last else f'{t["focus"]} {focus}' if focus else "") if x)
    age = (today - on).days if on else None
    old = age is None or age > 21
    phases = [re.sub(r"\s*:\s*<[^>]*>", "", x) for x in items(pick(pr, "phases", "fases"))]
    at = phase - 1 if phase and phase <= len(phases) else None
    if at is None and phases:
        talk = f"{focus} {nxt}".lower()
        m = re.search(r"\b(?:phase|fase)\s+(\d+)", talk)
        named = [n for n, x in enumerate(phases) if len(x.split(":")[0]) > 3 and x.split(":")[0].strip().lower() in talk]
        at = int(m.group(1)) - 1 if m and 0 < int(m.group(1)) <= len(phases) else named[0] if len(named) == 1 else None
    if len(phases) > 1:
        steps = []
        for n, x in enumerate(phases[:30]):
            a, _, b = x.partition(":")
            steps.append(dict({"name": fit(a.strip(), 118)[0], "when": f"{n + 1}"}, **({"note": fit(b.strip(), 238)[0]} if b.strip() else {}), **({"now": True} if n == at else {}), **({"done": True} if at is not None and n < at else {})))
        pic = {"block": "path", "steps": steps, "key": t["key"] if at is not None else t["key0"]}
    else:
        goal = body(pr, "goal", "meta")
        steps = [{"name": fit(x, 118)[0], "when": w, **({"now": True} if k == "now" else {"done": True} if k == "done" else {})} for x, w, k in ((last, t["done"], "done"), (nxt or t["nothing"], t["doing"], "now"), (goal, t["goal"], "")) if x]
        pic = {"block": "path", "steps": steps, "key": t["key"]} if len(steps) > 1 else {"block": "path", "steps": steps + [{"name": title, "when": t["goal"]}], "key": t["key"]}
    figs = [{"label": t["days"], "value": t["today"] if age == 0 else t["yesterday"] if age == 1 else t["ago"].format(n=age)}] if age is not None and age >= 0 else []
    if dec:
        figs.append({"label": t["decided"], "value": len(dec)})
    asks = [x for _, q, _ in st for x in items(pick(q, "blockers", "waiting"))]
    if asks:
        figs.append({"label": t["waiting"], "value": len(asks), "tone": "warn"})
    secs = []
    if len(st) > 1:
        secs.append({"block": "moves", "title": t["next"], "moves": [{"do": fit(body(q, "next action") or t["nothing"], 198)[0], "why": body(q, "current focus")[:498], "who": n} for n, q, _ in st]})
    if asks:
        two = [(re.split(r"(?<=[.!?])\s+", x, maxsplit=1) + [""])[:2] for x in asks[:12]]              # the question, then what goes with it
        secs.append({"block": "moves", "title": t["waiting"], "intro": t["wait_i"], "moves": [dict({"do": fit(q, 198)[0]}, **({"why": (fit(q, 198)[1] + " " + why).strip()[:498]} if (fit(q, 198)[1] + why).strip() else {})) for q, why in two]})
    if dec:
        secs.append({"block": "answers", "title": t["why"], "intro": t["why_i"], "answers": [{"q": fit(w, 296)[0], "say": (y or t["no_why"])[:1490], "a": "\n\n".join(x for x in (f'{t["rejected"]} {no}' if no else "", when(d, lang, True)) if x)} for d, w, y, no in dec[:12]]})
    act = [(day_of(x), re.sub(r"^\W*20\d\d-\d\d-\d\d\W*", "", x)) for x in items(pick(s, "recent activity"))]
    act = [[when(d, lang), x[:890]] for d, x in act if d and x][:8]
    if act:
        secs.append({"block": "table", "title": t["lately"], "columns": [t["day"], t["what_"]], "rows": act})
    about = [body(pr, "goal", "meta")] + [f"**{h}**\n\n" + "\n".join(f"- {x}" for x in xs) for h, xs in ((t["inn"], items(pr.get("in"))), (t["out"], items(pr.get("out"))), (t["good"], items(pick(pr, "success"))), (t["rules"], items(pick(pr, "rules")))) if xs]
    if any(about):
        secs.append({"block": "text", "title": t["what"], "text": "\n\n".join(x for x in about if x)[:19000]})
    live = items(pick(pr, "where things"))
    if live:
        secs.append({"block": "text", "title": t["where"], "text": "\n".join(f"- {x}" for x in live)[:19000]})
    return {"tool": t["tool"], "business": title[:90], "language": lang, "date": today.isoformat(), **({"status": t["undated"] if age is None else t["old"].format(n=age)} if old else {}), "headline": head[:200], "lede": lede[:598], "tone": "warn" if old or not nxt else "calm",
            "figures": figs, "picture": pic, "sections": secs, "foot": f'{t["say"]} "{t["words"]}."'}


def main(argv=None):
    for x in (sys.stdout, sys.stderr):
        if hasattr(x, "reconfigure"):
            x.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--phase", type=int)
    ap.add_argument("--language", choices=("en", "es"), default="en")
    ap.add_argument("--today")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        import show_page as sp
    except ImportError:
        stop("show_page.py has to be in the same folder as this script. Save it there from this session's files, then run this again.")
    folder = Path(a.folder).resolve()
    d = compose(folder, a.language, sp.to_day(a.today) or date.today(), sp.when, a.phase)
    fix, _ = sp.check(d)
    if fix:
        stop("the files hold something this page cannot show: " + "; ".join(fix))
    out = Path(a.out) if a.out else folder / "continuity" / NAME
    if vault_blocked(out, writing=True, work=True):
        stop(f"{out} is in a place VAULT.md keeps closed. Nothing was written.")
    if out.exists() and f"<title>{T[a.language]['tool']}: " not in out.read_text(encoding="utf-8", errors="replace")[:4000]:
        stop(f"{out} is already there and this page did not make it. Give another name with --out.")
    out.write_text(sp.build(d), encoding="utf-8")
    print(f"Page made: {out}\nHeadline: {d['headline']}")
    if d["picture"].get("key") == T[a.language]["key0"]:
        print("LOOK  the files do not say which phase is current. Name it in STATE.md under Current focus, or pass --phase N.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
