#!/usr/bin/env python3
"""The Command Day worked example: a made-up coach's week, made by running the real scripts end to end.

Rosa Delgado and Made-Up Coaching are made up, and so is everyone else named here, every meeting and every number. Every
web address is on example.com, and GoHighLevel is the local fake (fake_ghl.py, 127.0.0.1) with its test key: no real
account, calendar, key or host is used.

  python3 make_example.py --out FOLDER [--demo SKILL/assets/demo]

FOLDER is emptied first (only when it is empty or was made by this script) and filled with the member's folder as the
assistant would leave it after following SKILL.md: the Business File, Monday's set up and CEO Day, Tuesday's pasted day,
plan, preview, yes and GoHighLevel focus blocks (previews first, then --yes against the fake after the recorded yes),
Tuesday's Today page and evening close, a "just tell me" Wednesday, an Agent Forge brief, a Build It brief and a morning
routine prompt (each passing day_check.py), Friday's weekly review and the Business File lines. transcript.md holds every
command in order with its output; README.md lists them.

--demo copies the parts a member looks at in Demo mode into the skill's assets/demo/ (text only: the pages, the day plans,
the briefs, the routine prompt, the evening close and the transcript; never the Business File, the log or anything from
GoHighLevel). Every file it copies says the business, the people and the numbers are made up.

Needs Python 3.9 or later (the member's time zone by name). Standard library only. Exit 0 when every step ran as
expected; a step that did not stops the run with its output.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import argparse, json, os, re, shutil, subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
SK = HERE.parents[1] / "skills/buildroom-command-day"
SCRIPTS = SK / "scripts"
TEMPLATE = SK / "references/business-file-template.md"
MARK = ".commandday-example"
CD = "command-day"
TUE, WED, FRI = "2026-12-15", "2026-12-16", "2026-12-18"
MADE_UP = ("Made up for the Command Day demo: Rosa Delgado, Made-Up Coaching, every person, meeting and number here are "
           "invented.")

# --- the made-up member's Business File (filled from the template) ------------------------------------------------

NOTE = "_" + MADE_UP + "_"
HEAD = {"**Owner:**": "Rosa Delgado (made up)", "**Business:**": "Made-Up Coaching (made up)",
        "**Last updated:**": "2026-12-07 by Founder Compass"}
FILE = {
    1: ("2026-11-02", "Business Snapshot", {
        "What I do": "Career coaching for people changing careers after 50, online, based in Chicago",
        "Who I serve (niche + segment)": "Professionals 50 to 65 ready to leave a long career for work that fits the next chapter",
        "Core result I deliver": "A named next direction and a plan for the first conversations in a new field",
        "Current price / price range": "$1,500 a seat in the eight-week group; $3,000 one to one",
        "Lead sources today (how people find me)": "Referrals and a monthly talk at the public library",
        "Tools": "email platform: GoHighLevel · CRM: GoHighLevel · website/page builder: GoHighLevel · automation: GoHighLevel",
        "How someone books or buys (link if there is one)": "A free 20-minute call: https://example.com/book",
        "Background and credentials": "26 years in hospital administration; career coach since 2019",
        "A typical client result (the honest middle case, or \"none yet\")": "A named direction and three or four real conversations in the new field by week eight",
        "Never claim or promise": "A new job by a date; any salary figure",
        "Retired lines": "\"Work smarter, not harder\"; \"Find your passion\""}),
    3: ("2026-11-09", "Signature Offer", {
        "Offer name": "The Next Chapter Group",
        "Core transformation promise (one sentence)": "From \"what am I even qualified for\" to a named direction and a plan",
        "Engagement structure (length, format)": "Eight weekly group sessions on video, $1,500 a seat, at most eight people",
        "Named deliverables": "The Strengths Inventory; a one-page direction statement",
        "Guarantee (full wording)": "None offered",
        "Urgency (why now, real)": "The January group starts January 12"}),
    12: ("2026-11-20", "Weekly Ops Dashboard", {
        "Weekly ops meeting (day · time · attendees)": "None; Rosa works alone",
        "Current constraint (one line · since)": "People ask about the group and wait days for a reply · since 2026-11"}),
    17: ("2026-12-07", "Founder Compass", {
        "Zone of genius": "Helping someone name what they are already good at",
        "Spark zone": "Group sessions and library talks",
        "Drain zone": "Admin, invoices and retyping the same intake questions"}),
    26: ("2026-12-07", "Founder Compass", {
        "Automations I can hand work to": "New enquiry welcome · sends my welcome email and a link to book a call · GoHighLevel workflow"}),
}
# Template lines whose shape is not "label: value", replaced whole.
LINES = {
    "  - —": "  - Discovery calls booked · Rosa · 5 a week · GoHighLevel calendar",
}

# --- what Rosa typed, pasted or said (each saved to a file first, as the rules say) --------------------------------

PRIORITY = "Fill the January group by January 12"
BOUNDARY = "No new projects or podcast spots until January 13"
OUTCOME = "Everyone who asked about the group has had a call with me"
KILLS = "stop: the second newsletter\npause: the podcast idea\nshelve: the online course\ncut: the Friday networking breakfast"
TUE_DAY = """11:30 to 12:00 Discovery call with Jordan Lee
12:30 to 1:15 pm Lunch
2:00 pm Coaching session with Priya Shah (1 hour)
4:00 to 4:15 pm Call with the library about the January talk
"""
TUE_YES = "Yes to 1, 2 and 3. Put them in GoHighLevel."
TOMORROW = "Write Thursday's library talk outline, 9:00 at the kitchen table"
WED_DAY = """1:00 to 2:00 pm Coaching session with Sam Ortiz
"""
WEEK_GOALS = ("Call everyone on the January group waitlist\nFinish the January welcome packet\n"
              "Book two library talks for February")

TUE_TASKS = {
    "tasks": [
        {"id": "T1", "title": "Call the three people who asked about the group program", "minutes": 90, "pile": "top",
         "payoff": {"text": "Each seat in the January group is $1,500.", "source": "§3"},
         "first_step": "Open the list of three names and dial the first one", "place": "at my desk, phone in hand",
         "serves_priority": True},
        {"id": "T2", "title": "Finish the January welcome packet", "minutes": 45, "pile": "next"},
        {"id": "T3", "title": "Write Thursday's library talk outline", "minutes": 30, "pile": "next"},
        {"id": "T4", "title": "Update the speaker bio", "minutes": 20, "pile": "later"},
        {"id": "T5", "title": "Tidy the shared drive", "minutes": 30, "pile": "later"},
        {"id": "T6", "title": "Order new business cards", "minutes": 15, "pile": "later"},
        {"id": "T7", "title": "Sort the workshop photos", "minutes": 20, "pile": "later"},
        {"id": "H1", "title": "Summarize last week's enquiries on one page", "minutes": 20, "pile": "handoff", "route": "ai-now"},
        {"id": "H2", "title": "Draft replies to new group enquiries each morning", "minutes": 20, "pile": "handoff",
         "route": "agent-forge"},
    ],
    "waiting": ["Priya's signed agreement", "The library's answer about the January room"],
    "forgetting": "The invoice for the November workshop",
}
WED_TOP = {"id": "T3", "pile": "top", "minutes": 30,
           "payoff": {"text": "Most of my clients first meet me at a library talk.", "source": "you said"},
           "first_step": "Write the three questions people asked last time", "place": "at the kitchen table",
           "serves_priority": True}
WED_HANDOFF = {"id": "H1", "title": "Build a simple intake form for the group", "minutes": 15, "pile": "handoff", "route": "build-it"}

AGENT_FORGE = """# Agent Forge brief: draft replies to new group enquiries

{note}

## Outcome
Every new enquiry about the January group has a draft reply waiting in my drafts folder by 9:00, written in my voice. Done means I can read each draft and send it myself in under a minute.

## Inputs it reads
My inbox (new messages since yesterday), Business File §1 for how I talk and §3 for the group details.

## What it must never do
Never send, pay, delete or change anything without my yes.
Never quote a price or a date that is not in §3.

## When it asks the member
When an enquiry asks about something not in §3, it leaves a note at the top of the draft and asks me.

## Trust stage
Starts at shadow: it drafts and I do the work. It moves to approve-each only when I say so, and never past approve-each without my say.

## Tools it may use
Read the inbox, create a draft. Nothing else.

## How the member checks it
I read the drafts each morning during my plan, for the first two weeks.

## Where it came from
Command Day, {date}, from the task "Draft replies to new group enquiries each morning".
"""

BUILD_IT = """# Build It brief: a simple intake form for the group

{note}

## The problem, in the member's words
"I type the same five questions into every enquiry email, and I lose the answers."

## Who uses it
People who ask about the January group, and me when I read their answers.

## What it must do
Ask the five intake questions on one page.
Save each answer to a sheet I can open.
Show me the new answers each morning.

## What it must never do
Never send an email or a message, never take a payment, and use test data only until I say otherwise.

## How the member will know it works
I fill it in myself with made-up answers and see them in the sheet.

## What it connects to
Google Sheets.

## Where it came from
Command Day, {date}, from the task "Build a simple intake form for the group".
"""

ROUTINE = """{note}

Every weekday at 7:30 in America/Chicago, read my calendar for today, my Business File and the command-day folder.
Draft my morning plan: one top task with why it pays and its source, two or three next, and the day's blocks at about 70% of my free time with buffers, peak hours 9:00 to 11:00 protected.
Save the draft plan and a draft Today page in command-day. This run reads and drafts only.
Never add, change or delete a calendar event. Never send an email or a message. Never start a workflow, create a task or approve anything.
Leave every focus block as proposed; I say yes to them in a live session.
Set every send, create and delete tool to Always ask.
"""

# --- running the tools --------------------------------------------------------------------------------------------


class Run:
    def __init__(self, out, base=None):
        self.out, self.base, self.steps = out, base, []

    def clean(self, text):
        text = text.replace(str(self.out) + os.sep, "").replace(str(self.out), ".").replace(str(SK), "<skill>")
        if self.base:
            text = text.replace(self.base, "<fake GoHighLevel>")
        return text

    def __call__(self, note, cmd, expect=0, env=None):
        argv = [sys.executable, "-B", str(SCRIPTS / cmd[0])] + cmd[1:]
        e = {k: v for k, v in os.environ.items() if not k.startswith(("GHL_", "CALENDLY_", "BUILDROOM_TEST_"))}
        e.update(PYTHONDONTWRITEBYTECODE="1", **(env or {}))
        r = subprocess.run(argv, cwd=str(self.out), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, env=e, timeout=300)
        out = self.clean(r.stdout.rstrip())
        line = " ".join(["python3 <skill>/scripts/" + cmd[0]] + [quote(a) for a in cmd[1:]])
        self.steps.append((note, line, out, r.returncode))
        if r.returncode != expect:
            raise SystemExit("Step failed (exit {}, expected {}): {}\n$ {}\n{}".format(r.returncode, expect, note, line, out))
        return out


def quote(a):
    a = str(a)
    return a if re.fullmatch(r"[\w./:=@%+,-]+", a) else "'" + a.replace("'", "'\\''") + "'"


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json(path, data):
    write(path, json.dumps(data, indent=1, ensure_ascii=False) + "\n")


def business_file():
    out, sec = [], None
    for line in TEMPLATE.read_text(encoding="utf-8").splitlines():
        m = re.match(r"## (\d+)\. ", line)
        if m:
            sec = int(m.group(1))
        for k, v in HEAD.items():
            if line.startswith(k):
                line = "{} {}".format(k, v)
        if line.startswith("# Build Room Business File"):
            out += [line, "", NOTE]
            continue
        if sec == 12 and line in LINES:
            line = LINES[line]
        if sec in FILE:
            date, by, fields = FILE[sec]
            if line.startswith("**Status:** not started"):
                line = "**Status:** complete · **Updated:** {} · **By:** {}".format(date, by)
            for label, value in fields.items():
                # "- **Label (note):**" or "- **Label** (note):"
                if line.startswith("- **" + label) or line.startswith("- **" + label.split(" (")[0] + "**"):
                    cut = line.index(":**") + 3 if ":**" in line else line.rindex(":") + 1
                    line = line[:cut] + " " + value
        out.append(line)
    text = "\n".join(out) + "\n"
    missing = [(s, l) for s, (_, _, f) in FILE.items() for l, v in f.items() if (" " + v) not in text]
    if missing or any(v not in text for v in LINES.values()):
        raise SystemExit("Business File labels not found in the template: {}".format(missing))
    return text


def make(out, demo=None):
    sys.path.insert(0, str(HERE))
    import fake_ghl
    if out.exists() and any(out.iterdir()) and not (out / MARK).exists():
        raise SystemExit("{} is not empty and was not made by this script; give an empty or new folder.".format(out))
    shutil.rmtree(str(out), ignore_errors=True)
    out.mkdir(parents=True)
    write(out / MARK, "Made by tests/commandday/make_example.py. Rebuilt from scratch on every run.\n")
    cd = out / CD

    # Earlier sessions left the Business File (§1, §3, §12, §17, and §26's automations line).
    write(out / "BUILDROOM_BUSINESS_FILE.md", business_file())

    fake = fake_ghl.Fake()
    base = fake.start()
    run = Run(out, base)
    # The Key Ring saved the key and the location id earlier; Rosa gave her user id in set up. All of it is the fake's.
    ghl = {"GHL_TOKEN": fake_ghl.TOKEN, "GHL_LOCATION_ID": fake_ghl.LOC, "GHL_USER_ID": fake_ghl.USER,
           "GHL_API_BASE": base, "BUILDROOM_TEST_FAKE_GHL": "1"}

    def inbox(name, text):
        """Words Rosa typed or pasted: written to a file with the file tool, never put in a shell command."""
        write(cd / "inbox" / name, text if text.endswith("\n") else text + "\n")
        return CD + "/inbox/" + name

    try:
        # Monday: set up (five questions at most), then her first CEO Day.
        run("Monday, set up: the log with Rosa's work hours, peak hours, open window and time zone.",
            ["day_log.py", "init", "--work", "09:00-17:00", "--peak", "09:00-11:00", "--open", "16:00-17:00", "--tz", "America/Chicago"])
        run("Monday, CEO Day: the 30-day priority, the boundary, the one outcome and the kill list, in Rosa's words.",
            ["day_log.py", "month", "--month", "2026-12", "--priority-file", inbox("priority.txt", PRIORITY),
             "--boundary-file", inbox("boundary.txt", BOUNDARY), "--outcome-file", inbox("outcome.txt", OUTCOME),
             "--kill-file", inbox("kill.txt", KILLS), "--date", "2026-12-14"])
        run("The CEO Day page.", ["day_today.py", "build-month", CD + "/months/2026-12.json", CD + "/CEO-Day-2026-12.html"])

        # Tuesday morning: no calendar connector in this chat, so Rosa pastes her day.
        run("Tuesday: Rosa pasted her day (saved to a file first).",
            ["day_calendar.py", "paste", "--text-file", inbox("day-" + TUE + ".txt", TUE_DAY), "--date", TUE])
        write_json(cd / "inbox" / "tasks-{}.json".format(TUE), TUE_TASKS)
        run("Tuesday: fit the sorted tasks into about 70% of the free time, the one thing in peak hours.",
            ["day_plan.py", "plan", "--date", TUE, "--tasks", CD + "/inbox/tasks-{}.json".format(TUE),
             "--calendar", CD + "/calendar/{}.json".format(TUE)])
        day = CD + "/days/{}.json".format(TUE)
        run("The checker on the plan: the payoff is in §3, nothing overlaps, no dash or promise.",
            ["day_check.py", "plan", day, "--file", "BUILDROOM_BUSINESS_FILE.md", "--log", CD + "/log.json"])
        run("The checker on the calendar writes: own calendar, no one invited, nothing of anyone else's touched.",
            ["day_check.py", "writes", day, "--log", CD + "/log.json"])
        run("Record the plan as shown and print the numbered list to preview.", ["day_log.py", "day", "--date", TUE])
        for w in ("W1", "W2", "W3"):
            run("The GoHighLevel preview for {} (reads only).".format(w), ["ghl_day.py", "block", "--day", TUE, "--item", w], env=ghl)
        if fake.writes():
            raise SystemExit("A preview sent a write to the fake GoHighLevel: {}".format(fake.writes()))
        run("Rosa's yes, typed by her in a turn of its own (saved to a file exactly as typed).",
            ["day_log.py", "approve", "--date", TUE, "--items", "W1", "W2", "W3", "--words-file", inbox("yes-" + TUE + ".txt", TUE_YES)])
        for w in ("W1", "W2", "W3"):
            run("After the recorded yes: add {} to Rosa's own time in GoHighLevel.".format(w),
                ["ghl_day.py", "block", "--day", TUE, "--item", w, "--yes"], env=ghl)
        run("Run again: nothing is added twice.", ["ghl_day.py", "block", "--day", TUE, "--item", "W1", "--yes"], expect=1, env=ghl)
        if fake.problems or len(fake.writes()) != 3:
            raise SystemExit("The fake GoHighLevel saw a problem: {} ({} writes)".format(fake.problems, len(fake.writes())))
        run("H1, hand to AI now: the assistant writes the one-page summary in the chat. Recorded.",
            ["day_log.py", "handoff", "add", "--date", TUE, "--item", "H1"])
        write(cd / "handoff" / "agent-forge-enquiry-replies.md", AGENT_FORGE.format(note=NOTE, date=TUE))
        run("H2, a bigger agent: the Agent Forge brief, checked before Rosa sees it.",
            ["day_check.py", "brief", CD + "/handoff/agent-forge-enquiry-replies.md", "--file", "BUILDROOM_BUSINESS_FILE.md"])
        run("Record the Agent Forge handoff with its brief.",
            ["day_log.py", "handoff", "add", "--date", TUE, "--item", "H2", "--file", CD + "/handoff/agent-forge-enquiry-replies.md"])
        run("Tuesday's Today page.", ["day_today.py", "build-day", day, CD + "/Today-{}.html".format(TUE)])

        # Tuesday evening: the close.
        close = run("Tuesday evening: what got done, what rolls forward with a neutral note, and tomorrow's one thing.",
                    ["day_log.py", "close", "--date", TUE, "--done", "T1", "T2", "--roll", "T3=wrong-time",
                     "--tomorrow-file", inbox("tomorrow.txt", TOMORROW)])
        write(cd / "evening-{}.md".format(TUE), evening_md(close))

        # Wednesday: "I'm tired, just tell me what to do today."
        run("Wednesday: Tuesday's open items, carried with a neutral note.", ["day_plan.py", "roll", "--date", WED])
        tf = cd / "inbox" / "tasks-{}.json".format(WED)
        tasks = json.loads(tf.read_text(encoding="utf-8"))
        for t in tasks["tasks"]:
            if t.get("id") == WED_TOP["id"]:
                t.update(WED_TOP)
                t.pop("note", None)
        tasks["tasks"].append(WED_HANDOFF)
        write_json(tf, tasks)
        run("Wednesday: Rosa pasted her day.", ["day_calendar.py", "paste", "--text-file", inbox("day-" + WED + ".txt", WED_DAY), "--date", WED])
        run("Wednesday, low-energy mode: one thing, at most one handoff, everything else out of sight.",
            ["day_plan.py", "plan", "--date", WED, "--tasks", CD + "/inbox/tasks-{}.json".format(WED),
             "--calendar", CD + "/calendar/{}.json".format(WED), "--low-energy"])
        wday = CD + "/days/{}.json".format(WED)
        run("The checker on Wednesday's plan.", ["day_check.py", "plan", wday, "--file", "BUILDROOM_BUSINESS_FILE.md", "--log", CD + "/log.json"])
        run("Record Wednesday's plan and the list to preview.", ["day_log.py", "day", "--date", WED])
        write(cd / "handoff" / "build-it-intake-form.md", BUILD_IT.format(note=NOTE, date=WED))
        run("The Build It brief for the intake form, checked.",
            ["day_check.py", "brief", CD + "/handoff/build-it-intake-form.md", "--file", "BUILDROOM_BUSINESS_FILE.md"])
        run("Record the Build It handoff with its brief.",
            ["day_log.py", "handoff", "add", "--date", WED, "--item", "H1", "--file", CD + "/handoff/build-it-intake-form.md"])
        run("Wednesday's one-card page.", ["day_today.py", "build-day", wday, CD + "/Today-{}.html".format(WED), "--low-energy"])

        # Thursday: "set up my morning plan". The prompt is checked; Rosa creates the scheduled task herself after a second yes.
        write(cd / "handoff" / "routine-morning.md", ROUTINE.format(note=NOTE))
        run("Thursday: the morning routine prompt (reads and drafts only), checked.",
            ["day_check.py", "routine", CD + "/handoff/routine-morning.md"])

        # Friday: the weekly review and the Business File lines.
        run("Friday: the weekly review, three goals for next week in Rosa's words.",
            ["day_log.py", "week", "--week", "2026-W51", "--goals-file", inbox("goals.txt", WEEK_GOALS)])
        run("The Week page.", ["day_today.py", "build-week", CD + "/weeks/2026-W51.json", CD + "/Week-2026-W51.html"])
        run("The Business File lines to paste (the script never edits the file).", ["day_log.py", "file-lines", "--date", FRI])
    finally:
        fake.stop()
    # The rules: the inbox holds words people typed; it is cleared once they are logged.
    for f in sorted((cd / "inbox").glob("*")):
        f.unlink()
    if fake_ghl.TOKEN in "".join(s[2] for s in run.steps) or any(fake_ghl.TOKEN in p.read_text(encoding="utf-8")
                                                                    for p in out.rglob("*") if p.is_file()):
        raise SystemExit("The test key showed up in an output or a file.")

    write(out / "transcript.md", transcript(run.steps))
    write(out / "README.md", readme(run.steps))
    if demo:
        copy_demo(out, demo)
    return run.steps


def evening_md(close):
    body = [l for l in close.splitlines() if not l.startswith("NEXT:")]
    return "\n".join(["# Evening close, Tuesday, Dec 15", "", NOTE, "", "What Rosa saw in the chat:", "", "```"] + body + ["```", ""])


def transcript(steps):
    rows = ["# Transcript (made-up example)", "", NOTE, "",
            "Every command the assistant ran for Rosa Delgado's week, in order, run from the folder that holds the Business "
            "File, with its output. `<skill>` is the skill folder. GoHighLevel is the local fake with its test key.", ""]
    for i, (note, line, out, code) in enumerate(steps, 1):
        rows += ["## {}. {}".format(i, note), "", "```", "$ " + line, out, "```", ""]
    return "\n".join(rows)


def readme(steps):
    rows = ["# Worked example: a made-up coach's week with Command Day", "", NOTE, "",
            "Rosa Delgado and Made-Up Coaching are made up, and so is everyone named here (Jordan, Priya, Sam), every meeting "
            "and every number. Web addresses are on example.com. GoHighLevel is the local fake from the tests (127.0.0.1, test "
            "key); no real account, calendar, key or host was used.", "",
            "Rebuild it:", "",
            "```", "python3 <buildroom>/tests/commandday/make_example.py --out <this folder> --demo <buildroom>/skills/buildroom-command-day/assets/demo",
            "```", "",
            "## What is here", "",
            "- `BUILDROOM_BUSINESS_FILE.md`: from the repo template, with §1, §3, §12, §17 and §26 filled (made up).",
            "- `command-day/CEO-Day-2026-12.html`: Monday's CEO Day, the 30-day priority locked until January 13 and the kill list.",
            "- `command-day/days/2026-12-15.json` and `Today-2026-12-15.html`: Tuesday's plan from a pasted day. The one thing "
            "(call the three people who asked about the group program, $1,500 a seat from §3) starts at 9:00 in peak hours; "
            "two next; four later, out of sight.",
            "- Tuesday's three focus blocks: previewed (\"Nothing was changed\"), then Rosa's yes, then added to her own time "
            "in the fake GoHighLevel, and a second try refused as already done.",
            "- `command-day/evening-2026-12-15.md`: Tuesday's evening close.",
            "- `command-day/days/2026-12-16.json` and `Today-2026-12-16.html`: Wednesday, \"just tell me\", one card.",
            "- `command-day/handoff/`: an Agent Forge brief, a Build It brief and the morning routine prompt, each passing day_check.py.",
            "- `command-day/Week-2026-W51.html`: Friday's weekly review.",
            "- `command-day/log.json`: the log (not in the demo).",
            "- `transcript.md`: every command with its output.", "",
            "## The commands, in order", "",
            "Run from this folder. `<skill>` is `skills/buildroom-command-day`. The GoHighLevel commands ran with GHL_TOKEN, "
            "GHL_LOCATION_ID, GHL_USER_ID and GHL_API_BASE pointing at the fake, with BUILDROOM_TEST_FAKE_GHL=1 (the only way the "
            "script accepts an address other than GoHighLevel's). Words Rosa typed went to files in command-day/inbox/ first.", "", "```"]
    rows += [s[1] for s in steps] + ["```", ""]
    return "\n".join(rows)


# --- the demo copy --------------------------------------------------------------------------------------------------

DEMO = ["CEO-Day-2026-12.html", "days/2026-12-15.json", "Today-2026-12-15.html", "evening-2026-12-15.md", "days/2026-12-16.json",
        "Today-2026-12-16.html", "handoff/agent-forge-enquiry-replies.md", "handoff/build-it-intake-form.md",
        "handoff/routine-morning.md", "Week-2026-W51.html"]
BANNER = '<p class="note" id="made-up"><b>Demo.</b> {}</p>'.format(MADE_UP)

DEMO_README = """# Command Day demo week (made up)

{made_up} This is the week Demo mode shows a member before they start ("Show me how Command Day works"). It was made by
running Command Day's own scripts end to end (tests/commandday/make_example.py); nothing here is a real calendar, client,
meeting or number.

Rosa is a made-up career coach, 58, who uses GoHighLevel. GoHighLevel is optional: most members read their day through
their own calendar connector, or paste it, and add focus blocks there after a yes. A normal morning takes about 10
minutes once the routine is familiar, and the first plan about 15.

Open in this order:
1. `Today-2026-12-15.html`: Tuesday's plan. The one thing with why it pays (from the Business File, §3), its first step
   at 9:00 in peak hours, two next, four later out of sight, and the meetings left as they are.
2. `days/2026-12-15.json`: the same plan as data, with the three focus blocks marked added after Rosa's yes.
3. `transcript.md`, steps 4 to 16: the pasted day, the checker, the numbered preview, the GoHighLevel previews that say
   "Nothing was changed", Rosa's yes in her own words, then the blocks added, and a second try refused as already done.
4. `evening-2026-12-15.md`: Tuesday's evening close. What got done, what rolls forward with a neutral note, tomorrow's one thing.
5. `Today-2026-12-16.html`: Wednesday in low-energy mode ("just tell me what to do today"). One card, a yes or no.
6. `handoff/agent-forge-enquiry-replies.md` and `handoff/build-it-intake-form.md`: two handoff briefs, ready to copy.
7. `handoff/routine-morning.md`: the optional weekday morning run. It reads and drafts only.
8. `Week-2026-W51.html`: Friday's weekly review. Three goals, the wins, real numbers from the log.
9. `CEO-Day-2026-12.html`: the month's CEO Day. The 30-day priority, the boundary, the kill list.

The demo is text only, so it works the same through the Build Room connector. It holds no Business File, no log and
nothing from GoHighLevel.
""".format(made_up=MADE_UP)


def demo_text(name, text):
    """What Demo mode shows: the same file, with the made-up line where a reader sees it first."""
    if name.endswith(".html"):
        if BANNER in text:
            return text
        new = re.sub(r"(<main[^>]*>)", lambda m: m.group(1) + BANNER, text, count=1)
        if new == text:
            new = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + BANNER, text, count=1)
        if new == text:
            raise SystemExit("No place for the demo line in " + name)
        return new
    if name.endswith(".json"):
        data = json.loads(text)
        return json.dumps(dict({"made_up": MADE_UP}, **data), indent=1, ensure_ascii=False) + "\n"
    return text


def copy_demo(out, demo):
    demo = Path(demo)
    shutil.rmtree(str(demo), ignore_errors=True)
    for name in DEMO:
        write(demo / name, demo_text(name, (out / CD / name).read_text(encoding="utf-8")))
    write(demo / "transcript.md", (out / "transcript.md").read_text(encoding="utf-8"))
    write(demo / "README.md", DEMO_README)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--demo")
    a = ap.parse_args(argv)
    steps = make(Path(a.out).resolve(), Path(a.demo).resolve() if a.demo else None)
    print("Made {} steps in {}.".format(len(steps), a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
