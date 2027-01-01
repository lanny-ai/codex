#!/usr/bin/env python3
"""How much a guide reads before question 1, on each path of the four mentor tools (PERF-2, PERF-3, PERF-4), the length of
the four descriptions (PERF-7), the size of every file a set-up downloads (PROD-13), and a stored hash that fails when a
shared script changes and the version does not (PROD-8). Called by qa6_checks.py.

  python3 -B tests/mentors/paths_checks.py            prints the table of words for each path
  python3 -B tests/mentors/paths_checks.py --write    stores the hash of the shared scripts beside the version, after a
                                                      change to a script and to VERSION in mentor_text.py
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import hashlib, re  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
KIT = ROOT / "shared" / "mentors"
sys.path.insert(0, str(KIT))
import mentor_text, sync_mentors  # noqa: E402

R = "references/"
# path: (tool, the files read before question 1, the most words they may hold, what the path was at the seventh test pass)
PATHS = {
    "My Year Plan, short version": ("year-plan", ["SKILL.md", R + "event-pass.md"], 5000, "11,253"),
    "My Year Plan, short version with the scripts set up": ("year-plan", ["SKILL.md", R + "event-pass.md", R + "event-scripts.md"], 5600, "11,253"),
    "My Year Plan, short version in Spanish": ("year-plan", ["SKILL.md", R + "event-pass.md", R + "spanish.md", R + "event-pass-es.md"], 6400, "not measured"),
    "My Year Plan, full plan": ("year-plan", ["SKILL.md", R + "year-plan.md", R + "cards-now-purpose.md"], 9000, "20,705"),
    "My Year Plan, check-in or weekly review": ("year-plan", ["SKILL.md", R + "check-in.md"], 4800, "9,573"),
    "My Year Plan, finish later": ("year-plan", ["SKILL.md", R + "check-in.md", R + "year-plan.md"], 10000, "22,584 to 23,375"),
    "Brian Tracy, Frog of the Day": ("brian-tracy", ["SKILL.md", R + "cards-frog.md", R + "frog-of-the-day.md"], 9000, "20,216"),
    "Brian Tracy, frog check-in": ("brian-tracy", ["SKILL.md", R + "check-in.md"], 4800, "11,710"),
    "Brian Tracy, Zero-Based Audit": ("brian-tracy", ["SKILL.md", R + "cards-audit.md", R + "zero-based-audit.md"], 9300, "20,642"),
    "Jack Canfield, Reframe": ("jack-canfield", ["SKILL.md", R + "cards-reframe.md", R + "reframe.md"], 8300, "17,506"),
    "Jack Canfield, Ask List": ("jack-canfield", ["SKILL.md", R + "cards-asking.md", R + "ask-list.md"], 8000, "17,608"),
    "Jack Canfield, ask tally": ("jack-canfield", ["SKILL.md", R + "tally.md"], 4000, "9,748"),
    "Harv Eker, one lesson, named": ("harv-eker", ["SKILL.md", R + "harv-rules.md", R + "cards-*.md"], 9400, "20,442 to 20,977"),
    "Harv Eker, one lesson, not named yet": ("harv-eker", ["SKILL.md", R + "workflows.md", R + "harv-rules.md", R + "cards-*.md"], 10600, "21,450 to 21,985"),
    "Harv Eker, habit visit": ("harv-eker", ["SKILL.md", R + "habit-visit.md"], 7400, "14,233"),
}
RETURN = ("check-in or weekly review", "frog check-in", "ask tally", "habit visit")
DOWNLOAD = 290_000  # the connector refuses a file over 300,000 bytes
STORED = HERE / "fixtures" / "scripts.sha256"
ROW = "| Danger now, or thoughts of self-harm | `stop` |"  # the first row of the table of hard moments


def folder(tool):
    return ROOT / "skills" / ("buildroom-" + tool)


def text(tool, files):
    """The words of a path. For cards-*.md it is the longest one lesson file, since a path reads one, never the twelve."""
    out = []
    for f in files:
        found = sorted(folder(tool).glob(f))
        out.append(max((p.read_text(encoding="utf-8") for p in found), key=lambda t: len(t.split())) if found else "")
    return "\n".join(out)


def table():
    return [(name, len(text(tool, files).split()), most, was) for name, (tool, files, most, was) in PATHS.items()]


def scripts_hash():
    h = hashlib.sha256()
    for s in sync_mentors.SCRIPTS:
        h.update(s.encode() + b"\0" + (KIT / s).read_bytes() + b"\0")
    return h.hexdigest()


def checks(check):
    rows = table()
    for name, words, most, _ in rows:
        check("words: {} reads no more than {:,} words before question 1".format(name, most), 0 < words <= most, words)
    check("PERF-2: the short version starts from SKILL.md and one file, in at most 5,000 words, and needs no set-up and no other file before question 1",
          rows[0][1] <= 5000 and "no other connector call before question 1" in text("year-plan", ["SKILL.md"]) and "**The short version never sets anything up.**" in text("year-plan", ["SKILL.md"])
          and set(re.findall(r"references/([\w-]+)\.md", text("year-plan", [R + "event-pass.md"]))) <= {"event-scripts", "event-pass-es", "spanish", "check-in"}, rows[0])
    check("PERF-3: each return visit reads SKILL.md and one short file of its own, and says so", all(len(PATHS[n][1]) == 2 for n in PATHS if n.endswith(RETURN))
          and all("and nothing else" in text(t, ["SKILL.md"]) for t in ("brian-tracy", "jack-canfield", "harv-eker")) and "A return visit" in text("year-plan", ["SKILL.md"]))
    short = {}
    for name, (tool, files, _, _) in PATHS.items():
        t = text(tool, files)
        short[name] = [w for w in (mentor_text.S1, mentor_text.S2, mentor_text.S3, "A protected decision is never planned") if w not in t]
    check("PERF: no path was made shorter by dropping a rule: each still carries the stop sentences, the 988 sentence and the protected-decision rule, word for word",
          not any(short.values()), {n: v for n, v in short.items() if v})
    rows_ = [ln for t in PATHS.values() for f in t[1] for p in folder(t[0]).glob(f) for ln in p.read_text(encoding="utf-8").splitlines() if ln.startswith(ROW)]
    check("PERF-4: the table of hard moments is printed once, in the rules file, and is on no path before question 1",
          not rows_ and all(folder(t).joinpath(R + "mentor-rules.md").read_text(encoding="utf-8").count(ROW) == 1 for t in ("year-plan", "brian-tracy", "jack-canfield", "harv-eker")))
    lens = {t: len(re.search(r"^description: \|\n  (.+)$", folder(t).joinpath("SKILL.md").read_text(encoding="utf-8"), re.M).group(1)) for t in ("year-plan", "brian-tracy", "jack-canfield", "harv-eker")}
    check("PERF-7: each of the four descriptions is about the length of the other tools', 300 to 430 characters", all(300 <= n <= 430 for n in lens.values()), lens)
    big = [(str(p.relative_to(ROOT)), p.stat().st_size) for t in ("year-plan", "brian-tracy", "jack-canfield", "harv-eker") for d in ("scripts", "references") for p in folder(t).joinpath(d).glob("*")
           if p.is_file() and p.stat().st_size > DOWNLOAD]
    look = ROOT / "shared" / "look" / "show_page.py"
    check("PROD-13: show_page.py and every file a set-up downloads is under 290,000 bytes", not big and look.stat().st_size <= DOWNLOAD, big + [look.stat().st_size])
    stored = STORED.read_text(encoding="utf-8").split() if STORED.is_file() else []
    check("PROD-8: a shared script cannot change without its version: the stored hash matches these scripts, or the version has moved on and the hash is stored again",
          not (ROOT / "build-brand.py").is_file() or (len(stored) == 2 and stored[0] == mentor_text.VERSION and stored[1] == scripts_hash()),  # a second brand's build rewords the scripts: the source tree holds the hash
          "A shared script changed. Raise VERSION in mentor_text.py and Scripts version in the four SKILL.md files, then run: python3 -B tests/mentors/paths_checks.py --write")


if __name__ == "__main__":
    if sys.argv[1:] == ["--write"]:
        STORED.write_text("{} {}\n".format(mentor_text.VERSION, scripts_hash()), encoding="utf-8")
        print("Stored the hash of the shared scripts for version {}.".format(mentor_text.VERSION))
    else:
        print("| Path | Before | Words now | Limit in the test |\n|---|---|---|---|")
        for name, words, most, was in table():
            print("| {} | {} | {:,} | {:,} |".format(name, was, words, most))
