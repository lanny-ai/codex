#!/usr/bin/env python3
"""Bring Them Back: the messages a local business sends to people who have already bought, checked before anything is sent.

  comeback.py new [--folder ComeBack] --name "Rosa's Bakery" [--country US]
                                    start ComeBack/kit.json with every campaign off and empty
  comeback.py check ComeBack/kit.json
                                    FIX lines for anything that must change, LOOK lines to read again
  comeback.py sheet ComeBack/kit.json
                                    ComeBack/Bring_Them_Back.html: the year at a glance, each message as the customer
                                    will see it, who gets it and why they can, how to set it up and what to count.
                                    Refuses while a FIX remains
  comeback.py values ComeBack/kit.json
                                    ComeBack/ghl/custom_values.json, ready for the GoHighLevel push (ghl_push.py --list ...)
  comeback.py catalog               the campaigns it knows and their limits

These messages are marketing to people who already bought and agreed to hear from the business. The tool writes and
checks words. It never sees the customer list, sends nothing and switches nothing on: the owner sets it up from the
page and sends the first one to themselves. Standard library only; nothing goes online.
"""
import argparse, html, json, re, sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIST = HERE.parent / "assets" / "ghl-values.json"
SPEC = json.loads(LIST.read_text(encoding="utf-8"))
CAMP = {c["id"]: c for c in SPEC["campaigns"]}
ORDER = list(CAMP)
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
LEFTOVER = re.compile(r"\[[^\]]*\]|\{[^}]*\}|\bTBD\b|lorem ipsum|\bXX+\b|(?-i:\bYOUR[- ][A-Z])", re.I)
PROMISE = re.compile(r"\bguarantee[ds]?\b|\bbest price\b|\bcheapest\b|\b#1\b|\blowest price\b", re.I)
PRESSURE = re.compile(r"\blast chance\b|\bact now\b|\bhurry\b|\bonly \d+ left\b|\bfinal notice\b|\bdon'?t miss out\b|\bwhile supplies last\b|\bselling fast\b", re.I)
OFFER = re.compile(r"\d+ ?% ?off\b|\bdiscount\b|\bhalf price\b|\bfree\b|\bcoupon\b|\b\$\d+ off\b|\bsale\b|\bspecial offer\b|\bvoucher\b|\bgift\b|\bon us\b|\bon the house\b", re.I)
REWARD = re.compile(r"\bfree\b|\bdiscount\b|\d+ ?% ?off\b|\bgift\b|\bvoucher\b|\bcredit\b|\breward\b|\bprize\b|\bentry\b|\bdraw\b", re.I)
STOP_EMAIL = re.compile(r"\bunsubscribe\b|\bopt out\b|\bstop (?:getting|receiving) (?:these|our)\b", re.I)
DASH = re.compile("[\u2013\u2014]")
LINK = re.compile(r"https?://\S+|\bwww\.\S+", re.I)
ENDS = re.compile(r"\d{4}-\d{2}-\d{2}|\b\d{1,3} days? after\b|\bend of (?:the )?(?:month|week)\b|\b(?:" + "|".join(MONTHS) + r") \d{1,2}\b", re.I)


def load(path):
    try:
        k = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"Cannot read the kit: {e}")
    if not isinstance(k, dict) or not isinstance(k.get("campaigns"), dict):
        sys.exit("That is not a Bring Them Back kit. Start one with: comeback.py new --name ...")
    return k


def cmd_new(a):
    f = Path(a.folder) / "kit.json"
    if f.exists():
        sys.exit(f"{f} already exists. Open it, or choose another folder with --folder.")
    f.parent.mkdir(parents=True, exist_ok=True)
    blank = lambda c: {"on": False, "who": "", **({"month": None} if CAMP[c]["kind"] == "month" else {}), **({"days": None} if c in ("win_back", "reminder") else {}),
                       **({"name": ""} if CAMP[c]["kind"] == "month" else {}), "subject": "", "body": "", "text": "", "offer": {"what": "", "ends": "", "terms": ""}}
    kit = {
        "kit_version": SPEC["version"], "made": date.today().isoformat(),
        "business": {"name": a.name, "short_name": "", "what": "", "town": "", "country": a.country, "postal_address": "", "booking_url": "", "phone": "", "regulated": False},
        "prepared_by": {"name": "", "accent": ""},
        "list": {"size": None, "kept_in": "", "how_they_agreed": "", "who_is_left_out": ""},
        "channels": {"email": True, "text": False},
        "texting": {"marketing_consent": False, "rules_checked": False},
        "email": {"rules_checked": False, "footer": ""},
        "rhythm": {"most_per_month": 2},
        "counting": {"what": "", "who": ""},
        "campaigns": {c: blank(c) for c in ORDER},
    }
    f.write_text(json.dumps(kit, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Started {f}. Every campaign is off. Choose them with the owner, write them, then: comeback.py check {f}")


def active(kit):
    return [c for c in ORDER if isinstance(kit["campaigns"].get(c), dict) and kit["campaigns"][c].get("on") is True]


def problems(kit):
    fix, look = [], []
    b, ch = kit.get("business") or {}, kit.get("channels") or {}
    if not str(b.get("name", "")).strip():
        fix.append("business.name is empty")
    if b.get("booking_url") and not re.fullmatch(r"https://\S+\.\S+", str(b["booking_url"])):
        fix.append("business.booking_url is a full https:// link, or left empty")
    names = [n.lower() for n in (str(b.get("name", "")).strip(), str(b.get("short_name", "")).strip()) if n]
    if not (ch.get("email") or ch.get("text")):
        fix.append("channels: email or text is true")
    ls = kit.get("list") or {}
    if not str(ls.get("how_they_agreed", "")).strip():
        fix.append("list.how_they_agreed is empty: say in a sentence why these people can be sent marketing (for example \"they bought from us and ticked the box to hear about offers\"). "
                   "A list that was bought, scraped or copied from somewhere else is never used")
    elif re.search(r"\bbought (?:a|the|this) list\b|\bpurchased list\b|\bscraped\b|\bfound online\b|\bfrom (?:google|facebook|linkedin)\b", str(ls["how_they_agreed"]), re.I):
        fix.append("list.how_they_agreed describes a list that was bought, scraped or found. These messages go only to people who bought from this business and agreed to hear from it")
    if not str(ls.get("kept_in", "")).strip():
        fix.append("list.kept_in is empty: where the customer list lives (the booking system, the till, a spreadsheet). This tool never sees the list itself")
    if ls.get("size") is not None and (isinstance(ls["size"], bool) or not isinstance(ls["size"], int) or ls["size"] < 0):
        fix.append("list.size is a whole number as the owner counted it, or left out")
    em, tx = kit.get("email") or {}, kit.get("texting") or {}
    if ch.get("email"):
        if em.get("rules_checked") is not True:
            fix.append("email.rules_checked is not true. Before a marketing email is sent, the owner confirms the email rules for their country. This tool cannot check that for them")
        foot = str(em.get("footer", "")).strip()
        if not foot:
            fix.append("email.footer is empty: every email ends with how to stop getting them and the business's postal address")
        else:
            if not STOP_EMAIL.search(foot):
                fix.append("email.footer does not say how to stop the emails (for example \"Unsubscribe any time by replying STOP\")")
            addr = str(b.get("postal_address", "")).strip()
            if not addr:
                fix.append("business.postal_address is empty. Marketing email carries a real postal address; in the US that is the law")
            elif addr.lower() not in foot.lower():
                fix.append("email.footer does not include business.postal_address exactly as written")
            if LEFTOVER.search(foot) or DASH.search(foot):
                fix.append("email.footer has a blank, a tag or a dash in it")
    if ch.get("text") and not (tx.get("marketing_consent") is True and tx.get("rules_checked") is True):
        fix.append("channels.text is on, but texting.marketing_consent and texting.rules_checked are not both true. A marketing text needs the customer's clear agreement to marketing texts, "
                   "which is more than having their number. Until the owner confirms both, set channels.text to false and use email")
    rh = (kit.get("rhythm") or {}).get("most_per_month")
    if isinstance(rh, bool) or not isinstance(rh, int) or not 1 <= rh <= 4:
        fix.append("rhythm.most_per_month is a whole number from 1 to 4: the most messages any one customer gets in a month")
        rh = 2
    elif rh > 2:
        look.append(f"up to {rh} messages a month to one customer. Two is where most people start to feel pestered")
    cnt = kit.get("counting") or {}
    if not str(cnt.get("what", "")).strip() or not str(cnt.get("who", "")).strip():
        fix.append("counting.what and counting.who are empty: what the owner will count to see whether this is working (for example \"bookings that mention the email\") and who counts it")
    on = active(kit)
    if not on:
        fix.append("no campaign is switched on. Turn on at least one in campaigns")
    months = {}
    for c in on:
        k, meta = kit["campaigns"][c], CAMP[c]
        tag = c
        if not str(k.get("who", "")).strip():
            fix.append(f"{tag}.who is empty: which customers get this one, in the owner's words")
        if meta["kind"] == "month":
            mo = k.get("month")
            if isinstance(mo, bool) or not isinstance(mo, int) or not 1 <= mo <= 12:
                fix.append(f"{tag}.month is a number from 1 to 12")
            else:
                months.setdefault(mo, []).append(c)
            if not str(k.get("name", "")).strip():
                fix.append(f"{tag}.name is empty: what this one is, in three or four words (for example \"Spring cake orders\")")
        if c in ("win_back", "reminder"):
            d = k.get("days")
            lo, hi = (30, 730) if c == "win_back" else (14, 730)
            if isinstance(d, bool) or not isinstance(d, int) or not lo <= d <= hi:
                fix.append(f"{tag}.days is a whole number of days from {lo} to {hi}: " + ("how long since their last visit" if c == "win_back" else "how long after a visit the next one is due"))
        parts = []
        if ch.get("email"):
            for part, mx in (("subject", 70), ("body", 1500)):
                v = str(k.get(part, "")).strip()
                if not v:
                    fix.append(f"{tag}.{part} is empty")
                elif len(v) > mx:
                    fix.append(f"{tag}.{part} is {len(v)} characters; the most is {mx}")
                else:
                    parts.append((part, v))
            if len(str(k.get("subject", "")).strip()) > 50:
                look.append(f"{tag}.subject is over 50 characters and will be cut short on a phone")
            subj = str(k.get("subject", ""))
            letters = [ch for ch in subj if ch.isalpha()]
            if re.search(r"[A-Z]{6,}", subj) or subj.count("!") > 1 or (len(letters) >= 8 and sum(ch.isupper() for ch in letters) > 0.6 * len(letters)):
                fix.append(f"{tag}.subject shouts (capitals or more than one exclamation mark). It reads as spam and is filtered as spam")
        if ch.get("text"):
            v = str(k.get("text", "")).strip()
            if v:
                if len(v) > 320:
                    fix.append(f"{tag}.text is {len(v)} characters; the most is 320")
                if names and not any(n in v.lower() for n in names):
                    fix.append(f"{tag}.text does not say who it is from")
                if not re.search(r"\bSTOP\b", v):
                    fix.append(f"{tag}.text does not say how to stop the texts (for example \"Reply STOP to opt out\")")
                if len(v) > 160:
                    look.append(f"{tag}.text is {len(v)} characters, so it sends as two texts")
                parts.append(("text", v))
        elif str(k.get("text", "")).strip():
            look.append(f"{tag}.text is written but texts are off, so it will not be used")
        whole = " ".join(v for _p, v in parts)
        for part, v in parts:
            if LEFTOVER.search(v):
                fix.append(f"{tag}.{part} still has a blank or a tag in it ({LEFTOVER.search(v).group(0)}). These go out as written: no name tags, no brackets")
            if DASH.search(v):
                fix.append(f"{tag}.{part} has an em or en dash. Use a comma, a period or 'to'")
            if PROMISE.search(v):
                fix.append(f"{tag}.{part} makes a promise it cannot keep ({PROMISE.search(v).group(0)})")
            if PRESSURE.search(v):
                fix.append(f"{tag}.{part} uses pressure ({PRESSURE.search(v).group(0)}). Say when the offer ends and leave it there")
            links = [l.rstrip(".,;)") for l in LINK.findall(v)]
            if len(links) > 1 or (links and (not b.get("booking_url") or links[0] != b["booking_url"])):
                fix.append(f"{tag}.{part} carries a link that is not the business's own booking link. One link at most, and only business.booking_url")
        of = k.get("offer") or {}
        has_offer = bool(str(of.get("what", "")).strip())
        if OFFER.search(whole) and not has_offer:
            fix.append(f"{tag} mentions an offer ({OFFER.search(whole).group(0)}) but {tag}.offer.what is empty. Write down exactly what the owner will honor")
        if has_offer:
            if not meta["offer_allowed"]:
                fix.append(f"{tag} carries an offer. " + ("A thank-you is only a thank-you: an offer here turns it into an advert" if c == "thank_you"
                                                           else "A reward for sending a friend is the owner's choice, but it goes in the message as words, not as an offer here; never reward a review"))
            if not ENDS.search(str(of.get("ends", ""))):
                fix.append(f"{tag}.offer.ends does not say when the offer ends (a date such as 2027-03-31, or \"14 days after it is sent\"). An offer with no end is not an offer")
            elif str(of.get("ends")) not in whole and not ENDS.search(whole):
                fix.append(f"{tag}: the message does not tell the customer when the offer ends")
        if re.search(r"\breview", whole, re.I) and REWARD.search(whole):
            fix.append(f"{tag} mentions a review and a reward together. Never offer anything in return for a review: it breaks the review sites' rules and, in many places, the law")
        if c == "birthday" and not re.search(r"birth", str(k.get("who", "")), re.I):
            look.append("birthday.who should say how the business came to hold birthdays, and that the customer gave theirs for this")
    for mo, cs in months.items():
        if len(cs) > rh:
            fix.append(f"{MONTHS[mo - 1]} has {len(cs)} seasonal messages, more than rhythm.most_per_month ({rh})")
    if b.get("regulated"):
        look.append("this business is marked regulated (health, legal, financial). No message mentions why a person came in, and the owner checks their own profession's rules on marketing to past clients")
    if len(on) == 1:
        look.append("only one campaign is on. A thank-you and one way back (a reminder or a win-back) is the usual start")
    return fix, look


def cmd_check(a):
    fix, look = problems(load(a.file))
    for x in fix:
        print("FIX   " + x)
    for x in look:
        print("LOOK  " + x)
    print(f"\n{len(fix)} to fix, {len(look)} to look at." + ("" if fix else " Ready for: comeback.py sheet " + str(a.file)))
    sys.exit(1 if fix else 0)


def gate(kit, path):
    fix, _ = problems(kit)
    if fix:
        for x in fix:
            print("FIX   " + x)
        sys.exit(f"{len(fix)} thing(s) to fix first. Run: comeback.py check {path}")


def cmd_values(a):
    kit = load(a.file)
    gate(kit, a.file)
    ch, vals = kit["channels"], {}
    for c in active(kit):
        k = kit["campaigns"][c]
        if ch.get("email"):
            vals[f"br_btb_{c}_subject"], vals[f"br_btb_{c}_body"] = k["subject"].strip(), k["body"].strip()
        if ch.get("text") and str(k.get("text", "")).strip():
            vals[f"br_btb_{c}_text"] = k["text"].strip()
    if ch.get("email"):
        vals["br_btb_footer"] = kit["email"]["footer"].strip()
    vals["br_btb_version"] = SPEC["version"]
    out = Path(a.file).resolve().parent / "ghl"
    out.mkdir(exist_ok=True)
    (out / "custom_values.json").write_text(json.dumps({"snapshot_version": SPEC["version"], "complete": True, "values": vals}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"file": str(out / "custom_values.json"), "values": len(vals), "list": str(LIST),
                      "next": f"Show the member the plan first: ghl_push.py plan {out} --list {LIST}   (ghl_push.py is in buildroom-autopilot/scripts). Push only on their yes.",
                      "note": "These are the words only. Loading them into GoHighLevel sends nothing and reaches no customer: the owner builds the campaign that uses them and sends the first one to themselves."}, indent=1))


def cmd_catalog(a):
    print(json.dumps({"version": SPEC["version"], "campaigns": [{"id": c["id"], "label": c["label"], "sent": c["when"], "runs": "all year" if c["kind"] == "always" else "in one chosen month",
                                                               "may_carry_an_offer": c["offer_allowed"]} for c in SPEC["campaigns"]],
                      "limits": {"email_subject": 70, "email_body": 1500, "text": 320, "seasonal_campaigns": 4}}, indent=1))


# ---------------------------------------------------------------- the page
E = lambda s: html.escape(str(s if s is not None else ""), quote=True)
CSS = """
:root{--bg:#fff;--panel:#f4f6f9;--line:#dde2ea;--ink:#10131c;--mute:#566074;--a:__ACCENT__;--on:__ON__;--ok:#0f8a55}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}body{margin:0;background:var(--bg);color:var(--ink);font:18px/1.55 system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}
.bar{height:6px;background:var(--a)}.wrap{max-width:980px;margin:0 auto;padding:0 clamp(16px,4vw,36px) 80px}
header{padding:38px 0 8px}.k{color:var(--mute);font-size:13px;letter-spacing:.1em;text-transform:uppercase}h1{font-size:clamp(34px,6.5vw,58px);line-height:1.03;letter-spacing:-.02em;margin:8px 0 6px}
.sub{font-size:clamp(20px,3vw,26px);color:var(--a);font-weight:700;margin:0}.meta{color:var(--mute);font-size:14px;margin-top:10px}
section{margin:50px 0 0}h2{font-size:22px;letter-spacing:-.01em;border-bottom:2px solid var(--a);padding-bottom:8px;margin:0 0 8px}.lede{font-size:clamp(20px,3vw,26px);line-height:1.25;font-weight:700;margin:0 0 20px}
.top{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px}.stat{background:var(--panel);border:1px solid var(--line);border-bottom:6px solid var(--a);border-radius:14px;padding:20px}
.stat b{display:block;font-size:clamp(36px,5.6vw,56px);line-height:1;letter-spacing:-.02em;margin-bottom:8px}.stat span{display:block;font-weight:600;line-height:1.3}.stat small{display:block;color:var(--mute);font-size:14px;margin-top:4px;line-height:1.35}
.year{display:grid;grid-template-columns:repeat(6,1fr);gap:8px}.mo{border:1px solid var(--line);border-radius:10px;padding:10px 10px 12px;min-height:104px;background:var(--panel)}.mo.has{background:var(--a);color:var(--on);border-color:var(--a)}
.mo b{display:block;font-size:13px;letter-spacing:.1em;text-transform:uppercase;opacity:.8}.mo span{display:block;font-weight:700;font-size:15.5px;line-height:1.25;margin-top:6px}
.always{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px}.chip{background:var(--panel);border:1px solid var(--line);border-left:5px solid var(--a);border-radius:8px;padding:9px 14px;font-size:15.5px}.chip b{display:block}.chip span{color:var(--mute);font-size:14px}
.camps{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:22px}.card{border:1px solid var(--line);border-radius:16px;padding:18px;background:var(--panel);display:flex;flex-direction:column}
.card h3{margin:0 0 2px;font-size:19px}.card .when{color:var(--mute);font-size:14.5px;margin:0 0 6px;line-height:1.35}.card .who{font-size:15px;margin:0 0 14px}.card .who b{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);display:block}
.mail{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin-bottom:12px;font-size:16px;overflow-wrap:anywhere}.mail .s{display:block;font-weight:700;border-bottom:1px solid var(--line);padding-bottom:8px;margin-bottom:10px}
.mail .b{white-space:pre-wrap}.mail .f{display:block;border-top:1px solid var(--line);margin-top:12px;padding-top:8px;color:var(--mute);font-size:13px;white-space:pre-wrap}
.phone{background:#fff;border:1px solid var(--line);border-radius:22px;padding:14px 12px 16px;margin-bottom:12px}.from{text-align:center;color:var(--mute);font-size:12.5px;margin-bottom:10px}
.bubble{background:#e9e9eb;color:#111;border-radius:18px 18px 18px 4px;padding:10px 14px;font-size:16px;line-height:1.38;max-width:92%;white-space:pre-wrap;overflow-wrap:anywhere}
.offer{background:#fff;border:2px dashed var(--a);border-radius:10px;padding:10px 14px;margin-bottom:12px;font-size:15px}.offer b{display:block;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute)}
.foot{margin-top:auto;display:flex;justify-content:flex-end;gap:8px}button{font:inherit;font-size:14.5px;font-weight:600;border:2px solid var(--ink);background:#fff;color:var(--ink);border-radius:8px;padding:7px 14px;cursor:pointer}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}.box{border:1px solid var(--line);border-radius:14px;padding:18px 20px;background:var(--panel)}.box b{display:block;font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);margin-bottom:4px}
.box p{margin:0;font-size:18px;line-height:1.38;font-weight:600}.steps{counter-reset:s;list-style:none;padding:0;margin:0}.steps li{counter-increment:s;display:grid;grid-template-columns:44px 1fr;gap:0 12px;margin:0 0 14px}
.steps li::before{content:counter(s);font-weight:800;font-size:22px;color:var(--on);background:var(--a);width:40px;height:40px;border-radius:50%;display:grid;place-items:center}
.tick{list-style:none;padding:0;margin:0}.tick li{display:grid;grid-template-columns:26px 1fr;gap:0 10px;margin:0 0 9px}.tick li::before{content:"";width:20px;height:20px;border:2px solid var(--ink);border-radius:5px;margin-top:4px}
.note{border-left:4px solid var(--a);background:var(--panel);padding:14px 18px;border-radius:0 10px 10px 0;margin:16px 0 0}.small{color:var(--mute);font-size:14.5px}code{background:var(--panel);border:1px solid var(--line);border-radius:5px;padding:1px 6px;font-size:.88em}
.end{color:var(--mute);font-size:13.5px;margin-top:56px;border-top:1px solid var(--line);padding-top:16px}
@media (max-width:700px){.year{grid-template-columns:repeat(3,1fr)}}@media print{.card,.box,.mo,.stat{break-inside:avoid}button{display:none}}
"""


def on_color(hex6):
    r, g, b = (int(hex6[i:i + 2], 16) / 255 for i in (1, 3, 5))
    lin = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return "#0b0b10" if 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b) > 0.4 else "#ffffff"


def title_of(kit, c):
    k = kit["campaigns"][c]
    return (str(k.get("name", "")).strip() or CAMP[c]["label"]) if CAMP[c]["kind"] == "month" else CAMP[c]["label"]


def when_of(kit, c):
    k = kit["campaigns"][c]
    if CAMP[c]["kind"] == "month":
        return "Sent in " + MONTHS[k["month"] - 1]
    if c == "win_back":
        return f"Sent when someone has not been back for {k['days']} days"
    if c == "reminder":
        return f"Sent {k['days']} days after a visit"
    return CAMP[c]["when"]


def render(kit):
    b, ch, ls = kit["business"], kit["channels"], kit.get("list") or {}
    pb, em, cnt = kit.get("prepared_by") or {}, kit.get("email") or {}, kit.get("counting") or {}
    accent = pb.get("accent") if re.fullmatch(r"#[0-9a-fA-F]{6}", str(pb.get("accent", ""))) else "#12379b"
    on = active(kit)
    always = [c for c in on if CAMP[c]["kind"] == "always"]
    seasonal = {kit["campaigns"][c]["month"]: c for c in on if CAMP[c]["kind"] == "month"}
    by_month = {}
    for c in on:
        if CAMP[c]["kind"] == "month":
            by_month.setdefault(kit["campaigns"][c]["month"], []).append(c)
    P = [f'<div class="bar"></div><div class="wrap"><header><div class="k">Bring them back</div><h1>{E(b["name"])}</h1><p class="sub">The people who already chose you, invited back.</p>'
         f'<div class="meta">{E(kit.get("made", ""))}' + (f' · Prepared by {E(pb["name"])}' if pb.get("name") else "") + "</div></header>"]
    stats = []
    if isinstance(ls.get("size"), int) and not isinstance(ls.get("size"), bool):
        stats.append((f'{ls["size"]:,}', "past customers on the list", "As the owner counted them"))
    stats.append((str(len(on)), "message" + ("" if len(on) == 1 else "s") + " through the year", f"{len(always)} always running, {len(on) - len(always)} seasonal"))
    stats.append((str(kit["rhythm"]["most_per_month"]), "at most, to one person in a month", "So nobody feels pestered"))
    P.append('<section><div class="top">' + "".join(f'<div class="stat"><b>{E(v)}</b><span>{E(l)}</span><small>{E(s)}</small></div>' for v, l, s in stats) + "</div></section>")
    # the year
    P.append('<section><h2>The year at a glance</h2><p class="lede">When each message goes out.</p><div class="year">')
    for i, name in enumerate(MONTHS, 1):
        cs = by_month.get(i, [])
        P.append(f'<div class="mo{" has" if cs else ""}"><b>{E(name[:3])}</b>' + "".join(f"<span>{E(title_of(kit, c))}</span>" for c in cs) + "</div>")
    P.append("</div>" + ('<div class="always">' + "".join(f'<div class="chip"><b>{E(title_of(kit, c))}</b><span>{E(when_of(kit, c))}</span></div>' for c in always) + "</div>" if always else "") + "</section>")
    # the messages
    P.append('<section><h2>The messages</h2><p class="lede">Exactly as your customer will see them.</p><div class="camps">')
    i = 0
    for c in on:
        k = kit["campaigns"][c]
        i += 1
        blocks = ""
        if ch.get("email"):
            blocks += (f'<div class="mail"><span class="s">{E(k["subject"].strip())}</span><span class="b" id="m{i}">{E(k["body"].strip())}</span><span class="f">{E(em.get("footer", "").strip())}</span></div>')
        if ch.get("text") and str(k.get("text", "")).strip():
            blocks += f'<div class="phone"><div class="from">{E(b["name"])}</div><div class="bubble" id="t{i}">{E(k["text"].strip())}</div></div>'
        of = k.get("offer") or {}
        if str(of.get("what", "")).strip():
            blocks += (f'<div class="offer"><b>The offer you will honor</b>{E(of["what"])}. Ends: {E(of["ends"])}.' + (f' {E(of["terms"])}' if str(of.get("terms", "")).strip() else "") + "</div>")
        btn = (f'<button type="button" data-copy="m{i}">Copy email</button>' if ch.get("email") else "") + (f'<button type="button" data-copy="t{i}">Copy text</button>' if ch.get("text") and str(k.get("text", "")).strip() else "")
        P.append(f'<div class="card"><h3>{E(title_of(kit, c))}</h3><p class="when">{E(when_of(kit, c))}</p><p class="who"><b>Who gets it</b>{E(k["who"])}</p>{blocks}<div class="foot">{btn}</div></div>')
    P.append("</div></section>")
    # who and why
    P.append('<section><h2>Who gets these, and why they can</h2><p class="lede">Only people who bought from you and agreed to hear from you.</p><div class="two">'
             + f'<div class="box"><b>Why they can be contacted</b><p>{E(ls.get("how_they_agreed", ""))}</p></div><div class="box"><b>Where the list lives</b><p>{E(ls.get("kept_in", ""))}</p></div>'
             + (f'<div class="box"><b>Who is left out</b><p>{E(ls["who_is_left_out"])}</p></div>' if str(ls.get("who_is_left_out", "")).strip() else "")
             + '</div><div class="note"><p style="margin:0">Anyone who asks to stop is taken off the same day and stays off. A list that was bought, borrowed or collected from the internet is never used. '
               "The rules for marketing email and texts differ by country and change; the owner has confirmed they checked the ones that apply to them. This page is not legal advice.</p></div></section>")
    # setup
    P.append('<section><h2>Setting it up</h2><p class="lede">Nothing goes to a customer until you send it.</p><ol class="steps">'
             "<li><div><b>Tidy the list first.</b> Remove anyone who asked not to be contacted, and anyone who never bought.</div></li>"
             "<li><div><b>Start with one.</b> The thank-you or the reminder is the easiest. Add the next one when the first has run for a month.</div></li>"
             "<li><div><b>Build it where your customers are kept.</b> In GoHighLevel: a Smart List of the right customers, then an email campaign or a workflow that sends the message. "
             "In another system, look for \"automations\", \"campaigns\" or \"customer follow-up\".</div></li>"
             "<li><div><b>Send the first one to yourself.</b> Read it on your phone. Press the link. Press unsubscribe and see that it works.</div></li>"
             "<li><div><b>Then send to ten customers</b> before the whole list, and wait a day.</div></li></ol>"
             '<p class="small">Menu names are GoHighLevel\'s as last seen and may have moved. If your messages were loaded into GoHighLevel, each one is a custom value whose name starts with <code>br_btb_</code>.</p></section>')
    # counting
    P.append('<section><h2>How you will know</h2><div class="two">' + f'<div class="box"><b>What you will count</b><p>{E(cnt.get("what", ""))}</p></div><div class="box"><b>Who counts it</b><p>{E(cnt.get("who", ""))}</p></div></div>'
             '<p class="small" style="margin-top:14px">Count it for a month before changing anything. Nobody can promise how many customers a message will bring back; counting is how you find out.</p></section>')
    P.append('<section><h2>Before the first one goes out</h2><ul class="tick">'
             "<li>Is everyone on the list a past customer who agreed to hear from you?</li><li>Have people who asked to stop been removed?</li>"
             "<li>Did the test email reach your own inbox, not the spam folder?</li><li>Did unsubscribe work when you pressed it?</li>"
             + ("<li>Is every offer one you will honor, for everyone who asks, until the day it ends?</li>" if any(str((kit["campaigns"][c].get("offer") or {}).get("what", "")).strip() for c in on) else "")
             + "<li>Does whoever answers the phone know what was sent?</li></ul></section>")
    P.append('<div class="end">' + (f'Prepared by {E(pb["name"])}. ' if pb.get("name") else "") + "These messages invite people back. They do not promise that anyone will come.</div></div>")
    js = ("<script>document.addEventListener('click',async e=>{const b=e.target.closest('button[data-copy]');if(!b)return;const n=document.getElementById(b.dataset.copy),t=b.textContent;"
          "try{await navigator.clipboard.writeText(n.textContent);b.textContent='Copied';}catch(x){const r=document.createRange();r.selectNodeContents(n);const s=getSelection();s.removeAllRanges();s.addRange(r);b.textContent='Selected';}"
          "setTimeout(()=>b.textContent=t,1800);});</script>")
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">'
            f'<title>{E(b["name"])}: Bring Them Back</title><style>{CSS.replace("__ACCENT__", accent).replace("__ON__", on_color(accent))}</style></head><body>' + "".join(P) + js + "</body></html>")


def cmd_sheet(a):
    kit = load(a.file)
    gate(kit, a.file)
    out = Path(a.file).resolve().parent / "Bring_Them_Back.html"
    out.write_text(render(kit), encoding="utf-8")
    print(json.dumps({"page": str(out), "campaigns": len(active(kit)),
                      "note": "Open it with the owner. Nothing has been sent: they build it from the page, send the first one to themselves, then to ten customers before the whole list."}, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new"); p.add_argument("--folder", default="ComeBack"); p.add_argument("--name", required=True); p.add_argument("--country", default=""); p.set_defaults(fn=cmd_new)
    for name, fn in (("check", cmd_check), ("sheet", cmd_sheet), ("values", cmd_values)):
        p = sub.add_parser(name); p.add_argument("file"); p.set_defaults(fn=fn)
    p = sub.add_parser("catalog"); p.set_defaults(fn=cmd_catalog)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
