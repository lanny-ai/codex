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
import argparse, json, math, re, sys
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
                      "next": f"Show the builder the plan first: ghl_push.py plan {out} --list {LIST}   (ghl_push.py is in studio-autopilot/scripts). Push only on their yes.",
                      "note": "These are the words only. Loading them into GoHighLevel sends nothing and reaches no customer: the owner builds the campaign that uses them and sends the first one to themselves."}, indent=1))


def cmd_catalog(a):
    print(json.dumps({"version": SPEC["version"], "campaigns": [{"id": c["id"], "label": c["label"], "sent": c["when"], "runs": "all year" if c["kind"] == "always" else "in one chosen month",
                                                               "may_carry_an_offer": c["offer_allowed"]} for c in SPEC["campaigns"]],
                      "limits": {"email_subject": 70, "email_body": 1500, "text": 320, "seasonal_campaigns": 4}}, indent=1))


# ---------------------------------------------------------------- the page
# BEGIN page look
"""Page look: one look for every page the tools make. This file is the only place it is written.

sync-look.py copies everything here between "# BEGIN page look" and "# END page look" in each script that makes a page.
Change it here, never in a copy. Standard library only; a page fetches nothing and stands alone as one file.

    page(title, body, lang, script, css, theme)   the finished file
    brand("Design/System/tokens.json")            a theme from the owner's own Brand Kit, for pages their customers will see
    brand("plain")                                a quiet neutral theme, for the same pages when there is no kit
    hero, figs, moves, checklist, pieces, talk, answers, table, prose, footer   ready-made parts; each escapes what it is given
"""
import base64, colorsys, html, json, re
from pathlib import Path

E = lambda s: html.escape(str(s if s is not None else ""), quote=True)
GAP = re.compile(r"\[[^\[\]\n]{2,240}\](?!\()")
gaps = lambda s: GAP.sub(lambda m: f'<mark class="need">{m[0]}</mark>', E(s))          # words, with each [thing still to fill in] marked, so a draft never reads as finished

# ---- color: every value a page uses is a token, so one page can wear another brand and still read
HUES = ("--c1", "--c2", "--c3", "--c4", "--c5", "--c6")      # people, lanes, series
NIGHT = {"--bg": "#070a14", "--bg2": "#0b1020", "--ink": "#f3f6ff", "--ink2": "#c3cce4", "--mute": "#8f9bbb", "--line": "rgba(160,180,230,.16)", "--glass": "rgba(150,175,240,.065)",
         "--cyan": "#5ce1ff", "--gold": "#ffc46b", "--red": "#ff6b61", "--mint": "#4df0b4", "--blue": "#5b6cff", "--field": "#121a33", "--hi": "#fff", "--onfill": "#070a14",
         "--fill": "#5ce1ff", "--fill2": "#8b9bff", "--wash": "rgba(92,120,255,.24)", "--gl": "100%", "--halo": "30%",
         "--c1": "#5ce1ff", "--c2": "#a99bff", "--c3": "#4df0b4", "--c4": "#ff9ac8", "--c5": "#ffa56b", "--c6": "#7fb0ff"}
PAPER = {"--bg": "#fff", "--bg2": "#f6f8fd", "--ink": "#0b1020", "--ink2": "#2b3550", "--mute": "#566180", "--line": "#dbe1ef", "--glass": "#f1f4fb", "--red": "#c22a1f", "--cyan": "#1769c4",
         "--gold": "#8a5a00", "--mint": "#08734f", "--blue": "#3546c9", "--field": "#fff", "--hi": "#0b1020", "--onfill": "#070a14", "--gl": "0%",
         "--c1": "#1769c4", "--c2": "#6046c8", "--c3": "#08734f", "--c4": "#b02a72", "--c5": "#a4520e", "--c6": "#3a5fae"}
INKED = dict(NIGHT, **{"--ink": "#fff", "--ink2": "#d5dcf0", "--mute": "#aab5d3", "--red": "#ff8a80", "--line": "rgba(160,180,230,.2)"})   # the hero, printed: dark on light paper
SYSTEM = '-apple-system,"Segoe UI Variable Text","Segoe UI",system-ui,Roboto,Arial,sans-serif'
HOUSE = {"screen": NIGHT, "paper": PAPER, "inked": INKED, "body": '"Inter","SF Pro Text",' + SYSTEM, "head": '"Inter Display","Inter Tight","SF Pro Display",' + SYSTEM.replace("Variable Text", "Variable Display"),
              "weight": 700, "tight": "-.035em", "radius": "22px", "radius2": "14px", "scheme": "dark", "faces": "", "logo": "", "name": "", "kit": False}

CSS = """
*{box-sizing:border-box;min-width:0}html{-webkit-text-size-adjust:100%;background:var(--bg)}
body{margin:0;background:var(--bg);color:var(--ink);font:400 17px/1.5 var(--fb);font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased;overflow-x:clip}
h1,h2,h3,.fig b,.res b,.do b,.tl b,.fh{font-family:var(--fh)}
.bad{--tone:var(--red)}.warn{--tone:var(--gold)}.ok{--tone:var(--mint)}.calm{--tone:var(--cyan)}
.hero{position:relative;overflow:hidden;background:radial-gradient(70% 90% at 82% -10%,color-mix(in srgb,var(--tone) var(--halo),transparent),transparent 70%),radial-gradient(60% 80% at 0% 0%,var(--wash),transparent 70%),var(--bg2)}
.in{max-width:1120px;margin:0 auto;padding:0 max(4vw,18px)}
.top{display:flex;justify-content:space-between;align-items:center;gap:6px 16px;flex-wrap:wrap;color:var(--ink2);font-size:15px;padding:22px 0 0;overflow-wrap:anywhere}.top b{color:var(--ink)}
.top .logo{display:block;max-height:56px;max-width:min(260px,62vw);width:auto;height:auto}.top .typed{font:var(--wh) 21px/1.2 var(--fh);color:var(--ink)}
.rough{display:inline-block;border:1px solid var(--gold);color:var(--gold);font-weight:600;border-radius:99px;padding:5px 14px;margin:18px 0 0;font-size:15px}
.answer{padding:clamp(26px,5vw,54px) 0 6px;max-width:900px;position:relative;z-index:1}
.answer h1{font-size:clamp(34px,6.4vw,68px);font-weight:var(--wh);line-height:1.02;letter-spacing:var(--tight);margin:0 0 16px;text-wrap:balance;overflow-wrap:anywhere}.answer h1.long{font-size:clamp(30px,4.8vw,52px);line-height:1.06}
.answer p{margin:0;font-size:clamp(17px,2vw,20px);line-height:1.5;color:var(--ink2);max-width:66ch;overflow-wrap:break-word}
.stage{margin:0;position:relative}.stage svg{display:block;width:100%;height:auto}.n{display:none!important}
.stage .area,.stage .edge{transition:d .25s}.key{color:var(--mute);font-size:14.5px;margin:0;padding:10px 0 18px}.stage:last-child{padding-bottom:30px}
.figs{display:grid;grid-template-columns:repeat(var(--k,3),1fr);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.fig{padding:20px 22px 20px 0}.fig+.fig{border-left:1px solid var(--line);padding-left:22px}
.fig span{color:var(--mute);font-size:14.5px;line-height:1.4;display:block;overflow-wrap:break-word}.fig b{overflow-wrap:anywhere;display:block;font-size:clamp(28px,4.2vw,46px);font-weight:650;line-height:1.1;letter-spacing:-.03em;margin:4px 0}.fig b.neg{color:var(--red)}.fig b.pos{color:var(--mint)}.fig b.mid{color:var(--gold)}.fig b.words{font-size:clamp(20px,2.4vw,27px);line-height:1.2;letter-spacing:-.02em}
h2{font-size:clamp(24px,3.2vw,34px);font-weight:680;letter-spacing:-.025em;line-height:1.12;margin:clamp(38px,5vw,60px) 0 16px;text-wrap:balance;overflow-wrap:anywhere}.sub{color:var(--ink2);margin:-6px 0 18px;max-width:68ch}
.lab{border:1px solid color-mix(in srgb,var(--cyan) 32%,transparent);border-radius:var(--r);padding:clamp(18px,2.6vw,28px);margin-top:30px;background:linear-gradient(140deg,color-mix(in srgb,var(--cyan) 12%,transparent),color-mix(in srgb,var(--blue) 9%,transparent) 55%,transparent),var(--bg2);box-shadow:0 24px 70px -30px color-mix(in srgb,color-mix(in srgb,var(--cyan) var(--gl),transparent) 45%,transparent)}
.lab h2{margin:0 0 4px;font-size:clamp(21px,2.6vw,27px)}.lab>p{color:var(--ink2);margin:0 0 16px}
.dials{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,270px),1fr));gap:18px 34px}
.dials label{display:block;font-size:16px;color:var(--ink2)}.dials label b{float:right;color:var(--cyan);font-weight:650}
input[type=range]{-webkit-appearance:none;appearance:none;width:100%;height:44px;background:transparent;margin:0;cursor:pointer}
input[type=range]::-webkit-slider-runnable-track{height:6px;border-radius:9px;background:linear-gradient(90deg,var(--blue),var(--cyan))}input[type=range]::-moz-range-track{height:6px;border-radius:9px;background:linear-gradient(90deg,var(--blue),var(--cyan))}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:26px;height:26px;margin-top:-10px;border-radius:50%;background:#fff;box-shadow:0 0 0 6px color-mix(in srgb,var(--cyan) 25%,transparent),0 0 22px var(--cyan)}input[type=range]::-moz-range-thumb{width:26px;height:26px;border:0;border-radius:50%;background:#fff;box-shadow:0 0 0 6px color-mix(in srgb,var(--cyan) 25%,transparent)}
select{font:600 17px/1.2 var(--fb);width:100%;min-height:48px;border-radius:12px;border:1px solid var(--line);background:var(--field);color:var(--ink);padding:0 14px;margin-top:8px}
:focus-visible{outline:3px solid var(--cyan);outline-offset:3px;border-radius:8px}
.res{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr));gap:14px 28px;border-top:1px solid var(--line);margin-top:14px;padding-top:16px}.res span{display:block;color:var(--mute);font-size:14.5px}.res b{overflow-wrap:anywhere;font-size:30px;font-weight:650;letter-spacing:-.025em;line-height:1.15}.res b.neg{color:var(--red)}
ol.do{margin:0;padding:0;list-style:none;counter-reset:n;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,400px),1fr));gap:14px}@media(min-width:960px){ol.do:has(>li:nth-child(3):last-child){grid-template-columns:repeat(3,1fr)}}
ol.do li{counter-increment:n;background:linear-gradient(160deg,color-mix(in srgb,var(--glass) 100%,transparent),transparent),var(--glass);border:1px solid var(--line);border-radius:calc(var(--r) - 2px);padding:20px 22px 20px 74px;position:relative;color:var(--ink2);overflow-wrap:break-word}
ol.do b{display:block;color:var(--ink);font-size:21px;font-weight:660;line-height:1.2;letter-spacing:-.015em;margin-bottom:6px}ol.do small{display:block;color:var(--mute);font-size:14.5px;margin-top:8px}
ol.do li:before{content:counter(n);position:absolute;left:22px;top:14px;font-family:var(--fh);font-size:44px;font-weight:700;line-height:1;letter-spacing:-.05em;color:transparent;background:linear-gradient(180deg,var(--hi),var(--cyan));-webkit-background-clip:text;background-clip:text}
.sum{border-left:0;background:var(--glass);border-radius:16px;padding:16px 20px;margin:14px 0 0;color:var(--ink2)}.sum b{color:var(--ink)}
.wrapx{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:15.5px}th,td{text-align:right;padding:10px 8px;border-bottom:1px solid var(--line);white-space:nowrap}th{color:var(--mute);font-weight:500;font-size:14px;white-space:normal;vertical-align:bottom}th:first-child,td:first-child{text-align:left;padding-left:0}td:last-child,th:last-child{padding-right:0}
tr.bad td{color:color-mix(in srgb,var(--red) 50%,var(--ink))}tr.bad td:last-child{color:var(--red);font-weight:700}td small{color:var(--mute);font-size:13.5px;margin-left:6px}
.note{color:var(--mute);font-size:15px;margin:10px 0 0}ul.plain{margin:0;padding:0;list-style:none;columns:2 380px;column-gap:40px;color:var(--ink2);font-size:15.5px}ul.plain li{break-inside:avoid;padding:8px 0;border-bottom:1px solid var(--line)}
footer{color:var(--mute);font-size:14.5px;padding:34px 0 48px;overflow-wrap:anywhere}footer b{color:var(--ink2);font-weight:600}
.vh{position:absolute!important;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}[hidden]{display:none!important}a{color:var(--cyan)}
.btn{font:600 15px/1.2 var(--fb);color:var(--ink);background:var(--glass);border:1px solid color-mix(in srgb,var(--cyan) 45%,transparent);border-radius:99px;min-height:44px;padding:0 18px;cursor:pointer}.btn:hover{background:color-mix(in srgb,var(--cyan) 16%,transparent)}.btn.done{border-color:var(--mint);color:var(--mint)}
@media screen{html{color-scheme:var(--scheme)}}.p{display:none!important}
@media(prefers-reduced-motion:no-preference){.edge.go{stroke-dasharray:1;animation:go 1.6s ease-out}.glow{animation:gl 3s ease-in-out infinite}@keyframes go{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}@keyframes gl{50%{opacity:.35}}}
@media screen and (max-width:700px){body{font-size:16.5px}.w{display:none!important}.n{display:block!important}svg.n{display:block!important}.figs{grid-template-columns:minmax(0,1fr)}.fig,.fig+.fig{border-left:0;padding:14px 0;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,auto);column-gap:14px;align-items:center}.fig+.fig{border-top:1px solid var(--line)}.fig b{grid-row:1/3;grid-column:2;font-size:29px;max-width:58vw}.fig b.words{font-size:18px;text-align:right}.wide{display:none}th,td{padding:9px 4px;font-size:13.5px}th{font-size:12.5px}td small{display:block;margin:0;font-size:12.5px}ol.do li{padding:18px 18px 18px 62px}ol.do li:before{left:18px;font-size:38px}}
@page{size:letter;margin:.32in .42in}
@media print{html{color-scheme:light}html,body{background:#fff}body{font-size:8.6pt;line-height:1.28;-webkit-print-color-adjust:exact;print-color-adjust:exact;zoom:.875}.in{max-width:none;padding:0}
.hero{color:var(--ink);border-radius:14px}.hero .in{padding:0 18px}.top{padding:9px 0 0;font-size:8.5pt}.top .logo{max-height:30px}.top .typed{font-size:12pt}.answer{padding:9px 0 2px;max-width:none}.answer h1,.answer h1.long{font-size:21pt;margin-bottom:4px}.answer p{font-size:9.6pt;max-width:none}.rough{margin-top:5px;font-size:8.5pt;padding:1px 10px}
.stage:last-child{padding-bottom:9px}.p{display:block!important}svg.w,.n{display:none!important}.key{padding:3px 0 6px;font-size:8pt}.figs{grid-template-columns:repeat(var(--k,3),1fr)}.fig,.fig+.fig{display:block;padding:5px 10px 5px 0;border-top:0}.fig+.fig{border-left:1px solid var(--line);padding-left:10px}.fig b{font-size:16pt;margin:0}.fig b.words{font-size:11pt}.fig span{font-size:8pt}
.noprint,.lab,.btn{display:none!important}h2{font-size:12pt;margin:8px 0 4px;break-after:avoid}.sub{margin:0 0 5px;break-after:avoid}ol.do{grid-template-columns:1fr 1fr;gap:5px}ol.do li{padding:5px 9px 5px 32px;border-radius:9px;background:#f6f8fd;break-inside:avoid}ol.do b{font-size:9.4pt;margin:0}ol.do small{font-size:7.8pt;margin:0}ol.do li:before{left:10px;top:6px;font-size:15pt;background:none;color:var(--cyan)}.sum{padding:5px 10px;margin-top:5px;border-radius:8px}
table{font-size:8.2pt}th,td{padding:1.5px 6px}th{font-size:7.8pt}tr{break-inside:avoid}tr.bad td{color:#7d1d16}td small{display:inline;font-size:7.8pt}.wide{display:table-cell}.note,ul.plain{font-size:7.8pt;margin-top:3px}ul.plain{columns:auto}ul.plain li{display:inline;border:0;padding:0;margin-right:4px}footer{font-size:7.8pt;padding:5px 0 0}}
"""

# The two money pages: a treemap, bars in steps, a price cut into its parts, and dots by week.
CSS_MONEY = """
.map{position:relative;width:100%;overflow:hidden;border-radius:22px}.map.w{aspect-ratio:1120/440}.map.n{aspect-ratio:360/480}
.t{position:absolute;padding:3px}.t>div{height:100%;border-radius:14px;padding:12px 14px;overflow:hidden;display:flex;flex-direction:column;justify-content:space-between;color:#fff;box-shadow:inset 0 1px 0 rgba(255,255,255,.28)}
.t span{font-size:15px;line-height:1.2;font-weight:560}.t b{display:block;font-size:clamp(19px,2.3vw,30px);letter-spacing:-.03em;line-height:1.05;font-weight:680}.t.big b{font-size:clamp(34px,5vw,62px)}.t.big span{font-size:19px}.t i{font-style:normal;white-space:nowrap;font-size:14px}
.t.s>div{padding:7px 8px;border-radius:10px}.t.s span{font-size:12.5px;overflow-wrap:anywhere}.t.s b{font-size:17px}.t .one{font-size:12px;white-space:nowrap;margin:auto 0}.tl{display:grid;gap:10px}.tl div.r{display:grid;grid-template-columns:minmax(0,250px) minmax(0,1fr);gap:4px 20px;align-items:center;color:var(--ink2)}.tl .bar{height:58px;position:relative}.tl .bar i{position:absolute;top:0;bottom:0;border-radius:12px}.tl .bar b{position:absolute;top:50%;transform:translateY(-50%);font-size:25px;font-weight:660;letter-spacing:-.025em;white-space:nowrap}
.mix td{padding:0 0 14px!important}.mixbar{display:flex;gap:2px;height:14px;border-radius:7px;overflow:hidden}.mixbar i{display:block}tr.has td{border-bottom:0}
.chips{display:flex;flex-wrap:wrap;gap:6px 18px;color:var(--ink2);font-size:14.5px;margin:0 0 10px}.chips i{display:inline-block;width:12px;height:12px;border-radius:4px;margin-right:7px;vertical-align:-1px}
.dots{display:grid;grid-template-columns:minmax(84px,190px) repeat(13,minmax(0,1fr));align-items:stretch;font-size:15px;color:var(--ink2)}.dots>*{min-height:46px;display:flex;align-items:center;border-bottom:1px solid var(--line)}.dots .d{justify-content:center;font-size:12.5px;color:var(--mute);min-height:30px}.dots i{border-radius:50%;display:block;background:radial-gradient(circle at 35% 30%,#fff,var(--cyan) 45%,#4a62ff);flex:none}.dots .a i{background:radial-gradient(circle at 35% 30%,#ffe3e0,var(--red) 50%,#a11f3a)}.dots .bad{background:rgba(255,107,97,.13)}
@media screen and (max-width:700px){.inside,.inside tbody{display:block}.inside tr{display:grid;grid-template-columns:repeat(3,1fr);gap:2px 12px;padding:12px 0;border-bottom:1px solid var(--line)}.inside tr:first-child{display:none}.inside td{border:0;padding:3px 0;text-align:left;font-size:15px}.inside td:first-child{grid-column:1/-1;font-weight:600;font-size:16px}.inside td:before{content:attr(data-l);display:block;color:var(--mute);font-size:12.5px}.tl div.r{grid-template-columns:minmax(0,1fr)}.tl .bar{height:46px}.tl .bar b{font-size:21px}.dots{font-size:13px}.dots .skip{font-size:0}.dots .d{overflow:visible;white-space:nowrap}.t>div{padding:9px 10px;border-radius:11px}.t span{font-size:13.5px}.t i{font-size:12.5px}.t.big span{font-size:16px}}
@media print{.map.w{display:block!important;aspect-ratio:auto;height:1.5in}.t{padding:1.5px}.t>div{padding:5px 8px;border-radius:7px}.t span,.t i,.t.big span{font-size:8pt}.t b{font-size:12pt}.t.big b{font-size:20pt}.flow,.mix,.chips,.t.s i{display:none!important}.t.s b{font-size:10pt}tr.has td{border-bottom:1px solid var(--line)}}
"""

# Working parts: things the owner does something with.
CSS_WORK = """
.ck{list-style:none;margin:0;padding:0}.ck li{border-bottom:1px solid var(--line)}.ck label{display:grid;grid-template-columns:30px minmax(0,1fr);gap:0 16px;padding:15px 0;cursor:pointer;color:var(--ink2);overflow-wrap:break-word}.ck b{color:var(--ink);font-weight:600;font-size:18px;line-height:1.35}.ck small{display:block;font-size:15px;color:var(--mute);margin-top:2px}
.ck input{appearance:none;-webkit-appearance:none;width:28px;height:28px;margin:0;border:2px solid var(--mute);border-radius:9px;display:grid;place-items:center;cursor:pointer}.ck input:checked{background:var(--mint);border-color:var(--mint)}.ck input:checked:before{content:"";width:15px;height:8px;border:solid var(--bg);border-width:0 0 3px 3px;transform:translateY(-2px) rotate(-45deg)}
.ck li:has(:checked) b{color:var(--mute);text-decoration:line-through;text-decoration-thickness:1px}.ckn{color:var(--ink2);font-weight:600;margin:0 0 6px;font-size:16px}.ck+h3{margin-top:28px}h3{font-size:20px;font-weight:650;letter-spacing:-.015em;margin:26px 0 6px;overflow-wrap:anywhere}
.pcs{display:grid;gap:clamp(34px,4vw,52px)}.pc{display:grid;grid-template-columns:minmax(0,250px) minmax(0,1fr);gap:16px 40px;align-items:start}.pc h3{margin:0 0 4px;font-size:23px;line-height:1.18}.pc .wh{color:var(--ink2);margin:0 0 14px;font-size:16px}.pc .bs{display:flex;flex-wrap:wrap;gap:10px}
.sheet{background:#fff;color:#1b1f2a;border-radius:var(--r2);font:400 16.5px/1.55 -apple-system,"Segoe UI",system-ui,Roboto,Arial,sans-serif;box-shadow:0 30px 80px -40px color-mix(in srgb,var(--cyan) var(--gl),#000);overflow:hidden;overflow-wrap:anywhere;border:1px solid rgba(20,30,60,.14)}.sheet .raw{white-space:pre-wrap;margin:0}
.sheet .hd{padding:16px 24px 14px;border-bottom:1px solid #e3e7f0;color:#525c73;font-size:15px}.sheet .hd strong{display:block;color:#0f1420;font-size:20px;line-height:1.3;font-weight:650;letter-spacing:-.01em;margin-bottom:4px}.sheet .bd{padding:22px 24px 26px;max-width:70ch}.sheet>.bd>strong:first-child{display:block;font-size:22px;line-height:1.25;letter-spacing:-.015em;color:#0f1420;margin-bottom:8px}
.tx{background:none;border:0;box-shadow:none;border-radius:0;overflow:visible}.tx .raw{display:inline-block;max-width:min(100%,420px);background:#0b63ce;color:#fff;border-radius:22px 22px 22px 6px;padding:13px 18px;font-size:17px;line-height:1.42;box-shadow:0 20px 50px -26px color-mix(in srgb,var(--cyan) var(--gl),#000)}
.po{max-width:560px}.po .wm{display:flex;gap:12px;align-items:center;padding:16px 20px 0;font-weight:650;color:#0f1420}.po .wm i{flex:none;width:44px;height:44px;border-radius:50%;background:#1f3a8a;color:#fff;display:grid;place-items:center;font:650 19px/1 inherit;font-style:normal}.po .wm small{display:block;font-weight:400;color:#525c73;font-size:14px}.po .bd{padding:12px 20px 18px}
.pic{background:repeating-linear-gradient(135deg,#eef1f8 0 14px,#e6eaf4 14px 28px);color:#46506a;padding:44px 24px;font-size:15px;text-align:center}.adb{display:flex;gap:14px;align-items:center;justify-content:space-between;background:#f2f4f9;padding:14px 20px}.adb strong{font-size:17px;line-height:1.3;color:#0f1420}.adb u{flex:none;text-decoration:none;background:#1b1f2a;color:#fff;border-radius:8px;padding:9px 14px;font-weight:600;font-size:15px;max-width:45%}
.pg .bar3{display:flex;gap:7px;padding:12px 16px;background:#eef1f7;border-bottom:1px solid #dfe4ee}.pg .bar3 i{width:11px;height:11px;border-radius:50%;background:#c3cad9}.pg .bd{padding:30px clamp(20px,4vw,44px) 36px}.pg .bd>strong:first-child{display:block;font-size:clamp(25px,3.2vw,36px);line-height:1.12;letter-spacing:-.025em;margin-bottom:12px;color:#0f1420}.pg u{display:inline-block;text-decoration:none;background:#1b1f2a;color:#fff;border-radius:10px;padding:13px 22px;font-weight:600;margin-top:20px}
.need{background:#ffedbd;color:#5c3a00;border-bottom:2px dashed #a86a00;border-radius:3px;padding:0 .18em;-webkit-box-decoration-break:clone;box-decoration-break:clone}.said{color:var(--gold);font-size:15px;margin:10px 0 0}
.tk{display:grid;gap:14px;max-width:900px}.tk .st{font:680 22px/1.2 var(--fh);letter-spacing:-.02em;margin:26px 0 2px;color:var(--ink);padding-top:22px;border-top:1px solid var(--line)}.tk .st:first-child{margin-top:0;padding-top:0;border-top:0}.tk p{margin:0;overflow-wrap:break-word}.tk .me{font-size:clamp(19px,2.2vw,23px);line-height:1.42;color:var(--ink);padding-left:22px;position:relative;max-width:46ch;text-wrap:pretty}.tk .me:before{content:"";position:absolute;left:0;top:.35em;bottom:.35em;width:5px;border-radius:9px;background:linear-gradient(var(--cyan),var(--blue))}
.tk .th{justify-self:end;max-width:min(88%,44ch);background:var(--glass);border:1px solid var(--line);border-radius:22px 22px 6px 22px;padding:12px 18px;color:var(--ink2)}.tk .nt{color:var(--gold);font-size:15.5px;padding-left:22px;max-width:62ch}.tk .wo{font-size:14px;color:var(--mute);display:block;font-family:var(--fb);line-height:1.3;margin-bottom:3px}
.qa{border-bottom:1px solid var(--line)}.qa:first-of-type{border-top:1px solid var(--line)}.qa summary{list-style:none;cursor:pointer;padding:20px 48px 20px 0;font:640 clamp(18px,2.1vw,22px)/1.3 var(--fh);letter-spacing:-.015em;position:relative;overflow-wrap:break-word}.qa summary::-webkit-details-marker{display:none}.qa summary:after,.qa summary:before{content:"";position:absolute;right:8px;top:50%;width:18px;height:3px;border-radius:9px;background:var(--cyan)}.qa summary:after{transform:rotate(90deg);transition:transform .2s}.qa[open] summary:after{transform:none}.qa div{color:var(--ink2);padding:0 48px 24px 0;max-width:74ch;overflow-wrap:break-word}.qa div p{margin:0 0 10px}.qa div .say{color:var(--ink);font-size:19px;line-height:1.45}
ol.do.first,ol.do.first:has(>li:nth-child(3):last-child){grid-template-columns:repeat(2,minmax(0,1fr))}ol.do.first>li:first-child{grid-column:1/-1;padding:26px 30px 28px 112px;background:linear-gradient(105deg,color-mix(in srgb,var(--cyan) 20%,transparent),color-mix(in srgb,var(--blue) 13%,transparent) 60%,transparent),var(--glass)}ol.do.first>li:first-child:before{font-size:76px;left:30px;top:20px}ol.do.first>li:first-child b{font-size:clamp(23px,2.9vw,32px);letter-spacing:-.028em;line-height:1.12;max-width:26em}ol.do.first>li:first-child{font-size:18px}ol.do.first>li:first-child small{color:var(--ink2)}ol.do.first>li:nth-child(2):last-child{grid-column:1/-1}@media(min-width:901px){ol.do.first:has(>li:nth-child(4):last-child){grid-template-columns:repeat(3,minmax(0,1fr))}}
.tb td,.tb th{padding-left:14px;padding-right:14px}.tb td{white-space:normal;vertical-align:top;overflow-wrap:break-word}.tb .l{text-align:left}.tb .brk{overflow-wrap:anywhere;min-width:7em}.tb td:first-child{color:var(--ink);font-weight:560}.tb td{color:var(--ink2)}
.pr{max-width:70ch;color:var(--ink2);overflow-wrap:break-word}.pr p,.pr ul{margin:0 0 14px}.pr ul{padding-left:1.2em}.pr li{margin-bottom:5px}.pr li::marker{color:var(--cyan)}.pr strong{color:var(--ink);font-weight:640}.lk{display:flex;flex-wrap:wrap;gap:8px 24px;padding:0;margin:14px 0 0;list-style:none}.lk a{overflow-wrap:anywhere;display:inline-block;padding:10px 0;font-weight:600}
@media screen and (max-width:700px){ol.do.first{grid-template-columns:minmax(0,1fr)!important}ol.do.first>li:first-child{padding:20px 18px 20px 70px}ol.do.first>li:first-child:before{font-size:52px;left:18px;top:16px}.pc{grid-template-columns:minmax(0,1fr)}.pc h3{font-size:20px}.sheet .hd,.sheet .bd{padding-left:18px;padding-right:18px}.adb{flex-wrap:wrap}.adb u{max-width:100%}.tb.many,.tb.many tbody{display:block}.tb.many thead{position:absolute;clip-path:inset(50%);width:1px;height:1px;overflow:hidden}.tb.many tr{display:grid;gap:7px;padding:16px 0;border-bottom:1px solid var(--line)}.tb.many td,.tb.many td.l{display:grid;grid-template-columns:minmax(0,38%) minmax(0,1fr);gap:12px;border:0;padding:0;text-align:left;font-size:16px}.tb.many td:first-child{font-size:18px;grid-template-columns:minmax(0,1fr)}.tb.many td:first-child:before{display:none}.tb.many td:before{content:attr(data-l);color:var(--mute);font-size:14px;line-height:1.7}.tb:not(.many) td{font-size:15.5px}}
@media print{ol.do.first>li:first-child{padding:7px 12px 7px 42px;font-size:8.8pt;background:#e9f2fd}ol.do.first>li:first-child b{font-size:11.5pt;margin:0}ol.do.first>li:first-child:before{font-size:22pt;left:12px;top:7px}.ck{columns:2;column-gap:26px}.ck li{break-inside:avoid}.ck label{padding:3px 0;grid-template-columns:14px minmax(0,1fr);gap:0 7px}.ck b{font-size:8.8pt}.ck small{font-size:7.8pt;margin:0}.ck input{width:12px;height:12px;border:1.2px solid #0b1020;border-radius:2px;background:#fff!important}.ck input:checked:before{width:7px;height:3px;border-color:#0b1020;border-width:0 0 1.6px 1.6px}.ckn{display:none}h3{font-size:10pt;margin:7px 0 2px;break-after:avoid}
.pc{break-inside:avoid}.tb tr:nth-child(-n+3){break-after:avoid}.pcs{gap:11px}.pc{grid-template-columns:1.5in minmax(0,1fr);gap:4px 14px}.pc h3{font-size:9.8pt}.pc .wh{font-size:8pt;margin:0}.sheet{font-size:8.6pt;line-height:1.38;box-shadow:none;border-color:#c9d1e3}.sheet .hd{padding:5px 11px;font-size:8pt}.sheet .hd strong{font-size:9.6pt;margin:0}.sheet .bd{padding:6px 11px 8px;max-width:none}.tx .raw{font-size:8.6pt;padding:5px 10px;border-radius:10px 10px 10px 3px;box-shadow:none}.po .wm{padding:6px 11px 0}.po .wm i{width:22px;height:22px;font-size:10pt}.po .wm small{font-size:7.6pt}.pic{padding:9px;font-size:8pt}.adb{padding:5px 11px}.adb strong{font-size:9pt}.adb u{padding:3px 8px;font-size:8pt}.pg .bar3{display:none}.pg .bd{padding:9px 12px}.pg .bd strong{font-size:13pt;margin-bottom:3px}.pg u{padding:3px 10px;margin-top:6px}
.tk{gap:4px;max-width:none}.tk .st{font-size:10pt;margin:6px 0 0;padding-top:5px;break-after:avoid}.tk .me{font-size:9.4pt;padding-left:9px;max-width:none}.tk .me:before{width:2.5px}.tk .th{padding:2px 9px;border-radius:9px}.tk .nt{font-size:8pt;padding-left:9px}.tk .wo{font-size:7.4pt;margin:0}.tk p{break-inside:avoid}
.qa{break-inside:avoid}.qa summary{padding:4px 0 1px;font-size:9.4pt}.qa summary:before,.qa summary:after{display:none}.qa div{padding:0 0 5px;max-width:none}.qa div p{margin:0 0 2px}.qa div .say{font-size:8.8pt}.qa::details-content{content-visibility:visible;height:auto}.tb td:first-child{min-width:1in}.pr{max-width:none}.pr p,.pr ul{margin:0 0 4px}.pr li{margin:0}.lk{margin:2px 0}.lk a{padding:0}}
"""

# Copy buttons (with a way out when the browser will not hand over the clipboard), ticks that stay ticked, answers that open in print.
SCRIPT = """
{const T=JSON.parse(document.documentElement.dataset.words||'{}'),all=(q,e=document)=>[...e.querySelectorAll(q)];
all('[data-copy]').forEach(b=>{b.hidden=false;const say=b.textContent;b.onclick=async()=>{const t=document.getElementById(b.dataset.copy),x=t.dataset.raw||t.textContent;let ok=false;
try{await navigator.clipboard.writeText(x);ok=true}catch(e){const a=document.createElement('textarea');a.value=x;a.style.cssText='position:fixed;top:0;left:0;opacity:0';document.body.append(a);a.select();try{ok=document.execCommand('copy')}catch(e){}a.remove();b.focus({preventScroll:true})}
const n=b.closest('.pc').querySelector('.said');if(ok){b.textContent=T.copied;b.classList.add('done');n.textContent='';setTimeout(()=>{b.textContent=say;b.classList.remove('done')},2200)}
else{const r=document.createRange();r.selectNodeContents(t);const s=getSelection();s.removeAllRanges();s.addRange(r);n.textContent=T.select}}});
const K='ticks:'+(document.title||'page');let S={};try{S=JSON.parse(localStorage.getItem(K))||{}}catch(e){}
all('.cks').forEach(c=>{const B=all('input',c),n=c.querySelector('.ckn'),go=()=>{n.textContent=T.ticked.replace('{a}',B.filter(b=>b.checked).length).replace('{b}',B.length)};n.hidden=false;
B.forEach(b=>{if(b.dataset.k in S)b.checked=S[b.dataset.k];b.onchange=()=>{S[b.dataset.k]=b.checked;try{localStorage.setItem(K,JSON.stringify(S))}catch(e){}go()}});go()});
const Q=all('details.qa');Q.forEach(d=>d.open=false);let was=[];addEventListener('beforeprint',()=>{was=Q.map(d=>d.open);Q.forEach(d=>d.open=true)});addEventListener('afterprint',()=>Q.forEach((d,i)=>d.open=was[i]))}
"""
WORDS = {"en": {"copied": "Copied", "select": "Your browser would not copy it. The text is selected: press Ctrl+C, or Cmd+C on a Mac.", "ticked": "{a} of {b} done", "copy": "Copy", "head": "Copy headline", "subject": "Copy subject", "message": "Copy text",
                "from": "From", "preview": "Preview", "picture": "Picture", "sponsored": "Sponsored", "you": "You", "them": "Them", "made": "Made with AI Momentum Studio."},
         "es": {"copied": "Copiado", "select": "Tu navegador no lo copió. El texto ya está seleccionado: presiona Ctrl+C, o Cmd+C en una Mac.", "ticked": "{a} de {b} listos", "copy": "Copiar", "head": "Copiar título", "subject": "Copiar asunto", "message": "Copiar texto",
                "from": "De", "preview": "Vista previa", "picture": "Imagen", "sponsored": "Publicidad", "you": "Tú", "them": "Cliente", "made": "Hecho con AI Momentum Studio."}}


# ---- brands
def rgb_of(h):
    h = str(h).strip().lstrip("#")
    h = "".join(c * 2 for c in h) if len(h) == 3 else h[:6]
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        raise ValueError(f"{h!r} is not a color like #1a2b3c")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hex_of(c):
    return "#" + "".join(f"{max(0, min(255, round(v))):02x}" for v in c)


def light_of(h):
    a = [v / 255 for v in rgb_of(h)]
    a = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in a]
    return .2126 * a[0] + .7152 * a[1] + .0722 * a[2]


def contrast(a, b):
    x, y = sorted((light_of(a), light_of(b)), reverse=True)
    return (x + .05) / (y + .05)


def blend(a, b, t):
    return hex_of([x + (y - x) * t for x, y in zip(rgb_of(a), rgb_of(b))])


def readable(color, *grounds, least=4.6):
    """The nearest shade of a color that reads on every one of these grounds."""
    dark = sum(light_of(g) for g in grounds) / len(grounds) < .22
    h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in rgb_of(color)))
    for _ in range(101):
        c = hex_of([v * 255 for v in colorsys.hls_to_rgb(h, l, s)])
        if all(contrast(c, g) >= least for g in grounds):
            return c
        l = min(1, l + .01) if dark else max(0, l - .01)
    return "#ffffff" if dark else "#000000"


def turned(color, deg):
    h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in rgb_of(color)))
    return hex_of([v * 255 for v in colorsys.hls_to_rgb((h + deg / 360) % 1, l, s)])


def wear(c, palette=()):
    """Every token from a brand's seven working colors, each one checked against the ground it sits on."""
    bg, ends = c["bg"], ("#ffffff", "#000000")
    best = max(ends, key=lambda x: contrast(x, c["bg"]))
    while contrast(best, bg) < 7.5:                    # a middle gray holds neither light nor dark text: move it just far enough
        bg = blend(bg, ends[best == ends[0]], .05)
    sf = c.get("surface") or blend(bg, c["ink"], .05)
    sf = sf if (light_of(sf) < .2) == (light_of(bg) < .2) else blend(bg, c["ink"], .05)          # one ground, light or dark, never half of each
    dark, ac = light_of(bg) < .2, c["accent"]
    wash = [bg, sf, blend(sf, ac, .13), blend(bg, ac, .13)]
    wash += [blend(sf, readable(ac, *wash), .17)]
    ink, on = readable(c["ink"], *wash, least=7), c.get("accent_ink") or "#ffffff"
    if contrast(on, ac) < 4.5:
        on = max((bg, c["ink"], "#ffffff", "#101418"), key=lambda x: contrast(x, ac))
    go, fill = readable(ac, *wash), ac if contrast(on, ac) >= 4.5 else readable(ac, on)
    own = [readable(p, *wash) for p in palette if max(rgb_of(p)) - min(rgb_of(p)) > 40]
    calm = [readable(blend(turned(ac, d), c.get("muted") or ink, .55), *wash) for d in (35, -45, 160)]       # past the brand's own colors, quiet relatives of them
    hues = list(dict.fromkeys([go, *own, ink, readable(c.get("muted") or ink, *wash), *calm]))
    hues = (hues + [go] * 6)[:6]
    st = {k: readable(v, *wash, *(blend(g, v, .13) for g in wash)) for k, v in (dict(zip(("--red", "--gold", "--mint"), ("#ff8a80", "#ffc46b", "#4df0b4") if dark else ("#b3261e", "#8a5a00", "#0b7350")))).items()}
    return {"--bg": bg, "--bg2": sf, "--ink": ink, "--ink2": readable(blend(ink, bg, .2), *wash), "--mute": readable(c.get("muted") or blend(ink, bg, .35), *wash), "--line": c.get("line") or blend(bg, ink, .16),
            "--glass": blend(bg, sf, .7) if sf.lower() != bg.lower() else blend(bg, ink, .045), "--cyan": go, **st, "--blue": blend(go, bg, .28), "--field": bg, "--hi": go, "--onfill": on, "--fill": fill,
            "--fill2": blend(fill, "#000000" if light_of(on) > .4 else "#ffffff", .14), "--wash": f"color-mix(in srgb,{ac} {'22' if dark else '10'}%,transparent)", "--gl": "0%", "--halo": "26%" if dark else "16%", **dict(zip(HUES, hues))}


KINDS = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif", ".ttf": "font/ttf", ".otf": "font/otf", ".woff": "font/woff", ".woff2": "font/woff2"}


def inside(path, most):
    """A file from the kit as part of the page itself, so the page still fetches nothing."""
    p = Path(path)
    if p.suffix.lower() in KINDS and p.is_file() and p.stat().st_size <= most:
        return f"data:{KINDS[p.suffix.lower()]};base64," + base64.b64encode(p.read_bytes()).decode()
    return ""


def brand(path="plain", ground="own", name=""):
    """A theme for pages a customer, prospect or audience will see: the owner's Brand Kit, or a plain one when there is none.
    ground "reverse" uses the kit's other ground. Raises ValueError, in words the owner can act on, when the kit cannot be read."""
    if str(path) == "plain":
        t = {"color": {"bg": "#ffffff", "surface": "#f4f5f6", "ink": "#171a1f", "muted": "#59616b", "accent": "#17456b", "accent_ink": "#ffffff", "line": "#d9dde1"}, "radius_px": 8}
    else:
        try:
            t = json.loads(Path(path).read_text(encoding="utf-8"))
            t["color"]["bg"], t["color"]["ink"], t["color"]["accent"]
        except (OSError, ValueError, KeyError, TypeError):
            raise ValueError(f"{path} is not a Brand Kit file. It is Design/System/tokens.json, written when the kit is locked") from None
    b, f = t.get("brand") or {}, t.get("font") or {}
    c = dict(t["color"])
    if ground == "reverse" and (b.get("reverse") or {}).get("bg"):
        c = dict({"accent": c["accent"], "accent_ink": c.get("accent_ink"), "ink": c["bg"]}, **b["reverse"])
    screen, dark = wear(c, [p.get("hex", "") for p in b.get("palette") or [] if re.fullmatch(r"#[0-9a-fA-F]{6}", str(p.get("hex", "")))]), light_of(c["bg"]) < .2
    white = {"bg": "#ffffff", "surface": "#f6f6f6", "ink": c["ink"] if not dark else c["bg"], "muted": "#555b63", "accent": c["accent"], "accent_ink": c.get("accent_ink"), "line": "#d9dce1"}
    here, faces = Path(path).parent, []
    safe = lambda s: re.sub(r"[^\w ,.'\"-]", "", str(s or ""))
    for role in ("head", "body"):
        fam = safe((f.get(role) or {}).get("family")).replace('"', "").replace("'", "")
        free = re.search(re.escape(fam) + r":\s*(google|ofl|apache)", str(f.get("licence", "")), re.I)      # a bought typeface is named, never handed out inside a page
        for x in ((b.get("font_files") or {}).get(role) or [])[:4] if fam and free else []:
            u = inside(here / x.get("src", ""), 500_000)
            if u:
                faces.append(f'@font-face{{font-family:"{fam}";font-weight:{int(x.get("weight") or 400)};font-display:swap;src:url({u})}}')
    stack = lambda role: ", ".join(x for x in ((f'"{safe(f[role]["family"]).replace(chr(34), "")}"' if (f.get(role) or {}).get("family") else ""), safe((f.get(role) or {}).get("fallback")), SYSTEM) if x)
    lg, side = b.get("logo") or {}, "on_dark" if dark else "on_light"
    uri = inside(here / lg[side], 1_500_000) if isinstance(lg.get(side), str) else ""
    trim = (lg.get("trim") or {}).get(side)
    crop = f' style="object-view-box:inset({" ".join(f"{float(x):g}%" for x in trim)})"' if isinstance(trim, list) and len(trim) == 4 else ""
    r = float(t.get("radius_px") or 0)
    serif = "serif" in str((f.get("head") or {}).get("fallback", "")).replace("sans-serif", "")
    return {"screen": screen, "paper": wear(white) if dark else screen, "inked": screen, "body": stack("body"), "head": stack("head"), "weight": int((f.get("head") or {}).get("weight") or 700), "tight": "-.02em" if serif else "-.03em",
            "radius": f"{min(24, r * 1.6):g}px", "radius2": f"{min(16, r):g}px", "scheme": "dark" if dark else "light", "faces": "".join(dict.fromkeys(faces)), "name": b.get("name") or name, "kit": True,
            "logo": f'<img class="logo" src="{uri}" alt="{E(b.get("name") or name)}"{crop}>' if uri else ""}


def tokens_css(t):
    v = lambda d: ";".join(f"{k}:{x}" for k, x in d.items())
    solid = ""
    if t["kit"] and t["scheme"] == "light":          # on a light page a tinted block looks washed out: blocks are the brand's own color, with the text color that reads on it
        solid = f';--slab:linear-gradient(100deg,var(--fill),color-mix(in srgb,var(--fill) 84%,{"#000" if light_of(t["screen"]["--onfill"]) > .4 else "#fff"}));--slabt:var(--onfill)'
    return (f'{t["faces"]}:root{{{v(t["screen"])};--tone:var({"--mint" if not t["kit"] else "--cyan"});--fb:{t["body"]};--fh:{t["head"]};--wh:{t["weight"]};--tight:{t["tight"]};--r:{t["radius"]};--r2:{t["radius2"]};--scheme:{t["scheme"]}{solid}}}{"*{font-synthesis-weight:none}" if t["kit"] else ""}'
            f'@media print{{:root{{{v(t["paper"])}}}.hero{{{v(t["inked"])}}}}}')


# ---- the page and its parts
def page(title, body, lang="en", script="", css="", theme=None):
    """One file that stands alone: nothing is fetched, and with scripts off everything but the controls still reads."""
    words = {k: WORDS[lang if lang in WORDS else "en"][k] for k in ("copied", "select", "ticked")}
    work = re.search(r'class="(ck|pc|tk|qa|tb|pr|lk|do first|need)\b', body)
    live = re.search(r'data-copy=|class="cks"|class="qa"', body)
    return (f'<!doctype html>\n<html lang="{E(lang)}"' + (f' data-words="{E(json.dumps(words, ensure_ascii=False))}"' if live else "") + '><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{E(title)}</title><style>{tokens_css(theme or HOUSE)}{CSS}{CSS_WORK if work else ""}{css}</style></head><body>{body}' + (f'<script type="module">{(SCRIPT if live else "") + script}</script>' if live or script else "") + '</body></html>\n')


def hero(business, tool, right, headline, lede="", tone="", chip="", picture="", key="", after="", theme=None, wide=False):
    """The opening: who and what, the answer as a headline, one large picture. picture and after are finished HTML; the rest is escaped."""
    who = ((theme.get("logo") or f'<span class="typed">{E(business)}</span>') if theme and theme.get("kit") else f"<span><b>{E(business)}</b>{' · ' + E(tool) if tool else ''}</span>")
    head = f'<div class="top">{who}<span>{E(right)}</span></div>' + (f'<div class="rough">{E(chip)}</div>' if chip else "") + f'<div class="answer"><h1{" class=long" if len(headline) > 62 else ""}>{E(headline)}</h1>' + (f"<p>{E(lede)}</p>" if lede else "") + "</div>"
    fig = f'<figure class="stage">{picture}</figure>' if picture else ""
    k = f'<p class="key">{E(key)}</p>' if key else ""
    return f'<header class="hero {E(tone)}"><div class="in">{head}' + (f'</div>{fig}<div class="in">{k}' if wide else fig + k) + after + "</div></header>"


def figs(items):
    """One to four key figures: {"label", "value", "note", "tone"}."""
    if not items:
        return ""
    look = {"bad": "neg", "good": "pos", "warn": "mid"}
    return f'<div class="figs" style="--k:{len(items)}">' + "".join(
        f'<div class="fig"><span>{E(x["label"])}</span><b class="{look.get(x.get("tone"), "")}{" words" if len(str(x["value"])) > (13 if len(items) < 3 else 10) else ""}">{E(x["value"])}</b>' + (f'<span>{E(x["note"])}</span>' if x.get("note") else "") + "</div>" for x in items) + "</div>"


def moves(items):
    """Numbered next actions: {"do", "why", "who", "by"}. The first one leads, across the page."""
    return '<ol class="do first">' + "".join(f'<li><b>{E(x["do"])}</b>{E(x.get("why"))}' + (f'<small>{E(" · ".join(str(x[k]) for k in ("who", "by") if x.get(k)))}</small>' if x.get("who") or x.get("by") else "") + "</li>" for x in items) + "</ol>"


def checklist(groups, key="c"):
    """Boxes that stay ticked in this browser and print as boxes: [{"name", "items": [{"do", "note", "done"}]}]."""
    o, n = ['<div class="cks"><p class="ckn" aria-live="polite" hidden></p>'], 0
    for g in groups:
        o.append((f'<h3>{E(g["name"])}</h3>' if g.get("name") else "") + '<ul class="ck">')
        for x in g["items"]:
            o.append(f'<li><label><input type="checkbox" data-k="{E(key)}.{n}.{E(str(x["do"])[:40])}"{" checked" if x.get("done") else ""}><span><b>{E(x["do"])}</b>' + (f'<small>{E(x["note"])}</small>' if x.get("note") else "") + "</span></label></li>")
            n += 1
        o.append("</ul>")
    return "".join(o) + "</div>"


def pieces(items, lang="en", key="p"):
    """Words to send or post, shown the way they will appear, each with a Copy button. kind: email, text, post, ad, page or plain."""
    w, o = WORDS[lang], ['<div class="pcs">']
    for n, x in enumerate(items):
        i, kind, who = f"{key}{n}", x.get("kind") or "plain", x.get("from") or ""
        btn = lambda t, label: f'<button type="button" class="btn" data-copy="{t}" aria-label="{E(label)}: {E(x.get("name") or "")}" hidden>{E(label)}</button>'
        raw = f'<p class="raw" id="{i}">{gaps(x["body"])}</p>'
        pic = f'<div class="pic">{E(w["picture"])}: {E(x["picture"])}</div>' if x.get("picture") else ""
        head, bs = x.get("subject") or x.get("headline") or "", btn(i, w["message"] if x.get("subject") or x.get("headline") else w["copy"])
        strong = f'<strong id="{i}s">{gaps(head)}</strong>' if head else ""
        if head:
            bs = btn(i + "s", w["subject"] if x.get("subject") else w["head"]) + bs
        by = f'<div class="wm"><i aria-hidden="true">{E(who[:1].upper())}</i><span>{E(who)}' + (f'<small>{E(w["sponsored"])}</small>' if kind == "ad" else "") + "</span></div>" if who else ""
        if kind == "email":
            sheet = f'<div class="sheet"><div class="hd">{strong}' + (f'<div>{E(w["from"])}: {E(who)}</div>' if who else "") + (f'<div>{E(w["preview"])}: {E(x["preview"])}</div>' if x.get("preview") else "") + f'</div><div class="bd">{raw}</div></div>'
        elif kind == "text":
            sheet = f'<div class="sheet tx">{raw}</div>'
        elif kind in ("post", "ad"):
            foot = f'<div class="adb">{strong}' + (f'<u>{E(x["button"])}</u>' if x.get("button") else "") + "</div>" if strong or x.get("button") else ""
            sheet = f'<div class="sheet po">{by}<div class="bd">{raw}</div>{pic}{foot}</div>'
        elif kind == "page":
            sheet = f'<div class="sheet pg"><div class="bar3" aria-hidden="true"><i></i><i></i><i></i></div><div class="bd">{strong}{raw}' + (f'<u>{E(x["button"])}</u>' if x.get("button") else "") + f"</div>{pic}</div>"
        else:
            sheet = f'<div class="sheet"><div class="bd">{strong}{raw}</div></div>'
        o.append(f'<article class="pc"><div>' + (f'<h3>{E(x["name"])}</h3>' if x.get("name") else "") + (f'<p class="wh">{E(x["when"])}</p>' if x.get("when") else "") + f'<div class="bs">{bs}</div><p class="said" role="status"></p></div>{sheet}</article>')
    return "".join(o) + "</div>"


def talk(lines, lang="en", you="", them=""):
    """A conversation to read aloud: [{"stage"} or {"you"} or {"them"} or {"note"}]. The speaker is named when it changes."""
    w, o, last = WORDS[lang], ['<div class="tk">'], ""
    for x in lines:
        k = next(k for k in ("stage", "you", "them", "note") if x.get(k))
        name = {"you": you or w["you"], "them": them or w["them"]}.get(k)
        tag = f'<span class="wo">{E(name)}</span>' if name and k != last else f'<span class="vh">{E(name)}: </span>' if name else ""
        o.append(f'<h3 class="st">{E(x[k])}</h3>' if k == "stage" else f'<p class="{ {"you": "me", "them": "th", "note": "nt"}[k]}">{tag}{E(x[k])}</p>')
        last = k if k != "note" else last
    return "".join(o) + "</div>"


def answers(items):
    """Questions or objections, tap to open: {"q", "a", "say"}. All open in print and with scripts off."""
    return "".join(f'<details class="qa" open><summary>{E(x["q"])}</summary><div>' + (f'<p class="say">{E(x["say"])}</p>' if x.get("say") else "") + "".join(f"<p>{E(p)}</p>" for p in re.split(r"\n\s*\n", str(x.get("a") or "")) if p.strip()) + "</div></details>" for x in items)


def table(columns, rows):
    """A plain table. Columns of numbers line up on the right; on a phone a table with many columns or long cells becomes a list."""
    num = [all(re.fullmatch(r"[-+(]?[$€£]?[\d,.]+\s?[%x)kKmM]?|-?|", str(r[i] if r[i] is not None else "").strip()) for r in rows) for i in range(len(columns))]
    cl = lambda i, v: (lambda k: f' class="{k}"' if k else "")(" ".join(x for x in ("" if num[i] and i else "l", "brk" if max(map(len, str(v or "").split()), default=0) > 20 else "") if x))
    many = len(columns) > 3 or sum(max(len(str(r[i] or "")) for r in rows) for i in range(len(columns))) > 64
    return (f'<table class="tb{" many" if many else ""}"><thead><tr>' + "".join(f"<th{cl(i, c)} scope=col>{E(c)}</th>" for i, c in enumerate(columns)) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f'<td{cl(i, c)} data-l="{E(columns[i])}">{E(c)}</td>' for i, c in enumerate(r)) + "</tr>" for r in rows) + "</tbody></table>")


def prose(text, links=()):
    """Plain writing: blank lines make paragraphs, lines that start with "- " make a list, **words** are strong. links: [{"label", "url"}]."""
    bold, o = lambda s: re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", E(s)), []
    for part in re.split(r"\n\s*\n", str(text or "").strip()):
        run = []
        for ln in part.splitlines():
            (run.append(ln[2:]) if ln.startswith("- ") else (o.append("<ul>" + "".join(f"<li>{bold(x)}</li>" for x in run) + "</ul>") if run else None, run.clear(), o.append(f"<p>{bold(ln)}</p>")))
        if run:
            o.append("<ul>" + "".join(f"<li>{bold(x)}</li>" for x in run) + "</ul>")
    ok = [x for x in links or () if re.match(r"(?i)(https?://|mailto:|tel:)", str(x.get("url", "")))]
    return f'<div class="pr">{"".join(o)}</div>' + (f'<ul class="lk">' + "".join(f'<li><a href="{E(x["url"])}" rel="noopener">{E(x["label"])}</a></li>' for x in ok) + "</ul>" if ok else "")


def footer(text="", lang="en", theme=None):
    """The last line. A page for customers carries the business's name and never AI Momentum Studio's."""
    return f'<footer>{E(" ".join(x for x in (text, theme["name"] if theme and theme.get("kit") else WORDS[lang]["made"]) if x))}</footer>'
# END page look


CSS_YEAR = """
.year{display:grid;grid-template-columns:minmax(0,500px) minmax(0,1fr);gap:26px 70px;align-items:center;margin:26px 0 12px}.year svg{overflow:visible;font-family:var(--fh)}.year text{text-anchor:middle;dominant-baseline:central}.mo path{fill:var(--glass);stroke:var(--line)}.mo text{fill:var(--ink2);font-size:23px;font-weight:600}.mo.has path{fill:var(--fill);stroke:none;filter:drop-shadow(0 0 18px color-mix(in srgb,var(--cyan) var(--gl),transparent))}.mo.has text{fill:var(--onfill);font-weight:740}.year .big{font-size:72px;font-weight:700;letter-spacing:-.045em;fill:var(--ink)}.year .big.l{font-size:52px}.year .un{font-size:21px;fill:var(--ink2);font-family:var(--fb)}
.runs{list-style:none;margin:0;padding:0}.runs a{display:grid;grid-template-columns:22px minmax(0,1fr);gap:0 18px;padding:15px 0;border-top:1px solid var(--line);text-decoration:none;color:var(--ink2);align-items:start}.runs li:first-child a{border-top:0}.runs i{width:16px;height:16px;border-radius:50%;margin-top:6px;background:var(--k)}.runs .s i{border-radius:5px;background:var(--fill)}.runs b{display:block;font:680 clamp(20px,2.3vw,25px)/1.2 var(--fh);letter-spacing:-.022em;color:var(--ink);overflow-wrap:anywhere}.runs span span{display:block;font-size:16.5px;color:var(--mute);margin-top:2px;overflow-wrap:anywhere}.runs a:hover b{color:var(--cyan)}
.msgs{display:grid}.msg{display:grid;grid-template-columns:minmax(0,290px) minmax(0,1fr);gap:16px 52px;padding:clamp(28px,3.6vw,44px) 0;border-top:1px solid var(--line);align-items:start;scroll-margin-top:8px}.msg h3{margin:0 0 4px;font-size:23px;line-height:1.18}.msg .when{color:var(--ink2);margin:0 0 12px;font-size:16px;overflow-wrap:anywhere}.msg .who{margin:0 0 16px;font-size:16px;color:var(--ink);overflow-wrap:anywhere}.msg .who b{display:block;color:var(--mute);font-weight:500;font-size:15px}.msg .bs{display:flex;flex-wrap:wrap;gap:10px}
.mail{background:#fff;color:#1b1f2a;border-radius:var(--r2);font-size:18px;line-height:1.55;overflow:hidden;box-shadow:0 0 0 1px var(--line),0 30px 80px -44px color-mix(in srgb,var(--cyan) var(--gl),#000)}.mail span{display:block;white-space:pre-wrap;overflow-wrap:anywhere;padding:0 28px}.mail .s{font-size:21px;font-weight:650;line-height:1.3;color:#0f1420;padding-top:22px;padding-bottom:16px;border-bottom:1px solid #e3e7f0}.mail .b{padding-top:20px;padding-bottom:26px}.mail .f{background:#f4f6fa;color:#525c73;font-size:15px;line-height:1.5;padding-top:14px;padding-bottom:16px}
.bubble{display:inline-block;background:#fff;color:#101522;border-radius:22px 22px 22px 6px;padding:13px 18px;font-size:19px;line-height:1.4;white-space:pre-wrap;overflow-wrap:anywhere;max-width:min(100%,540px);margin-top:16px;box-shadow:0 0 0 1px var(--line)}.offer{margin:16px 0 0;padding:14px 0 0;border-top:2px solid var(--gold);color:var(--ink2);overflow-wrap:anywhere}.offer b{display:block;color:var(--gold);font-weight:640}
.own{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 48px;margin:0}.own div{border-top:1px solid var(--line);padding:18px 0 22px}.own dt{color:var(--mute);font-size:15.5px}.own dd{margin:4px 0 0;font:640 clamp(20px,2.3vw,25px)/1.28 var(--fh);letter-spacing:-.02em;overflow-wrap:anywhere}
.do b{font-size:20px}code{font:15px/1.4 ui-monospace,Menlo,Consolas,monospace;background:var(--glass);border-radius:6px;padding:2px 7px}.tests .ck b{font-weight:540}
@media screen and (max-width:900px){.year{gap:26px 40px;grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}@media screen and (max-width:700px){.year,.msg,.own{grid-template-columns:minmax(0,1fr)}.year svg{max-width:440px;margin:0 auto}.mail span{padding-left:20px;padding-right:20px}}
@media print{.year{grid-template-columns:2.5in minmax(0,1fr);gap:22px;margin:5px 0}.runs a{padding:3px 0;grid-template-columns:10px minmax(0,1fr);gap:0 8px}.runs i{width:8px;height:8px;margin-top:3px}.runs b{font-size:10pt}.runs span span{font-size:8pt;margin:0}.msg{padding:7px 0;grid-template-columns:1.9in minmax(0,1fr);gap:3px 16px;break-inside:avoid}.msg h3{font-size:9.8pt;margin:0}.msg .when,.msg .who,.msg .who b{font-size:7.9pt;margin:0 0 2px}.mail{font-size:8.6pt;line-height:1.38;border-radius:7px;box-shadow:none;border:1px solid #c9d1e3}.mail span{padding:0 11px}.mail .s{font-size:9.4pt;padding-top:5px;padding-bottom:4px}.mail .b{padding-top:5px;padding-bottom:7px}.mail .f{font-size:7.4pt;padding-top:3px;padding-bottom:4px}.bubble{font-size:8.8pt;padding:6px 9px;border-radius:9px;margin-top:5px;box-shadow:none;border:1px solid #c9d1e3}.offer{font-size:8.2pt;margin-top:5px;padding-top:3px;border-width:1.2px}.own div{padding:4px 0 6px}.own dt{font-size:7.8pt}.own dd{font-size:10pt;margin:0}.do b{font-size:9.4pt}code{font-size:7.6pt}}
"""


def plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def day_words(iso):
    try:
        d = date.fromisoformat(str(iso))
        return f"{d:%B} {d.day}, {d.year}"
    except ValueError:
        return str(iso)


def sheet_theme(pb):
    """The owner's page has the dark look. One prepared for a client by somebody else is quiet and light, in that person's color, with their name on it."""
    accent = str(pb.get("accent") or "")
    if not pb.get("name") and not re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
        return None
    t = brand("plain")
    if re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
        c = {"bg": "#ffffff", "surface": "#f4f5f6", "ink": "#171a1f", "muted": "#59616b", "accent": accent, "accent_ink": "#ffffff", "line": "#d9dde1"}
        t = dict(t, screen=wear(c), paper=wear(c), inked=wear(c))
    return dict(t, radius="20px", radius2="14px")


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


def wheel(by_month, always, size):
    """The year as a circle: a lit month has a message of its own, each ring inside is a message that runs all year, and the people on the list are at the center."""
    at = lambda r, d: f"{280 + r * math.sin(math.radians(d)):.1f} {280 - r * math.cos(math.radians(d)):.1f}"
    o = []
    for m in range(12):
        a, z = m * 30 - 13.9, m * 30 + 13.9
        x, y = at(243, m * 30).split()
        o.append(f'<g class="mo{" has" if by_month.get(m + 1) else ""}"><path d="M{at(212, a)}A212 212 0 0 1 {at(212, z)}L{at(275, z)}A275 275 0 0 0 {at(275, a)}Z"/><text x="{x}" y="{y}">{MONTHS[m][:3]}</text></g>')
    for i, _ in enumerate(always):
        o.append(f'<circle cx="280" cy="280" r="{194 - i * 15}" fill="none" stroke="var(--c{i % 5 + 2})" stroke-width="7"/>')
    if size:
        o.append(f'<text x="280" y="268" class="big{" l" if len(size) > 5 or len(always) > 3 else ""}">{size}</text><text x="280" y="320" class="un">past customers</text>')
    return f'<svg viewBox="0 0 560 560" aria-hidden="true">{"".join(o)}</svg>'


def render(kit):
    b, ch, ls = kit["business"], kit["channels"], kit.get("list") or {}
    pb, em, cnt = kit.get("prepared_by") or {}, kit.get("email") or {}, kit.get("counting") or {}
    on, theme = active(kit), sheet_theme(pb)
    always = [c for c in on if CAMP[c]["kind"] == "always"]
    seasonal = sorted((c for c in on if CAMP[c]["kind"] == "month"), key=lambda c: kit["campaigns"][c]["month"])
    by_month = {}
    for c in seasonal:
        by_month.setdefault(kit["campaigns"][c]["month"], []).append(c)
    size = f'{ls["size"]:,}' if isinstance(ls.get("size"), int) and not isinstance(ls.get("size"), bool) else ""
    runs = "".join(f'<li class="s"><a href="#g-{c}"><i aria-hidden="true"></i><span><b>{E(title_of(kit, c))}</b><span>{E(when_of(kit, c))}</span></span></a></li>' for c in seasonal)
    runs += "".join(f'<li><a href="#g-{c}"><i aria-hidden="true" style="--k:var(--c{i % 5 + 2})"></i><span><b>{E(title_of(kit, c))}</b><span>{E(when_of(kit, c))}</span></span></a></li>' for i, c in enumerate(always))
    most = kit["rhythm"]["most_per_month"]
    numbers = [{"label": "Through the year", "value": plural(len(on), "message"), "note": f"{len(always)} always running, {len(on) - len(always)} seasonal"},
               {"label": "To one person in a month", "value": f"{most} at most", "note": "So nobody feels pestered"}]
    P = [hero(b["name"], "Bring them back", day_words(kit.get("made", "")), "The people who already chose you, invited back.", "When each message goes out, and to whom.", "calm",
              f'Prepared by {pb["name"]}' if pb.get("name") else "", f'<div class="year">{wheel(by_month, always, size)}<ul class="runs">{runs}</ul></div>',
              (f"{size} past customers, as the owner counted them. " if size else "") + ("A lit month has a message of its own. " if seasonal else "") + ("Each ring is a message that runs all year." if always else ""), figs(numbers), theme), '<main class="in">']
    # the messages
    P.append('<h2>The messages</h2><p class="sub">Exactly as your customer will see them.</p><div class="msgs">')
    copy = lambda t, label, c: f'<button type="button" class="btn" data-copy="{t}" aria-label="{label}: {E(title_of(kit, c))}" hidden>{label}</button>'
    for i, c in enumerate(on, 1):
        k = kit["campaigns"][c]
        blocks, btn, text = "", "", str(k.get("text", "")).strip() if ch.get("text") else ""
        if ch.get("email"):
            blocks += f'<div class="mail"><span class="s">{E(k["subject"].strip())}</span><span class="b" id="m{i}">{E(k["body"].strip())}</span><span class="f">{E(em.get("footer", "").strip())}</span></div>'
            btn += copy(f"m{i}", "Copy email", c)
        if text:
            blocks += f'<span class="bubble" id="t{i}">{E(text)}</span>'
            btn += copy(f"t{i}", "Copy text", c)
        of = k.get("offer") or {}
        if str(of.get("what", "")).strip():
            blocks += (f'<div class="offer"><b>The offer you will honor</b>{E(of["what"])}. Ends: {E(of["ends"])}.' + (f' {E(of["terms"])}' if str(of.get("terms", "")).strip() else "") + "</div>")
        P.append(f'<article class="msg pc" id="g-{c}"><div><h3>{E(title_of(kit, c))}</h3><p class="when">{E(when_of(kit, c))}</p><p class="who"><b>Who gets it</b>{E(k["who"])}</p><div class="bs">{btn}</div><p class="said" role="status"></p></div><div>{blocks}</div></article>')
    P.append("</div>")
    facts = lambda rows: '<dl class="own">' + "".join(f"<div><dt>{E(a)}</dt><dd>{E(v)}</dd></div>" for a, v in rows if str(v or "").strip()) + "</dl>"
    # who and why
    P.append('<h2>Who gets these, and why they can</h2><p class="sub">Only people who bought from you and agreed to hear from you.</p>'
             + facts([("Why they can be contacted", ls.get("how_they_agreed")), ("Where the list lives", ls.get("kept_in")), ("Who is left out", ls.get("who_is_left_out"))])
             + '<p class="note" style="max-width:80ch">Anyone who asks to stop is taken off the same day and stays off. A list that was bought, borrowed or collected from the internet is never used. '
               "The rules for marketing email and texts differ by country and change; the owner has confirmed they checked the ones that apply to them. This page is not legal advice.</p>")
    # setup
    P.append('<h2>Setting it up</h2><p class="sub">Nothing goes to a customer until you send it.</p>' + moves([{"do": a, "why": w} for a, w in (
        ("Tidy the list first.", "Remove anyone who asked not to be contacted, and anyone who never bought."),
        ("Start with one.", "The thank-you or the reminder is the easiest. Add the next one when the first has run for a month."),
        ("Build it where your customers are kept.", "In GoHighLevel: a Smart List of the right customers, then an email campaign or a workflow that sends the message. In another system, look for \"automations\", \"campaigns\" or \"customer follow-up\"."),
        ("Send the first one to yourself.", "Read it on your phone. Press the link. Press unsubscribe and see that it works."),
        ("Then send to ten customers.", "Do it before the whole list, and wait a day."))])
             + '<p class="note">Menu names are GoHighLevel\'s as last seen and may have moved. If your messages were loaded into GoHighLevel, each one is a custom value whose name starts with <code>br_btb_</code>.</p>')
    # counting
    P.append("<h2>How you will know</h2>" + facts([("What you will count", cnt.get("what")), ("Who counts it", cnt.get("who"))])
             + '<p class="note" style="max-width:80ch">Count it for a month before changing anything. Nobody can promise how many customers a message will bring back; counting is how you find out.</p>')
    ticks = ["Is everyone on the list a past customer who agreed to hear from you?", "Have people who asked to stop been removed?", "Did the test email reach your own inbox, not the spam folder?", "Did unsubscribe work when you pressed it?"]
    ticks += ["Is every offer one you will honor, for everyone who asks, until the day it ends?"] if any(str((kit["campaigns"][c].get("offer") or {}).get("what", "")).strip() for c in on) else []
    ticks.append("Does whoever answers the phone know what was sent?")
    P.append('<h2>Before the first one goes out</h2><div class="tests">' + checklist([{"items": [{"do": x} for x in ticks]}], "first") + "</div>")
    P.append("<footer>" + (f'Prepared by {E(pb["name"])}. ' if pb.get("name") else "") + "These messages invite people back. They do not promise that anyone will come.</footer></main>")
    return page(f'{b["name"]}: Bring Them Back', "".join(P), "en", "", CSS_YEAR, theme).replace('<meta name="viewport"', '<meta name="robots" content="noindex,nofollow"><meta name="viewport"', 1)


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
