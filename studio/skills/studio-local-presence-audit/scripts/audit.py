#!/usr/bin/env python3
"""Local Presence Audit: what a nearby customer finds when they look for one local business, and what to fix first.

  audit.py new   SLUG --name "Rosa's Bakery" --category bakery --town "Mesa, AZ" [--url https://...]
                                    start Audits/SLUG/audit.json with every check from the catalog marked not checked
  audit.py preparer Audits/SLUG/audit.json [--replace]
                                    fill in who prepared it from the builder's own Studio File and brand kit (done by `new`
                                    as well): business name, booking link, colors and logo. Never the audited business
  audit.py site  URL [--into Audits/SLUG/audit.json]
                                    measure the home page (secure, phone layout, speed, tap-to-call, form or booking,
                                    business details marked up for search). Prints the facts; with --into, records them
  audit.py check Audits/SLUG/audit.json
                                    FIX lines for anything unsupported, LOOK lines to read again. Run until no FIX is left
  audit.py dossier Audits/SLUG/audit.json [--style classified|plain] [--view client|builder] [--since OLDER.json]
                                    the page: Audits/_site/<private address>/index.html. Refuses while a FIX remains.
                                    --since adds "what changed" against an earlier audit of the same business
  audit.py plan  Audits/SLUG/audit.json [--replace]
                                    write a twelve-month plan into the audit from the findings, for the builder to edit
  audit.py leave Audits/SLUG/audit.json
                                    a one-page sheet to print and hand over: Audits/SLUG/leave-behind.html
  audit.py batch LIST.csv           start an audit for every business in a list (columns: name, category, town, url)
                                    and measure each website. The other checks are still made one business at a time
  audit.py index                    Audits/index.html: every audit on this computer, with its counts and its page.
                                    It stays on this computer and is never published
  audit.py gaps  Audits/SLUG/audit.json
                                    the problems found that no AI Momentum Studio tool fixes yet, as labels for studio_report
  audit.py catalog                  every check, how it is made, and the tool that fixes it

The rule the whole tool rests on: nothing on the page is estimated. A check is `ok`, `problem` or `not_checked`.
`ok` and `problem` each carry what was seen, where, and on what date. A number without a source is refused.
What could not be checked is shown as not checked, never guessed.

`site` goes online to the one address it is given and nowhere else. The other commands stay on this computer.
Standard library only.
"""
import argparse, base64, csv, html, json, re, secrets, shutil, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import qr  # noqa: E402  (the QR drawing that sits beside this file)
CATALOG = json.loads((HERE.parent / "assets" / "findings.json").read_text(encoding="utf-8"))
FINDINGS = {f["id"]: f for f in CATALOG["findings"]}
STATUSES = ("ok", "problem", "not_checked")
BOOKING = ("calendly.com", "acuityscheduling.com", "squareup.com/appointments", "square.site", "booksy.com", "vagaro.com", "mindbodyonline.com",
           "leadconnectorhq.com", "msgsndr.com", "setmore.com", "simplybook", "opentable.com", "resy.com", "toasttab.com", "housecallpro.com", "jobber")
TRACKERS = (("Google Analytics", ("googletagmanager.com/gtag", "google-analytics.com", "gtag(")), ("Google Tag Manager", ("googletagmanager.com/gtm", "gtm.start")),
            ("Meta Pixel", ("connect.facebook.net", "fbq(")), ("Plausible", ("plausible.io",)), ("Fathom", ("usefathom.com",)), ("Microsoft Clarity", ("clarity.ms",)),
            ("Hotjar", ("hotjar.com",)), ("TikTok Pixel", ("analytics.tiktok.com",)), ("Cloudflare Web Analytics", ("static.cloudflareinsights.com",)))
NEWSLETTER = ("mailchimp.com", "list-manage.com", "klaviyo.com", "convertkit.com", "kit.com", "constantcontact.com", "flodesk.com", "beehiiv.com", "substack.com", "mailerlite.com")
SOCIAL = ("facebook.com", "instagram.com", "tiktok.com", "youtube.com", "linkedin.com", "x.com", "twitter.com", "yelp.com", "nextdoor.com")
LEFTOVER = re.compile(r"\[needs you|\[draft\]|\bTBD\b|lorem ipsum|\bXX+\b|(?-i:\bYOUR[- ][A-Z])", re.I)
PROMISE = re.compile(r"\bguarantee[ds]?\b|\bwill (?:double|triple)\b|\b#1\b|\bnumber one\b", re.I)
DASH = re.compile("[\u2013\u2014]")


# ---------------------------------------------------------------- measuring a website
class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.h1, self.meta, self.links, self.forms, self.iframes, self.imgs, self.noalt = "", [], {}, [], 0, [], 0, 0
        self.ld, self._in, self._buf, self.text = [], None, [], []
        self.scripts, self.inline, self.videos, self.email_inputs, self.inputs = [], [], 0, 0, 0

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower()
            if key:
                self.meta[key] = a.get("content", "")
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])
        elif tag == "form":
            self.forms += 1
        elif tag == "input":
            self.inputs += 1 if a.get("type", "text").lower() not in ("hidden", "submit", "button") else 0
            self.email_inputs += 1 if a.get("type", "").lower() == "email" or "email" in (a.get("name", "") + a.get("placeholder", "")).lower() else 0
        elif tag == "video":
            self.videos += 1
        elif tag == "iframe" and a.get("src"):
            self.iframes.append(a["src"])
        elif tag == "img":
            self.imgs += 1
            self.noalt += 0 if a.get("alt", "").strip() else 1
        elif tag in ("title", "h1"):
            self._in, self._buf = tag, []
        elif tag == "script":
            if a.get("src"):
                self.scripts.append(a["src"])
            self._in, self._buf = ("ld" if "ld+json" in a.get("type", "") else "js"), []
        elif tag == "style":
            self._in, self._buf = "skip", []

    def handle_endtag(self, tag):
        if self._in == "title" and tag == "title":
            self.title = " ".join("".join(self._buf).split())
        elif self._in == "h1" and tag == "h1":
            self.h1.append(" ".join("".join(self._buf).split()))
        elif self._in == "ld" and tag == "script":
            self.ld.append("".join(self._buf))
        elif self._in == "js" and tag == "script":
            self.inline.append("".join(self._buf)[:20000])
        if tag in ("title", "h1", "script", "style"):
            self._in = None

    def handle_data(self, data):
        if self._in:
            self._buf.append(data)
        if self._in in (None, "h1"):
            self.text.append(data)


def ld_types(blocks):
    """Every @type in the page's structured data, and whether hours, an address and a phone are marked up."""
    types, has = set(), {"hours": False, "address": False, "phone": False}

    def walk(o):
        if isinstance(o, dict):
            t = o.get("@type")
            for x in (t if isinstance(t, list) else [t]):
                if isinstance(x, str):
                    types.add(x)
            has["hours"] |= bool(o.get("openingHours") or o.get("openingHoursSpecification"))
            has["address"] |= bool(o.get("address"))
            has["phone"] |= bool(o.get("telephone"))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    for b in blocks:
        try:
            walk(json.loads(b))
        except ValueError:
            pass
    return sorted(types), has


def measure(url, timeout=25):
    if not re.match(r"https?://", url):
        url = "https://" + url
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; AIMomentumStudio-audit/1)", "Accept": "text/html,*/*"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw, final, status = r.read(3_000_000), r.geturl(), r.status
    except urllib.error.HTTPError as e:
        return {"url": url, "reached": False, "why": f"the site answered with an error ({e.code})", "seen": date.today().isoformat()}
    except (urllib.error.URLError, OSError, ValueError) as e:
        return {"url": url, "reached": False, "why": f"the site could not be reached ({getattr(e, 'reason', e)})", "seen": date.today().isoformat()}
    secs = round(time.time() - t0, 2)
    p = Page()
    try:
        p.feed(raw.decode("utf-8", errors="replace"))
    except Exception:
        pass
    text = " ".join(" ".join(p.text).split())
    tel = sorted({l[4:].strip() for l in p.links if l.lower().startswith("tel:")})
    phones = sorted(set(re.findall(r"(?<![\d.])(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)", text)))[:3]
    hosts = lambda items: sorted({h for l in items for h in [urllib.parse.urlsplit(l).netloc.lower().removeprefix("www.")] if h})
    link_hosts, frame_hosts = hosts(p.links), hosts(p.iframes)
    booking = sorted({b for b in BOOKING for l in p.links + p.iframes if b in l.lower()})
    types, has = ld_types(p.ld)
    code = " ".join(p.scripts + p.inline).lower()
    tags = [name for name, marks in TRACKERS for mk in marks if mk in code]
    tags = sorted(set(tags))
    video_hosts = sorted({v for v in ("youtube.com", "youtube-nocookie.com", "youtu.be", "vimeo.com", "wistia", "loom.com") for l in p.iframes if v in l.lower()})
    signup = sorted({n for n in NEWSLETTER for l in p.links + p.iframes + p.scripts if n in l.lower()})
    return {
        "url": url, "final_url": final, "reached": True, "status": status, "seen": date.today().isoformat(),
        "secure": final.lower().startswith("https://"), "seconds_to_answer": secs, "page_kb": round(len(raw) / 1024),
        "phone_layout": "viewport" in p.meta, "title": p.title[:160], "description": p.meta.get("description", "")[:300],
        "headline": (p.h1[0] if p.h1 else "")[:200], "headlines": len(p.h1),
        "tap_to_call": tel, "phone_numbers_in_text": phones,
        "forms": p.forms, "booking_tools": booking,
        "email_fields": p.email_inputs, "form_fields": p.inputs, "newsletter_tools": signup,
        "tracking_tags": tags, "videos_on_page": p.videos + len(video_hosts), "video_from": video_hosts,
        "maps_link": any("google.com/maps" in l or "goo.gl/maps" in l or "maps.app.goo.gl" in l or "g.page" in l for l in p.links + p.iframes),
        "social_profiles": [s for s in SOCIAL if any(s == h or h.endswith("." + s) for h in link_hosts)],
        "structured_data_types": types, "marks_up_hours": has["hours"], "marks_up_address": has["address"], "marks_up_phone": has["phone"],
        "images": p.imgs, "images_without_description": p.noalt, "embedded_from": frame_hosts[:8],
        "note": "Measured once, from one place, at one moment. Speed is how long the server took to send the home page to this computer; "
                "it is not a full speed test. Only the home page was read.",
    }


def site_suggestions(m):
    """What the measurement supports for the catalog's `site` checks. The session still reads the page for the ones that need judgment."""
    if not m.get("reached"):
        return {"site-works-on-phone": ("problem", m["why"])}
    out = {}
    bad = [w for ok, w in ((m["secure"], "no secure connection"), (m["phone_layout"], "no phone layout declared"),
                           (m["seconds_to_answer"] <= 4, f"took {m['seconds_to_answer']} seconds to answer")) if not ok]
    out["site-works-on-phone"] = ("problem", "; ".join(bad)) if bad else ("ok", f"secure, phone layout declared, answered in {m['seconds_to_answer']} seconds")
    if m["tap_to_call"]:
        out["tap-to-call"] = ("ok", "tap-to-call link found: " + m["tap_to_call"][0])
    elif m["phone_numbers_in_text"]:
        out["tap-to-call"] = ("problem", "a phone number is on the page as plain text, not as a tap-to-call link")
    else:
        out["tap-to-call"] = ("problem", "no phone number found on the home page")
    if m["forms"] or m["booking_tools"]:
        out["booking-or-form"] = ("ok", ("booking tool: " + ", ".join(m["booking_tools"])) if m["booking_tools"] else f"{m['forms']} form(s) on the home page")
    else:
        out["booking-or-form"] = ("problem", "no form and no booking tool on the home page")
    out["tracking-installed"] = ("ok", "found on the home page: " + ", ".join(m["tracking_tags"])) if m["tracking_tags"] else ("problem", "no visitor-counting or ad-tracking tag found on the home page")
    if m["videos_on_page"]:
        out["video-present"] = ("ok", "a video is on the home page" + (" (" + ", ".join(m["video_from"]) + ")" if m["video_from"] else ""))
    if m["newsletter_tools"] or (m["email_fields"] and m["form_fields"] <= 2):
        out["email-signup"] = ("ok", ("email sign-up through " + ", ".join(m["newsletter_tools"])) if m["newsletter_tools"] else "a short email sign-up form is on the home page")
    return out


# ---------------------------------------------------------------- the audit file
def load(path):
    try:
        a = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"Cannot read the audit file: {e}")
    if not isinstance(a, dict) or "findings" not in a:
        sys.exit("That is not an audit file. Start one with: audit.py new SLUG --name ... --category ... --town ...")
    return a


def save(path, a):
    Path(path).write_text(json.dumps(a, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def find_up(name, start=None, levels=4):
    d = Path(start or ".").resolve()
    for _ in range(levels):
        if (d / name).exists():
            return d / name
        if d.parent == d:
            break
        d = d.parent
    return None


def preparer_from_files(audit_dir, start=None):
    """Who prepared it, read from the builder's own Studio File and brand kit. Returns (fields, where each came from).
    Only what is written there is used; a blank or a placeholder is left out."""
    got, src = {}, {}
    bf = find_up("STUDIO_FILE.md", start)
    if bf:
        text = bf.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"^\*\*Business:\*\*[ \t]*(.+?)[ \t]*$", text, re.M)
        if m and not re.fullmatch(r"\[.*\]|—|-|", m.group(1).strip()):
            got["name"], src["name"] = m.group(1).strip()[:80], bf.name
        m = re.search(r"^- \*\*How someone books or buys[^*]*\*\*[ \t]*(.*)$", text, re.M)
        link = re.search(r"https://[^\s)>\]]+", m.group(1)) if m else None
        if link:
            got["cta_url"], got["cta_label"] = link.group(0).rstrip(".,;"), "Book a time to talk"
            src["cta_url"] = bf.name + " (how someone books or buys)"
        mail = re.search(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", m.group(1)) if m else None
        if mail:
            got["contact"], src["contact"] = mail.group(0), bf.name
    tk = find_up("Design/System/tokens.json", start)
    if tk:
        try:
            t = json.loads(tk.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            t = {}
        col, br = t.get("color") or {}, t.get("brand") or {}
        for field, key in (("accent", "accent"), ("ink", "ink"), ("paper", "bg")):
            if re.fullmatch(r"#[0-9a-fA-F]{6}", str(col.get(key, ""))):
                got[field], src[field] = col[key], "brand kit"
        if br.get("name") and "name" not in got:
            got["name"], src["name"] = str(br["name"])[:80], "brand kit"
        for field, key in (("logo", "on_light"), ("logo_dark", "on_dark")):
            rel = (br.get("logo") or {}).get(key)
            f = (tk.parent / rel).resolve() if rel else None
            if f and f.is_file() and f.suffix.lower() in IMG and f.stat().st_size <= 2_500_000:
                name = ("preparer-logo" if field == "logo" else "preparer-logo-dark") + f.suffix.lower()
                shutil.copyfile(f, Path(audit_dir) / name)
                got[field], src[field] = name, "brand kit"
    return got, src


def apply_preparer(audit, audit_dir, replace=False, start=None):
    got, src = preparer_from_files(audit_dir, start)
    pb = audit.setdefault("prepared_by", {})
    used = {}
    had_button = bool(str(pb.get("cta_url", "")).strip())
    for k, v in got.items():
        if k == "cta_label" and had_button and not replace:          # the builder's own button keeps its own words
            continue
        if replace or not str(pb.get(k, "")).strip():
            pb[k] = v
            if k in src:
                used[k] = src[k]
    return used


def cmd_preparer(a):
    audit = load(a.file)
    used = apply_preparer(audit, Path(a.file).resolve().parent, a.replace)
    save(a.file, audit)
    pb = audit["prepared_by"]
    missing = [k for k in ("name", "cta_url") if not pb.get(k)]
    print(json.dumps({"filled_from": used, "prepared_by": {k: pb.get(k, "") for k in ("name", "contact", "cta_label", "cta_url", "accent", "logo", "logo_dark")}, "still_empty": missing,
                      "note": "Filled from the builder's own Studio File and brand kit, where they had it. Nothing was made up: ask the builder for anything still empty. "
                              "The button's words are a plain default; change them to the builder's own."}, indent=1))


def cmd_new(a):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,50}", a.slug):
        sys.exit("The slug is lower-case letters, digits and hyphens, for example rosas-bakery.")
    folder = Path("Audits") / a.slug
    f = folder / "audit.json"
    if f.exists():
        sys.exit(f"{f} already exists. Open it, or choose another slug.")
    folder.mkdir(parents=True, exist_ok=True)
    audit = {
        "catalog_version": CATALOG["version"], "compiled": date.today().isoformat(), "address": secrets.token_urlsafe(9).lower().replace("_", "-"),
        "business": {"name": a.name, "category": a.category, "town": a.town, "url": a.url or "", "summary": "", "known_for": "",
                     "rating": None, "reviews": None, "rating_source": "", "rating_on": "", "screenshot": "", "photo": "", "photo_credit": ""},
        "prepared_by": {"name": "", "contact": "", "accent": "", "ink": "", "paper": "", "logo": "", "logo_dark": "", "video": "", "cta_label": "", "cta_url": ""},
        "permission": {"owner_agreed": False, "note": ""},
        "site": None,
        "rivals": [],
        "ai_answers": [],
        "findings": {fid: {"status": "not_checked", "seen": "", "source": "", "on": ""} for fid in FINDINGS},
        "plan": [],
        "offer": {"monthly": "", "annual": "", "note": ""},
        "published_url": "",
    }
    used = apply_preparer(audit, folder)
    save(f, audit)
    if not getattr(a, "quiet", False):
        print(f"Started {f}. Every check is marked not checked. "
              + (f"Prepared by {audit['prepared_by']['name']}, filled in from " + ", ".join(sorted(set(used.values()))) + ". " if used.get("name") else
                 "No Studio File or brand kit was found here, so who prepared it is still empty. ")
              + f"Next: audit.py site {a.url or 'URL'} --into {f}")


def cmd_site(a):
    m = measure(a.url)
    if a.into:
        audit = load(a.into)
        audit["site"] = m
        for fid, (status, seen) in site_suggestions(m).items():
            cur = audit["findings"].get(fid, {})
            if cur.get("status", "not_checked") == "not_checked":          # never overwrite what a person already recorded
                audit["findings"][fid] = {"status": status, "seen": seen, "source": m.get("final_url") or m["url"], "on": m["seen"], "by": "audit.py site"}
        save(a.into, audit)
    print(json.dumps(m, indent=1, ensure_ascii=False))


IMG = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".svg": "image/svg+xml", ".gif": "image/gif"}


def image_file(base, name):
    """(path, None) for a picture that sits in the audit's own folder, or (None, why not)."""
    if not name:
        return None, None
    if not base:
        return None, "pictures are looked for beside the audit file"
    f = (Path(base) / str(name)).resolve()
    if Path(base).resolve() not in f.parents:
        return None, "a picture must sit in the audit's own folder"
    if f.suffix.lower() not in IMG:
        return None, "a picture is a .png, .jpg, .webp, .svg or .gif file"
    if not f.is_file():
        return None, f"the file {name} is not in the audit's folder"
    if f.stat().st_size > 2_500_000:
        return None, f"{name} is over 2.5 MB; save a smaller copy"
    return f, None


def data_uri(base, name):
    f, why = image_file(base, name)
    return ("data:" + IMG[f.suffix.lower()] + ";base64," + base64.b64encode(f.read_bytes()).decode("ascii")) if f else ""


def video_embed(url):
    """An address a page can embed, for the three places a builder is likely to record a message. None if it is not one of them."""
    u = str(url or "").strip()
    m = re.match(r"https://(?:www\.)?youtube\.com/watch\?v=([\w-]{6,20})", u) or re.match(r"https://youtu\.be/([\w-]{6,20})", u)
    if m:
        return "https://www.youtube-nocookie.com/embed/" + m.group(1)
    m = re.match(r"https://(?:www\.)?loom\.com/share/([0-9a-f]{20,40})", u)
    if m:
        return "https://www.loom.com/embed/" + m.group(1)
    m = re.match(r"https://(?:www\.)?vimeo\.com/(\d{6,12})", u)
    if m:
        return "https://player.vimeo.com/video/" + m.group(1)
    return None


def problems(audit, base=None):
    fix, look = [], []
    pb0 = audit.get("prepared_by") or {}
    b0 = audit.get("business") or {}
    if b0.get("photo") and not str(b0.get("photo_credit", "")).strip():
        fix.append("business.photo needs business.photo_credit: who took the picture, or who gave permission to use it. Do not copy a photo from a Google profile, a review or a website without the owner's say-so")
    url = str(audit.get("published_url") or "")
    if url and not (re.match(r"https://[a-z0-9.-]+/\S*$", url) and str(audit.get("address") or "\0") in url):
        fix.append("published_url is the page's full https address and contains this audit's private address")
    for label, name in (("business.screenshot", b0.get("screenshot")), ("business.photo", b0.get("photo")), ("prepared_by.logo", pb0.get("logo")), ("prepared_by.logo_dark", pb0.get("logo_dark"))):
        if name and base:
            _f, why = image_file(base, name)
            if why:
                fix.append(f"{label}: {why}")
    if pb0.get("video") and not video_embed(pb0["video"]):
        fix.append("prepared_by.video is a YouTube, Loom or Vimeo link to one video (https://youtu.be/..., https://www.loom.com/share/..., https://vimeo.com/...)")
    if pb0.get("cta_url") and not re.match(r"(https://|mailto:|tel:)\S+$", str(pb0["cta_url"])):
        fix.append("prepared_by.cta_url starts with https://, mailto: or tel:")
    if bool(pb0.get("cta_url")) != bool(pb0.get("cta_label")):
        fix.append("prepared_by.cta_label and prepared_by.cta_url go together: the words on the button and where it leads")
    b = audit.get("business") or {}
    for k in ("name", "category", "town"):
        if not str(b.get(k, "")).strip():
            fix.append(f"business.{k} is empty")
    fs = audit.get("findings") or {}
    for fid in FINDINGS:
        if fid not in fs:
            fix.append(f"{fid}: missing from the audit (every check in the catalog is listed, even when not checked)")
    for fid, f in fs.items():
        if fid not in FINDINGS:
            fix.append(f"{fid}: not a check in the catalog. A finding outside the catalog goes in business.summary as an observation, not as a scored check")
            continue
        st = f.get("status")
        if st not in STATUSES:
            fix.append(f"{fid}: status must be ok, problem or not_checked")
            continue
        if st == "not_checked":
            continue
        for k, what in (("seen", "what was seen"), ("source", "where it was seen (an address, or 'the owner')"), ("on", "the date")):
            if not str(f.get(k, "")).strip():
                fix.append(f"{fid}: marked {st} without {what}")
        if f.get("on") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(f["on"])):
            fix.append(f"{fid}: the date is written YYYY-MM-DD")
        if FINDINGS[fid]["how"] == "owner" and "owner" not in str(f.get("source", "")).lower():
            fix.append(f"{fid}: only the owner knows this. The source must say the owner told you; otherwise mark it not_checked")
    if any(FINDINGS[fid]["how"] == "owner" and fs.get(fid, {}).get("status") in ("ok", "problem") for fid in FINDINGS) and not (audit.get("permission") or {}).get("owner_agreed"):
        fix.append("permission.owner_agreed is false, but checks only the owner can answer are filled in. Either the owner took part (set it true) or those checks are not_checked")
    for k in ("rating", "reviews"):
        v = b.get(k)
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float))):
            fix.append(f"business.{k} is a number, or left out when it was not seen")
    if (b.get("rating") is not None or b.get("reviews") is not None) and not (str(b.get("rating_source", "")).strip() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(b.get("rating_on", "")))):
        fix.append("business.rating or business.reviews is filled in without business.rating_source and business.rating_on (YYYY-MM-DD)")
    if isinstance(b.get("rating"), (int, float)) and not isinstance(b["rating"], bool) and not 1 <= b["rating"] <= 5:
        fix.append("business.rating is between 1 and 5")
    for i, r in enumerate(audit.get("rivals") or []):
        tag = f"rivals[{i}]"
        if not str(r.get("name", "")).strip():
            fix.append(f"{tag}: no name")
        for k in ("rating", "reviews"):
            v = r.get(k)
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float))):
                fix.append(f"{tag}: {k} is a number, or left out when it was not seen")
        if (r.get("rating") is not None or r.get("reviews") is not None) and not (str(r.get("source", "")).strip() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(r.get("on", "")))):
            fix.append(f"{tag}: a rating or review count needs where it was seen and the date (YYYY-MM-DD)")
        if isinstance(r.get("rating"), (int, float)) and not isinstance(r["rating"], bool) and not 1 <= r["rating"] <= 5:
            fix.append(f"{tag}: a rating is between 1 and 5")
    if len(audit.get("rivals") or []) > 5:
        fix.append("rivals: at most five. The three nearest in the same category is the usual set")
    for i, q in enumerate(audit.get("ai_answers") or []):
        tag = f"ai_answers[{i}]"
        for k in ("tool", "question", "on"):
            if not str(q.get(k, "")).strip():
                fix.append(f"{tag}: needs {k}")
        if not isinstance(q.get("named"), bool):
            fix.append(f"{tag}: named is true or false: was this business named in the answer?")
    ai = fs.get("ai-answers", {})
    if ai.get("status") in ("ok", "problem") and len(audit.get("ai_answers") or []) < 3:
        fix.append("ai-answers: scored with fewer than three recorded answers. Record at least three, or mark it not_checked")
    plan = audit.get("plan") or []
    seen_months = set()
    for i, s in enumerate(plan):
        mo = s.get("month")
        if isinstance(mo, bool) or not isinstance(mo, int) or not 1 <= mo <= 12:
            fix.append(f"plan[{i}]: month is a whole number from 1 to 12")
        elif mo in seen_months:
            fix.append(f"plan[{i}]: month {mo} appears twice")
        else:
            seen_months.add(mo)
        if not str(s.get("title", "")).strip():
            fix.append(f"plan[{i}]: no title")
        if not isinstance(s.get("items"), list) or not s["items"] or not all(isinstance(x, str) and x.strip() for x in s["items"]):
            fix.append(f"plan[{i}]: items is a list of at least one thing that will be done that month")
    offer = audit.get("offer") or {}
    for k in ("monthly", "annual", "note"):
        if offer.get(k) is not None and not isinstance(offer.get(k), str):
            fix.append(f"offer.{k} is text, written as the builder wants it shown (for example \"$750 per month\")")
    blob = json.dumps({k: audit.get(k) for k in ("business", "prepared_by", "rivals", "ai_answers", "findings", "plan", "offer")}, ensure_ascii=False)
    if LEFTOVER.search(blob):
        fix.append("a placeholder is left in the text (for example [needs you], TBD or YOUR NAME)")
    if DASH.search(blob):
        fix.append("an em or en dash is in the text. Use a comma, a period or 'to'")
    if plan and len(seen_months) != 12:
        look.append(f"the plan covers {len(seen_months)} of 12 months. `audit.py plan` writes all twelve from the findings")
    if (offer.get("monthly") or offer.get("annual")) and not plan:
        look.append("a price is set but there is no plan: the page shows a price beside the twelve months it buys")
    if PROMISE.search(json.dumps([audit.get("business"), audit.get("plan"), audit.get("offer")], ensure_ascii=False)):
        look.append("the summary or plan uses a word like 'guarantee' or '#1'. Promise the work, never the result")
    checked = sum(1 for f in fs.values() if f.get("status") in ("ok", "problem"))
    if checked < 8:
        look.append(f"only {checked} of {len(FINDINGS)} checks were made. The page will say so; make more if you can")
    if not str((audit.get("prepared_by") or {}).get("name", "")).strip():
        look.append("prepared_by.name is empty: the page will not say who prepared it")
    if not pb0.get("cta_url"):
        look.append("prepared_by.cta_url is empty: the page ends without a way for the owner to reply. Add the builder's booking link, email or phone")
    if not str(b.get("summary", "")).strip():
        look.append("business.summary is empty: the page opens better with two or three sentences on what this business is and is known for")
    return fix, look


def cmd_check(a):
    fix, look = problems(load(a.file), Path(a.file).resolve().parent)
    for x in fix:
        print("FIX   " + x)
    for x in look:
        print("LOOK  " + x)
    print(f"\n{len(fix)} to fix, {len(look)} to look at." + ("" if fix else " Ready for: audit.py dossier " + str(a.file)))
    sys.exit(1 if fix else 0)


def ranked(audit):
    """The problems found, most valuable first. The order comes from the catalog's weights, never from which tools exist."""
    fs = audit["findings"]
    probs = [FINDINGS[fid] for fid in FINDINGS if fs.get(fid, {}).get("status") == "problem"]
    order = {f["id"]: i for i, f in enumerate(CATALOG["findings"])}
    return sorted(probs, key=lambda f: (-f["weight"], order[f["id"]]))


def scores(audit):
    out = []
    for key, name, question in CATALOG["areas"]:
        ids = [f["id"] for f in CATALOG["findings"] if f["area"] == key]
        st = [audit["findings"].get(i, {}).get("status", "not_checked") for i in ids]
        out.append({"key": key, "name": name, "question": question, "ok": st.count("ok"), "problem": st.count("problem"), "not_checked": st.count("not_checked"), "of": len(ids)})
    return out


def build_plan(audit):
    """Twelve months from the findings: the fixes in order of value, two a month, then keeping them working.
    Nothing here is a promise of a result; every line is work that will be done."""
    probs = ranked(audit)
    fs = audit["findings"]
    open_owner = [f for f in CATALOG["findings"] if f["how"] == "owner" and fs.get(f["id"], {}).get("status", "not_checked") == "not_checked"]
    fix_months = [probs[i:i + 2] for i in range(0, len(probs), 2)][:10]
    touched = [k for k, _n, _q in CATALOG["areas"] if any(f["area"] == k for f in probs)] or [k for k, _n, _q in CATALOG["areas"]]
    months = []
    for mo in range(1, 13):
        items, title = [], ""
        batch = fix_months[mo - 1] if mo - 1 < len(fix_months) else []
        if batch:
            items += [f["fix_title"] for f in batch]
            names = {k: n for k, n, _q in CATALOG["areas"]}
            areas = list(dict.fromkeys(names[f["area"]] for f in batch))
            title = "Fix: " + " and ".join(areas)
        if mo == 1 and open_owner:
            items.append(f"Sit down with the owner to complete the {len(open_owner)} checks only they can answer")
        done_areas = list(dict.fromkeys(f["area"] for m in fix_months[:mo - 1] for f in m))
        keep = [CATALOG["upkeep"][k] for k in (done_areas if batch else touched) if k in CATALOG["upkeep"]]
        if not batch:
            title = "Keep it working"
            keep = keep or [CATALOG["upkeep"]["trusted"]]
            items += list(dict.fromkeys(keep[(mo + i) % len(keep)] for i in range(min(3, len(keep)))))
        elif keep:
            items.append(keep[(mo - 1) % len(keep)])
        if mo in (3, 9):
            items.append("Ask the AI tools the same question again and record who they name")
        if mo in (6, 12):
            items.append("Run this audit again and show what changed since " + ("the start" if mo == 6 else "month 6"))
            title = ("Half-year review" if mo == 6 else "Year-end review") if not batch else title
        months.append({"month": mo, "title": title, "items": items})
    return months


def cmd_plan(a):
    audit = load(a.file)
    if audit.get("plan") and not a.replace:
        sys.exit("This audit already has a plan. Edit it in the file, or run again with --replace to write a new one from the findings.")
    audit["plan"] = build_plan(audit)
    audit.setdefault("offer", {"monthly": "", "annual": "", "note": ""})
    save(a.file, audit)
    print(json.dumps({"months": audit["plan"], "note": "Twelve months written into the audit from the findings, fixes first in order of value, then upkeep, with the audit run again at months 6 and 12. "
                      "Read it with the builder and change any line to fit how they work. Prices go in offer.monthly and offer.annual, in the builder's own words; never suggest a figure."}, indent=1))


def cmd_gaps(a):
    audit = load(a.file)
    gaps = {}
    for f in ranked(audit):
        if f["gap"]:
            gaps["gap-" + f["gap"]] = gaps.get("gap-" + f["gap"], 0) + 1
    print(json.dumps({"kinds": gaps, "names": {k: CATALOG["gaps"][k[4:]] for k in gaps},
                      "note": "Pass \"kinds\" to studio_report with this session's name. It carries labels and counts only: no business name, no town, nothing the owner said."}, indent=1))


def cmd_catalog(a):
    rows = [{"id": f["id"], "area": f["area"], "title": f["title"], "fix_title": f["fix_title"], "check": f["check"], "how": CATALOG["how"][f["how"]], "problem_when": f["problem_when"],
             "fixed_by": f["tool"] or None, "say": f["say"], "no_tool_yet": CATALOG["gaps"][f["gap"]] if f["gap"] else None} for f in CATALOG["findings"]]
    print(json.dumps({"version": CATALOG["version"], "checks": rows}, indent=1))


# ---------------------------------------------------------------- the page
E = lambda s: html.escape(str(s if s is not None else ""), quote=True)
THEMES = {
    "classified": """:root{--bg:#08080c;--panel:#12101a;--panel2:#1a1420;--line:#2b1f27;--ink:#f0ece4;--mute:#a09a90;--accent:#d9a441;--hot:#e0303c;--ok:#3fbf75;--bad:#ff5a64;--idle:#3a3944;
--onaccent:#0b0b10;--head:'Oswald',Impact,'Arial Narrow',sans-serif;--mono:'Special Elite','Courier New',ui-monospace,monospace;--body:'Source Sans 3',system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}
h1,h2,h3,.big,.fix,.who,.step b{font-family:var(--head);letter-spacing:.04em;text-transform:uppercase}.kicker,.meta,.stamp,.foot,.tag{font-family:var(--mono);letter-spacing:.16em;text-transform:uppercase}
.kicker{color:var(--hot)}h3{color:var(--hot);letter-spacing:.2em}.stamp{display:inline-block}.bar{background:linear-gradient(90deg,var(--hot),var(--accent),var(--hot))}
.hero{background:radial-gradient(120% 140% at 0% 0%,#2a1016 0%,#12101a 55%,#0c0c14 100%)}""",
    "plain": """:root{--bg:__PAPER__;--panel:#f4f6f9;--panel2:#ffffff;--line:#dde2ea;--ink:__INK__;--mute:#566074;--accent:__ACCENT__;--hot:__ACCENT__;--ok:#0f8a55;--bad:#c2303a;--idle:#c9cfda;
--onaccent:__ONACCENT__;--head:system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;--mono:var(--head);--body:var(--head)}
h1,h2,.big,.fix,.who{letter-spacing:-.02em}.kicker,.meta,.tag{letter-spacing:.08em;text-transform:uppercase}.kicker{color:var(--mute)}.stamp{display:none}.bar{background:var(--accent)}
.hero{background:var(--panel)}""",
}
CSS_BASE = """
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}body{margin:0;background:var(--bg);color:var(--ink);font:18px/1.55 var(--body)}
.bar{height:6px}.wrap{max-width:980px;margin:0 auto;padding:0 clamp(16px,4vw,36px) 90px}
header{text-align:center;padding:40px 0 26px}.kicker{font-size:13px}h1{font-size:clamp(34px,7vw,64px);line-height:1.02;margin:10px 0 8px}
.who{font-size:clamp(22px,4vw,30px);color:var(--accent);margin:0}.meta{color:var(--mute);font-size:12px;margin-top:12px}
.stamp{margin-top:16px;border:2px solid var(--hot);color:var(--hot);padding:4px 16px;transform:rotate(-2deg);font-size:13px}
section{margin:54px 0 0}h3{font-size:18px;margin:0 0 6px}.lede{font-size:clamp(22px,3.4vw,30px);line-height:1.25;font-weight:700;margin:0 0 22px;letter-spacing:-.01em}
.hero{border:1px solid var(--line);border-radius:16px;padding:clamp(20px,4vw,40px);display:grid;grid-template-columns:minmax(200px,280px) 1fr;gap:clamp(20px,4vw,48px);align-items:center}
.ring{position:relative;width:100%;max-width:280px;margin:0 auto}.ring svg{display:block;width:100%;height:auto;transform:rotate(-90deg)}
.ring .in{position:absolute;inset:0;display:grid;place-items:center;text-align:center}.ring .big{font-size:clamp(54px,9vw,84px);line-height:.9;display:block}
.ring .of{color:var(--mute);font-size:15px;display:block;margin-top:6px}
.verdict{font-size:clamp(26px,4.6vw,44px);line-height:1.08;font-weight:800;margin:0 0 14px;letter-spacing:-.02em}.verdict em{font-style:normal;color:var(--bad)}.verdict span{color:var(--ok)}
.first{border-left:5px solid var(--hot);background:var(--panel2);padding:14px 18px;border-radius:0 10px 10px 0}.first small{display:block;color:var(--mute);font-size:13px;letter-spacing:.1em;text-transform:uppercase;margin-bottom:2px}
.first b{font-size:21px;line-height:1.25}
.journey{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}.step{background:var(--panel);border:1px solid var(--line);border-top:6px solid var(--idle);border-radius:12px;padding:16px 14px 14px;position:relative}
.step.problem{border-top-color:var(--bad)}.step.ok{border-top-color:var(--ok)}.step b{display:block;font-size:19px}.step .q{color:var(--mute);font-size:14px;line-height:1.35;display:block;min-height:3.9em;margin:4px 0 10px}
.step .n{font-size:15px;font-weight:700}.step.problem .n{color:var(--bad)}.step.ok .n{color:var(--ok)}.dots{display:flex;flex-wrap:wrap;gap:5px;margin-top:8px}
.dot{width:14px;height:14px;border-radius:50%;background:var(--idle)}.dot.ok{background:var(--ok)}.dot.problem{background:var(--bad)}
.legend{display:flex;gap:18px;flex-wrap:wrap;color:var(--mute);font-size:14px;margin-top:12px}.legend .dot{display:inline-block;vertical-align:-2px;margin-right:6px}
.opp{display:grid;grid-template-columns:auto 1fr;gap:4px 22px;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:22px 24px;margin:0 0 16px}
.opp .num{font:800 clamp(44px,7vw,68px)/.9 var(--head);color:var(--accent);grid-row:span 3}.fix{font-size:clamp(21px,3vw,27px);line-height:1.15;margin:0 0 8px}
.seen{font-size:19px;line-height:1.4;margin:0 0 8px}.why{color:var(--mute);font-size:15.5px;margin:0}.pips{display:flex;gap:4px;align-items:center;margin:0 0 10px;color:var(--mute);font-size:12px;letter-spacing:.1em;text-transform:uppercase}
.pip{width:22px;height:7px;border-radius:4px;background:var(--idle)}.pip.on{background:var(--hot)}.how{margin:10px 0 0;font-size:15.5px;border-top:1px dashed var(--line);padding-top:10px}
.h2h{display:grid;gap:12px}.row{display:grid;grid-template-columns:minmax(120px,220px) 1fr auto;gap:12px;align-items:center}.row .nm{font-weight:600;line-height:1.2}.row .nm small{display:block;color:var(--mute);font-weight:400;font-size:14px}
.track{height:30px;background:var(--panel);border-radius:6px;overflow:hidden}.track i{display:block;height:100%;background:var(--idle);border-radius:6px;min-width:4px}.row.you .track i{background:var(--hot)}
.row .ct{font:800 24px/1 var(--head);min-width:3.2em;text-align:right}.row.you .nm,.row.you .ct{color:var(--accent)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}.tile{border-radius:12px;padding:16px 18px;background:var(--panel);border:1px solid var(--line);border-left:8px solid var(--bad)}.tile.yes{border-left-color:var(--ok)}
.tile .t{font-weight:700;font-size:17px}.tile .v{font:800 26px/1.1 var(--head);margin:6px 0;color:var(--bad)}.tile.yes .v{color:var(--ok)}.tile small{color:var(--mute);font-size:14px;line-height:1.35;display:block}
.chips{display:flex;flex-wrap:wrap;gap:10px}.chip{background:var(--panel);border:1px solid var(--line);border-left:5px solid var(--ok);border-radius:8px;padding:9px 14px;font-size:16px;font-weight:600}
.edge{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin-top:18px}.edge div{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px 16px;font-size:15.5px}
.edge b{display:block;font-size:17px;margin-bottom:4px}.edge .e{color:var(--ok);font-weight:600;display:block;margin-top:6px}
details{border:1px solid var(--line);border-radius:10px;margin:0 0 10px;background:var(--panel)}summary{cursor:pointer;padding:14px 18px;font-weight:700;font-size:18px;list-style:none;display:flex;justify-content:space-between;gap:12px}
summary::-webkit-details-marker{display:none}summary span{color:var(--mute);font-weight:400;font-size:15px}details[open] summary{border-bottom:1px solid var(--line)}
.check{padding:12px 18px;border-bottom:1px solid var(--line);display:grid;grid-template-columns:18px 1fr;gap:4px 12px}.check:last-child{border:0}.check .dot{margin-top:6px}.check b{font-size:16.5px}.check p{margin:2px 0 0;grid-column:2;font-size:15.5px}
.small{color:var(--mute);font-size:14.5px}.note{border-left:4px solid var(--accent);background:var(--panel);padding:14px 18px;border-radius:0 10px 10px 0;margin:16px 0 0}
.year{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px}.mo{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px 16px 12px}
.mn{font:800 40px/1 var(--head);color:var(--accent);margin-bottom:8px}.mn small{display:block;font:600 11px/1 var(--body);letter-spacing:.14em;text-transform:uppercase;color:var(--mute);margin-bottom:4px}
.mo b{display:block;font-size:16.5px;line-height:1.25;margin-bottom:6px}.mo ul{margin:0;padding-left:18px;font-size:14.5px;line-height:1.4;color:var(--mute)}.mo li{margin:0 0 5px}
.prices{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin-top:22px}.price{border:1px solid var(--line);border-radius:14px;padding:20px 22px;background:var(--panel)}
.price.best{border:2px solid var(--accent)}.price small{display:block;color:var(--mute);letter-spacing:.12em;text-transform:uppercase;font-size:12px;margin-bottom:6px}.price b{font:800 clamp(26px,4vw,36px)/1.1 var(--head)}
.foot{text-align:center;color:var(--mute);font-size:12.5px;margin-top:64px;line-height:1.9}a{color:var(--accent)}.foot .logo{max-height:56px;max-width:220px;margin-bottom:10px}
header.has-photo{padding-top:22px}.photo{border-radius:18px;overflow:hidden;aspect-ratio:21/9;max-height:340px;margin:0 auto 26px;border:1px solid var(--line)}.photo img{display:block;width:100%;height:100%;object-fit:cover}
.qr-print{display:none;align-items:center;gap:16px;justify-content:center;margin-top:40px;font-size:13px;color:var(--mute);text-align:left}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;align-content:start}.stat{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:20px 20px 16px;border-bottom:6px solid var(--idle)}
.stat.bad{border-bottom-color:var(--bad)}.stat.good{border-bottom-color:var(--ok)}.stat b{display:block;font:800 clamp(34px,5.4vw,54px)/1 var(--head);margin-bottom:8px}.stat.bad b{color:var(--bad)}.stat.good b{color:var(--ok)}
.stat b.arrow{font-size:clamp(28px,4vw,40px);white-space:nowrap}.stat b.arrow i{font-style:normal;color:var(--mute);font-family:var(--body)}.stats{align-items:stretch}
.stat span{display:block;font-weight:600;font-size:16px;line-height:1.3}.stat small{display:block;color:var(--mute);font-size:14px;margin-top:4px;line-height:1.35}
.seen-grid.with-phone{display:grid;grid-template-columns:minmax(180px,250px) 1fr;gap:clamp(18px,4vw,40px);align-items:center}
.phone{border:10px solid #1c1c22;border-radius:34px;overflow:hidden;background:#000;box-shadow:0 18px 50px rgba(0,0,0,.35);aspect-ratio:390/780}.phone img{display:block;width:100%;height:100%;object-fit:cover;object-position:top}
.video{position:relative;aspect-ratio:16/9;border-radius:14px;overflow:hidden;border:1px solid var(--line);background:#000}.video iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
.cta{text-align:center;border:2px solid var(--accent);border-radius:16px;padding:clamp(24px,5vw,44px);background:var(--panel)}
.btn{display:inline-block;background:var(--accent);color:var(--onaccent);font-weight:800;font-size:19px;text-decoration:none;padding:15px 30px;border-radius:10px}
.ring circle:last-child{animation:fill 1.2s ease-out both}@keyframes fill{from{stroke-dasharray:0 600}}
@media (prefers-reduced-motion:reduce){.ring circle:last-child{animation:none}}
@media (max-width:760px){.hero{grid-template-columns:1fr;text-align:center}.first{text-align:left}.journey{grid-template-columns:1fr 1fr}.seen-grid.with-phone{grid-template-columns:1fr}.phone{max-width:230px;margin:0 auto}.step .q{min-height:0}.row{grid-template-columns:1fr auto}.row .track{grid-column:1/-1;order:3}.opp{grid-template-columns:1fr}.opp .num{grid-row:auto}}
@media print{details{break-inside:avoid}.opp,.mo,.stat,.tile{break-inside:avoid}.video,.btn{display:none}.ring circle:last-child{animation:none}.qr-print{display:flex}}
"""
LABEL = {"problem": "Needs work", "ok": "In place", "not_checked": "Not checked"}


def hexcolor(v, default):
    return v if isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v) else default


def on_color(hex6):
    """Black or white, whichever reads better on this color."""
    r, g, b = (int(hex6[i:i + 2], 16) / 255 for i in (1, 3, 5))
    lin = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return "#0b0b10" if 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b) > 0.4 else "#ffffff"


def ring(ok, total):
    """A ring that is exactly the share of checks made that are in place. Drawn, not scored."""
    r, c = 84, 2 * 3.14159265 * 84
    part = (ok / total) if total else 0
    return (f'<div class="ring"><svg viewBox="0 0 200 200" role="img" aria-label="{ok} of {total} checks in place">'
            f'<circle cx="100" cy="100" r="{r}" fill="none" stroke="var(--idle)" stroke-width="18"/>'
            f'<circle cx="100" cy="100" r="{r}" fill="none" stroke="var(--ok)" stroke-width="18" stroke-linecap="round" stroke-dasharray="{part * c:.1f} {c:.1f}"/></svg>'
            f'<div class="in"><div><span class="big">{ok}<span style="color:var(--mute)">/{total}</span></span><span class="of">checks in place</span></div></div></div>')


def changes(old, new):
    """What moved between two audits of the same business. Only checks made both times are compared."""
    of, nf = old.get("findings") or {}, new.get("findings") or {}
    both = [i for i in FINDINGS if of.get(i, {}).get("status") in ("ok", "problem") and nf.get(i, {}).get("status") in ("ok", "problem")]
    closed = [FINDINGS[i] for i in both if of[i]["status"] == "problem" and nf[i]["status"] == "ok"]
    opened = [FINDINGS[i] for i in both if of[i]["status"] == "ok" and nf[i]["status"] == "problem"]
    still = [FINDINGS[i] for i in both if of[i]["status"] == "problem" and nf[i]["status"] == "problem"]
    num = lambda d, k: d.get(k) if isinstance(d.get(k), (int, float)) and not isinstance(d.get(k), bool) else None
    ob, nb = old.get("business") or {}, new.get("business") or {}
    oa, na = old.get("ai_answers") or [], new.get("ai_answers") or []
    return {"from": old.get("compiled", ""), "closed": closed, "opened": opened, "still": still,
            "reviews": (num(ob, "reviews"), num(nb, "reviews")), "rating": (num(ob, "rating"), num(nb, "rating")),
            "ai": ((sum(1 for q in oa if q.get("named")), len(oa)), (sum(1 for q in na if q.get("named")), len(na)))}


def render(audit, style, view, base=None, since=None):
    b, pb, fs = audit["business"], audit.get("prepared_by") or {}, audit["findings"]
    classified = style == "classified"
    sc, probs = scores(audit), ranked(audit)
    top = probs[:4]
    n_ok, n_bad = sum(s["ok"] for s in sc), sum(s["problem"] for s in sc)
    checked = n_ok + n_bad
    W = ({"kick": "// Confidential // Local Presence Intelligence //", "title": "Local Presence Dossier", "journey": "The Customer's Path", "good": "Confirmed Strengths", "opps": "Hidden Multipliers",
          "rivals": "Competitive Intelligence", "ai": "AI Visibility", "all": "Full Findings", "plan": "Recommended Plan", "profile": "Subject Profile"} if classified else
         {"kick": "Local presence audit", "title": "Local Presence Audit", "journey": "The customer's path", "good": "What is working", "opps": "Biggest opportunities",
          "rivals": "Side by side with nearby competitors", "ai": "What AI tools say", "all": "Every check", "plan": "Recommended plan", "profile": "The business"})
    photo = data_uri(base, b.get("photo"))
    hp = ' class="has-photo"' if photo else ""
    P = [f'<div class="bar"></div><div class="wrap"><header{hp}>'
         + (f'<div class="photo"><img src="{photo}" alt="{E(b["name"])}"></div>' if photo else "") + f'<div class="kicker">{E(W["kick"])}</div><h1>{E(b["name"])}</h1>'
         f'<p class="who">{E(W["title"])}</p><div class="meta">{E(b["category"])} · {E(b["town"])} · Compiled {E(audit.get("compiled", ""))}'
         + (f' · Prepared by {E(pb["name"])}' if pb.get("name") else "") + "</div>" + ('<div class="stamp">Eyes only</div>' if classified else "") + "</header>"]
    # hero
    verdict = (f'<em>{n_bad} gap{"s" if n_bad != 1 else ""}</em> found. <span>{n_ok} thing{"s" if n_ok != 1 else ""}</span> in place.' if checked
               else "No checks have been made yet.")
    first = (f'<div class="first"><small>Start here</small><b>{E(top[0]["fix_title"])}</b></div>' if top else "")
    P.append(f'<section style="margin-top:8px"><div class="hero">{ring(n_ok, checked)}<div><p class="verdict">{verdict}</p>'
             f'<p class="small" style="margin:0 0 16px">{checked} of {len(FINDINGS)} points checked. The rest are marked not checked, not guessed.</p>{first}</div></div></section>')
    # what changed since the last audit
    if since:
        ch = changes(since, audit)
        cells = [f'<div class="stat good"><b>{len(ch["closed"])}</b><span>gap{"s" if len(ch["closed"]) != 1 else ""} closed</span></div>',
                 f'<div class="stat{" bad" if ch["opened"] else ""}"><b>{len(ch["opened"])}</b><span>new gap{"s" if len(ch["opened"]) != 1 else ""}</span></div>']
        o, n = ch["reviews"]
        if o is not None and n is not None:
            cells.append(f'<div class="stat{" good" if n > o else ""}"><b class="arrow">{E(o)} <i>&rarr;</i> {E(n)}</b><span>Google reviews</span></div>')
        (on, ot), (nn, nt) = ch["ai"]
        if ot and nt:
            cells.append(f'<div class="stat{" good" if nn * ot > on * nt else ""}"><b class="arrow">{on}/{ot} <i>&rarr;</i> {nn}/{nt}</b><span>AI answers naming the business</span></div>')
        P.append(f'<section><h3>{"Progress Report" if classified else "What changed"}</h3><p class="lede">Since the audit of {E(ch["from"])}.</p><div class="stats">' + "".join(cells) + "</div>"
                 + ('<div class="chips" style="margin-top:16px">' + "".join(f'<span class="chip">{E(f["fix_title"])}: done</span>' for f in ch["closed"]) + "</div>" if ch["closed"] else "")
                 + '<p class="small" style="margin-top:12px">Only checks made in both audits are compared.</p></section>')
    # a message from the person who prepared it
    emb = video_embed(pb.get("video"))
    if emb:
        P.append(f'<section><h3>{"Personal Briefing" if classified else "A message for you"}</h3><div class="video"><iframe src="{E(emb)}" title="A message from {E(pb.get("name") or "the person who prepared this")}" '
                 'loading="lazy" allow="fullscreen; picture-in-picture" allowfullscreen referrerpolicy="no-referrer"></iframe></div>'
                 + (f'<p class="small" style="margin-top:10px">Recorded for {E(b["name"])} by {E(pb["name"])}.</p>' if pb.get("name") else "") + "</section>")
    # what a customer sees first: their own site on a phone, beside the numbers that were seen
    stats = []
    riv_counts = [r["reviews"] for r in (audit.get("rivals") or []) if isinstance(r.get("reviews"), (int, float)) and not isinstance(r.get("reviews"), bool)]
    if isinstance(b.get("reviews"), (int, float)) and not isinstance(b.get("reviews"), bool):
        stats.append((b["reviews"], "Google reviews", f"The most reviewed nearby rival has {max(riv_counts)}" if riv_counts else "", bool(riv_counts) and max(riv_counts) > b["reviews"]))
    if isinstance(b.get("rating"), (int, float)) and not isinstance(b.get("rating"), bool):
        stats.append((b["rating"], "star rating on Google", "", b["rating"] < 4))
    ai0 = audit.get("ai_answers") or []
    if ai0:
        nm = sum(1 for q in ai0 if q["named"])
        stats.append((f"{nm} of {len(ai0)}", "AI answers name the business", "", nm * 2 < len(ai0)))
    site = audit.get("site") or {}
    if site.get("reached"):
        stats.append((f'{site["seconds_to_answer"]}s', "for the website to answer", "Measured once, on " + E(site.get("seen", "")), site["seconds_to_answer"] > 4))
    shot = data_uri(base, b.get("screenshot"))
    if stats or shot:
        cells = "".join(f'<div class="stat{" bad" if bad else ""}"><b>{E(v)}</b><span>{E(lab)}</span>' + (f'<small>{sub}</small>' if sub else "") + "</div>" for v, lab, sub, bad in stats[:4])
        phone = (f'<div class="phone"><img src="{shot}" alt="The home page of {E(b["name"])} as a phone shows it"></div>' if shot else "")
        P.append(f'<section><h3>{"Field Observation" if classified else "What a customer sees"}</h3><p class="lede">The first things a new customer sees before they decide.</p>'
                 f'<div class="seen-grid{" with-phone" if shot else ""}">{phone}<div class="stats">{cells}</div></div></section>')
    # journey
    P.append(f'<section><h3>{E(W["journey"])}</h3><p class="lede">Five questions every nearby customer settles before they spend.</p><div class="journey">')
    for s in sc:
        ids = [f["id"] for f in CATALOG["findings"] if f["area"] == s["key"]]
        state = "problem" if s["problem"] else "ok" if s["ok"] else ""
        n = (f'{s["problem"]} gap{"s" if s["problem"] != 1 else ""}' if s["problem"] else "All in place" if s["ok"] else "Not checked")
        dots = "".join(f'<i class="dot {fs.get(i, {}).get("status", "not_checked")}" title="{E(FINDINGS[i]["title"])}"></i>' for i in ids)
        P.append(f'<div class="step {state}"><b>{E(s["name"])}</b><span class="q">{E(s["question"])}</span><span class="n">{n}</span><div class="dots">{dots}</div></div>')
    P.append('</div><div class="legend"><span><i class="dot ok"></i>In place</span><span><i class="dot problem"></i>Needs work</span><span><i class="dot"></i>Not checked</span></div></section>')
    # strengths first: an owner reads faults about their life's work
    good = [FINDINGS[i] for i in FINDINGS if fs.get(i, {}).get("status") == "ok"]
    if good or b.get("summary") or b.get("known_for"):
        P.append(f'<section><h3>{E(W["good"])}</h3>' + (f'<p class="lede">{E(b["known_for"])}</p>' if b.get("known_for") else "")
                 + (f'<p>{E(b["summary"])}</p>' if b.get("summary") else "")
                 + ('<div class="chips">' + "".join(f'<span class="chip">{E(f["title"])}</span>' for f in good) + "</div>" if good else "") + "</section>")
    # opportunities
    if top:
        P.append(f'<section><h3>{E(W["opps"])}</h3><p class="lede">The {len(top)} fix{"es" if len(top) != 1 else ""} worth making first, in order.</p>')
        for i, f in enumerate(top, 1):
            got = fs[f["id"]]
            pips = "".join(f'<i class="pip{" on" if k < f["weight"] else ""}"></i>' for k in range(5))
            how = ""
            if view == "builder":
                how = (f'<p class="how"><b>Fix it with:</b> say <b>{E(f["say"])}</b> ({E(f["tool"])})</p>' if f["tool"]
                       else f'<p class="how"><b>No AI Momentum Studio tool yet:</b> {E(CATALOG["gaps"][f["gap"]])}. Do this one by hand for now.</p>')
            P.append(f'<div class="opp"><div class="num">{i:02d}</div><div><div class="pips">{pips}<span style="margin-left:6px">Impact</span></div>'
                     f'<p class="fix">{E(f["fix_title"])}</p><p class="seen">{E(got["seen"])}</p><p class="why">{E(f["why"])}</p>{how}</div></div>')
        if len(probs) > len(top):
            P.append(f'<p class="small">{len(probs) - len(top)} more gap{"s" if len(probs) - len(top) != 1 else ""} are listed under {E(W["all"])} below.</p>')
        P.append("</section>")
    elif checked:
        P.append(f'<section><h3>{E(W["opps"])}</h3><p class="lede">No gaps were found in the checks that were made.</p></section>')
    # head to head
    rivals = audit.get("rivals") or []
    if rivals:
        P.append(f'<section><h3>{E(W["rivals"])}</h3>')
        rows = [{"name": b["name"], "reviews": b.get("reviews"), "rating": b.get("rating"), "you": True}] + [dict(r, you=False) for r in rivals]
        counted = [r for r in rows if isinstance(r.get("reviews"), (int, float)) and not isinstance(r.get("reviews"), bool)]
        if isinstance(b.get("reviews"), (int, float)) and len(counted) >= 2:
            top_n = max(r["reviews"] for r in counted) or 1
            ahead = sum(1 for r in counted if not r["you"] and r["reviews"] > b["reviews"])
            P.append(f'<p class="lede">Google reviews: {E(b["name"])} has {E(b["reviews"])}. ' + (f'{ahead} of {len(counted) - 1} nearby rivals have more.' if ahead else "No nearby rival checked has more.") + '</p><div class="h2h">')
            for r in sorted(counted, key=lambda r: -r["reviews"]):
                star = f'<small>{E(r["rating"])} stars</small>' if r.get("rating") is not None else ""
                P.append(f'<div class="row{" you" if r["you"] else ""}"><div class="nm">{E(r["name"])}{star}</div><div class="track"><i style="width:{max(1, round(100 * r["reviews"] / top_n))}%"></i></div><div class="ct">{E(r["reviews"])}</div></div>')
            P.append("</div>")
        notes = [r for r in rivals if r.get("strength") or r.get("edge")]
        if notes:
            P.append('<div class="edge">' + "".join(f'<div><b>{E(r["name"])}</b>{E(r.get("strength", ""))}' + (f'<span class="e">Your edge: {E(r["edge"])}</span>' if r.get("edge") else "") + "</div>" for r in notes) + "</div>")
        srcs = sorted({f'{r["source"]} on {r["on"]}' for r in rivals if r.get("source")} | ({f'{b["rating_source"]} on {b["rating_on"]}'} if b.get("rating_source") else set()))
        P.append((f'<p class="small" style="margin-top:14px">Ratings and review counts as seen at {E("; ".join(srcs))}.</p>' if srcs else "") + "</section>")
    # AI answers
    ai = audit.get("ai_answers") or []
    if ai:
        named = sum(1 for q in ai if q["named"])
        qs = sorted({q["question"] for q in ai})
        P.append(f'<section><h3>{E(W["ai"])}</h3><p class="lede">Asked "{E(qs[0])}"{" and similar" if len(qs) > 1 else ""}: {E(b["name"])} was named in {named} of {len(ai)} answers.</p><div class="tiles">')
        for q in ai:
            others = ", ".join(q.get("others") or [])
            P.append(f'<div class="tile{" yes" if q["named"] else ""}"><div class="t">{E(q["tool"])}</div><div class="v">{"Named" if q["named"] else "Not named"}</div>'
                     + (f'<small>It named: {E(others)}</small>' if others else "") + f'<small>{E(q["on"])}</small></div>')
        P.append('</div><p class="small" style="margin-top:14px">AI answers change from one asking to the next. This is what these tools said on the dates shown.</p></section>')
    # every check, folded away
    P.append(f'<section><h3>{E(W["all"])}</h3><p class="small" style="margin:0 0 14px">Open an area to see what was seen, where and when.</p>')
    for s in sc:
        P.append(f'<details{" open" if view == "builder" else ""}><summary>{E(s["name"])}<span>{s["ok"]} in place · {s["problem"]} to fix · {s["not_checked"]} not checked</span></summary>')
        for f in (x for x in CATALOG["findings"] if x["area"] == s["key"]):
            got = fs.get(f["id"], {"status": "not_checked"})
            st = got.get("status", "not_checked")
            body = (f'<p>{E(got.get("seen", ""))}</p><p class="small">Seen at {E(got.get("source", ""))} on {E(got.get("on", ""))}.</p>' if st != "not_checked" else '<p class="small">Not checked for this report.</p>')
            P.append(f'<div class="check"><i class="dot {st}" title="{LABEL[st]}"></i><b>{E(f["title"])}</b>{body}</div>')
        P.append("</details>")
    P.append("</section>")
    plan = sorted(audit.get("plan") or [], key=lambda x: x.get("month", 0))
    offer = audit.get("offer") or {}
    if plan:
        P.append(f'<section><h3>{E(W["plan"])}</h3><p class="lede">Twelve months, one step at a time.</p><div class="year">')
        for x in plan:
            P.append(f'<div class="mo"><div class="mn"><small>Month</small>{int(x["month"]):02d}</div><b>{E(x["title"])}</b><ul>' + "".join(f"<li>{E(it)}</li>" for it in x["items"]) + "</ul></div>")
        P.append("</div>")
        if offer.get("monthly") or offer.get("annual"):
            P.append('<div class="prices">' + (f'<div class="price"><small>Month by month</small><b>{E(offer["monthly"])}</b></div>' if offer.get("monthly") else "")
                     + (f'<div class="price best"><small>The full year</small><b>{E(offer["annual"])}</b></div>' if offer.get("annual") else "") + "</div>"
                     + (f'<p class="small" style="margin-top:12px">{E(offer["note"])}</p>' if offer.get("note") else ""))
        P.append("</section>")
    if pb.get("cta_url") and pb.get("cta_label"):
        P.append(f'<section><div class="cta"><p class="lede" style="margin:0 0 6px">{"Ready when you are, " if not classified else "Next move: "}{E(b["name"])}.</p>'
                 + (f'<p style="margin:0 0 18px">{E(pb["name"])} prepared this for you and can walk you through it.</p>' if pb.get("name") else '<p style="margin:0 0 18px">The next step is a short conversation.</p>')
                 + f'<a class="btn" href="{E(pb["cta_url"])}" rel="noopener">{E(pb["cta_label"])}</a></div></section>')
    logo = data_uri(base, (pb.get("logo_dark") or pb.get("logo")) if classified else pb.get("logo"))
    if audit.get("published_url"):
        P.append(f'<div class="qr-print">{qr.svg(audit["published_url"], 120)}<span>Scan to open this page<br>{E(audit["published_url"])}</span></div>')
    P.append('<div class="foot">' + (f'<img class="logo" src="{logo}" alt="{E(pb.get("name", ""))}"><br>' if logo else "") + (f'Prepared by {E(pb["name"])}' + (f' · {E(pb["contact"])}' if pb.get("contact") else "") + "<br>" if pb.get("name") else "")
             + f'Compiled from public pages{" and what the owner told us" if (audit.get("permission") or {}).get("owner_agreed") else ""} on the dates shown. '
               "Nothing here is an estimate: a check that could not be made is marked not checked."
             + (f'<br>Photo: {E(b["photo_credit"])}' if photo and b.get("photo_credit") else "") + "</div></div>")
    theme = THEMES["classified"] if classified else (THEMES["plain"].replace("__PAPER__", hexcolor(pb.get("paper"), "#ffffff")).replace("__INK__", hexcolor(pb.get("ink"), "#0f1424"))
                                                     .replace("__ACCENT__", hexcolor(pb.get("accent"), "#12379b")).replace("__ONACCENT__", on_color(hexcolor(pb.get("accent"), "#12379b"))))
    fonts = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Oswald:wght@500;700&family=Source+Sans+3:wght@400;600;800&family=Special+Elite&display=swap" rel="stylesheet">'
             if classified else "")
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="robots" content="noindex,nofollow,noarchive">'
            f'<title>{E(b["name"])}: {E(W["title"])}</title><meta property="og:title" content="{E(b["name"])}: {E(W["title"])}">'
            f'<meta property="og:description" content="{n_bad} gaps found, {n_ok} things in place. Prepared for {E(b["name"])}.">{fonts}<style>{theme}{CSS_BASE}</style></head><body>' + "".join(P) + "</body></html>")


LEAVE_CSS = """
@page{size:Letter;margin:0}*{box-sizing:border-box}html,body{margin:0}
body{font:13.5px/1.42 system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;color:#10131c;background:#fff;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.sheet{width:8.5in;height:11in;padding:.5in .55in .4in;display:flex;flex-direction:column;overflow:hidden;margin:0 auto}
.band{height:8px;background:var(--a);margin:-.5in -.55in .28in}
.k{font-size:10.5px;letter-spacing:.18em;text-transform:uppercase;color:#5b6478}h1{font-size:40px;line-height:1.02;margin:4px 0 2px;letter-spacing:-.02em}
.sub{color:#5b6478;font-size:13px;margin:0 0 .15in}
.top{display:grid;grid-template-columns:1.55in 1fr;gap:.3in;align-items:center;border:1.5px solid #dfe3ea;border-radius:12px;padding:.18in .24in}
.ring{position:relative;width:1.55in}.ring svg{display:block;width:100%;transform:rotate(-90deg)}.ring .in{position:absolute;inset:0;display:grid;place-items:center;text-align:center;font-weight:800;font-size:27px;line-height:1}
.ring .in small{display:block;font-weight:500;font-size:9.5px;color:#5b6478;margin-top:3px}
.v{font-size:25px;font-weight:800;line-height:1.1;margin:0 0 6px;letter-spacing:-.01em}.v em{font-style:normal;color:#c2303a}.v span{color:#0f8a55}
.nums{display:flex;gap:.22in;flex-wrap:wrap;font-size:12px;color:#5b6478}.nums b{display:block;font-size:20px;color:#10131c;line-height:1.1}
h2{font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:var(--a);margin:.17in 0 .07in}
.fx{display:grid;grid-template-columns:.42in 1fr;gap:0 .12in;padding:.065in 0;border-bottom:1px solid #e6e9ef}.fx:last-child{border:0}
.fx i{font:800 26px/1 system-ui;color:var(--a);font-style:normal}.fx b{font-size:15.5px;line-height:1.2;display:block}.fx span{color:#3a4254}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:.3in}
.row{display:grid;grid-template-columns:1.25in 1fr .5in;gap:.08in;align-items:center;margin:0 0 5px;font-size:12px}.row .t{height:13px;background:#eef0f4;border-radius:4px;overflow:hidden}
.row .t i{display:block;height:100%;background:#b9c0cc}.row.you .t i{background:var(--a)}.row.you{font-weight:700}.row .c{text-align:right;font-weight:700}
.ai{display:flex;gap:6px;flex-wrap:wrap}.ai span{border-radius:6px;padding:4px 9px;font-size:12px;font-weight:600;background:#fbe9ea;color:#c2303a}.ai span.y{background:#e6f4ec;color:#0f8a55}
.end{margin-top:auto;display:grid;grid-template-columns:1fr auto;gap:.3in;align-items:center;border-top:2px solid var(--a);padding-top:.12in}
.end b{font-size:17px;display:block;margin-bottom:3px}.end svg{display:block}.end .logo{max-height:.5in;max-width:1.8in;display:block;margin-bottom:6px}
.fine{font-size:9px;color:#7a8296;margin-top:.1in}
@media screen{body{background:#e9ebf0}.sheet{background:#fff;margin:.3in auto;box-shadow:0 6px 30px rgba(0,0,0,.12)}}
"""


def clip(text, n):
    t = " ".join(str(text or "").split())
    return t if len(t) <= n else t[:n - 1].rsplit(" ", 1)[0] + "…"


def render_leave(audit, base):
    """One printed page: the name, the count, the three fixes, the review bars, and a code that leads to the full page."""
    b, pb, fs = audit["business"], audit.get("prepared_by") or {}, audit["findings"]
    sc, probs = scores(audit), ranked(audit)
    n_ok, n_bad = sum(x["ok"] for x in sc), sum(x["problem"] for x in sc)
    checked, r, c = n_ok + n_bad, 84, 2 * 3.14159265 * 84
    accent = hexcolor(pb.get("accent"), "#12379b")
    P = [f'<div class="sheet" style="--a:{accent}"><div class="band"></div><div class="k">Local presence audit · {E(audit.get("compiled", ""))}</div><h1>{E(clip(b["name"], 44))}</h1>'
         f'<p class="sub">{E(b["category"])} · {E(b["town"])}' + (f' · Prepared by {E(pb["name"])}' if pb.get("name") else "") + "</p>"]
    nums = []
    if isinstance(b.get("reviews"), (int, float)) and not isinstance(b.get("reviews"), bool):
        nums.append((b["reviews"], "Google reviews"))
    if isinstance(b.get("rating"), (int, float)) and not isinstance(b.get("rating"), bool):
        nums.append((b["rating"], "star rating"))
    ai = audit.get("ai_answers") or []
    if ai:
        nums.append((f'{sum(1 for q in ai if q["named"])} of {len(ai)}', "AI answers name you"))
    P.append(f'<div class="top"><div class="ring"><svg viewBox="0 0 200 200"><circle cx="100" cy="100" r="{r}" fill="none" stroke="#e6e9ef" stroke-width="18"/>'
             f'<circle cx="100" cy="100" r="{r}" fill="none" stroke="#0f8a55" stroke-width="18" stroke-linecap="round" stroke-dasharray="{(n_ok / checked if checked else 0) * c:.1f} {c:.1f}"/></svg>'
             f'<div class="in"><div>{n_ok}/{checked}<small>checks in place</small></div></div></div>'
             f'<div><p class="v"><em>{n_bad} gap{"s" if n_bad != 1 else ""}</em> found. <span>{n_ok} thing{"s" if n_ok != 1 else ""}</span> in place.</p>'
             '<div class="nums">' + "".join(f"<div><b>{E(v)}</b>{E(lab)}</div>" for v, lab in nums) + f"<div><b>{checked} of {len(FINDINGS)}</b>points checked</div></div></div></div>")
    if probs:
        P.append("<h2>The three fixes worth making first</h2>")
        for i, f in enumerate(probs[:3], 1):
            P.append(f'<div class="fx"><i>{i:02d}</i><div><b>{E(f["fix_title"])}</b><span>{E(clip(fs[f["id"]]["seen"], 150))}</span></div></div>')
    rows = [{"name": b["name"], "reviews": b.get("reviews"), "you": True}] + [dict(x, you=False) for x in (audit.get("rivals") or [])]
    counted = sorted((x for x in rows if isinstance(x.get("reviews"), (int, float)) and not isinstance(x.get("reviews"), bool)), key=lambda x: -x["reviews"])[:4]
    if not any(x["you"] for x in counted):
        counted = []
    left = ""
    if len(counted) >= 2:
        top = max(x["reviews"] for x in counted) or 1
        left = "<div><h2>Google reviews, side by side</h2>" + "".join(
            f'<div class="row{" you" if x["you"] else ""}"><div>{E(clip(x["name"], 22))}</div><div class="t"><i style="width:{max(2, round(100 * x["reviews"] / top))}%"></i></div><div class="c">{E(x["reviews"])}</div></div>' for x in counted) + "</div>"
    right = ""
    if ai:
        right = ("<div><h2>Asked for a recommendation, AI tools said</h2><div class=\"ai\">" + "".join(f'<span class="{"y" if q["named"] else ""}">{E(clip(q["tool"], 22))}: {"named" if q["named"] else "not named"}</span>' for q in ai[:5])
                 + f'</div><p style="margin:6px 0 0;color:#5b6478;font-size:11.5px">Question: "{E(clip(ai[0]["question"], 70))}"</p></div>')
    good = [FINDINGS[i]["title"] for i in FINDINGS if fs.get(i, {}).get("status") == "ok"][:4]
    if not right and good:
        right = "<div><h2>Already in place</h2>" + "".join(f'<div style="margin:0 0 4px">✓ {E(clip(g, 60))}</div>' for g in good) + "</div>"
    if left or right:
        P.append(f'<div class="cols">{left}{right}</div>')
    plan = sorted(audit.get("plan") or [], key=lambda x: x.get("month", 0))[:3]
    strong = ("<div><h2>Already in place</h2>" + "".join(f'<div style="margin:0 0 4px">✓ {E(clip(g, 62))}</div>' for g in good[:3]) + "</div>") if good and ai else ""
    first = ("<div><h2>The first three months</h2>" + "".join(f'<div style="margin:0 0 5px"><b>Month {int(x["month"])}:</b> {E(clip("; ".join(x["items"][:2]), 78))}</div>' for x in plan) + "</div>") if plan else ""
    if strong or first:
        P.append(f'<div class="cols">{strong}{first}</div>')
    url = audit.get("published_url") or ""
    logo = data_uri(base, pb.get("logo"))
    P.append('<div class="end"><div>' + (f'<img class="logo" src="{logo}" alt="">' if logo else "")
             + (f"<b>The full report, with every check and a twelve-month plan, is one scan away.</b>" if url else "<b>The full report covers every check and a twelve-month plan.</b>")
             + (f'{E(pb["name"])}' + (f' · {E(pb["contact"])}' if pb.get("contact") else "") if pb.get("name") else "")
             + (f'<div style="color:#5b6478;font-size:11px;margin-top:3px">{E(url)}</div>' if url else "") + "</div>" + (qr.svg(url, 118) if url else "<div></div>") + "</div>"
             '<div class="fine">Compiled from public pages' + (" and what the owner told us" if (audit.get("permission") or {}).get("owner_agreed") else "")
             + f' on {E(audit.get("compiled", ""))}. Nothing here is an estimate: what could not be checked is not counted.</div></div>')
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">'
            f'<title>{E(b["name"])}: local presence audit, one page</title><style>{LEAVE_CSS}</style></head><body>' + "".join(P) + "</body></html>")


def cmd_leave(a):
    audit = load(a.file)
    base = Path(a.file).resolve().parent
    fix, _look = problems(audit, base)
    if fix:
        for x in fix:
            print("FIX   " + x)
        sys.exit(f"{len(fix)} thing(s) to fix before a sheet is made. Run: audit.py check {a.file}")
    out = base / "leave-behind.html"
    out.write_text(render_leave(audit, base), encoding="utf-8")
    print(json.dumps({"page": str(out), "has_code": bool(audit.get("published_url")),
                      "note": "One Letter-size page. Print it from a browser, or make a PDF with: node leave_pdf.mjs " + str(out) + ". "
                              + ("The code leads to the published page." if audit.get("published_url") else "There is no code on it yet: publish the page and set published_url, then run this again.")}, indent=1))


def slugify(name):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", str(name).lower())).strip("-")[:50]


def cmd_batch(a):
    try:
        rows = list(csv.DictReader(Path(a.list).read_text(encoding="utf-8-sig").splitlines()))
    except OSError as e:
        sys.exit(f"Cannot read the list: {e}")
    if not rows or not {"name", "category", "town"} <= {k.strip().lower() for k in rows[0]}:
        sys.exit("The list is a CSV file whose first line is: name,category,town,url (url may be left empty).")
    if len(rows) > 50:
        sys.exit("At most 50 businesses in one list. Each still needs its own checks; a shorter list done well beats a long one done thinly.")
    out = []
    for row in rows:
        r = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
        slug = slugify(r.get("name", ""))
        if not (slug and len(slug) >= 2 and r.get("category") and r.get("town")):
            out.append({"name": r.get("name", ""), "started": False, "why": "a name, a category and a town are all needed"})
            continue
        f = Path("Audits") / slug / "audit.json"
        if f.exists():
            out.append({"name": r["name"], "slug": slug, "started": False, "why": "an audit with this name is already there; it was left as it is"})
            continue
        cmd_new(argparse.Namespace(slug=slug, name=r["name"], category=r["category"], town=r["town"], url=r.get("url", ""), quiet=True))
        site = None
        if r.get("url") and not a.no_site:
            audit = load(f)
            m = measure(r["url"])
            audit["site"] = m
            for fid, (status, seen) in site_suggestions(m).items():
                audit["findings"][fid] = {"status": status, "seen": seen, "source": m.get("final_url") or m["url"], "on": m["seen"], "by": "audit.py site"}
            save(f, audit)
            site = "measured" if m.get("reached") else "not reached"
        out.append({"name": r["name"], "slug": slug, "started": True, "audit": str(f), "website": site or "no address given"})
    print(json.dumps({"businesses": out, "note": "Each audit is started and its website measured where an address was given. Every other check is still made one business at a time: "
                      "do not copy findings from one business to another, and do not mark a check without seeing it for that business. `audit.py index` lists them all."}, indent=1))


def cmd_index(a):
    root = Path("Audits")
    rows = []
    for f in sorted(root.glob("*/audit.json")):
        try:
            au = json.loads(f.read_text(encoding="utf-8"))
            sc = scores(au)
        except (ValueError, KeyError, OSError):
            continue
        n_ok, n_bad = sum(x["ok"] for x in sc), sum(x["problem"] for x in sc)
        page = root / "_site" / str(au.get("address")) / "index.html"
        rows.append((au["business"], n_ok, n_bad, n_ok + n_bad, f.parent.name, page if page.is_file() else None, au.get("published_url") or "", (f.parent / "leave-behind.html").is_file()))
    if not rows:
        sys.exit("No audits found in the Audits folder here.")
    body = "".join(
        f'<tr><td><b>{E(b["name"])}</b><br><span>{E(b.get("category", ""))} · {E(b.get("town", ""))}</span></td><td class="bad">{bad}</td><td class="ok">{ok}</td><td>{done} of {len(FINDINGS)}</td><td>'
        + (f'<a href="{E(page.relative_to(root).as_posix())}">page</a>' if page else "not built") + (f' · <a href="{E(slug)}/leave-behind.html">one-page sheet</a>' if leave else "")
        + (f'<br><span>{E(url)}</span>' if url else "") + "</td></tr>" for b, ok, bad, done, slug, page, url, leave in sorted(rows, key=lambda x: -x[2]))
    (root / "index.html").write_text(
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Audits</title>'
        "<style>body{font:17px/1.5 system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;margin:0;padding:32px clamp(16px,5vw,48px);color:#10131c}h1{margin:0 0 4px}p{color:#5b6478;margin:0 0 22px}"
        ".scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;min-width:640px}th,td{text-align:left;padding:12px 14px 12px 0;border-bottom:1px solid #dfe3ea;vertical-align:top}"
        "th{font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:#5b6478}td span{color:#5b6478;font-size:14.5px}.bad{color:#c2303a;font-weight:800;font-size:22px}.ok{color:#0f8a55;font-weight:800;font-size:22px}</style></head><body>"
        f"<h1>Audits</h1><p>{len(rows)} on this computer, most gaps first. This list is for you: it stays on this computer and is never published.</p>"
        f'<div class="scroll"><table><tr><th>Business</th><th>Gaps</th><th>In place</th><th>Checked</th><th>Pages</th></tr>{body}</table></div></body></html>', encoding="utf-8")
    print(json.dumps({"index": str(root / "index.html"), "audits": len(rows), "note": "This list stays on this computer. It sits outside the folder that is published, so the private addresses are not gathered in one public place."}, indent=1))


def cmd_dossier(a):
    audit = load(a.file)
    base = Path(a.file).resolve().parent
    fix, _look = problems(audit, base)
    since = None
    if a.since:
        since = load(a.since)
        if (since.get("business") or {}).get("name") != audit["business"]["name"]:
            sys.exit("--since is an earlier audit of the same business. The names in the two files differ.")
    if fix:
        for x in fix:
            print("FIX   " + x)
        sys.exit(f"{len(fix)} thing(s) to fix before a page is made. Run: audit.py check {a.file}")
    root = Path(a.file).resolve().parent.parent / "_site"
    addr = audit.get("address") or secrets.token_urlsafe(9).lower().replace("_", "-")
    if not re.fullmatch(r"[a-z0-9-]{8,40}", addr):
        sys.exit("The audit's address must be 8 to 40 lower-case letters, digits or hyphens. Remove it from the file and one will be made.")
    if a.view == "builder":                                           # the worksheet never goes in the folder that gets published
        out = Path(a.file).resolve().parent / "worksheet.html"
        out.write_text(render(audit, a.style, a.view, base, since), encoding="utf-8")
        return print(json.dumps({"page": str(out), "style": a.style, "view": "builder",
                                 "note": "This is the builder's own worksheet: it names the AI Momentum Studio tool for each fix. It stays on this computer and is never published. Do not send it to the owner."}, indent=1))
    out = root / addr / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(audit, a.style, a.view, base, since), encoding="utf-8")
    (root / "_headers").write_text("/*\n  X-Robots-Tag: noindex, nofollow, noarchive\n  Referrer-Policy: no-referrer\n", encoding="utf-8")
    (root / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    if not (root / "index.html").exists():
        (root / "index.html").write_text('<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><title>Private</title><p>Nothing to see here.</p>', encoding="utf-8")
    print(json.dumps({"page": str(out), "path_when_published": "/" + out.parent.name + "/", "style": a.style, "view": a.view,
                      "site_folder": str(root),
                      "note": "This is the page for the business owner. It sits at a private address and asks search engines not to list it. Anyone who has the link can open it. "
                              "Publish the whole site folder with publish.py, or send the file."}, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new"); p.add_argument("slug"); p.add_argument("--name", required=True); p.add_argument("--category", required=True)
    p.add_argument("--town", required=True); p.add_argument("--url", default=""); p.set_defaults(fn=cmd_new)
    p = sub.add_parser("preparer"); p.add_argument("file"); p.add_argument("--replace", action="store_true"); p.set_defaults(fn=cmd_preparer)
    p = sub.add_parser("site"); p.add_argument("url"); p.add_argument("--into"); p.set_defaults(fn=cmd_site)
    p = sub.add_parser("check"); p.add_argument("file"); p.set_defaults(fn=cmd_check)
    p = sub.add_parser("dossier"); p.add_argument("file"); p.add_argument("--style", choices=("classified", "plain"), default="classified")
    p.add_argument("--view", choices=("client", "builder"), default="client"); p.add_argument("--since"); p.set_defaults(fn=cmd_dossier)
    p = sub.add_parser("gaps"); p.add_argument("file"); p.set_defaults(fn=cmd_gaps)
    p = sub.add_parser("leave"); p.add_argument("file"); p.set_defaults(fn=cmd_leave)
    p = sub.add_parser("batch"); p.add_argument("list"); p.add_argument("--no-site", action="store_true"); p.set_defaults(fn=cmd_batch)
    p = sub.add_parser("index"); p.set_defaults(fn=cmd_index)
    p = sub.add_parser("plan"); p.add_argument("file"); p.add_argument("--replace", action="store_true"); p.set_defaults(fn=cmd_plan)
    p = sub.add_parser("catalog"); p.set_defaults(fn=cmd_catalog)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
