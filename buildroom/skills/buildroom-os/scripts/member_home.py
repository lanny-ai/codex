#!/usr/bin/env python3
"""Member-owned resume and weekly review. Run from one business folder. No network."""
import argparse
from datetime import date, timedelta
from html import escape
import json
import os
from pathlib import Path

# BEGIN vault policy
"""Embedded in standalone helpers by sync-vault.py. Keep these functions dependency-free."""
import re
from pathlib import Path

SETTING = re.compile(r"^\s*(?:[-*]\s*)?\**\s*(sessions may read my notes|never read|session notes)\s*\**\s*:\s*\**\s*(.*?)\s*$", re.I)


def settings(root):
    out = {"read": "ask", "never": [], "notes": None}
    rules = root / "VAULT.md"
    closed = {"read": "never", "never": [], "notes": "off"}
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
    """Recheck ancestors on reuse, including when the chosen source is a subfolder."""
    import os
    p = Path(os.path.abspath(path))
    for parent in reversed([p, *p.parents]):
        if parent.is_symlink():
            return True
        if not parent.is_dir():
            continue
        rule = parent / "VAULT.md"
        if not rule.exists() and not rule.is_symlink():
            continue
        policy = settings(parent)
        if not work and ((writing and policy["notes"] == "off") or (not writing and policy["read"] == "never")):
            return True
        rel = p.relative_to(parent).as_posix().casefold()
        for item in policy["never"]:
            name = item.casefold()
            if name in rel.split("/") or rel == name or rel.startswith(name + "/"):
                return True
    return p.is_file() and p.stat().st_nlink > 1
# END vault policy
import re
import tempfile
from urllib.parse import quote

BUSINESS = "BUILDROOM_BUSINESS_FILE.md"
HOME = ".buildroom"
STATES = ("draft", "ready", "used", "blocked", "parked", "finished")


def local(root, name):
    p = Path(name)
    if not p.parts or p.is_absolute() or ".." in p.parts:
        raise ValueError("Use a path inside this business folder.")
    here = root
    for part in p.parts:
        here = here / part
        if here.is_symlink():
            raise ValueError("Choose the original file, not a linked path.")
    if vault_blocked(here, work=True):
        raise ValueError("This work path is off limits.")
    if here.is_file() and here.stat().st_nlink > 1:
        raise ValueError("Linked copies are not supported.")
    return here


def write(path, data):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def encode(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode()


def load(root):
    path = local(root, HOME + "/work.json")
    if not path.exists():
        return {"version": 1, "active": None, "items": {}, "events": []}
    state = json.loads(path.read_text(encoding="utf8"))
    if state.get("version") != 1 or not isinstance(state.get("items"), dict) or not isinstance(state.get("events"), list):
        raise ValueError("Unrecognized work file. Keep it and restore the last good copy.")
    return state


def save_event(root, state, name, status, next_step, decision="", result="", switch=False, today=None):
    artifact = local(root, name)
    if not artifact.is_file() or artifact.suffix.lower() not in {".md", ".txt", ".html", ".pdf", ".docx", ".pptx", ".csv"}:
        raise ValueError("Choose an existing deliverable in the business folder.")
    name = artifact.relative_to(root).as_posix()
    if name == BUSINESS or any(x.startswith(".") for x in Path(name).parts):
        raise ValueError("Choose a member deliverable, not a settings file.")
    if not next_step.strip() or status not in STATES:
        raise ValueError("Name the next decision and a valid stage.")
    current = state["active"]
    if current and current != name and status not in ("parked", "finished") and not switch:
        raise ValueError("Ask before switching the active task. Other work stays saved.")
    if result and status not in ("used", "finished"):
        raise ValueError("Only record a result after the owner confirms use.")
    old = state["items"].get(name, {})
    event = dict(file=name, status=status, next=next_step, decision=decision or old.get("decision",""),
                 result=result, date=(today or date.today()).isoformat())
    if state["events"] and state["events"][-1] == event:
        return
    state["items"][name] = event
    state["events"].append(event)
    if status not in ("parked", "finished"):
        state["active"] = name
    elif current == name:
        state["active"] = None
    path = local(root, HOME + "/work.json")
    if path.exists():
        write(local(root, HOME + "/previous.json"), path.read_bytes())
    write(path, encode(state))


def weekly(state, today=None):
    end = today or date.today()
    start = end - timedelta(days=6)
    events = [e for e in state["events"] if start <= date.fromisoformat(e["date"]) <= end]
    # Count distinct deliverables. Finished alone does not imply actual use.
    return {"from": start.isoformat(), "through": end.isoformat(),
            "worked_on": len({e["file"] for e in events}),
            "used": len({e["file"] for e in events if e["status"] == "used" or e["result"]}),
            "results": [e["result"] for e in events if e["result"]],
            "blocked": [k for k,e in state["items"].items() if e["status"] == "blocked"]}


def recommendation(root, state, es=False):
    active = state["active"]
    if active:
        e = state["items"][active]
        if not local(root, active).is_file():
            return "Busca la copia actual antes de continuar." if es else "Find the current copy before continuing. Your saved decision is still here."
        return e["next"]
    run = local(root, "autopilot/run.json")
    if run.exists():
        data = json.loads(run.read_text(encoding="utf8"))
        if any(s.get("status")=="pending" for s in data.get("steps", [])):
            return "Revisa dónde se detuvo Autopilot." if es else "Check where Autopilot paused before resuming."
        gaps = {}
        for step in data.get("steps", []):
            for gap in dict.fromkeys(step.get("gaps",[])):
                gaps[gap] = gaps.get(gap,0) + 1
        if gaps:
            gap = max(gaps, key=gaps.get)
            return (f"Una decisión para {gaps[gap]} borradores · " if es else f"One decision for {gaps[gap]} drafts · ") + gap
    bf = local(root, BUSINESS)
    if not bf.is_file():
        return "Soy nuevo aquí. Ayúdame a empezar." if es else "I'm new here. Help me get started."
    return "¿En qué debería trabajar ahora?" if es else "What should I work on next?"


def render(root, state, es=False):
    def t(en, spanish):
        return spanish if es else en
    def link(name):
        if not local(root, name).is_file():
            return escape(name) + t(" (missing)", " (no encontrado)")
        return f'<a href="../{quote(name, safe="/")}">{escape(Path(name).name)}</a>'
    bf = local(root, BUSINESS)
    business = re.search(r"^\*\*Business:\*\*[ \t]*(.+)$", bf.read_text(encoding="utf8"), re.M) if bf.is_file() else None
    name = business[1].strip() if business and not business[1].startswith("[") else t("Your business","Tu negocio")
    active = state["active"]
    current = state["items"].get(active,{})
    w = weekly(state)
    stages = dict(zip(STATES, ("borrador","listo","usado","bloqueado","en pausa","terminado") if es else STATES))
    rows = "".join(f'<li>{link(k)} <span>{stages[e["status"]]} · {escape(e["date"])}</span></li>' for k,e in reversed(list(state["items"].items())))
    findings = "".join("<li>"+escape(r)+"</li>" for r in w["results"])
    phrase = t("Continue my work","Continúa mi trabajo") if active else recommendation(root,state,es)
    body = f"""<!doctype html><html lang="{t('en','es')}"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>{escape(name)} · Build Room OS</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f3f5f7;color:#142338;font:18px/1.55 system-ui;overflow-wrap:anywhere}}
main{{max-width:820px;margin:auto;padding:24px 16px}}header{{display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;font-weight:700}}
article,section{{border-radius:20px;margin-top:22px;padding:clamp(18px,5vw,36px);background:white}}
article{{background:#112840;color:#fff}}article a,article b{{color:#ffd78b}}a{{color:#006d61}}a:focus{{outline:3px solid #ef8414}}
h1,h2{{line-height:1.18;margin:14px 0}}h1{{font-size:clamp(26px,5vw,40px)}}li{{padding:8px 0}}span{{color:#506076;font-size:16px}}
ul{{padding-left:20px}}small{{font-size:15px}}summary{{cursor:pointer;font-weight:700}}
</style><main><header>BUILD ROOM OS <span>{escape(name)}</span></header>
<article><b>{t('Your next decision','Tu próxima decisión')}</b>
<h1>{escape(recommendation(root,state,es))}</h1>
{link(active) if active else ''}
<p>{escape(current.get('decision',''))}</p>
<small>{t('Say in your app','Di en tu aplicación')} · {escape(phrase)}</small></article>
<section><h2>{t('Last seven days','Últimos siete días')}</h2>
{t('Worked on','En curso')} · {w['worked_on']} &nbsp; {t('Confirmed used','Usos confirmados')} · {w['used']} &nbsp; {t('Currently blocked','Bloqueados ahora')} · {len(w['blocked'])}
<ul>{findings}</ul>
{t('What worked? What got in the way? Say “Review my week”.','¿Qué funcionó? ¿Qué te impidió avanzar? Di «Revisa mi semana».')}</section>
<section><details open><summary>{t('Your work','Tu trabajo')} ({len(state['items'])})</summary><ul>{rows}</ul></details>
<small>{t('Private local snapshot','Resumen local privado')} · {date.today()}</small></section></main></html>"""
    write(local(root, HOME + "/Home.html"), body.encode())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=("show","record","week"))
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--lang", choices=("en","es"), default="en")
    ap.add_argument("--file")
    ap.add_argument("--status", choices=STATES)
    ap.add_argument("--next")
    ap.add_argument("--decision", default="")
    ap.add_argument("--result", default="")
    ap.add_argument("--switch", action="store_true")
    a = ap.parse_args()
    root = a.root.resolve(strict=True)
    state = load(root)
    if a.action == "record":
        if not (a.file and a.status and a.next):
            ap.error("record needs --file, --status and --next")
        save_event(root,state,a.file,a.status,a.next,a.decision,a.result,a.switch)
    render(root,state,a.lang=="es")
    print(json.dumps(weekly(state) if a.action=="week" else {
        "home": ".buildroom/Home.html", "active": state["active"],
        "last": state["items"].get(state["active"]), "next": recommendation(root,state,a.lang=="es")},ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"Stopped. Check the saved work before continuing. {error}")
