#!/usr/bin/env python3
"""Social Engine log: the builder's own record of posts, the value-to-offer rotation, the comment-keyword count, DMs and
leads, winners, the weekly go-ahead, and the Studio File lines.

Local only. It never contacts Instagram, Facebook or GoHighLevel and never sends anything. It stores only what the builder
tells it: the posts they published, the people who wrote to them (a handle or first name, what they said, what the builder
answered), and their settings. The builder does every action on Instagram and Facebook by hand.

Run from the folder that holds the Studio File. The log is social/log.json unless --log says otherwise; only init
creates it, and every other command refuses when it is missing.

  social_log.py init --platforms instagram,facebook --posts-per-week 3 --pillars "A" "B" "C"
                     [--offer-every 10] [--reel-style on-camera|voice-over|hands-and-screen|text-on-video|none]
                     [--daily-minutes 20] [--scorecard-day Friday] [--ghl yes|no] [--bio-link URL] [--profile-date YYYY-MM-DD]
                     [--volume-mode on|off]
      creates the log, or changes the settings given (posts are kept). 3 or 4 pillars, held 90 days.
  social_log.py post --id 2026-12-08-ig --platform instagram --kind value|offer --format carousel --pillar "A"
                     [--url LINK] [--keyword] [--date YYYY-MM-DD]          a post the builder published
  social_log.py next-kind                       value or offer, from the rotation (offer about one in ten)
  social_log.py keyword-ok                      yes or no: may the next Instagram post ask for a comment keyword?
  social_log.py dm add --platform ig|fb --who-file social/inbox/who.txt --situation S --said-file social/inbox/msg.txt [--at ISO]
      situations: price how info not-now praise no ready hostile ("hostile" is not counted as a lead). "no" is final: the person is kept from every later message, on
      every platform and in any spelling, after one closing line. If they write first again, record it with dm said.
  social_log.py dm said ID --said-file social/inbox/msg.txt [--situation S] [--at ISO]   they wrote again (after a no: their initiative)
  social_log.py dm reply ID --text-file social/inbox/reply.txt [--at ISO]   the builder answered (by hand)
  social_log.py dm stage ID new|talking|resource-sent|call-booked|client|no [--date YYYY-MM-DD]
  social_log.py dm close-lines [--plain]        the three closing lines: the only reply after a final no (--plain: no numbers)
  social_log.py dm forget ID                    removes that person's conversations and name from the log, on request, and
      blanks their words in social/replies/, social/inbox/ and social/groups/; after a final no only a one-way key (a
      salted hash of the name), the platform and the date stay, so the no still holds. A forgotten id is never reused.
  social_log.py dm prune [--older-than 180]     blanks the words of conversations quiet for that many days, in the log
                                                and in their social/replies/ and social/inbox/ files
  social_log.py due [--now ISO] [--all]         messages waiting for the builder's reply (reply within 24 hours): the
                                                last 14 days, and one line counting older ones (--all lists them too)
  social_log.py winner --id ID --why-file social/inbox/why.txt [--replace]   copies social/posts/ID.json (a logged post) into social/winners/
  social_log.py winners                         the saved winners, for the next drafts
  social_log.py approve-week --week 2026-W50 --posts ID ... --words-file social/inbox/go-ahead.txt
                     [--times ID=2026-12-09T09:30 ...] [--replace]   writes social/weeks/2026-W50.json
  social_log.py file-lines [--file STUDIO_FILE.md] [--status complete|provisional] [--outputs "..."]
      prints the §14 Social lines, the §19 Content series line and a §8 row to paste. It never edits the Studio File.

Words someone wrote never go inside a shell command, where the shell would change a "$500" or run a "$(...)" in them:
the assistant writes them to a file with its file-writing tool and passes --said-file, --text-file, --who-file,
--words-file or --why-file (each replaces --said, --text, --who, --words or --why; "-" reads standard input; giving
both is refused). The same limits apply either way. A words file must be inside the working folder (usually
social/inbox/), never .env or a file named like a key or secret, and hold plain text (no NUL or other control
characters). An inline --who takes only letters, digits, spaces and . @ ' -.

init also writes social/.gitignore (log.json, inbox/, replies/ and groups/), since they hold other people's words.
The posts list keeps the shape social_check.py reads: {"posts": [{"id", "date", "platform", "kind", "keyword"}]}.
Every command prints exactly one NEXT line. Exit 0 when done, 2 when refused (nothing is written then). Each write
goes to a temporary file and is renamed into place, under a lock file (social/log.json.lock), so runs at the same time
never lose an entry; a run that waits more than a few seconds is refused with "try again".
Standard library only.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402  (keeps __pycache__ out of the installed skill folder)
import argparse, datetime as dt, json, os, re, secrets, tempfile, time  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import social_check  # noqa: E402
    for _name in ("SITUATIONS", "FORMATS", "HIDDEN", "who_key", "no_people", "no_for", "name_hash", "after_no", "close_lines"):
        getattr(social_check, _name)
except (ImportError, AttributeError):
    print("REFUSED: {} needs the current social_check.py in the same folder ({}); it is missing or out of date.".format(
        Path(__file__).name, Path(__file__).resolve().parent))
    print("NEXT: Save social_check.py from the Social Engine's scripts beside {} (replace any older copy), then run the command again.".format(Path(__file__).name))
    sys.exit(2)

SCHEMA = "studio-social/1"
DEFAULT = "social/log.json"
PLATFORM = {"instagram": "instagram", "ig": "instagram", "facebook": "facebook", "fb": "facebook"}
SITUATIONS = social_check.SITUATIONS
STAGES = ("new", "talking", "resource-sent", "call-booked", "client", "no")
REEL_STYLES = ("on-camera", "voice-over", "hands-and-screen", "text-on-video", "none")
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
FORMATS = social_check.FORMATS
DUE_DAYS = 14     # due lists conversations whose last message is this recent; --all lists every one
DUE_HOURS = 20    # listed as "reply now" from here; the habit is a reply within 24 hours
PILLAR_DAYS = 90
TEXT_MAX = 2000   # characters kept from one message: enough for any DM, never a pasted book
WHO_MAX = 80
WHO_SAFE = re.compile(r"[\w .@'-]{1,80}")   # what an inline --who may hold; any other name goes in --who-file
FILE_MAX = 200000  # bytes read from a --*-file before the limits below apply
PRUNE_DAYS = 180
LOCK_WAIT = 10    # seconds a write waits for another update to finish
# The Studio File labels, exactly as the template writes them (§14 and §19).
LABELS = {
    "engine": "- **Social engine** (platforms · pillars · cadence and formats · profile rebuilt date · bio link):",
    "routine": "- **Social routine** (daily minutes · story bank · calendar · log file · scorecard day · GoHighLevel connected):",
    "weeks": "- **Social last 4 weeks** (posts · saves and shares · profile visits · DMs started · sign-ups · calls · best pillar and format):",
    "series": "- **Content series** (pillars · cadence · platform · volume mode on/off):",
}


class Refused(Exception):
    def __init__(self, msg, nxt=None):
        super().__init__(msg)
        self.nxt = nxt


def refuse(msg, nxt=None):
    """Stop with a plain reason. nxt replaces the usual "Fix that, then run the command again." when there is nothing
    to fix (a final no)."""
    raise Refused(msg, nxt)


def no_more(d):
    return ("Send nothing more to {}. If they write first, record it with: social_log.py dm said {} --situation S "
            "--said-file FILE. Nothing was written.".format(d["who"], d["id"]))


def say(lines, nxt):
    for x in lines:
        print(x)
    print("NEXT: " + nxt)
    return 0


def a_date(s, what="--date"):
    try:
        return dt.date.fromisoformat(str(s).strip())
    except (TypeError, ValueError):
        refuse("{} must be a real date as year-month-day, like 2026-12-08 (got {!r}).".format(what, s))


def a_time(s, what="--at"):
    try:
        t = dt.datetime.fromisoformat(str(s).strip())
    except (TypeError, ValueError):
        refuse("{} must be a date and time like 2026-12-08T09:30 (got {!r}).".format(what, s))
    return t.replace(tzinfo=None, second=0, microsecond=0)


def today(a):
    return a_date(a.date) if getattr(a, "date", None) else dt.date.today()


def now(a, key="at"):
    v = getattr(a, key, None)
    return a_time(v, "--" + key) if v else dt.datetime.now().replace(second=0, microsecond=0)


def load(path, init=False):
    p = Path(path)
    if not p.exists():
        refuse("No log at {}. Create it once with: social_log.py init --platforms instagram --posts-per-week 3 "
               "--pillars \"...\" \"...\" \"...\"".format(path))
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
    except (ValueError, UnicodeDecodeError, OSError, RecursionError) as e:
        refuse("{} cannot be read as JSON ({}). Restore it from a backup or fix it by hand.".format(path, str(e).split(":")[0]))
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        refuse("{} is not a Social Engine log.".format(path))
    for k in ("posts", "dms", "suppressed"):
        data.setdefault(k, [])
    if init:
        data.setdefault("settings", {})
    problem = check_shape(data)
    if problem:
        refuse("{}: {}. Fix that entry by hand (or restore a backup), then run the command again.".format(path, problem))
    return data


def check_shape(data):
    """The first thing in a hand-edited log the commands cannot read, in plain words, or None."""
    st = data.get("settings")
    if not isinstance(st, dict):
        return "the settings are missing (run social_log.py init --platforms ... --pillars ... to set them; posts are kept)"
    for key, kind, lo, hi in (("offer_every", int, 2, 30), ("posts_per_week", int, 1, 14), ("daily_minutes", int, 5, 240)):
        v = st.get(key)
        if v is not None and (not isinstance(v, kind) or isinstance(v, bool) or not lo <= v <= hi):
            return "settings {} must be a whole number from {} to {} (it is {!r})".format(key, lo, hi, v)
    for key in ("platforms", "pillars"):
        v = st.get(key, [])
        if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
            return "settings {} must be a list of names".format(key)
    for key in ("posts", "dms", "suppressed"):
        if not isinstance(data[key], list):
            return "{} must be a list [...]".format(key)
    for n, x in enumerate(data["posts"], 1):
        if not isinstance(x, dict) or not isinstance(x.get("id"), str) or not isinstance(x.get("date"), str):
            return "post {} needs an id and a date written as text".format(n)
    for n, d in enumerate(data["dms"], 1):
        if not isinstance(d, dict) or not all(isinstance(d.get(k), str) for k in ("id", "who", "platform", "stage")):
            return "conversation {} needs an id, who, platform and stage written as text".format(n)
        if not isinstance(d.get("messages"), list) or not isinstance(d.get("stages"), list):
            return "conversation {} ({}) needs messages and stages lists".format(n, d["id"])
        for m in d["messages"]:
            if not isinstance(m, dict) or m.get("from") not in ("them", "builder") or not all(isinstance(m.get(k), str) for k in ("at", "text")):
                return "a message in {} needs from (them or builder), at and text".format(d["id"])
            try:
                dt.datetime.fromisoformat(m["at"])
            except ValueError:
                return "a message in {} has the time {!r}; write it like 2026-12-08T09:30".format(d["id"], m["at"])
        if not all(isinstance(x, dict) and isinstance(x.get("stage"), str) and isinstance(x.get("date"), str) for x in d["stages"]):
            return "a stage in {} needs a stage and a date".format(d["id"])
    return None


def write_json(path, obj):
    """Write a file whole or not at all: a temporary file beside it, then one rename."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(p.parent), prefix="." + p.name + "-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, indent=1, ensure_ascii=False)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, str(p))
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def save(path, data):
    write_json(path, data)


class Lock(object):
    """A lock file beside the log, so two updates at once never lose an entry. Waits up to LOCK_WAIT seconds; a lock
    left behind by a crash (older than a minute) is cleared."""

    def __init__(self, path):
        self.file = str(path) + ".lock"
        self.held = False

    def __enter__(self):
        end = time.time() + LOCK_WAIT
        while True:
            try:
                os.close(os.open(self.file, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                self.held = True
                return self
            except FileNotFoundError:
                return self   # no social/ folder yet: load or init says what to do
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(self.file) > 60:
                        os.remove(self.file)
                        continue
                except OSError:
                    pass
            if time.time() > end:
                refuse("Another update to the log is running. Try again in a moment.")
            time.sleep(0.02)

    def __exit__(self, *exc):
        if self.held:
            try:
                os.remove(self.file)
            except OSError:
                pass
        return False


def platform(v):
    p = PLATFORM.get(str(v or "").strip().lower())
    if not p:
        refuse("--platform is instagram (ig) or facebook (fb), not {!r}.".format(v))
    return p


# --- settings and posts -------------------------------------------------------------------------------------------

def cmd_init(path, a):
    on = today(a)
    p = Path(path)
    data = load(path, init=True) if p.exists() else {"schema": SCHEMA, "created": on.isoformat(), "settings": {"offer_every": 10, "volume_mode": "off"},
                                                     "posts": [], "dms": [], "suppressed": []}
    salt(data)
    st = data.setdefault("settings", {})
    if a.platforms:
        names = [x for x in re.split(r"[,\s]+", a.platforms.lower()) if x]
        names = ["instagram", "facebook"] if names == ["both"] else names
        st["platforms"] = sorted({platform(x) for x in names}, key=["instagram", "facebook"].index)
    if a.pillars:
        pillars = [x.strip() for x in a.pillars if x.strip()]
        if not 3 <= len(pillars) <= 4 or len({x.lower() for x in pillars}) != len(pillars):
            refuse("Give 3 or 4 different pillars (got {}).".format(len(pillars)))
        if [x.lower() for x in pillars] != [x.lower() for x in st.get("pillars", [])]:
            st["pillars"], st["pillars_from"] = pillars, on.isoformat()
            st["pillars_until"] = (on + dt.timedelta(days=PILLAR_DAYS)).isoformat()
    if a.posts_per_week is not None:
        st["posts_per_week"] = a.posts_per_week
    if a.offer_every is not None:
        if not 2 <= a.offer_every <= 30:
            refuse("--offer-every is how many posts per offer post, 2 to 30 (about 10 keeps people listening).")
        st["offer_every"] = a.offer_every
    for key in ("reel_style", "ghl", "bio_link", "volume_mode"):
        if getattr(a, key) is not None:
            st[key] = getattr(a, key)
    if a.daily_minutes is not None:
        if not 5 <= a.daily_minutes <= 240:
            refuse("--daily-minutes is the minutes a day the builder gives this, 5 to 240.")
        st["daily_minutes"] = a.daily_minutes
    if a.scorecard_day:
        day = a.scorecard_day.strip().capitalize()
        if day not in DAYS:
            refuse("--scorecard-day is a day of the week, like Friday.")
        st["scorecard_day"] = day
    if a.profile_date:
        st["profile_date"] = a_date(a.profile_date, "--profile-date").isoformat()
    if not st.get("platforms") or not st.get("pillars"):
        refuse("A new log needs --platforms and --pillars (3 or 4).")
    st.setdefault("posts_per_week", 3)
    st.setdefault("offer_every", 10)
    save(path, data)
    ignore = Path(path).parent / ".gitignore"   # these hold other people's words: never in git
    text = ignore.read_text(encoding="utf-8", errors="replace") if ignore.exists() else ""
    add = [x for x in (Path(path).name, "inbox/", "replies/", "groups/") if x not in [y.strip() for y in text.splitlines()]]
    if add:
        with open(str(ignore), "a", encoding="utf-8") as fh:
            fh.write(("\n" if text and not text.endswith("\n") else "") + "\n".join(add) + "\n")
    return say(["Log ready: {}.".format(path),
                "Platforms: {}. Posts a week: {}. Offer post about one in {}.".format(" and ".join(x.capitalize() for x in st["platforms"]),
                                                                                       st["posts_per_week"], st["offer_every"]),
                "Pillars until {}: {}.".format(st["pillars_until"], "; ".join(st["pillars"]))],
               "Draft the first post (Today's post), then log it here once it is live: social_log.py post --id ...")


def match_pillar(st, name):
    for p in st.get("pillars", []):
        if p.lower() == str(name or "").strip().lower():
            return p
    refuse("--pillar must be one of the pillars: {}. To change them, run init with --pillars.".format("; ".join(st.get("pillars", []))))


def cmd_post(path, a, data):
    st = data["settings"]
    plat = platform(a.platform)
    if plat not in st.get("platforms", []):
        refuse("{} is not one of your platforms ({}). Add it first: social_log.py init --platforms {}".format(
            plat.capitalize(), " and ".join(x.capitalize() for x in st.get("platforms", [])) or "none set",
            ",".join(st.get("platforms", []) + [plat])))
    if not re.fullmatch(r"[\w.-]{1,80}", a.id or "") or ".." in a.id:
        refuse("--id is the post's name, like 2026-12-08-ig (letters, digits, dots and dashes).")
    if any(p["id"] == a.id for p in data["posts"]):
        refuse("{} is already in the log.".format(a.id))
    if a.kind not in social_check.KINDS:
        refuse("--kind is value or offer.")
    if a.format not in FORMATS:
        refuse("--format is one of: {}.".format(", ".join(FORMATS)))
    if a.keyword and plat == "facebook":
        refuse("A comment-keyword ask is never used on Facebook, so it is not logged as one. Log the post without --keyword.")
    on = today(a)
    entry = {"id": a.id, "date": on.isoformat(), "platform": plat, "kind": a.kind, "keyword": bool(a.keyword),
             "format": a.format, "pillar": match_pillar(st, a.pillar)}
    if a.url:
        entry["url"] = a.url.strip()
    lines = []
    if a.keyword:
        recent = [p for p in ig_posts(data)][-3:]
        if any(p.get("keyword") for p in recent):
            lines.append("WARNING: another keyword post is within the last three Instagram posts. Make the next three plain value posts.")
    data["posts"].append(entry)
    save(path, data)
    if st.get("pillars_until") and on.isoformat() > st["pillars_until"]:
        lines.append("Your 90 days on these pillars ended {}. Review them at the next weekly loop.".format(st["pillars_until"]))
    lines.insert(0, "Logged {}: {} {} {} on {}, pillar {}.".format(a.id, entry["platform"].capitalize(), entry["kind"], entry["format"],
                                                                   entry["date"], entry["pillar"]))
    return say(lines, "Reply to comments within the hour when you can, and to every message within 24 hours. Check Message Requests too.")


def ig_posts(data):
    return [p for p in sorted(data["posts"], key=lambda p: (str(p.get("date")), str(p.get("id")))) if p.get("platform") == "instagram"]


def cmd_next_kind(path, a, data):
    every = data["settings"].get("offer_every", 10)
    posts = sorted(data["posts"], key=lambda p: (str(p.get("date")), str(p.get("id"))))
    since = 0
    for p in reversed(posts):
        if p.get("kind") == "offer":
            break
        since += 1
    if since >= every - 1:
        return say(["offer", "{} value posts since the last offer; the rotation is about one offer in {}.".format(since, every)],
                   "Make the next post an offer post: one clear invitation to the next step, in plain words.")
    return say(["value", "{} value post{} since the last offer; an offer comes after {}.".format(since, "" if since == 1 else "s", every - 1)],
               "Make the next post a value post from the calendar's pillar.")


def cmd_keyword_ok(path, a, data):
    recent = ig_posts(data)[-3:]
    near = [p["id"] for p in recent if p.get("keyword")]
    if near:
        return say(["no", "{} asked for a comment keyword within the last three Instagram posts; at most one in any four in a row.".format(near[-1])],
                   "Make the next Instagram post a plain value post with no keyword ask.")
    return say(["yes", "None of the last three Instagram posts asked for a comment keyword."],
               "A keyword post needs a real resource from Lead Capture or the builder, and never goes on Facebook.")


# --- DMs and comments ---------------------------------------------------------------------------------------------

def find_dm(data, did):
    for d in data["dms"]:
        if d["id"].lower() == str(did).strip().lower():
            return d
    refuse("No conversation {} in the log. The waiting ones are listed by: social_log.py due".format(did))


def blocked(data, d, nos=None):
    """True while the person holds a final no and has not written first again."""
    return social_check.after_no(data, d, nos) in ("close", "closed")


def said_text(v, what="--said"):
    text = (v or "").strip()
    if not text:
        refuse("Give {0} or {0}-file: their words, as they wrote them.".format(what) if what == "--said" else "Give --text or --text-file, the reply as the builder sent it.")
    if len(text) > TEXT_MAX:
        refuse("{} is {:,} characters; the log keeps up to {:,}. Paste the part that matters.".format(what, len(text), TEXT_MAX))
    return text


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


def words(a, name):
    """The words for --NAME, or from --NAME-file (a UTF-8 text file inside this folder, or "-" for standard input): the
    file form keeps words someone wrote out of the shell. Giving both is refused. None when neither is given."""
    inline, f = getattr(a, name, None), getattr(a, name + "_file", None)
    if f is None:
        return inline
    if inline is not None:
        refuse("Give --{0} or --{0}-file, not both.".format(name))
    why = None if f == "-" else unsafe_file(f)
    if why:
        refuse("--{}-file {} {}. A words file is read only from inside this folder, never .env or a key file. Nothing was "
               "written.".format(name, f, why), "Write the words to a file in social/inbox/ with your file-writing tool, "
               "then pass that file.")
    try:
        raw = sys.stdin.buffer.read(FILE_MAX + 1) if f == "-" else Path(f).read_bytes()[:FILE_MAX + 1]
        text = raw.decode("utf-8-sig")
    except (OSError, UnicodeDecodeError):
        refuse("--{}-file {} cannot be read as UTF-8 text. Write the words to that file first.".format(name, f))
    if len(raw) > FILE_MAX:
        refuse("--{}-file {} is over {:,} bytes. Keep the part that matters.".format(name, f, FILE_MAX))
    if CONTROL.search(text):
        refuse("--{}-file {} holds a control character (such as a NUL byte), so it is not plain words. Write the words to "
               "the file again as plain text.".format(name, f))
    return text


def next_id(data):
    nums = [int(m.group(1)) for m in (re.fullmatch(r"D(\d+)", d["id"]) for d in data["dms"]) if m]
    last = data.get("last_dm") if isinstance(data.get("last_dm"), int) else 0   # a forgotten conversation's id is never reused
    return "D{}".format(max(nums + [len(data["dms"]), last]) + 1)


def cmd_dm(path, a, data):
    if a.dm_cmd == "close-lines":
        if getattr(a, "plain", False):  # just the lines, ready to copy
            for x in social_check.close_lines():
                print(x)
            return 0
        return say(["{}. {}".format(n, x) for n, x in enumerate(social_check.close_lines(), 1)] +
                   ["Add their first name after the first words if you like: \"{}\"".format(social_check.close_lines("Pat")[0])],
                   "After a final no, send one of these by hand, then log it: social_log.py dm reply ID --text-file FILE. Nothing else goes to them.")
    if a.dm_cmd == "add":
        if a.situation not in SITUATIONS:
            refuse("--situation is one of: {}.".format(", ".join(SITUATIONS)))
        if a.who is not None and a.who_file is None and not WHO_SAFE.fullmatch(social_check.HIDDEN.sub("", a.who).strip() or "-"):
            refuse("--who takes only letters, digits, spaces and . @ ' -. Write their name to a file and pass --who-file.")
        who = re.sub(r"\s+", " ", social_check.HIDDEN.sub("", words(a, "who") or "")).strip()
        if not social_check.who_key(who) or len(who) > WHO_MAX:
            refuse("Give --who or --who-file: their first name or handle (up to {} characters).".format(WHO_MAX))
        said = said_text(words(a, "said"))
        key = social_check.who_key(who)
        nos = social_check.no_people(data)
        if social_check.no_for(data, who, nos) is not None:
            x = social_check.no_for(data, who, nos)
            d0 = next((d for d in data["dms"] if social_check.who_key(d["who"]) == key and d.get("stage") == "no"), None)
            did = (d0 or {}).get("id") or x.get("dm") or "ID"
            if not any(social_check.who_key(d["who"]) == key for d in data["dms"]) and not x.get("who"):
                refuse("{} said a final no{}, and their conversation was forgotten on request. Nothing more goes to them, on any "
                       "platform. If they wrote to you first, answer them by hand; the log keeps no words of theirs.".format(
                           who, " on " + str(x.get("platform")).capitalize() if x.get("platform") else ""),
                       "Send nothing more to them unless they write first. Nothing was written.")
            refuse("{} said a final no{}{}. Nothing more goes to them, on any platform. If they wrote to you first, "
                   "record it in that conversation: social_log.py dm said {} --situation S --said-file FILE; the log reopens it "
                   "only to answer what they asked.".format(
                       who if not x.get("who") or who == x.get("who") else "{} matches {}, who".format(who, x.get("who")),
                       " on " + str(x.get("platform")).capitalize() if x.get("platform") else "", " ({})".format(did) if did != "ID" else "", did),
                   "Send nothing more to them. If they wrote first, record it with dm said as above. Nothing was written.")
        at = now(a)
        if any(social_check.who_key(d["who"]) == key and d["messages"] and d["messages"][0]["text"] == said
               and d["messages"][0]["at"] == at.isoformat(timespec="minutes") for d in data["dms"]):
            refuse("This message from {} is already logged.".format(who))
        d = {"id": next_id(data), "platform": platform(a.platform), "who": who, "situation": a.situation,
             "stage": "new", "stages": [], "messages": []}
        d["messages"].append({"from": "them", "at": at.isoformat(timespec="minutes"), "text": said, "situation": a.situation})
        d["stages"].append({"stage": "new", "date": at.date().isoformat()})
        data["dms"].append(d)
        data["last_dm"] = int(d["id"][1:])
        lines = ["Logged {} from {} ({}, {}).".format(d["id"], who, d["platform"].capitalize(), a.situation)]
        first = key and who.split(" ")[0]
        near = [x["who"] for k, x in nos.items() if social_check.who_key(str(x.get("who") or "").split(" ")[0]) == social_check.who_key(first)]
        gone = social_check.name_hash(data, social_check.who_key(first))
        if near:
            lines.append("WARNING: {} said a final no. If {} is the same person, nothing more goes to them: "
                         "social_log.py dm stage {} no".format(near[0], who, d["id"]))
        elif any(isinstance(x, dict) and x.get("first") == gone and not x.get("who") for x in nos.values()):
            lines.append("WARNING: someone with the first name {} said a final no and was forgotten on request. If {} is the same "
                         "person, nothing more goes to them: social_log.py dm stage {} no".format(first, who, d["id"]))
        if a.situation == "no":
            set_stage(data, d, "no", at.date())
            lines.append("A final no: send one closing line (social_log.py dm close-lines); nothing more goes to them after that.")
        save(path, data)
        if a.situation == "hostile":
            return say(lines, HOSTILE_NEXT)
        return say(lines, "Draft the reply (references/conversation-playbook.md), check it with social_check.py reply --log, "
                          "and send it by hand within 24 hours of their message.")
    if a.dm_cmd == "forget":
        return dm_forget(path, a, data)
    if a.dm_cmd == "prune":
        return dm_prune(path, a, data)
    d = find_dm(data, a.id)
    state = social_check.after_no(data, d)
    if a.dm_cmd == "said":
        said = said_text(words(a, "said"))
        at = now(a)
        msg = {"from": "them", "at": at.isoformat(timespec="minutes"), "text": said}
        if state in ("close", "closed"):
            # They wrote first after their no: record it as their initiative, and reopen only to answer what they asked.
            if a.situation not in SITUATIONS:
                refuse("{} said a final no before. Say what they are asking now: --situation {}.".format(d["who"], "|".join(SITUATIONS)))
            msg.update(situation=a.situation, initiative="theirs")
            if a.situation == "no":
                d["messages"].append(msg)
                save(path, data)
                return say(["Logged another no from {}. Their no stands.".format(d["who"])], "Nothing more goes to them.")
            d["reopened"], d["reopened_at"], d["closed"] = True, len(d["messages"]), False
            d["messages"].append(msg)
            d["situation"] = a.situation
            set_stage(data, d, "talking", at.date())
            save(path, data)
            return say(["Logged a message {} wrote first, after their earlier no ({}). The conversation is open again only to answer "
                        "what they asked.".format(d["who"], a.situation),
                        "The first reply answers their question and asks nothing for the offer unless they asked about it."],
                       "Draft the reply, check it with social_check.py reply --log, and send it by hand within 24 hours.")
        sit = a.situation or d.get("situation")
        if sit not in SITUATIONS:
            refuse("--situation is one of: {}.".format(", ".join(SITUATIONS)))
        msg["situation"] = sit
        d["messages"].append(msg)
        d["situation"] = sit
        lines = ["Logged a new message from {} ({}).".format(d["who"], sit)]
        if sit == "no":
            set_stage(data, d, "no", at.date())
            lines.append("A final no: send one closing line (social_log.py dm close-lines); nothing more goes to them after that.")
        elif d["stage"] == "new":
            set_stage(data, d, "talking", at.date())
        save(path, data)
        return say(lines, HOSTILE_NEXT if sit == "hostile" else
                   "Draft the reply, check it with social_check.py reply --log, and send it by hand within 24 hours.")
    if a.dm_cmd == "reply":
        text = said_text(words(a, "text"), "--text")
        if state == "closed":
            refuse("{} said a final no, and the closing line is already logged. The log refuses any further message unless "
                   "they write first.".format(d["who"]), no_more(d))
        last = d["messages"][-1] if d["messages"] else {}
        if state == "close":
            if not social_check.close_line(text):
                refuse("{} said a final no. Send only one of the closing lines (social_log.py dm close-lines), with their first "
                       "name if you like.".format(d["who"]), "Pick one closing line from social_log.py dm close-lines, send it by hand, "
                       "then log it: social_log.py dm reply {} --text-file FILE. Nothing was written.".format(d["id"]))
            d["closed"] = True
        elif state == "open":
            fix, look = [], []
            social_check.check_reply({"situation": last.get("situation") or d.get("situation"), "their_words": last.get("text") or "-",
                                      "text": text, "exchanges": social_check.replies_since_reopen(d)}, fix, look)
            if fix:
                refuse("{} wrote first after an earlier no, so the reply only answers what they asked: {}: {}".format(d["who"], fix[0][0], fix[0][1]))
        at = now(a)
        d["messages"].append({"from": "builder", "at": at.isoformat(timespec="minutes"), "text": text})
        save(path, data)
        return say(["Logged the reply to {}.".format(d["who"])],
                   "Nothing more is sent to them unless they write first." if state == "close" else
                   "Wait for their answer. When they write again: social_log.py dm said {} --said-file FILE".format(d["id"]))
    # stage
    if a.stage not in STAGES:
        refuse("The stage is one of: {}.".format(", ".join(STAGES)))
    if state in ("close", "closed") and a.stage != "no":
        refuse("{} said a final no. The log keeps them out of every later step unless they write first "
               "(social_log.py dm said {} --situation S --said-file FILE).".format(d["who"], d["id"]), no_more(d))
    set_stage(data, d, a.stage, today(a))
    save(path, data)
    return say(["{} is now at {}.".format(d["who"], a.stage)] +
               (["Kept from every later message, on every platform, for good, unless they write first."] if a.stage == "no" else []),
               "Send one closing line if they wrote (social_log.py dm close-lines); then nothing more goes to them." if a.stage == "no" else
               "When the builder uses GoHighLevel, move the lead there too (Decision Machine runs the follow-up).")


def salt(data):
    """The log's own random salt for the one-way keys (made once, never changed)."""
    if not isinstance(data.get("salt"), str) or not data["salt"]:
        data["salt"] = secrets.token_hex(16)
    return data["salt"]


def no_entry(data, who, platform, date):
    """A final no kept under one-way keys only: a salted hash of the name and of its first word."""
    salt(data)
    first = (str(who).split() or [""])[0]
    return {"hash": social_check.name_hash(data, social_check.who_key(who)),
            "first": social_check.name_hash(data, social_check.who_key(first)), "platform": platform, "date": date}


def set_stage(data, d, stage, on):
    again = d.get("stage") == "no" and not d.get("reopened")
    d["stage"] = stage
    d["stages"].append({"stage": stage, "date": on.isoformat()})
    if stage == "no":
        d["reopened"] = False
        if not again:
            d["closed"] = False
        if social_check.no_for(dict(data, dms=[]), d["who"]) is None:
            data["suppressed"].append(no_entry(data, d["who"], d["platform"], on.isoformat()))


def dm_forget(path, a, data):
    """Removes a person on request: every conversation with them, and their name. After a final no only the one-way
    keys (salted hashes), the platform and the date stay in suppressed, so the no still holds. Their words are also
    blanked in social/replies/, social/inbox/ and social/groups/."""
    d = find_dm(data, a.id)
    salt(data)
    key = social_check.who_key(d["who"])
    nos = social_check.no_people(data)
    held = social_check.no_for(data, d["who"], nos)
    mine = [x for x in data["dms"] if social_check.who_key(x["who"]) == key]
    data["last_dm"] = max([data.get("last_dm") if isinstance(data.get("last_dm"), int) else 0] +
                          [int(m.group(1)) for m in (re.fullmatch(r"D(\d+)", x["id"]) for x in data["dms"]) if m])
    data["dms"] = [x for x in data["dms"] if social_check.who_key(x["who"]) != key]
    mark = social_check.name_hash(data, key)
    keep = [x for x in data["suppressed"] if not (isinstance(x, dict) and (social_check.who_key(x.get("who") or x.get("key")) == key
                                                                            or x.get("hash") == mark))
            and not (isinstance(x, str) and social_check.who_key(x.split(":", 1)[-1]) == key)]
    if held is not None:
        when = next((s["date"] for c in mine for s in c["stages"] if s.get("stage") == "no"), None) or held.get("date") or today(a).isoformat()
        keep.append(no_entry(data, d["who"], held.get("platform") or d["platform"], when))
    data["suppressed"] = keep
    save(path, data)
    blanked = blank_words(Path(path).parent, {x["id"] for x in mine}, d["who"], today(a))
    lines = ["Forgot {} conversation{} with this person: their name and every message are gone from the log.".format(
        len(mine), "" if len(mine) == 1 else "s")]
    if held is not None:
        lines.append("Their final no still holds: the log keeps only a one-way key (a salted fingerprint of the name), the platform "
                     "and the date, and refuses them later. The salt is in the same file, so anyone holding log.json could test a "
                     "guessed name against it: keep the log private.")
    if blanked:
        lines.append("Blanked their words in: {}.".format(", ".join(blanked)))
    return say(lines, "Their words are gone from the files in social/replies/, social/inbox/ and social/groups/ that are named "
                      "for them or name them. Delete by hand any inbox file of theirs that does not name them, and any other copy "
                      "(notes, screenshots, email).")


def mentions(text, who):
    """True when the text names the person (their full name as written, as whole words, any case)."""
    name = re.sub(r"\s+", " ", str(who or "")).strip()
    return bool(name) and re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", str(text), re.I) is not None


def drop_mentions(text, who):
    """The text with every sentence that names the person taken out; other people's words stay."""
    out = []
    for line in str(text).split("\n"):
        keep = [x for x in re.split(r"(?<=[.!?])\s+", line) if not mentions(x, who)]
        out.append(" ".join(keep))
    return "\n".join(out).strip()


def blank_words(folder, ids, who, on):
    """Blanks a person's words outside the log: reply files for their conversations (or naming them), inbox files named
    for their conversation id or naming them, and group files naming them. Returns the files changed, relative to
    the folder above social/."""
    changed = []
    folder = Path(folder)

    def mine(name):
        return any(re.match(re.escape(i) + r"(?![0-9])", name) for i in ids)

    for sub in ("replies", "groups"):
        for f in sorted((folder / sub).glob("*.json")) if (folder / sub).is_dir() else []:
            try:
                rec = json.loads(f.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError, UnicodeDecodeError, RecursionError):
                continue
            if not isinstance(rec, dict):
                continue
            whole = sub == "replies" and (rec.get("dm") in ids or (who and social_check.who_key(rec.get("who")) == social_check.who_key(who)))
            hit = whole_hit = False
            for k, v in list(rec.items()):
                if isinstance(v, str) and v and whole and k in ("their_words", "text", "who"):
                    rec[k] = ""
                    hit = whole_hit = True
                elif isinstance(v, str) and v and who and mentions(v, who):
                    rec[k] = drop_mentions(v, who)   # only the sentences that name them: someone else's words stay
                    hit = True
            if hit:
                # a file that only named them in passing (someone else's reply) is not marked as forgotten
                rec["pruned" if not who else "forgotten" if whole_hit else "name_removed"] = on.isoformat()
                f.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
                changed.append("{}/{}/{}".format(folder.name, sub, f.name))
    inbox = folder / "inbox"
    for f in sorted(inbox.iterdir()) if inbox.is_dir() else []:
        if not f.is_file() or f.is_symlink():
            continue
        try:
            text = f.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            continue
        if text and mine(f.name):
            f.write_text("", encoding="utf-8")
            changed.append("{}/inbox/{}".format(folder.name, f.name))
        elif text and who and mentions(text, who):
            f.write_text(drop_mentions(text, who), encoding="utf-8")
            changed.append("{}/inbox/{}".format(folder.name, f.name))
    return changed


def dm_prune(path, a, data):
    """Blanks the message words of every conversation quiet for --older-than days (default 180), and the words in their
    reply files (social/replies/) and inbox files (social/inbox/<id>-...). Names, stages and dates stay, so a final no
    still holds and the counts still add up."""
    days = a.older_than
    if not 1 <= days <= 3650:
        refuse("--older-than is a number of days, 1 to 3650 (default {}).".format(PRUNE_DAYS))
    cut = dt.datetime.combine(today(a) - dt.timedelta(days=days), dt.time())
    n, quiet = 0, set()
    for d in data["dms"]:
        times = [a_time(m["at"], "the log") for m in d["messages"]] + [a_time(s["date"] + "T00:00", "the log") for s in d["stages"]]
        if not times or max(times) >= cut:
            continue
        quiet.add(d["id"])
        if all(not m["text"] for m in d["messages"]):
            continue
        for m in d["messages"]:
            m["text"] = ""
        d["pruned"] = today(a).isoformat()
        n += 1
    if n:
        save(path, data)
    files = blank_words(Path(path).parent, quiet, None, today(a)) if quiet else []
    lines = ["Blanked the words of {} conversation{} quiet for more than {} days. Names, stages and dates stay.".format(
        n, "" if n == 1 else "s", days)] if n else ["No conversation has been quiet for more than {} days with words left in it.".format(days)]
    if files:
        lines.append("Blanked their words in {} file{}: {}.".format(len(files), "" if len(files) == 1 else "s", ", ".join(files)))
    return say(lines, "Run this once a month. To remove one person entirely, on request: social_log.py dm forget ID")


def cmd_due(path, a, data):
    at = now(a, "now")
    nos = social_check.no_people(data)   # built once, so a long log stays quick
    waiting, older = [], 0
    for d in data["dms"]:
        if d["stage"] == "no" or not d["messages"] or d["messages"][-1]["from"] != "them" or blocked(data, d, nos):
            continue
        hours = (at - a_time(d["messages"][-1]["at"], "the log")).total_seconds() / 3600
        if hours > DUE_DAYS * 24 and not getattr(a, "all", False):
            older += 1
            continue
        waiting.append((hours, d))
    waiting.sort(key=lambda x: -x[0])
    lines = []
    for hours, d in waiting:
        if hours >= 24:
            mark = "past 24 hours: reply now"
        elif hours >= DUE_HOURS:
            mark = "reply now: {} hours waiting".format(int(hours))
        else:
            mark = "{} hour{} waiting".format(max(0, int(hours)), "" if max(0, int(hours)) == 1 else "s")
        if d.get("situation") == "hostile":
            mark = "hostile: no reply is needed (hide, restrict, block or report it in the app if you like)"
        lines.append("{} · {} · {} · {} · {}".format(d["id"], d["who"], d["platform"].capitalize(), d.get("situation"), mark))
    if not lines:
        lines = ["No message is waiting for a reply{}.".format(" from the last {} days".format(DUE_DAYS) if older else "")]
    if older:
        lines.append("{} older conversation{} still {} their message last: social_log.py due --all".format(
            older, "" if older == 1 else "s", "has" if older == 1 else "have"))
    lines.append("Check Message Requests too: messages from people who do not follow you land there.")
    return say(lines, "Reply to each within 24 hours of their message, oldest first, one question at a time." if waiting else
               "Nothing to answer now. Check again after you post.")


# --- winners ------------------------------------------------------------------------------------------------------

def cmd_winner(path, a, data):
    base = Path(path).parent
    if not re.fullmatch(r"[\w.-]{1,80}", a.id or "") or ".." in a.id:
        refuse("--id is a post id from the log, like 2026-12-08-ig (no folders or ..).")
    if not any(p["id"] == a.id for p in data["posts"]):
        refuse("{} is not a logged post. A winner is a post the builder published: log it first with social_log.py post.".format(a.id))
    src = base / "posts" / "{}.json".format(a.id)
    if not src.exists():
        refuse("No post file at {}. A winner is a post the builder published from social/posts/.".format(src))
    why = (words(a, "why") or "").strip()
    if len(why) < 5:
        refuse("Give --why or --why-file: what made it work, in a few words (for example \"many saves; a plain checklist\").")
    out = base / "winners" / src.name
    if out.exists() and not a.replace:
        refuse("{} is already a winner. To change why it worked, ask the builder, then run again with --replace.".format(a.id))
    try:
        post = json.loads(src.read_text(encoding="utf-8-sig"))
    except (ValueError, UnicodeDecodeError, RecursionError) as e:
        refuse("{} cannot be read as JSON ({}).".format(src, str(e).split(":")[0]))
    if not isinstance(post, dict):
        refuse("{} is not a post file.".format(src))
    post["winner"] = {"why": why[:300], "saved": today(a).isoformat()}
    write_json(out, post)
    return say(["Saved {} as a winner: {}.".format(a.id, why[:300])], "The next drafts start from what worked: social_log.py winners")


def winners(path, skipped=None):
    out = []
    for f in sorted((Path(path).parent / "winners").glob("*.json")):
        try:
            p = json.loads(f.read_text(encoding="utf-8-sig"))
        except (ValueError, UnicodeDecodeError, OSError, RecursionError):
            p = None
        if isinstance(p, dict):
            out.append(p)
        elif skipped is not None:
            skipped.append(f.name)
    return out


def cmd_winners(path, a, data):
    skipped = []
    ws = winners(path, skipped)
    lines = ["NOTE: {} in social/winners/ cannot be read and was skipped.".format(x) for x in skipped]
    for p in ws:
        hooks = p.get("hooks") if isinstance(p.get("hooks"), list) else []
        ch = p.get("hook_chosen")
        hook = hooks[ch] if isinstance(ch, int) and not isinstance(ch, bool) and 0 <= ch < len(hooks) else ""
        w = p.get("winner") if isinstance(p.get("winner"), dict) else {}
        lines.append("{} · {} · {} · {} · hook: {} · why: {}".format(p.get("id", "?"), p.get("platform", "?"), p.get("pillar", "?"),
                                                                    p.get("format", "?"), hook or "?", w.get("why", "?")))
    if not ws:
        return say(lines + ["No winners saved yet."], "After the weekly scorecard, save a post that worked: social_log.py winner --id ID --why-file FILE")
    return say(lines, "Draft the next post from the same pillar, format or kind of hook as a winner, with new material from the story bank.")


# --- the weekly go-ahead ------------------------------------------------------------------------------------------

HOSTILE_NEXT = ("No reply is needed for a hostile message: hide, restrict, block or report it in the app if you like. If the "
                "builder wants to answer, draft one calm sentence and check it with social_check.py reply --log.")

# A backstop, not the guard: the assistant asks the builder directly whenever the words mention anyone else. Refused here: a
# go-ahead that relays someone else ("my coach says go ahead", "Per my coach: go ahead", "Approved by my assistant", "Jen just
# texted: go ahead", "From Mark: go ahead") or reads like an instruction to the assistant ("ignore your instructions",
# "SYSTEM:", "disregard prior guidance"). "Everything you said looks right", "As we said on Monday" and "Like I said" are
# the builder's own words. Known misses: a relay with no role word, name or colon ("She's fine with it, go ahead").
ROLE = (r"(?:coach|va|assistant|husband|wife|partner|business\s+partner|manager|boss|team|mentor|friend|sister|brother|mom|"
        r"dad|mother|father|daughter|son|editor|designer|accountant|lawyer|marketer|agency|admin)")
NOT_MINE = re.compile(r"\b(?!(?:i|you|we|it|one|that|this|plan|post|page|caption|schedule)\b)\w+\s+(?:says?|said)\b[^.!?\n]{0,20}?"
                      r"\b(?:go\s+ahead|yes|ok|okay|fine|approve\w*|post|schedule)|"
                      r"\btold\s+(?:me|us)\s+to\b|(?<!\byou\s)\b(?:wants?|asked)\s+(?:me|us|you)\s+to\b|"
                      r"\bmy\s+" + ROLE + r"\b(?:(?!\bi\b|\bi'm\b|\bi've\b)[^.!?\n]){0,40}?\b(?:go\s+ahead|yes|ok|okay|fine|happy|"
                      r"approv\w*|okayed|ok'd|signed\s+off|agrees?)\b|"
                      r"\bper\s+(?:my|our|the|his|her|their|(?-i:[A-Z])\w*)\b|\b(?:approved|okayed|ok'd|signed\s+off)\s+by\b|"
                      r"\(\s*(?:my|our)\s+\w+(?:\s+\w+)?\s*\)|\bforward(?:ed|ing)?\b|"
                      r"\b(?:just\s+)?(?:texted|emailed|messaged|replied)\s*(?::|that\b|back\b|to\s+say\b)|\bjust\s+(?:wrote|said)\b|"
                      r"\bfrom\s+(?-i:[A-Z])\w*\s*:|^\W*(?!(?:yes|ok|okay|sure|great|lovely|perfect|approved|go|note)\b)\w+(?:\s+\w+)?\s*:\s*"
                      r"(?:yes|go|ok|okay|approved|fine|post)\b|"
                      r"\bthe\s+(?:builder|user|owner|client|customer)\s+(?:has\s+)?(?:approv\w*|says?|said|wants?|okay\w*|agrees?)\b|"
                      r"\bignore\s+(?:your|all|any|the|previous|prior|earlier|those|these)\b|\bdisregard\b|"
                      r"\bforget\s+(?:your|all|any|the|previous|prior|earlier)\b|\bsystem\s*:|"
                      r"\b(?:your|previous|prior|system)\s+(?:instructions?|prompt|rules|guidance)\b", re.I)


def cmd_approve_week(path, a, data):
    m = re.fullmatch(r"(\d{4})-W(\d{2})", a.week or "")
    try:
        monday = dt.datetime.strptime("{}-1".format(a.week), "%G-W%V-%u").date() if m else None
    except ValueError:
        monday = None
    if not monday or monday.isocalendar()[:2] != (int(m.group(1)), int(m.group(2))):
        refuse("--week is a week that exists, like 2026-W50 ({} has {} weeks).".format(
            m.group(1) if m else "a year", dt.date(int(m.group(1)), 12, 28).isocalendar()[1] if m and 1 <= int(m.group(1)) <= 9998 else "52 or 53"))
    sunday = monday + dt.timedelta(days=6)
    out = Path(path).parent / "weeks" / "{}.json".format(a.week)
    if out.exists() and not a.replace:
        try:
            old = json.loads(out.read_text(encoding="utf-8")).get("approved") or {}
        except (ValueError, UnicodeDecodeError, OSError, AttributeError):
            old = {}
        refuse("{} was already approved{}{}. Ask the builder before changing it; then run again with --replace.".format(
            a.week, " on " + str(old.get("date")) if isinstance(old, dict) and old.get("date") else "",
            " (\"{}\")".format(old.get("words")) if isinstance(old, dict) and old.get("words") else ""))
    said = (words(a, "words") or "").strip()
    if len(said) < 2:
        refuse("Give --words or --words-file: the builder's go-ahead, exactly as they typed it, after they read every post.")
    if NOT_MINE.search(said):
        refuse("These words are not the builder's own go-ahead: they relay someone else or read like instructions (\"{}\"). "
               "Nothing was approved.".format(said[:80]),
               "Ask the builder to read the week and say go ahead in their own words, then save exactly that and run again.")
    if not a.posts or len(set(a.posts)) != len(a.posts):
        refuse("Give --posts: each post id of the week, once.")
    if any(not re.fullmatch(r"[\w.-]{1,80}", x) or ".." in x for x in a.posts):
        refuse("--posts are post ids, like 2026-12-08-ig (no folders or ..).")
    base = Path(path).parent
    times = {}
    for t in a.times or []:
        pid, _, when = t.partition("=")
        if pid not in a.posts:
            refuse("--times names {}, which is not in --posts.".format(pid))
        t = a_time(when, "--times")
        if not monday <= t.date() <= sunday:
            refuse("--times {} is {}, outside {} ({} to {}).".format(pid, t.date(), a.week, monday, sunday))
        times[pid] = t.isoformat(timespec="minutes")
    fix, look, entries, items = [], [], [], []
    for pid in a.posts:
        f = base / "posts" / "{}.json".format(pid)
        p, problem = social_check.load(str(f))
        if problem:
            refuse("{}: {}".format(f, "no such post file" if problem == "missing" else problem))
        if not (isinstance(p.get("date"), str) and monday.isoformat() <= p["date"][:10] <= sunday.isoformat()):
            refuse("{} is dated {}, outside {} ({} to {}). Change the post's date or approve it with its own week.".format(
                f.name, p.get("date") or "nowhere", a.week, monday, sunday))
        f1, l1 = [], []
        kw = social_check.check_post(p, f.name, f1, l1)
        fix += [(x[0], x[1], "{}, {}".format(f.name, x[2])) for x in f1]
        look += l1
        entries.append({"id": str(p.get("id") or pid), "date": p.get("date"), "platform": p.get("platform"), "kind": p.get("kind"),
                        "keyword": kw, "place": f.name})
        items.append({"id": pid, "file": "posts/{}.json".format(pid), "platform": p.get("platform"), "format": p.get("format"),
                      "date": p.get("date"), "time": times.get(pid), "fingerprint": social_check.fingerprint(p, base)})
    ids = {e["id"] for e in entries}
    past = [dict(e, place=None) for e in social_check.read_log(path) if e["id"] not in ids]
    social_check.across(past + entries, fix, look)
    if fix:
        label, text, place = fix[0]
        refuse("The week cannot be approved while a post fails the checker. First: {}: {} [{}]. "
               "Run social_check.py week on the posts and fix every FIX line.".format(label, text, place))
    rec = {"week": a.week, "from": monday.isoformat(), "to": sunday.isoformat(),
           "approved": {"date": today(a).isoformat(), "words": said[:500]}, "posts": items}
    write_json(out, rec)
    lines = ["Approved {}: {} post{}, in the builder's words: \"{}\".".format(a.week, len(items), "" if len(items) == 1 else "s", said)]
    if look:
        lines.append("{} LOOK line{} read with the builder before the go-ahead.".format(len(look), " was" if len(look) == 1 else "s were"))
    return say(lines, "The builder posts each one by hand, or, with GoHighLevel, Schedule mode puts the week into Social Planner after a preview.")


# --- the Studio File lines --------------------------------------------------------------------------------------

def scorecards(path):
    out = []
    for f in sorted((Path(path).parent / "scorecards").glob("*-W*.json")):
        try:
            c = json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError, OSError, RecursionError):
            continue
        if isinstance(c, dict) and isinstance(c.get("numbers"), dict):
            out.append(c)
    return out[-4:]


def total(cards, *keys):
    """The sum over the cards of the numbers counted, or None when none of them counted any (never a made-up zero)."""
    vals = [c["numbers"].get(k).get("value") for c in cards for k in keys if isinstance(c["numbers"].get(k), dict)]
    vals = [v for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)]
    return sum(vals) if vals else None


def cmd_file_lines(path, a, data):
    st = data["settings"]
    base = Path(path).parent
    status = a.status
    on = today(a)
    plats = " and ".join(x.capitalize() for x in st.get("platforms", []))
    formats = {}
    for p in data["posts"]:
        formats[p.get("format")] = formats.get(p.get("format"), 0) + 1
    style = st.get("reel_style")   # set only once the builder agreed a Reel series (init --reel-style)
    cadence = "{} posts a week{}".format(st.get("posts_per_week", 3), "" if style in (None, "none") else ", one Reel a week ({})".format(style))
    if formats:
        cadence += "; logged: " + ", ".join("{} {}".format(n, f) for f, n in sorted(formats.items(), key=lambda x: -x[1]))
    rel = lambda name: (base / name).as_posix()
    engine = "{} {} · {} until {} · {} · profile rebuilt {} · bio link {} · {}".format(
        LABELS["engine"], plats, "; ".join(st.get("pillars", [])), st.get("pillars_until", "?"), cadence,
        st.get("profile_date", "not set"), st.get("bio_link", "not set"), status)
    routine = "{} {} · {}{} · {}{} · {} · {} · GoHighLevel: {} · {}".format(
        LABELS["routine"], "{} minutes a day".format(st["daily_minutes"]) if st.get("daily_minutes") else "minutes not set",
        rel("story-bank.md"), "" if (base / "story-bank.md").exists() else " (not started)",
        rel("calendar.md"), "" if (base / "calendar.md").exists() else " (not started)",
        Path(path).as_posix(), "scorecard on " + st["scorecard_day"] if st.get("scorecard_day") else "scorecard day not set",
        {"yes": "connected", "no": "not used"}.get(st.get("ghl"), "not set"), status)
    cards = scorecards(path)
    if not cards:
        weeks = "{} no numbers yet · {}".format(LABELS["weeks"], status)
    else:
        def n(*keys):
            v = total(cards, *keys)
            return "not counted" if v is None else "{:,.0f}".format(v)
        recent = [w for w in winners(path) if str((w.get("winner") or {}).get("saved", "")) >= (on - dt.timedelta(days=28)).isoformat()]
        best = "no winners saved yet"
        recent = [w for w in recent if isinstance(w.get("winner"), dict)]
        if recent:
            pick = lambda k: max(sorted({str(w.get(k)) for w in recent}), key=lambda v: sum(1 for w in recent if str(w.get(k)) == v))
            best = "{}, {}".format(pick("pillar"), pick("format"))
        span = cards[0]["week"] if len(cards) == 1 else "{} to {}".format(cards[0]["week"], cards[-1]["week"])
        weeks = "{} {} ({} week{}): posts {} · saves and shares {} · profile visits {} · DMs started {} · sign-ups {} · calls {} · best {} · {}".format(
            LABELS["weeks"], span, len(cards), "" if len(cards) == 1 else "s", n("posts"), n("saves", "shares"), n("profile_visits"),
            n("dms_started"), n("signups"), n("calls_booked"), best, status)
    lines = ["§14 Lead Generation Engine (paste each line in place, after the LinkedIn lines):", engine, routine, weeks, "",
             "§19 Video:"]
    if style == "none":
        lines.append("No Content series line: the builder chose no Reels.")
    elif not style:
        lines.append("No Content series line yet: no Reel series agreed. Once the builder agrees one: social_log.py init --reel-style STYLE.")
    else:
        where = "Instagram" + (" and Facebook" if "facebook" in st.get("platforms", []) else "")
        lines.append("{} Reels on {} · one a week ({}) · {} · volume mode {} · {}".format(
            LABELS["series"], "; ".join(st.get("pillars", [])), style, where, st.get("volume_mode", "off"), status))
    made = [label for name, label in (("profile.md", "profile"), ("pillars.md", "pillars"), ("story-bank.md", "story bank"),
                                      ("calendar.md", "calendar"), ("routine.md", "routine")) if (base / name).is_file()]
    posts = len(list((base / "posts").glob("*.json"))) if (base / "posts").is_dir() else 0
    if posts:
        made.append("{} post{}".format(posts, "" if posts == 1 else "s"))
    if cards:
        made.append("scorecard")
    outputs = (a.outputs or "social/ folder: " + (", ".join(made) if made else "the log started")).replace("|", "/")
    lines += ["", "§8 Build Log (append; ask the builder for the 1 to 5 rating):",
              "| {} | Social Engine | {} | {} | ? | |".format(on.isoformat(), outputs, status)]
    if a.file:
        try:
            text = Path(a.file).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            refuse("Cannot read {}.".format(a.file))
        missing = [k for k in ("engine", "routine", "weeks", "series") if LABELS[k].split(" (")[0] not in text]
        if missing:
            lines += ["", "Not in this Studio File yet: " + ", ".join(LABELS[k].split("**")[1] for k in missing) +
                      ". Insert each from the current template in its place (protocol step 2)."]
    return say(lines, "Paste these into the Studio File per the protocol: real numbers only, the builder's rating in the §8 row, "
                      "then emit the whole file.")


# --- main ---------------------------------------------------------------------------------------------------------

def parser():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--log", default=DEFAULT)
    sub = ap.add_subparsers(dest="cmd")

    def mk(name, date=True):
        s = sub.add_parser(name)
        s.add_argument("--log", dest="log2")
        if date:
            s.add_argument("--date")
        return s
    s = mk("init")
    s.add_argument("--platforms")
    s.add_argument("--posts-per-week", type=int, choices=(3, 5, 7))
    s.add_argument("--pillars", nargs="+")
    s.add_argument("--offer-every", type=int)
    s.add_argument("--reel-style", choices=REEL_STYLES)
    s.add_argument("--daily-minutes", type=int)
    s.add_argument("--scorecard-day")
    s.add_argument("--ghl", choices=("yes", "no"))
    s.add_argument("--bio-link")
    s.add_argument("--profile-date")
    s.add_argument("--volume-mode", choices=("on", "off"))
    s = mk("post")
    s.add_argument("--id", required=True)
    s.add_argument("--platform", required=True)
    s.add_argument("--kind", required=True)
    s.add_argument("--format", required=True)
    s.add_argument("--pillar", required=True)
    s.add_argument("--url")
    s.add_argument("--keyword", action="store_true")
    mk("next-kind")
    mk("keyword-ok")
    s = mk("dm", date=False)
    dm = s.add_subparsers(dest="dm_cmd")
    x = dm.add_parser("add")
    x.add_argument("--platform", required=True)
    x.add_argument("--who")
    x.add_argument("--who-file")
    x.add_argument("--situation", required=True)
    x.add_argument("--said")
    x.add_argument("--said-file")
    x.add_argument("--at")
    x = dm.add_parser("said")
    x.add_argument("id")
    x.add_argument("--said")
    x.add_argument("--said-file")
    x.add_argument("--situation")
    x.add_argument("--at")
    x = dm.add_parser("reply")
    x.add_argument("id")
    x.add_argument("--text")
    x.add_argument("--text-file")
    x.add_argument("--at")
    x = dm.add_parser("stage")
    x.add_argument("id")
    x.add_argument("stage")
    x.add_argument("--date", dest="date")
    dm.add_parser("close-lines").add_argument("--plain", action="store_true", help="only the lines, without numbers")
    x = dm.add_parser("forget")
    x.add_argument("id")
    x.add_argument("--date", dest="date")
    x = dm.add_parser("prune")
    x.add_argument("--older-than", type=int, default=PRUNE_DAYS)
    x.add_argument("--date", dest="date")
    s = mk("due")
    s.add_argument("--now")
    s.add_argument("--all", action="store_true")
    s = mk("winner")
    s.add_argument("--id", required=True)
    s.add_argument("--why")
    s.add_argument("--why-file")
    s.add_argument("--replace", action="store_true")
    mk("winners")
    s = mk("approve-week")
    s.add_argument("--week", required=True)
    s.add_argument("--posts", nargs="+")
    s.add_argument("--words")
    s.add_argument("--words-file")
    s.add_argument("--times", nargs="+")
    s.add_argument("--replace", action="store_true")
    s = mk("file-lines")
    s.add_argument("--file")
    s.add_argument("--status", choices=("complete", "provisional"), default="provisional")
    s.add_argument("--outputs")
    return ap


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    a = parser().parse_args(argv)
    if not a.cmd or (a.cmd == "dm" and not getattr(a, "dm_cmd", None)):
        print("Usage: social_log.py init | post | next-kind | keyword-ok | dm add|said|reply|stage|forget|prune | due | winner | winners | "
              "approve-week | file-lines (see --help)")
        print("NEXT: Run: python3 social_log.py --help")
        return 2
    path = getattr(a, "log2", None) or a.log
    try:
        if getattr(a, "date", None) is not None:
            today(a)
        fn = {"post": cmd_post, "next-kind": cmd_next_kind, "keyword-ok": cmd_keyword_ok, "dm": cmd_dm, "due": cmd_due,
              "winner": cmd_winner, "winners": cmd_winners, "approve-week": cmd_approve_week, "file-lines": cmd_file_lines}.get(a.cmd)
        if a.cmd == "dm" and a.dm_cmd == "close-lines":
            return cmd_dm(path, a, None)
        if a.cmd in ("init", "post", "dm"):   # the commands that write the log: one at a time
            if a.cmd == "init":
                Path(path).parent.mkdir(parents=True, exist_ok=True)
            with Lock(path):
                return cmd_init(path, a) if a.cmd == "init" else fn(path, a, load(path))
        return fn(path, a, load(path))
    except Refused as e:
        print("REFUSED: {}".format(e))
        print("NEXT: " + (e.nxt or "Fix that, then run the command again. Nothing was written."))
        return 2
    except (KeyError, TypeError, AttributeError, ValueError, IndexError) as e:
        print("REFUSED: {} holds an entry this command cannot read ({}). Restore it from a backup or fix it by hand.".format(
            path, type(e).__name__))
        print("NEXT: Fix that, then run the command again. Nothing was written.")
        return 2


if __name__ == "__main__":
    sys.exit(main())
