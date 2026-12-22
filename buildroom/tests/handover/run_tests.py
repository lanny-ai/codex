#!/usr/bin/env python3
"""The tools that hand over text: the page each one makes from its own fields, with blanks, and in a browser.

Usage:  python3 buildroom/tests/handover/run_tests.py
Offline. Every business here is made up. The pictures themselves are tested in tests/look; the Book Builder, Company Blueprint,
Event Launcher and Webinar Builder pages in those tools' suites. Without Node and Playwright the browser checks are skipped, and say so.
"""
import sys
sys.dont_write_bytecode = True
import atexit, base64, html, json, os, re, shutil, subprocess, tempfile, time  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "shared/look"))
import look as lk  # noqa: E402
import show_page as sp  # noqa: E402
LOOK = ROOT / "tests/look/examples"
SHOTS = Path(tempfile.mkdtemp(prefix="br-shots-"))          # the made-up screenshots, kept as text in shots.json, as files beside the page
atexit.register(shutil.rmtree, SHOTS, True)
(SHOTS / "shots").mkdir()
for _n, _b in json.loads((ROOT / "tests/look" / "shots.json").read_text(encoding="utf-8")).items():
    (SHOTS / "shots" / _n).write_bytes(base64.b64decode(_b))
sp.HERE = SHOTS
# tool: (its example page, the picture its instructions name)
PAGES = {"buildroom-finish-it": (LOOK / "cut.json", "cut"), "buildroom-build-it": (LOOK / "screens.json", "screens"), "buildroom-video-director": (LOOK / "shots.json", "shots"), "buildroom-sop-creator": (LOOK / "steps.json", "steps"),
         "buildroom-training-docs": (LOOK / "ramp.json", "ramp"), "buildroom-brainstorm": (LOOK / "board.json", "board"), "buildroom-triage": (HERE / "examples/triage.json", "spread"), "buildroom-brainstorm-capture": (HERE / "examples/capture.json", "seats"),
         "buildroom-agent-forge": (HERE / "examples/agent.json", "flow"), "buildroom-source-watcher": (HERE / "examples/watcher.json", "shift"), "buildroom-hiring-kit": (HERE / "examples/job-ad.json", "path")}
SCRIPTS = {"buildroom-continuity": "project_page.py", "buildroom-obsidian": "vault_page.py", "buildroom-book-builder": "book_page.py", "buildroom-company-blueprint": "blueprint.py page", "buildroom-event-launcher": "launch_page.py", "buildroom-webinar-builder": "webinar_plan.py page"}
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  [{str(detail)[:500]}]" if detail and not ok else ""))


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def skill(s):
    return (ROOT / "skills" / s / "SKILL.md").read_text(encoding="utf-8")


def script(name, *a, cwd=None):
    r = subprocess.run([sys.executable, "-B", str(ROOT / "skills" / name), *map(str, a)], capture_output=True, text=True, cwd=cwd)
    return r.returncode, r.stdout + r.stderr


def text_of(h):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(style|script).*?</\1>", " ", h, flags=re.S))))


def tools():
    for s, (f, pic) in PAGES.items():
        d, md = load(f), skill(s)
        fix, look = sp.check(d)
        check(f"{s}: a page with that tool's real fields is ready to build, opens on `{pic}`, and its instructions say so", not fix and not look and d["picture"]["block"] == pic and md.count("references/page-guide.md") == 1 and f"`{pic}`" in md[md.index("references/page-guide.md"):], (fix, look))
        bits = [json.loads(x) for x in re.findall(r"`(\{\"block\".*?\})`", md)]
        said = [sp.check(dict(tool="T", business="B", date="2026-12-22", headline="It works.", picture=b))[0] for b in bits]
        said = [x for xs in said for x in xs if "cannot be used" not in x]                      # the example names a screenshot that is not here
        check(f"{s}: the example in the instructions is right", not said and (pic not in sp.SPECIAL or any(b["block"] == pic for b in bits)), said)
    heads = [load(f)["headline"] for f, _ in PAGES.values()]
    check("every example's headline is a sentence of its own, under 95 characters", len(set(heads)) == len(heads) and all(len(h) < 95 for h in heads))
    for s, name in SCRIPTS.items():
        check(f"{s}: its instructions run {name} and say it needs show_page.py", name in skill(s) and "show_page.py" in skill(s))
    for s in ["buildroom-sop-creator", "buildroom-hiring-kit"]:
        h = sp.build(load(PAGES[s][0]), lk.brand("plain", name="x"))
        check(f"{s}: staff and candidates see the business, never us", "Build Room" not in h and load(PAGES[s][0])["tool"] not in h and '"for": "customer"' in skill(s))
    ad, card = json.dumps(load(HERE / "examples/job-ad.json")).lower(), load(HERE / "examples/scorecard.json")
    check("Hiring Kit: nothing private is in the ad, and the scorecard says who it is for", not any(w in ad for w in ("scorecard", "red flag", "cut if", "rubric")) and "Never show a candidate" in card["status"] and not sp.check(card)[0] and card["picture"]["block"] == "stack")


def blanks():
    b = lambda pic, *secs, **k: dict({"tool": "T", "business": "B", "date": "2026-12-22", "headline": "It works.", "picture": pic, "sections": list(secs)}, **k)
    cases = {"Finish It, before anything works": (b({"block": "cut", "items": [{"name": "One thing", "ship": True}]}), ["0 of 1 work"]), "Build It, one phone screen": (b({"block": "screens", "screens": [{"file": "shots/phone.png", "name": "Home", "device": "phone"}]}), ["Home"]),
             "Video Director, a shot with no words yet": (b({"block": "shots", "shots": [{"framing": "wide"}]}, {"block": "shots", "film": True, "title": "Film", "shots": [{"framing": "wide"}]}), ["Nothing to say in this shot"]),
             "Triage, a call nobody would make": (b({"block": "spread", "most": 3, "questions": ["Close", "Worth"], "ideas": [{"name": "a", "scores": [None, None]}, {"name": "b", "scores": [1, None], "pick": True}]}), ["0 of 0", "1 of 3"]),
             "SOP Creator, steps with no tool or owner": (b({"block": "steps", "phases": [{"name": "Do it", "steps": [{"do": "Open the door"}]}]}), ["Open the door"]), "Training Docs, no days yet": (b({"block": "ramp", "rows": [{"name": "Invoices"}]}), ["No day set yet"]),
             "Brainstorm Capture, a job nobody took": (b({"block": "seats", "one": "job", "many": "jobs", "seats": [{"name": "Call the vet"}, {"name": "Film", "who": "Ana"}]}), ["Open", "1 of 2 jobs"]), "Event Launcher, one part": (b({"block": "clock", "start": "9:00", "parts": [{"min": 30, "name": "Talk"}]}), ["9:00 am", "9:30 am"])}
    for name, (d, want) in cases.items():
        fix, _ = sp.check(d)
        t = text_of(sp.build(d)) if not fix else ""
        check(f"blanks: {name}", not fix and all(w in t for w in want), fix or want)


def continuity(w):
    P, s = w / "project", "buildroom-continuity/scripts/project_page.py"
    shutil.copytree(HERE / "fixtures/project", P)
    before = {f.name: f.read_bytes() for f in (P / "continuity").iterdir()}
    rc, out = script(s, P, "--today", "2026-12-22")
    page = P / "continuity/Where It Stands.html"
    h = page.read_text("utf-8") if page.is_file() else ""
    t = text_of(h)
    check("Continuity: the headline is the literal next action, and the page is read from the three files", rc == 0 and "Next: send the seven bread recipes to Aunt Lou for her second test." in t and "Brown butter pear cake passed" in t and "Whose hands are in the photos, yours or Marta's?" in t and "8 by 10, which cost $2.10 more a copy." in t, out)
    check("Continuity: the phase named in the files is the one that is lit", 'class="f lit" style="--c:var(--mint)"' in h or "1 · Done" in t and "2 · Done" not in t, t[:600])
    check("Continuity: none of the three files is touched", all((P / "continuity" / n).read_bytes() == b for n, b in before.items()))
    rc, out = script(s, P, "--today", "2027-03-01", "--language", "es")
    check("Continuity: an old bookmark says so, in Spanish too", rc == 1 and "already there" in out or "Actualizado hace 71 días" in text_of(page.read_text("utf-8")), out)
    page.unlink()
    rc, out = script(s, P, "--today", "2027-03-01", "--language", "es")
    check("Continuity: Spanish", rc == 0 and "Actualizado hace 71 días" in page.read_text("utf-8") and "Esperando tu respuesta" in page.read_text("utf-8"), out)
    page.write_text("<title>My own page</title>")
    rc, out = script(s, P)
    check("Continuity: a file of that name it did not make is left alone", rc == 1 and page.read_text() == "<title>My own page</title>" and "Traceback" not in out, out)
    page.unlink()
    for n in ("PROJECT.md", "STATE.md", "DECISIONS.md"):
        shutil.copy(ROOT / "skills/buildroom-continuity/references" / (n[:-3].lower() + "-template.md"), P / "continuity" / n)
    rc, out = script(s, P, "--today", "2026-12-22")
    t = text_of(page.read_text("utf-8")) if page.is_file() else ""
    check("Continuity: the blank templates make a page that says what is missing, with none of their placeholders on it", rc == 0 and "The next step is not written down yet." in t and "No date on this" in t and "<" not in t and "Decisions on record" not in t, out + t[:500])
    (P / "continuity/STATE.md").write_text("# STATE: x\n\nLast updated: 2026-12-20\n\n## Current focus\nPolish\n\n## NEXT ACTION\nCall <script>alert(1)</script> & co.\n\n## Blockers and open questions\n- None\n")
    (P / "continuity/PROJECT.md").write_text("# PROJECT: x\n\n## Phases\n1. Dig: a\n2. Build: b\n")
    rc, out = script(s, P)
    h = page.read_text("utf-8")
    check("Continuity: when the files do not say the phase, nothing is lit and it asks; markup in a file is only words; None is no blocker", rc == 0 and "does not say" not in out and "LOOK" in out and "<script>alert" not in h and "Waiting on you" not in h and "Done" not in text_of(h).split("Dig")[0][-60:], out)
    (P / "continuity/STATE.md").unlink()
    for n in ("claude", "codex"):
        (P / n).mkdir()
        (P / n / "STATE.md").write_text(f"# STATE: x\n\nLast updated: 2026-12-{18 if n == 'claude' else 21}\n\n## NEXT ACTION\nThe {n} step.\n")
    rc, out = script(s, P)
    t = text_of(page.read_text("utf-8"))
    check("Continuity: two tools on one project, the one that worked last leads and both are shown", rc == 0 and "Next: the codex step." in t and "The claude step." in t, out)
    rc, out = script(s, w / "nowhere")
    check("Continuity: no project there is said plainly", rc == 1 and "STOP" in out and "Traceback" not in out, out)
    v = w / "closed"
    shutil.copytree(HERE / "fixtures/project", v / "secret")
    (v / "VAULT.md").write_text("Never read: secret\n")
    rc, out = script(s, v / "secret")
    check("Continuity: a project in a folder VAULT.md closes is not read", rc == 1 and "off limits" in out and not (v / "secret/continuity/Where It Stands.html").exists(), out)


def vault(w):
    V, s = w / "vault", "buildroom-obsidian/scripts/vault_page.py"
    for f, n in (("knowledge", 12), ("meetings", 7), ("journal", 5), (".obsidian", 1), ("backups", 3)):
        (V / f).mkdir(parents=True)
        for i in range(n):
            (V / f / f"{f} zebra {i}.md").write_text(f"The secret word is pelican. [[knowledge zebra {(i + 1) % 12}]] [[nowhere]]")
    old = time.time() - 86400 * 200
    os.utime(V / "knowledge/knowledge zebra 0.md", (old, old))
    (V / "loose.md").write_text("[[knowledge zebra 1|x]]")
    (V / "VAULT.md").write_text("Sessions may read my notes: ask\nNever read: journal\nSession notes: on\n")
    if hasattr(os, "symlink"):
        os.symlink(V / "journal", V / "door")
        os.symlink(V / "journal/journal zebra 1.md", V / "knowledge/side.md")
    before = {p: p.read_bytes() for p in V.rglob("*.md") if not p.is_symlink()}
    rc, out = script(s, V)
    page = V / "Your Second Brain.html"
    h = page.read_text("utf-8") if page.is_file() else ""
    check("Second Brain: one light for each note, none for what is off limits, in a shortcut, or not a note", rc == 0 and "20 notes, 19 changed in 30 days, none opened" in out and h.count('<circle class="lit"') == 38 and h.count('<circle class="dim"') == 2 and "journal" not in h and "backups" not in h, (out, h.count('<circle class="lit"')))
    check("Second Brain: no note's name or words reach the page, and it says none was opened", "zebra" not in h and "pelican" not in h and "loose" not in h and "No note was opened" in h and "ln3\" d" not in h)
    rc, out = script(s, V, "--links")
    h = page.read_text("utf-8")
    check("Second Brain: links are drawn only when asked for, and still no words", rc == 0 and h.count('class="ln3" d') == 2 * 20 and "19 links" in out or "20 links" in out and "pelican" not in h and "zebra" not in h, out)
    check("Second Brain: every note is left as it was", all(p.read_bytes() == b for p, b in before.items()))
    (V / "VAULT.md").write_text("Sessions may read my notes: never\n")
    page.unlink()
    rc, out = script(s, V)
    check("Second Brain: when notes are closed it stops, and counts nothing", rc == 1 and not page.exists() and "no note was counted" in out, out)
    (V / "VAULT.md").write_text("Sessions may read my notes: always\nSession notes: off\n")
    rc, out = script(s, V)
    check("Second Brain: with session notes off nothing is written in the vault, and a page elsewhere still works", rc == 1 and not page.exists() and "--out" in out and script(s, V, "--out", w / "away.html")[0] == 0 and (w / "away.html").exists(), out)
    (V / "VAULT.md").write_text("Never read: ../x\n")
    check("Second Brain: rules it cannot read close the vault", script(s, V)[0] == 1 and not page.exists())
    (V / "VAULT.md").unlink()
    (w / "x.json").write_text(json.dumps({"sections": [{"block": "moves", "title": "It crushed this", "moves": [{"do": "Found the promise"}]}], "note": 1}))
    rc, out = script(s, V, "--with", w / "x.json")
    check("Second Brain: a wrong field in the added sections is named", rc == 1 and "It also has: note" in out, out)
    E = w / "empty"
    E.mkdir()
    rc, out = script(s, E, "--language", "es")
    check("Second Brain: an empty vault is a page too, in Spanish", rc == 0 and "Le falta su primera nota" in (E / "Your Second Brain.html").read_text("utf-8"), out)
    M = w / "many"
    for i in range(30):
        (M / f"a folder with a rather long name {i}").mkdir(parents=True)
        for j in range(1 + i * 3):
            (M / f"a folder with a rather long name {i}" / f"n{i}-{j}.md").write_text("")
    rc, out = script(s, M)
    h = (M / "Your Second Brain.html").read_text("utf-8")
    n = sum(1 + i * 3 for i in range(30))
    check("Second Brain: thirty folders and a thousand notes, and every light is still there on both pictures", rc == 0 and h.count('<circle class="') == 2 * n and "17 more folders" in h and "23 more folders" in h, (out, h.count('<circle class="'), n))
    return [page if page.exists() else E / "Your Second Brain.html", M / "Your Second Brain.html"]


def browser(w, more):
    if not shutil.which("node"):
        return print("SKIP  browser checks: no node")
    files = []
    for f in [f for f, _ in PAGES.values() if f.parent.name != "examples" or "handover" in str(f)] + [HERE / "examples/scorecard.json"]:
        d = load(f)
        p = w / (f.stem + ".html")
        p.write_text(sp.build(d, lk.brand("plain", name=d["business"]) if d.get("for") == "customer" else None), encoding="utf-8")
        files.append(str(p))
    shutil.copytree(HERE / "fixtures/project", w / "again")
    script("buildroom-continuity/scripts/project_page.py", w / "again", "--today", "2026-12-22")
    made = {"shape": w / "shape.html", "read": w / "read.html", "whole": w / "whole.html", "plan": w / "plan.html", "room": w / "room.html", "room2": w / "room2.html", "talk": w / "talk.html", "blueprint": w / "bp/Company Blueprint.html"}
    shutil.copytree(HERE / "fixtures/blueprint", w / "bp")
    fx = HERE / "fixtures"
    for a in (("buildroom-book-builder/scripts/book_page.py", "shape", "--book", fx / "book", "--out", made["shape"]), ("buildroom-book-builder/scripts/book_page.py", "read", "--book", fx / "book", "--section", "chapter 4", "--out", made["read"]), ("buildroom-book-builder/scripts/book_page.py", "read", "--book", fx / "book", "--language", "es", "--out", made["whole"]),
              ("buildroom-event-launcher/scripts/launch_page.py", "plan", "--launch", fx / "launch", "--date", "2026-12-22", "--out", made["plan"]), ("buildroom-event-launcher/scripts/launch_page.py", "room", "--launch", fx / "launch", "--day", 1, "--out", made["room"]), ("buildroom-event-launcher/scripts/launch_page.py", "room", "--launch", fx / "launch", "--day", 2, "--language", "es", "--out", made["room2"]),
              ("buildroom-webinar-builder/scripts/webinar_plan.py", "page", "--spec", fx / "webinar.json", "--out", made["talk"]), ("buildroom-company-blueprint/scripts/blueprint.py", "page", "--folder", w / "bp", "--business", "Spoke and Hollow Bicycles", "--today", "2026-12-22")):
        rc, out = script(*a)
        if rc:
            check(f"made: {a[0]} {a[1]}", False, out)
    files += [str(w / "again/continuity/Where It Stands.html"), *map(str, more), *(str(p) for p in made.values() if p.is_file())]
    check("every page a script draws was made from its fixture", all(p.is_file() for p in made.values()), [k for k, p in made.items() if not p.is_file()])
    (w / "job.json").write_text(json.dumps({"pages": files, "widths": [360, 390, 700, 701, 900, 1200], "contrast": files}))
    env = dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip())
    r = subprocess.run(["node", str(ROOT / "tests/look/look.cjs"), str(w / "job.json")], capture_output=True, text=True, timeout=400, env=env)
    if "Cannot find module" in r.stderr:
        return print("SKIP  browser checks: no Playwright")
    if r.returncode:
        return check("browser: the checks ran", False, r.stderr[-600:])
    o, short = json.loads(r.stdout), lambda p: Path(p).stem
    check("browser: no page scrolls sideways from 360 to 1200", not o["wide"], [(short(a), b, c) for a, b, c in o["wide"]])
    check("browser: no script errors, and nothing is fetched", not o["errors"] and not o["asked"], o["errors"] + o["asked"])
    check("browser: every page prints on one or two Letter sheets, white to the edge", max(v for k, v in o["pages"].items() if "whole" not in k) <= 2 and not o["paper"], (o["pages"], o["paper"]))
    low = [(short(f), wd, bad) for f, wd, _, bad in o["contrast"] if bad]
    check("browser: all text reads at 4.5 to 1 or better on phone and desktop", not low, low)


def main():
    w = Path(tempfile.mkdtemp(prefix="br-handover-"))
    try:
        tools()
        blanks()
        continuity(w)
        browser(w, vault(w))
    finally:
        shutil.rmtree(w, ignore_errors=True)
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} checks passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
