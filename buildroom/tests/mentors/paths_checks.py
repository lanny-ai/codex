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
ES = [R + "spanish.md", R + "spanish-questions.md"]
BF = R + "business-file-protocol.md"
# path: (tool, the files read before question 1, the most words they may hold, what the path was at the seventh test pass)
PATHS = {
    "My Year Plan, short version": ("year-plan", ["SKILL.md", R + "event-pass.md"], 5000, "11,253"),
    "My Year Plan, short version with the scripts set up": ("year-plan", ["SKILL.md", R + "event-pass.md", R + "event-scripts.md"], 5600, "11,253"),
    "My Year Plan, short version in Spanish": ("year-plan", ["SKILL.md", R + "event-pass.md", R + "event-pass-es.md"], 6400, "not measured"),
    "My Year Plan, full plan": ("year-plan", ["SKILL.md", R + "year-plan.md", R + "cards-now-purpose.md"], 9000, "20,705"),
    "My Year Plan, check-in or weekly review": ("year-plan", ["SKILL.md", R + "check-in.md"], 4800, "9,573"),
    # finish later reads its own short file since the ninth test pass. Since the tenth (qa-m10 N4) that file says to read one cards file at a time, when its
    # part begins, and the row counts the longest of the five, since any part may be the first one left.
    "My Year Plan, finish later": ("year-plan", ["SKILL.md", R + "finish-later.md", R + "year-plan.md", R + "cards-*.md"], 10000, "22,584 to 23,375"),
    "Brian Tracy, Frog of the Day": ("brian-tracy", ["SKILL.md", R + "cards-frog.md", R + "frog-of-the-day.md"], 9000, "20,216"),
    "Brian Tracy, frog check-in": ("brian-tracy", ["SKILL.md", R + "check-in.md"], 4800, "11,710"),
    "Brian Tracy, Zero-Based Audit": ("brian-tracy", ["SKILL.md", R + "cards-audit.md", R + "zero-based-audit.md"], 9300, "20,642"),
    "Jack Canfield, Reframe": ("jack-canfield", ["SKILL.md", R + "cards-reframe.md", R + "reframe.md"], 8300, "17,506"),
    "Jack Canfield, Ask List": ("jack-canfield", ["SKILL.md", R + "cards-asking.md", R + "ask-list.md"], 8000, "17,608"),
    "Jack Canfield, ask tally": ("jack-canfield", ["SKILL.md", R + "tally.md"], 4000, "9,748"),
    "Harv Eker, one lesson, named": ("harv-eker", ["SKILL.md", R + "harv-rules.md", R + "cards-*.md"], 9400, "20,442 to 20,977"),
    "Harv Eker, one lesson, not named yet": ("harv-eker", ["SKILL.md", R + "workflows.md", R + "harv-rules.md", R + "cards-*.md"], 10600, "21,450 to 21,985"),
    "Harv Eker, habit visit": ("harv-eker", ["SKILL.md", R + "habit-visit.md"], 7410, "14,233"),
    # The Spanish paths, counted since the eighth test pass: each reads its English path and the Spanish file or files SKILL.md names for it.
    "My Year Plan, full plan in Spanish": ("year-plan", ["SKILL.md", R + "year-plan.md", R + "cards-now-purpose.md", R + "year-plan-es.md"], 10350, "not measured"),
    "My Year Plan, short version in Spanish with the scripts set up": ("year-plan", ["SKILL.md", R + "event-pass.md", R + "event-pass-es.md", R + "event-scripts.md"], 7000, "not measured"),
    "My Year Plan, finish later in Spanish": ("year-plan", ["SKILL.md", R + "finish-later.md", R + "year-plan.md", R + "cards-*.md", R + "year-plan-es.md", R + "check-in-es.md"], 12000, "not measured"),
    "My Year Plan, check-in in Spanish": ("year-plan", ["SKILL.md", R + "check-in.md", R + "check-in-es.md"], 5500, "not measured"),
    "Brian Tracy, Frog of the Day in Spanish": ("brian-tracy", ["SKILL.md", R + "cards-frog.md", R + "frog-of-the-day.md", R + "spanish.md", R + "spanish-questions.md"], 11400, "not measured"),
    "Jack Canfield, Reframe in Spanish": ("jack-canfield", ["SKILL.md", R + "cards-reframe.md", R + "reframe.md", R + "spanish.md", R + "spanish-questions.md"], 10700, "not measured"),
    "Harv Eker, one lesson, named, in Spanish": ("harv-eker", ["SKILL.md", R + "harv-rules.md", R + "cards-*.md", R + "spanish.md", R + "spanish-questions.md"], 12800, "not measured"),
    # Rows the tenth test pass found missing (qa-m10 N4). None had a limit before: each is held to a cap a little over what it reads now, so it cannot grow unseen.
    "Brian Tracy, Zero-Based Audit in Spanish": ("brian-tracy", ["SKILL.md", R + "cards-audit.md", R + "zero-based-audit.md"] + ES, 11800, "no row"),
    "Brian Tracy, frog check-in in Spanish": ("brian-tracy", ["SKILL.md", R + "check-in.md"] + ES, 7250, "no row"),
    "Jack Canfield, Ask List in Spanish": ("jack-canfield", ["SKILL.md", R + "cards-asking.md", R + "ask-list.md"] + ES, 10450, "no row"),
    "Jack Canfield, ask tally in Spanish": ("jack-canfield", ["SKILL.md", R + "tally.md"] + ES, 6400, "no row"),
    "Harv Eker, one lesson, not named yet, in Spanish": ("harv-eker", ["SKILL.md", R + "workflows.md", R + "harv-rules.md", R + "cards-*.md"] + ES, 14050, "no row"),
    "Harv Eker, habit visit in Spanish": ("harv-eker", ["SKILL.md", R + "habit-visit.md"] + ES, 10600, "no row"),
    # Since the eleventh test pass (qa-m11 M6) the pasted-block rows count event-scripts.md too: check-in.md sends the guide there for the reading and the draft review of an imported block.
    "My Year Plan, finish later from a block pasted from a plain chat": ("year-plan", ["SKILL.md", R + "finish-later.md", R + "year-plan.md", R + "cards-*.md", R + "check-in.md", R + "event-scripts.md"], 11900, "no row"),
    "My Year Plan, finish later from a block pasted from a plain chat, in Spanish": ("year-plan", ["SKILL.md", R + "finish-later.md", R + "year-plan.md", R + "cards-*.md", R + "year-plan-es.md", R + "check-in-es.md",
                                                                                                   R + "check-in.md", R + "event-scripts.md"], 13900, "no row"),
    # With a Business File in the folder, a path reads the protocol for it too (the same file in all four tools). These five rows have a limit of their own. Every other path that can
    # read the protocol gets its row from with_business_file() below: the same files and the protocol, held to its own limit and the words of the protocol.
    "My Year Plan, short version, with a Business File": ("year-plan", ["SKILL.md", R + "event-pass.md", BF], 7200, "no row"),
    "My Year Plan, full plan, with a Business File": ("year-plan", ["SKILL.md", R + "year-plan.md", R + "cards-now-purpose.md", BF], 10900, "no row"),
    "Brian Tracy, Frog of the Day, with a Business File": ("brian-tracy", ["SKILL.md", R + "cards-frog.md", R + "frog-of-the-day.md", BF], 11200, "no row"),
    "Jack Canfield, Reframe, with a Business File": ("jack-canfield", ["SKILL.md", R + "cards-reframe.md", R + "reframe.md", BF], 10500, "no row"),
    "Harv Eker, one lesson, named, with a Business File": ("harv-eker", ["SKILL.md", R + "harv-rules.md", R + "cards-*.md", BF], 11850, "no row"),
}
# Paths that do not meet their limit, said plainly here, in the table and in PROGRESS.md. The limit stays the number above.
# Each is held to the cap here so that it cannot grow further unseen. Why: the Spanish short path holds every fixed sentence
# in Spanish (with the scripts it reads the scripts file too: that row is counted since the ninth test pass), and the Harv
# Eker paths carry the longer rules for hard moments, low moments and protected decisions, and the rounding rules for the jars.
# Finish later in Spanish is over since the tenth test pass counted it as its file says (the longest cards file, and both Spanish files).
# The two pasted-block paths are over since the eleventh counted the scripts file that check-in.md sends the guide to.
# Fix round 11 added about 45 words to year-plan.md and 30 to the files around it (how a goal's deadline is read, and how the owner's answer is saved with by_when), so the full
# plan in Spanish went from 10,300 to 10,350 and three of the caps here rose by 20 to 30 words. The full plan with a Business File went from 10,850 to 10,900,
# because the same path reads 10,893 words in the studio build, where a few names are longer; for the same reason the habit
# visit went from 7,400 to 7,410 and the finish later in Spanish cap is 12,180. No other row moved.
OVER = {"My Year Plan, short version in Spanish": 6800, "My Year Plan, short version in Spanish with the scripts set up": 7450,
        "Harv Eker, one lesson, named": 9650, "Harv Eker, one lesson, not named yet": 10850, "My Year Plan, finish later in Spanish": 12180,
        "My Year Plan, finish later from a block pasted from a plain chat": 12530, "My Year Plan, finish later from a block pasted from a plain chat, in Spanish": 14830}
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


def with_business_file():
    """A row for every path that can read the Business File protocol and has none of its own: the path's files and the
    protocol, held to the path's limit and the words of the protocol, so a path that is over stays over by as much. A
    return visit (a check-in, a tally, a habit visit) has no row: its file names no Business File, and it reads none."""
    have = {(tool, tuple(files)) for tool, files, _, _ in PATHS.values()}
    for name, (tool, files, most, _) in list(PATHS.items()):
        if BF in files or any(w in name for w in ("check-in", "tally", "habit visit")) or (tool, tuple(files + [BF])) in have:
            continue
        more = len(text(tool, [BF]).split())
        PATHS[name + ", with a Business File"] = (tool, files + [BF], most + more, "no row")
        if name in OVER:
            OVER[name + ", with a Business File"] = OVER[name] + more


with_business_file()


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
        if name in OVER:
            check("words: {} is OVER its limit of {:,} words before question 1, and is held to {:,}".format(name, most, OVER[name]), most < words <= OVER[name], words)
        else:
            check("words: {} reads no more than {:,} words before question 1".format(name, most), 0 < words <= most, words)
    first = {name: [f for p in (q for f_ in files if f_ != "SKILL.md" for q in folder(tool).glob(f_)) for ln in p.read_text(encoding="utf-8").splitlines() if ln.startswith("Before you guide it, read")
                    for f in re.findall(r"references/([\w-]+\.md)", ln.split("The rules this path needs")[0]) if not any(folder(tool).joinpath(R + f) in folder(tool).glob(g) for g in files)]
             for name, (tool, files, _, _) in PATHS.items()}
    check("qa-m8 P4: every file a path's own file tells the guide to read before it starts is counted in that path's row", not any(first.values()), {n: v for n, v in first.items() if v})
    every = {(t, p.name): p.read_text(encoding="utf-8") for t in ("year-plan", "brian-tracy", "jack-canfield", "harv-eker") for p in [folder(t) / "SKILL.md"] + sorted(folder(t).glob(R + "*.md"))}
    full = [k for k, t in every.items() if k[1] != "mentor-rules.md" and re.search(r"mentor-rules\.md`?,? in full|[Rr]ead `references/mentor-rules\.md` (?:first|before|now)", t)]
    after = "`references/mentor-rules.md` is read after the last question"
    says = [k for k in (("brian-tracy", "frog-of-the-day.md"), ("brian-tracy", "zero-based-audit.md"), ("jack-canfield", "reframe.md"), ("jack-canfield", "ask-list.md"), ("harv-eker", "harv-rules.md")) if after not in every[k]]
    check("qa-m8 P4: no file tells the guide to read mentor-rules.md in full before question 1: each method file says it is read after the last question, as SKILL.md does", not full and not says, full + says)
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
            print("| {} | {} | {:,} | {:,}{} |".format(name, was, words, most, " (OVER: held to {:,})".format(OVER[name]) if name in OVER else ""))
