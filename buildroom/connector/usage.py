"""Usage summary for the host dashboard, and the signals that let Build Room OS get better with use.

The connector writes one line per tool call: when, which member, which tool, which session, and whether it
worked. Nothing a member typed and nothing from their Business File is ever recorded. This module turns
those lines into what the host needs: who is active, who connected but never started, who has gone quiet,
and which sessions are used.

Three further signals, all of them numbers or short fixed labels, never text a member wrote:
  1. how a session ended (finished, paused, handed off to another session, or stopped) and at which step;
  2. how many things its checks asked to fix, by kind;
  3. results a member chose to share (calls booked, opt-in rate and the like), only from the list in METRICS,
     and only after that member switched sharing on.
A report that carries anything else is refused whole, so nothing free-form can ride along.

Runs. A start line and the report that ends it are tied together by the run id the start handed out, or, for
lines without one, by member, session and time (see runs()). A member who comes back to a session is one run
resumed, not a new run that was dropped, and a session that starts another one in the same conversation is one
hand-over, not two drop-offs. Members the host marked as test accounts are left out of every count.
"""
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

ACTIVE_DAYS, QUIET_DAYS = 7, 21
START = "buildroom_start_session"
REPORT = "buildroom_report"
MAX_LOG_BYTES = 25_000_000
MIN_GROUP = 5            # a combined figure is shown to members only when at least this many members are behind it
FRESH_DAYS = 90          # a shared result older than this no longer counts
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
RUN = re.compile(r"[0-9a-f]{8}")  # the run id buildroom_start_session hands out: eight hex characters, nothing else
EVENTS = ("finished", "paused", "handed-off", "stopped")
NAVIGATOR = "buildroom-os"
RESUME_HOURS = 48        # a start of the same session by the same member within this time, with no report since, resumes that run
PAUSE_DAYS = 14          # a start of a session the member paused, within this many days of the pause, resumes it too
IN_PROGRESS_HOURS = 24   # a run with no report whose last start is younger than this is in progress, not a drop-off
NEST_MINUTES = 120       # another session started in the same conversation within this time hands the open run over
NEST_GUESS_MINUTES = 10  # the same for lines with no conversation tag (older lines), within this shorter time only

# The step ids each session reports as `step` in buildroom_report, in order, each with where it is in that session's
# SKILL.md. This table is the one place they are kept: buildroom_start_session gives a session its line, and the host's
# views group stopping points by these ids. Any other label is accepted and counted as "other". A label "phase-N" from
# an older line counts as the id that covers Phase N.
STEPS = {
    "buildroom-ad-studio": (("brief", "Phase 0"), ("concepts", "Phases 1-2"), ("copy", "Phase 3"), ("production", "Phases 4-5"), ("review", "Phases 6-7"), ("wrap-up", "Phase 8")),
    "buildroom-agent-forge": (("intake", "Phase 0"), ("elements", "Phase 1"), ("refine", "Phase 2"), ("wrap-up", "Phase 3")),
    "buildroom-audience-insight": (("intake", "Phase 0"), ("research", "Phase 1"), ("playbook", "Phase 2"), ("wrap-up", "Phase 3")),
    "buildroom-autopilot": (("preflight", "Phase 0"), ("questions", "Phase 1"), ("foundation", "Phase 2"), ("review", "Phase 3"), ("build", "Phase 4"), ("handover", "Phase 5")),
    "buildroom-boardroom": (("board-pack", "Phase 0"), ("response", "Phase 1"), ("debate", "Phase 2"), ("wrap-up", "Phase 3")),
    "buildroom-book-builder": (("intake", "Phases 0-1"), ("outline", "Phase 2"), ("draft", "Phases 3-4"), ("edit", "Phases 5-6"), ("finish", "Phases 7-8"), ("wrap-up", "Phase 9")),
    "buildroom-brainstorm": (("intake", "Phase 0"), ("build", "Phases 1-5"), ("wrap-up", "Phase 6")),
    "buildroom-brainstorm-capture": (("intake", "Phase 0"), ("build", "Phases 1-5"), ("wrap-up", "Phase 6")),
    "buildroom-brand-kit": (("way-in", "Phase 0"), ("intake", "Phase 1"), ("create", "Phase 2"), ("lock", "Phase 3"), ("wrap-up", "Phase 4")),
    "buildroom-bring-them-back": (("list", "Phase 1"), ("write", "Phase 2"), ("check", "Phase 3"), ("page", "Phase 4"), ("close", "Phase 5")),
    "buildroom-brian-tracy": (("intake", "Phase 0"), ("frog", "Phase 1"), ("check-in", "Phase 2"), ("audit", "Phase 3"), ("review", "Phase 4"), ("wrap-up", "Phase 5")),
    "buildroom-build-it": (("goal", "Mode 1"), ("plan", "Phase 1"), ("build", "Phase 2"), ("review", "Phases 3-4"), ("docs", "Phase 5"), ("release", "Phase 6 and Finish")),
    "buildroom-customer-care": (("answer", "Answer one"), ("truth", "The Truth Report"), ("build", "The build"), ("replay", "The replay test"), ("desk", "The desk"), ("learn", "The flywheel"), ("practice", "Practice")),
    "buildroom-cash-check": (("numbers", "Phase 1"), ("questions", "Phase 2"), ("page", "Phase 3"), ("close", "Phase 4"), ("compare", "Coming back")),
    "buildroom-command-day": (("setup", "Phase 0"), ("morning", "Phase 1"), ("evening", "Phase 2"), ("weekly", "Phase 3"), ("ceo-day", "Phase 4"), ("delegate", "Phase 5"), ("wrap-up", "Phase 6")),
    "buildroom-company-blueprint": (("intake", "Phase 0"), ("aim", "Phase 1"), ("roles", "Phases 2-3"), ("measures", "Phase 4"), ("documents", "Phases 5-6"), ("wrap-up", "Phase 7")),
    "buildroom-compass": (("intake", "Phase 0"), ("interview", "Phase 1"), ("reveal", "Phase 2"), ("apply", "Phase 3"), ("wrap-up", "Phase 4")),
    "buildroom-continuity": (("set-up", "Set up"), ("working", "While working"), ("pick-up", "Pick up"), ("close-out", "Hand off"), ("two-tools", "Two tools")),
    "buildroom-copy-engine": (("intake", "Phase 0"), ("draft", "Phases 1-2"), ("revise", "Phase 3")),
    "buildroom-decision-machine": (("intake", "Phase 0"), ("build", "Phases 1-5"), ("wrap-up", "Phase 6")),
    "buildroom-discovery-engine": (("first-session", "references/first-session.md"), ("interview", "the Quick Start"), ("research", "Phases 0-1"),
                                   ("confirm", "Phases 2-3"), ("gaps", "Phase 4"), ("gold", "Phase 5"), ("wrap-up", "Phase 6")),
    "buildroom-event-launcher": (("decide", "Phases 0-1"), ("build", "Phase 2"), ("fill", "Phases 3-4"), ("run", "Phases 5-6"), ("follow-up", "Phase 7"), ("wrap-up", "Phase 8")),
    "buildroom-finish-it": (("audit", "Phase A"), ("goal", "Phase B"), ("plan", "Phase C"), ("crew", "Phase D"), ("ship", "Phase E and Finish")),
    "buildroom-funnel-map": (("intake", "Phase 0"), ("traffic", "Phase 1"), ("build", "Phases 2-6"), ("ghl", "Phase 7"), ("wrap-up", "Phase 8")),
    "buildroom-funnel-scorecard": (("intake", "Phase 0"), ("stages", "Phase 1"), ("scorecard", "Phase 2"), ("leaks", "Phase 3"), ("routine", "Phase 4"), ("wrap-up", "Phase 5")),
    "buildroom-harv-eker": (("intake", "Phase 0"), ("choose", "Phase 1"), ("teach", "Phase 2"), ("draft", "Phase 3"), ("review", "Phase 4"), ("wrap-up", "Phase 5"), ("check-in", "Phase 6")),
    "buildroom-hiring-kit": (("intake", "Phase 0"), ("build", "Phases 1-5"), ("wrap-up", "Phase 6")),
    "buildroom-idea-lab": (("founder", "Phase 1"), ("ideas", "Phase 2"), ("choose", "Phase 3"), ("tests", "Phase 4"), ("brief", "Phase 5"), ("close", "Close")),
    "buildroom-ideal-client-avatar": (("intake", "Phase 0"), ("build", "Phases 1-5"), ("wrap-up", "Phase 6")),
    "buildroom-jack-canfield": (("intake", "Phase 0"), ("reframe", "Phase 1"), ("ask-list", "Phase 2"), ("tally", "Phase 3"), ("review", "Phase 4"), ("wrap-up", "Phase 5")),
    "buildroom-lead-capture": (("intake", "Phase 0"), ("magnet", "Phase 1"), ("form", "Phase 2a"), ("page", "Phase 2"), ("delivery", "Phase 3"), ("ghl", "Phases 4-5"), ("wrap-up", "Phase 6")),
    "buildroom-leadgen": (("intake", "Phase 0"), ("module", "Phases 1-5"), ("wrap-up", "Phase 6")),
    "buildroom-linkedin": (("pillars", "Phases 0-1"), ("profile", "Phase 2"), ("content", "Phase 3"), ("conversations", "Phases 4-5"), ("wrap-up", "Phase 6"), ("weekly", "the weekly loop")),
    "buildroom-local-presence-audit": (("who", "Phase 1"), ("gather", "Phase 2"), ("check", "Phase 3"), ("plan", "Phase 4"), ("close", "Phase 5")),
    "buildroom-margin-check": (("top-ten", "Phase 1"), ("costs", "Phase 2"), ("page", "Phase 3"), ("close", "Phase 4")),
    "buildroom-never-miss-a-lead": (("promise", "Phase 1"), ("messages", "Phase 2"), ("check", "Phase 3"), ("page", "Phase 4"), ("close", "Phase 5")),
    "buildroom-obsidian": (("intake", "Phase 0"), ("install", "Phase 1"), ("instructions", "Phase 2"), ("first-fill", "Phase 3"), ("routines", "Phase 4"), ("wrap-up", "Phase 5")),
    "buildroom-offer-deep-dive": (("intake", "Phase 0"), ("interview", "Phase 1"), ("synthesis", "Phase 2"), ("wrap-up", "Phase 3")),
    "buildroom-offer-page-copy": (("intake", "Phase 0"), ("build", "Phases 1-5"), ("wrap-up", "Phase 6")),
    "buildroom-ops-dashboard": (("intake", "Phase 0"), ("build", "Phases 1-5"), ("routine", "Phase 5b"), ("wrap-up", "Phase 6")),
    "buildroom-os": (("progress", "Case 1"), ("route", "Cases 2, 2b and 4"), ("welcome", "Case 3, step 1"), ("handoff", "Case 3, step 2"), ("keys", "Case 5"),
                     ("quick-win", "references/quick-wins.md"), ("continue", "references/continue-my-work.md")),
    "buildroom-positioning-messaging": (("intake", "Phase 0"), ("build", "Phases 1-5"), ("sophistication", "Phase 5b"), ("bible", "Phase 6")),
    "buildroom-proof-engine": (("intake", "Phase 0"), ("trigger", "Phase 1"), ("capture", "Phase 2"), ("filing", "Phase 3"), ("deploy", "Phase 4"), ("wrap-up", "Phase 5")),
    "buildroom-sales-script": (("intake", "Phase 0"), ("script", "Phase 1"), ("objections", "Phase 2"), ("role-play", "Phase 3"), ("refine", "Phase 4"), ("wrap-up", "Phase 5")),
    "buildroom-search-answer-engine": (("profile", "Phases 0-1"), ("questions", "Phase 2"), ("page", "Phase 3"), ("reach", "Phases 4-5"), ("measure", "Phase 6"), ("wrap-up", "Phase 7")),
    "buildroom-signature-offer": (("intake", "Phase 0"), ("draft", "Phase 1"), ("refine", "Phase 2"), ("buyer-test", "Phase 3"), ("offer", "Phase 4")),
    "buildroom-social-engine": (("pillars", "Phases 0-1"), ("profile", "Phase 2"), ("content", "Phase 3"), ("conversations", "Phases 4-5"), ("wrap-up", "Phase 6"), ("weekly", "the weekly loop")),
    "buildroom-sop-creator": (("intake", "Phase 0"), ("build", "Phases 1-5"), ("wrap-up", "Phase 6")),
    "buildroom-source-watcher": (("intake", "Phase 0"), ("sources", "Phases 1-2"), ("filters", "Phases 3-4"), ("protection", "Phase 5"), ("generate", "Phase 6"), ("wrap-up", "Phase 7")),
    "buildroom-speaking-engine": (("profile", "Phases 0-1"), ("talk", "Phase 2"), ("one-sheet", "Phase 3"), ("stages", "Phases 4-5"), ("pitch", "Phases 6-7"), ("wrap-up", "Phase 8")),
    "buildroom-training-docs": (("intake", "Phase 0"), ("build", "Phases 1-5"), ("wrap-up", "Phase 6")),
    "buildroom-triage": (("gather", "Gather the list"), ("score", "Score each one"), ("decide", "Decide"), ("write-down", "Write it down")),
    "buildroom-video-director": (("brief", "Phases 0-1"), ("script", "Phases 2-3"), ("shoot", "Phases 4-5"), ("edit", "Phases 6-8"), ("review", "Phase 9"), ("wrap-up", "Phase 10")),
    "buildroom-webinar-builder": (("decide", "Phases 0-1"), ("talk", "Phase 2"), ("slides", "Phases 3-4"), ("rehearse", "Phase 5"), ("after-run", "Phase 6"), ("wrap-up", "Phase 7")),
    "buildroom-website-design-studio": (("fast-start", "the Fast start, a homepage in one sitting"), ("taste", "Phases 0-1"), ("guardrails", "Phase 2"), ("directions", "Phase 3"), ("tweak", "Phase 4"), ("lock", "Phase 5"), ("wrap-up", "Phase 6")),
    "buildroom-year-plan": (("intake", "Phase 0"), ("now-purpose", "Phase 1"), ("goals", "Phase 2"), ("plan", "Phase 3"), ("practice", "Phase 4"), ("wrap-up", "Phase 5"), ("check-in", "Phase 6")),
    "buildroom-youtube-engine": (("channel", "Phases 0-1"), ("topics", "Phases 2-3"), ("video-pack", "Phase 4"), ("shorts", "Phase 5"), ("comments", "Phase 6"), ("wrap-up", "Phase 7")),
}


def step_line(skill):
    """The one line a session is given with its instructions: which step ids to report. "" for a session with none."""
    steps = STEPS.get(skill)
    if not steps:
        return ""
    return ("Step ids for that report (send the last one this session reached as step): "
            + ", ".join(f"{sid} ({where})" for sid, where in steps) + ".")


def _phase_aliases(steps):
    """{"phase-2": "create", ...}: each phase a step's place names, so an older free-text "phase-N" label still groups."""
    out = {}
    for sid, where in steps:
        for a, b in re.findall(r"\bPhases? ([0-9]+[a-z]?|[A-E])\b(?:-([0-9]+))?", where):
            if b and a.isdigit():
                for n in range(int(a), int(b) + 1):
                    out.setdefault(f"phase-{n}", sid)
            else:
                out.setdefault("phase-" + a.lower(), sid)
    return out


def step_group(skill, step):
    """The fixed step id a reported label counts as for this session: itself when it is on the session's list, the id
    covering that phase for an older "phase-N" label, and "other" for anything else (a missing label included)."""
    steps = STEPS.get(skill) or ()
    ids = {sid for sid, _ in steps}
    if step in ids:
        return step
    return _phase_aliases(steps).get(step or "", "other")
# The only results a member can share: name -> (lowest, highest, what it is). Whole numbers or one decimal; no text.
METRICS = {
    "work_used_week": (0, 200, "pieces of finished work a member says they used in a week"),
    "linkedin_posts_week": (0, 30, "LinkedIn posts published in a week"),
    "linkedin_comments_week": (0, 500, "comments left on other people's LinkedIn posts in a week"),
    "linkedin_conversations_week": (0, 300, "LinkedIn conversations started in a week"),
    "linkedin_calls_booked_week": (0, 100, "calls booked from LinkedIn in a week"),
    "social_posts_week": (0, 30, "Instagram and Facebook posts published in a week"),
    "social_dms_started_week": (0, 500, "Instagram and Facebook conversations started in a week"),
    "social_signups_week": (0, 1000, "sign-ups from Instagram and Facebook in a week"),
    "social_calls_booked_week": (0, 100, "calls booked from Instagram and Facebook in a week"),
    "commandday_plans_week": (0, 7, "days planned with Command Day in a week"),
    "commandday_top_task_done_week": (0, 7, "days the top task was done, in a week"),
    "commandday_focus_blocks_week": (0, 40, "focus blocks added to the calendar in a week"),
    "commandday_handoffs_week": (0, 100, "tasks handed to AI or an automation in a week"),
    "youtube_videos_published_week": (0, 14, "long YouTube videos published in a week"),
    "youtube_shorts_published_week": (0, 30, "YouTube Shorts published in a week"),
    "youtube_signups_week": (0, 1000, "sign-ups from YouTube links in a week"),
    "youtube_calls_booked_week": (0, 100, "calls booked from YouTube links in a week"),
    "leads_month": (0, 100000, "new leads in a month"),
    "calls_booked_month": (0, 2000, "sales calls booked in a month"),
    "clients_won_month": (0, 500, "new clients in a month"),
    "optin_rate_pct": (0, 100, "share of page visitors who opted in, in percent"),
    "booking_rate_pct": (0, 100, "share of leads who booked a call, in percent"),
    "show_rate_pct": (0, 100, "share of booked calls that happened, in percent"),
    "close_rate_pct": (0, 100, "share of calls that became clients, in percent"),
    "speaking_pitches_month": (0, 500, "speaking pitches sent in a month"),
    "speaking_bookings_month": (0, 100, "speaking engagements booked in a month"),
    "reviews_new_month": (0, 1000, "new public reviews in a month"),
    "answer_pages_month": (0, 100, "answer pages published in a month"),
}


# Labels that are never kept from a report. Beside a person's email, a count of "protected" would say that their plan
# touched a marriage, a named person, or a legal, medical or money decision. The rest of the report is kept.
PRIVATE_KINDS = frozenset(("protected", "mine", "stop", "stop-goal", "no-advice", "hotline"))


def clean_report(args, skills):
    """(record fields, None) for a well-formed session report, or (None, why it is refused).
    Everything is a fixed label or a number. Any unknown field, any free text, refuses the whole report."""
    if not isinstance(args, dict):
        return None, "the report must be an object"
    extra = set(args) - {"skill", "event", "step", "run", "fix", "look", "kinds", "numbers"}
    if extra:
        return None, "unknown field(s): " + ", ".join(sorted(map(str, extra))[:5]) + ". A report carries labels and numbers only"
    if args.get("skill") not in skills:
        return None, "skill must be a session name from buildroom_list_sessions"
    if args.get("event") not in EVENTS:
        return None, 'event must be "finished", "paused", "handed-off" or "stopped"'
    out = {"skill": args["skill"], "event": args["event"]}
    run = args.get("run")
    if run is not None:
        if not isinstance(run, str) or not RUN.fullmatch(run):
            return None, "run is the run id buildroom_start_session gave (eight characters, 0-9 and a-f). Send it exactly, or leave it out"
        out["run"] = run
    step = args.get("step")
    if step is not None:
        if not isinstance(step, str) or not SLUG.fullmatch(step):
            return None, 'step is a short label such as "intake": lower-case letters, digits and hyphens, at most 40'
        out["step"] = step
    for k in ("fix", "look"):
        v = args.get(k)
        if v is not None:
            if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 9999:
                return None, f"{k} is a whole number from 0 to 9999"
            out[k] = v
    kinds = args.get("kinds")
    if kinds is not None:
        if not isinstance(kinds, dict) or len(kinds) > 30:
            return None, "kinds is an object of at most 30 short labels, each with a count"
        for k, v in kinds.items():
            if not isinstance(k, str) or not SLUG.fullmatch(k) or isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 9999:
                return None, 'each kind is a short label (the word before the colon of a FIX line, such as "colors") with a whole-number count'
        out["kinds"] = {k: v for k, v in kinds.items() if k not in PRIVATE_KINDS}
    nums = args.get("numbers")
    if nums is not None:
        if not isinstance(nums, dict) or not nums:
            return None, "numbers is an object of results the member chose to share"
        for k, v in nums.items():
            if k not in METRICS:
                return None, f"{k!r} is not a result that can be shared. The list: " + ", ".join(METRICS)
            lo, hi, _ = METRICS[k]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
                return None, f"{k} must be a number from {lo} to {hi}"
        out["numbers"] = {k: round(float(v), 1) for k, v in nums.items()}
    return out, None


def sharing_path(data_dir):
    return Path(data_dir) / "sharing.json" if data_dir else None


def sharing_read(data_dir):
    p = sharing_path(data_dir)
    try:
        d = json.loads(p.read_text(encoding="utf-8")) if p and p.is_file() else {}
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def sharing_set(data_dir, email, on, now=None):
    p = sharing_path(data_dir)
    if not p:
        return False
    d = sharing_read(data_dir)
    d[email] = {"on": bool(on), "at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds")}
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(d), encoding="utf-8")
        tmp.replace(p)
        return True
    except OSError:
        return False


def _middle(values):
    v = sorted(values)
    n = len(v)
    med = v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2
    return round(med, 1), round(v[n // 4], 1), round(v[(3 * n) // 4 if n > 1 else 0], 1)


def shared_results(records, sharing, now=None, test=()):
    """{metric: [each sharing member's latest value]} from reports in the last FRESH_DAYS. A member who has since
    switched sharing off is left out, including what they shared before, and so is a test account."""
    now = now or datetime.now(timezone.utc)
    latest = {}
    for r in records:
        at = _when(r.get("at"))
        if r.get("tool") != REPORT or r.get("outcome") != "ok" or not isinstance(r.get("numbers"), dict) or not at or (now - at).days > FRESH_DAYS:
            continue
        if not (sharing.get(r["member"]) or {}).get("on") or r["member"] in test:
            continue
        for k, v in r["numbers"].items():
            if k in METRICS and isinstance(v, (int, float)) and (k not in latest.setdefault(r["member"], {}) or latest[r["member"]][k][0] < at):
                latest[r["member"]][k] = (at, v)
    out = {}
    for vals in latest.values():
        for k, (_at, v) in vals.items():
            out.setdefault(k, []).append(v)
    return out


def benchmarks(records, sharing, now=None, test=()):
    """What members may see: one combined line per result, and only where MIN_GROUP or more members are behind it."""
    rows = []
    for k, vals in sorted(shared_results(records, sharing, now, test).items()):
        if len(vals) >= MIN_GROUP:
            med, lo, hi = _middle(vals)
            rows.append({"metric": k, "what": METRICS[k][2], "members": len(vals), "middle": med, "from": lo, "to": hi})
    return rows


def runs(records, now=None, test=(), days=FRESH_DAYS):
    """Rebuild runs from the start and report lines of the last `days` days. Returns (runs, reports that matched no
    start, by session). Each run: member, skill, first, last (its latest start or report), resumes, outcome (an event,
    or None while no report has come), reported, nested, step.

    - A start continues the member's latest run of the same session, as a resume, when that run has had no report
      and its last start was within RESUME_HOURS, or when it was paused within PAUSE_DAYS. Otherwise it is a new run.
    - A start of another session hands the member's open runs over (outcome handed-off, nested) when they were in the
      same conversation and active within NEST_MINUTES, or, when neither line carries a conversation tag, within
      NEST_GUESS_MINUTES. A later report for that run still says how it ended. A run handed over this way is resumed
      only by a start back in the same conversation; from another conversation it is a new run.
    - A report goes to the run its run id names; without one, to the member's latest run of that session (in the same
      conversation when it can tell). The latest report wins. The navigator's older form of a hand-over (finished, step
      handoff) counts as handed-off.
    - Test accounts are left out."""
    now = now or datetime.now(timezone.utc)
    test = set(test)
    lines = []
    for i, r in enumerate(records):
        at = _when(r.get("at"))
        if (not at or r.get("outcome") != "ok" or r.get("tool") not in (START, REPORT) or not isinstance(r.get("skill"), str)
                or r.get("member") in test or (now - at).days > days):
            continue
        lines.append((at, i, r))
    lines.sort(key=lambda x: (x[0], x[1]))
    out, orphans, by_member, by_id = [], {}, {}, {}
    for at, _, r in lines:
        who, skill = r.get("member"), r["skill"]
        conv = r.get("conv") if isinstance(r.get("conv"), str) and r.get("conv") else None
        rid = r.get("run") if isinstance(r.get("run"), str) and RUN.fullmatch(r.get("run")) else None
        mine = by_member.setdefault(who, [])
        if r["tool"] == START:
            for o in mine:
                if o["skill"] == skill or o["outcome"] is not None:
                    continue
                limit = NEST_MINUTES if conv and conv in o["convs"] else None if conv and o["convs"] else NEST_GUESS_MINUTES
                if limit is not None and at - o["last"] <= timedelta(minutes=limit):
                    o["outcome"], o["nested"] = "handed-off", True
            prev = next((o for o in reversed(mine) if o["skill"] == skill), None)
            gap = at - prev["last"] if prev else None
            # A hand-over seen only from a nested start ends the run like a report, except for a start back in the same conversation.
            back = prev and prev["nested"] and not (conv and prev["convs"] and conv not in prev["convs"])
            if prev and ((prev["outcome"] is None or back) and gap <= timedelta(hours=RESUME_HOURS)
                         or prev["outcome"] == "paused" and gap <= timedelta(days=PAUSE_DAYS)):
                run = prev
                run["resumes"] += 1
                run.update(outcome=None, reported=False, nested=False, last=at)
            else:
                run = {"member": who, "skill": skill, "first": at, "last": at, "resumes": 0, "outcome": None, "reported": False,
                       "nested": False, "step": None, "convs": set()}
                mine.append(run)
                out.append(run)
            if conv:
                run["convs"].add(conv)
            if rid:
                by_id[(who, rid)] = run
            continue
        event, step = r.get("event"), r.get("step") if isinstance(r.get("step"), str) else None
        if event not in EVENTS:
            continue
        if skill == NAVIGATOR and event == "finished" and step == "handoff":
            event = "handed-off"
        run = by_id.get((who, rid)) if rid else None
        if run is None or run["skill"] != skill:
            same = [o for o in mine if o["skill"] == skill]
            run = next((o for o in reversed(same) if conv and conv in o["convs"]), same[-1] if same else None)
        if run is None:
            orphans[skill] = orphans.get(skill, 0) + 1
            continue
        run.update(outcome=event, reported=True, nested=False, step=step, last=max(run["last"], at))
    return out, orphans


def run_state(run, now):
    """finished, handed-off, paused or stopped from its report; in-progress or no-report when it has none."""
    if run["outcome"]:
        return run["outcome"]
    return "in-progress" if now - run["last"] < timedelta(hours=IN_PROGRESS_HOURS) else "no-report"


def run_counts(rs, now, orphans=0):
    """The finish-rate view for a set of runs. Starts are runs plus resumes. The finish rate is finished runs out of
    the runs that have settled (every run but those still in progress)."""
    c = {"starts": 0, "runs": 0, "resumed": 0, "finished": 0, "handed_off": 0, "paused": 0, "stopped": 0, "in_progress": 0,
         "no_report": 0, "nested": 0, "reports_without_start": orphans}
    stops = {}
    for run in rs:
        state = run_state(run, now)
        c["runs"] += 1
        c["resumed"] += run["resumes"]
        c[state.replace("-", "_")] += 1
        c["nested"] += 1 if run["nested"] and state == "handed-off" else 0
        if state == "stopped":
            g = step_group(run["skill"], run["step"])
            stops[g] = stops.get(g, 0) + 1
    c["starts"] = c["runs"] + c["resumed"]
    settled = c["runs"] - c["in_progress"]
    c["finish_rate"] = round(c["finished"] / settled, 2) if settled else None
    c["stopped_at"] = sorted(stops.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    return c


def insights(records, sharing, skills, now=None, test=()):
    """For the host: how sessions end, what the checks keep catching, and the results members shared.

    Each tool's "runs" is the finish-rate view (see runs() and run_counts()). The older fields beside it ("starts",
    "finished", "stopped", "finish_rate", "stopped_at") count raw start and report lines, as before: a start that
    resumed a run counts again there, and a stopping point is the label as reported."""
    now = now or datetime.now(timezone.utc)
    test = set(test)
    records = [r for r in records if r.get("member") not in test]
    per = {s["skill"]: {"skill": s["skill"], "starts": 0, "finished": 0, "stopped": 0, "paused": 0, "handed_off": 0, "steps": {}, "fix": 0, "look": 0, "reports": 0} for s in skills}
    kinds = {}
    for r in records:
        at = _when(r.get("at"))
        if r.get("outcome") != "ok" or r.get("skill") not in per or not at or (now - at).days > FRESH_DAYS:
            continue
        p = per[r["skill"]]
        if r.get("tool") == START:
            p["starts"] += 1
        elif r.get("tool") == REPORT:
            p["reports"] += 1
            ev = r.get("event") if r.get("event") in EVENTS else "stopped"
            ev = "handed-off" if r["skill"] == NAVIGATOR and ev == "finished" and r.get("step") == "handoff" else ev
            p[ev.replace("-", "_")] += 1
            if ev == "stopped" and r.get("step"):
                p["steps"][r["step"]] = p["steps"].get(r["step"], 0) + 1
            p["fix"] += r.get("fix") or 0
            p["look"] += r.get("look") or 0
            for k, v in (r.get("kinds") or {}).items():
                e = kinds.setdefault((r["skill"], k), 0)
                kinds[(r["skill"], k)] = e + v
    all_runs, orphans = runs(records, now)
    by_skill = {}
    for run in all_runs:
        by_skill.setdefault(run["skill"], []).append(run)
    tools = []
    for p in per.values():
        if not (p["starts"] or p["reports"]):
            continue
        rc = run_counts(by_skill.get(p["skill"], []), now, orphans.get(p["skill"], 0))
        tools.append({"skill": p["skill"], "starts": p["starts"], "finished": p["finished"], "stopped": p["stopped"],
                      "paused": p["paused"], "handed_off": p["handed_off"],
                      "finish_rate": round(p["finished"] / p["starts"], 2) if p["starts"] and p["reports"] else None,
                      "stopped_at": sorted(p["steps"].items(), key=lambda kv: -kv[1])[:3],
                      "fixes_per_report": round(p["fix"] / p["reports"], 1) if p["reports"] else None,
                      "runs": rc})
    tools.sort(key=lambda t: (-(t["runs"]["stopped"] + t["runs"]["no_report"]), -t["runs"]["runs"], -t["stopped"], -t["starts"], t["skill"]))
    known = {s["skill"] for s in skills}
    total = run_counts([x for x in all_runs if x["skill"] in known], now, sum(n for s, n in orphans.items() if s in known))
    caught = [{"skill": s, "kind": k, "count": n} for (s, k), n in sorted(kinds.items(), key=lambda kv: -kv[1])[:12]]
    shared = []
    for k, vals in sorted(shared_results(records, sharing, now).items()):
        med, lo, hi = _middle(vals)
        shared.append({"metric": k, "what": METRICS[k][2], "members": len(vals), "middle": med, "from": lo, "to": hi, "shown_to_members": len(vals) >= MIN_GROUP})
    return {"window_days": FRESH_DAYS, "tools": tools, "runs": total, "caught": caught, "shared": shared,
            "sharing_on": sum(1 for k, v in sharing.items() if (v or {}).get("on") and k not in test), "min_group": MIN_GROUP,
            "test_accounts": len(test),
            "rules": {"resume_hours": RESUME_HOURS, "pause_days": PAUSE_DAYS, "in_progress_hours": IN_PROGRESS_HOURS,
                      "nest_minutes": NEST_MINUTES, "nest_guess_minutes": NEST_GUESS_MINUTES}}


def log_path(data_dir):
    return Path(data_dir) / "usage.jsonl" if data_dir else None


def append(data_dir, line):
    """Keep a copy of a usage line on the data volume. Never raises: a full disk must not break a session."""
    p = log_path(data_dir)
    if not p:
        return
    try:
        if p.exists() and p.stat().st_size > MAX_LOG_BYTES:
            return
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


def read(data_dir):
    p = log_path(data_dir)
    out = []
    if not (p and p.is_file()):
        return out
    try:
        with open(p, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r, dict) and r.get("at") and r.get("member"):
                    out.append(r)
    except OSError:
        pass
    return out


def _when(s):
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def summarize(records, members, skills, now=None, test=()):
    """records: usage lines. members: [{email, name, status, added, via, test}]. skills: [{skill, description}].
    test: emails the host marked as test accounts (a member whose entry says test counts too). A test account is listed,
    in the state "test", and left out of every count: states, tools, the daily chart and refused calls."""
    now = now or datetime.now(timezone.utc)
    recs = sorted(((_when(r["at"]), r) for r in records if _when(r.get("at"))), key=lambda x: x[0])
    since = recs[0][0] if recs else None
    known = {m["email"]: m for m in members if m.get("email")}
    test = set(test) | {e for e, m in known.items() if m.get("test")}
    per = {}
    for at, r in recs:
        if r.get("outcome") != "ok":
            continue
        p = per.setdefault(r["member"], {"first": at, "last": at, "calls": 0, "starts": 0, "last_start": None, "skills": {}, "days": set()})
        p["last"], p["calls"] = at, p["calls"] + 1
        p["days"].add(at.date())
        if r.get("tool") == START and r.get("skill"):
            p["starts"] += 1
            p["last_start"] = at
            p["skills"][r["skill"]] = p["skills"].get(r["skill"], 0) + 1

    def state(email, p):
        if email in test:
            return "test"
        if known.get(email, {}).get("status") not in (None, "active"):
            return "stopped"
        if not p:
            return "not_connected"
        if not p["starts"]:
            return "connected_not_started"
        idle = (now - p["last_start"]).days
        return "active" if idle <= ACTIVE_DAYS else "quiet" if idle <= QUIET_DAYS else "gone_quiet"

    week = {}
    for at, r in recs:
        if r.get("outcome") == "ok" and r.get("tool") == START and (now - at).days < 7 and r["member"] not in test:
            week[r["member"]] = week.get(r["member"], 0) + 1
    rows = []
    for email in sorted(set(known) | set(per)):
        m, p = known.get(email, {}), per.get(email)
        top = max(p["skills"].items(), key=lambda kv: kv[1])[0] if p and p["skills"] else None
        rows.append({"email": email, "name": m.get("name") or "", "status": m.get("status") or ("active" if p else ""), "via": m.get("via") or ("host list" if p else ""),
                     "added": m.get("added"), "state": state(email, p), "test": email in test,
                     "first_seen": p["first"].isoformat() if p else None, "last_seen": p["last"].isoformat() if p else None,
                     "last_session": p["last_start"].isoformat() if p and p["last_start"] else None,
                     "days_since_session": (now - p["last_start"]).days if p and p["last_start"] else None,
                     "sessions": p["starts"] if p else 0, "sessions_7": week.get(email, 0), "tools_used": len(p["skills"]) if p else 0, "top_tool": top,
                     "active_days_30": len([d for d in p["days"] if (now.date() - d).days < 30]) if p else 0})
    order = {"connected_not_started": 0, "gone_quiet": 1, "quiet": 2, "not_connected": 3, "active": 4, "stopped": 5, "test": 6}
    rows.sort(key=lambda r: (order[r["state"]], -(r["days_since_session"] or 0), r["email"]))

    tools = {s["skill"]: {"skill": s["skill"], "starts": 0, "members": set(), "last": None, "starts_30": 0, "starts_7": 0} for s in skills}
    for at, r in recs:
        if r.get("outcome") == "ok" and r.get("tool") == START and r.get("skill") in tools and r["member"] not in test:
            t = tools[r["skill"]]
            t["starts"] += 1
            t["members"].add(r["member"])
            t["last"] = at
            if (now - at).days < 30:
                t["starts_30"] += 1
            if (now - at).days < 7:
                t["starts_7"] += 1
    tool_rows = sorted(({"skill": t["skill"], "starts": t["starts"], "starts_30": t["starts_30"], "starts_7": t["starts_7"], "members": len(t["members"]),
                         "last": t["last"].isoformat() if t["last"] else None} for t in tools.values()), key=lambda t: (-t["starts"], t["skill"]))

    days = [(now.date() - timedelta(days=i)) for i in range(29, -1, -1)]
    by_day = {d: {"members": set(), "sessions": 0} for d in days}
    for at, r in recs:
        if r.get("outcome") == "ok" and at.date() in by_day and r["member"] not in test:
            by_day[at.date()]["members"].add(r["member"])
            if r.get("tool") == START:
                by_day[at.date()]["sessions"] += 1
    counts = {}
    for r in rows:
        counts[r["state"]] = counts.get(r["state"], 0) + 1
    refused = sum(1 for _at, r in recs if r.get("outcome") not in ("ok",) and (now - _at).days < 30 and r["member"] not in test)
    return {"now": now.isoformat(timespec="seconds"), "tracking_since": since.isoformat() if since else None,
            "counts": counts, "members": rows, "tools": tool_rows, "refused_30": refused, "test_accounts": len(test),
            "daily": [{"date": d.isoformat(), "members": len(by_day[d]["members"]), "sessions": by_day[d]["sessions"]} for d in days],
            "thresholds": {"active_days": ACTIVE_DAYS, "quiet_days": QUIET_DAYS}}


NOTES = {
    "connected_not_started": "You are connected to Build Room OS, which is the hard part. The first thing to say to Claude is: I'm new here. Help me get started. "
                             "It takes about fifteen minutes. Want to do it together on a quick call?",
    "gone_quiet": "I noticed it has been a few weeks since your last Build Room session. What got in the way? Reply with one line and I will point you to the one session worth doing next.",
    "quiet": "It has been a little while since your last session. If you are not sure what to do next, say this to Claude: What should I work on next?",
    "not_connected": "Your Build Room OS link is ready and has not been used yet. Setup is three steps and about ten minutes, on a computer, step by step here: https://guide.aimomentumlabs.com/start",
}


def digest(summary, pending=0):
    """The week in plain text, for the host. Names and email addresses only: nothing a member typed is in the log."""
    def days_ago(iso):
        d = _when(iso) if iso else None
        return (_when(summary["now"]) - d).days if d else None

    def who(r):
        return (r["name"] + " " if r["name"] else "") + f"<{r['email']}>"

    rows = summary["members"]
    c = summary["counts"]
    live = [r for r in rows if r["state"] not in ("stopped", "test")]
    this_week = [r for r in live if r["sessions_7"]]
    first_timers = [r for r in live if r["sessions"] and r["sessions"] == r["sessions_7"]]
    new = [r for r in live if r["first_seen"] and days_ago(r["first_seen"]) is not None and days_ago(r["first_seen"]) < 7]
    out = [f"Build Room OS: your week, as of {summary['now'][:10]}", ""]
    if not summary["tracking_since"]:
        out += ["No activity has been recorded yet. Counting starts with the first session a member runs after the dashboard went live.", ""]
    else:
        tracked = days_ago(summary["tracking_since"])
        if tracked is not None and tracked < 7:
            out += [f"Activity has only been counted for {tracked + 1} day(s), since {summary['tracking_since'][:10]}, so this is a partial week.", ""]
    out += ["THE WEEK IN NUMBERS",
            f"- {len(this_week)} of {len(live)} members ran at least one session ({sum(r['sessions_7'] for r in live)} sessions in all)",
            f"- {len(new)} connected for the first time",
            f"- {len(first_timers)} ran their first session ever",
            f"- {pending} sign-up request(s) waiting for your decision" if pending else "- No sign-up requests waiting",
            ""]
    if summary.get("test_accounts"):
        out[-1:] = [f"- {summary['test_accounts']} test account(s) left out of every number here", ""]
    used = [t for t in summary["tools"] if t["starts_7"]]
    if used:
        out += ["MOST USED THIS WEEK"] + [f"- {t['skill'].replace('buildroom-', '')}: {t['starts_7']}" for t in sorted(used, key=lambda t: -t["starts_7"])[:5]] + [""]
    for state, title, detail in (
            ("connected_not_started", "CONNECTED BUT NEVER RAN A SESSION", lambda r: f"connected {days_ago(r['first_seen'])} day(s) ago"),
            ("gone_quiet", f"GONE QUIET (no session in over {QUIET_DAYS} days)", lambda r: f"last session {r['days_since_session']} days ago"),
            ("quiet", f"SLOWING DOWN (no session in over {ACTIVE_DAYS} days)", lambda r: f"last session {r['days_since_session']} days ago"),
            ("not_connected", "HAVE A LINK, NEVER CONNECTED", lambda r: "no activity recorded")):
        group = [r for r in rows if r["state"] == state]
        if not group:
            continue
        out += [f"{title}: {len(group)}"] + [f"- {who(r)}, {detail(r)}" for r in group[:25]]
        if len(group) > 25:
            out.append(f"- and {len(group) - 25} more, on the dashboard")
        out += ["A note you could send: " + NOTES[state], ""]
    if first_timers:
        out += ["WORTH A CONGRATULATIONS: ran their first session this week"] + [f"- {who(r)}" for r in first_timers[:25]] + [""]
    ins = summary.get("insights") or {}
    rc = ins.get("runs") or {}
    if rc.get("runs"):
        pct = lambda n: f"{round(100 * n / rc['runs'])}%"  # noqa: E731
        out += [f"HOW SESSIONS ENDED (last {ins['window_days']} days, {rc['runs']} runs from {rc['starts']} starts)",
                f"- finished {rc['finished']} ({pct(rc['finished'])}), handed off {rc['handed_off']} ({pct(rc['handed_off'])}), "
                f"paused {rc['paused']} ({pct(rc['paused'])}), stopped {rc['stopped']} ({pct(rc['stopped'])})",
                f"- no report yet {rc['no_report']} ({pct(rc['no_report'])}), in progress {rc['in_progress']}, resumed {rc['resumed']} time(s)", ""]
    stuck = [t for t in ins.get("tools", []) if (t.get("runs") or {}).get("stopped")][:3]
    if stuck:
        out += [f"WHERE SESSIONS STOP (last {ins['window_days']} days)"]
        out += [f"- {t['skill'].replace('buildroom-', '')}: stopped {t['runs']['stopped']} time(s)" + (", most often at " + t["runs"]["stopped_at"][0][0] if t["runs"]["stopped_at"] else "") for t in stuck] + [""]
    if ins.get("caught"):
        out += ["WHAT THE CHECKS KEEP CATCHING"] + [f"- {c['skill'].replace('buildroom-', '')}: {c['kind']} ({c['count']})" for c in ins["caught"][:5]] + [""]
    if ins.get("shared"):
        out += [f"RESULTS MEMBERS CHOSE TO SHARE ({ins['sharing_on']} sharing)"]
        out += [f"- {x['what']}: middle {x['middle']:g}, from {x['members']} member(s)" for x in ins["shared"][:8]] + [""]
    out += ["Everything above counts sessions started, not results, apart from the results members chose to share. Nothing a member typed is recorded.",
            "Full dashboard: https://guide.aimomentumlabs.com/admin/dashboard"]
    subject = f"Build Room OS weekly: {len(this_week)} active, {c.get('connected_not_started', 0) + c.get('gone_quiet', 0)} to check in on"
    return {"subject": subject, "text": "\n".join(out)}
