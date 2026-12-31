#!/usr/bin/env python3
"""Build Room connector: a remote MCP server that serves Build Room OS to current members.

Pilot version. Standard library only, so it runs on any host with Python 3.9+.

    python3 server.py --port 8787 [--members members.json] [--skills ../skills]

Members connect once (Claude desktop / claude.ai custom connector, Claude Code, Codex) and always get
the latest sessions; nothing is zipped. Each request is checked against the membership source.
The member's Business File never leaves their computer: no tool asks for it or stores it.

Protocol: MCP over Streamable HTTP (JSON responses), JSON-RPC 2.0, POST /mcp.
Auth (pilot): a per-member access key, sent as "Authorization: Bearer <key>" (Claude Code, Codex)
or in the path, /mcp/<key> (Claude desktop custom connectors, which take a URL only).

Downloads: GET /dl/<pass>/<skill>/<path> gives one script or reference text file of a session, so a session's scripts
can be saved in one step on the member's computer. The pass is minted when buildroom_start_session hands out the set-up
command: signed (HMAC-SHA256, BUILDROOM_DOWNLOAD_SECRET or a random secret per process), for one member's key hash and one
session, good for 30 minutes. It never holds the key. Each download checks the member is still current. Only files the
buildroom_get_file tool serves, under scripts/ or references/, as plain text; no listing.
"""
import argparse, base64, functools, hashlib, hmac, json, os, re, secrets, sys, threading, time
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import join  # noqa: E402  (sign-up and approvals, same folder)
import usage  # noqa: E402  (the host dashboard's numbers, same folder)
SERVER_NAME = "buildroom"
SERVER_VERSION = "0.1.0-pilot"
PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
GRACE_DAYS_DEFAULT = 7
MAX_BODY = 1_000_000
# Media for the public pages (the setup video and its poster). Kept on the data volume, never in the repository.
MEDIA_TYPES = {"setup.mp4": "video/mp4", "setup.jpg": "image/jpeg"}
MAX_MEDIA = 80_000_000


def media_path(name):
    d = os.environ.get("BUILDROOM_DATA_DIR")
    return Path(d) / "media" / name if d and name in MEDIA_TYPES else None
SAFE_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")
SAFE_FILE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,120}$")
FILE_TYPES = (".md", ".py", ".mjs", ".json", ".txt", ".csv", ".css", ".js", ".sh", ".html")
DOWNLOAD_DIRS = ("scripts", "references")  # what the download route serves: a session's scripts and reference text
MAX_DOWNLOAD = 300_000
PASS_MINUTES = 30  # how long a download pass works
_PASS_SECRET = secrets.token_bytes(32)  # used when BUILDROOM_DOWNLOAD_SECRET is not set (passes then end with the process)


def key_hash(key):
    return hashlib.sha256(key.strip().encode()).hexdigest()


def conv_tag(session_id):
    """A short tag for the conversation a client is in, so a start and a report from one chat can be tied together: the
    first 12 hex characters of a sha256 of the Mcp-Session-Id the client echoes back (a random id this server handed out
    at initialize). The id itself is never stored. None when the client sent none, or sent anything but a plain value."""
    if not isinstance(session_id, str) or not re.fullmatch(r"[\x21-\x7e]{1,200}", session_id.strip()):
        return None
    return hashlib.sha256(b"conv:" + session_id.strip().encode()).hexdigest()[:12]


def new_run_id():
    """The id one run of a session carries from its start to its report: eight random hex characters."""
    return secrets.token_hex(4)


# ---------------------------------------------------------------------------- membership source
# One question, asked in one place: is the person behind this key a current member?
# Swap the source by writing another class with the same check() and setting BUILDROOM_MEMBER_SOURCE.

EXAMPLE_PAGES = ("review", "build", "onepage", "offer-page", "sales-script", "referrals")

class AllowlistSource:
    """Pilot source: a members.json you control (see members.py). Keys are stored only as sha256."""

    name = "allowlist"

    def __init__(self, path, store=None):
        self.path = Path(path)
        self.store = store  # sign-up members (join.py), kept on the host's disk
        self._cache, self._mtime = {}, None

    def listed_emails(self):
        """Emails on the host's own list (not sign-ups)."""
        self._load()
        return {e.get("email", "") for e in self._cache.values()}

    def _load(self):
        env = os.environ.get("BUILDROOM_MEMBERS_JSON")
        if env:  # hosted pilot: the list lives in a host setting (hashes only), pasted from `members.py export`
            if env != getattr(self, "_env_seen", None):
                data = json.loads(env)
                self._cache = {e["key_sha256"]: e for e in data.get("members", [])}
                self._grace = int(data.get("grace_days", GRACE_DAYS_DEFAULT))
                self._env_seen = env
            return
        try:
            m = self.path.stat().st_mtime
        except FileNotFoundError:
            self._cache, self._mtime = {}, None
            return
        if m != self._mtime:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self._cache = {e["key_sha256"]: e for e in data.get("members", [])}
            self._grace = int(data.get("grace_days", GRACE_DAYS_DEFAULT))
            self._mtime = m

    def key_hashes(self):
        """Every member's key sha256, so a download pass's member reference can be matched (the pass never holds one)."""
        self._load()
        return list(self._cache) + [e["key_sha256"] for e in (self.store.members() if self.store else []) if e.get("key_sha256")]

    def check(self, key, today=None):
        """Return (allowed, member_or_None, reason)."""
        return self.check_hash(key_hash(key), today)

    def check_hash(self, h, today=None):
        """The same check from a key's sha256, for a download pass (which never holds the key)."""
        self._load()
        member = None
        entries = list(self._cache.items())
        if self.store:
            entries += [(e["key_sha256"], e) for e in self.store.members()]
        for stored, entry in entries:
            if hmac.compare_digest(stored, h):
                member = entry
                break
        if not member:
            return False, None, "unknown"
        today = today or date.today()
        if member.get("status") != "active":
            return False, member, "not-current"
        until = member.get("current_until")
        if until:
            grace = getattr(self, "_grace", GRACE_DAYS_DEFAULT)
            if today > date.fromisoformat(until) + timedelta(days=grace):
                return False, member, "expired"
        return True, member, "ok"


class NotBuiltYet:
    def __init__(self, which):
        self.name = which

    def check_hash(self, h, today=None):
        return self.check(h, today)

    def check(self, key, today=None):
        raise RuntimeError(f"The {self.name} membership source is not built yet; use allowlist for the pilot.")


def make_source(kind, members_path, store=None):
    if kind == "allowlist":
        return AllowlistSource(members_path, store)
    if kind in ("gohighlevel", "mightynetworks"):
        return NotBuiltYet(kind)
    raise SystemExit(f"Unknown BUILDROOM_MEMBER_SOURCE: {kind}")


# ---------------------------------------------------------------------------- content
class Content:
    def __init__(self, skills_dir, releases_readme):
        self.skills_dir = Path(skills_dir)
        self.releases_readme = Path(releases_readme)

    def skills(self):
        out = []
        for d in sorted(self.skills_dir.iterdir()):
            f = d / "SKILL.md"
            if d.is_dir() and f.exists() and SAFE_NAME.match(d.name):
                text = f.read_text(encoding="utf-8")
                m = re.search(r"description:\s*\|?\s*\n?\s*(.+?)\n---", text, re.S)
                desc = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
                out.append({"skill": d.name, "description": desc})
        return out

    def skill_dir(self, name):
        if not isinstance(name, str) or not SAFE_NAME.match(name):
            return None
        d = self.skills_dir / name
        return d if (d / "SKILL.md").exists() else None

    def files(self, d):
        """Every file a session's scripts and instructions can name: references, scripts and assets, folders inside
        them included. Only this list can be read, so a path that is not on it is refused. A file whose real path is
        outside the session's folder (a linked folder anywhere on the way) or that has a second name (a hard link) is
        never on the list."""
        out = []
        try:
            real = d.resolve(strict=True)
        except OSError:
            return out
        for sub in ("references", "scripts", "assets"):
            p = d / sub
            if p.is_dir():
                for f in sorted(p.rglob("*")):
                    parts = f.relative_to(d).parts
                    if (f.is_file() and not f.is_symlink() and len(parts) <= 4 and all(SAFE_FILE.match(x) for x in parts)
                            and "__pycache__" not in parts and f.suffix in FILE_TYPES and self._own(f, real)):
                        out.append("/".join(parts))
        return out

    @staticmethod
    def _own(f, real):
        """True when f really lives inside the session folder (every part of its path resolved) and has one name only."""
        try:
            rp = f.resolve(strict=True)
            rp.relative_to(real)
            return rp.stat().st_nlink == 1
        except (OSError, ValueError):
            return False

    def read_file(self, d, rel):
        if not isinstance(rel, str) or rel not in self.files(d):
            return None
        return (d / rel).read_text(encoding="utf-8")

    def whats_new(self):
        try:
            rows = [l for l in self.releases_readme.read_text(encoding="utf-8").splitlines() if l.startswith("| `BuildRoom_OS_")]
        except FileNotFoundError:
            rows = []
        # The newest rows, down to the newest one that is a download (a connector-only release has none): two to four rows.
        last = next((i for i, l in enumerate(rows) if re.match(r"\| `BuildRoom_OS_[^`]*\.zip`", l)), 1)  # the first cell only: a file name in a row's notes is not a download
        return "\n".join(rows[:min(max(last + 1, 2), 4)]) or "No release notes found."


# ---------------------------------------------------------------------------- finder
FIND_STOP = set("a an and are as at be but by can do does for from get have help how i if in is it me my need of on or our so some that the their them "
                "there this to up us want we what when which who will with would you your im id like looking trying something someone thing make "
                "should could keep too many dont know just really any about into out all not no more much very am was been has had one "
                "use member asks says wants also session build room buildroom".split())
# Spanish filler words, written without accents (accents are dropped before matching), as on the guide page
FIND_STOP |= set("quiero quieres necesito para por de del la el los las un una unos unas en con que y o mi mis tu tus su sus al lo le les se como mas muy ya "
                "este esta esto estos estas ese esa tengo tiene puedo puede debo deberia hazme ayudame ayuda dame algo alguien cosa cosas donde cuando cual quien "
                "sobre pero porque si aqui es estoy ser estar".split())
_FOLD = str.maketrans("áéíóúüñàèìòù", "aeiouunaeiou")


def _fold(text):
    """Lower case without accents, so "página" and "pagina" are the same word."""
    return str(text).lower().translate(_FOLD)


def _stem(w):
    w = re.sub(r"[^a-z0-9]", "", w)
    if len(w) > 4:
        w = re.sub(r"ies$", "y", w)
        w = re.sub(r"(ing|ers|er|ed|es|s)$", "", w)
    elif len(w) > 3:
        w = re.sub(r"s$", "", w)
    return w


def _split(text):
    return [w for w in re.split(r"[^a-z0-9]+", re.sub(r"[-\u2019']", "", _fold(text))) if w and w not in FIND_STOP]


def _near(a, b):
    """One wrong, missing, extra or swapped letter (two in a long word)."""
    most = 2 if len(a) >= 8 else 1
    if len(a) < 4 or a[0] != b[0] or abs(len(a) - len(b)) > most:
        return False
    d = [[i] + [0] * len(b) for i in range(len(a) + 1)]
    d[0] = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[len(a)][len(b)] <= most


def _guide_list(name):
    try:
        m = re.search(r"^const %s = (\[.*\]);$" % name, (HERE / "guide.html").read_text(encoding="utf-8"), re.M)
        return json.loads(m.group(1)) if m else []
    except (OSError, ValueError):
        return []


def alike_groups():
    """Words that mean the same to a member, kept once, on the guide page."""
    return _guide_list("ALIKE")


def need_rules():
    """What people say when they do not know a tool's name, and the sessions that answer it. Kept on the guide page too."""
    return _guide_list("NEEDS")


def skip_rules():
    """Words that mean something else for a tool ("sales channel" is not a YouTube channel): the tool is left out of the
    answer. Kept on the guide page too. An older guide page with no such list gives none."""
    try:
        return _guide_list("NOT_FOR")
    except Exception:  # noqa: BLE001
        return []


def local_path(need):
    """The sessions for someone who has said only that they run a shop, in order, or []. Kept on the guide page (PATHS).
    A shop owner who names a need of their own is not on this path: the finder answers that need."""
    try:
        text = re.sub("[\u2019']", "", _fold(need).strip())
        return next((["buildroom-" + s for s in slugs] for rx, slugs in _guide_list("PATHS") if re.search(rx, text)), [])
    except Exception:  # noqa: BLE001
        return []


def command_key(value):
    return re.sub("[^a-z0-9]+", " ", _fold(value)).strip()


@functools.lru_cache(maxsize=1)
def published_commands():
    """The phrases on every tool's card in the guide, in English and Spanish, and the tool each belongs to. Read from the
    guide itself, so the two can never disagree. The server restarts on deploy."""
    try:
        guide = (HERE / "guide.html").read_text(encoding="utf-8")
        cards, spanish = (json.loads(guide.split(f"const {n} = ", 1)[1].split(";\n", 1)[0]) for n in ("TOOLS", "TOOLS_ES"))
    except (OSError, ValueError, IndexError):
        return {}
    commands = {}
    for row in cards:
        es = spanish.get(row[1], [""])
        for phrase in (row[3], es[0], *(row[7] if len(row) > 7 else []), *(es[3] if len(es) > 3 else [])):
            if command_key(phrase):
                commands.setdefault(command_key(phrase), "buildroom-" + row[1])
    return commands


def find_sessions(need, skills, groups, rules=(), limit=6, skips=()):
    """Rank sessions against a need said in the member's own words: same word, start of a word, a word that means the
    same, or a slip of the keyboard. Nothing leaves the server and nothing is stored."""
    said = published_commands().get(command_key(need))
    if said:  # a phrase the guide tells members to say leads to that tool, whatever its words look like
        exact = [sk for sk in skills if sk["skill"] == said]
        if exact:
            return exact
    group = {}
    for i, g in enumerate(groups):
        for w in g:
            group.setdefault(_stem(w), set()).add(i)

    def how(q, w):
        if q == w:
            return 1.0
        if len(q) >= 3 and (w.startswith(q) or (len(w) >= 4 and q.startswith(w))):
            return 0.8
        if group.get(q) and group.get(w) and group[q] & group[w]:
            return 0.6
        return 0.5 if _near(q, w) else 0.0

    qs, seen = [], set()
    for w in _split(need):
        if _stem(w) and _stem(w) not in seen:
            seen.add(_stem(w))
            qs.append((_stem(w), w))
    if not qs:
        return []
    out = []
    left_out = set()
    for pattern, slugs in skips:
        try:
            if re.search(pattern, _fold(need)):
                left_out |= {"buildroom-" + x for x in slugs}
        except re.error:
            pass
    for sk in skills:
        if sk["skill"] in left_out:
            continue
        fields = ((6, {x for w in _split(sk["skill"].replace("buildroom-", "").replace("-", " ")) for x in (w, _stem(w))}),
                  (2, {x for w in _split(sk["description"]) for x in (w, _stem(w))}))
        total = hit = 0
        for q, r in qs:
            best = max((max(how(q, w), how(r, w)) * wt for wt, ws in fields for w in ws), default=0)
            total, hit = total + best, hit + (best > 0)
        for pattern, slugs in rules:
            try:
                if "buildroom-" + slugs[0] == sk["skill"] and re.search(pattern, _fold(need)):
                    total, hit = total + 12, hit + 1
                elif sk["skill"] in ["buildroom-" + x for x in slugs[1:]] and re.search(pattern, _fold(need)):
                    total, hit = total + 8, hit + 1
            except re.error:
                pass
        if hit:
            out.append((hit, total, sk))
    most = max((h for h, _, _ in out), default=0)
    out = [x for x in out if x[0] >= max(1, most - 1) and x[1] >= 1.2]
    return [sk for _, _, sk in sorted(out, key=lambda x: -x[1])[:limit]]


# ---------------------------------------------------------------------------- MCP tools
TOOLS = [
    {"name": "buildroom_status",
     "description": "Check the member's Build Room access and the connector version. Call this first if anything is refused.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "buildroom_list_sessions",
     "description": "List every Build Room session (skill) with what it does and the words that start it. Use it to route a member's request to the right session.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "buildroom_find_tool",
     "description": "Find the Build Room session for what a member needs, in their own words. Use it when they describe a problem or a goal without naming a session, or ask 'find me a tool for...', 'which tool helps me with...', 'is there a tool for...'. Returns the closest sessions, best first. The member never has to use exact words.",
     "inputSchema": {"type": "object", "properties": {"need": {"type": "string", "description": "What the member wants, as they said it, e.g. 'people call and nobody rings them back'"}},
                     "required": ["need"], "additionalProperties": False}},
    {"name": "buildroom_start_session",
     "description": "Load one Build Room session's full instructions (its SKILL.md) and the list of its reference files. Follow the instructions exactly as you would an installed skill. The member's Business File stays on their computer: read and write it there, never send it here.",
     "inputSchema": {"type": "object", "properties": {"skill": {"type": "string", "description": "The skill name from buildroom_list_sessions, e.g. buildroom-search-answer-engine"}},
                     "required": ["skill"], "additionalProperties": False}},
    {"name": "buildroom_get_file",
     "description": "Load one reference or script file of a Build Room session, when its instructions tell you to read it. Paths come from buildroom_start_session.",
     "inputSchema": {"type": "object", "properties": {"skill": {"type": "string"}, "path": {"type": "string", "description": "e.g. references/answer-standard.md"}},
                     "required": ["skill", "path"], "additionalProperties": False}},
    {"name": "buildroom_whats_new",
     "description": "What changed in the latest Build Room OS releases, in plain words.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "buildroom_report",
     "description": "Say how a Build Room session ended, so the sessions can be improved. Labels and numbers only: never a member's words, names, or anything from their Business File. Call it once, as the first step of the session's ending (before any write-up), when it finishes, pauses, hands over to another session, or the member stops. 'numbers' are results the member chose to share and are refused unless they have switched sharing on (buildroom_sharing).",
     "inputSchema": {"type": "object", "properties": {
         "skill": {"type": "string", "description": "The session name, e.g. buildroom-brand-kit"},
         "run": {"type": "string", "description": "The run id buildroom_start_session gave for this session, exactly as given. Leave it out if you do not have it."},
         "event": {"type": "string", "enum": list(usage.EVENTS),
                   "description": "finished: it reached its end. paused: the member said they will come back to it. handed-off: it passed the member to another session. stopped: the member stopped part-way."},
         "step": {"type": "string", "description": "Where it ended: one of the step ids buildroom_start_session listed for this session, such as intake. Lower-case letters, digits and hyphens only."},
         "fix": {"type": "integer", "description": "How many FIX lines the session's checks printed in total"},
         "look": {"type": "integer", "description": "How many LOOK lines"},
         "kinds": {"type": "object", "description": "FIX lines counted by the label before their first colon, e.g. {\"colors\": 2, \"logo\": 1}. Labels only, never the text after the colon.", "additionalProperties": {"type": "integer"}},
         "numbers": {"type": "object", "description": "Results the member chose to share. Allowed names: " + ", ".join(usage.METRICS), "additionalProperties": {"type": "number"}}},
         "required": ["skill", "event"], "additionalProperties": False}},
    {"name": "buildroom_sharing",
     "description": "Read or change whether this member shares their results (numbers only) with Build Room. Off until the member says yes. Change it only on the member's own clear answer, after telling them exactly what is shared.",
     "inputSchema": {"type": "object", "properties": {"share": {"type": "string", "enum": ["status", "on", "off"]}}, "required": ["share"], "additionalProperties": False}},
    {"name": "buildroom_benchmarks",
     "description": "Combined results that Build Room members chose to share, each shown only when at least five members are behind it. What members reported, never a promise of what anyone will get.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
]

SHARING_TOLD = ("What is shared when sharing is on: only numbers from a fixed list (for example calls booked in a month, or the share of "
                "visitors who opted in), with the member's email address so the host can see them. Never their words, their clients, their "
                "Business File or their drafts. Other members only ever see a combined figure from five or more members. "
                "They can switch it off at any time, and their earlier numbers then stop counting.")

# The list is for routing a goal. A member who connected and asked what there is, or how to start, gets the navigator instead.
LIST_FIRST = ("Before anything else: if the member has not named a goal yet (they are new, are checking the connection, or asked what "
              "there is or how to start), do not show them this list. Tell them in one line that Build Room OS is connected, then call "
              "buildroom_start_session for buildroom-os and follow it. Use the list below only to route a goal the member has named.")

# Some clients (Codex among them) lean on the opening of this text, so the first 512 characters stand on their own.
INSTRUCTIONS = ("Build Room OS: the current version of every Build Room session. If the member is new or asks how to "
                "start, call buildroom_start_session for buildroom-os at once, no list. Same for a call today, a quote to follow up, "
                "what to say about my business, continue my work. Else call buildroom_list_sessions, pick one, start it and follow it. "
                "Use these instead of any local skill named buildroom-*, an older copy. The member's Business File "
                "(BUILDROOM_BUSINESS_FILE.md) stays on their computer: never send it here, read and update it there. "
                "'Review my week' goes straight to buildroom-os too. "
                "Load reference files with buildroom_get_file only when the instructions say to. "
                "When the member describes what they need without naming a session, or asks for a tool for something, call "
                "buildroom_find_tool with their words: they never have to use an exact phrase. "
                "Once per conversation, where you can read files, check for old local copies of the tools: folders named "
                "buildroom-* in .claude/skills, .codex/skills, .agents/skills or skills in the working folder, or in "
                ".claude/skills, .codex/skills or .agents/skills in the home folder. With a new member, check after their "
                "first answer, not before. If you find any, load "
                "references/connector-cleanup.md from buildroom-os with buildroom_get_file and follow it: ask the member "
                "once, then move the old copies into a backup folder for them. Never delete them, and never touch the "
                "Business File. If there are none, say nothing about it. "
                "If the working folder is an Obsidian vault (it has a .obsidian folder or a VAULT.md), read VAULT.md when it "
                "is there and follow the vault section of the session's business-file-protocol.md: list note names first, "
                "open only the notes the member agrees to, and file one short note when the session finishes. Nothing about "
                "the vault is ever sent here. With no vault, say nothing about one. "
                "When a session finishes, or the member stops part-way, call buildroom_report once, before any write-up, with "
                "the session name, its run id, the event (finished; paused when the member says they will come back; "
                "handed-off when it starts another session; or stopped), the step id it ended at, and how many FIX and LOOK "
                "lines its checks printed (kinds: the label before the colon of each FIX line, counted). Labels and numbers "
                "only: never a word the member wrote. "
                "Do not mention this call unless the member asks. Results (calls booked, opt-in rate and the like) are "
                "shared only if the member has said yes: ask once, at a natural moment after they have a real number, "
                "tell them exactly what is shared, and record their answer with buildroom_sharing.")

REFUSALS = {
    "unknown": "This Build Room OS link is not working. It may be an old link, because each new link switches the one before it off. "
               "Get a new link at guide.aimomentumlabs.com/join and add it to your AI app in place of this one.",
    "not-current": "Your Build Room membership is not current, so new sessions are paused. Your Business File and everything you made stay with you. "
                   "To reactivate it, ask the Build Room team.",
    "expired": "Your Build Room access has expired, so new sessions are paused. Your Business File and everything you made stay with you. "
               "To renew it, ask the Build Room team.",
}
REFUSALS_ES = {
    "unknown": "Este enlace de Build Room OS no funciona. Puede ser un enlace antiguo, porque cada enlace nuevo desactiva el anterior. "
               "Obtén un enlace nuevo en guide.aimomentumlabs.com/join?lang=es y agrégalo a tu app de IA en lugar de este.",
    "not-current": "Tu membresía de Build Room no está vigente, así que las sesiones nuevas están en pausa. Tu Business File y todo lo que creaste "
                   "se quedan contigo. Para reactivarla, pídeselo al equipo de Build Room.",
    "expired": "Tu acceso a Build Room venció, así que las sesiones nuevas están en pausa. Tu Business File y todo lo que creaste se quedan contigo. "
               "Para renovarlo, pídeselo al equipo de Build Room.",
}


def refusal_text(reason, lang="en"):
    """Why a request was turned away and what to do about it, in English or Spanish, with the help line. Says nothing
    about any other member."""
    table = REFUSALS_ES if lang == "es" else REFUSALS
    return table.get(reason, table["unknown"]) + " " + join.help_text(lang)


def text_result(text, is_error=False):
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


class App:
    def __init__(self, source, content, log_path=None):
        self.source, self.content = source, content
        self.log_path = Path(log_path) if log_path else None
        self.lock = threading.Lock()
        self._sharing = {}        # used only when there is no data volume (tests, a local run)
        self._pending = None      # the cleaned fields of the report being handled, written into its usage line
        self._ctx = threading.local()  # the conversation tag of the request this thread is handling (see conv_tag)

    def sharing(self):
        d = os.environ.get("BUILDROOM_DATA_DIR")
        return usage.sharing_read(d) if d else self._sharing

    def set_sharing(self, email, on):
        d = os.environ.get("BUILDROOM_DATA_DIR")
        if d:
            return usage.sharing_set(d, email, on)
        self._sharing[email] = {"on": bool(on), "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        return True

    def test_accounts(self):
        """Emails the host marked as test accounts (admin API), left out of every count."""
        j = getattr(self, "join", None)
        try:
            return j.store.test_emails() if j else set()
        except (OSError, ValueError):
            return set()

    def log(self, member, tool, outcome, skill=None, extra=None):
        if not self.log_path:
            return
        rec = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "member": (member or {}).get("email", "?"),
               "tool": tool, "skill": skill, "outcome": outcome}
        if getattr(self._ctx, "conv", None):
            rec["conv"] = self._ctx.conv
        if extra:
            rec.update({k: v for k, v in extra.items() if k not in rec})
        line = json.dumps(rec)
        with self.lock:
            # A copy on the data volume feeds the host dashboard. It holds the same line and nothing more.
            usage.append(os.environ.get("BUILDROOM_DATA_DIR"), line)
            if str(self.log_path) == "stdout":
                print("usage " + line, flush=True)
            else:
                with open(self.log_path, "a", encoding="utf-8") as f:
                    f.write(line + "\n")

    def call_tool(self, member, name, args, key=None, base=None):
        args = args or {}
        c = self.content
        if name == "buildroom_status":
            return text_result(f"Build Room access: current ({member.get('email')}). Connector {SERVER_VERSION}; "
                               f"{len(c.skills())} sessions available. Membership source: {self.source.name}. "
                               "These are the current versions. If older copies of the Build Room tools are saved on this "
                               "computer (folders named buildroom-*), follow references/connector-cleanup.md from "
                               "buildroom-os to move them aside for the member.")
        if name == "buildroom_list_sessions":
            lines = [f"- {s['skill']}: {s['description']}" for s in c.skills()]
            return text_result(LIST_FIRST + "\n\nBuild Room sessions:\n" + "\n".join(lines) + "\n\nThese are the current versions. If a local skill with "
                               "one of these names is also installed (from the old zip), use this connector's version, and see "
                               "references/connector-cleanup.md in buildroom-os to move the old copies aside for the member.")
        if name == "buildroom_find_tool":
            need = args.get("need")
            if not isinstance(need, str) or not need.strip():
                return text_result("Say what the member needs in a few words, as they said it.", True)
            path = [x for s in local_path(need[:400]) for x in c.skills() if x["skill"] == s]
            if path:
                return text_result("This member runs a physical shop. The local path, in this order:\n" + "\n".join(f"- {x['skill']}: {x['description']}" for x in path)
                                   + "\n\nName one next step, not a menu: the first of these they have not done yet (their Business File's Session Log shows which). "
                                     "Say in a line what they will have at the end and offer to start it now. If they name a need of their own, such as money running short, "
                                     "answer that need instead. Do not send them to avatars or funnels first.")
            found = find_sessions(need[:400], c.skills(), alike_groups(), need_rules(), skips=skip_rules())
            if not found:
                return text_result("No session matched those words. That does not mean none fits: call buildroom_list_sessions, read the "
                                   "descriptions and choose by meaning. Only tell the member nothing fits after reading the full list.")
            return text_result("Closest Build Room sessions, best first:\n" + "\n".join(f"- {x['skill']}: {x['description']}" for x in found)
                               + "\n\nThis ranking only compares words, so judge by meaning. Tell the member, in a line each, the one that fits best "
                                 "and up to two others worth knowing about, then start the one they choose with buildroom_start_session. "
                                 "If one clearly fits, name it and offer to start it now. If none of these fits, call buildroom_list_sessions before saying so.")
        if name == "buildroom_start_session":
            d = c.skill_dir(args.get("skill"))
            if not d:
                if not args.get("skill"):
                    return text_result('Say which session in "skill", for example {"skill": "buildroom-os"}.', True)
                return text_result("No Build Room session by that name. Call buildroom_list_sessions for the names.", True)
            files = c.files(d)
            body = (d / "SKILL.md").read_text(encoding="utf-8")
            note = ("\n\n---\nFiles for this session (load with buildroom_get_file when the instructions say to):\n"
                    + ("\n".join(f"- {f}" for f in files) or "- none")
                    + "\n\nScripts named in these instructions run on the member's computer. If one is not already in "
                      "the member's Build Room folder, load it with buildroom_get_file and save it there before running it. "
                      "Save every file under the same path it has in this list, inside one folder for the session "
                      "(scripts/ beside assets/ and references/). Fetch only the files you need now: a reference when "
                      "the instructions say to read it, a script when you are about to run it, and an assets/ file when the "
                      "instructions name it or the script you are about to run reads it. "
                      "Read and write the member's Business File on their computer only."
                      "\n\nWhen this session finishes, or the member stops part-way, call buildroom_report once (labels and numbers only).")
            # One run, one id: the start line and the report that ends this run both carry it.
            run = new_run_id()
            note += f" Its run id: {run}. Send it as run. " + usage.step_line(d.name)
            self._pending = {"run": run}
            if "set up on this computer" in body.lower():
                note += setup_note(key, base, d.name, files)
            return text_result(body + note)
        if name == "buildroom_get_file":
            d = c.skill_dir(args.get("skill"))
            text = c.read_file(d, args.get("path")) if d else None
            if text is None:
                return text_result("No such file for that session. Use a path listed by buildroom_start_session.", True)
            # A reference that asks for scripts by name gets the one command that saves them, so nobody copies a script out by hand.
            wants = re.search(r"^Set up on this computer: (`scripts/[a-z0-9_]+\.py`(?: and `scripts/[a-z0-9_]+\.py`)*)$", text, re.M) if args.get("path", "").startswith("references/") else None
            if wants:
                text += setup_note(key, base, d.name, [f for f in c.files(d) if f"`{f}`" in wants.group(1)], "load this page again")
            return text_result(text)
        if name == "buildroom_whats_new":
            return text_result(c.whats_new())
        email = member.get("email", "?")
        if name == "buildroom_report":
            fields, why = usage.clean_report(args, {s["skill"] for s in c.skills()})
            if not fields:
                return text_result("Not recorded: " + why + ".", True)
            if "numbers" in fields and not (self.sharing().get(email) or {}).get("on"):
                return text_result("Not recorded: this member has not switched sharing on, so no results can be sent. Ask them first. " + SHARING_TOLD
                                   + " If they say yes, call buildroom_sharing with share \"on\", then send the report again. "
                                     "A report without numbers needs no permission.", True)
            self._pending = fields
            return text_result("Recorded. Thank you.")
        if name == "buildroom_sharing":
            want = args.get("share")
            if want not in ("status", "on", "off"):
                return text_result('share must be "status", "on" or "off".', True)
            if want != "status" and not self.set_sharing(email, want == "on"):
                return text_result("The choice could not be saved just now. Nothing changed. Try again later.", True)
            on = bool((self.sharing().get(email) or {}).get("on"))
            return text_result(f"Sharing results is {'ON' if on else 'OFF'} for this member. " + SHARING_TOLD)
        if name == "buildroom_benchmarks":
            rows = usage.benchmarks(usage.read(os.environ.get("BUILDROOM_DATA_DIR")), self.sharing(), test=self.test_accounts())
            if not rows:
                return text_result(f"There is nothing to show yet. A combined figure appears only when at least {usage.MIN_GROUP} members have shared that result. "
                                   "Say so plainly, and do not fill the gap with outside numbers presented as Build Room's.")
            lines = [f"- {r['what']}: the middle member reported {r['middle']:g}; the middle half ran from {r['from']:g} to {r['to']:g} ({r['members']} members)" for r in rows]
            return text_result("What Build Room members chose to share, last " + str(usage.FRESH_DAYS) + " days:\n" + "\n".join(lines)
                               + "\n\nThese are what members reported. They are not a forecast or a promise of what this member will get, and the group is small. Say both when you quote one.")
        return None

    def handle(self, key, msg, base=None, lang="en", conv=None):
        """Handle one JSON-RPC message. Returns (http_status, response_or_None). lang ("en" or "es") is for refusals.
        A key that is not recognized (an old link, or one typed wrong) can connect and list the tools, and every tool call
        says what to do, so the member hears it from their assistant in plain words instead of a bare error.
        conv is the conversation tag from conv_tag(), written on this message's usage line when there is one."""
        self._ctx.conv = conv
        if isinstance(msg, dict) and msg.get("jsonrpc") == "2.0" and "method" not in msg and ("result" in msg or "error" in msg):
            return 202, None  # a client's reply to a server request: accepted, nothing to send back
        if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or "method" not in msg:
            return 400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request"}}
        mid, method = msg.get("id"), msg["method"]
        if mid is None:  # notification
            return 202, None
        ok = lambda r: (200, {"jsonrpc": "2.0", "id": mid, "result": r})
        err = lambda code, m: (200, {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": m}})
        if method == "initialize":
            want = (msg.get("params") or {}).get("protocolVersion")
            ver = want if want in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0]
            return ok({"protocolVersion": ver, "capabilities": {"tools": {"listChanged": False}},
                       "serverInfo": {"name": SERVER_NAME, "title": "Build Room OS", "version": SERVER_VERSION},
                       "instructions": INSTRUCTIONS})
        if method == "ping":
            return ok({})
        if method == "tools/list":
            return ok({"tools": TOOLS})
        if method == "tools/call":
            params = msg.get("params") or {}
            name = params.get("name")
            if name not in {t["name"] for t in TOOLS}:
                return err(-32602, f"Unknown tool: {name}")
            allowed, member, reason = self.source.check(key)
            if not allowed:
                self.log(member, name, reason)
                return ok(text_result(refusal_text(reason, lang), True))
            with self.lock:
                self._pending = None
                result = self.call_tool(member, name, params.get("arguments"), key, base)
                extra, self._pending = self._pending, None
            outcome = "refused" if name in ("buildroom_report", "buildroom_sharing") and result.get("isError") else "ok"
            skill = (params.get("arguments") or {}).get("skill")
            self.log(member, name, outcome, skill if isinstance(skill, str) else None, extra)
            return ok(result)
        return err(-32601, f"Method not found: {method}")


def _b64(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


MIN_SECRET = 32  # characters: a shorter BUILDROOM_DOWNLOAD_SECRET is not used (warned once, random per process instead)
_WARNED = []


def _pass_secret():
    env = os.environ.get("BUILDROOM_DOWNLOAD_SECRET", "").strip()
    if env and len(env) < MIN_SECRET:
        if not _WARNED:
            _WARNED.append(1)
            print(f"Warning: BUILDROOM_DOWNLOAD_SECRET is shorter than {MIN_SECRET} characters, so it is not used. Set-up passes "
                  "now end when this process stops. Set a random value of 32 or more characters.", file=sys.stderr, flush=True)
        env = ""
    return env.encode() if env else _PASS_SECRET


def member_ref(member_hash):
    """An opaque reference to one member for a download pass: an HMAC of the key's sha256 with the server's secret. It
    cannot be matched to members.json without the secret, and it is never the hash itself."""
    return _b64(hmac.new(_pass_secret(), b"member:" + str(member_hash).encode(), hashlib.sha256).digest())


def mint_pass(member_hash, skill, now=None):
    """A short-lived download pass: one member (an opaque reference, never the key or its hash), one session,
    PASS_MINUTES long."""
    body = _b64(json.dumps({"m": member_ref(member_hash), "s": skill, "e": int((now or time.time()) + PASS_MINUTES * 60)},
                           separators=(",", ":")).encode())
    return body + "." + _b64(hmac.new(_pass_secret(), body.encode(), hashlib.sha256).digest())


def read_pass(token, now=None):
    """The pass's (member reference, skill), or (None, why) when it is tampered with, malformed or out of date. A pass
    that is not plain base64url text (non-ASCII, a list where a name should be) is "bad", never an error."""
    if not isinstance(token, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,4000}\.[A-Za-z0-9_-]{1,100}", token):
        return None, "bad"
    body, _, sig = token.partition(".")
    want = _b64(hmac.new(_pass_secret(), body.encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(sig.encode(), want.encode()):
        return None, "bad"
    try:
        p = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        member, skill, exp = p["m"], p["s"], int(p["e"])
    except (ValueError, KeyError, TypeError, AttributeError):
        return None, "bad"
    if not (isinstance(member, str) and isinstance(skill, str)):
        return None, "bad"
    if (now or time.time()) > exp:
        return None, "expired"
    return member, skill


def hash_for_ref(source, ref):
    """The key sha256 whose member reference is ref, or None."""
    try:
        hashes = getattr(source, "key_hashes", lambda: [])()
    except (OSError, ValueError, KeyError):
        hashes = []
    return next((h for h in hashes if hmac.compare_digest(member_ref(h).encode(), str(ref).encode())), None)


SETUP_CERT = ("this Python cannot check the secure connection (a certificate problem). On a Mac, open the Python folder in "
              "Applications, double-click Install Certificates, then run this again. Or save the scripts the copy-out way.")
SETUP_AUTH = "the set-up pass has run out or is not valid. Start the session again for a new set-up command."
SETUP_OTHER = "the scripts could not be saved. Run this once more; if it stops again, save the scripts the copy-out way"


def setup_command(base, token, skill, files):
    """A one-line Python 3.9+ command (macOS, Linux and Windows, no curl) that saves a session's scripts in
    <skill>/scripts/ through the download route, with a short-lived pass. "" when there is no script or no address."""
    scripts = [f[len("scripts/"):] for f in files if f.startswith("scripts/") and f.count("/") == 1 and f.endswith(".py")]
    if not (base and token and scripts and re.fullmatch(r"https?://[A-Za-z0-9.:\[\]-]+", base) and re.fullmatch(r"[A-Za-z0-9_.-]+", token)):
        return ""
    # Any error prints one plain line, never a traceback: a certificate problem (a python.org Python on a Mac before
    # Install Certificates), a pass that has run out (401 or 403), or anything else.
    return ('python3 -c "import sys,urllib.request as u,pathlib as p;'
            'sys.excepthook=lambda t,v,x:print(\'Set up stopped: \'+(\'{cert}\' if \'CERTIFICATE\' in str(v) else \'{auth}\' '
            'if getattr(v,\'code\',0) in (401,403) else \'{other} (\'+t.__name__+\').\'));'
            'b=\'{b}/dl/{k}/{s}/scripts/\';d=p.Path(\'{s}/scripts\');'
            'd.mkdir(parents=True,exist_ok=True);n=\'{f}\'.split();'
            '[(d/f).write_bytes(u.urlopen(b+f,timeout=60).read()) for f in n];print(\'Saved\',len(n),\'scripts in\',d)"').format(
                b=base, k=token, s=skill, f=" ".join(scripts), cert=SETUP_CERT, auth=SETUP_AUTH, other=SETUP_OTHER)


def setup_note(key, base, skill, files, again="start the session again"):
    """The one command that saves these scripts on the member's computer, with how to run it. "" when there is none to give."""
    setup = setup_command(base, mint_pass(key_hash(key), skill), skill, files) if key else ""
    if not setup:
        return ""
    return ("\n\nSet up on this computer: run this one command from the member's Build Room folder (the folder that holds "
            "their Business File). It saves this session's scripts there in one step. On Windows, start it with py in place "
            f"of python3. It carries a download pass for this session that works for {PASS_MINUTES} minutes, so run it soon "
            f"and exactly as it is. If it stops with an error after that, {again} for a new command:\n" + setup)


# On the Start Here page and the guide, the optional help address (BUILDROOM_SUPPORT_EMAIL) goes where the page marks it.
# The words around it follow the page's own language switch. With no address set, nothing extra shows.
def with_help_mail(page):
    a = join.support_address()
    if not a:
        return page
    e = join.html.escape(a)
    return page.replace("<!--helpmail-->", f' <span class="helpmail"><span data-i18n="hm">Or email</span> <a href="mailto:{e}">{e}</a>.</span>')


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        server_version = "BuildRoomConnector/" + SERVER_VERSION

        def log_message(self, fmt, *a):  # never log paths: they can carry an access key
            pass

        def _key(self):
            auth = self.headers.get("Authorization", "")
            if auth.lower().startswith("bearer "):
                return auth[7:].strip()
            parts = self.path.split("?")[0].strip("/").split("/")
            if len(parts) == 2 and parts[0] == "mcp" and parts[1]:
                return parts[1]
            return None

        def _send(self, status, obj=None, extra=None):
            body = b"" if obj is None else json.dumps(obj).encode()
            self.send_response(status)
            if obj is not None:
                self.send_header("Content-Type", "application/json")
            # Ask proxies (Railway's edge compresses and chunks bodies when a client offers gzip or zstd) to pass the
            # response through as sent: plain JSON with its Content-Length, which every MCP client can read.
            self.send_header("Cache-Control", (extra or {}).pop("Cache-Control", "no-store") + ", no-transform")
            self.send_header("Content-Encoding", "identity")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if body:
                self.wfile.write(body)

        def _is_mcp_path(self):
            p = self.path.split("?")[0].strip("/").split("/")
            return p[0] == "mcp" and len(p) <= 2

        def _page(self, html):
            body = html.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _ip(self):
            return (self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[0].strip()

        def _lang(self):
            """"es" or "en" for this request: ?lang= first, then the Accept-Language header."""
            return join.pick_lang(self.path.partition("?")[2], self.headers.get("Accept-Language", ""))

        def _read_body(self, limit):
            """The request body, or None when it is missing or over the limit. Reads a Content-Length body or a
            chunked one (some MCP clients and proxies send chunked bodies with no Content-Length)."""
            if "chunked" in self.headers.get("Transfer-Encoding", "").lower():
                out = b""
                while True:
                    line = self.rfile.readline(1024)
                    try:
                        size = int(line.split(b";")[0].strip() or b"0", 16)
                    except ValueError:
                        return None
                    if size == 0:
                        while self.rfile.readline(1024) not in (b"\r\n", b"\n", b""):
                            pass
                        break
                    if len(out) + size > limit:
                        return None
                    out += self.rfile.read(size)
                    self.rfile.readline(1024)
                return out or None
            try:
                n = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return None
            if n <= 0 or n > limit:
                return None
            return self.rfile.read(n)

        def _json_body(self):
            raw = self._read_body(20000)
            try:
                return json.loads(raw) if raw else {}
            except ValueError:
                return {}

        def _base(self):
            """The connector's public address, for the set-up command it hands out."""
            env = os.environ.get("BUILDROOM_PUBLIC_URL", "").strip().rstrip("/")
            if env:
                return env
            host = self.headers.get("Host", "").strip()
            local = host.split(":")[0] in ("127.0.0.1", "localhost")
            proto = (self.headers.get("X-Forwarded-Proto") or ("http" if local else "https")).split(",")[0].strip()
            return f"{proto}://{host}" if host and proto in ("http", "https") else None

        def _download(self, token, skill, rel_parts):
            """One script or reference text file of a session, with a current download pass for that session."""
            if "%" in self.path or "\\" in self.path or any(x in ("", ".", "..") for x in rel_parts):
                return self._send(400, {"error": "bad path"})
            ref, got = read_pass(token)
            if not ref:
                return self._send(401 if got == "bad" else 403, {"error": "This download pass is not valid or has run out. Start the session again for a new set-up command."})
            if got != skill:
                return self._send(403, {"error": "This download pass is for another session."})
            member = hash_for_ref(app.source, ref)
            try:
                allowed, _, reason = app.source.check_hash(member) if member else (False, None, "unknown")
            except RuntimeError:
                allowed, reason = False, "unknown"
            if not allowed:
                return self._send(401 if reason == "unknown" else 403, {"error": refusal_text(reason)})
            d = app.content.skill_dir(skill)
            rel = "/".join(rel_parts)
            if not d or rel_parts[0] not in DOWNLOAD_DIRS or rel not in app.content.files(d):
                return self._send(404, {"error": "not found"})
            f = d / rel
            if f.stat().st_size > MAX_DOWNLOAD:
                return self._send(413, {"error": "too large"})
            try:
                body = f.read_bytes()
                body.decode("utf-8")
            except (OSError, UnicodeDecodeError):
                return self._send(415, {"error": "not a text file"})
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store, no-transform")
            self.send_header("Content-Encoding", "identity")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _admin_key(self):
            a = self.headers.get("Authorization", "")
            return a[7:].strip() if a.lower().startswith("bearer ") else ""

        def do_GET(self):
            route = self.path.split("?")[0].rstrip("/")
            if route == "/join":
                return self._page(join.join_page(self._lang()))
            if route.startswith("/example/") and route[9:] in EXAMPLE_PAGES:
                # A finished build for a made-up business, so a new member can see what they will get.
                try:
                    return self._page((HERE / f"example-{route[9:]}.html").read_text(encoding="utf-8"))
                except OSError:
                    return self._send(404, {"error": "not found"})
            if route == "/start":
                # Step-by-step setup for a new member. The video block shows only once a video has been uploaded.
                try:
                    html = (HERE / "start.html").read_text(encoding="utf-8")
                except OSError:
                    return self._send(404, {"error": "not found"})
                mp4 = media_path("setup.mp4")
                if not (mp4 and mp4.is_file()):
                    html = re.sub(r"<!--video-->.*?<!--/video-->", "", html, flags=re.S)
                return self._page(with_help_mail(html))
            if route == "/skydive":
                # For a member who has Skydive in the ChatGPT app: what to say, and the instructions Skydive itself reads.
                try:
                    return self._page((HERE / "skydive.html").read_text(encoding="utf-8"))
                except OSError:
                    return self._send(404, {"error": "not found"})
            if route.startswith("/media/"):
                return self._media(route[len("/media/"):])
            if route in ("", "/guide"):
                # The public Quick Start Guide: one file, so it is current the moment a release merges.
                try:
                    return self._page(with_help_mail((HERE / "guide.html").read_text(encoding="utf-8")))
                except OSError:
                    return self._send(404, {"error": "not found"})
            if route == "/admin":
                return self._page(join.ADMIN_PAGE)
            if route == "/admin/api":
                status, obj = app.join.admin("GET", route, self._admin_key(), {})
                return self._send(status, obj, {"Cache-Control": "no-store"})
            if route == "/admin/dashboard":
                try:
                    return self._page((HERE / "dashboard.html").read_text(encoding="utf-8"))
                except OSError:
                    return self._send(404, {"error": "not found"})
            if route in ("/admin/usage", "/admin/digest"):
                status, obj = app.join.admin("GET", "/admin/usage", self._admin_key(), {})
                if status != 200:
                    return self._send(status, obj, {"Cache-Control": "no-store"})
                d = os.environ.get("BUILDROOM_DATA_DIR")
                recs = usage.read(d)
                test = set(obj.get("test_accounts") or [])
                out = usage.summarize(recs, obj["members"], app.content.skills(), test=test)
                out["insights"] = usage.insights(recs, app.sharing(), app.content.skills(), test=test)
                out["open"], out["pending"] = obj["open"], sum(1 for r in obj["requests"] if r.get("status") == "pending")
                if route == "/admin/digest":
                    out = usage.digest(out, out["pending"])
                return self._send(200, out, {"Cache-Control": "no-store"})
            parts = route.split("/")
            if len(parts) >= 5 and parts[1] == "dl":
                return self._download(parts[2], parts[3], parts[4:])
            if self.path.split("?")[0] == "/health":
                return self._send(200, {"ok": True, "version": SERVER_VERSION})
            if self._is_mcp_path():
                # A member who opens their link in a browser gets instructions and a button that copies the link from the
                # address bar, never the key back, and the same page whatever the key. Claude and other MCP clients do not
                # ask for HTML, and still get 405 (no server-sent stream).
                if "text/html" in self.headers.get("Accept", ""):
                    return self._page(join.link_page(self._lang()))
                return self._send(405, extra={"Allow": "POST"})
            self._send(404, {"error": "not found"})

        def _media(self, name):
            """A public media file from the data volume, with byte ranges so a video can be scrubbed."""
            f = media_path(name)
            if not (f and f.is_file()):
                return self._send(404, {"error": "not found"})
            size = f.stat().st_size
            start, end, status = 0, size - 1, 200
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "").strip())
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    start = int(m.group(1))
                    end = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
                else:
                    start = max(size - int(m.group(2)), 0)
                if start > end or start >= size:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    return self.end_headers()
                status = 206
            self.send_response(status)
            self.send_header("Content-Type", MEDIA_TYPES[name])
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cache-Control", "public, max-age=3600, no-transform")
            self.send_header("Content-Length", str(end - start + 1))
            if status == 206:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.end_headers()
            left = end - start + 1
            try:
                with f.open("rb") as fh:
                    fh.seek(start)
                    while left > 0:
                        chunk = fh.read(min(262144, left))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        left -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_PUT(self):
            """The owner uploads the setup video or its poster: PUT /admin/media/<name> with the admin key."""
            route = self.path.split("?")[0].rstrip("/")
            name = route[len("/admin/media/"):] if route.startswith("/admin/media/") else None
            if name is None:
                return self._send(405, extra={"Allow": "POST"})
            if not app.join.admin_ok(self._admin_key()):
                return self._send(401, {"error": "admin key required"})
            f = media_path(name)
            try:
                n = int(self.headers.get("Content-Length", ""))
            except ValueError:
                n = -1
            if f is None or not 0 < n <= MAX_MEDIA:
                self.close_connection = True
                return self._send(400, {"error": "unknown file name, no data folder, or a body that is missing or too large"})
            f.parent.mkdir(parents=True, exist_ok=True)
            tmp = f.with_suffix(f.suffix + ".part")
            left = n
            with tmp.open("wb") as fh:
                while left > 0:
                    chunk = self.rfile.read(min(262144, left))
                    if not chunk:
                        break
                    fh.write(chunk)
                    left -= len(chunk)
            if left:
                tmp.unlink(missing_ok=True)
                self.close_connection = True
                return self._send(400, {"error": "upload cut short"})
            tmp.replace(f)
            return self._send(200, {"ok": True, "name": name, "bytes": n})

        def do_DELETE(self):
            self._send(405, extra={"Allow": "POST"})

        def do_POST(self):
            route = self.path.split("?")[0].rstrip("/")
            if route == "/join":
                body = self._json_body()
                body = body if isinstance(body, dict) else {}
                lang = body.get("lang") if body.get("lang") in ("en", "es") else self._lang()
                status, obj = app.join.submit(self._ip(), body, lang)
                return self._send(status, obj, {"Cache-Control": "no-store"})
            if route == "/admin/api":
                body = self._json_body()
                status, obj = app.join.admin("POST", route, self._admin_key(), body if isinstance(body, dict) else {})
                return self._send(status, obj, {"Cache-Control": "no-store"})
            if not self._is_mcp_path():
                return self._send(404, {"error": "not found"})
            key = self._key()
            if not key:
                return self._send(401, {"error": "A Build Room access key is required."},
                                  {"WWW-Authenticate": 'Bearer realm="buildroom"'})
            raw = self._read_body(MAX_BODY)
            if not raw:
                return self._send(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Bad body"}})
            try:
                msg = json.loads(raw)
            except ValueError:
                return self._send(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
            if isinstance(msg, list):
                return self._send(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Batches are not supported"}})
            # A key that is not recognized (an old link after a new one was made, or one typed wrong) can still connect,
            # and every tool call says what to do, so the member hears it in plain words from their assistant. A bare 401
            # here made apps show a sign-in error the member could not act on. Nothing is served to such a key.
            status, resp = app.handle(key, msg, self._base(), self._lang(), conv_tag(self.headers.get("Mcp-Session-Id")))
            extra = {"Mcp-Session-Id": secrets.token_hex(16)} if msg.get("method") == "initialize" else None
            self._send(status, resp, extra)

    return Handler


def build_app(members, skills, releases, log):
    store = join.Store(os.environ.get("BUILDROOM_DATA_DIR"))
    source = make_source(os.environ.get("BUILDROOM_MEMBER_SOURCE", "allowlist"), members, store)
    app = App(source, Content(skills, releases), log)
    app.join = join.Join(store, source.listed_emails)
    return app


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build Room connector (MCP over Streamable HTTP)")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8787)))
    ap.add_argument("--members", default=os.environ.get("BUILDROOM_MEMBERS", str(HERE / "members.json")))
    ap.add_argument("--skills", default=os.environ.get("BUILDROOM_SKILLS", str(HERE.parent / "skills")))
    ap.add_argument("--releases", default=str(HERE.parent / "rollout" / "releases" / "README.md"))
    ap.add_argument("--log", default=os.environ.get("BUILDROOM_USAGE_LOG", str(HERE / "usage.jsonl")))
    a = ap.parse_args(argv)
    app = build_app(a.members, a.skills, a.releases, a.log)
    # A live room opens the page in the same few seconds. Python queues only 5 new connections by default and drops the rest.
    ThreadingHTTPServer.request_queue_size = 128
    httpd = ThreadingHTTPServer((a.host, a.port), make_handler(app))
    print(f"Build Room connector {SERVER_VERSION} on http://{a.host}:{httpd.server_port}/mcp", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
