#!/usr/bin/env python3
"""Bring Them Back: only people who bought and agreed, an honest offer or none, an honest pace, and nothing sent.
GoHighLevel is played by a stand-in; nothing here goes online.

Usage:  python3 buildroom/tests/comeback/run_tests.py
"""
import ast, http.server, json, os, re, subprocess, sys, tempfile, threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SK = ROOT / "skills/buildroom-bring-them-back"
KIT, PUSH, LIST = SK / "scripts/comeback.py", ROOT / "skills/buildroom-autopilot/scripts/ghl_push.py", SK / "assets/ghl-values.json"
RESULTS = []
ADDR = "214 Main Street, Mesa, AZ 85201"
FOOT = f"You are getting this because you ordered from Rosa's Bakery. Unsubscribe any time by replying STOP.\nRosa's Bakery, {ADDR}"


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  — {str(detail)[:400]}" if detail and not ok else ""))


def run(cwd, script, *args):
    p = subprocess.run([sys.executable, "-B", str(script), *map(str, args)], capture_output=True, text=True, cwd=str(cwd), timeout=120,
                       env={**{k: v for k, v in os.environ.items() if not k.startswith("GHL_")}, "PYTHONDONTWRITEBYTECODE": "1"})
    return p.returncode, p.stdout, p.stderr


def main():
    spec = json.loads(LIST.read_text())
    w = Path(tempfile.mkdtemp())
    kf = w / "ComeBack/kit.json"

    # ---- the list of campaigns
    camps = {c["id"]: c for c in spec["campaigns"]}
    check("list: nine campaigns, four of them seasonal", len(camps) == 9 and sum(1 for c in camps.values() if c["kind"] == "month") == 4)
    check("list: a thank-you and a referral ask carry no offer", not camps["thank_you"]["offer_allowed"] and not camps["referral"]["offer_allowed"] and camps["win_back"]["offer_allowed"])
    check("list: every value is under the tool's own br_ prefix, and says it sends nothing", spec["prefix"] == "br_btb_" and all(p["key"].startswith("br_btb_") for p in spec["placeholders"])
          and len(spec["placeholders"]) == 29 and "Nothing here sends a message by itself" in spec["note"])

    # ---- starting
    rc, out, _ = run(w, KIT, "new", "--name", "Rosa's Bakery", "--country", "US")
    k = json.loads(kf.read_text())
    check("new: every campaign off, no rule confirmed, texts off", rc == 0 and not any(c["on"] for c in k["campaigns"].values()) and k["email"]["rules_checked"] is False
          and k["channels"] == {"email": True, "text": False} and k["rhythm"]["most_per_month"] == 2)
    rc, out, _ = run(w, KIT, "check", kf)
    check("check: an empty kit is refused, starting with why these people can be contacted", rc != 0 and "list.how_they_agreed is empty" in out and "never used" in out and "email.rules_checked is not true" in out
          and "no campaign is switched on" in out)
    rc, _, err = run(w, KIT, "sheet", kf)
    check("sheet: no page while something must change", rc != 0 and not (w / "ComeBack/Bring_Them_Back.html").exists())

    def full():
        k = json.loads(kf.read_text())
        k["business"].update(short_name="Rosa's", postal_address=ADDR, booking_url="https://example.com/order")
        k["prepared_by"].update(name="Northside Local", accent="#0b6e4f")
        k["list"].update(size=1840, kept_in="The order book in Square", how_they_agreed="They ordered from us and ticked the box to hear about offers.", who_is_left_out="Anyone who asked us to stop.")
        k["email"].update(rules_checked=True, footer=FOOT)
        k["counting"].update(what="Orders that mention the email", who="Mia, every Saturday")
        c = k["campaigns"]
        c["thank_you"].update(on=True, who="Everyone, the day after they collect a cake", subject="Thank you from Rosa's", body="Hello,\n\nThank you for ordering with us.\n\nRosa")
        c["win_back"].update(on=True, days=180, who="Anyone who has not ordered for six months", subject="It has been a while",
                             body="Hello,\n\nIt has been a while. Take 10% off your next cake. The offer ends 30 days after it is sent.\n\nOrder here: https://example.com/order\n\nRosa",
                             offer={"what": "10% off the next custom cake", "ends": "30 days after it is sent", "terms": "One per customer."})
        c["seasonal_1"].update(on=True, month=4, name="Mother's Day cakes", who="Everyone on the list", subject="Mother's Day cakes are open", body="Hello,\n\nWe are taking Mother's Day orders now.\n\nRosa")
        return k
    kf.write_text(json.dumps(full()))
    rc, out, _ = run(w, KIT, "check", kf)
    check("check: a complete, honest kit passes", rc == 0 and "0 to fix" in out, out)

    def fixes(mut):
        k = full()
        mut(k)
        t = w / "ComeBack/try.json"
        t.write_text(json.dumps(k, ensure_ascii=False))
        rc, out, _ = run(w, KIT, "check", t)
        t.unlink()
        return rc, out

    def camp(c, **kw):
        return lambda k: k["campaigns"][c].update(**kw)
    rc, out = fixes(lambda k: k["list"].update(how_they_agreed="We bought a list of local homeowners."))
    check("check: a bought list is refused", rc != 0 and "bought, scraped or found" in out)
    rc, out = fixes(lambda k: k["list"].update(how_they_agreed="Emails scraped from the chamber of commerce site."))
    check("check: a scraped list is refused", rc != 0 and "bought, scraped or found" in out)
    rc, out = fixes(lambda k: k["list"].update(kept_in=""))
    check("check: it must say where the list lives, and never asks to see it", rc != 0 and "This tool never sees the list itself" in out)
    rc, out = fixes(lambda k: k["email"].update(rules_checked=False))
    check("check: email stays off until the owner has checked the email rules", rc != 0 and "email.rules_checked is not true" in out and "cannot check that for them" in out)
    rc, out = fixes(lambda k: k["email"].update(footer="Rosa's Bakery, " + ADDR))
    check("check: the footer must say how to stop", rc != 0 and "does not say how to stop the emails" in out)
    rc, out = fixes(lambda k: k["email"].update(footer="Unsubscribe any time by replying STOP."))
    check("check: the footer must carry the postal address", rc != 0 and "does not include business.postal_address" in out)
    rc, out = fixes(lambda k: k["business"].update(postal_address=""))
    check("check: a postal address is required for marketing email", rc != 0 and "business.postal_address is empty" in out)
    rc, out = fixes(lambda k: k["channels"].update(text=True))
    check("check: marketing texts need the customer's agreement to marketing texts", rc != 0 and "more than having their number" in out)
    rc, out = fixes(lambda k: (k["channels"].update(text=True), k["texting"].update(marketing_consent=True, rules_checked=True), k["campaigns"]["win_back"].update(text="We miss you. 10% off, ends in 30 days after it is sent.")))
    check("check: a marketing text names the business and says how to stop", rc != 0 and "win_back.text does not say who it is from" in out and "win_back.text does not say how to stop the texts" in out)
    rc, out = fixes(lambda k: (k["channels"].update(text=True), k["texting"].update(marketing_consent=True, rules_checked=True),
                              k["campaigns"]["win_back"].update(text="Rosa's Bakery: we miss you. 10% off your next cake, ends 30 days after it is sent. Reply STOP to opt out.")))
    check("check: with both confirmed, an honest marketing text passes", rc == 0, out)
    rc, out = fixes(camp("win_back", offer={"what": "", "ends": "", "terms": ""}))
    check("check: an offer in the message must be written down", rc != 0 and "win_back mentions an offer" in out and "exactly what the owner will honor" in out)
    rc, out = fixes(camp("win_back", offer={"what": "10% off", "ends": "soon", "terms": ""}))
    check("check: an offer needs a day it ends", rc != 0 and "win_back.offer.ends does not say when the offer ends" in out)
    rc, out = fixes(camp("win_back", body="Hello,\n\nTake 10% off your next cake.\n\nRosa"))
    check("check: the message must tell the customer when the offer ends", rc != 0 and "does not tell the customer when the offer ends" in out)
    rc, out = fixes(camp("win_back", offer={"what": "10% off", "ends": "2027-03-31", "terms": ""}, body="Hello,\n\nTake 10% off your next cake until March 31.\n\nRosa"))
    check("check: a dated offer the message states is fine", rc == 0, out)
    rc, out = fixes(camp("thank_you", offer={"what": "A free cookie", "ends": "2027-03-31", "terms": ""}))
    check("check: a thank-you carries no offer", rc != 0 and "A thank-you is only a thank-you" in out)
    rc, out = fixes(camp("win_back", body="Hello,\n\nLast chance! Take 10% off, ends 30 days after it is sent.\n\nRosa"))
    check("check: pressure is refused", rc != 0 and "uses pressure" in out and "leave it there" in out)
    rc, out = fixes(camp("win_back", subject="WE MISS YOU SO MUCH"))
    check("check: a shouting subject is refused", rc != 0 and "win_back.subject shouts" in out)
    rc, out = fixes(camp("thank_you", body="Hello,\n\nThank you. Leave us a review and get a free cookie.\n\nRosa", offer={"what": "", "ends": "", "terms": ""}))
    check("check: a reward for a review is refused", rc != 0 and "Never offer anything in return for a review" in out)
    rc, out = fixes(camp("thank_you", body="Hello {first_name},\n\nThank you.\n\nRosa"))
    check("check: a name tag is refused", rc != 0 and "still has a blank or a tag" in out)
    rc, out = fixes(camp("thank_you", body="Hello,\n\nThank you. See https://bit.ly/x\n\nRosa"))
    check("check: a link that is not the business's own is refused", rc != 0 and "not the business's own booking link" in out)
    rc, out = fixes(camp("thank_you", body="Hello,\n\nWe guarantee you will love the next one.\n\nRosa"))
    check("check: a promise is refused", rc != 0 and "makes a promise it cannot keep" in out)
    rc, out = fixes(camp("thank_you", body="Hello,\n\nThank you — truly.\n\nRosa"))
    check("check: a dash is refused", rc != 0 and "em or en dash" in out)
    rc, out = fixes(camp("win_back", days=7))
    check("check: a win-back a week after a visit is refused", rc != 0 and "win_back.days is a whole number of days from 30 to 730" in out)
    rc, out = fixes(camp("seasonal_1", month=13))
    check("check: a month is 1 to 12", rc != 0 and "seasonal_1.month is a number from 1 to 12" in out)
    rc, out = fixes(camp("seasonal_1", name=""))
    check("check: a seasonal message needs a name", rc != 0 and "seasonal_1.name is empty" in out)

    def crowd(k):
        for c in ("seasonal_2", "seasonal_3"):
            k["campaigns"][c].update(on=True, month=4, name="Another", who="Everyone", subject="More news", body="Hello,\n\nMore news.\n\nRosa")
    rc, out = fixes(crowd)
    check("check: more seasonal messages in a month than the cap is refused", rc != 0 and "April has 3 seasonal messages" in out)
    rc, out = fixes(lambda k: k["rhythm"].update(most_per_month=4))
    check("check: a high monthly cap is flagged", rc == 0 and "start to feel pestered" in out)
    rc, out = fixes(lambda k: k["rhythm"].update(most_per_month=9))
    check("check: a cap over four is refused", rc != 0 and "from 1 to 4" in out)
    rc, out = fixes(lambda k: k["counting"].update(what="", who=""))
    check("check: something to count and someone to count it", rc != 0 and "counting.what and counting.who are empty" in out)
    rc, out = fixes(lambda k: k["business"].update(regulated=True))
    check("check: a regulated business is flagged for its own rules", "marked regulated" in out and "why a person came in" in out)
    rc, out = fixes(camp("thank_you", who=""))
    check("check: each message says who gets it", rc != 0 and "thank_you.who is empty" in out)

    # ---- the page
    rc, out, _ = run(w, KIT, "sheet", kf)
    page = (w / "ComeBack/Bring_Them_Back.html").read_text()
    check("sheet: the business's name leads, with the list size as the owner counted it at the center of the year", rc == 0 and page.index("Rosa&#x27;s Bakery</span>") < page.index("<h1") and ">1,840</text>" in page and "1,840 past customers, as the owner counted them" in page)
    check("sheet: the year shows each seasonal message in its month", page.count('<g class="mo') == 12 and re.findall(r'<g class="mo has">.*?<text[^>]*>(\w+)</text>', page) == ["Apr"] and "<b>Mother&#x27;s Day cakes</b><span>Sent in April</span>" in page
          and page.count("<circle") == 2)
    check("sheet: every message in the year leads to its own words", re.findall(r'href="#(g-\w+)"', page) == ["g-seasonal_1", "g-thank_you", "g-win_back"] and all(f'id="{x}"' in page for x in ("g-seasonal_1", "g-thank_you", "g-win_back")))
    check("sheet: prepared for a client, it is light and in the color of the person who prepared it", "--scheme:light" in page and "#0b6e4f" in page and "#5ce1ff" not in page)
    check("sheet: always-running messages are listed with when they go", "Sent when someone has not been back for 180 days" in page and "After a visit or a finished job" in page)
    check("sheet: every email shows its footer, and the offer the owner will honor", page.count('class="mail"') == 3 and page.count("Unsubscribe any time by replying STOP.") == 3 and "The offer you will honor" in page and "One per customer." in page)
    check("sheet: who gets them and why is on the page, with the plain rules", "They ordered from us and ticked the box" in page and "never used" in page and "This page is not legal advice" in page)
    check("sheet: it says to test on yourself, then ten customers, and promises nothing", "Send the first one to yourself" in page and "Then send to ten customers" in page and "They do not promise that anyone will come" in page
          and "Nobody can promise how many customers" in page)
    check("sheet: names no Build Room tool and stays out of search engines", "buildroom-" not in page and "Build Room" not in page and 'content="noindex,nofollow"' in page)
    k = full(); k["business"]["name"] = "Rosa's <script>alert(1)</script>"
    k["email"]["footer"] = FOOT
    (w / "ComeBack/x.json").write_text(json.dumps(k))
    run(w, KIT, "sheet", w / "ComeBack/x.json")
    check("sheet: a business name cannot inject markup", "<script>alert(1)" not in (w / "ComeBack/Bring_Them_Back.html").read_text())
    (w / "ComeBack/x.json").unlink()
    run(w, KIT, "sheet", kf)

    # ---- loading the words into GoHighLevel
    rc, out, _ = run(w, KIT, "values", kf)
    v = json.loads((w / "ComeBack/ghl/custom_values.json").read_text())["values"]
    check("values: a subject and a message for each campaign that is on, plus the footer", rc == 0 and set(v) == {"br_btb_thank_you_subject", "br_btb_thank_you_body", "br_btb_win_back_subject", "br_btb_win_back_body",
                                                                                                       "br_btb_seasonal_1_subject", "br_btb_seasonal_1_body", "br_btb_footer", "br_btb_version"}, sorted(v))
    check("values: says that loading the words reaches no customer", "reaches no customer" in out)
    state = {"values": {}, "n": 0, "calls": []}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, obj):
            b = json.dumps(obj).encode()
            self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

        def _go(self, method):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}") if method == "POST" else None
            state["calls"].append(method)
            if method == "GET" and self.path.endswith("/customValues"):
                return self._send(200, {"customValues": list(state["values"].values())})
            if method == "GET":
                return self._send(200, {"location": {"id": "LOC1234567890", "name": "Test Account"}})
            state["n"] += 1
            x = {"id": f"id{state['n']}", "name": body["name"], "value": body["value"]}
            state["values"][x["id"]] = x
            self._send(201, {"customValue": x})

        def do_GET(self): self._go("GET")
        def do_POST(self): self._go("POST")

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    (w / ".env").write_text(f"GHL_TOKEN=pit-test-token\nGHL_LOCATION_ID=LOC1234567890\nGHL_API_BASE=http://127.0.0.1:{srv.server_address[1]}\n")
    rc, out, err = run(w, PUSH, "plan", "ComeBack/ghl", "--list", LIST)
    check("push plan: the GoHighLevel push accepts this tool's own list and changes nothing", rc == 0 and "Would create 8, update 0" in out and all(c == "GET" for c in state["calls"]), out + err)
    rc, out, err = run(w, PUSH, "push", "ComeBack/ghl", "--list", LIST, "--yes", "--pause", "0")
    got = {x["name"]: x["value"] for x in state["values"].values()}
    check("push: every message is written under its own name, line breaks intact", rc == 0 and got.get("br_btb_footer") == FOOT and len(got) == 8, out + err)
    srv.shutdown()
    rc, out, _ = run(w, KIT, "catalog")
    check("catalog: lists each campaign and whether it may carry an offer", rc == 0 and len(json.loads(out)["campaigns"]) == 9 and json.loads(out)["campaigns"][0]["may_carry_an_offer"] is False)

    # ---- wired into Build Room OS
    skill, guide = (SK / "SKILL.md").read_text(), (ROOT / "connector/guide.html").read_text()
    check("skill: named, and answers to the words on the guide", "name: buildroom-bring-them-back" in skill and '"bring-them-back","Bring Them Back","Bring them back"' in guide and '<span id="n1">53</span>' in guide)
    check("skill: the three rules are in the session", "Only people who bought and agreed" in skill and "An honest message, at an honest pace" in skill and "You send nothing" in skill)
    check("skill: never sees the list, never says the owner is compliant", "See, import, clean or upload the customer list" in skill and "never tell them they are compliant" in skill)
    check("skill: carries the Business File contract", (SK / "references/business-file-protocol.md").is_file() and (SK / "references/business-file-template.md").is_file())
    road = (ROOT / "skills/buildroom-os/references/roadmap.md").read_text()
    check("roadmap and docs list it", "`buildroom-bring-them-back`" in road and 'Bring Them Back (anytime) → "Bring them back"' in road
          and all("buildroom-bring-them-back" in (ROOT / p).read_text() for p in ("README.md", "rollout/MEMBER-README.md", "rollout/universal/CLAUDE.md")))
    cat = json.loads((ROOT / "skills/buildroom-local-presence-audit/assets/findings.json").read_text())
    rcu = next(f for f in cat["findings"] if f["id"] == "repeat-customers")
    check("audit: 'past customers are never invited back' now leads here, and two gaps remain", rcu["tool"] == "buildroom-bring-them-back" and rcu["gap"] is None and sorted(cat["gaps"]) == ["local-pages"])
    setup = (SK / "references/setup-and-counting.md").read_text()
    check("setup notes: unconfirmed menu names are said to be unconfirmed", "None of this has been confirmed against a live account" in setup and "Never tell the owner what number to expect" in setup)
    tree = ast.parse(KIT.read_text())
    used = {n.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import) for n in node.names} | {node.module.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    check("comeback.py: standard library only, and it never goes online", used <= {"base64", "colorsys", "math", "argparse", "html", "json", "re", "sys", "datetime", "pathlib"} and "urllib" not in KIT.read_text())
    text = skill + (SK / "references/comeback-method.md").read_text() + setup
    check("what the member reads: no dashes, no promised results", "—" not in text and "–" not in text and not re.search(r"will (?:double|triple|increase)", text))

    print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
