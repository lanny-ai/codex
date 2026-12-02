#!/usr/bin/env python3
"""Local Presence Audit: what a nearby customer finds when they look for one local business, and what to fix first.

  audit.py new   SLUG --name "Rosa's Bakery" --category bakery --town "Mesa, AZ" [--url https://...]
                                    start Audits/SLUG/audit.json with every check from the catalog marked not checked
  audit.py site  URL [--into Audits/SLUG/audit.json]
                                    measure the home page (secure, phone layout, speed, tap-to-call, form or booking,
                                    business details marked up for search). Prints the facts; with --into, records them
  audit.py check Audits/SLUG/audit.json
                                    FIX lines for anything unsupported, LOOK lines to read again. Run until no FIX is left
  audit.py dossier Audits/SLUG/audit.json [--style classified|plain] [--view client|member]
                                    the page: Audits/_site/<private address>/index.html. Refuses while a FIX remains
  audit.py gaps  Audits/SLUG/audit.json
                                    the problems found that no Build Room tool fixes yet, as labels for buildroom_report
  audit.py catalog                  every check, how it is made, and the tool that fixes it

The rule the whole tool rests on: nothing on the page is estimated. A check is `ok`, `problem` or `not_checked`.
`ok` and `problem` each carry what was seen, where, and on what date. A number without a source is refused.
What could not be checked is shown as not checked, never guessed.

`site` goes online to the one address it is given and nowhere else. The other commands stay on this computer.
Standard library only.
"""
import argparse, html, json, re, secrets, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
CATALOG = json.loads((HERE.parent / "assets" / "findings.json").read_text(encoding="utf-8"))
FINDINGS = {f["id"]: f for f in CATALOG["findings"]}
STATUSES = ("ok", "problem", "not_checked")
BOOKING = ("calendly.com", "acuityscheduling.com", "squareup.com/appointments", "square.site", "booksy.com", "vagaro.com", "mindbodyonline.com",
           "leadconnectorhq.com", "msgsndr.com", "setmore.com", "simplybook", "opentable.com", "resy.com", "toasttab.com", "housecallpro.com", "jobber")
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
        elif tag == "iframe" and a.get("src"):
            self.iframes.append(a["src"])
        elif tag == "img":
            self.imgs += 1
            self.noalt += 0 if a.get("alt", "").strip() else 1
        elif tag in ("title", "h1"):
            self._in, self._buf = tag, []
        elif tag == "script":
            self._in, self._buf = ("ld" if "ld+json" in a.get("type", "") else "skip"), []
        elif tag == "style":
            self._in, self._buf = "skip", []

    def handle_endtag(self, tag):
        if self._in == "title" and tag == "title":
            self.title = " ".join("".join(self._buf).split())
        elif self._in == "h1" and tag == "h1":
            self.h1.append(" ".join("".join(self._buf).split()))
        elif self._in == "ld" and tag == "script":
            self.ld.append("".join(self._buf))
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
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; BuildRoomOS-audit/1)", "Accept": "text/html,*/*"})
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
    return {
        "url": url, "final_url": final, "reached": True, "status": status, "seen": date.today().isoformat(),
        "secure": final.lower().startswith("https://"), "seconds_to_answer": secs, "page_kb": round(len(raw) / 1024),
        "phone_layout": "viewport" in p.meta, "title": p.title[:160], "description": p.meta.get("description", "")[:300],
        "headline": (p.h1[0] if p.h1 else "")[:200], "headlines": len(p.h1),
        "tap_to_call": tel, "phone_numbers_in_text": phones,
        "forms": p.forms, "booking_tools": booking,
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
        "business": {"name": a.name, "category": a.category, "town": a.town, "url": a.url or "", "summary": "", "known_for": ""},
        "prepared_by": {"name": "", "contact": "", "accent": "", "ink": "", "paper": ""},
        "permission": {"owner_agreed": False, "note": ""},
        "site": None,
        "rivals": [],
        "ai_answers": [],
        "findings": {fid: {"status": "not_checked", "seen": "", "source": "", "on": ""} for fid in FINDINGS},
        "plan": [],
    }
    save(f, audit)
    print(f"Started {f}. Every check is marked not checked. Next: audit.py site {a.url or 'URL'} --into {f}")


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


def problems(audit):
    fix, look = [], []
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
    for i, s in enumerate(audit.get("plan") or []):
        if not str(s.get("title", "")).strip():
            fix.append(f"plan[{i}]: no title")
    blob = json.dumps({k: audit.get(k) for k in ("business", "prepared_by", "rivals", "ai_answers", "findings", "plan")}, ensure_ascii=False)
    if LEFTOVER.search(blob):
        fix.append("a placeholder is left in the text (for example [needs you], TBD or YOUR NAME)")
    if DASH.search(blob):
        fix.append("an em or en dash is in the text. Use a comma, a period or 'to'")
    if PROMISE.search(json.dumps([audit.get("business"), audit.get("plan")], ensure_ascii=False)):
        look.append("the summary or plan uses a word like 'guarantee' or '#1'. Promise the work, never the result")
    checked = sum(1 for f in fs.values() if f.get("status") in ("ok", "problem"))
    if checked < 8:
        look.append(f"only {checked} of {len(FINDINGS)} checks were made. The page will say so; make more if you can")
    if not str((audit.get("prepared_by") or {}).get("name", "")).strip():
        look.append("prepared_by.name is empty: the page will not say who prepared it")
    if not str(b.get("summary", "")).strip():
        look.append("business.summary is empty: the page opens better with two or three sentences on what this business is and is known for")
    return fix, look


def cmd_check(a):
    fix, look = problems(load(a.file))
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


def cmd_gaps(a):
    audit = load(a.file)
    gaps = {}
    for f in ranked(audit):
        if f["gap"]:
            gaps["gap-" + f["gap"]] = gaps.get("gap-" + f["gap"], 0) + 1
    print(json.dumps({"kinds": gaps, "names": {k: CATALOG["gaps"][k[4:]] for k in gaps},
                      "note": "Pass \"kinds\" to buildroom_report with this session's name. It carries labels and counts only: no business name, no town, nothing the owner said."}, indent=1))


def cmd_catalog(a):
    rows = [{"id": f["id"], "area": f["area"], "title": f["title"], "fix_title": f["fix_title"], "check": f["check"], "how": CATALOG["how"][f["how"]], "problem_when": f["problem_when"],
             "fixed_by": f["tool"] or None, "say": f["say"], "no_tool_yet": CATALOG["gaps"][f["gap"]] if f["gap"] else None} for f in CATALOG["findings"]]
    print(json.dumps({"version": CATALOG["version"], "checks": rows}, indent=1))


# ---------------------------------------------------------------- the page
E = lambda s: html.escape(str(s if s is not None else ""), quote=True)
CSS_CLASSIFIED = """
:root{--bg:#0a0a0e;--panel:#141018;--line:#2a1c20;--ink:#e8e4dc;--mute:#9a948a;--red:#c8202c;--gold:#d9a441;--ok:#4caf6a}
body{background:var(--bg);color:var(--ink);font:17px/1.65 'Source Sans 3',system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}
.bar{height:4px;background:linear-gradient(90deg,var(--red),var(--gold),var(--red))}
.kicker,.meta,.stamp,.foot{font-family:'Special Elite','Courier New',ui-monospace,monospace;letter-spacing:.18em;text-transform:uppercase}
.kicker{color:var(--red);font-size:13px}h1{font-family:'Oswald',Impact,'Arial Narrow',sans-serif;font-size:clamp(34px,7vw,60px);letter-spacing:.06em;text-transform:uppercase;margin:10px 0 6px;line-height:1.05}
.sub{color:var(--gold);font-family:'Oswald',sans-serif;letter-spacing:.2em;text-transform:uppercase;font-size:15px}
.meta{color:var(--mute);font-size:11.5px;margin-top:14px}.stamp{display:inline-block;margin-top:16px;border:2px solid var(--red);color:var(--red);padding:4px 16px;transform:rotate(-2deg);font-size:13px}
.subject{background:linear-gradient(135deg,#231016,#15121c);border:1px solid var(--line)}.subject h2{font-family:'Oswald',sans-serif;font-size:34px;letter-spacing:.04em}
.subject .org{color:var(--gold)}.subject .url{color:var(--mute);font-family:'Special Elite',monospace;font-size:13px}
h3{font-family:'Oswald',sans-serif;color:var(--red);letter-spacing:.2em;text-transform:uppercase;font-size:17px;border-bottom:1px solid var(--line);padding-bottom:8px}
th{font-family:'Oswald',sans-serif;color:var(--gold);letter-spacing:.16em;text-transform:uppercase;font-size:12px}td,th{border-bottom:1px solid var(--line)}
.card{background:var(--panel);border:1px solid var(--line)}.num{font-family:'Oswald',sans-serif;color:var(--gold)}.edge{color:var(--ok)}
.pill.problem{background:#3a1216;color:#ff8a8f}.pill.ok{background:#12301c;color:#7fd99a}.pill.not_checked{background:#22222a;color:var(--mute)}
.meter i{background:linear-gradient(90deg,var(--red),var(--gold))}.meter{background:#1d1820}.note{border-left:3px solid var(--gold);background:var(--panel)}
a{color:var(--gold)}.foot{color:var(--mute);font-size:11px}.small{color:var(--mute)}
"""
CSS_PLAIN = """
:root{--bg:__PAPER__;--panel:#f5f6f8;--line:#dfe3ea;--ink:__INK__;--mute:#5b6478;--accent:__ACCENT__;--ok:#0f7a4d;--bad:#a4262c}
body{background:var(--bg);color:var(--ink);font:18px/1.6 system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}
.bar{height:6px;background:var(--accent)}.kicker{color:var(--mute);font-size:14px;letter-spacing:.08em;text-transform:uppercase}
h1{font-size:clamp(30px,6vw,46px);letter-spacing:-.02em;margin:8px 0 4px;line-height:1.1}.sub{color:var(--mute)}.meta{color:var(--mute);font-size:14px;margin-top:10px}.stamp{display:none}
.subject{background:var(--panel);border:1px solid var(--line)}.subject h2{font-size:30px;letter-spacing:-.01em}.subject .org,.subject .url{color:var(--mute)}
h3{font-size:22px;letter-spacing:-.01em;border-bottom:2px solid var(--accent);padding-bottom:8px}
th{color:var(--mute);font-size:13px;letter-spacing:.06em;text-transform:uppercase}td,th{border-bottom:1px solid var(--line)}
.card{background:var(--panel);border:1px solid var(--line)}.num{color:var(--accent);font-weight:700}.edge{color:var(--ok);font-weight:600}
.pill.problem{background:#fbe9ea;color:var(--bad)}.pill.ok{background:#e6f4ec;color:var(--ok)}.pill.not_checked{background:#eceef2;color:var(--mute)}
.meter i{background:var(--accent)}.meter{background:#e6e9ef}.note{border-left:4px solid var(--accent);background:var(--panel)}
a{color:var(--accent)}.foot,.small{color:var(--mute)}.foot{font-size:14px}
"""
CSS_BASE = """
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}body{margin:0}
.wrap{max-width:900px;margin:0 auto;padding:0 clamp(16px,5vw,40px) 80px}header{text-align:center;padding:44px 0 30px}
.subject{text-align:center;padding:30px 20px;border-radius:8px;margin:0 0 34px}.subject h2{margin:0 0 4px}.subject p{margin:2px 0}
section{margin:44px 0 0}h3{margin:0 0 18px}p{margin:0 0 14px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:16px}td,th{text-align:left;padding:10px 12px 10px 0;vertical-align:top}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px}.card{border-radius:8px;padding:16px 18px}
.card b{display:block;font-size:17px}.card .big{font-size:30px;line-height:1.1;margin:6px 0 2px}
.opp{display:grid;grid-template-columns:54px 1fr;gap:6px 14px;margin:0 0 22px}.opp .num{font-size:34px;line-height:1}.opp h4{margin:0 0 4px;font-size:19px}.opp p{margin:0 0 6px}
.pill{display:inline-block;border-radius:99px;padding:2px 12px;font-size:13px;font-weight:600;white-space:nowrap}
.meter{height:12px;border-radius:99px;overflow:hidden;margin:8px 0 4px}.meter i{display:block;height:100%}
.note{padding:14px 18px;border-radius:0 8px 8px 0;margin:18px 0 0}.small{font-size:14.5px}.foot{text-align:center;margin-top:60px;line-height:1.9}
.check{padding:12px 0;border-bottom:1px solid var(--line)}.check:last-child{border:0}.check b{font-size:17px}
@media print{body{background:#fff;color:#000}.bar{display:none}}
"""
LABEL = {"problem": "Needs work", "ok": "In place", "not_checked": "Not checked"}


def hexcolor(v, default):
    return v if isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v) else default


def render(audit, style, view):
    b, pb, fs = audit["business"], audit.get("prepared_by") or {}, audit["findings"]
    classified = style == "classified"
    sc, top = scores(audit), ranked(audit)[:4]
    checked = sum(s["ok"] + s["problem"] for s in sc)
    words = {"profile": "Subject Profile", "rivals": "Competitive Intelligence", "ai": "AI Visibility", "opps": "Hidden Multipliers", "all": "Full Findings", "plan": "Recommended Plan",
             "kick": "// Confidential // Local Presence Intelligence //", "title": "Local Presence Dossier"} if classified else \
            {"profile": "The business", "rivals": "Nearby competitors", "ai": "What AI tools say", "opps": "Biggest opportunities", "all": "Every check", "plan": "Recommended plan",
             "kick": "Local presence audit", "title": "Local Presence Audit"}
    P = []
    P.append(f'<div class="bar"></div><div class="wrap"><header><div class="kicker">{E(words["kick"])}</div><h1>{E(words["title"])}</h1>'
             f'<div class="sub">{E(b["category"])} · {E(b["town"])}</div>'
             f'<div class="meta">Compiled {E(audit.get("compiled", ""))} · {checked} of {len(FINDINGS)} checks made'
             + (f' · Prepared by {E(pb["name"])}' if pb.get("name") else "") + "</div>"
             + ('<div class="stamp">Eyes only</div>' if classified else "") + "</header>")
    P.append(f'<div class="subject"><h2>{E(b["name"])}</h2><p class="org">{E(b["category"])} · {E(b["town"])}</p>' + (f'<p class="url">{E(b["url"])}</p>' if b.get("url") else "") + "</div>")
    # the four questions
    P.append('<section><div class="grid">')
    for s in sc:
        done = s["ok"] + s["problem"]
        P.append(f'<div class="card"><b>{E(s["name"])}</b><span class="small">{E(s["question"])}</span>'
                 f'<div class="big num">{s["ok"]} of {done}</div><span class="small">in place' + (f', {s["not_checked"]} not checked' if s["not_checked"] else "") + "</span></div>")
    P.append("</div></section>")
    if b.get("summary") or b.get("known_for"):
        P.append(f'<section><h3>{E(words["profile"])}</h3>' + (f"<p>{E(b['summary'])}</p>" if b.get("summary") else "")
                 + (f'<div class="note"><b>Known for:</b> {E(b["known_for"])}</div>' if b.get("known_for") else "") + "</section>")
    # opportunities
    if top:
        P.append(f'<section><h3>{E(words["opps"])}</h3>')
        for i, f in enumerate(top, 1):
            got = fs[f["id"]]
            fix = ""
            if view == "member":
                fix = (f'<p class="small"><b>Fix it with:</b> say <b>{E(f["say"])}</b> ({E(f["tool"])})</p>' if f["tool"]
                       else f'<p class="small"><b>No Build Room tool yet:</b> {E(CATALOG["gaps"][f["gap"]])}. Do this one by hand for now.</p>')
            P.append(f'<div class="opp"><div class="num">{i:02d}</div><div><h4>{E(f["fix_title"])}</h4><p>{E(got["seen"])}</p><p class="small">{E(f["why"])}</p>{fix}</div></div>')
        P.append("</section>")
    elif checked:
        P.append(f'<section><h3>{E(words["opps"])}</h3><p>No problems were found in the checks that were made.</p></section>')
    # rivals
    rivals = audit.get("rivals") or []
    if rivals:
        P.append(f'<section><h3>{E(words["rivals"])}</h3><div class="scroll"><table><tr><th>Business</th><th>Rating</th><th>Reviews</th><th>Their strength</th><th>Your edge</th></tr>')
        for r in rivals:
            P.append(f'<tr><td>{E(r["name"])}</td><td>{E(r["rating"]) if r.get("rating") is not None else "not seen"}</td><td>{E(r["reviews"]) if r.get("reviews") is not None else "not seen"}</td>'
                     f'<td>{E(r.get("strength", ""))}</td><td class="edge">{E(r.get("edge", ""))}</td></tr>')
        srcs = sorted({f'{r["source"]} on {r["on"]}' for r in rivals if r.get("source")})
        P.append("</table></div>" + (f'<p class="small" style="margin-top:10px">Ratings and review counts as seen at {E("; ".join(srcs))}.</p>' if srcs else "") + "</section>")
    # AI answers
    ai = audit.get("ai_answers") or []
    if ai:
        named = sum(1 for q in ai if q["named"])
        P.append(f'<section><h3>{E(words["ai"])}</h3><p><b>{E(b["name"])} was named in {named} of {len(ai)} answers.</b></p>'
                 f'<div class="meter"><i style="width:{round(100 * named / len(ai))}%"></i></div><div class="scroll"><table><tr><th>Tool</th><th>Question asked</th><th>Named?</th><th>Who it named</th></tr>')
        for q in ai:
            P.append(f'<tr><td>{E(q["tool"])}<br><span class="small">{E(q["on"])}</span></td><td>{E(q["question"])}</td><td>{"Yes" if q["named"] else "No"}</td><td>{E(", ".join(q.get("others") or []))}</td></tr>')
        P.append('</table></div><p class="small" style="margin-top:10px">AI answers change from one asking to the next. This is what these tools said on the dates shown.</p></section>')
    # every check
    P.append(f'<section><h3>{E(words["all"])}</h3>')
    for key, name, _q in CATALOG["areas"]:
        P.append(f'<h4 style="margin:22px 0 4px">{E(name)}</h4>')
        for f in (x for x in CATALOG["findings"] if x["area"] == key):
            got = fs.get(f["id"], {"status": "not_checked"})
            st = got.get("status", "not_checked")
            body = (f'<p style="margin:6px 0 2px">{E(got.get("seen", ""))}</p><p class="small" style="margin:0">Seen at {E(got.get("source", ""))} on {E(got.get("on", ""))}.</p>' if st != "not_checked"
                    else '<p class="small" style="margin:6px 0 0">Not checked for this report.</p>')
            P.append(f'<div class="check"><span class="pill {st}">{LABEL[st]}</span> <b>{E(f["title"])}</b>{body}</div>')
    P.append("</section>")
    plan = audit.get("plan") or []
    if plan:
        P.append(f'<section><h3>{E(words["plan"])}</h3>')
        for s in plan:
            P.append(f'<div class="check"><b>{E(s["title"])}</b>' + (f'<p style="margin:6px 0 0">{E(s["what"])}</p>' if s.get("what") else "") + "</div>")
        P.append("</section>")
    P.append('<div class="foot">' + (f'Prepared by {E(pb["name"])}' + (f' · {E(pb["contact"])}' if pb.get("contact") else "") + "<br>" if pb.get("name") else "")
             + f'Compiled from public pages{" and what the owner told us" if (audit.get("permission") or {}).get("owner_agreed") else ""} on the dates shown. '
               "Nothing here is an estimate: a check that could not be made is marked not checked.</div></div>")
    css = CSS_BASE + (CSS_CLASSIFIED if classified else CSS_PLAIN.replace("__PAPER__", hexcolor(pb.get("paper"), "#ffffff")).replace("__INK__", hexcolor(pb.get("ink"), "#0f1424"))
                      .replace("__ACCENT__", hexcolor(pb.get("accent"), "#12379b")))
    fonts = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Oswald:wght@500;600&family=Source+Sans+3:wght@400;600&family=Special+Elite&display=swap" rel="stylesheet">'
             if classified else "")
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="robots" content="noindex,nofollow,noarchive">'
            f'<title>{E(b["name"])}: {E(words["title"])}</title>{fonts}<style>{css}</style></head><body>' + "".join(P) + "</body></html>")


def cmd_dossier(a):
    audit = load(a.file)
    fix, _look = problems(audit)
    if fix:
        for x in fix:
            print("FIX   " + x)
        sys.exit(f"{len(fix)} thing(s) to fix before a page is made. Run: audit.py check {a.file}")
    root = Path(a.file).resolve().parent.parent / "_site"
    addr = audit.get("address") or secrets.token_urlsafe(9).lower().replace("_", "-")
    if not re.fullmatch(r"[a-z0-9-]{8,40}", addr):
        sys.exit("The audit's address must be 8 to 40 lower-case letters, digits or hyphens. Remove it from the file and one will be made.")
    if a.view == "member":                                           # the worksheet never goes in the folder that gets published
        out = Path(a.file).resolve().parent / "worksheet.html"
        out.write_text(render(audit, a.style, a.view), encoding="utf-8")
        return print(json.dumps({"page": str(out), "style": a.style, "view": "member",
                                 "note": "This is the member's own worksheet: it names the Build Room tool for each fix. It stays on this computer and is never published. Do not send it to the owner."}, indent=1))
    out = root / addr / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(audit, a.style, a.view), encoding="utf-8")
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
    p = sub.add_parser("site"); p.add_argument("url"); p.add_argument("--into"); p.set_defaults(fn=cmd_site)
    p = sub.add_parser("check"); p.add_argument("file"); p.set_defaults(fn=cmd_check)
    p = sub.add_parser("dossier"); p.add_argument("file"); p.add_argument("--style", choices=("classified", "plain"), default="classified")
    p.add_argument("--view", choices=("client", "member"), default="client"); p.set_defaults(fn=cmd_dossier)
    p = sub.add_parser("gaps"); p.add_argument("file"); p.set_defaults(fn=cmd_gaps)
    p = sub.add_parser("catalog"); p.set_defaults(fn=cmd_catalog)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
