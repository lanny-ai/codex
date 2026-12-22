#!/usr/bin/env python3
"""Local Presence Audit: nothing estimated, every problem tied to a tool or a named gap, the owner's page private,
the builder's worksheet never published. Websites and Cloudflare are played by stand-ins; nothing here goes online.

Usage:  python3 studio/tests/localaudit/run_tests.py
"""
import ast, html, http.server, json, os, re, subprocess, sys, tempfile, threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SK = ROOT / "skills/studio-local-presence-audit"
AUDIT, PUBLISH = SK / "scripts/audit.py", SK / "scripts/publish.py"
RESULTS = []
TOKEN = "cf-secret-token-1234567890abcdef"

GOOD = """<!doctype html><html><head><title>Rosa's Bakery | Mesa</title><script async src="https://www.googletagmanager.com/gtag/js?id=G-TEST"></script><meta name="viewport" content="width=device-width">
<meta name="description" content="Bread and cakes in Mesa."><script type="application/ld+json">{"@context":"https://schema.org","@type":"Bakery",
"name":"Rosa's Bakery","telephone":"+1-480-555-0100","address":{"@type":"PostalAddress","addressLocality":"Mesa"},"openingHours":"Mo-Sa 06:00-15:00"}</script></head>
<body><h1>Fresh bread every morning</h1><a href="tel:+14805550100">Call us</a><form action="/x"><input name="e"></form>
<a href="https://www.facebook.com/rosas">Facebook</a><a href="https://maps.app.goo.gl/abc">Map</a><img src="a.jpg"><img src="b.jpg" alt="Sourdough"><iframe src="https://www.youtube.com/embed/abc"></iframe></body></html>"""
BARE = "<html><head><title>Shop</title></head><body><h1>Welcome</h1><p>Call (480) 555-0199 today.</p></body></html>"


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  — {str(detail)[:400]}" if detail and not ok else ""))


class Site(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        code, body = (200, GOOD) if self.path == "/good" else (200, BARE) if self.path == "/bare" else (500, "no")
        raw = body.encode()
        self.send_response(code); self.send_header("Content-Type", "text/html"); self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)


def run(cwd, script, *args, env=None):
    p = subprocess.run([sys.executable, "-B", str(script), *map(str, args)], capture_output=True, text=True, cwd=str(cwd), timeout=120,
                       env={**{k: v for k, v in os.environ.items() if not k.startswith("CLOUDFLARE_")}, "PYTHONDONTWRITEBYTECODE": "1", **(env or {})})
    return p.returncode, p.stdout, p.stderr


def main():
    cat = json.loads((SK / "assets/findings.json").read_text())
    F = {f["id"]: f for f in cat["findings"]}
    guide = (ROOT / "connector/guide.html").read_text()
    areas = {a[0] for a in cat["areas"]}

    # ---- the catalog
    check("catalog: thirty-two checks across five areas", len(F) == 32 and all(f["area"] in areas for f in F.values()) and len(areas) == 5)
    check("catalog: every check is fixed by a tool or is a named gap, never both and never neither",
          all(bool(f["tool"]) != bool(f["gap"]) for f in F.values()), [f["id"] for f in F.values() if bool(f["tool"]) == bool(f["gap"])])
    check("catalog: every tool named is a real AI Momentum Studio tool", all((ROOT / "skills" / f["tool"] / "SKILL.md").is_file() for f in F.values() if f["tool"]))
    said = [(f["id"], f["say"]) for f in F.values() if f["tool"] and not (f["say"] in guide or f["say"].lower() in (ROOT / "skills" / f["tool"] / "SKILL.md").read_text().lower())]
    check("catalog: the words to say for each fix are words that tool answers to", not said, said)
    check("catalog: every gap has a name, and no gap is left unused", {f["gap"] for f in F.values() if f["gap"]} == set(cat["gaps"]))
    check("catalog: the profile, review and listing checks point at the search tool that already covers them",
          all(F[i]["tool"] == "studio-search-answer-engine" for i in ("profile-category", "review-volume", "review-replies", "listings-consistent")))
    check("catalog: each check says how it is made and when it is a problem", all(f["how"] in cat["how"] and f["check"] and f["problem_when"] and f["why"] and f["fix_title"] and 1 <= f["weight"] <= 5 for f in F.values()))
    check("catalog: what only the owner knows is marked so", {i for i, f in F.items() if f["how"] == "owner"} == {"missed-calls", "follow-up", "repeat-customers", "weekly-numbers", "phone-script", "processes-written", "staff-training"})
    blob = json.dumps(cat, ensure_ascii=False)
    check("catalog: no dashes, no promises", "—" not in blob and "–" not in blob and not re.search(r"guarantee|#1\b", blob, re.I))

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    w = Path(tempfile.mkdtemp())
    af = w / "Audits/rosas/audit.json"

    # ---- starting one
    rc, out, err = run(w, AUDIT, "new", "Rosas Bakery", "--name", "x", "--category", "y", "--town", "z")
    check("new: a slug with spaces or capitals is refused", rc != 0)
    rc, out, err = run(w, AUDIT, "new", "rosas", "--name", "Rosa's <b>Bakery</b>", "--category", "Bakery", "--town", "Mesa, AZ", "--url", base + "/good")
    a = json.loads(af.read_text())
    check("new: every check starts as not checked", rc == 0 and set(a["findings"]) == set(F) and all(v["status"] == "not_checked" for v in a["findings"].values()))
    check("new: the audit gets a private address", re.fullmatch(r"[a-z0-9-]{8,40}", a["address"]) is not None)
    rc, _, err = run(w, AUDIT, "new", "rosas", "--name", "x", "--category", "y", "--town", "z")
    check("new: an existing audit is not overwritten", rc != 0 and "already exists" in err)

    # ---- measuring a website
    rc, out, _ = run(w, AUDIT, "site", base + "/good")
    m = json.loads(out)
    check("site: reads the page's facts", m["reached"] and m["phone_layout"] and m["tap_to_call"] == ["+14805550100"] and m["forms"] == 1 and m["maps_link"]
          and m["social_profiles"] == ["facebook.com"] and "Bakery" in m["structured_data_types"] and m["marks_up_hours"] and m["marks_up_address"] and m["marks_up_phone"]
          and m["images"] == 2 and m["images_without_description"] == 1 and m["headline"] == "Fresh bread every morning", out)
    check("site: finds tracking, video and a short email sign-up", m["tracking_tags"] == ["Google Analytics"] and m["videos_on_page"] == 1 and m["video_from"] == ["youtube.com"] and m["email_fields"] == 0)
    check("site: says what the speed figure is and is not", "not a full speed test" in m["note"])
    check("site: without --into it records nothing", all(v["status"] == "not_checked" for v in json.loads(af.read_text())["findings"].values()))
    a = json.loads(af.read_text())
    a["findings"]["tap-to-call"] = {"status": "problem", "seen": "The owner says the number on the site is the old one.", "source": "the owner", "on": "2026-12-01"}
    af.write_text(json.dumps(a))
    rc, out, _ = run(w, AUDIT, "site", base + "/good", "--into", af)
    a = json.loads(af.read_text())
    check("site --into: records what it can support, with the address and the date", a["findings"]["booking-or-form"]["status"] == "ok" and a["findings"]["booking-or-form"]["source"].endswith("/good")
          and re.fullmatch(r"\d{4}-\d{2}-\d{2}", a["findings"]["booking-or-form"]["on"]) and a["site"]["reached"])
    check("site --into: an unsecured site is a problem, in plain words", a["findings"]["site-works-on-phone"]["status"] == "problem" and "no secure connection" in a["findings"]["site-works-on-phone"]["seen"])
    check("site --into: never overwrites what a person recorded", a["findings"]["tap-to-call"]["source"] == "the owner")
    rc, out, _ = run(w, AUDIT, "site", base + "/bare")
    m = json.loads(out)
    a3 = json.loads(af.read_text())
    check("site --into: tracking and video found are recorded; an email sign-up not found is left for a person to judge",
          a3["findings"]["tracking-installed"]["status"] == "ok" and a3["findings"]["video-present"]["status"] == "ok" and a3["findings"]["email-signup"]["status"] == "not_checked")
    check("site: a number in plain text is not a tap-to-call link", m["tap_to_call"] == [] and m["phone_numbers_in_text"] == ["(480) 555-0199"] and not m["phone_layout"] and m["forms"] == 0)
    rc, out, _ = run(w, AUDIT, "site", base + "/broken")
    check("site: a site that errors is reported, not guessed at", rc == 0 and json.loads(out)["reached"] is False and "error" in json.loads(out)["why"])
    rc, out, _ = run(w, AUDIT, "site", "http://127.0.0.1:9/")
    check("site: a site that cannot be reached is reported", rc == 0 and json.loads(out)["reached"] is False)

    # ---- the checker
    def fixes(mut):
        b = json.loads(af.read_text())
        mut(b)
        t = w / "Audits/rosas/try.json"
        t.write_text(json.dumps(b, ensure_ascii=False))
        rc, out, _ = run(w, AUDIT, "check", t)
        t.unlink()
        return rc, out

    def setf(i, **kw):
        return lambda b: b["findings"].__setitem__(i, kw)
    rc, out = fixes(setf("review-volume", status="problem", seen="Not many reviews.", source="", on="2026-12-02"))
    check("check: a problem with no source is refused", rc != 0 and "review-volume: marked problem without where it was seen" in out, out)
    rc, out = fixes(setf("review-volume", status="problem", seen="", source="Google Maps", on="2026-12-02"))
    check("check: a problem with nothing seen is refused", rc != 0 and "without what was seen" in out)
    rc, out = fixes(setf("review-volume", status="problem", seen="62 reviews.", source="Google Maps", on="last week"))
    check("check: a date that is not a date is refused", rc != 0 and "YYYY-MM-DD" in out)
    rc, out = fixes(setf("review-volume", status="bad", seen="x", source="y", on="2026-12-02"))
    check("check: only ok, problem or not checked", rc != 0 and "status must be" in out)
    rc, out = fixes(lambda b: b["findings"].pop("ads-local"))
    check("check: a check cannot be dropped to hide it", rc != 0 and "ads-local: missing" in out)
    rc, out = fixes(setf("made-up-check", status="problem", seen="x", source="y", on="2026-12-02"))
    check("check: a finding outside the catalog is refused", rc != 0 and "not a check in the catalog" in out)
    rc, out = fixes(setf("missed-calls", status="problem", seen="Calls probably go unanswered.", source="https://example.com", on="2026-12-02"))
    check("check: what only the owner knows cannot be inferred from outside", rc != 0 and "only the owner knows this" in out, out)

    def owner_no_perm(b):
        b["findings"]["tap-to-call"] = {"status": "not_checked"}
        b["findings"]["missed-calls"] = {"status": "problem", "seen": "Voicemail only.", "source": "the owner", "on": "2026-12-02"}
    rc, out = fixes(owner_no_perm)
    check("check: an owner's answer needs the owner to have agreed", rc != 0 and "permission.owner_agreed is false" in out, out)
    rc, out = fixes(lambda b: b.__setitem__("rivals", [{"name": "Desert Crumb", "rating": 4.6, "reviews": 233}]))
    check("check: a rival's rating needs where and when it was seen", rc != 0 and "rivals[0]: a rating or review count needs where it was seen" in out)
    rc, out = fixes(lambda b: b.__setitem__("rivals", [{"name": "Desert Crumb", "rating": "about 4.5", "source": "Google Maps", "on": "2026-12-02"}]))
    check("check: a rating is a number, not a guess in words", rc != 0 and "rating is a number" in out)
    rc, out = fixes(lambda b: b["business"].update(reviews=62))
    check("check: the business's own review count needs a source too", rc != 0 and "business.rating or business.reviews is filled in without" in out)
    rc, out = fixes(lambda b: b.__setitem__("rivals", [{"name": f"R{i}"} for i in range(6)]))
    check("check: at most five rivals", rc != 0 and "at most five" in out)

    def ai_thin(b):
        b["findings"]["ai-answers"] = {"status": "problem", "seen": "Named in 0 of 1.", "source": "ChatGPT", "on": "2026-12-02"}
        b["ai_answers"] = [{"tool": "ChatGPT", "question": "best bakery in Mesa", "on": "2026-12-02", "named": False}]
    rc, out = fixes(ai_thin)
    check("check: AI answers are not scored on fewer than three", rc != 0 and "fewer than three recorded answers" in out)
    rc, out = fixes(lambda b: b.__setitem__("ai_answers", [{"tool": "ChatGPT", "question": "q", "on": "2026-12-02", "named": "sort of"}]))
    check("check: named is yes or no", rc != 0 and "named is true or false" in out)
    rc, out = fixes(lambda b: b["business"].__setitem__("summary", "A bakery — open since 2009."))
    check("check: a dash is refused", rc != 0 and "em or en dash" in out)
    rc, out = fixes(lambda b: b["business"].__setitem__("summary", "TBD"))
    check("check: a placeholder is refused", rc != 0 and "placeholder" in out)
    rc, out = fixes(lambda b: b["prepared_by"].update(cta_label="Book a call", cta_url="javascript:alert(1)"))
    check("check: the button can only lead to a web page, an email or a phone number", rc != 0 and "cta_url starts with https://, mailto: or tel:" in out)
    rc, out = fixes(lambda b: b["prepared_by"].update(cta_label="Book a call", cta_url=""))
    check("check: a button needs both its words and where it leads", rc != 0 and "go together" in out)
    rc, out = fixes(lambda b: b["prepared_by"].update(video="https://evil.example/embed/1"))
    check("check: a video is a YouTube, Loom or Vimeo link, nothing else is embedded", rc != 0 and "YouTube, Loom or Vimeo" in out)
    rc, out = fixes(lambda b: b["business"].update(screenshot="missing.png"))
    check("check: a picture that is not there is refused", rc != 0 and "business.screenshot: the file missing.png is not in the audit's folder" in out)
    rc, out = fixes(lambda b: b["prepared_by"].update(logo="../../../etc/passwd"))
    check("check: a picture must sit in the audit's own folder", rc != 0 and "prepared_by.logo: a picture must sit in the audit's own folder" in out)
    def photo_no_credit(b):
        (af.parent / "front.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        b["business"].update(photo="front.png", photo_credit="")
    rc, out = fixes(photo_no_credit)
    check("check: a photo needs to say whose it is", rc != 0 and "business.photo needs business.photo_credit" in out and "without the owner's say-so" in out)
    rc, out = fixes(lambda b: b.__setitem__("published_url", "https://example.com/somewhere-else/"))
    check("check: the published address must be this audit's own page", rc != 0 and "published_url is the page's full https address" in out)
    rc, out = fixes(lambda b: None)
    check("check: a page with no way to reply is flagged", "cta_url is empty" in out)
    rc, out = fixes(lambda b: b.__setitem__("plan", [{"title": "Month one", "what": "old style"}]))
    check("check: a plan line needs its month and what will be done", rc != 0 and "plan[0]: month is a whole number from 1 to 12" in out and "plan[0]: items is a list" in out)
    rc, out = fixes(lambda b: b.__setitem__("plan", [{"month": 2, "title": "a", "items": ["x"]}, {"month": 2, "title": "b", "items": ["y"]}]))
    check("check: a month cannot appear twice", rc != 0 and "month 2 appears twice" in out)
    rc, out = fixes(lambda b: b.__setitem__("plan", [{"month": 1, "title": "We guarantee more calls", "items": ["x"]}]))
    check("check: a short plan is flagged, not refused", "covers 1 of 12 months" in out)
    check("check: a promised result is flagged to read again", "LOOK" in out and "Promise the work, never the result" in out)

    # ---- a complete audit
    a = json.loads(af.read_text())
    a["business"].update(summary="A family bakery on Main Street.", known_for="Reviews mention the sourdough most.")
    a["prepared_by"].update(name="Northside Local", contact="hello@example.com", accent="#0b6e4f")
    a["permission"]["owner_agreed"] = True

    def s(i, st, seen, src="Google Maps", on="2026-12-02"):
        a["findings"][i] = {"status": st, "seen": seen, "source": src, "on": on}
    s("profile-category", "problem", "The main category is Restaurant. The top three map results use Bakery.")
    s("review-volume", "problem", "62 Google reviews. The three nearest bakeries have 418, 233 and 97.")
    s("review-rating", "ok", "4.7 stars.")
    s("missed-calls", "problem", "Missed calls go to voicemail, checked at closing.", "the owner")
    s("repeat-customers", "problem", "Nothing is sent to past customers.", "the owner")
    s("social-rhythm", "problem", "The newest post is from August 2026.", "https://www.facebook.com/rosas")
    s("brand-consistent", "problem", "The logo on Facebook differs from the website.")
    s("ai-answers", "problem", "Named in 1 of 3 answers.", "ChatGPT, Perplexity, Google AI Overview")
    a["business"].update(rating=4.7, reviews=62, rating_source="Google Maps", rating_on="2026-12-02")
    a["rivals"] = [{"name": "Desert Crumb", "rating": 4.6, "reviews": 233, "strength": "Online ordering", "edge": "Opens two hours earlier", "source": "Google Maps", "on": "2026-12-02"},
                   {"name": "No Numbers Bakery", "strength": "On the same street"}]
    a["ai_answers"] = [{"tool": t, "question": "best bakery in Mesa AZ", "on": "2026-12-02", "named": n, "others": ["Desert Crumb"]} for t, n in (("ChatGPT", False), ("Perplexity", True), ("Google AI Overview", False))]
    af.write_text(json.dumps(a, ensure_ascii=False))
    rc, out, _ = run(w, AUDIT, "plan", af)
    plan = json.loads(out)["months"]
    probs_n = sum(1 for v in a["findings"].values() if v.get("status") == "problem")
    fixes_in_plan = [it for m in plan for it in m["items"] if it in {f["fix_title"] for f in F.values()}]
    check("plan: twelve months, written from the findings", rc == 0 and [m["month"] for m in plan] == list(range(1, 13)) and all(m["title"] and m["items"] for m in plan))
    check("plan: every gap found is in it once, the most valuable first", len(fixes_in_plan) == probs_n == len(set(fixes_in_plan)) and plan[0]["items"][0] == F["profile-category"]["fix_title"], fixes_in_plan)
    check("plan: the audit is run again at the half year and the year end", any("Run this audit again" in it for it in plan[5]["items"]) and any("since month 6" in it for it in plan[11]["items"]))
    check("plan: the later months are upkeep, and not all the same", plan[10]["title"] == "Keep it working" and plan[9]["items"] != plan[10]["items"])
    check("plan: no price is suggested and no result is promised", not re.search(r"\$|guarantee|more customers|more calls|revenue", json.dumps(plan), re.I) and "never suggest a figure" in out)
    rc, _, err = run(w, AUDIT, "plan", af)
    check("plan: an edited plan is not overwritten without being asked", rc != 0 and "--replace" in err)
    a = json.loads(af.read_text())
    a["offer"] = {"monthly": "$750 per month", "annual": "$7,500 for the year", "note": ""}
    import base64
    (af.parent / "site.png").write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="))
    a["business"]["screenshot"] = "site.png"
    a["prepared_by"].update(video="https://youtu.be/abcDEF12345", cta_label="Book a walkthrough", cta_url="https://example.com/book", logo="site.png")
    af.write_text(json.dumps(a, ensure_ascii=False))
    older = json.loads(json.dumps(a)); older["compiled"] = "2026-06-02"; older["business"]["reviews"] = 41
    older["findings"]["review-rating"] = {"status": "problem", "seen": "3.9 stars.", "source": "Google Maps", "on": "2026-06-02"}
    older["findings"]["profile-category"] = {"status": "ok", "seen": "Bakery.", "source": "Google Maps", "on": "2026-06-02"}
    older["ai_answers"] = [dict(q, named=False) for q in a["ai_answers"]]
    (af.parent / "older.json").write_text(json.dumps(older))
    rc, out, _ = run(w, AUDIT, "check", af)
    check("check: a complete, sourced audit passes", rc == 0 and "0 to fix" in out, out)

    # ---- the page
    broken = w / "Audits/rosas/broken.json"
    b = json.loads(af.read_text()); b["findings"]["review-rating"]["source"] = ""
    broken.write_text(json.dumps(b))
    rc, out, err = run(w, AUDIT, "dossier", broken)
    check("dossier: no page while something is unsupported", rc != 0 and "FIX" in out and not (w / "Audits/_site").exists())
    broken.unlink()
    rc, out, _ = run(w, AUDIT, "dossier", af)
    info = json.loads(out)
    page = Path(info["page"]).read_text()
    site = w / "Audits/_site"
    check("dossier: the page is at the audit's private address", rc == 0 and Path(info["page"]).parent.name == a["address"] and info["path_when_published"] == f"/{a['address']}/")
    check("dossier: search engines are told to stay away, three ways", 'content="noindex,nofollow,noarchive"' in page and "X-Robots-Tag: noindex" in (site / "_headers").read_text() and "Disallow: /" in (site / "robots.txt").read_text())
    check("dossier: the root of the site gives nothing away", a["address"] not in (site / "index.html").read_text() and "Rosa" not in (site / "index.html").read_text())
    check("dossier: a business name cannot inject markup", "<b>Bakery</b>" not in page and "Rosa&#x27;s &lt;b&gt;Bakery&lt;/b&gt;" in page)
    order = [page.index(html.escape(F[i]["fix_title"], quote=True)) for i in ("profile-category", "review-volume", "missed-calls", "ai-answers")]
    check("dossier: the opportunities are in the catalog's order of value, four at most", order == sorted(order) and page.count('class="opp"') == 4, order)
    check("dossier: the lower-value problems are not promoted because a tool exists for them", F["brand-consistent"]["fix_title"] not in page.split('class="year"')[0])
    check("dossier: the owner's page names no AI Momentum Studio tool", "studio-" not in page and "Fix it with" not in page and "No AI Momentum Studio tool" not in page and "AI Momentum Studio" not in page)
    check("dossier: what was not checked is shown as not checked, and counted", "Not checked for this report." in page and re.search(r"\d+ of 32 points checked", page) and "not guessed" in page)
    check("dossier: AI answers are a count with the question and date, not a percentage", "was named in 1 of 3 answers" in page and "best bakery in Mesa AZ" in page and page.count('class="an"') == 2 and page.count('class="an yes"') == 1 and "% Visibility" not in page and "AI answers change" in page)
    check("dossier: a rival with no figures gets no bar and no number", "No Numbers Bakery" in page and page.count('class="r1') == 2 and "Rosa&#x27;s &lt;b&gt;Bakery&lt;/b&gt; has 62" in page and "1 of 1 nearby rivals have more" in page)
    ring = re.search(r'aria-label="(\d+) of (\d+) checks in place\. (\d+) need work\. (\d+) were not checked\."', page)
    shops = page.split('class="street"')[1].split('class="walk"')[0]
    b2 = json.loads(af.read_text())
    n_ok = sum(1 for v in b2["findings"].values() if v.get("status") == "ok"); n_bad = sum(1 for v in b2["findings"].values() if v.get("status") == "problem")
    check("dossier: the street has one window for every check, lit, broken or dark as the audit says, nothing more", ring and tuple(map(int, ring.groups())) == (n_ok, n_ok + n_bad, n_bad, 32 - n_ok - n_bad)
          and (shops.count('class="pane ok"'), shops.count('class="pane problem"'), shops.count('class="pane not_checked"')) == (n_ok, n_bad, 32 - n_ok - n_bad) and f"{n_ok} things working, {n_bad} worth fixing." in page)
    check("dossier: strengths come before the gaps", page.index("Reviews mention the sourdough most.") < page.index("fixes worth making first"))
    check("dossier: every area is a shop with a window per check, and the full list opens area by area", page.count('class="shop"') == 5 and page.count('<details class="qa" open>') == 5 and page.count('<i class="pane') >= 64
          and "d.open=false" in page and "querySelectorAll('details.qa')" not in page)
    check("dossier: the footer says where it came from and that nothing is estimated", "Nothing here is an estimate" in page and "what the owner told us" in page and "Prepared by Northside Local" in page)
    check("dossier: classified style by default", "Local Presence Dossier" in page and "Eyes only" in page and "--scheme:dark" in page)
    check("dossier: the business's own name is the headline", re.search(r"<h1[^>]*>Rosa&#x27;s &lt;b&gt;Bakery&lt;/b&gt;: ", page))
    check("dossier: their own website is shown on a phone, with the numbers that were seen", '<div class="phone"><img src="data:image/png;base64,' in page and page.count('class="fig"') >= 3 and "The most reviewed nearby rival has 233" in page)
    check("dossier: a recorded message is embedded from the privacy-friendly player", 'src="https://www.youtube-nocookie.com/embed/abcDEF12345"' in page and "Recorded for Rosa" in page)
    check("dossier: it ends with one button to reply", '<a class="go" href="https://example.com/book" rel="noopener">Book a walkthrough</a>' in page and page.index('class="cta"') > page.index('class="year"'))
    check("dossier: the builder's logo is in the footer", '<img class="logo" src="data:image/png;base64,' in page)
    check("dossier: a shared link previews with the business's name", '<meta property="og:title" content="Rosa&#x27;s &lt;b&gt;Bakery&lt;/b&gt;: Local Presence Dossier">' in page and "gaps found" in page.split("</head>")[0])
    check("dossier: no what-changed section unless an earlier audit is given", "What changed" not in page)
    rc, out2, _ = run(w, AUDIT, "dossier", af, "--since", af.parent / "older.json")
    sp = Path(json.loads(out2)["page"]).read_text()
    check("since: shows what closed, what opened and the counts that moved", "What changed since June 2, 2026" in sp and '<span>gap closed</span><b class="pos">1</b>' in sp and '<span>new gap</span><b class="neg">1</b>' in sp and "1 gap closed since June 2, 2026." in sp.split("</h1>")[0]
          and '41 → 62' in sp and '0/3 → 1/3' in sp and "Lift the star rating: done" in sp and "Only checks made in both audits are compared" in sp, sp[sp.find("What changed"):][:900])
    other = json.loads((af.parent / "older.json").read_text()); other["business"]["name"] = "Someone Else"
    (af.parent / "other.json").write_text(json.dumps(other))
    rc, _, err = run(w, AUDIT, "dossier", af, "--since", af.parent / "other.json")
    check("since: an audit of a different business is refused", rc != 0 and "same business" in err)
    (af.parent / "other.json").unlink(); (af.parent / "older.json").unlink()
    b3 = json.loads(af.read_text())
    b3["business"].update(photo="site.png", photo_credit="Taken by the builder, 2026")
    b3["published_url"] = f"https://audits.example.com/{b3['address']}/"
    af.write_text(json.dumps(b3, ensure_ascii=False))
    rc, out3, _ = run(w, AUDIT, "dossier", af)
    pg = Path(json.loads(out3)["page"]).read_text()
    check("dossier: a photo of the place sits above the name, with its credit", '<div class="shot"><img src="data:image/png' in pg.split("<h1")[0] and "Photo: Taken by the builder, 2026" in pg)
    check("dossier: a printed copy carries a code back to the live page", 'class="qr-print"' in pg and "<svg" in pg.split('class="qr-print"')[1][:200] and b3["published_url"] in pg)
    rc, out3, _ = run(w, AUDIT, "leave", af)
    lv = Path(json.loads(out3)["page"])
    sheet = lv.read_text()
    check("leave-behind: one sheet beside the audit, never in the published folder", rc == 0 and lv == (af.parent / "leave-behind.html").resolve() and not list((w / "Audits/_site").rglob("leave-behind.html")))
    check("leave-behind: the name, the count, three fixes and the code", re.search(r"<h1[^>]*>Rosa&#x27;s &lt;b&gt;Bakery&lt;/b&gt;: ", sheet) and sheet.count('class="fx"') == 3 and f"{n_bad} worth fixing." in sheet and sheet.count('class="shop"') == 5
          and "size:Letter" in sheet and 'aria-label="QR code"' in sheet and json.loads(out3)["has_code"] is True)
    check("leave-behind: names no AI Momentum Studio tool and promises nothing", "studio-" not in sheet and "AI Momentum Studio" not in sheet and "Nothing here is an estimate" in sheet)
    b3["published_url"] = ""; af.write_text(json.dumps(b3, ensure_ascii=False))
    rc, out3, _ = run(w, AUDIT, "leave", af)
    check("leave-behind: with no published page there is no code, and it says so", json.loads(out3)["has_code"] is False and 'aria-label="QR code"' not in lv.read_text() and "no code on it yet" in out3)
    b3["business"].update(photo="", photo_credit=""); af.write_text(json.dumps(b3, ensure_ascii=False))
    run(w, AUDIT, "dossier", af)
    check("dossier: the year is laid out month by month, with both prices as the builder wrote them", page.count('class="mo"') == 12 and "$750 per month" in page and "$7,500 for the year" in page and 'class="fig best"' in page)
    rc, out, _ = run(w, AUDIT, "dossier", af, "--style", "plain")
    plain = Path(json.loads(out)["page"]).read_text()
    check("dossier: plain style uses the builder's color and drops the theater", "--fill:#0b6e4f" in plain and "--onfill:#ffffff" in plain and "Eyes only" not in plain and "Local Presence Audit" in plain and "--scheme:light" in plain)
    check("dossier: neither style fetches anything, says AI Momentum Studio, or wears its colors", all("fonts.g" not in h and "@import" not in h and "AI Momentum Studio" not in h and "#5ce1ff" not in h for h in (page, plain, sheet)))
    b = json.loads(af.read_text()); b["prepared_by"]["accent"] = "red;}</style><script>"
    af.write_text(json.dumps(b))
    rc, out, _ = run(w, AUDIT, "dossier", af, "--style", "plain")
    plain2 = Path(json.loads(out)["page"]).read_text()
    check("dossier: a color that is not a color code falls back to the default", "red;}" not in plain2 and "--fill:#12379b" in plain2)
    b["prepared_by"]["accent"] = "#0b6e4f"; af.write_text(json.dumps(b))
    rc, out, _ = run(w, AUDIT, "dossier", af, "--view", "builder")
    ws = Path(json.loads(out)["page"])
    wtxt = ws.read_text()
    check("worksheet: saved beside the audit, never in the folder that is published", ws == (w / "Audits/rosas/worksheet.html").resolve() and not list(site.rglob("worksheet.html")) and len([p for p in site.iterdir() if p.is_dir()]) == 1)
    check("worksheet: each fix names its tool and the words to say", "say <b>Fix my Google Business Profile</b> (studio-search-answer-engine)" in wtxt and "Get more Google reviews" in wtxt and "querySelectorAll('details.qa')" in wtxt and "#5ce1ff" in wtxt and "Made with AI Momentum Studio." in wtxt)
    check("worksheet: missed calls now point at the tool that fixes them", "say <b>Never miss a lead</b> (studio-never-miss-a-lead)" in wtxt)

    # ---- gaps for the flywheel
    rc, out, _ = run(w, AUDIT, "gaps", af)
    g = json.loads(out)
    check("gaps: the problems no tool fixes yet, as labels and counts", g["kinds"] == {}, out)
    sys.path.insert(0, str(ROOT / "connector"))
    sys.dont_write_bytecode = True
    import usage
    rec, why = usage.clean_report({"skill": "studio-local-presence-audit", "event": "finished", "kinds": g["kinds"]}, {"studio-local-presence-audit"})
    check("gaps: the connector accepts the report as it is", rec is not None and why is None, why)
    check("gaps: nothing about the business is in it", "Rosa" not in out and "Mesa" not in out)
    rc, out, _ = run(w, AUDIT, "catalog")
    check("catalog command: lists every check with its fix", rc == 0 and len(json.loads(out)["checks"]) == 32)
    sr = [c for c in json.loads(out)["checks"] if c["id"] == "social-rhythm"]
    check("catalog command: a quiet social profile now points at the Social Engine", sr and sr[0]["fixed_by"] == "studio-social-engine" and sr[0]["say"] == "Build my social engine" and sr[0]["no_tool_yet"] is None, sr)

    # ---- who prepared it, from the builder's own files
    m = w / "builder"
    (m / "Design/System").mkdir(parents=True); (m / "Design/Brand/logo").mkdir(parents=True)
    (m / "Design/Brand/logo/wordmark.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 2"><rect width="10" height="2"/></svg>')
    (m / "Design/Brand/logo/wordmark-on-dark.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 2"><rect width="10" height="2" fill="#fff"/></svg>')
    (m / "Design/System/tokens.json").write_text(json.dumps({"color": {"accent": "#0b6e4f", "ink": "#10131c", "bg": "#fffdf8"},
        "brand": {"name": "Kit Name", "logo": {"on_light": "../Brand/logo/wordmark.svg", "on_dark": "../Brand/logo/wordmark-on-dark.svg"}}}))
    (m / "STUDIO_FILE.md").write_text("# Studio File\n\n**Owner:** Dana Whitfield\n**Business:** Northside Local Marketing\n\n## 1. Business Snapshot\n\n"
                                                   "- **What I do:** local marketing\n- **How someone books or buys (link if there is one):** Book at https://northside.example/book or dana@northside.example.\n"
                                                   "- **A typical client result (the honest middle case, or \"none yet\"):** A dentist who went from 40 to 95 reviews.\n")
    rc, outp, _ = run(m, AUDIT, "new", "joes-diner", "--name", "Joe's Diner", "--category", "Diner", "--town", "Tempe, AZ")
    jd = json.loads((m / "Audits/joes-diner/audit.json").read_text())
    pbj = jd["prepared_by"]
    check("preparer: a new audit picks up the builder's business name, booking link and email from their Studio File", rc == 0 and pbj["name"] == "Northside Local Marketing"
          and pbj["cta_url"] == "https://northside.example/book" and pbj["cta_label"] and pbj["contact"] == "dana@northside.example" and "Prepared by Northside Local Marketing" in outp, outp)
    check("preparer: colors and both logos come from the brand kit, copied beside the audit", pbj["accent"] == "#0b6e4f" and pbj["paper"] == "#fffdf8" and pbj["logo"] == "preparer-logo.svg"
          and pbj["logo_dark"] == "preparer-logo-dark.svg" and (m / "Audits/joes-diner/preparer-logo-dark.svg").is_file())
    check("preparer: nothing of the builder's file about clients or results is carried over", "dentist" not in json.dumps(jd) and "Dana Whitfield" not in json.dumps(jd))
    jd["prepared_by"]["name"] = "My Trading Name"; (m / "Audits/joes-diner/audit.json").write_text(json.dumps(jd))
    rc, outp, _ = run(m, AUDIT, "preparer", "Audits/joes-diner/audit.json")
    check("preparer: what the builder typed is kept unless they ask to replace it", json.loads((m / "Audits/joes-diner/audit.json").read_text())["prepared_by"]["name"] == "My Trading Name")
    rc, outp, _ = run(m, AUDIT, "preparer", "Audits/joes-diner/audit.json", "--replace")
    check("preparer --replace: reads it again from the files", json.loads((m / "Audits/joes-diner/audit.json").read_text())["prepared_by"]["name"] == "Northside Local Marketing" and "Nothing was made up" in outp)
    kit = json.loads((m / "Design/System/tokens.json").read_text())
    kit["font"] = {"head": {"family": "Fraunces", "fallback": "Georgia, serif", "weight": 600}, "body": {"family": "Karla", "fallback": "Arial"}}
    (m / "Design/System/tokens.json").write_text(json.dumps(kit))
    worn = {}
    for st in ("plain", "classified"):
        worn[st] = Path(json.loads(run(m, AUDIT, "dossier", "Audits/joes-diner/audit.json", "--style", st)[1])["page"]).read_text()
    check("dossier: with the builder's Brand Kit in the folder the page wears its typefaces, its ground and the logo that suits it", all('"Fraunces"' in h and 'alt="Northside Local Marketing"' in h for h in worn.values())
          and "--bg:#fffdf8" in worn["plain"] and "--scheme:dark" in worn["classified"] and worn["plain"].count("base64,") == worn["classified"].count("base64,") == 2)
    check("dossier: an audit with nothing checked says so and shows every window dark", "no checks have been made yet." in worn["plain"] and worn["plain"].split('class="walk"')[0].count('class="pane not_checked"') == 32 and "0 of 32 points checked" in worn["plain"])
    rc, outp, _ = run(m, AUDIT, "check", "Audits/joes-diner/audit.json")
    check("preparer: the filled-in audit passes the checker", rc == 0, outp)
    e = w / "empty"; e.mkdir()
    (e / "STUDIO_FILE.md").write_text("**Owner:** [your name]\n**Business:** [business name]\n- **How someone books or buys (link if there is one):**\n")
    rc, outp, _ = run(e, AUDIT, "new", "x-shop", "--name", "X Shop", "--category", "Shop", "--town", "Mesa")
    check("preparer: a blank Studio File fills in nothing, and says so", json.loads((e / "Audits/x-shop/audit.json").read_text())["prepared_by"]["name"] == "" and "still empty" in outp)

    # ---- the QR code
    sys.path.insert(0, str(SK / "scripts"))
    import qr
    g = qr.matrix("https://audits.example.com/abc123def456/")
    n = len(g)
    finder = lambda r0, c0: all(g[r0 + r][c0 + c] == (r in (0, 6) or c in (0, 6) or (2 <= r <= 4 and 2 <= c <= 4)) for r in range(7) for c in range(7))
    check("qr: a square code with its three corner marks and timing lines", n == 17 + 4 * ((n - 17) // 4) and all(len(row) == n for row in g) and finder(0, 0) and finder(0, n - 7) and finder(n - 7, 0)
          and all(g[6][i] == (i % 2 == 0) for i in range(8, n - 8)) and g[n - 8][8] is True)
    known = qr.matrix("HELLO")
    import hashlib
    digest = hashlib.sha256("".join("1" if v else "0" for row in g for v in row).encode()).hexdigest()
    check("qr: this address draws exactly the code an independent QR library drew for it", digest == "c0adbd68c084ff312e19527e421013849552775758da955687aa41d36f474caa", digest)
    check("qr: draws the same code every time", known == qr.matrix("HELLO") and len(known) == 21)
    sizes = {len(qr.matrix("https://example.com/" + "a" * k)) for k in (0, 30, 60, 90, 120, 150, 180)}
    check("qr: grows with the address, up to its limit", len(sizes) >= 6 and max(sizes) == 57)
    try:
        qr.matrix("x" * 230)
        too_long = False
    except ValueError:
        too_long = True
    check("qr: an address too long to draw is refused, not cut short", too_long)
    check("qr: the picture has a quiet border and no outside parts", 'viewBox="0 0 %d %d"' % (n + 8, n + 8) in qr.svg("https://audits.example.com/abc123def456/") and "http://www.w3.org/2000/svg" in qr.svg("x") and "<script" not in qr.svg("x"))

    # ---- many at once
    (w / "list.csv").write_text('name,category,town,url\nDesert Crumb,Bakery,"Mesa, AZ",' + base + '/good\nMain Street Bread Co,Bakery,"Mesa, AZ",\n,Bakery,Mesa,\nRosas,Bakery,Mesa,\n')
    rc, outb, _ = run(w, AUDIT, "batch", "list.csv")
    bl = json.loads(outb)["businesses"]
    dc = json.loads((w / "Audits/desert-crumb/audit.json").read_text())
    check("batch: starts an audit for each business and measures its website", rc == 0 and [x["started"] for x in bl] == [True, True, False, False] and bl[0]["website"] == "measured" and dc["site"]["reached"]
          and dc["findings"]["tap-to-call"]["status"] == "ok" and bl[1]["website"] == "no address given", outb)
    check("batch: an audit already there is left as it is", "already there" in bl[3]["why"] and json.loads(af.read_text())["business"]["name"].startswith("Rosa's"))
    check("batch: every check that needs a person stays not checked", dc["findings"]["review-volume"]["status"] == "not_checked" and "one business at a time" in outb)
    (w / "big.csv").write_text("name,category,town,url\n" + "".join(f"Shop {i},Bakery,Mesa,\n" for i in range(51)))
    rc, _, err = run(w, AUDIT, "batch", "big.csv")
    check("batch: a list over fifty is refused", rc != 0 and "At most 50" in err)
    rc, outi, _ = run(w, AUDIT, "index")
    idx = (w / "Audits/index.html").read_text()
    check("index: lists every audit with its counts, on this computer only", rc == 0 and json.loads(outi)["audits"] == 3 and "Desert Crumb" in idx and "never published" in idx
          and not (w / "Audits/_site/index.html").read_text().count("Desert Crumb"))

    # ---- publishing
    rc, out, _ = run(w, PUBLISH, "Audits/_site", "--project", "audits", "--dry-run")
    check("publish --dry-run: lists the pages and uploads nothing", rc == 0 and sorted(json.loads(out)["would_publish"]) == sorted(["index.html", a["address"] + "/index.html"]))
    rc, out, _ = run(w, PUBLISH, "Audits/_site", "--project", "audits")
    check("publish: no key is an answer that points to the Key Ring", rc == 0 and json.loads(out) == {**json.loads(out), "published": False, "why": "no_key"} and "Key Ring" in out)
    (w / ".env").write_text(f"CLOUDFLARE_API_TOKEN={TOKEN}\nCLOUDFLARE_ACCOUNT_ID=0123456789abcdef0123456789abcdef\n")
    fake, log = w / "bin", w / "npx-calls.txt"
    fake.mkdir()

    def npx(code, say):
        (fake / "npx").write_text(f"#!/bin/sh\necho \"$@\" >> {log}\necho \"token was $CLOUDFLARE_API_TOKEN\"\necho \"{say}\"\nexit {code}\n")
        (fake / "npx").chmod(0o755)
    npx(0, "Deployment complete! Take a peek over at https://abc123.audits.pages.dev")
    path = {"PATH": str(fake) + os.pathsep + "/usr/bin:/bin"}
    rc, out, _ = run(w, PUBLISH, "Audits/_site", "--project", "audits", env=path)
    r = json.loads(out)
    check("publish: uploads the folder with Cloudflare's own tool and reports the address", r["published"] and r["cloudflare_address"] == "https://abc123.audits.pages.dev"
          and "wrangler pages deploy Audits/_site --project-name audits" in log.read_text(), out)
    check("publish: the token is never printed or put on the command line", TOKEN not in out and TOKEN not in log.read_text())
    rc, out, _ = run(w, PUBLISH, "Audits/_site", "--project", "audits", "--domain", "audits.example.com", env=path)
    rec = json.loads(out)["recorded"]
    check("publish --domain: writes each published page's address into its audit", len(rec) == 1 and json.loads(af.read_text())["published_url"] == f"https://audits.example.com/{a['address']}/"
          and json.loads((w / "Audits/desert-crumb/audit.json").read_text())["published_url"] == "", out)
    rc, _, err = run(w, PUBLISH, "Audits/_site", "--project", "audits", "--domain", "https://audits.example.com/x", env=path)
    check("publish --domain: only a bare domain name is accepted", rc != 0 and "bare domain name" in err)
    npx(1, "Project not found.")
    rc, out, _ = run(w, PUBLISH, "Audits/_site", "--project", "audits", env=path)
    check("publish: a refusal is reported with the token removed", json.loads(out)["published"] is False and json.loads(out)["why"] == "refused" and "Project not found" in out and TOKEN not in out and "***" in out)
    rc, out, _ = run(w, PUBLISH, "Audits/_site", "--project", "audits", env={"PATH": "/nonexistent"})
    check("publish: no Node.js is an answer, not a crash", rc == 0 and json.loads(out)["why"] == "no_node")
    (site / a["address"] / "worksheet.html").write_text("x")
    rc, _, err = run(w, PUBLISH, "Audits/_site", "--project", "audits", "--dry-run")
    check("publish: refuses a folder with a worksheet in it", rc != 0 and "worksheet" in err)
    (site / a["address"] / "worksheet.html").unlink()
    (site / "_headers").unlink()
    rc, _, err = run(w, PUBLISH, "Audits/_site", "--project", "audits", "--dry-run")
    check("publish: refuses a folder that does not tell search engines to stay away", rc != 0 and "_headers" in err)
    rc, _, err = run(w, PUBLISH, "Audits/_site", "--project", "My Project")
    check("publish: a project name with spaces is refused", rc != 0)

    # ---- wired into AI Momentum Studio
    skill = (SK / "SKILL.md").read_text()
    check("skill: named, and answers to the words on the guide", "name: studio-local-presence-audit" in skill and '"local-presence-audit","Local Presence Audit","Audit a local business"' in guide)
    check("skill: the three rules are in the session", "Nothing is estimated" in skill and "not by which tools exist" in skill and "Never call, message or submit a form" in skill)
    check("skill: carries the Studio File contract", (SK / "references/business-file-protocol.md").is_file() and (SK / "references/business-file-template.md").is_file())
    road = (ROOT / "skills/studio-os/references/roadmap.md").read_text()
    check("roadmap: the audit is a session with its words", "`studio-local-presence-audit`" in road and 'Local Presence Audit (anytime) → "Audit a local business"' in road)
    check("docs: listed for builders and in the readme", all("studio-local-presence-audit" in (ROOT / p).read_text() for p in ("README.md", "rollout/BUILDER-README.md", "rollout/universal/CLAUDE.md")))
    ring = (ROOT / "skills/studio-os/scripts/key_ring.py").read_text()
    check("key ring: Cloudflare can be added without the key entering the chat", '"cloudflare": {' in ring and "CLOUDFLARE_API_TOKEN" in ring and "CLOUDFLARE_ACCOUNT_ID" in ring)
    shot = (SK / "scripts/site_shot.mjs").read_text()
    check("site picture: opens one address at a phone width and touches nothing", "isMobile: true" in shot and ".click(" not in shot and ".fill(" not in shot and "The page works without one" in shot)
    pdf = (SK / "scripts/leave_pdf.mjs").read_text()
    check("sheet to PDF: checks it fits one page and goes nowhere online", "fits_one_page" in pdf and "format: 'Letter'" in pdf and "http" not in pdf.split("*/")[1])
    std = {"shutil", "hashlib", "csv", "qr", "base64", "argparse", "html", "json", "re", "secrets", "sys", "time", "urllib", "datetime", "pathlib", "os", "shutil", "subprocess", "colorsys"}
    for script in (AUDIT, PUBLISH, SK / "scripts/qr.py"):
        tree = ast.parse(script.read_text())
        used = {n.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import) for n in node.names} | {node.module.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        check(f"{script.name}: standard library only", used <= std, used - std)
    text = "".join(p.read_text() for p in [SK / "SKILL.md", SK / "references/audit-method.md", SK / "references/dossier.md"])
    check("what the builder reads: no dashes, American spelling", "—" not in text and "–" not in text and "colour" not in text)

    srv.shutdown()
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
