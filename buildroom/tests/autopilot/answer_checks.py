"""One answer across many drafts (scripts/answer.py), and a run's notes after VAULT.md changes. Called by run_tests.py."""
import importlib.util, json, subprocess, sys, tempfile
from pathlib import Path

SK = Path(__file__).resolve().parents[2] / "skills/buildroom-autopilot"
AN, AP = SK / "scripts/answer.py", SK / "scripts/autopilot.py"
D, BF, RUN = "autopilot/drafts/", "BUILDROOM_BUSINESS_FILE.md", "autopilot/run.json"
URL = "https://book.example.com/northline/intro"
FIELD = "- **How someone books or buys (link if there is one):**"
SLUGS = ("offer-page-copy", "funnel-map", "lead-capture", "sales-script", "decision-machine", "leadgen")


def go(root, *args, script=AN):
    p = subprocess.run([sys.executable, "-B", str(script), *map(str, args)], cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=60)
    return p.returncode, p.stdout + p.stderr


def ident(out):
    return next((l.split()[1] for l in out.splitlines() if l.startswith("ID  ")), "none")


def six(tmp, name, eol="\n", bf_line=FIELD):
    """A made-up bookkeeper's run: six drafts, each waiting for the same booking link."""
    root = Path(tmp) / name
    (root / D).mkdir(parents=True)
    steps = []
    for i, slug in enumerate(SLUGS, 1):
        rel = f"{D}{i:02d}_{slug}.md"
        text = ("Draft by Autopilot on 2026-12-20. Nothing here is published. Check it before you use it.\n\n**What this draft still needs from you**\n\n- A booking link\n- A photo of you\n\n"
                f"# Draft {i}\n\nReady to talk? Book a time: [needs you: A booking link]\n\nQuestions first? [needs you: your booking URL.] Fifteen minutes, no cost.\n")
        (root / rel).write_bytes(text.replace("\n", eol).encode())
        steps.append({"slug": slug, "status": "drafted", "outputs": [rel], "gaps": ["A booking link", "A photo of you"], "note": "", "finished": "2026-12-20"})
    (root / BF).write_bytes(f"# Build Room Business File\n\n**Business:** Northline Books\n\n## 1. Business Snapshot\n\n{bf_line}\n- **Tools:** none\n".replace("\n", eol).encode())
    (root / RUN).write_text(json.dumps({"started": "2026-12-20", "approved": {"date": "2026-12-20", "words": "go"}, "decisions": [], "steps": steps}), encoding="utf-8")
    return root


def shot(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file() and "backups" not in p.as_posix()}


def checks(check):
    ask = ("--for", "A booking link", "--answer", URL)
    with tempfile.TemporaryDirectory() as tmp:
        # ---- preview, the exact yes, apply, undo ----
        r = six(tmp, "six")
        first = shot(r)
        code, out = go(r, "list")
        check("one answer: list puts the most repeated gap first, in the drafts' own words", code == 0 and out.startswith("6 drafts: A booking link / your booking URL."), out)
        code, out = go(r, "preview", *ask)
        tok = ident(out)
        check("one answer: the preview names every file and changes nothing", code == 0 and out.count("CHANGE  ") == 7 and "2 places" in out and shot(r) == first and not (r / "autopilot/answer-backups").exists(), out)
        check("one answer: no yes, or a yes to something else, changes nothing", go(r, "apply", *ask)[0] != 0 and go(r, "apply", *ask, "--approve", "0" * 12)[0] != 0
              and go(r, "apply", "--for", "A booking link", "--answer", URL + "2", "--approve", tok)[0] != 0 and shot(r) == first)
        code, out = go(r, "apply", *ask, "--approve", tok)
        texts = [(r / f"{D}{i:02d}_{s}.md").read_text() for i, s in enumerate(SLUGS, 1)]
        check("one answer: every draft has it, and not a word around it moved", code == 0 and all(t.count(URL) == 2 and "booking link]" not in t and f"Book a time: {URL}\n" in t and f"{URL} Fifteen minutes, no cost." in t for t in texts), out)
        check("one answer: each draft's own list of what it needs drops that line and keeps the rest", all("- A booking link" not in t and "- A photo of you" in t for t in texts), texts[0][:300])
        check("one answer: the blank booking line in the Business File is filled, after a copy", f"{FIELD} {URL}\n- **Tools:** none" in (r / BF).read_text() and len(list((r / "backups").glob("BUILDROOM_BUSINESS_FILE-*.md"))) == 1)
        check("one answer: the run's list of gaps matches, with the others kept", all(s["gaps"] == ["A photo of you"] for s in json.loads((r / RUN).read_text())["steps"]))
        check("one answer: nothing left to fill is said plainly", go(r, "preview", *ask)[0] != 0)
        code, out = go(r, "undo")
        after = shot(r)
        check("undo: every draft and the Business File are back exactly", code == 0 and {k: v for k, v in after.items() if k != RUN} == {k: v for k, v in first.items() if k != RUN}, out)
        check("undo: the run asks for the link again", all(sorted(s["gaps"]) == ["A booking link", "A photo of you"] for s in json.loads((r / RUN).read_text())["steps"]))
        check("undo twice: there is nothing more to undo", go(r, "undo")[0] != 0)
        check("the same preview can be said yes to again after an undo", go(r, "apply", *ask, "--approve", ident(go(r, "preview", *ask)[1]))[0] == 0)

        # ---- an edit between the preview and the yes, and an edit before undo ----
        r = six(tmp, "edits")
        tok = ident(go(r, "preview", *ask)[1])
        p1, p2 = r / f"{D}01_{SLUGS[0]}.md", r / f"{D}02_{SLUGS[1]}.md"
        p1.write_text(p1.read_text() + "\nI added this line myself.\n")
        before = shot(r)
        code, out = go(r, "apply", *ask, "--approve", tok)
        check("an edit between the preview and the yes: it stops, says to show it again, and changes nothing", code != 0 and "new preview" in out and shot(r) == before, out)
        code, out = go(r, "apply", *ask, "--approve", ident(go(r, "preview", *ask)[1]))
        check("a hand edit made before the preview is kept through it", code == 0 and p1.read_text().endswith("\nI added this line myself.\n") and URL in p1.read_text())
        p2.write_text(p2.read_text().replace("Ready to talk?", "Let's talk."))
        mine = p2.read_text()
        run = json.loads((r / RUN).read_text())
        run["steps"].append({"slug": "extra", "status": "pending"})
        (r / RUN).write_text(json.dumps(run))
        code, out = go(r, "undo")
        run = json.loads((r / RUN).read_text())
        check("undo after an edit: the edited draft keeps the edit and is named, the other five go back", code == 0 and p2.read_text() == mine and f"KEPT  {D}02_" in out and URL not in p1.read_text() and "6 files put back" in out, out)
        check("undo: what the run did since is kept", run["steps"][-1]["slug"] == "extra" and "A booking link" not in run["steps"][1]["gaps"] and "A booking link" in run["steps"][0]["gaps"], run["steps"])

        # ---- what is held ----
        r = six(tmp, "held")
        p1 = r / f"{D}01_{SLUGS[0]}.md"
        p1.write_text(p1.read_text() + "\nOr use calendly.com/old-link/30min for now.\n")
        (r / f"{D}03_{SLUGS[2]}.md").write_text(f"Already here: {URL}/. [needs you: a booking link]")
        (r / f"{D}04_{SLUGS[3]}.md").write_bytes("Precio en español [needs you: a booking link]".encode("cp1252"))
        (r / f"{D}05_{SLUGS[4]}.md").unlink()
        code, out = go(r, "preview", *ask)
        check("a different link in the same draft is held for the member, even one with no https", f"HELD  {D}01_" in out and "calendly.com/old-link/30min" in out, out)
        check("the same link written another way is not a different link", f"CHANGE  {D}03_" in out, out)
        check("a draft that is not plain text, or is gone, is held and said", f"HELD  {D}04_" in out and "UTF-8" in out and f"HELD  {D}05_" in out and "not there" in out, out)
        go(r, "apply", *ask, "--approve", ident(out))
        steps = json.loads((r / RUN).read_text())["steps"]
        check("a held draft is untouched, and the run still asks for its link", "[needs you: A booking link]" in p1.read_text() and "A booking link" in steps[0]["gaps"] and "A booking link" not in steps[1]["gaps"])
        code, out = go(r, "preview", *ask, "--include", f"{D}01_{SLUGS[0]}.md")
        check("after the member has looked, the held draft can be taken in, on its own preview", code == 0 and f"CHANGE  {D}01_" in out and go(r, "apply", *ask, "--include", f"{D}01_{SLUGS[0]}.md", "--approve", ident(out))[0] == 0 and "calendly.com/old-link/30min" in p1.read_text(), out)
        r = six(tmp, "bf", bf_line=FIELD + " Call the office")
        code, out = go(r, "preview", *ask)
        check("a Business File that already says how people book is held, and never written over", f"HELD  {BF}" in out and "Call the office" in out and go(r, "apply", *ask, "--approve", ident(out))[0] == 0 and FIELD + " Call the office" in (r / BF).read_text(), out)

        # ---- other wordings, other answers ----
        r = six(tmp, "words")
        p6 = r / f"{D}06_{SLUGS[5]}.md"
        p6.write_text("Call us at [needs you: Your phone number]. [needs you: a link to book a call]")
        code, out = go(r, "preview", *ask)
        check("a gap in other words is shown and left alone until the member says it is the same", 'SIMILAR  "a link to book a call"' in out and f"CHANGE  {D}06_" not in out and f"LOOK  {D}06_" in out, out)
        check("then --also fills it", f"CHANGE  {D}06_" in go(r, "preview", *ask, "--also", "a link to book a call")[1])
        phone = ("--for", "your phone number", "--answer", "(555) 010-0142")
        code, out = go(r, "preview", *phone)
        check("an answer that is not a link works too, and never touches the booking line", code == 0 and BF not in out and go(r, "apply", *phone, "--approve", ident(out))[0] == 0 and "Call us at (555) 010-0142." in p6.read_text(), out)
        for bad in ("http://example.org/x", "https://a@b.com/x", "https://localhost/x", "https://example.org/mcp/br_123", "https://example.org/?token=abc", "https://example.org/a)b", "www.example.org", "", "two\nlines", "[needs you: x]"):
            check(f"an answer that must not go on a page is refused: {bad!r}", go(r, "preview", "--for", "A booking link", "--answer", bad)[0] != 0)

        # ---- Windows: line endings, a byte order mark, backslashes ----
        r = six(tmp, "windows", eol="\r\n")
        p2 = r / f"{D}02_{SLUGS[1]}.md"
        p2.write_bytes(b"\xef\xbb\xbf" + p2.read_bytes())
        run = json.loads((r / RUN).read_text())
        for s in run["steps"]:
            s["outputs"] = [o.replace("/", "\\") for o in s["outputs"]]
        (r / RUN).write_bytes(b"\xef\xbb\xbf" + json.dumps(run).encode())
        first = shot(r)
        code, out = go(r, "preview", *ask)
        code2, out2 = go(r, "apply", *ask, "--approve", ident(out))
        data = [(r / f"{D}{i:02d}_{s}.md").read_bytes() for i, s in enumerate(SLUGS, 1)] + [(r / BF).read_bytes()]
        check("Windows: backslash paths, line endings and a byte order mark all come through unchanged", code == code2 == 0 and all(b"\n" not in x.replace(b"\r\n", b"") and URL.encode() in x for x in data) and data[1].startswith(b"\xef\xbb\xbf"), out + out2)
        go(r, "undo")
        check("Windows: undo gives back the same bytes", {k: v for k, v in shot(r).items() if k != RUN} == {k: v for k, v in first.items() if k != RUN})
        r = six(tmp, "terminal")
        (r / RUN).write_text((r / RUN).read_text().replace("A booking link", "Un enlace de reserva"), encoding="utf-8")
        p = subprocess.run([sys.executable, "-B", str(AN), "list"], cwd=r, capture_output=True, env={"PYTHONIOENCODING": "ascii", "PATH": ""}, timeout=60)
        check("Windows: a terminal that is not UTF-8 does not stop it", p.returncode == 0, p.stderr[-200:])

        # ---- shortcuts, off limits, a stop half way, a damaged run ----
        r = six(tmp, "rules")
        (r / "VAULT.md").write_text("- Sessions may read my notes: never\n- Session notes: off\n")
        check("notes are off limits: the member's own drafts can still be filled in", go(r, "preview", *ask)[0] == 0)
        for rule in ("- Never read: autopilot\n", "- Never read: ../x\n"):
            (r / "VAULT.md").write_text(rule)
            check(f"off limits is off limits ({rule.strip()})", go(r, "preview", *ask)[0] != 0)
        (r / "VAULT.md").unlink()
        p1 = r / f"{D}01_{SLUGS[0]}.md"
        p1.rename(r / "elsewhere.md")
        p1.symlink_to(r / "elsewhere.md")
        check("a draft that is a shortcut is held", f"HELD  {D}01_" in go(r, "preview", *ask)[1])
        run = json.loads((r / RUN).read_text())
        run["steps"][1]["outputs"] = ["../outside.md"]
        (r / RUN).write_text(json.dumps(run))
        check("a path that climbs out of the folder is held", "HELD  ../outside.md" in go(r, "preview", *ask)[1])
        (r / RUN).write_text("{")
        check("a damaged run: it says so and changes nothing", "damaged" in go(r, "preview", *ask)[1])
        r = six(tmp, "stop")
        first = shot(r)
        spec = importlib.util.spec_from_file_location("answer_mod", AN)
        am = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(am)
        real, n = am.replace, [0]

        def failing(path, data):
            n[0] += 1
            if n[0] == 4:
                raise OSError("the disk is full")
            real(path, data)
        am.replace = failing
        from types import SimpleNamespace
        a = SimpleNamespace(gap="A booking link", answer=URL, also=None, include=None)
        a.approve = am.plan(r.resolve(), a)[0]
        try:
            am.cmd_apply(r.resolve(), a)
            stopped = False
        except OSError:
            stopped = True
        check("a stop half way puts back what was already written", stopped and shot(r) == first and go(r, "undo")[0] != 0)

        # ---- the notes a run was allowed, after the member changes their rules ----
        v = Path(tmp) / "vault"
        (v / "Notes").mkdir(parents=True)
        for f in ("Notes/a.md", "Notes/b.md"):
            (v / f).write_text("x")
        (v / "VAULT.md").write_text("- Never read: Finance\n")
        (v / "autopilot").mkdir()
        (v / RUN).write_text(json.dumps({"started": "2026-12-20", "readiness": "80", "approved": None, "decisions": [], "steps": [{"slug": "ideal-client-avatar", "stage": "foundation", "status": "pending"}]}))
        ap = lambda *x: go(v, *x, script=AP)  # noqa: E731
        check("run notes: one that is off limits cannot go on the list", "off limits" in ap("vault", "--dir", "autopilot", "--words", "yes", "--read", "Finance/tax.md", "Notes/a.md")[1])
        ap("vault", "--dir", "autopilot", "--words", "yes", "--read", "Notes/a.md", "Notes/b.md")
        check("run notes: every step is handed the agreed notes", "Notes/a.md; Notes/b.md" in ap("next", "--dir", "autopilot")[1])
        (v / "VAULT.md").write_text("- Never read: Notes/b.md\n")
        out = ap("next", "--dir", "autopilot")[1]
        check("run notes: one put off limits since the yes is not handed on, and the rest still are", "Do not open them: Notes/b.md. Use only: Notes/a.md" in out, out)

    ref, skill = (SK / "references/one-answer.md").read_text(encoding="utf-8"), (SK / "SKILL.md").read_text(encoding="utf-8")
    check("one answer: the skill sends the member straight to it, and it asks for a yes to that list", "references/one-answer.md" in skill and "Never reuse a yes" in ref and "Never make one up" in ref and "not a yes to send, publish or spend" in ref)
    check("one answer: no em or en dash in what is written for it", not [x for x in "\u2013\u2014" if x in ref])
