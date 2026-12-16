#!/usr/bin/env python3
"""AI Momentum Studio is built from the Build Room source by build-brand.py and brand/studio.json.
These checks prove the build: nothing of Build Room leaks into it, the names that must not change
did not, and every Build Room test suite passes on the Studio output.

Usage:  python3 buildroom/tests/studio/run_tests.py            (about six minutes: runs the 18 suites on Studio)
        python3 buildroom/tests/studio/run_tests.py --quick    (the build and leak checks only, a few seconds)
        python3 buildroom/tests/studio/run_tests.py --only=connector,cleanup   (those suites only, on Studio)
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402  (no __pycache__ anywhere under buildroom/)
import hashlib, importlib.util, json, os, re, shutil, subprocess, tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]          # buildroom/
REPO = ROOT.parent
BRAND = ROOT / "brand" / "studio.json"
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   [{str(detail)[:600]}]"))


def load_builder():
    spec = importlib.util.spec_from_file_location("build_brand", ROOT / "build-brand.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def source_hash(bb, brand):
    h = hashlib.sha256()
    for f in bb.source_files(brand):
        h.update(f.encode() + b"\0" + (REPO / f).read_bytes())
    return h.hexdigest()


def clean_pycache(folder):
    for p in list(Path(folder).rglob("__pycache__")):
        shutil.rmtree(p, ignore_errors=True)


def main():
    quick = "--quick" in sys.argv
    only = next((a.split("=", 1)[1].split(",") for a in sys.argv if a.startswith("--only=")), None)
    bb = load_builder()
    brand = bb.Brand(BRAND)
    d = json.loads(BRAND.read_text(encoding="utf-8"))
    tmp = Path(tempfile.mkdtemp(prefix="studio-build-"))
    try:
        out = tmp / "out"
        before = source_hash(bb, brand)
        r = bb.build(brand, out)
        S = out / "studio"
        check("build: it runs and writes a separate tree", S.is_dir() and r["files"] > 400, r)
        check("build: the Build Room source is not touched", source_hash(bb, brand) == before)
        check("build: every audited edit in the brand file was applied", r["edits"] >= len(d["edits"]), (r["edits"], len(d["edits"])))

        # ---- the brand file explains itself ------------------------------------------------
        for key in ("keep", "omit", "edits", "forbidden", "left_out"):
            missing = [x for x in d[key] if not str(x.get("why", "")).strip()]
            check(f"brand file: every '{key}' entry says why", not missing, missing[:2])
        text = BRAND.read_text(encoding="utf-8")
        check("brand file: no price, no trial and no email address is written into it",
              not re.search(r"[$€£]\s?\d|\b\d+\s?(USD|dollars)\b|[\w.+-]+@[\w-]+\.\w+", text))

        # ---- nothing leaks -------------------------------------------------------------------
        found = bb.leaks(brand, out)
        check("leak check: no Build Room name, address, wording or live-program reference in the Studio output",
              not found, [f"{a}:{b}: {c}" for a, b, c, _ in found[:5]])
        planted = {
            "the Build Room name": "Welcome to Build Room OS.",
            "the folder name": "open buildroom-os and read it",
            "the Build Room address": "see https://guide.aimomentumlabs.com/start",
            "member": "Ask the member one question.",
            "Business File": "Save your Business File.",
            "the room code": "Type the room code from your host.",
            "the community": "Post it in the AI Momentum Studio community.",
            "the live calendar": "Week 2 builds on what you made.",
            "a live session": "Bring it to Wednesday's session.",
        }
        probe = S / "skills" / "studio-os" / "references" / "leak-probe.md"
        for what, line in planted.items():
            probe.write_text(line + "\n", encoding="utf-8")
            hit = [x for x in bb.leaks(brand, out) if x[0].endswith("leak-probe.md")]
            check(f"leak check: it catches {what} when one is planted", bool(hit), line)
        probe.unlink()
        (S / "connector" / "buildroom-notes.txt").write_text("x\n", encoding="utf-8")
        check("leak check: it catches a Build Room file name", any(x[0].endswith("buildroom-notes.txt") for x in bb.leaks(brand, out)))
        (S / "connector" / "buildroom-notes.txt").unlink()
        check("leak check: clean again once the planted lines are gone", not bb.leaks(brand, out))

        # ---- a Build Room wording change cannot slip through --------------------------------
        stale = json.loads(BRAND.read_text(encoding="utf-8"))
        stale["edits"].append({"file": "buildroom/connector/join.py", "find": "a sentence that is not in the source", "to": "", "why": "test"})
        sp = tmp / "stale.json"
        sp.write_text(json.dumps(stale), encoding="utf-8")
        try:
            with open(os.devnull, "w") as devnull:
                old, sys.stderr = sys.stderr, devnull
                try:
                    bb.build(bb.Brand(sp), tmp / "stale-out")
                finally:
                    sys.stderr = old
            stopped = False
        except SystemExit:
            stopped = True
        check("build: an edit that no longer matches the Build Room source stops the build", stopped)

        # ---- names ---------------------------------------------------------------------------
        skills = sorted(p.name for p in (S / "skills").iterdir() if p.is_dir())
        src_skills = sorted(p.name for p in (ROOT / "skills").iterdir() if p.is_dir())
        check("names: the same tools, each renamed studio-*", len(skills) == len(src_skills) and all(s.startswith("studio-") for s in skills)
              and skills == sorted(s.replace("buildroom-", "studio-", 1) for s in src_skills), skills[:3])
        check("names: the customer's file is STUDIO_FILE.md", (S / "templates" / "STUDIO_FILE.md").is_file()
              and not list(out.rglob("*BUSINESS_FILE*")))
        server = (S / "connector" / "server.py").read_text(encoding="utf-8")
        tools = re.findall(r'\{"name": "([a-z_]+)"', server)
        check("names: every connector tool is studio_*, and a tool run is a build",
              len(tools) == 10 and all(t.startswith("studio_") for t in tools) and {"studio_start_build", "studio_list_builds", "studio_find_tool", "studio_file_id"} <= set(tools), tools)
        check("one business: Build Room's own connector has no File ID and no one-business limit",
              not any(w in (REPO / "buildroom" / "connector" / "server.py").read_text(encoding="utf-8") for w in ("file_id", "ONE_FILE", "File ID")))
        check("names: the connector introduces itself as AI Momentum Studio", '"title": "AI Momentum Studio"' in server and 'SERVER_NAME = "studio"' in server)
        check("wording: the connector tells Claude to say build to the customer", "the word session for one run of a tool" in server and "call it a build" in server)
        join = (S / "connector" / "join.py").read_text(encoding="utf-8")
        check("live program: sign-up asks for an access code, never a room code or a host",
              "Access code" in join and "room code" not in join.lower() and "from the host" not in join.lower() and "with the host" not in join.lower())
        start = (S / "connector" / "start.html").read_text(encoding="utf-8")
        check("wording: the start page speaks of a subscription and a Studio File", "An AI Momentum Studio subscription." in start and "STUDIO_FILE.md" in start)
        nav = (S / "skills" / "studio-os" / "SKILL.md").read_text(encoding="utf-8")
        road = (S / "skills" / "studio-os" / "references" / "roadmap.md").read_text(encoding="utf-8")
        check("live program: the navigator and its map describe guided builds, not a weekly program",
              "guided builds, run whenever they choose" in nav and "is a set of guided builds" in road and "Sessions kept as notes" not in road)

        # ---- what must NOT be renamed --------------------------------------------------------
        def count(folder, rx):
            return sum(len(re.findall(rx, p.read_text(encoding="utf-8", errors="ignore"))) for p in Path(folder).rglob("*") if p.is_file() and p.suffix in (".py", ".md", ".json", ".html"))
        a, b = count(ROOT / "skills", r"\bbr_[a-z]"), count(S / "skills", r"\bbr_[a-z]")
        check("kept: the br_ GoHighLevel custom values are exactly as in Build Room", a == b and a > 50, (a, b))
        a, b = count(ROOT / "rollout" / "ghl-snapshot", r"\bbr_[a-z]"), count(S / "rollout" / "ghl-snapshot", r"\bbr_[a-z]")
        check("kept: the shared snapshot's value names are unchanged", a == b and a > 100, (a, b))
        check("kept: access keys still start br_", 'key = "br_" + secrets.token_urlsafe(24)' in join)
        check("kept: the server's own setting names are unchanged", "BUILDROOM_DATA_DIR" in server and "BUILDROOM_JOIN_CODE" in join and "STUDIO_DATA_DIR" not in server)
        br_server = (ROOT / "connector" / "server.py").read_text(encoding="utf-8")
        br_join = (ROOT / "connector" / "join.py").read_text(encoding="utf-8")
        check("studio only: Build Room's connector has no payment code at all",
              not (ROOT / "connector" / "billing.py").exists() and "billing" not in br_server and "/welcome" not in br_server
              and "WELCOME_PAGE" not in br_join and "billing" not in (ROOT / "connector" / "Dockerfile").read_text(encoding="utf-8")
              and "billing" not in (REPO / ".dockerignore").read_text(encoding="utf-8"))
        check("studio only: the Studio connector has payment to access", (S / "connector" / "billing.py").is_file() and "import billing" in server
              and "/webhooks/stripe" in server and "WELCOME_PAGE" in join and "billing.py" in (S / "connector" / "Dockerfile").read_text(encoding="utf-8")
              and "billing.py" in (out / ".dockerignore").read_text(encoding="utf-8") and r["overlay_files"] >= 1 and r["overlay_changes"] >= 10, (r["overlay_files"], r["overlay_changes"]))
        moved = json.loads(BRAND.read_text(encoding="utf-8"))
        ov = tmp / "ov"
        shutil.copytree(REPO / moved["overlay"]["folder"], ov)
        pt = ov / "payments.patch"
        pt.write_text(pt.read_text(encoding="utf-8").replace("import billing", "import billing_that_moved", 1).replace(" import join  # noqa", " import join_that_is_gone  # noqa", 1), encoding="utf-8")
        moved["overlay"]["folder"] = str(ov.relative_to(REPO)) if REPO in ov.parents else None
        if moved["overlay"]["folder"] is None:  # the temp folder is outside the repository: point at it through a link
            link = ROOT / "dist" / ".overlay-test"
            link.parent.mkdir(parents=True, exist_ok=True)
            if link.exists() or link.is_symlink():
                link.unlink()
            link.symlink_to(ov, target_is_directory=True)
            moved["overlay"]["folder"] = str(link.relative_to(REPO))
        mp = tmp / "moved.json"
        mp.write_text(json.dumps(moved), encoding="utf-8")
        try:
            with open(os.devnull, "w") as devnull:
                old, sys.stderr = sys.stderr, devnull
                try:
                    bb.build(bb.Brand(mp), tmp / "moved-out")
                finally:
                    sys.stderr = old
            stopped = False
        except SystemExit:
            stopped = True
        finally:
            lk = ROOT / "dist" / ".overlay-test"
            if lk.is_symlink():
                lk.unlink()
        check("studio only: a Studio change that no longer fits the Build Room file stops the build", stopped)
        bill = (S / "connector" / "billing.py").read_text(encoding="utf-8")
        check("kept: Stripe's event names are untouched, so Studio recognizes a real payment",
              '"checkout.session.completed"' in bill and "checkout.build" not in bill and '"invoice.paid"' in bill and '"customer.subscription.deleted"' in bill)
        renamed = sorted({m for p in (S / "connector").glob("*.py") for m in re.findall(r"\bSTUDIO_[A-Z0-9_]+", p.read_text(encoding="utf-8")) if m != "STUDIO_FILE"})
        check("kept: no server setting was renamed (a new one must be added to 'keep' in the brand file)", not renamed, renamed)
        own = REPO / d["overlay"]["folder"]
        src_env = sorted({m for p in list((ROOT / "connector").glob("*.py")) + list(own.rglob("*.py")) + list(own.glob("*.patch"))
                          for m in re.findall(r"os\.environ\.get\(\"([A-Z0-9_]+)\"", p.read_text(encoding="utf-8"))})
        out_env = sorted({m for p in (S / "connector").glob("*.py") for m in re.findall(r"os\.environ\.get\(\"([A-Z0-9_]+)\"", p.read_text(encoding="utf-8"))})
        check("kept: the Studio server reads the settings under the names they have in the source", src_env == out_env and "BUILDROOM_BILLING_MODE" in out_env, sorted(set(src_env) ^ set(out_env)))
        ev = (S / "skills" / "studio-event-launcher" / "references" / "format-chooser.md").read_text(encoding="utf-8")
        wb = (S / "skills" / "studio-webinar-builder" / "SKILL.md").read_text(encoding="utf-8")
        check("kept: the customer's own events keep their words (founding-member launch, a member of the cohort, live session)",
              "Founding-member launch" in ev and "live session" in ev and "member of the cohort" in wb)
        usage = (S / "connector" / "usage.py").read_text(encoding="utf-8")
        src_usage = (ROOT / "connector" / "usage.py").read_text(encoding="utf-8")
        metrics = lambda t: re.findall(r'^    "([a-z_]+)": \(', t, re.M)
        check("flywheel: Studio shares the same list of results as Build Room, so the two can be pooled",
              metrics(usage) == metrics(src_usage) and len(metrics(usage)) >= 15)

        # ---- the Build Room suites, on the Studio output ------------------------------------
        if quick:
            print("SKIP  the 18 suites on the Studio output (--quick)")
        else:
            env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONWARNINGS": "ignore"}
            for script in ("build-skills.sh", "build-universal-bundle.sh"):
                p = subprocess.run(["bash", script], cwd=S, capture_output=True, text=True, env=env)
                check(f"studio: {script} runs on the Studio output", p.returncode == 0, p.stdout[-300:] + p.stderr[-300:])
            rows = [l for l in (S / "rollout/releases/README.md").read_text(encoding="utf-8").splitlines() if l.startswith("| `AI_Momentum_Studio_")]
            zips = [m.group(1) for m in (re.match(r"\| `(AI_Momentum_Studio_[\d-]+\.zip)`", r) for r in rows) if m]  # a connector-only row names no zip
            newest = zips[0] if zips else "AI_Momentum_Studio_0000-00-00.zip"
            z = S / "dist" / "AI_Momentum_Studio.zip"
            if z.is_file():
                shutil.copyfile(z, S / "rollout" / "releases" / newest)
                names = subprocess.run(["unzip", "-Z1", str(z)], capture_output=True, text=True).stdout
                check("studio: the zip it builds carries no Build Room name", not re.search(r"build[ _-]?room", names, re.I) and "AI_Momentum_Studio/skills/studio-os/SKILL.md" in names)
            suites = sorted(p.parent.name for p in (S / "tests").glob("*/run_tests.py"))
            src_suites = sorted(p.parent.name for p in (ROOT / "tests").glob("*/run_tests.py") if p.parent.name != "studio")
            check(f"studio: all {len(src_suites)} Build Room suites are in the Studio output", suites == src_suites, suites)
            for n in suites:
                if only and n not in only:
                    continue
                clean_pycache(S)
                p = subprocess.run([sys.executable, f"tests/{n}/run_tests.py"], cwd=S, capture_output=True, text=True, env=env, timeout=1200)
                tail = (p.stdout.strip().splitlines() or [""])[-1]
                fails = [l for l in p.stdout.splitlines() if l.startswith("FAIL")][:3]
                check(f"studio suite: {n} ({tail})", p.returncode == 0, "\n".join(fails) or p.stderr[-400:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        clean_pycache(ROOT)
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} checks passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
