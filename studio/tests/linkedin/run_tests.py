#!/usr/bin/env python3
"""LinkedIn Engine tests: pipeline rules, pacing, privacy, the scorecard reader and the renderer.

Local only: synthetic files, no network, no LinkedIn. The renderer checks run only when Node and
Playwright are available (NODE_PATH or a local node_modules).

Usage:  python3 studio/tests/linkedin/run_tests.py [--keep]
Exit code 0 when every check passes.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402  (no __pycache__ in the skill folder or here)
import datetime as dt, json, os, re, shlex, shutil, subprocess, tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                      # studio/
SK = ROOT / "skills/studio-linkedin"
S = SK / "scripts"
sys.path.insert(0, str(HERE))
from xlsx_fixture import write_xlsx  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  — {detail}" if detail and not ok else ""))


def run(args, cwd, ok_codes=(0,), env=None):
    p = subprocess.run([str(a) for a in args], cwd=cwd, capture_output=True, text=True, env=env)
    return p.returncode in ok_codes, p.stdout + p.stderr


def pj(out):
    try:
        return json.loads(out[out.index("{") if out.lstrip().startswith("{") or "[" not in out[:2] else out.index("["):])
    except Exception:
        return {}


def behaviour_tests(work, py, L, SC, li_scorecard):
    """The dry run's fixes: each on its own small pipeline so the counts are exact."""
    w = work / "b"; w.mkdir()
    Q = w / "linkedin/pipeline.json"
    run([py, L, "settings", "--date", "2026-10-01"], w)            # default path, from the current folder
    def add(name, signal="sig:commented-my-post", date="2026-10-05"):
        ok, out = run([py, L, "add", "--name", name, "--url", f"https://www.linkedin.com/in/{name.lower()}", "--signal", signal, "--date", date], w)
        return pj(out).get("added")
    def touch(i, t, date, *extra):
        ok, out = run([py, L, "touch", str(i), "--template", t, "--date", date, *extra], w)
        return pj(out)
    def move(i, stage, date):
        ok, out = run([py, L, "move", str(i), stage, "--date", date], w)
        return pj(out)
    def week(start):
        ok, out = run([py, L, "week", "--from", start], w)
        return pj(out)

    a = add("Launcher", "sig:launch")
    check("sig:launch is a warm signal", a == 1)

    # D6 (and V1) close the task: today stops asking for a message already sent
    move(a, "connected", "2026-10-05"); touch(a, "D1", "2026-10-05"); move(a, "conversation", "2026-10-06")
    d = touch(a, "D6", "2026-10-07")
    ok, out = run([py, L, "today", "--date", "2026-10-09"], w)
    check("D6 clears the next action (waits for the reply, F1 if silent)", d.get("next") == "wait for reply; F1 if silent"
          and d.get("on") == "2026-10-11" and '"Launcher"' not in out, json.dumps(d))
    d = touch(a, "V1", "2026-10-08")
    check("V1 clears the next action too", d.get("next") == "wait for reply; F1 if silent", json.dumps(d))

    # move: every stage sets its own next action
    b = add("Mover")
    nxt = {s: move(b, s, "2026-10-06") for s in ("signal", "warming", "connected", "conversation", "qualified", "call-offered",
                                                  "call-booked", "call-held", "proposal", "nurture", "won")}
    check("move: call-offered says F1 if no answer, not D5", nxt["call-offered"]["next"] == "F1 if no answer" and nxt["call-offered"]["on"] == "2026-10-10", nxt["call-offered"])
    check("move: signal, warming and nurture have their own next action; won clears it",
          nxt["signal"]["next"].startswith("connect") and nxt["warming"]["next"].startswith("check accept")
          and nxt["nurture"]["next"].startswith("comment") and nxt["won"]["next"] is None and nxt["won"]["on"] is None, nxt)

    # real conversations: two or more replies; Replies counted separately
    c = add("Talker")
    move(c, "connected", "2026-10-12"); touch(c, "D1", "2026-10-12"); move(c, "conversation", "2026-10-13")
    wk1 = week("2026-10-12")
    ok, out = run([py, L, "reply", str(c), "--date", "2026-10-14"], w)
    wk2 = week("2026-10-12")
    check("one reply is a reply, not a real conversation", wk1["replies"] == 1 and wk1["conversations"] == 0, json.dumps({k: wk1[k] for k in ("replies", "conversations")}))
    check("a second reply makes a real conversation", pj(out).get("real_conversation") is True and wk2["conversations"] == 1 and wk2["replies"] == 1,
          json.dumps({k: wk2[k] for k in ("replies", "conversations")}))
    check("reply rate counts this week's first DMs that got a reply", wk2["reply_rate"] == 1.0, wk2.get("reply_rate"))

    # acceptance: the mature cohort (own requests sent two weeks earlier); inbound requests never count
    e1 = add("Early", "sig:viewed-profile", "2026-09-28"); touch(e1, "C1", "2026-09-28"); move(e1, "connected", "2026-10-01")
    e2 = add("Inbound", "sig:inbound-connect", "2026-09-29"); move(e2, "connected", "2026-09-29")
    e3 = add("Fresh", "sig:viewed-profile", "2026-10-18"); touch(e3, "C1", "2026-10-18")
    w42, w43 = week("2026-10-12"), week("2026-10-19")
    check("acceptance is the cohort sent two weeks earlier (inbound excluded); this week's requests stay in invited",
          w42["cohort_sent"] == 1 and w42["acceptance_rate"] == 1.0 and w42["invited"] == 1 and w42["cohort_from"] == "2026-09-28"
          and w42["cohort_to"] == "2026-10-04" and w43["cohort_sent"] == 0 and w43["acceptance_rate"] is None,
          json.dumps({"w42": [w42["invited"], w42["cohort_sent"], w42["acceptance_rate"]], "w43": [w43["invited"], w43["cohort_sent"], w43["acceptance_rate"]]}))

    # DMs to someone not connected warn; an early D5 is logged without moving the stage
    f = add("Stranger")
    d = touch(f, "D5", "2026-10-06")
    ws = " ".join(d.get("warnings", []))
    data = json.loads(Q.read_text())
    check("DM to someone not marked connected is warned (asked, not asserted, after a comment on my post)",
          "if you are not connected yet, send a request first" in ws and f"connect {f}" in ws, ws)
    check("early D5 warns and does not advance to call-offered", "earn it" in ws and d.get("stage") == "signal"
          and next(p for p in data["people"] if p["id"] == f)["stage"] == "signal", json.dumps(d))
    d = touch(f, "D5", "2026-10-07", "--force-stage")
    check("--force-stage moves an early D5 to call-offered", d.get("stage") == "call-offered", json.dumps(d))

    # the free-account note limit (3) is warned at the moment of sending the 4th
    outs = []
    for k in range(4):
        i = add(f"Noted{k}", "sig:viewed-profile", "2026-10-20")
        outs.append(touch(i, "C2", "2026-10-20", "--text", "Hi, enjoyed your comment."))
    check("touch warns at the 4th personalised note of the month (free account)",
          not any("personalized notes" in x for x in outs[2].get("warnings", [])) and any("4 personalized notes" in x for x in outs[3].get("warnings", [])),
          json.dumps(outs[3]))

    # today lists a person once
    g = add("Waiting", date="2026-10-20")
    ok, out = run([py, L, "today", "--date", "2026-10-23"], w)
    t = pj(out)
    check("today does not list the same person twice", any(x["id"] == g for x in t["3_signals_waiting"])
          and not any(x["id"] == g for x in t["4_follow_ups_due"]), json.dumps(t)[:400])

    # pillars: validated against settings
    ok, out = run([py, L, "log-post", "--format", "text", "--pillar", "Anything", "--date", "2026-10-13"], w)
    check("log-post without stored pillars warns", ok and "no pillars stored" in out, out[-300:])
    run([py, L, "settings", "--pillars", "Cash flow", "Pricing"], w)
    ok, out = run([py, L, "log-post", "--format", "text", "--pillar", "cash  flow", "--date", "2026-10-13"], w)
    ok2, out2 = run([py, L, "log-post", "--format", "text", "--pillar", "Cashflow", "--date", "2026-10-13"], w, ok_codes=(2,))
    check("log-post accepts a stored pillar (case and spacing ignored)", ok and '"pillar": "Cash flow"' in out, out[-300:])
    check("log-post refuses an unknown pillar and lists the valid ones", ok2 and "unknown pillar" in out2 and "Pricing" in out2, out2[-300:])

    # both scripts default to the same week: the last complete Monday–Sunday
    ok, out = run([py, L, "week", "--date", "2026-10-21"], w)
    ok2, out2 = run([py, SC, "week", "--date", "2026-10-21", "--out", "cards"], w)
    check("li_pipeline week and li_scorecard week default to the same last complete week",
          pj(out).get("from") == "2026-10-12" and (w / "cards/2026-W42.md").exists(), out[-200:] + out2[-200:])

    # scorecard: the export's own range must be the week
    write_xlsx(w / "late.xlsx", {"DISCOVERY": [["Overall Performance", "10/16/2026 - 10/22/2026"], ["Impressions", 900], ["Builders reached", 1698]],
                                 "ENGAGEMENT": [["Date", "Impressions", "Engagements"], ["10/16/2026", 100, 4], ["10/17/2026", 120, 4], ["10/18/2026", 130, 5]]})
    ok, out = run([py, SC, "week", "--xlsx", "late.xlsx", "--from", "2026-10-12", "--out", "late"], w, ok_codes=(2,))
    check("scorecard refuses an export whose range is not the week", ok and "REFUSED" in out and "2026-10-16 to 2026-10-22" in out
          and not (w / "late/2026-W42.md").exists(), out[-300:])
    ok, out = run([py, SC, "week", "--xlsx", "late.xlsx", "--from", "2026-10-12", "--out", "late", "--allow-mismatch"], w)
    md = (w / "late/2026-W42.md").read_text(encoding="utf-8") if ok else ""
    check("--allow-mismatch writes the card with the mismatch shown and no whole-period reach", "does not match" in md
          and "| Builders reached | — |" in md, md[:600])
    write_xlsx(w / "odd.xlsx", {"DISCOVERY": [["Overall Performance", "10/12/2026 - 10/18/2026"], ["Impressions", 350], ["Builders reached", 1698]],
                                "ENGAGEMENT": [["Date", "Impressions"], ["10/16/2026", 100], ["10/17/2026", 120], ["10/18/2026", 130]],
                                "FOLLOWERS": [["Date", "New followers"], ["10/12/2026", 4]]})
    ok, out = run([py, SC, "week", "--xlsx", "odd.xlsx", "--from", "2026-10-12", "--out", "odd"], w)
    md = (w / "odd/2026-W42.md").read_text(encoding="utf-8") if ok else ""
    check("builders reached above impressions is flagged as impossible", "impossible numbers" in md.lower(), md[:600])
    kv = li_scorecard.kv_pairs(li_scorecard.read_xlsx(w / "odd.xlsx"))
    check("summary pairs skip daily date rows", "" not in kv and not any(re.match(r"^\d", k) for k in kv) and "builders reached" in kv, kv)

    # a missing pipeline file is refused; --no-pipeline writes a marked export-only card, left out of the trend
    ok, out = run([py, SC, "week", "--pipeline", "nope.json", "--from", "2026-10-12", "--out", "nope"], w, ok_codes=(2,))
    check("scorecard refuses (exit 2, no card) when the pipeline file is missing", ok and "no pipeline file at nope.json" in out
          and "--no-pipeline" in out and not (w / "nope/2026-W42.md").exists() and not (w / "nope/2026-W42.json").exists(), out[-300:])
    run([py, SC, "week", "--from", "2026-10-05", "--out", "nope"], w)
    ok, out = run([py, SC, "week", "--pipeline", "nope.json", "--no-pipeline", "--from", "2026-10-12", "--out", "nope"], w)
    md = (w / "nope/2026-W42.md").read_text(encoding="utf-8") if ok else ""
    rec = json.loads((w / "nope/2026-W42.json").read_text()) if ok else {}
    check("--no-pipeline writes the card clearly marked, pipeline numbers blank", ok and "NO PIPELINE" in md and "No pipeline: this card" in md
          and "| Posts | — |" in md and rec.get("no_pipeline") is True, md[:700])
    check("--no-pipeline week is left out of the four-week trend", "| 2026-W41 |" in md and "| 2026-W42 |" not in md, md[-700:])
    run([py, SC, "week", "--from", "2026-10-19", "--out", "nope"], w)
    md3 = (w / "nope/2026-W43.md").read_text(encoding="utf-8")
    check("--no-pipeline week is not next week's last-week pipeline column nor in its trend",
          "| 2026-W42 |" not in md3 and "| Posts | 0 | — |" in md3, md3[:900])

    # diagnosis follows the targets; rates are formatted by key
    base = {"posts": 3, "comments": 30, "invites": 20, "acceptance_rate": .5, "dms_started": 12, "reply_rate": .3,
            "conversations": 4, "calls_booked": 1, "calls_held": 0, "won": 0, "proposals": 0}
    ok_notes = li_scorecard.diagnose(base, None, {}, None)
    short = li_scorecard.problems({**base, "invites": 8, "dms_started": 2, "conversations": 1, "acceptance_rate": .38,
                                   "signals_answered_rate": .5}, None, {}, None)
    check("diagnosis says On track only when every target is met", len(ok_notes) == 1 and ok_notes[0].startswith("On track"), ok_notes)
    check("diagnosis flags each shortfall against the targets", not any(n.startswith("On track") for n in short)
          and any("1 real conversations" in n for n in short) and any("Acceptance 38%" in n for n in short)
          and any("50% of this week's warm signals answered within 48 hours" in n for n in short), short)
    check("connection requests and warm-signal DMs have no low target (information only)",
          not any("connection requests" in n.lower() or "warm-signal dms" in n.lower() for n in short), short)
    hot = li_scorecard.diagnose({**base, "invites": 60}, None, {}, None)
    check("diagnosis warns above 50 requests a week", any("above 50" in n for n in hot), hot)
    check("signals answered: 80% or more is not a problem, below 80% is",
          not li_scorecard.problems({**base, "signals_answered_rate": .8}, None, {}, None)
          and li_scorecard.problems({**base, "signals_answered_rate": .79}, None, {}, None), "")
    many = li_scorecard.diagnose({**base, "posts": 0, "comments": 0, "signals_answered_rate": .2, "reply_rate": .1, "conversations": 0,
                                  "calls_booked": 0}, None, {}, None)
    check("diagnosis shows at most the top 3 problems, the first as the one change",
          len(many) == 3 and many[0].startswith("Change this one thing this week:") and "Comments" in many[0]
          and all(x.startswith("Also below target:") for x in many[1:]), many)
    check("rates formatted as percentages by key", li_scorecard.fmt(1.0, "acceptance_rate") == "100%" and li_scorecard.fmt(0.0, "reply_rate") == "0%"
          and li_scorecard.fmt(0.385, "acceptance_rate") == "38%" and li_scorecard.fmt(1.0) == "1")
    ok, out = run([py, SC, "week", "--from", "2026-10-12", "--out", "pct"], w)
    md = (w / "pct/2026-W42.md").read_text(encoding="utf-8") if ok else ""
    check("scorecard shows a 100% acceptance as 100% (labelled as the cohort sent 2 weeks earlier)",
          "| Acceptance (requests sent 2 weeks earlier) | 100% ✅" in md and "2026-09-28 to 2026-10-04" in md, md[:1500])


def review_tests(work, py, L, SC, li_scorecard):
    """The independent review's findings (N-1 to N-9 and the minors), each on its own small pipeline."""
    w = work / "r"; w.mkdir()
    Q = w / "linkedin/pipeline.json"
    lp = li_scorecard.li_pipeline
    run([py, L, "settings", "--date", "2026-09-01"], w)
    def go(*args, codes=(0,)):
        ok, out = run([py, L, *args], w, ok_codes=codes)
        return ok, pj(out), out
    def add(name, url=None, signal="sig:viewed-profile", date="2026-10-05", extra=()):
        return go("add", "--name", name, "--url", url or f"https://www.linkedin.com/in/{name.lower()}", "--signal", signal, "--date", date, *extra)[1]

    # ---- N-1: one canonical person key ----
    keys = {lp.person_key(u) for u in ("https://www.linkedin.com/in/ana-pérez/", "https://www.linkedin.com/in/ana-p%C3%A9rez",
            "https://es.linkedin.com/in/ana-pérez", "https://www.linkedin.com/in/ana-pérez/details/experience/",
            "linkedin.com/in/ana-pérez#about", "http://m.linkedin.com/in/Ana-P%C3%A9rez?trk=public_profile")}
    check("N-1 person key: decoded, lower case, no scheme, sub-domain, query, fragment or extra path", keys == {"linkedin.com/in/ana-pérez"}, keys)
    a = add("Ana", "https://www.linkedin.com/in/ana-pérez/")["added"]
    ok, d, out = go("add", "--name", "Ana 2", "--url", "https://es.linkedin.com/in/ana-p%C3%A9rez/details/experience/", "--signal", "sig:event", codes=(2,))
    check("N-1 duplicates are found across URL variants", ok and "already in the pipeline as record" in out, out[-300:])
    go("forget", str(a), "--date", "2026-10-06")
    refused = [go("add", "--name", "A", "--url", u, "--signal", "sig:event", codes=(2,))[2] for u in
               ("https://www.linkedin.com/in/ana-p%C3%A9rez", "https://es.linkedin.com/in/ana-pérez", "https://www.linkedin.com/in/ana-pérez/details/experience/",
                "https://www.linkedin.com/in/ana-pérez#about", "https://www.linkedin.com/in/ANA-PÉREZ?trk=x")]
    check("N-1 a forgotten person cannot be re-added under any URL variant", all("suppressed" in x for x in refused), refused)
    data = json.loads(Q.read_text())
    import hashlib
    data["suppressed"].append({"hash": hashlib.sha256("es.linkedin.com/in/oldstyle".encode()).hexdigest()[:24], "date": "2026-01-01"})
    Q.write_text(json.dumps(data))
    ok, d, out = go("add", "--name", "Old", "--url", "https://es.linkedin.com/in/oldstyle", "--signal", "sig:event", codes=(2,))
    check("N-1 suppression lines hashed the old way still match", ok and "suppressed" in out, out[-300:])
    d = add("Urn", "https://www.linkedin.com/in/ACoAABcdEf123")
    check("N-1 a builder-ID link (/in/ACoA...) is warned", any("builder ID link" in x and "public link" in x for x in d.get("warnings", [])), d)
    jo = add("Jose", "https://www.linkedin.com/in/josé-núñez")["added"]
    (w / "Connections.csv").write_text("First Name,Last Name,URL,Email Address,Company,Position,Connected On\n"
                                       "José,Núñez,https://www.linkedin.com/in/jos%C3%A9-n%C3%BA%C3%B1ez,,X,Y,02 Oct 2026\n", encoding="utf-8")
    ok, d, out = go("import-connections", "Connections.csv", "--date", "2026-10-06")
    check("N-1 import-connections matches a percent-encoded export URL", d.get("pipeline_records_now_connected") == [jo], out[-300:])

    # ---- N-2: ghl-build stage map ----
    ok, gb, out = go("ghl-build", "--stages", "New Lead", "Install Call Booked", "No Show", "Showed", "Closed Lost", "Closed Won")
    sm = gb.get("stage_map", {})
    check("N-2 positive stages never map onto No Show / Closed Lost", sm.get("call-held") == "Showed" and sm.get("won") == "Closed Won"
          and sm.get("lost") == "Closed Lost" and "No Show" not in " ".join(gb.get("launch_test", [])) and "proposal" in gb.get("unmapped", []), gb)
    check("N-2 the map comes with a confirm note naming the unmapped stage", "confirm" in gb.get("confirm", "") and "proposal" in gb.get("confirm", ""), gb.get("confirm"))
    ok, gb, out = go("ghl-build", "--stages", "Lead, Discovery Call, Proposal, Client")
    sm = gb.get("stage_map", {})
    check("N-2 one comma-separated --stages value is split into stages", gb.get("pipeline", {}).get("stages") == ["Lead", "Discovery Call", "Proposal", "Client"], gb)
    check("N-2 whole-word matching; a stage nothing matched is reported in unmapped",
          sm.get("call-booked") == "Discovery Call" and sm.get("proposal") == "Proposal" and sm.get("won") == "Client" and gb.get("unmapped") == ["call-held"], gb)
    ok, gb, out = go("ghl-build", "--stages", "New Lead", "Booked", "Cancelled", "Not Interested", "Disqualified", "Unqualified", "Showed Up", "Paid")
    check("N-2 cancel / not interested / disqualified / unqualified are never positive targets",
          set(gb["stage_map"][k] for k in ("qualified", "call-booked", "call-held", "proposal", "won")) <= {"New Lead", "Booked", "Showed Up", "Paid"}, gb["stage_map"])
    ok, gb, out = go("ghl-build", "--tag-style", "colon")
    check("tag style colon converts every tag, nurture:90d included", all(":" in t and "-" not in t.split(":")[0] for t in gb["tags"])
          and "nurture:90d" in gb["tags"] and "nurture-90d" not in gb["tags"] and "nurture:90d" in gb["stage_map"]["nurture"], gb["tags"])
    ok, gb, out = go("ghl-build")
    check("tag style hyphen has no colon tags", not any(":" in t for t in gb["tags"]) and "nurture-90d" in gb["tags"] and "sig-known" in gb["tags"], gb["tags"])

    # ---- N-3: acceptance on the mature cohort; cold requests excluded ----
    x1 = add("X1", date="2026-09-28")["added"]; go("touch", str(x1), "--template", "C1", "--date", "2026-09-28"); go("connect", str(x1), "--date", "2026-10-02")
    x2 = add("X2", date="2026-09-29")["added"]; go("touch", str(x2), "--template", "C1", "--date", "2026-09-29")
    x3 = add("X3", signal="sig:inbound-connect", date="2026-10-03")["added"]
    ok, d3, out = go("touch", str(x3), "--template", "C3", "--date", "2026-10-03")
    x4 = add("X4", date="2026-10-04")["added"]; go("touch", str(x4), "--template", "C1", "--date", "2026-10-04"); go("connect", str(x4), "--date", "2026-10-25")
    ok, dl, out = go("log-requests", "5", "--date", "2026-09-30")
    data = json.loads(Q.read_text())
    w40, w41, w42 = (lp.week_counts(data, dt.date(2026, m, dd)) for m, dd in ((9, 28), (10, 5), (10, 12)))
    check("N-3 acceptance: own requests sent two weeks earlier, accepted by this Sunday (later accepts not counted)",
          w42["cohort_sent"] == 3 and w42["cohort_accepted"] == 1 and w42["acceptance_rate"] == 0.333, json.dumps({k: w42[k] for k in ("cohort_sent", "cohort_accepted", "acceptance_rate")}))
    check("N-3 an empty cohort is n/a (None), not 0, and is not diagnosed", w41["acceptance_rate"] is None
          and not any("Acceptance" in n for n in li_scorecard.problems(w41, None, {}, None)), w41["acceptance_rate"])
    check("N-7 inbound-connect + C3 means connected (no not-connected warning)", d3.get("stage") == "connected" and "warnings" not in d3, d3)
    check("N-9 log-requests: in the week's requests count, not in invited or the cohort", w40["invites"] == 8 and w40["cold_requests"] == 5
          and w40["invited"] == 3 and w42["cohort_sent"] == 3, json.dumps({k: w40[k] for k in ("invites", "cold_requests", "invited")}))
    for k in range(18):
        go("log-requests", "1", "--date", "2026-09-30")
    ok, pc, out = go("pace", "--date", "2026-09-30")
    check("N-9 log-requests counts in the day's pace warning", pc.get("invites_today") == 23 and any("23 connection requests today" in x for x in pc.get("warnings", [])), pc)
    ok, d, out = go("log-requests", "0", codes=(2,))
    check("N-9 log-requests refuses 0", ok, out[-200:])
    ok, out = run([py, SC, "week", "--from", "2026-10-12", "--out", "cards"], w)
    md = (w / "cards/2026-W42.md").read_text(encoding="utf-8") if ok else ""
    check("N-3 scorecard labels the cohort and its dates", "| Acceptance (requests sent 2 weeks earlier) | 33% |" in md and "2026-09-28 to 2026-10-04" in md, md[:1600])
    ok, out = run([py, SC, "week", "--from", "2026-10-05", "--out", "cards"], w)
    md41 = (w / "cards/2026-W41.md").read_text(encoding="utf-8") if ok else ""
    check("N-3 scorecard shows n/a for an empty cohort", "| Acceptance (requests sent 2 weeks earlier) | n/a |" in md41 and "none sent that week" in md41, md41[:1600])

    # ---- N-4: one reply per person per day ----
    r = add("Replier", date="2026-10-05", extra=("--connected",))["added"]
    go("reply", str(r), "--date", "2026-10-06")
    ok, d, out = go("reply", str(r), "--date", "2026-10-06")
    check("N-4 two replies the same day count once", d.get("replies") == 1 and d.get("real_conversation") is False and "once" in d.get("note", ""), d)
    ok, d, out = go("reply", str(r), "--date", "2026-10-07")
    check("N-4 a reply on another day makes a real conversation", d.get("replies") == 2 and d.get("real_conversation") is True, d)
    m = add("Mover", date="2026-10-05", extra=("--connected",))["added"]
    go("move", str(m), "conversation", "--date", "2026-10-06")
    ok, d, out = go("reply", str(m), "--date", "2026-10-06")
    check("N-4 move conversation then reply on the same day counts once", d.get("replies") == 1 and d.get("real_conversation") is False, d)

    # ---- N-7: --connected, connect, softer warning ----
    d = add("Already", date="2026-10-05", extra=("--connected",))
    ok, t, out = go("touch", str(d["added"]), "--template", "D1", "--date", "2026-10-05")
    check("N-7 add --connected starts at connected; a D1 is not warned", d.get("stage") == "connected" and "warnings" not in t, [d, t])
    c = add("Later", date="2026-10-05")["added"]
    ok, d, out = go("connect", str(c), "--date", "2026-10-06")
    data = json.loads(Q.read_text())
    rec = next(p for p in data["people"] if p["id"] == c)
    check("N-7 connect <id> marks the record connected", d.get("stage") == "connected" and rec["stage_dates"].get("connected") == "2026-10-06", d)
    v = add("Viewer", date="2026-10-05")["added"]
    ok, t, out = go("touch", str(v), "--template", "D4", "--date", "2026-10-05")
    check("N-7 other signals still say not connected, with the connect hint", any("not connected (stage signal)" in x and f"connect {v}" in x for x in t.get("warnings", [])), t)
    i = add("Inboxer", signal="sig:dm-inbound", date="2026-10-05")["added"]
    ok, t, out = go("touch", str(i), "--template", "D1", "--date", "2026-10-05")
    check("N-7 sig:dm-inbound gets the asking wording", any("if you are not connected yet" in x for x in t.get("warnings", [])), t)

    # ---- N-8: sig:known and R1 ----
    k = add("Known", signal="sig:known", date="2026-10-05", extra=("--connected", "--note", "past client, 2019",))
    ok, t, out = go("touch", str(k["added"]), "--template", "R1", "--date", "2026-10-05")
    check("N-8 sig:known is accepted; R1 is scheduled like a first DM, without warnings",
          k.get("added") and t.get("logged") == "R1" and t.get("next") == "F1" and t.get("on") == "2026-10-09" and "warnings" not in t, [k, t])
    wk = lp.week_counts(json.loads(Q.read_text()), dt.date(2026, 10, 5))
    check("N-8 R1 counts as a DM started", wk["dms_started"] >= 1, wk["dms_started"])
    ok, t, out = go("touch", str(v), "--template", "R1", "--date", "2026-10-06")
    check("N-8 R1 to someone not sig:known is warned", any("reactivation" in x for x in t.get("warnings", [])), t)

    # ---- sig:reacted: allowed, with a suggestion before a DM ----
    rx = add("Reactor", signal="sig:reacted", date="2026-10-20")
    ok, td, out = go("today", "--date", "2026-10-20")
    item = next((x for x in td.get("3_signals_waiting", []) if x["id"] == rx.get("added")), {})
    check("sig:reacted is allowed and the today list suggests a comment or profile visit first",
          rx.get("added") and "comment" in item.get("suggest", "") and "profile" in item.get("suggest", ""), item)

    # ---- N-9: warm signals answered within 48 h ----
    s1 = add("S1", date="2026-10-19")["added"]; go("touch", str(s1), "--template", "C1", "--date", "2026-10-21")
    s2 = add("S2", date="2026-10-19")["added"]; go("touch", str(s2), "--template", "C1", "--date", "2026-10-22")
    add("S3", date="2026-10-20")
    add("S4", signal="sig:known", date="2026-10-20", extra=("--note", "colleague",))
    wk = lp.week_counts(json.loads(Q.read_text()), dt.date(2026, 10, 19))
    check("N-9 signals answered within 48 h: first touch within 2 days, sig:known not timed",
          wk["signals_timed"] == 4 and wk["signals_answered"] == 1 and wk["signals_answered_rate"] == 0.25, json.dumps({k: wk[k] for k in ("signals_timed", "signals_answered")}))
    ok, out = run([py, SC, "week", "--from", "2026-10-19", "--out", "cards"], w)
    md = (w / "cards/2026-W43.md").read_text(encoding="utf-8") if ok else ""
    check("N-9 scorecard rows: signals answered (target all, flagged), DMs and requests as information",
          "| Warm signals answered within 48 h | 25% ⚠️ |" in md and "| all (100%) |" in md
          and re.search(r"\| Warm-signal DMs started \| \d+ \| [^|]+ \| information \|", md)
          and "| Connection requests sent |" in md and "information (⚠️ above 50)" in md and "10–15" not in md and "15–30" not in md, md[:1600])
    check("diagnosis on the card: first line is the one change", "- Change this one thing this week: " in md and md.count("- Also below target:") <= 2, md[-1500:])

    # ---- minors ----
    for n in range(16):
        pid = add(f"Dm{n}", date="2026-10-26", extra=("--connected",))["added"]
        ok, t, out = go("touch", str(pid), "--template", "D2", "--date", "2026-10-26")
        if n == 14:
            t15 = t
    check("more than 15 DMs in a day is warned (at the 16th)", not any("messages logged today" in x for x in t15.get("warnings", []))
          and any("16 messages logged today" in x for x in t.get("warnings", [])), t)
    ok, pc, out = go("pace", "--date", "2026-10-26")
    check("pace reports the day's DMs", pc.get("dms_today") == 16 and any("16 messages logged today" in x for x in pc["warnings"]), pc)
    ok, d, out = go("today", "--date", "2026-13-01", codes=(2,))
    check("a bad --date is a clean refusal (exit 2, no traceback)", ok and "YYYY-MM-DD" in out and "Traceback" not in out, out[-300:])
    ok, d, out = go("week", "--from", "2026-02-30", codes=(2,))
    check("a bad --from is a clean refusal", ok and "--from" in out and "Traceback" not in out, out[-300:])
    ok, out = run([py, SC, "week", "--date", "2026-10-99", "--out", "cards"], w, ok_codes=(2,))
    check("li_scorecard: a bad --date is a clean refusal", ok and "REFUSED" in out and "Traceback" not in out, out[-300:])
    (w / "broken.json").write_text("{not json")
    ok, out = run([py, L, "list", "broken.json"], w, ok_codes=(2,))
    check("a corrupt pipeline file is a clean refusal", ok and "not readable JSON" in out and "Traceback" not in out, out[-300:])
    (w / "manual.json").write_text(json.dumps({"profile_viewers": 41, "profile_veiwers": 3, "ai_slop_flags": 0}))
    ok, out = run([py, SC, "week", "--from", "2026-10-19", "--manual", "manual.json", "--out", "man"], w)
    md = (w / "man/2026-W43.md").read_text(encoding="utf-8") if ok else ""
    check("manual.json unknown keys are warned with the valid keys (ai_slop_flags is no longer one)",
          "profile_veiwers" in out and "ai_slop_flags" in out and "valid keys are profile_viewers, saves, sends, followers_from_posts, profile_views_from_posts" in md
          and "| Profile viewers (typed) | 41 |" in md, out[-500:])
    ok, out = run([py, SC, "week", "--help"], w)
    check("li_scorecard --help lists the valid manual.json keys", ok and "profile_views_from_posts" in out and "ai_slop_flags" not in out, out[-400:])


def main():
    keep = "--keep" in sys.argv
    work = Path(tempfile.mkdtemp(prefix="studio-linkedin-tests-"))
    py, L, SC = sys.executable, S / "li_pipeline.py", S / "li_scorecard.py"
    P = work / "linkedin/pipeline.json"

    # ---- shared copy-system references are byte-identical to the Copy Engine's ----
    for f in ("kern-framework.md", "halbert-writing-system.md"):
        a, b = SK / "references" / f, ROOT / "skills/studio-copy-engine/references" / f
        check(f"{f} identical to the Copy Engine's", a.exists() and a.read_bytes() == b.read_bytes())

    # ---- account-safety wording is present where the builder reads it ----
    skill = (SK / "SKILL.md").read_text(encoding="utf-8")
    safety = (SK / "references/account-safety.md").read_text(encoding="utf-8")
    check("SKILL.md forbids acting on LinkedIn and bait", "at any volume" in skill and "engagement bait" in skill)
    check("account-safety lists never / may / by hand", all(h in safety for h in ("## The skill never", "## The skill may", "## The builder does by hand")))

    # ---- pipeline file: created only by settings/init; a wrong path is refused, never a silent empty pipeline ----
    ok, out = run([py, L, "today", work / "typo.json"], work, ok_codes=(2,))
    check("missing pipeline file refused with the path named", ok and "no pipeline at" in out and "typo.json" in out
          and not (work / "typo.json").exists(), out[-300:])
    ok, out = run([py, L, "add", "--name", "X", "--url", "https://www.linkedin.com/in/x", "--signal", "sig:event"], work, ok_codes=(2,))
    check("add refuses when the default pipeline does not exist yet", ok and "no pipeline at linkedin/pipeline.json" in out
          and not P.exists(), out[-300:])
    ok, out = run([py, L, "settings", P, "--premium", "no", "--date", "2026-10-01"], work)
    d = pj(out)
    check("settings creates the pipeline and prints the lawful basis", ok and P.exists() and d.get("created") and "legitimate interest" in d.get("lawful_basis", "")
          and json.loads(P.read_text())["created"] == "2026-10-01", out[-300:])
    check("free-account notes limit defaults to 3", d.get("settings", {}).get("notes_limit") == 3, out[-300:])

    # ---- pipeline: signals, suppression, limits, follow-up rhythm ----
    ok, out = run([py, L, "add", P, "--name", "Nobody", "--url", "https://www.linkedin.com/in/nobody", "--signal", "cold"], work, ok_codes=(2,))
    check("pipeline refuses a record with no warm signal", ok and "no signal, no DM" in out)
    ok, out = run([py, L, "add", P, "--name", "Dana Ruiz", "--url", "https://www.linkedin.com/in/danaruiz/", "--role", "COO",
                   "--company", "Ruiz & Co", "--signal", "sig:commented-my-post", "--fit", "A", "--date", "2026-10-12"], work)
    check("pipeline adds a warm signal", ok and '"added": 1' in out, out[-200:])
    check("the first record shows the lawful basis", "lawful_basis" in out, out[-300:])
    ok, out = run([py, L, "list"], work)
    check("default path: linkedin/pipeline.json from the current folder", ok and '"Dana Ruiz"' in out, out[-300:])
    ok, out = run([py, L, "list", "--file", P], work)
    check("--file names the pipeline too", ok and '"Dana Ruiz"' in out, out[-300:])
    ok, out = run([py, L, "add", P, "--name", "Dana again", "--url", "http://linkedin.com/in/DanaRuiz", "--signal", "sig:event"], work, ok_codes=(2,))
    check("pipeline refuses a duplicate (URL normalised)", ok and "already in the pipeline" in out)
    long_note = "x" * 230
    ok, out = run([py, L, "touch", P, "1", "--template", "C2", "--text", long_note, "--date", "2026-10-12"], work, ok_codes=(2,))
    check("connection note over 200 characters refused on a free account", ok and "limit is 200" in out)
    run([py, L, "settings", P, "--premium", "yes"], work)
    ok, out = run([py, L, "touch", P, "1", "--template", "C2", "--text", long_note, "--date", "2026-10-12"], work)
    check("Premium allows a 300-character note", ok and '"logged": "C2"' in out, out[-200:])
    run([py, L, "settings", P, "--premium", "no"], work)
    run([py, L, "move", P, "1", "connected", "--date", "2026-10-13"], work)
    ok, out = run([py, L, "touch", P, "1", "--template", "D1", "--date", "2026-10-13"], work)
    d = json.loads(out)
    check("first DM schedules follow-up 1 four days later", d.get("next") == "F1" and d.get("on") == "2026-10-17", out)
    ok, out = run([py, L, "touch", P, "1", "--template", "F1", "--date", "2026-10-17"], work)
    d = json.loads(out)
    check("follow-up 1 schedules follow-up 2 five days later", d.get("next") == "F2" and d.get("on") == "2026-10-22", out)
    ok, out = run([py, L, "touch", P, "1", "--template", "F2", "--date", "2026-10-22"], work)
    d = json.loads(out)
    check("after follow-up 2 the sequence stops (nurture)", d.get("on") is None and "nurture" in d.get("next", ""), out)
    ok, out = run([py, L, "touch", P, "1", "--template", "D5", "--date", "2026-10-22"], work)
    check("a call ask before a real exchange is warned", "earn it" in out, out[-300:])

    # pacing
    for i in range(2, 90):
        run([py, L, "add", P, "--name", f"P{i}", "--url", f"https://www.linkedin.com/in/p{i}", "--signal", "sig:viewed-profile", "--date", "2026-10-14"], work)
        run([py, L, "touch", P, str(i), "--template", "C2" if i < 9 else "C1", "--text", "Hi, good to connect." if i < 9 else None, "--date", "2026-10-14"] if i < 9 else
            [py, L, "touch", P, str(i), "--template", "C1", "--date", "2026-10-14"], work)
    ok, out = run([py, L, "pace", P, "--date", "2026-10-14"], work)
    pace = json.loads(out)
    w = " ".join(pace.get("warnings", []))
    check("pace warns above 20 requests a day and 80 a week", "today" in w and "7 days" in w, w)
    check("pace warns above the free monthly note allowance", "personalized notes" in w, w)
    ok, out = run([py, L, "pace", P, "--date", "2026-11-06"], work)
    check("pace flags invitations pending three weeks", "pending 3+ weeks" in out, out[-300:])

    # privacy
    ok, out = run([py, L, "forget", P, "2", "--date", "2026-10-15"], work)
    ok2, out2 = run([py, L, "add", P, "--name", "P2", "--url", "https://www.linkedin.com/in/p2/", "--signal", "sig:event"], work, ok_codes=(2,))
    data = json.loads(P.read_text())
    check("forget deletes the record and blocks re-adding", ok and ok2 and "suppressed" in out2 and not any(p["id"] == 2 for p in data["people"])
          and "p2" not in json.dumps(data["suppressed"]))
    check("forget honours --date", data["suppressed"][-1]["date"] == "2026-10-15", data["suppressed"])
    ok, out = run([py, L, "due", P, "--retention", "--date", "2027-10-20"], work)
    check("records past 12 months are flagged for deletion", ok and len(json.loads(out).get("past_retention", [])) > 0)

    # connections import (LinkedIn's export starts with notes lines)
    (work / "Connections.csv").write_text(
        "Notes:\n\"When exporting your connection data, you may notice that some of the email addresses are missing.\"\n\n"
        "First Name,Last Name,URL,Email Address,Company,Position,Connected On\n"
        "P,Three,https://www.linkedin.com/in/p3,,Acme,CEO,15 Oct 2026\nSomeone,Else,https://www.linkedin.com/in/else,,X,Y,01 Jan 2020\n", encoding="utf-8")
    ok, out = run([py, L, "import-connections", P, "Connections.csv", "--date", "2026-10-16"], work)
    d = json.loads(out)
    data = json.loads(P.read_text())
    p3 = next(p for p in data["people"] if p["id"] == 3)
    check("connections import marks only pipeline people as connected, stores nobody else",
          d.get("connections_in_file") == 2 and d.get("pipeline_records_now_connected") == [3] and p3["stage_dates"].get("connected") == "2026-10-15"
          and "Someone" not in P.read_text(), out)

    # GoHighLevel build file is accepted by the Decision Machine's ghl_push.py
    ok, out = run([py, L, "ghl-build", P], work)
    gb = json.loads(out)
    check("ghl-build: tags lower-case, src-linkedin in AI Momentum Studio style", all(t == t.lower() for t in gb["tags"]) and "src-linkedin" in gb["tags"]
          and "fit-a" in gb["tags"] and "sig-commented-my-post" in gb["tags"] and gb["custom_fields"], gb["tags"])
    check("ghl-build: existing pipeline by default, no second Call booked / Won",
          gb["pipeline_mode"] == "existing" and gb["pipeline"]["stages"] == ["New Lead", "Call Booked", "Showed", "Committed", "Paid"]
          and gb["stage_map"]["call-booked"] == "Call Booked" and gb["stage_map"]["won"] == "Paid" and "Won" not in gb["pipeline"]["stages"], gb)
    ok, out = run([py, L, "ghl-build", P, "--pipeline-name", "Install Pipeline", "--stages", "New Lead", "Install Call Booked", "Showed", "Paid"], work)
    gb = json.loads(out)
    check("ghl-build: --stages maps onto the builder's own stage names", gb["pipeline"]["name"] == "Install Pipeline"
          and gb["stage_map"]["call-booked"] == "Install Call Booked" and gb["stage_map"]["proposal"] == "Showed" and gb["stage_map"]["qualified"] == "New Lead", gb)
    ok, out = run([py, L, "ghl-build", P, "--tag-style", "colon"], work)
    check("ghl-build: --tag-style colon", "src:linkedin" in json.loads(out)["tags"] and "fit:a" in json.loads(out)["tags"], out[-300:])
    ok, out = run([py, L, "ghl-build", P, "--pipeline", "separate"], work)
    (work / "ghl-build.json").write_text(out)
    gb = json.loads(out)
    check("ghl-build: --pipeline separate gives the LinkedIn Organic pipeline", gb["pipeline"]["name"] == "LinkedIn Organic" and "Won" in gb["pipeline"]["stages"])
    gp = ROOT / "skills/studio-decision-machine/scripts/ghl_push.py"
    if gp.exists():
        env = {**os.environ, "GHL_API_KEY": "test", "GHL_LOCATION_ID": "loc"}
        ok, out = run([py, gp, "--dry-run", "ghl-build.json"], work, env=env)
        check("ghl_push.py --dry-run reads the LinkedIn build file", ok and "LinkedIn Organic" in out, out[-300:])

    # week counts
    run([py, L, "log-post", P, "--url", "https://www.linkedin.com/feed/update/urn:li:activity:1", "--pillar", "Cash flow", "--format", "carousel", "--date", "2026-10-13"], work)
    run([py, L, "log-comments", P, "12", "--date", "2026-10-13"], work)
    ok, out = run([py, L, "week", P, "--from", "2026-10-12"], work)
    wk = json.loads(out)
    check("week counts posts, comments, invites and DMs", wk["posts"] == 1 and wk["comments"] == 12 and wk["invites"] >= 80 and wk["dms_started"] == 1
          and wk["posts_by_format"] == {"carousel": 1}, json.dumps({k: wk[k] for k in ("posts", "comments", "invites", "dms_started")}))

    # ---- scorecard from a LinkedIn-shaped export ----
    write_xlsx(work / "export.xlsx", {
        "DISCOVERY": [["Overall Performance", "10/12/2026 - 10/18/2026"], ["Impressions", 2000], ["Builders reached", 1110]],
        "ENGAGEMENT": [["Date", "Impressions", "Engagements"], ["10/11/2026", 900, 40], ["10/12/2026", 1200, 55], ["10/13/2026", 800, 30], ["10/19/2026", 999, 9]],
        "TOP POSTS": [["Maximum of 50 posts available to include in this list"], [], ["Post URL", "Post publish date", "Engagements", None, "Post URL", "Post publish date", "Impressions"],
                      ["https://www.linkedin.com/feed/update/urn:li:activity:1", "10/13/2026", 55, None, "https://www.linkedin.com/feed/update/urn:li:activity:2", "10/14/2026", 2100],
                      ["https://www.linkedin.com/feed/update/urn:li:activity:2", "10/14/2026", 30, None, "https://www.linkedin.com/feed/update/urn:li:activity:1", "10/13/2026", 900]],
        "FOLLOWERS": [["Total followers on 10/18/2026:", 1520], [], ["Date", "New followers"], ["10/12/2026", 4], ["10/14/2026", 6], ["10/30/2026", 99]],
    })
    sys.path.insert(0, str(S))
    import li_scorecard  # noqa: E402
    m = li_scorecard.metrics_from_xlsx(work / "export.xlsx", dt.date(2026, 10, 12), dt.date(2026, 10, 19))
    check("scorecard sums the week's daily rows only", m["impressions"] == 2000 and m["engagements"] == 85, m)
    check("scorecard reads followers and builders reached", m["new_followers"] == 10 and m["members_reached"] == 1110, m)
    check("scorecard reads the export's own date range", m["period"] == ["2026-10-12", "2026-10-18"] and m["period_matches"], m)
    tp = {p["url"][-1]: p for p in m["top_posts"]}
    check("scorecard merges TOP POSTS' two tables by post link", tp.get("1", {}).get("engagements") == 55 and tp.get("1", {}).get("impressions") == 900
          and tp.get("2", {}).get("impressions") == 2100 and m["top_posts"][0]["url"].endswith("2"), m["top_posts"])
    (work / "manual.json").write_text(json.dumps({"profile_viewers": 41, "saves": 6, "sends": 2}))
    ok, out = run([py, SC, "week", "--pipeline", P, "--xlsx", "export.xlsx", "--manual", "manual.json", "--from", "2026-10-12", "--out", "cards"], work)
    md = (work / "cards/2026-W42.md").read_text(encoding="utf-8") if ok else ""
    check("weekly scorecard written with inputs, outputs and diagnosis", ok and "## What you did" in md and "## Diagnosis" in md and "2,000" in md, out[-300:])
    check("acceptance is n/a (not 0) when nothing was sent two weeks earlier, and is not diagnosed",
          "| Acceptance (requests sent 2 weeks earlier) | n/a |" in md and "Acceptance under" not in md, md[:1500])
    ok, out = run([py, SC, "week", "--pipeline", P, "--from", "2026-10-26", "--out", "cards44"], work)
    c44 = li_scorecard.li_pipeline.week_counts(json.loads(P.read_text()), dt.date(2026, 10, 26))
    check("two weeks on, the same requests are the cohort and the acceptance problem is named",
          c44["cohort_sent"] >= 80 and c44["acceptance_rate"] < .3
          and any("Acceptance under 30%" in n for n in li_scorecard.problems(c44, None, {}, None)), json.dumps({k: c44[k] for k in ("cohort_sent", "cohort_accepted")}))
    ok, out = run([py, SC, "week", "--pipeline", P, "--from", "2026-10-19", "--out", "cards"], work)
    md2 = (work / "cards/2026-W43.md").read_text(encoding="utf-8") if ok else ""
    check("next week's scorecard shows last week and the trend", ok and "Four-week trend" in md2 and "No LinkedIn export this week" in md2)
    check("four-week trend includes this week", "| 2026-W42 |" in md and "| 2026-W43 |" in md2 and "| 2026-W42 |" in md2, md2[-800:])
    check("scorecard labels: Replies and Real conversations (2+ replies)", "Real conversations (2+ replies)" in md and "Replies (people who replied)" in md)

    behaviour_tests(work, py, L, SC, li_scorecard)
    review_tests(work, py, L, SC, li_scorecard)

    # ---- renderer (optional) ----
    if shutil.which("node"):
        brand = {"name": "Test Advisory", "bg": "#0f1424", "fg": "#f4f6fa", "accent": "#f97316", "muted": "#a9b2c6"}
        (work / "specs").mkdir()
        (work / "specs/banner.json").write_text(json.dumps({"id": "banner", "layout": "banner", "brand": brand,
            "copy": {"promise": "Cash you can count on, for family firms", "proof": "22 years · 140+ owners advised", "cta": "Free diagnostic in Featured"}}))
        (work / "specs/long.json").write_text(json.dumps({"id": "long", "layout": "banner", "brand": brand,
            "copy": {"promise": "word " * 120, "proof": "proof " * 30, "cta": "cta " * 30}}))
        (work / "specs/deck.json").write_text(json.dumps({"id": "deck", "layout": "carousel", "brand": brand, "copy": {"author": "Test · Advisor"},
            "slides": [{"kind": "hook", "title": "Five slides on cash", "sub": "A test deck"}, {"kind": "point", "n": 1, "title": "One", "body": "Body"},
                       {"kind": "list", "title": "List", "items": ["a", "b", "c"]}, {"kind": "quote", "quote": "A quote", "who": "Someone"},
                       {"kind": "cta", "title": "Want it?", "sub": "In Featured"}]}))
        ok, out = run(["node", S / "render_linkedin.mjs", "specs/banner.json", "specs/deck.json", "--out", "renders", "--overlay"], work, ok_codes=(0, 1, 2))
        if "Playwright not found" in out:
            print("SKIP  renderer (Playwright not installed here)")
        else:
            check("renderer: banner passes and writes the safe overlay", (work / "renders/banner.png").exists() and (work / "renders/banner_safe.png").exists()
                  and json.loads((work / "renders/banner.report.json").read_text())["result"] == "PASS", out[-300:])
            pdf = (work / "renders/deck.pdf").read_bytes() if (work / "renders/deck.pdf").exists() else b""
            check("renderer: carousel PDF has one page per slide", len(re.findall(rb"/Type\s*/Page[^s]", pdf)) == 5, out[-300:])
            ok, out = run(["node", S / "render_linkedin.mjs", "banner.json"], work / "specs", ok_codes=(0, 1))
            check("renderer: without --out the first spec is still rendered (into renders/)", (work / "specs/renders/banner.png").exists()
                  and "banner (banner)" in out, out[-300:])
            ok, out = run(["node", S / "render_linkedin.mjs", "specs/long.json", "--out", "renders"], work, ok_codes=(1,))
            check("renderer: copy too long for the banner fails the fit check", ok and "text fits" in out, out[-300:])
            nofont = {**brand, "display_font": "Missing Display", "body_font": "Missing Body",
                      "font_files": {"display": [{"src": "../brand/fonts/nope-700.woff2", "weight": 700}], "body": [{"src": "../brand/fonts/nope.woff2"}]}}
            (work / "specs/nofont.json").write_text(json.dumps({"id": "nofont", "layout": "card", "brand": nofont,
                "copy": {"kicker": "Cash", "headline": "A short headline", "author": "Test · Advisor"}}))
            ok, out = run(["node", S / "render_linkedin.mjs", "specs/nofont.json", "--out", "renders"], work, ok_codes=(1,))
            check("renderer: brand fonts that did not load FAIL the check", ok and "brand fonts loaded" in out and "Missing Display" in out, out[-400:])
            (work / "specs/feat.json").write_text(json.dumps({"id": "feat", "layout": "featured", "brand": {**brand, "muted": "#2a3145"},
                "copy": {"kicker": "Free", "headline": "The cash checklist", "sub": "A long sub-line nobody can read at thumbnail size"}}))
            (work / "specs/card.json").write_text(json.dumps({"id": "card", "layout": "card", "brand": brand,
                "copy": {"kicker": "Cash", "headline": "Most owners check cash monthly. Check it weekly.", "sub": "Three numbers, ten minutes, every Monday.", "author": "Test · Advisor"}}))
            (work / "specs/deck2.json").write_text(json.dumps({"id": "deck2", "layout": "carousel", "brand": brand, "copy": {"author": "Test", "swipe": "Weiter"},
                "slides": [{"kind": "hook", "title": "Hook"}, {"kind": "point", "n": "", "title": "No numeral"}, {"kind": "cta", "title": "End"}]}))
            ok, out = run(["node", S / "render_linkedin.mjs", "specs/feat.json", "specs/card.json", "specs/deck2.json", "--out", "renders"], work, ok_codes=(0, 1))
            fr = json.loads((work / "renders/feat.report.json").read_text()) if (work / "renders/feat.report.json").exists() else {}
            check("renderer: featured is title-only by default (sub left off, with a note)", any("sub-line is left off" in x for x in fr.get("warnings", [])), fr)
            check("renderer: muted colour contrast is checked against the background", any("muted #2a3145" in x and "below 3:1" in x for x in fr.get("warnings", [])), fr)
            cr = json.loads((work / "renders/card.report.json").read_text()) if (work / "renders/card.report.json").exists() else {}
            check("renderer: card with author line inside the fit box passes", cr.get("result") == "PASS", cr)
            dr = json.loads((work / "renders/deck2.report.json").read_text()) if (work / "renders/deck2.report.json").exists() else {}
            check("renderer: carousel with a spec swipe hint and n: \"\" renders", dr.get("result") == "PASS" and len(dr.get("files", [])) == 4, dr)
            light = {"name": "Light", "bg": "#ffffff", "fg": "#111111", "accent": "#f97316", "muted": "#555555"}
            (work / "specs/lowacc.json").write_text(json.dumps({"id": "lowacc", "layout": "card", "brand": light, "alt": "A card",
                "copy": {"kicker": "Cash", "headline": "Check cash weekly", "author": "Test"}}))
            (work / "specs/lowbar.json").write_text(json.dumps({"id": "lowbar", "layout": "card", "brand": light, "alt": "A card",
                "copy": {"headline": "Check cash weekly", "author": "Test"}}))
            (work / "specs/wordy.json").write_text(json.dumps({"id": "wordy", "layout": "card", "brand": brand,
                "copy": {"headline": " ".join(["cash"] * 24), "author": "Test"}}))
            (work / "specs/deck3.json").write_text(json.dumps({"id": "deck3", "layout": "carousel", "brand": brand, "copy": {"author": "Test"},
                "title": "Three cash checks", "alt": "Three slides on weekly cash checks",
                "slides": [{"kind": "hook", "title": "Hook"}, {"kind": "point", "title": "First", "alt": "Point one"},
                           {"kind": "point", "title": "Second"}, {"kind": "cta", "title": "End"}]}))
            (work / "specs/deck4.json").write_text(json.dumps({"id": "deck4", "layout": "carousel", "brand": brand, "copy": {"author": "Test"},
                "slides": [{"kind": "hook", "title": "Hook"}, {"kind": "point", "title": " ".join(["word"] * 22)}, {"kind": "cta", "title": "End"}]}))
            ok, out = run(["node", S / "render_linkedin.mjs", *[f"specs/{x}.json" for x in ("lowacc", "lowbar", "wordy", "deck3", "deck4")],
                           "--out", "renders"], work, ok_codes=(0, 1))
            rep = lambda i: json.loads((work / f"renders/{i}.report.json").read_text()) if (work / f"renders/{i}.report.json").exists() else {}
            la, lb, wd, d3, d4 = (rep(x) for x in ("lowacc", "lowbar", "wordy", "deck3", "deck4"))
            check("renderer: accent below 3:1 FAILs when the accent carries text (kicker)", la.get("result") == "FAIL"
                  and any(c["check"].startswith("accent contrast") and c["result"] == "FAIL" for c in la.get("checks", [])), la)
            check("renderer: accent below 3:1 used only for bars is a warning, not a FAIL", lb.get("result") == "PASS"
                  and any("below 3:1" in x for x in lb.get("warnings", [])), lb)
            check("renderer: point slides are numbered from 1, counting point slides only",
                  [x.get("numeral") for x in d3.get("slides", [])] == [None, 1, 2, None], d3.get("slides"))
            check("renderer: title and alt text are written into the report", d3.get("title") == "Three cash checks"
                  and d3.get("alt") == "Three slides on weekly cash checks" and d3["slides"][1]["alt"] == "Point one"
                  and not any("title" in x or "alt text" in x for x in d3.get("warnings", [])), d3)
            check("renderer: a carousel without title or alt text is warned", any('no "title"' in x for x in d4.get("warnings", []))
                  and any("no alt text" in x for x in d4.get("warnings", [])), d4.get("warnings"))
            check("renderer: a card without alt text is warned", any("no alt text" in x for x in wd.get("warnings", [])), wd.get("warnings"))
            check("renderer: a card headline over 20 words warns", any("card headline is 24 words" in x for x in wd.get("warnings", [])), wd.get("warnings"))
            check("renderer: a slide headline over 20 words warns", any("slide 2: headline is 22 words" in x for x in d4.get("warnings", [])), d4.get("warnings"))
            longtmp = work / ("long-temporary-directory-" + "x" * 60)
            longtmp.mkdir()
            ok, out = run(["node", S / "render_linkedin.mjs", "specs/banner.json", "--out", "renders-longtmp"], work, ok_codes=(0, 1, 2),
                          env={**os.environ, "TMPDIR": str(longtmp)})
            check("renderer: works when TMPDIR is a long path", (work / "renders-longtmp/banner.png").exists(), out[-300:])
            for nm, extra in (("styled", {}), ("plainstyle", {"style": "plain"})):
                (work / f"specs/{nm}.json").write_text(json.dumps({"id": nm, "layout": "card", "brand": brand, "alt": "A card", **extra,
                    "copy": {"kicker": "For owners", "headline": "Production is *not* profit.", "sub": "Know your overhead.", "author": "Test Person"}}))
            ok, out = run(["node", S / "render_linkedin.mjs", "specs/styled.json", "specs/plainstyle.json", "--out", "renders"], work, ok_codes=(0, 1))
            sr, pr2 = rep("styled"), rep("plainstyle")
            check("renderer: the default card style passes every check, and marked words count as accent text", sr.get("result") == "PASS"
                  and any("headline emphasis" in c["check"] for c in sr.get("checks", [])) and (work / "renders/styled.png").stat().st_size > 20000, sr)
            check("renderer: the plain style is still there, and the marks are dropped, not printed", pr2.get("result") == "PASS"
                  and not any("headline emphasis" in c["check"] for c in pr2.get("checks", [])), pr2)
            rsrc = (S / "render_linkedin.mjs").read_text()
            check("renderer: no decoration is drawn: no glow, gradient, pill, badge or ring", not re.search(r"radial-gradient|linear-gradient|background-clip:text|\\.pill|\\.badge|function decor", rsrc)
                  and "they are what makes an image look machine-made" in rsrc)
            # the brand comes from the builder's locked kit
            kd = work / "Design/System"; kd.mkdir(parents=True, exist_ok=True)
            (work / "Design/Brand/logo").mkdir(parents=True, exist_ok=True)
            for nm, fill in (("wordmark", "#16211c"), ("wordmark-on-dark", "#ffffff"), ("mark", "#b3261e"), ("mark-on-dark", "#e0483f")):
                (work / f"Design/Brand/logo/{nm}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {"100 100" if "mark" == nm[:4] and "word" not in nm else "400 100"}"><rect width="100%" height="100%" fill="{fill}"/></svg>')
            (kd / "tokens.json").write_text(json.dumps({"schema": "studio-design/1", "name": "Test brand", "version": 1, "radius_px": 2,
                "color": {"bg": "#ffffff", "surface": "#f4f5f3", "ink": "#16211c", "muted": "#56605b", "accent": "#b3261e", "accent_ink": "#ffffff", "line": "#d5d9d6"},
                "font": {"head": {"family": "Georgia", "weight": 700}, "body": {"family": "Arial"}},
                "brand": {"name": "Test Co", "source": "created", "palette": [], "font_files": {"head": [], "body": []},
                          "reverse": {"bg": "#16211c", "surface": "#232d28", "ink": "#ffffff", "muted": "#b0b6b3", "accent": "#e0483f", "accent_ink": "#16211c", "line": "#3c4641"},
                          "logo": {"kind": "wordmark", "on_light": "../Brand/logo/wordmark.svg", "on_dark": "../Brand/logo/wordmark-on-dark.svg",
                                   "mark_on_light": "../Brand/logo/mark.svg", "mark_on_dark": "../Brand/logo/mark-on-dark.svg"}}}))
            for nm, extra in (("kitcard", {}), ("kitrev", {"ground": "reverse"}), ("kitgone", {"brand": "../Design/System/nope.json"})):
                (work / f"specs/{nm}.json").write_text(json.dumps({"id": nm, "layout": "card", "brand": "../Design/System/tokens.json", "alt": "A card",
                    "copy": {"headline": "Production is *not* profit.", "author": "Test Person"}, **extra}))
            ok, out = run(["node", S / "render_linkedin.mjs", "specs/kitcard.json", "specs/kitrev.json", "--out", "renders"], work, ok_codes=(0, 1))
            kc, kr = rep("kitcard"), rep("kitrev")
            fonts_only = lambda r: all("brand fonts loaded" in c["check"] for c in r.get("checks", []) if c["result"] == "FAIL")  # noqa: E731
            check("renderer: a spec that names the brand kit takes its colours and logo from it", str(kc.get("brand_kit", "")).endswith("tokens.json")
                  and fonts_only(kc) and not any("no brand kit" in x for x in kc.get("warnings", [])) and (work / "renders/kitcard.png").exists(), kc)
            check("renderer: the reverse ground uses the kit's reverse colours and passes contrast", fonts_only(kr)
                  and any(c["check"].startswith("text contrast") and c["result"] == "pass" and c["detail"] > 10 for c in kr.get("checks", [])), kr)
            check("renderer: a spec with a typed-in brand is told there is no brand kit", any("no brand kit" in x for x in sr.get("warnings", [])), sr.get("warnings"))
            ok, out = run(["node", S / "render_linkedin.mjs", "specs/kitgone.json", "--out", "renders"], work, ok_codes=(1, 2))
            check("renderer: a missing brand kit is refused with the reason", "brand kit not found" in out, out[-300:])
            ks = (SK / "SKILL.md").read_text() + (SK / "references/daily-post.md").read_text()
            check("skill: every image takes its look from the brand kit, and decoration is ruled out", "Design/System/tokens.json" in ks
                  and "set up my brand kit" in ks and "machine-made" in ks and "soft glow" not in ks and "in a pill" not in ks)

    # ---- the Prospector: searches, fit, opening lines, the conversation one question at a time ----
    import subprocess as _sp, tempfile as _tf
    LP = SK / "scripts/li_prospect.py"
    lp = lambda *a: (lambda r: (r.returncode, r.stdout + r.stderr))(_sp.run([sys.executable, str(LP), *map(str, a)], capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}))  # noqa: E731
    with _tf.TemporaryDirectory() as _t:
        _t = Path(_t)
        plan = _t / "plan.json"
        plan.write_text(json.dumps({"titles": ["Practice owner", "Owner dentist"], "keywords": ["dental"], "exclude": ["student"], "locations": ["Colorado"], "problem_words": ["dental overhead"]}))
        code, out = lp("searches", plan)
        check("prospector: the searches are written for the builder to run, own network first", code == 0 and out.index("YOUR OWN NETWORK FIRST") < out.index("LINKEDIN SEARCH")
              and '("Practice owner" OR "Owner dentist") AND dental NOT student' in out and "Nothing here searches for you." in out and '"dental overhead"' in out, out[:400])
        (_t / "bad.json").write_text(json.dumps({"titles": []}))
        check("prospector: a plan with no titles or no narrowing word is refused", lp("searches", _t / "bad.json")[0] == 1)
        conn = _t / "Connections.csv"
        conn.write_text("Notes:\n\nFirst Name,Last Name,URL,Email Address,Company,Position,Connected On\nDana,Ruiz,https://www.linkedin.com/in/danaruiz,,Ruiz Dental,Practice Owner,01 Mar 2024\n"
                        "Sam,Lee,https://www.linkedin.com/in/samlee,,State U,Dental student,02 Mar 2024\nKit,Poe,https://www.linkedin.com/in/kitpoe,,Acme,Plumber,03 Mar 2024\n")
        code, out = lp("network", plan, conn)
        check("prospector: the builder's own connections who match are listed first, exclusions left out, nothing saved", code == 0 and "Dana Ruiz" in out and "Sam Lee" not in out and "Kit Poe" not in out
              and "Nothing is saved from this list." in out and len(list(_t.iterdir())) == 3)
        HOOK = "Posted on Nov 18 about hiring a second hygienist"
        good = "Hi Dana, saw your post about hiring a second hygienist. Is that to open more chair time, or to take pressure off the one you have?"
        check("opener: an honest line about what was noticed, with one question, passes", lp("opener", "--kind", "DM", "--hook", HOOK, "--text", good)[0] == 0)
        code, out = lp("opener", "--kind", "DM", "--hook", HOOK, "--text", "Hi Dana, I love your profile! I help dentists save 30% on overhead. Book a call: example.com")
        check("opener: a pitch, a link, flattery, an invented number and no question are all refused", code == 1 and all(x in out for x in ("pitches", "carries a link", "opens like every other message", "30%", "0 questions", "does not mention what the builder noticed")), out)
        check("opener: a connection note over 200 characters is refused on a free account and allowed on Premium",
              lp("opener", "--kind", "C2", "--hook", HOOK, "--text", "Dana, your post on hiring a second hygienist stuck with me. " + "x" * 160)[0] == 1
              and lp("opener", "--kind", "C2", "--hook", HOOK, "--premium", "--text", "Dana, your post on hiring a second hygienist stuck with me. " + "x" * 160)[0] == 0)
        check("opener: with nothing noticed there is no opener, only a blank request", "send a blank request" in lp("opener", "--kind", "C2", "--text", "Hi Dana, would love to connect?")[1])
        P = lambda **k: {"name": "Dana Ruiz", "url": "https://www.linkedin.com/in/danaruiz", "role": "Owner", "company": "Ruiz Dental", "fit": "A", "why": ["Owner of a dental practice"],  # noqa: E731
                         "connected": True, "hook": {"kind": "post", "note": HOOK, "link": "https://www.linkedin.com/posts/x"}, "opener": {"kind": "DM", "text": good}, **k}
        pf = _t / "prospects.json"
        def pc(ps, *extra):
            pf.write_text(json.dumps({"prospects": ps}))
            return lp("check", pf, *extra)
        check("check: a prospect with a visible reason to fit and an honest opener passes", pc([P()])[0] == 0)
        check("check: a fit that rests on nothing the profile shows is refused", "does not rest on their role, company or what you noticed" in pc([P(why=["Seems like a great person to know"])])[1])
        check("check: a first message to someone not connected is refused", "can only go to someone already connected" in pc([P(connected=False)])[1]
              and pc([P(connected=False, opener={"kind": "DM", "text": good, "after_accept": True})])[0] == 0)
        check("check: nothing noticed means a blank request and no opener", "nothing to personalize" in pc([P(hook={"kind": "none"})])[1] and pc([P(hook={"kind": "none"}, opener=None)])[0] == 0)
        check("check: a post hook needs its link, and copied profile text is refused as a hook", "needs the link" in pc([P(hook={"kind": "post", "note": HOOK})])[1]
              and "not copied profile text" in pc([P(hook={"kind": "about", "note": "hygienist " + "x" * 220})])[1])
        check("check: more than twenty at a time is refused", "at most 20 at a time" in pc([P(url=f"https://www.linkedin.com/in/p{i}") for i in range(21)])[1])
        pc([P()])
        code, out = lp("handoff", pf)
        check("handoff: prints the pipeline line for each person, and sends nothing", code == 0 and "li_pipeline.py add --name-file linkedin/inbox/p1-name.txt" in out and "linkedin/inbox/p1-name.txt: Dana Ruiz" in out and "--signal sig:posted-problem --fit A --connected" in out and "Nothing is sent" in out)
        code, out = lp("next", "--stage", "problem")
        check("next: each stage says what the message is for and forbids naming the problem for them", code == 0 and "Do not name the problem for them" in out and "One question." in out and "move to: cost" in out)
        check("next: an invitation before two real exchanges is held back", "WAIT" in lp("next", "--stage", "invite", "--exchanges", "1")[1] and "WAIT" not in lp("next", "--stage", "invite", "--exchanges", "2")[1])
        check("next: two follow-ups then stop, and a no is final", "then stop" in out and "never message them again" in out)
        check("say: one honest question passes", lp("say", "--stage", "situation", "--text", "Makes sense. How are you handling the books at the moment?")[0] == 0)
        code, out = lp("say", "--stage", "problem", "--text", "You need a proper bookkeeper. I help practices like yours and it is only $1,450. Want to book a call? Does Tuesday work?")
        check("say: a pitch, a price, two questions and telling them their problem are refused before the invitation", code == 1 and all(x in out for x in ("2 questions", "pitches", "price or a figure", "tells them what their problem is")), out)
        check("say: if they asked what the builder does, saying so is allowed", lp("say", "--stage", "situation", "--they-asked", "--text", "I work with dental practices on their monthly books. How are you handling yours at the moment?")[0] == 0)
        inv = "It sounds like month end keeps slipping. That is the kind of thing I work on. Would a short call to map your options be useful? If not, no problem at all."
        check("say: the invitation needs two exchanges, an easy no, and no link", lp("say", "--stage", "invite", "--exchanges", "2", "--text", inv)[0] == 0
              and "after 1 real exchange" in lp("say", "--stage", "invite", "--exchanges", "1", "--text", inv)[1]
              and "no easy way to say no" in lp("say", "--stage", "invite", "--exchanges", "3", "--text", "It sounds like month end keeps slipping. Would a short call be useful?")[1])
        # ---- from the trial run ----------------------------------------------------------------------
        H2 = "commented that he has no idea what his overhead actually is"
        op2 = lambda t: lp("opener", "--kind", "DM", "--hook", H2, "--text", t)[1]  # noqa: E731
        check("opener: a promise is refused with or without a number", "promises a result" in op2("Hi Marcus, I can cut your overhead by ten percent. Is that worth a look?")
              and "promises a result" in op2("Marcus, we get overhead under control fast for practices. Is that of interest?"))
        check("opener: a soft pitch is still a pitch", "pitches" in op2("Marcus, saw your overhead comment. Open to a quick chat?"))
        check("opener: a problem they did not state is not assumed", "assumes a problem they did not state" in op2("Marcus, I saw your overhead comment and that you are struggling with messy books. What is going on?"))
        check("say: ordinary words like 'calendar' and 'limited' are not a pitch", lp("say", "--stage", "situation", "--text", "Lease signed and opening in March on the calendar, with limited help. Who is carrying most of it at the moment?")[0] == 0)
        bfn = _t / "BF.md"
        bfn.write_text("- **Never claim or promise:** Any tax savings figure, and anything that sounds like tax advice\n- **Retired lines** (x): “Featured in Dental Monthly”\n")
        check("say: what the builder refuses to claim is refused when the Studio File is given", "refuses to say" in lp("say", "--stage", "situation", "--business-file", bfn, "--text", "Most owners find tax savings once the books are clean. How are yours looked after today?")[1])
        code, out = lp("next", "--stage", "booked")
        check("next: after a yes there is a booked stage where the link and the real price are allowed", code == 0 and "They said yes." in out and "link and the price are allowed now" in out
              and lp("say", "--stage", "booked", "--text", "Glad it would help. It is $1,450 a month plus a one-time $2,000 setup. Would Tuesday at 10 or Thursday at 2 suit you?")[0] == 0
              and "promises a result" in lp("say", "--stage", "booked", "--text", "Great, we can cut your overhead. Tuesday at 10?")[1])
        pc([P(), P(name="Derek Shaw", url="https://www.linkedin.com/in/derekshaw", role="Associate Dentist", company="Aspen Smiles", fit="C", why=["Associate dentist at a large group"], hook={"kind": "none"}, opener=None)])
        code, out = lp("handoff", pf)
        check("handoff: a poor fit is left out and said so; the pipeline setup is named", "Left out, a poor fit (C): Derek Shaw" in out and "--name \"Derek Shaw\"" not in out and "li_pipeline.py settings" in out)
        plan.write_text(json.dumps({"titles": ["Owner"], "keywords": ["dental"], "partners": ["cpa"]}))
        conn.write_text("First Name,Last Name,URL,Email Address,Company,Position,Connected On\nGreg,Hall,https://www.linkedin.com/in/greghall,,Hall Plumbing,Owner,01 May 2021\n"
                        "Priya,Nair,https://www.linkedin.com/in/priyanair,,Nair Family Dental,Owner Dentist,12 Jan 2023\nTom,Becker,https://www.linkedin.com/in/tombecker,,Becker CPA Group,Partner,03 Mar 2022\n")
        code, out = lp("network", plan, conn)
        check("network: a bare 'Owner' does not match a plumber, and people who could refer are listed apart", "Priya Nair" in out and "Greg Hall" not in out and "could refer you" in out and "Tom Becker" in out.split("match")[0], out)
        plan.write_text(json.dumps({"titles": ["Practice owner"], "keywords": ["dental"], "problem_words": ["what I actually took home at the end of the year"]}))
        check("searches: a whole sentence as a search phrase is refused", "too long to search for" in lp("searches", plan)[1])

        # ---- comment first, the reply playbook, the pre-call brief, the daily page -------------------
        POST = "She is opening a second location in Fort Collins in March"
        cgood = "Opening a second location changes the books more than most people expect. The part that surprises owners is seeing each location on its own. Are you planning to track them separately from day one?"
        check("comment: a specific idea about the post, with no pitch, passes", lp("comment", "--post", POST, "--text", cgood)[0] == 0)
        code, out = lp("comment", "--post", POST, "--text", "Great post! My clients saved 30% doing this. DM me and I will show you how.")
        check("comment: praise, a pitch, a client result and missing the post are refused", code == 1 and all(x in out for x in ("opens with praise", "pitches or asks them to get in touch", "claims a client result", "does not pick up anything the post says")), out)
        kinds = {"Not interested, please don't message me again.": "stop", "Yes that would help. What do you charge?": "price", "What is this about? Are you selling something?": "what_do_you_do",
                 "Can you send me some info?": "send_info", "We already have a bookkeeper.": "have_someone", "Not right now, maybe next quarter.": "not_now",
                 "Sorry, do I know you?": "who_are_you", "You should talk to my office manager.": "referred_on"}
        got = {t: lp("reply", "--text", t)[1] for t in kinds}
        check("reply: each kind of reply is recognised", all(f"KIND   {k}" in got[t] for t, k in kinds.items()), {t: got[t].splitlines()[0] for t in kinds})
        check("reply: a no is final, and the price is answered straight", "li_pipeline.py forget" in got["Not interested, please don't message me again."] and "Never ask why" in got["Not interested, please don't message me again."]
              and "Never dodge it" in got["Yes that would help. What do you charge?"] and "never quote a number the builder has not confirmed" in got["Yes that would help. What do you charge?"])
        check("reply: a real answer is read first, not skipped past", "KIND   an answer" in lp("reply", "--text", "Honestly the books. My office manager does them at night.")[1])
        check("say: a price is allowed only when they asked for it", lp("say", "--stage", "invite", "--exchanges", "3", "--they-asked", "--text", "It is $1,450 a month. Would a short call to see if it fits be useful? If not, no problem at all.")[0] == 0
              and "price or a figure" in lp("say", "--stage", "want", "--text", "It is $1,450 a month. Does that work?")[1])
        cv = _t / "conv.json"
        cv.write_text(json.dumps({"name": "Priya Nair", "role": "Owner Dentist", "company": "Nair Family Dental", "hook": "Opening a second location", "call": "2026-12-02 10:00", "messages": [
            {"from": "me", "stage": "open", "text": "Is the bigger job the build-out or the team?"}, {"from": "them", "text": "Lease is signed, opening in March. It's a lot."},
            {"from": "me", "stage": "problem", "text": "What is the part you would change?"}, {"from": "them", "text": "Honestly the books. My office manager does them at night."},
            {"from": "me", "stage": "invite", "text": "Would a short call be useful? If not, no problem."}, {"from": "them", "text": "Yes, that would help. What do you charge?"}]}))
        code, out = lp("brief", cv)
        check("brief: their own words, word for word, under what they were asked about", code == 0 and "# Before your call with Priya Nair" in out and "> “Honestly the books. My office manager does them at night.”" in out
              and out.index("## What is not working") < out.index("## What they said about a call"))
        check("brief: what they asked, what is not covered yet, and that it is private", "What do you charge?" in out.split("## What they asked you")[1] and "## Not covered yet" in out and "What it is costing them" in out.split("## Not covered yet")[1]
              and "not for a post or a page" in out and "do not assume" in out)
        cv.write_text(json.dumps({"name": "X", "messages": [{"from": "me", "stage": "open", "text": "Hi?"}]}))
        check("brief: nothing is written until they have said something", lp("brief", cv)[0] == 2)
        LT = SK / "scripts/li_today.py"
        lt = lambda *a: (lambda r: (r.returncode, r.stdout + r.stderr))(_sp.run([sys.executable, str(LT), *map(str, a)], capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}))  # noqa: E731
        IT = lambda **k: {"name": "Dana Ruiz", "url": "https://www.linkedin.com/in/danaruiz", "role": "Owner", "company": "Ruiz Dental", "do": "message", "stage": "open", "why": HOOK, "text": good, **k}  # noqa: E731
        tj, th = _t / "today.json", _t / "Today.html"
        def tb(items, *extra):
            tj.write_text(json.dumps({"date": "2026-11-24", "items": items}))
            return lt("build", tj, th, *extra)
        code, out = tb([IT(), IT(name="Hannah <Cole>", url="https://www.linkedin.com/in/hannahcole", do="request", text="", why="")])
        page = th.read_text() if th.exists() else ""
        check("today: one self-contained page, a card per person, with a button to open and the words to copy", code == 0 and page.startswith("<!doctype html>") and page.count('data-do="') == 2
              and 'href="https://www.linkedin.com/in/danaruiz"' in page and "Copy the words" in page and "Hannah &lt;Cole&gt;" in page and "@import" not in page and "<script src" not in page, out)
        check("today: says the builder does every step, and promises nothing", "You do every step yourself" in page and "It sends nothing and opens nothing by itself" in page and "nothing on it promises replies, calls or clients" in page
              and "\u2014" not in page and "\u2013" not in page)
        check("today: the blocks at the top are the day's work in order, each leading to its own card, and nothing on the page is a leftover of the old look", re.findall(r'data-for="(c\d+)"', page) == ["c1", "c2"] == re.findall(r'<article class="pc job[^"]*" id="(c\d+)"', page)
              and "Two people today." in page and "eyebrow" not in page and "--gold2" not in page)
        th.unlink()
        code, out = tb([IT(text="Hi Dana, I help dentists like you. Book a call: example.com")])
        check("today: the page will not build while a line would be refused", code == 1 and "pitches" in out and not th.exists(), out)
        check("today: more than twenty requests in a day is refused", "connection requests in one day" in tb([IT(name=f"P{i}", url=f"https://www.linkedin.com/in/p{i}", do="request", text="", why="") for i in range(21)])[1])
        check("today: 'just following up' is refused as a follow-up", "adds nothing" in tb([IT(do="follow-up", text="Just following up on my last message, any thoughts?")])[1])
        pipe = _t / "pipeline.json"
        _sp.run([sys.executable, str(SK / "scripts/li_pipeline.py"), "settings", str(pipe)], capture_output=True, text=True)
        _sp.run([sys.executable, str(SK / "scripts/li_pipeline.py"), "add", str(pipe), "--name", "Dana Ruiz", "--url", "https://www.linkedin.com/in/danaruiz", "--signal", "sig:fit", "--fit", "A"], capture_output=True, text=True)
        _sp.run([sys.executable, str(SK / "scripts/li_pipeline.py"), "forget", str(pipe), "1"], capture_output=True, text=True)
        check("today: someone who asked not to be contacted cannot appear on the page", "asked not to be contacted" in tb([IT()], "--pipeline", pipe)[1])
        # ---- today's post on the daily page ------------------------------------------------------------
        (_t / "renders").mkdir()
        (_t / "renders/post.png").write_bytes(b"\x89PNG\r\n")
        BODY = ("Production is not profit.\n\nFor nine years I ran the office of a three-chair dental practice. Every month we celebrated the production number, and nobody could tell me what we kept. "
                "The books were done at night by whoever had the energy, and the number that mattered was never on the page.\n\nWhat is your overhead, as a share of what you collect? Not a guess. The number. "
                "If you cannot say it, you are making hiring decisions on how busy the practice feels.\n\nWhat number do you look at first when the month ends?")
        PO = lambda **k: {"do": "post", "name": "Today's post", "url": "https://www.linkedin.com/feed/", "based_on": "Her own rule from nine years as an office manager", "own_numbers": True,  # noqa: E731
                          "text": BODY, "image": "renders/post.png", "alt": "A card reading: Production is not profit.", **k}
        code, out = tb([PO(), IT()])
        page = th.read_text() if th.exists() else ""
        check("post: today's post is the first card, with the words, the picture, the alt text and how to publish it", code == 0 and "Today's post</h2>" in page and page.index("Today's post</h2>") < page.index("Dana Ruiz</h2>"), out)
        check("post: copy buttons for the post and the alt text, a link to save the picture, and it is marked a draft", all(x in page for x in ("Copy the post", "Copy the alt text", "Save the image", 'src="renders/post.png"', "This is a draft", "One post and one person today.")))
        check("post: it says what the post is built on, and the builder publishes it", "Built on: Her own rule" in page and "Open LinkedIn, press Start a post" in page)
        pr = lambda **k: tb([PO(**k)])[1]  # noqa: E731
        check("post: a post with no basis in the builder's own material is refused", "say what it is built on" in pr(based_on=""))
        check("post: a figure needs its source, unless every figure is the builder's own", "carries a figure with no source" in pr(own_numbers=False, text=BODY + " A study found 71% of practices do not know it.")
              and tb([PO(own_numbers=False, text=BODY + " A study found 71% of practices do not know it.", source={"title": "ADA survey 2026", "url": "https://example.org/survey"})])[0] == 0)
        check("post: a source needs its title and full link", "needs its title and its full https link" in pr(source={"title": "A study", "url": "example.org"}))
        check("post: engagement bait, machine-sounding filler and a promised result are refused", "engagement bait" in pr(text=BODY + " Comment YES and I will send it.")
              and "reads as machine-written" in pr(text="In today's fast-paced world, " + BODY) and "promises a result" in pr(text=BODY + " I can cut your overhead."))
        check("post: too short, a missing picture and a picture with no alt text are refused", "characters" in pr(text="Short post.") and "image file is not there" in pr(image="renders/none.png") and "needs alt text" in pr(alt=""))
        check("post: one post a day", "more than one post in a day" in tb([PO(), PO()])[1])
        tb([PO(ai_image=True)])
        check("post: an AI-made picture is said to be one, and the label is to be left on", "This image was made with AI" in th.read_text() and "do not remove the label" in th.read_text())
        check("post: a post with no picture is fine", tb([{k: v for k, v in PO().items() if k not in ("image", "alt")}])[0] == 0)
        pjq = lambda *a: json.loads(_sp.run([sys.executable, str(SK / "scripts/li_pipeline.py"), *map(str, a)], capture_output=True, text=True).stdout or "{}")  # noqa: E731
        p2 = _t / "p2.json"
        pjq("settings", p2)
        check("cadence: three posts a week by default, on Tuesday to Thursday", pjq("today", p2, "--date", "2026-11-24")["post_today"] is True and pjq("today", p2, "--date", "2026-11-23")["post_today"] is False)
        pjq("settings", p2, "--posts-per-week", "7")
        check("cadence: the builder can choose seven, and a posted day is not asked for again", pjq("today", p2, "--date", "2026-11-22")["post_today"] is True)
    dref = (SK / "references/daily-post.md").read_text()
    check("daily post: research is the hook, the builder's own material is the post", "Research finds the hook. It never supplies the substance" in dref and "A figure needs its source or it is the builder's own." in dref
          and "Three is the default, and say why." in dref and "a thin post is worse than no post" in dref)
    check("daily post: an AI picture is optional, labelled, and never of a real person", "An AI-made picture is optional" in dref and "never a picture of a real person" in dref and "never remove the label" in dref
          and "No stock photos." in dref and "Nothing here posts or schedules." in dref and "\u2014" not in dref and "\u2013" not in dref)
    check("skill: today's post is a mode, and the image toolkit is carried", "write today's LinkedIn post" in (SK / "SKILL.md").read_text().split("---")[1] and "**Today's post**" in (SK / "SKILL.md").read_text() and (SK / "scripts/gen.py").is_file() and (SK / "scripts/ledger.py").is_file())
    tsrc = (SK / "scripts/li_today.py").read_text()
    check("today: standard library only, never online", not re.search(r"^\s*(import|from)\s+(requests|urllib|socket|http|subprocess|selenium|playwright)", tsrc, re.M))
    lsrc = LP.read_text()
    check("prospector: standard library only, never online, writes nothing", not re.search(r"^\s*(import|from)\s+(requests|urllib|socket|http|subprocess|selenium|playwright)", lsrc, re.M) and "write_text" not in lsrc and "open(" not in lsrc)
    pref = (SK / "references/prospector.md").read_text()
    lsk = (SK / "SKILL.md").read_text()
    check("prospector: it never searches, reads or sends on LinkedIn, and says why", "It does not search LinkedIn, read search results, or read profiles through a browser" in pref and "no \"at human speed\" exception" in pref
          and "This includes reading." in (SK / "references/account-safety.md").read_text())
    check("prospector: the opener is about them, from one real thing, and never a pitch", "It says nothing about what the builder sells." in pref and "Never invent something to personalize." in pref)
    check("prospector: the conversation is one question at a time and promises nothing", "**One question.**" in pref and "Never name the problem for them." in pref and "nothing here promises replies, calls or clients" in pref
          and "\u2014" not in pref and "\u2013" not in pref and "NEPQ" not in pref and "NEPQ" not in lsrc)
    check("skill: the Prospector is a mode with its own phrases", "find me leads on LinkedIn" in lsk.split("---")[1] and "**Prospector**" in lsk and "sig:fit" in lsk)

    # ---- words someone wrote go in a file, never inside a shell command ----
    fw = work / "files"; fw.mkdir()
    nasty = 'How much is it? $(touch PWNED) `touch PWNED2` "quoted" it\'s $500 or $1,000?'
    (fw / "msg.txt").write_text(nasty + "\n", encoding="utf-8")
    ok, out = run([py, LP, "reply", "--text-file", "msg.txt"], fw)
    check("prospector: reply --text-file reads the words from a file and runs nothing", ok and "KIND   price" in out
          and not (fw / "PWNED").exists() and not (fw / "PWNED2").exists(), out[-300:])
    p = subprocess.run([py, str(LP), "reply", "--text-file", "-"], cwd=fw, input="Not right now, maybe next quarter.", capture_output=True, text=True)
    check("prospector: --text-file - reads standard input", p.returncode == 0 and "KIND   not_now" in p.stdout, p.stdout[-300:])
    ok, out = run([py, LP, "reply", "--text", "x", "--text-file", "msg.txt"], fw, ok_codes=(2,))
    check("prospector: --text and --text-file together are refused", ok and "not both" in out, out[-300:])
    (fw / "post.txt").write_text("Hiring a second hygienist took us four months this year.", encoding="utf-8")
    (fw / "c.txt").write_text("Four months for a hygienist matches what I hear. The practices that hire fastest start before they are desperate.", encoding="utf-8")
    ok1, out1 = run([py, LP, "comment", "--post-file", "post.txt", "--text-file", "c.txt"], fw, ok_codes=(0, 1))
    ok2, out2 = run([py, LP, "comment", "--post", (fw / "post.txt").read_text(), "--text", (fw / "c.txt").read_text()], fw, ok_codes=(0, 1))
    check("prospector: comment --post-file/--text-file gives the same result as the inline options", ok1 and out1 == out2, out1[-300:])
    (fw / "d.txt").write_text("Dana, saw your post on the second hygienist. How long has the search been running?", encoding="utf-8")
    ok1, out1 = run([py, LP, "say", "--stage", "open", "--text-file", "d.txt"], fw, ok_codes=(0, 1))
    ok2, out2 = run([py, LP, "say", "--stage", "open", "--text", (fw / "d.txt").read_text()], fw, ok_codes=(0, 1))
    check("prospector: say --text-file matches say --text", ok1 and out1 == out2, out1[-300:])
    ok1, out1 = run([py, LP, "opener", "--kind", "DM", "--hook-file", "post.txt", "--text-file", "d.txt"], fw, ok_codes=(0, 1))
    ok2, out2 = run([py, LP, "opener", "--kind", "DM", "--hook", (fw / "post.txt").read_text(), "--text", (fw / "d.txt").read_text()], fw, ok_codes=(0, 1))
    check("prospector: opener --hook-file/--text-file match the inline options", ok1 and out1 == out2, out1[-300:])
    FP = fw / "pipeline.json"
    run([py, L, "settings", FP, "--date", "2026-10-01"], fw)
    run([py, L, "add", FP, "--name", "Dana", "--url", "https://www.linkedin.com/in/dana", "--signal", "sig:event", "--connected", "--date", "2026-10-02"], fw)
    (fw / "note.txt").write_text("Met at the $500 dinner; ask about `scheduling` $(date)", encoding="utf-8")
    ok, out = run([py, L, "touch", FP, "1", "--template", "D1", "--text-file", "msg.txt", "--note-file", "note.txt", "--date", "2026-10-03"], fw)
    rec = json.loads(FP.read_text())["people"][0] if FP.exists() else {}
    check("pipeline: touch --text-file and --note-file store the words byte for byte and run nothing",
          ok and rec.get("touches", [{}])[-1].get("chars") == len(nasty) and rec.get("notes") == [(fw / "note.txt").read_text()]
          and not (fw / "PWNED").exists(), out[-300:])
    ok, out = run([py, L, "move", FP, "1", "qualified", "--note", "a", "--note-file", "note.txt"], fw, ok_codes=(2,))
    check("pipeline: --note and --note-file together are refused", ok and "not both" in out, out[-300:])
    long = fw / "long.txt"; long.write_text("x" * 250, encoding="utf-8")
    run([py, L, "add", FP, "--name", "Lee", "--url", "https://www.linkedin.com/in/lee", "--signal", "sig:event", "--date", "2026-10-02"], fw)
    ok, out = run([py, L, "touch", FP, "2", "--template", "C2", "--text-file", "long.txt"], fw, ok_codes=(2,))
    check("pipeline: a --text-file goes through the same length check", ok and "connection note is 250 characters" in out, out[-300:])
    hp = fw / "prospects.json"
    hp.write_text(json.dumps({"prospects": [{"name": "Dana Ruiz", "url": "https://www.linkedin.com/in/danaruiz", "role": "Owner", "company": "Ruiz Dental",
        "fit": "A", "why": ["Owner of a two-location dental practice"], "connected": True,
        "hook": {"kind": "post", "note": "Posted about a $5,000 `chair` $(whoami)", "link": "https://www.linkedin.com/posts/x"},
        "opener": {"kind": "DM", "text": "Dana, your post on the $5,000 chair caught my eye. How did the team take it?"}}]}))
    ok, out = run([py, LP, "handoff", hp], fw, ok_codes=(0, 2))
    check("prospector: handoff lines pass every word through a file (name, role, company, note), never inline",
          "--note-file linkedin/inbox/p1-note.txt" in out and "linkedin/inbox/p1-note.txt: Posted about a $5,000 `chair` $(whoami)" in out
          and "--role-file linkedin/inbox/p1-role.txt" in out and "--company-file linkedin/inbox/p1-company.txt" in out
          and not re.search(r"--(?:name|role|company|note) ", out), out[-400:])
    # the printed line, run in bash after writing the files, stores the words exactly and runs nothing
    (fw / "linkedin/inbox").mkdir(parents=True, exist_ok=True)
    for ln in out.splitlines():
        m = re.match(r"\s+(linkedin/inbox/p1-\w+\.txt): (.*)$", ln)
        if m:
            (fw / m.group(1)).write_text(m.group(2), encoding="utf-8")
    cmd = next((ln.strip() for ln in out.splitlines() if ln.strip().startswith("li_pipeline.py add")), "")
    HP = fw / "handoff-pipeline.json"
    run([py, L, "settings", HP, "--date", "2026-10-01"], fw)
    r = subprocess.run(["bash", "-c", f"{shlex.quote(py)} {shlex.quote(str(L))} " + cmd.replace("li_pipeline.py add", f"add {shlex.quote(str(HP))}", 1)
                        + " --date 2026-10-02"], cwd=fw, capture_output=True, text=True)
    rec = json.loads(HP.read_text())["people"][0] if HP.exists() and json.loads(HP.read_text())["people"] else {}
    check("pipeline: add --name-file/--role-file/--company-file/--note-file store the handoff's words exactly",
          r.returncode == 0 and rec.get("name") == "Dana Ruiz" and rec.get("role") == "Owner" and rec.get("company") == "Ruiz Dental"
          and rec.get("notes") == ["Posted about a $5,000 `chair` $(whoami)"] and not (fw / "whoami").exists(), r.stdout + r.stderr)
    # QA R-A D1 and D5: a words file is never .env, a key file, outside the folder, or full of control characters
    (fw / ".env").write_text("GHL_TOKEN=pit-FAKE-SECRET-123\n", encoding="utf-8")
    (fw / "my-api-key.txt").write_text("sk-FAKE-KEY\n", encoding="utf-8")
    (fw / "inbox-link.txt").symlink_to(fw / ".env")
    outside = work / "outside.txt"; outside.write_text("words from elsewhere", encoding="utf-8")
    (fw / "nul.txt").write_bytes(b"abc\x00def")
    for f, what in ((".env", ".env"), ("my-api-key.txt", "a file named like a key"), ("inbox-link.txt", "a symlink to .env"), (str(outside), "a file outside the folder")):
        ok1, out1 = run([py, L, "reply", FP, "1", "--note-file", f], fw, ok_codes=(2,))
        ok2, out2 = run([py, LP, "reply", "--text-file", f], fw, ok_codes=(2,))
        ok3, out3 = run([py, L, "add", FP, "--name-file", f, "--url", "https://www.linkedin.com/in/zed", "--signal", "sig:event"], fw, ok_codes=(2,))
        check(f"D1: li_pipeline and li_prospect refuse {what} as a words file, with REFUSED and NEXT, and print no key",
              ok1 and ok2 and ok3 and all("REFUSED" in o and "NEXT" in o and "FAKE" not in o for o in (out1, out2, out3)), (out1 + out2 + out3)[-400:])
    ok1, out1 = run([py, L, "reply", FP, "1", "--note-file", "nul.txt"], fw, ok_codes=(2,))
    ok2, out2 = run([py, LP, "reply", "--text-file", "nul.txt"], fw, ok_codes=(2,))
    check("D5: a NUL byte in a words file is refused", ok1 and ok2 and "control character" in out1 and "control character" in out2, out1 + out2)
    check("D2: the usage lines show the file forms, never inline words", not re.search(r'--(?:text|hook|post|note|name|role|company) "', LP.read_text() + L.read_text())
          and "--name-file" in L.read_text() and "PowerShell" in lsk)

    # ---- Schwartz's awareness stages: read from §2, posts and openers fitted to the stage ----
    cs = (SK / "references/content-system.md").read_text(encoding="utf-8")
    pr = (SK / "references/prospector.md").read_text(encoding="utf-8")
    dp = (SK / "references/daily-post.md").read_text(encoding="utf-8")
    ph0 = skill.split("### Phase 0")[1].split("### Phase 1")[0]
    check("awareness: Phase 0 reads the §2 awareness stage and §4 belief to move, pointing at content-system.md §10",
          "§2 *Awareness stage*" in ph0 and "§4 *Belief to move*" in ph0 and "`content-system.md` §10" in ph0)
    check("awareness: an empty stage never blocks; one question or the Ideal Client Avatar session", "never block" in ph0 and "Ideal Client Avatar" in ph0)
    sec = cs.split("## 10. The awareness stage")[1] if "## 10. The awareness stage" in cs else ""
    check("awareness: content-system.md §10 names Schwartz and all five stages",
          "Eugene Schwartz" in sec and all(x in sec for x in ("Unaware", "Problem-aware", "Solution-aware", "Product-aware", "Most aware")))
    check("awareness: §10 asks the one stage question and never blocks",
          "Where do most of your buyers start: they don't know they have the problem, they know the problem, they're comparing solutions, "
          "they know you, or they're ready to buy?" in sec and "never block" in sec)
    check("awareness: the mix leans on unaware and problem-aware; the offer post is for warmer readers",
          "most posts for unaware and problem-aware readers" in sec and "The offer post" in sec and "product-aware and most aware readers" in sec)
    check("awareness: cold openers lead with their situation, never the offer",
          "never the offer" in sec and "Never lead with the offer to someone found by searching" in pr and "`content-system.md` §10" in pr)
    check("awareness: the calendar, the weekly mix and today's post carry a target stage",
          "the target awareness stage (§10)" in cs and "Each post carries a target awareness stage (§10)" in cs and "target awareness stage" in dp
          and "each with its target awareness stage" in skill)
    check("awareness: Schwartz is credited in source-credit.md", "Eugene Schwartz" in (SK / "references/source-credit.md").read_text(encoding="utf-8"))

    caches = [str(x) for x in SK.rglob("__pycache__")]
    check("no __pycache__ written into the skill folder", not caches, caches)

    passed = sum(1 for _, ok in RESULTS if ok)
    print(f"\n{passed}/{len(RESULTS)} checks passed" + (f" · work dir kept: {work}" if keep else ""))
    if not keep:
        shutil.rmtree(work, ignore_errors=True)
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
