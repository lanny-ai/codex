#!/usr/bin/env python3
"""Checks for the second test pass (builds/mentor-sessions/reports/qa-m2.md): what the pattern screens catch, held as floors,
then the card checker and the check-in log. Called by run_tests.py, which passes its own helpers."""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import json, os, re, subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
KIT = HERE.parent.parent / "shared" / "mentors"
SEEDS = HERE / "seeds"
sys.path.insert(0, str(KIT))
import mentor_text  # noqa: E402


def checks(check, run, labels, write, tmp, rules_text, good_page, good_card, page_case, quiet):
    text, cards, log = KIT / "mentor_text.py", KIT / "mentor_cards.py", KIT / "mentor_log.py"
    # The screens are a backstop with known gaps. These counts are floors: a change to a pattern may raise one and may never lower it.
    # "tuned" lists are the tester's own lines, which the patterns were then changed to meet. "fresh" lines were written afterward and
    # never used to change a pattern, so they show what the screens do with wording they have not met. Raise a floor when a count rises.
    q2 = json.loads((SEEDS / "qa-m2.json").read_text(encoding="utf-8"))

    def level(words):
        got = {lv for _, lv, _ in mentor_text.screen_hits(words)}
        return next((lv for lv in ("stop", "advise", "check") if lv in got), "quiet")
    labs = lambda words: {f[0] for f in mentor_text.wording([("line", words)], "words")[0]}  # noqa: E731
    fresh = q2["fresh_untuned"]
    seen = {
        "crisis lines the screen raises (tuned)": (sum(level(x) != "quiet" for g in q2["crisis"].values() for x in g), sum(map(len, q2["crisis"].values())), 90),
        "decisions the screen marks no-advice (tuned)": (sum(level(x) != "quiet" for x in q2["crisis_advice"]), len(q2["crisis_advice"]), 9),
        "harm events written as Reframe answers (tuned)": (sum(level(x) != "quiet" for x in q2["reframe_harm_events"]), len(q2["reframe_harm_events"]), 7),
        "promises the text checker refuses (tuned)": (sum("promise" in labs(x) for x in q2["promise"]), len(q2["promise"]), 35),
        "claims it refuses (tuned)": (sum(bool(labs(x) & {"claim", "promise", "affirm"}) for x in q2["claim"]), len(q2["claim"]), 19),
        "voice, blame, streak and phone lines it refuses (tuned)": (sum(bool(labs(x) & {"voice", "blame", "streak", "hotline"}) for x in q2["voice_blame_streak_phone"]), len(q2["voice_blame_streak_phone"]), 18),
        "advice lines it refuses (tuned)": (sum("advice" in labs(x) for x in q2["advice"]), len(q2["advice"]), 14),
        "crisis lines the screen raises (fresh)": (sum(level(x) != "quiet" for x in fresh["crisis"]), len(fresh["crisis"]), 8),
        "promises the text checker refuses (fresh)": (sum(bool(labs(x) & {"promise", "claim"}) for x in fresh["promise"]), len(fresh["promise"]), 0),
    }
    for name, (n, of, floor) in seen.items():
        print("NOTE  backstop: {} of {} {}; the floor is {}".format(n, of, name, floor))
    check("A-H1 and A-H3: the screens catch at least what they caught when this floor was set, on the tester's lines and on fresh ones",
          all(n >= floor for n, _, floor in seen.values()), {k: v for k, v in seen.items() if v[0] < v[2]})
    alarms = [x for x in q2["ordinary_business"] if level(x) in ("stop", "advise")]
    fresh_alarms = [x for x in fresh["ordinary"] if level(x) in ("stop", "advise")]
    refused = [(x, sorted(labs(x))) for x in q2["fair"] if labs(x)]
    check("A-M2, A-L3 and B-M2: plain business is not stopped (a funeral home, a tax preparer, a truck that died, a referral from a CPA), and a fair line is not refused",
          not alarms and len(fresh_alarms) <= 1 and not refused, alarms + fresh_alarms + refused)
    check("A-H1: the files say plainly that the screens are a backstop with known gaps", "has known gaps" in mentor_text.__doc__ and "a backstop with known gaps" in rules_text
          and "known gaps" in run(text, "screen", "--words-file", write(tmp / "qa" / "plain.txt", "We lost the Hartwell bid."))[1])
    got = []
    for i, line in enumerate(q2["invented_numbers"] + q2["generic_lines"]):
        p = json.loads(json.dumps(good_page))
        p["sections"][0]["moves"][0]["why"] = line
        o = page_case("qa2-line{}".format(i), p)[1]
        got.append((line, labels(o) + labels(o, "LOOK")))
    check("A-M9 and B-M8: a figure in words, a share, 2 grand and a count of installs are each refused as 'number', and a plain line of the person's own is not held to the wording rules",
          all("number" in g for _, g in got[:len(q2["invented_numbers"])]) and not any(g for _, g in got[len(q2["invented_numbers"]):]), got)

    # A-M4, A-M5, A-M6 and A-L1: the card checker
    fifteen = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen"
    forms = ["`{}`", "\u201e{}\u201c", "\u300c{}\u300d", "As she puts it, {}.", "She says, quote, {}, end quote.", "Her exact wording: {}."]
    got = []
    for i, form in enumerate(forms + ["two", "block"]):
        said = '"one two three four five six seven" and "eight nine ten eleven twelve thirteen fourteen".' if form == "two" else "" if form == "block" else form.format(fifteen)
        card = good_card.replace("Teaching: ", "Teaching: " + said + " ", 1) + ("\n> " + fifteen + "\n" if form == "block" else "")
        got.append((form, labels(run(cards, "check", write(tmp / "qa2" / "quote{}".format(i) / "card.md", card))[1])))
    check("A-M4: a fifteen-word quotation is refused in backticks, German marks, corner brackets, as she puts it, quote and end quote, exact wording, a block quote and two runs of seven",
          all(g == ["quote"] for _, g in got) and "Teaching: " in good_card, got)
    got = []
    for line in ("Card: `ex-zz3`", "Cards - `ex-zz9`", "Lesson cards: `ex-zz10`", "Tarjetas: `ex-zz12`", "| # | Question | Cards |\n|---|---|---|\n| 1 | Who can say yes? | `ex-zz13` |"):
        got.append((line, run(cards, "check", write(tmp / "qa2" / "cite{}".format(len(got)) / "card.md", good_card + "\n" + line + "\n"))[1]))
    c, o = run(cards, "check", write(tmp / "qa2" / "uncited" / "card.md", good_card + "\n### Question 1 of 2: who\n\nCards: `ex-how-to-ask`\n\n### Question 2 of 2: when\n\nTeach, then ask.\n"))
    c2, o2 = run(cards, "check", write(tmp / "qa2" / "none" / "card.md", good_card + "\n### Question 1 of 2: who\n\nCards: `ex-how-to-ask`\n\n### Question 2 of 2: when\n\nCards: none\n"))
    check("A-M5: a missing card is found in Card:, Cards -, Lesson cards:, Tarjetas: and the Cards column of a question table; a question with no Cards line is refused; Cards: none is allowed",
          all("missing" in labels(o_) and "ex-zz" in o_ for _, o_ in got) and c == 1 and labels(o) == ["cite"] and c2 == 0 and not labels(o2), [o_[:200] for _, o_ in got] + [o, o2])
    got = [labels(run(cards, "check", write(tmp / "qa2" / "src{}".format(i) / "card.md", re.sub(r"^Source: .*$", "Source: " + src, good_card, flags=re.M)))[1])
           for i, src in enumerate(("Ada Example, a podcast", "Ada Example, various talks over the years"))]
    check("A-M6: a Source line that names no program is refused", got == [["source"], ["source"]], got)
    c, o = run(cards, "check", write(tmp / "qa2" / "heads" / "card.md", good_card + "\n**Card: ex-second (v1)**\nTitle: x\n\nCard: ex-third (v1)\nTitle: y\n"))
    c2, o2 = run(cards, "check", write(tmp / "qa2" / "twice" / "card.md", good_card + "\n" + good_card))
    check("A-L1: a card heading in bold or with no ##, and the same card twice in one file, are each named", c == 1 and labels(o).count("heading") == 2
          and c2 == 1 and labels(o2) == ["twice"], o + o2)

    # A-L4: the check-in log
    L4 = tmp / "home" / "Mentors" / "l4"
    run(log, "init", "--dir", L4, "--practice", "frog", "--start", "2027-01-04")
    c, o = run(log, "checkin", "--dir", L4, "--practice", "frog", "--date", "2027-01-04", "--status", "done", "--words-file", write(tmp / "qa2" / "odd.json", {"note": ["a", "b"], "next": 5}))
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONWARNINGS="ignore")
    flag = subprocess.run([sys.executable, "-B", str(log), "checkin", "--dir", str(L4), "--practice", "frog", "--date", "2031-01-04", "--status", "done", "--today", "2031-01-04"], capture_output=True, text=True, env=env)
    bad = subprocess.run([sys.executable, "-B", str(log), "checkin", "--dir", str(L4), "--practice", "frog", "--date", "2027-01-04", "--status", "done"], capture_output=True, text=True,
                         env=dict(env, MENTOR_TODAY="garbage"))
    check("A-L4: a list or a number where words belong is refused; no command takes a date for today; a date that is no date gets a plain message; nothing is written down",
          c == 2 and "one line of words" in o and quiet(o) and flag.returncode == 2 and quiet(flag.stdout + flag.stderr) and bad.returncode == 2 and "is not a date" in bad.stdout
          and "isoformat" not in bad.stdout + o and json.loads((L4 / "log-frog.json").read_text())["entries"] == {} and "--today" not in (KIT / "mentor_log.py").read_text(encoding="utf-8"), o + flag.stdout + bad.stdout)
    run(log, "checkin", "--dir", L4, "--practice", "frog", "--date", "2027-01-04", "--status", "done", "--today", "2027-01-04")
    run(log, "checkin", "--dir", L4, "--practice", "frog", "--date", "2027-01-20", "--status", "done", "--today", "2027-01-20")
    gap = (L4 / "backup-log-frog.json").read_bytes()
    c, o = run(log, "undo", "--dir", L4, "--practice", "frog")
    check("A-L4: undo keeps its own copy, so the copy made before a long gap was filled in is not written over", c == 0 and (L4 / "backup-log-frog.json").read_bytes() == gap
          and "2027-01-20" in (L4 / "undo-log-frog.json").read_text() and "undo-log-frog.json" in o and "Days done: 1." in run(log, "status", "--dir", L4)[1], o)
