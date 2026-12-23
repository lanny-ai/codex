#!/usr/bin/env python3
"""The vault step every session shares: the helper script, the protocol section, the builder's VAULT.md lines.

Usage:  python3 studio/tests/vault/run_tests.py
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import hashlib, importlib.util, json, os, re, shutil, subprocess, tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OS_SKILL = next((p for p in sorted((ROOT / "skills").iterdir()) if (p / "scripts/vault_notes.py").is_file()), None)
if OS_SKILL is None:
    sys.exit("FAIL  the vault helper (scripts/vault_notes.py in the navigator skill) is missing\n\n0/1 checks passed")
SCRIPT = OS_SKILL / "scripts/vault_notes.py"
REF = OS_SKILL / "references/vault-step.md"
PROTO = ROOT / "shared/business-file-protocol.md"
DASH = re.compile("[\u2012-\u2015\u2212]")
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  — {detail}" if detail and not ok else ""))


def run(*args, cwd=None):
    p = subprocess.run([sys.executable, "-B", str(SCRIPT), *map(str, args)], capture_output=True, text=True, cwd=cwd)
    return p.returncode, p.stdout + p.stderr


def mod():
    spec = importlib.util.spec_from_file_location("vault_notes", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def w(root, rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def tree(root):
    """Every file under a folder with a hash of its bytes."""
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob("*")) if p.is_file()}


def note(title, tags, body, day="2026-11-04", kind="note"):
    return f"---\ntitle: {title}\ntype: {kind}\ndate: {day}\ntags: [{tags}]\n---\n{body}\n"


def build_vault(root, rules=True):
    vm = mod()
    (root / ".obsidian").mkdir(parents=True)
    w(root, vm.BUSINESS_FILE, "# The file\n\n## 1. Snapshot\nHarbor Bookkeeping, a made-up firm.\n")
    if rules:
        w(root, "VAULT.md", "# This vault\n\n## Rules\n- Check my knowledge base first.\n\n## Sessions\n- Sessions may read my notes: ask me each time\n- Never read: Personal\n- Session notes: on\n")
    w(root, "knowledge/meetings/2026-11-04 Discovery call, plumbing owner.md", note("Discovery call", "sales-call, tagsecret", "## TL;DR\nBODYSECRET one\n## Objections headsecret\nBODYSECRET two"))
    w(root, "knowledge/meetings/2026-10-12 Lost deal notes.md", note("Lost deal", "lost-deal", "## Why they said no\nBODYSECRET three", "2026-10-12"))
    w(root, "knowledge/sources/Testimonials collected.md", note("Testimonials", "testimonial", "## From a client\nBODYSECRET four", "2026-08-15"))
    w(root, "knowledge/sources/2024-05-01 Offer page first version.md", note("Sales page", "sales-page", "# Clean books\n## FAQ\n## Pricing\nBODYSECRET five", "2024-05-01"))
    w(root, "knowledge/sops/Monthly close checklist.md", note("Close checklist", "sop", "## Steps\nBODYSECRET six", "2026-06-02"))
    w(root, "knowledge/entities/Tooling.md", "---\ntitle: Tooling\ntype: entity\ntags: []\n---\nWhich apps we use.\n")
    w(root, "Personal/Sales call with a relative.md", "## Objections\nNEVERSEEN\n")
    w(root, "Personal/deep/Client call notes.md", "NEVERSEEN\n")
    w(root, "External/podcasts/Episode on sales objections.md", "---\ntags: [external, unprocessed]\n---\n## Objections\n")
    w(root, "knowledge/api-keys and passwords for sales.md", "sk_live_not_a_real_key\n")
    w(root, "memory/2026-12-01-sales-script.md", "---\ntitle: \"Sales script session\"\ntype: session\ndate: 2026-12-01\ntags: [session-note, sales-script]\n---\n## Objections\n")
    w(root, "templates/transcript.md", "---\ntype: transcript\n---\n## Call\n")
    w(root, "backups/old sales call.md", "## Objections\n")
    w(root, "discovery/What_I_Found.md", "## Offer\n")
    w(root, "Old/Offer proposal.md", "## Pricing\n")
    (root / "knowledge/sources/Sales call screenshot.png").write_bytes(b"\x89PNG\r\n")
    (root / "knowledge/sources/Sales call recording.mp3").write_bytes(b"ID3")
    return vm


def main():
    tmp = Path(tempfile.mkdtemp())
    try:
        vm = mod()
        src = SCRIPT.read_text(encoding="utf-8")
        ref = REF.read_text(encoding="utf-8")
        proto = PROTO.read_text(encoding="utf-8")

        # ---- no vault: one line, nothing written, nothing said about setting one up -------------------
        plain = tmp / "plain"
        plain.mkdir()
        w(plain, vm.BUSINESS_FILE, "# The file\n")
        w(plain, "notes/Sales call with a client.md", "## Objections\n")
        before = tree(plain)
        for cmd in (["detect", plain], ["list", plain, "--session", "sales-script"], ["note", plain, "--session", "sales-script", "--summary", "x", "--made", "notes/Sales call with a client.md"]):
            code, out = run(*cmd)
            check(f"no vault: {cmd[0]} says so in one line, exits 0 and lists nothing", code == 0 and out.startswith("VAULT: no.") and len(out.strip().splitlines()) == 1
                  and "Sales call" not in out and "Say nothing about vaults" in out, out)
        check("no vault: nothing in the folder was created or changed", tree(plain) == before)
        code, out = run("detect", plain, "--json")
        check("no vault: the JSON says vault false and nothing else about the folder", code == 0 and json.loads(out) == {"vault": False, "folder": str(plain)})
        code, out = run("detect", tmp / "missing")
        check("no vault: a folder that does not exist is not a vault and not an error", code == 0 and out.startswith("VAULT: no."))

        # ---- detection ------------------------------------------------------------------------------
        only_obs = tmp / "only-obsidian"
        (only_obs / ".obsidian").mkdir(parents=True)
        code, out = run("detect", only_obs)
        check("detect: a .obsidian folder alone makes a vault, and with no VAULT.md the answer is to ask", code == 0 and "VAULT: yes (.obsidian)." in out and "VAULT.md: not there" in out
              and "ask each time" in out and "Session notes: not set. Offer once" in out, out)
        only_rules = tmp / "only-rules"
        only_rules.mkdir()
        w(only_rules, "VAULT.md", "# This vault\n- **Sessions may read my notes:** always\n- Never read: Personal, Finance/2026; `Clients/Private`\n- Session notes: off\n")
        code, out = run("detect", only_rules, "--json")
        j = json.loads(out)
        check("detect: a VAULT.md alone makes a vault, and its three lines are read (always, the never-read list, notes off)", code == 0 and j["vault"] is True and j["markers"] == ["VAULT.md"]
              and j["read"] == "always" and j["never"] == ["Personal", "Finance/2026", "Clients/Private"] and j["notes"] == "off", j)
        w(only_rules, "VAULT.md", "# Mine\nsessions may read my notes: Never\nNever read: none\n")
        j = json.loads(run("detect", only_rules, "--json")[1])
        check("detect: never is read as never, 'none' leaves nothing out, and a missing notes line is not guessed", j["read"] == "never" and j["never"] == [] and j["notes"] is None, j)
        w(only_rules, "VAULT.md", "# Mine\n```\n- Sessions may read my notes: always\n```\n")
        check("detect: a line inside a code block is an example, not the builder's choice", json.loads(run("detect", only_rules, "--json")[1])["read"] == "ask")

        # ---- the list: names only, exclusions, the cap ------------------------------------------------
        V = tmp / "vault"
        build_vault(V)
        before = tree(V)
        code, out = run("list", V, "--session", "sales-script", "--today", "2026-12-17")
        listed = re.findall(r"^\s+\d+\. .*?KB\s+(.+)$", out, re.M)
        check("list: the notes a sales script can use come back, most specific first", code == 0 and listed[:2] == ["knowledge/meetings/2026-10-12 Lost deal notes.md", "knowledge/meetings/2026-11-04 Discovery call, plumbing owner.md"]
              and "knowledge/sources/Testimonials collected.md" in listed, listed)
        check("list: names only. Nothing from a note's body, its tags or its headings is printed", not re.search(r"BODYSECRET|tagsecret|headsecret|sk_live", out)
              and "No note has been read." in out and "file names and dates only" in out, out)
        check("list: ask mode uses names only", "looks like: call notes and transcripts (name" in out and "(headings)" not in out)
        check("list: a folder VAULT.md puts off limits is named once and nothing inside it is listed or looked at", "Off limits, not looked at (1): Personal/" in out and "relative" not in out and "NEVERSEEN" not in out
              and "Personal/deep" not in out, out)
        check("list: a file whose name looks like keys or passwords is not offered", "knowledge/api-keys and passwords for sales.md" not in listed and "Looks private, so not offered (1)" in out)
        check("list: never offered: watcher output, backups, discovery output, templates, earlier session notes, images and recordings",
              not any(x in " ".join(listed) for x in ("External/", "backups/", "discovery/", "templates/", "memory/", ".png", ".mp3")), listed)
        check("list: an old note carries its date and the word old (over twelve months, or an Old folder)", re.search(r"2024-05-01  old .*2024-05-01 Offer page first version\.md", out) and re.search(r"  old .*Old/Offer proposal\.md", out)
              and not re.search(r"2026-11-04  old", out), out)
        check("list: the Studio File is never offered as a note", vm.BUSINESS_FILE not in out and "VAULT.md" not in " ".join(listed))
        check("list: it ends with what to do next: show the names, open only on a yes", "NEXT: show the builder these names" in out and "open only the ones they say yes to" in out)
        check("list: it changed nothing in the vault", tree(V) == before)
        code, out = run("list", V, "--session", "studio-sales-script", "--exclude", "knowledge/meetings", "--today", "2026-12-17")
        check("list: --exclude leaves out what the builder names on the spot, and a session name with its prefix works", code == 0 and "knowledge/meetings/" in out.split("Off limits")[1] and "Discovery call" not in out and "Lost deal" not in out, out)
        code, out = run("list", V, "--session", "sales-script", "--json", "--today", "2026-12-17")
        j = json.loads(out)
        check("list --json: paths, dates and kinds only, with what was left out", code == 0 and j["cap"] == 8 and j["left_out"] == ["Personal/"] and j["read"] == "ask"
              and all(set(f) == {"path", "kb", "date", "old", "why"} for f in j["files"]) and "BODYSECRET" not in out and "tagsecret" not in out, j)

        many = tmp / "many"
        (many / ".obsidian").mkdir(parents=True)
        for i in range(30):
            w(many, f"calls/Sales call {i:02d}.md", "## Notes\n")
        code, out = run("list", many, "--session", "sales-script")
        check("cap: eight notes at most in one session, and the rest are counted, not listed", code == 0 and len(re.findall(r"^\s+\d+\. ", out, re.M)) == 8 and "8 of 30 that matched (8 at most)" in out and "and 22 more" in out, out[:300])
        code, out = run("list", many, "--session", "sales-script", "--max", "3")
        check("cap: --max lowers it", len(re.findall(r"^\s+\d+\. ", out, re.M)) == 3)
        code, out = run("list", many, "--session", "sales-script", "--max", "500")
        check("cap: --max cannot raise it past twenty", len(re.findall(r"^\s+\d+\. ", out, re.M)) == 20 and "(20 at most)" in out)
        code, out = run("list", many, "--session", "autopilot")
        check("cap: an Autopilot run gets one list of twenty at most", len(re.findall(r"^\s+\d+\. ", out, re.M)) == 20)
        check("cap: the numbers are the ones the protocol and the reference state", vm.CAP == 8 and vm.RUN_CAP == 20 and vm.OLD_DAYS == 365 and "Eight notes at most in a session" in proto
              and "Eight notes at most in one session" in ref and "up to twenty" in ref and "more than twelve months ago" in ref and "more than a year old" in proto)

        calls = []
        real = vm.head_of
        vm.head_of = lambda p: calls.append(p) or real(p)
        rows, private, left = vm.scan(V, vm.TOPICS["sales-script"], {"personal"}, True, vm.date(2026, 12, 17))
        check("--names-only: no file is opened at all, and the notes are still ranked by name", calls == [] and rows and rows[0]["path"].startswith("knowledge/meetings/"))
        rows, private, left = vm.scan(V, vm.TOPICS["sales-script"], {"personal"}, False, vm.date(2026, 12, 17))
        check("ranking: only notes that could be listed are looked into: nothing off limits, private, skipped or binary",
              calls and not any(x in str(p) for p in calls for x in ("Personal", "api-keys", "External", "backups", "templates", ".png", ".mp3", vm.BUSINESS_FILE)), [str(p) for p in calls])
        vm.head_of = real
        if hasattr(os, "symlink"):
            link = tmp / "linked"
            (link / ".obsidian").mkdir(parents=True)
            try:
                os.symlink(V / "Personal", link / "Sales calls", target_is_directory=True)
                os.symlink(V / "Personal/Sales call with a relative.md", link / "Sales call note.md")
                code, out = run("list", link, "--session", "sales-script")
                check("list: a linked folder or file is never followed", code == 0 and "relative" not in out and "Sales call note" not in out, out)
            except OSError:
                pass

        # ---- the builder's standing choice --------------------------------------------------------------
        w(V, "VAULT.md", "- Sessions may read my notes: always\n- Never read: Personal\n")
        code, out = run("list", V, "--session", "sales-script", "--today", "2026-12-17")
        check("standing yes: with 'always' in VAULT.md the next step is to read and then say which notes were read, not to ask", "standing yes" in out and "tell the builder in one line which notes you read" in out
              and "Personal/" in out and "relative" not in out)
        w(V, "VAULT.md", "- Sessions may read my notes: never\n")
        code, out = run("list", V, "--session", "sales-script")
        check("standing no: with 'never' nothing is listed and the session is told not to ask", code == 0 and out.startswith("NEVER:") and "Discovery call" not in out and "do not ask" in out)
        (V / "VAULT.md").unlink()
        code, out = run("list", V, "--session", "sales-script", "--today", "2026-12-17")
        check("no VAULT.md in a vault: ask as usual, and with no never-read line only the script's own private-name check holds back the Personal folder",
              code == 0 and "NEXT: show the builder these names" in out and "Personal/Sales call with a relative.md" not in re.findall(r"^\s+\d+\. .*?KB\s+(.+)$", out, re.M) and "Looks private" in out, out)

        # ---- sessions with their own vault steps, and the navigator -----------------------------------
        for slug in sorted(vm.OWN_STEPS):
            code, out = run("list", V, "--session", slug)
            if not (code == 0 and out.startswith("OWN STEPS:") and "do not ask twice" in out and "Discovery call" not in out):
                check(f"own steps: {slug} lists nothing and says its own steps are the vault read", False, out)
                break
        else:
            check("own steps: Discovery Engine, Book Builder, Event Launcher, Website Design Studio, Second Brain, Source Watcher and Customer Care list nothing and say their own steps are the vault read",
                  set(vm.OWN_STEPS) == {"discovery-engine", "book-builder", "event-launcher", "website-design-studio", "obsidian", "source-watcher", "customer-care"})
        code, out = run("list", V, "--session", "os")
        check("the navigator opens no note", code == 0 and out.startswith("NO LOOK:") and "Discovery call" not in out)
        code, out = run("list", V, "--session", "no-such-session")
        check("an unknown session name is refused plainly", code != 0 and "Unknown session" in out)

        # ---- all fifty-three sessions have topics, and they match the tools on disk and in the guide ---------
        on_disk = {p.name.split("-", 1)[1] for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").exists()}
        guide = (ROOT / "connector/guide.html").read_text(encoding="utf-8")
        block = guide.split("const TOOLS = [", 1)[1].split("\n];", 1)[0]
        guide_slugs = set(re.findall(r'^ \["[a-z]+","([a-z0-9-]+)",', block, re.M))
        check("topics: every one of the fifty-three sessions is in the table, once, and nothing else", set(vm.TOPICS) == on_disk and len(on_disk) == 53, sorted(set(vm.TOPICS) ^ on_disk))
        check("topics: the table matches the guide's tool list", set(vm.TOPICS) == guide_slugs and len(guide_slugs) == 53, sorted(set(vm.TOPICS) ^ guide_slugs))
        check("topics: every session looks for at least two kinds of note, except the navigator, which looks for none and says why",
              all(len(v) >= 2 and len(v) == len(set(v)) for k, v in vm.TOPICS.items() if k not in vm.NO_LOOK) and vm.TOPICS["os"] == [] and set(vm.NO_LOOK) == {"os"})
        check("topics: every kind named exists, has a plain label and words to look for, and every kind is used", {k for v in vm.TOPICS.values() for k in v} == set(vm.KINDS)
              and all(len(l) > 10 and re.compile(r) for l, r in vm.KINDS.values()))
        check("topics: the examples in the brief hold (sales script: calls and objections; proof: testimonials and wins; offer page: client stories, FAQs, past pages; avatar: calls and intake)",
              vm.TOPICS["sales-script"][:2] == ["calls", "objections"] and vm.TOPICS["proof-engine"][0] == "proof" and {"clients", "faq", "pages"} <= set(vm.TOPICS["offer-page-copy"])
              and {"calls", "clients"} <= set(vm.TOPICS["ideal-client-avatar"]))
        code, out = run("topics", "--markdown")
        check("topics: the table in the reference is the script's own table, row for row", code == 0 and out.strip() in ref and out.count("\n| `") == 53, out[:200])

        # ---- the session note -------------------------------------------------------------------------
        N = tmp / "notes-vault"
        build_vault(N)
        w(N, "Offer_Page.html", "<h1>page</h1>")
        w(N, "launches/plan.md", "# plan\n")
        before = tree(N)
        code, out = run("note", N, "--session", "offer-page-copy", "--summary", "Wrote the offer page and its headline options.", "--made", "Offer_Page.html", "launches/plan.md",
                        "--drew-on", "knowledge/sources/Testimonials collected.md", "--sections", "§5", "§8", "--date", "2026-12-17")
        made = N / "memory/2026-12-17-offer-page-copy.md"
        text = made.read_text(encoding="utf-8") if made.is_file() else ""
        check("note: one note is written in memory/, named by date and session", code == 0 and made.is_file() and "Wrote memory/2026-12-17-offer-page-copy.md" in out, out)
        check("note: light front matter as the vault starter asks (title, type, date, source, tags)", text.startswith("---\ntitle: ") and "\ntype: session\n" in text and "\ndate: 2026-12-17\n" in text
              and "\nsource: offer-page-copy session\n" in text and "\ntags: [session-note, offer-page-copy]\n" in text, text[:200])
        check("note: Obsidian links to what was made and to the notes it drew on (no extension for a note, the full name for any other file)",
              "- [[Offer_Page.html]]" in text and "- [[launches/plan]]" in text and "- [[knowledge/sources/Testimonials collected]]" in text and "## Studio File sections updated\n- §5, §8" in text, text)
        links = re.findall(r"\[\[([^\]|]+)\]\]", text)
        check("note: every link points at a file that exists", links and all((N / l).is_file() or (N / (l + ".md")).is_file() for l in links), links)
        after = tree(N)
        check("note: no other file was changed, the Studio File is untouched and there is still exactly one", {k: v for k, v in after.items() if k != "memory/2026-12-17-offer-page-copy.md"} == before
              and len([k for k in after if k.endswith(vm.BUSINESS_FILE)]) == 1)
        code, out = run("note", N, "--session", "offer-page-copy", "--summary", "Second run the same day.", "--date", "2026-12-17")
        check("note: a note is never written over: a second one the same day gets its own name", code == 0 and (N / "memory/2026-12-17-offer-page-copy-2.md").is_file() and made.read_text(encoding="utf-8") == text)
        snap = tree(N)
        code, out = run("note", N, "--session", "offer-page-copy", "--summary", "x", "--made", "Nope.html", "--date", "2026-12-18")
        check("note: a link to a file that does not exist is refused and nothing is written", code != 0 and "FIX:" in out and "Nope.html" in out and tree(N) == snap, out)
        code, out = run("note", N, "--session", "offer-page-copy", "--summary", "x", "--made", str(plain / "notes/Sales call with a client.md"), "--date", "2026-12-18")
        check("note: a file outside the vault cannot be linked", code != 0 and "FIX:" in out and tree(N) == snap)
        code, out = run("note", N, "--session", "offer-page-copy", "--date", "2026-12-18")
        check("note: it needs the one line saying what was made", code != 0 and "--summary" in out and tree(N) == snap)
        code, out = run("note", N, "--session", "offer-page-copy", "--summary", "Wrote it \u2014 all of it", "--date", "2026-12-18")
        check("note: a long dash in the summary is refused", code != 0 and tree(N) == snap)
        w(N, "VAULT.md", "- Session notes: off\n")
        snap = tree(N)
        code, out = run("note", N, "--session", "offer-page-copy", "--summary", "x", "--date", "2026-12-19")
        check("note: with 'Session notes: off' in VAULT.md nothing is written", code == 0 and out.startswith("OFF:") and tree(N) == snap, out)
        code, out = run("list", N, "--session", "offer-page-copy", "--today", "2026-12-17")
        check("note: a note a session filed is never offered back as evidence about the business", "memory/" not in out)

        # ---- the script itself --------------------------------------------------------------------------
        imports = {m.strip().split(".")[0] for l in src.splitlines() if l.startswith(("import ", "from ")) for m in (l.split()[1:2] if l.startswith("from ") else l[7:].split(","))}
        check("script: standard library only, and nothing that goes online", imports <= {"argparse", "json", "os", "re", "sys", "time", "datetime", "pathlib"}
              and not any(x in src for x in ("urllib", "requests", "socket", "http.client", "subprocess")), imports)
        check("script: never deletes or moves anything", not any(x in src for x in ("rmtree", ".unlink(", "os.remove", "shutil", ".rename(", "os.replace")))
        check("script: no long dashes in what it prints or in the reference", not DASH.search(src.replace("[\\u2012-\\u2015\\u2212]", "")) and not DASH.search(ref))

        # ---- the protocol ------------------------------------------------------------------------------
        sec = proto.split("## If the folder is an Obsidian vault", 1)[1].split("\n## ", 1)[0] if "## If the folder is an Obsidian vault" in proto else ""
        check("protocol: the vault section sits between the intake and the session, and has no long dash", sec and proto.index("## Session start") < proto.index("## If the folder is an Obsidian vault") < proto.index("## During the session")
              and not DASH.search(sec))
        check("protocol: no vault means skip the section, say nothing and run the session as written", "No vault: skip this section, say nothing about vaults or Obsidian, and run the session exactly as written." in sec
              and "`.obsidian` folder or a `VAULT.md`" in sec)
        check("protocol: the builder's VAULT.md comes first, is never overwritten, and its off-limits folders win", "Read `VAULT.md` if it is there and follow it" in sec and "never overwrite it" in sec
              and "A folder it puts off limits is never opened, whatever else this section says." in sec)
        check("protocol: names first, only what the builder agrees to, and a standing yes is told, not asked", "by file name only" in sec and "open only the ones the builder agrees to" in sec
              and "do not ask: read, then say in one line which notes you read" in sec and "passwords, keys or private records" in sec and "never an image or other binary" in sec)
        check("protocol: a note is a source: tagged like Discovery's files, below the builder's word, never a tie-breaker, never proof by being found", "`[file: path]`" in sec and "What the builder says now outranks a note." in sec
              and "ask which is current; never choose" in sec and "not publishable until the Proof Engine session has recorded permission (§18)" in sec and "only once the builder confirms it" in sec)
        check("protocol: one session note in memory/, no second Studio File, the builder's notes never rewritten, and the opt-out is honored", "write one short session note in `memory/`" in sec and "One note per finished session." in sec
              and "Never rewrite or move the builder's notes, never create a second Studio File" in sec and "session notes are off" in sec)
        check("protocol: a session with its own vault steps is not asked twice, and an Autopilot run asks once", "those steps are the vault read for that session. Do not ask twice." in sec
              and all(n in sec for n in ("Discovery Engine", "Book Builder", "Event Launcher", "Website Design Studio", "Source Watcher")) and "once, at the start, under one yes" in sec)
        check("protocol: nothing about the vault leaves the computer", "no note, note name or count is ever sent to the connector" in sec and "carries nothing about the vault" in sec)
        check("protocol: it stays lean and points at the reference for the detail", len(sec) < 3600 and "references/vault-step.md" in sec, len(sec))
        copies = sorted((ROOT / "skills").glob("*/references/business-file-protocol.md"))
        check("protocol: all fifty-three skills carry the same copy, with the vault section", len(copies) == 53 and all(c.read_bytes() == PROTO.read_bytes() for c in copies))
        check("protocol: the rest of it is as it was (the contract, the intake, the update, never lose what is there)", all(h in proto for h in (
            "## The contract", "## Session start", "## During the session", "## Session end", "## Never lose what is there", "## Size discipline", "## Conflict rules")) and "53 standalone sessions" in proto)

        # ---- the reference ------------------------------------------------------------------------------
        check("reference: the consent question is written out in English and Spanish, and says exactly what has been looked at",
              "So far a script on your computer has looked only at file names and dates. I have not read any of these notes." in ref and "Which may I read? Say all, some by number, or none." in ref
              and "Hasta ahora un programa en tu computadora solo ha mirado los nombres de archivo y las fechas. No he leído ninguna de estas notas." in ref
              and "The helper sends nothing to AI Momentum Studio." in ref and "El programa no envía notas an AI Momentum Studio." in ref)
        check("reference: a no is final, and the standing choice is a line the builder approves before it is added", "A \"no\" or \"none\" is final for this session" in ref and "Add the lines only on their yes" in ref
              and "- Sessions may read my notes: always" in ref and "- Never read: [folder]" in ref and "Never overwrite it, and never add a line to it without their yes." in ref)
        check("reference: without Python the same is done by hand, by file name only", "No Python on this computer: do the same by hand. List file names only (never open a note to decide)" in ref)
        check("reference: what the helper really reads is stated, and --names-only is offered", "the front matter at the top of each note (tags, type, title, date) and the heading lines" in ref and "It prints nothing from inside a note." in ref
              and "`--names-only` and it opens no file at all" in ref)
        check("reference: Autopilot asks once and records it; each own-step session is named", "autopilot.py vault --dir autopilot" in ref and "--scope discovery" in ref and "one session note for the whole run" in ref
              and all(n in ref for n in ("**Discovery Engine:**", "**Book Builder:**", "**Event Launcher:**", "**Website Design Studio:**", "**Second Brain and Source Watcher:**")))
        check("reference: nothing goes to the connector, and the report tool is unchanged", "no note, note name, folder name or count of notes is ever sent to the connector" in ref and "nothing about the vault" in ref)

        # ---- the Second Brain's VAULT.md template -------------------------------------------------------
        obs = next(p for p in (ROOT / "skills").iterdir() if p.name.endswith("-obsidian"))
        starter = (obs / "references/vault-starter.md").read_text(encoding="utf-8")
        tpl = starter.split("## 2. VAULT.md", 1)[1].split("```", 2)[1]
        check("VAULT.md template: carries the three lines a builder can set, with safe defaults", "\n- Sessions may read my notes: ask me each time\n" in tpl and "\n- Never read:\n" in tpl and "\n- Session notes: on\n" in tpl)
        T = tmp / "from-template"
        T.mkdir()
        w(T, "VAULT.md", tpl.lstrip("\n"))
        j = json.loads(run("detect", T, "--json")[1])
        check("VAULT.md template: the helper reads the template as written: ask each time, nothing left out, notes on", j["vault"] and j["read"] == "ask" and j["never"] == [] and j["notes"] == "on", j)
        check("VAULT.md template: each line is explained in plain words, and nothing about the vault goes to the connector", "`ask me each time` means it shows a short list of note names first" in starter
              and "stay off limits to every tool" in starter and "files one short note in `memory/`" in starter and "Nothing about the vault is sent to the connector." in starter and not DASH.search(starter.split("## 2. VAULT.md", 1)[1].split("## 3.", 1)[0]))
        osk = (obs / "SKILL.md").read_text(encoding="utf-8")
        check("Second Brain: its close tells the builder every tool now looks in the vault first and files a note after, and it stays elective", "looks in your vault before it asks you anything" in osk
              and "reads only the ones you say yes to" in osk and "files a short note in `memory/`" in osk and "Elective." in osk)

        # ---- the sessions that already had vault steps ---------------------------------------------------
        rd = lambda rel: next((ROOT / "skills").glob(rel)).read_text(encoding="utf-8")  # noqa: E731
        check("Discovery Engine: its inventory is the vault read, VAULT.md's never-read list goes to --exclude, and it does not ask twice",
              "this step is the vault read" in rd("*-discovery-engine/references/deep-discovery.md") and "do not ask a second time" in rd("*-discovery-engine/references/deep-discovery.md")
              and "`Never read` line to `--exclude`" in rd("*-discovery-engine/references/deep-discovery.md"))
        check("Book Builder: its scan is the vault read, and forbidden notes are excluded", "This scan is the vault read for a Book Builder session" in rd("*-book-builder/references/sources-and-permissions.md")
              and "never add it as a source and never open it" in rd("*-book-builder/references/sources-and-permissions.md"))
        check("Event Launcher: its own read and write-back stand in for the shared step, and no second note is filed", "These steps are the vault read for an Event Launcher session" in rd("*-event-launcher/references/obsidian-launch-memory.md")
              and "no second session note is filed" in rd("*-event-launcher/references/obsidian-launch-memory.md"))
        nav = (OS_SKILL / "SKILL.md").read_text(encoding="utf-8")
        check("navigator: one short note, and it opens no note itself", "references/vault-step.md" in nav and "scripts/vault_notes.py" in nav and "you open no note" in nav)
        claude = (ROOT / "rollout/universal/CLAUDE.md").read_text(encoding="utf-8")
        check("old local CLAUDE.md: one line keeps it consistent", "every session also follows the vault section of the protocol" in claude and "with no vault, nothing changes" in claude)

        # ---- which files each helper really opens (watched at the operating system) ------------------------
        r = subprocess.run([sys.executable, "-B", str(ROOT / "tests/vault/test_access.py")], capture_output=True, text=True)
        check("access: Book Builder, Event Launcher, Discovery, the design studio and the vault helper open no off-limits note, and none before a yes", r.returncode == 0, r.stderr[-1500:])
        check("access: the one rule file is the same in every helper", all((ROOT / "shared/vault_policy.py").read_text(encoding="utf-8") in f.read_text(encoding="utf-8") for f in (ROOT / "skills").glob("*/scripts/*.py") if "# BEGIN vault policy" in f.read_text(encoding="utf-8")))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    passed = sum(RESULTS)
    print(f"\n{passed}/{len(RESULTS)} checks passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
