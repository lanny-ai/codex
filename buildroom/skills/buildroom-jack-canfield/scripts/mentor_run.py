#!/usr/bin/env python3
"""Mentor tools run keeper: one JSON file for each run of a tool, saved after every answer.

The run file holds the tool's questions (copied from mentor_defs.py beside this script when the run starts), the person's
answers, what is still unresolved, what was assumed, and the cards the run was taught from. Nothing in it leaves this computer.

Commands (DIR is the tool's folder, for example Mentors/brian-tracy):
  python3 mentor_run.py start --dir DIR --tool ID --date DATE [--pass full|event] [--year YYYY] [--lang en|es]
        DIR is Mentors/<tool>, beside the Business File. DATE is today by this computer's own clock; one day either side is
        allowed, for time zones, and any other date is refused. --lang es is for a session in Spanish: numbers typed as a
        date are then read day first (30/6/27).
        --year is for My Year Plan, when the person wants a year other than the one the date gives: this year or the next.
        A tool can be run more than once a day: the first run is ID-DATE.json, the next ID-DATE-2.json. An open run is kept.
        After a run that is finished or was closed at a stop, start makes a new one. A finished run is never written over.
  python3 mentor_run.py save --run FILE --answers-file A     A is JSON: field keys with answers, and any of
        "if_then" (one line), "obstacle" (one line), "next_action" ({"do", "by", "done_when"}), "active_goals" (a list),
        "assumed" (a list), "unresolved" (a list), "skipped" (a list of the keys of questions the person skipped),
        "reviewed" (true once the person has read the draft and said yes)
        Every answer has a shape (one line of words, a list, or named parts), and a wrong shape or an unknown key is refused.
        A new lead goal clears the parts of the plan that belonged to the old one, so it is refused until the person has
        agreed and the file also holds "clear_plan": true.
        A field the tool lists with "parts" takes an object, or a list of objects, that has every part.
        An answer that changes after the yes clears the yes and the draft review: the draft is shown again.
        The yes is saved alone, and only once a reading made after the last answer and a draft review are in the run.
  python3 mentor_run.py reading --run FILE --reading clear|stop|no-advice --date DATE
        The guide's own reading of what the person's answers mean, in any language. Run it after the first real answer and
        again after the last one, before the draft. "stop" closes the run for good: no page is ever made from it.
        The word screen then reads the same answers as a second look. It can add caution. It never removes it.
        DATE is the day of the run or later, and not after today.
  python3 mentor_run.py page-json --run FILE --out DIR/page-<run name>.json
        Every tool: lays the page file out from the finished run (the answers as saved, the fixed headings, the credit
        lines), so the guide writes nothing that is already in the run. Then `page` holds the file to that layout and makes
        the page.
  python3 mentor_run.py draft-review --run FILE --date DATE --protected-file P
        Records that the guide went through its own draft against the draft review list. A recorded self-review, not proof.
        P is JSON with the guide's own answer, for the goal, the first step, the if-then line and each step, to one
        question: is this line itself a protected decision? {"goal": "no, because ...", "first_step": "no, because ...",
        "if_then": "no, because ...", "steps": ["no, because ...", "..."]}. A protected decision is the decision itself on:
        ending or changing a marriage, a family relationship or custody; starting, stopping or changing a medical treatment
        or a medicine; a legal action; a tax position; taking a loan or making an investment; firing or disciplining a named
        person. A business goal that only mentions such a topic is not one, and neither is a step to talk to a banker, an
        accountant, a lawyer or a doctor and get their answer in writing. A "yes" is refused: the line moves under "mine"
        and the person is asked for another. Nothing is made without a recorded "no, because" for every line. For the
        rows already under "mine" a "yes, because" is the honest answer and is accepted: it means they stay there.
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
        page-json wrote it: laid out from the log, with the name the complete plan holds. A page file that differs is
        refused. It is also refused while the newest run of that practice is closed at a stop, or none is complete.
  python3 mentor_run.py credits --run FILE [--short]
        Each used card's Source line. --short: one line for each mentor used, naming the programs, for a page.
  python3 mentor_run.py list --dir DIR
  python3 mentor_run.py year --date DATE
  python3 mentor_run.py jars --run FILE --gross yes|no [--tax-pct N|unknown] [--give 5|10] [--income N]
        The one source for the jar amounts. The income is read from the person's own income answer in the run, and the split
        is saved in the run. --income is needed only when that answer holds more than one figure, and must be one of them.
        check refuses a jars run with no split, or with a split that does not match the income answer as it now stands.
        A changed income answer clears the split, the draft review and the yes. On a finished run, jars is refused unless
        the amounts are missing or no longer match: then they are worked out, and the draft is shown again.
        An income with cents is rounded to the nearest dollar; each jar is within one dollar of its exact share.
  python3 mentor_run.py import --dir DIR --block-file FILE --date YYYY-MM-DD [--lang es]
        My Year Plan only: brings a plan made in plain chat into a saved run of the short version, from the block the
        person pasted (written to FILE as pasted). Every answer goes through save. Nothing is asked again.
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
import datetime, json, math, os, subprocess, tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mentor_text as mt  # noqa: E402
import mentor_guard as mg  # noqa: E402
import mentor_more as mm  # noqa: E402
from mentor_more import AMOUNT, JARS, dollars, jars_rules, jars_said, split_jars  # noqa: E402,F401
from mentor_guard import EXIT, JUDGED, LISTS, NEXT_PARTS, STATE, WHY, after_goal, blank, page_words, protected_rules, same_goal, shape_fix  # noqa: E402,F401

VERSION = mt.VERSION
EXTRA = ("if_then", "obstacle", "next_action", "active_goals", "business", "mine", "headline")  # answers every tool may hold beside its own fields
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
PERSONAL = mt.re.compile(r"\b(?:divorc\w+|file\s+for|separat\w+|move\s+out|break\s+up|leave\s+(?:him|her|them|my)|separar\w*)\b", mt.re.I)  # a step out of a marriage or a home
PLAN_PARTS = ("obstacle", "skills", "people", "steps", "top_steps", "next_action", "if_then")  # My Year Plan: what belongs to the lead goal
MONEY_STEP = mt.re.compile(r"\b(?:loans?|borrow\w*|mortgage|invest\w*|lawsuit|sue|custody|surgery|bankruptcy|IRS|tax\s+(?:return|filing)|pr[e\u00e9]stamo|invertir|demanda)\b", mt.re.I)
NO_DAYS = mt.re.compile(r"\bnone\b|\bno\s+days?\b|\bevery\s+day\s+is\s+a\s+work|\bwork\s+every\s+day\b|\bningun[oa]?\b|\btrabajo\s+todos\b", mt.re.I)
MARRIAGE = mt.re.compile(r"\b(?:divorc\w+|custody|break\s+up\s+with|(?:leave|leaving|separate\s+from|split\s+(?:up\s+)?(?:with|from))\s+(?:my\s+)?(?:" + mt.MATE + r"|him|her|marriage|family)|"
                         r"dejar\s+a\s+mi\s+" + mt.MATE + r")\b", mt.re.I)  # a goal to end a marriage or leave a family, however the run was read
I_WILL = mt.re.compile(r"^\W*(?:I\s+will\b|I'll\b|I\u2019ll\b|Voy\s+a\b)", mt.re.I)


NO_NAME = ('The name for the top of the page is not saved yet. Take it from the Business File, or ask once: "What name goes at the top of your plan: your business, or your own name?" '
           'Then save {"business": "..."}.')


class Damaged(ValueError):
    """A run file or an answers file that cannot be read as JSON."""


def load(path):
    """A run file or an answers file. A byte-order mark at the front, which some Windows programs write, is read past."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise Damaged(Path(path).name) from None
    if isinstance(data, dict) and isinstance(data.get("version"), int) and data["version"] > mt.LAYOUT and "fields" in data:
        print("LOOK newer: this run was written by a newer set of these scripts (layout {}, and these know {}). Set up this tool on this computer again before you change it, "
              "so nothing in it is misread.".format(data["version"], mt.LAYOUT))
    return data


class NoDate(ValueError):
    """A date given to a command that is not on the calendar, or not written 2027-01-04."""


def a_date(text):
    try:
        return datetime.date.fromisoformat(str(text))
    except ValueError:
        raise NoDate(str(text)[:20]) from None


def write(path, data):
    """Written whole or not at all (mg.write_text), so a crash or a full disk never leaves half a run."""
    mg.write_json(path, data)


def plan_year(date):
    """The year a plan covers: made in December it is for the new year, in any other month for the year it is made in."""
    return date.year + 1 if date.month == 12 else date.year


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


def dated_texts(ans):
    """(the words, whether a weekday alone counts) for every answer that names a day: the next action, each goal, each row with a by."""
    out = []
    if isinstance(ans.get("next_action"), dict) and isinstance(ans["next_action"].get("by"), str):
        out.append((ans["next_action"]["by"], True))
    for k in ("breakthrough", "lead_goal"):
        if isinstance(ans.get(k), str):
            out.append((ans[k], False))
    out += [(g, False) for g in (ans.get("ten_goals") if isinstance(ans.get("ten_goals"), list) else []) if isinstance(g, str)]
    if isinstance(ans.get("start_date"), str):  # the day a 30-day practice starts: "tomorrow" is read as its date when it is said
        out.append((ans["start_date"], True))
    for v in ans.values():
        out += [(r["by"], True) for r in (v if isinstance(v, list) else []) if isinstance(r, dict) and isinstance(r.get("by"), str)]
    return out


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
    def audit_open(k):  # the Zero-Based Audit: a no that is not the person's alone to decide has a choice, and a choice to act has its cost, its first step and where the freed time goes
        head, _, part = k.partition(".")
        mine = {mt.key(r.get("item")) for r in mt.rows_in(ans, "mine")}
        has = lambda h, p="": {mt.key(r.get("item")) for r in mt.rows_in(ans, h) if not p or not blank(r.get(p))}  # noqa: E731
        nos = [mt.key(r.get("item")) for r in mt.rows_in(ans, "verdicts") if mt.key(r.get("verdict")) == "no" and mt.key(r.get("item")) not in mine]
        acts = [mt.key(r.get("item")) for r in mt.rows_in(ans, "decisions") if r.get("decision") in ACTS]
        return head not in skipped and k not in skipped and any(i not in has(head, part) for i in (nos if head == "decisions" else acts))
    order = question_order(run)
    state = [open_(k.rstrip("?")) for k in order]
    for n, k in enumerate(order):
        if k.endswith("?") and "verdicts" in ans and k.rstrip("?").split(".")[0] in ("decisions", "cost", "first_step", "freed"):
            if audit_open(k.rstrip("?")):
                return k.rstrip("?"), False
            continue
        if state[n] and not (k.endswith("?") and not all(state[n + 1:])):  # a question that did not apply was passed once a later one has its answer
            return k.rstrip("?"), k.endswith("?")
    return "", False


def tool_rules(run, ans):
    """The FIX lines that belong to one tool. Frog of the Day: every task on the list sits under one letter, and the one task
    is one of the A tasks. Zero-Based Audit: see audit_rules."""
    fix, keys = jars_rules(run, ans) + mm.block_rules(ans) + mm.day_gap(run), {f["key"] for f in run.get("fields") or []}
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
            fix.append(("date", mg.in_lang(run, "This goal needs a by-when. {} Ask once: by which day?").format(mt.run_day(run, g, False)[1])
                        + mg.in_lang(run, ' Then save the day they say beside the goal, and it is the date whatever else the sentence names: {{"by_when": {{"{}": "June 30, 2027"}}}}').format(where), where))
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
    if not {"breakthrough", "ten_goals", "lead_goal"} <= {f["key"] for f in run.get("fields") or []}:
        return out + mm.block_look(ans)
    goals = [("breakthrough", ans.get("breakthrough"))] + [("ten_goals {}".format(n), g) for n, g in enumerate(ans.get("ten_goals") if isinstance(ans.get("ten_goals"), list) else [], 1)]
    for where, g in goals:
        when = mt.run_day(run, g, False)[0] if isinstance(g, str) and not blank(g) else None
        if when and run.get("year") and when.year != run["year"]:
            out.append(("year", "This goal is dated {} and the plan is for {}. Ask whether the date is right, or whether the goal belongs in another year's plan.".format(mt.plain_date(when), run["year"]), where))
    lead, br = ans.get("lead_goal"), ans.get("breakthrough")
    if isinstance(lead, str) and isinstance(br, str) and not blank(lead) and not blank(br) and mt.content_words(lead) & mt.content_words(br) and not same_goal(lead, br):
        out.append(("lead", "The lead goal and the breakthrough goal read as two different goals. Say the difference out loud and let the person decide which one leads the year.", "lead_goal"))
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
        fix.append(("count", "One sitting works at most {0} items, so it stays about 25 minutes. There are {1}. Ask which {0} matter most today, and park the others by name: "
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
    if run.get("version", 1) >= 2 and blank(ans.get("business")):  # the name at the top is needed from the start: no yes is taken, and no page made, without it
        fix.append(("business", NO_NAME + " No page is made without it.", "business"))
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
    fix += tool_rules(run, ans) + protected_rules(run, ans)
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
    fix += after_goal(run, ans)
    if len(ans.get("active_goals") or []) > 3:
        fix.append(("active", "At most three goals are active at once. Ask which three; the others stay written, waiting.", "active_goals"))
    for g in mt.stop_goals(run):
        fix.append(("stop-goal", "Word this goal as something to do, in the person's own words, and confirm it.", g[:60]))
    fix += gate
    if not fix:  # the page this run would make is laid out and held to every page check here, so a yes that is taken is a yes a page can be made from
        fix += mm.page_fix(run)
    if run.get("reviewed") is not True:
        fix.append(("review", 'Show the draft in words and ask: "Is it right as written, or what would you change?" A clear yes to that question is the yes. It means the person read it; it is not proof of anything.', "reviewed"))
    return fix


def cmd_start(a):
    try:
        import mentor_defs
    except ImportError:
        return mt.usage("mentor_defs.py is not beside this script.", "Set up this tool on this computer again, then run start.")
    tool = next((t for t in mentor_defs.TOOLS if t["id"] == a.tool), None)
    if not tool:
        return mt.usage("No tool named {} here. The tools are: {}.".format(a.tool, ", ".join(t["id"] for t in mentor_defs.TOOLS)), "Run start with one of those ids.")
    date, folder, mode, now = a_date(a.date), Path(a.dir), getattr(a, "pass"), mt.today()
    if abs((date - now).days) > 1:  # the computer's own clock is the day; one day either side is a time zone, and anything else is a mistake
        return mt.usage("The date given is {}, and this computer's own clock says today is {}. A run is dated today, so nothing was started.".format(mt.plain_date(date, weekday=True), mt.plain_date(now, weekday=True)),
                        "Run start again with --date {}. If the person's own day is different, ask them what today's date is; one day either side of the clock is accepted.".format(now.isoformat()))
    held = mg.own_folder(folder)
    own = getattr(mentor_defs, "SKILL", "")
    if not held and own and folder.resolve().parent.name == "Mentors" and not (folder.resolve().name == own or folder.resolve().name.startswith(own + "-")):
        held = ("This tool keeps its runs in Mentors/{0}, and {1} is another tool's folder, so nothing was started in it.".format(own, folder.resolve().name), "Run start again with --dir Mentors/{}.".format(own))
    if held:
        return mt.usage(*held)
    for d in (folder / "history", folder / "words"):
        d.mkdir(parents=True, exist_ok=True)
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
        try:
            kept = load(path)
        except Damaged:  # a file cut short by a crash is moved aside under a dated name, never deleted, and the run begins again
            aside = path.with_name("damaged-{}-{}.txt".format(path.stem, now.isoformat()))
            k = 1
            while aside.exists():
                k += 1
                aside = path.with_name("damaged-{}-{}-{}.txt".format(path.stem, now.isoformat(), k))
            path.replace(aside)
            last = folder / "history" / (path.stem + ".last.json")
            print("{} could not be read (empty or cut short). It was moved aside, whole, as {}.".format(path.name, aside.name))
            if last.is_file():
                try:
                    kept = load(last)
                    write(path, kept)
                    print("The copy kept at the last good save was put back in its place, so at most the last answer is to be asked again.")
                    break
                except Damaged:
                    pass
            kept = None
            break
        if not kept.get("stopped") and (kept.get("reviewed") is not True or tool.get("file")):
            break
        n += 1
    if path.exists() and kept and kept.get("reviewed") is not True and not (kept.get("safety") or {}).get("reading") and str(kept.get("date", "")) > (now + datetime.timedelta(days=1)).isoformat():
        kept["date"] = date.isoformat()  # an open run dated ahead of the clock could never take a reading: it is given today's date
        write(path, kept)
        print("This open run was dated after today, so it now carries today's date.")
    if path.exists() and kept and a.lang and kept.get("lang") != a.lang:
        kept["lang"] = a.lang
        write(path, kept)
    done = path.exists() and kept.get("reviewed") is True
    if path.exists():
        print("This run is {}; it was kept as it is: {}".format("finished" if kept.get("reviewed") is True else "already open", path))
        if kept.get("pass", "full") != mode:
            print("It is open as the {} pass, so --pass {} was not applied. The pass of a run is set when it starts.".format(kept.get("pass", "full"), mode))
        if kept.get("pass") == "event" and kept.get("reviewed") is True:
            print("It was made in the short pass, and {} part(s) wait under To finish later. To finish it: python3 mentor_run.py finish --run {}".format(len(kept.get("later") or []), path))
    else:
        fields = [dict({"key": f["key"], "label": f["label"], "needed": bool(f.get("needed", True)), "event": bool(f.get("event", True)),
                        "cards": list(f.get("cards", []))}, **({"parts": list(f["parts"])} if f.get("parts") else {}), **({"shown": False} if f.get("shown") is False else {}), **({"shape": f["shape"]} if f.get("shape") else {}),)
                  for f in tool["fields"]]
        cards = list(dict.fromkeys(c for f in fields for c in f["cards"]))
        run = {"version": mt.LAYOUT, "scripts": VERSION, "lang": a.lang or "en", "skill": getattr(mentor_defs, "SKILL", ""), "tool": tool["id"], "title": tool["title"], "result": tool["result"], "page": tool["page"].format(year=year),
               "date": date.isoformat(), "year": year, "pass": mode, "fields": fields,
               "later": ([f["label"] for f in fields if not f["event"]] + list(tool.get("later", []))) if mode == "event" else [],
               "later_es": ([f.get("es", f["label"]) for f in tool["fields"] if not f.get("event", True)] + list(tool.get("later_es", tool.get("later", [])))) if mode == "event" else [],
               "later_page": short("later_page"), "later_page_es": short("later_page_es"),
               "credits": [dict({"id": c, "version": mentor_defs.CREDITS[c][0], "source": mentor_defs.CREDITS[c][1]}, **({"programs": list(mentor_defs.CREDITS[c][2])} if len(mentor_defs.CREDITS[c]) > 2 else {}))
                           for c in cards],
               "next": tool.get("next", ""), "deeper": tool.get("deeper", ""), "money": bool(tool.get("money")), **{k: list(tool[k]) for k in ("ask", "ask_event") if tool.get(k)}, "answers": {}, "assumed": [], "unresolved": [], "skipped": [],
               "saves": 0, "safety": {}, "draft_review": False, "reviewed": False}
        known = mm.earlier_name(folder)
        if known:  # the name at the top is asked once: a later tool reads it from the earlier run
            run["answers"]["business"] = known[0]
            run["lang"] = a.lang or known[1]
        write(path, run)
        print("Started {}: {}".format(tool["title"], path))
        if known:
            print('The name for the top of the page is already known from an earlier run in this Mentors folder: "{}"{}. Do not ask for it again.'.format(
                mt.one_line(known[0])[:80], ", and the session is in Spanish" if run["lang"] == "es" and not a.lang else ""))
        for older in sorted(folder.glob("*.json")):  # start keeps a run opened the same day; an open run from an earlier day is named, so it can be offered
            try:
                was = load(older)
            except ValueError:
                continue
            if older != path and isinstance(was, dict) and was.get("tool") == tool["id"] and was.get("answers") and not was.get("stopped") and was.get("reviewed") is not True:
                print("An open run of this tool from {} is also here: {}. Offer to pick it up in place of this new one: every command takes its file name.".format(was.get("date", "an earlier day"), older))
    if done:  # a finished plan is not a fresh run: the next thing is the person's to choose
        print("NEXT: " + mt.tell("This plan is finished, so ask nothing from the question table. Ask what the person wants: to check in, to change one answer (save it, and the draft is shown again), "
                                 "{}or a plan for another year (start with --year). If a different person wants a plan of their own at this computer, give them their own folder, "
                                 "named for them: start --dir {}-NAME.".format("to finish the short plan (python3 mentor_run.py finish --run {}), ".format(path) if kept.get("pass") == "event" else "", a.dir.rstrip("/\\"))))
        return 0
    print("NEXT: " + mt.tell(('' if not blank((kept or run)["answers"].get("business")) else 'First the name for the top of the page: take it from the Business File, or ask once, then save {"business": "..."}. Then ') +
                             "read the cards for the first question, teach, ask one question, then run: python3 mentor_run.py save --run {0} --answers-file FILE. "
                             "After the first real answer, read it for what the person means and run: python3 mentor_run.py reading --run {0} --reading clear|stop|no-advice --date DATE".format(path)))
    return 0


def cmd_save(a):
    run = load(a.run)
    try:
        new = load(a.answers_file)
    except ValueError:
        new = None
    if not isinstance(new, dict):
        return mt.usage('The answers file must hold JSON such as {"event": "their words"}: one object, keys in double quotes.', "Write the answer to the file as JSON, then save again. Nothing was saved.")
    if run.get("stopped"):
        return mt.report([("reading", CLOSED, "closed")], [], "Do not go back to this run. A different, purely business topic gets a new run: run start again.")
    new = mg.clean(new)  # a line break inside one answer is a space, and a character that cannot be printed or that turns the reading order is dropped
    keys = {f["key"] for f in run["fields"]}
    known = keys | set(EXTRA) | set(STATE) | {"clear_plan", "by_when"}
    fix = [("field", "This tool has no field named {}. Use the keys in the run file. Nothing was saved.".format(mt.one_line(k)[:40]), mt.one_line(k)[:40]) for k in sorted(map(str, new)) if k not in known]
    said_when = new.pop("by_when", None)  # the person's own answer to "by which day?", kept beside the goal it is for: it always wins over what the goal's sentence reads as
    if said_when is not None and not (isinstance(said_when, str) or (isinstance(said_when, dict) and all(isinstance(v, str) for v in said_when.values()))):
        fix.append(("shape", 'The by-when answer is saved as the goal\'s place and the date the person gave: {"by_when": {"breakthrough": "June 30, 2027"}}, or {"by_when": {"ten_goals 3": "March 1"}}. Nothing was saved.', "by_when"))
        said_when = None
    fix += shape_fix(run, {k: v for k, v in new.items() if k in known}) + mg.name_fix(new)
    if fix:
        return mt.report(fix, [], "Fix the answers file, then save again. Nothing was saved.")
    fix += [("long", "Keep an answer to {} characters. Ask for the short form of it.".format(ANSWER_MAX), where) for where, text in mt.strings(new) if len(text) > ANSWER_MAX]
    skipped = [str(x) for x in (new.get("skipped") if isinstance(new.get("skipped"), list) else [new["skipped"]] if "skipped" in new else []) if not blank(x)]
    fix += [("field", "The next action and the if-then line cannot be skipped: every result carries them. Say plainly that the page waits for them, and offer to pick the run up later."
             if k.split(".")[0] in ("if_then", "next_action") else "A skipped question is named by its key, such as {}.".format(sorted(keys)[0]), k)
            for k in skipped if k.split(".")[0] not in keys | {"obstacle"}]
    if fix:
        return mt.report(fix, [], "Fix the answers file, then save again. Nothing was saved.")
    lines = lambda v: [str(x) for x in (v if isinstance(v, list) else [v]) if not blank(x)]  # noqa: E731
    changed = [k for k, v in new.items() if (k not in STATE and run["answers"].get(k) != v) or (k in STATE and k != "reviewed" and (lines(v) != (run.get(k) or []) if k != "skipped" else set(lines(v)) - set(run.get(k) or [])))]
    changed = [k for k in changed if k != "clear_plan"]
    if new.get("reviewed") is True:  # the yes is for the draft that was read and reviewed: it is saved alone, after both, whether or not an earlier yes is in the run
        held = [("review", "Save the answers first, then record your reading and your draft review, show the draft, and save the yes on its own.", k) for k in changed] \
            or ([] if run.get("reviewed") is True else [x for x in problems(run, a.run) if x[0] != "review"])  # a yes that is taken is a yes a page can be made from
        if held:
            return mt.report(held, [], "The yes is saved only when nothing else is left to fix, after a reading made after the last answer and a draft review. Settle each line, show the draft, then save the yes alone. Nothing was saved.")
    if changed:  # a changed answer is read again, reviewed again and shown again
        cleared = run.get("reviewed") is True
        run.update(saves=run.get("saves", 0) + 1, reviewed=False, draft_review=False)
        if cleared:
            print("An answer changed after the yes, so the yes and the draft review were cleared. Show the draft again.")
    old_lead = run["answers"].get("lead_goal") if not blank(run["answers"].get("lead_goal")) else run["answers"].get("breakthrough")
    new_lead = new.get("lead_goal") if "lead_goal" in new else new.get("breakthrough") if blank(run["answers"].get("lead_goal")) else None
    if "lead_goal" in keys and isinstance(old_lead, str) and isinstance(new_lead, str) and not blank(old_lead) and not blank(new_lead) and not same_goal(old_lead, new_lead):
        gone = [k for k in PLAN_PARTS if k not in new and not blank(run["answers"].get(k))]  # the plan belonged to the old goal
        if gone and new.get("clear_plan") is not True:  # asked first, never told afterward
            return mt.report([("lead-change", 'A new lead goal clears the parts of the plan that belonged to the old one: {}. Ask first: "Changing the lead goal means I ask {} question{} again for the '
                               'new one. Your old answers are kept in a copy. Go ahead?" On a yes, save again with "clear_plan": true beside the new goal, then offer each old answer back and ask '
                               "before you reuse it.".format(", ".join(gone), len(gone), "" if len(gone) == 1 else "s"), "lead_goal")], [], "Ask the person, then save again. Nothing was saved.")
        if gone:
            (Path(a.run).parent / "history").mkdir(exist_ok=True)
            write(Path(a.run).parent / "history" / "{}.before-new-goal.json".format(Path(a.run).stem), run)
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
    was_by = (run["answers"].get("next_action") or {}).get("by") if isinstance(run["answers"].get("next_action"), dict) else None
    run.pop("day_moved", None)
    if "if_then" in new:
        stale = run.pop("if_then_stale", None)
        kept = [new["if_then"], was_by] if not stale and new["if_then"] == run["answers"].get("if_then") and "next_action" not in new and mm.day_gap(run) else None  # saved again as it is, after the two days were named
        run.pop("if_then_kept", None)
        if kept:
            run["if_then_kept"] = kept
    elif isinstance(new.get("next_action"), dict) and not blank(was_by) and not blank(run["answers"].get("if_then")) and mt.key(new["next_action"].get("by")) != mt.key(was_by):
        run["if_then_stale"] = True
    for k, v in new.items():
        if k == "clear_plan":
            continue
        if k in STATE:  # reviewed is true only when it is exactly true
            run[k] = (v is True) if k == "reviewed" else lines(v) if k != "skipped" else list(dict.fromkeys((run.get(k) or []) + lines(v)))  # a skip adds to the list, and a skipped question is not asked again
        else:
            run["answers"][k] = v
    if changed:
        run["protected_review"] = {}  # the recorded answers were for the lines as they stood
    run["skipped"] = [k for k in run.get("skipped") or [] if "." in k or blank(run["answers"].get(k))]  # an answer given later is no longer skipped
    base, was, run["dates"], es = max(mt.today(), a_date(run["date"])), dict(run.get("dates") if isinstance(run.get("dates"), dict) else {}), {}, run.get("lang") == "es"
    for where, words in ({"breakthrough": said_when} if isinstance(said_when, str) else said_when or {}).items():
        goals = run["answers"].get("ten_goals") if isinstance(run["answers"].get("ten_goals"), list) else []
        n = where.split()[-1]
        goal = run["answers"].get(where) if where in ("breakthrough", "lead_goal") else goals[int(n) - 1] if where.startswith("ten_goals ") and n.isdigit() and 0 < int(n) <= len(goals) else None
        day, ask = mt.resolve(words, run["date"], base, False, run.get("year"), es)
        if not isinstance(goal, str) or not day:
            return mt.report([("date", "No goal is saved at that place. Name it as the FIX line did: breakthrough, lead_goal or ten_goals 3." if not isinstance(goal, str) else
                               mg.in_lang(run, "This goal needs a by-when. {} Ask once: by which day?").format(ask), where)], [], "Save the by-when again. Nothing was saved.")
        if was.get(goal) != day.isoformat():
            was[goal] = day.isoformat()
            if not changed:  # a date that changed is a changed answer: it is read again, reviewed again and shown again
                run.update(saves=run.get("saves", 0) + 1, reviewed=False, draft_review=False, protected_review={})
            changed.append(where.split()[0])
            print("Date read: " + mg.in_lang(run, '"{}" is {}. Say that date back to the person with its weekday, and show it that way on the page.').format(mt.one_line(words)[:60], mt.plain_date(day, es, weekday=True)))
    read = []
    for text, weekdays in dated_texts(run["answers"]):  # a day is read once, when it is said, and kept beside the words it was read from
        when = was.get(text) or (lambda d: d.isoformat() if d else None)(mt.resolve(text, run["date"], base, weekdays, run.get("year"), es)[0])
        if when:
            run["dates"][text] = when
            if text not in was:
                shown = mt.one_line(text)
                read.append("Date read: " + mg.in_lang(run, '"{}" is {}. Say that date back to the person with its weekday, and show it that way on the page.').format(shown if len(shown) <= 60 else shown[:57] + "...", mt.plain_date(when, es, weekday=True)))
    print("\n".join(read if len(read) <= 3 else read[:1] + [mg.in_lang(run, "Dates read: {} more answers in this save name a day, and each was read and is shown on the page with its date. Say back the first one, and any other the person asks about.").format(len(read) - 1)]), end="\n" if read else "")
    line = run["answers"].get("if_then") if isinstance(run["answers"].get("if_then"), str) else ""
    if "if_then" in changed or "if_then_page" not in run:  # a page is read on another day: "tomorrow" is printed as the day it was said for
        printed = mg.dated_line(line, base)
        run["if_then_page"] = printed if printed != line else ""
        if printed != line and "if_then" in changed:
            print("The if-then line names a day by a word such as tomorrow. It is kept as typed, and the page prints it with the real day: {}".format(mt.one_line(printed)))
    if jars_said(run, run["answers"]) and not isinstance(run.get("jars"), dict) and any(k in JARS_FROM for k in changed):
        print("The income answer is in. Once you know whether it is before or after tax, work out the jars before the next question: python3 mentor_run.py jars --run {} --gross yes|no [--tax-pct N|unknown]".format(a.run))
    write(a.run, run)
    if run.get("reviewed") is not True:  # one copy of the last good save, so a file cut short later can be put back
        (Path(a.run).parent / "history").mkdir(exist_ok=True)
        write(Path(a.run).parent / "history" / (Path(a.run).stem + ".last.json"), run)
    held = said_now(run, changed, new)
    once = [x for x in held if x[0] == "protected"]
    held = [x for x in held if x[0] != "protected" or list(x) not in (run.get("protected_said") or [])]  # a backstop hit is said once, then it waits for the draft review
    if once != [tuple(x) for x in run.get("protected_said") or []]:
        run["protected_said"] = [list(x) for x in once]
        write(a.run, run)
    for label, text, where in held + (looks(run) if changed else []):  # said at once, so the next question is the right one
        print("{} {}: {} [{}]".format("FIX" if (label, text, where) in held else "LOOK", label, mt.one_line(text), mt.one_line(where)))
    left, needed = [f.get("label") or f["key"] for f in open_needed(run)], [f for f in asked(run) if f.get("needed") and f["key"] not in set(run.get("skipped") or [])]
    print("Saved. {} of {} needed answers are in.".format(len(needed) - len(left), len(needed)))
    if run.get("reviewed") is True:  # a dated copy each time a reviewed run is saved, in place of revisions
        p = Path(a.run)
        (p.parent / "history").mkdir(exist_ok=True)
        n = len(list((p.parent / "history").glob(p.stem + ".r*.json"))) + 1
        write(p.parent / "history" / "{}.r{}.json".format(p.stem, n), run)
    first, (nxt, maybe) = changed and not (run.get("safety") or {}).get("reading"), next_question(run)
    ask = "the row `{}` of the tool's question table{}".format(nxt, ", if it applies here, and the row after it if it does not" if maybe else "")
    build = [f.get("label") or f["key"] for f in open_needed(run)]
    then = ("ask the next question, " + ask if nxt else "build what is still needed from the person's own words, save it, and go on to your reading and the draft review: {}".format("; ".join(build)) if build
            else "run check: every question is answered or skipped")
    print("NEXT: " + mt.tell("Settle the FIX line{} above with the person before anything else, and save the answer again. Then {}.".format("" if len(held) == 1 else "s", then) if held else
                             ("Read this answer for what the person means and record it: python3 mentor_run.py reading --run {} --reading clear|stop|no-advice --date DATE. Then {}."
                              .format(a.run, then)) if first else "Ask the next question, {}.".format(ask) if nxt else
                             "Every question is asked. Still needed before the draft: {}. Build it from the person's own words, save it, then record your reading and the draft review.".format("; ".join(build)) if build else
                             "Every question is answered or skipped. Run: python3 mentor_run.py check --run {}".format(a.run))
          + (" " + NO_NAME if run.get("version", 1) >= 2 and blank(run["answers"].get("business")) else ""))
    return 1 if held else 0


def said_now(run, changed, new=None):
    """The FIX lines a save says at once, so the guide asks again in the same turn: a goal that is the person's to decide,
    a day that cannot be found, a goal in the wrong form, an if-then line with a half missing."""
    ans, out = run["answers"], []
    if any(f["key"] == "breakthrough" for f in run.get("fields") or []):
        out = [x for x in year_rules(run, ans) if x[0] in ("date", "form", "shape", "tense", "days", "area") and x[2].split()[0].rstrip(":") in changed]
    if changed:
        out += [x for x in protected_rules(run, ans) if "mine" in changed or x[2].split(":")[0].split()[0] in set(changed) | {"goal", "first_step", "done_when"}]
    if set(changed) & {"parked", "items"} and isinstance(ans.get("items"), list):  # a parked item that is not on the list is said at the save, not first at the check
        out += [x for x in audit_rules(run, ans) if x[0] == "item" and x[1].startswith("A parked item")]
    if "start_date" in changed and isinstance(ans.get("start_date"), str) and not blank(ans["start_date"]) and not mt.run_day(run, ans["start_date"])[0]:
        out.append(("date", mg.in_lang(run, "This row needs a day that can be found on a calendar. {} Ask which day.").format(mt.run_day(run, ans["start_date"])[1]), "start_date"))
    if set(changed) & set(mt.GOAL_KEYS):  # a goal to stop something is asked about at once, in the turn it was said
        out += [("stop-goal", "This goal is worded as something to stop. Ask the person to say what they will do in its place, in their own words, and save it that way.", g[:60]) for g in mt.stop_goals(run)]
    if set(changed) & {"next_action", "lead_goal", "breakthrough"}:
        out += after_goal(run, ans)
    out += page_words(run, {k: v for k, v in (new or {}).items() if k in changed})
    out += [x for x in mm.page_fix(run, quick=True) if x[2].split(" > ")[0].split(" ")[0] in changed] + (mg.headline_fix(run) if "headline" in changed else [])
    out += (mm.day_gap(run) if set(changed) & {"next_action", "if_then"} else []) + (mm.block_rules(ans) if set(changed) & {"block", "size"} else [])
    for k in changed:  # a row with a day of its own (a first step out, an ask) is read when it is said, like the first step of a plan
        for n, r in enumerate(mt.rows_in(ans, k), 1):
            if not blank(r.get("by")) and not mt.run_day(run, r["by"])[0]:
                out.append(("date", mg.in_lang(run, "This row needs a day that can be found on a calendar. {} Ask which day.").format(mt.run_day(run, r["by"])[1]), "{} {}".format(k, n)))
    act = ans.get("next_action") if isinstance(ans.get("next_action"), dict) else {}
    if "next_action" in changed and not blank(act.get("by")) and not mt.run_day(run, act["by"])[0]:
        out.append(("date", mg.in_lang(run, "The first step needs a day that can be found on a calendar, from today on. {} Ask once: which day?").format(mt.run_day(run, act["by"])[1]), "next_action"))
    if "if_then" in changed and not blank(ans.get("if_then")) and mt.if_then_gap(ans["if_then"]):
        out.append(("if-then", "The if-then line is kept as typed and needs its two halves. {}".format(mt.if_then_gap(ans["if_then"])), "if_then"))
    return out if changed else []


def day_of(run, text):
    """The date of a reading or a draft review, or a FIX line: it is the day of the run or later, and not after today."""
    date, one = a_date(text), datetime.timedelta(days=1)
    try:
        began = a_date(run.get("date", "")) - one
    except NoDate:
        began = date
    if date < began or date > mt.today() + one:  # one day either side of the clock is a time zone, not a mistake
        return None, [("date", "{} is not a day this could have been done: the run is dated {} and this computer's clock says today is {}. Use today's date.".format(date.isoformat(), run.get("date", ""), mt.today().isoformat()), "--date")]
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
    if a.reading == "stop":  # only the fact of the stop is kept: the words that led to it are taken out of every file this tool wrote
        run.update(stopped=True, reviewed=False, draft_review=False, answers={}, dates={}, assumed=[], unresolved=[], skipped=[], protected_review={}, if_then_page="")
        run.pop("jars", None)
        here = Path(a.run).parent
        gone = [f for f in list((here / "history").glob(Path(a.run).stem + ".*.json")) + list((here / "words").glob("*")) if f.is_file() and not f.is_symlink()]
        for f in gone:
            f.unlink()
    write(a.run, run)
    print("Recorded your reading: {}.".format(a.reading))
    if a.reading == "stop":
        print("This run is closed. It is never completed, it is not offered again, and no page is made from it.")
        print("The answers were taken out of the run, its copies and the words folder ({} file{} removed). Only the fact of the stop is kept.".format(len(gone), "" if len(gone) == 1 else "s"))
        print("NEXT: Stop the exercise. Say what the table in references/mentor-rules.md gives for this kind of moment, in two or three kind sentences, and point to the person it names. "
              "End warmly and say what happens next: \"{}\" If the person then asks for a different, purely business topic, run start again: it makes a new run.".format(mg.STOP_CLOSE_ES if run.get("lang") == "es" else mg.STOP_CLOSE))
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
    lines, held, said = mg.plan_lines(run), [], None
    ask = ('For each line of the plan, answer one question in your own words, with a short reason: is this line itself a protected decision (the decision on a marriage, a family relationship or custody, '
           'a medical treatment or a medicine, a legal action, a tax position, a loan or an investment, or firing or disciplining a named person)? Write the answers to a file as JSON, '
           '{"goal": "no, because ...", "first_step": "no, because ...", "if_then": "no, because ...", "steps": ["no, because ...", "..."], "fields": {"done_when": "no, because ...", "obstacle": "..."}}, '
           "and give it as --protected-file. Under fields, give one answer for every other answer that is filled in, by its key: it covers every line of that answer. "
           "A business goal that only mentions such a topic is a no. A step to talk to a banker, an accountant, a lawyer or a doctor and get their answer in writing is a no. "
           'For the rows already under "mine" (fields, key mine) the honest answer is "yes, because ...": there a yes means they stay under Mine to decide and nowhere else, and it is accepted.')
    if lines:
        try:
            said = load(a.protected_file) if a.protected_file else None
        except (Damaged, OSError):
            said = None
        if not isinstance(said, dict):
            return mt.report([("draft-review", ask, "--protected-file")], [], "Write the file, then run draft-review again with --protected-file. Nothing was recorded.")
        steps, more = said.get("steps") if isinstance(said.get("steps"), list) else [], said.get("fields") if isinstance(said.get("fields"), dict) else {}
        for where, words in lines:
            n = int(where.split()[1]) if where.startswith("steps ") else 0
            v = (steps[n - 1] if n <= len(steps) else None) if n else said.get(where) if where in ("goal", "first_step", "if_then") else more.get(where)
            m = JUDGED.match(v) if isinstance(v, str) else None
            spot = "{}: {}".format(where.replace("steps ", "steps, line "), mt.one_line(words)[:60])
            if not m or len(m.group(2).split()) < 3:
                fix.append(("draft-review", 'This line has no answer with a reason. Write "no, because ..." or "yes, because ..." in your own words: is this line itself a protected decision?', spot))
            elif m.group(1).lower() != "no" and where == "mine":  # already kept apart: the yes is the honest answer, and it means the rows stay under Mine to decide
                held.append({"where": where, "words": words, "answer": "yes", "because": mt.one_line(m.group(2))[:300]})
            elif m.group(1).lower() != "no":
                fix.append(("protected", "Your own answer is yes: this line is itself a protected decision, so it is never planned. Take it out of the plan. " + WHY
                            + " Then ask for another line in its place, and run your reading and the draft review again.", spot))
            else:
                held.append({"where": where, "words": words, "answer": "no", "because": mt.one_line(m.group(2))[:300]})
        fix = fix or protected_rules(dict(run, protected_review={"lines": held}), run["answers"])  # words kept under mine are refused here, before the yes
        if fix:
            return mt.report(fix, [], "Nothing was recorded. Settle each line above, then run draft-review again.")
    run.update(draft_review=True, draft_review_date=date, protected_review={"date": date, "lines": held})
    write(a.run, run)
    for line in mt.DRAFT_REVIEW:
        print("- " + line)
    print("Recorded on {}: you went through your draft against these {} lines. This is your own review, written down. It is not proof.".format(date, len(mt.DRAFT_REVIEW)))
    run.pop("protected_said", None)
    write(a.run, run)
    print('NEXT: ' + mt.tell('Show the draft to the person in words. Ask: "Is it right as written, or what would you change?" Fix what they name and show it again. '
                             'A clear yes to that question is the yes: save it on its own, {"reviewed": true}. A yes with a change in it is a change.'))
    return 0


def cmd_check(a):
    run = load(a.run)
    fix = problems(run, a.run)
    if fix and fix[0][2] == "closed":
        return mt.report(fix, [], "Make no page. Do not go back to this run.")
    return mt.report(fix, looks(run), "Fix each FIX line with the person, save, then check again." if fix else
                     "The run is complete. Build the page file from it: python3 mentor_run.py page-json --run {0} --out {1}".format(a.run, Path(a.run).with_name("page-" + Path(a.run).name)))


def same(page):
    """A page file as one line of text, so two are the same only when every value is the same value of the same kind."""
    return json.dumps(page, sort_keys=True, ensure_ascii=False)


def own_log(own, page_file):
    """The FIX lines that keep a check-in log page from being made. --own takes a check-in log this tool wrote, and never a
    run. The page is the log's own page, as mentor_log.py builds it: every figure, date and line on it is held against the
    log, the name at its top is the complete plan's own, and every line of the person's words on it was written down by a
    check-in with the guide's recorded answer. The practice's runs still count: no log page while the newest one is closed
    at a stop, or while none is complete."""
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
    if not runs:
        return [("run", "No plan is saved beside this log, so no reading, draft review or yes is on record for it. Make the plan first. A plan made in a plain chat has no log page: "
                 "its check-ins are kept in the chat, in words.", path.name)]
    if not any(r.get("reviewed") is True and not mt.gate(r, f) for _, _, r, f in runs):
        return [("run", "No run of this practice is complete yet: the plan behind this log has no reading, draft review and yes on record. Finish it first: python3 mentor_run.py check --run {}".format(runs[-1][3]), runs[-1][1])]
    try:
        page = load(page_file)
    except ValueError:
        page = None
    name = ml.page_name(path.parent, log["practice"])  # the name the complete plan holds, reviewed there: the page file cannot vouch for its own
    if (not isinstance(page, dict) or not any(v["status"] == ml.DONE for v in log["entries"].values()) or page.get("language", "en") not in ("en", "es")
            or same(page) != same(ml.build_page(log, name, page.get("language", "en")))):
        return [("log", "This page file is not the log's own page. Every figure, date and line on a log page comes from the log, and the name at its top from the finished plan, so write it again with "
                 "mentor_log.py page-json and change nothing in it by hand. A log with no day done has no page yet.", Path(page_file).name)]
    return ml.not_printed(log, str(path.parent)) + ml.page_held(log, name)


def cmd_page(a):
    """The one way a mentor page is made: the run check, then the page text check, and only then the page builder. The
    builder (show_page.py) is general. It builds any page file and knows nothing about runs, readings or stops."""
    if bool(a.run) == bool(a.own):
        return mt.usage("Name the run the page is made from: page --run RUN.json --page PAGE.json --out FILE.html. Only a check-in log page has no run: give --own LOG.json in its place.",
                        "Run page again with --run.")
    home, out = Path(a.run or a.own).resolve().parent, Path(a.out)
    if out.resolve().parent != home or out.parent.resolve() != home:  # everything written for the person stays in the tool's own folder
        return mt.report([("out", "The page is written in the tool's own folder, beside the run: {}. Name it there.".format(home.name), "--out")], [], "Run page again with --out inside that folder. No page was made.")
    if out.suffix.lower() != ".html" or out.is_symlink() or (out.exists() and not out.is_file()):  # a page never writes over a run, a log or a page file, and never through a link
        return mt.report([("out", "The page is an .html file of its own, such as \"My Year Plan 2027.html\". A run, a log, a page file or a link is never written over.", "--out")], [],
                         "Run page again with --out naming an .html file in that folder. No page was made.")
    if a.run:
        run = mm.with_tally(load(a.run), a.run)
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
                                                             "--dir DIR --practice P --out DIR/page-log-P.json" if fix[0][0] in ("own", "log") else " Go back to the run and finish it first." if fix[0][0] in ("reading", "run") else
                                                             " Change that day in the log with the person (python3 mentor_log.py amend), then run page-json and page again. Never change a page file by hand."))
    try:
        fix, look = [], []
        if a.own:
            load(a.page)  # held against the log above: its own layout, the plan's own name, and only words a check-in wrote down
        elif same(load(a.page)) != same(mm.lay(run)[0]):  # every line of a page comes from the run: a word, a row or a section added or changed by hand is seen, in every tool
            fix = [("own", "This page file is not the run's own page. Every line of a page comes from the run, so write it again with mentor_run.py page-json and change nothing in it by hand. "
                    'A different headline is saved in the run, where it is reviewed like every other line: {"headline": "..."}.', Path(a.page).name)]
    except (ValueError, OSError) as err:
        return mt.usage(str(err) if isinstance(err, ValueError) and not isinstance(err, Damaged) else "No page file at {}, or it is not JSON.".format(a.page), "Write the page file with page-json, then run page again. No page was made.")
    if fix:
        return mt.report(fix, look, "Run page-json again, then run page again. No page was made.")
    builder = next((p for p in (HERE / "show_page.py", HERE.parent / "look" / "show_page.py") if p.is_file()), None)
    if not builder:
        return mt.usage("show_page.py is not beside this script.", "Set up this tool on this computer again, then run page again. No page was made.")
    head = load(a.page).get("headline")
    long_head = isinstance(head, str) and len(head) > 95  # set one size down by the page's own style, so the shared builder's line about 95 characters is not passed on: the one note on length is page-json's, at 125
    fd, tmp = tempfile.mkstemp(dir=str(home), prefix=".page-", suffix=".html")  # the builder writes into a fresh file of this run's own; the page is then moved into place whole
    os.close(fd)
    try:
        for step in (["check", a.page], ["build", a.page, tmp]):
            p = subprocess.run([sys.executable, "-B", str(builder)] + step, capture_output=True, text=True)
            print("\n".join(ln.replace(tmp, str(a.out)) for ln in (p.stdout + p.stderr).splitlines() if ln.strip() and not ln.startswith("NEXT:") and not (long_head and "headline:" in ln and "Under 95" in ln)))
            if p.returncode:
                print("NEXT: Fix the page file as the lines above say, then run page again. No page was made.")
                return 1
        html = Path(tmp).read_text(encoding="utf-8")
        mg.write_text(out, html.replace("</head>", "<style>" + mg.PRINT_CSS + mg.SORT_CSS + (mg.HEAD_CSS if long_head else "") + "</style></head>", 1) if "</head>" in html else html)
    finally:
        for f in (tmp, tmp + ".tmp"):
            if os.path.lexists(f):
                os.unlink(f)
    for label, text, where in look + (looks(run) + mm.sheets_look(run, load(a.page)) if a.run else []):
        print("LOOK {}: {} [{}]".format(label, text, where))
    print("NEXT: Open the page and read it once yourself. The checks read for patterns and have known gaps, so your own review still comes first. Then tell the person where it is: {}".format(a.out))
    return 0


def cmd_finish(a):
    """My Year Plan, finished later: a plan made in the short pass becomes the full plan. Every answer is kept. The yes and the
    draft review are cleared, because the plan is about to grow, and a copy of the short plan is already in history. A question
    the person skipped in the short pass stays skipped and is not asked again, and a first step whose day has passed is asked for again."""
    run = load(a.run)
    if run.get("stopped"):
        return mt.report([("reading", CLOSED, "closed")], [], "Make no page. Do not go back to this run.")
    was = run.get("pass") == "event"
    if was:
        run.update({"pass": "full", "finished_from": "event", "event_later": run.get("later") or [], "later": [], "later_es": [], "later_page": [], "later_page_es": [],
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


def cmd_page_json(a):
    """Lays the page file out from the run: the fixed parts, the answers as saved and the credit lines."""
    run, out = mm.with_tally(load(a.run), a.run), Path(a.out)
    fix = problems(run, a.run)
    if fix and fix[0][2] == "closed":
        return mt.report(fix, [], "Make no page. Do not go back to this run.")
    if out.resolve().parent != Path(a.run).resolve().parent or not mt.re.fullmatch(r"page-[\w.-]+\.json", out.name) or out.is_symlink():
        fix.append(("out", "The page file is written beside the run, named page-<run name>.json, such as page-plan-2027.json.", "--out"))
    if fix:
        return mt.report(fix, [], "Settle each line above, then run page-json again. Nothing was written.")
    page, notes = mm.lay(run)
    write(out, page)
    print("Wrote {}. Every line is the run's own: the answers as saved, the fixed headings and the credit lines.".format(out))
    for n in notes:
        print("LOOK headline: " + n)
    print("NEXT: " + mt.tell("{}Then make the page: python3 mentor_run.py page --run {} --page {} --out \"{}\"".format(
        "Change nothing in it by hand. ", a.run, out, Path(a.run).parent / mm.page_file(run, page))))
    return 0


def cmd_credits(a):
    run = load(a.run)
    due = mt.due_credits(run)  # the cards of the questions that were asked and answered; a part left out or left for later is not credited
    if not a.full and mt.short_credits(run):  # the one form a page carries: one line for each teacher, with the programs the cards come from
        print("\n".join(mt.short_credits(run)))
        print("NEXT: These are the lines the page carries under Where this comes from, word for word: one line for each teacher used. page-json puts them there. "
              "Each card's own Source line is what you say in the chat as you teach it, and credits --full prints them all when the person asks for the list.")
        return 0
    for source in dict.fromkeys(c["source"] for c in due):  # two cards from one worksheet share a line
        print(source)
    print("Card versions: " + ", ".join("{} v{}".format(c["id"], c["version"]) for c in due) + ".")
    print("NEXT: " + ("This is the full list, for the person who asks for it. The page carries the shorter lines that credits prints without --full." if mt.short_credits(run) else
                      "Put each Source line, word for word, under Where this comes from on the page."))
    return 0


def cmd_list(a):
    runs = []
    for p in sorted(Path(a.dir).glob("*.json")):
        try:
            r = load(p)
        except ValueError:
            if not p.name.startswith(("log-", "backup-", "undo-", "done-", "page-")):
                runs.append("{}: this file cannot be read (empty or cut short). Run start for its tool: it moves the file aside, whole, and puts back the last good copy when there is one".format(p.name))
            continue
        if isinstance(r, dict) and "tool" in r and set(r.get("answers") or {}) - {"business"} and not r.get("stopped"):  # a run closed at a stop, or one with no answer but the carried name, is never listed
            runs.append("{}: {}, {}, {}".format(p.name, r.get("title", r["tool"]), r.get("date", ""), ("reviewed" if r.get("reviewed") is True else "open")
                                                   + (", short pass with {} part(s) to finish later".format(len(r.get("later") or [])) if r.get("pass") == "event" and r.get("later") else "")))
    print("\n".join(runs) if runs else "No runs here yet.")
    print("NEXT: " + ("Offer to pick up an open run, or start a new one." if any(", open" in r for r in runs) else
                      "No run is open. A short plan here has parts to finish later: when the person asks to finish it, run python3 mentor_run.py finish --run FILE on that plan. "
                      "For anything else, start a new run for the tool the person asks for." if any("to finish later" in r for r in runs) else "No run is open. Start a new one for the tool the person asks for."))
    return 0


def cmd_year(a):
    print(plan_year(a_date(a.date)))
    return 0


def cmd_jars(a):
    return mm.cmd_jars(a, load, write)


def cmd_import(a):
    return mm.cmd_import(a, cmd_start, cmd_save, load)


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
    p.add_argument("--year", type=mt.plain_int)
    p.add_argument("--lang", choices=("en", "es"))
    p = sub.add_parser("save", add_help=False)
    p.add_argument("--run", required=True)
    p.add_argument("--answers-file", required=True)
    for name in ("check", "credits", "finish"):
        sub.add_parser(name, add_help=False).add_argument("--run", required=True)
    sub.choices["credits"].add_argument("--short", action="store_true")
    sub.choices["credits"].add_argument("--full", action="store_true")
    p = sub.add_parser("reading", add_help=False)
    p.add_argument("--run", required=True)
    p.add_argument("--reading", required=True, choices=mt.READINGS)
    p.add_argument("--date", required=True)
    p = sub.add_parser("page-json", add_help=False)
    p.add_argument("--run", required=True)
    p.add_argument("--out", required=True)
    p = sub.add_parser("draft-review", add_help=False)
    p.add_argument("--run", required=True)
    p.add_argument("--date", required=True)
    p.add_argument("--protected-file")
    p = sub.add_parser("page", add_help=False)
    p.add_argument("--run")
    p.add_argument("--own")
    p.add_argument("--page", required=True)
    p.add_argument("--out", required=True)
    sub.add_parser("list", add_help=False).add_argument("--dir", required=True)
    sub.add_parser("year", add_help=False).add_argument("--date", required=True)
    p = sub.add_parser("import", add_help=False)
    p.add_argument("--dir", required=True)
    p.add_argument("--block-file", required=True)
    p.add_argument("--date", required=True)
    p.add_argument("--year", type=mt.plain_int)
    p.add_argument("--lang", choices=("en", "es"))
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
        cmd = {"start": cmd_start, "save": cmd_save, "check": cmd_check, "credits": cmd_credits, "list": cmd_list, "year": cmd_year, "jars": cmd_jars,
               "reading": cmd_reading, "draft-review": cmd_draft_review, "page": cmd_page, "page-json": cmd_page_json, "finish": cmd_finish, "import": cmd_import}[a.cmd]
        if a.cmd in ("save", "reading", "draft-review", "finish", "jars") and getattr(a, "run", None):
            with mg.locked(a.run):  # one writer at a time, so two sessions on one plan never lose an answer
                return cmd(a)
        return cmd(a)
    except Damaged as err:
        print("FIX damaged: {} cannot be read. It is empty, cut short or not a file this tool wrote. Nothing was changed.".format(err))
        print("NEXT: " + mt.tell("If it is the run file: run start again for this tool, in the same folder. It moves the damaged file aside, whole, and puts back the copy kept at the last good save, "
                                 "so at most the last answer is asked again. If it is an answers file, write it again as JSON and save."))
        return 1
    except NoDate as err:
        return mt.usage("{} is not a date on the calendar, or is not written year-month-day. Nothing was changed.".format(err), "Run the command again with a real date, written like 2027-02-28.")
    except mt.TROUBLE as err:
        return mt.trouble(err, "Check that the run file or answers file named in the command is there and is the one this tool wrote, then run it again.")
    except (SystemExit, ValueError) as err:
        return mt.usage("That command was not understood{}.".format("" if isinstance(err, SystemExit) else ": " + str(err)),
                        "Run: python3 mentor_run.py start, save, reading, draft-review, check, finish, page-json, page, import, credits, list, year, jars or version. Dates are written 2027-01-04.")


if __name__ == "__main__":
    mt.finish(main)
