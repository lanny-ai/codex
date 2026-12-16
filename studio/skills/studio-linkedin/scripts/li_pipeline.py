#!/usr/bin/env python3
"""LinkedIn Engine pipeline: the builder's own log of warm signals, messages and calls.

Local only. It never contacts LinkedIn, never sends anything, and stores only what the builder
typed: name, LinkedIn URL, role and company as shown, the signal, notes, stage, dates. The builder
does every action on LinkedIn by hand and tells this log what they did.

Usage
  P is the pipeline file. It is optional everywhere: the default is linkedin/pipeline.json in the
  current folder. Pass it right after the command (li_pipeline.py today linkedin/pipeline.json) or as
  --file P. Only settings (or init) creates the file; every other command refuses when it is missing.

  li_pipeline.py settings [P] [--premium yes|no] [--notes-limit N] [--pillars "Cash flow" "Pricing" ...] [--basis "..."]
                          [--posts-per-week 3|5|7]   how often the builder posts (default 3); today says whether it is a posting day
                          creates the pipeline on first use and prints the lawful basis it records (edit with --basis)
  li_pipeline.py init     [P] [same options as settings]
  li_pipeline.py add    [P] --name-file linkedin/inbox/name.txt --url https://www.linkedin.com/in/danaruiz
                          --role-file linkedin/inbox/role.txt --company-file linkedin/inbox/company.txt
                          --signal sig:commented-my-post --fit A [--connected] [--link URL] [--note-file FILE] [--date YYYY-MM-DD]
                          signals: sig:commented-my-post sig:commented-peer-post sig:viewed-profile sig:new-role
                          sig:posted-problem sig:inbound-connect sig:dm-inbound sig:event sig:referral sig:launch
                          sig:known (a past client, colleague or someone who already knows the builder: the builder
                          says how in --note) · sig:reacted (reacted to the builder's post: a weaker signal; the
                          today list suggests a comment or a profile visit before a DM) · sig:fit (found by
                          li_prospect.py: matches the ideal client, no signal yet; comment or a blank request first)
                          --connected: already 1st-degree, so the record starts at stage connected
                          The URL is reduced to linkedin.com/in/<slug> (decoded, lower case, no sub-domain, query,
                          fragment or extra path) for duplicates, suppression and import-connections. A builder-ID
                          link (/in/ACoA...) is warned: open the profile and copy the public link.
  li_pipeline.py touch  [P] <id> --template D1 [--text-file FILE] [--note-file FILE] [--force-stage] [--date ...]
                          logs a message the builder sent and schedules the next step.
                          C1 blank request · C2 request with note · C3 welcome · D1–D4 first DM · R1 reactivation
                          (someone who already knows you; scheduled like a first DM) · D5 call ask
                          D6 deepening · F1/F2 follow-ups · V1 voice note
                          --text is what the length checks read: a C2 note over 200 characters (300 on Premium) is
                          refused, and a DM over 400 is warned. Without --text there is no length check.
                          A D5 before they have replied is logged with a warning and does not move them to
                          call-offered (--force-stage moves them anyway). A C3 (welcome after accepting) marks
                          the record connected. More than 15 messages logged in one day is warned.
  li_pipeline.py connect [P] <id> [--date ...]     they are 1st-degree now (same as move <id> connected)
  li_pipeline.py reply  [P] <id> [--note-file FILE] [--date ...]
                          they replied: logs the reply (two or more, on different days, make a real
                          conversation; one per person per day is counted) and moves a record that has not
                          replied before to conversation
  li_pipeline.py move   [P] <id> <stage> [--note-file FILE] [--value 12000] [--date ...]
                          stages: signal warming connected conversation qualified call-offered call-booked
                          call-held proposal won lost nurture (each sets its own next action)
  li_pipeline.py log-post [P] --url <post link> --pillar "Cash flow" --format image|carousel|text|video|poll [--date]
                          --pillar must be one of the pillars stored with settings --pillars
  li_pipeline.py log-comments [P] <n> [--date]        comments the builder wrote on others' posts today
  li_pipeline.py log-requests [P] <n> [--date]        blank connection requests sent to people not in the pipeline
                          (no names stored): counted in pace and the week's requests, not in acceptance
  li_pipeline.py today  [P] [--date]                  the daily list: follow-ups due, signals waiting, pace
  li_pipeline.py due    [P] [--retention] [--date]    follow-ups due (and records past their retention date)
  li_pipeline.py pace   [P] [--date]                  invitations this week, notes this month, warnings
  li_pipeline.py forget [P] <id> [--date]             objection: delete the record, keep a suppression line
  li_pipeline.py week   [P] [--from YYYY-MM-DD] [--date]  counts for the weekly scorecard (JSON); default: the last
                          complete Monday–Sunday week before today (or before --date), the same as li_scorecard.py
  li_pipeline.py import-connections [P] Connections.csv  the builder's own 1st-degree export: marks who is connected
  li_pipeline.py ghl-build [P] [--pipeline existing|separate] [--pipeline-name "Sales Pipeline"] [--stages "New Lead" ...]
                          [--tag-style hyphen|colon] [--source-tag src-linkedin]
                          tags, fields and pipeline for ghl_push.py (JSON to stdout; nothing is sent).
                          --stages takes separate names or one comma-separated string. Stages are matched by
                          whole words; a stage named no / not / lost / cancel / disqualified / unqualified is never
                          used for a positive step. "unmapped" lists LinkedIn stages that matched nothing (they
                          fall back to the stage before); "confirm" asks the builder to check the map.
  li_pipeline.py list   [P] [--stage S]

The week (week, li_scorecard.py): acceptance is measured on a mature cohort, the builder's own C1/C2
requests sent in the Monday–Sunday week two weeks before the scorecard week (so every request is at
least 14 days old by the week's last day), accepted by that day. An empty cohort gives null (n/a),
never 0. "invited" stays this week's count of people the builder sent a request to. "signals_answered_rate"
is the share of records added in the week (sig:known excluded) whose first logged touch came within 2
days of the signal date.

Words someone wrote (the message as sent, a note about them, their name, role and company as LinkedIn shows them) never
go inside a shell command: write them to a file with the file-writing tool and pass --text-file, --note-file,
--name-file, --role-file or --company-file PATH instead of the inline option ("-" reads standard input). Each file option
replaces its inline option; giving both is refused. A words file must be inside the working folder (usually
linkedin/inbox/), never .env or a file named like a key or secret, and hold plain text. On Windows PowerShell use the
file forms only: PowerShell runs $( ) inside double quotes.

Standard library only. Exit code 2 on a refused action (missing or unreadable pipeline file, bad date,
suppressed person, unknown id, bad stage, unknown pillar).
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402  (keeps __pycache__ out of the installed skill folder)
import argparse, csv, datetime as dt, hashlib, json, os, re, tempfile, unicodedata  # noqa: E402
from urllib.parse import unquote  # noqa: E402
from pathlib import Path  # noqa: E402

SCHEMA = "studio-linkedin/1"
DEFAULT_PATH = "linkedin/pipeline.json"
STAGES = ["signal", "warming", "connected", "conversation", "qualified", "call-offered", "call-booked",
          "call-held", "proposal", "won", "lost", "nurture"]
SIGNALS = ["sig:commented-my-post", "sig:commented-peer-post", "sig:viewed-profile", "sig:new-role",
           "sig:posted-problem", "sig:inbound-connect", "sig:dm-inbound", "sig:event", "sig:referral", "sig:launch",
           "sig:known", "sig:reacted", "sig:fit"]
# signals where the person is often 1st-degree already: the DM warning asks rather than asserts
LIKELY_CONNECTED = {"sig:commented-my-post", "sig:dm-inbound", "sig:known", "sig:reacted"}
TEMPLATES = {"C1": "connection request (blank)", "C2": "connection request with note", "C3": "welcome after accepting",
             "D1": "first DM: commented on my post", "D2": "first DM: resource offer", "D3": "first DM: trigger event",
             "D4": "first DM: profile viewer", "D5": "call ask", "D6": "deepening question",
             "F1": "follow-up 1 (add value)", "F2": "follow-up 2 (permission to close)", "V1": "voice note",
             "R1": "reactivation: someone who already knows you"}
# The builder chooses 3, 5 or 7 posts a week. Three is the default and what most can sustain from their own material.
POST_DAYS = {3: (1, 2, 3), 5: (0, 1, 2, 3, 4), 7: (0, 1, 2, 3, 4, 5, 6)}
POST_DAY_NAMES = {3: "Tuesday, Wednesday, Thursday", 5: "Monday to Friday", 7: "every day"}
FIRST_DM = {"D1", "D2", "D3", "D4", "C3", "R1"}
INVITES = {"C1", "C2"}
DIRECT = {"C3", "D1", "D2", "D3", "D4", "R1", "D5", "D6", "F1", "F2", "V1"}   # messages that need a connection (or InMail)
FORMATS = ["text", "image", "carousel", "video", "poll", "newsletter", "article"]
# follow-up rhythm (days): after a first DM or the call ask, F1 in 4 days; after F1, F2 in 5 more; after F2, stop.
NEXT_AFTER = {"first": ("F1", 4), "F1": ("F2", 5), "F2": (None, 0), "invite": ("check accept / withdraw if pending", 21),
              "sent": ("wait for reply; F1 if silent", 4)}
# the next action each stage sets when a record enters it (every stage has one; None clears it)
STAGE_NEXT = {"signal": ("connect or first DM within 48 h", 2), "warming": ("check accept / withdraw if pending", 21),
              "connected": ("first DM if there is a reason (C3/D1–D4/R1)", 2), "conversation": ("learn the problem (D6)", 2),
              "qualified": ("the call ask (D5)", 1), "call-offered": ("F1 if no answer", 4),
              "call-booked": ("prepare for the call", 0), "call-held": ("proposal or close", 2),
              "proposal": ("follow up on the proposal (§16)", 4), "won": (None, 0), "lost": (None, 0),
              "nurture": ("comment on their posts; re-engage on a new signal after 60–90 days", 75)}
assert set(STAGE_NEXT) == set(STAGES)
RETENTION_DAYS = 365
# notes_month_free: LinkedIn's Help page says 5 (possibly stale); builders in 2026 report 3, so the guard uses 3.
WARN = {"invites_day": 20, "invites_week": 80, "notes_month_free": 3, "dms_session": 15}
BASIS = ("legitimate interest: professional contact about services the person's public role suggests they may need; "
         "only what they shared with me; deleted on request or after 12 months without interaction")
BASIS_NOTE = ("This is the lawful basis recorded for everyone in this log. Read it once; if it does not describe how you "
              "work, change it with: li_pipeline.py settings --basis \"...\"")
GENERIC_STAGES = ["New Lead", "Call Booked", "Showed", "Committed", "Paid"]   # the AI Momentum Studio CRM pipeline (Decision Machine)
SEPARATE_STAGES = ["Conversation", "Qualified", "Call offered", "Call booked", "Call held", "Proposal", "Won", "Lost", "Nurture"]


def parse_date(s, what="--date"):
    """A YYYY-MM-DD date, or a clean refusal (exit 2), never a traceback."""
    try:
        return dt.date.fromisoformat(str(s).strip())
    except (TypeError, ValueError):
        refuse(f"{what} must be a real date as YYYY-MM-DD (got {s!r})")


def today(a=None):
    d = getattr(a, "date", None) if a else None
    return parse_date(d) if d else dt.date.today()


def last_full_week(on):
    """Monday of the last complete Monday–Sunday week before `on` (shared with li_scorecard.py)."""
    return on - dt.timedelta(days=on.weekday() + 7)


PROFILE = re.compile(r"^(?:[a-z0-9-]+\.)*linkedin\.com/in/([^/?#\s]+)")


def person_key(u):
    """The canonical person key: linkedin.com/in/<slug>. URL-decoded, lower case, without scheme, sub-domain
    (www., es., m.), query, fragment, trailing slash or extra path (/details/..., /recent-activity/...).
    A link that is not a linkedin.com/in/ profile is only cleaned (scheme, www., query, fragment, slash)."""
    s = unicodedata.normalize("NFC", unquote((u or "").strip())).lower()
    s = re.sub(r"^[a-z][a-z0-9+.-]*://", "", s).split("#")[0].split("?")[0]
    m = PROFILE.match(s)
    if m:
        return f"linkedin.com/in/{m.group(1)}"
    return re.sub(r"^www\.", "", s).rstrip("/")


def norm_url(u):
    return person_key(u)


def old_norm_url(u):
    """The normalisation used before person_key (kept so suppression lines written then still match)."""
    u = (u or "").strip().lower().split("?")[0].rstrip("/")
    return re.sub(r"^https?://(www\.)?", "", u)


def url_hash(u):
    return hashlib.sha256(person_key(u).encode()).hexdigest()[:24]


def url_hashes(u):
    """Every hash a suppression line for this person may carry: the canonical key's and the old one's."""
    return {url_hash(u), hashlib.sha256(old_norm_url(u).encode()).hexdigest()[:24]}


def url_warnings(u):
    k = person_key(u)
    if not k.startswith("linkedin.com/in/"):
        return [f"{u!r} is not a linkedin.com/in/ profile link: duplicates and suppression are matched on the profile "
                "link, so copy it from the person's profile"]
    if k.split("/")[-1].startswith("acoa"):
        return ["this is a builder ID link (/in/ACoA...); open the profile and copy the public link "
                "(linkedin.com/in/name), or the same person can end up in the log twice"]
    return []


def new_pipeline(on=None):
    return {"schema": SCHEMA, "created": (on or dt.date.today()).isoformat(),
            "settings": {"premium": False, "notes_limit": WARN["notes_month_free"], "pillars": []},
            "basis": BASIS, "people": [], "suppressed": [], "posts": [], "comments": [], "cold_requests": [], "next_id": 1}


def load(path, create=False, on=None):
    """The pipeline at `path`. A missing file raises FileNotFoundError unless create=True; an unreadable
    or foreign file is refused (exit 2)."""
    p = Path(path)
    if not p.exists():
        if create:
            return new_pipeline(on)
        raise FileNotFoundError(str(path))
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))   # utf-8-sig: a file saved by Notepad may start with a BOM
    except (ValueError, UnicodeDecodeError) as e:
        refuse(f"{path} is not readable JSON ({e}); restore it from a backup or fix the file by hand")
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        refuse(f"{path} is not a LinkedIn Engine pipeline file")
    data.setdefault("cold_requests", [])
    return data


def save(path, data):
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".pipeline-")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False)
    os.replace(tmp, p)


def refuse(msg):
    print(json.dumps({"error": msg}, ensure_ascii=False)); sys.exit(2)


FILE_MAX = 200000  # bytes read from a --*-file: far more than any message, never a pasted book


SECRET_WORDS = {"env", "key", "keys", "apikey", "secret", "secrets", "token", "tokens", "password", "passwords", "passwd",
                "credential", "credentials", "pem", "rsa", "ed25519", "netrc", "npmrc", "pypirc"}

SECRET_ANYWHERE = {"token", "tokens", "secret", "secrets", "password", "passwords", "passwd", "credential", "credentials", "apikey"}

def secret_name(name):
    """True for .env and a file or folder named like a key or secret, by whole words: token, secret, password, credential
    or api key anywhere in the name ("token-ghl.txt", "secret-notes.txt"), key or another secret word at the end
    ("api_key.txt", "secrets/"), never for "my-key-points.txt"."""
    low = name.lower()
    stem = low.rsplit(".", 1)[0] if "." in low.lstrip(".") else low
    w = [x for x in re.split(r"[^a-z0-9]+", stem) if x]
    return (low.startswith(".env") or low.endswith((".env", ".pem", ".key")) or (bool(w) and w[-1] in SECRET_WORDS)
            or any(x in SECRET_ANYWHERE for x in w) or any(a == "api" and b in ("key", "keys") for a, b in zip(w, w[1:])))


def hidden_dirs(p, real, base):
    """The folders on the way to a file, as given and as resolved, that are hidden (.git, .ssh, .config) or named like a
    key or secret folder."""
    given = [x for x in Path(p).parts[:-1] if x not in (".", "..", Path(p).anchor)]
    try:
        given += list(real.relative_to(base).parts[:-1])
    except ValueError:
        pass
    return [x for x in given if x.startswith(".") or secret_name(x)]

CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")   # any control character but tab and line breaks


def unsafe_file(f):
    """Why a words file may not be read, or None: never .env or a file named like a key or secret, and never a file
    outside the working folder (symlinks followed)."""
    p, base = Path(f), Path.cwd().resolve()
    real = p.resolve()
    if secret_name(p.name) or secret_name(real.name):
        return "is named like a key or secret file"
    if real != base and base not in real.parents:
        return "is outside this folder"
    if hidden_dirs(p, real, base):
        return "is in a hidden folder or one named like a key or secret folder"
    return None


def from_files(a):
    """Fill --text, --note, --name, --role and --company from their -file forms (a UTF-8 text file inside this folder, or
    "-" for standard input), so words someone wrote never pass through the shell. Giving both is refused."""
    for n in ("text", "note", "name", "role", "company"):
        f = getattr(a, n + "_file", None)
        if f is None:
            continue
        if getattr(a, n, None) is not None:
            refuse(f"give --{n} or --{n}-file, not both")
        why = None if f == "-" else unsafe_file(f)
        if why:
            refuse(f"REFUSED: --{n}-file {f} {why}; a words file is read only from inside this folder, never .env or a key file. "
                   f"Nothing was written. NEXT: write the words to a file in linkedin/inbox/ with your file-writing tool and pass that file")
        try:
            raw = sys.stdin.buffer.read(FILE_MAX + 1) if f == "-" else Path(f).read_bytes()[:FILE_MAX + 1]
            text = raw.decode("utf-8-sig")
        except (OSError, UnicodeDecodeError):
            refuse(f"cannot read --{n}-file {f} as UTF-8 text")
        if len(raw) > FILE_MAX:
            refuse(f"--{n}-file {f} is over {FILE_MAX:,} bytes; keep the part that matters")
        if CONTROL.search(text):
            refuse(f"--{n}-file {f} holds a control character (such as a NUL byte); write the words to it again as plain text")
        text = text.rstrip("\r\n")
        if n in ("name", "role", "company"):
            text = " ".join(text.split())
        setattr(a, n, text or None)
    if getattr(a, "cmd", None) == "add" and not (a.name or "").strip():
        refuse("give --name or --name-file: the person's name as LinkedIn shows it")


def find(data, pid):
    for x in data["people"]:
        if str(x["id"]) == str(pid):
            return x
    refuse(f"no record {pid}")


def plus(d, n):
    return (dt.date.fromisoformat(d) + dt.timedelta(days=n)).isoformat()


def before(stage, other):
    return STAGES.index(stage) < STAGES.index(other)


def reached(p, stage):
    """True when the record has entered `stage` or any later stage of the main path (lost and nurture excluded)."""
    i = STAGES.index(stage)
    return any(k in STAGES and STAGES.index(k) >= i and k not in ("lost", "nurture") for k in p["stage_dates"])


def replies_of(p):
    """Dates of their replies, at most one per calendar day (several message bubbles in a row are one reply).
    Older records without a reply log count entering conversation as one reply."""
    if "replies" in p:
        return sorted(set(p["replies"]))
    c = p["stage_dates"].get("conversation")
    return [c] if c else []


def connected_on(p):
    """The first date the record is known to be 1st-degree (entered connected or later, or a C3), or None."""
    i = STAGES.index("connected")
    ds = [v for k, v in p["stage_dates"].items() if k in STAGES and STAGES.index(k) >= i and k not in ("lost", "nurture") and v]
    ds += [t["date"] for t in p["touches"] if t["template"] == "C3"]
    return min(ds) if ds else None


def set_next(p, stage, on):
    nxt, days = STAGE_NEXT[stage]
    p["next_action"] = nxt
    p["next_date"] = plus(on, days) if nxt else None


def enter(p, stage, on):
    p["stage"] = stage; p["stage_dates"][stage] = on
    set_next(p, stage, on)


def schedule(person, template, on):
    if template in INVITES:
        nxt, days = NEXT_AFTER["invite"]
    elif template in FIRST_DM or template == "D5":
        nxt, days = NEXT_AFTER["first"]
    elif template in ("F1", "F2"):
        nxt, days = NEXT_AFTER[template]
    else:  # D6, V1 and any other message sent: the task is done; wait for their reply
        nxt, days = NEXT_AFTER["sent"]
    person["next_action"] = nxt
    person["next_date"] = plus(on, days) if nxt else None


# ---------------- commands ----------------

def cmd_add(data, a):
    if not a.url:
        refuse("a LinkedIn URL is needed (the builder's own copy of it)")
    if url_hashes(a.url) & {s["hash"] for s in data["suppressed"]}:
        refuse("this person asked not to be contacted; the record is suppressed")
    key = person_key(a.url)
    dup = next((x for x in data["people"] if person_key(x["url"]) == key), None)
    if dup:
        refuse(f"already in the pipeline as record {dup['id']} ({dup['name']}); use touch or move")
    if a.signal not in SIGNALS:
        refuse(f"signal must be one of {SIGNALS} (no signal, no DM: comment on their posts first)")
    on = today(a).isoformat()
    first = data["next_id"] == 1 and not data["people"]
    rec = {"id": data["next_id"], "name": a.name, "url": a.url.strip(), "role": a.role or "", "company": a.company or "",
           "signal": a.signal, "signal_link": a.link or "", "signal_date": on, "fit": a.fit, "stage": "signal",
           "stage_dates": {"signal": on}, "touches": [], "replies": [], "notes": [a.note] if a.note else [],
           "next_action": None, "next_date": None, "last_interaction": on,
           "retention_until": plus(on, RETENTION_DAYS), "value": None}
    set_next(rec, "signal", on)
    if a.connected:
        enter(rec, "connected", on)
    data["people"].append(rec); data["next_id"] += 1
    out = {"added": rec["id"], "name": rec["name"], "stage": rec["stage"], "next": rec["next_action"]}
    warn = url_warnings(a.url)
    if a.signal == "sig:reacted":
        out["suggest"] = REACTED_HINT
    if a.signal == "sig:fit":
        out["suggest"] = FIT_HINT
    if a.signal == "sig:known" and not a.note:
        warn.append("sig:known: add --note saying how they know you (past client, colleague, met at ...)")
    if warn:
        out["warnings"] = warn
    if first:
        out.update({"lawful_basis": data.get("basis", BASIS), "note": BASIS_NOTE})
    return out


FIT_HINT = ("they match your ideal client and have shown no signal yet: follow them and comment on a post first, or send a "
            "blank request (C1). A first message comes only after they accept, and it opens with what you noticed about them")
REACTED_HINT = ("a reaction is a weak signal: comment on one of their posts or visit their profile first, "
                "and send the first DM when they engage again (a blank request C1 is fine now)")


def limit_warnings(data, on):
    return [w for w in pace(data, on, pending=False)["warnings"] if "messages logged today" not in w]


def dms_on(data, day):
    return sum(1 for p in data["people"] for t in p["touches"] if t["template"] in DIRECT and t["date"] == day)


def dm_warning(n):
    return (f"{n} messages logged today (AI Momentum Studio pace: keep to about {WARN['dms_session']} a day; "
            "spread the rest over tomorrow)") if n > WARN["dms_session"] else None


def cmd_touch(data, a):
    p = find(data, a.id)
    t = a.template.upper()
    if t not in TEMPLATES:
        refuse(f"template must be one of {sorted(TEMPLATES)}")
    on = today(a).isoformat()
    warn = []
    if t == "C2" and a.text:
        lim = 300 if data["settings"].get("premium") else 200
        if len(a.text) > lim:
            refuse(f"connection note is {len(a.text)} characters; the limit is {lim}")
    if t in DIRECT and a.text and len(a.text) > 400:
        warn.append(f"message is {len(a.text)} characters; under about 400 gets more replies")
    if t in DIRECT and t != "C3" and before(p["stage"], "connected"):
        if p.get("signal") in LIKELY_CONNECTED:
            warn.append(f"not marked connected yet (stage {p['stage']}): if you are not connected yet, send a request "
                        f"first (C1/C2); if you are, run connect {p['id']} (add --connected next time, or import-connections)")
        else:
            warn.append(f"not connected (stage {p['stage']}): this message needs a connection first, or InMail; send a "
                        f"connection request (C1/C2) and wait for the accept (already connected? run connect {p['id']})")
    if t == "R1" and p.get("signal") != "sig:known":
        warn.append("R1 is the reactivation message for people who already know you (signal sig:known)")
    early_ask = t == "D5" and before(p["stage"], "conversation")
    if early_ask:
        warn.append("call ask before they have replied: earn it with two or more real exchanges first"
                    + ("" if a.force_stage else f"; logged, stage left at {p['stage']}"))
    p["touches"].append({"date": on, "template": t, **({"chars": len(a.text)} if a.text else {}), **({"note": a.note} if a.note else {})})
    p["last_interaction"] = on
    p["retention_until"] = plus(on, RETENTION_DAYS)
    if t in INVITES and before(p["stage"], "warming"):
        p["stage"] = "warming"; p["stage_dates"]["warming"] = on
    if t == "C3" and before(p["stage"], "connected"):   # a welcome after accepting: they are 1st-degree now
        p["stage"] = "connected"; p["stage_dates"]["connected"] = on
    if t == "D5" and before(p["stage"], "call-offered") and (not early_ask or a.force_stage):
        p["stage"] = "call-offered"; p["stage_dates"]["call-offered"] = on
    schedule(p, t, on)
    if t == "F2":
        p["next_action"] = "nurture: comment on their posts; re-engage only on a new signal"
        p["next_date"] = None
    if a.note:
        p["notes"].append(a.note)
    if t in INVITES:
        warn += limit_warnings(data, dt.date.fromisoformat(on))
    if t in DIRECT and dm_warning(dms_on(data, on)):
        warn.append(dm_warning(dms_on(data, on)))
    return {"logged": t, "id": p["id"], "stage": p["stage"], "next": p["next_action"], "on": p["next_date"],
            **({"warnings": warn} if warn else {})}


def cmd_reply(data, a):
    p = find(data, a.id)
    on = today(a).isoformat()
    rs = replies_of(p)
    same_day = on in rs
    p["replies"] = rs if same_day else sorted(rs + [on])
    p["last_interaction"] = on
    p["retention_until"] = plus(on, RETENTION_DAYS)
    if before(p["stage"], "conversation") or p["stage"] in ("nurture", "lost"):
        enter(p, "conversation", on)
    else:
        hint = {"conversation": "D6, or move to qualified once problem, fit and timing are clear",
                "qualified": "the call ask (D5)", "call-offered": "book the call (move to call-booked) or answer their question"
                }.get(p["stage"], STAGE_NEXT[p["stage"]][0] or "reply")
        p["next_action"] = f"answer their reply: {hint}"; p["next_date"] = plus(on, 1)
    if a.note:
        p["notes"].append(a.note)
    n = len(p["replies"])
    return {"reply_logged": p["id"], "replies": n, "real_conversation": n >= 2, "stage": p["stage"], "next": p["next_action"],
            **({"note": "a reply was already logged today: replies count once per person per day"} if same_day else {})}


def cmd_connect(data, a):
    p = find(data, a.id)
    on = today(a).isoformat()
    if not before(p["stage"], "connected"):
        return {"connected": p["id"], "stage": p["stage"], "note": "already at connected or later; nothing changed"}
    enter(p, "connected", on)
    p["last_interaction"] = on
    return {"connected": p["id"], "stage": p["stage"], "next": p["next_action"], "on": p["next_date"]}


def cmd_move(data, a):
    p = find(data, a.id)
    if a.stage not in STAGES:
        refuse(f"stage must be one of {STAGES}")
    on = today(a).isoformat()
    if a.stage == "conversation":   # they replied: that reply counts once
        rs = replies_of(p)
        if on not in rs:
            p["replies"] = sorted(rs + [on])
    enter(p, a.stage, on)
    p["last_interaction"] = on
    p["retention_until"] = plus(on, RETENTION_DAYS)
    if a.value is not None:
        p["value"] = a.value
    if a.note:
        p["notes"].append(a.note)
    return {"moved": p["id"], "stage": a.stage, "next": p["next_action"], "on": p["next_date"]}


def match_pillar(pillars, name):
    key = " ".join((name or "").lower().split())
    return next((x for x in pillars if " ".join(x.lower().split()) == key), None)


def cmd_log_post(data, a):
    if a.format not in FORMATS:
        refuse(f"format must be one of {FORMATS}")
    pillars = data["settings"].get("pillars") or []
    pillar, warn = a.pillar or "", []
    if pillar and pillars:
        found = match_pillar(pillars, pillar)
        if not found:
            refuse(f"unknown pillar {pillar!r}; the pillars stored with settings are {pillars} "
                   "(fix the spelling, or add it: settings --pillars ...)")
        pillar = found
    elif pillar:
        warn.append("no pillars stored yet: set them once (settings --pillars \"...\" \"...\") so a typo cannot split the by-pillar counts")
    data["posts"].append({"date": today(a).isoformat(), "url": a.url or "", "pillar": pillar, "format": a.format})
    return {"posts_logged": len(data["posts"]), **({"pillar": pillar} if pillar else {}), **({"warnings": warn} if warn else {})}


def cmd_log_comments(data, a):
    if a.n < 0:
        refuse("n must be 0 or more")
    data["comments"].append({"date": today(a).isoformat(), "n": int(a.n)})
    return {"comments_today": sum(c["n"] for c in data["comments"] if c["date"] == today(a).isoformat())}


def cmd_log_requests(data, a):
    """Blank connection requests to people who are not in the pipeline: a count only, no names."""
    if a.n < 1:
        refuse("n must be 1 or more")
    on = today(a)
    data["cold_requests"].append({"date": on.isoformat(), "n": int(a.n)})
    pc = pace(data, on, pending=False)
    return {"cold_requests_logged": int(a.n), "requests_today": pc["invites_today"], "requests_7d": pc["invites_7d"],
            "note": "counted in pace and the week's connection requests; not in acceptance (no names are stored)",
            **({"warnings": limit_warnings(data, on)} if limit_warnings(data, on) else {})}


def pace(data, on, pending=True):
    week_ago = on - dt.timedelta(days=6)
    month = on.strftime("%Y-%m")
    inv_today = inv_week = notes_month = 0
    for p in data["people"]:
        for t in p["touches"]:
            d = dt.date.fromisoformat(t["date"])
            if t["template"] in INVITES:
                inv_week += week_ago <= d <= on
                inv_today += d == on
            if t["template"] == "C2" and t["date"].startswith(month):
                notes_month += 1
    for x in data.get("cold_requests", []):
        d = dt.date.fromisoformat(x["date"])
        inv_week += x["n"] * (week_ago <= d <= on)
        inv_today += x["n"] * (d == on)
    dms_today = dms_on(data, on.isoformat())
    warn = []
    if inv_today > WARN["invites_day"]:
        warn.append(f"{inv_today} connection requests today (keep under {WARN['invites_day']})")
    if inv_week > WARN["invites_week"]:
        warn.append(f"{inv_week} connection requests in 7 days (the reported weekly cap is about 100; stay under {WARN['invites_week']})")
    lim = data["settings"].get("notes_limit", WARN["notes_month_free"])
    if not data["settings"].get("premium") and notes_month > lim:
        warn.append(f"{notes_month} personalised notes this month (free accounts get about {lim}; LinkedIn's possibly "
                    "stale Help page says 5); send blank requests (C1)")
    if dm_warning(dms_today):
        warn.append(dm_warning(dms_today))
    if pending:
        old = [p for p in data["people"] if p["stage"] == "warming" and any(t["template"] in INVITES for t in p["touches"])
               and (on - dt.date.fromisoformat(max(t["date"] for t in p["touches"] if t["template"] in INVITES))).days >= 21]
        if old:
            warn.append(f"{len(old)} invitation(s) pending 3+ weeks: withdraw them (this does not restore quota)")
    return {"invites_today": inv_today, "invites_7d": inv_week, "notes_this_month": notes_month, "dms_today": dms_today,
            "warnings": warn}


def cmd_pace(data, a):
    return pace(data, today(a))


def due_list(data, on, retention=False):
    out = [{"id": p["id"], "name": p["name"], "stage": p["stage"], "next": p["next_action"], "date": p["next_date"]}
           for p in data["people"] if p.get("next_date") and dt.date.fromisoformat(p["next_date"]) <= on
           and p["stage"] not in ("won", "lost")]
    res = {"due": sorted(out, key=lambda x: x["date"])}
    if retention:
        res["past_retention"] = [{"id": p["id"], "name": p["name"], "last": p["last_interaction"]} for p in data["people"]
                                 if dt.date.fromisoformat(p["retention_until"]) <= on and p["stage"] not in ("won",)]
    return res


def cmd_due(data, a):
    return due_list(data, today(a), a.retention)


def cmd_today(data, a):
    on = today(a)
    d = due_list(data, on, retention=True)
    waiting = [{"id": p["id"], "name": p["name"], "signal": p["signal"], "since": p["signal_date"],
                **({"suggest": REACTED_HINT} if p["signal"] == "sig:reacted" else {"suggest": FIT_HINT} if p["signal"] == "sig:fit" else {})}
               for p in data["people"] if p["stage"] in ("signal", "connected") and not p["touches"]]
    listed = {w["id"] for w in waiting}
    c_today = sum(c["n"] for c in data["comments"] if c["date"] == on.isoformat())
    n = data["settings"].get("posts_per_week", 3)
    posted = any(p.get("date") == on.isoformat() for p in data.get("posts", []))
    is_day = on.weekday() in POST_DAYS[n]
    post = ("posted today" if posted else f"a posting day ({n} posts a week): research, draft and render today's post, then put it on the daily page"
            if is_day else f"not a posting day ({n} posts a week: {POST_DAY_NAMES[n]})")
    return {"date": on.isoformat(), "0_post": post, "post_today": is_day and not posted,
            "1_comment": f"{c_today} substantive comments logged today; aim for 5–10 on your watch list (tiers A and B)",
            "2_reply": "reply to comments on your own recent posts; open a second exchange with the ones that fit",
            "3_signals_waiting": waiting, "4_follow_ups_due": [x for x in d["due"] if x["id"] not in listed],
            "retention_review": d["past_retention"], "pace": pace(data, on)}


def cmd_forget(data, a):
    p = find(data, a.id)
    data["people"] = [x for x in data["people"] if x is not p]
    data["suppressed"].append({"hash": url_hash(p["url"]), "date": today(a).isoformat()})
    return {"forgotten": a.id, "note": "record deleted; a one-way suppression hash is kept so they are never re-added"}


def week_counts(data, start):
    """Counts for the Monday–Sunday week from `start`. Acceptance is the mature cohort (see the module docstring)."""
    end = start + dt.timedelta(days=7)
    last = (end - dt.timedelta(days=1)).isoformat()
    inside = lambda s: bool(s) and start <= dt.date.fromisoformat(s) < end
    cs, ce = start - dt.timedelta(days=14), start - dt.timedelta(days=7)    # the cohort: the week two weeks before
    in_cohort = lambda s: cs <= dt.date.fromisoformat(s) < ce
    c = {"from": start.isoformat(), "to": (end - dt.timedelta(days=1)).isoformat(),
         "posts": sum(1 for x in data["posts"] if inside(x["date"])),
         "posts_by_format": {}, "posts_by_pillar": {},
         "comments": sum(x["n"] for x in data["comments"] if inside(x["date"])),
         "invites": 0, "cold_requests": 0, "notes": 0, "invited": 0,
         "cohort_from": cs.isoformat(), "cohort_to": (ce - dt.timedelta(days=1)).isoformat(), "cohort_sent": 0, "cohort_accepted": 0,
         "dms_started": 0, "dm_replied": 0, "follow_ups": 0,
         "call_asks": 0, "replies": 0, "conversations": 0, "qualified": 0, "calls_booked": 0, "calls_held": 0,
         "proposals": 0, "won": 0, "won_value": 0, "signals": 0, "signals_by_type": {}, "signals_timed": 0, "signals_answered": 0}
    for x in data.get("cold_requests", []):
        if inside(x["date"]):
            c["cold_requests"] += x["n"]
    c["invites"] += c["cold_requests"]
    for x in data["posts"]:
        if inside(x["date"]):
            c["posts_by_format"][x["format"]] = c["posts_by_format"].get(x["format"], 0) + 1
            if x["pillar"]:
                c["posts_by_pillar"][x["pillar"]] = c["posts_by_pillar"].get(x["pillar"], 0) + 1
    for p in data["people"]:
        if inside(p["signal_date"]):
            c["signals"] += 1; c["signals_by_type"][p["signal"]] = c["signals_by_type"].get(p["signal"], 0) + 1
            if p["signal"] != "sig:known":   # a list of people who know the builder is worked through, not timed
                first = min((t["date"] for t in p["touches"]), default=None)
                c["signals_timed"] += 1
                c["signals_answered"] += bool(first and first <= plus(p["signal_date"], 2))
        invited = dm_on = None
        for t in p["touches"]:
            if not inside(t["date"]):
                continue
            k = t["template"]
            c["invites"] += k in INVITES; c["notes"] += k == "C2"; c["dms_started"] += k in FIRST_DM
            c["follow_ups"] += k in ("F1", "F2"); c["call_asks"] += k == "D5"
            if k in INVITES and invited is None:
                invited = t["date"]
            if k in FIRST_DM and dm_on is None:
                dm_on = t["date"]
        # invited: people the builder sent their own request to this week (inbound requests are not theirs)
        own = p.get("signal") != "sig:inbound-connect"
        if invited and own:
            c["invited"] += 1
        # acceptance: the cohort sent two weeks earlier (every request 14+ days old), accepted by the week's last day
        if own and any(t["template"] in INVITES and in_cohort(t["date"]) for t in p["touches"]):
            c["cohort_sent"] += 1
            co = connected_on(p)
            c["cohort_accepted"] += bool(co and co <= last)
        rs = replies_of(p)
        if dm_on:
            c["dm_replied"] += any(r >= dm_on for r in rs) or reached(p, "conversation")
        in_week = [r for r in rs if inside(r)]
        c["replies"] += bool(in_week)
        sd = p["stage_dates"]
        # a real conversation: two or more replies from them, at least one this week (or qualified this week)
        c["conversations"] += bool((in_week and sum(1 for r in rs if r < end.isoformat()) >= 2) or inside(sd.get("qualified")))
        c["qualified"] += inside(sd.get("qualified"))
        c["calls_booked"] += inside(sd.get("call-booked"))
        c["calls_held"] += inside(sd.get("call-held"))
        c["proposals"] += inside(sd.get("proposal"))
        if inside(sd.get("won")):
            c["won"] += 1; c["won_value"] += p.get("value") or 0
    c["acceptance_rate"] = round(c["cohort_accepted"] / c["cohort_sent"], 3) if c["cohort_sent"] else None
    c["signals_answered_rate"] = round(c["signals_answered"] / c["signals_timed"], 3) if c["signals_timed"] else None
    c["reply_rate"] = round(c["dm_replied"] / c["dms_started"], 3) if c["dms_started"] else None
    return c


def cmd_week(data, a):
    start = parse_date(a.start, "--from") if a.start else last_full_week(today(a))
    return week_counts(data, start)


def read_connections_csv(path):
    """LinkedIn's Connections.csv starts with a few 'Notes:' lines before the header row."""
    try:
        lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError) as e:
        refuse(f"cannot read {path}: {e}")
    for i, line in enumerate(lines):
        if re.match(r"\s*\"?first name\"?\s*,", line, re.I):
            return list(csv.DictReader(lines[i:]))
    refuse("no header row (First Name, Last Name, URL, ...) found in the connections file")


def cmd_import_connections(data, a):
    rows = read_connections_csv(a.csv)
    by_url = {person_key(r.get("URL") or r.get("Url") or ""): r for r in rows}
    marked = []
    for p in data["people"]:
        r = by_url.get(person_key(p["url"]))
        if r and before(p["stage"], "connected"):
            on = today(a).isoformat()
            raw = (r.get("Connected On") or "").strip()
            for fmt in ("%d %b %Y", "%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y"):
                try:
                    on = dt.datetime.strptime(raw, fmt).date().isoformat(); break
                except ValueError:
                    pass
            enter(p, "connected", on); p["last_interaction"] = on
            marked.append(p["id"])
    return {"connections_in_file": len(rows), "pipeline_records_now_connected": marked,
            "note": "only people already in the pipeline were updated; the rest of the export is not stored"}


def tag(name, style):
    """Lower-case kebab-case with a family prefix (the AI Momentum Studio convention: src-*, status-*), or family:value."""
    fam, _, val = name.lower().replace(":", "-", 1).partition("-")
    return f"{fam}:{val}" if style == "colon" else f"{fam}-{val}"


# a stage whose name says it went badly is never the target of a positive LinkedIn stage
NEGATIVE = re.compile(r"\bno\b|\bnoshow\b|\bnot\b|lost|cancel|disqualif|unqualified|\bdead\b|abandon|declin|reject")
# whole-word patterns per LinkedIn stage, strongest first
STAGE_WORDS = [("call-booked", [r"\bbook(ed|ing)?\b", r"\b(scheduled|appointment|appt)\b",
                                r"\b(call|meeting|consult\w*|discovery|demo|strategy session)\b"]),
               ("call-held", [r"\bshow(ed|n)?\b", r"\b(held|attended|completed?|met)\b"]),
               ("proposal", [r"\bproposals?\b", r"\b(quoted?|offer( sent| made)?|committed|commit|negotiat\w*|contract( sent)?)\b"]),
               ("won", [r"\b(won|paid)\b", r"\b(closed won|client|customer|signed|enrolled|sold)\b"])]


def stage_words(name):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", name.lower()).split())


def split_stages(values):
    """--stages as separate names, or one comma-separated string (\"New Lead, Call Booked, Won\")."""
    if not values:
        return None
    if len(values) == 1 and "," in values[0]:
        values = values[0].split(",")
    return [" ".join(v.split()) for v in values if v.strip()]


def map_stages(stages, style="hyphen"):
    """Each LinkedIn stage from qualified on → a stage of the builder's existing pipeline, matched by whole words,
    in pipeline order, never onto a negative stage (No Show, Closed Lost, Cancelled ...). Returns (map, unmapped)."""
    words = [stage_words(s) for s in stages]
    neg = [bool(NEGATIVE.search(w)) for w in words]
    ok = [i for i in range(len(stages)) if not neg[i]] or [0]
    m = {"conversation": "stays in the LinkedIn log until qualified"}
    m["qualified"] = m["call-offered"] = stages[ok[0]]
    last, unmapped = ok[0], []
    held = STAGE_WORDS[1][1]
    for li, pats in STAGE_WORDS:
        hit = None
        for pat in pats:
            hit = next((i for i in ok if i >= last and re.search(pat, words[i])
                        and not (li == "call-booked" and any(re.search(h, words[i]) for h in held))), None)
            if hit is not None:
                break
        if hit is None:
            unmapped.append(li)
        else:
            last = hit
        m[li] = stages[last]
    lost = next((stages[i] for i in range(len(stages)) if re.search(r"\blost\b", words[i])), None) \
        or next((stages[i] for i in range(len(stages)) if re.search(r"disqualif|unqualified|not interested", words[i])), None)
    m["lost"] = lost or "mark the opportunity Lost (status, not a stage)"
    nur = next((stages[i] for i in range(len(stages)) if re.search(r"\bnurtur\w*\b", words[i])), None)
    m["nurture"] = nur or f"tag {tag('nurture-90d', style)}; leave the opportunity open or mark it Abandoned"
    return m, unmapped


def cmd_ghl_build(data, a):
    style = a.tag_style
    src = (a.source_tag or ("src:linkedin" if style == "colon" else "src-linkedin")).lower()
    tags = [src, *[tag(s, style) for s in SIGNALS], *[tag(f"fit-{x}", style) for x in "abc"],
            *[tag(f"msg-{x}", style) for x in ("d1", "r1", "fu1", "fu2")], tag("nurture-90d", style)]
    out = {"funnel": "LinkedIn Organic", "tags": list(dict.fromkeys(tags)),
           "custom_fields": [{"name": "LinkedIn URL", "dataType": "TEXT"}, {"name": "First LinkedIn signal", "dataType": "DATE"},
                             {"name": "LinkedIn signal link", "dataType": "TEXT"}, {"name": "Offer discussed", "dataType": "TEXT"}],
           "pipeline_mode": a.pipeline, "emails": [], "workflows": []}
    if a.pipeline == "existing":
        stages = split_stages(a.stages) or GENERIC_STAGES
        name = a.pipeline_name or "Sales Pipeline"
        out["pipeline"] = {"name": name, "stages": stages}
        out["stage_map"], out["unmapped"] = map_stages(stages, style)
        sm = out["stage_map"]
        out["note"] = (f"LinkedIn leads enter your existing pipeline '{name}' at '{sm['qualified']}' once qualified, tagged {src}, "
                       "so booked calls and wins stay in the numbers you already track. Pass --pipeline-name and --stages "
                       "with the builder's exact pipeline name and stage names (or --pipeline separate for a LinkedIn-only pipeline).")
        out["confirm"] = ("Show the builder this map and ask them to confirm each line before building: "
                          + "; ".join(f"{k} → {sm[k]}" for k in ("qualified", "call-booked", "call-held", "proposal", "won", "lost"))
                          + (f". No stage of '{name}' matched {', '.join(out['unmapped'])}: each falls back to the stage before; "
                             "ask which stage it should be, or add that stage in GoHighLevel" if out["unmapped"] else ""))
        test_stages = [out["stage_map"][s] for s in ("qualified", "call-booked", "call-held", "won")]
    else:
        stages = split_stages(a.stages) or SEPARATE_STAGES
        name = a.pipeline_name or "LinkedIn Organic"
        out["pipeline"] = {"name": name, "stages": stages}
        test_stages = stages
    out["launch_test"] = [f"Add yourself as a test contact with tag {src}",
                          f"Move the test contact through {' → '.join(dict.fromkeys(test_stages))} in the {name} pipeline",
                          "Delete the test contact"]
    return out


def cmd_list(data, a):
    return [{k: p.get(k) for k in ("id", "name", "company", "signal", "fit", "stage", "next_action", "next_date")}
            for p in data["people"] if not a.stage or p["stage"] == a.stage]


def cmd_settings(data, a):
    s = data["settings"]
    if a.premium:
        s["premium"] = a.premium == "yes"
    if a.notes_limit is not None:
        s["notes_limit"] = a.notes_limit
    if a.pillars:
        s["pillars"] = [" ".join(x.split()) for x in a.pillars if x.strip()]
    if getattr(a, "posts_per_week", None):
        s["posts_per_week"] = a.posts_per_week
    if a.basis:
        data["basis"] = a.basis.strip()
    if getattr(a, "_created", False):
        return {"created": a._path, "settings": s, "lawful_basis": data["basis"], "note": BASIS_NOTE}
    return s


def utf8_output():
    """Print as UTF-8 whatever the console's code page: a name such as Alić or the → in a stage map must not crash
    the script on Windows (cp1252), and a redirected ghl-build.json must be UTF-8 for ghl_push.py."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def main(argv=None):
    utf8_output()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    def mk(name):
        s = sub.add_parser(name)
        s.add_argument("path", nargs="?", help=f"the pipeline file (default {DEFAULT_PATH})")
        s.add_argument("--file", help=f"the pipeline file (default {DEFAULT_PATH})")
        s.add_argument("--date"); return s
    s = mk("add")
    for f in ("url", "signal"):
        s.add_argument("--" + f, required=True)
    s.add_argument("--name"); s.add_argument("--name-file"); s.add_argument("--role"); s.add_argument("--role-file")
    s.add_argument("--company"); s.add_argument("--company-file"); s.add_argument("--link"); s.add_argument("--note"); s.add_argument("--note-file")
    s.add_argument("--fit", choices=["A", "B", "C"], default="B")
    s.add_argument("--connected", action="store_true", help="already 1st-degree: start the record at stage connected")
    s = mk("touch"); s.add_argument("id"); s.add_argument("--template", required=True); s.add_argument("--text"); s.add_argument("--note")
    s.add_argument("--text-file"); s.add_argument("--note-file")
    s.add_argument("--force-stage", action="store_true")
    s = mk("reply"); s.add_argument("id"); s.add_argument("--note"); s.add_argument("--note-file")
    s = mk("connect"); s.add_argument("id")
    s = mk("move"); s.add_argument("id"); s.add_argument("stage"); s.add_argument("--note"); s.add_argument("--note-file"); s.add_argument("--value", type=float)
    s = mk("log-post"); s.add_argument("--url"); s.add_argument("--pillar"); s.add_argument("--format", required=True)
    s = mk("log-comments"); s.add_argument("n", type=int)
    s = mk("log-requests"); s.add_argument("n", type=int)
    mk("today"); s = mk("due"); s.add_argument("--retention", action="store_true"); mk("pace")
    s = mk("forget"); s.add_argument("id")
    s = mk("week"); s.add_argument("--from", "--start", dest="start")
    s = mk("import-connections"); s.add_argument("csv")
    s = mk("ghl-build"); s.add_argument("--pipeline", choices=["existing", "separate"], default="existing")
    s.add_argument("--pipeline-name"); s.add_argument("--stages", nargs="+")
    s.add_argument("--tag-style", choices=["hyphen", "colon"], default="hyphen"); s.add_argument("--source-tag")
    s = mk("list"); s.add_argument("--stage")
    for name in ("settings", "init"):
        s = mk(name); s.add_argument("--premium", choices=["yes", "no"]); s.add_argument("--notes-limit", type=int)
        s.add_argument("--pillars", nargs="+"); s.add_argument("--basis")
        s.add_argument("--posts-per-week", type=int, choices=(3, 5, 7), dest="posts_per_week")
    a = ap.parse_args(argv)
    from_files(a)
    if a.file and a.path and Path(a.file) != Path(a.path):
        refuse(f"two pipeline files given ({a.path} and --file {a.file}); pass one")
    path = a.file or a.path or DEFAULT_PATH
    a._path = str(path)
    creating = a.cmd in ("settings", "init")
    a._created = creating and not Path(path).exists()
    today(a)                                   # a bad --date is refused before anything is read or written
    if getattr(a, "start", None):
        parse_date(a.start, "--from")
    try:
        data = load(path, create=creating, on=today(a))
    except FileNotFoundError:
        refuse(f"no pipeline at {path}. Create it once with: li_pipeline.py settings {path} --premium yes|no "
               "(or init). If the builder's pipeline is elsewhere, pass that path.")
    fn = {"add": cmd_add, "touch": cmd_touch, "reply": cmd_reply, "connect": cmd_connect, "move": cmd_move, "log-post": cmd_log_post,
          "log-comments": cmd_log_comments, "log-requests": cmd_log_requests, "today": cmd_today, "due": cmd_due, "pace": cmd_pace, "forget": cmd_forget,
          "week": cmd_week, "import-connections": cmd_import_connections, "ghl-build": cmd_ghl_build, "list": cmd_list,
          "settings": cmd_settings, "init": cmd_settings}[a.cmd]
    out = fn(data, a)
    if a.cmd not in ("today", "due", "pace", "week", "ghl-build", "list"):
        save(path, data)
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
