#!/usr/bin/env python3
"""YouTube Engine and GoHighLevel (beta): a Social Planner draft for one long video or one Short. Test with one video first.

Commands (run from the folder that holds the Studio File):
  python3 ghl_youtube.py accounts
        the YouTube accounts connected in Social Planner, by name (read only). When two carry the same name, each is
        shown with its id, which --account also takes.
  python3 ghl_youtube.py draft --list L-2027-01-04-1 [--items 1 2] [--account "Name"] [--yes]
        makes a draft in Social Planner for each item of a list that yt_log.py drafts printed. One item is one draft for
        one YouTube account, one request.

Without --yes it reads and prints the plan, and says "Nothing was changed". --yes is for a live session with the builder,
never a scheduled run: it also needs the builder's yes recorded with yt_log.py approve for exactly those item numbers on
that list, for each video as it stands now (a changed title, description, privacy level or video link needs a new list and
a new yes). The checker runs again just before a draft is sent, and a FIX stops the send. The latest list wins: a list
replaced by a newer one for the same video is never sent, and neither is a yes that was withdrawn.

Sending is one guarded step for each item. The run holds the one lock (youtube/.sending.lock, shared with yt_log.py) from
start to end, so a yes cannot be withdrawn and a list cannot be replaced half-way: those commands say "a send is running"
and wait. Immediately before each create request the log and youtube/ghl/<id>.json are read again from disk, and a
withdrawal, a newer list, a changed item, a damaged file or a lock that is no longer this run's stops that item. The lock
is never treated as left over because it is old: only when its process is gone, and on Windows, where that cannot be
asked, only when the builder removes it (yt_log.py unlock).

A draft is never sent twice. Before the create request goes out, an "about to send" mark is written to the log and to
youtube/ghl/<id>.json. That mark is the guard, also when the lock file was deleted: any end between the mark and a
recorded result (a stop by hand, a crash, a timeout, a reset, an error on GoHighLevel's side, a 408, 409, 425 or 429)
counts as an unclear answer, and so does any answer that does not clearly carry the new draft: no id at results.post._id,
an id that is not one ("undefined", "null", shorter than 8 characters, with a space, or holding the key), "success" that is
not true, a statusCode of 400 or more in the body, an empty answer, "queued". A create is sent once and never again by the
same run. The video is then not listed, approved or sent again until the builder has looked in Social Planner and
yt_log.py wrote records what is there (--ref or --not-added). wrote can also correct a record later, in either
direction, and works from youtube/ghl/<id>.json when the list is no longer in the log. An item left alone for that reason
is named on a line of its own in every later run, in yt_log.py status, and by approve --withdraw and unlock: none of them
says "nothing will be sent" for it. A look at the posts already in Social Planner is one more guard, not the only one.
With more than one YouTube account connected, the list itself must name the account (yt_log.py drafts --account), so the
builder's yes covers which channel the draft goes to.

It only ever creates a draft. It never schedules, never publishes and never uploads a video: the builder attaches the video
file and sets the time in Social Planner, or a hosted https link the builder saved (youtube/inbox/media-<id>.txt) goes in
the draft. It is not confirmed that Social Planner takes a YouTube draft with no video; when GoHighLevel refuses one, this
script says so and points at the by-hand page. After a draft, the builder still sets the altered content answer, the
audience setting and paid promotion in YouTube Studio: it is not confirmed that GoHighLevel sets them.

Every endpoint (three) is listed, with its doc page and permission, in references/ghl-endpoints.md. Nothing else is called.

The key: GHL_TOKEN (or GHL_API_KEY) and GHL_LOCATION_ID, from the environment or the .env file the Key Ring wrote in this
folder. The key is never a command-line argument, never printed, never written to a file and never sent on when an answer
redirects. GHL_API_BASE is for the tests' stand-in server only: it is read from the process environment (never .env) and
used only with STUDIO_TEST_FAKE_GHL=1 and a localhost address.

Output: lines, one NEXT line. Exit 0 done, 1 stopped or refused, 2 bad command.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
for _s in (sys.stdout, sys.stderr):  # a Windows pipe writes cp1252, which cannot print every character in a title
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
import http.client, json, os, re, time  # noqa: E402
import urllib.error  # noqa: E402
import urllib.parse  # noqa: E402
import urllib.request  # noqa: E402
from pathlib import Path  # noqa: E402

VERSION = "1.3"
PY = "py" if os.name == "nt" else "python3"
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import yt_check as yc  # noqa: E402
except ImportError:
    yc = None
if getattr(yc, "VERSION", None) != VERSION:
    print("yt_check.py is missing beside this script, or it is from another version of the YouTube Engine. Nothing was changed.")
    print("NEXT: Set up the YouTube Engine on this computer again (SKILL.md, Set up on this computer), then run this again.")
    sys.exit(2)

POST_ID = re.compile(r"[A-Za-z0-9_-]{8,64}")  # the id of a new post, as references/ghl-endpoints.md records it (results.post._id)
NOT_AN_ID = ("undefined", "null", "none", "nil", "nan", "false", "true")  # what a broken answer puts where an id belongs
# A create answered with one of these may still have been taken (a timeout, a conflict that says it already exists, "too
# early", "too many requests" after the request went in): the answer is unclear, never "nothing was made".
UNCLEAR_CODES = (408, 409, 425, 429)
API = "https://services.leadconnectorhq.com"
API_HOST = "services.leadconnectorhq.com"
# name: (method, path, the key permission it needs, the Version header its page documents). Every one is in
# references/ghl-endpoints.md (a test compares them). There is no schedule, publish, upload, edit or delete call here.
ENDPOINTS = {
    "accounts": ("GET", "/social-media-posting/{locationId}/accounts", "socialplanner/account.readonly", "v3"),
    "posts_list": ("POST", "/social-media-posting/{locationId}/posts/list", "socialplanner/post.readonly", "v3"),
    "post_create": ("POST", "/social-media-posting/{locationId}/posts", "socialplanner/post.write", "v3"),
}
# Each permission as the builder looks for it on GoHighLevel's Private Integrations screen (names follow the Key Ring's
# pattern and are not confirmed on a real account: references/ghl-setup.md says test first).
LABELS = {"socialplanner/account.readonly": "View Social Planner Accounts", "socialplanner/post.readonly": "View Social Planner Posts",
          "socialplanner/post.write": "Edit Social Planner Posts"}
WHAT = {"accounts": "the Social Planner accounts", "posts_list": "the Social Planner posts", "post_create": "a new draft"}
READS = {"accounts", "posts_list"}  # safe to ask again
STATUS = "draft"  # the only status this script ever sends
ROUTE_GONE = re.compile(r"\bcannot\s+(?:get|post|put|patch|delete)\b|\broute\b[^.]*\bnot\s+(?:found|exist)|\bno\s+route\b|"
                        r"\bendpoint\b[^.]*\b(?:not\s+found|removed|deprecated|no\s+longer)|\bmethod\s+not\s+allowed\b|\bgone\b", re.I)
SECRETS = []
IN_FLIGHT = []  # (list id, item number, the drafts command) from just before a create request until its result is recorded
KEY_NEXT = "Offer the Key Ring once: \"Add my GoHighLevel key\". Never ask the builder to paste a key into the chat."
AFTER = ("In YouTube Studio, the builder still sets the altered content answer, the audience setting and paid promotion with their own hands: "
         "it is not confirmed that GoHighLevel sets them.")


class Stop(Exception):
    """A plain stop: what happened, and the one next step."""
    def __init__(self, msg, nxt):
        super().__init__(msg)
        self.msg, self.nxt = msg, nxt


class Doubt(Stop):
    """A write GoHighLevel may or may not have made (an error on its side, or no answer)."""


class Refusal(Stop):
    """GoHighLevel answered clearly that it will not take this draft. Nothing was made."""


class Bad(Exception):
    """A bad command: exit 2."""


def hide(text):
    text = str(text)
    for k in SECRETS:
        text = re.sub(re.escape(k), "[key hidden]", text, flags=re.I)
    return text


def finish(lines, nxt, code=0):
    for x in lines:
        print(hide(x))
    print("NEXT: " + yc.tell(hide(nxt)))
    return code


def helper(name):
    """Another YouTube Engine script this one needs, imported; a plain stop when it is not saved beside this one."""
    try:
        return __import__(name)
    except ImportError:
        raise Stop("This needs {}.py saved beside ghl_youtube.py, and it is not there. Nothing was changed.".format(name),
                   "Set up the YouTube Engine on this computer again (it saves all five scripts), then run this again.")


def opt(args, name, default=None):
    if name in args:
        i = args.index(name)
        return args[i + 1] if i + 1 < len(args) and not args[i + 1].startswith("--") else ""
    return default


def many(args, name):
    """The values after --name, up to the next --flag."""
    if name not in args:
        return []
    out = []
    for a in args[args.index(name) + 1:]:
        if a.startswith("--"):
            break
        out.append(a)
    return out


def read_env(path):
    """KEY=value lines; quotes, export, spaces, CRLF, a byte order mark and a # comment after the value are all fine."""
    out = {}
    p = Path(path)
    if p.is_file():
        for line in p.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$", line)
            if not m or line.lstrip().startswith("#"):
                continue
            v = m.group(2)
            q = re.match(r"""(["'])(.*?)\1""", v)
            out[m.group(1)] = q.group(2) if q else re.split(r"\s#", v, 1)[0].strip().strip("'\"")
    return out


def clean(value, name):
    """The value with spaces taken off both ends; a value with one inside is refused (never shown)."""
    v = (value or "").strip()
    if v and re.search(r"[^\x21-\x7e]", v):
        raise Stop("{} has a space, a line break or another character a GoHighLevel key never has. Nothing was sent.".format(name),
                   "Save it again with the Key Ring: \"Change my GoHighLevel key\". Never paste a key into the chat.")
    return v


def lst(x):
    return x if isinstance(x, list) else []


def dct(x):
    return x if isinstance(x, dict) else {}


# --- talking to GoHighLevel ------------------------------------------------------------------------------------------

class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is never followed: the key would go with it to another address."""
    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


class GHL:
    def __init__(self, pause=1.0):
        env = read_env(".env")  # the file the Key Ring wrote, in this folder only
        get = lambda k: os.environ.get(k) or env.get(k)  # noqa: E731
        raw = get("GHL_TOKEN") or get("GHL_API_KEY")
        if raw:
            SECRETS.append(raw.strip() or raw)
        self.token = clean(raw, "GHL_TOKEN" if get("GHL_TOKEN") else "GHL_API_KEY")
        if self.token:
            SECRETS.append(self.token)
        self.loc = (get("GHL_LOCATION_ID") or "").strip()
        self.pause = pause
        self.ok = 0   # calls GoHighLevel answered: after one, a "not found" route means its API changed, not the key
        if not self.token or not self.loc:
            raise Stop("No GoHighLevel key found. This needs GHL_TOKEN and GHL_LOCATION_ID, in the environment or in the .env file in this folder. "
                       "Nothing was sent.", KEY_NEXT)
        if not re.fullmatch(r"[A-Za-z0-9]{10,40}", self.loc):
            raise Stop("GHL_LOCATION_ID does not look like a sub-account id. Nothing was sent.",
                       "Copy the id from the sub-account's web address (the part after /location/) and save it again with the Key Ring.")
        # The tests' stand-in server only: from the process environment (never .env), and only with STUDIO_TEST_FAKE_GHL=1.
        base = (os.environ.get("GHL_API_BASE") or API).strip().rstrip("/")
        u = urllib.parse.urlparse(base)
        local = (os.environ.get("STUDIO_TEST_FAKE_GHL") == "1" and u.hostname in ("127.0.0.1", "localhost")
                 and u.scheme in ("http", "https"))
        if not (local or (u.scheme == "https" and u.hostname == API_HOST)) or "\\" in base or "@" in base:
            raise Stop("GHL_API_BASE points at {}, not GoHighLevel. This script talks only to {}. Nothing was sent.".format(
                u.hostname or "another address", API_HOST), "Remove GHL_API_BASE from the environment, then run again.")
        self.base = base

    def call(self, name, body=None):
        """One call. Reads are asked again after an error on GoHighLevel's side or a "too many requests"; a write is sent
        once and never again, whatever the answer."""
        method, path, scope, version = ENDPOINTS[name]
        url = self.base + path.replace("{locationId}", urllib.parse.quote(self.loc, safe=""))
        headers = {"Authorization": "Bearer " + self.token, "Version": version, "Accept": "application/json",
                   "User-Agent": "AIMomentumStudio-youtube/1"}
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        read = name in READS
        for attempt in range(3):
            last = attempt == 2
            try:
                req = urllib.request.Request(url, data=data, method=method, headers=headers)
                with OPENER.open(req, timeout=40) as r:
                    text = r.read().decode("utf-8", errors="replace")
                try:
                    got = json.loads(text) if text.strip() else {}
                except ValueError:
                    if read:
                        raise Stop("GoHighLevel answered, but not in the form expected (for {}). Nothing was changed.".format(WHAT[name]),
                                   "Run the same command again in a few minutes.")
                    raise Doubt("GoHighLevel answered {} in a form this script does not know, so it may or may not have been "
                                "made. Nothing more was sent.".format(WHAT[name]), "")
                self.ok += 1
                return got if isinstance(got, dict) else {"data": got}
            except urllib.error.HTTPError as e:
                try:
                    text = e.read().decode("utf-8", errors="replace")[:400]
                except Exception:  # noqa: BLE001  (an unreadable error body is reported without it)
                    text = ""
                wait = e.headers.get("X-RateLimit-Interval-Milliseconds") if e.headers else None
                try:
                    wait = min(float(wait) / 1000.0, 10.0)
                except (TypeError, ValueError):
                    wait = 2.0 * (attempt + 1)
                if e.code == 429 and read and not last:   # a create is never sent a second time, whatever the answer
                    time.sleep(wait * self.pause)
                    continue
                if e.code >= 500 and read and not last:
                    time.sleep(wait * self.pause)
                    continue
                try:
                    j = json.loads(text)
                    msg = j.get("message", text) if isinstance(j, dict) else text
                except ValueError:
                    msg = text
                raise self.plain(e.code, " ".join(str(x) for x in msg) if isinstance(msg, list) else str(msg), name, scope)
            except Stop:
                raise
            except (urllib.error.URLError, OSError, http.client.HTTPException) as e:
                if read and not last:
                    time.sleep(1.0 * self.pause)
                    continue
                reason = getattr(e, "reason", None)
                why = hide(reason) if isinstance(reason, (str, OSError)) else type(e).__name__
                if read:
                    raise Stop("Could not reach GoHighLevel ({}). Nothing was changed.".format(why),
                               "Check the internet connection, then run the same command again.")
                raise Doubt("No clear answer from GoHighLevel for {} ({}), so it may or may not have been made. Nothing more "
                            "was sent.".format(WHAT[name], why), "")
            except (ValueError, TypeError) as e:  # a value http.client refuses (never shown: it could hold the key)
                raise Stop("The request to GoHighLevel could not be sent ({}). Nothing was sent.".format(type(e).__name__),
                           "Save the key again with the Key Ring: \"Change my GoHighLevel key\". Never paste a key into the chat.")
        raise Stop("GoHighLevel answered \"too many requests\" three times in a row. Nothing was changed.",
                   "Wait a minute, then run the same command again.")

    def plain(self, code, msg, name, scope):
        msg = hide(re.sub(r"\s+", " ", msg).strip())[:200]
        label = LABELS.get(scope, scope)
        perm = ("In GoHighLevel, open Settings, then Private Integrations, and edit the AI Momentum Studio integration (the one the Key Ring "
                "saved). Turn on {} ({}), then save. The key stays the same. Then run this again.".format(label, scope))
        nothing = "Nothing was changed." if name in READS else "Nothing was made in Social Planner (the log keeps a note of the try)."
        if name not in READS and (code in UNCLEAR_CODES or code >= 500):
            return Doubt("GoHighLevel answered {} for {}{}. That does not say whether the draft was made, so it may or may not have been made. "
                         "Nothing more was sent.".format(code, WHAT[name], ": " + msg if msg else ""), "")
        if 300 <= code < 400:
            return Stop("GoHighLevel answered with a redirect ({}) to another address. The key is never sent on to another address, "
                        "so nothing more was sent.".format(code), "Make sure GHL_API_BASE is not set, then run the same command again.")
        if code in (401, 403) and "scope" in msg.lower():
            return Stop("GoHighLevel accepted the key, but the integration is missing the permission {} ({}), needed for {}. {}".format(
                label, scope, WHAT[name], nothing), perm)
        if code == 401:
            return Stop("GoHighLevel did not accept the key (401). It may have been changed or deleted. " + nothing,
                        "Make a new key in GoHighLevel and save it with the Key Ring: \"Change my GoHighLevel key\". Never paste a key into the chat.")
        if code == 403:
            return Stop("The key is not allowed to do this (403). It needs the permission {} ({}) for {}. {}".format(
                label, scope, WHAT[name], nothing), perm)
        if code in (404, 405, 410) and (ROUTE_GONE.search(msg) or (self.ok and code != 404)):
            return Stop("GoHighLevel has changed this part of its API: it answered {} for {}, which this script asks for the way "
                        "GoHighLevel's documentation says. {}".format(code, WHAT[name], nothing),
                        "Publish by hand from the publish page for now, and tell AI Momentum Studio support (show them this message). Saving the key again will not help.")
        if code == 404:
            return Stop("GoHighLevel answered \"not found\" (404) for {}: GHL_LOCATION_ID may name another sub-account. {}".format(WHAT[name], nothing),
                        "Check that GHL_LOCATION_ID and the key come from the same sub-account.")
        if code == 429:
            return Stop("GoHighLevel answered \"too many requests\" (429). " + nothing, "Wait a minute, then run the same command again.")
        if code >= 500:
            if name in READS:
                return Stop("GoHighLevel had a problem on its side ({}) with {}. {}".format(code, WHAT[name], nothing),
                            "Wait a few minutes, then run the same command again.")
            return Doubt("GoHighLevel had a problem on its side ({}) with {}. It may or may not have been made. Nothing more "
                         "was sent.".format(code, WHAT[name]), "")
        if name in READS:
            return Stop("GoHighLevel refused {} ({}): {}. {}".format(WHAT[name], code, msg or "no reason given", nothing),
                        "Fix what GoHighLevel names, or show this message to AI Momentum Studio support.")
        return Refusal("GoHighLevel did not take the draft ({}): {}.".format(code, msg or "no reason given"), "")


# --- reading -------------------------------------------------------------------------------------------------------

def youtube_accounts(g, wanted=None):
    """The connected, working YouTube accounts in Social Planner; with a name or id, only that one."""
    got = lst(dct(g.call("accounts").get("results")).get("accounts"))
    ok = [x for x in got if isinstance(x, dict) and str(x.get("platform") or "").lower() == "youtube" and x.get("id")
          and not x.get("isExpired") and x.get("active", True)]
    named = [x for x in ok if wanted and wanted in (x.get("id"), x.get("name"))]
    return named if wanted else ok


def names_of(accounts):
    """Each account by name; with its id beside it when two carry the same name, so the builder can tell them apart."""
    names = [str(x.get("name") or "(no name)") for x in accounts]
    return ["{} (id {})".format(n, x.get("id")) if names.count(n) > 1 else n for n, x in zip(names, accounts)]


def one_account(g, wanted):
    ok = youtube_accounts(g, wanted)
    if not ok:
        raise Stop("No {}YouTube account is connected and working in Social Planner. Nothing was changed.".format("such " if wanted else ""),
                   "The builder connects their channel in GoHighLevel (references/ghl-setup.md), or publishes by hand from the publish page.")
    if len(ok) > 1:
        raise Stop("More than one YouTube account is connected in Social Planner: {}. Nothing was changed.".format(", ".join(names_of(ok))),
                   "Ask the builder which channel, then make the list again so their yes names it: {} drafts --items <id> --account \"<its name, or its id when two share a name>\".".format(
                       yc.script("yt_log.py")))
    return ok[0]


def cmd_accounts(args):
    if args:
        raise Bad("accounts takes no options.")
    g = GHL()
    ok = youtube_accounts(g)
    if not ok:
        return finish(["No YouTube account is connected and working in Social Planner. Nothing was changed."],
                      "The builder connects their channel in GoHighLevel (references/ghl-setup.md), or publishes by hand from the publish page.", 1)
    return finish(["YouTube accounts in Social Planner (read only; nothing was changed):"] + ["  " + n for n in names_of(ok)],
                  "Make the numbered list: {} drafts --items <id>{}".format(
                      yc.script("yt_log.py"), " --account \"<the channel the builder names>\"" if len(ok) > 1 else ""))


def already_there(g, account, item):
    """The id of a draft or post already in Social Planner for this account with this title and description, or None."""
    skip = 0
    for _ in range(20):
        got = lst(dct(g.call("posts_list", {"type": "all", "accounts": account["id"], "skip": str(skip), "limit": "100"}).get("results")).get("posts"))
        for x in got:
            det = dct(x.get("youtubePostDetails")) if isinstance(x, dict) else {}
            if isinstance(x, dict) and (x.get("accountId") == account["id"] or account["id"] in lst(x.get("accountIds"))) \
                    and str(det.get("title") or "").strip() == item["title"] and str(x.get("summary") or "").strip() == item["summary"]:
                return clear_id(x.get("_id"), g.token) or clear_id(x.get("id"), g.token) or "there"
        if len(got) < 100:
            return None
        skip += 100
    return None


def body_for(item, account):
    """Exactly what is sent for one draft. The status is always a draft; there is no schedule date and no user id."""
    body = {"type": "post", "accountIds": [account["id"]], "summary": item["summary"], "status": STATUS,
            "youtubePostDetails": {"type": item["kind"], "title": item["title"], "privacyLevel": item["privacy"]}}
    if item["media"]:
        body["media"] = [{"url": item["media"], "type": item["media_type"]}]
    return body


def said_plain(n, item):
    return "{}. A draft for the {} \"{}\": privacy {}, {}.".format(
        n, "Short" if item["kind"] == "short" else "long video", item["title"][:80], item["privacy"],
        "with the video file at {}".format(item["media"]) if item["media"] else "no video file attached")


# --- the draft -------------------------------------------------------------------------------------------------------

def cmd_draft(args):
    known = ("--list", "--items", "--account", "--yes")
    if any(a.startswith("--") and a not in known for a in args):
        raise Bad("draft takes --list, --items, --account and --yes, and nothing else.")
    if "--yes" not in args:
        return draft_once(args)
    if not (Path.cwd() / "youtube").is_dir():
        raise Stop("There is no YouTube Engine log here, so there is no recorded yes. Nothing was changed.", "Run: {} init".format(yc.script("yt_log.py")))
    got, st = yc.take_lock("send", wait=5.0)   # a short log command is waited for; another send is not
    if not got:
        if st.get("alive") is True and st.get("kind") == "send":
            raise Stop("Another run is sending to GoHighLevel right now. Nothing was sent, so nothing is sent twice.",
                       "A send is running; wait for it to finish, then run the same command again. It will say what is already done.")
        msg, nxt = yc.lock_text(st, "Nothing was sent.")
        raise Stop(msg, nxt)
    try:
        return draft_once(args)
    finally:
        yc.drop_lock()


def fresh_list(yl, lid):
    """(log, list) read from disk now. A log that is there and does not load raises yc.Damaged: the run stops."""
    log = yl.load_log()
    if log is None:
        raise Stop("There is no YouTube Engine log here (youtube/log.json). Nothing was changed.", "Run: {} init".format(yc.script("yt_log.py")))
    shown = log["drafts"].get(lid)
    if not isinstance(shown, dict) or not isinstance(shown.get("items"), dict):
        raise Stop("There is no draft list {} in the log. Nothing was changed.".format(lid), "Make the list first: {} drafts --items <id>".format(yc.script("yt_log.py")))
    shown.setdefault("writes", [])
    return log, shown


def check_item(yl, log, shown, lid, n, yes, again, nothing="Nothing was changed."):
    """One item of a list as the files stand now: ("done", line) when its draft is already recorded, else ("todo", item,
    entry). With yes, everything a send needs is checked, and anything missing raises Stop. Called once when the run
    starts and again, on a log read from disk that moment, immediately before the item's create request."""
    entry = shown["items"].get(str(n))
    if not isinstance(entry, dict):
        raise Stop("{} is not on list {}. {}".format(n, lid, nothing), "Check the number against the list.")
    item, why = yc.draft_item(entry.get("video"))
    if item and entry.get("account"):
        item["account"] = entry["account"]  # the list named the YouTube account, so the yes is for that account
    if why or yc.item_hash(item) != entry.get("hash"):
        raise Stop("Item {} has changed since the builder saw it. {}".format(n, nothing), "Show a new list and ask for a new yes: " + again)
    rec = yl.draft_record(item["video"])   # a record that is there and does not load raises yc.Damaged
    if rec or yl.made(shown, n):
        return ("done", "Already done: item {} is a draft in Social Planner (ref {}). Nothing was sent twice.".format(
            n, (rec or {}).get("ref") or yl.last_writes(shown).get(n, {}).get("ref") or "made"), None)
    if yes:
        hit = yl.unclear_for(log, item["video"])
        if hit:
            raise Stop("The last try to make a draft for {} had no clear answer, so it may already be in Social Planner. Nothing was sent.".format(item["video"]),
                       doubt_next(hit[0], hit[1], again))
        if entry.get("replaced_by") or yl.newer_list(log, shown, item["video"]):
            raise Stop("A newer list was shown for item {} ({}), so this list no longer stands for it. Nothing was sent.".format(n, item["video"]),
                       "Ask for the builder's yes to the newest list, or show a new one: " + again)
        if n in yc.lst(shown.get("withdrawn")) and not yc.approved(log, lid, n, item):
            raise Stop("The builder's yes for item {} on list {} was withdrawn. Nothing was sent for it.".format(n, lid),
                       "To draft it after all, show a new list and ask for a new yes: " + again)
        if not yc.approved(log, lid, n, item):
            raise Stop("There is no recorded yes for item {} on list {} as it stands now. {}".format(n, lid, nothing),
                       "Show the builder the list, ask for their yes, record it with {} approve --list {} --words-file youtube/inbox/yes.txt --items {}, "
                       "then run this again.".format(yc.script("yt_log.py"), lid, n))
        if yl.last_writes(shown).get(n, {}).get("status") in yl.OPEN_TRY + ("not-added",):
            raise Stop("The last try for item {} had no clear answer, or was recorded as not there. Nothing was sent.".format(n), doubt_next(lid, n, again))
        # A yes covers the item as it stood: the checker runs again now, and a FIX stops the send.
        kind = "short" if item["kind"] == "short" else "pack"
        if yl.fix_lines(item["video"], "short" if item["kind"] == "short" else "long"):
            raise Stop("Item {} ({}) has something to fix now, so no draft was sent for it. {}".format(n, item["video"], nothing),
                       "Check it and fix each FIX line: {} {} {}. Then run this again; if the title, the description, the privacy level or the video link "
                       "changed, show a new list and ask for a new yes.".format(yc.script("yt_check.py"), kind, item["file"]))
    return ("todo", item, entry)


def clear_id(ref, key=""):
    """ref when it reads as the id of a post, else None: a text of 8 to 64 letters, digits, "_" or "-", with no white space,
    that is not a word a broken answer puts there ("undefined", "null") and does not hold the key. An id that holds the
    key is never printed and never stored."""
    if not isinstance(ref, str) or not POST_ID.fullmatch(ref) or ref.lower() in NOT_AN_ID:
        return None
    if any(k and k.lower() in ref.lower() for k in [key] + SECRETS):
        return None
    return ref


def said_no(got):
    """True when the body of a 2xx answer itself says the call did not work: "success" that is false, "false", 0 or "0"
    (anything but a plain true), or a statusCode or status of 400 or more."""
    if "success" in got and not (got["success"] is True or str(got["success"]).strip().lower() in ("true", "1", "yes", "ok")):
        return True
    for k in ("statusCode", "status", "status_code", "code"):
        v = got.get(k)
        if isinstance(v, bool):
            continue
        if isinstance(v, (int, float)) and v >= 400:
            return True
        if isinstance(v, str) and re.fullmatch(r"\s*[4-9]\d\d\s*", v):
            return True
    return "error" in got and bool(got["error"]) and got.get("success") is not True


def new_post_id(got, key=""):
    """The id of the draft a create answer carries, or None. Only an answer that clearly carries the new post counts as
    made: a 2xx whose body has results.post._id (references/ghl-endpoints.md) in the form of an id (clear_id) and does
    not itself say the call went wrong (said_no)."""
    if not isinstance(got, dict) or said_no(got):
        return None
    post = dct(dct(got.get("results")).get("post"))
    return clear_id(post.get("_id"), key)


def draft_once(args):
    yl = helper("yt_log")
    lid = opt(args, "--list") or ""
    if not yc.LIST_ID.match(lid):
        raise Bad("Give --list with the list id yt_log.py drafts printed, such as L-2027-01-04-1.")
    raw = many(args, "--items")
    if "--items" in args and (not raw or not all(re.fullmatch(r"\d{1,2}", x) for x in raw) or len(set(raw)) != len(raw)):
        raise Bad("Give --items with the numbers on the list, each once, such as --items 1 2.")
    yes = "--yes" in args
    log, shown = fresh_list(yl, lid)
    again = "{} drafts --items {}".format(yc.script("yt_log.py"), " ".join(str(e.get("video")) for e in shown["items"].values()))
    numbers = [int(x) for x in raw] if raw else sorted(int(k) for k in shown["items"])
    if yes and not raw:  # with no numbers given, only the ones the builder said yes to
        numbers = [n for n in numbers if any(isinstance(a, dict) and a.get("n") == n for a in lst(log["approvals"].get(lid)))]
        if not numbers:
            raise Stop("There is no recorded yes for any item on list {}. Nothing was changed.".format(lid),
                       "Show the builder the list, ask for their yes in a turn of its own, and record it: {} approve --list {} --words-file youtube/inbox/yes.txt".format(
                           yc.script("yt_log.py"), lid))
    todo, done = [], []
    # An item this run was not asked to send (its yes was withdrawn, or it was left out) whose create request went out
    # before with no recorded result is never skipped without a word: a draft for it may already be in Social Planner.
    alone = []
    for k in sorted(int(x) for x in shown["items"] if str(x).isdigit()) if yes else []:
        if k in numbers and not raw and yl.last_writes(shown).get(k, {}).get("status") == "not-added":
            # settled by the builder (wrote --not-added): it is not in doubt and it does not hold up the rest of the list
            numbers = [x for x in numbers if x != k]
            alone.append((None, "Not sent: item {} was recorded as not in Social Planner. To try it again, show a new list and ask for a new yes: {}".format(k, again)))
            continue
        st = yl.open_try(log, shown, k) if k not in numbers else None
        if st:
            alone.append((k, "Left alone: " + yl.may_exist(lid, k, dct(shown["items"].get(str(k))).get("video"), st) + " Nothing was sent for it now. To settle it: " +
                          yl.look_and_record(lid, k)))
    try:
        for n in numbers:
            what, a, b = check_item(yl, log, shown, lid, n, yes, again)
            if what == "done":
                done.append(a)
            else:
                todo.append((n, a, b))
    except Stop as e:
        for _, x in alone:
            print(hide(x))
        if yes and len(numbers) > 1 and "no clear answer" in e.msg:
            e.nxt += " This run stopped at that item, so the items after it were not sent: once it is settled with wrote, run the same command again and it sends the rest."
        raise
    nothing_made = not done   # no item of this run is a draft already
    done = [x for _, x in alone] + done
    if not todo:
        if any(k is not None for k, _ in alone):
            return finish(done, "Nothing was sent. Do not tell the builder that nothing is in Social Planner: " + " ".join(
                "For item {}: {}".format(k, yl.look_and_record(lid, k)) for k, _ in alone if k is not None), 1 if nothing_made else 0)
        if alone and nothing_made:
            return finish(done + ["Nothing was sent."], "To draft it after all, show a new list and ask for a new yes: " + again, 1)
        return finish(done or ["Nothing to do."], "Nothing to send. The builder finishes each draft in Social Planner with their own hands.")
    g = GHL()
    listed = sorted({str(e.get("account")) for _, _, e in todo if e.get("account")})
    asked = opt(args, "--account")
    if len(listed) > 1 or (asked and listed and asked != listed[0]):
        raise Stop("This list names the YouTube account \"{}\", and the builder's yes is for that account. Nothing was changed.".format(listed[0]),
                   "Leave --account out, or make a new list for the other account and ask for a new yes: " + again + " --account \"<name>\"")
    if yes and not listed and len(youtube_accounts(g)) > 1:
        one_account(g, None)  # stops: with more than one account, the list itself must name it, so the yes covers which channel
    account = one_account(g, listed[0] if listed else asked)
    if not yes:
        lines = ["The plan for GoHighLevel Social Planner (beta), on the YouTube account \"{}\":".format(account.get("name") or account["id"])]
        lines += [said_plain(n, item) for n, item, _ in todo] + done
        lines += ["Each would be a draft only: nothing is scheduled, published or uploaded.", "Nothing was changed."]
        return finish(lines, "Show the builder the numbered list, ask for their yes in a turn of its own, record it with {} approve --list {} --words-file "
                             "youtube/inbox/yes.txt, then run this again with --yes.".format(yc.script("yt_log.py"), lid))
    lines = list(done)

    def stop_here(e, nxt=None):
        """Says what was done so far, then stops at this item."""
        for x in lines:
            print(hide(x))
        raise type(e)(e.msg, e.nxt if nxt is None else nxt)

    for n, item, entry in todo:
        try:
            found = already_there(g, account, item)
            # Immediately before the create: this run must still hold the lock, and the log and the draft record are read
            # again from disk. What another command changed in the meantime (a withdrawal, a newer list, a draft made, an
            # open try) decides, not the copy this run started with. Nothing read before this point is written back.
            if not yc.own_lock():
                raise Stop("The lock this run held (youtube/.sending.lock) was removed or replaced while it was running, so it stops here. "
                           "Nothing was sent for item {} or any item after it.".format(n),
                           "Make sure no other YouTube Engine command is running, then run the same command again. It will say what is already done.")
            log, shown = fresh_list(yl, lid)
            what, a, b = check_item(yl, log, shown, lid, n, True, again, "Nothing was sent for it.")
            if what == "done":
                lines.append(a)
                continue
            item, entry = a, b
            if found:
                yl.record_draft(log, lid, n, entry, found, "found in Social Planner")
                lines.append("Already in Social Planner: item {} (\"{}\", ref {}). Nothing was sent twice.".format(n, item["title"][:80], found))
                continue
            # The "about to send" mark is on file before the request goes out. If it cannot be written, nothing is sent.
            yl.mark_try(log, lid, n, entry, "sending")
        except Stop as e:
            stop_here(e)
        except (yc.Damaged, yc.Unwritten):   # a file that does not load, or a mark that cannot be written: nothing goes out for this item
            for x in lines:
                print(hide(x))
            raise
        IN_FLIGHT[:] = [(lid, n, again, item["video"])]
        ref, err = None, None
        try:
            got = g.call("post_create", body_for(item, account))
            ref = new_post_id(got, g.token)
            if ref is None:   # a 2xx that does not clearly carry the new draft is not a draft made
                raise Doubt("GoHighLevel answered, but the answer does not clearly carry the new draft (no id in the form of one where its documentation puts it, "
                            "or the answer itself says the call did not work), so it may or may not have been made. Nothing more was sent.", "")
        except Stop as e:
            err = e
        # The result goes onto the log as it is on disk now, never onto an older copy. When the log (or the list in it) is
        # gone or does not load at this moment, the run never says "nothing was changed": the request went out.
        try:
            log, shown = fresh_list(yl, lid)
        except Stop as lost:
            return lost_log(lines, lid, n, item, again, ref, err, lost.msg.split(" Nothing was changed.")[0])
        if isinstance(err, Doubt):
            yl.mark_try(log, lid, n, entry, "unclear")
            IN_FLIGHT[:] = []
            stop_here(Doubt(err.msg, doubt_next(lid, n, again)))
        if isinstance(err, Refusal):
            yl.mark_try(log, lid, n, entry, "refused")  # a clear no: nothing was made, so nothing is in doubt
            IN_FLIGHT[:] = []
            stop_here(Stop("{} Nothing was made for item {}. This part is beta: it is not confirmed that Social Planner takes a YouTube "
                           "draft{}.".format(err.msg, n, " with no video file" if not item["media"] else " in this form"),
                           "Publish this one by hand: {} build {}, then the builder follows the page in YouTube Studio.{}".format(
                               yc.script("yt_page.py"), item["file"],
                               "" if item["media"] else " Or save a hosted https link to the video file in youtube/inbox/media-{}.txt, show a new list and "
                                                       "ask for a new yes.".format(item["video"]))))
        if err is not None:  # a clear answer that is not a draft (the key, a permission): nothing was made
            yl.mark_try(log, lid, n, entry, "refused")
            IN_FLIGHT[:] = []
            stop_here(Stop(err.msg, err.nxt if "same command again" not in err.nxt else (
                "GoHighLevel took nothing, so nothing was made and the builder's yes still stands. Wait a few minutes, "
                "then send it: {} draft --list {} --items {} --yes".format(yc.script("ghl_youtube.py"), lid, n))))
        yl.record_draft(log, lid, n, entry, ref, "created")
        IN_FLIGHT[:] = []
        lines.append("Draft made in Social Planner: item {} (\"{}\", ref {}), on \"{}\".".format(n, item["title"][:80], ref, account.get("name") or account["id"]))
    lines.append("Each is a draft: nothing is scheduled, published or uploaded. In Social Planner the builder {}sets the time and publishes with their own hands.".format(
        "" if all(i["media"] for _, i, _ in todo) else "attaches the video file, "))
    lines.append(AFTER)
    return finish(lines, "Tell the builder each draft is in Social Planner and what is left for them to do there and in YouTube Studio. "
                         "After it is public: {} published --id <id>".format(yc.script("yt_log.py")))


def lost_log(lines, lid, n, item, again, ref, err, why):
    """The create request for an item went out, and the log could not be read afterwards (it is gone, or it no longer holds
    the list). Says what is known and never "nothing was changed". The "about to send" mark is still in
    youtube/ghl/<id>.json, so the video is not listed or sent again until yt_log.py wrote records what the builder saw;
    wrote works from that record when the list is no longer in the log."""
    vid = item["video"]
    why = ("youtube/log.json is gone" if "no YouTube Engine log" in why else "youtube/log.json no longer holds list {}".format(lid) if "no draft list" in why
           else why.rstrip("."))
    IN_FLIGHT[:] = []
    for x in lines:
        print(hide(x))
    log_tool = yc.script("yt_log.py")
    back = "If the log is gone, make it again first ({} init). Then ".format(log_tool)
    if ref is not None:
        return finish(["STOPPED: a draft was made in Social Planner for item {} ({}, ref {}), but the log could not be read afterwards ({}), so it is not written "
                       "down there. Nothing more was sent.".format(n, vid, ref, why)],
                      back + "record it: {} wrote --list {} --item {} --ref {}".format(log_tool, lid, n, ref), 1)
    if isinstance(err, Doubt) or err is None:
        return finish(["STOPPED: a create request went out for item {} ({}), and the log could not be read afterwards ({}). A draft may or may not be in Social "
                       "Planner. Nothing more was sent.".format(n, vid, why)],
                      back + doubt_next(lid, n, again)[0].lower() + doubt_next(lid, n, again)[1:], 1)
    return finish(["STOPPED: {} Nothing was made for item {} ({}). The log could not be read afterwards ({}), so the \"about to send\" mark for it is still on file "
                   "in youtube/ghl/{}.json.".format(err.msg, n, vid, why, vid)],
                  back + "clear the mark: {} wrote --list {} --item {} --not-added".format(log_tool, lid, n), 1)


def doubt_next(lid, n, again):
    return ("Ask the builder to look in Social Planner. If the draft is there, record it: {log} wrote --list {l} --item {n} --ref <its id>. If it is not: "
            "{log} wrote --list {l} --item {n} --not-added, then show a new list ({again}) and ask for a new yes. Never send it twice.".format(
                log=yc.script("yt_log.py"), l=lid, n=n, again=again))


def main(argv):
    w = yc.wrong_folder()
    if w:
        return finish(["STOPPED: " + w], yc.WRONG_FOLDER_NEXT, 2)
    cmds = {"accounts": cmd_accounts, "draft": cmd_draft}
    if not argv or argv[0] not in cmds:
        return finish(["Say what to do: " + ", ".join(cmds) + "."], "Run: {} accounts".format(yc.script("ghl_youtube.py")), 2)
    try:
        return cmds[argv[0]](argv[1:])
    except Bad as e:
        return finish([str(e)], "Run: {} {} with the right options (see the top of ghl_youtube.py).".format(yc.script("ghl_youtube.py"), argv[0]), 2)
    except Stop as e:
        if IN_FLIGHT:   # a stop between a create request and its recorded result is never "nothing was changed"
            return in_doubt("the run stopped before its result was written down: " + e.msg.split(" Nothing was")[0])
        return finish(["STOPPED: " + e.msg], e.nxt, 1)
    except yc.Damaged as e:
        if IN_FLIGHT:
            return in_doubt("a file could not be read")
        return finish(["STOPPED: " + yc.damaged_text(e).replace("Nothing was changed, and it", "Nothing more was sent, and that file")], yc.damaged_next(e), 1)
    except yc.Unwritten as e:
        if IN_FLIGHT:
            return in_doubt("its result could not be written down")
        return finish(["STOPPED: " + yc.unwritten_text(e) + " No create request had gone out for this item, so nothing was sent for it."],
                      "Check the youtube/ folder can be written to, then run the same command again.", 1)
    except KeyboardInterrupt:
        if IN_FLIGHT:
            return in_doubt("it was stopped by hand")
        return finish(["STOPPED: stopped by hand. No create request had gone out, so nothing was sent."], "Run the same command again when ready.", 1)
    except Exception as e:  # noqa: BLE001  (a plain stop, never a traceback: a traceback could show the key)
        if IN_FLIGHT:
            return in_doubt("something unexpected went wrong, {}".format(type(e).__name__))
        return finish(["STOPPED: something unexpected went wrong ({}). No create request had gone out, so nothing was sent.".format(type(e).__name__)],
                      "Check the youtube/ folder can be written to, then run the same command again. If it happens again, show this message to AI Momentum Studio support.", 1)


def in_doubt(why):
    """A stop after a create request went out and before its result was recorded: the draft may or may not exist."""
    lid, n, again, vid = IN_FLIGHT[0]
    return finish(["STOPPED: the run ended while a draft was being made for item {} ({}; {}), so it may or may not be in Social Planner. Nothing more was sent.".format(n, vid, why)],
                  doubt_next(lid, n, again), 1)


if __name__ == "__main__":
    yc.finish(main)
