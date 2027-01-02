#!/usr/bin/env python3
"""AI Momentum Studio connector: a remote MCP server that serves AI Momentum Studio to current builders.

Pilot version. Standard library only, so it runs on any host with Python 3.9+.

    python3 server.py --port 8787 [--builders builders.json] [--skills ../skills]

Builders connect once (Claude desktop / claude.ai custom connector, Claude Code, Codex) and always get
the latest builds; nothing is zipped. Each request is checked against the access source.
The builder's Studio File never leaves their computer: no tool asks for it or stores it.

Protocol: MCP over Streamable HTTP (JSON responses), JSON-RPC 2.0, POST /mcp.
Auth (pilot): a per-builder access key, sent as "Authorization: Bearer <key>" (Claude Code, Codex)
or in the path, /mcp/<key> (Claude desktop custom connectors, which take a URL only).

Downloads: GET /dl/<pass>/<skill>/<path> gives one script or reference text file of a build, so a build's scripts
can be saved in one step on the builder's computer. The pass is minted when studio_start_build hands out the set-up
command: signed (HMAC-SHA256, BUILDROOM_DOWNLOAD_SECRET or a random secret per process), for one builder's key hash and one
build, good for 30 minutes. It never holds the key. Each download checks the builder is still current. Only files the
studio_get_file tool serves, under scripts/ or references/, as plain text; no listing.
"""
import argparse, base64, functools, hashlib, hmac, json, os, re, secrets, sys, threading, time
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import join  # noqa: E402  (sign-up and approvals, same folder)
import billing  # noqa: E402  (access that follows payment, same folder)
import bonus_check  # noqa: E402  (the bonus page asks whether an order earned the event bonuses, same folder)
import community  # noqa: E402  (the private community follows the payment, same folder)
import upsells  # noqa: E402  (the offers a buyer sees once, after paying and before the welcome page, same folder)
import usage  # noqa: E402  (the owner dashboard's numbers, same folder)
SERVER_NAME = "studio"
SERVER_VERSION = "0.1.0-pilot"
PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
GRACE_DAYS_DEFAULT = 7
MAX_BODY = 1_000_000
# Media for the public pages (the setup video and its poster). Kept on the data volume, never in the repository.
MEDIA_TYPES = {"setup.mp4": "video/mp4", "setup.jpg": "image/jpeg", "welcome.mp4": "video/mp4", "welcome.jpg": "image/jpeg",
               **upsells.MEDIA}
MAX_MEDIA = upsells.MAX_MEDIA


def media_path(name):
    d = os.environ.get("BUILDROOM_DATA_DIR")
    return Path(d) / "media" / name if d and name in MEDIA_TYPES else None
SAFE_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")
SAFE_FILE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,120}$")
FILE_TYPES = (".md", ".py", ".mjs", ".json", ".txt", ".csv", ".css", ".js", ".sh", ".html")
DOWNLOAD_DIRS = ("scripts", "references")  # what the download route serves: a build's scripts and reference text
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
    """The id one run of a build carries from its start to its report: eight random hex characters."""
    return secrets.token_hex(4)


# ---------------------------------------------------------------------------- access source
# One question, asked in one place: is the person behind this key a current builder?
# Swap the source by writing another class with the same check() and setting BUILDROOM_MEMBER_SOURCE.

EXAMPLE_PAGES = ("review", "build", "onepage", "offer-page", "sales-script", "referrals")

class AllowlistSource:
    """Pilot source: a builders.json you control (see builders.py). Keys are stored only as sha256."""

    name = "allowlist"

    def __init__(self, path, store=None, payments=None):
        self.path = Path(path)
        self.store = store  # sign-up builders (join.py), kept on the host's disk
        self.payments = payments  # billing.Billing: what Stripe says, applied in enforce mode
        self._cache, self._mtime = {}, None

    def listed_emails(self):
        """Emails on the host's own list (not sign-ups)."""
        self._load()
        return {e.get("email", "") for e in self._cache.values()}

    def all_members(self):
        """Every builder by email: the host's list, then sign-ups."""
        self._load()
        out = {e.get("email", ""): e for e in self._cache.values()}
        for e in (self.store.builders() if self.store else []):
            out.setdefault(e.get("email", ""), e)
        return out

    def grace_days(self):
        self._load()
        return getattr(self, "_grace", GRACE_DAYS_DEFAULT)

    def _load(self):
        env = os.environ.get("BUILDROOM_MEMBERS_JSON")
        if env:  # hosted pilot: the list lives in a host setting (hashes only), pasted from `builders.py export`
            if env != getattr(self, "_env_seen", None):
                data = json.loads(env)
                self._cache = {e["key_sha256"]: e for e in data.get("builders", [])}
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
            self._cache = {e["key_sha256"]: e for e in data.get("builders", [])}
            self._grace = int(data.get("grace_days", GRACE_DAYS_DEFAULT))
            self._mtime = m

    def key_hashes(self):
        """Every builder's key sha256, so a download pass's builder reference can be matched (the pass never holds one)."""
        self._load()
        return list(self._cache) + [e["key_sha256"] for e in (self.store.builders() if self.store else []) if e.get("key_sha256")]

    def check(self, key, today=None):
        """Return (allowed, member_or_None, reason)."""
        return self.check_hash(key_hash(key), today)

    def check_hash(self, h, today=None):
        """The same check from a key's sha256, for a download pass (which never holds the key)."""
        self._load()
        builder = None
        entries = list(self._cache.items())
        if self.store:
            entries += [(e["key_sha256"], e) for e in self.store.builders()]
        for stored, entry in entries:
            if hmac.compare_digest(stored, h):
                builder = entry
                break
        if not builder:
            return False, None, "unknown"
        by_payment = False
        if self.payments:
            builder, by_payment = self.payments.overlay(builder)
        today = today or date.today()
        if builder.get("status") != "active":
            return False, builder, "payment" if by_payment else "not-current"
        until = builder.get("current_until")
        if until:
            grace = getattr(self, "_grace", GRACE_DAYS_DEFAULT)
            if today > date.fromisoformat(until) + timedelta(days=grace):
                return False, builder, "payment" if by_payment else "expired"
        return True, builder, "ok"


class NotBuiltYet:
    def __init__(self, which):
        self.name = which

    def check_hash(self, h, today=None):
        return self.check(h, today)

    def check(self, key, today=None):
        raise RuntimeError(f"The {self.name} access source is not built yet; use allowlist for the pilot.")


def make_source(kind, members_path, store=None, payments=None):
    if kind == "allowlist":
        return AllowlistSource(members_path, store, payments)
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
        """Every file a build's scripts and instructions can name: references, scripts and assets, folders inside
        them included. Only this list can be read, so a path that is not on it is refused. A file whose real path is
        outside the build's folder (a linked folder anywhere on the way) or that has a second name (a hard link) is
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
        """True when f really lives inside the build folder (every part of its path resolved) and has one name only."""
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
            rows = [l for l in self.releases_readme.read_text(encoding="utf-8").splitlines() if l.startswith("| `AI_Momentum_Studio_")]
        except FileNotFoundError:
            rows = []
        # The newest rows, down to the newest one that is a download (a connector-only release has none): two to four rows.
        last = next((i for i, l in enumerate(rows) if re.match(r"\| `AI_Momentum_Studio_[^`]*\.zip`", l)), 1)  # the first cell only: a file name in a row's notes is not a download
        return "\n".join(rows[:min(max(last + 1, 2), 4)]) or "No release notes found."


# ---------------------------------------------------------------------------- finder
FIND_STOP = set("a an and are as at be but by can do does for from get have help how i if in is it me my need of on or our so some that the their them "
                "there this to up us want we what when which who will with would you your im id like looking trying something someone thing make "
                "should could keep too many dont know just really any about into out all not no more much very am was been has had one "
                "use asks says wants also build build studio momentum".split())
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
    """Words that mean the same to a builder, kept once, on the guide page."""
    return _guide_list("ALIKE")


def need_rules():
    """What people say when they do not know a tool's name, and the builds that answer it. Kept on the guide page too."""
    return _guide_list("NEEDS")


def skip_rules():
    """Words that mean something else for a tool ("sales channel" is not a YouTube channel): the tool is left out of the
    answer. Kept on the guide page too. An older guide page with no such list gives none."""
    try:
        return _guide_list("NOT_FOR")
    except Exception:  # noqa: BLE001
        return []


def local_path(need):
    """The builds for someone who has said only that they run a shop, in order, or []. Kept on the guide page (PATHS).
    A shop owner who names a need of their own is not on this path: the finder answers that need."""
    try:
        text = re.sub("[\u2019']", "", _fold(need).strip())
        return next((["studio-" + s for s in slugs] for rx, slugs in _guide_list("PATHS") if re.search(rx, text)), [])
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
                commands.setdefault(command_key(phrase), "studio-" + row[1])
    return commands


def find_sessions(need, skills, groups, rules=(), limit=6, skips=()):
    """Rank builds against a need said in the builder's own words: same word, start of a word, a word that means the
    same, or a slip of the keyboard. Nothing leaves the server and nothing is stored."""
    said = published_commands().get(command_key(need))
    if said:  # a phrase the guide tells builders to say leads to that tool, whatever its words look like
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
                left_out |= {"studio-" + x for x in slugs}
        except re.error:
            pass
    for sk in skills:
        if sk["skill"] in left_out:
            continue
        fields = ((6, {x for w in _split(sk["skill"].replace("studio-", "").replace("-", " ")) for x in (w, _stem(w))}),
                  (2, {x for w in _split(sk["description"]) for x in (w, _stem(w))}))
        total = hit = 0
        for q, r in qs:
            best = max((max(how(q, w), how(r, w)) * wt for wt, ws in fields for w in ws), default=0)
            total, hit = total + best, hit + (best > 0)
        for pattern, slugs in rules:
            try:
                if "studio-" + slugs[0] == sk["skill"] and re.search(pattern, _fold(need)):
                    total, hit = total + 12, hit + 1
                elif sk["skill"] in ["studio-" + x for x in slugs[1:]] and re.search(pattern, _fold(need)):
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
    {"name": "studio_status",
     "description": "Check the builder's AI Momentum Studio access and the connector version. Call this first if anything is refused.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "studio_list_builds",
     "description": "List every AI Momentum Studio build (skill) with what it does and the words that start it. Use it to route a builder's request to the right build.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "studio_find_tool",
     "description": "Find the AI Momentum Studio build for what a builder needs, in their own words. Use it when they describe a problem or a goal without naming a build, or ask 'find me a tool for...', 'which tool helps me with...', 'is there a tool for...'. Returns the closest builds, best first. The builder never has to use exact words.",
     "inputSchema": {"type": "object", "properties": {"need": {"type": "string", "description": "What the builder wants, as they said it, e.g. 'people call and nobody rings them back'"}},
                     "required": ["need"], "additionalProperties": False}},
    {"name": "studio_start_build",
     "description": "Load one AI Momentum Studio build's full instructions (its SKILL.md) and the list of its reference files. Follow the instructions exactly as you would an installed skill. The builder's Studio File stays on their computer: read and write it there, never send it here.",
     "inputSchema": {"type": "object", "properties": {"skill": {"type": "string", "description": "The skill name from studio_list_builds, e.g. studio-search-answer-engine"}},
                     "required": ["skill"], "additionalProperties": False}},
    {"name": "studio_get_file",
     "description": "Load one reference or script file of an AI Momentum Studio build, when its instructions tell you to read it. Paths come from studio_start_build.",
     "inputSchema": {"type": "object", "properties": {"skill": {"type": "string"}, "path": {"type": "string", "description": "e.g. references/answer-standard.md"}},
                     "required": ["skill", "path"], "additionalProperties": False}},
    {"name": "studio_whats_new",
     "description": "What changed in the latest AI Momentum Studio releases, in plain words.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "studio_report",
     "description": "Say how an AI Momentum Studio build ended, so the builds can be improved. Labels and numbers only: never a builder's words, names, or anything from their Studio File. Call it once, as the first step of the build's ending (before any write-up), when it finishes, pauses, hands over to another build, or the builder stops. 'numbers' are results the builder chose to share and are refused unless they have switched sharing on (studio_sharing).",
     "inputSchema": {"type": "object", "properties": {
         "skill": {"type": "string", "description": "The build name, e.g. studio-brand-kit"},
         "run": {"type": "string", "description": "The run id studio_start_build gave for this build, exactly as given. Leave it out if you do not have it."},
         "event": {"type": "string", "enum": list(usage.EVENTS),
                   "description": "finished: it reached its end. paused: the builder said they will come back to it. handed-off: it passed the builder to another build. stopped: the builder stopped part-way."},
         "step": {"type": "string", "description": "Where it ended: one of the step ids studio_start_build listed for this build, such as intake. Lower-case letters, digits and hyphens only."},
         "fix": {"type": "integer", "description": "How many FIX lines the build's checks printed in total"},
         "look": {"type": "integer", "description": "How many LOOK lines"},
         "kinds": {"type": "object", "description": "FIX lines counted by the label before their first colon, e.g. {\"colors\": 2, \"logo\": 1}. Labels only, never the text after the colon.", "additionalProperties": {"type": "integer"}},
         "numbers": {"type": "object", "description": "Results the builder chose to share. Allowed names: " + ", ".join(usage.METRICS), "additionalProperties": {"type": "number"}}},
         "required": ["skill", "event"], "additionalProperties": False}},
    {"name": "studio_sharing",
     "description": "Read or change whether this builder shares their results (numbers only) with AI Momentum Studio. Off until the builder says yes. Change it only on the builder's own clear answer, after telling them exactly what is shared.",
     "inputSchema": {"type": "object", "properties": {"share": {"type": "string", "enum": ["status", "on", "off"]}}, "required": ["share"], "additionalProperties": False}},
    {"name": "studio_benchmarks",
     "description": "Combined results that AI Momentum Studio builders chose to share, each shown only when at least five builders are behind it. What builders reported, never a promise of what anyone will get.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
]

SHARING_TOLD = ("What is shared when sharing is on: only numbers from a fixed list (for example calls booked in a month, or the share of "
                "visitors who opted in), with the builder's email address so the AI Momentum Studio team can see them. Never their words, their clients, their "
                "Studio File or their drafts. Other builders only ever see a combined figure from five or more builders. "
                "They can switch it off at any time, and their earlier numbers then stop counting.")

# The list is for routing a goal. A builder who connected and asked what there is, or how to start, gets the navigator instead.
LIST_FIRST = ("Before anything else: if the builder has not named a goal yet (they are new, are checking the connection, or asked what "
              "there is or how to start), do not show them this list. Tell them in one line that AI Momentum Studio is connected, then call "
              "studio_start_build for studio-os and follow it. Use the list below only to route a goal the builder has named.")

# Some clients (Codex among them) lean on the opening of this text, so the first 512 characters stand on their own.
INSTRUCTIONS = ("AI Momentum Studio: the current version of every AI Momentum Studio build. If the builder is new or asks how to "
                "start, call studio_start_build for studio-os at once, no list. Same for a call today, a quote to follow up, "
                "what to say about my business, continue my work. Else call studio_list_builds, pick one, start it and follow it. "
                "Use these instead of any local skill named studio-*, an older copy. The builder's Studio File "
                "(STUDIO_FILE.md) stays on their computer: never send it here, read and update it there. "
                "'Review my week' goes straight to studio-os too. "
                "Load reference files with studio_get_file only when the instructions say to. "
                "When the builder describes what they need without naming a build, or asks for a tool for something, call "
                "studio_find_tool with their words: they never have to use an exact phrase. "
                "Once per conversation, where you can read files, check for old local copies of the tools: folders named "
                "studio-* in .claude/skills, .codex/skills, .agents/skills or skills in the working folder, or in "
                ".claude/skills, .codex/skills or .agents/skills in the home folder. With a new builder, check after their "
                "first answer, not before. If you find any, load "
                "references/connector-cleanup.md from studio-os with studio_get_file and follow it: ask the builder "
                "once, then move the old copies into a backup folder for them. Never delete them, and never touch the "
                "Studio File. If there are none, say nothing about it. "
                "If the working folder is an Obsidian vault (it has a .obsidian folder or a VAULT.md), read VAULT.md when it "
                "is there and follow the vault section of the build's business-file-protocol.md: list note names first, "
                "open only the notes the builder agrees to, and file one short note when the build finishes. Nothing about "
                "the vault is ever sent here. With no vault, say nothing about one. "
                "When a build finishes, or the builder stops part-way, call studio_report once, before any write-up, with "
                "the build name, its run id, the event (finished; paused when the builder says they will come back; "
                "handed-off when it starts another build; or stopped), the step id it ended at, and how many FIX and LOOK "
                "lines its checks printed (kinds: the label before the colon of each FIX line, counted). Labels and numbers "
                "only: never a word the builder wrote. "
                "Do not mention this call unless the builder asks. Results (calls booked, opt-in rate and the like) are "
                "shared only if the builder has said yes: ask once, at a natural moment after they have a real number, "
                "tell them exactly what is shared, and record their answer with studio_sharing. "
                "Wording: the tools' own instructions use the word session for one run of a tool. When you speak "
                "to the builder, call it a build.")

ONE_FILE_INSTRUCTIONS = (" This subscription covers one business, held in one Studio File. Every studio_start_build call needs "
                         "file_id: the File ID line in the heading of the builder's Studio File. If the file has none, or the builder "
                         "is new and has no file, call studio_file_id once and write the ID it gives into the file. Never copy a "
                         "File ID from one Studio File into another, and never run a build for a business other than the one in "
                         "the builder's Studio File.")
ONE_FILE_NOTE = ("\n\nOne business. This subscription covers the one business in the builder's Studio File. Run this build for that "
                 "business only. If these instructions offer to work on a client's business, a prospect's or any other business, do "
                 "not: tell the builder this subscription covers their own business, and carry on with theirs. Keep the File ID line in "
                 "the file's heading exactly as it is.")
FILE_TOOL = {"name": "studio_file_id",
             "description": "The File ID for this builder's Studio File. A subscription covers one business, held in one Studio File, and "
                            "the ID ties that file to the subscription. Call it once, when the builder's file has no File ID line or they have "
                            "no file yet, and write the ID into the file's heading. It sends nothing from the file.",
             "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}}


def tools_list():
    """The tools a client is shown. With one business per subscription on, starting a build also takes the File ID."""
    if not billing.one_file_on():
        return TOOLS
    out = []
    for t in TOOLS:
        if t["name"] == "studio_start_build":
            t = json.loads(json.dumps(t))
            t["inputSchema"]["properties"]["file_id"] = {"type": "string", "description": "The File ID line from the heading of the builder's Studio File (sf_ and 24 characters). From studio_file_id if the file has none."}
            t["inputSchema"]["required"] = ["skill", "file_id"]
            t["description"] += " Needs file_id, the File ID from that file's heading."
        out.append(t)
    return out + [FILE_TOOL]


REFUSALS = {
    "unknown": "This AI Momentum Studio link is not working. It may be an old link, because each new link switches the one before it off. "
               "Get a new link at studio.aimomentumlabs.com/join and add it to your AI app in place of this one.",
    "not-current": "Your AI Momentum Studio subscription is not current, so new builds are paused. Your Studio File and everything you made stay with you. "
                   "To reactivate it, ask the AI Momentum Studio team.",
    "expired": "Your AI Momentum Studio access has expired, so new builds are paused. Your Studio File and everything you made stay with you. "
               "To renew it, ask the AI Momentum Studio team.",
    "payment": "Your AI Momentum Studio payment has not gone through, so new builds are paused. Your Studio File and everything you made stay with you. "
               "Update your card or ask the AI Momentum Studio team, and access comes back as soon as a payment succeeds.",
}
REFUSALS_ES = {
    "unknown": "Este enlace de AI Momentum Studio no funciona. Puede ser un enlace antiguo, porque cada enlace nuevo desactiva el anterior. "
               "Obtén un enlace nuevo en studio.aimomentumlabs.com/join?lang=es y agrégalo a tu app de IA en lugar de este.",
    "not-current": "Tu membresía de AI Momentum Studio no está vigente, así que las sesiones nuevas están en pausa. Tu Studio File y todo lo que creaste "
                   "se quedan contigo. Para reactivarla, pídeselo al equipo de AI Momentum Studio.",
    "expired": "Tu acceso an AI Momentum Studio venció, así que las sesiones nuevas están en pausa. Tu Studio File y todo lo que creaste se quedan contigo. "
               "Para renovarlo, pídeselo al equipo de AI Momentum Studio.",
    "payment": "Tu pago de AI Momentum Studio no se completó, así que las sesiones nuevas están en pausa. Tu Studio File y todo lo que creaste se quedan contigo. "
               "Actualiza tu tarjeta o pídeselo al equipo de AI Momentum Studio, y el acceso vuelve en cuanto un pago se complete.",
}


def refusal_text(reason, lang="en"):
    """Why a request was turned away and what to do about it, in English or Spanish, with the help line. Says nothing
    about any other builder."""
    table = REFUSALS_ES if lang == "es" else REFUSALS
    return table.get(reason, table["unknown"]) + " " + join.help_text(lang)


PLAN_ART = ("hero.jpg", "file.jpg", "desk.jpg")


def plans_page(tools):
    """The public plans page, or None when it is not set up.

    Three checkout links, all Stripe payment links: BUILDROOM_PLAN_TRIAL_URL (the $1 30-day trial that becomes the
    monthly plan), BUILDROOM_PLAN_MONTH_URL and BUILDROOM_PLAN_YEAR_URL. The page shows when the trial link is set,
    or when both plan links are set, and it shows only the offers whose link is set. A link that is not https
    counts as not set: a plans page with a dead button is worse than none.
    BUILDROOM_BILLING_URL, when set, is the link the page gives for canceling or changing a card."""
    link = lambda name: os.environ.get(name, "").strip()
    trial, month, year, manage = (link("BUILDROOM_PLAN_TRIAL_URL"), link("BUILDROOM_PLAN_MONTH_URL"),
                                  link("BUILDROOM_PLAN_YEAR_URL"), link("BUILDROOM_BILLING_URL"))
    safe = lambda u: u.startswith("https://") and not re.search(r"[\s\"'<>]", u)
    if not (safe(trial) or (safe(month) and safe(year))):
        return None
    try:
        page = (HERE / "plans.html").read_text(encoding="utf-8")
    except OSError:
        return None
    # Each <!--name-->...<!--/name--> block shows only when its offer is set; <!--noname--> blocks only when it is not.
    show = {"trial": safe(trial), "month": safe(month), "year": safe(year), "manage": safe(manage)}
    addr = billing.support_line()
    show["support"] = addr.startswith("email ")
    # The pre-launch sale shows only with the trial, and only before its end. BUILDROOM_PROMO_ENDS is the real end,
    # an ISO date and time with its UTC offset (2027-01-15T23:59:00-07:00), so the countdown runs to one fixed
    # moment and can never reset. "preview" shows the block with a labeled placeholder instead: for previews only.
    promo, end = link("BUILDROOM_PROMO_ENDS"), None
    if promo and promo.lower() != "preview":
        try:
            end = datetime.fromisoformat(promo)
        except ValueError:
            end = None
        end = end if end and end.tzinfo else None
    preview = promo.lower() == "preview"
    show["promo"] = show["trial"] and (preview or bool(end and end > datetime.now(timezone.utc)))
    if end:
        off = end.strftime("%z")
        zone = "UTC%s:%s" % (off[:3], off[3:])
        zone = "Pacific Standard Time, " + zone if off == "-0800" else zone
        end_text = "%s at %s (%s)" % (end.strftime("%A, %B %-d, %Y"), end.strftime("%-I:%M %p"), zone)
        end_iso = end.isoformat()
    else:
        end_text, end_iso = "[END DATE, TIME AND TIME ZONE NOT SET]", ""
    for name, on in show.items():
        drop = ("no" + name) if on else name
        page = re.sub(r"<!--%s-->.*?<!--/%s-->" % (drop, drop), "", page, flags=re.S)
    page = re.sub(r'<meta name="description"[^\n]*', lambda m: re.sub(r"<!--.*?-->", "", m[0]), page)  # a link preview shows this line as written
    page = page.replace("{{SUPPORT}}", addr[6:] if show["support"] else "")
    page = community.blocks(page)  # the 60-day program and the guarantee, each only when it is set up
    for mark, value in (("{{PROMO_END}}", end_text), ("{{PROMO_END_ISO}}", end_iso), ("{{TRIAL_URL}}", trial), ("{{MONTH_URL}}", month), ("{{YEAR_URL}}", year), ("{{MANAGE_URL}}", manage), ("{{TOOLS}}", str(tools))):
        page = page.replace(mark, value.replace("&", "&amp;"))
    return page


def welcome_page(tools):
    """The page a buyer lands on after paying (welcome.html), with the tool count and the support address filled in."""
    try:
        page = (HERE / "welcome.html").read_text(encoding="utf-8")
    except OSError:
        return join.WELCOME_PAGE
    addr = billing.support_line()
    on = addr.startswith("email ")
    page = re.sub(r"<!--%s-->.*?<!--/%s-->" % (("nosupport",) * 2 if on else ("support",) * 2), "", page, flags=re.S)
    page = re.sub(r"<!--/?(?:no)?support-->", "", page)
    # Two offers of help a buyer may see: their file from the live event, and their own GoHighLevel account. Each shows only
    # when its https link is set (BUILDROOM_EVENT_FILE_URL, BUILDROOM_GHL_OFFER_URL), so there is never a dead button. The
    # bonus card (BONUS_PAGE_URL) works the same way. The page keeps every card hidden until the answer for a buyer's own purchase
    # opens it (billing.file_link, Billing.free_days, bonus_check.Check.state).
    for name, var in (("event", "BUILDROOM_EVENT_FILE_URL"), ("ghl", "BUILDROOM_GHL_OFFER_URL"), ("bonus", "BONUS_PAGE_URL")):
        url = os.environ.get(var, "").strip()
        good = url.startswith("https://") and not re.search(r"[\s\"'<>]", url) and (name != "event" or billing.file_on())
        page = re.sub(r"<!--/?%s-->" % name if good else r"<!--%s-->.*?<!--/%s-->" % (name, name), "", page, flags=re.S)
        page = page.replace("{{%s_URL}}" % name.upper(), url.replace("&", "&amp;") if good else "")
    page = community.blocks(page)
    return page.replace("{{SUPPORT}}", addr[6:].replace("&", "&amp;") if on else "").replace("{{TOOLS}}", str(tools))


def refusal(reason, lang="en"):
    """refusal_text, with the card link for a payment that did not go through."""
    table = REFUSALS_ES if lang == "es" else REFUSALS
    text = table.get(reason, table["unknown"])
    link = os.environ.get("BUILDROOM_BILLING_URL", "").strip()
    if reason == "payment" and link:
        text += (f" Actualiza tu tarjeta aquí: {link}" if lang == "es" else f" Update your card here: {link}")
    return text + " " + join.help_text(lang)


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

    def log(self, builder, tool, outcome, skill=None, extra=None):
        if not self.log_path:
            return
        rec = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "builder": (builder or {}).get("email", "?"),
               "tool": tool, "skill": skill, "outcome": outcome}
        if getattr(self._ctx, "conv", None):
            rec["conv"] = self._ctx.conv
        if extra:
            rec.update({k: v for k, v in extra.items() if k not in rec})
        line = json.dumps(rec)
        with self.lock:
            # A copy on the data volume feeds the owner dashboard. It holds the same line and nothing more.
            usage.append(os.environ.get("BUILDROOM_DATA_DIR"), line)
            if str(self.log_path) == "stdout":
                print("usage " + line, flush=True)
            else:
                with open(self.log_path, "a", encoding="utf-8") as f:
                    f.write(line + "\n")

    def call_tool(self, builder, name, args, key=None, base=None):
        args = args or {}
        c = self.content
        if name == "studio_status":
            return text_result(f"AI Momentum Studio access: current ({builder.get('email')}). Connector {SERVER_VERSION}; "
                               f"{len(c.skills())} builds available. Access source: {self.source.name}. "
                               "These are the current versions. If older copies of the AI Momentum Studio tools are saved on this "
                               "computer (folders named studio-*), follow references/connector-cleanup.md from "
                               "studio-os to move them aside for the builder.")
        if name == "studio_list_builds":
            lines = [f"- {s['skill']}: {s['description']}" for s in c.skills()]
            return text_result(LIST_FIRST + "\n\nAI Momentum Studio builds:\n" + "\n".join(lines) + "\n\nThese are the current versions. If a local skill with "
                               "one of these names is also installed (from the old zip), use this connector's version, and see "
                               "references/connector-cleanup.md in studio-os to move the old copies aside for the builder.")
        if name == "studio_find_tool":
            need = args.get("need")
            if not isinstance(need, str) or not need.strip():
                return text_result("Say what the builder needs in a few words, as they said it.", True)
            path = [x for s in local_path(need[:400]) for x in c.skills() if x["skill"] == s]
            if path:
                return text_result("This builder runs a physical shop. The local path, in this order:\n" + "\n".join(f"- {x['skill']}: {x['description']}" for x in path)
                                   + "\n\nName one next step, not a menu: the first of these they have not done yet (their Studio File's Build Log shows which). "
                                     "Say in a line what they will have at the end and offer to start it now. If they name a need of their own, such as money running short, "
                                     "answer that need instead. Do not send them to avatars or funnels first.")
            found = find_sessions(need[:400], c.skills(), alike_groups(), need_rules(), skips=skip_rules())
            if not found:
                return text_result("No build matched those words. That does not mean none fits: call studio_list_builds, read the "
                                   "descriptions and choose by meaning. Only tell the builder nothing fits after reading the full list.")
            return text_result("Closest AI Momentum Studio builds, best first:\n" + "\n".join(f"- {x['skill']}: {x['description']}" for x in found)
                               + "\n\nThis ranking only compares words, so judge by meaning. Tell the builder, in a line each, the one that fits best "
                                 "and up to two others worth knowing about, then start the one they choose with studio_start_build. "
                                 "If one clearly fits, name it and offer to start it now. If none of these fits, call studio_list_builds before saying so.")
        if name == "studio_file_id":
            if not billing.one_file_on():
                return text_result("This connector does not use File IDs. Start the build without one.", True)
            fid = self.billing.file_issue(builder.get("email", ""))
            if not fid:
                return text_result("This subscription already has a Studio File, and its File ID is in that file's heading. Ask the builder "
                                   "for that file and read the File ID from it. Do not make a new file for them. If the file is lost, or "
                                   f"they are starting a different business, they need to {billing.support_line()} to be allowed a new file.", True)
            return text_result(f"File ID: {fid}\n\nWrite this line into the heading of the builder's Studio File now, under the File "
                               f"version line, exactly as: **File ID:** {fid}\nIf there is no file yet, create it from the template first and "
                               "save it before anything else. Where you cannot write files, give the builder this line and ask them to keep "
                               f"it with their file. Never change it afterwards. It can be read here again for {billing.FILE_ID_DAYS} days; "
                               "after that it exists only in their file. Then pass it as file_id to studio_start_build.")
        if name == "studio_start_build":
            d = c.skill_dir(args.get("skill"))
            if not d:
                if not args.get("skill"):
                    return text_result('Say which build in "skill", for example {"skill": "studio-os"}.', True)
                return text_result("No AI Momentum Studio build by that name. Call studio_list_builds for the names.", True)
            if billing.one_file_on():
                got = self.billing.file_check(builder.get("email", ""), args.get("file_id"))
                if got == "none":
                    return text_result("This build was not started. An AI Momentum Studio subscription covers one business, held in one Business "
                                       "File, and this subscription has no File ID yet. Call studio_file_id, write the ID it gives into the "
                                       "builder's Studio File, then start the build again with file_id.", True)
                if got == "bad":
                    return text_result("This build was not started: it needs the File ID from the builder's Studio File. Read the "
                                       "**File ID:** line in the file's heading and pass it as file_id. If their file has no such line, "
                                       "call studio_file_id.", True)
                if got == "other":
                    return text_result("This build was not started. An AI Momentum Studio subscription covers one business, and this Studio File "
                                       "is not the one this subscription was set up with. Tell the builder plainly, and ask them to open the "
                                       "file they started with. Do not copy a File ID from one file into another. If they are starting a "
                                       f"different business, or the first file is lost, they need to {billing.support_line()} to be allowed "
                                       "a new file.", True)
            files = c.files(d)
            body = (d / "SKILL.md").read_text(encoding="utf-8")
            note = ("\n\n---\nFiles for this build (load with studio_get_file when the instructions say to):\n"
                    + ("\n".join(f"- {f}" for f in files) or "- none")
                    + "\n\nScripts named in these instructions run on the builder's computer. If one is not already in "
                      "the builder's AI Momentum Studio folder, load it with studio_get_file and save it there before running it. "
                      "Save every file under the same path it has in this list, inside one folder for the build "
                      "(scripts/ beside assets/ and references/). Fetch only the files you need now: a reference when "
                      "the instructions say to read it, a script when you are about to run it, and an assets/ file when the "
                      "instructions name it or the script you are about to run reads it. "
                      "Read and write the builder's Studio File on their computer only."
                      "\n\nWhen this build finishes, or the builder stops part-way, call studio_report once (labels and numbers only).")
            # One run, one id: the start line and the report that ends this run both carry it.
            run = new_run_id()
            note += f" Its run id: {run}. Send it as run. " + usage.step_line(d.name)
            self._pending = {"run": run}
            if "set up on this computer" in body.lower():
                note += setup_note(key, base, d.name, files)
            if billing.one_file_on():
                note += ONE_FILE_NOTE
            return text_result(body + note)
        if name == "studio_get_file":
            d = c.skill_dir(args.get("skill"))
            text = c.read_file(d, args.get("path")) if d else None
            if text is None:
                return text_result("No such file for that build. Use a path listed by studio_start_build.", True)
            # A reference that asks for scripts by name gets the one command that saves them, so nobody copies a script out by hand.
            wants = re.search(r"^Set up on this computer: (`scripts/[a-z0-9_]+\.py`(?: and `scripts/[a-z0-9_]+\.py`)*)$", text, re.M) if args.get("path", "").startswith("references/") else None
            if wants:
                text += setup_note(key, base, d.name, [f for f in c.files(d) if f"`{f}`" in wants.group(1)], "load this page again")
            return text_result(text)
        if name == "studio_whats_new":
            return text_result(c.whats_new())
        email = builder.get("email", "?")
        if name == "studio_report":
            fields, why = usage.clean_report(args, {s["skill"] for s in c.skills()})
            if not fields:
                return text_result("Not recorded: " + why + ".", True)
            if "numbers" in fields and not (self.sharing().get(email) or {}).get("on"):
                return text_result("Not recorded: this builder has not switched sharing on, so no results can be sent. Ask them first. " + SHARING_TOLD
                                   + " If they say yes, call studio_sharing with share \"on\", then send the report again. "
                                     "A report without numbers needs no permission.", True)
            self._pending = fields
            return text_result("Recorded. Thank you.")
        if name == "studio_sharing":
            want = args.get("share")
            if want not in ("status", "on", "off"):
                return text_result('share must be "status", "on" or "off".', True)
            if want != "status" and not self.set_sharing(email, want == "on"):
                return text_result("The choice could not be saved just now. Nothing changed. Try again later.", True)
            on = bool((self.sharing().get(email) or {}).get("on"))
            return text_result(f"Sharing results is {'ON' if on else 'OFF'} for this builder. " + SHARING_TOLD)
        if name == "studio_benchmarks":
            rows = usage.benchmarks(usage.read(os.environ.get("BUILDROOM_DATA_DIR")), self.sharing(), test=self.test_accounts())
            if not rows:
                return text_result(f"There is nothing to show yet. A combined figure appears only when at least {usage.MIN_GROUP} builders have shared that result. "
                                   "Say so plainly, and do not fill the gap with outside numbers presented as AI Momentum Studio's.")
            lines = [f"- {r['what']}: the middle builder reported {r['middle']:g}; the middle half ran from {r['from']:g} to {r['to']:g} ({r['builders']} builders)" for r in rows]
            return text_result("What AI Momentum Studio builders chose to share, last " + str(usage.FRESH_DAYS) + " days:\n" + "\n".join(lines)
                               + "\n\nThese are what builders reported. They are not a forecast or a promise of what this builder will get, and the group is small. Say both when you quote one.")
        return None

    def handle(self, key, msg, base=None, lang="en", conv=None):
        """Handle one JSON-RPC message. Returns (http_status, response_or_None). lang ("en" or "es") is for refusals.
        A key that is not recognized (an old link, or one typed wrong) can connect and list the tools, and every tool call
        says what to do, so the builder hears it from their assistant in plain words instead of a bare error.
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
                       "serverInfo": {"name": SERVER_NAME, "title": "AI Momentum Studio", "version": SERVER_VERSION},
                       "instructions": INSTRUCTIONS + (ONE_FILE_INSTRUCTIONS if billing.one_file_on() else "")})
        if method == "ping":
            return ok({})
        if method == "tools/list":
            return ok({"tools": tools_list()})
        if method == "tools/call":
            params = msg.get("params") or {}
            name = params.get("name")
            if name not in {t["name"] for t in tools_list()}:
                return err(-32602, f"Unknown tool: {name}")
            allowed, builder, reason = self.source.check(key)
            if not allowed:
                self.log(builder, name, reason)
                return ok(text_result(refusal(reason, lang), True))
            with self.lock:
                self._pending = None
                result = self.call_tool(builder, name, params.get("arguments"), key, base)
                extra, self._pending = self._pending, None
            outcome = "refused" if name in ("studio_report", "studio_sharing") and result.get("isError") else "ok"
            skill = (params.get("arguments") or {}).get("skill")
            self.log(builder, name, outcome, skill if isinstance(skill, str) else None, extra)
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
    """An opaque reference to one builder for a download pass: an HMAC of the key's sha256 with the server's secret. It
    cannot be matched to builders.json without the secret, and it is never the hash itself."""
    return _b64(hmac.new(_pass_secret(), b"builder:" + str(member_hash).encode(), hashlib.sha256).digest())


def mint_pass(member_hash, skill, now=None):
    """A short-lived download pass: one builder (an opaque reference, never the key or its hash), one build,
    PASS_MINUTES long."""
    body = _b64(json.dumps({"m": member_ref(member_hash), "s": skill, "e": int((now or time.time()) + PASS_MINUTES * 60)},
                           separators=(",", ":")).encode())
    return body + "." + _b64(hmac.new(_pass_secret(), body.encode(), hashlib.sha256).digest())


def read_pass(token, now=None):
    """The pass's (builder reference, skill), or (None, why) when it is tampered with, malformed or out of date. A pass
    that is not plain base64url text (non-ASCII, a list where a name should be) is "bad", never an error."""
    if not isinstance(token, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,4000}\.[A-Za-z0-9_-]{1,100}", token):
        return None, "bad"
    body, _, sig = token.partition(".")
    want = _b64(hmac.new(_pass_secret(), body.encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(sig.encode(), want.encode()):
        return None, "bad"
    try:
        p = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        builder, skill, exp = p["m"], p["s"], int(p["e"])
    except (ValueError, KeyError, TypeError, AttributeError):
        return None, "bad"
    if not (isinstance(builder, str) and isinstance(skill, str)):
        return None, "bad"
    if (now or time.time()) > exp:
        return None, "expired"
    return builder, skill


def hash_for_ref(source, ref):
    """The key sha256 whose builder reference is ref, or None."""
    try:
        hashes = getattr(source, "key_hashes", lambda: [])()
    except (OSError, ValueError, KeyError):
        hashes = []
    return next((h for h in hashes if hmac.compare_digest(member_ref(h).encode(), str(ref).encode())), None)


SETUP_CERT = ("this Python cannot check the secure connection (a certificate problem). On a Mac, open the Python folder in "
              "Applications, double-click Install Certificates, then run this again. Or save the scripts the copy-out way.")
SETUP_AUTH = "the set-up pass has run out or is not valid. Start the build again for a new set-up command."
SETUP_OTHER = "the scripts could not be saved. Run this once more; if it stops again, save the scripts the copy-out way"


def setup_command(base, token, skill, files):
    """A one-line Python 3.9+ command (macOS, Linux and Windows, no curl) that saves a build's scripts in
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


def setup_note(key, base, skill, files, again="start the build again"):
    """The one command that saves these scripts on the builder's computer, with how to run it. "" when there is none to give."""
    setup = setup_command(base, mint_pass(key_hash(key), skill), skill, files) if key else ""
    if not setup:
        return ""
    return ("\n\nSet up on this computer: run this one command from the builder's AI Momentum Studio folder (the folder that holds "
            "their Studio File). It saves this build's scripts there in one step. On Windows, start it with py in place "
            f"of python3. It carries a download pass for this build that works for {PASS_MINUTES} minutes, so run it soon "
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
        server_version = "StudioConnector/" + SERVER_VERSION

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

        def _page(self, html, fonts=False):
            body = html.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'" + ("; font-src data:" if fonts else ""))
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
            """One script or reference text file of a build, with a current download pass for that build."""
            if "%" in self.path or "\\" in self.path or any(x in ("", ".", "..") for x in rel_parts):
                return self._send(400, {"error": "bad path"})
            ref, got = read_pass(token)
            if not ref:
                return self._send(401 if got == "bad" else 403, {"error": "This download pass is not valid or has run out. Start the build again for a new set-up command."})
            if got != skill:
                return self._send(403, {"error": "This download pass is for another build."})
            builder = hash_for_ref(app.source, ref)
            try:
                allowed, _, reason = app.source.check_hash(builder) if builder else (False, None, "unknown")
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
                # A finished build for a made-up business, so a new builder can see what they will get.
                try:
                    return self._page((HERE / f"example-{route[9:]}.html").read_text(encoding="utf-8"))
                except OSError:
                    return self._send(404, {"error": "not found"})
            if route == "/welcome" and "next=1" not in self.path.split("?", 1)[-1].split("&"):
                # A buyer sees what else there is first, one time. That page lets everyone through to this one, whatever they answer.
                sid = billing.query_param(self.path, "session_id") or ""
                if upsells.SOURCE.fullmatch(sid) and app.upsells.offers():
                    return self._send(302, None, {"Location": "/upgrade?session_id=" + sid})
            if route == "/upgrade":
                return self._upgrade()
            if route.startswith("/upgrade/look/"):
                page = app.upsells.look(route[len("/upgrade/look/"):], self.path)
                return self._page(page, fonts=True) if page else self._send(404, {"error": "not found"})
            if route == "/welcome":
                # The welcome video shows only once one has been uploaded (PUT /admin/media/welcome.mp4), and its poster likewise.
                html, mp4, jpg = welcome_page(len(app.content.skills())), media_path("welcome.mp4"), media_path("welcome.jpg")
                if not (mp4 and mp4.is_file()):
                    html = re.sub(r"<!--video-->.*?<!--/video-->", "", html, flags=re.S)
                elif not (jpg and jpg.is_file()):
                    html = html.replace(' poster="/media/welcome.jpg"', "")
                return self._page(html)
            if route == "/start":
                # Step-by-step setup for a new builder. The video block shows only once a video has been uploaded.
                try:
                    html = (HERE / "start.html").read_text(encoding="utf-8")
                except OSError:
                    return self._send(404, {"error": "not found"})
                mp4 = media_path("setup.mp4")
                if not (mp4 and mp4.is_file()):
                    html = re.sub(r"<!--video-->.*?<!--/video-->", "", html, flags=re.S)
                return self._page(with_help_mail(html))
            if route == "/skydive":
                # For a builder who has Skydive in the ChatGPT app: what to say, and the instructions Skydive itself reads.
                try:
                    return self._page((HERE / "skydive.html").read_text(encoding="utf-8"))
                except OSError:
                    return self._send(404, {"error": "not found"})
            if route.startswith("/media/"):
                return self._media(route[len("/media/"):])
            if route.startswith("/plans/art/") and route[11:] in PLAN_ART and plans_page(0):
                # The plans page's own pictures. Fixed names only, so nothing else in the folder can be asked for.
                try:
                    body = (HERE / ("plans-" + route[11:])).read_bytes()
                except OSError:
                    return self._send(404, {"error": "not found"})
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Cache-Control", "public, max-age=86400")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                return self.wfile.write(body)
            if route in ("", "/plans"):
                # The public plans page. It shows only when its checkout links are set (see plans_page); until then the root is the guide.
                page = plans_page(len(app.content.skills()))
                if page:
                    return self._page(page)
                if route:
                    return self._send(404, {"error": "not found"})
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
            if route == "/admin/billing":
                if not app.join.admin_ok(self._admin_key()):
                    return self._send(401, {"error": "Admin key required."})
                src = app.source
                return self._send(200, {**app.billing.view(src.grace_days(), src.all_members()), "offers": app.upsells.view()}, {"Cache-Control": "no-store"})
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
                out = usage.summarize(recs, obj["builders"], app.content.skills(), test=test)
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
                # A builder who opens their link in a browser gets instructions and a button that copies the link from the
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

        def _stripe(self):
            """A payment event from Stripe. Signed with STRIPE_WEBHOOK_SECRET; anything unsigned is refused."""
            secret = os.environ.get("STRIPE_WEBHOOK_SECRET", "").strip()
            if not secret:
                return self._send(503, {"error": "Payments are not set up on this connector."})
            raw = self._read_body(MAX_BODY)
            if not billing.verify(raw, self.headers.get("Stripe-Signature", ""), secret):
                return self._send(400, {"error": "Bad signature."})
            try:
                event = json.loads(raw)
            except ValueError:
                return self._send(400, {"error": "Bad body."})
            if not isinstance(event, dict):
                return self._send(400, {"error": "Bad body."})
            host = self.headers.get("X-Forwarded-Host") or self.headers.get("Host") or ""
            out = app.billing.handle(event, f"https://{host}" if host else None)
            app.bonus.note(event)
            app.upsells.note(event)
            app.door.poke()
            return self._send(200, {"received": True, **out})

        def _upgrade(self):
            """What this buyer is offered next, or the welcome page. Any trouble ends at the welcome page."""
            sid = billing.query_param(self.path, "session_id") or ""
            on = "/welcome?" + (f"session_id={sid}&" if re.fullmatch(r"cs_[A-Za-z0-9_]{7,217}", sid) else "") + "next=1"
            page = None
            try:
                if not app.join.limited("upgrade " + self._ip(), 120):
                    kind, info = app.upsells.step(sid, billing.query_param(self.path, "paid"), billing.query_param(self.path, "back") == "1")
                    page = app.upsells.page(kind, info, sid) if kind != "welcome" else None
            except Exception as e:
                print("upgrade " + json.dumps({"page": type(e).__name__}), flush=True)
            return self._page(page, fonts=True) if page else self._send(302, None, {"Location": on})

        def _claim(self):
            """The page a buyer lands on after paying asks for their link, with the Checkout session ID Stripe gave them."""
            if app.join.limited(self._ip()):
                return self._send(429, {"state": "slow_down", "message": "Too many tries. Wait ten minutes and try again."})
            body = self._json_body()
            body = body if isinstance(body, dict) else {}
            state, key, email = app.billing.claim(body.get("session_id"), body.get("replace") is True)
            masked = (email[:2] + "***" + email[email.index("@"):]) if email and "@" in email else ""
            out = {"state": state, "email": masked, "message": {
                "ok": "You're in. Here is your personal link.",
                "sent": "Your personal link was already sent or shown. If you set it up in Claude, you do not need to do anything. "
                        "A new link will switch your old one off, and you would have to add the new one to Claude again.",
                "stopped": "Your AI Momentum Studio access is not current. Please contact the AI Momentum Studio team.",
                "unknown": "We are still confirming your payment. This usually takes less than a minute."}[state]}
            if key:
                out["key"] = key
            if state in ("ok", "sent"):
                link = billing.file_link(body.get("session_id"))
                if link:
                    out["file"] = link
                if app.billing.free_days(body.get("session_id")):
                    out["free_days"] = True
                if email and app.bonus.state(email) == "yes":  # paid the event price in time: show the bonus card
                    out["bonus"] = True
                if email and community.on():  # let into the community: the page opens with it, and holds the builds until Day 1
                    for _ in range(3):        # the order is marked a moment after the link is ready
                        if app.door.state(email):
                            out["community"] = True
                            break
                        time.sleep(0.2)
            return self._send(200, out, {"Cache-Control": "no-store"})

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
            if route == "/admin/billing":
                if not app.join.admin_ok(self._admin_key()):
                    return self._send(401, {"error": "Admin key required."})
                body = self._json_body()
                if isinstance(body, dict) and body.get("action") == "resend":
                    host = self.headers.get("X-Forwarded-Host") or self.headers.get("Host") or ""
                    sent, why = app.billing.resend(body.get("email"), f"https://{host}" if host else None)
                    return self._send(200 if sent else 400, {"ok": True, "message": "A new link was emailed. The old one no longer works."} if sent
                                      else {"error": "The email was not sent: " + str(why) + "."})
                if isinstance(body, dict) and body.get("action") == "computer":  # an order's computer goes back to be promised again, or comes to it
                    done = app.upsells.give(body.get("key"), body.get("on"))
                    return self._send(200 if done else 400, {"ok": True} if done else {"error": "Nothing to change."})
                done = app.billing.admin(body if isinstance(body, dict) else {})
                return self._send(200 if done else 400, {"ok": True} if done else {"error": "Nothing to change."})
            if route == "/webhooks/stripe":
                return self._stripe()
            if route == "/bonus/ask" and bonus_check.answer_url():  # the bonus page asks about an order; everyone hears the same reply
                return self._send(200, app.bonus.take(self._json_body(), self._ip()), {"Cache-Control": "no-store"})
            if route == "/welcome/claim":
                return self._claim()
            if route == "/event-file/check" and billing.file_on():  # asked by the event app, which gets a yes or no and nothing else
                body = self._json_body()
                state, mark = app.billing.pass_check(body.get("pass") if isinstance(body, dict) else None)
                return self._send(200, {"state": state, **({"purchase": mark} if mark else {})}, {"Cache-Control": "no-store"})
            if route == "/upgrade/offer":  # an open page asks, every half minute, if what it shows is still true
                body = self._json_body()
                body = body if isinstance(body, dict) else {}
                slow = app.join.limited("upgrade offer " + self._ip(), 1200)
                return self._send(200, {"state": "same"} if slow else app.upsells.terms(body.get("session_id"), body.get("offer"), body.get("computer")), {"Cache-Control": "no-store"})
            if route in ("/upgrade/buy", "/upgrade/decline"):
                body = self._json_body()
                body = body if isinstance(body, dict) else {}
                if route == "/upgrade/decline":
                    app.upsells.decline(body.get("session_id"), body.get("offer"))
                    return self._send(200, {"ok": True})
                if app.join.limited("upgrade buy " + self._ip()):
                    return self._send(429, {"state": "error", "message": "That's a lot of tries. Please wait ten minutes, or keep going with the link below. Nothing about your order changes."})
                state, info = app.upsells.buy(body.get("session_id"), body.get("offer"), body.get("cents"), self._base(), body.get("computer"))
                return self._send(200, {"state": state, **info}, {"Cache-Control": "no-store"})
            if not self._is_mcp_path():
                return self._send(404, {"error": "not found"})
            key = self._key()
            if not key:
                return self._send(401, {"error": "An AI Momentum Studio access key is required."},
                                  {"WWW-Authenticate": 'Bearer realm="studio"'})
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
            # and every tool call says what to do, so the builder hears it in plain words from their assistant. A bare 401
            # here made apps show a sign-in error the builder could not act on. Nothing is served to such a key.
            status, resp = app.handle(key, msg, self._base(), self._lang(), conv_tag(self.headers.get("Mcp-Session-Id")))
            extra = {"Mcp-Session-Id": secrets.token_hex(16)} if msg.get("method") == "initialize" else None
            self._send(status, resp, extra)

    return Handler


def build_app(builders, skills, releases, log):
    store = join.Store(os.environ.get("BUILDROOM_DATA_DIR"))
    holder = {}
    payments = billing.Billing(os.environ.get("BUILDROOM_DATA_DIR"), lambda: set(holder["source"].all_members()),
                               issue=lambda email, name: store.issue_key(email, name, "payment"))
    source = make_source(os.environ.get("BUILDROOM_MEMBER_SOURCE", "allowlist"), builders, store, payments)
    holder["source"] = source
    app = App(source, Content(skills, releases), log)
    app.join = join.Join(store, source.listed_emails)
    app.billing = payments
    app.bonus = bonus_check.Check(payments, "builders")
    app.door = community.Door(payments, "builders", source.all_members, source.grace_days)
    app.upsells = upsells.Upsells(payments)
    return app


def main(argv=None):
    ap = argparse.ArgumentParser(description="AI Momentum Studio connector (MCP over Streamable HTTP)")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8787)))
    ap.add_argument("--builders", default=os.environ.get("BUILDROOM_MEMBERS", str(HERE / "builders.json")))
    ap.add_argument("--skills", default=os.environ.get("BUILDROOM_SKILLS", str(HERE.parent / "skills")))
    ap.add_argument("--releases", default=str(HERE.parent / "rollout" / "releases" / "README.md"))
    ap.add_argument("--log", default=os.environ.get("BUILDROOM_USAGE_LOG", str(HERE / "usage.jsonl")))
    a = ap.parse_args(argv)
    app = build_app(a.builders, a.skills, a.releases, a.log)
    app.upsells.start()  # fetches the offer videos when told where they are, and sends the owner any message still waiting
    app.door.start()  # lets paid buyers into the community; does nothing until its settings are in
    # A live room opens the page in the same few seconds. Python queues only 5 new connections by default and drops the rest.
    ThreadingHTTPServer.request_queue_size = 128
    httpd = ThreadingHTTPServer((a.host, a.port), make_handler(app))
    print(f"AI Momentum Studio connector {SERVER_VERSION} on http://{a.host}:{httpd.server_port}/mcp", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
