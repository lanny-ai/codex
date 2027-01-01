"""What every file of mentor checks shares when it runs a script the way a person's computer does.

prep(args) -> (args, today). The scripts read the day from this computer's clock; only a test sets MENTOR_TODAY.
  "--today DATE" in a test's arguments sets the clock for that one run.
  `start` refuses a --date more than one day from the clock, so a start is run on the day it names, unless the test
  sets the clock itself with "--clock DATE" (the way to test the refusal).
  `draft-review` needs the guide's recorded answer for every line of the plan. A test that does not bring its own
  --protected-file gets one that answers "no, because" for each line, as a guide would for an ordinary business plan.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import datetime  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared" / "mentors"))
import mentor_guard as mt  # noqa: E402

NO = "no, because it is an ordinary business step the owner does, not a decision on a protected matter"
YES = "yes, because it is the person's own decision on a protected matter, and it stays under Mine to decide"


def judgments(run_file, answer=NO):
    """The file of recorded answers for a run as it stands: one "no, because" for each line of its plan."""
    try:
        run = json.loads(Path(run_file).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        run = {}
    said = {"steps": [], "fields": {}}
    for where, _ in mt.plan_lines(run) if isinstance(run, dict) else []:
        if where.startswith("steps "):
            said["steps"].append(answer)
        elif where in ("goal", "first_step", "if_then"):
            said[where] = answer
        else:
            said["fields"][where] = YES if where.startswith("mine") and answer == NO else answer  # a row under Mine is a protected decision, and it stays there
    out = Path(run_file).with_name("judged-" + Path(run_file).name)
    out.write_text(json.dumps(said), encoding="utf-8")
    return out


def prep(args, today="2027-12-31"):
    args, clock = list(map(str, args)), None
    for flag in ("--today", "--clock"):
        if flag in args:
            i = args.index(flag)
            today, clock = args[i + 1], (args[i + 1] if flag == "--clock" else clock)
            del args[i:i + 2]
    if "page-json" in args[:1] and "--business" in args:  # the name at the top of a log page comes from the finished plan and from nowhere else: no command takes one
        i = args.index("--business")
        del args[i:i + 2]
    if args[:1] and args[0] in ("start", "init", "import") and "--dir" in args:  # outside a Mentors folder the tools write only into a folder they made before: the suite's own folders stand in for one
        d = Path(args[args.index("--dir") + 1])
        if d.resolve().parent.name.lower() != "mentors" and d.resolve().parent.parent.name != "Mentors" and not d.exists():
            d.mkdir(parents=True)
            (d / ".gitignore").write_text("*\n", encoding="utf-8")
    if "start" in args[:1] and "--date" in args and not clock:
        day = args[args.index("--date") + 1]
        try:
            today = datetime.date.fromisoformat(day).isoformat()
        except ValueError:
            pass
    if args[:1] and args[0] in ("checkin", "amend", "review") and "--words-file" in args:  # the guide's answer on the day's words, as for an ordinary business day
        f = Path(args[args.index("--words-file") + 1])
        try:
            w = json.loads(f.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            w = None
        if isinstance(w, dict) and "protected" not in w:
            f.write_text(json.dumps(dict(w, protected=NO)), encoding="utf-8")
    if "draft-review" in args[:1] and "--protected-file" not in args and "--run" in args:
        args += ["--protected-file", str(judgments(args[args.index("--run") + 1]))]
    return args, today


def beside(check, name, fn, *args, **more):
    """Start one file of checks beside the one that calls it, to keep the suite short (qa-m10 N15). Returns what to call
    where its results are wanted: that waits for it, and fails a check of its own if the file did not run to its end."""
    import threading
    done = []
    t = threading.Thread(target=lambda: (fn(*args, **more), done.append(True)))
    t.start()
    return lambda: (t.join(), check("{}: the file ran to its end".format(name), done))


def tree_hash(folder):
    """One sha256 over every file in a folder, by name and bytes, so a check can tell that a tool was left untouched
    without asking git (which says something else between a build and a commit, and is not there in a bare copy)."""
    import hashlib
    h = hashlib.sha256()
    for p in sorted(Path(folder).rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            h.update(str(p.relative_to(folder)).encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


class Docs(dict):
    """A tool's SKILL.md and references by file name. Since SKILL.md became a short router, a rule lives in the one file
    its path reads: a method file is followed by finish.md (the draft, the yes and the page), and a practice by its
    return-visit file. Asking for a file here gives it with the files its path reads after it, so a check that a rule
    is stated on a path still holds; SKILL.md stands for everything the tool may read. .items() and .values() stay the
    files alone. paths_checks.py holds each path to the words it may read before question 1."""

    def __init__(self, md, after):
        super().__init__(md)
        self.after = after

    def __getitem__(self, name):
        rest = [k for k in self if k != name] if name == "SKILL.md" else self.after.get(name, [])
        return "\n".join([dict.__getitem__(self, name)] + [dict.__getitem__(self, k) for k in rest if k in self])

    def alone(self, name):
        return dict.__getitem__(self, name)


def judged(run, because="it is an ordinary business step the owner does, not a decision on a protected matter"):
    """The run with the guide's recorded "no, because" for every line of its plan as it stands now: what draft-review
    leaves in a run. A test that changes a line of a seed run calls this, as the guide would be asked again."""
    run = json.loads(json.dumps(run))
    run["protected_review"] = {"date": run.get("draft_review_date") or run.get("date"),
                               "lines": [{"where": w, "words": x, "answer": "no", "because": because} for w, x in mt.plan_lines(run)]}
    return run
