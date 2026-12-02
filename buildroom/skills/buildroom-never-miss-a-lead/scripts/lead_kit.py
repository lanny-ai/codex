#!/usr/bin/env python3
"""Never Miss a Lead: the replies a local business sends when it cannot pick up, checked before anything is switched on.

  lead_kit.py new [--folder LeadKit] --name "Rosa's Bakery" --phone "(480) 555-0100" [--country US]
                                    start LeadKit/kit.json with every message empty
  lead_kit.py check LeadKit/kit.json
                                    FIX lines for anything that must change, LOOK lines to read again
  lead_kit.py sheet LeadKit/kit.json
                                    LeadKit/Never_Miss_a_Lead.html: every message as the customer will see it, the timing,
                                    who replies and by when, how to set it up and how to test it. Refuses while a FIX remains
  lead_kit.py values LeadKit/kit.json
                                    LeadKit/ghl/custom_values.json, ready for the GoHighLevel push (ghl_push.py --list ...)
  lead_kit.py catalog               every message, when it is sent and its limits

This tool writes and checks words. It sends nothing, switches nothing on and never touches a phone system: the owner
sets it up from the sheet and tests it with their own phone. Standard library only; nothing goes online.
"""
import argparse, html, json, re, sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIST = HERE.parent / "assets" / "ghl-values.json"
SPEC = json.loads(LIST.read_text(encoding="utf-8"))
MSG = {p["id"]: p for p in SPEC["placeholders"] if p["id"] != "version"}
ORDER = list(MSG)
LEFTOVER = re.compile(r"\[[^\]]*\]|\{[^}]*\}|\bTBD\b|lorem ipsum|\bXX+\b|(?-i:\bYOUR[- ][A-Z])", re.I)
PROMISE = re.compile(r"\bguarantee[ds]?\b|\bbest price\b|\bcheapest\b|\b#1\b|\blowest price\b", re.I)
ADVERT = re.compile(r"\bsale\b|\bdiscount\b|\d+ ?% ?off\b|\bspecial offer\b|\bdeal\b|\bpromo(?:tion)?\b|\bcoupon\b|\blimited time\b", re.I)
DASH = re.compile("[\u2013\u2014]")
LINK = re.compile(r"https?://\S+|\bwww\.\S+", re.I)
OPT_OUT = re.compile(r"\bSTOP\b")


def load(path):
    try:
        k = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"Cannot read the kit: {e}")
    if not isinstance(k, dict) or not isinstance(k.get("messages"), dict):
        sys.exit("That is not a Never Miss a Lead kit. Start one with: lead_kit.py new --name ... --phone ...")
    return k


def cmd_new(a):
    f = Path(a.folder) / "kit.json"
    if f.exists():
        sys.exit(f"{f} already exists. Open it, or choose another folder with --folder.")
    f.parent.mkdir(parents=True, exist_ok=True)
    kit = {
        "kit_version": SPEC["version"], "made": date.today().isoformat(),
        "business": {"name": a.name, "short_name": "", "what": "", "town": "", "country": a.country, "phone": a.phone, "booking_url": "",
                     "hours": "", "reply_promise": "", "regulated": False},
        "prepared_by": {"name": "", "accent": ""},
        "channels": {"text": True, "email": True, "voicemail": True},
        "texting": {"rules_checked": False, "how_people_agreed": "", "note": ""},
        "standard": {"who_replies": "", "during_hours": "", "after_hours": "", "if_they_are_away": ""},
        "timing": {"missed_call_seconds": 60, "follow_up_days": [1, 3, 7]},
        "messages": {k: "" for k in ORDER},
    }
    f.write_text(json.dumps(kit, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Started {f}. Every message is empty. Write them with the owner, then: lead_kit.py check {f}")


def wanted(kit):
    """The messages this business needs, given the channels it uses and how many follow-ups it sends."""
    ch = kit.get("channels") or {}
    days = (kit.get("timing") or {}).get("follow_up_days") or []
    out = []
    for k in ORDER:
        c = MSG[k]["channel"]
        if (c == "text" and not ch.get("text")) or (c == "email" and not ch.get("email")) or (c == "voice" and not ch.get("voicemail")):
            continue
        if k.startswith("follow_up_") and int(k[-1]) > len(days):
            continue
        if k == "close_out" and not days:
            continue
        out.append(k)
    return out


def problems(kit):
    fix, look = [], []
    b, msgs = kit.get("business") or {}, kit.get("messages") or {}
    for k, what in (("name", "the business's name"), ("phone", "the number customers call"), ("hours", "opening hours, as the owner says them"),
                    ("reply_promise", "when a person will reply (for example \"within one working hour\")")):
        if not str(b.get(k, "")).strip():
            fix.append(f"business.{k} is empty: {what}")
    if b.get("booking_url") and not re.fullmatch(r"https://\S+\.\S+", str(b["booking_url"])):
        fix.append("business.booking_url is a full https:// link, or left empty")
    names = [n.lower() for n in (str(b.get("name", "")).strip(), str(b.get("short_name", "")).strip()) if n]
    ch = kit.get("channels") or {}
    if not any(ch.get(c) for c in ("text", "email", "voicemail")):
        fix.append("channels: at least one of text, email or voicemail is true")
    tx = kit.get("texting") or {}
    if ch.get("text"):
        if tx.get("rules_checked") is not True:
            fix.append("texting.rules_checked is not true. Before any text is sent, the owner confirms the texting rules for their country and phone provider "
                       "(in the US that includes registering the number for business texting). This tool cannot check that for them")
        if not str(tx.get("how_people_agreed", "")).strip():
            fix.append("texting.how_people_agreed is empty: say in a sentence why this person can be texted (for example \"they called us\" or \"they gave their mobile on the form and ticked the box\")")
    st = kit.get("standard") or {}
    for k, what in (("who_replies", "who replies to a new enquiry"), ("during_hours", "how fast during opening hours"), ("after_hours", "what happens to an enquiry that arrives when closed")):
        if not str(st.get(k, "")).strip():
            fix.append(f"standard.{k} is empty: {what}. A message that promises a reply nobody owns is worse than no message")
    t = kit.get("timing") or {}
    days = t.get("follow_up_days")
    if not isinstance(days, list) or len(days) > 3 or not all(isinstance(d, int) and not isinstance(d, bool) and 1 <= d <= 14 for d in days) or days != sorted(set(days)):
        fix.append("timing.follow_up_days is up to three whole days in rising order, none past day 14 (for example [1, 3, 7]). After that the request is closed, not chased")
        days = []
    secs = t.get("missed_call_seconds")
    if isinstance(secs, bool) or not isinstance(secs, int) or not 10 <= secs <= 900:
        fix.append("timing.missed_call_seconds is a whole number from 10 to 900")
    elif secs > 120:
        look.append(f"the missed-call text goes after {secs} seconds. Within a minute or two is the usual aim: a caller who gets no answer tries the next business")
    need = wanted(kit)
    for k in ORDER:
        v, m = msgs.get(k), MSG[k]
        if k not in need:
            if isinstance(v, str) and v.strip():
                look.append(f"{k} is written but will not be used with the channels and follow-up days chosen")
            continue
        if not isinstance(v, str) or not v.strip():
            fix.append(f"{k} is empty ({m['label']}: {m['when']})")
            continue
        v = v.strip()
        if len(v) > m["max"]:
            fix.append(f"{k} is {len(v)} characters; the most is {m['max']}")
        if LEFTOVER.search(v):
            fix.append(f"{k} still has a blank or a tag in it ({LEFTOVER.search(v).group(0)}). These messages are sent as written: no name tags, no brackets")
        if DASH.search(v):
            fix.append(f"{k} has an em or en dash. Use a comma, a period or 'to'")
        if PROMISE.search(v):
            fix.append(f"{k} makes a promise it cannot keep ({PROMISE.search(v).group(0)})")
        links = LINK.findall(v)
        if len(links) > 1 or (links and (not b.get("booking_url") or links[0].rstrip(".,;)") != b["booking_url"])):
            fix.append(f"{k} carries a link that is not the business's own booking link. One link at most, and only business.booking_url")
        if m["channel"] == "text":
            if names and not any(n in v.lower() for n in names):
                fix.append(f"{k} does not say who it is from. A text from an unknown number that does not name the business reads as spam")
            if len(v) > 160:
                look.append(f"{k} is {len(v)} characters, so it sends as two texts. Under 160 is one")
            if ADVERT.search(v):
                fix.append(f"{k} reads as an advert ({ADVERT.search(v).group(0)}). These are replies to someone who reached out, not marketing; an offer here breaks texting rules in most places")
            if m["first_contact"] and not OPT_OUT.search(v):
                fix.append(f"{k} is the first text this person gets, so it says how to stop them (for example \"Reply STOP to opt out\")")
        if m["channel"] == "voice":
            words = len(v.split())
            if words > 90:
                fix.append(f"{k} is {words} words, over half a minute aloud. Callers hang up: keep it under 75")
            elif words > 75:
                look.append(f"{k} is {words} words. Under 75 is about half a minute")
            if names and not any(n in v.lower() for n in names):
                fix.append(f"{k} does not say the business's name")
    if b.get("regulated"):
        look.append("this business is marked regulated (health, legal, financial). Keep every message free of anything about the person's reason for calling, and have the owner check their own profession's rules")
    if "close_out" in need and isinstance(msgs.get("close_out"), str) and re.search(r"\blast chance\b|\bfinal notice\b|\burgent\b", msgs["close_out"], re.I):
        fix.append("close_out uses pressure (last chance, final notice, urgent). The closing message closes the request and leaves the door open")
    return fix, look


def cmd_check(a):
    fix, look = problems(load(a.file))
    for x in fix:
        print("FIX   " + x)
    for x in look:
        print("LOOK  " + x)
    print(f"\n{len(fix)} to fix, {len(look)} to look at." + ("" if fix else " Ready for: lead_kit.py sheet " + str(a.file)))
    sys.exit(1 if fix else 0)


def gate(kit, path):
    fix, _ = problems(kit)
    if fix:
        for x in fix:
            print("FIX   " + x)
        sys.exit(f"{len(fix)} thing(s) to fix first. Run: lead_kit.py check {path}")


def cmd_values(a):
    kit = load(a.file)
    gate(kit, a.file)
    need = wanted(kit)
    vals = {"br_nml_" + k: kit["messages"][k].strip() for k in need}
    vals["br_nml_version"] = SPEC["version"]
    out = Path(a.file).resolve().parent / "ghl"
    out.mkdir(exist_ok=True)
    (out / "custom_values.json").write_text(json.dumps({"snapshot_version": SPEC["version"], "complete": True, "values": vals}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"file": str(out / "custom_values.json"), "values": len(vals), "list": str(LIST),
                      "next": f"Show the member the plan first: ghl_push.py plan {out} --list {LIST}   (ghl_push.py is in buildroom-autopilot/scripts). Push only on their yes.",
                      "note": "These are the words only. Loading them into GoHighLevel sends nothing: a workflow or the Missed Call Text Back setting has to use them, and the owner switches that on after testing."}, indent=1))


def cmd_catalog(a):
    print(json.dumps({"version": SPEC["version"], "messages": [{"id": k, "label": m["label"], "channel": m["channel"], "when": m["when"], "max_characters": m["max"],
                                                              "first_text_to_this_person": m["first_contact"], "ghl_value": m["key"]} for k, m in MSG.items()]}, indent=1))


# ---------------------------------------------------------------- the sheet
E = lambda s: html.escape(str(s if s is not None else ""), quote=True)
CSS = """
:root{--bg:#fff;--panel:#f4f6f9;--line:#dde2ea;--ink:#10131c;--mute:#566074;--a:__ACCENT__;--on:__ON__;--ok:#0f8a55;--bad:#c2303a}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}body{margin:0;background:var(--bg);color:var(--ink);font:18px/1.55 system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}
.bar{height:6px;background:var(--a)}.wrap{max-width:980px;margin:0 auto;padding:0 clamp(16px,4vw,36px) 80px}
header{padding:38px 0 8px}.k{color:var(--mute);font-size:13px;letter-spacing:.1em;text-transform:uppercase}h1{font-size:clamp(34px,6.5vw,58px);line-height:1.03;letter-spacing:-.02em;margin:8px 0 6px}
.sub{font-size:clamp(20px,3vw,26px);color:var(--a);font-weight:700;margin:0}.meta{color:var(--mute);font-size:14px;margin-top:10px}
section{margin:50px 0 0}h2{font-size:22px;letter-spacing:-.01em;border-bottom:2px solid var(--a);padding-bottom:8px;margin:0 0 8px}.lede{font-size:clamp(20px,3vw,26px);line-height:1.25;font-weight:700;margin:0 0 20px}
.promise{background:var(--a);color:var(--on);border-radius:16px;padding:clamp(22px,4vw,36px)}.promise b{display:block;font-size:clamp(26px,4.6vw,42px);line-height:1.1;letter-spacing:-.02em}.promise span{display:block;margin-top:10px;font-size:18px;opacity:.92}
.line{display:grid;grid-template-columns:repeat(auto-fit,minmax(118px,1fr));gap:0;position:relative}.stop{padding:18px 14px 0 0;border-top:6px solid var(--a);position:relative}
.stop::before{content:"";position:absolute;top:-13px;left:0;width:20px;height:20px;border-radius:50%;background:var(--a);border:4px solid var(--bg)}.stop.end{border-top-color:var(--line)}.stop.end::before{background:var(--mute)}
.stop b{display:block;font-size:26px;line-height:1.05;letter-spacing:-.01em}.stop span{display:block;color:var(--mute);font-size:15px;line-height:1.35;margin-top:4px}
.msgs{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:22px}.card{border:1px solid var(--line);border-radius:16px;padding:18px;background:var(--panel);display:flex;flex-direction:column}
.card h3{margin:0 0 2px;font-size:18px}.card .when{color:var(--mute);font-size:14.5px;margin:0 0 14px;line-height:1.35}
.phone{background:#fff;border:1px solid var(--line);border-radius:22px;padding:14px 12px 16px;margin-bottom:12px}.from{text-align:center;color:var(--mute);font-size:12.5px;margin-bottom:10px}
.bubble{background:#e9e9eb;color:#111;border-radius:18px 18px 18px 4px;padding:10px 14px;font-size:16px;line-height:1.38;max-width:92%;white-space:pre-wrap;overflow-wrap:anywhere}
.mail{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin-bottom:12px;font-size:16px;white-space:pre-wrap;overflow-wrap:anywhere}.mail b{display:block;border-bottom:1px solid var(--line);padding-bottom:8px;margin-bottom:10px}
.voice{background:#fff;border-left:5px solid var(--a);border-radius:0 10px 10px 0;padding:14px 16px;margin-bottom:12px;font-size:17px;line-height:1.5;font-style:italic;overflow-wrap:anywhere}
.foot{margin-top:auto;display:flex;justify-content:space-between;align-items:center;gap:10px;color:var(--mute);font-size:13.5px}button{font:inherit;font-size:14.5px;font-weight:600;border:2px solid var(--ink);background:#fff;color:var(--ink);border-radius:8px;padding:7px 14px;cursor:pointer}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}.box{border:1px solid var(--line);border-radius:14px;padding:18px 20px;background:var(--panel)}.box b{display:block;font-size:14px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);margin-bottom:4px}
.box p{margin:0;font-size:19px;line-height:1.35;font-weight:600}ol,ul{margin:0;padding-left:24px}li{margin:0 0 9px}.steps{counter-reset:s;list-style:none;padding:0}.steps li{counter-increment:s;display:grid;grid-template-columns:44px 1fr;gap:0 12px;margin:0 0 14px}
.steps li::before{content:counter(s);font-weight:800;font-size:22px;color:var(--on);background:var(--a);width:40px;height:40px;border-radius:50%;display:grid;place-items:center}
.tick{list-style:none;padding:0}.tick li{display:grid;grid-template-columns:26px 1fr;gap:0 10px}.tick li::before{content:"";width:20px;height:20px;border:2px solid var(--ink);border-radius:5px;margin-top:4px}
.note{border-left:4px solid var(--a);background:var(--panel);padding:14px 18px;border-radius:0 10px 10px 0;margin:16px 0 0}.small{color:var(--mute);font-size:14.5px}code{background:var(--panel);border:1px solid var(--line);border-radius:5px;padding:1px 6px;font-size:.88em}
.end{color:var(--mute);font-size:13.5px;margin-top:56px;border-top:1px solid var(--line);padding-top:16px}
@media print{.card,.box,.stop{break-inside:avoid}button{display:none}}
"""


def on_color(hex6):
    r, g, b = (int(hex6[i:i + 2], 16) / 255 for i in (1, 3, 5))
    lin = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return "#0b0b10" if 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b) > 0.4 else "#ffffff"


def plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def render(kit):
    b, msgs, st, t, tx = kit["business"], kit["messages"], kit.get("standard") or {}, kit.get("timing") or {}, kit.get("texting") or {}
    pb = kit.get("prepared_by") or {}
    accent = pb.get("accent") if re.fullmatch(r"#[0-9a-fA-F]{6}", str(pb.get("accent", ""))) else "#12379b"
    need, days, secs = wanted(kit), t.get("follow_up_days") or [], t.get("missed_call_seconds", 60)
    P = [f'<div class="bar"></div><div class="wrap"><header><div class="k">Never miss a lead</div><h1>{E(b["name"])}</h1><p class="sub">Every caller and every enquiry gets an answer.</p>'
         f'<div class="meta">{E(kit.get("made", ""))}' + (f' · Prepared by {E(pb["name"])}' if pb.get("name") else "") + "</div></header>"]
    P.append(f'<section><div class="promise"><b>A person replies {E(b["reply_promise"])}.</b><span>Open {E(b["hours"])}. Until a person replies, these messages make sure nobody is left wondering.</span></div></section>')
    # the timeline
    stops = []
    if "missed_call_text" in need:
        stops.append((f"{secs} seconds" if secs < 120 else f"{round(secs / 60)} minutes", "A missed call gets a text", False))
    if "web_form_text" in need or "web_form_email_body" in need:
        stops.append(("Straight away", "A web enquiry gets a reply", False))
    for i, d in enumerate(days, 1):
        if f"follow_up_{i}" in need:
            stops.append((f"Day {d}", "A nudge, if there has been no reply", False))
    if "close_out" in need:
        stops.append((f"Day {days[-1] + 3}" if days else "Then", "The request is closed, politely", True))
    P.append('<section><h2>What happens, and when</h2><p class="lede">From the first missed call to the last message.</p><div class="line">'
             + "".join(f'<div class="stop{" end" if end else ""}"><b>{E(w)}</b><span>{E(what)}</span></div>' for w, what, end in stops) + "</div></section>")
    # the messages
    P.append('<section><h2>The messages</h2><p class="lede">Exactly as your customer will see or hear them.</p><div class="msgs">')
    i = 0
    for k in need:
        if k == "web_form_email_subject":
            continue
        m, v = MSG[k], msgs[k].strip()
        i += 1
        copy = f'<button type="button" data-copy="m{i}">Copy</button>'
        if m["channel"] == "text":
            body = f'<div class="phone"><div class="from">{E(b["name"])} · {E(b["phone"])}</div><div class="bubble" id="m{i}">{E(v)}</div></div>'
            foot = f'<span>{len(v)} characters · {"one text" if len(v) <= 160 else "two texts"}</span>'
        elif m["channel"] == "email":
            body = f'<div class="mail"><b>{E(msgs.get("web_form_email_subject", "").strip())}</b><span id="m{i}">{E(v)}</span></div>'
            foot = "<span>Email</span>"
        else:
            body = f'<div class="voice" id="m{i}">{E(v)}</div>'
            foot = f'<span>{plural(len(v.split()), "word")} · about {max(5, round(len(v.split()) / 2.5 / 5) * 5)} seconds aloud</span>'
        P.append(f'<div class="card"><h3>{E(m["label"])}</h3><p class="when">{E(m["when"])}</p>{body}<div class="foot">{foot}{copy}</div></div>')
    P.append("</div></section>")
    # the standard
    P.append('<section><h2>Who replies, and by when</h2><p class="lede">A message only buys time. This is the promise behind it.</p><div class="two">'
             + "".join(f'<div class="box"><b>{E(lab)}</b><p>{E(st.get(k, ""))}</p></div>' for k, lab in (("who_replies", "Who replies"), ("during_hours", "During opening hours"), ("after_hours", "When closed"), ("if_they_are_away", "If that person is away")) if str(st.get(k, "")).strip())
             + "</div></section>")
    # setup
    P.append('<section><h2>Setting it up</h2><p class="lede">Nothing sends until you switch it on.</p><ol class="steps">'
             "<li><div><b>Record the voicemail greeting.</b> Read it from this page in your own voice.</div></li>"
             + ("<li><div><b>Turn on the missed-call text.</b> In GoHighLevel: Settings, Business Profile, Missed Call Text Back. Paste the missed-call text. "
                "In another phone system, look for \"missed call text back\" or \"auto reply to missed calls\".</div></li>" if "missed_call_text" in need else "")
             + ("<li><div><b>Set the after-hours reply.</b> Use your phone system's business-hours setting so the after-hours text goes out only when you are closed.</div></li>" if "after_hours_text" in need else "")
             + ("<li><div><b>Connect the website form.</b> Send the email and the text when the form is submitted. In GoHighLevel this is a workflow that starts on Form Submitted.</div></li>" if ("web_form_text" in need or "web_form_email_body" in need) else "")
             + (f"<li><div><b>Add the follow-ups.</b> One workflow: wait, check whether they replied, send the next message. Days {E(', '.join(map(str, days)))}, then the closing message. It stops the moment they reply.</div></li>" if days else "")
             + "<li><div><b>Leave everything off until it is tested.</b> Then switch on one piece at a time.</div></li></ol>"
             '<p class="small">Menu names are GoHighLevel\'s as last seen and may have moved. If your messages were loaded into GoHighLevel, each one is a custom value whose name starts with <code>br_nml_</code>.</p></section>')
    # test
    P.append('<section><h2>Test it before a customer does</h2><ul class="tick">'
             "<li>Call the business from a different phone and let it ring out. Did the voicemail greeting play?</li>"
             + (f"<li>Did the missed-call text arrive within about {E(secs)} seconds, from the right number?</li>" if "missed_call_text" in need else "")
             + ("<li>Call again outside opening hours. Did the after-hours text arrive instead?</li>" if "after_hours_text" in need else "")
             + ("<li>Fill in the website form with your own details. Did the email and the text arrive?</li>" if ("web_form_text" in need or "web_form_email_body" in need) else "")
             + ("<li>Reply STOP to a text. Did the messages stop?</li>" if kit.get("channels", {}).get("text") else "")
             + ("<li>Reply to a follow-up. Did the remaining follow-ups stop?</li>" if days else "")
             + "<li>Does the person named above know these messages are going out, and what they promise?</li></ul></section>")
    if kit.get("channels", {}).get("text"):
        P.append('<section><h2>Before any text is sent</h2><div class="note"><p style="margin:0 0 8px"><b>Why these people can be texted:</b> ' + E(tx.get("how_people_agreed", "")) + "</p>"
                 '<p style="margin:0">Texting rules differ by country and by phone provider, and they change. The owner has confirmed they checked the rules that apply to them. '
                 "These messages are replies to people who reached out; they are not marketing and must not be used as marketing. This page is not legal advice.</p></div></section>")
    P.append('<div class="end">' + (f'Prepared by {E(pb["name"])}. ' if pb.get("name") else "") + "These messages promise a reply. They do not promise an outcome, and nobody can promise how many calls they will save.</div></div>")
    js = ("<script>document.addEventListener('click',async e=>{const b=e.target.closest('button[data-copy]');if(!b)return;const t=document.getElementById(b.dataset.copy).textContent;"
          "try{await navigator.clipboard.writeText(t);b.textContent='Copied';}catch(x){const r=document.createRange();r.selectNodeContents(document.getElementById(b.dataset.copy));"
          "const s=getSelection();s.removeAllRanges();s.addRange(r);b.textContent='Selected: press copy';}setTimeout(()=>b.textContent='Copy',1800);});</script>")
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">'
            f'<title>{E(b["name"])}: Never Miss a Lead</title><style>{CSS.replace("__ACCENT__", accent).replace("__ON__", on_color(accent))}</style></head><body>' + "".join(P) + js + "</body></html>")


def cmd_sheet(a):
    kit = load(a.file)
    gate(kit, a.file)
    out = Path(a.file).resolve().parent / "Never_Miss_a_Lead.html"
    out.write_text(render(kit), encoding="utf-8")
    print(json.dumps({"page": str(out), "messages": len([k for k in wanted(kit) if k != "web_form_email_subject"]),
                      "note": "Open it with the owner. Nothing has been sent or switched on: they set it up from the page and run its test list with their own phone first."}, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new"); p.add_argument("--folder", default="LeadKit"); p.add_argument("--name", required=True); p.add_argument("--phone", required=True)
    p.add_argument("--country", default=""); p.set_defaults(fn=cmd_new)
    for name, fn in (("check", cmd_check), ("sheet", cmd_sheet), ("values", cmd_values)):
        p = sub.add_parser(name); p.add_argument("file"); p.set_defaults(fn=fn)
    p = sub.add_parser("catalog"); p.set_defaults(fn=cmd_catalog)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
