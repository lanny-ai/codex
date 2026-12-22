#!/usr/bin/env python3
"""Where a member left off, and what got used. Kept in their own folder, in .buildroom/. Nothing goes online.

Run from the folder that holds the Business File:
  my_work.py show [--lang es]     one answer to "where was I?", from every place that keeps one. Writes nothing.
  my_work.py save --file F --stage draft|ready|blocked|parked|finished --next "..." [--decided "..."]
        --words FILE in place of --next, --decided and --result: {"next": "...", "decided": "...", "result": "..."}. Use it
        whenever the words hold a quote, an apostrophe or a dollar sign, which a terminal would change.
  my_work.py used --file F [--on YYYY-MM-DD] [--result "..."] [--next "..."]
        only when the member says they used it. Approving a draft is not using it.
  my_work.py moved --file OLD --to NEW
  my_work.py week [--lang es]     the last seven days: worked on, used, waiting, blocked. Writes nothing.
  my_work.py page [--lang es]     My_Work.html, the same on one page

Who keeps what, so no two places hold the same bookmark:
  .buildroom/work.json              a piece of work, its next step, and whether it was used (this script)
  <project>/continuity/STATE.md     the next step of a long project (the Continuity System)
  autopilot/run.json                how far an Autopilot run got (Autopilot)
  command-day/                      the plan for a day and what got done in it (Command Day)
  Business File, Session Log        what each session made, and its "Next:" (every session)
show reads them all and gives the newest one that is unfinished. It names the others in a line each. Standard library only.
"""
import argparse, html, json, os, re, sys, tempfile
from datetime import date, datetime, timedelta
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

BF, HOME, PAGE = "BUILDROOM_BUSINESS_FILE.md", ".buildroom", "My_Work.html"
WORK, BEFORE = HOME + "/work.json", HOME + "/work-before.json"
STAGES = ("draft", "ready", "used", "blocked", "parked", "finished")
OPEN = ("draft", "ready", "used", "blocked")
OLD_DAYS = 45
STATES = ("continuity/STATE.md", "claude/STATE.md", "codex/STATE.md")  # one tool, or two tools on one project
PRIVATE = re.compile(r"(^|/)\.|(^|[/_. -])(passwords?|credentials?|api[_ -]?keys?)([/_. -]|$)|\.(key|pem|env)$", re.I)

SAY = {
    "en": {"draft": "Do you want to finish that next step now, or has the plan changed?",
           "ready": "This was ready to use. Did you use it?",
           "used": "You used this. What happened?",
           "used_next": "You used this. Shall we do the next step now?",
           "blocked": "This was stuck. Is it still in the way?",
           "project": "Do you want to carry on with this project now?",
           "autopilot": "Autopilot stopped part-way. Do you want it to carry on?",
           "gap": "{n} of your drafts are waiting for this same thing from you. Do you have it?",
           "log": "Do you want to do that next step now?",
           "old": "That was a while ago. Does it still matter to you?",
           "missing": "I cannot find that file where it was. Did you move it, rename it or delete it?",
           "nothing": "Nothing is marked unfinished. What would you like to finish?",
           "unknown": "I have nothing written down for these seven days. That means I do not know, not that nothing happened. What did you finish or use?",
           "week_used": "Which of these did you actually use this week, if any?",
           "week_done": "What got in the way of the rest?",
           "week_clear": "What is the one thing you want to put to use next week?"},
    "es": {"draft": "¿Quieres terminar ese siguiente paso ahora, o cambió el plan?",
           "ready": "Esto quedó listo para usarse. ¿Ya lo usaste?",
           "used": "Ya usaste esto. ¿Qué pasó?",
           "used_next": "Ya usaste esto. ¿Hacemos ahora el siguiente paso?",
           "blocked": "Esto estaba atorado. ¿Todavía lo está?",
           "project": "¿Quieres seguir con este proyecto ahora?",
           "autopilot": "Autopilot se quedó a medias. ¿Quieres que continúe?",
           "gap": "{n} de tus borradores esperan esto mismo de ti. ¿Lo tienes?",
           "log": "¿Quieres dar ese siguiente paso ahora?",
           "old": "Eso fue hace tiempo. ¿Todavía te importa?",
           "missing": "No encuentro ese archivo donde estaba. ¿Lo moviste, le cambiaste el nombre o lo borraste?",
           "nothing": "No hay nada marcado como pendiente. ¿Qué te gustaría terminar?",
           "unknown": "No tengo nada anotado de estos siete días. Eso quiere decir que no lo sé, no que no pasó nada. ¿Qué terminaste o usaste?",
           "week_used": "¿Cuáles de estos usaste de verdad esta semana, si usaste alguno?",
           "week_done": "¿Qué se interpuso con lo demás?",
           "week_clear": "¿Qué es lo que quieres poner en uso la próxima semana?"}}


def day(text):
    try:
        return date.fromisoformat(str(text)[:10])
    except ValueError:
        return None


def rel(root, name):
    """A path as it is kept: forward slashes, inside this folder, whatever computer wrote it."""
    raw = str(name).strip().replace("\\", "/")
    if os.path.isabs(raw) or re.match(r"^[A-Za-z]:", raw):
        try:
            raw = Path(os.path.realpath(raw)).relative_to(root).as_posix()
        except ValueError:
            raise ValueError("Choose a file inside this folder.")
    parts = [p for p in raw.split("/") if p not in ("", ".")]
    if not parts or ".." in parts:
        raise ValueError("Choose a file inside this folder.")
    return "/".join(parts)


def place(root, name):
    """Where that is on disk. Never through a shortcut, and never anywhere VAULT.md puts off limits."""
    here = root
    for part in name.split("/"):
        here = here / part
        if here.is_symlink():
            raise ValueError(f"{name} is a shortcut. Use the file it leads to.")
    if vault_blocked(here, work=True):
        raise ValueError(f"{name} is off limits in VAULT.md.")
    return here


def text_of(root, name):
    """A file's words, or None. A file that is missing, closed or unreadable is never an error here: it is just not known."""
    try:
        p = place(root, name)
        return p.read_text(encoding="utf-8-sig") if p.is_file() and p.stat().st_size < 4_000_000 else None
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------- the saved place
def sound(state):
    return (isinstance(state, dict) and state.get("version") == 1 and isinstance(state.get("items"), dict)
            and all(isinstance(e, dict) and e.get("stage") in STAGES and day(e.get("date")) for e in state["items"].values())
            and all(isinstance(state.get(k), list) for k in ("history", "uses"))
            and all(isinstance(e, dict) and isinstance(e.get("file"), str) and day(e.get("date")) for e in state["history"] + state["uses"]))


def load(root):
    """(state, note). A damaged file is never overwritten or guessed at: the copy from the save before it is used."""
    empty = {"version": 1, "items": {}, "history": [], "uses": []}
    note = ""
    for name in (WORK, BEFORE):
        if vault_blocked(root / HOME, work=True):
            return empty, "the saved place is off limits in VAULT.md"
        raw = text_of(root, name)
        if raw is None:
            if not (root / WORK).exists() and not (root / BEFORE).exists():
                return empty, ""
        else:
            try:
                state = json.loads(raw)
                if sound(state):
                    return state, note
                if isinstance(state, dict) and isinstance(state.get("version"), int) and state["version"] > 1:
                    raise ValueError("The saved place was written by a newer version. Get the current my_work.py before saving.")
            except json.JSONDecodeError:
                pass
        note = ("the saved place is damaged" if (root / WORK).exists() else "the saved place is missing") + (". This is from the save before it, so the newest change may be missing")
    return empty, "the saved place is damaged, and so is the copy before it. Neither file was touched. Ask the member where they were"


def write(path, data):
    path.parent.mkdir(exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def store(root, state, note):
    if vault_blocked(root / HOME, work=True) or (root / HOME).is_symlink():
        raise ValueError("The saved place cannot be used here.")
    path = root / WORK
    if note and path.exists():  # keep the damaged file for the member; never write over it
        path.rename(path.with_name("work-damaged-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".json"))
    elif path.exists():
        write(root / BEFORE, path.read_bytes())
    state["history"] = state["history"][-1000:]
    write(path, (json.dumps(state, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def known(root, state, name):
    """The name this file is already kept under. A Mac or Windows computer does not tell Drafts/ from drafts/."""
    if name in state["items"]:
        return name
    here = root / name
    for k in state["items"]:
        if k.casefold() == name.casefold() and here.exists() and (root / k).exists() and os.path.samefile(here, root / k):
            return k
    return name


def project_of(root, name):
    """The continuity bookmark of the project this file belongs to, or None."""
    parts = name.split("/")[:-1]
    for n in range(len(parts), -1, -1):
        base = "/".join(parts[:n])
        for f in STATES if (root / base / "continuity").is_dir() else ():
            if (root / base / f).is_file():
                return (base + "/" if base else "") + f
    return None


# ---------------------------------------------------------------- every place that holds a "where was I"
def from_work(state):
    items = sorted(((k, e) for k, e in state["items"].items() if e["stage"] in OPEN and not (e["stage"] == "used" and e.get("result") and not e.get("next"))),
                   key=lambda x: (x[1]["date"], x[1].get("n", 0)), reverse=True)
    return [{"kind": "work", "name": k, "stage": e["stage"], "date": e["date"], "decided": e.get("decided", ""), "next": e.get("next", ""),
             "result": e.get("result", "")} for k, e in items]


def folders(root, name):
    try:
        base = place(root, name)
        return sorted(p.name for p in base.iterdir() if p.is_dir() and not p.is_symlink() and not p.name.startswith(".")) if base.is_dir() else []
    except (OSError, ValueError):
        return []


def from_projects(root):
    out = []
    homes = [h for h in [""] + [f"projects/{p}/" for p in folders(root, "projects")[:40]] if (root / h / "continuity").is_dir()]
    for name in [h + s for h in homes for s in STATES]:
        text = text_of(root, name)
        if not text:
            continue
        when = re.search(r"Last updated:\**\s*(\d{4}-\d\d-\d\d)", text)
        step = re.search(r"^#+\s*NEXT ACTION\b[^\n]*\n+(.+?)(?=\n\s*\n|\n#|\Z)", text, re.M | re.S | re.I)
        step = " ".join(step[1].split()) if step else ""
        if step and not step.startswith("<") and not re.match(r"(none|nothing|done)\b", step, re.I):
            out.append({"kind": "project", "name": name, "date": when[1] if when else "", "next": step[:300]})
    return out


def from_autopilot(root):
    try:
        run = json.loads(text_of(root, "autopilot/run.json") or "null")
        steps = [s for s in run["steps"] if isinstance(s, dict)]
    except (ValueError, TypeError, KeyError):
        return []
    when = max([str(s.get("finished") or "") for s in steps] + [str(run.get("started") or "")])[:10]
    if any(s.get("status") == "pending" for s in steps):
        return [{"kind": "autopilot", "name": "autopilot/run.json", "date": when, "next": "Run autopilot"}]
    waits = {}
    for s in steps:
        for g in {re.sub(r"[^\w ]", "", str(g)).strip().casefold(): str(g) for g in s.get("gaps") or []}.items():
            waits.setdefault(g[0], [g[1], 0])[1] += len(s.get("outputs") or [1])
    top = max(waits.values(), key=lambda x: x[1], default=None)
    if top and top[1] > 1:
        return [{"kind": "gap", "name": "autopilot/drafts", "date": when, "next": top[0], "n": top[1]}]
    return []


def log_rows(root):
    text = text_of(root, BF) or ""
    part = re.split(r"^## 8\. Session Log[^\n]*$", text, maxsplit=1, flags=re.M)
    rows = []
    for line in (re.split(r"^## ", part[1], flags=re.M)[0] if len(part) > 1 else "").splitlines():
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        if len(cells) >= 4 and day(cells[0]):
            rows.append(cells + [""] * (6 - len(cells)))
    return sorted(rows, key=lambda r: r[0][:10])  # a stable sort: two on one day keep the order they were added


def from_log(root):
    rows = log_rows(root)
    if not rows:
        return []
    r = rows[-1]
    step = re.search(r"\b(?:Next|Siguiente|Sigue):\s*(.+)$", r[5] or r[-1], re.I)
    return [{"kind": "log", "name": r[1], "date": r[0][:10], "made": r[2], "next": step[1].strip() if step else ""}]


def find_moved(root, name):
    """Where a file of the same name is now. Names only: nothing is opened, and a folder that is off limits is not entered."""
    if vault_blocked(root):
        return []
    want, seen, out = name.split("/")[-1].casefold(), 0, []
    for here, dirs, files in os.walk(root):
        depth = len(Path(here).relative_to(root).parts)
        dirs[:] = [d for d in sorted(dirs) if depth < 5 and not d.startswith(".") and d not in ("node_modules", "backups", "answer-backups")
                   and not (Path(here) / d).is_symlink() and not vault_blocked(Path(here) / d)]
        seen += len(files)
        out += [(Path(here) / f).relative_to(root).as_posix() for f in files if f.casefold() == want]
        if seen > 20000 or len(out) >= 3:
            break
    return out[:3]


# ---------------------------------------------------------------- what the member is told
def cmd_show(root, a):
    say = SAY[a.lang]
    state, note = load(root)
    if note:
        print("LOOK  " + note)
    log = from_log(root)
    all_ = from_work(state) + from_autopilot(root) + from_projects(root) + [x for x in log if x["next"]]
    # Newest first. On the same day the member's own saved place comes first, then the order above.
    all_ = [x for _, x in sorted(enumerate(all_), key=lambda p: (-(day(p[1]["date"]) or date.min).toordinal(), p[0]))]
    if not all_:
        if log:
            print(f"LAST  {log[0]['name']}, {log[0]['date']}" + (f": {log[0]['made']}" if log[0]["made"] else ""))
        print("ASK  " + say["nothing"])
        print("THEN  Give the one next session as the navigator does." if text_of(root, BF) else "THEN  There is no Business File in this folder. Ask once where they keep it, or take them as new.")
        return
    x = all_[0]
    kind = {"work": x.get("stage", ""), "project": "project", "autopilot": "Autopilot run", "gap": f"{x.get('n')} drafts wait for the same thing", "log": "session"}[x["kind"]]
    when = next((u["date"] for u in reversed(state["uses"]) if u["file"] == x["name"]), x["date"]) if x.get("stage") == "used" else x["date"]
    print(f"LAST  {x['name']} ({kind}), {when or 'no date'}")
    if x.get("decided"):
        print("DECIDED  " + x["decided"])
    if x.get("result"):
        print("RESULT  " + x["result"])
    if x["next"]:
        print("NEXT  " + x["next"])
    ask = {"work": {"used": "used_next" if x.get("result") else "used"}.get(x.get("stage"), x.get("stage")), "log": "log"}.get(x["kind"], x["kind"])
    if x["kind"] == "work" and x["stage"] != "used" and not (root / x["name"]).is_file():
        ask = "missing"
        for f in find_moved(root, x["name"]):
            print(f'FOUND  {f} has the same name. If the member says that is it: my_work.py moved --file "{x["name"]}" --to "{f}"')
    elif (day(x["date"]) or date.today()) < date.today() - timedelta(days=OLD_DAYS):
        ask = "old"
    print("ASK  " + say[ask].format(n=x.get("n")))
    for y in all_[1:5]:
        print(f"ALSO  {y['name']}, {y['date'] or 'no date'}: {(y['next'] or y.get('stage', ''))[:120]}")


def put(root, state, name, stage, when, **more):
    old = state["items"].get(name, {})
    entry = {"stage": stage, "date": date.today().isoformat(), "n": 1 + max([e.get("n", 0) for e in state["items"].values()] or [0])}
    for k in ("next", "decided", "result"):
        entry[k] = more[k].strip() if more.get(k) is not None else old.get(k, "")
    state["items"][name] = entry
    state["history"].append({"date": when, "file": name, "stage": stage})
    return entry


def deliverable(root, state, name, gone_ok=False):
    name = rel(root, name)
    if PRIVATE.search("/" + name) or name == BF:
        raise ValueError("Choose a piece of work, not a settings file, a key or the Business File.")
    p = place(root, name)
    name = known(root, state, name)
    if not p.is_file() and not (gone_ok and name in state["items"]):
        raise ValueError(f"{name} is not in this folder. Save the work as a file first, then keep the place.")
    return name


def cmd_save(root, a):
    state, note = load(root)
    name = deliverable(root, state, a.file, gone_ok=a.stage in ("parked", "finished"))
    if a.stage == "used":
        raise ValueError("Only the member can say a piece was used. When they do: my_work.py used --file ...")
    owner = project_of(root, name)
    if owner and a.stage in OPEN:
        raise ValueError(f"This file belongs to a project that already keeps its place in {owner}. Put the next step there, so there is only one.")
    if a.stage in OPEN and not (a.next or "").strip():
        raise ValueError("Give the one next step (--next).")
    put(root, state, name, a.stage, date.today().isoformat(), next=a.next if a.stage in OPEN else "", decided=a.decided)
    store(root, state, note)
    print(f"SAVED  {name} is {a.stage}. Kept in {HOME}/ in this folder, and nowhere else")
    for y in from_work(state):
        if y["name"] != name:
            print(f"ALSO  {y['name']} is still open ({y['stage']}). If the member has dropped it, save it as parked")


def cmd_used(root, a):
    state, note = load(root)
    name = deliverable(root, state, a.file, gone_ok=True)
    when = day(a.on) if a.on else date.today()
    if not when or when > date.today():
        raise ValueError("Give the day it was used as YYYY-MM-DD, today or earlier.")
    same = next((u for u in state["uses"] if u["file"] == name and u["date"] == when.isoformat()), None)
    if same is None:
        state["uses"].append({"file": name, "date": when.isoformat(), "result": (a.result or "").strip()})
    elif a.result:
        same["result"] = a.result.strip()
    old = state["items"].get(name, {})
    owner = project_of(root, name)
    put(root, state, name, "finished" if old.get("stage") == "finished" else "used", when.isoformat(), result=a.result, next="" if owner else a.next or "")
    store(root, state, note)
    print(f"SAVED  {name} was used on {when.isoformat()}")


def cmd_moved(root, a):
    state, note = load(root)
    old = known(root, state, rel(root, a.file))
    if old not in state["items"]:
        raise ValueError(f"{old} is not a saved piece of work.")
    new = deliverable(root, state, a.to)
    if new != old and new in state["items"]:
        raise ValueError(f"{new} is already saved as its own piece of work. Park the one that is not needed.")
    state["items"][new] = state["items"].pop(old)
    for e in state["history"] + state["uses"]:
        if e["file"] == old:
            e["file"] = new
    store(root, state, note)
    print(f"SAVED  {old} is now {new}. Its history came with it")


def week_of(root, state):
    end = date.today()
    start = end - timedelta(days=6)
    inside = lambda e: start <= day(e["date"]) <= end  # noqa: E731
    uses = {}
    for u in filter(inside, state["uses"]):
        uses.setdefault(u["file"], []).append(u)
    done = []
    for i in range(7):
        try:
            plan = json.loads(text_of(root, f"command-day/days/{(start + timedelta(days=i)).isoformat()}.json") or "{}")
            tasks = [plan.get("top")] + list(plan.get("next") or []) + list(plan.get("later") or [])
            done += [" ".join(str(t["title"]).split())[:120] for t in tasks if isinstance(t, dict) and t.get("done") and t.get("title")]
        except (ValueError, TypeError, AttributeError):
            pass
    now = state["items"]
    return {"from": start, "to": end, "worked": list(dict.fromkeys(e["file"] for e in filter(inside, state["history"]))), "uses": uses,
            "ready": [k for k, e in now.items() if e["stage"] == "ready"], "blocked": [k for k, e in now.items() if e["stage"] == "blocked"],
            "done": list(dict.fromkeys(done)), "sessions": [r for r in log_rows(root) if start <= day(r[0]) <= end]}


def cmd_week(root, a):
    say = SAY[a.lang]
    state, note = load(root)
    if note:
        print("LOOK  " + note)
    w = week_of(root, state)
    print(f"WEEK  {w['from']} to {w['to']}")
    for r in w["sessions"]:
        print(f"SESSION  {r[1]}, {r[0][:10]}" + (f": {r[2]}" if r[2] else ""))
    for label, names in (("WORKED ON", w["worked"]), ("READY, NOT USED YET", w["ready"]), ("BLOCKED", w["blocked"]), ("DONE, FROM THE DAY PLANS", w["done"])):
        for n in names:
            print(f"{label}  {n}" + (f": {state['items'][n]['next']}" if label == "BLOCKED" and state["items"][n].get("next") else ""))
    for n, us in w["uses"].items():
        print(f"USED  {n}, {', '.join(u['date'] for u in us)}" + "".join(f": {u['result']}" for u in us if u.get("result")))
    if not (w["worked"] or w["uses"] or w["done"] or w["sessions"]):
        print("USED COUNT  unknown")
        print("ASK  " + say["unknown"])
        return
    print("USED COUNT  " + (str(len(w["uses"])) + ", as the member confirmed" if w["uses"] else "unknown until the member says"))
    print("ASK  " + say["week_used" if not w["uses"] else "week_done" if w["ready"] or w["blocked"] else "week_clear"])


def cmd_page(root, a):
    es, E = a.lang == "es", lambda s: html.escape(str(s), quote=True)
    t = lambda en, sp: sp if es else en  # noqa: E731
    state, note = load(root)
    w, open_ = week_of(root, state), from_work(state)
    months = "ene feb mar abr may jun jul ago sep oct nov dic".split() if es else "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    nice = lambda d: f"{day(d).day} {months[day(d).month - 1]} {day(d).year}" if es else f"{months[day(d).month - 1]} {day(d).day}, {day(d).year}"  # noqa: E731
    stage = dict(zip(STAGES, ("borrador", "listo, sin usar", "usado", "atorado", "en pausa", "terminado") if es else ("draft", "ready, not used yet", "used", "stuck", "parked", "finished")))
    def link(n):
        shown = E(n.split("/")[-1])
        return f'<a href="{E(quote(n))}">{shown}</a>' if (root / n).is_file() else f'{shown} {t("(moved or deleted)", "(movido o borrado)")}'
    first = open_[0] if open_ else None
    rows = "".join(f'<li>{link(k)}<span>{stage[e["stage"]]} · {nice(e["date"])}</span></li>' for k, e in sorted(state["items"].items(), key=lambda x: x[1]["date"], reverse=True))
    used = "".join(f'<li>{link(n)}<span>{", ".join(nice(u["date"]) for u in us)}</span>' + "".join(f"<p>{E(u['result'])}</p>" for u in us if u.get("result")) + "</li>" for n, us in w["uses"].items())
    body = f"""<!doctype html>
<html lang="{a.lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'"><title>{t("My work", "Mi trabajo")}</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f3f5f9;color:#14233a;font:18px/1.55 system-ui,sans-serif;overflow-wrap:anywhere}}main{{max-width:760px;margin:auto;padding:28px 16px}}
section{{background:#fff;border:1px solid #d8deee;border-radius:16px;padding:22px;margin-top:18px}}section.first{{background:#14233a;color:#fff}}.first a{{color:#ffd68a}}
h1{{font-size:30px;margin:0}}h2{{font-size:21px;margin:0 0 8px}}ul{{list-style:none;padding:0;margin:0}}li{{padding:10px 0;border-top:1px solid #e6eaf3}}li span{{display:block;font-size:16px;color:#4b5a73}}
li p{{margin:4px 0 0}}a{{color:#0b5cad}}a:focus-visible{{outline:3px solid #ef8414}}.big{{font-size:24px;line-height:1.3;font-weight:700;margin:8px 0}}small{{font-size:16px;color:#4b5a73}}
</style></head><body><main><h1>{t("My work", "Mi trabajo")}</h1><small>{nice(date.today().isoformat())}. {t("Kept on this computer only.", "Se guarda solo en esta computadora.")}</small>
<section class="first"><h2>{t("Where I left off", "Dónde me quedé")}</h2>{f'<p class="big">{E(first["next"] or stage[first["stage"]])}</p>{link(first["name"])}<p>{E(first["decided"])}</p>' if first else f'<p>{t("Nothing is waiting.", "No hay nada pendiente.")}</p>'}
<p>{t('To pick this up, say: “Continue my work”', 'Para retomarlo, di: “Continúa mi trabajo”')}</p></section>
<section><h2>{t("Used in the last seven days", "Usado en los últimos siete días")}</h2>{f"<ul>{used}</ul>" if used else f'<p>{t("Nothing written down. That means not known, not zero.", "Nada anotado. Eso quiere decir que no se sabe, no que sea cero.")}</p>'}</section>
<section><h2>{t("Everything saved", "Todo lo guardado")}</h2><ul>{rows}</ul></section></main></body></html>
"""
    if vault_blocked(root / PAGE, work=True) or (root / PAGE).is_symlink():
        raise ValueError("The page cannot be written here.")
    write(root / PAGE, body.encode("utf-8"))
    print(f"SAVED  {PAGE} in this folder. The member opens it by double-clicking it")


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=("show", "save", "used", "moved", "week", "page"))
    ap.add_argument("--root", type=Path, default=Path.cwd(), help="the folder that holds the Business File")
    ap.add_argument("--lang", choices=("en", "es"), default="en")
    ap.add_argument("--stage", choices=STAGES)
    ap.add_argument("--words", type=Path)
    for o in ("file", "to", "next", "decided", "result", "on"):
        ap.add_argument("--" + o)
    a = ap.parse_args()
    if a.action in ("save", "used", "moved") and not a.file or a.action == "save" and not a.stage or a.action == "moved" and not a.to:
        ap.error({"save": "save needs --file and --stage", "used": "used needs --file", "moved": "moved needs --file and --to"}[a.action])
    if a.words:
        said = json.loads(a.words.read_text(encoding="utf-8-sig"))
        if not isinstance(said, dict) or not all(k in ("next", "decided", "result") and isinstance(v, str) for k, v in said.items()):
            raise ValueError('The words file holds only "next", "decided" and "result", each as text.')
        for k, v in said.items():
            setattr(a, k, v)
    for k in ("next", "decided", "result"):
        if len(getattr(a, k) or "") > 600:
            raise ValueError(f"Keep --{k} to a line or two. The work itself stays in its own file.")
    {"show": cmd_show, "save": cmd_save, "used": cmd_used, "moved": cmd_moved, "week": cmd_week, "page": cmd_page}[a.action](a.root.resolve(strict=True), a)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as why:
        sys.exit(f"STOPPED  {why}")
