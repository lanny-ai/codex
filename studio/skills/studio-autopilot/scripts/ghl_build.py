#!/usr/bin/env python3
"""GoHighLevel build: put a builder's approved emails, texts and social posts into their own account, all switched off.

  ghl_build.py check  autopilot/ghl/build.json       is every message fit to load? Reads the file; goes nowhere online.
  ghl_build.py plan   autopilot/ghl/build.json       what would be made, in plain words. Goes nowhere online.
  ghl_build.py page   autopilot/ghl/build.json OUT.html   every message on one page, for the builder to read before they say go

  Through GoHighLevel's own connector in Claude (the builder signs in once; no key is needed):
  ghl_build.py shapes autopilot/ghl/build.json --from step_types.json     read how this account wants its steps written
  ghl_build.py next   autopilot/ghl/build.json       the one call to make now, as JSON
  ghl_build.py did    autopilot/ghl/build.json KEY --answer answer.json   record what the account answered, then `next` again

  With the builder's saved key (GHL_TOKEN and GHL_LOCATION_ID, from the Key Ring):
  ghl_build.py push   autopilot/ghl/build.json --yes

  ghl_build.py report autopilot/ghl/build.json       what is in the account and what only the builder can do

What it makes: tags, one pipeline, one workflow for each message sequence, and social posts as drafts. Everything it makes
is off: a workflow is made as a draft, and a post is saved as a draft. It has no command that publishes, sends, enrolls a
contact, changes or deletes anything. What is already in the account under the same name is left exactly as it is.

The key is never taken on the command line and never printed. Standard library only.
"""
import argparse, hashlib, html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import drafts, ghl_push  # noqa: E402  (what the builder's drafts are held to; the saved key, and what counts as a blank left to fill)

VERSION = "v3"
FOLDER = "Your Build"
SOURCE = "autopilot"
CHANNELS = ("email", "text")
TEXT_MAX = 320                       # two message parts: longer texts cost more and read badly
UNITS = ("minutes", "hours", "days")
DASH = re.compile("[\u2013\u2014]")
STOP = re.compile(r"\bSTOP\b")
MERGE = re.compile(r"\{\{\s*(contact|location|user|custom_values|appointment)\.[a-z0-9_.]+\s*\}\}", re.I)
UNSUB = "{{email.unsubscribe_link}}"      # GoHighLevel fills in each reader's own unsubscribe address when the email goes out: a bare address, over 400 characters, so it sits behind a word
FOOT = {"en": ("Would you rather not get these emails?", "Unsubscribe"), "es": ("¿Prefieres no recibir estos correos?", "Darme de baja")}
NEED_ADDRESS = "mailing_address: every email ends with one, so none can be loaded without it. Ask the builder once: a street address, a PO box, or a private mailbox registered for mail."
LABS = ("This account's “Workflows API & MCP” switch is off. The builder turns it on in their account: Settings, then Labs, then Workflows API & MCP. "
        "It can take 15 minutes to start working. Nothing was changed.")
# The name of each call in GoHighLevel's own connector. They were read from the connector on December 31, 2026.
OPS = {"shapes": "get-workflow-step-types", "look:tag": "get-location-tags", "look:pipeline": "get-pipelines", "look:workflow": "get-workflow", "look:post": "get-posts",
       "look:accounts": "get-account", "look:place": "get-location", "look:people": "search-users",
       "tag": "create-tag", "pipeline": "create-pipeline", "workflow": "create-workflow", "post": "create-post"}
STEPS = {"types": "email,contact_tag", "limit": "50"}      # not the wait step: its description alone is longer than a chat can hold
KIND = {"tag": "tag", "pipeline": "pipeline", "workflow": "automation", "post": "social post"}


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def load(path):
    try:
        b = json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError:
        die(f"No build file at {path}. Write it first, as references/ghl-build.md says.")
    except ValueError as e:
        die(f"{path} is not valid JSON: {e}")
    if not isinstance(b, dict):
        die(f"{path} must hold one JSON object.")
    return b


def side(path, name):
    return Path(path).resolve().parent / name


def read_side(path, name):
    p = side(path, name)
    if not p.is_file():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        die(f"{name} cannot be read ({e}). Do not start over: fix or restore it, because it says what is already in the account.")


def write_side(path, name, data):
    p = side(path, name)
    tmp = p.with_suffix(".part")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


# ---- is it fit to load? -----------------------------------------------------------------------------

def words(v):
    return v.strip() if isinstance(v, str) else ""


def bad_copy(where, text):
    out = []
    if DASH.search(text):
        out.append(f"{where}: has a long dash. Use a comma or a full stop.")
    left = ghl_push.LEFTOVER.search(MERGE.sub("", text))
    if left:
        out.append(f"{where}: still has a blank or a tag to fill ({left.group(0)})")
    return out


def member_rules(path):
    """What this builder's drafts are held to, when the build file sits in a run's own folder (autopilot/ghl/)."""
    folder = Path(path).resolve().parent.parent
    if not (folder / "run.json").is_file():
        return None
    bf, led = folder.parent / "STUDIO_FILE.md", folder.parent / "discovery" / "ledger.json"
    return drafts.rules(folder, bf if bf.is_file() else None, led if led.is_file() else None)


def held(where, text, rules):
    """The same check every draft passed, on the words that go into the account: they may have been written or changed since."""
    if not rules or not text:
        return [], []
    f, l = drafts.check_text(where, text, rules, True)
    return [x for x in f if "the first line must say it is a draft" not in x], [x for x in l if "long dash" not in x]


def address(b):
    return re.sub(r"\s*\n\s*", ", ", words(b.get("mailing_address"))).replace(",,", ",")


def bad_address(b):
    """Why the mailing address cannot stand at the foot of an email, or None. It is typed in, not merged: an empty profile field would leave a blank."""
    v = address(b)
    if not v:
        return NEED_ADDRESS
    if "{{" in v or ghl_push.LEFTOVER.search(v) or re.search(r"\b(123 (main|any)|your (street|address|city)|example|n/?a|none|not yet)\b", v, re.I):
        return "mailing_address: this is a placeholder, not an address. " + NEED_ADDRESS.split(": ", 1)[1]
    if "@" in v or "http" in v.lower() or not re.search(r"\d", v) or len(re.findall(r"[^\W\d_]{2,}", v)) < 2 or len(v) < 12:
        return "mailing_address: does not look like a full address where mail arrives (number or box, street, town, code)."
    return None


def problems(b, path=None, approved=True, addressed=True):
    """([what must be fixed], [what to look at])"""
    fix, look = [], []
    rules = member_rules(path) if path else None
    if not words(b.get("business")):
        fix.append("business: the name people know the business by is missing")
    if approved and not re.search(r"\b(yes|yep|yeah|ok|okay|go|load|sure|please|do it|sounds good|looks good|perfect|s[ií])\b", words(b.get("approved")), re.I):
        fix.append("approved: the builder has not said these drafts may be loaded. Record their words here once they have read them.")
    if words(b.get("from_email")) and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", words(b.get("from_email"))):
        fix.append("from_email: is not an email address. Leave it empty unless the builder has already set this address up for sending in their account.")
    seqs = b.get("sequences") or []
    if not isinstance(seqs, list) or not seqs:
        fix.append("sequences: there is nothing to load")
        seqs = []
    seen_name, seen_tag = set(), set()
    for i, s in enumerate(seqs, 1):
        w = words(s.get("name")) or f"sequence {i}"
        if not words(s.get("name")):
            fix.append(f"sequence {i}: has no name")
        if w.lower() in seen_name:
            fix.append(f"{w}: two sequences have this name")
        seen_name.add(w.lower())
        tag = words(s.get("tag"))
        if not re.fullmatch(r"[a-z0-9][a-z0-9 _-]{1,60}", tag):
            fix.append(f"{w}: needs a tag that starts it, in lower case")
        elif tag in seen_tag:
            fix.append(f"{w}: the tag “{tag}” already starts another sequence, so one person would get both")
        seen_tag.add(tag)
        msgs = s.get("messages") or []
        if not msgs:
            fix.append(f"{w}: has no messages")
        first_text = True
        for n, m in enumerate(msgs, 1):
            at = f"{w}, message {n}"
            ch, body = m.get("channel"), words(m.get("body"))
            if ch not in CHANNELS:
                fix.append(f"{at}: channel must be email or text")
                continue
            if not body:
                fix.append(f"{at}: is empty")
                continue
            fix += bad_copy(at, body)
            if UNSUB.strip("{}") in body:
                fix.append(f"{at}: take the unsubscribe tag out. Every email gets one at its foot when it is loaded, and two would confuse people.")
            hf, hl = held(at, (words(m.get("subject")) + "\n" + body).strip(), rules)
            fix, look = fix + hf, look + hl
            wait = m.get("wait")
            if wait is not None and not (isinstance(wait, dict) and wait.get("unit") in UNITS and isinstance(wait.get("value"), int) and not isinstance(wait.get("value"), bool) and 0 < wait["value"] <= 365):
                fix.append(f"{at}: wait needs a whole number and one of minutes, hours or days")
            if n > 1 and wait is None:
                fix.append(f"{at}: says no wait, so it would go out together with the one before it")
            if ch == "email":
                sub = words(m.get("subject"))
                if not sub:
                    fix.append(f"{at}: the email has no subject")
                fix += bad_copy(at + " subject", sub)
                if len(sub) > 90:
                    look.append(f"{at}: the subject is {len(sub)} characters. Most phones cut it near 40.")
            else:
                if not STOP.search(body):
                    fix.append(f"{at}: every text must say how to stop. End it with: Reply STOP to opt out.")
                if first_text:
                    if words(b.get("business")) and words(b.get("business")).lower() not in body.lower():
                        fix.append(f"{at}: the first text in a sequence must name the business")
                first_text = False
                size = len(MERGE.sub("Alexandra", body))
                if size > TEXT_MAX:
                    fix.append(f"{at}: the text is about {size} characters. Keep it under {TEXT_MAX}.")
                if not body.isascii():
                    look.append(f"{at}: the text has a symbol or a curly quote. It still sends, but costs more.")
    p = b.get("pipeline")
    if p is not None:
        st = [words(x) for x in (p.get("stages") or [])] if isinstance(p, dict) else []
        if not isinstance(p, dict) or not words(p.get("name")) or len(st) < 2 or not all(st) or len({x.lower() for x in st}) != len(st):
            fix.append("pipeline: needs a name and at least two stages with different names")
    for n, x in enumerate(b.get("social") or [], 1):
        body = words(x.get("text"))
        if not body:
            fix.append(f"social post {n}: is empty")
        fix += bad_copy(f"social post {n}", body)
        hf, hl = held(f"social post {n}", body, rules)
        fix, look = fix + hf, look + hl
        if len(body) > 2200:
            fix.append(f"social post {n}: is {len(body)} characters, and Instagram stops at 2,200")
    if addressed and any(m.get("channel") == "email" for s in seqs for m in s.get("messages") or []) and bad_address(b):
        fix.append(bad_address(b))
    if any(m.get("channel") == "text" for s in seqs for m in s.get("messages") or []):
        look.append("Texts: a number and carrier approval come first, and a person must have said yes to texts. Until then the texts in these automations do not go out.")
    return fix, look


# ---- from the build file to calls -------------------------------------------------------------------

def email_html(text):
    """Plain copy to simple paragraphs. A bare web address becomes a link."""
    link = lambda t: re.sub(r"(https://[^\s<]+[^\s<.,)])", r'<a href="\1">\1</a>', t)  # noqa: E731
    keep = []

    def hold(m):
        keep.append(m.group(0))
        return f"\x00{len(keep) - 1}\x00"
    safe = html.escape(MERGE.sub(hold, text.strip()), quote=False)
    out = "".join("<p>" + link(p).replace("\n", "<br>") + "</p>" for p in re.split(r"\n\s*\n", safe))
    return re.sub("\x00(\\d+)\x00", lambda m: keep[int(m.group(1))], out)


def footer(b):
    """(who it is from and where they are, the line before the unsubscribe link, the word that is the link)"""
    name, addr = words(b["business"]), address(b)
    return (addr if addr.lower().startswith(name.lower()) else f"{name}, {addr}", *FOOT.get(words(b.get("language")).lower()[:2], FOOT["en"]))


def email_body(b, m):
    """The whole email as it goes in: the builder's words, then who sent it, where they are, and the way out."""
    who, out, link = footer(b)
    return email_html(m["body"]) + ('<p style="margin-top:28px;font-size:12px;line-height:1.5;color:#6b7280">' + html.escape(who, quote=False) + "<br>" + html.escape(out, quote=False) + f' <a href="{UNSUB}" style="color:#6b7280;text-decoration:underline">{link}</a></p>')


EMAIL_NAMES = {"subject": ("subject", "emailsubject"), "body": ("html", "body", "emailbody", "message", "content"),
               "from_name": ("fromname", "sendername"), "from_email": ("fromemail", "from", "senderemail")}


def flat(name):
    return re.sub(r"[^a-z]", "", str(name).lower().split(".")[-1])


def called(f):
    """A field's name in the account's own description of a step: it is under `field`."""
    return f.get("field") or f.get("name") or f.get("id")


def step_types(data):
    if isinstance(data, dict):
        for k in ("stepTypes", "data", "result", "results"):
            if k in data:
                return step_types(data[k])
    return data if isinstance(data, list) else []


def learn(types):
    """How this account writes an email step and a tag trigger, from its own list of step types. What cannot be read for certain is left
    out and said, never guessed: an automation that starts for everyone would be worse than one the builder connects by hand."""
    out, why = {}, []
    acts = [t for t in types if t.get("kind") == "action"]
    mail = [t for t in acts if t.get("type") in ("send_email", "email")]
    mail.sort(key=lambda t: t.get("type") != "email")
    for t in mail:
        by = {flat(called(f)): called(f) for f in t.get("fields") or []}
        got = {part: next((by[n] for n in names if n in by), None) for part, names in EMAIL_NAMES.items()}
        unknown = [called(f) for f in t.get("fields") or [] if f.get("required") and called(f) not in got.values()]
        if got["subject"] and got["body"] and not unknown:
            out["email"] = {"type": t["type"], **{k: v for k, v in got.items() if v}}
            break
        why.append(f"email step “{t.get('type')}”: " + ("it also requires " + ", ".join(map(str, unknown)) if unknown else "no subject or body field was found in its description"))
    if "email" not in out and not mail:
        why.append("email: the account listed no email step")
    for t in types:
        if t.get("kind") == "trigger" and t.get("type") in ("contact_tag", "contact_tag_added", "tag_added", "contact_tags_updated"):
            filters = t.get("triggerFilters") or t.get("triggerFiltersobject") or {}
            rows = (filters.get("definitions") or filters.get("fields")) if isinstance(filters, dict) else filters
            hit = [f for f in rows or [] if isinstance(f, dict) and flat(called(f)) in ("tagsadded", "tagadded")]
            if len(hit) == 1:
                f = hit[0]
                ops = [str(o.get("value") if isinstance(o, dict) else o) for o in f.get("operators") or []]
                op = next((o for o in ("index-of-true", "==", "is", "contains", "eq") if o in ops), None)
                if op:
                    out["trigger"] = {"type": t["type"], "field": called(f), "operator": op}
            if "trigger" not in out:
                why.append(f"trigger “{t.get('type')}”: how it names one tag is not clear from its description")
    return out, why


def clean_name(b, s):
    return f"{words(b['business'])}: {words(s['name'])}"[:200]


def workflow(b, s, shapes):
    """One sequence as a workflow definition: wait, message, wait, message. No trigger unless this account's way of naming one tag is known."""
    actions, em = [], shapes["email"]
    for n, m in enumerate(s["messages"], 1):
        w = m.get("wait")
        if w:
            actions.append({"id": f"wait-{n}", "type": "wait", "name": f"Wait {w['value']} {w['unit'] if w['value'] != 1 else w['unit'][:-1]}",
                            "attributes": {"type": "time", "startAfter": {"when": "after", "type": w["unit"], "value": w["value"]}}})
        if m["channel"] == "text":
            actions.append({"id": f"text-{n}", "type": "sms", "name": f"Text {n}", "attributes": {"body": words(m["body"])}})
        else:
            at = {em["subject"]: words(m["subject"]), em["body"]: email_body(b, m)}
            actions.append({"id": f"email-{n}", "type": em["type"], "name": f"Email {n}: {words(m['subject'])}"[:120], "attributes": at})
    trig, t = [], shapes.get("trigger")
    if t:
        trig = [{"type": t["type"], "name": f"Tag added: {s['tag']}", "conditions": [{"field": t["field"], "operator": t["operator"], "value": s["tag"]}]}]
    sender = {}
    if words(b.get("from_email")):      # the account does not use a sender's name that has no address beside it
        sender = {"senderAddress": {"from_email": words(b["from_email"]), **({"from_name": words(b["from_name"])} if words(b.get("from_name")) else {})}}
    return {"name": clean_name(b, s), "source": {"system": SOURCE}, "triggers": trig, "actions": actions,
            "edges": [{"from": x["id"], "to": y["id"]} for x, y in zip(actions, actions[1:])],
            "settings": {**sender, "allowReEntry": s.get("repeat") is True, "stopOnResponse": s.get("stop_on_reply", True) is not False, "timezone": "account",
                         "window": {"condition": "when", "start": "08:00", "end": "20:00", "days": []}},
            "folderName": FOLDER, "createFolderIfMissing": True}


def items(b):
    """Everything the build makes, in the order it is made: (key, kind, name)."""
    out = [("tag:" + s["tag"], "tag", s["tag"]) for s in b["sequences"]]
    if b.get("pipeline"):
        out.append(("pipeline", "pipeline", words(b["pipeline"]["name"])))
    out += [("workflow:" + s["tag"], "workflow", clean_name(b, s)) for s in b["sequences"]]
    out += [(f"post:{n}", "post", f"Post {n}") for n, _x in enumerate(b.get("social") or [], 1)]
    return out


def look_call(kind, loc):
    """The read that says what is already there."""
    q = "?" + urllib.parse.urlencode({"locationId": loc})
    return {"tag": ("GET", f"/locations/{loc}/tags", None), "pipeline": ("GET", "/opportunities/pipelines" + q, None),
            "workflow": ("GET", "/workflows/" + q, None),
            "post": ("POST", f"/social-media-posting/{loc}/posts/list", {"type": "all", "skip": "0", "limit": "100"})}[kind]


def names_in(kind, answer):
    """{name in lower case, or a post's words: id} from the account's own list."""
    a = answer or {}
    if kind == "tag":
        return {str(t.get("name", "")).lower(): t.get("id") or t.get("name") for t in a.get("tags") or []}
    if kind == "pipeline":
        return {str(p.get("name", "")).lower(): p.get("id") for p in a.get("pipelines") or []}
    if kind == "workflow":
        return {str(w.get("name", "")).lower(): w.get("id") or w.get("_id") for w in a.get("workflows") or []}
    posts = (a.get("results") or a).get("posts") or []
    return {words(p.get("summary")): p.get("_id") or p.get("id") for p in posts if words(p.get("summary"))}


def stages(names):
    """A stage for people who said no is worth nothing in the forecast. Left to itself, the account would count the last stage as the likeliest."""
    no = [bool(re.search(r"\b(not now|lost|no thanks|not a fit|closed no)\b", words(x), re.I)) for x in names]
    going, n, out = sum(not x for x in no), 0, []
    for i, x in enumerate(names):
        n += not no[i]
        out.append({"name": words(x), "position": i, "showInFunnel": True, "showInPieChart": True, "stageWinProbability": 0 if no[i] else round(100 * n / going)})
    return out


FIRST = ("facebook", "linkedin", "google", "gmb", "threads", "instagram", "community")
NO_SOCIAL = "The social posts wait: GoHighLevel keeps a draft post only once a social account is connected. The builder connects one in Marketing, then Social Planner, and says “Load my posts”."


def social_ready(st, loc, who=None):
    """What a draft post still needs: a connected social account to belong to, and the person it is made by. ("call", key, call, query, why), ("wait",) or ("go",)"""
    so = st.setdefault("social", {})
    if "accounts" not in so:
        return "call", "look:accounts", ("GET", f"/social-media-posting/{loc}/accounts", None), None, "Which social accounts are connected"
    if not so["accounts"]:
        return ("wait",)
    if who:
        so["user"] = who
    if not so.get("user"):
        if not so.get("company"):
            return "call", "look:place", ("GET", f"/locations/{loc}", None), None, "Which agency this account belongs to, to find the person who makes the posts"
        if "people" not in so:
            q = {"companyId": so["company"], "limit": "100"}
            return "call", "look:people", ("GET", "/users/search?" + urllib.parse.urlencode({**q, "locationId": loc}), None), q, "Who works in this account, because a post needs a person it is made by"
        if len(so["people"]) != 1:
            die(("No person could be found in this account" if not so["people"] else "More than one person works in this account: " + "; ".join(f"{p['name']} ({p['id']})" for p in so["people"]))
                + ". Ask the builder which one is them, and run it again with --user and that id. Everything but the posts is already in.", 3)
        so["user"] = so["people"][0]["id"]
    return ("go",)


def social_answer(st, rest, a, loc):
    so = st.setdefault("social", {})
    if rest == "accounts":
        rows = [x for x in (a.get("results") or a).get("accounts") or [] if x.get("id") and not x.get("deleted") and not x.get("isExpired")]
        rows.sort(key=lambda x: FIRST.index(x["platform"]) if x.get("platform") in FIRST else len(FIRST))
        so["accounts"] = [{"id": x["id"], "name": x.get("name") or "", "platform": x.get("platform") or ""} for x in rows]
    elif rest == "place":
        so["company"] = (a.get("location") or a).get("companyId")
        if not so["company"]:
            die("The account did not say which agency it belongs to, so the posts cannot be loaded. Everything but the posts is already in.", 3)
    else:
        so["people"] = [{"id": u["id"], "name": u.get("name") or " ".join(x for x in (u.get("firstName"), u.get("lastName")) if x)}
                        for u in a.get("users") or [] if u.get("id") and not u.get("deleted") and loc in ((u.get("roles") or {}).get("locationIds") or [])]


def make_call(b, key, loc, shapes, st=None):
    kind, _s, rest = key.partition(":")
    if kind == "tag":
        return "POST", f"/locations/{loc}/tags", {"name": rest}
    if kind == "pipeline":
        return "POST", "/opportunities/pipelines", {"name": words(b["pipeline"]["name"]), "locationId": loc, "showInFunnel": True, "showInPieChart": True, "stages": stages(b["pipeline"]["stages"])}
    if kind == "workflow":
        s = next(x for x in b["sequences"] if x["tag"] == rest)
        return "POST", "/workflows/?" + urllib.parse.urlencode({"locationId": loc}), workflow(b, s, shapes)
    return "POST", f"/social-media-posting/{loc}/posts", {"type": "post", "status": "draft", "accountIds": [st["social"]["accounts"][0]["id"]], "userId": st["social"]["user"],
                                                                    "summary": words(b["social"][int(rest) - 1]["text"])}


def lookup_name(b, key):
    kind, _s, rest = key.partition(":")
    return {"tag": lambda: rest.lower(), "pipeline": lambda: words(b["pipeline"]["name"]).lower(),
            "workflow": lambda: clean_name(b, next(x for x in b["sequences"] if x["tag"] == rest)).lower(),
            "post": lambda: words(b["social"][int(rest) - 1]["text"])}[kind]()


def new_id(kind, a):
    """The id in the account's answer to a create."""
    a = a if isinstance(a, dict) else {}
    if kind == "workflow":
        return a.get("workflowId") or a.get("id")
    if kind == "tag":
        return (a.get("tag") or a).get("id") or (a.get("meta") or {}).get("existingId")
    if kind == "pipeline":
        return (a.get("pipeline") or a).get("id")
    post = ((a.get("results") or {}).get("post") or a.get("post") or a)
    return post.get("_id") or post.get("id")


def not_off(kind, a):
    """A reason, when the account says it made something that is on."""
    if kind == "workflow" and str(a.get("status") or (a.get("definition") or {}).get("status") or "draft").lower() != "draft":
        return "the account says this automation is not a draft"
    if kind == "post":
        post = ((a.get("results") or {}).get("post") or a.get("post") or a)
        if str(post.get("status") or "draft").lower() != "draft":
            return "the account says this post is not a draft"
    return None


def ready(path, approved=True, addressed=True):
    b = load(path)
    fix, _look = problems(b, path, approved, addressed)
    if fix:
        for x in fix:
            print("FIX  " + x)
        die(f"{len(fix)} thing(s) to fix before anything is loaded.")
    return b


# ---- commands ---------------------------------------------------------------------------------------

def cmd_check(a):
    b = load(a.file)
    fix, look = problems(b, a.file, False)
    for x in fix:
        print("FIX  " + x)
    for x in look:
        print("LOOK  " + x)
    if fix:
        sys.exit(1)
    print("Every message is fit to load." + ("" if words(b.get("approved")) else " It is not loaded until the builder has read it and said yes: put their words in “approved” then."))


def count(b):
    ms = [m for s in b["sequences"] for m in s["messages"]]
    return sum(m["channel"] == "email" for m in ms), sum(m["channel"] == "text" for m in ms), len(b.get("social") or [])


def some(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def cmd_plan(a):
    b = ready(a.file, False, False)
    e, t, p = count(b)
    print(f"For {words(b['business'])}: {some(len(b['sequences']), 'automation')} holding {some(e, 'email')} and {some(t, 'text')}"
          + (f", {some(p, 'social post')}" if p else "") + (", and one pipeline" if b.get("pipeline") else "") + ". All of it goes in switched off.")
    for s in b["sequences"]:
        print(f"\n  {clean_name(b, s)}   starts when someone gets the tag “{s['tag']}”" + ("" if s.get("stop_on_reply", True) is False else ", stops when they reply"))
        for m in s["messages"]:
            w = m.get("wait")
            when = f"after {w['value']} {w['unit'] if w['value'] != 1 else w['unit'][:-1]}" if w else "right away"
            print(f"    {when:<16} {m['channel']:<6} {words(m.get('subject')) or words(m['body'])[:70]}")
    if b.get("pipeline"):
        print(f"\n  Pipeline {words(b['pipeline']['name'])}: " + ", ".join(b["pipeline"]["stages"]))
    for n, x in enumerate(b.get("social") or [], 1):
        print(f"\n  Post {n} (draft): {words(x['text'])[:90]}")
    print("\nNothing was changed. Show the builder the page, and load it only on their go-ahead.")


def cmd_page(a):
    b = ready(a.file, False, False)
    esc = lambda x: html.escape(str(x))  # noqa: E731
    para = lambda x: "".join(f"<p>{esc(p).replace(chr(10), '<br>')}</p>" for p in re.split(r"\n\s*\n", words(x)))  # noqa: E731
    e, t, p = count(b)
    who, out, link = footer(b)
    foot = (f"<p class=foot>{esc(who)}<br>{esc(out)} <u>{link}</u></p>" if not bad_address(b)
            else f"<p class=foot><b>Your mailing address goes here.</b> Emails cannot be loaded without one: a street address, a PO box or a registered private mailbox.<br>{esc(out)} <u>{link}</u></p>")
    o = [f"<h1>What goes into your account</h1><p class=lede>{esc(some(e, 'email'))}, {esc(some(t, 'text'))}" + (f" and {esc(some(p, 'social post'))}" if p else "")
         + f" for {esc(words(b['business']))}. Everything goes in switched off. Read it here, change what does not sound like you, and turn on only what you have checked.</p>"]
    for s in b["sequences"]:
        o.append(f"<section><h2>{esc(s['name'])}</h2><p class=how>Starts when someone gets the tag <b>{esc(s['tag'])}</b>." + ("" if s.get("stop_on_reply", True) is False else " Stops when they reply.") + "</p>")
        for m in s["messages"]:
            w = m.get("wait")
            when = f"{w['value']} {w['unit'] if w['value'] != 1 else w['unit'][:-1]} later" if w else "Right away"
            o.append(f"<article class={m['channel']}><header><span>{'Email' if m['channel'] == 'email' else 'Text'}</span><time>{when}</time></header>"
                     + (f"<h3>{esc(words(m['subject']))}</h3>" if m["channel"] == "email" else "") + para(m["body"]) + (foot if m["channel"] == "email" else "") + "</article>")
        o.append("</section>")
    if b.get("social"):
        o.append("<section><h2>Social posts</h2><p class=how>Saved as drafts in Social Planner. You pick the account, the picture and the day.</p>"
                 + "".join(f"<article class=post>{para(x['text'])}</article>" for x in b["social"]) + "</section>")
    css = ("body{margin:0;background:#f6f4ef;color:#1d2433;font:17px/1.6 Georgia,serif}main{max-width:760px;margin:0 auto;padding:48px 22px 80px}h1{font-size:36px;line-height:1.15;margin:0 0 12px}"
           ".lede{font-size:19px;color:#465066}h2{font-size:25px;margin:46px 0 4px}h3{font-size:19px;margin:0 0 8px}.how{color:#5b6477;margin:0 0 16px}article{background:#fff;border:1px solid #e2ddd1;border-radius:12px;"
           "padding:18px 22px;margin:0 0 14px}article.text{border-left:5px solid #2f7d6b}article.email{border-left:5px solid #b9762b}header{display:flex;justify-content:space-between;font:600 13px system-ui,sans-serif;"
           "color:#5b6477;margin-bottom:10px}article p{margin:0 0 12px}article p:last-child{margin:0}.foot{font:13px/1.5 system-ui,sans-serif;color:#5b6477;border-top:1px solid #e2ddd1;padding-top:10px}@media print{body{background:#fff}article{break-inside:avoid}}")
    Path(a.out).write_text(f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>What goes into your account</title><style>{css}</style><main>{''.join(o)}</main></html>", encoding="utf-8")
    print(f"Saved {a.out}. Show it to the builder.")


def save_shapes(path, types):
    got, why = learn(types)
    if "email" not in got:
        die("The account's description of its email step could not be used, so nothing was made. " + " ".join(why) + " Tell support: the email step has changed.", 3)
    write_side(path, "shapes.json", got)
    for x in why:
        print("NOTE  " + x)
    print("Read how this account writes its steps." + ("" if "trigger" in got else " The starting tag of each automation is the builder's to connect: the report says how."))
    return got


def cmd_shapes(a):
    ready(a.file)
    try:
        data = json.loads(Path(a.source).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        die(f"Cannot read {a.source}: {e}")
    save_shapes(a.file, step_types(data))


def location(st, a):
    loc = getattr(a, "location", None) or st.get("location")
    if not loc:
        die("Which account? Pass --location with the id of the builder's own account, from the connector's list of accounts. Say its name to the builder and wait for their yes first.")
    if not re.fullmatch(r"[A-Za-z0-9]{10,40}", str(loc)):
        die("That does not look like an account id.")
    if st.get("location") and st["location"] != loc:
        die("This build already went to another account. Use a new folder for a second account, so nothing is mixed up.")
    return loc


def cmd_next(a):
    b, st = ready(a.file), read_side(a.file, "build_state.json")
    shapes = read_side(a.file, "shapes.json")
    loc = location(st, a)
    if st.get("location") != loc:
        st["location"] = loc
        write_side(a.file, "build_state.json", st)

    def say(key, body, why, query=None):
        """The one call to make, ready to hand to the connector's execute_operation as it stands."""
        op = OPS.get(key) or OPS[key.partition(":")[0]]
        body = {k: v for k, v in body.items() if k != "locationId"} if body else None      # the connector puts the account in itself
        params = {**({"query": query} if query else {}), **({"body": body} if body else {})}
        run = {"operationId": op, "locationId": loc, "params": params, "reason": why}
        if body:
            fresh = str(time.time()) if key.startswith("look:") else ""
            run["idempotencyKey"] = hashlib.sha256((loc + key + json.dumps(body, sort_keys=True) + fresh).encode()).hexdigest()[:32]
        print(json.dumps({"key": key, "execute_operation": run}, indent=1, ensure_ascii=False))
    if not shapes.get("email"):
        say("shapes", None, "How this account writes an email step and a tag trigger", STEPS)
        return
    done, seen = st.setdefault("done", {}), st.setdefault("seen", {})
    for key, kind, name in items(b):
        if key in done:
            continue
        if kind == "post":
            need = social_ready(st, loc, getattr(a, "user", None))
            write_side(a.file, "build_state.json", st)
            if need[0] == "wait":
                print("DONE  Everything else is in the account, switched off. " + NO_SOCIAL + " Run report.")
                return
            if need[0] == "call":
                say(need[1], None, need[4], need[3])
                return
        if kind not in seen:
            say("look:" + kind, look_call(kind, loc)[2], f"What the account already has, so no {KIND[kind]} is made twice")
            return
        if lookup_name(b, key) in seen[kind]:
            done[key] = {"id": seen[kind][lookup_name(b, key)], "was_there": True, "name": name}
            write_side(a.file, "build_state.json", st)
            continue
        say(key, make_call(b, key, loc, shapes, st)[2], f"Make the {KIND[kind]} “{name}”" + (", switched off" if kind == "workflow" else ", as a draft" if kind == "post" else ""))
        return
    print("DONE  Everything is in the account, switched off. Run report.")


def refused(kind, a):
    """A plain reason when the answer is an error, or None."""
    text = json.dumps(a)
    if "WORKFLOW_API_NOT_ENABLED_FOR_LOCATION" in text:
        return LABS
    if a.get("success") is False:
        e = a.get("error") or a.get("message") or a.get("data") or "no reason was given"
        return "GoHighLevel said no: " + (str(e.get("message") or json.dumps(e)) if isinstance(e, dict) else str(e))
    code = a.get("statusCode") or a.get("status_code") or (a.get("status") if isinstance(a.get("status"), int) else None)
    if isinstance(code, int) and code >= 400 and not (kind == "tag" and (a.get("meta") or {}).get("existingId")):
        m = a.get("message")
        return "GoHighLevel said no: " + ("; ".join(map(str, m)) if isinstance(m, list) else str(m or code))
    return None


def take(path, b, st, key, a):
    """Record one answer. The same rules hold however the call was made."""
    if not isinstance(a, dict):
        die("The answer must be the JSON object the account sent back.")
    head, _s, rest = key.partition(":")
    why = refused(head, a)
    if isinstance(a.get("data"), dict):      # the connector puts the account's own answer inside `data`
        a = a["data"]
        why = why or refused(head, a)
    if why:
        die(why, 4)
    done, seen = st.setdefault("done", {}), st.setdefault("seen", {})
    if head == "look" and rest in ("accounts", "place", "people"):
        social_answer(st, rest, a, st.get("location"))
    elif head == "look":
        seen[rest] = names_in(rest, a)
    elif head == "check":
        if a.get("valid") is not True:
            errs = [str(e.get("message") if isinstance(e, dict) else e) for e in a.get("errors") or []]
            die("The account would not take this automation, so it was not made: " + ("; ".join(errs) or "no reason was given") + ".", 4)
        notes = [str(w.get("message") if isinstance(w, dict) else w) for w in a.get("warnings") or []]
        st.setdefault("valid", []).append(rest)
        if notes:
            st.setdefault("notes", {})[rest] = notes
    else:
        match = next((i for i in items(b) if i[0] == key), None)
        if not match:
            die(f"{key} is not part of this build.")
        got = new_id(match[1], a)
        if not got and match[1] != "tag":
            die("The answer names no id, so it is not certain this was made. Do not send it again. Run `recheck`, then `next`: it looks in the account first.", 5)
        on = not_off(match[1], a)
        if on:
            st.setdefault("alarm", []).append(match[2])
        done[key] = {"id": got or match[2], "was_there": False, "name": match[2]}
        write_side(path, "build_state.json", st)
        if on:
            die(f"STOP  {match[2]}: {on}. Tell the builder now, and have them switch it off in their account before anything else is done.", 6)
    write_side(path, "build_state.json", st)


def cmd_did(a):
    b, st = ready(a.file), read_side(a.file, "build_state.json")
    if a.id:
        if a.key.startswith(("look:", "check:")) or not re.fullmatch(r"[A-Za-z0-9_-]{2,60}", a.id):
            die("--id is only for something that was just made: the id the account gave it.")
        if a.key.startswith(("workflow:", "post:")) and not a.status:
            die("Also pass --status with the status the account gave back, word for word. It is how something that is on gets noticed.")
        ans = {"workflowId": a.id, "id": a.id, "status": a.status or "draft"}
    elif a.answer:
        try:
            ans = json.loads(Path(a.answer).read_text(encoding="utf-8")) if a.answer != "-" else json.loads(sys.stdin.read())
        except (OSError, ValueError) as e:
            die(f"Cannot read the answer: {e}")
    else:
        die("Pass --answer with the account's answer, or --id and --status for something that was just made.")
    take(a.file, b, st, a.key, ans)
    print("Recorded.")


def cmd_recheck(a):
    st = read_side(a.file, "build_state.json")
    st["seen"], st["social"] = {}, {}
    write_side(a.file, "build_state.json", st)
    print("The account will be looked at again before anything else is made.")


class Unsure(Exception):
    pass


def http(base, token, method, path, body, write):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    for attempt in range(4):
        req = urllib.request.Request(base + path, data=data, method=method, headers={
            "Authorization": "Bearer " + token, "Version": VERSION, "Accept": "application/json", "Content-Type": "application/json", "User-Agent": "AIMomentumStudio-build/1"})
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            text = e.read().decode("utf-8", errors="replace")
            if e.code == 429 and attempt < 3:
                time.sleep(float(os.environ.get("GHL_BUILD_WAIT", "10")))      # refused before it was read, so sending it again is safe
                continue
            if e.code >= 500:
                if write:
                    raise Unsure(str(e.code))
                time.sleep(min(2.0, float(os.environ.get("GHL_BUILD_WAIT", "10"))))
                continue
            try:
                out = json.loads(text)
            except ValueError:
                out = {"message": text[:300]}
            if e.code in (401, 403) and "WORKFLOW_API_NOT_ENABLED" not in text:
                die("Stopped: " + ghl_push.plain(f"{e.code}: {out.get('message', '')}") + " Nothing more was made. The build also needs these ticked on the integration: "
                    "View and Edit Workflows, View and Edit Tags, View Opportunities, Create Pipelines, View and Edit Social Planner Posts, View Social Planner Accounts, View Users.", 4)
            out["statusCode"] = e.code
            return out
        except (urllib.error.URLError, OSError) as e:
            if write:
                raise Unsure(str(e))
            time.sleep(min(2.0, float(os.environ.get("GHL_BUILD_WAIT", "10"))))
    die("GoHighLevel did not answer. What is already in the account stays, and running this again carries on from here.", 4)


def cmd_push(a):
    b, st = ready(a.file), read_side(a.file, "build_state.json")
    token, loc, base = ghl_push.account(a)
    a.location = loc
    location(st, a)
    info = http(base, token, "GET", f"/locations/{loc}", None, False)
    name = (info.get("location") or info).get("name") or "unnamed account"
    if not a.yes:
        cmd_plan(a)
        die(f"\nThis would go into the account “{name}”. Run it with --yes only after the builder has read the page and said go.")
    st["location"], st["account"] = loc, name
    write_side(a.file, "build_state.json", st)
    shapes = read_side(a.file, "shapes.json")
    q = urllib.parse.urlencode({"locationId": loc})
    if not shapes.get("email"):
        ans = http(base, token, "GET", "/workflows/step-types?" + q + "&" + urllib.parse.urlencode(STEPS), None, False)
        why = refused("workflow", ans)
        if why:
            die(why, 4)
        shapes = save_shapes(a.file, step_types(ans))
    st["seen"], st["social"] = {}, {}
    for key, kind, title in items(b):
        if key in st.setdefault("done", {}):
            continue
        if kind == "post":
            need = social_ready(st, loc, a.user)
            while need[0] == "call":
                take(a.file, b, st, need[1], http(base, token, *need[2], False))
                need = social_ready(st, loc, a.user)
            if need[0] == "wait":
                break
        if kind not in st["seen"]:
            m, p, body = look_call(kind, loc)
            take(a.file, b, st, "look:" + kind, http(base, token, m, p, body, False))
        nm = lookup_name(b, key)
        if nm in st["seen"][kind]:
            st["done"][key] = {"id": st["seen"][kind][nm], "was_there": True, "name": title}
            write_side(a.file, "build_state.json", st)
            continue
        m, p, body = make_call(b, key, loc, shapes, st)
        if kind == "workflow" and key not in st.setdefault("valid", []):
            take(a.file, b, st, "check:" + key, http(base, token, "POST", "/workflows/definition/validate?" + q, body, False))
        try:
            take(a.file, b, st, key, http(base, token, m, p, body, True))
        except Unsure:
            # The answer was lost. Look before doing anything: a second copy would be worse than a pause.
            time.sleep(min(5.0, float(os.environ.get("GHL_BUILD_WAIT", "10"))))
            lm, lp, lb = look_call(kind, loc)
            take(a.file, b, st, "look:" + kind, http(base, token, lm, lp, lb, False))
            if nm not in st["seen"][kind]:
                die(f"GoHighLevel's answer about “{title}” was lost, and it does not show in the account yet. Nothing was sent twice. Wait a minute and run this again.", 5)
            st["done"][key] = {"id": st["seen"][kind][nm], "was_there": False, "name": title}
            write_side(a.file, "build_state.json", st)
        time.sleep(a.pause)
    print(f"Done. Everything is in “{name}”, switched off.")
    cmd_report(a)


def cmd_report(a):
    b, st, shapes = ready(a.file), read_side(a.file, "build_state.json"), read_side(a.file, "shapes.json")
    done, all_ = st.get("done", {}), items(b)
    e, t, _p = count(b)
    left = [x for x in all_ if x[0] not in done]
    waiting = [x for x in left if x[1] == "post"] if (st.get("social") or {}).get("accounts") == [] else []
    left = [x for x in left if x not in waiting]
    o = ["# What is in your GoHighLevel account", "", f"Account: {st.get('account') or st.get('location') or 'not chosen yet'}.", ""]
    o += ["**Everything below is switched off. Nothing has been sent or posted.**" if not left else f"**Not finished: {some(len(left), 'thing')} still to load.** Everything already there is switched off, and nothing has been sent or posted.", ""]
    if st.get("alarm"):
        o += ["**Switch these off now:** " + ", ".join(st["alarm"]) + ". The account said they were not drafts.", ""]
    for kind, title in (("workflow", "Automations"), ("post", "Social posts, as drafts"), ("pipeline", "Pipeline"), ("tag", "Tags")):
        rows = [x for x in all_ if x[1] == kind and x[0] in done]
        if rows:
            o += [f"## {title}", ""] + [f"- {done[k]['name']}" + (" (was already there, left as it is)" if done[k]["was_there"] else "") for k, _kd, _n in rows] + [""]
    if waiting:
        o += [f"## {some(len(waiting), 'social post').capitalize()}, not loaded yet", "", "GoHighLevel keeps a draft post only once a social account is connected. Your posts are on the page “What goes into your account”. Connect an account (last step below), then say **“Load my posts”**.", ""]
    if left:
        o += ["## Still to load", ""] + [f"- {n}" for _k, _kd, n in left] + [""]
    steps = [f"Open **Automation**, then the folder **{FOLDER}**, and read each one with your own eyes."]
    if not shapes.get("trigger"):
        steps.append("In each automation, add what starts it: **Add New Trigger**, then **Contact Tag**, then **Tag added**, then the tag: " + "; ".join(f"{s['name']} starts on `{s['tag']}`" for s in b["sequences"]) + ".")
    steps.append("Decide who gets each one. An automation starts when a contact gets its tag: " + "; ".join(f"`{x['tag']}` starts {x['name']}" for x in b["sequences"])
                 + ". You can add a tag by hand on any contact. For people who fill in your sign-up form, open that automation, press **Add New Trigger**, choose **Form Submitted** and pick your form.")
    steps.append("Connect the address your emails come from: **Settings**, then **Email Services**." + ("" if words(b.get("from_email")) else " Then open each automation's own **Settings** and put in your name and that address, so people see who is writing.") + " Then send yourself each email.")
    if e:
        steps.append(f"Check the foot of each email: your address ({address(b)}) and the word {footer(b)[2]}, which is each reader's own link. GoHighLevel can add a link of its own as well (**Settings**, then **Business Profile**, then **Include Unsubscribe Link**), so you may see two. Leave that switch on unless every email you send from this account has its own link.")
    if t:
        steps.append("For the texts: get a number under **Settings**, then **Phone System**, and finish the carrier registration there. Add an optional phone number and a box to agree to texts to your sign-up form. Texts do not go out until you are approved, and only to people who ticked it.")
    steps.append("Turn an automation on with the **Publish** switch at the top right, one at a time, starting with a test contact that is you.")
    if waiting:
        steps.append("In **Marketing**, then **Social Planner**, connect one social account. Then say **“Load my posts”**, and they go in as drafts.")
    elif b.get("social"):
        steps.append("In **Marketing**, then **Social Planner**, open each draft, pick the account, add a picture and choose the day.")
    o += ["## What only you can do", ""] + [f"{i}. {s}" for i, s in enumerate(steps, 1)] + [""]
    p = side(a.file, "GHL_Build_Report.md")
    p.write_text("\n".join(o), encoding="utf-8")
    print("\n".join(o))
    print(f"Saved as {p.name}.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("check", cmd_check), ("plan", cmd_plan), ("page", cmd_page), ("shapes", cmd_shapes), ("next", cmd_next), ("did", cmd_did),
                     ("recheck", cmd_recheck), ("push", cmd_push), ("report", cmd_report)):
        p = sub.add_parser(name)
        p.add_argument("file")
        if name == "page":
            p.add_argument("out")
        if name == "shapes":
            p.add_argument("--from", dest="source", required=True)
        if name == "next":
            p.add_argument("--location", help="the id of the builder's own account")
            p.add_argument("--user", help="the id of the person the posts are made by, when more than one works in the account")
        if name == "did":
            p.add_argument("key")
            p.add_argument("--id", help="for something just made: the id in the account's answer")
            p.add_argument("--status", help="for something just made: the status in the account's answer, word for word")
            p.add_argument("--answer", help="a file holding the account's answer, or - to read it from standard input")
        if name == "push":
            p.add_argument("--env", default=".env")
            p.add_argument("--yes", action="store_true", help="the builder has read every message and said go")
            p.add_argument("--user", help="the id of the person the posts are made by, when more than one works in the account")
            p.add_argument("--pause", type=float, default=1.1, help=argparse.SUPPRESS)
        p.set_defaults(fn=fn)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
