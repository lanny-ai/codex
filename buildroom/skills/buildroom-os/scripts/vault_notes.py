#!/usr/bin/env python3
"""The vault step every Build Room session shares: find the notes worth reading before the questions, and file one
note after. It runs on the member's computer, reads nothing aloud and sends nothing anywhere.

  vault_notes.py detect [FOLDER]                       is this folder an Obsidian vault, and what does VAULT.md say
  vault_notes.py list   [FOLDER] --session SLUG        notes that look useful for this session: names only
        [--max N] [--exclude NAME ...] [--names-only] [--today YYYY-MM-DD] [--json]
  vault_notes.py note   [FOLDER] --session SLUG --summary "one line" [--made FILE ...] [--drew-on NOTE ...]
        [--sections "§5" ...] [--title "..."] [--date YYYY-MM-DD]      write one session note in memory/
  vault_notes.py topics [--markdown]                   what each of the 57 sessions looks for

What `list` touches: every folder VAULT.md or --exclude puts off limits is never entered. For the notes that are
left in standing permission mode it reads the file name, the folder, the date, the front matter at the top (tags, type, title, date) and the
heading lines, on this computer, to rank them. It keeps and prints nothing from inside a note: only the path, the
size, the date and which kind of note it looks like. In ask mode or with --names-only it does not open any file at all.
A folder is a vault when it holds a .obsidian folder or a VAULT.md. No vault: every command says so in one line,
changes nothing and exits 0.
Standard library only. No network.
"""
import argparse, json, os, re, sys, time
from datetime import date, datetime
from pathlib import Path

# BEGIN vault policy
"""Embedded in standalone helpers by sync-vault.py. Keep these functions dependency-free."""
import re
from pathlib import Path

SETTING = re.compile(r"^\s*(?:[-*]\s*)?\**\s*(sessions may read my notes|never read|session notes)\s*\**\s*:\s*\**\s*(.*?)\s*$", re.I)


def settings(root):
    out = {"read": "ask", "never": [], "notes": None}
    rules = root / "VAULT.md"
    closed = {"read": "never", "never": [], "notes": "off", "broken": True}  # rules nobody can read: open nothing
    if rules.is_symlink():
        return closed
    try:
        text = rules.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return out
    except (OSError, UnicodeError):
        return closed
    in_code = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = SETTING.match(line)
        if not m:
            if re.match(r"^[\s*#-]*never read\b", line, re.I):
                return closed
            continue
        key, val = m.group(1).lower(), m.group(2).strip().strip("`").strip()
        low = val.lower()
        if key == "sessions may read my notes":
            if low in ("never", "no", "off"):
                out["read"] = "never"
            elif out["read"] != "never":
                out["read"] = "always" if low == "always" else "ask"
        elif key == "never read":
            if not val:
                continue
            for raw in re.split(r"[,;]", val):
                name = raw.strip().strip("`").replace(chr(92), "/").strip("/")
                if name.lower() in ("none", "nothing"):
                    continue
                if not name or ".." in Path(name).parts or any(c in name for c in "*?[]"):
                    return closed
                out["never"].append(Path(name).as_posix())
        elif key == "session notes":
            out["notes"] = "off" if low.startswith(("off", "no", "never")) else "on" if low in ("on", "yes") else None
    return out


def vault_blocked(path, writing=False, work=False):
    """Is this file or folder off limits? Every VAULT.md above it counts, so choosing a subfolder never skips a rule.
    A shortcut (symlink) inside a vault is never followed. A shortcut above the vault is normal (a synced folder such
    as Dropbox can be one), so the rules are read at the real place it leads to.
    work=True is for the member's own Business File, drafts and saved place, named by them or made by a session, never
    for looking through notes: "Sessions may read my notes" and "Session notes" are about notes, so they do not count
    there. A folder under "Never read", a shortcut, and rules that cannot be read still block it."""
    import os
    p = Path(os.path.abspath(path))
    inside = False
    for parent in reversed([p, *p.parents]):
        if inside and parent.is_symlink():
            return True
        inside = inside or parent.is_dir() and any((parent / x).exists() or (parent / x).is_symlink() for x in (".obsidian", "VAULT.md"))
    p = Path(os.path.realpath(p))
    for parent in reversed([p, *p.parents]):
        if not parent.is_dir():
            continue
        rule = parent / "VAULT.md"
        if not rule.exists() and not rule.is_symlink():
            continue
        policy = settings(parent)
        if policy.get("broken") or not work and ((writing and policy["notes"] == "off") or (not writing and policy["read"] == "never")):
            return True
        rel = p.relative_to(parent).as_posix().casefold()
        for item in policy["never"]:
            name = item.casefold()
            if name in rel.split("/") or rel == name or rel.startswith(name + "/"):
                return True
    return p.is_file() and p.stat().st_nlink > 1
# END vault policy

CAP = 8          # notes listed, and so opened, in one session
RUN_CAP = 20     # one list for a whole Autopilot run (several sessions under one yes)
OLD_DAYS = 365   # a note older than this is shown with "old", so its date is said out loud
HEAD_BYTES = 262144  # how much of a note is scanned for heading lines
NOTE_TYPES = {".md", ".markdown", ".txt"}
BUSINESS_FILE = "BUILDROOM_BUSINESS_FILE.md"
RULES_FILE = "VAULT.md"
NOTES_DIR = "memory"
NOTE_TYPE = "session"
# Never offered as notes: what Build Room sessions and the toolkit write, the templates, and what watchers bring in
# (outside material the member has not promoted yet).
SKIP_DIRS = {"node_modules", "__pycache__", "venv", "backups", "discovery", "autopilot", "skills", "tools", "templates", "external", "memory"}
SKIP_FILES = {BUSINESS_FILE.lower(), RULES_FILE.lower(), "claude.md", "agents.md", "start-here.md"}
# The same reading of a private file name as the Discovery Engine's inventory.
SENSITIVE = re.compile(
    r"(passw|secret|credential|\.env\b|api[-_ ]?key|access[-_ ]?token|(ssh|license|private|recovery)[-_ ]?keys?\b|\bkeys\.(txt|md)$|id_rsa|"
    r"\btax(es)?\b|\b1040\b|\bw-?2\b|bank[-_ ]statement|account[-_ ]statement|\bp ?(&|and) ?l\b|profit[-_ ]and[-_ ]loss|"
    r"passport|\bssn\b|social[-_ ]security|medical[-_ ]record|health[-_ ]record|therapy|pay[-_ ]?stub|"
    r"divorce|custody|last[-_ ]will|license[-_ ]?scan|\bid[-_ ]?card|"
    r"(^|[\\/])(personal|private)([\\/]|$)|\bprivate\b|diary)", re.I)
SENSITIVE_SOFT = re.compile(r"diagnosis|payroll|salary|journal", re.I)
MARKETING = re.compile(r"offer|script|sales|program|page|copy|webinar|proposal|post|email|blog", re.I)
ARCHIVE = re.compile(r"(^|[\\/])(_?archive[ds]?|old|deprecated|retired)([\\/]|$)", re.I)

# The kinds of note a session can use: a plain label the member hears, and the words that suggest it.
KINDS = {
    "calls": ("call notes and transcripts", r"transcript|\bcalls?\b|meeting|zoom|\bconsult|conversation"),
    "objections": ("objections and lost deals", r"objection|lost[-_ ]deal|pushback|said[-_ ]no|too[-_ ]expensive|no[-_ ]?show|hesitat"),
    "proof": ("testimonials, client wins and results", r"testimonial|case[-_ ]?stud|\bwins?\b|results?\b|success[-_ ]stor|praise|kudos|before[-_ ]and[-_ ]after"),
    "clients": ("client notes, intake forms and client stories", r"client|customer|intake|avatar|\bica\b|\bpersonas?\b|audience|buyer"),
    "offers": ("past offers, proposals and pricing", r"offers?\b|proposal|pricing|\bprices?\b|package|program|guarantee|bonus"),
    "pages": ("past sales pages and page copy", r"sales[-_ ]?page|landing|offer[-_ ]?page|opt[-_ ]?in|\bcopy\b|headline|lead[-_ ]?magnet"),
    "faq": ("FAQs and the questions people ask", r"\bfaqs?\b|questions?\b|q&a|\bqa\b|enquir|inquir"),
    "emails": ("emails and sequences you have sent", r"e-?mails?\b|newsletter|sequence|broadcast|nurture|follow[-_ ]?up"),
    "voice": ("your own stories, talks and writing", r"\bstory\b|stories|\babout\b|\bbio\b|voice|essay|article|interview|origin"),
    "content": ("posts, content ideas and drafts", r"\bposts?\b|content|\bhooks?\b|carousel|\breels?\b|caption|draft"),
    "positioning": ("positioning, competitors and messaging", r"position|competitor|alternative|messag|tagline|differen|value[-_ ]?prop"),
    "numbers": ("funnel numbers, metrics and reports", r"funnel|traffic|conversion|metrics?\b|\bkpis?\b|numbers|stats|scorecard|dashboard|report"),
    "outreach": ("outreach messages, referral asks and partner notes", r"outreach|referral|prospect|\bdms?\b|network|pipeline|partner|\bleads?\b"),
    "sops": ("processes, checklists and how you do things", r"\bsops?\b|process|checklist|procedure|how[-_ ]to|workflow|playbook|runbook"),
    "team": ("roles, hiring and training notes", r"hiring|\bhires?\b|\broles?\b|\bjobs?\b|\bteam\b|training|onboarding|delegat"),
    "decisions": ("decisions, plans and goals", r"decision|\bplans?\b|goals?\b|strategy|roadmap|priorit|quarter|review"),
    "ideas": ("ideas, brainstorms and project notes", r"\bideas?\b|brainstorm|project|backlog|someday|experiment|\bspec\b|\bbrief\b"),
    "values": ("values, vision and what matters to you", r"values|vision|mission|purpose|compass|strengths?|energy|genius"),
    "events": ("past events, webinars and launches", r"launch|webinar|workshop|challenge|bootcamp|\bevents?\b|debrief|registr"),
    "talks": ("talks, podcasts and speaking", r"\btalks?\b|keynote|speak|podcast|\bstages?\b|panel|speech"),
    "ads": ("past ads and what ran", r"\bads?\b|campaign|creative|advert"),
    "video": ("video scripts and footage notes", r"video|youtube|\bshorts?\b|\breels?\b|footage|b[-_ ]?roll|shoot"),
    "search": ("reviews, search questions and listings", r"reviews?\b|google|\bseo\b|search|keyword|listing|\bmaps\b|citation"),
    "book": ("frameworks, chapters and long-form writing", r"framework|chapter|manuscript|\bbook\b|method|essay|article"),
    "brand": ("brand guides, colors and fonts", r"\bbrand|logo|colou?rs?\b|fonts?\b|typeface|style[-_ ]?guide"),
    "tasks": ("tasks, open loops and weekly reviews", r"\btasks?\b|to-?do|open[-_ ]loop|weekly|inbox|follow[-_ ]?ups?\b|waiting"),
    "local": ("services, hours, seasons and customer notes", r"services?\b|hours|season|holiday|customer|regulars?\b|visit|appointment"),
}

# What each of the 57 sessions looks for, from the inputs its own instructions name. Most useful kind first.
TOPICS = {
    "ad-studio": ["ads", "proof", "offers", "clients"],
    "agent-forge": ["sops", "ideas"],
    "audience-insight": ["calls", "clients", "objections", "faq"],
    "autopilot": ["clients", "calls", "offers", "positioning", "proof", "objections", "pages", "emails", "outreach", "faq"],
    "boardroom": ["decisions", "numbers", "offers"],
    "book-builder": ["book", "voice", "talks", "proof"],
    "brainstorm": ["ideas", "decisions"],
    "brainstorm-capture": ["ideas", "calls", "decisions"],
    "brand-kit": ["brand", "positioning"],
    "bring-them-back": ["local", "emails", "offers"],
    "brian-tracy": ["tasks", "decisions"],
    "build-it": ["ideas", "sops"],
    "cash-check": ["numbers", "local"],
    "command-day": ["tasks", "decisions"],
    "company-blueprint": ["sops", "team", "numbers"],
    "compass": ["values", "voice", "decisions"],
    "continuity": ["ideas", "decisions"],
    "copy-engine": ["voice", "emails", "proof", "pages"],
    "customer-care": ["faq", "sops", "local", "emails", "offers"],
    "decision-machine": ["emails", "objections", "faq", "proof"],
    "discovery-engine": ["offers", "clients", "proof", "voice", "calls", "positioning"],
    "event-launcher": ["events", "proof", "emails", "numbers"],
    "finish-it": ["ideas", "decisions"],
    "funnel-map": ["numbers", "emails", "pages", "offers"],
    "funnel-scorecard": ["numbers", "ads", "events"],
    "harv-eker": ["numbers", "decisions", "values"],
    "hiring-kit": ["team", "sops"],
    "idea-lab": ["ideas", "clients", "calls"],
    "ideal-client-avatar": ["calls", "clients", "objections", "proof"],
    "jack-canfield": ["decisions", "values"],
    "lead-capture": ["pages", "faq", "clients", "emails"],
    "leadgen": ["outreach", "clients", "proof", "content"],
    "linkedin": ["content", "voice", "proof", "clients"],
    "local-presence-audit": ["search", "local"],
    "margin-check": ["numbers", "offers", "local"],
    "never-miss-a-lead": ["faq", "local", "sops"],
    "obsidian": ["sops", "voice", "calls"],
    "offer-deep-dive": ["offers", "objections", "proof", "calls"],
    "offer-page-copy": ["proof", "clients", "faq", "pages", "offers"],
    "ops-dashboard": ["numbers", "sops", "decisions"],
    "os": [],
    "positioning-messaging": ["positioning", "clients", "calls", "offers"],
    "proof-engine": ["proof", "clients", "calls"],
    "sales-script": ["calls", "objections", "offers", "proof"],
    "search-answer-engine": ["faq", "search", "calls", "proof"],
    "signature-offer": ["offers", "clients", "proof", "calls"],
    "social-engine": ["content", "voice", "proof", "clients"],
    "sop-creator": ["sops", "team", "calls"],
    "source-watcher": ["decisions", "ideas"],
    "speaking-engine": ["talks", "voice", "proof", "events"],
    "training-docs": ["sops", "team"],
    "triage": ["ideas", "decisions"],
    "video-director": ["video", "proof", "voice", "content"],
    "webinar-builder": ["events", "talks", "objections", "proof", "faq"],
    "website-design-studio": ["brand", "pages", "proof"],
    "year-plan": ["decisions", "values", "tasks"],
    "youtube-engine": ["video", "faq", "content", "calls"],
}
# Sessions with vault steps of their own: those steps are the vault read, so this script lists nothing for them.
OWN_STEPS = {
    "customer-care": "its Truth Report asks once, by name, what it may read",
    "discovery-engine": "its own inventory and scope agreement (discover.py inventory)",
    "book-builder": "its own source scan (book_plan.py source scan), with the member choosing each note",
    "event-launcher": "its own read of past launch notes (launch_tracker.py obsidian-read) and its own write-back",
    "website-design-studio": "its own Design/ folder and taste vault",
    "obsidian": "the set-up itself: the first fill, one source at a time, through the quality gate",
    "source-watcher": "it writes outside material to External/ only and reads none of the member's notes",
}
# Sessions that read the Business File and nothing else.
NO_LOOK = {"os": "the navigator reads the Business File only and names the next session"}

def is_vault(root):
    return [m for m in (".obsidian", RULES_FILE) if (root / m).exists()]


def slug_of(name):
    """A session slug with or without the product prefix in front of it."""
    s = str(name).strip().lower()
    if s in TOPICS:
        return s
    rest = s.split("-", 1)[1] if "-" in s else s
    if rest in TOPICS:
        return rest
    sys.exit(f"Unknown session: {name}. Run 'topics' for the 50 names.")


def looks_private(rel):
    return bool(SENSITIVE.search(rel)) or bool(SENSITIVE_SOFT.search(rel) and not MARKETING.search(rel))


def head_of(path):
    """Front matter fields and heading lines, read on this computer for ranking only. Nothing else is kept."""
    meta, heads = {}, []
    try:
        with open(path, "rb") as f:
            text = f.read(HEAD_BYTES).decode("utf-8", errors="replace")
    except OSError:
        return meta, heads
    lines = text.splitlines()
    i = 0
    if lines and lines[0].strip() == "---":
        key = None
        for i in range(1, min(len(lines), 80)):
            ln = lines[i]
            if ln.strip() == "---":
                break
            m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", ln)
            if m:
                key = m.group(1).lower()
                meta[key] = m.group(2).strip()
            elif key and re.match(r"^\s+-\s+", ln):
                meta[key] = (meta.get(key, "") + " " + ln.strip()[1:].strip()).strip()
        else:
            i = 0
    fence = False
    for ln in lines[i:]:
        if ln.startswith("```"):
            fence = not fence
        elif not fence and re.match(r"^#{1,6}\s+\S", ln):
            heads.append(ln.lstrip("#").strip())
    return meta, heads


def day_of(meta, mtime):
    m = re.search(r"\d{4}-\d{2}-\d{2}", str(meta.get("date", "")))
    if m:
        try:
            return datetime.strptime(m.group(0), "%Y-%m-%d").date()
        except ValueError:
            pass
    return date.fromtimestamp(mtime)


def today_of(a):
    try:
        return datetime.strptime(a.today, "%Y-%m-%d").date() if getattr(a, "today", None) else date.today()
    except ValueError:
        sys.exit("--today is a date like 2026-12-17.")


def no_vault(root, as_json=False):
    if as_json:
        print(json.dumps({"vault": False, "folder": str(root)}))
    else:
        print("VAULT: no. This folder is not an Obsidian vault (no .obsidian folder and no VAULT.md). "
              "Say nothing about vaults and run the session exactly as written.")


def cmd_detect(a):
    root = Path(a.folder).expanduser()
    marks = is_vault(root) if root.is_dir() else []
    if not marks:
        return no_vault(root, a.json)
    s = settings(root)
    if a.json:
        print(json.dumps({"vault": True, "folder": str(root), "markers": marks, "rules_file": (root / RULES_FILE).is_file(), **s}, indent=1))
        return
    print(f"VAULT: yes ({', '.join(marks)}).")
    print("VAULT.md: " + ("present. Read it and follow it. It is the member's file: never overwrite it." if (root / RULES_FILE).is_file()
                          else "not there. Nothing is off limits by rule; ask before reading, as always."))
    print("Reading notes: " + {"ask": "ask each time (names first, then only what the member agrees to).",
                               "always": "the member's standing yes is in VAULT.md. Do not ask; say in one line which notes you read.",
                               "never": "VAULT.md says never. Open no note and do not ask."}[s["read"]])
    print("Never read: " + (", ".join(s["never"]) if s["never"] else "nothing named in VAULT.md."))
    print("Session notes: " + {"on": "on. Write one note in memory/ when the session finishes.", "off": "off. Write no session note and do not offer one.",
                               None: "not set. Offer once at the end, and add the line to VAULT.md only on the member's yes."}[s["notes"]])


def scan(root, kinds, excl, names_only, today, cap=CAP):
    # Shortlist by name first. Standing permission never expands the read budget.
    shortlist = None
    if not names_only:
        ranked, _, _ = scan(root, kinds, excl, True, today)
        shortlist = {r["path"] for r in ranked[:cap]}
    rows, private, left_out, matched_any = [], [], [], 0
    pats = [(k, KINDS[k][0], re.compile(KINDS[k][1], re.I)) for k in kinds]
    for dp, dns, fns in os.walk(root):
        rel_dir = Path(dp).relative_to(root)
        keep = []
        for x in sorted(dns):
            rel = (rel_dir / x).as_posix().lower()
            if x.lower() in excl or rel in excl or (not (Path(dp) / x).is_symlink() and (vault_blocked(Path(dp) / x) or (Path(dp) / x / "VAULT.md").exists())):
                left_out.append((rel_dir / x).as_posix() + "/")
            elif not x.startswith((".", "_")) and x.lower() not in SKIP_DIRS and not (Path(dp) / x).is_symlink():
                keep.append(x)
        dns[:] = keep
        for fn in sorted(fns):
            p = Path(dp) / fn
            rel = (rel_dir / fn).as_posix()
            if fn.lower() in excl or rel.lower() in excl:
                left_out.append(rel)
                continue
            if fn.startswith((".", "_")) or fn.lower() in SKIP_FILES or p.suffix.lower() not in NOTE_TYPES or p.is_symlink():
                continue
            if looks_private(rel):
                private.append(rel)
                continue
            try:
                st = p.stat()
            except OSError:
                continue
            if st.st_nlink > 1 or vault_blocked(p):
                continue
            if shortlist is not None and rel not in shortlist:
                continue
            meta, heads = ({}, []) if names_only else head_of(p)
            if str(meta.get("type", "")).strip().strip("\"'").lower() == NOTE_TYPE:
                continue  # a note a session filed: a record of work, never evidence about the business
            tags = " ".join(str(meta.get(k, "")) for k in ("tags", "type", "title", "domain", "transcript_source"))
            why, score = [], 0
            for i, (k, label, pat) in enumerate(pats):
                where = [w for w, text, pts in (("name", rel, 3), ("tags", tags, 2), ("headings", " | ".join(heads), 1)) if text and pat.search(text)]
                if where:
                    # the session's first kinds count for more, and a match in the name counts for more than one in a heading
                    score += (len(pats) - i) + sum({"name": 3, "tags": 2, "headings": 1}[w] for w in where)
                    why.append((label, where))
            if not why:
                continue
            matched_any += 1
            d = day_of(meta or {"date": fn}, st.st_mtime)
            old = (today - d).days > OLD_DAYS or bool(ARCHIVE.search(rel))
            rows.append({"path": rel, "kb": round(st.st_size / 1024, 1), "date": d.isoformat(), "old": old, "score": score - (3 if old else 0),
                         "why": [{"kind": l, "seen_in": w} for l, w in why]})
    rows.sort(key=lambda r: (-r["score"], -int(r["date"].replace("-", "")), r["path"]))
    return rows, sorted(private), sorted(left_out)


def cmd_list(a):
    root = Path(a.folder).expanduser()
    if not root.is_dir() or not is_vault(root):
        return no_vault(root, a.json)
    slugs = [slug_of(s) for s in a.session]
    s = settings(root)
    if vault_blocked(root):
        s["read"] = "never"
    a.names_only = a.names_only or s["read"] != "always"
    own = [x for x in slugs if x in OWN_STEPS]
    if own and len(slugs) == 1 and s["read"] != "never":
        msg = f"{own[0]} has vault steps of its own: {OWN_STEPS[own[0]]}. Follow those. They are the vault read for this session, so list nothing here and do not ask twice."
        print(json.dumps({"vault": True, "own_steps": own[0], "note": msg, "files": []}) if a.json else "OWN STEPS: " + msg)
        return
    kinds = list(dict.fromkeys(k for x in slugs for k in TOPICS[x]))
    if not kinds and s["read"] != "never":
        msg = "; ".join(f"{x}: {NO_LOOK.get(x, 'nothing to look for')}" for x in slugs)
        print(json.dumps({"vault": True, "files": [], "note": msg}) if a.json else "NO LOOK: " + msg + ". Open no note and say nothing about it.")
        return
    if s["read"] == "never":
        print(json.dumps({"vault": True, "read": "never", "files": []}) if a.json else
              "NEVER: VAULT.md says sessions never read the notes. Open no note, do not ask, and run the session as written.")
        return
    cap = a.max if a.max else (RUN_CAP if len(slugs) > 1 or "autopilot" in slugs else CAP)
    cap = max(1, min(cap, RUN_CAP))
    excl = {e.lower().strip("/\\").replace("\\", "/") for e in list(a.exclude) + s["never"]}
    rows, private, left_out = scan(root, kinds, excl, a.names_only, today_of(a), cap)
    shown = rows[:cap]
    if a.json:
        print(json.dumps({"vault": True, "folder": str(root), "sessions": slugs, "looking_for": [KINDS[k][0] for k in kinds], "read": s["read"], "cap": cap,
                          "files": [{k: v for k, v in r.items() if k != "score"} for r in shown], "more": len(rows) - len(shown),
                          "left_out": left_out, "looks_private_not_offered": private, "names_only": bool(a.names_only)}, indent=1))
        return
    print(f"Vault: {root}")
    print(f"Session: {', '.join(slugs)}. Looking for: {'; '.join(KINDS[k][0] for k in kinds)}.")
    if not shown:
        print("No note looks useful for this session. Open nothing, say nothing about the vault, and run the session as written.")
    else:
        looked = "file names and dates only" if a.names_only else "file names, dates, tags and headings only"
        print(f"\nNotes that look useful: {len(shown)} of {len(rows)} that matched ({cap} at most). This script looked at {looked}. {'No note has been read.' if a.names_only else 'Standing permission allowed local ranking.'}\n")
        for i, r in enumerate(shown, 1):
            print(f"  {i}. {r['date']}{'  old' if r['old'] else ''}  {r['kb']:>7} KB  {r['path']}")
            print("       looks like: " + "; ".join(f"{w['kind']} ({', '.join(w['seen_in'])})" for w in r["why"]))
        if len(rows) > len(shown):
            print(f"\n  ... and {len(rows) - len(shown)} more that matched, not offered this session.")
    if left_out:
        print(f"\nOff limits, not looked at ({len(left_out)}): " + ", ".join(left_out))
    if private:
        print(f"\nLooks private, so not offered ({len(private)}): " + ", ".join(private[:15]) + (" ..." if len(private) > 15 else ""))
    if shown:
        print("\nNEXT: " + ("VAULT.md holds the member's standing yes. Read these, then tell the member in one line which notes you read."
                            if s["read"] == "always" else
                            "show the member these names with the one line on why, and open only the ones they say yes to. Any note marked old: say its date when you use it."))


def inside(root, raw):
    """A path the member's session named, as a path inside the vault, or None."""
    p = Path(raw).expanduser()
    p = p if p.is_absolute() else root / p
    try:
        rel = p.resolve().relative_to(root.resolve())
    except (OSError, ValueError):
        return None
    return rel if (root / rel).is_file() else None


def wiki(rel):
    """An Obsidian link the way the Event Launcher writes them: no extension for a note, the full name for any other file."""
    return f"[[{rel.with_suffix('').as_posix()}]]" if rel.suffix.lower() == ".md" else f"[[{rel.as_posix()}]]"


def cmd_note(a):
    root = Path(a.folder).expanduser()
    if not root.is_dir() or not is_vault(root):
        return no_vault(root)
    slug = slug_of(a.session)
    s = settings(root)
    if s["notes"] == "off" or vault_blocked(root / NOTES_DIR, writing=True):
        print("OFF: VAULT.md says session notes are off. Nothing written. Do not offer one.")
        return
    summary = " ".join((a.summary or "").split())
    if not summary:
        sys.exit("FIX: say in one line what the session made (--summary).")
    if re.search("[\u2012-\u2015\u2212]", summary + (a.title or "")):
        sys.exit("FIX: no long dashes in the note. Use a comma or a period.")
    bad, made, drew = [], [], []
    for raw, into in [(x, made) for x in a.made] + [(x, drew) for x in a.drew_on]:
        rel = inside(root, raw)
        if rel is None:
            bad.append(raw)
        elif rel.name == BUSINESS_FILE:
            continue  # named under "Business File sections updated", never linked as something made
        elif rel not in into:
            into.append(rel)
    if bad:
        sys.exit("FIX: these are not files inside this vault, so they cannot be linked: " + ", ".join(bad) + ". Link only files that exist.")
    try:
        day = datetime.strptime(a.date, "%Y-%m-%d").date() if a.date else date.today()
    except ValueError:
        sys.exit("FIX: --date is a date like 2026-12-17.")
    folder = root / NOTES_DIR
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        sys.exit(f"FIX: {NOTES_DIR} in this vault is not an ordinary folder. Nothing written.")
    folder.mkdir(exist_ok=True)
    n, out = 1, folder / f"{day.isoformat()}-{slug}.md"
    while out.exists():  # a member's file, or an earlier note, is never written over
        n += 1
        out = folder / f"{day.isoformat()}-{slug}-{n}.md"
    title = " ".join((a.title or f"{slug.replace('-', ' ').capitalize()} session").split()).replace('"', "'")
    lines = ["---", f'title: "{title}"', f"type: {NOTE_TYPE}", f"date: {day.isoformat()}", f"source: {slug} session", f"tags: [session-note, {slug}]", "---",
             "## TL;DR", summary, "", "## What was made"]
    lines += [f"- {wiki(r)}" for r in made] or ["- Nothing was saved as a file in this vault."]
    lines += ["", "## Notes it drew on"] + ([f"- {wiki(r)}" for r in drew] or ["- None. The session worked from the Business File and your answers."])
    lines += ["", "## Business File sections updated", "- " + (", ".join(a.sections) if a.sections else "None"), ""]
    if (root / BUSINESS_FILE).is_file():
        lines += ["## Related", f"- [[{Path(BUSINESS_FILE).stem}]]", ""]
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out.relative_to(root).as_posix()} ({len(made)} made, {len(drew)} notes linked). No other note was changed.")


def table():
    rows = []
    for slug in sorted(TOPICS):
        what = "; ".join(KINDS[k][0] for k in TOPICS[slug]) or "nothing"
        how = ("own steps: " + OWN_STEPS[slug]) if slug in OWN_STEPS else ("no look: " + NO_LOOK[slug]) if slug in NO_LOOK else "shared step"
        rows.append((slug, what, how))
    return rows


def cmd_topics(a):
    if a.markdown:
        print("| Session | Notes worth looking for | How |\n|---|---|---|")
        for slug, what, how in table():
            print(f"| `{slug}` | {what} | {how} |")
        return
    for slug, what, how in table():
        print(f"{slug}: {what}  [{how}]")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("detect"); p.add_argument("folder", nargs="?", default="."); p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_detect)
    p = sub.add_parser("list"); p.add_argument("folder", nargs="?", default="."); p.add_argument("--session", nargs="+", required=True)
    p.add_argument("--max", type=int); p.add_argument("--exclude", nargs="*", default=[]); p.add_argument("--names-only", action="store_true")
    p.add_argument("--today"); p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_list)
    p = sub.add_parser("note"); p.add_argument("folder", nargs="?", default="."); p.add_argument("--session", required=True); p.add_argument("--summary")
    p.add_argument("--made", nargs="*", default=[]); p.add_argument("--drew-on", nargs="*", default=[]); p.add_argument("--sections", nargs="*", default=[])
    p.add_argument("--title"); p.add_argument("--date"); p.set_defaults(fn=cmd_note)
    p = sub.add_parser("topics"); p.add_argument("--markdown", action="store_true"); p.set_defaults(fn=cmd_topics)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
