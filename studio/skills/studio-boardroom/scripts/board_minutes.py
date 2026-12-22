#!/usr/bin/env python3
"""Board minutes: what was said in the boardroom, kept as the meeting goes, and shown as a page.

    board_minutes.py save UPDATE.json [--to MEETING]     start a meeting, or add the last exchange to one ("-" reads the update from stdin)
    board_minutes.py list [WORDS]                        every meeting, newest first: date, question, decision, check date
    board_minutes.py show MEETING                        where everyone stands and what was said last, to reopen it
    board_minutes.py page [MEETING]                      build the page for one meeting (or all of them) and Board_Minutes.html

MEETING is a file name, a date, or words from the question. Everything stays in the folder Boardroom (--dir for another).
Each save writes the whole file at once and keeps the copy before it in Boardroom/.before/. A damaged file is named and never
written over. Nothing goes online. Standard library only; the page needs show_page.py beside this script.
"""
import argparse, json, os, re, sys, tempfile, unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import quote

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
    work=True is for the builder's own Studio File, drafts and saved place, named by them or made by a session, never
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

SEATS = ("CEO", "CFO", "CMO", "CSO")
SIDES = ("for", "against", "depends")
WHO = SEATS + ("Chair", "Builder")
LISTS, WHOLE = ("facts", "turns", "moves"), ("question", "short_name", "business", "builder", "language", "headline", "agree", "disagree", "skipped", "first_action", "owner", "check", "watch")


class Stop(Exception):
    """Something the builder or the session can put right. The words are shown as they are."""


def day(v):
    try:
        return date.fromisoformat(v) if isinstance(v, str) and len(v) == 10 else None
    except ValueError:
        return None


def words(v):
    return isinstance(v, str) and bool(v.strip())


def slug(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    small = {"should", "we", "i", "the", "a", "an", "to", "my", "our", "do", "or", "is", "it", "in", "on", "of", "debo", "debemos", "el", "la", "los", "las", "un", "una", "de", "en", "mi"}
    w = re.findall(r"[a-z0-9]+", s)
    return "-".join([x for x in w if x not in small][:5] or w[:5]) or "meeting"


def folder(a, make=False):
    d = Path(a.dir)
    if vault_blocked(d, writing=make, work=not make):
        raise Stop(f"{d} is off limits in VAULT.md, so no minutes are {'kept' if make else 'read'} there. Choose another folder with --dir, or give the minutes in chat.")
    if make:
        d.mkdir(parents=True, exist_ok=True)
    return d


def read(p):
    if vault_blocked(p, work=True):
        raise Stop(f"{p.name} is off limits in VAULT.md, or is a shortcut to another file. It was not opened.")
    try:
        m = json.loads(p.read_text(encoding="utf-8-sig"))
        if not isinstance(m, dict) or not words(m.get("question")) or not all(isinstance(m.get(k), list) for k in LISTS) or not all(isinstance(x, dict) for k in LISTS for x in m[k]):
            raise ValueError("it is missing its question or its list of turns")
        wrong = problems(m, tidy=False)
        if wrong:
            raise ValueError(wrong[0])
        return m
    except (OSError, ValueError) as e:
        old = p.parent / ".before" / p.name
        at = f" near line {e.lineno}" if hasattr(e, "lineno") else ""
        raise Stop(f"{p.name} is damaged{at}: {getattr(e, 'msg', e)}. It was left exactly as it is." + (f" The copy from one save earlier is {old}. Look at it with the builder before using it." if old.is_file() else "")) from None


def write(p, m):
    """All of it or none of it: a computer that stops half way leaves the last good file."""
    if p.is_file():
        b = p.parent / ".before"
        b.mkdir(exist_ok=True)
        (b / p.name).write_bytes(p.read_bytes())
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".saving-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps(m, ensure_ascii=False, indent=1) + "\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def meetings(d):
    """[(file, meeting or None, what is wrong)], newest first."""
    out = []
    for p in sorted(d.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9] *.json"), key=lambda p: p.stem, reverse=True) if d.is_dir() else []:
        try:
            out.append((p, read(p), ""))
        except Stop as e:
            out.append((p, None, str(e)))
    return out


def find(d, said):
    p = d / Path(said).name
    if p.suffix == ".json" and p.is_file():
        return p
    want = [w for w in re.findall(r"\w+", fold(said))]
    hits = [(p, m) for p, m, _ in meetings(d) if all(w in fold(p.stem + " " + ((m or {}).get("question") or "")) for w in want)]
    if len(hits) == 1:
        return hits[0][0]
    raise Stop((f"No meeting matches \"{said}\"." if not hits else f"{len(hits)} meetings match \"{said}\": " + "; ".join(p.name for p, _ in hits) + ". Name one.") + " `list` shows them all.")


def fold(s):
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()


def stands(m):
    """Each seat's side now, and where it began."""
    now = {k: v for k, v in (m.get("positions") or {}).items() if v}
    start = dict(now)
    for x in m["moves"]:
        now[x["who"]] = x["to"]
    return start, now


def problems(m, tidy=True):
    """What is wrong with a meeting, in words that say how to put it right. tidy: what a page also needs; never a reason not to open a file."""
    o = []
    if not words(m.get("question")):
        o.append("question: this is needed: the decision, as a question")
    if not day(m.get("date")):
        o.append('date: write it as "2026-12-31"')
    if m.get("language") not in ("en", "es"):
        o.append('language: "en" or "es"')
    if m.get("check") and not day(m["check"]):
        o.append('check: the date to look at this again, as "2026-12-31"')
    for i, f in enumerate(m["facts"], 1):
        if not words(f.get("fact")) or not words(f.get("from")):
            o.append(f'facts {i}: each one needs "fact" and "from" (a section, a file, the builder, or "assumption")')
    for i, t in enumerate(m["turns"], 1):
        if t.get("who") not in WHO or not words(t.get("says")):
            o.append(f'turns {i}: "who" is one of {", ".join(WHO)}, and "says" is what they said')
        if t.get("to") and t["to"] not in WHO:
            o.append(f'turns {i} > to: one of {", ".join(WHO)}')
    pos = m.get("positions") or {}
    if not isinstance(pos, dict) or any(k not in SEATS or v not in SIDES for k, v in pos.items()):
        return o + ['positions: where each seat began, such as {"CEO": "for", "CFO": "against", "CMO": "for", "CSO": "depends"}']
    now = dict(pos)
    for i, x in enumerate(m["moves"], 1):
        w = x.get("who")
        if w not in SEATS or x.get("to") not in SIDES:
            o.append(f'moves {i}: "who" is a seat and "to" is for, against or depends')
        elif w not in now:
            o.append(f"moves {i}: {w} has no position yet. Give positions first")
        elif x["to"] == now[w]:
            o.append(f"moves {i}: {w} is already {now[w]}")
        elif not words(x.get("because")):
            o.append(f'moves {i} > because: name the fact or the argument that moved {w}. Being asked again is not a reason')
        else:
            now[w] = x["to"]
    calls = m.get("calls") or []
    if not isinstance(calls, list) or any(not isinstance(c, dict) or not words(c.get("call")) or not words(c.get("unless")) for c in calls):
        o.append('call: it needs "call" and "unless" (the one thing that would change it)')
    if calls and tidy and not words(m.get("headline")):
        o.append("headline: what stands now, as one plain sentence under 90 characters. It opens the page")
    if tidy and words(m.get("headline")) and len(m["headline"]) > 110:
        o.append(f"headline: it is {len(m['headline'])} characters. Say it in under 90; the whole call is on the page too")
    for k, v, most in [("question", m.get("question"), 240), ("agree", m.get("agree"), 500), ("disagree", m.get("disagree"), 500)] + [(f"call > {k}", c.get(k), n) for c in calls if isinstance(c, dict) for k, n in (("call", 700), ("because", 1200), ("unless", 600))] + [(f"decision > {k}", m["decision"].get(k), n) for k, n in (("call", 700), ("because", 1200)) if isinstance(m.get("decision"), dict)]:
        if tidy and words(v) and len(v) > most:
            o.append(f"{k}: it is {len(v)} characters; keep it to {most}. The full words belong in turns")
    d = m.get("decision")
    if d is not None and (not isinstance(d, dict) or not (d.get("agrees") is True and calls or words(d.get("call")) or d.get("parked") is True)):
        o.append('decision: {"agrees": true} once there is a call, or {"call": "what the builder decided"}, or {"parked": true, "because": "..."}')
    return o


def merge(m, u):
    """The meeting with this update added. Lists grow; nothing said is ever taken back out."""
    known = set(LISTS) | set(WHOLE) | {"date", "positions", "call", "decision", "objection", "new"}
    odd = [k for k in u if k not in known]
    if odd:
        raise Stop(f"There is no field called {', '.join(odd)}. An update takes: {', '.join(sorted(known))}")
    m = json.loads(json.dumps(m))
    if u.get("new"):
        m.setdefault("reopened", []).append({"on": u.get("date") or date.today().isoformat(), "new": u["new"], "at": len(m["turns"])})
    for k in WHOLE:
        if k in u:
            m[k] = u[k]
    if u.get("positions"):
        began = m.get("positions") or {}
        if isinstance(u["positions"], dict) and any(began.get(k, v) != v for k, v in u["positions"].items()):
            raise Stop("positions holds where each seat began, and it is set. A seat that changes its mind goes in moves, with the reason.")
        m["positions"] = dict(began, **u["positions"]) if isinstance(u["positions"], dict) else u["positions"]
    for k in ("facts", "turns"):
        if not isinstance(u.get(k, []), list):
            raise Stop(f"{k}: make this a list")
        m[k] += u.get(k) or []
    if not isinstance(u.get("moves", []), list):
        raise Stop("moves: make this a list")
    m["moves"] += [dict(x, at=len(m["turns"])) if isinstance(x, dict) else {} for x in u.get("moves") or []]
    if u.get("call"):
        m.setdefault("calls", []).append(dict(u["call"], at=len(m["turns"])) if isinstance(u["call"], dict) else {})
    if u.get("decision"):
        if m.get("decision"):
            m.setdefault("decided_before", []).append(m["decision"])
        m["decision"] = dict(u["decision"], on=u.get("date") or date.today().isoformat(), at=len(m["turns"])) if isinstance(u["decision"], dict) else {}
    if u.get("objection"):
        m["objection"] = {"says": u["objection"], "at": len(m["turns"])}
    return m


def outcome(m):
    """(what stands, how it was decided): "agreed", "own", "parked", "advice" or "open"."""
    d, c = m.get("decision") or {}, (m.get("calls") or [{}])[-1]
    if d.get("parked"):
        return d.get("because") or "", "parked"
    if d.get("agrees"):
        return c.get("call", ""), "agreed"
    if d.get("call"):
        return d["call"], "own"
    return (c["call"], "advice") if c.get("call") else ("", "open")


# ------------------------------------------------------------------------------------------------ the pages
SAY = {
    "en": dict(tool="Boardroom", seat="Chair", names=dict(CEO="The Architect", CFO="The Scorekeeper", CMO="The Advocate", CSO="The Strategist", Chair="The chairperson", Builder="You"), chair="The chairperson", side=dict(zip(SIDES, ("for", "against", "undecided"))), count=dict(zip(SIDES, ("{} for", "{} against", "{} undecided"))),
               open="The board has not made its call yet.", parked="Parked for now.", title="The discussion", intro="Everything that was said, in order, in the words it was said in.", only="Show", all="Everyone", moved="{} changed position: {} to {}.", nomove="Nobody changed position.", asked="The question was skipped, at your request.", call="The call", newcall="The call changed", unless="What would change it", dec="You decided", agreed="You took the chair's call.", chairobj="The strongest reason against it, said once",
               reopened="Reopened {}. New since then: {}", facts="What the board had to go on", fcol=["Fact", "Where it came from"], next="What happens next", check="Look at this again", to="to {}", decided="Decided {}", advice="Not decided yet", stat_parked="Parked",
               index="Board minutes", h0="No meetings yet.", h1="{} on the record.", one="one decision", many="{} decisions", due="{} due for a second look.", d1="One is", dn="{} are", st=dict(agreed="You took the chair's call", own="You overruled the chair", parked="Parked", advice="Not decided yet", open="No call yet"), chk="Check on {}", late="Check date passed: {}", nochk="No check date", damaged="This file cannot be read", dtext="It was left as it is. Ask for the boardroom and say which one, and it can be looked at with you.", find="Find a meeting", none="Nothing matches.", read="Read the discussion", key="Each light is one seat, where it stood at the end: left is for, right is against, over the middle is undecided.", foot="These minutes are kept on this computer.", callof="the chairperson"),
    "es": dict(tool="Sala de juntas", seat="Pres.", names=dict(CEO="El Arquitecto", CFO="El Guardián de los Números", CMO="La Voz del Cliente", CSO="El Estratega", Chair="La presidencia", Builder="Tú"), chair="La presidencia", side=dict(zip(SIDES, ("a favor", "en contra", "sin decidir"))), count=dict(zip(SIDES, ("{} a favor", "{} en contra", "{} sin decidir"))),
               open="La junta todavía no tomó su decisión.", parked="En pausa por ahora.", title="La conversación", intro="Todo lo que se dijo, en orden, con las palabras que se usaron.", only="Muestra", all="Todos", moved="{} cambió de posición: antes {}, ahora {}.", nomove="Nadie cambió de posición.", asked="La pregunta se saltó porque así lo pediste.", call="La decisión de la presidencia", newcall="La decisión cambió", unless="Qué la cambiaría", dec="Tú decidiste", agreed="Aceptaste la decisión de la presidencia.", chairobj="La razón más fuerte en contra, dicha una vez",
               reopened="Se reabrió el {}. Nuevo desde entonces: {}", facts="Con qué contaba la junta", fcol=["Dato", "De dónde salió"], next="Lo que sigue", check="Revisar esto otra vez", to="a {}", decided="Decidido el {}", advice="Sin decidir todavía", stat_parked="En pausa",
               index="Actas de la junta", h0="Todavía no hay reuniones.", h1="{} en el registro.", one="una decisión", many="{} decisiones", due="{} para revisar otra vez.", d1="Una está lista", dn="{} están listas", st=dict(agreed="Aceptaste la decisión de la presidencia", own="Decidiste otra cosa", parked="En pausa", advice="Sin decidir todavía", open="Sin decisión todavía"), chk="Revisar el {}", late="Ya pasó la fecha de revisión: {}", nochk="Sin fecha de revisión", damaged="Este archivo no se puede leer", dtext="Se dejó como está. Pide la junta y di cuál es, y se revisa contigo.", find="Buscar una reunión", none="Nada coincide.", read="Leer la conversación", key="Cada luz es un puesto, donde quedó al final: a la izquierda a favor, a la derecha en contra, en el centro sin decidir.", foot="Estas actas se guardan en esta computadora.", callof="la presidencia")}

CSS_TALK = """
.ok .rough{border-color:var(--mint);color:var(--mint)}.bm .Chair i{font-size:13px}
.bm{display:grid;gap:20px;max-width:940px}.bm .tn{--c:var(--mute);display:grid;grid-template-columns:58px minmax(0,1fr);gap:4px 18px;align-items:start;max-width:820px}.bm .CEO{--c:var(--c1)}.bm .CFO{--c:var(--c5)}.bm .CMO{--c:var(--c4)}.bm .CSO{--c:var(--c2)}.bm .Chair{--c:var(--ink)}
.bm .tn i{font:650 15px/1 var(--fb);font-style:normal;width:58px;height:58px;border-radius:50%;display:grid;place-items:center;border:3px solid var(--c);background:color-mix(in srgb,var(--c) 18%,var(--bg));color:var(--ink);box-shadow:0 0 28px -4px color-mix(in srgb,var(--c) var(--gl),transparent)}.bm .tn b{display:block;font-size:15.5px;font-weight:600;color:var(--ink2);margin:2px 0 1px;overflow-wrap:anywhere}.bm .tn p{margin:0 0 8px;font-size:19px;line-height:1.48;color:var(--ink);overflow-wrap:anywhere;white-space:pre-line}
.bm .Builder{justify-self:end;grid-template-columns:minmax(0,1fr);max-width:min(86%,640px);background:var(--fill);color:var(--onfill);border-radius:24px 24px 6px 24px;padding:14px 22px 16px}.bm .Builder i{display:none}.bm .Builder b,.bm .Builder p{color:var(--onfill);margin-bottom:0}.bm .Builder b{opacity:.85}
.bm .mk{border-left:4px solid var(--gold);background:linear-gradient(90deg,color-mix(in srgb,var(--gold) 17%,transparent),transparent);padding:14px 22px 15px;border-radius:0 14px 14px 0;color:var(--ink2);overflow-wrap:anywhere}.bm .mk b{display:block;color:var(--ink);font-family:var(--fh);font-size:21px;letter-spacing:-.018em;line-height:1.25}.bm .mk.cl{border-color:var(--cyan);background:linear-gradient(90deg,color-mix(in srgb,var(--cyan) 17%,transparent),transparent)}.bm .mk.cl b{font-size:clamp(22px,2.8vw,30px);margin:2px 0 6px}.bm .mk p{margin:4px 0 0}.bm .mk.ds{border-color:var(--mint);background:linear-gradient(90deg,color-mix(in srgb,var(--mint) 17%,transparent),transparent)}.bm .mk.ds b{font-size:clamp(22px,2.8vw,30px)}.bm .mk strong{color:var(--ink)}
.bm .rp{border-top:1px solid var(--line);padding-top:20px;color:var(--gold);font-weight:600}
.pick{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:0 0 26px;color:var(--ink2)}.pick .btn{overflow-wrap:anywhere;max-width:100%}.pick .btn[aria-pressed=true]{background:var(--fill);color:var(--onfill);border-color:var(--fill)}
@media screen and (max-width:700px){.bm .tn{grid-template-columns:44px minmax(0,1fr);gap:4px 12px}.bm .tn i{width:44px;height:44px;font-size:12.5px;border-width:2px}.bm .tn p{font-size:17.5px}.bm .Builder{max-width:92%;grid-template-columns:minmax(0,1fr)}}
@media print{.bm{gap:5px;max-width:none}.bm .tn{max-width:none;grid-template-columns:26px minmax(0,1fr);gap:0 8px;break-inside:avoid}.bm .tn i{width:26px;height:26px;font-size:6.6pt;border-width:1.5px;box-shadow:none}.bm .tn b{font-size:7.8pt;margin:0}.bm .tn p{font-size:9pt;line-height:1.32;margin:0}.bm .Builder{background:#e6eefb;color:#0b1020;padding:4px 10px;border-radius:9px;max-width:80%;grid-template-columns:minmax(0,1fr)}.bm .Builder b,.bm .Builder p{color:#0b1020}.bm .mk{padding:4px 10px;break-inside:avoid;border-radius:0 7px 7px 0}.bm .mk b,.bm .mk.cl b,.bm .mk.ds b{font-size:10.5pt;margin:0}.bm .mk p{margin:0}.bm [hidden]{display:grid!important}.bm .mk[hidden]{display:block!important}}
"""
JS_TALK = """{const k=document.getElementById('seats'),B=[...k.querySelectorAll('button')],F=[...document.querySelectorAll('.bm>*')];k.hidden=false;
B.forEach(b=>b.onclick=()=>{B.forEach(x=>x.setAttribute('aria-pressed',x===b));const s=b.dataset.s;F.forEach(f=>f.hidden=!!s&&!(f.dataset.s||'').split(' ').includes(s))})}
"""


def the_page():
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import show_page
        return show_page
    except ImportError:
        raise Stop("show_page.py is not beside this script, so there is no page yet. The minutes are saved. Set the scripts up again, then run page.") from None


def first_lines(s, most=230):
    """The opening of a take, cut at the end of a sentence."""
    out = ""
    for x in re.split(r"(?<=[.!?])\s+", " ".join(s.split())):
        if out and len(out) + len(x) > most:
            break
        out += (" " if out else "") + x
    return out


def tally(m, w):
    start, now = stands(m)
    say = ", ".join(w["count"][s].format(list(now.values()).count(s)) for s in SIDES if s in now.values())
    return (say[:1].upper() + say[1:] + ". " if say else "") + (" ".join(w["moved"].format(k, w["side"][start[k]], w["side"][now[k]]) for k in now if now[k] != start[k]) or (w["nomove"] if now else ""))


def meeting_page(m, sp):
    lang, w, E = m["language"], SAY[m["language"]], sp.E
    start, now = stands(m)
    what, how = outcome(m)
    today = day(m["date"])
    you = m.get("builder") or w["names"]["Builder"]
    name = lambda s: w["chair"] if s == "Chair" else you if s == "Builder" else f'{s}, {w["names"][s]}'
    side = dict(zip(SIDES, ("for", "against", "unsure")))
    opening = {s: next((t["says"] for t in m["turns"] if t["who"] == s), "") for s in SEATS}
    why = {x["who"]: x["because"] for x in m["moves"]}
    voices = [dict({"who": name(s), "side": side[now[s]], "says": first_lines(opening[s])[:1500]}, **({"was": side[start[s]], "moved": why[s][:400]} if now[s] != start[s] else {})) for s in SEATS if s in now and opening[s]]
    calls, d = m.get("calls") or [], m.get("decision") or {}
    pic = None
    if len(voices) >= 2:
        b = {"block": "debate", "question": m["question"], "voices": voices}
        b.update({k: m[k] for k in ("agree", "disagree") if m.get(k)})
        if calls:
            b["verdict"] = dict({k: calls[-1][k] for k in ("call", "because", "unless") if words(calls[-1].get(k))}, by=w["callof"] if lang == "es" else w["chair"])
        if how in ("agreed", "own"):
            b["decision"] = {"agrees": True} if how == "agreed" else dict({"call": d["call"]}, **({"because": d["because"]} if d.get("because") else {}))
        pic = sp.picture(b, lang, today)
    head = {"open": w["open"]}.get(how) or m.get("headline") or (w["parked"] if how == "parked" else what)
    chip = {"agreed": w["decided"], "own": w["decided"], "parked": w["stat_parked"], "advice": w["advice"], "open": w["advice"]}[how].format(sp.when(d["on"], lang) if d.get("on") else "")
    tone = {"agreed": "ok", "own": "ok", "parked": "warn"}.get(how, "calm")
    lede = tally(m, w)

    # the whole exchange, with what happened between the turns
    marks = [(x["at"], 1, f'<div class="mk" data-s="{x["who"]}"><b>{E(w["moved"].format(name(x["who"]), w["side"][x["was"]], w["side"][x["to"]]))}</b><p>{E(x["because"])}</p></div>') for x in walked(m)]
    marks += [(c["at"], 2, f'<div class="mk cl" data-s="Chair"><span>{w["call"] if not n else w["newcall"]}</span><b>{E(c["call"])}</b>' + (f'<p>{E(c["because"])}</p>' if c.get("because") else "") + f'<p><strong>{w["unless"]}:</strong> {E(c["unless"])}</p></div>') for n, c in enumerate(calls)]
    if m.get("objection") and not any(t["who"] == "Chair" and m["objection"]["says"][:40].lower() in t["says"].lower() for t in m["turns"]):
        marks.append((m["objection"]["at"], 3, f'<div class="mk" data-s="Chair"><b>{w["chairobj"]}</b><p>{E(m["objection"]["says"])}</p></div>'))
    for x in (m.get("decided_before") or []) + ([d] if d else []):
        t = w["agreed"] if x.get("agrees") else w["parked"] if x.get("parked") else x["call"]
        marks.append((x["at"], 4, f'<div class="mk ds" data-s="Builder Chair"><span>{w["dec"]}</span><b>{E(t)}</b>' + (f'<p>{E(x["because"])}</p>' if x.get("because") else "") + "</div>"))
    marks += [(x["at"], 9, f'<div class="rp" data-s="{" ".join(WHO)}">{E(w["reopened"].format(sp.when(x["on"], lang), x["new"]))}</div>') for x in m.get("reopened") or []]
    marks.sort(key=lambda x: x[:2])
    o, at = [], 0
    for n in range(len(m["turns"]) + 1):
        while at < len(marks) and marks[at][0] <= n:
            o.append(marks[at][2])
            at += 1
        if n < len(m["turns"]):
            t = m["turns"][n]
            seen = {t["who"]} | ({t["to"]} if t.get("to") else set())
            face = t["who"] if t["who"] in SEATS else ""
            to = f' {w["to"].format(t["to"] if t["to"] in SEATS else w["names"][t["to"]].lower() if t["to"] == "Chair" else you)}' if t.get("to") and t["who"] == "Builder" else ""
            o.append(f'<div class="tn {t["who"]}" data-s="{" ".join(sorted(seen))}"><i aria-hidden="true">{face or w["seat"]}</i><div><b>{E(name(t["who"]) + to)}</b><p>{E(t["says"])}</p></div></div>')
    there = [s for s in ("CEO", "CFO", "CMO", "CSO", "Chair", "Builder") if any(t["who"] == s for t in m["turns"])]
    pick = f'<div class="pick noprint" id="seats" role="group" aria-label="{w["only"]}" hidden><span>{w["only"]}</span><button type="button" class="btn" aria-pressed="true" data-s="">{w["all"]}</button>' + "".join(f'<button type="button" class="btn" aria-pressed="false" data-s="{s}">{E(s if s in SEATS else w["chair"] if s == "Chair" else you)}</button>' for s in there) + "</div>"
    body = f'<h2>{w["title"]}</h2><p class="sub">{w["intro"]}{" " + w["asked"] if m.get("skipped") else ""}</p>{pick}<div class="bm">{"".join(o)}</div>'
    if m.get("first_action") or m.get("check"):
        mv = [{"do": m["first_action"], "who": m.get("owner")}] if m.get("first_action") else []
        mv += [{"do": w["check"], "why": m.get("watch") or (calls[-1]["unless"] if calls and how != "own" else ""), "by": sp.when(m["check"], lang, True)}] if m.get("check") else []
        body = f'<h2>{w["next"]}</h2>{sp.moves(mv)}' + body
    if m["facts"]:
        body += f'<h2>{w["facts"]}</h2>' + sp.table(w["fcol"], [[f["fact"], f["from"]] for f in m["facts"]])
    top = sp.hero(m.get("business") or "", w["tool"], sp.when(today, lang, True), head, lede, tone, chip, pic["html"] if pic else "", pic["key"] if pic else "")
    return sp.page(f'{w["tool"]}: {m["question"]}', f'{top}<main class="in">{body}{sp.footer(w["foot"], lang)}</main>', lang, JS_TALK, (pic["css"] if pic else "") + CSS_TALK + "@media print{body{zoom:1.08}}")


def walked(m):
    """The moves, each with the side it came from."""
    now = dict(m.get("positions") or {})
    for x in m["moves"]:
        yield dict(x, was=now[x["who"]])
        now[x["who"]] = x["to"]


CSS_LIST = """
.ix{list-style:none;margin:0;padding:10px 0 0}.ix li{position:relative;display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:10px clamp(24px,4vw,60px);padding:30px 0;border-top:1px solid var(--line);align-items:center}.ix li:first-child{border-top:0}.ix time{color:var(--ink2);font-size:15.5px}.ix h2{margin:4px 0 8px;font-size:clamp(24px,3.1vw,36px)}.ix h2 a{color:var(--ink);text-decoration:none}.ix h2 a:hover{text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:5px}.ix p{margin:0;color:var(--ink2);overflow-wrap:break-word}.ix p b{color:var(--ink);font-weight:620}.ix .ck1{margin-top:8px;font-size:15.5px;color:var(--mute)}.ix .late .ck1{color:var(--gold);font-weight:600}.ix svg{display:block;width:100%;height:auto;overflow:visible}.ix svg text{font:650 14px/1 var(--fb);fill:var(--ink)}
.ix .br{--c:var(--gold)}.ix .br h2{color:var(--gold);font-size:24px}.sr{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin:8px 0 0;color:var(--ink2)}.sr input{font:500 18px/1.2 var(--fb);flex:1 1 260px;max-width:460px;min-height:50px;border-radius:99px;border:1px solid var(--line);background:var(--field);color:var(--ink);padding:0 22px}
@media screen and (max-width:700px){.ix li{grid-template-columns:minmax(0,1fr);padding:24px 0}.ix li>svg{max-width:340px}}
@media print{.ix li{padding:8px 0;break-inside:avoid;grid-template-columns:minmax(0,1.7fr) minmax(0,1fr)}.ix h2{font-size:12pt;margin:1px 0 2px}.ix .ck1,.ix time{font-size:8pt;margin:0}.ix li[hidden]{display:grid!important}}
"""
JS_LIST = """{const s=document.getElementById('find');if(s){const f=t=>t.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,''),L=[...document.querySelectorAll('.ix li')],n=document.getElementById('none');s.closest('.sr').hidden=false;s.oninput=()=>{const q=f(s.value).split(/\\s+/).filter(Boolean);let c=0;L.forEach(l=>{l.hidden=!q.every(w=>f(l.textContent).includes(w));c+=!l.hidden});n.hidden=c>0}}}
"""


def lights(m, E):
    """The board as it stood at the end, small."""
    _, now = stands(m)
    if not now:
        return "<span></span>"
    g = {s: [k for k in SEATS if now.get(k) == s] for s in SIDES}
    lean = max(-8, min(8, (len(g["against"]) - len(g["for"])) * 5))
    o = [f'<svg viewBox="0 0 440 130" aria-hidden="true"><g transform="rotate({lean} 220 92)"><path d="M30 92H220" stroke="var(--mint)" stroke-width="5" stroke-linecap="round"/><path d="M220 92H410" stroke="var(--red)" stroke-width="5" stroke-linecap="round"/>']
    up = lambda x, y, k, c, dash="": f'<g transform="rotate({-lean if not dash else 0} {x} {y})"><circle cx="{x}" cy="{y}" r="22" style="fill:color-mix(in srgb,var({c}) 24%,var(--bg));stroke:var({c})" stroke-width="2.5"{dash}/><text x="{x}" y="{y + 5}" text-anchor="middle">{k}</text></g>'
    o += [up(46 + 50 * j, 66, k, "--mint") for j, k in enumerate(g["for"])] + [up(394 - 50 * j, 66, k, "--red") for j, k in enumerate(g["against"])]
    o.append(f'</g><path d="M220 95L236 126H204Z" style="fill:var(--ink2)" fill-opacity=".35"/>')
    o += [up(220 + (j - (len(g["depends"]) - 1) / 2) * 50, 28, k, "--gold", ' stroke-dasharray="4 4"') for j, k in enumerate(g["depends"])]
    return "".join(o) + "</svg>"


def short(m, what, how):
    """The one line for the list: the headline says what stands, and the full words are on the meeting's page."""
    return what if how == "parked" else (m.get("headline") or what) if what else ""


def index_page(rows, sp, today):
    good = [m for _, m, _ in rows if m]
    lang = good[0]["language"] if good else "en"
    w, E = SAY[lang], sp.E
    due = [m for m in good if m.get("check") and day(m["check"]) <= today and outcome(m)[1] != "open"]
    made = [m for m in good if outcome(m)[1] in ("agreed", "own")]
    head = w["h0"] if not good else (w["h1"].format(w["one"] if len(made) == 1 else w["many"].format(len(made)))) + (" " + w["due"].format(w["d1"] if len(due) == 1 else w["dn"].format(len(due))) if due else "")
    head = head[:1].upper() + head[1:]
    li = []
    for p, m, wrong in rows:
        if not m:
            li.append(f'<li class="br"><div><time>{p.stem[:10]}</time><h2>{w["damaged"]}</h2><p>{E(p.name)}. {w["dtext"]}</p></div></li>')
            continue
        what, how = outcome(m)
        late = m in due
        chk = (w["late"] if late else w["chk"]).format(sp.when(m["check"], lang, True)) if m.get("check") else w["nochk"]
        li.append(f'<li class="{"late" if late else ""}"><div><time datetime="{m["date"]}">{sp.when(m["date"], lang, True)}</time><h2><a href="{quote(p.stem)}.html">{E(m["question"])}</a></h2><p><b>{w["st"][how]}{":" if what else "."}</b> {E(short(m, what, how))}</p><p class="ck1">{chk}</p></div>{lights(m, E)}</li>')
    find_ = f'<div class="sr noprint" hidden><label for="find">{w["find"]}</label><input id="find" type="search" autocomplete="off"></div><p id="none" hidden>{w["none"]}</p>' if len(rows) > 3 else ""
    biz = next((m["business"] for m in good if m.get("business")), "")
    top = sp.hero(biz, w["index"], sp.when(today, lang, True), head, "", "warn" if due else "calm", "", f'{find_}<ol class="ix">{"".join(li)}</ol>', w["key"] if good else "")
    return sp.page(w["index"], f'{top}<main class="in">{sp.footer(w["foot"], lang)}</main>', lang, JS_LIST, CSS_LIST)


def put(p, text):
    tmp = p.with_name("." + p.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, p)


# ------------------------------------------------------------------------------------------------ commands
def save(a):
    d = folder(a, make=True)
    try:
        u = json.loads(sys.stdin.read() if a.update == "-" else Path(a.update).read_text(encoding="utf-8-sig"))
    except OSError:
        raise Stop(f"There is no file at {a.update}.") from None
    except ValueError as e:
        raise Stop(f"The update is not valid JSON near line {getattr(e, 'lineno', 0)}: {getattr(e, 'msg', e)}. Nothing was saved.") from None
    if not isinstance(u, dict):
        raise Stop("The update must hold one object: { ... }. Nothing was saved.")
    if a.to:
        p = find(d, a.to)
        m = merge(read(p), u)
    else:
        m = merge({"question": u.get("question"), "date": u.get("date") or date.today().isoformat(), "language": "en", "facts": [], "turns": [], "moves": []}, dict(u))
        p = None
    wrong = problems(m)
    if wrong:
        print("\n".join("FIX   " + x for x in wrong) + "\nNothing was saved.")
        return 1
    if not p:                              # two meetings on one day, even on one question, are two files
        stem = f'{m["date"]} {slug(m.get("short_name") or m["question"])}'
        p = next(q for q in (d / (stem + ("" if n == 1 else f"-{n}") + ".json") for n in range(1, 999)) if not q.exists())
    write(p, m)
    print(f"Saved: {p}  ({len(m['turns'])} turns)")
    return 0


def said(v):
    """Every word in a meeting, without the names of its fields."""
    return v if isinstance(v, str) else " ".join(said(x) for x in (v.values() if isinstance(v, dict) else v)) if isinstance(v, (dict, list)) else ""


def list_(a):
    d = folder(a)
    want = re.findall(r"\w+", fold(" ".join(a.words)))
    rows = [(p, m, x) for p, m, x in meetings(d) if not want or not m or all(w in fold(said(m)) for w in want)]
    good = [r for r in rows if r[1]]
    for p, m, wrong in rows:
        if not m:
            print(f"DAMAGED  {wrong}")
            continue
        what, how = outcome(m)
        print(f"{m['date']}  {m['question']}\n    {how}: {what or 'nothing decided'}\n    check: {m.get('check') or 'no date'}   file: {p.name}")
    if not good:
        print("No meeting mentions that." if want else "No board minutes here yet.")
    return 0


def show(a):
    p = find(folder(a), a.meeting)
    m = read(p)
    start, now = stands(m)
    calls = m.get("calls") or []
    print(f"{p.name}\nQuestion: {m['question']}\nDate: {m['date']}   Language: {m['language']}")
    for s in now:
        print(f"{s}: {now[s]}" + (f" (began {start[s]}; moved because: {[x['because'] for x in m['moves'] if x['who'] == s][-1]})" if start[s] != now[s] else ""))
    if calls:
        print(f"Call: {calls[-1]['call']}\nWould change it: {calls[-1]['unless']}")
    what, how = outcome(m)
    print(f"Decision: {how}: {what}\nFirst action: {m.get('first_action') or 'none'}   Owner: {m.get('owner') or 'none'}   Check: {m.get('check') or 'none'}   Look again if: {m.get('watch') or 'as above'}")
    for f in m["facts"]:
        print(f"Fact: {f['fact']}  [{f['from']}]")
    for t in m["turns"][-a.last:]:
        print(f"{t['who']}{' to ' + t['to'] if t.get('to') else ''}: {t['says']}")
    return 0


def page(a):
    d, sp = folder(a, make=True), the_page()
    only = find(d, a.meeting) if a.meeting else None
    rows = meetings(d)
    bad = 0
    for p, m, wrong in rows:
        if only and p != only:
            continue
        if not m:
            print("DAMAGED  " + wrong)
            bad += 1
            continue
        put(p.with_suffix(".html"), meeting_page(m, sp))
        print(f"Page made: {p.with_suffix('.html')}")
    for p, m, _ in rows:                   # the index links only to pages that are there
        if m and not p.with_suffix(".html").exists():
            put(p.with_suffix(".html"), meeting_page(m, sp))
    put(d / "Board_Minutes.html", index_page(rows, sp, day(a.today) if a.today else date.today()))
    print(f"Page made: {d / 'Board_Minutes.html'}")
    return 1 if bad and only else 0


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default="Boardroom")
    sub = ap.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("save")
    q.add_argument("update")
    q.add_argument("--to")
    sub.add_parser("list").add_argument("words", nargs="*")
    q = sub.add_parser("show")
    q.add_argument("meeting")
    q.add_argument("--last", type=int, default=6)
    q = sub.add_parser("page")
    q.add_argument("meeting", nargs="?")
    q.add_argument("--today", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    try:
        return {"save": save, "list": list_, "show": show, "page": page}[a.cmd](a)
    except Stop as e:
        print(f"STOP  {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
