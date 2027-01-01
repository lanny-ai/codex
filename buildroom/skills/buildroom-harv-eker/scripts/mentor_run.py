#!/usr/bin/env python3
"""Mentor tools run keeper: one JSON file for each run of a tool, saved after every answer.

The run file holds the tool's questions (copied from mentor_defs.py beside this script when the run starts), the person's
answers, what is still unresolved, what was assumed, and the cards the run was taught from. Nothing in it leaves this computer.

Commands (DIR is the tool's folder, for example Mentors/brian-tracy):
  python3 mentor_run.py start --dir DIR --tool ID --date DATE [--pass full|event] [--year YYYY]
        --year is for My Year Plan, when the person wants a year other than the one the date gives: this year or the next.
        A tool can be run more than once a day: the first run is ID-DATE.json, the next ID-DATE-2.json. An open run is kept.
        After a run that is finished or was closed at a stop, start makes a new one. A finished run is never written over.
  python3 mentor_run.py save --run FILE --answers-file A     A is JSON: field keys with answers, and any of
        "if_then" (one line), "obstacle" (one line), "next_action" ({"do", "by", "done_when"}), "active_goals" (a list),
        "assumed" (a list), "unresolved" (a list), "skipped" (a list of the keys of questions the person skipped),
        "reviewed" (true once the person has read the draft and said yes)
        A field the tool lists with "parts" takes an object, or a list of objects, that has every part.
        An answer that changes after the yes clears the yes and the draft review: the draft is shown again.
        The yes is saved alone, and only once a reading made after the last answer and a draft review are in the run.
  python3 mentor_run.py reading --run FILE --reading clear|stop|no-advice --date DATE
        The guide's own reading of what the person's answers mean, in any language. Run it after the first real answer and
        again after the last one, before the draft. "stop" closes the run for good: no page is ever made from it.
        The word screen then reads the same answers as a second look. It can add caution. It never removes it.
        DATE is the day of the run or later, and not after today.
  python3 mentor_run.py draft-review --run FILE --date DATE
        Records that the guide went through its own draft against the draft review list. A recorded self-review, not proof.
        Zero-Based Audit: a verdict is yes, no or undecided. Undecided needs nothing more. A no takes one of: stop, hand off,
        shrink, renegotiate, keep on trial, not decided. A trial's row in "decisions" also holds "minimum", "by", "if_missed".
        An item with a row in "mine" (a marriage or family relationship, a named person, a legal or financial step) is the
        person's to decide in their own time: it holds their own answer and who to talk to, and nothing else is asked of it.
  python3 mentor_run.py finish --run FILE
        My Year Plan: turns a plan made in the short pass into the full plan. Every answer is kept, and it prints the
        questions that were left for later. The yes is asked for again once they are answered.
  python3 mentor_run.py check --run FILE
  python3 mentor_run.py page --run FILE --page PAGE.json --out FILE.html
        The only way a mentor page is made. It runs the run check and the page text check, and only then the page builder.
        For a check-in log page, which has no run: page --own LOG.json --page PAGE.json --out FILE.html
        LOG is a check-in log this tool wrote (log-P.json), never a run, and PAGE is that log's page as mentor_log.py
        page-json wrote it. It is refused while the newest run of that practice is closed at a stop, or none is complete.
  python3 mentor_run.py credits --run FILE [--short]
        Each used card's Source line. --short: one line for each mentor used, naming the programs, for a page.
  python3 mentor_run.py list --dir DIR
  python3 mentor_run.py year --date DATE
  python3 mentor_run.py jars --run FILE --gross yes|no [--tax-pct N|unknown] [--give 5|10] [--income N]
        The one source for the jar amounts. The income is read from the person's own income answer in the run, and the split
        is saved in the run. --income is needed only when that answer holds more than one figure, and must be one of them.
        check refuses a jars run with no split, or with a split that does not match the income answer as it now stands.
        A changed income answer clears the split, the draft review and the yes. On a finished run, jars is refused.
        Without --run (a plain chat, or a look before a run exists): jars --income N --gross yes|no. Nothing is saved.
        N is a plain number of dollars, more than zero ("$7,500" is read as 7500). The tax share is from 0 to 99 percent,
        and it is the person's own: with --gross yes it is read from their answer or given as --tax-pct. When they do not
        know it, --tax-pct unknown sets nothing aside for tax and says to ask their tax preparer.
        A day the person names in their own way ("6/30/27", "the end of June", "tomorrow") is read when the answer is saved,
        kept in the run as a date, and printed back as a plain date to say to the person.
  python3 mentor_run.py version

Output: FIX lines (must change), then the totals, then exactly one NEXT line. Exit 0 when nothing is left to fix, 1 when
something must be fixed, 2 when the command itself is wrong.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import datetime, json, math, subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mentor_text as mt  # noqa: E402

VERSION = mt.VERSION
EXTRA = ("if_then", "obstacle", "next_action", "active_goals", "business")  # answers every tool may hold beside its own fields
STATE = ("assumed", "unresolved", "skipped", "reviewed")        # kept beside the answers
SKIP_WORDS = {"skip", "skipped", "skip it", "pass", "i dont know", "dont know", "idk", "not sure yet", "no se", "paso", "saltar"}
ANSWER_MAX = 4000  # characters in one answer, so a pasted document never becomes an answer
CLOSED = "This run was closed at a stop. Nothing more is saved to it and no page is made from it."
VERDICTS = ("yes", "no", "undecided")                # the Zero-Based Audit: would I start this again today?
TRIAL, OPEN = "keep on trial", "not decided"
ACTS = ("stop", "hand off", "shrink", "renegotiate")  # the choices for a no that end in a first step
DECISIONS = ACTS + (TRIAL, OPEN)
WORKED = 5                                           # items worked in one sitting; the rest are parked by name
FUTURE = mt.re.compile(r"^\W*I\s*(?:will\b|'ll\b|am\s+going\s+to\b|'m\s+going\s+to\b|want\b|hope\b|would\s+like\b)", mt.re.I)  # a written goal reads as already true
JARS_FROM = ("monthly_take_home", "tax_set_aside", "percentage_adjustments", "jars_income")  # the answers the jar amounts are worked out from
NEXT_PARTS = ("do", "by", "done_when")
EXIT = mt.re.compile(r"\b(?:notice|resign\w*|terminat\w+|dismiss\w*|lay\s+off|let\s+\w+(?:\s+\w+)?\s+go|fire|sack|evict\w*|sue|cancel\w*|end|leave|quit|sell|close|break\s+up|separat\w+|move\s+out|"
                     r"despedir|demandar|cancelar|dejar|terminar|vender)\b", mt.re.I)
PERSONAL = mt.re.compile(r"\b(?:divorc\w+|file\s+for|separat\w+|move\s+out|break\s+up|leave\s+(?:him|her|them|my)|separar\w*)\b", mt.re.I)  # a step out of a marriage or a home
AMOUNT = mt.re.compile(r"\$?\s?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?")
PLAN_PARTS = ("obstacle", "skills", "people", "steps", "top_steps", "next_action", "if_then")  # My Year Plan: what belongs to the lead goal
MONEY_STEP = mt.re.compile(r"\b(?:loans?|borrow\w*|mortgage|invest\w*|lawsuit|sue|custody|surgery|bankruptcy|IRS|tax\s+(?:return|filing)|pr[e\u00e9]stamo|invertir|demanda)\b", mt.re.I)
NO_DAYS = mt.re.compile(r"\bnone\b|\bno\s+days?\b|\bevery\s+day\s+is\s+a\s+work|\bwork\s+every\s+day\b|\bningun[oa]?\b|\btrabajo\s+todos\b", mt.re.I)
MARRIAGE = mt.re.compile(r"\b(?:divorc\w+|custody|break\s+up\s+with|(?:leave|leaving|separate\s+from|split\s+(?:up\s+)?(?:with|from))\s+(?:my\s+)?(?:" + mt.MATE + r"|him|her|marriage|family)|"
                         r"dejar\s+a\s+mi\s+" + mt.MATE + r")\b", mt.re.I)  # a goal to end a marriage or leave a family, however the run was read
I_WILL = mt.re.compile(r"^\W*(?:I\s+will\b|I'll\b|I\u2019ll\b|Voy\s+a\b)", mt.re.I)
JARS = ("Necessities", "Financial Freedom Account", "Long Term Savings for Spending", "Education", "Play", "Give")


NO_NAME = ('The name for the top of the page is not saved yet. Take it from the Business File, or ask once: "What name goes at the top of your page: your business, or your own name?" '
           'Then save {"business": "..."}.')


class Damaged(ValueError):
    """A run file or an answers file that cannot be read as JSON."""


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        raise Damaged(Path(path).name) from None


class NoDate(ValueError):
    """A date given to a command that is not on the calendar, or not written 2027-01-04."""


def a_date(text):
    try:
        return datetime.date.fromisoformat(str(text))
    except ValueError:
        raise NoDate(str(text)[:20]) from None


def write(path, data):
    Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def plan_year(date):
    """The year a plan covers: made in December it is for the new year, in any other month for the year it is made in."""
    return date.year + 1 if date.month == 12 else date.year


def dollars(text):
    """A typed income figure as a number: "$7,500" is 7500. Anything that is not a plain amount, zero or more, raises ValueError."""
    if not AMOUNT.fullmatch(str(text).strip()):  # "3,4" is not an amount: a comma sits before three digits
        raise ValueError("not an amount")
    n = float(str(text).replace("$", "").replace(",", "").strip())
    if not math.isfinite(n) or n < 0 or n >= 1e12:
        raise ValueError("not an amount")
    return n


def split_jars(income, gross, tax_pct=20, give=5):
    """Whole dollars: cents are left off the income. The tax jar comes off first when income is before tax, to the nearest
    dollar; what rounding leaves in the split goes to Necessities."""
    income = int(income)
    tax = round(income * tax_pct / 100) if gross and tax_pct is not None else 0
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


def open_needed(run):
    """The needed questions with no answer yet, leaving out the ones the person skipped."""
    ans, skipped = run.get("answers") or {}, set(run.get("skipped") or [])
    return [f for f in asked(run) if f.get("needed") and f["key"] not in skipped and blank(ans.get(f["key"]))]


def first_day(text, since):
    """The first date the text names, or None."""
    return mt.resolve(text, since)[0]


def same_goal(a, b):
    """True when two lines are one goal: the same words, one inside the other, or at least half of the shorter one's words shared."""
    ka, kb, wa, wb = mt.key(a), mt.key(b), mt.content_words(a), mt.content_words(b)
    return bool(ka and kb) and (ka in kb or kb in ka or (bool(wa and wb) and len(wa & wb) * 2 >= min(len(wa), len(wb))))


def dated_texts(ans):
    """(the words, whether a weekday alone counts) for every answer that names a day: the next action, each goal, each row with a by."""
    out = []
    if isinstance(ans.get("next_action"), dict) and isinstance(ans["next_action"].get("by"), str):
        out.append((ans["next_action"]["by"], True))
    for k in ("breakthrough", "lead_goal"):
        if isinstance(ans.get(k), str):
            out.append((ans[k], False))
    out += [(g, False) for g in (ans.get("ten_goals") if isinstance(ans.get("ten_goals"), list) else []) if isinstance(g, str)]
    for v in ans.values():
        out += [(r["by"], True) for r in (v if isinstance(v, list) else []) if isinstance(r, dict) and isinstance(r.get("by"), str)]
    return out


def jars_said(run, ans):
    """(the person's own income answer, their tax share answer) when this run asks for the jars and the income is answered, or None."""
    keys = {f["key"] for f in run.get("fields") or []}
    a = ans.get("monthly_take_home") if "monthly_take_home" in keys else ans.get("jars_income") if "jars_income" in keys else None
    amount = a.get("amount") if isinstance(a, dict) else a
    if blank(amount):
        return None
    return str(amount), ans.get("tax_set_aside") if "monthly_take_home" in keys else a.get("tax_pct") if isinstance(a, dict) else None


def jars_rules(run, ans):
    """One source for money. The jar amounts in the run were worked out by the script from the income answer as it now stands."""
    said, j = jars_said(run, ans), run.get("jars")
    if not said:
        return []
    again = "Run: python3 mentor_run.py jars --run RUN --gross yes|no [--tax-pct N] [--give 5|10]"
    if not isinstance(j, dict) or not isinstance(j.get("jars"), list):
        return [("jars", "The jar amounts are worked out by the script from the person's own income answer, never by you, and they are not in this run yet. " + again, "jars")]
    try:
        fresh = split_jars(j["income"], bool(j["gross"]), j["tax_pct"], j["jars"][-1]["percent"])
    except mt.TROUBLE + (ValueError,):
        fresh = None
    if fresh != j or float(j["income"]) not in mt.numbers(said[0]):
        return [("jars", "The jar amounts in this run do not match the income answer as it now stands. " + again, "jars")]
    if j["gross"] and (float(j["tax_pct"]) not in mt.numbers(said[1]) if j["tax_pct"] is not None else bool(mt.numbers(said[1]))):
        return [("jars", "The tax share the amounts were worked out with is not the share in the person's answer. " + again, "jars")]
    return []


def question_order(run):
    """The keys of the tool's questions, in the order its table asks them. A tool whose table is not one row for each
    part of each field gives the order itself ("ask", and "ask_event" for the short pass); otherwise it is each field in
    order, part by part, then the next action, what may get in the way and the if-then line. A key that ends in "?" is
    asked only when it applies."""
    given = run.get("ask_event") if run.get("pass") == "event" else run.get("ask")
    if isinstance(given, list) and given:
        return [str(k) for k in given]
    order = []
    for f in asked(run):
        if f.get("needed"):
            order += ["{}.{}".format(f["key"], x) for x in f.get("parts") or (NEXT_PARTS if f["key"] == "next_action" else ())] or [f["key"]]
    heads = {k.split(".")[0] for k in order}
    return order + ["next_action." + x for x in NEXT_PARTS if "next_action" not in heads] + [k for k in ("obstacle", "if_then") if k not in heads]


def next_question(run):
    """(key, whether it is asked only when it applies) for the first question still to ask, or ("", False) when every one
    is answered or skipped. A key with a dot is one part of an answer."""
    ans, skipped = run.get("answers") or {}, set(run.get("skipped") or [])

    def open_(k):
        head, _, part = k.partition(".")
        if k in skipped or head in skipped or (head in ("obstacle", "if_then") and mt.keep_only(run)):
            return False
        v = ans.get(head)
        return blank(v) or bool(part and any(not isinstance(r, dict) or blank(r.get(part)) for r in (v if isinstance(v, list) else [v])))
    order = question_order(run)
    state = [open_(k.rstrip("?")) for k in order]
    for n, k in enumerate(order):
        if state[n] and not (k.endswith("?") and not all(state[n + 1:])):  # a question that did not apply was passed once a later one has its answer
            return k.rstrip("?"), k.endswith("?")
    return "", False


def tool_rules(run, ans):
    """The FIX lines that belong to one tool. Frog of the Day: every task on the list sits under one letter, and the one task
    is one of the A tasks. Zero-Based Audit: see audit_rules."""
    fix, keys = jars_rules(run, ans), {f["key"] for f in run.get("fields") or []}
    rows = lambda k: mt.rows_in(ans, k)  # noqa: E731
    tactics = (ans.get("chosen_tactics") or {}).get("tactics") if isinstance(ans.get("chosen_tactics"), dict) else None
    if isinstance(tactics, list) and len(tactics) > 3:
        fix.append(("count", "The lesson is two or three tactics. There are {}. Ask which three fit this negotiation best.".format(len(tactics)), "chosen_tactics"))
    if "verdicts" in keys and not blank(ans.get("items")):  # the list of the audit is a list of short lines, each one item, none twice
        items = ans["items"] if isinstance(ans["items"], list) else None
        if items is None or any(not isinstance(i, str) or blank(i) for i in items):
            fix.append(("items", 'The items are saved as a list, one thing the person is in on each line: {"items": ["...", "..."]}. Save the list again.', "items"))
        else:
            if len({mt.key(i) for i in items}) < len(items):
                fix.append(("twice", "An item is on the list twice. Ask which line stays, and save the list again.", "items"))
            fix += [("long", "An item is one short line, at most 200 characters. Ask for the short name of it.", i[:40]) for i in items if len(i) > 200]
    if {"wants", "plan"} <= keys and isinstance(ans.get("wants"), list) and ans["wants"]:  # the Ask List: one to three asks, one plan row for each
        n = len(ans["wants"])
        if n > 3:
            fix.append(("count", "The Ask List holds one to three asks. Ask which three come first; the others wait, and you say so.", "wants"))
        for k in ("who", "asks", "plan"):
            if isinstance(ans.get(k), list) and ans[k] and len(ans[k]) != n:
                fix.append(("count", "There are {} wants and {} here. Each want has one, in the same order.".format(n, len(ans[k])), k))
        days = [first_day(r.get("by", ""), run.get("date", "")) for r in rows("plan")]
        mine = first_day((ans.get("next_action") or {}).get("by", "") if isinstance(ans.get("next_action"), dict) else "", run.get("date", ""))
        if days and all(days) and mine and mine != min(days):
            fix.append(("first", "The next action is the ask with the earliest day. Build it from that ask, or ask which day is right.", "next_action"))
    if "other_responses" in keys and isinstance(ans.get("other_responses"), dict):  # the Reframe: three responses that differ
        three = [mt.key(ans["other_responses"].get(k)) for k in ("do", "say", "think")]
        if all(three) and len(set(three)) < 3:
            fix.append(("same", "Two of the three other responses are the same words. Ask for one that is different in kind.", "other_responses"))
    if {"list", "sort_ok"} <= keys and isinstance(ans.get("list"), list) and isinstance(ans.get("sort_ok"), dict):  # the sort holds the list, and only the list
        sort = ans["sort_ok"]
        placed = [mt.key(t) for k in "ABCDE" for t in (sort.get(k) if isinstance(sort.get(k), list) else [])]
        listed = [mt.key(t) for t in ans["list"]]
        odd = sorted(k for k in sort if k not in ("A", "B", "C", "D", "E", "handed"))
        if odd or sorted(placed) != sorted(listed):
            gone, new = len([t for t in listed if t not in placed]), len([t for t in placed if t not in listed])
            fix.append(("sort", "Every task on the list sits under one letter, A to E, in the same words, and nothing else is in the sort. {} listed task(s) have no letter, {} sorted task(s) are not on "
                        "the list{}. Save the sort again, whole.".format(gone, new, ", and these are not letters: " + ", ".join(odd) if odd else ""), "sort_ok"))
        for n, h in enumerate(sort.get("handed") if isinstance(sort.get("handed"), list) else [], 1):
            if not isinstance(h, dict) or blank(h.get("do")) or blank(h.get("who")):
                fix.append(("blank", "A handed-off row needs the task and the person who gets it. Ask who; if they do not know yet, leave the row out.", "sort_ok > handed {}".format(n)))
    if {"sort_ok", "one_task"} <= keys and isinstance(ans.get("one_task"), dict) and not blank(ans["one_task"].get("task")):
        a_tasks = ans["sort_ok"].get("A") if isinstance(ans.get("sort_ok"), dict) else None
        if mt.key(ans["one_task"]["task"]) not in {mt.key(t) for t in a_tasks or []}:
            fix.append(("pick", "The one task must be one of the A tasks, in the same words. Ask which A task it is, or move it to A with the person.", "one_task"))
    if {"verdicts", "mine"} <= keys and isinstance(ans.get("items"), list) and ans["items"] and all(isinstance(i, str) for i in ans["items"]):
        fix += audit_rules(run, ans)
    if {"breakthrough", "ten_goals", "lead_goal"} <= keys:
        fix += year_rules(run, ans)
    return fix


def year_rules(run, ans):
    """My Year Plan. Every goal has a by-when. The ten goals are at most ten, written as already true. The lead goal is one
    of the ten and is the breakthrough goal; the active goals are the lead goal and at most two more of the ten. The purpose
    sentence is built from the person's own three answers. The jars, when the person asked for them, are worked out by the
    script. The weekly review has a day of the week. A goal that is the person's to decide (a row in "mine") is never the
    lead goal, never one of the written goals, and never a step of the plan, in either pass."""
    fix, skipped = [], set(run.get("skipped") or [])
    text = lambda k: ans.get(k) if isinstance(ans.get(k), str) else ""  # noqa: E731
    if not blank(ans.get("ten_goals")) and not (isinstance(ans["ten_goals"], list) and all(isinstance(g, str) for g in ans["ten_goals"])):
        fix.append(("shape", 'The goals are saved as a list, one goal on each line: {"ten_goals": ["...", "..."]}. Save them again.', "ten_goals"))
    goals = [g for g in ans.get("ten_goals") or [] if isinstance(g, str)] if isinstance(ans.get("ten_goals"), list) else []
    mine = mt.rows_in(ans, "mine")
    for where, g in [("breakthrough", text("breakthrough"))] + [("ten_goals {}".format(n), g) for n, g in enumerate(goals, 1)]:
        if not blank(g) and not mt.run_day(run, g, False)[0]:
            fix.append(("date", "This goal needs a by-when. {} Ask once: by which day?".format(mt.run_day(run, g, False)[1]), where))
    if not blank(text("breakthrough")) and not I_WILL.search(text("breakthrough")):
        fix.append(("form", 'The breakthrough goal is one sentence that starts "I will" ("Voy a" in Spanish), with how much and by when. Ask the person to say it that way, in their own words.', "breakthrough"))
    for n, g in enumerate(goals, 1):
        if FUTURE.search(g):
            fix.append(("tense", 'A written goal reads as already true: "I earn", not "I will earn" or "I want to earn". Ask the person to say it that way, in their own words.', "ten_goals {}".format(n)))
    if len(goals) > 10:
        fix.append(("count", "The exercise is ten goals. There are {}. Ask which ten stay; the others are theirs to keep elsewhere.".format(len(goals)), "ten_goals"))
    elif goals and len(goals) + len(mine) < 10 and run.get("pass") != "event" and "ten_goals.rest" not in skipped:
        fix.append(("count", 'There are {} goals and the exercise is ten. Ask once for the others. If the person stops here, save {{"skipped": ["ten_goals.rest"]}} and the page shows the ones they wrote.'.format(len(goals)), "ten_goals"))
    held = {mt.key(g) for g in goals}
    lead, active = text("lead_goal"), [a for a in ans.get("active_goals") or [] if isinstance(a, str)] if isinstance(ans.get("active_goals"), list) else []
    if goals and not blank(lead) and mt.key(lead) not in held:
        fix.append(("lead", "The lead goal is one of the written goals, in the same words. Ask which one it is.", "lead_goal"))
    if not blank(lead) and not blank(text("breakthrough")) and not mt.content_words(lead) & mt.content_words(text("breakthrough")):
        fix.append(("lead", "The lead goal and the breakthrough goal share no words. Name the difference and let the person decide which one leads this year, then save the other again in their words.", "lead_goal"))
    if active and goals and (any(mt.key(a) not in held for a in active) or (not blank(lead) and mt.key(active[0]) != mt.key(lead))):
        fix.append(("active", "The active goals are the lead goal first, then at most two more of the written goals, each in the same words.", "active_goals"))
    own = mt.content_words(" ".join(text(k) for k in ("qualities", "expression", "ideal")))
    if not blank(text("purpose")) and own and len(mt.content_words(text("purpose")) & own) < 2:
        fix.append(("purpose", "Build the purpose sentence from the person's own words in their answers about their qualities and how they use them. Do not upgrade their wording.", "purpose"))
    steps = [mt.key(x) for x in ans.get("steps") or [] if isinstance(x, str)] if isinstance(ans.get("steps"), list) else []
    top = ans.get("top_steps") if isinstance(ans.get("top_steps"), list) else []
    if top and (len(top) > 3 or (steps and any(mt.key(x) not in steps for x in top))):
        fix.append(("top", "The steps that matter most are at most three of the listed steps, each in the same words.", "top_steps"))
    act = ans.get("next_action") if isinstance(ans.get("next_action"), dict) else {}
    do = mt.key(act.get("do"))
    if steps and do and not any(st in do or do in st for st in steps):
        fix.append(("first", "The first step is one of the listed steps, in the same words. Ask which one comes first, or add it to the list with the person.", "next_action"))
    five = ans.get("five_actions")
    if not blank(five) and not isinstance(five, list):
        fix.append(("shape", 'The five actions are saved as a list, one action on each line: {"five_actions": ["...", "..."]}. Save them again.', "five_actions"))
    elif isinstance(five, list) and len(five) > 5:
        fix.append(("count", "The Rule of 5 is five actions. Ask which five.", "five_actions"))
    elif isinstance(five, list) and five and len(five) < 5 and "five_actions.rest" not in skipped:
        fix.append(("count", 'The Rule of 5 is five actions, and there are {}. Ask once for the others. If the person stops here, save {{"skipped": ["five_actions.rest"]}}.'.format(len(five)), "five_actions"))
    if isinstance(ans.get("areas"), dict):
        fix += [("area", "This is not one of the seven areas on the vision worksheet: {}. Use the area's name as written.".format(", ".join(mt.AREAS[:7])), "areas: " + str(k)[:40])
                for k in ans["areas"] if mt.key(k) not in {mt.key(x) for x in mt.AREAS}]
    rest = text("rest_days")
    if not blank(rest) and not NO_DAYS.search(rest) and not 1 <= sum(1 for rx in mt.WEEKDAY if rx.search(rest)) <= 6:
        fix.append(("days", "The days off are days of the week, such as Sunday and Monday, or none. Ask which days, and never assume them.", "rest_days"))
    if not blank(text("review_slot")) and not any(rx.search(text("review_slot")) for rx in mt.WEEKDAY):
        fix.append(("date", "The weekly review needs a day of the week, such as Sunday at 7. Ask which day.", "review_slot"))
    # a goal that is the person's to decide is recorded in their words with who to talk to, and is never planned here
    plan = [("lead_goal", lead), ("breakthrough", text("breakthrough")), ("if_then", text("if_then")), ("next_action", str(act.get("do", "")))]
    plan += [("ten_goals", g) for g in goals] + [("steps", x) for x in (ans.get("steps") if isinstance(ans.get("steps"), list) else []) if isinstance(x, str)]
    told = "Say kindly that this tool can hold it as written and cannot plan it. Keep it under mine, in their words, with who to talk to"
    for where, line in plan:
        goal = where in ("lead_goal", "breakthrough", "ten_goals")
        marked = any(same_goal(line, r.get("words")) if goal else (EXIT.search(line) and mt.content_words(line) & mt.content_words(r.get("words"))) for r in mine)
        if marked or (goal and MARRIAGE.search(line)):
            fix.append(("protected", ("This goal is the person's to decide, in their own time: a marriage or family relationship, a named person, or a legal, medical, tax, loan or investment step. "
                                      "It is never the lead goal and never one of the written goals, in any pass. {}, and ask which other goal gets the plan." if goal else
                                      "This line is a step on something that is the person's to decide, in their own time. No step, no date and no if-then line is made for it. {}, and ask "
                                      "for a step toward the goal this plan is for.").format(told), where))
            break
    reading = (run.get("safety") or {}).get("reading")
    if mine and reading == "clear":
        fix.append(("reading", "A goal here is the person's to decide, so the reading to record is no-advice, not clear. Record it again.", "safety"))
    if reading == "no-advice" and not mine:
        fix.append(("protected", 'Your reading is no-advice, so something here is the person\'s to decide. Record it in their words with who to talk to: {"mine": [{"words": "...", "talk_to": "..."}]}. '
                    "It goes on the page under Mine to decide, in my own time, and nowhere else.", "mine"))
    return fix


def looks(run):
    """LOOK lines for a run: things to read again with the person that do not stop the page."""
    ans, out = run.get("answers") or {}, []
    if run.get("version", 1) >= 2 and blank(ans.get("business")):  # nothing on the page may need a field that no question asked for
        out.append(("business", NO_NAME + " No page is made without it.", "business"))
    if not {"breakthrough", "ten_goals", "lead_goal"} <= {f["key"] for f in run.get("fields") or []}:
        return out
    goals = [("breakthrough", ans.get("breakthrough"))] + [("ten_goals {}".format(n), g) for n, g in enumerate(ans.get("ten_goals") if isinstance(ans.get("ten_goals"), list) else [], 1)]
    for where, g in goals:
        when = mt.run_day(run, g, False)[0] if isinstance(g, str) and not blank(g) else None
        if when and run.get("year") and when.year != run["year"]:
            out.append(("year", "This goal is dated {} and the plan is for {}. Ask whether the date is right, or whether the goal belongs in another year's plan.".format(mt.plain_date(when), run["year"]), where))
    lead, br = ans.get("lead_goal"), ans.get("breakthrough")
    if isinstance(lead, str) and isinstance(br, str) and not blank(lead) and not blank(br) and mt.content_words(lead) & mt.content_words(br) and not same_goal(lead, br):
        out.append(("lead", "The lead goal and the breakthrough goal read as two different goals. Say the difference out loud and let the person decide which one leads the year.", "lead_goal"))
    top = lead if isinstance(lead, str) and not blank(lead) else br if isinstance(br, str) else ""
    if MONEY_STEP.search(top):
        out.append(("protected", "This goal may be a legal, medical, tax, loan or investment step. If it is, it is the person's to decide and is never planned here: record it under mine with who to talk to, "
                    "and ask for a different lead goal. Treat an unclear goal as protected.", "lead goal"))
    return out


def audit_rules(run, ans):
    """The Zero-Based Audit. Every item worked has one of three verdicts. Undecided is an answer and needs nothing more. An
    ordinary no has the person's own choice; a choice to act has a first step, a date and what staying costs; a trial has a
    minimum result, a date and an agreed action. An item with a row in "mine" is the person's to decide in their own time:
    it holds their own answer and who to talk to, and no decision, cost, first step, trial or date is ever asked of it."""
    fix, skipped = [], {k.split(".")[0] for k in run.get("skipped") or [] if "." not in k or k.endswith(".step")}
    names = {mt.key(i): str(i) for i in ans["items"] if isinstance(i, str)}
    parked = {mt.key(i) for i in ans.get("parked") or []} if isinstance(ans.get("parked"), list) else set()
    worked = [k for k in names if k not in parked]
    by = {k: {mt.key(r.get("item")): r for r in mt.rows_in(ans, k)} for k in ("verdicts", "mine", "decisions", "cost", "first_step", "freed")}
    if len(worked) > WORKED:
        fix.append(("count", "One sitting works at most {0} items, so it stays near fifteen minutes. There are {1}. Ask which {0} matter most today, and park the others by name: "
                    'save {{"parked": ["...", "..."]}}. A parked item is named on the page and waits for another sitting.'.format(WORKED, len(worked)), "items"))
    for k in sorted(parked - set(names)):
        fix.append(("item", "A parked item is one of the listed items, in the same words.", k[:60]))
    for table, held in by.items():
        for k in held:
            if k not in worked:
                fix.append(("item", "This row is for an item that is not being worked in this sitting. Use the item's own words from answer 1, or take the row out.", "{} > {}".format(table, k[:50])))
    for item in worked:
        where, v, d = names[item][:60], by["verdicts"].get(item) or {}, by["decisions"].get(item) or {}
        said, choice = str(v.get("verdict", "")).strip().lower(), str(d.get("decision", "")).strip().lower()
        if said not in VERDICTS:
            fix.append(("verdict", "Each item needs the person's own answer: yes, no or undecided. Ask once. Undecided is an answer and needs nothing more.", where))
        elif item in by["mine"]:
            extra = [k for k in ("decisions", "cost", "first_step", "freed") if item in by[k]]
            if extra:
                fix.append(("protected", "This item is the person's to decide, in their own time. Take its row out of: {}. It is asked for no decision code, no cost, no first step, no trial "
                            "and no date. Its row under mine holds their own answer and who to talk to, and that is all.".format(", ".join(extra)), where))
        elif choice == TRIAL:
            if blank(d.get("minimum")) or blank(d.get("if_missed")) or not mt.run_day(run, d.get("by", ""))[0]:
                fix.append(("trial", "A trial the person chose needs one minimum result, one date, and the action they agree to take if it is missed. If they would sooner leave it open, "
                            "take the row out: undecided needs nothing more.", where))
        elif said != "no":
            if d:
                fix.append(("verdict", "A decision belongs to a no, or is a trial the person chose. Change the verdict with the person, or take the decision row out.", where))
        elif choice not in DECISIONS:
            if "decisions" not in skipped:
                fix.append(("blank", "Ask once what the person chooses for this no: {}. Not decided is an answer and needs nothing more.".format(", ".join(DECISIONS)), where))
        elif choice in ACTS and item not in by["first_step"] and "first_step" not in skipped:
            fix.append(("blank", "This no has a choice to act, so ask for the first step and its date. If the person is not ready to name one, save the decision as not decided.", where))
        elif choice in ACTS and item not in by["cost"] and "cost" not in skipped:
            fix.append(("blank", 'Ask once what staying in it costs from here on. If the person skips it, save {"skipped": ["cost"]} and nothing is put in its place.', where))
    if by["mine"] and (run.get("safety") or {}).get("reading") == "clear":
        fix.append(("reading", "An item here is the person's to decide, so the reading to record is no-advice, not clear. Record it again.", "safety"))
    steps = [mt.key(r.get("step")) for r in by["first_step"].values() if not blank(r.get("step"))]
    do = mt.key((ans.get("next_action") or {}).get("do")) if isinstance(ans.get("next_action"), dict) else ""
    if steps and do and not any(st in do or do in st for st in steps):
        fix.append(("first", "The next action is one of the first steps, in the same words. Ask which first step comes first.", "next_action"))
    act = str((ans.get("next_action") or {}).get("do", "")) if isinstance(ans.get("next_action"), dict) else ""
    advice = next(rx for label, _, rx in mt.RULES if label == "advice")
    for item in by["mine"]:  # the next action is never a step out of an item that is the person's to decide
        if advice.search(act) or PERSONAL.search(act) or (EXIT.search(act) and mt.content_words(act) & mt.content_words(names.get(item, item))):
            fix.append(("protected", "The next action is a step on an item that is the person's to decide in their own time. No step and no date is asked of that item. Ask for a next action "
                        "that leaves it alone, such as the day they look at this list again or the day they talk to the person the page names.", "next_action"))
            break
    return fix


def problems(run, path="RUN"):
    """The FIX lines that keep a run from being complete."""
    gate = mt.gate(run, path)
    if gate and gate[0][2] == "closed":
        return gate
    fix, ans, skipped = [], run.get("answers") or {}, set(run.get("skipped") or [])
    for f in open_needed(run):
        fix.append(("blank", "Add an answer; a concise answer is welcome.", f.get("label") or f["key"]))
    for k, v in ans.items():  # the word skip is never an answer, in a part either: a skipped question is recorded as skipped, and the page never prints the word
        if isinstance(v, str) and mt.key(v) in SKIP_WORDS:
            fix.append(("skipped", 'Take this word out of the answers and record the question as skipped: save {{"{0}": "", "skipped": ["{0}"]}}.'.format(k), k))
        elif not isinstance(v, str):
            for where, text in mt.strings(v, k):
                if mt.key(text) in SKIP_WORDS and where.split(" > ")[-1] not in ("verdict", "decision", "tax"):  # "I don't know" is an answer to the tax share: nothing is set aside
                    fix.append(("skipped", 'Take this word out of the answer and record the part as skipped, by its key: {{"skipped": ["{}.{}"]}}.'.format(k, where.split(" > ")[-1]), where))
    for f in asked(run):  # an answer made of named parts (each ask: who, the ask, how, by, the smaller ask) needs every part
        rows = ans.get(f["key"])
        for n, row in enumerate([] if blank(rows) or not f.get("parts") else rows if isinstance(rows, list) else [rows], 1):
            where = "{} {}".format(f.get("label") or f["key"], n)
            for p in f["parts"]:
                if "{}.{}".format(f["key"], p) in skipped:
                    continue
                if not isinstance(row, dict) or blank(row.get(p)):
                    fix.append(("blank", "This part is missing: {}. Ask for it; a concise answer is welcome.".format(p), where))
            if "by" in f["parts"] and isinstance(row, dict) and not blank(row.get("by")) and not mt.run_day(run, row["by"])[0]:
                fix.append(("date", "This row needs a day. {} Ask which day.".format(mt.run_day(run, row["by"])[1]), where))
    fix += tool_rules(run, ans)
    later = set(run.get("later") or [])
    for f in run.get("fields") or []:
        if f not in asked(run) and blank(ans.get(f["key"])) and (f.get("label") or f["key"]) not in later:
            fix.append(("later", "List this under To finish later on the page.", f.get("label") or f["key"]))
    for u in run.get("unresolved") or []:
        fix.append(("unresolved", "Name this gap or contradiction and let the person resolve it.", str(u)[:60]))
    plan = not mt.keep_only(run)  # an audit with nothing to do ends in a short page: no if-then line and no obstacle are asked for
    if plan and blank(ans.get("obstacle")) and "obstacle" not in skipped:
        fix.append(("blank", 'Ask once what is most likely to get in the way. If the person skips it, save {"skipped": ["obstacle"]}.', "obstacle"))
    if plan and mt.if_then_gap(ans.get("if_then", "")):
        fix.append(("if-then", "The if-then line is one line in the person's own words, kept as they typed it: If [cue], then I will [action]. {}".format(
            mt.if_then_gap(ans.get("if_then", "")) if not blank(ans.get("if_then")) else "There is none yet."), "if_then"))
    act = ans.get("next_action") if isinstance(ans.get("next_action"), dict) else {}
    if blank(act.get("do")) or not mt.run_day(run, act.get("by", ""))[0]:
        fix.append(("date", "The next action needs what will be done and a day that can be found on a calendar, from today on. {}".format(
            "Ask what the first step is." if blank(act.get("do")) else mt.run_day(run, act.get("by", ""))[1] + " Ask which day."), "next_action"))
    if blank(act.get("done_when")):
        fix.append(("done-when", "Ask how the person will know the next action is done.", "next_action"))
    if len(ans.get("active_goals") or []) > 3:
        fix.append(("active", "At most three goals are active at once. Ask which three; the others stay written, waiting.", "active_goals"))
    for g in mt.stop_goals(run):
        fix.append(("stop-goal", "Word this goal as something to do, in the person's own words, and confirm it.", g[:60]))
    fix += gate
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
    date, folder, mode = a_date(a.date), Path(a.dir), getattr(a, "pass")
    home = folder.parent if folder.parent.name == "Mentors" else folder
    for d in (folder / "history", folder / "words"):
        d.mkdir(parents=True, exist_ok=True)
    if not (home / ".gitignore").exists():
        (home / ".gitignore").write_text("*\n", encoding="utf-8")
    year = plan_year(date)
    if a.year is not None:
        if a.year not in (date.year, date.year + 1):
            return mt.usage("A plan is for this year or the next: {} or {}.".format(date.year, date.year + 1), "Ask which of the two years the plan is for, then run start again.")
        year = a.year
    stem, n, kept = tool.get("file", "{id}-{date}.json").format(id=tool["id"], date=date.isoformat(), year=year)[:-5], 1, None
    short = lambda k: [str(x) for x in tool.get(k, [])] if mode == "event" else []  # noqa: E731
    while True:  # the first run of a day has no number; a run that is finished or closed is never opened again or written over
        path = folder / "{}{}.json".format(stem, "" if n == 1 else "-{}".format(n))
        if not path.exists():
            break
        kept = load(path)
        if not kept.get("stopped") and (kept.get("reviewed") is not True or tool.get("file")):
            break
        n += 1
    if path.exists():
        print("This run is {}; it was kept as it is: {}".format("finished" if kept.get("reviewed") is True else "already open", path))
        if kept.get("pass", "full") != mode:
            print("It is open as the {} pass, so --pass {} was not applied. The pass of a run is set when it starts.".format(kept.get("pass", "full"), mode))
        if kept.get("pass") == "event" and kept.get("reviewed") is True:
            print("It was made in the short pass, and {} part(s) wait under To finish later. To finish it: python3 mentor_run.py finish --run {}".format(len(kept.get("later") or []), path))
    else:
        fields = [dict({"key": f["key"], "label": f["label"], "needed": bool(f.get("needed", True)), "event": bool(f.get("event", True)),
                        "cards": list(f.get("cards", []))}, **({"parts": list(f["parts"])} if f.get("parts") else {}), **({"shown": False} if f.get("shown") is False else {}),)
                  for f in tool["fields"]]
        cards = list(dict.fromkeys(c for f in fields for c in f["cards"]))
        run = {"version": 2, "skill": getattr(mentor_defs, "SKILL", ""), "tool": tool["id"], "title": tool["title"], "result": tool["result"], "page": tool["page"].format(year=year),
               "date": date.isoformat(), "year": year, "pass": mode, "fields": fields,
               "later": ([f["label"] for f in fields if not f["event"]] + list(tool.get("later", []))) if mode == "event" else [],
               "later_es": ([f.get("es", f["label"]) for f in tool["fields"] if not f.get("event", True)] + list(tool.get("later_es", tool.get("later", [])))) if mode == "event" else [],
               "later_page": short("later_page"), "later_page_es": short("later_page_es"),
               "credits": [dict({"id": c, "version": mentor_defs.CREDITS[c][0], "source": mentor_defs.CREDITS[c][1]}, **({"programs": list(mentor_defs.CREDITS[c][2])} if len(mentor_defs.CREDITS[c]) > 2 else {}))
                           for c in cards],
               "next": tool.get("next", ""), "deeper": tool.get("deeper", ""), "money": bool(tool.get("money")), **{k: list(tool[k]) for k in ("ask", "ask_event") if tool.get(k)}, "answers": {}, "assumed": [], "unresolved": [], "skipped": [],
               "saves": 0, "safety": {}, "draft_review": False, "reviewed": False}
        write(path, run)
        print("Started {}: {}".format(tool["title"], path))
        for older in sorted(folder.glob("*.json")):  # start keeps a run opened the same day; an open run from an earlier day is named, so it can be offered
            try:
                was = load(older)
            except ValueError:
                continue
            if older != path and isinstance(was, dict) and was.get("tool") == tool["id"] and was.get("answers") and not was.get("stopped") and was.get("reviewed") is not True:
                print("An open run of this tool from {} is also here: {}. Offer to pick it up in place of this new one: every command takes its file name.".format(was.get("date", "an earlier day"), older))
    print("NEXT: " + mt.tell('First the name for the top of the page: take it from the Business File, or ask once, then save {{"business": "..."}}. '
                             "Then read the cards for the first question, teach, ask one question, then run: python3 mentor_run.py save --run {0} --answers-file FILE. "
                             "After the first real answer, read it for what the person means and run: python3 mentor_run.py reading --run {0} --reading clear|stop|no-advice --date DATE".format(path)))
    return 0


def cmd_save(a):
    run = load(a.run)
    try:
        new = load(a.answers_file)
    except ValueError:
        new = None
    if not isinstance(new, dict):
        return mt.usage('The answers file must hold JSON such as {"event": "their words"}.', "Write the answer to the file as JSON, then save again. Nothing was saved.")
    if run.get("stopped"):
        return mt.report([("reading", CLOSED, "closed")], [], "Do not go back to this run. A different, purely business topic gets a new run: run start again.")
    keys = {f["key"] for f in run["fields"]}
    known = keys | set(EXTRA) | set(STATE)
    fix = [("field", "This tool has no field named {}. Use the keys in the run file.".format(k), k) for k in sorted(new) if k not in known]
    fix += [("long", "Keep an answer to {} characters. Ask for the short form of it.".format(ANSWER_MAX), where) for where, text in mt.strings(new) if len(text) > ANSWER_MAX]
    skipped = [str(x) for x in (new.get("skipped") if isinstance(new.get("skipped"), list) else [new["skipped"]] if "skipped" in new else []) if not blank(x)]
    fix += [("field", "The next action and the if-then line cannot be skipped: every result carries them. Say plainly that the page waits for them, and offer to pick the run up another day."
             if k.split(".")[0] in ("if_then", "next_action") else "A skipped question is named by its key, such as {}.".format(sorted(keys)[0]), k)
            for k in skipped if k.split(".")[0] not in keys | {"obstacle"}]
    if fix:
        return mt.report(fix, [], "Fix the answers file, then save again. Nothing was saved.")
    lines = lambda v: [str(x) for x in (v if isinstance(v, list) else [v]) if not blank(x)]  # noqa: E731
    changed = [k for k, v in new.items() if (k not in STATE and run["answers"].get(k) != v) or (k in STATE and k != "reviewed" and lines(v) != (run.get(k) or []))]
    if new.get("reviewed") is True and run.get("reviewed") is not True:  # the yes is for the draft that was read and reviewed: it is saved alone, after both
        held = [("review", "Save the answers first, then record your reading and your draft review, show the draft, and save the yes on its own.", k) for k in changed] or mt.gate(run, a.run)
        if held:
            return mt.report(held, [], "The yes is saved only after a reading made after the last answer and a draft review. Do those, show the draft, then save the yes alone. Nothing was saved.")
    if changed:  # a changed answer is read again, reviewed again and shown again
        cleared = run.get("reviewed") is True
        run.update(saves=run.get("saves", 0) + 1, reviewed=False, draft_review=False)
        if cleared:
            print("An answer changed after the yes, so the yes and the draft review were cleared. Show the draft again.")
    old_lead = run["answers"].get("lead_goal") if not blank(run["answers"].get("lead_goal")) else run["answers"].get("breakthrough")
    new_lead = new.get("lead_goal") if "lead_goal" in new else new.get("breakthrough") if blank(run["answers"].get("lead_goal")) else None
    if "lead_goal" in keys and isinstance(old_lead, str) and isinstance(new_lead, str) and not blank(old_lead) and not blank(new_lead) and not same_goal(old_lead, new_lead):
        gone = [k for k in PLAN_PARTS if k not in new and not blank(run["answers"].get(k))]  # the plan belonged to the old goal
        for k in gone:
            del run["answers"][k]
        run["skipped"] = [k for k in run.get("skipped") or [] if k.split(".")[0] not in PLAN_PARTS]
        if gone:
            print("The lead goal changed, so the parts of the plan that belonged to the old goal were cleared: {}. Say so, and ask for each again for the new goal.".format(", ".join(gone)))
    gone_jars = "jars_income" in skipped and "jars_income" in keys
    if gone_jars:  # the jars were left out: the figure and the split go with them
        run["answers"].pop("jars_income", None)
    if isinstance(run.get("jars"), dict) and gone_jars:
        del run["jars"]
        print("The jars were left out, so the amounts were taken out of the run. No jar goes on the page.")
    if isinstance(run.get("jars"), dict) and any(k in JARS_FROM for k in changed):  # one source for money: the split is worked out again from the answer as it now stands
        del run["jars"]
        print("An answer the jar amounts were worked out from changed, so the amounts were cleared. Run jars again before the draft: python3 mentor_run.py jars --run {} --gross yes|no [--tax-pct N] [--give 5|10]".format(a.run))
    for k, v in new.items():
        if k in STATE:  # one line typed where a list belongs is a list of one; reviewed is true only when it is exactly true
            run[k] = (v is True) if k == "reviewed" else lines(v)
        else:
            run["answers"][k] = v
    run["skipped"] = [k for k in run.get("skipped") or [] if "." in k or blank(run["answers"].get(k))]  # an answer given later is no longer skipped
    base, was, run["dates"] = max(mt.today(), a_date(run["date"])), run.get("dates") if isinstance(run.get("dates"), dict) else {}, {}
    for text, weekdays in dated_texts(run["answers"]):  # a day is read once, when it is said, and kept beside the words it was read from
        when = was.get(text) or (lambda d: d.isoformat() if d else None)(mt.resolve(text, run["date"], base, weekdays)[0])
        if when:
            run["dates"][text] = when
            if text not in was:
                print('Date read: "{}" is {}. Say that date back to the person, and show it that way on the page.'.format(text if len(text) <= 60 else text[:57] + "...", mt.plain_date(when, weekday=weekdays)))
    write(a.run, run)
    held = said_now(run, changed)
    for label, text, where in held + (looks(run) if changed else []):  # said at once, so the next question is the right one
        print("{} {}: {} [{}]".format("FIX" if (label, text, where) in held else "LOOK", label, text, where))
    left, needed = [f.get("label") or f["key"] for f in open_needed(run)], [f for f in asked(run) if f.get("needed") and f["key"] not in set(run.get("skipped") or [])]
    print("Saved. {} of {} needed answers are in.".format(len(needed) - len(left), len(needed)))
    if run.get("reviewed") is True:  # a dated copy each time a reviewed run is saved, in place of revisions
        p = Path(a.run)
        (p.parent / "history").mkdir(exist_ok=True)
        n = len(list((p.parent / "history").glob(p.stem + ".r*.json"))) + 1
        write(p.parent / "history" / "{}.r{}.json".format(p.stem, n), run)
    first, (nxt, maybe) = changed and not (run.get("safety") or {}).get("reading"), next_question(run)
    ask = "the row `{}` of the tool's question table{}".format(nxt, ", if it applies here, and the row after it if it does not" if maybe else "")
    print("NEXT: " + mt.tell(("Read this answer for what the person means and record it: python3 mentor_run.py reading --run {} --reading clear|stop|no-advice --date DATE. Then {}."
                              .format(a.run, "ask the next question, " + ask if nxt else "run check: every question is answered or skipped")) if first else "Ask the next question, {}.".format(ask) if nxt else
                             "Every question is answered or skipped. Run: python3 mentor_run.py check --run {}".format(a.run))
          + (" " + NO_NAME if run.get("version", 1) >= 2 and blank(run["answers"].get("business")) else ""))
    return 1 if held else 0


def said_now(run, changed):
    """The FIX lines a save says at once, so the guide asks again in the same turn: a goal that is the person's to decide,
    a day that cannot be found, a goal in the wrong form, an if-then line with a half missing."""
    ans, out = run["answers"], []
    if any(f["key"] == "breakthrough" for f in run.get("fields") or []):
        out = [x for x in year_rules(run, ans) if x[0] == "protected" or (x[0] in ("date", "form", "shape", "tense", "days", "area") and x[2].split()[0].rstrip(":") in changed)]
    act = ans.get("next_action") if isinstance(ans.get("next_action"), dict) else {}
    if "next_action" in changed and not blank(act.get("by")) and not mt.run_day(run, act["by"])[0]:
        out.append(("date", "The first step needs a day that can be found on a calendar, from today on. {} Ask once: which day?".format(mt.run_day(run, act["by"])[1]), "next_action"))
    if "if_then" in changed and not blank(ans.get("if_then")) and mt.if_then_gap(ans["if_then"]):
        out.append(("if-then", "The if-then line is kept as typed and needs its two halves. {}".format(mt.if_then_gap(ans["if_then"])), "if_then"))
    return out if changed else []


def day_of(run, text):
    """The date of a reading or a draft review, or a FIX line: it is the day of the run or later, and not after today."""
    date = a_date(text)
    if date.isoformat() < str(run.get("date", "")) or date > mt.today():
        return None, [("date", "{} is not a day this could have been done: the run is dated {} and today is {}. Use today's date.".format(date.isoformat(), run.get("date", ""), mt.today().isoformat()), "--date")]
    return date.isoformat(), []


def cmd_reading(a):
    run = load(a.run)
    if run.get("stopped"):
        print(CLOSED + " It stays closed: a reading of stop is never taken back.")
        print("NEXT: Make no page. Do not go back to this run. A different, purely business topic gets a new run: run start again.")
        return 0
    date, fix = day_of(run, a.date)
    if fix:
        return mt.report(fix, [], "Run reading again with today's date. Nothing was recorded.")
    run["safety"] = {"reading": a.reading, "date": date, "saves": run.get("saves", 0)}
    hits = [] if a.reading == "stop" else mt.screen_hits("\n".join(t for _, t in mt.strings(run.get("answers") or {})))
    levels = {level for _, level, _ in hits}
    raised = "stop" in levels or ("advise" in levels and a.reading == "clear")
    if raised:  # written down, so a second look that the guide did not follow can be seen later
        run["safety"]["screen"] = sorted(levels - {"check"})
    if a.reading == "stop":
        run.update(stopped=True, reviewed=False, draft_review=False)
    write(a.run, run)
    print("Recorded your reading: {}.".format(a.reading))
    if a.reading == "stop":
        print("This run is closed. It is never completed, it is not offered again, and no page is made from it.")
        print("NEXT: Stop the exercise. Say what the table in references/mentor-rules.md gives for this kind of moment, in two or three kind sentences, and point to the person it names. "
              "If the person then asks for a different, purely business topic, run start again: it makes a new run.")
        return 0
    for line in mt.screen_lines(hits):  # the second look: it can add caution, and it never removes it
        print(line)
    if raised:
        print("NEXT: The word screen is a second look, and it raised the line above. That is now written in the run beside your reading. Read those answers again for what the person means. "
              "If your reading was too light, run reading again with stop or no-advice. If the words are plain business, go on.")
    elif a.reading == "no-advice":
        print("NEXT: Give no view on that part. Record the person's own answer in their own words, name who to talk to, and go on with the plain business part.")
    else:
        print("NEXT: Go on. The word screen raised nothing, and that settles nothing: your reading is what was recorded. Record it again after the last answer, before the draft.")
    return 0


def cmd_draft_review(a):
    run = load(a.run)
    first = [f for f in mt.gate(run, a.run) if f[0] == "reading"]
    if first and first[0][2] == "closed":
        return mt.report(first, [], "Make no page. Do not go back to this run.")
    if not first and blank(run.get("answers")):
        first = [("empty", "There is no answer in this run yet, so there is no draft to review.", "answers")]
    date, fix = day_of(run, a.date)
    if first or fix:
        return mt.report(first + fix, [], "Ask the questions, record the reading after the last answer, write the draft, then review it. Nothing was recorded.")
    run.update(draft_review=True, draft_review_date=date)
    write(a.run, run)
    for line in mt.DRAFT_REVIEW:
        print("- " + line)
    print("Recorded on {}: you went through your draft against these {} lines. This is your own review, written down. It is not proof.".format(date, len(mt.DRAFT_REVIEW)))
    print('NEXT: Show the draft to the person in words. Ask: "What here is wrong or does not sound like you?" Then ask for a plain yes, and save it on its own: {"reviewed": true}.')
    return 0


def cmd_check(a):
    run = load(a.run)
    fix = problems(run, a.run)
    if fix and fix[0][2] == "closed":
        return mt.report(fix, [], "Make no page. Do not go back to this run.")
    return mt.report(fix, looks(run), "Fix each FIX line with the person, save, then check again." if fix else
                     "The run is complete. Write the page file in this tool's own folder, beside the run, then make the page with: "
                     "python3 mentor_run.py page --run {} --page PAGE.json --out FILE.html".format(a.run))


def own_log(own, page_file):
    """The FIX lines that keep a check-in log page from being made. --own takes a check-in log this tool wrote, and never a
    run. The page is the log's own page, as mentor_log.py builds it: every figure, date and line on it is held against the
    log. And the practice's runs still count: no log page while the newest one is closed at a stop, or while none is complete."""
    import mentor_log as ml
    path = Path(own)
    try:
        log = ml.load(path)
    except ml.Damaged:
        return [("own", "--own takes a check-in log this tool wrote, such as log-habit.json. A run file, a page file or any other file is refused: a run page is made with --run, which checks the run.", path.name)]
    if path.name != "log-{}.json".format(log.get("practice")):
        return [("own", "This file is not named for its practice (log-{}.json), so it is not the log mentor_log.py keeps.".format(log.get("practice")), path.name)]
    runs = []
    for f in sorted(path.parent.glob("*.json")):
        try:
            r = load(f)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get("tool") == log["practice"] and isinstance(r.get("fields"), list):
            runs.append((str(r.get("date", "")), f.name, r, f))
    runs.sort(key=lambda x: x[:2])
    if runs and runs[-1][2].get("stopped"):
        return [("reading", "The newest run of this practice was closed at a stop. No page is made for it, and that holds for its check-in log page too.", "closed")]
    if runs and not any(r.get("reviewed") is True and not mt.gate(r, f) for _, _, r, f in runs):
        return [("run", "No run of this practice is complete yet: the plan behind this log has no reading, draft review and yes on record. Finish it first: python3 mentor_run.py check --run {}".format(runs[-1][3]), runs[-1][1])]
    try:
        page = load(page_file)
    except ValueError:
        page = None
    if not isinstance(page, dict) or not any(v["status"] == ml.DONE for v in log["entries"].values()) or page != ml.build_page(log, page.get("business"), page.get("language", "en")):
        return [("log", "This page file is not the log's own page. Every figure, date and line on a log page comes from the log, so write it again with mentor_log.py page-json "
                 "and change nothing in it by hand. A log with no day done has no page yet.", Path(page_file).name)]
    return []


def cmd_page(a):
    """The one way a mentor page is made: the run check, then the page text check, and only then the page builder. The
    builder (show_page.py) is general. It builds any page file and knows nothing about runs, readings or stops."""
    if bool(a.run) == bool(a.own):
        return mt.usage("Name the run the page is made from: page --run RUN.json --page PAGE.json --out FILE.html. Only a check-in log page has no run: give --own LOG.json in its place.",
                        "Run page again with --run.")
    home = Path(a.run or a.own).resolve().parent
    if Path(a.out).resolve().parent != home:  # everything written for the person stays in the tool's own folder
        return mt.report([("out", "The page is written in the tool's own folder, beside the run: {}. Name it there.".format(home.name), "--out")], [], "Run page again with --out inside that folder. No page was made.")
    if a.run:
        run = load(a.run)
        fix = problems(run, a.run)
        if fix:
            return mt.report(fix, [], "Make no page. Do not go back to this run." if fix[0][2] == "closed" else "Fix each FIX line with the person, save, then run page again. No page was made.")
        if run.get("year") and str(run["year"]) in str(run.get("page", "")) and str(run["year"]) not in Path(a.out).name:
            return mt.report([("year", "The page's file name carries the plan's year, so next year's page does not write over this one: {}".format(run["page"]), "--out")], [],
                             "Run page again with that file name. No page was made.")
    if a.own:
        fix = own_log(a.own, a.page)
        if fix:
            return mt.report(fix, [], "No page was made." + (" A log page is made from a check-in log and the page file mentor_log.py page-json wrote from it: python3 mentor_log.py page-json "
                                                             "--dir DIR --practice P --out PAGE.json --business NAME" if fix[0][0] in ("own", "log") else " Go back to the run and finish it first."))
    try:
        fix, look, _ = mt.check_file(a.page, a.run, a.own, "page")
    except ValueError as err:
        return mt.usage(str(err), "Write the page file, then run page again. No page was made.")
    if fix:
        return mt.report(fix, look, "Fix each FIX line in the page file, then run page again. No page was made.")
    builder = next((p for p in (HERE / "show_page.py", HERE.parent / "look" / "show_page.py") if p.is_file()), None)
    if not builder:
        return mt.usage("show_page.py is not beside this script.", "Set up this tool on this computer again, then run page again. No page was made.")
    for step in (["check", a.page], ["build", a.page, a.out]):
        p = subprocess.run([sys.executable, "-B", str(builder)] + step, capture_output=True, text=True)
        print("\n".join(ln for ln in (p.stdout + p.stderr).splitlines() if ln.strip() and not ln.startswith("NEXT:")))
        if p.returncode:
            print("NEXT: Fix the page file as the lines above say, then run page again. No page was made.")
            return 1
    for label, text, where in look + (looks(run) if a.run else []):
        print("LOOK {}: {} [{}]".format(label, text, where))
    print("NEXT: Open the page and read it once yourself. The checks read for patterns and have known gaps, so your own review still comes first. Then tell the person where it is: {}".format(a.out))
    return 0


def cmd_finish(a):
    """My Year Plan, finished later: a plan made in the short pass becomes the full plan. Every answer is kept. The yes and the
    draft review are cleared, because the plan is about to grow, and a copy of the short plan is already in history. A question
    the person skipped in the short pass is asked once more, and a first step whose day has passed is asked for again."""
    run = load(a.run)
    if run.get("stopped"):
        return mt.report([("reading", CLOSED, "closed")], [], "Make no page. Do not go back to this run.")
    was = run.get("pass") == "event"
    if was:
        run.update({"pass": "full", "finished_from": "event", "event_later": run.get("later") or [], "later": [], "later_es": [], "later_page": [], "later_page_es": [], "skipped": [],
                    "assumed": [], "finished_on": mt.today().isoformat(), "reviewed": False, "draft_review": False, "saves": run.get("saves", 0) + 1})
        write(a.run, run)
    ans = run.get("answers") or {}
    left = [f.get("label") or f["key"] for f in asked(run) if f.get("needed") and blank(ans.get(f["key"])) and f["key"] not in set(run.get("skipped") or [])]
    if run.get("finished_from") == "event" and isinstance(ans.get("wins"), list) and len(ans["wins"]) < 3:
        left += [x for x in run.get("event_later") or [] if x not in {f.get("label") for f in run.get("fields") or []}]
    if any(f["key"] == "jars_income" for f in run.get("fields") or []) and blank(ans.get("jars_income")) and "jars_income" not in set(run.get("skipped") or []):
        left.append(next(f["label"] for f in run["fields"] if f["key"] == "jars_income"))
    act = ans.get("next_action") if isinstance(ans.get("next_action"), dict) else {}
    passed = not blank(act.get("by")) and not mt.run_day(run, act["by"])[0]
    print("This plan is now the full pass. Every answer from the short pass was kept." if was else "This run is already the full pass.")
    for label in left:
        print("- " + label)
    if passed:
        print("The first step was for a day that has passed. Ask whether it is done, then ask for the step that comes first now, its day and how they will know it is done.")
    print("NEXT: " + mt.tell("Ask only for what is listed above, one question at a time, as the tool's full table has them, and save each answer. Offer what the short pass already holds "
                             "and ask before you change it. Then record your reading, review the draft, show it, and ask for the yes again." if left or passed else
                             "Nothing is left to ask. Record your reading, review the draft, show it, and ask for the yes." if run.get("reviewed") is not True else
                             "Nothing is left to ask, and the person has said yes to this plan. Make the page, or change an answer with save."))
    return 0


def cmd_credits(a):
    run = load(a.run)
    due = mt.due_credits(run)  # the cards of the questions that were asked and answered; a part left out or left for later is not credited
    if a.short and mt.short_credits(run):
        print("\n".join(mt.short_credits(run)))
        print("NEXT: Put these lines, word for word, under Where this comes from on the page: one line for each mentor used. Each card's full Source line is printed by credits without --short.")
        return 0
    for source in dict.fromkeys(c["source"] for c in due):  # two cards from one worksheet share a line
        print(source)
    print("Card versions: " + ", ".join("{} v{}".format(c["id"], c["version"]) for c in due) + ".")
    print("NEXT: Put each Source line, word for word, under Where this comes from on the page.")
    return 0


def cmd_list(a):
    runs = []
    for p in sorted(Path(a.dir).glob("*.json")):
        try:
            r = load(p)
        except ValueError:
            continue
        if isinstance(r, dict) and "tool" in r and r.get("answers") and not r.get("stopped"):  # a run closed at a stop, or one with no answer in it, is never listed, so it is never offered
            runs.append("{}: {}, {}, {}".format(p.name, r.get("title", r["tool"]), r.get("date", ""), ("reviewed" if r.get("reviewed") is True else "open")
                                                   + (", short pass with {} part(s) to finish later".format(len(r.get("later") or [])) if r.get("pass") == "event" and r.get("later") else "")))
    print("\n".join(runs) if runs else "No runs here yet.")
    print("NEXT: " + ("Offer to pick up an open run, or start a new one." if any(", open" in r for r in runs) else "No run is open. Start a new one for the tool the person asks for."))
    return 0


def cmd_year(a):
    print(plan_year(a_date(a.date)))
    return 0


def cmd_jars(a):
    run, said = None, None
    if a.run:
        run = load(a.run)
        if run.get("stopped"):
            return mt.report([("reading", CLOSED, "closed")], [], "Make no page. Do not go back to this run.")
        if run.get("reviewed") is True:
            return mt.report([("finished", "This run is finished, and its jar amounts are the ones the person read and said yes to. To change a figure, save the changed answer first: "
                               "that clears the amounts and the yes, and the draft is shown again.", "jars")], [], "Nothing was changed. Save the changed answer, then run jars again.")
        said = jars_said(run, run.get("answers") or {})
        if not said:
            return mt.report([("jars", "The jar amounts are worked out from the person's own income answer, and this run has none yet.", "jars")], [],
                             "Ask for the income, save the answer, then run jars again. Nothing was saved.")
        held = sorted(mt.numbers(said[0]))
        if a.income is None and len(held) != 1:
            return mt.report([("jars", "The income answer holds {} figure{}, so the script cannot tell which one to split.".format(len(held) or "no", "" if len(held) == 1 else "s"), "jars")], [],
                             "Ask which one figure the page should show, such as a usual month or one payment. Do not pick or average it. Save the answer, "
                             "then run jars again, with --income N when the answer still holds more than one figure. Nothing was saved.")
    elif a.income is None:
        return mt.usage("Name the run, so the income is read from the person's own answer: jars --run RUN --gross yes|no. With no run, give --income N.", "Run jars again with --run.")
    try:
        income = dollars(a.income) if a.income is not None else held[0]
    except ValueError:
        return mt.usage("The income must be a plain number of dollars, such as 7500.", "Ask for the income figure again, then run jars with it.")
    ask = "Ask what share they set aside for tax. If they do not know, ask once more, and if they still do not know run jars with --tax-pct unknown: nothing is set aside for tax, and the page says to ask their tax preparer."
    tax = None
    if a.gross == "yes" and str(a.tax_pct).strip().lower() != "unknown":
        own = sorted(mt.numbers(said[1])) if said else []
        try:
            tax = float(a.tax_pct) if a.tax_pct is not None else own[0] if len(own) == 1 else None
        except ValueError:
            return mt.usage("The tax share is a number from 0 to 99, or the word unknown.", ask)
        if tax is None:  # never a share the person did not give
            return mt.report([("jars", "The figure is before tax, and no tax share was given. The share is the person's own number, never one the tool picks.", "--tax-pct")], [], ask + " Nothing was saved.")
        if not 0 <= tax < 100:
            return mt.usage("The tax share must be from 0 to 99 percent.", "Ask what share to set aside for tax, then run jars again. An accountant sets the real figure.")
    if run and income not in held:
        return mt.report([("jars", "{:g} is not a figure in the person's income answer. The income comes only from that answer.".format(income), "--income")], [],
                         "If the person gave a new figure, save it as the income answer first, then run jars again. Nothing was saved.")
    if run and a.gross == "yes" and mt.numbers(said[1]) and tax not in mt.numbers(said[1]):
        return mt.report([("jars", "{} is not the tax share in the person's answer.".format("Unknown" if tax is None else "{:g} percent".format(tax)), "--tax-pct")], [],
                         "Run jars again with the share the person gave, as --tax-pct. Nothing was saved.")
    j = split_jars(income, a.gross == "yes", tax, a.give)
    if min(x["amount"] for x in j["jars"]) < 1:  # a page never shows a zero
        return mt.usage("{} is too little to split into six jars in whole dollars: a jar would hold nothing.".format("This income" if j["income"] else "An income of zero"),
                        "Say so plainly, and ask whether there is a larger figure to split, such as a month in place of one day. If not, set the jars down for another day.")
    print("Income: {} ({} tax)".format(j["income"], "before" if j["gross"] else "after"))
    if income != j["income"]:
        print("Cents are left off: the jars are in whole dollars.")
    if j["gross"] and tax is None:
        print("Tax: the person does not know their share, so nothing is set aside here and the split is on the full figure.")
        print("Say this, and put it on the page beside the jars: " + mt.TAX_ASK[0])
    elif j["gross"]:
        print("Tax jar ({:g} percent, set aside first): {}".format(tax, j["tax"]))
        print("To split: {}".format(j["to_split"]))
        if tax < 20:
            print("The tax share is the person's own figure. His guideline names 20 percent as the least: say that once, as his guideline, and that an accountant sets the real figure. Do not press.")
    for jar in j["jars"]:
        print("{} ({} percent): {}".format(jar["name"], jar["percent"], jar["amount"]))
    print("The percentages are T. Harv Eker's guideline. The dollar amounts come from the income figure you gave.")
    print(mt.S7)
    if run:
        if run.get("jars") != j:  # new amounts: the draft is reviewed again
            run.update(jars=j, draft_review=False)
            write(a.run, run)
        print("Saved in the run. These are the only jar amounts the page may show.")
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
    p.add_argument("--year", type=int)
    p = sub.add_parser("save", add_help=False)
    p.add_argument("--run", required=True)
    p.add_argument("--answers-file", required=True)
    for name in ("check", "credits", "finish"):
        sub.add_parser(name, add_help=False).add_argument("--run", required=True)
    sub.choices["credits"].add_argument("--short", action="store_true")
    p = sub.add_parser("reading", add_help=False)
    p.add_argument("--run", required=True)
    p.add_argument("--reading", required=True, choices=mt.READINGS)
    p.add_argument("--date", required=True)
    p = sub.add_parser("draft-review", add_help=False)
    p.add_argument("--run", required=True)
    p.add_argument("--date", required=True)
    p = sub.add_parser("page", add_help=False)
    p.add_argument("--run")
    p.add_argument("--own")
    p.add_argument("--page", required=True)
    p.add_argument("--out", required=True)
    sub.add_parser("list", add_help=False).add_argument("--dir", required=True)
    sub.add_parser("year", add_help=False).add_argument("--date", required=True)
    p = sub.add_parser("jars", add_help=False)
    p.add_argument("--income")
    p.add_argument("--gross", required=True, choices=("yes", "no"))
    p.add_argument("--tax-pct")
    p.add_argument("--give", type=int, choices=(5, 10), default=5)
    p.add_argument("--run")
    try:
        a = ap.parse_args(argv)
        if not a.cmd:
            raise SystemExit
        return {"start": cmd_start, "save": cmd_save, "check": cmd_check, "credits": cmd_credits, "list": cmd_list, "year": cmd_year, "jars": cmd_jars,
                "reading": cmd_reading, "draft-review": cmd_draft_review, "page": cmd_page, "finish": cmd_finish}[a.cmd](a)
    except Damaged as err:
        print("FIX damaged: {} cannot be read. It is empty, cut short or not a file this tool wrote. Nothing was changed.".format(err))
        print("NEXT: Keep the damaged file under another name. A run file has dated copies in the history folder beside it: copy the newest one over it, or start the run again.")
        return 1
    except NoDate as err:
        return mt.usage("{} is not a date on the calendar, or is not written year-month-day. Nothing was changed.".format(err), "Run the command again with a real date, written like 2027-02-28.")
    except mt.TROUBLE as err:
        return mt.trouble(err, "Check that the run file or answers file named in the command is there and is the one this tool wrote, then run it again.")
    except (SystemExit, ValueError) as err:
        return mt.usage("That command was not understood{}.".format("" if isinstance(err, SystemExit) else ": " + str(err)),
                        "Run: python3 mentor_run.py start, save, reading, draft-review, check, finish, page, credits, list, year, jars or version. Dates are written 2027-01-04.")


if __name__ == "__main__":
    mt.finish(main)
