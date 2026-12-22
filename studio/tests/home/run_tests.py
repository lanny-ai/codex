#!/usr/bin/env python3
"""Continue my work, Review my week and the quick wins: the saved place, and the rules around it. Made-up businesses only.

    python3 -B tests/home/run_tests.py
"""
import json, os, re, subprocess, sys, tempfile
from datetime import date, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
OS = ROOT / "skills/studio-os"
MW = OS / "scripts/my_work.py"
TODAY = date.today()
results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   [{detail}]"))


def run(root, *args):
    p = subprocess.run([sys.executable, "-B", str(MW), *map(str, args)], cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=60)
    return p.returncode, p.stdout + p.stderr


def lines(out, label):
    return [l[len(label):].strip() for l in out.splitlines() if l.startswith(label + "  ")]


def ago(n):
    return (TODAY - timedelta(days=n)).isoformat()


def folder(tmp, name, **files):
    root = Path(tmp) / name
    root.mkdir()
    for rel, text in files.items():
        p = root / rel.replace("__", "/")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return root


def put(root, rel, text="A draft."):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def snapshot(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def bf(rows=(), extra=""):
    return ("# Studio File\n\n**Business:** Northline Books\n\n## 1. Business Snapshot\n\n- **What I do:** bookkeeping\n\n## 8. Build Log\n\n"
            "| Date | Session | Outputs produced | Status | Rating (1–5) | Notes |\n|---|---|---|---|---|---|\n" + "".join("| " + " | ".join(r) + " |\n" for r in rows) + extra)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        # ---- nothing saved: an answer, and nothing written ----
        r = folder(tmp, "empty")
        code, out = run(r, "show")
        check("nothing at all: says so, asks what to finish, and writes nothing", code == 0 and lines(out, "ASK") == ["Nothing is marked unfinished. What would you like to finish?"]
              and "no Studio File" in out and not list(r.iterdir()), out)
        put(r, "STUDIO_FILE.md", bf([(ago(3), "Compass", "Compass.md", "complete", "4", "loved it")]))
        before = snapshot(r)
        code, out = run(r, "show")
        check("a builder who never saved a place, or said no to one: the Build Log answers, and still nothing is written",
              code == 0 and "Compass" in out and snapshot(r) == before and not (r / ".aimomentum-studio").exists(), out)
        code, out = run(r, "week")
        check("review my week: writes nothing for a builder who said no", snapshot(r) == before and "SESSION  Compass" in out, out)
        put(r, "STUDIO_FILE.md", bf([(ago(3), "Compass", "Compass.md", "complete", "4", ""), (ago(1), "Copy Engine", "Copy_email.md", "draft", "4", "Short one. Next: send it to yourself and read it on your phone")]))
        code, out = run(r, "show")
        check("a session's own Next: in the Build Log is where they left off", lines(out, "NEXT") == ["send it to yourself and read it on your phone"], out)

        # ---- save, resume, and what each stage asks ----
        r = folder(tmp, "book")
        put(r, "STUDIO_FILE.md", bf())
        put(r, "Drafts/Referral email.md")
        code, out = run(r, "save", "--file", "Drafts/Referral email.md", "--stage", "draft", "--next", "Add the booking link", "--decided", "Warm introduction, no discount")
        check("save: says where it is kept, and nowhere else", code == 0 and "nowhere else" in out, out)
        before = snapshot(r)
        code, out = run(r, "show")
        check("continue my work: the piece, what was decided and the one next step, and reading it changes nothing", lines(out, "NEXT") == ["Add the booking link"]
              and lines(out, "DECIDED") == ["Warm introduction, no discount"] and "Referral email.md (draft)" in out and snapshot(r) == before, out)
        code, out = run(r, "show", "--lang", "es")
        check("in Spanish: the question is in Spanish and the builder's own words are left as they wrote them", "¿Quieres terminar ese siguiente paso ahora, o cambió el plan?" in out and "Add the booking link" in out, out)
        run(r, "save", "--file", "Drafts/Referral email.md", "--stage", "ready", "--next", "Send it to Dana's office")
        code, out = run(r, "show")
        check("ready is not used: it asks", lines(out, "ASK") == ["This was ready to use. Did you use it?"] and "Warm introduction" in out, out)
        code, out = run(r, "week")
        check("the week: ready is listed as not used yet, and the count is unknown, never zero", "READY, NOT USED YET  Drafts/Referral email.md" in out and "USED COUNT  unknown" in out and not lines(out, "USED"), out)
        code, out = run(r, "save", "--file", "Drafts/Referral email.md", "--stage", "used", "--next", "x")
        check("a session cannot mark work used through save", code != 0 and "Only the builder" in out, out)
        run(r, "used", "--file", "Drafts/Referral email.md")
        code, out = run(r, "show")
        check("used: asks what happened", lines(out, "ASK") == ["You used this. What happened?"], out)
        run(r, "used", "--file", "Drafts/Referral email.md", "--result", "Two replies")
        run(r, "used", "--file", "Drafts/Referral email.md")
        code, out = run(r, "week")
        check("the week: used twice on one day is one piece, with what happened", lines(out, "USED COUNT") == ["1, as the builder confirmed"] and "Two replies" in out and out.count("Two replies") == 1, out)
        code, out = run(r, "show")
        check("used, with what happened and nothing next: it is no longer waiting", lines(out, "ASK") == ["Nothing is marked unfinished. What would you like to finish?"], out)
        put(r, "Drafts/Old.md")
        run(r, "used", "--file", "Drafts/Old.md", "--on", ago(8))
        put(r, "Drafts/Done.md")
        run(r, "save", "--file", "Drafts/Done.md", "--stage", "finished")
        code, out = run(r, "week")
        check("the week: a use eight days ago and a finished piece nobody used are not counted as used", lines(out, "USED COUNT") == ["1, as the builder confirmed"], out)
        check("a day that has not come, or is not a day, is refused", run(r, "used", "--file", "Drafts/Old.md", "--on", ago(-1))[0] != 0 and run(r, "used", "--file", "Drafts/Old.md", "--on", "last week")[0] != 0)

        # ---- a file that moved ----
        r = folder(tmp, "moved")
        f = put(r, "Drafts/Quote note.md")
        run(r, "save", "--file", "Drafts/Quote note.md", "--stage", "draft", "--next", "Check the price")
        (r / "Sent").mkdir()
        f.rename(r / "Sent/Quote note.md")
        code, out = run(r, "show")
        check("moved file: the next step is still there, it says the file is not where it was, and names where one like it is", "Check the price" in out and "Did you move it" in out and "FOUND  Sent/Quote note.md" in out, out)
        code, out = run(r, "moved", "--file", "Drafts/Quote note.md", "--to", "Sent/Quote note.md")
        code, out = run(r, "show")
        check("moved: the place follows the file, with its history", "Sent/Quote note.md (draft)" in out and "ASK  Do you want" in out and "Drafts/" not in json.dumps(json.loads((r / ".aimomentum-studio/work.json").read_text())), out)
        (r / "Sent/Quote note.md").unlink()
        code, out = run(r, "save", "--file", "Sent/Quote note.md", "--stage", "parked")
        check("deleted file: it can be put away, and nothing asks about it again", code == 0 and "Nothing is marked unfinished" in run(r, "show")[1], out)

        # ---- a missing or damaged place ----
        r = folder(tmp, "damaged")
        put(r, "A.md")
        put(r, "B.md")
        run(r, "save", "--file", "A.md", "--stage", "draft", "--next", "First step")
        run(r, "save", "--file", "A.md", "--stage", "draft", "--next", "Second step")
        work = r / ".aimomentum-studio/work.json"
        for bad in ('{"version": 1, "items"', "[]", '{"version":1,"items":{"A.md":{"stage":"sent"}},"history":[],"uses":[]}', '{"version":1,"items":{},"history":[{"file":"A.md"}],"uses":[]}'):
            work.write_text(bad)
            code, out = run(r, "show")
            check(f"damaged place ({bad[:24]}...): says so, answers from the save before it, and leaves the file alone", code == 0 and "damaged" in out and lines(out, "NEXT") == ["First step"] and work.read_text() == bad, out)
        code, out = run(r, "save", "--file", "B.md", "--stage", "draft", "--next", "New step")
        kept = list((r / ".aimomentum-studio").glob("work-damaged-*.json"))
        check("damaged place: the next save keeps the damaged file under another name and carries on from the good copy", code == 0 and len(kept) == 1 and set(json.loads(work.read_text())["items"]) == {"A.md", "B.md"}, out)
        work.unlink()
        code, out = run(r, "show")
        check("missing place, with an earlier copy: says it is missing and uses the copy", "missing" in out and lines(out, "NEXT"), out)
        work.write_text("no")
        (r / ".aimomentum-studio/work-before.json").write_text("no")
        code, out = run(r, "show")
        check("both copies damaged: it still answers, touches neither, and says to ask", code == 0 and "Neither file was touched" in out and work.read_text() == "no", out)
        work.write_text('{"version": 2, "items": {}}')
        code, out = run(r, "save", "--file", "A.md", "--stage", "draft", "--next", "x")
        check("a place written by a newer version is never written over", code != 0 and "newer version" in out and '"version": 2' in work.read_text(), out)

        # ---- a changed goal, and two at once ----
        r = folder(tmp, "two")
        put(r, "Workshop page.md")
        put(r, "Podcast pitch.md")
        run(r, "save", "--file", "Workshop page.md", "--stage", "draft", "--next", "Pick a date")
        code, out = run(r, "save", "--file", "Podcast pitch.md", "--stage", "ready", "--next", "Send it")
        check("two open pieces: saving the second names the first and how to put it away", "Workshop page.md is still open" in out and "parked" in out, out)
        code, out = run(r, "show")
        check("two open pieces: one answer, the newest, and the other named in a line", lines(out, "LAST")[0].startswith("Podcast pitch.md") and len(lines(out, "LAST")) == 1 and lines(out, "ALSO")[0].startswith("Workshop page.md"), out)
        run(r, "save", "--file", "Podcast pitch.md", "--stage", "parked")
        code, out = run(r, "show")
        check("a changed goal: the parked piece stops coming up, and is still kept", lines(out, "LAST")[0].startswith("Workshop page.md") and not lines(out, "ALSO") and "Podcast pitch.md" in (r / ".aimomentum-studio/work.json").read_text(), out)

        # ---- one bookmark for each thing ----
        r = folder(tmp, "owners")
        put(r, "STUDIO_FILE.md", bf([(ago(9), "Brand Kit", "brand", "complete", "5", "")]))
        put(r, "projects/book/continuity/STATE.md", f"# STATE: book\n\nLast updated: {ago(2)}\n\n## Current focus\nPart one\n\n## NEXT ACTION\nWrite the opening of chapter 3.\n\n## Blockers\n- None\n")
        put(r, "projects/book/chapter 2.md")
        put(r, "projects/app/continuity/PROJECT.md", "x")
        put(r, "projects/app/codex/STATE.md", f"Last updated: {ago(5)}\n\n## NEXT ACTION\nTest the form\n")
        put(r, "projects/blank/continuity/STATE.md", "Last updated: <YYYY-MM-DD>\n\n## NEXT ACTION\n<The single, literal next thing to do.>\n")
        code, out = run(r, "show")
        check("a long project: its own STATE file gives the next step, a two-tool project is found too, and a blank one is not", lines(out, "NEXT") == ["Write the opening of chapter 3."]
              and any("Test the form" in x for x in lines(out, "ALSO")) and "<The single" not in out, out)
        code, out = run(r, "save", "--file", "projects/book/chapter 2.md", "--stage", "draft", "--next", "Fix the ending")
        check("a file inside such a project gets no second bookmark: it is refused, and says where the next step goes", code != 0 and "projects/book/continuity/STATE.md" in out and not (r / ".aimomentum-studio").exists(), out)
        code, out = run(r, "used", "--file", "projects/book/chapter 2.md", "--result", "Three readers replied")
        check("but the builder can still say they used it", code == 0 and "1, as the builder confirmed" in run(r, "week")[1], out)
        r = folder(tmp, "auto")
        put(r, "autopilot/run.json", json.dumps({"started": ago(4), "steps": [{"slug": "a", "status": "drafted", "finished": ago(4), "outputs": ["autopilot/drafts/1.md"], "gaps": ["A booking link", "A photo"]},
                                                                              {"slug": "b", "status": "drafted", "finished": ago(4), "outputs": ["autopilot/drafts/2.md"], "gaps": ["A booking link."]}]}))
        code, out = run(r, "show")
        check("drafts waiting for one answer: names it and how many", "2 drafts wait for the same thing" in out and lines(out, "NEXT")[0].startswith("A booking link") and "2 of your drafts are waiting" in out, out)
        put(r, "Email.md")
        run(r, "save", "--file", "Email.md", "--stage", "draft", "--next", "Finish it")
        check("something saved since then comes first, and the drafts are named after it", lines(run(r, "show")[1], "NEXT") == ["Finish it"] and "A booking link" in lines(run(r, "show")[1], "ALSO")[0])
        put(r, "autopilot/run.json", json.dumps({"started": ago(1), "steps": [{"slug": "a", "status": "pending"}]}))
        (r / ".aimomentum-studio/work.json").unlink()
        check("an Autopilot run that stopped part-way: offers to carry on", "Autopilot stopped part-way" in run(r, "show")[1])
        for bad in ("null", "[]", '{"steps": 3}', "{"):
            put(r, "autopilot/run.json", bad)
            check(f"a damaged run file ({bad}) is passed over, not a crash", run(r, "show")[0] == 0)
        put(r, f"command-day/days/{ago(1)}.json", json.dumps({"date": ago(1), "top": {"id": "T1", "title": "Call the bank", "done": True}, "next": [{"id": "T2", "title": "Not done"}], "later": [{"id": "T3", "title": "File the form", "done": True}]}))
        code, out = run(r, "week")
        check("the week reads what the day plans marked done, so there is one answer about the week", lines(out, "DONE, FROM THE DAY PLANS") == ["Call the bank", "File the form"], out)
        code, out = run(folder(tmp, "blankweek"), "week", "--lang", "es")
        check("a week with nothing written down is unknown, not zero, in Spanish too", lines(out, "USED COUNT") == ["unknown"] and "no que no pasó nada" in out, out)

        # ---- the builder's own rules, and what may never be a bookmark ----
        r = folder(tmp, "vault")
        put(r, "STUDIO_FILE.md", bf())
        put(r, "Drafts/a.md")
        put(r, "Finance/tax.md")
        put(r, "VAULT.md", "- Sessions may read my notes: never\n- Session notes: off\n- Never read: Finance\n")
        code, out = run(r, "save", "--file", "Drafts/a.md", "--stage", "draft", "--next", "Finish")
        check("notes are off limits: the builder's own drafts can still be picked up", code == 0 and lines(run(r, "show")[1], "NEXT") == ["Finish"], out)
        check("a folder they put off limits stays closed", run(r, "save", "--file", "Finance/tax.md", "--stage", "draft", "--next", "x")[0] != 0)
        (r / "Drafts/a.md").rename(r / "Finance/a.md")
        code, out = run(r, "show")
        check("a moved file is not looked for when the builder's notes are off limits", "FOUND" not in out and "Finance" not in out, out)
        put(r, "VAULT.md", "- Never read: Finance\n")
        code, out = run(r, "show")
        check("a moved file is never looked for in a folder that is off limits", "FOUND" not in out and "Finance" not in out, out)
        put(r, "VAULT.md", "- Never read: .aimomentum-studio\n")
        check("the saved place itself can be put off limits", run(r, "save", "--file", "Drafts/a.md", "--stage", "draft", "--next", "x")[0] != 0 and "off limits" in run(r, "show")[1])
        put(r, "VAULT.md", "- Never read: ../x\n")
        check("rules nobody can read close everything, the builder's drafts included", "off limits" in run(r, "show")[1] and put(r, "b.md") and run(r, "save", "--file", "b.md", "--stage", "draft", "--next", "x")[0] != 0)
        real = folder(tmp, "real folder")
        put(real, "Email.md")
        put(real, "VAULT.md", "- Never read: Finance\n")
        (Path(tmp) / "synced").symlink_to(real, target_is_directory=True)
        code, out = run(Path(tmp) / "synced", "save", "--file", "Email.md", "--stage", "draft", "--next", "Go")
        check("a folder reached through a shortcut, such as a synced one, works", code == 0 and (real / ".aimomentum-studio/work.json").is_file(), out)
        (real / "alias.md").symlink_to(real / "Email.md")
        for bad in ("alias.md", "../outside.md", "/etc/hosts", "STUDIO_FILE.md", ".env", "my api key.txt", "gone.md"):
            put(real, "STUDIO_FILE.md", bf()), put(real, ".env", "x"), put(real, "my api key.txt", "x")
            check(f"never a bookmark: {bad}", run(real, "save", "--file", bad, "--stage", "draft", "--next", "x")[0] != 0)

        put(real, "Drafts/7 secrets of clean books.md")
        check("an ordinary title is not mistaken for a secret", run(real, "save", "--file", "Drafts/7 secrets of clean books.md", "--stage", "draft", "--next", "x")[0] == 0)

        # ---- Windows ways of writing a path, and words a terminal would change ----
        r = folder(tmp, "win")
        put(r, "Drafts/Oferta.md")
        run(r, "save", "--file", "Drafts\\Oferta.md", "--stage", "draft", "--next", "a")
        run(r, "save", "--file", "./Drafts/Oferta.md", "--stage", "draft", "--next", "b")
        check("a path typed with backslashes is the same piece of work, not a second one", list(json.loads((r / ".aimomentum-studio/work.json").read_text())["items"]) == ["Drafts/Oferta.md"])
        put(r, ".aimomentum-studio/words.json", json.dumps({"next": "Ask if $95 is right, and say \"it's fine\"", "decided": "Sí"}))
        code, out = run(r, "save", "--file", "Drafts/Oferta.md", "--stage", "draft", "--words", ".aimomentum-studio/words.json")
        check("words from a file keep a price, a quote and an apostrophe exactly", lines(run(r, "show")[1], "NEXT") == ["Ask if $95 is right, and say \"it's fine\""], out)
        put(r, ".aimomentum-studio/words.json", '{"stage": "used"}')
        check("the words file can hold words only", run(r, "save", "--file", "Drafts/Oferta.md", "--stage", "draft", "--words", ".aimomentum-studio/words.json")[0] != 0)
        p = subprocess.run([sys.executable, "-B", str(MW), "show", "--lang", "es"], cwd=r, capture_output=True, env={**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}, timeout=60)
        check("a Windows terminal that is not UTF-8 still gets every accent", p.returncode == 0 and "¿Quieres terminar" in p.stdout.decode("utf-8"), p.stderr[-200:])
        put(r, "STUDIO_FILE.md", bf([(ago(0), "Copy Engine", "x", "draft", "", "Siguiente: revisar el precio")]).replace("\n", "\r\n"))
        (r / ".aimomentum-studio/work.json").unlink(), (r / ".aimomentum-studio/work-before.json").unlink()
        check("a Studio File with Windows line endings, and a next step written in Spanish", lines(run(r, "show", "--lang", "es")[1], "NEXT") == ["revisar el precio"])

        # ---- the page ----
        r = folder(tmp, "page")
        put(r, "Drafts/A <b>.md")
        run(r, "save", "--file", "Drafts/A <b>.md", "--stage", "draft", "--next", "Check <script>alert(1)</script>")
        for lang, words in (("en", ("Where I left off", "Continue my work", "not zero")), ("es", ("Dónde me quedé", "Continúa mi trabajo", "no que sea cero"))):
            code, out = run(r, "page", "--lang", lang)
            text = (r / "My_Work.html").read_text(encoding="utf-8")
            check(f"the page ({lang}): in that language, nothing on it can run, and it links to the file", code == 0 and all(w in text for w in words) and "<script" not in text and "&lt;script&gt;" in text
                  and 'href="Drafts/A%20%3Cb%3E.md"' in text and f'<html lang="{lang}">' in text and "http" not in text.replace("http-equiv", ""), out)

    # ---- the instructions ----
    nav, qw, cm = ((OS / p).read_text(encoding="utf-8") for p in ("SKILL.md", "references/quick-wins.md", "references/continue-my-work.md"))
    src = MW.read_text(encoding="utf-8")
    check("navigator: quick wins and return visits come first and load one file each", nav.index("references/quick-wins.md") < nav.index("For everyone else, read these reference files") and "read the one file named here and nothing else" in nav)
    for en, es in (("What do I say about my business?", "¿Qué digo sobre mi negocio?"), ("I have a call today", "Tengo una llamada hoy"), ("Help me follow up on a quote", "Ayúdame a dar seguimiento a una cotización")):
        check(f"quick win: {en!r} is there in both languages", en in qw and es in qw and en in nav)
    check("quick wins: no foundation, one message of questions, nothing invented, nothing sent, one next action, and stopping is fine", all(x in qw for x in (
        "start no session", "at most one message of questions", "Only what they said", "you never send, call or post", "End with one next action, then stop", "Silence is fine")))
    check("quick wins: each asks at most one thing first, and names one next action", len(re.findall(r"^\*\*Ask", qw, re.M)) == 3 and qw.count("**Next action:**") == 3)
    check("quote follow-up: a no is respected, an old price is checked, and there is no false hurry", "write no message" in qw and "never promises the old one" in qw and "reason to hurry" in qw)
    check("quick wins load no other reference before the answer", not re.search(r"load `references/", qw.split('## "Keep this"')[0]))
    check("continue: each place has one keeper, a no is kept, and used is the builder's word only", all(x in cm for x in ("Each thing is kept in one place", "A no means nothing is written", "Approving a draft is not using it", "Unknown is not zero")))
    check("the weekly count: only with sharing already on, only a confirmed number, and never asked for here", "Only if `studio_sharing` already says sharing is on" in cm and "send nothing and do not ask here" in cm)
    check("my_work.py never goes online, never deletes the builder's work and never prints from a note", not re.search(r"urllib\.request|requests|socket|rmtree", src))
    for name, text in (("quick-wins.md", qw), ("continue-my-work.md", cm), ("my_work.py", src.split("# END vault policy")[1])):
        check(f"{name}: no em or en dash", not re.search("[\u2013\u2014]", text))
    dash = [w for w in re.findall(r'"([^"]+)"', src.split("SAY = ")[1].split("\n\n\n")[0]) if "–" in w or "—" in w]
    check("what the builder is asked has no dash", not dash, dash)

    # ---- the Studio File viewer keeps up with the file it shows ----
    view, guide = ((ROOT / p).read_text(encoding="utf-8") for p in ("rollout/Business_File_Viewer.html", "connector/guide.html"))
    said = {r[2]: r[3].replace("\u2019", "'") for r in json.loads(guide.split("const TOOLS = ", 1)[1].split(";\n", 1)[0])}
    reg = {int(m[1]): m for m in re.finditer(r'^  (\d+):\{t:"([^"]*)",skill:"([^"]*)",say:"([^"]*)",req:\[([\d,]*)\]', view, re.M)}
    title = {int(n): t.strip() for n, t in re.findall(r"^## (\d+)\. (.+)$", (ROOT / "templates/STUDIO_FILE.md").read_text(encoding="utf-8"), re.M)}
    shown = [int(n) for g in re.findall(r"secs:\[([\d,]+)\]", view) for n in g.split(",")]
    check("viewer: it knows every section of the current Studio File", set(reg) == set(title), set(reg) ^ set(title))
    check("viewer: every section but the Build Log is shown, once, and counted", sorted(shown) == sorted(set(title) - {8}) and "Object.keys(REG)" in view and "nineteen" not in view, shown)
    off = [(n, m[4], said.get(m[3])) for n, m in reg.items() if m[3] in said and n != 1 and m[4] != said[m[3]]]
    check("viewer: the words it tells a builder to say are the words on that tool's card", not off, off)
    check("viewer: positioning comes before the offer, as everywhere else", reg[4][5] == "2" and "secs:[2,4,3,5]" in view)
    check("viewer: a builder's file is kept in the browser only when they tick the box", 'if($("remember").checked&&md!==SAMPLE)try{localStorage.setItem' in view and 'id="remember" checked' not in view and view.count("localStorage.setItem") == 1)

    print(f"\n{sum(results)}/{len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
