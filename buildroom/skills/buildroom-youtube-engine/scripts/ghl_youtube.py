#!/usr/bin/env python3
"""YouTube Engine and GoHighLevel (beta): a Social Planner draft for one long video or one Short. Test with one video first.

Commands (run from the folder that holds the Business File):
  python3 ghl_youtube.py accounts
        the YouTube accounts connected in Social Planner, by name (read only)
  python3 ghl_youtube.py draft --list L-2027-01-04-1 [--items 1 2] [--account "Name"] [--yes]
        makes a draft in Social Planner for each item of a list that yt_log.py drafts printed. One item is one draft for
        one YouTube account, one request.

Without --yes it reads and prints the plan, and says "Nothing was changed". --yes is for a live session with the member,
never a scheduled run: it also needs the member's yes recorded with yt_log.py approve for exactly those item numbers on
that list, for each video as it stands now (a changed title, description, privacy level or video link needs a new list and
a new yes). A draft is never sent twice: the record in youtube/ghl/, a lock file (youtube/.sending.lock) and a look at the
posts already in Social Planner each stop it. After an unclear answer it stops and never tries the write again; the member
looks in Social Planner and says what is there (yt_log.py wrote).

It only ever creates a draft. It never schedules, never publishes and never uploads a video: the member attaches the video
file and sets the time in Social Planner, or a hosted https link the member saved (youtube/inbox/media-<id>.txt) goes in
the draft. It is not confirmed that Social Planner takes a YouTube draft with no video; when GoHighLevel refuses one, this
script says so and points at the by-hand page. After a draft, the member still sets the altered content answer, the
audience setting and paid promotion in YouTube Studio: it is not confirmed that GoHighLevel sets them.

Every endpoint (three) is listed, with its doc page and permission, in references/ghl-endpoints.md. Nothing else is called.

The key: GHL_TOKEN (or GHL_API_KEY) and GHL_LOCATION_ID, from the environment or the .env file the Key Ring wrote in this
folder. The key is never a command-line argument, never printed, never written to a file and never sent on when an answer
redirects. GHL_API_BASE is for the tests' stand-in server only: it is read from the process environment (never .env) and
used only with BUILDROOM_TEST_FAKE_GHL=1 and a localhost address.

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

VERSION = "1.0"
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

LOCK = "youtube/.sending.lock"
STALE = 600  # seconds after which a lock left by a stopped run is cleared
API = "https://services.leadconnectorhq.com"
API_HOST = "services.leadconnectorhq.com"
# name: (method, path, the key permission it needs, the Version header its page documents). Every one is in
# references/ghl-endpoints.md (a test compares them). There is no schedule, publish, upload, edit or delete call here.
ENDPOINTS = {
    "accounts": ("GET", "/social-media-posting/{locationId}/accounts", "socialplanner/account.readonly", "v3"),
    "posts_list": ("POST", "/social-media-posting/{locationId}/posts/list", "socialplanner/post.readonly", "v3"),
    "post_create": ("POST", "/social-media-posting/{locationId}/posts", "socialplanner/post.write", "v3"),
}
# Each permission as the member looks for it on GoHighLevel's Private Integrations screen (names follow the Key Ring's
# pattern and are not confirmed on a real account: references/ghl-setup.md says test first).
LABELS = {"socialplanner/account.readonly": "View Social Planner Accounts", "socialplanner/post.readonly": "View Social Planner Posts",
          "socialplanner/post.write": "Edit Social Planner Posts"}
WHAT = {"accounts": "the Social Planner accounts", "posts_list": "the Social Planner posts", "post_create": "a new draft"}
READS = {"accounts", "posts_list"}  # safe to ask again
STATUS = "draft"  # the only status this script ever sends
ROUTE_GONE = re.compile(r"\bcannot\s+(?:get|post|put|patch|delete)\b|\broute\b[^.]*\bnot\s+(?:found|exist)|\bno\s+route\b|"
                        r"\bendpoint\b[^.]*\b(?:not\s+found|removed|deprecated|no\s+longer)|\bmethod\s+not\s+allowed\b|\bgone\b", re.I)
SECRETS = []
KEY_NEXT = "Offer the Key Ring once: \"Add my GoHighLevel key\". Never ask the member to paste a key into the chat."
AFTER = ("In YouTube Studio, the member still sets the altered content answer, the audience setting and paid promotion with their own hands: "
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
        # The tests' stand-in server only: from the process environment (never .env), and only with BUILDROOM_TEST_FAKE_GHL=1.
        base = (os.environ.get("GHL_API_BASE") or API).strip().rstrip("/")
        u = urllib.parse.urlparse(base)
        local = (os.environ.get("BUILDROOM_TEST_FAKE_GHL") == "1" and u.hostname in ("127.0.0.1", "localhost")
                 and u.scheme in ("http", "https"))
        if not (local or (u.scheme == "https" and u.hostname == API_HOST)) or "\\" in base or "@" in base:
            raise Stop("GHL_API_BASE points at {}, not GoHighLevel. This script talks only to {}. Nothing was sent.".format(
                u.hostname or "another address", API_HOST), "Remove GHL_API_BASE from the environment, then run again.")
        self.base = base

    def call(self, name, body=None):
        """One call. Reads are asked again after an error on GoHighLevel's side; a write is never sent twice (only a 429,
        which GoHighLevel answers before doing anything, is waited out)."""
        method, path, scope, version = ENDPOINTS[name]
        url = self.base + path.replace("{locationId}", urllib.parse.quote(self.loc, safe=""))
        headers = {"Authorization": "Bearer " + self.token, "Version": version, "Accept": "application/json",
                   "User-Agent": "BuildRoomOS-youtube/1"}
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
                if e.code == 429 and not last:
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
        perm = ("In GoHighLevel, open Settings, then Private Integrations, and edit the Build Room integration (the one the Key Ring "
                "saved). Turn on {} ({}), then save. The key stays the same. Then run this again.".format(label, scope))
        nothing = "Nothing was changed."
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
                        "Publish by hand from the publish page for now, and tell Build Room support (show them this message). Saving the key again will not help.")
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
                        "Fix what GoHighLevel names, or show this message to Build Room support.")
        return Refusal("GoHighLevel did not take the draft ({}): {}.".format(code, msg or "no reason given"), "")


# --- reading -------------------------------------------------------------------------------------------------------

def youtube_accounts(g, wanted=None):
    """The connected, working YouTube accounts in Social Planner; with a name or id, only that one."""
    got = lst(dct(g.call("accounts").get("results")).get("accounts"))
    ok = [x for x in got if isinstance(x, dict) and str(x.get("platform") or "").lower() == "youtube" and x.get("id")
          and not x.get("isExpired") and x.get("active", True)]
    named = [x for x in ok if wanted and wanted in (x.get("id"), x.get("name"))]
    return named if wanted else ok


def one_account(g, wanted):
    ok = youtube_accounts(g, wanted)
    if not ok:
        raise Stop("No {}YouTube account is connected and working in Social Planner. Nothing was changed.".format("such " if wanted else ""),
                   "The member connects their channel in GoHighLevel (references/ghl-setup.md), or publishes by hand from the publish page.")
    if len(ok) > 1:
        raise Stop("More than one YouTube account is connected in Social Planner: {}. Nothing was changed.".format(", ".join(str(x.get("name")) for x in ok)),
                   "Ask the member which channel, then run again with --account \"<its name>\".")
    return ok[0]


def cmd_accounts(args):
    if args:
        raise Bad("accounts takes no options.")
    g = GHL()
    ok = youtube_accounts(g)
    if not ok:
        return finish(["No YouTube account is connected and working in Social Planner. Nothing was changed."],
                      "The member connects their channel in GoHighLevel (references/ghl-setup.md), or publishes by hand from the publish page.", 1)
    return finish(["YouTube accounts in Social Planner (read only; nothing was changed):"] + ["  {}".format(x.get("name") or "(no name)") for x in ok],
                  "Make the numbered list: {} drafts --items <id>".format(yc.script("yt_log.py")))


def already_there(g, account, item):
    """The id of a draft or post already in Social Planner for this account with this title and description, or None."""
    skip = 0
    for _ in range(20):
        got = lst(dct(g.call("posts_list", {"type": "all", "accounts": account["id"], "skip": str(skip), "limit": "100"}).get("results")).get("posts"))
        for x in got:
            det = dct(x.get("youtubePostDetails")) if isinstance(x, dict) else {}
            if isinstance(x, dict) and (x.get("accountId") == account["id"] or account["id"] in lst(x.get("accountIds"))) \
                    and str(det.get("title") or "").strip() == item["title"] and str(x.get("summary") or "").strip() == item["summary"]:
                return str(x.get("_id") or x.get("id") or "there")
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

def take_lock():
    """True when this run holds the sending lock; False when another run holds it now."""
    p = Path.cwd() / LOCK
    try:
        if p.exists() and time.time() - p.stat().st_mtime > STALE:
            p.unlink()
        fd = os.open(str(p), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode("ascii"))
        os.close(fd)
        return True
    except OSError:
        return False


def cmd_draft(args):
    known = ("--list", "--items", "--account", "--yes")
    if any(a.startswith("--") and a not in known for a in args):
        raise Bad("draft takes --list, --items, --account and --yes, and nothing else.")
    if "--yes" not in args:
        return draft_once(args)
    if not (Path.cwd() / "youtube").is_dir():
        raise Stop("There is no YouTube Engine log here, so there is no recorded yes. Nothing was changed.", "Run: {} init".format(yc.script("yt_log.py")))
    if not take_lock():
        raise Stop("Another run is sending to GoHighLevel right now. Nothing was sent, so nothing is sent twice.",
                   "Wait a minute, then run the same command again; it will say if it is already done.")
    try:
        return draft_once(args)
    finally:
        try:
            (Path.cwd() / LOCK).unlink()
        except OSError:
            pass


def draft_once(args):
    yl = helper("yt_log")
    lid = opt(args, "--list") or ""
    if not yc.LIST_ID.match(lid):
        raise Bad("Give --list with the list id yt_log.py drafts printed, such as L-2027-01-04-1.")
    raw = many(args, "--items")
    if "--items" in args and (not raw or not all(re.fullmatch(r"\d{1,2}", x) for x in raw) or len(set(raw)) != len(raw)):
        raise Bad("Give --items with the numbers on the list, each once, such as --items 1 2.")
    yes = "--yes" in args
    log = yl.load_log()
    if log is None:
        raise Stop("There is no YouTube Engine log here (youtube/log.json). Nothing was changed.", "Run: {} init".format(yc.script("yt_log.py")))
    shown = log["drafts"].get(lid)
    if not isinstance(shown, dict) or not isinstance(shown.get("items"), dict):
        raise Stop("There is no draft list {} in the log. Nothing was changed.".format(lid), "Make the list first: {} drafts --items <id>".format(yc.script("yt_log.py")))
    shown.setdefault("writes", [])
    again = "{} drafts --items {}".format(yc.script("yt_log.py"), " ".join(str(e.get("video")) for e in shown["items"].values()))
    numbers = [int(x) for x in raw] if raw else sorted(int(k) for k in shown["items"])
    if yes and not raw:  # with no numbers given, only the ones the member said yes to
        numbers = [n for n in numbers if any(isinstance(a, dict) and a.get("n") == n for a in lst(log["approvals"].get(lid)))]
        if not numbers:
            raise Stop("There is no recorded yes for any item on list {}. Nothing was changed.".format(lid),
                       "Show the member the list, ask for their yes in a turn of its own, and record it: {} approve --list {} --words-file youtube/inbox/yes.txt".format(
                           yc.script("yt_log.py"), lid))
    todo, done = [], []
    for n in numbers:
        entry = shown["items"].get(str(n))
        if not isinstance(entry, dict):
            raise Stop("{} is not on list {}. Nothing was changed.".format(n, lid), "Check the number against the list.")
        item, why = yc.draft_item(entry.get("video"))
        if why or yc.item_hash(item) != entry.get("hash"):
            raise Stop("Item {} has changed since the member saw it. Nothing was changed.".format(n), "Show a new list and ask for a new yes: " + again)
        rec = yl.draft_record(item["video"])
        if rec or yl.made(shown, n):
            done.append("Already done: item {} is a draft in Social Planner (ref {}). Nothing was sent twice.".format(
                n, (rec or {}).get("ref") or next((w.get("ref") for w in shown["writes"] if isinstance(w, dict) and w.get("n") == n and w.get("ref")), "made")))
            continue
        if yes:
            if not yc.approved(log, lid, n, item):
                raise Stop("There is no recorded yes for item {} on list {} as it stands now. Nothing was changed.".format(n, lid),
                           "Show the member the list, ask for their yes, record it with {} approve --list {} --words-file youtube/inbox/yes.txt --items {}, "
                           "then run this again.".format(yc.script("yt_log.py"), lid, n))
            if any(isinstance(w, dict) and w.get("n") == n and w.get("status") in ("unclear", "not-added") for w in shown["writes"]):
                raise Stop("The last try for item {} had no clear answer, so it may already be in Social Planner. Nothing was sent.".format(n), doubt_next(lid, n, again))
        todo.append((n, item, entry))
    if not todo:
        return finish(done or ["Nothing to do."], "Nothing to send. The member finishes each draft in Social Planner with their own hands.")
    g = GHL()
    account = one_account(g, opt(args, "--account"))
    if not yes:
        lines = ["The plan for GoHighLevel Social Planner (beta), on the YouTube account \"{}\":".format(account.get("name") or account["id"])]
        lines += [said_plain(n, item) for n, item, _ in todo] + done
        lines += ["Each would be a draft only: nothing is scheduled, published or uploaded.", "Nothing was changed."]
        return finish(lines, "Show the member the numbered list, ask for their yes in a turn of its own, record it with {} approve --list {} --words-file "
                             "youtube/inbox/yes.txt, then run this again with --yes.".format(yc.script("yt_log.py"), lid))
    lines = list(done)
    for n, item, entry in todo:
        found = already_there(g, account, item)
        if found:
            yl.record_draft(log, lid, n, entry, found, "found in Social Planner")
            lines.append("Already in Social Planner: item {} (\"{}\", ref {}). Nothing was sent twice.".format(n, item["title"][:80], found))
            continue
        try:
            got = g.call("post_create", body_for(item, account))
        except Doubt as e:
            shown["writes"].append({"n": n, "video": item["video"], "status": "unclear", "at": yl.now(), "t": time.time()})
            yl.write_json(yl.LOG, log)
            for x in lines:
                print(hide(x))
            raise Doubt(e.msg, doubt_next(lid, n, again))
        except Refusal as e:
            for x in lines:
                print(hide(x))
            raise Stop("{} Nothing was made for item {}, and nothing was changed. This part is beta: it is not confirmed that Social Planner takes a YouTube "
                       "draft{}.".format(e.msg, n, " with no video file" if not item["media"] else " in this form"),
                       "Publish this one by hand: {} build {}, then the member follows the page in YouTube Studio.{}".format(
                           yc.script("yt_page.py"), item["file"],
                           "" if item["media"] else " Or save a hosted https link to the video file in youtube/inbox/media-{}.txt, show a new list and "
                                                   "ask for a new yes.".format(item["video"])))
        post = dct(dct(got.get("results")).get("post"))
        ref = str(post.get("_id") or post.get("id") or got.get("id") or "made")
        yl.record_draft(log, lid, n, entry, ref, "created")
        lines.append("Draft made in Social Planner: item {} (\"{}\", ref {}), on \"{}\".".format(n, item["title"][:80], ref, account.get("name") or account["id"]))
    lines.append("Each is a draft: nothing is scheduled, published or uploaded. In Social Planner the member {}sets the time and publishes with their own hands.".format(
        "" if all(i["media"] for _, i, _ in todo) else "attaches the video file, "))
    lines.append(AFTER)
    return finish(lines, "Tell the member each draft is in Social Planner and what is left for them to do there and in YouTube Studio. "
                         "After it is public: {} published --id <id>".format(yc.script("yt_log.py")))


def doubt_next(lid, n, again):
    return ("Ask the member to look in Social Planner. If the draft is there, record it: {log} wrote --list {l} --item {n} --ref <its id>. If it is not: "
            "{log} wrote --list {l} --item {n} --not-added, then show a new list ({again}) and ask for a new yes. Never send it twice.".format(
                log=yc.script("yt_log.py"), l=lid, n=n, again=again))


def main(argv):
    cmds = {"accounts": cmd_accounts, "draft": cmd_draft}
    if not argv or argv[0] not in cmds:
        return finish(["Say what to do: " + ", ".join(cmds) + "."], "Run: {} accounts".format(yc.script("ghl_youtube.py")), 2)
    try:
        return cmds[argv[0]](argv[1:])
    except Bad as e:
        return finish([str(e)], "Run: {} {} with the right options (see the top of ghl_youtube.py).".format(yc.script("ghl_youtube.py"), argv[0]), 2)
    except Stop as e:
        return finish(["STOPPED: " + e.msg], e.nxt, 1)
    except KeyboardInterrupt:
        return finish(["STOPPED: stopped by hand."], "Run the same command again when ready. A draft is never sent twice.", 1)
    except Exception as e:  # noqa: BLE001  (a plain stop, never a traceback: a traceback could show the key)
        return finish(["STOPPED: something unexpected went wrong ({}).".format(type(e).__name__)],
                      "Run the same command again. If it happens again, show this message to Build Room support.", 1)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
