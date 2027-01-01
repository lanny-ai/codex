#!/usr/bin/env python3
"""Mentor tools run keeper: one JSON file for each run of a tool, saved after every answer.

The run file holds the tool's questions (copied from mentor_defs.py beside this script when the run starts), the person's
answers, what is still unresolved, what was assumed, and the cards the run was taught from. Nothing in it leaves this computer.

Commands (DIR is the tool's folder, for example Mentors/brian-tracy):
  python3 mentor_run.py start --dir DIR --tool ID --date DATE [--pass full|event]
  python3 mentor_run.py save --run FILE --answers-file A     A is JSON: field keys with answers, and any of
        "if_then" (one line), "next_action" ({"do", "by", "done_when"}), "active_goals" (a list), "assumed" (a list),
        "unresolved" (a list), "reviewed" (true once the person has read the draft and said yes)
        A field the tool lists with "parts" takes an object, or a list of objects, that has every part.
        Zero-Based Audit: a verdict is yes, no or not sure; a decision is stop, hand off, shrink, renegotiate or keep on trial.
        A trial's row in "decisions" also holds "minimum", "by" and "if_missed".
  python3 mentor_run.py check --run FILE
  python3 mentor_run.py credits --run FILE
  python3 mentor_run.py list --dir DIR
  python3 mentor_run.py year --date DATE
  python3 mentor_run.py jars --income N --gross yes|no [--tax-pct 20] [--give 5|10] [--run FILE]
        N is a plain number of dollars, zero or more ("$7,500" is read as 7500). The tax share is from 0 to 99 percent.
  python3 mentor_run.py version

Output: FIX lines (must change), then the totals, then exactly one NEXT line. Exit 0 when nothing is left to fix, 1 when
something must be fixed, 2 when the command itself is wrong.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import datetime, json, math  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mentor_text as mt  # noqa: E402

VERSION = mt.VERSION
EXTRA = ("if_then", "next_action", "active_goals")  # answers every tool may hold beside its own fields
STATE = ("assumed", "unresolved", "reviewed")       # kept beside the answers
VERDICTS = ("yes", "no", "not sure")                 # the Zero-Based Audit: would I start this again today?
TRIAL = "keep on trial"
DECISIONS = ("stop", "hand off", "shrink", "renegotiate", TRIAL)
JARS = ("Necessities", "Financial Freedom Account", "Long Term Savings for Spending", "Education", "Play", "Give")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, data):
    Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def plan_year(date):
    """The year a plan covers: made in December it is for the new year, in any other month for the year it is made in."""
    return date.year + 1 if date.month == 12 else date.year


def dollars(text):
    """A typed income figure as a number: "$7,500" is 7500. Anything that is not a plain amount, zero or more, raises ValueError."""
    n = float(str(text).replace("$", "").replace(",", "").strip())
    if not math.isfinite(n) or n < 0 or n >= 1e12:
        raise ValueError("not an amount")
    return n


def split_jars(income, gross, tax_pct=20, give=5):
    """Whole dollars: cents are left off the income. The tax jar comes off first when income is before tax, to the nearest
    dollar; what rounding leaves in the split goes to Necessities."""
    income = int(income)
    tax = round(income * tax_pct / 100) if gross else 0
    rest = income - tax
    shares = [60 - give, 10, 10, 10, 10, give]
    amounts = [rest * s // 100 for s in shares]
    amounts[0] = rest - sum(amounts[1:])
    return {"income": income, "gross": gross, "tax_pct": tax_pct if gross else None, "tax": tax, "to_split": rest,
            "jars": [{"name": n, "percent": s, "amount": m} for n, s, m in zip(JARS, shares, amounts)]}


def blank(v):
    """Nothing, or a string with no letter or digit in it, or an empty list or object."""
    return v is None or (isinstance(v, str) and not any(c.isalnum() for c in v)) or (isinstance(v, (list, dict)) and not v)


def asked(run):
    """The fields this pass asks for."""
    return [f for f in run.get("fields") or [] if run.get("pass") != "event" or f.get("event")]


def tool_rules(run, ans):
    """The FIX lines that belong to one tool. Frog of the Day: the one task is one of the A tasks. Zero-Based Audit: every
    item has one of three verdicts, every no has a decision, and a trial has a minimum result, a date and an agreed action."""
    fix, keys = [], {f["key"] for f in run.get("fields") or []}
    rows = lambda k: [r for r in ans.get(k) or [] if isinstance(r, dict)] if isinstance(ans.get(k), list) else []  # noqa: E731
    if {"sort_ok", "one_task"} <= keys and isinstance(ans.get("one_task"), dict) and not blank(ans["one_task"].get("task")):
        a_tasks = ans["sort_ok"].get("A") if isinstance(ans.get("sort_ok"), dict) else None
        if mt.key(ans["one_task"]["task"]) not in {mt.key(t) for t in a_tasks or []}:
            fix.append(("pick", "The one task must be one of the A tasks, in the same words. Ask which A task it is, or move it to A with the person.", "one_task"))
    if {"verdicts", "decisions"} <= keys and rows("verdicts"):
        by_item = {k: {mt.key(r.get("item")): r for r in rows(k)} for k in ("decisions", "cost", "first_step")}
        if isinstance(ans.get("items"), list) and len(rows("verdicts")) != len(ans["items"]):
            fix.append(("verdict", "Each item on the list needs one verdict: yes, no or not sure.", "verdicts"))
        for v in rows("verdicts"):
            item, said = mt.key(v.get("item")), str(v.get("verdict", "")).strip().lower()
            where, d = str(v.get("item", ""))[:60], by_item["decisions"].get(mt.key(v.get("item"))) or {}
            choice = str(d.get("decision", "")).strip().lower()
            if said not in VERDICTS:
                fix.append(("verdict", "The verdict is yes, no or not sure. Ask which of the three it is.", where))
            elif said != "yes" and choice not in DECISIONS:
                fix.append(("blank", "This one needs a decision: {}. Ask which; a concise answer is welcome.".format(", ".join(DECISIONS)), where))
            elif said == "not sure" and choice != TRIAL:
                fix.append(("trial", "A not sure becomes a trial, or the person changes the verdict to yes or no.", where))
            elif choice == TRIAL and (blank(d.get("minimum")) or blank(d.get("if_missed")) or not mt.dated(d.get("by", ""), run.get("date", ""))):
                fix.append(("trial", "A trial needs one minimum result, one date, and the action the person agrees to take if it is missed.", where))
            elif said == "no" and choice != TRIAL and (item not in by_item["first_step"] or (item not in by_item["cost"] and blank(d.get("talk_to")))):
                fix.append(("blank", "This no needs what staying in it costs, and a first step out with a date. Ask for them; a concise answer is welcome.", where))
    return fix


def problems(run):
    """The FIX lines that keep a run from being complete."""
    fix, ans = [], run.get("answers") or {}
    for f in asked(run):
        if f.get("needed") and blank(ans.get(f["key"])):
            fix.append(("blank", "Add an answer; a concise answer is welcome.", f.get("label") or f["key"]))
    for f in asked(run):  # an answer made of named parts (each ask: who, the ask, how, by, the smaller ask) needs every part
        rows = ans.get(f["key"])
        for n, row in enumerate([] if blank(rows) or not f.get("parts") else rows if isinstance(rows, list) else [rows], 1):
            where = "{} {}".format(f.get("label") or f["key"], n)
            for p in f["parts"]:
                if not isinstance(row, dict) or blank(row.get(p)):
                    fix.append(("blank", "This part is missing: {}. Ask for it; a concise answer is welcome.".format(p), where))
            if "by" in f["parts"] and isinstance(row, dict) and not blank(row.get("by")) and not mt.dated(row["by"], run.get("date", "")):
                fix.append(("date", "This row needs a date. Ask which day.", where))
    fix += tool_rules(run, ans)
    later = set(run.get("later") or [])
    for f in run.get("fields") or []:
        if f not in asked(run) and blank(ans.get(f["key"])) and (f.get("label") or f["key"]) not in later:
            fix.append(("later", "List this under To finish later on the page.", f.get("label") or f["key"]))
    for u in run.get("unresolved") or []:
        fix.append(("unresolved", "Name this gap or contradiction and let the person resolve it.", str(u)[:60]))
    if not mt.IF_THEN.search(str(ans.get("if_then", ""))):
        fix.append(("if-then", "Add one line in the person's own words: If [cue], then I will [action].", "if_then"))
    act = ans.get("next_action") if isinstance(ans.get("next_action"), dict) else {}
    if blank(act.get("do")) or not mt.dated(act.get("by", ""), run.get("date", "")):
        fix.append(("date", "The next action needs what will be done and a day that can be found on a calendar, from today on. Ask which day.", "next_action"))
    if blank(act.get("done_when")):
        fix.append(("done-when", "Ask how the person will know the next action is done.", "next_action"))
    if len(ans.get("active_goals") or []) > 3:
        fix.append(("active", "At most three goals are active at once. Ask which three; the others stay written, waiting.", "active_goals"))
    for g in mt.stop_goals(run):
        fix.append(("stop-goal", "Word this goal as something to do, in the person's own words, and confirm it.", g[:60]))
    if run.get("reviewed") is not True:
        fix.append(("review", "Show the draft in words and ask for a plain yes. The yes means the person read it; it is not proof of anything.", "reviewed"))
    return fix


def cmd_start(a):
    try:
        import mentor_defs
    except ImportError:
        return mt.usage("mentor_defs.py is not beside this script.", "Set up this tool on this computer again, then run start.")
    tool = next((t for t in mentor_defs.TOOLS if t["id"] == a.tool), None)
    if not tool:
        return mt.usage("No tool named {} here. The tools are: {}.".format(a.tool, ", ".join(t["id"] for t in mentor_defs.TOOLS)), "Run start with one of those ids.")
    date, folder, mode = datetime.date.fromisoformat(a.date), Path(a.dir), getattr(a, "pass")
    home = folder.parent if folder.parent.name == "Mentors" else folder
    for d in (folder / "history", folder / "words"):
        d.mkdir(parents=True, exist_ok=True)
    if not (home / ".gitignore").exists():
        (home / ".gitignore").write_text("*\n", encoding="utf-8")
    path = folder / tool.get("file", "{id}-{date}.json").format(id=tool["id"], date=date.isoformat(), year=plan_year(date))
    if path.exists():
        print("This run is already open; it was kept as it is: {}".format(path))
        kept = load(path).get("pass", "full")
        if kept != mode:
            print("It is open as the {} pass, so --pass {} was not applied. The pass of a run is set when it starts.".format(kept, mode))
    else:
        fields = [dict({"key": f["key"], "label": f["label"], "needed": bool(f.get("needed", True)), "event": bool(f.get("event", True)),
                        "cards": list(f.get("cards", []))}, **({"parts": list(f["parts"])} if f.get("parts") else {})) for f in tool["fields"]]
        cards = list(dict.fromkeys(c for f in fields for c in f["cards"]))
        run = {"version": 1, "skill": getattr(mentor_defs, "SKILL", ""), "tool": tool["id"], "title": tool["title"], "result": tool["result"], "page": tool["page"],
               "date": date.isoformat(), "year": plan_year(date), "pass": mode, "fields": fields,
               "later": [f["label"] for f in fields if mode == "event" and not f["event"]],
               "credits": [{"id": c, "version": mentor_defs.CREDITS[c][0], "source": mentor_defs.CREDITS[c][1]} for c in cards],
               "next": tool.get("next", ""), "deeper": tool.get("deeper", ""), "answers": {}, "assumed": [], "unresolved": [], "reviewed": False}
        write(path, run)
        print("Started {}: {}".format(tool["title"], path))
    print("NEXT: " + mt.tell("Read the cards for the first question, teach, ask one question, then run: python3 mentor_run.py save --run {} --answers-file FILE".format(path)))
    return 0


def cmd_save(a):
    run, new = load(a.run), load(a.answers_file)
    known = {f["key"] for f in run["fields"]} | set(EXTRA) | set(STATE)
    unknown = sorted(k for k in new if k not in known)
    if unknown:
        return mt.report([("field", "This tool has no field named {}. Use the keys in the run file.".format(k), k) for k in unknown], [],
                         "Fix the answers file, then save again. Nothing was saved.")
    for k, v in new.items():
        if k in STATE:  # one line typed where a list belongs is a list of one; reviewed is true only when it is exactly true
            run[k] = (v is True) if k == "reviewed" else [str(x) for x in (v if isinstance(v, list) else [v]) if not blank(x)]
        else:
            run["answers"][k] = v
    write(a.run, run)
    left = [f.get("label") or f["key"] for f in asked(run) if f.get("needed") and blank(run["answers"].get(f["key"]))]
    print("Saved. {} of {} needed answers are in.".format(sum(1 for f in asked(run) if f.get("needed")) - len(left), sum(1 for f in asked(run) if f.get("needed"))))
    if run.get("reviewed") is True:  # a dated copy each time a reviewed run is saved, in place of revisions
        p = Path(a.run)
        (p.parent / "history").mkdir(exist_ok=True)
        n = len(list((p.parent / "history").glob(p.stem + ".r*.json"))) + 1
        write(p.parent / "history" / "{}.r{}.json".format(p.stem, n), run)
    print("NEXT: " + ("Ask the next question: {}.".format(left[0]) if left else mt.tell("Run: python3 mentor_run.py check --run {}".format(a.run))))
    return 0


def cmd_check(a):
    fix = problems(load(a.run))
    return mt.report(fix, [], "Fix each FIX line with the person, save, then check again." if fix else
                     "The run is complete. Write page.json, check it with mentor_text.py check page.json --run {}, then build the page.".format(a.run))


def cmd_credits(a):
    run = load(a.run)
    for source in dict.fromkeys(c["source"] for c in run.get("credits") or []):  # two cards from one worksheet share a line
        print(source)
    print("Card versions: " + ", ".join("{} v{}".format(c["id"], c["version"]) for c in run.get("credits") or []) + ".")
    print("NEXT: Put each Source line, word for word, under Where this comes from on the page.")
    return 0


def cmd_list(a):
    runs = []
    for p in sorted(Path(a.dir).glob("*.json")):
        try:
            r = load(p)
        except ValueError:
            continue
        if isinstance(r, dict) and "tool" in r and "answers" in r:
            runs.append("{}: {}, {}, {}".format(p.name, r.get("title", r["tool"]), r.get("date", ""), "reviewed" if r.get("reviewed") is True else "open"))
    print("\n".join(runs) if runs else "No runs here yet.")
    print("NEXT: Offer to pick up an open run, or start a new one.")
    return 0


def cmd_year(a):
    print(plan_year(datetime.date.fromisoformat(a.date)))
    return 0


def cmd_jars(a):
    try:
        income = dollars(a.income)
    except ValueError:
        return mt.usage("The income must be a plain number of dollars, zero or more, such as 7500.", "Ask for the income figure again, then run jars with it.")
    if not 0 <= a.tax_pct < 100:
        return mt.usage("The tax share must be from 0 to 99 percent.", "Ask what share to set aside for tax, then run jars again. An accountant sets the real figure.")
    j = split_jars(income, a.gross == "yes", a.tax_pct, a.give)
    print("Income: {} ({} tax)".format(j["income"], "before" if j["gross"] else "after"))
    if income != j["income"]:
        print("Cents are left off: the jars are in whole dollars.")
    if j["gross"]:
        print("Tax jar ({:g} percent, set aside first): {}".format(a.tax_pct, j["tax"]))
        print("To split: {}".format(j["to_split"]))
    for jar in j["jars"]:
        print("{} ({} percent): {}".format(jar["name"], jar["percent"], jar["amount"]))
    print("The percentages are T. Harv Eker's guideline. The dollar amounts come from the income figure you gave.")
    print(mt.S7)
    if a.run:
        run = load(a.run)
        run["jars"] = j
        write(a.run, run)
    print("NEXT: Say the sentence about advice before you show the numbers. The tax share is for an accountant to set.")
    return 0


def main(argv):
    if argv and argv[0] == "version":
        print(VERSION)
        print("NEXT: Compare this with the version in SKILL.md; when they differ, set up this tool on this computer again.")
        return 0
    ap = mt.Quiet(prog="mentor_run.py", add_help=False)
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("start", add_help=False)
    p.add_argument("--dir", required=True)
    p.add_argument("--tool", required=True)
    p.add_argument("--date", required=True)
    p.add_argument("--pass", choices=("full", "event"), default="full")
    p = sub.add_parser("save", add_help=False)
    p.add_argument("--run", required=True)
    p.add_argument("--answers-file", required=True)
    for name in ("check", "credits"):
        sub.add_parser(name, add_help=False).add_argument("--run", required=True)
    sub.add_parser("list", add_help=False).add_argument("--dir", required=True)
    sub.add_parser("year", add_help=False).add_argument("--date", required=True)
    p = sub.add_parser("jars", add_help=False)
    p.add_argument("--income", required=True)
    p.add_argument("--gross", required=True, choices=("yes", "no"))
    p.add_argument("--tax-pct", type=float, default=20)
    p.add_argument("--give", type=int, choices=(5, 10), default=5)
    p.add_argument("--run")
    try:
        a = ap.parse_args(argv)
        if not a.cmd:
            raise SystemExit
        return {"start": cmd_start, "save": cmd_save, "check": cmd_check, "credits": cmd_credits, "list": cmd_list, "year": cmd_year, "jars": cmd_jars}[a.cmd](a)
    except mt.TROUBLE as err:
        return mt.trouble(err, "Check that the run file or answers file named in the command is there and is the one this tool wrote, then run it again.")
    except (SystemExit, ValueError) as err:
        return mt.usage("That command was not understood{}.".format("" if isinstance(err, SystemExit) else ": " + str(err)),
                        "Run: python3 mentor_run.py start, save, check, credits, list, year, jars or version. Dates are written 2027-01-04.")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
