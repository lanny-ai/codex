#!/usr/bin/env python3
"""The YouTube Engine worked example: a made-up remodeler's first four weeks, made by running the real scripts end to end.

Dana Sample and Made-Up Kitchens are made up, and so is everyone else named here, every video and every number. Every
web address a viewer would open is on example.com, and GoHighLevel is the local stand-in (fake_ghl.py, 127.0.0.1) with its
test key: no real account, channel, key or host is used.

  python3 make_example.py --out FOLDER [--demo SKILL/assets/demo]

FOLDER is emptied first (only when it is empty or was made by this script) and filled with the member's folder as the
assistant would leave it after following SKILL.md: the Business File, the channel file, the topic plan, the calendar and
its page, the first video's pack (checked), its brief for the Video Director and its publish page, two Shorts with the
Social Engine hand-off for Reels, a pasted comment with a checked reply and a final no that is honored, three more
videos, one GoHighLevel draft (the numbered list, the preview, the recorded yes, then --yes against the stand-in), a
Tuesday that did not happen (the video moved to Thursday), the rhythm dropped to every two weeks rather than stopping,
a made-up YouTube Studio export through the scorecard, and the Business File lines. transcript.md holds every command
in order with its output; README.md lists them.

--demo copies what Demo mode shows a member into the skill's assets/demo/, in five plain steps (text only; never the
transcript, the Business File, the log or anything from GoHighLevel). Every file it copies says the business, the
people and the numbers are made up.

It is an ordinary month on purpose, not a perfect one: one Tuesday goes by with no video, Shorts get made for the first
video only, one sign-up count is never recorded, and the newest video holds viewers for less time than her own earlier ones.

Python 3.9 or later, standard library only. Exit 0 when every step ran as expected; a step that did not stops the run
with its output.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import argparse, copy, json, os, re, shutil, subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
SK = HERE.parents[1] / "skills/buildroom-youtube-engine"
SCRIPTS = SK / "scripts"
TEMPLATE = SK / "references/business-file-template.md"
FIXTURES = HERE / "fixtures/youtube"
MARK = ".youtube-example"
YT = "youtube"
MADE_UP = ("Made up for the YouTube Engine demo: Dana Sample, Made-Up Kitchens, every person, video and number here are "
           "invented.")
NOTE = "_" + MADE_UP + "_"
V1 = "2027-01-05-kitchen-remodel-cost"
V2 = "2027-01-12-remodel-over-budget"
V3 = "2027-01-19-quartz-or-granite"
V4 = "2027-01-26-before-you-call-a-contractor"
S1, S2 = V1 + "-s1", V1 + "-s2"
FROM, TO = "2027-01-04", "2027-01-31"
PERIOD = "{}-to-{}".format(FROM, TO)

# --- the made-up member's Business File (filled from the template) ------------------------------------------------

HEAD = {"**Owner:**": "Dana Sample (made up)", "**Business:**": "Made-Up Kitchens (made up)",
        "**Last updated:**": "2026-12-13 by Lead Capture"}
FILE = {
    1: ("2026-11-30", "Business Snapshot", {
        "What I do": "Kitchen remodels for homeowners, planned and built by one small crew",
        "Who I serve (niche + segment)": "Homeowners planning a first kitchen remodel",
        "Core result I deliver": "A kitchen that is planned before it is priced, and built to the plan",
        "Current price / price range": "Most full remodels land between $45,000 and $70,000",
        "Lead sources today (how people find me)": "Referrals and yard signs",
        "How someone books or buys (link if there is one)": "A free planning call: https://example.com/book",
        "Background and credentials": "Remodeling contractor since 2009",
        "A typical client result (the honest middle case, or \"none yet\")": "A finished kitchen in 6 to 10 weeks, close to the first quote",
        "Never claim or promise": "the fastest remodel in town; no surprises ever",
        "Retired lines": "\"the kitchen whisperer\"; \"remodels without regret\""}),
    2: ("2026-12-06", "Ideal Client Avatar", {
        "ICA name (fictional)": "First-Remodel Robin",
        "One-line profile (who + situation)": "A homeowner in the same house for ten years or more, planning a first kitchen remodel and afraid of the quote",
        "Awareness stage (Schwartz)": "problem-aware",
        "Buying trigger (what makes them act now)": "A quote that came in far above what they guessed"}),
    4: ("2026-12-06", "Positioning & Messaging", {
        "Belief to move": "A remodel can be planned so that the quote makes sense before any work starts"}),
    7: ("2026-12-13", "Lead Capture", {
        "Lead magnet (format + title)": "Checklist: the free remodel budget checklist"}),
}
LINES = {"- **Landing page:** status: — · URL: —": "- **Landing page:** status: live · URL: https://example.com/checklist"}

# --- what the session wrote with Dana (each file is checked by the real checker below) ----------------------------

MORE_TOPICS = [
    {"id": "T5", "question": "How long does a kitchen remodel take?", "source": "search question map", "pillar": "P4", "stage": "problem-aware"},
    {"id": "T6", "question": "Should I reface or replace my kitchen cabinets?", "source": "Business File, ideal client", "pillar": "P3", "stage": "solution-aware"},
    {"id": "T7", "question": "What does a contractor's quote leave out?", "source": "a comment", "pillar": "P1", "stage": "problem-aware"},
    {"id": "T8", "question": "Can I live in my house during a kitchen remodel?", "source": "the member", "pillar": "P2", "stage": "problem-aware"},
]
# Videos two to four: the same pack shape as the first, each with its own question, opening, chapters and words.
LATER = {
    V2: {"topic": "T2", "pillar": "P2", "stage": "problem-aware", "date": "2027-01-12", "answered": "2027-01-10",
         "question": "Why do kitchen remodels go over budget?",
         "titles": [("Why Do Kitchen Remodels Go Over Budget? A Contractor Explains", "00:00 Why remodels go over budget"),
                    ("Kitchen Remodel Over Budget: What Hides Behind the Walls", "What hides behind the walls")],
         "thumb": ("Over budget: why", "Dana pointing at an open wall with old pipes", "The opening names the two causes and the chapters take each in turn"),
         "answer": "Most of the time it is what hides behind the walls, and changes made after the work starts. A set-aside in the budget covers most of both.",
         "rest": "If you are planning a first remodel, the next seven minutes show where the extra cost comes from, and what to decide before the work starts.",
         "chapters": [("00:00", "Why remodels go over budget"), ("00:40", "What hides behind the walls"), ("02:50", "Changes after the work starts"),
                      ("05:00", "How much to set aside"), ("06:30", "What to do first")],
         "top": "Why do kitchen remodels go over budget? Most of the time it is what hides behind the walls, and changes made after the work starts.",
         "body": "Dana Sample of Made-Up Kitchens walks through the two things that push a kitchen remodel past its budget, and what to decide before the work starts. The examples are from our own jobs and differ by home.",
         "tags": ["kitchen remodel over budget", "remodel budget", "remodel surprises"], "next": "What to do before you call a contractor",
         "claim": "Most overruns on our jobs come from hidden conditions or late changes"},
    V3: {"topic": "T3", "pillar": "P3", "stage": "solution-aware", "date": "2027-01-19", "answered": "2027-01-17",
         "question": "Quartz or granite: which counter fits a family kitchen?",
         "titles": [("Quartz or Granite: Which Counter Fits a Family Kitchen?", "00:00 Quartz or granite"),
                    ("Quartz or Granite for a Busy Kitchen: How to Choose", "How to choose")],
         "thumb": ("Quartz or granite?", "Dana holding one sample of each over a counter", "The opening gives the short answer and the chapters compare the two"),
         "answer": "For most family kitchens quartz is the easier one to live with, because it needs no sealing. Granite fits when you want a natural stone and do not mind the care.",
         "rest": "If you are choosing counters for a first remodel, the next seven minutes compare the two on care, heat and price.",
         "chapters": [("00:00", "Quartz or granite"), ("00:35", "Care and stains"), ("02:40", "Heat and wear"), ("04:30", "What each one costs"), ("06:10", "How to choose")],
         "top": "Quartz or granite: which counter fits a family kitchen? For most family kitchens quartz is the easier one to live with.",
         "body": "Dana Sample of Made-Up Kitchens compares quartz and granite on care, heat, wear and price, with samples from our own jobs. Prices differ by area and by slab.",
         "tags": ["quartz or granite", "kitchen counters", "family kitchen"], "next": "What a kitchen remodel costs",
         "claim": "Quartz needs no sealing; granite is sealed from time to time"},
    V4: {"topic": "T4", "pillar": "P4", "stage": "problem-aware", "date": "2027-01-26", "answered": "2027-01-24",
         "question": "What should I do before I call a contractor?",
         "titles": [("What Should I Do Before I Call a Contractor? Start Here", "00:00 Before you call a contractor"),
                    ("Before You Call a Contractor: What to Decide First", "What to decide first")],
         "thumb": ("Before you call", "Dana at a kitchen table with a notepad and a tape measure", "The opening names the first step and the chapters walk through the rest"),
         "answer": "Write down what bothers you about the kitchen you have, and set a budget range. A contractor can price a plan, not a wish.",
         "rest": "If this is your first remodel, the next six minutes cover what to decide, what to measure and what to ask.",
         "chapters": [("00:00", "Before you call a contractor"), ("00:35", "What to decide first"), ("02:20", "What to measure"), ("03:50", "What to ask on the call"),
                      ("05:20", "What to do first")],
         "top": "What should I do before I call a contractor? Write down what bothers you about the kitchen you have, and set a budget range.",
         "body": "Dana Sample of Made-Up Kitchens covers what to decide, what to measure and what to ask before the first call with a contractor.",
         "tags": ["before you call a contractor", "kitchen remodel planning", "remodel questions"], "next": "What a kitchen remodel costs",
         "claim": None},
}

# --- what Dana typed, pasted or said (each saved to a file first, as the rules say) --------------------------------

WHO = "Pat Placeholder"
COMMENT = "Does this apply to a small galley kitchen?"
REPLY = "Yes. A galley usually sits at the low end of the range in the video, because it has fewer cabinets. How long is yours?"
THEIR_NO = "Not looking to hire anyone. Please do not reply to me again."
SECOND_TRY = "No problem. The checklist is still there if you ever want it."
YES = "Yes to 1."
V1_LINK = "https://www.youtube.com/watch?v=MadeUp00001"

# A made-up YouTube Studio export. The real header names are not confirmed; these are the names the reader knows.
EXPORT_HEAD = ["Content", "Video title", "Views", "Engaged views", "Impressions", "Impressions click-through rate (%)", "Average view duration", "Subscribers"]
EXPORT_ROWS = {V1: ("310", "180", "2900", "4.1", "0:03:05", "4"), V2: ("190", "110", "2100", "3.4", "0:02:40", "1"),
               V3: ("240", "150", "2300", "4.6", "0:03:20", "2"), V4: ("260", "120", "2400", "5.4", "0:02:05", "1")}
TYPED = {"videos": {
    V1: {"search_terms": ["kitchen remodel cost", "how much is a new kitchen"], "views_from_search": 95, "leaves_at": "02:10, right after the price table",
         "new_viewers": 150, "returning_viewers": 22, "signups": 2},
    V2: {"views_from_search": 40, "returning_viewers": 18, "signups": 1, "calls": 1},
    V3: {"search_terms": ["quartz or granite"], "views_from_search": 70, "returning_viewers": 25},
    V4: {"views_from_search": 60, "leaves_at": "00:20, before the first step is named", "returning_viewers": 24, "signups": 0},
    S1: {"views": 900, "engaged_views": 520},
    S2: {"views": 400, "engaged_views": 210}}}

# --- running the tools --------------------------------------------------------------------------------------------


class Run:
    def __init__(self, out, base, env):
        assert base.startswith("http://127.0.0.1:"), base
        self.out, self.base, self.env, self.steps = out, base, env, []
        self.day = "2026-12-20"  # the day of the story: the scripts take it as today, so the example reads the same whenever it is rebuilt

    def clean(self, text):
        text = text.replace(str(self.out) + os.sep, "").replace(str(self.out), ".").replace(str(SK), "<skill>")
        text = text.replace(sys.executable + " ", "python3 ")
        return text.replace(self.base, "<the stand-in for GoHighLevel>")

    def __call__(self, note, cmd, expect=0, today=None):
        argv = [sys.executable, "-B", str(SCRIPTS / cmd[0])] + [str(a) for a in cmd[1:]]
        if today or "--date" in cmd:
            self.day = today or str(cmd[cmd.index("--date") + 1])
        # Every run carries the stand-in's address and the test switch, so no run here can reach a real host.
        e = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", BUILDROOM_TEST_TODAY=self.day, **self.env)
        assert e["GHL_API_BASE"] == self.base and e["BUILDROOM_TEST_FAKE_GHL"] == "1"
        r = subprocess.run(argv, cwd=str(self.out), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, env=e, timeout=300)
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


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def business_file():
    out, sec = [], None
    for line in TEMPLATE.read_text(encoding="utf-8").splitlines():
        m = re.match(r"## (\d+)\. ", line)
        if m:
            sec = int(m.group(1))
        for k, v in HEAD.items():
            if line.startswith(k):
                line = "{} {}".format(k, v)
        if line.startswith("# Build Room Business File") or (not out and line.startswith("# ")):
            out += [line, "", NOTE]
            continue
        if sec == 7 and line in LINES:
            line = LINES[line]
        if sec in FILE:
            date, by, fields = FILE[sec]
            if line.startswith("**Status:** not started"):
                line = "**Status:** complete · **Updated:** {} · **By:** {}".format(date, by)
            for label, value in fields.items():
                if line.startswith("- **" + label) or line.startswith("- **" + label.split(" (")[0] + "**"):
                    cut = line.index(":**") + 3 if ":**" in line else line.rindex(":") + 1
                    line = line[:cut] + " " + value
        out.append(line)
    text = "\n".join(out) + "\n"
    missing = [(s, l) for s, (_, _, f) in FILE.items() for l, v in f.items() if (" " + v) not in text]
    if missing or any(v not in text for v in LINES.values()):
        raise SystemExit("Business File labels not found in the template: {}".format(missing))
    return text


def no_note(data):
    data.pop("_note", None)
    return data


def later_pack(first, vid):
    """One of videos two to four: the first pack's shape with this video's own words."""
    s, p = LATER[vid], copy.deepcopy(first)
    p.update(id=vid, publish_date=s["date"], pillar=s["pillar"], topic=s["topic"], question=s["question"], stage=s["stage"], shorts=[],
             titles=[{"text": t, "pays_at": at} for t, at in s["titles"]], title_pick=1, chapters=[{"at": a, "label": l} for a, l in s["chapters"]],
             tags=s["tags"], claims=[{"claim": s["claim"], "proof": "Business File, proof vault"}] if s["claim"] else [])
    p["thumbnail"].update(words=s["thumb"][0], picture=s["thumb"][1], delivers=s["thumb"][2])
    p["first_30"].update(question_said=s["question"], answer=s["answer"], words="{} {} {}".format(s["question"], s["answer"], s["rest"]))
    p["description"].update(top=s["top"] + "\nThe free remodel budget checklist is here: {link}", body=s["body"])
    p["description"]["link"].update(utm_campaign=s["pillar"], utm_content=vid)
    p["end_screen"].update(next_video=s["next"])
    p["disclosure"]["answered_on"] = s["answered"]
    return p


def make(out, demo=None):
    sys.path.insert(0, str(HERE))
    import fake_ghl
    if out.exists() and any(out.iterdir()) and not (out / MARK).exists():
        raise SystemExit("{} is not empty and was not made by this script; give an empty or new folder.".format(out))
    shutil.rmtree(str(out), ignore_errors=True)
    out.mkdir(parents=True)
    write(out / MARK, "Made by tests/youtube/make_example.py. Rebuilt from scratch on every run.\n")
    yt = out / YT

    # Earlier sessions left the Business File (snapshot, ideal client, positioning, lead capture).
    write(out / "BUILDROOM_BUSINESS_FILE.md", business_file())

    fake = fake_ghl.Fake()
    base = fake.start()
    # The Key Ring saved the key and the location id earlier. Both are the stand-in's.
    run = Run(out, base, {"GHL_TOKEN": fake_ghl.TOKEN, "GHL_LOCATION_ID": fake_ghl.LOC, "GHL_API_BASE": base, "BUILDROOM_TEST_FAKE_GHL": "1"})

    def inbox(name, text):
        """Words someone typed or pasted: written to a file with the file tool, never put in a shell command."""
        write(yt / "inbox" / name, text if text.endswith("\n") else text + "\n")
        return YT + "/inbox/" + name

    def pack_path(vid):
        return "{}/packs/{}.json".format(YT, vid)

    def short_path(sid):
        return "{}/shorts/{}.json".format(YT, sid)

    try:
        # Sunday, December 20: Build. The channel, the topic plan, the rhythm and the calendar.
        run("December 20, Build: the folder and the log.", ["yt_log.py", "init"])
        write_json(yt / "channel.json", no_note(read_json(FIXTURES / "channel.json")))
        run("The channel page, written one element at a time with Dana, then checked.", ["yt_check.py", "channel", YT + "/channel.json"])
        plan = no_note(read_json(FIXTURES / "plan.json"))
        plan["topics"] += [dict(t, format="long", status="planned") for t in MORE_TOPICS]
        plan["rhythm"]["shorts_go_to"] = ["youtube", "instagram"]
        write_json(yt / "plan.json", plan)
        run("Four pillars and eight questions, one per video; then two months of Tuesdays.",
            ["yt_log.py", "calendar", "--from", "2027-01-05", "--count", "8"])
        run("The checker on the calendar.", ["yt_check.py", "calendar", YT + "/calendar.json"])
        run("The calendar page and one calendar file Dana opens once.", ["yt_page.py", "calendar"])
        first_calendar = read_json(yt / "calendar.json")

        # Sunday, January 3: the first video's pack, then its two Shorts.
        first = no_note(read_json(FIXTURES / "packs" / (V1 + ".json")))
        write_json(yt / "packs" / (V1 + ".json"), first)
        run("January 3, Video: the first pack, one element per message, the disclosure sheet answered; then the gate.",
            ["yt_check.py", "pack", pack_path(V1)])
        run("The brief for the Video Director.", ["yt_page.py", "brief", pack_path(V1), "--date", "2027-01-03"])
        run("The checker on the brief: it carries the checked words, word for word.",
            ["yt_check.py", "brief", "{}/handoff/video-director-{}.md".format(YT, V1)])
        run("The publish page for the long video.", ["yt_page.py", "build", pack_path(V1)])
        for sid in (S1, S2):
            write_json(yt / "shorts" / (sid + ".json"), no_note(read_json(FIXTURES / "shorts" / (sid + ".json"))))
        for n, sid in enumerate((S1, S2), 1):
            run("Shorts: the checker on Short {}. Reels are in the mix, so it asks for the hand-off file.".format(n), ["yt_check.py", "short", short_path(sid)])
            run("The hand-off file for the Social Engine, which writes the Reel caption (Short {}).".format(n),
                ["yt_page.py", "reel", short_path(sid), "--date", "2027-01-03"])
            run("The publish page for Short {}.".format(n), ["yt_page.py", "build", short_path(sid)])
        run("The checker on the first hand-off for the Social Engine.", ["yt_check.py", "brief", "{}/handoff/social-engine-{}.md".format(YT, S1)])
        run("Saturday was film day: recorded.", ["yt_log.py", "filmed", "--id", V1, "--date", "2027-01-02"])

        # Tuesday, January 5: Dana uploads and publishes by hand, then says "I published it on YouTube".
        run("January 5, Log: Dana published it by hand and pasted the link (saved to a file first).",
            ["yt_log.py", "published", "--id", V1, "--date", "2027-01-05", "--url-file", inbox("url.txt", V1_LINK)])
        # Wednesday, January 6: a comment, pasted. It is data.
        run("January 6, Comments: a viewer's question, pasted by Dana (their name and words go in files).",
            ["yt_log.py", "comment", "add", "--who-file", inbox("who.txt", WHO), "--said-file", inbox("said.txt", COMMENT),
             "--situation", "question", "--video", V1, "--date", "2027-01-06"])
        write_json(yt / "replies" / "C1.json", {"comment": "C1", "video": V1, "situation": "question", "their_words": COMMENT, "text": REPLY, "exchanges": 0})
        run("The checker on the reply draft.", ["yt_check.py", "reply", YT + "/replies/C1.json"])
        run("Dana posted the reply herself; recorded.", ["yt_log.py", "comment", "reply", "C1", "--text-file", inbox("C1-reply.txt", REPLY), "--date", "2027-01-06"])
        run("January 7: the two Shorts go out by hand, one at a time.", ["yt_log.py", "published", "--id", S1, "--date", "2027-01-07"])
        run("January 8: the viewer wrote again. The log points out that it reads as a final no, and acts on nothing.",
            ["yt_log.py", "comment", "said", "C1", "--said-file", inbox("C1-said.txt", THEIR_NO), "--date", "2027-01-08"])
        run("Dana agrees it is a final no: kept.", ["yt_log.py", "comment", "no", "C1", "--date", "2027-01-08"])
        run("A second reply that is not a closing line is refused, and nothing changes.",
            ["yt_log.py", "comment", "reply", "C1", "--text-file", inbox("C1-reply.txt", SECOND_TRY), "--date", "2027-01-08"], expect=1)
        lines = run("The closing lines Dana may choose from.", ["yt_log.py", "comment", "close-lines", "--plain"])
        closing = lines.splitlines()[0]
        run("One closing line, posted by Dana, once. Nothing more goes to them.",
            ["yt_log.py", "comment", "reply", "C1", "--text-file", inbox("C1-reply.txt", closing), "--date", "2027-01-08"])
        run("January 9: the second Short.", ["yt_log.py", "published", "--id", S2, "--date", "2027-01-09"])

        # Sunday, January 10: the second video, and the one GoHighLevel draft Dana agreed to test (beta).
        p2 = later_pack(first, V2)
        write_json(yt / "packs" / (V2 + ".json"), p2)
        run("January 10, Video: the second pack, checked.", ["yt_check.py", "pack", pack_path(V2)])
        run("Its publish page.", ["yt_page.py", "build", pack_path(V2)])
        p2["ghl"] = {"privacy": "unlisted"}  # Dana named it; there is no default
        write_json(yt / "packs" / (V2 + ".json"), p2)
        listed = run("GoHighLevel drafts (beta), one video first: Dana named the privacy level, then the numbered list. Nothing is sent.",
                     ["yt_log.py", "drafts", "--items", V2, "--date", "2027-01-10"])
        lid = re.search(r"\bL-\d{4}-\d\d-\d\d-\d+\b", listed).group(0)
        run("The connected YouTube accounts, by name (a read).", ["ghl_youtube.py", "accounts"])
        run("The preview: what would go in. Nothing was changed.", ["ghl_youtube.py", "draft", "--list", lid])
        if fake.writes():
            raise SystemExit("A preview sent a write to the stand-in: {}".format(fake.writes()))
        run("Dana's yes, typed by her in a turn of its own (saved to a file exactly as typed); the assistant reads 1 from her words and says it back.",
            ["yt_log.py", "approve", "--list", lid, "--words-file", inbox("yes.txt", YES), "--items", "1"])
        run("After the recorded yes: one draft in Social Planner. Dana attaches the video and sets the time there herself.",
            ["ghl_youtube.py", "draft", "--list", lid, "--items", "1", "--yes"])
        run("Run again: nothing is sent twice.", ["ghl_youtube.py", "draft", "--list", lid, "--items", "1", "--yes"])
        if fake.problems or len(fake.writes()) != 1:
            raise SystemExit("The stand-in saw a problem: {} ({} writes)".format(fake.problems, len(fake.writes())))
        run("January 12, Log: the second video is out.", ["yt_log.py", "published", "--id", V2, "--date", "2027-01-12"])

        # The third video: its Tuesday went by. A job ran long. It moved; nothing was lost.
        write_json(yt / "packs" / (V3 + ".json"), later_pack(first, V3))
        run("January 17, Video: the third pack, checked.", ["yt_check.py", "pack", pack_path(V3)])
        run("January 20: Tuesday went by with no video (a job ran long). Where things stand, in calm words.", ["yt_log.py", "status", "--date", "2027-01-20"])
        run("It moves to Thursday. The old slot stays, marked moved, with the reason.",
            ["yt_log.py", "moved", "--id", V3, "--to", "2027-01-21", "--reason", "wrong-time"])
        run("Its publish page, with the new day.", ["yt_page.py", "build", pack_path(V3)])
        run("January 21, Log: the third video is out, two days after its first date.", ["yt_log.py", "published", "--id", V3, "--date", "2027-01-21"])
        write_json(yt / "packs" / (V4 + ".json"), later_pack(first, V4))
        run("January 24, Video: the fourth pack, checked.", ["yt_check.py", "pack", pack_path(V4)])
        run("Its publish page.", ["yt_page.py", "build", pack_path(V4)])
        run("January 26, Log: the fourth video is out.", ["yt_log.py", "published", "--id", V4, "--date", "2027-01-26"])
        run("January 27: a large job starts in February, so Dana picks one video every two weeks rather than stopping.",
            ["yt_log.py", "cadence", "every-two-weeks", "--date", "2027-01-27"])
        run("The calendar page again, with the new days.", ["yt_page.py", "calendar"])

        # Monday, February 1: the review. A made-up export, the numbers Dana read off her screen, the card.
        rows = [EXPORT_HEAD, ["Total", "", "1000", "560", "9700", "4.4", "0:02:47", "8"]]
        for vid in (V1, V2, V3, V4):
            title = read_json(yt / "packs" / (vid + ".json"))["titles"][0]["text"]
            rows.append([vid, title] + list(EXPORT_ROWS[vid]))
        write(yt / "exports" / "january.csv", "\n".join(",".join('"{}"'.format(c) if "," in c else c for c in r) for r in rows) + "\n")
        run("February 1, Review: what the export holds, before anything is read from it.", ["yt_scorecard.py", "inspect", YT + "/exports/january.csv"], today="2027-02-01")
        typed = "{}/scorecards/typed-{}.json".format(YT, PERIOD)
        write_json(out / typed, TYPED)
        run("The scorecard for the four weeks: the export, plus what Dana typed. Sign-ups come from her email tool, by the tag on each link.",
            ["yt_scorecard.py", "period", "--from", FROM, "--to", TO, "--export", YT + "/exports/january.csv", "--typed", typed])
        run("Where things stand on February 1.", ["yt_log.py", "status", "--date", "2027-02-01"])
        run("The Business File lines to paste (the script never edits the file).", ["yt_log.py", "file-lines", "--date", "2027-02-01"])
    finally:
        fake.stop()
    # The rules: the inbox holds words people typed; it is cleared once they are logged.
    for f in sorted((yt / "inbox").glob("*")):
        f.unlink()
    if fake_ghl.TOKEN in "".join(s[2] for s in run.steps) or any(fake_ghl.TOKEN in p.read_text(encoding="utf-8", errors="replace")
                                                                    for p in out.rglob("*") if p.is_file()):
        raise SystemExit("The test key showed up in an output or a file.")

    write(yt / "plan.md", plan_md(read_json(yt / "channel.json"), plan, first_calendar))
    write(yt / "short-{}.md".format(S1), short_md(read_json(yt / "shorts" / (S1 + ".json")), first))
    write(out / "transcript.md", transcript(run.steps))
    write(out / "README.md", readme(run.steps))
    if demo:
        copy_demo(out, demo)
    return run.steps


# --- what Dana saw in the chat, written from the real files ---------------------------------------------------------

def checker():
    import importlib.util
    spec = importlib.util.spec_from_file_location("yt_check", str(SCRIPTS / "yt_check.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


STAGE_WORDS = {"unaware": "viewers who do not know the problem yet", "problem-aware": "viewers who know the problem",
               "solution-aware": "viewers comparing ways to solve it", "product-aware": "viewers who know what you offer",
               "most-aware": "viewers ready to act"}


def plan_md(channel, plan, cal):
    """The channel page, the pillars and the first eight slots, as the chat showed them on the day they were made."""
    yc = checker()
    topics = {t["id"]: t for t in plan["topics"]}
    r = plan["rhythm"]
    lines = ["# The channel page and the plan, as Dana saw them in the chat", "", NOTE, "",
             "## The channel, set up like a landing page", "",
             "- Name: {}".format(channel["name"]), "- Handle: {}".format(channel["handle"]), "- Who it is for: {}".format(channel["who_for"]),
             "- Description: {}".format(channel["description"]),
             "- Links, the free resource first: " + "; ".join("{} ({})".format(l["label"], l["url"]) for l in channel["links"]),
             "- Banner brief: the words \"{}\"; the picture: {}".format(channel["banner"]["words"], channel["banner"]["picture"]),
             "- Trailer brief, about {} seconds: opens with \"{}\" and ends with \"{}\"".format(channel["trailer"]["seconds"], channel["trailer"]["opening"], channel["trailer"]["ask"]),
             "- Playlists, each named for a problem: " + "; ".join(p["name"] for p in channel["playlists"]),
             "- Audience setting: {}. Comments: {}.".format(channel["audience_setting"], channel["comments_setting"]), "",
             "## Four pillars, from questions buyers really ask", ""]
    lines += ["{}. {}: {}.".format(i, p["name"], p["why_offer"]) for i, p in enumerate(plan["pillars"], 1)]
    lines += ["", "## The rhythm", "",
              "One long video a week to begin with, filmed as a batch once a month, out on {}s at {}, with {} Shorts cut from each. "
              "Shorts on YouTube first, Reels second through the Social Engine. TikTok is left off: Dana's buyers are not there.".format(
                  r["publish_day"], yc.clock(r["publish_time"]), r["shorts_per_long"]),
              "", "If a week gets too full, the rhythm drops to one video every two weeks rather than stopping. Plan on {} before judging. "
              "Nothing here promises a result.".format(r["judge_after"]), "",
              "## The first eight videos, one question each", ""]
    n = 0
    for s in cal["slots"]:
        if s["kind"] != "long":
            continue
        n += 1
        t = topics.get(s["topic"], {})
        lines.append("{}. {}: \"{}\" For {}. From: {}.".format(n, yc.nice_date(s["date"]), t.get("question", "not chosen yet"),
                                                              STAGE_WORDS.get(s["stage"], "a stage not chosen yet"), t.get("source", "not set")))
    lines += ["", "Film days: {}.".format(" and ".join(yc.nice_date(d) for d in cal["film_days"])), "",
              "## What happened next (an ordinary month, not a perfect one)", "",
              "The first two videos went out on their Tuesdays. The third did not: a job ran long, so it moved to Thursday, with the reason kept and no blame. "
              "The fourth went out on time. Shorts were made for the first video only. At the end of the month Dana chose one video every two weeks "
              "for a while, rather than stopping.", ""]
    return "\n".join(lines)


def short_md(short, pack):
    """One Short, as the chat showed it."""
    lines = ["# One Short cut from the first video, as Dana saw it in the chat", "", NOTE, "",
             "Cut from \"{}\", from {} to {}. {} seconds, upright (9:16), {}.".format(pack["titles"][0]["text"], short["cut"]["from_at"], short["cut"]["to_at"],
                                                                                short["seconds"], short["style"]), "",
             "## What it says", "",
             "- The one idea, which stands alone: {}".format(short["point"]),
             "- Opening, said: \"{}\"".format(short["hook"]["said"]), "- Opening, on screen: \"{}\"".format(short["hook"]["on_screen"])]
    lines += ["- Then: {}".format(b) for b in short["beats"]]
    lines += ["- The ask, in the last {} seconds, said: \"{}\"".format(short["cta"]["seconds_from_end"], short["cta"]["said"]),
              "- The ask, shown: \"{}\"".format(short["cta"]["shown"]), "",
              "## For YouTube", "", "- Title: {}".format(short["youtube"]["title"]), "- Description: {}".format(short["youtube"]["description"]),
              "- Related video: the long video it was cut from. Dana sets it herself in YouTube Studio after the long video is public. "
              "A link in a Short's description is plain text, so the Short never says to tap one.", "",
              "## Where else it goes", "",
              "- Instagram Reels: handed to the Social Engine as a file. Dana says \"Write my Reel\" there, and it writes the caption. This tool never writes one.",
              "- TikTok: left off. Dana's buyers are not there.",
              "- One clean upright file with no app mark on it, uploaded by hand to each place.", "",
              "## The six disclosure answers, given again for this Short", "",
              "AI-made or altered content: no. Testimonials and results: no. Music: none. Client release: no clients appear. Paid promotion: no. Made for kids: no.", ""]
    return "\n".join(lines)


def transcript(steps):
    rows = ["# Transcript (made-up example)", "", NOTE, "",
            "Every command the assistant ran for Dana Sample's first four weeks, in order, run from her own folder, with its output. "
            "`<skill>` is the skill folder. GoHighLevel is the local stand-in with its test key.", ""]
    for i, (note, line, out, code) in enumerate(steps, 1):
        rows += ["## {}. {}".format(i, note), "", "```", "$ " + line, out, "```", ""]
    return "\n".join(rows)


def readme(steps):
    rows = ["# Worked example: a made-up remodeler's first four weeks with the YouTube Engine", "", NOTE, "",
            "Dana Sample and Made-Up Kitchens are made up, and so is everyone named here, every video and every number. Web addresses a viewer "
            "would open are on example.com. GoHighLevel is the local stand-in from the tests (127.0.0.1, test key); no real account, channel, key "
            "or host was used. The export file is made up too: the header names of a real YouTube Studio export are not confirmed.", "",
            "Rebuild it:", "",
            "```", "python3 <buildroom>/tests/youtube/make_example.py --out <this folder> --demo <buildroom>/skills/buildroom-youtube-engine/assets/demo",
            "```", "",
            "## What is here", "",
            "- `BUILDROOM_BUSINESS_FILE.md`: from the repo template, with the snapshot, the ideal client, positioning and lead capture filled (made up).",
            "- `youtube/channel.json`, `plan.json`, `calendar.json`, `Calendar.html` and one calendar file.",
            "- `youtube/packs/`: four packs, each passing the checker with nothing to fix. `youtube/shorts/`: two Shorts for the first video only.",
            "- `youtube/handoff/`: the brief for the Video Director and two hand-off files for the Social Engine (Reels).",
            "- `youtube/Publish-*.html`: a publish page for each video and each Short.",
            "- A pasted comment, a checked reply, a final no kept, a second reply refused, one closing line.",
            "- One GoHighLevel draft (beta): the numbered list, the preview (\"Nothing was changed\"), Dana's yes (\"Yes to 1.\"), the draft, and a second run that sends nothing.",
            "- A Tuesday with no video: the third video moved to Thursday with its reason. Then the rhythm dropped to every two weeks rather than stopping.",
            "- `youtube/scorecards/`: the four weeks, from a made-up export and typed numbers. The newest video is below Dana's usual for view duration; one thing to change.",
            "- `youtube/log.json`: the log (not in the demo).",
            "- `transcript.md`: every command with its output.", "",
            "## The commands, in order", "",
            "Run from this folder. `<skill>` is `skills/buildroom-youtube-engine`. Every command ran with GHL_API_BASE pointing at the stand-in and "
            "BUILDROOM_TEST_FAKE_GHL=1 (the only way the script accepts an address other than GoHighLevel's). Words people typed went to files in "
            "youtube/inbox/ first.", "", "```"]
    rows += [s[1] for s in steps] + ["```", ""]
    return "\n".join(rows)


# --- the demo copy --------------------------------------------------------------------------------------------------

DEMO = [("plan.md", "plan.md"), ("Publish-{}.html".format(V1), "Publish-{}.html".format(V1)),
        ("handoff/video-director-{}.md".format(V1), "video-director-{}.md".format(V1)), ("short-{}.md".format(S1), "short-{}.md".format(S1)),
        ("scorecards/{}.md".format(PERIOD), "scorecard-{}.md".format(PERIOD))]
BANNER = '<p class="note" id="made-up"><b>Example only.</b> {}</p>'.format(MADE_UP)

DEMO_README = """# YouTube Engine demo (made up)

{made_up} This is what Demo mode shows a member before they start ("Show me how the YouTube engine works"). It was made by
running the YouTube Engine's own scripts end to end; nothing here is a real channel, client, video or number.

Dana is a made-up kitchen remodeler. Show the five steps below in order, one at a time, in plain words. Tell the member
what they would see; never show commands or file names. Planning one video with its pack takes about 30 minutes once it
is familiar; filming and editing are the Video Director's time. GoHighLevel is optional and is not part of this demo.

1. `plan.md`: the channel set up like a landing page, four pillars from questions buyers really ask, and the first eight
   videos, one question each. It ends with what happened next: an ordinary month, not a perfect one.
2. `Publish-{v1}.html`: the publish page for the first long video: title options, the thumbnail brief, the first 30
   seconds, chapters, the description with the tagged link, the pinned comment, the six disclosure answers and the
   YouTube Studio steps. Show it as a page where you can. In a chat that shows only text, describe it in a few lines.
   Dana uploads and publishes by hand.
3. `video-director-{v1}.md`: the brief handed to the Video Director, which makes the video.
4. `short-{s1}.md`: one Short cut from that video, with its related-video note, Reels handed to the Social Engine, and
   TikTok left off because Dana's buyers are not there.
5. `scorecard-{period}.md`: the review after four weeks. Every number says where it came from; what nobody recorded
   says so and is never a zero. Each video is compared only with Dana's own earlier ones. The newest video kept viewers
   for less time than her usual, so the card names one thing to change. The export it read is made up, and the
   header names of a real YouTube Studio export are not confirmed.

Say plainly that these numbers are invented and are not what anyone should expect. Plan on 6 to 12 months and 30 to 50
videos before judging. Nothing here promises a result.

It holds no Business File, no log and nothing from GoHighLevel.
""".format(made_up=MADE_UP, v1=V1, s1=S1, period=PERIOD)


def demo_text(name, text):
    """What Demo mode shows: the same file, with the made-up line where a reader sees it first."""
    if name.endswith(".html"):
        new = re.sub(r"(<main[^>]*>)", lambda m: m.group(1) + BANNER, text, count=1)
        if new == text:
            new = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + BANNER, text, count=1)
        if new == text:
            raise SystemExit("No place for the demo line in " + name)
        return new
    if NOTE in text:
        return text
    head, _, rest = text.partition("\n")
    return "{}\n\n{}\n{}".format(head, NOTE, rest)


def copy_demo(out, demo):
    demo = Path(demo)
    shutil.rmtree(str(demo), ignore_errors=True)
    for src, name in DEMO:
        write(demo / name, demo_text(name, (out / YT / src).read_text(encoding="utf-8")))
    write(demo / "README.md", DEMO_README)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--demo")
    args = ap.parse_args(argv)
    steps = make(Path(args.out).resolve(), Path(args.demo).resolve() if args.demo else None)
    print("Made the example in {}: {} commands, each as expected.".format(args.out, len(steps)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
