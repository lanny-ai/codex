#!/usr/bin/env python3
"""Social Engine and GoHighLevel: the builder's own GoHighLevel sub-account, with a preview before every change.

  ghl_social.py schedule social/weeks/2026-W50.json [--yes] [--account NAME]
      Puts the builder's approved week into Social Planner: drafts, or scheduled at the times the builder approved.
      Refuses a week without the builder's go-ahead, a post changed since that go-ahead, a post the checker refuses, an
      Instagram image taller than 4:5 (such as 3:4), or a carousel over 10 images. Story frames rendered as JPEG go in
      as a story (no caption); PNG story frames and Reels are listed for the builder to post by hand. Never publishes
      anything directly. One run at a time per week; a post is never sent twice.
  ghl_social.py setup [--yes]
      DM-lead tags, contact fields and the "Social DM Leads" pipeline, created only when missing. Running it twice
      changes nothing. A pipeline that exists with missing stages is reported for the builder to fix by hand: it is
      never updated, since an update replaces all of its stages.
  ghl_social.py keyword social/posts/<id>.json [--yes]
      Writes the comment-to-DM texts of an Instagram keyword post into custom values named for its keyword
      (br_social_<keyword>_...), so another keyword post never changes them, and prints the click-by-click workflow
      the builder builds by hand (GoHighLevel's API cannot create workflows).
  ghl_social.py results --week 2026-W50 [--out social/ghl/results-2026-W50.json]
      Reads the week's results for the connected Instagram and Facebook accounts and writes the file
      social_scorecard.py reads. Changes nothing in GoHighLevel. Every number it cannot read is listed as not read.
  ghl_social.py save-user-id ID [--env .env]
      Saves the builder's GoHighLevel user id as GHL_USER_ID in the .env file: it replaces that one line (or adds it)
      through a temporary file, leaves every other line as it is, and prints only "Saved GHL_USER_ID". The session
      uses this instead of opening .env, which holds the key.

Without --yes nothing in GoHighLevel changes: the command reads the account and prints the plan. The session runs
--yes only after showing the plan and hearing the builder's go-ahead. keyword --yes also needs the approved week
(social/weeks/) that lists the post, unchanged since that go-ahead, since GoHighLevel sends its texts automatically.

The key: GHL_TOKEN (or GHL_API_KEY) and GHL_LOCATION_ID, from the environment or from a .env file (--env, default .env
in the builder's folder, outside any repo), saved there by the Key Ring. Optional: GHL_USER_ID, needed by GoHighLevel to
schedule a post at a time (without it, posts go in as drafts). The key is never a command-line argument, never printed
and never written to a file, and it is never sent on to another address when an answer redirects. GHL_API_BASE is for
the tests' fake server only: it is read from the process environment (never from .env) and used only when
STUDIO_TEST_FAKE_GHL=1 is set there too. This is the only Social Engine script that goes online in normal use, and
only to GoHighLevel's API (services.leadconnectorhq.com); gen.py goes online only for an AI picture the builder asked
for. It never contacts
Instagram or Facebook. Every endpoint it calls is listed, with its doc page, in references/ghl-endpoints.md. Standard
library only. Exit 0 when done, 2 when stopped.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402  (keeps __pycache__ out of the installed skill folder)
import argparse, datetime as dt, hashlib, http.client, json, os, re, struct, subprocess, tempfile, time, urllib.error, urllib.parse, urllib.request, uuid  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import social_check  # noqa: E402
    for _name in ("AUTO_DM", "auto_first_dm", "check_post", "fingerprint", "load", "stickers"):
        getattr(social_check, _name)
except (ImportError, AttributeError):
    print("REFUSED: {} needs the current social_check.py in the same folder ({}); it is missing or out of date.".format(
        Path(__file__).name, Path(__file__).resolve().parent))
    print("NEXT: Save social_check.py from the Social Engine's scripts beside {} (replace any older copy), then run the command again.".format(Path(__file__).name))
    sys.exit(2)

API = "https://services.leadconnectorhq.com"
API_HOST = "services.leadconnectorhq.com"
VERSION = "v3"  # the Version header every endpoint below documents (checked December 2026)
# name: (method, path, the key permission it needs). Every path is in references/ghl-endpoints.md (a test compares them).
ENDPOINTS = {
    "accounts": ("GET", "/social-media-posting/{locationId}/accounts", "socialplanner/account.readonly"),
    "posts_list": ("POST", "/social-media-posting/{locationId}/posts/list", "socialplanner/post.readonly"),
    "post_create": ("POST", "/social-media-posting/{locationId}/posts", "socialplanner/post.write"),
    "statistics": ("POST", "/social-media-posting/statistics", "socialplanner/statistics.readonly"),
    "media_upload": ("POST", "/medias/upload-file", "medias.write"),
    "tags_get": ("GET", "/locations/{locationId}/tags", "locations/tags.readonly"),
    "tag_create": ("POST", "/locations/{locationId}/tags", "locations/tags.write"),
    "fields_get": ("GET", "/locations/{locationId}/customFields", "locations/customFields.readonly"),
    "field_create": ("POST", "/locations/{locationId}/customFields", "locations/customFields.write"),
    "values_get": ("GET", "/locations/{locationId}/custom-values", "locations/customValues.readonly"),
    "value_create": ("POST", "/locations/{locationId}/custom-values", "locations/customValues.write"),
    "value_update": ("PUT", "/locations/{locationId}/custom-values/{id}", "locations/customValues.write"),
    "pipelines_get": ("GET", "/opportunities/pipelines", "opportunities.readonly"),
    "pipeline_create": ("POST", "/opportunities/pipelines", "pipelines.create"),
}
# Each permission as the builder looks for it on GoHighLevel's Private Integrations screen. The Key Ring's own steps
# (checked on a real account) confirm View Custom Values, Edit Custom Values and View Opportunities; the other names
# follow the same pattern and are not confirmed (references/ghl-setup.md says "test first").
LABELS = {
    "socialplanner/account.readonly": "View Social Planner Accounts", "socialplanner/post.readonly": "View Social Planner Posts",
    "socialplanner/post.write": "Edit Social Planner Posts", "socialplanner/statistics.readonly": "View Social Planner Statistics",
    "medias.write": "Edit Medias", "locations/tags.readonly": "View Tags", "locations/tags.write": "Edit Tags",
    "locations/customFields.readonly": "View Custom Fields", "locations/customFields.write": "Edit Custom Fields",
    "locations/customValues.readonly": "View Custom Values", "locations/customValues.write": "Edit Custom Values",
    "opportunities.readonly": "View Opportunities", "pipelines.create": "Create Pipelines",
}
WHAT = {"accounts": "the Social Planner accounts", "posts_list": "the Social Planner posts", "post_create": "a new post",
        "statistics": "the Social Planner results", "media_upload": "an image upload", "tags_get": "the tags", "tag_create": "a new tag",
        "fields_get": "the contact fields", "field_create": "a new contact field", "values_get": "the custom values",
        "value_create": "a new custom value", "value_update": "a custom value", "pipelines_get": "the pipelines",
        "pipeline_create": "a new pipeline"}
# An answer that says the address itself is not there (the route was moved or removed), not that an item was not found.
ROUTE_GONE = re.compile(r"\bcannot\s+(?:get|post|put|patch|delete)\b|\broute\b[^.]*\bnot\s+(?:found|exist)|\bno\s+route\b|"
                        r"\bendpoint\b[^.]*\b(?:not\s+found|removed|deprecated|no\s+longer)|\bmethod\s+not\s+allowed\b|\bgone\b", re.I)
ITEM_MISSING = re.compile(r"\b(?:custom\s+value|value|tag|field|pipeline|post|media|contact|item|record)\b[^.]{0,20}\bnot\s+found\b", re.I)
READS = {"accounts", "posts_list", "statistics", "tags_get", "fields_get", "values_get", "pipelines_get"}  # safe to ask again
TAGS = ["ig-lead", "fb-lead", "social-resource-sent", "social-call-booked"]
FIELDS = [("Social source", "TEXT"), ("Social keyword", "TEXT"), ("First DM date", "DATE")]
PIPELINE = "Social DM Leads"
STAGES = ["New DM", "Talking", "Resource sent", "Call booked", "Client", "Not now"]
CAROUSEL_MAX = 10   # GoHighLevel's limits page: up to 10 images in an Instagram carousel (and 10 in a story)
ALT_MAX = 1000      # create post: Instagram alt text is cut at 1000 characters
SCORECARD_KEYS = ["posts", "reach", "saves", "shares", "profile_visits", "link_clicks", "dms_started", "signups", "calls_booked"]
MEDIA_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
DONE = []  # every write made in this run, named in the report if a later call stops it
SECRETS = []  # the key, hidden from every message this script prints
KEY_NEXT = "Offer the Key Ring once: \"Add my GoHighLevel key\". Never ask the builder to paste a key into the chat."
BUTTON = "Yes, send it"   # the first DM's button, when the post's keyword part names none
LOCK_STALE = 15 * 60  # seconds: a schedule lock older than this was left by a run that stopped
RUN_AGAIN = "Running the same command again is safe: it looks in GoHighLevel first and adds only what is missing."


def workflow(prefix):
    """The click-by-click workflow the builder builds by hand, naming this keyword's own custom values."""
    v = lambda k: "{{ custom_values." + prefix + k + " }}"  # noqa: E731
    return [
        "BUILD THE COMMENT-TO-DM WORKFLOW BY HAND (GoHighLevel's API cannot create workflows; references/ghl-setup.md has the full steps)",
        "  0. Timing: the workflow can only choose a post that is already live on Instagram. Publish the post first, then build and",
        "     publish this workflow within the hour. It answers only comments made after it is on: reply by hand to any comment that came",
        "     before (one public reply, and one DM within 7 days of the comment).",
        "  1. Automation, then Workflows, then Create Workflow.",
        "  2. Trigger: \"Instagram Comment(s) On A Post\". Choose the post. Filter \"Contains Phrase\" = the keyword. Turn on",
        "     \"Track First Level Comments Only\".",
        "  3. Action \"Reply In Comments\": " + v("comment_reply_1") + " (the other wordings are " + prefix + "comment_reply_2",
        "     and _3: use one of them in place of _1 now and then, so the public replies do not all read the same).",
        "  4. Action \"Instagram Interactive Messenger\", reply type \"Reply to Comment via DM\": " + v("first_dm"),
        "     with one button labeled " + v("button") + ". This is the one private reply Meta allows per comment, within 7 days of the comment.",
        "  5. Keep the Wait step the action adds, with its timeout branch.",
        "  6. Reply branch (the person answered): send " + v("resource_dm") + " within 24 hours of their reply.",
        "  7. Timeout branch (no answer): stop, or notify a person. No more automatic messages.",
        "  8. Publish the workflow, then test it: ask a friend or family member to comment the keyword from their own Instagram account "
        "(one who follows you and, if you can, one who does not).",
        "  These texts belong to this keyword only: another keyword post gets its own " + "br_social_<keyword>_" + " values and its own workflow.",
        "  Tell commenters to check Message Requests: a DM to someone who does not follow you lands there.",
        "  The first DM says it is an automated message: \"" + social_check.AUTO_DM.strip() + "\" is put in front of it when the",
        "     post's own first DM does not say so.",
        "  The Direct Instagram connection (no Facebook Page) is in GoHighLevel Labs: test first.",
    ]


class Stop(Exception):
    """A plain stop: what happened, and the one next step."""
    def __init__(self, msg, nxt):
        super().__init__(msg)
        self.msg, self.nxt = msg, nxt


class Doubt(Stop):
    """A write GoHighLevel may or may not have made (an error on its side, or no answer)."""


def finish(lines, nxt, code=0):
    for x in lines:
        print(hide(x))
    print("NEXT: " + hide(nxt))
    return code


def hide(text):
    text = str(text)
    for k in SECRETS:
        text = re.sub(re.escape(k), "[key hidden]", text, flags=re.I)
    return text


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
            if q:
                v = q.group(2)
            else:
                v = re.split(r"\s#", v, 1)[0].strip().strip("'\"")
            out[m.group(1)] = v
    return out


def write_json(path, data):
    """Write through a temporary file, so a stop halfway never leaves half a file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".part")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, ensure_ascii=False)
        os.replace(tmp, str(path))
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def dct(x):
    return x if isinstance(x, dict) else {}


def lst(x):
    return x if isinstance(x, list) else []


# --- talking to GoHighLevel ---------------------------------------------------------------------------------------

class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is never followed: the key would go with it to another address."""
    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def clean(value, name, pattern=None):
    """The value with spaces and line breaks taken off both ends; a value with one inside is refused (never shown)."""
    v = (value or "").strip()
    if v and (re.search(r"[^\x21-\x7e]", v) or (pattern and not re.fullmatch(pattern, v))):
        raise Stop("{} has a space, a line break or another character a GoHighLevel {} never has. Nothing was sent.".format(
            name, "key" if name in ("GHL_TOKEN", "GHL_API_KEY") else "id"),
            "Save it again with the Key Ring: \"Change my GoHighLevel key\". Never paste a key into the chat." if name in ("GHL_TOKEN", "GHL_API_KEY")
            else "Copy the id again and save it: ghl_social.py save-user-id <id>" if name == "GHL_USER_ID"
            else "Copy the id again and save it as {} with the Key Ring.".format(name))
    return v


class GHL:
    def __init__(self, a):
        env = read_env(a.env)
        get = lambda k: os.environ.get(k) or env.get(k)  # noqa: E731
        raw = get("GHL_TOKEN") or get("GHL_API_KEY")
        if raw:
            SECRETS.append(raw.strip() or raw)
        name = "GHL_TOKEN" if get("GHL_TOKEN") else "GHL_API_KEY"
        self.token = clean(raw, name)
        if self.token:
            SECRETS.append(self.token)
        self.loc = (get("GHL_LOCATION_ID") or "").strip()
        self.user = clean(get("GHL_USER_ID"), "GHL_USER_ID", r"[A-Za-z0-9]{10,40}")
        self.pause = a.pause
        self.done = DONE
        self.ok = 0   # calls GoHighLevel answered: after one, a "not found" route means its API changed, not the key
        if not self.token or not self.loc:
            raise Stop("No GoHighLevel key found. This needs GHL_TOKEN and GHL_LOCATION_ID, in the environment or in the "
                       ".env file ({}). Nothing was sent.".format(a.env), KEY_NEXT)
        if not re.fullmatch(r"[A-Za-z0-9]{10,40}", self.loc):
            raise Stop("GHL_LOCATION_ID does not look like a sub-account id. Nothing was sent.",
                       "Copy the id from the sub-account's web address (the part after /location/) and save it again with the Key Ring.")
        # The tests' fake server only: from the process environment (never .env), and only with STUDIO_TEST_FAKE_GHL=1.
        base = (os.environ.get("GHL_API_BASE") or API).strip().rstrip("/")
        u = urllib.parse.urlparse(base)
        local = (os.environ.get("STUDIO_TEST_FAKE_GHL") == "1" and u.hostname in ("127.0.0.1", "localhost")
                 and u.scheme in ("http", "https"))
        if not (local or (u.scheme == "https" and u.hostname == API_HOST)) or "\\" in base:
            raise Stop("GHL_API_BASE points at {}, not GoHighLevel. This script talks only to {}. Nothing was sent.".format(
                u.hostname or base, API_HOST), "Remove GHL_API_BASE from the environment, then run again.")
        self.base = base

    def call(self, name, body=None, query=None, item=None, upload=None):
        """One call. Reads are asked again after an error on GoHighLevel's side; a write is never sent twice (only a 429,
        which GoHighLevel answers before doing anything, is waited out, and never for a new post)."""
        method, path, scope = ENDPOINTS[name]
        path = path.replace("{locationId}", urllib.parse.quote(self.loc, safe="")).replace("{id}", urllib.parse.quote(item or "", safe=""))
        url = self.base + path + ("?" + urllib.parse.urlencode(query) if query else "")
        headers = {"Authorization": "Bearer " + self.token, "Version": VERSION, "Accept": "application/json",
                   "User-Agent": "AIMomentumStudio-social/1"}
        data = None
        if upload:
            boundary = "br" + uuid.uuid4().hex
            fname, raw, ctype = upload
            safe = re.sub(r"[^\w.-]", "_", fname)
            data = ("--{b}\r\nContent-Disposition: form-data; name=\"name\"\r\n\r\n{n}\r\n--{b}\r\nContent-Disposition: form-data; "
                    "name=\"file\"; filename=\"{n}\"\r\nContent-Type: {t}\r\n\r\n").format(b=boundary, n=safe, t=ctype).encode("utf-8")
            data += raw + "\r\n--{}--\r\n".format(boundary).encode("utf-8")
            headers["Content-Type"] = "multipart/form-data; boundary=" + boundary
        elif body is not None:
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
                    raise Stop("GoHighLevel answered, but not in the form expected (for {}).".format(WHAT[name]),
                               "Run the same command again in a few minutes. If it happens again, show this message to AI Momentum Studio support.")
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
                if e.code == 429 and name != "post_create" and not last:
                    time.sleep(wait * self.pause)
                    continue
                if e.code >= 500 and read and not last:
                    time.sleep(wait * self.pause)
                    continue
                try:
                    j = json.loads(text)
                    msg = j.get("message", text) if isinstance(j, dict) else text
                except ValueError:
                    j, msg = {}, text
                raise self.plain(e.code, " ".join(str(x) for x in msg) if isinstance(msg, list) else str(msg), name, scope, j)
            except Stop:
                raise
            except (urllib.error.URLError, OSError, http.client.HTTPException) as e:
                if read and not last:
                    time.sleep(1.0 * self.pause)
                    continue
                reason = getattr(e, "reason", None)
                why = hide(reason) if isinstance(reason, (str, OSError)) else type(e).__name__
                if read:
                    raise Stop("Could not reach GoHighLevel ({}).".format(why),
                               "Check the internet connection, then run the same command again. Nothing more was sent.")
                raise Doubt("No clear answer from GoHighLevel for {} ({}), so it may or may not have been made. Nothing more was sent.".format(
                    WHAT[name], why), "Check the internet connection, then run the same command again. " + RUN_AGAIN)
            except (ValueError, TypeError) as e:  # a value http.client refuses (never shown: it could hold the key)
                raise Stop("The request to GoHighLevel could not be sent ({}). Nothing was sent.".format(type(e).__name__),
                           "Save the key again with the Key Ring: \"Change my GoHighLevel key\". Never paste a key into the chat.")
        raise Stop("GoHighLevel answered \"too many requests\" three times in a row.",
                   "Wait a minute, then run the same command again. " + RUN_AGAIN)

    def plain(self, code, msg, name, scope, body):
        msg = hide(re.sub(r"\s+", " ", msg).strip())[:200]
        label = LABELS.get(scope, scope)
        perm = ("In GoHighLevel, open Settings, then Private Integrations, and edit the AI Momentum Studio integration (the one the Key Ring "
                "saved). Turn on {} ({}), then save. The key stays the same. Then run this again.".format(label, scope))
        if 300 <= code < 400:
            return Stop("GoHighLevel answered with a redirect ({}) to another address. The key is never sent on to another address, "
                        "so nothing more was sent.".format(code),
                        "Make sure GHL_API_BASE is not set, then run the same command again. If it happens again, show this message to AI Momentum Studio support.")
        if code in (401, 403) and "scope" in msg.lower():
            return Stop("GoHighLevel accepted the key, but the integration is missing the permission {} ({}), which {} needs.".format(
                label, scope, WHAT[name]), perm)
        if code == 401:
            return Stop("GoHighLevel did not accept the key (401). It may have been changed or deleted.",
                        "Make a new key in GoHighLevel and save it with the Key Ring: \"Change my GoHighLevel key\". Never paste a key into the chat.")
        if code == 403:
            return Stop("The key is not allowed to do this (403). It needs the permission {} ({}) for {}.".format(label, scope, WHAT[name]), perm)
        if code == 404 and self.ok and not ROUTE_GONE.search(msg) and ITEM_MISSING.search(msg):
            return Stop("GoHighLevel answered \"{}\" (404) for {}: the item was there a moment ago and is gone now (removed in "
                        "GoHighLevel while this ran). {}".format(msg[:80], WHAT[name], "This call changed nothing." if self.done else "Nothing was changed."),
                        "Run the same command again: it reads GoHighLevel afresh.")
        if code in (404, 405, 410) and (ROUTE_GONE.search(msg) or self.ok):
            return Stop("GoHighLevel has changed this part of its API: it answered {} for {}, which this script asks for the way "
                        "GoHighLevel's documentation says. {}".format(
                            code, WHAT[name], "This call changed nothing." if self.done else "Nothing was changed."),
                        ("Send the first DM by hand for now (your Today page has it), and tell AI Momentum Studio support (show them this message). "
                         if name.startswith("value") else
                         "Post from your Today page by hand for now, and tell AI Momentum Studio support (show them this message). ")
                        + "Saving the key again will not help.")
        if code == 404:
            return Stop("GoHighLevel answered \"not found\" (404) for {}. Usually GHL_LOCATION_ID names another sub-account.".format(WHAT[name]),
                        "Check that GHL_LOCATION_ID and the key come from the same sub-account, save them again with the Key Ring, and run this again.")
        if code == 429:
            return Stop("GoHighLevel answered \"too many requests\" (429).",
                        "Wait a minute, then run the same command again. " + RUN_AGAIN)
        if code >= 500:
            cls = Stop if name in READS else Doubt
            return cls("GoHighLevel had a problem on its side ({}) with {}.{} Nothing more was sent.".format(
                code, WHAT[name], "" if name in READS else " It may or may not have been made."),
                "Wait a few minutes, then run the same command again. " + RUN_AGAIN)
        err = Stop("GoHighLevel refused {} ({}): {}".format(WHAT[name], code, msg or "no reason given"),
                   "Nothing more was sent. Fix what GoHighLevel names, or show this message to AI Momentum Studio support.")
        err.body = body
        return err


def platform_accounts(g, wanted):
    """{"instagram": account, "facebook": account} for the connected, working accounts the builder uses. --account names
    narrow only the platform they belong to."""
    got = lst(dct(g.call("accounts").get("results")).get("accounts"))
    out = {}
    for plat in ("instagram", "facebook"):
        ok = [x for x in got if isinstance(x, dict) and x.get("platform") == plat and not x.get("isExpired") and x.get("active", True)]
        named = [x for x in ok if wanted and (x.get("id") in wanted or x.get("name") in wanted)]
        if named:
            ok = named
        if len(ok) > 1:
            raise Stop("More than one {} account is connected in Social Planner: {}.".format(
                plat.title(), ", ".join(str(x.get("name")) for x in ok)),
                "Run again with --account \"<the account's name>\" for the {} account this week is for.".format(plat.title()))
        if ok:
            out[plat] = ok[0]
    return out


# --- schedule -----------------------------------------------------------------------------------------------------

def image_size(path):
    """(width, height) from a PNG's or JPEG's own header, or None."""
    try:
        b = Path(path).read_bytes()
    except OSError:
        return None
    if b[:8] == b"\x89PNG\r\n\x1a\n" and len(b) >= 24:
        return struct.unpack(">II", b[16:24])
    if b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(b) and b[i] == 0xFF:
            m, n = b[i + 1], struct.unpack(">H", b[i + 2:i + 4])[0]
            if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", b[i + 5:i + 9])
                return w, h
            i += 2 + n
    return None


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



def safe_input(path, what):
    """Stops on a file this tool must not read: .env or a file named like a key or secret, or one outside the working
    folder (symlinks followed)."""
    p, base = Path(path), Path.cwd().resolve()
    real = p.resolve()
    named = secret_name(p.name) or secret_name(real.name)
    outside = real != base and base not in real.parents
    if named or outside or hidden_dirs(p, real, base):
        raise Stop("{} {} {}. This tool reads only the Social Engine's own files inside this folder, never .env or a key "
                   "file. Nothing was sent.".format(what, path, "is named like a key or secret file" if named else "is outside this folder"
                                                    if outside else "is in a hidden folder or one named like a key or secret folder"),
                   "Run it from the folder that holds the Studio File, with the file under social/.")


def load_week(path):
    safe_input(path, "The week file")
    try:
        rec = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise Stop("{} was not found. Nothing was sent.".format(path),
                   "Record the builder's go-ahead first: social_log.py approve-week --week <week> --posts ... --words-file FILE")
    except (OSError, ValueError, UnicodeDecodeError):
        raise Stop("{} cannot be read as a week file. Nothing was sent.".format(path),
                   "Write it again with social_log.py approve-week (add --replace to change an earlier go-ahead).")
    ok = isinstance(rec, dict) and isinstance(rec.get("posts"), list) and rec["posts"]
    appr = rec.get("approved") if isinstance(rec, dict) else None
    if not ok or not (isinstance(appr, dict) and str(appr.get("words") or "").strip() and appr.get("date")):
        raise Stop("{} has no go-ahead from the builder, so nothing is scheduled. Nothing was sent.".format(Path(path).name),
                   "Show the builder every post of the week, then record their go-ahead with social_log.py approve-week.")
    return rec


def reapprove(week):
    return ("Show the builder the post as it is now. On their go-ahead, record it again: social_log.py approve-week --week {} "
            "--posts ... --words-file FILE --replace, then run this again.".format(week))


def week_plan(week_path, rec):
    """Each approved post (and each JPEG story) as a dict of what to send, plus the lines the builder posts by hand."""
    social = Path(week_path).resolve().parent.parent
    week = str(rec.get("week") or Path(week_path).stem)
    posts, by_hand = [], []
    for it in rec["posts"]:
        if not isinstance(it, dict) or not isinstance(it.get("file"), str):
            raise Stop("{} lists a post without its file. Nothing was sent.".format(Path(week_path).name),
                       "Write the week again with social_log.py approve-week --replace.")
        f = (social / it["file"]).resolve()
        if social not in f.parents:
            raise Stop("{} names a post outside the social folder. Nothing was sent.".format(it["file"]),
                       "Write the week again with social_log.py approve-week --replace.")
        p, problem = social_check.load(str(f))
        if problem:
            raise Stop("{}: {}. Nothing was sent.".format(it["file"], "no such post file" if problem == "missing" else problem),
                       "Write the week again with social_log.py approve-week --replace.")
        fix, look = [], []
        social_check.check_post(p, f.name, fix, look)
        if fix:
            raise Stop("{} fails the checker ({}: {}). A week with a post the checker refuses is not scheduled. Nothing was sent.".format(
                f.name, fix[0][0], fix[0][1]), "Fix the post, run social_check.py week, and get the builder's go-ahead again (approve-week --replace).")
        pid = str(p.get("id") or it.get("id"))
        if not it.get("fingerprint"):
            raise Stop("{} was approved before the go-ahead recorded what each post said and showed, so it cannot be checked. "
                       "Nothing was sent.".format(Path(week_path).name), reapprove(week))
        if social_check.fingerprint(p, social) != it["fingerprint"]:
            raise Stop("{} changed after the builder's go-ahead: its words or images are not what they approved. Nothing was sent.".format(pid),
                       reapprove(week))
        plat, fmt = p.get("platform"), p.get("format")
        if plat not in ("instagram", "facebook"):
            raise Stop("{} is for {}, and only Instagram and Facebook posts are scheduled. Nothing was sent.".format(f.name, plat),
                       "Fix the post's platform, then run again.")

        def pictures(key):
            out = []
            for s in lst(p.get(key)):
                if isinstance(s, dict) and s.get("image"):
                    img = (social / s["image"]).resolve()
                    if social not in img.parents or not img.is_file():
                        raise Stop("{}: the image {} is not in the social folder. Nothing was sent.".format(pid, s["image"]),
                                   "Make the images: render them with render_social.mjs, or make them in Canva and save each one "
                                   "in the social folder under the name the post gives ({}), then run again.".format(s["image"]))
                    if img.suffix.lower() not in MEDIA_TYPES:
                        raise Stop("{}: {} is not a PNG or JPG. Nothing was sent.".format(pid, img.name),
                                   "Render the images with render_social.mjs, or save the Canva pictures as PNG or JPG, then run again.")
                    out.append((img, str(s.get("alt") or "")[:ALT_MAX]))
            return out
        stories, story = pictures("stories"), []
        need = ["{} ({} sticker)".format(n, " and ".join(social_check.stickers(x))) for n, x in enumerate(lst(p.get("stories")), 1)
                if isinstance(x, dict) and social_check.stickers(x)]
        if stories and need:
            by_hand.append("{}: {} story frame{}, since {} {} a sticker and Social Planner cannot add one: post the story from the "
                           "Instagram app, with the sticker (the today page has the steps)".format(
                               pid, len(stories), "" if len(stories) == 1 else "s",
                               ("frame " + need[0]) if len(need) == 1 else "frames " + ", ".join(need[:-1]) + " and " + need[-1],
                               "needs" if len(need) == 1 else "need"))
        elif stories and all(i.suffix.lower() in (".jpg", ".jpeg") for i, _ in stories) and len(stories) <= CAROUSEL_MAX:
            story.append({"id": pid, "key": pid + "-story", "type": "story", "platform": plat, "format": "story", "images": stories,
                          "summary": "", "comment": "", "time": it.get("time")})
        elif stories:
            by_hand.append("{}: {} story frame{} (Social Planner takes Instagram stories as JPEG only: render them with \"format\": \"jpg\" "
                           "to schedule them, or post them from the app)".format(pid, len(stories), "" if len(stories) == 1 else "s"))
        if fmt == "reel" or p.get("reel"):
            by_hand.append("{}: the Reel (a video from the Video Director; post it by hand from the app)".format(pid))
            if fmt == "reel":
                posts += story
                continue
        images = pictures("slides") + pictures("images")
        if len(images) > CAROUSEL_MAX:
            raise Stop("{} has {} images, and Social Planner takes at most {} in one post. Nothing was sent.".format(pid, len(images), CAROUSEL_MAX),
                       "Cut the carousel to {} slides or fewer, check it, and get the builder's go-ahead again.".format(CAROUSEL_MAX))
        if plat == "instagram" and not images:
            raise Stop("{} has no image, and Instagram posts need one. Nothing was sent.".format(pid),
                       "Add the post's images (render_social.mjs), then run again.")
        for img, _ in images:
            size = image_size(img) if plat == "instagram" else None
            if size and size[1] and not 0.8 <= size[0] / float(size[1]) <= 1.91:
                raise Stop("{}: {} is {}x{}. GoHighLevel takes Instagram images only from 1.91:1 (wide) to 4:5 (tall), so a 3:4 image "
                           "(1080x1440) cannot be scheduled. Nothing was sent.".format(pid, img.name, size[0], size[1]),
                           "Render the post again at 4:5 (set \"ratio\": \"4:5\" in its render spec and run render_social.mjs), check it, "
                           "and get the builder's go-ahead again (approve-week --replace).")
        posts.append({"id": pid, "key": pid, "type": "post", "platform": plat, "format": fmt, "images": images,
                      "summary": str(p.get("caption") or "").strip(), "comment": str(p.get("first_comment") or "").strip(),
                      "time": it.get("time")})
        posts += story
    return posts, by_hand


def when(post, g, now):
    """("scheduled", utc text, local text) or ("draft", None, why)."""
    t = post.get("time")
    if not t:
        return "draft", None, "no time was approved"
    try:
        local = dt.datetime.fromisoformat(str(t))
    except ValueError:
        return "draft", None, "the approved time {!r} cannot be read".format(t)
    utc = (local if local.tzinfo else local.astimezone()).astimezone(dt.timezone.utc)
    if utc < now + dt.timedelta(minutes=2):
        return "draft", None, "the approved time {} has passed".format(t)
    if not g.user:
        return "draft", None, "set the approved time {} in Social Planner (scheduling at a time needs GHL_USER_ID)".format(t)
    return "scheduled", utc.strftime("%Y-%m-%dT%H:%M:%S.000Z"), "{} ({} UTC)".format(local.strftime("%Y-%m-%d %H:%M"), utc.strftime("%H:%M"))


def listed_posts(g, accts, rec):
    """Every post in Social Planner for these accounts from 30 days before the week to 30 days after, page by page."""
    try:
        start = dt.date.fromisoformat(str(rec.get("from") or "2000-01-03")) - dt.timedelta(days=30)
        end = dt.date.fromisoformat(str(rec.get("to") or "2000-01-09")) + dt.timedelta(days=30)
    except ValueError:
        raise Stop("The week file's dates cannot be read. Nothing was sent.", "Write the week again with social_log.py approve-week --replace.")
    have, skip = [], 0
    for _ in range(50):
        got = lst(dct(g.call("posts_list", {"type": "all", "accounts": ",".join(x["id"] for x in accts.values()), "skip": str(skip),
                                            "limit": "100", "fromDate": start.isoformat() + "T00:00:00.000Z",
                                            "toDate": end.isoformat() + "T23:59:59.999Z"}).get("results")).get("posts"))
        have += [x for x in got if isinstance(x, dict)]
        if len(got) < 100:
            break
        skip += 100
    return have


def same_post(x, p, urls=()):
    """True when a post listed in Social Planner is this post: the same account and type, and an image this run uploaded
    for it, or the same caption (a post), or the same alt text on its frames (a story, which has no caption)."""
    if not (x.get("accountId") == p["account"] or p["account"] in lst(x.get("accountIds"))):
        return False
    if str(x.get("type") or dct(x.get(p["platform"] + "PostDetails")).get("type") or "post") != p["type"]:
        return False
    media = [m for m in lst(x.get("media")) if isinstance(m, dict)]
    if urls and set(urls) & {m.get("url") for m in media}:
        return True
    if p["type"] == "post":
        return bool(p["summary"]) and str(x.get("summary") or "").strip() == p["summary"]
    alts = [a for _, a in p["images"]]
    return any(alts) and [str(m.get("altText") or "") for m in media] == alts


class ScheduleLock(object):
    """One schedule run per week at a time: a second run started while one is going stops before it sends anything."""

    def __init__(self, path):
        self.file, self.held = str(path), False

    def __enter__(self):
        Path(self.file).parent.mkdir(parents=True, exist_ok=True)
        for _ in range(2):
            try:
                os.close(os.open(self.file, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                self.held = True
                return self
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(self.file) > LOCK_STALE:
                        os.remove(self.file)
                        continue
                except OSError:
                    continue
                raise Stop("Another schedule run for this week is going right now, so this one sent nothing.",
                           "Wait for the other run to finish, then run the same command again to check. " + RUN_AGAIN)
        raise Stop("The schedule lock cannot be made. Nothing was sent.", "Run the same command again.")

    def __exit__(self, *exc):
        if self.held:
            try:
                os.remove(self.file)
            except OSError:
                pass
        return False


def rebuild_pages(social, ids):
    """Builds again each post's Today page that already exists, so it says what is now in Social Planner or sent by the
    workflow (a page built before would still say to post or DM by hand). Returns the lines to print."""
    today_py = Path(__file__).resolve().parent / "social_today.py"
    log = social / "log.json"
    lines = []
    for pid in ids:
        page, post = social / "Today-{}.html".format(pid), social / "posts" / "{}.json".format(pid)
        if not page.is_file() or not post.is_file():
            continue
        try:
            no_images = 'data-no-images="1"' in page.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            no_images = False
        flag = ["--no-images"] if no_images else []
        args = [sys.executable, "-B", str(today_py), "build", str(post), str(page)] + (["--log", str(log)] if log.is_file() else []) + flag
        try:
            r = subprocess.run(args, cwd=str(social.parent), capture_output=True, text=True, timeout=120,
                               env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1")) if today_py.is_file() else None
        except (OSError, subprocess.SubprocessError):
            r = None
        if r is not None and r.returncode == 0:
            lines.append("  page rebuilt  social/{}".format(page.name))
        else:
            lines.append("  page NOT rebuilt  social/{}: build it again before posting (social_today.py build social/posts/{}.json "
                         "social/{} --log social/log.json{}), or it may say to post or DM by hand.".format(
                             page.name, pid, page.name, " --no-images" if no_images else ""))
    return lines


def cmd_schedule(a):
    rec = load_week(a.week_file)
    posts, by_hand = week_plan(a.week_file, rec)
    week = str(rec.get("week") or Path(a.week_file).stem)
    ghl_dir = Path(a.week_file).resolve().parent.parent / "ghl"
    record_path = ghl_dir / "schedule-{}.json".format(week)
    g = GHL(a)
    if not a.yes:
        return schedule_run(a, g, rec, posts, by_hand, week, record_path)
    with ScheduleLock(ghl_dir / "schedule-{}.lock".format(week)):
        return schedule_run(a, g, rec, posts, by_hand, week, record_path)


def schedule_run(a, g, rec, posts, by_hand, week, record_path):
    try:
        record = json.loads(record_path.read_text(encoding="utf-8")) if record_path.exists() else {}
    except (OSError, ValueError):
        record = {}
    record = dct(record)
    made = dict(dct(record.get("posts")))
    uploaded = dict(dct(record.get("media")))   # image fingerprint: the address GoHighLevel gave it, so a rerun uploads nothing twice
    accts = platform_accounts(g, a.account)
    missing = sorted({p["platform"] for p in posts} - set(accts))
    if missing:
        raise Stop("No working {} account is connected in Social Planner. Nothing was sent.".format(" or ".join(m.title() for m in missing)),
                   "Connect it in GoHighLevel (Marketing, then Social Planner, then the gear, then Add Socials; references/ghl-setup.md), then run again.")
    have = listed_posts(g, accts, rec) if posts else []
    now = dt.datetime.now(dt.timezone.utc)
    todo, lines = [], []
    lines.append("Social Planner accounts: " + "; ".join("{} {}".format(k.title(), v.get("name")) for k, v in sorted(accts.items())) + ".")
    lines.append("Week {}, approved {} in the builder's words: \"{}\".".format(week, rec["approved"]["date"], rec["approved"]["words"]))
    for p in posts:
        p["account"] = accts[p["platform"]]["id"]
        if p["key"] in made or any(same_post(x, p) for x in have):
            lines.append("  already there  {}: in Social Planner already, left as it is".format(p["key"]))
            continue
        status, iso, note = when(p, g, now)
        p.update(status=status, iso=iso, note=note)
        todo.append(p)
        kind = "{} {}".format(p["platform"].title(), "story" if p["type"] == "story" else (p["format"] or "post"))
        n = len(p["images"])
        pics = "no images" if not n else "{} image{} with alt text".format(n, "" if n == 1 else "s")
        lines.append("  add  {}: {}, {}, {}".format(
            p["key"], kind, pics, "scheduled for " + note if status == "scheduled" else "as a draft (" + note + ")"))
        if p["type"] == "story":
            lines.append("       no caption (Social Planner takes none on a story)")
        else:
            lines.append("       caption: {}".format(p["summary"].replace("\n", " ")[:110] + ("..." if len(p["summary"]) > 110 else "")))
        if p["comment"]:
            lines.append("       first comment: {}".format(p["comment"][:110]))
    for x in by_hand:
        lines.append("  by hand  " + x)
    if not g.user and any(p.get("time") for p in todo):
        ids = sorted({str(x.get("createdBy") or dct(x.get("user")).get("id") or "") for x in have} - {""})
        ids = [i for i in ids if re.fullmatch(r"[A-Za-z0-9]{10,40}", i)][:3]
        lines.append("GHL_USER_ID is not set, so posts with an approved time go in as drafts. " + (
            "Posts already in Social Planner were made by the user id {}. If one is the builder's own, save it with "
            "ghl_social.py save-user-id <id> (never by opening .env), then run this again.".format(" or ".join(ids)) if ids else
            "To find the builder's user id: make one draft by hand in Social Planner, then run this preview again "
            "(references/ghl-setup.md, section 5)."))
    if not todo:
        pages = rebuild_pages(Path(a.week_file).resolve().parent.parent, sorted({k[:-6] if k.endswith("-story") else k for k in made})) if a.yes else []
        return finish(lines + ["Nothing to change: every post of the week is already in Social Planner."] + pages,
                      "Open Social Planner and check the week's posts there.")
    if not a.yes:
        return finish(lines + ["Nothing was changed. Nothing is ever published by this script: posts go in as drafts or at the approved times."],
                      "Show the builder this plan. On their go-ahead run: ghl_social.py schedule {} --yes".format(a.week_file))

    def save():
        write_json(record_path, {"week": week, "posts": made, "media": uploaded})
    created = []
    n_up = sum(len(p["images"]) for p in todo)
    up_i = 0
    for i, p in enumerate(todo, 1):
        media, urls = [], []
        for img, alt in p["images"]:
            raw = img.read_bytes()
            key = hashlib.sha256(img.name.encode("utf-8") + b"\0" + raw).hexdigest()[:24]
            url = uploaded.get(key)
            up_i += 1
            if not url:
                print("  uploading {} of {}: {}".format(up_i, n_up, img.name), flush=True)
                up = g.call("media_upload", upload=(img.name, raw, MEDIA_TYPES[img.suffix.lower()]))
                url = str(up.get("url") or "")
                if not url.startswith("https://"):
                    raise Stop("GoHighLevel took {} but gave back no web address for it.".format(img.name),
                               "Run the same command again. " + RUN_AGAIN)
                uploaded[key] = url
                save()
                g.done.append("uploaded " + img.name)
            urls.append(url)
            media.append({"url": url, "type": MEDIA_TYPES[img.suffix.lower()], "altText": alt})
        body = {"type": p["type"], "accountIds": [p["account"]], "media": media, "status": p["status"]}
        if p["type"] == "post":
            body["summary"] = p["summary"]
        body[p["platform"] + "PostDetails"] = {"type": p["type"]}
        if p["comment"]:
            body["followUpComment"] = p["comment"]
        if p["status"] == "scheduled":
            body["scheduleDate"] = p["iso"]
            body["userId"] = g.user
        try:
            got = g.call("post_create", body)   # never sent twice: on any doubt, Social Planner is read first
            post = dct(dct(got.get("results")).get("post"))
        except Stop as e:
            if not isinstance(e, Doubt) and "(429)" not in e.msg:
                raise
            found = [x for x in listed_posts(g, accts, rec) if same_post(x, p, urls)]
            if not found:
                raise Stop("GoHighLevel did not make {}, or did not say so, and it is not in Social Planner. It was not sent again.".format(p["key"]),
                           "Wait a minute, then run the same command again. " + RUN_AGAIN)
            post = found[0]
        made[p["key"]] = {"ghl_id": post.get("_id") or post.get("id"), "status": p["status"], "type": p["type"],
                          "at": now.strftime("%Y-%m-%dT%H:%M:%SZ")}
        save()
        g.done.append("created " + p["key"])
        print("  made {} of {}: {} ({})".format(i, len(todo), p["key"], "scheduled" if p["status"] == "scheduled" else "draft"), flush=True)
        created.append("  made  {} ({})".format(p["key"], "scheduled for " + p["note"] if p["status"] == "scheduled" else "draft: " + p["note"]))
    pages = rebuild_pages(Path(a.week_file).resolve().parent.parent, sorted({k[:-len("-story")] if k.endswith("-story") else k for k in made}))
    there = [x for x in lines if x.startswith("  already there  ")]
    return finish(["Done: {} post{} in Social Planner.".format(len(created), "" if len(created) == 1 else "s")] + created + there +
                  ["  by hand  " + x for x in by_hand] + ["Record: " + str(record_path)] + pages,
                  "Open Social Planner, check each post (images, alt text, caption, time), and post the by-hand items from the app.")


# --- setup --------------------------------------------------------------------------------------------------------

def cmd_setup(a):
    g = GHL(a)
    tags = {str(t.get("name") or "").strip().lower() for t in lst(g.call("tags_get").get("tags")) if isinstance(t, dict)}
    fields = {str(f.get("name") or "").strip().lower() for f in lst(g.call("fields_get", query={"model": "all"}).get("customFields")) if isinstance(f, dict)}
    pipes = [x for x in lst(g.call("pipelines_get", query={"locationId": g.loc}).get("pipelines")) if isinstance(x, dict)]
    new_tags = [t for t in TAGS if t not in tags]
    new_fields = [(n, d) for n, d in FIELDS if n.lower() not in fields]
    pipe = next((x for x in pipes if str(x.get("name") or "").strip().lower() == PIPELINE.lower()), None)
    have_stages = {str(s.get("name") or "").strip().lower() for s in lst(dct(pipe).get("stages")) if isinstance(s, dict)}
    missing_stages = [s for s in STAGES if s.lower() not in have_stages] if pipe else []
    lines = ["Tags: " + ("all {} there".format(len(TAGS)) if not new_tags else "add " + ", ".join(new_tags)),
             "Contact fields: " + ("all {} there".format(len(FIELDS)) if not new_fields else "add " + ", ".join("{} ({})".format(n, d.lower()) for n, d in new_fields)),
             "Pipeline: " + ("add \"{}\" with stages {}".format(PIPELINE, ", ".join(STAGES)) if not pipe else "\"{}\" is there".format(PIPELINE))]
    hand = []
    if missing_stages:
        hand = ["BY HAND: the pipeline \"{}\" is missing the stage{} {}. Add {} in GoHighLevel: Opportunities, then Pipelines, then edit "
                "\"{}\". This script never changes an existing pipeline, because a change through the API replaces all of its stages.".format(
                    PIPELINE, "" if len(missing_stages) == 1 else "s", ", ".join(missing_stages), "it" if len(missing_stages) == 1 else "them", PIPELINE)]
    if not new_tags and not new_fields and pipe:
        return finish(lines + hand + ["Nothing to change."],
                      "Add the missing stages by hand, then tell your assistant." if hand else
                      "Point the Decision Machine follow-up at the \"{}\" pipeline and the ig-lead and fb-lead tags.".format(PIPELINE))
    if not a.yes:
        return finish(lines + hand + ["Nothing was changed. Nothing is ever updated or deleted: only what is missing is created."],
                      "Show the builder this plan. On their go-ahead run: ghl_social.py setup --yes")
    for t in new_tags:
        try:
            g.call("tag_create", {"name": t})
        except Stop as e:
            if not (isinstance(getattr(e, "body", None), dict) and (e.body.get("meta") or {}).get("existingId")):
                raise
        g.done.append("tag " + t)
    for n, d in new_fields:
        g.call("field_create", {"name": n, "dataType": d, "model": "contact"})
        g.done.append("field " + n)
    if not pipe:
        g.call("pipeline_create", {"name": PIPELINE, "locationId": g.loc,
                                   "stages": [{"name": s, "position": i} for i, s in enumerate(STAGES, 1)]})
        g.done.append("pipeline " + PIPELINE)
    return finish(["Done: " + ", ".join(g.done) + "."] + hand,
                  "Point the Decision Machine follow-up at the \"{}\" pipeline and the ig-lead and fb-lead tags.".format(PIPELINE))


# --- keyword (comment-to-DM texts) --------------------------------------------------------------------------------

def keyword_values(path):
    safe_input(path, "The post file")
    p, problem = social_check.load(path)
    if problem:
        raise Stop("{}: {}. Nothing was sent.".format(path, "no such post file" if problem == "missing" else problem),
                   "Give the keyword post's file: ghl_social.py keyword social/posts/<id>.json")
    if p.get("platform") != "instagram":
        raise Stop("This post is for {}. Comment-keyword offers are for Instagram only, never on Facebook. Nothing was sent.".format(
            str(p.get("platform")).capitalize() if p.get("platform") else "no platform"), "Offer the resource on Facebook with a link in the first comment instead.")
    k = p.get("keyword")
    if not isinstance(k, dict):
        raise Stop("This post has no keyword offer. Nothing was sent.", "Write the keyword part of the post first (todays-post.md), then check it.")
    fix, look = [], []
    social_check.check_post(p, Path(path).name, fix, look)
    if fix:
        raise Stop("The post fails the checker ({}: {}). Nothing was sent.".format(fix[0][0], fix[0][1]),
                   "Fix the post and run social_check.py post on it, then run this again.")
    replies = []
    for r in k.get("comment_replies") or []:
        r = str(r).strip()
        if r and r.lower() not in [x.lower() for x in replies]:
            replies.append(r)
    if len(replies) < 3:
        raise Stop("The post has {} different public comment replies, and the workflow needs three so the answers do not all read the same. "
                   "Nothing was sent.".format(len(replies)), "Write three different short public replies in the post's keyword part, then run again.")
    word = str(k.get("word") or "").strip()
    slug = re.sub(r"[^a-z0-9]+", "_", word.lower()).strip("_")[:30]
    if not slug:
        raise Stop("The keyword needs at least one plain letter or number to name its custom values. Nothing was sent.",
                   "Pick a short keyword of plain letters, like GUIDE, in the post's keyword part, then run again.")
    prefix = "br_social_{}_".format(slug)
    values = {prefix + "keyword": word, prefix + "resource_name": str(k.get("resource")).strip(),
              prefix + "first_dm": social_check.auto_first_dm(k.get("first_dm")), prefix + "resource_dm": str(k.get("resource_dm")).strip(),
              prefix + "button": str(k.get("button") or BUTTON).strip()[:20]}
    for i, r in enumerate(replies[:3], 1):
        values[prefix + "comment_reply_{}".format(i)] = r
    return prefix, values


def approved_keyword(post_path):
    """With --yes: the latest approved week (social/weeks/) that lists this post, and the post unchanged since the
    builder's go-ahead (the same fingerprint schedule checks). Stops otherwise, before anything is read or written."""
    f = Path(post_path).resolve()
    social = f.parent.parent
    weeks = []
    for w in sorted((social / "weeks").glob("*.json")):
        try:
            rec = json.loads(w.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError, UnicodeDecodeError):
            continue
        appr = rec.get("approved") if isinstance(rec, dict) else None
        if not (isinstance(appr, dict) and str(appr.get("words") or "").strip() and appr.get("date")):
            continue
        for it in lst(rec.get("posts")):
            if isinstance(it, dict) and isinstance(it.get("file"), str) and (social / it["file"]).resolve() == f:
                weeks.append((str(rec.get("week") or w.stem), it))
    if not weeks:
        raise Stop("{} is not in a week the builder approved, and GoHighLevel sends these texts automatically to everyone who "
                   "comments. Nothing was sent.".format(f.name),
                   "Show the builder the week's posts. On their go-ahead, record it: social_log.py approve-week --week <week> "
                   "--posts ... --words-file FILE, then run this again.")
    week, it = weeks[-1]
    p, _ = social_check.load(str(f))
    if not it.get("fingerprint") or social_check.fingerprint(p, social) != it["fingerprint"]:
        raise Stop("{} changed after the builder's go-ahead: its words or images are not what they approved. Nothing was sent.".format(
            str(p.get("id") or f.stem)), reapprove(week))


def keyword_record(post_path, prefix):
    """social/ghl/keyword-<keyword>.json: this keyword's texts are in GoHighLevel for this post, so the today page says the
    workflow sends the first DM and never asks for one by hand."""
    f = Path(post_path).resolve()
    p, _ = social_check.load(str(f))
    slug = prefix[len("br_social_"):-1]
    write_json(f.parent.parent / "ghl" / "keyword-{}.json".format(slug),
               {"post": str((p or {}).get("id") or f.stem), "keyword": str(((p or {}).get("keyword") or {}).get("word") or ""),
                "values": prefix, "written": dt.date.today().isoformat()})


def social_dir(post_path):
    return Path(post_path).resolve().parent.parent


def keyword_values_id(post_path):
    p, _ = social_check.load(str(post_path))
    return str((p or {}).get("id") or Path(post_path).stem)


def cmd_keyword(a):
    prefix, values = keyword_values(a.post)
    if a.yes:
        approved_keyword(a.post)
    g = GHL(a)
    have = {str(x.get("name") or ""): x for x in lst(g.call("values_get").get("customValues")) if isinstance(x, dict)}
    create = [k for k in sorted(values) if k not in have]
    update = [k for k in sorted(values) if k in have and str(have[k].get("value") or "") != values[k]]
    lines = ["Custom values for this keyword's comment-to-DM workflow ({}...): add {}, change {}, leave {} as they are.".format(
        prefix, len(create), len(update), len(values) - len(create) - len(update))]
    for k in create + update:
        lines.append("  {}  {}: {}".format("add   " if k in create else "change", k, values[k][:110]))
    if update:
        lines.append("  A workflow already built for this keyword sends the changed texts from then on. Other keywords' values are not touched.")
    lines += [""] + workflow(prefix)
    if not create and not update:
        pages = []
        if a.yes:
            keyword_record(a.post, prefix)
            pages = rebuild_pages(social_dir(a.post), [str(keyword_values_id(a.post))])
        return finish(lines + ["", "Nothing to change."] + pages, "Build or check the workflow in GoHighLevel by hand, using the steps above.")
    if not a.yes:
        return finish(lines + ["", "Nothing was changed. No message is sent by this script: the texts sit in custom values until the workflow uses them."],
                      "Show the builder this plan. On their go-ahead run: ghl_social.py keyword {} --yes".format(a.post))
    for k in create:
        g.call("value_create", {"name": k, "value": values[k]})
        g.done.append(k)
    for k in update:
        g.call("value_update", {"name": have[k].get("name") or k, "value": values[k]}, item=str(have[k].get("id")))
        g.done.append(k)
    keyword_record(a.post, prefix)
    pages = rebuild_pages(social_dir(a.post), [str(keyword_values_id(a.post))])
    return finish(["Done: {} custom value{} written.".format(len(g.done), "" if len(g.done) == 1 else "s")] + workflow(prefix) + pages,
                  "Build the workflow in GoHighLevel by hand with the steps above, then ask a friend or family member to test it.")


# --- save-user-id -------------------------------------------------------------------------------------------------

def cmd_save_user_id(a):
    """Writes GHL_USER_ID=<id> into .env without reading any other line aloud: replaces that one line (or adds it)
    through a temporary file beside it. Prints only "Saved GHL_USER_ID"."""
    uid = (a.id or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9]{10,40}", uid):
        raise Stop("That does not look like a GoHighLevel user id (10 to 40 letters and digits). Nothing was saved.",
                   "Copy the user id again (references/ghl-setup.md, section 5), then run: ghl_social.py save-user-id <id>")
    path = Path(a.env)
    if path.is_symlink():   # write through the link to the real file, so the link stays a link
        path = path.resolve()
    if not path.is_file():
        raise Stop("No .env file at {}. Nothing was saved.".format(path),
                   "Save the GoHighLevel key first with the Key Ring (\"Add my GoHighLevel key\"), then run this again.")
    old = path.read_bytes()
    lines = old.splitlines(True)
    pat = re.compile(rb"^(\xef\xbb\xbf)?[ \t]*(?:export[ \t]+)?GHL_USER_ID[ \t]*=")
    new, found = [], False
    for line in lines:
        m = pat.match(line)
        if m:
            end = line[len(line.rstrip(b"\r\n")):] or b"\n"
            new.append((m.group(1) or b"") + b"GHL_USER_ID=" + uid.encode("ascii") + end)
            found = True
        else:
            new.append(line)
    if not found:
        nl = b"\r\n" if b"\r\n" in old else b"\n"
        if new and not new[-1].endswith(b"\n"):
            new[-1] += nl
        new.append(b"GHL_USER_ID=" + uid.encode("ascii") + nl)
    fd, tmp = tempfile.mkstemp(dir=str(path.resolve().parent), prefix=".env.", suffix=".part")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(b"".join(new))
        try:
            os.chmod(tmp, path.stat().st_mode & 0o777)
        except OSError:
            pass
        os.replace(tmp, str(path))
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    return finish(["Saved GHL_USER_ID"], "Run the same Schedule preview again: posts with an approved time can now be scheduled at it.")


# --- results ------------------------------------------------------------------------------------------------------

def a_number(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 else None


def cmd_results(a):
    m = re.fullmatch(r"(\d{4})-W(\d{2})", a.week or "")
    try:
        monday = dt.datetime.strptime(a.week + "-1", "%G-W%V-%u").date() if m else None
    except ValueError:
        monday = None
    if not monday or monday.isocalendar()[:2] != (int(m.group(1)), int(m.group(2))):
        raise Stop("--week must be a week that exists, like 2026-W50. Nothing was read.", "Run: ghl_social.py results --week 2026-W50")
    sunday = monday + dt.timedelta(days=6)
    out = Path(a.out or "social/ghl/results-{}.json".format(a.week))
    if out.is_dir() or any(x.exists() and not x.is_dir() for x in out.parents):
        raise Stop("--out {} is a folder, or sits inside a file. Nothing was read.".format(out),
                   "Give a file name ending in .json, usually social/ghl/results-{}.json, or leave --out off.".format(a.week))
    # the builder's own week: Monday 00:00 to Sunday 23:59 on this computer's clock, sent as UTC
    start = dt.datetime.combine(monday, dt.time.min).astimezone().astimezone(dt.timezone.utc)
    stop = dt.datetime.combine(sunday, dt.time(23, 59, 59, 999000)).astimezone().astimezone(dt.timezone.utc)
    g = GHL(a)
    accts = platform_accounts(g, a.account)
    if not accts:
        raise Stop("No working Instagram or Facebook account is connected in Social Planner, so there is nothing to read.",
                   "Connect the accounts in GoHighLevel (references/ghl-setup.md), or type the week's numbers instead.")
    r = dct(g.call("statistics", {"profileIds": [x["id"] for x in accts.values()],
                                  "currentRange": {"startDate": start.strftime("%Y-%m-%dT%H:%M:%S.") + "{:03d}Z".format(start.microsecond // 1000),
                                                   "endDate": stop.strftime("%Y-%m-%dT%H:%M:%S.") + "{:03d}Z".format(stop.microsecond // 1000)}},
                   query={"locationId": g.loc}).get("results"))
    metrics = {}
    posts = a_number(dct(r.get("totals")).get("posts"))
    reach = a_number(dct(dct(r.get("breakdowns")).get("reach")).get("total"))
    eng = dct(dct(r.get("breakdowns")).get("engagement"))
    shares = [a_number((eng.get(p) or {}).get("shares")) for p in accts if isinstance(eng.get(p), dict)]
    if posts is not None:
        metrics["posts"] = int(posts)
    if reach is not None:
        metrics["reach"] = int(reach)
    if shares and None not in shares:
        metrics["shares"] = int(sum(shares))
    not_read = [k for k in SCORECARD_KEYS if k not in metrics]
    try:
        write_json(out, {"source": "GoHighLevel", "week": a.week, "from": monday.isoformat(), "to": sunday.isoformat(),
                         "accounts": sorted(accts), "metrics": metrics, "not_read": not_read,
                         "note": "posts counts every post on the connected accounts that week, made with this tool or not"})
    except OSError as e:
        raise Stop("Could not write {} ({}). Nothing in GoHighLevel was changed.".format(out, e.strerror or type(e).__name__),
                   "Give a file name in a folder you can write to, usually social/ghl/results-{}.json.".format(a.week))
    lines = ["Read from GoHighLevel for {} ({} to {}), {}: ".format(a.week, monday, sunday, " and ".join(k.title() for k in sorted(accts))) +
             (", ".join("{} {}".format(k, v) for k, v in metrics.items()) or "no numbers"),
             "Posts counts every post on these accounts that week, including any not made with the Social Engine.",
             "Not read (GoHighLevel does not return these): " + ", ".join(not_read) + ". The builder types them.",
             "Follower count is not written: it is never a goal here.", "Written: {}. Nothing in GoHighLevel was changed.".format(out)]
    if dt.date.today() < sunday:
        lines.insert(1, "This week is not over yet (it ends {}), so these numbers are partial. Read it again after {} for the "
                        "real week.".format(sunday, sunday))
    return finish(lines, "Type the numbers not read in social/manual/{w}.json, then run: social_scorecard.py week --week {w} --ghl {o} "
                         "--manual social/manual/{w}.json".format(w=a.week, o=out))


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("save-user-id")
    s.add_argument("id")
    s.add_argument("--env", default=".env")
    s.add_argument("--pause", type=float, default=1.0, help=argparse.SUPPRESS)
    for name in ("schedule", "setup", "keyword", "results"):
        s = sub.add_parser(name)
        if name == "schedule":
            s.add_argument("week_file")
        if name == "keyword":
            s.add_argument("post")
        if name == "results":
            s.add_argument("--week")
            s.add_argument("--out")
        else:
            s.add_argument("--yes", action="store_true", help="the builder has seen the plan and said go ahead")
        if name in ("schedule", "results"):
            s.add_argument("--account", action="append", help="the Social Planner account's name or id, when more than one is connected")
        s.add_argument("--env", default=".env")
        s.add_argument("--pause", type=float, default=1.0, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if not a.cmd:
        return finish(["Usage: ghl_social.py schedule WEEK.json | setup | keyword POST.json | results --week YYYY-Www | save-user-id ID (see --help)"],
                      "Run: python3 ghl_social.py --help", 2)
    try:
        return {"schedule": cmd_schedule, "setup": cmd_setup, "keyword": cmd_keyword, "results": cmd_results,
                "save-user-id": cmd_save_user_id}[a.cmd](a)
    except Stop as e:
        lines = ["STOPPED: " + e.msg]
        if DONE:
            lines.append("Done before the stop: " + ", ".join(DONE) + "." + ("" if RUN_AGAIN in e.nxt else " " + RUN_AGAIN))
        return finish(lines, e.nxt, 2)
    except KeyboardInterrupt:
        return finish(["STOPPED: stopped by hand."] + (["Done before the stop: " + ", ".join(DONE) + ". " + RUN_AGAIN] if DONE else []),
                      "Run the same command again when ready.", 2)
    except Exception as e:  # noqa: BLE001  (a plain stop, never a traceback: a traceback could show the key)
        return finish(["STOPPED: something unexpected went wrong ({}).".format(type(e).__name__)] +
                      (["Done before the stop: " + ", ".join(DONE) + ". " + RUN_AGAIN] if DONE else []),
                      "Run the same command again. If it happens again, show this message to AI Momentum Studio support.", 2)


if __name__ == "__main__":
    sys.exit(main())
