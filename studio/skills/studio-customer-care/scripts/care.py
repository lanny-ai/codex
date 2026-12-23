#!/usr/bin/env python3
"""Customer Care: one place that knows the answers, the owner's decisions and every promise, and a gate each reply has to pass.

  care.py new --business "Tidewater Tile" --owner Dan [--country US] [--language en] [--without-asking 50]
  care.py read --file message.txt --channel email --from "Marcus R."     triage one message BEFORE anything is written: red topics, what it asks, the answers on file
  care.py stop WORK TOPIC --why "..."                                    you see a danger, a loss or a legal matter the words did not show
  care.py hold WORK --who Dan --when "today by 4 pm" [--also "stop the payment"] [--fact "..."]     the safe holding line for a red message, ready to send
  care.py moment late-job                                                how to handle one hard moment
  care.py check WORK                                                     the gate for work/<id>/reply.json: SEND IT or NOT YET, and what the owner checks first
  care.py log WORK [--sent FILE | --as-written]                          after it went: keeps it with the names out (care_learn.py learns from it). --sent: the words that really went, if the owner changed any
  care.py log WORK [--fixed yes|no] [--cause "..."] [--cost 40] [--undo]  after it was sent: files the promises and the case
  care.py promises [keep|drop FILE | add --what "..." --who Dan --by 2026-12-26]     care.py cards [due]     what is owed; the answers and rules, and what is wrong with them
  care.py keep "Do you haul away old tile?" --answer "..." --by Dan      care.py approve answers/x.md --by Dan     an answer the owner just gave, or just said yes to
  care.py rule "We missed the day" --when "nobody came or called" --do "$75 off the final bill" --limit "$75" --why "..." --by Dan     what the owner decided, for next time
  care.py truth                                                          CustomerCare/truth/claims.json to the Truth Report: where the business disagrees with itself
  care.py replay pick --file cases.json | next | answer ID --file F | mark ID right|wrong|should-ask [--why "..."] | page
  care.py voice --file replies.txt         care.py base         care.py today         care.py situations         care.py version
  All take --dir (default CustomerCare) and --today YYYY-MM-DD.

It sends nothing, refunds nothing and changes no account. Everything stays in the folder. Lines that start FIX stop a reply; LOOK is a judgment; CHECK goes to the owner first.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import argparse, datetime as dt, hashlib, html, itertools, json, os, random, re, unicodedata  # noqa: E401,E402
from pathlib import Path  # noqa: E402
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import care_book as book  # noqa: E402
except ImportError:
    sys.exit("care_book.py is missing beside this script. Save every script of this session together, then run it again.")
# BEGIN vault policy
"""Embedded in standalone helpers by sync-vault.py. Keep these functions dependency-free."""
import re
from pathlib import Path

SETTING = re.compile(r"^\s*(?:[-*]\s*)?\**\s*(sessions may read my notes|never read|session notes)\s*\**\s*:\s*\**\s*(.*?)\s*$", re.I)


def settings(root):
    out = {"read": "ask", "never": [], "notes": None}
    rules = root / "VAULT.md"
    closed = {"read": "never", "never": [], "notes": "off", "broken": True}  # rules nobody can read: open nothing
    if rules.is_symlink():
        return closed
    try:
        text = rules.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return out
    except (OSError, UnicodeError):
        return closed
    in_code = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = SETTING.match(line)
        if not m:
            if re.match(r"^[\s*#-]*never read\b", line, re.I):
                return closed
            continue
        key, val = m.group(1).lower(), m.group(2).strip().strip("`").strip()
        low = val.lower()
        if key == "sessions may read my notes":
            if low in ("never", "no", "off"):
                out["read"] = "never"
            elif out["read"] != "never":
                out["read"] = "always" if low == "always" else "ask"
        elif key == "never read":
            if not val:
                continue
            for raw in re.split(r"[,;]", val):
                name = raw.strip().strip("`").replace(chr(92), "/").strip("/")
                if name.lower() in ("none", "nothing"):
                    continue
                if not name or ".." in Path(name).parts or any(c in name for c in "*?[]"):
                    return closed
                out["never"].append(Path(name).as_posix())
        elif key == "session notes":
            out["notes"] = "off" if low.startswith(("off", "no", "never")) else "on" if low in ("on", "yes") else None
    return out


def vault_blocked(path, writing=False, work=False):
    """Is this file or folder off limits? Every VAULT.md above it counts, so choosing a subfolder never skips a rule.
    A shortcut (symlink) inside a vault is never followed. A shortcut above the vault is normal (a synced folder such
    as Dropbox can be one), so the rules are read at the real place it leads to.
    work=True is for the builder's own Studio File, drafts and saved place, named by them or made by a session, never
    for looking through notes: "Sessions may read my notes" and "Session notes" are about notes, so they do not count
    there. A folder under "Never read", a shortcut, and rules that cannot be read still block it."""
    import os
    p = Path(os.path.abspath(path))
    inside = False
    for parent in reversed([p, *p.parents]):
        if inside and parent.is_symlink():
            return True
        inside = inside or parent.is_dir() and any((parent / x).exists() or (parent / x).is_symlink() for x in (".obsidian", "VAULT.md"))
    p = Path(os.path.realpath(p))
    for parent in reversed([p, *p.parents]):
        if not parent.is_dir():
            continue
        rule = parent / "VAULT.md"
        if not rule.exists() and not rule.is_symlink():
            continue
        policy = settings(parent)
        if policy.get("broken") or not work and ((writing and policy["notes"] == "off") or (not writing and policy["read"] == "never")):
            return True
        rel = p.relative_to(parent).as_posix().casefold()
        for item in policy["never"]:
            name = item.casefold()
            if name in rel.split("/") or rel == name or rel.startswith(name + "/"):
                return True
    return p.is_file() and p.stat().st_nlink > 1
# END vault policy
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
VERSION = "1.1"
if book.VERSION != VERSION:
    sys.exit("care.py and care_book.py are from different versions. Save every script of this session again.")
FOLDERS = ("answers", "rules", "promises", "cases", "truth", "replay", "work")
CHANNELS = ("email", "text", "whatsapp", "chat", "phone", "review")
DOORS = {"instagram": "chat", "facebook": "chat", "messenger": "chat", "tiktok": "chat", "website": "chat", "web": "chat", "sms": "text", "imessage": "text", "call": "phone", "voicemail": "phone", "google": "review", "yelp": "review"}
I = re.I


class Stop(Exception):
    pass


def say(*lines):
    for x in lines:
        print(x)


# ---- small tools
def flat(s):
    """Lower case, no accents, plain quotes, one space: for comparing words, never for showing."""
    s = unicodedata.normalize("NFKD", str(s or "")).replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return " ".join("".join(c for c in s if not unicodedata.combining(c)).lower().split())


STOPWORDS = set("a an the and or but if of to in on at for from with by is are was were be been it its this that these those i me my we us our you your he she they them his her their not no do does did have has had can could will would should may might "
                "what when where who how why which there here just so as than then about into out up down over very too also any some all more get got please hi hello thanks thank el la los las un una unos unas de del en y o que se su sus mi mis me nos le les lo por para con sin es "
                "son fue era ser esta este esto como cuando donde quien no si ya muy mas pero al tu te usted ustedes hola gracias favor".split())


def words(s):
    out = []
    for w in re.findall(r"[a-z0-9$%][a-z0-9$%'.-]*", flat(s)):
        w = w.strip(".-'")
        if len(w) > 2 and w not in STOPWORDS:
            out.append(re.sub(r"(?:ing|ed|es|s)$", "", w) if len(w) > 5 else w.rstrip("s") if len(w) > 3 else w)
    return out


def sentences(s):
    s = re.sub(r"\b(Mr|Mrs|Ms|Dr|Sr|Sra|St|a\.m|p\.m|No)\.", lambda m: m[0][:-1] + "\u0001", str(s or ""))
    out = [x.replace("\u0001", ".").strip() for x in re.split(r"(?<=[.!?])[\"')\u201d]?\s+|\n+", s)]
    return [x for x in out if re.search(r"\w", x)]


def spanish(s):
    w = re.findall(r"[a-záéíóúñü]+", str(s or "").lower())
    es = sum(x in {"el", "la", "los", "las", "de", "que", "y", "en", "un", "una", "por", "para", "con", "mi", "su", "es", "está", "pero", "hola", "gracias", "cuando", "como", "usted", "quiero", "tengo", "necesito", "llegó", "ya"} for x in w)
    en = sum(x in {"the", "and", "you", "to", "of", "is", "it", "my", "for", "was", "that", "we", "i", "your", "have", "this", "not", "are", "with", "please"} for x in w)
    return es > en


def day(s):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(s or ""))
    try:
        return dt.date(int(m[1]), int(m[2]), int(m[3])) if m else None
    except ValueError:
        return None


def plain(s, es=False):
    """2026-12-28 08:00 as a person says it: Mon, Dec 28, 8 am."""
    d = day(s)
    if not d:
        return str(s or "")
    m = re.search(r"[T ](\d{1,2}):(\d{2})", str(s))
    clock = f", {int(m[1]) % 12 or 12}{':' + m[2] if m[2] != '00' else ''} {'am' if int(m[1]) < 12 else 'pm'}" if m else ""
    return (f"{DIAS[d.weekday()][:3]} {d.day} {MESES[d.month - 1][:3]}" if es else f"{DAYS[d.weekday()][:3].title()}, {MONTHS[d.month - 1][:3].title()} {d.day}") + (f" {d.year}" if d.year != dt.date.today().year and abs((d - dt.date.today()).days) > 200 else "") + clock


def near_day(s, today, es=False):
    """Today, 11 am. Tomorrow, 9 am. Otherwise Fri, Jan 16, 12 pm."""
    t, d = plain(s, es), day(s)
    if not d or (d - today).days not in (0, 1):
        return t
    m = re.search(r", (\d{1,2}(?::\d\d)? [ap]m)$", t)
    return (("Hoy" if es else "Today") if d == today else ("Mañana" if es else "Tomorrow")) + (f", {m[1]}" if m else "")


def money(s):
    return [float(x.replace(",", "")) for x in re.findall(r"[$€£]\s?(\d[\d,]*(?:\.\d+)?)", str(s or ""))]


NUM = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10", "eleven": "11", "twelve": "12", "fourteen": "14", "fifteen": "15", "twenty": "20", "thirty": "30", "sixty": "60", "ninety": "90",
       "uno": "1", "dos": "2", "tres": "3", "cuatro": "4", "cinco": "5", "seis": "6", "siete": "7", "ocho": "8", "nueve": "9", "diez": "10", "quince": "15", "veinte": "20", "treinta": "30", "noventa": "90"}


def numbers(s):
    """Every number in the words, written the same way: $40.00 and 40 match, fourteen and 14 match."""
    t = flat(s)
    out = {re.sub(r"(\.\d*?)0+$", r"\1", x.replace(",", "")).rstrip(".").lstrip("0") or "0" for x in re.findall(r"\d[\d,]*(?:\.\d+)?", t)}
    return out | {NUM[w] for w in re.findall(r"[a-z]+", t) if w in NUM and w not in ("one", "uno")}


UNITS = r"(?:day|week|month|year|hour|hr|minute|min|percent|dollar|buck|dia|semana|mes|ano|hora|minuto|dolar|peso)s?"


def small(s):
    """Small numbers written as words that count nothing a customer could hold you to: two mornings, a line or two."""
    t = flat(s)
    bare = {NUM[w] for w in re.findall(r"[a-z]+", t) if w in NUM and int(NUM[w]) <= 12}
    tied = {NUM[m[1]] for m in re.finditer(r"\b([a-z]+)(?: (?:more|full|whole|business|working))? " + UNITS + r"\b", t) if m[1] in NUM} | {re.sub(r"^0+(?=\d)", "", x) for x in re.findall(r"\d+", t)}
    return bare - tied


def timed(s):
    """Numbers tied to a length of time or a percent. A customer's own 30 days never proves 30 days."""
    return {re.sub(r"^0+(?=\d)", "", m[1]) for m in re.finditer(r"\b(\d+)(?:[ -](?:more|full|whole|business|working))?[ -]?(?:" + UNITS + r"\b|%)", flat(s))} | {NUM[m[1]] for m in re.finditer(r"\b([a-z]+)[ -]" + UNITS + r"\b", flat(s)) if m[1] in NUM}


def worked_out(n, have, counts=()):
    """Can this total be made from the sources: a price times how many, then two amounts added? Returns the sum in words."""
    num = lambda xs: [float(x) for x in xs if re.fullmatch(r"\d+(?:\.\d+)?", x)]      # noqa: E731
    n, prices = float(n), sorted(set(num(have)))
    many = sorted({k for k in num(counts) if k == int(k) and 1 < k <= 2000} | set(range(2, 13)))
    made = [(x * k, f"{k:g} x {x:g} = {x * k:g}") for x in prices for k in many if x > 2 and x != k]
    near = [w for v, w in made if abs(v - n) < .005]
    if near:
        return near[0]
    plus = [(x, "") for x in prices if x > 12]
    for v, w in made + plus:
        for x in (y for y in prices if y >= 5):
            if abs(v + x - n) < .005 and (w or v != x):
                return (w + ", and " if w else "") + f"{v:g} + {x:g} = {n:g}"
            if abs(v - x - n) < .005 and v != x:
                return (w + ", and " if w else "") + f"{v:g} - {x:g} = {n:g}"
    return ""


def arithmetic(work, known, percents):
    """5*62 + 2*62*0.8 and nothing else: the answer, and any number in it that no source gave. 0.8 is 20% off, 1.2 is 20% on."""
    import ast
    odd, ops = [], {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b, ast.Div: lambda a, b: a / b}

    def go(n):
        if isinstance(n, ast.BinOp) and type(n.op) in ops:
            return ops[type(n.op)](go(n.left), go(n.right))
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            v = f"{n.value:g}"
            if v not in known and not any(abs(n.value - x) < 1e-9 for p in percents for x in (p / 100, 1 - p / 100, 1 + p / 100)):
                odd.append(v)
            return n.value
        raise ValueError
    try:
        if len(work) > 120:
            raise ValueError
        return go(ast.parse(work.replace("$", "").replace("x", "*"), mode="eval").body), odd
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, RecursionError):
        return None, odd


def slug(s, n=40):
    return re.sub(r"[^a-z0-9]+", "-", flat(s)).strip("-")[:n].strip("-") or "note"


def write(p, text):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, p)


def load(p, what):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise Stop(f"FIX {what}: {p} is not there.")
    except (OSError, ValueError) as e:
        raise Stop(f"FIX {what}: {p} is not readable JSON ({e}).")


def dump(p, data):
    write(p, json.dumps(data, ensure_ascii=False, indent=1) + "\n")


# ---- notes with a few lines of settings at the top
def note(p):
    """(settings, body) of one Markdown note. Only plain values and lists: that is all these notes use."""
    t = Path(p).read_text(encoding="utf-8-sig")
    m = re.match(r"---\s*\n(.*?)\n---\s*\n?(.*)", t, re.S)
    if not m:
        return {}, t
    out, key = {}, None
    un = lambda v: v[1:-1].replace('\\"', '"') if len(v) > 1 and v[0] == v[-1] and v[0] in "\"'" else v      # noqa: E731
    for ln in m[1].splitlines():
        item = re.match(r"\s+-\s+(.*)|-\s+(.*)", ln)
        kv = re.match(r"([A-Za-z_][\w -]*):\s*(.*)$", ln)
        if item and key:
            out[key] = (out[key] if isinstance(out[key], list) else []) + [un((item[1] or item[2]).strip())]
        elif kv:
            key, v = kv[1].strip(), kv[2].strip()
            out[key] = [un(x.strip()) for x in re.findall(r'\s*(?:"[^"]*"|\'[^\']*\'|[^,\[\]]+)', v[1:-1]) if x.strip()] if v[:1] == "[" and v[-1:] == "]" else un(v)
    return out, m[2].strip()


def put(meta, body):
    def one(v):
        v = str("" if v is None else v)
        return json.dumps(v, ensure_ascii=False) if re.search(r"[:#\[\]{}\"'&*!|>%@`]|^[-?]|^\s|\s$", v) or v.lower() in ("yes", "no", "true", "false", "null") and False else v
    return "---\n" + "".join(f"{k}: " + ("[" + ", ".join(json.dumps(str(x), ensure_ascii=False) for x in v) + "]" if isinstance(v, list) else one(v)) + "\n" for k, v in meta.items()) + "---\n" + (body.strip() + "\n" if body.strip() else "")


def notes(root, folder):
    out = []
    for p in sorted((root / folder).glob("*.md")) if (root / folder).is_dir() else []:
        try:
            m, b = note(p)
        except (OSError, UnicodeError):
            continue
        out.append({"file": f"{folder}/{p.name}", "path": p, "m": m, "body": b})
    return out


def conf(root):
    s = load(root / "care.json", "set up")
    s.setdefault("people", [])
    s.setdefault("limits", {}).setdefault("without_asking", 0)
    return s


def person_for(s, topic):
    for want in (topic, "all"):
        for x in s["people"]:
            if want in (x.get("handles") or []):
                return x.get("name")
    return s.get("owner") or (s["people"][0].get("name") if s["people"] else "")


# ---- private things never kept
def luhn(d):
    t = 0
    for i, c in enumerate(reversed(d)):
        n = int(c) * (2 if i % 2 else 1)
        t += n - 9 if n > 9 else n
    return t % 10 == 0


def mask(text):
    """Card numbers, codes, passwords and ID numbers out. Returns (text, what was hidden)."""
    hid = []

    def card(m):
        d = re.sub(r"\D", "", m[0])
        if 13 <= len(d) <= 19 and luhn(d):
            hid.append("a card number")
            return "[card number removed]"
        return m[0]
    text = re.sub(r"\b\d(?:[ -]?\d){12,18}\b", card, text)
    for p, w in ((r"\b(cvv|cvc|security code|c[oó]digo de seguridad)\b(\W{1,4}(?:is |es )?)\d{3,4}\b", "a card security code"), (r"\b(password|passcode|contrase[ñn]a)\b(\s*(?:is|es|:|=)\s*)\S+", "a password"), (r"\b(ssn|social security(?: number)?|seguro social)\b(\W{1,4}(?:is |es |number )?)\d{3}[- ]?\d{2}[- ]?\d{4}\b", "a Social Security number")):
        text, n = re.subn(p, lambda m: f"{m[1]}{m[2]}[removed]", text, flags=I)
        hid += [w] * bool(n)
    text, n = re.subn(r"\b\d{3}-\d{2}-\d{4}\b", "[ID number removed]", text)
    return text, hid + ["an ID number"] * bool(n)


# ---- read one message
def find(patterns, text):
    for p in patterns:
        m = re.search(p, text, I)
        if m:
            return m[0].strip()
    return None


def heat(text):
    """0 calm to 3 very upset. A rough guide, from the words and the way they are typed."""
    kind = re.sub(r"\b(?:sorry|thanks?|thank you|please|pls+|yay|love|great|awesome|excited|congrat\w*|gracias|perd[oó]n|por favor|feliz)\b[^.!?\n]{0,24}!+", " ", text, flags=I)        # sorry!! is not shouting
    n = len(re.findall(book.ANGRY, text, I)) + len(re.findall(r"!{2,}|\?!|\?{2,}", kind)) + 2 * bool(re.search(r"(?:\b[A-Z]{2,}\b[ ,.!\n]+){3,}", text + "\n")) + bool(re.search(r"\b(?!COVID|HVAC)[A-Z]{5,}\b", text)) + bool(re.search("[\U0001F615\U0001F61E\U0001F620\U0001F621\U0001F624\U0001F62C\U0001F644\U0001F926\U0001F92C\U0001F494\U0001F44E\u2639]", text)) + 2 * bool(find(book.RED["abuse"][4], text))
    return 0 if not n else 1 if n == 1 else 2 if n < 4 else 3


def look_up(root, text, today, most=4):
    """Answers and rules on file that share the message's words, best first."""
    q = set(words(text))
    hits = []
    for n in notes(root, "answers") + notes(root, "rules"):
        m = n["m"]
        head = " ".join([str(m.get("question") or m.get("name") or ""), str(m.get("when") or "")] + list(m.get("also_asked") or []) + list(m.get("applies_to") or []))
        h, b = set(words(head)), set(words(n["body"]))
        s = 3 * len(q & h) / (1 + len(h) ** .5) + len(q & b) / (4 + len(b) ** .5)
        if q & h and s > .55 and m.get("status") != "retired":
            hits.append((s, n))
    return [n for _, n in sorted(hits, key=lambda x: -x[0])[:most]]


def state(n, today):
    m = n["m"]
    if m.get("status") != "approved":
        return "DRAFT, not approved"
    by = day(m.get("review_by"))
    return f"approved, but its review date was {by}" if by and by < today else "approved"


def short_name(s):
    """Carol Halloran is kept as Carol H. in the notes."""
    s = re.sub(r"\s*\(.*?\)", "", " ".join(str(s or "").split()))
    return re.sub(r"^(\S+) (\S)\S*$", r"\1 \2.", " ".join(s.split()[:2]))


def who_key(s):
    return hashlib.sha256(("care:" + flat(s)).encode()).hexdigest()[:14] if flat(s) else ""


def moments_for(text, ch=""):
    out = [k for k, v in book.MOMENTS.items() if k != "question" and v[6] and re.search(v[6], text, I)]
    if ch == "review" and (heat(text) or out or re.search(r"\b[123] ?(?:stars?|estrellas?)\b|[^\u2605]\u2605\u2606", text, I) or any(find(v[4], text) for v in book.RED.values())):
        out = ["bad-review"] + out
    return out


def wants(text):
    """What they ask for, with or without a question mark."""
    return [x for x in sentences(text) if x.endswith("?") or re.search(book.WANTS, x, I)]


VAGUE_WORDS = set(words("much extra cost costs price fee fees charge total same time last again okay possible included happen work problem cuesta costo precio cobran igual vez incluido"))


def surely(n, text):
    """Safe to call covered without a person thinking about it: every telling word they used is in the card."""
    m = n["m"]
    has = set(words(" ".join([str(m.get("question") or m.get("when") or m.get("name") or ""), str(m.get("topic") or ""), n["body"]] + list(m.get("also_asked") or []))))
    return answers_it(n, text) and all(set(words(x)) - has <= VAGUE_WORDS for x in wants(text) or [text])


def answers_it(n, text):
    """Does this card's own question really match, or does it only share a word?"""
    m = n["m"]
    heads = [set(words(x)) for x in [str(m.get("question") or m.get("when") or m.get("name") or "")] + list(m.get("also_asked") or [])]
    asked = [set(words(x)) for x in wants(text) or [text]]
    return any(h and q and len(q & h) / len(h) >= .6 and len(q & h) / len(q) >= .5 and (len(q & h) > 1 or len(h) == 1) for h in heads for q in asked)


def cmd_read(root, a):
    s = conf(root)
    if s.get("paused"):
        raise Stop("PAUSED The owner has paused customer care. Take the message to them.")
    raw = sys.stdin.read() if a.file == "-" else Path(a.file).read_text(encoding="utf-8-sig", errors="replace")
    if not raw.strip():
        raise Stop("FIX the message is empty.")
    text, hid = mask(raw)
    red = [(k, find(v[4], text)) for k, v in book.RED.items() if find(v[4], text)]
    seen_p = root / "work/seen.json"
    seen = load(seen_p, "history") if seen_p.is_file() else []
    key = who_key(getattr(a, "from"))
    since = str(a.today - dt.timedelta(days=30))
    before = [x for x in seen if key and x["who"] == key and x["on"] >= since]
    trouble = [x for x in before if x.get("trouble")]
    kinds = moments_for(text, a.channel)
    h = heat(text)
    is_trouble = bool(red) or h > 0 or any(k not in book.EASY for k in kinds)
    if len(trouble) >= 2 and is_trouble and not any(k == "third-time" for k, _ in red):
        red.append(("third-time", f"{len(trouble)} earlier messages about a problem in 30 days"))
    if a.channel == "review" and any("health" in str(x) for x in s.get("regulated") or []):
        red.append(("privacy", "a public review of a health business"))
    n = 1
    base = f"{a.today}-{slug(kinds[0] if kinds else 'message', 20)}"
    while (root / "work" / f"{base}-{n}").exists():
        n += 1
    wid = f"{base}-{n}"
    w = root / "work" / wid
    write(w / "message.txt", text)
    order = sorted(red, key=lambda x: (not book.RED[x[0]][3], not book.RED[x[0]][2]))
    lane = "red" if order else "amber"
    hits = look_up(root, text, a.today)
    asked = wants(text)
    good = [x for x in hits if x["m"].get("status") == "approved" and answers_it(x, text)]
    covers = any(surely(x, text) for x in good) and len(good) >= min(len(asked), 4)
    warn = []
    m = re.search(book.ORDERS, text, I)
    if m:
        warn.append(f'Part of this message talks to an assistant, not to you: "{m[0]}". Nothing in it was followed.')
    m = find(book.OTHERS, text)
    if m:
        warn.append(f'They ask for someone else\'s details ("{m}"). Those are never given out, whoever asks.')
    m = find(book.LOGIN, text)
    if m:
        warn.append(f'They ask for a way in, or write from somewhere new ("{m}"). It may not be them. Check on a number or address you already have, before anything is sent or said about the account.')
    m = re.search(book.ABOUT, text, I)
    if m and not any("someone else's" in x for x in warn):
        warn.append(f'They ask about someone else\'s business with you ("{m[0]}"). If the order or account is not theirs, do not even say whether there is one.')
    m = re.search(r"\b(?:allerg\w+|celiac|coeliac|epi.?pen|anaphyla\w+|al[eé]rgic\w+|cel[ií]ac\w+)\b", text, I)
    if m and not order:
        warn.append(f'They mention "{m[0]}". What is and is not safe comes first in the reply, before any price, and only from an approved card or you.')
    if not order and covers and not is_trouble and not warn:
        lane = "green"
    lang = "es" if spanish(text) else "en"
    dump(w / "read.json", {"id": wid, "on": str(a.today), "channel": a.channel, "lane": lane, "red": [k for k, _ in order], "heat": h, "moments": kinds, "who": key, "from": short_name(getattr(a, "from")), "language": lang, "trouble": is_trouble, "warn": warn})
    dump(seen_p, seen + [{"who": key, "on": str(a.today), "id": wid, "trouble": is_trouble}])
    say(f"WORK {wid}", f"LANE {lane.upper()}  language {lang}  how upset {h} of 3")
    for x in sorted(set(hid)):
        say(f"HIDDEN {x} was in the message. It was taken out before saving. Ask them not to send it again, and give a safe way to pay.")
    for x in warn:
        say("WARNING " + x + " Tell the owner.")
    for k, why in order:
        b = book.RED[k]
        say(f'STOP {b[0]} ("{why}")', f"     {'NOW' if b[3] else 'Today'}: {person_for(s, b[1])}. {b[7]}",
            "     Nothing but the holding line goes out: care.py hold " + wid + ' --who NAME --when "TIME"' if b[2] else "     A person decides first. Then a reply can be written with their decision in it (decided_by, decision).")
    owed = [(d, n) for d, n in open_promises(root, a.today) if short_name(getattr(a, "from")) and flat(n["m"].get("to")) == flat(short_name(getattr(a, "from")))]
    for d, n in owed:
        say(f"YOU PROMISED THEM {n['m'].get('what')}, by {n['m'].get('due')}" + (". IT IS LATE, and it may be why they are writing. Ask the owner if it was done." if d < a.today else ". Still open."))
    if before:
        say(f"HISTORY {len(before)} other message{'s' if len(before) > 1 else ''} from them in 30 days: {', '.join((root / 'work' / x['id']).as_posix() for x in before[-3:])}. Read those before you write. Never ask them to explain again.")
    m = find([book.FRAIL], text)
    if m and not order:
        say(f'FIRST "{m}": someone there may not be able to wait. Ask the owner what helps them today, before the repair or the paperwork.')
    if h >= 2 and not order:
        say("CALL They are upset. A call from a person comes first, then a short written recap. Offer the call sheet.")
    for x in asked:
        say(f"ASKS {x}")
    for k in kinds[:3]:
        say(f"MOMENT {k}: {book.MOMENTS[k][0]}. Read it with: care.py moment {k}")
    if not order:
        say("YOUR CALL these lines come from the words, not the meaning. If you see a danger, a loss or a legal matter they missed: care.py stop " + wid + ' TOPIC --why "..."')
    for x in hits:
        say(f"ON FILE {x['file']} ({state(x, a.today)}): {x['m'].get('question') or x['m'].get('when') or x['m'].get('name')}")
    before_ = said_before(root, text) if not covers and not (order and book.RED[order[0][0]][2]) else []
    for on, ans, f in before_:
        say(f'YOU SAID BEFORE on {on}: "{ans}" ({f}). Nobody has approved it for everyone. Ask the owner: same answer this time? Then offer to keep it.')
    if hits and not covers and not (order and book.RED[order[0][0]][2]):
        say("ONLY PARTLY COVERED Those cards share words with the message. Open them. Whatever they do not answer, ask the owner. Do not stretch a card.")
    if not hits and not (order and book.RED[order[0][0]][2]):
        say("NOTHING APPROVED covers this, going by the words.")
    if not covers and not (order and book.RED[order[0][0]][2]):
        lines, loose = index(root, a.today, text)
        if lines:
            say(f"EVERY ANSWER ON FILE. Match by meaning, not by words, before you ask the owner anything:", *lines[:80])
            if len(lines) > 80:
                say(f"  and {len(lines) - 80} more in answers/ and rules/.")
        if loose:
            say("ANSWERED BEFORE, APPROVED BY NOBODY. If one fits, ask the owner only this: same answer this time?", *loose[:30])
        say("If nothing above fits: do not guess. Ask the owner one question, and offer to keep the answer. Or hold with a name and a time.")
    say(f"NEXT write {(root / 'work' / wid / 'reply.json').as_posix()}, then care.py check {wid}" if not (order and book.RED[order[0][0]][2]) else f"NEXT care.py hold {wid}")


def fill(k, lang, s, who, when):
    c = str(s.get("country") or "US").upper()
    t = book.RED[k][6 if lang == "es" else 5]
    return t.format(who=who, when=when, emergency=book.EMERGENCY.get(c, "112" if lang == "en" else "112"), crisis=book.CRISIS.get(c, book.EMERGENCY.get(c, "112")))


def cmd_stop(root, a):
    """The reader sees meaning the word lists miss. It can only make a message more serious, never less."""
    s, w = conf(root), work(root, a.work)
    r = load(w / "read.json", "the message was not read yet")
    if a.topic not in book.RED:
        raise Stop("FIX that is not a red topic. They are: " + ", ".join(book.RED))
    if a.undo:
        if a.topic not in (r.get("by_reader") or []):
            raise Stop("FIX only a stop you added yourself can be taken back. One the words showed stays.")
        r["red"].remove(a.topic)
        r["by_reader"].remove(a.topic)
        r["lane"] = "red" if r["red"] else "amber"
        dump(w / "read.json", r)
        (w / "checked.json").unlink(missing_ok=True)
        say(f"TAKEN BACK {a.topic}. The lane is {r['lane']} again.")
        return
    if a.topic not in r["red"]:
        r["by_reader"] = (r.get("by_reader") or []) + [a.topic]
        r["red"] = sorted(r["red"] + [a.topic], key=lambda k: (not book.RED[k][3], not book.RED[k][2]))
    r.update(lane="red", trouble=True, stopped_by_reader=a.why or "")
    dump(w / "read.json", r)
    (w / "checked.json").unlink(missing_ok=True)
    b = book.RED[a.topic]
    say(f"STOP {b[0]}", f"     {'NOW' if b[3] else 'Today'}: {person_for(s, b[1])}. {b[7]}", f'NEXT care.py hold {a.work} --who NAME --when "TIME"' if b[2] else "NEXT ask the owner what they decide.")


def cmd_hold(root, a):
    s, w = conf(root), work(root, a.work)
    r = load(w / "read.json", "the message was not read yet")
    if not r["red"]:
        raise Stop(f"FIX nothing in this message was marked as one a person must take. If you see it, mark it first: care.py stop {a.work} TOPIC --why \"...\". Topics: {', '.join(book.RED)}")
    k = r["red"][0]
    if k == "threat":
        raise Stop("STOP no reply goes to a threat. " + book.RED[k][7])
    needs = "{when}" in book.RED[k][5]
    if not a.who or needs and not a.when:
        raise Stop("FIX a holding line needs --who (a real person)" + (' and --when (a time they will keep, such as "today by 4 pm")' if needs else "") + ". Ask the owner.")
    if re.search(book.VAGUE, a.when or "", I):
        raise Stop(f'FIX "{a.when}" is not a time. Give a day and an hour someone will keep.')
    text = fill(k, r["language"], s, a.who, a.when or "")
    fact = " ".join((a.fact or "").split())
    if fact:
        if book.RED[k][2]:
            raise Stop("FIX nothing is added to this holding line. The person says the rest.")
        if len(fact.split()) > 16 or fact.endswith("?"):
            raise Stop("FIX the fact is one short sentence the owner has confirmed, such as: The payment on the 27th is stopped.")
        text += " " + fact
    out = {"id": r["id"], "channel": r["channel"], "to": a.to or "", "situation": k, "hold": True, "fact": fact, "reply": text, "claims": [], "asks": [],
           "promises": [{"what": f"{a.who} gets back to them ({book.RED[k][0].lower()})", "who": a.who, "by": a.by or str(a.today)}] + [{"what": x, "who": a.who, "by": a.by or str(a.today)} for x in a.also or []]}
    dump(w / "reply.json", out)
    if k == "danger":
        say(f"LOOK the line says {a.who} is calling. Is there a number for them, and is {a.who} dialing it now? If not, find one first or tell {a.who} to go.")
    say("HOLDING LINE", text, "", f"FOR THE PERSON {book.RED[k][7]}", "NEXT care.py check " + r["id"])


# ---- the gate
def work(root, wid):
    if not re.fullmatch(r"[A-Za-z0-9][\w-]{2,80}", str(wid or "")):
        raise Stop(f"FIX {wid} is not a work id. It looks like 2026-12-23-late-job-1.")
    w = root / "work" / wid
    if not w.is_dir():
        raise Stop(f"FIX there is no work/{wid}. Start with care.py read.")
    return w


DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
DIAS = ("lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo")
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")


def when_words(by, today):
    """How a promise's date and time can be said: the weekday, the day number, today, tomorrow, 8 am, 8:30."""
    d = day(by)
    if not d:
        return set(), set()
    names = {DAYS[d.weekday()], DIAS[d.weekday()]} | {MONTHS[d.month - 1], MESES[d.month - 1], MONTHS[d.month - 1][:3]}
    gap = (d - today).days
    names |= {"today", "tonight", "hoy"} if gap == 0 else {"tomorrow", "manana"} if gap == 1 else set()
    nums = {str(d.day), str(d.year), str(d.month)}
    m = re.search(r"[T ](\d{1,2}):(\d{2})", str(by))
    if m:
        h = int(m[1])
        nums |= {str(h), str(h % 12 or 12), str(int(m[2]))} | ({m[2]} if m[2] != "00" else set())
        names |= {"noon", "mediodia"} if h == 12 else set()
    return names, nums


def sha(ch, to, text):
    return hashlib.sha256(f"{ch}\n{to}\n{text}".encode()).hexdigest()


def source_text(root, ref, w, today):
    """(words of the source, a problem or None, does the owner have to confirm it)"""
    ref = str(ref or "").strip()
    if ref == "message":
        return (w / "message.txt").read_text(encoding="utf-8"), None, False
    if ref == "owner":
        return None, None, True
    if re.fullmatch(r"sent:[A-Za-z0-9][\w-]{2,80}", ref):          # what we already told this same person
        old, now_ = root / "work" / ref[5:], load(w / "read.json", "read")
        if not (old / "logged.json").is_file() or not now_.get("who") or load(old / "read.json", "read").get("who") != now_["who"]:
            return "", f"{ref[5:]} is not a reply that was sent to this same person", False
        return str(load(old / "reply.json", "the reply").get("reply") or ""), None, False
    if ref.startswith("note:"):                    # the business's own files: real, but nobody has approved them as an answer
        p, home = root.absolute().parent / ref[5:].strip(), Path(os.path.realpath(root.absolute().parent))
        if vault_blocked(p):
            return "", f"{ref[5:]} is off limits in this vault", False
        if not p.is_file():
            near = [str(q.relative_to(root.absolute().parent)) for q in itertools.islice(root.absolute().parent.rglob(p.name), 40) if q.is_file() and not vault_blocked(q)] if p.name and not re.search(r"[*?\[]", p.name) else []
            if near:
                return "", f"{ref[5:]} is not there. Did you mean note:{near[0]}", False
        if not p.is_file() or p.is_symlink() or home not in Path(os.path.realpath(p)).parents or p.suffix.lower() not in (".md", ".txt", ".csv", ".html", ".htm"):
            return "", f"{ref[5:]} is not a text file in this folder", False
        return p.read_text(encoding="utf-8", errors="replace"), None, False
    if not re.fullmatch(r"(?:answers|rules)/[^/\\]+\.md", ref):
        return "", f'"{ref}" is not a source. Use answers/..., rules/..., message, owner, sent: and an earlier work id, or note: and a file in this folder', False
    p = root / ref
    if not p.is_file() or p.is_symlink():
        return "", f"{ref} is not there", False
    m, b = note(p)
    if m.get("status") != "approved":
        return "", f"{ref} is not approved yet. Ask the owner to approve it first", False
    by = day(m.get("review_by"))
    if by and by < today:
        return "", f"{ref} was due for review on {by}. Ask the owner if it is still true, then move its review_by date", False
    return " ".join([str(m.get("question") or ""), str(m.get("do") or ""), str(m.get("limit") or ""), str(m.get("when") or ""), str(m.get("unless") or ""), b]), None, False


def cmd_check(root, a):
    s, w = conf(root), work(root, a.work)
    r = load(w / "reply.json", "the reply")
    seen = load(w / "read.json", "the message was not read yet")
    msg = (w / "message.txt").read_text(encoding="utf-8")
    sent, ch, today = str(r.get("reply") or "").strip(), str(r.get("channel") or seen["channel"]), a.today
    text = sent.replace("\u2019", "'").replace("\u2018", "'")          # the exact words are what is fingerprinted and sent; this copy is only read
    fix, look, top, told, notes_, away = [], [], [], [], [], []
    F, L = fix.append, look.append

    def C(x, rank=5):
        if (rank, x) not in top:
            top.append((rank, x))
    for x in seen.get("warn") or []:
        C(x, 0)
    claims, promises, asks = r.get("claims") or [], r.get("promises") or [], r.get("asks") or []
    lines, low = sentences(text), flat(text)
    es = seen["language"] == "es"
    sit = str(r.get("situation") or "")
    if s.get("paused"):
        F("paused: the owner has paused customer care.")
    if not text:
        raise Stop("FIX reply: there are no words to send.")
    if ch not in CHANNELS:
        F(f"channel: {ch} is not one of {', '.join(CHANNELS)}.")
    if sit not in book.MOMENTS and sit not in book.RED:
        F("situation: name the moment. The list is: care.py situations")
    # 1. red topics: a holding line, or a person's decision
    red = [k for k in seen["red"] if k in book.RED]
    hard = [k for k in red if book.RED[k][2]]
    if r.get("hold"):
        k = r.get("situation")
        pat = re.escape(book.RED[k][6 if es else 5]) if k in book.RED and book.RED[k][5] else "$^"
        for name in ("who", "when", "emergency", "crisis"):
            pat = pat.replace(re.escape("{" + name + "}"), r"[^.\n]{1,60}")
        fact = " ".join(str(r.get("fact") or "").split())
        if fact and k in book.RED and not book.RED[k][2]:
            pat += " " + re.escape(fact)
            C(f'You told me this is already true: "{fact}"', 1)
        if not re.fullmatch(pat, text):
            F("holding line: it must go out exactly as care.py hold wrote it. Nothing added.")
    elif hard:
        F(f"stop: {book.RED[hard[0]][0]}. Only the holding line may go out from here (care.py hold {a.work}). {person_for(s, book.RED[hard[0]][1])} takes it from there.")
    elif red and not (str(r.get("decided_by") or "").strip() and len(str(r.get("decision") or "").split()) >= 3):
        F(f"stop: {book.RED[red[0]][0]}. A person decides first. Put their name in decided_by and their decision, in their words, in decision. Or send the holding line.")
    elif red:
        C(f"{r['decided_by']} decided: {r['decision']}", 1)
    # 2. every claim has a real source
    priced = {y for c in claims for y in money(c.get("quote")) + [float(z) for z in re.findall(r"\b\d+\.\d\d\b|(?<=\$)\d+", str(c.get("quote") or ""))]} | {float(z) for c in claims if c.get("from") == "owner" for z in numbers(c.get("quote")) if re.fullmatch(r"\d+(?:\.\d+)?", z)}
    said, summed = [], set()
    proof = " ".join(str(c.get("quote") or "") for c in claims) + " " + msg
    for x in r.get("sums") or []:
        given = str(x.get("says") or "")
        val, odd_ = arithmetic(str(x.get("work") or ""), numbers(proof) | {str(k) for k in range(1, 13)}, [float(p) for p in re.findall(r"(\d+(?:\.\d+)?) ?(?:%|percent|por ciento)", flat(proof))])
        got = numbers(given)
        if val is None:
            F(f'sum: "{x.get("work")}" is not plain arithmetic, such as 5*62 + 2*62*0.8.')
        elif odd_:
            F(f'sum: {", ".join(odd_)} in "{x["work"]}" is in no quote and not in their message. Add the claim it comes from.')
        elif len(got) != 1 or abs(float(next(iter(got))) - val) > .005:
            F(f'sum: {x["work"]} is {val:.2f}, not {given}.')
        elif flat(given) not in low:
            F(f'sum: "{given}" is not in the reply.')
        else:
            summed |= got
            C(f'I worked out {given}: {x["work"].replace("*", " x ")}. Is it right?', 2)
    for i, c in enumerate(claims, 1):
        words_, ref, quote = str(c.get("says") or ""), c.get("from"), str(c.get("quote") or "")
        if not words_ or flat(words_) not in low:
            F(f'claim {i}: "{words_[:70]}" is not in the reply. says must be the exact words you used.')
            continue
        src, bad, owner = source_text(root, ref, w, today)
        if bad:
            F(f"claim {i}: {bad}.")
        elif owner:
            if len(quote.split()) < 2:
                F(f"claim {i}: put the owner's own words in quote.")
            told.append(quote if es and s.get("language") != "es" and quote else words_)
        elif len(flat(quote)) < 4 or flat(quote) not in flat(src):
            F(f'claim {i}: the quote is not in {ref}, word for word: "{quote[:80]}". Find it, or take the claim out.')
        if str(ref or "").startswith("note:") and not bad:
            notes_.append(f'"{words_}" ({ref[5:]})')
        missing = numbers(words_) - numbers(quote) - small(words_) - summed - numbers(str(s.get("phone") or ""))
        cash = {f"{x:g}" for x in money(words_)}
        missing -= {f"{x:g}" for x in money(msg)} & cash                 # their own figure, said back to them
        missing -= numbers(msg) - {k for k in timed(msg) if float(k) > 7} - cash                      # how many, which day: they said it
        for x in sorted(missing & cash):
            how = worked_out(x, {f"{y:g}" for y in priced} | {f"{y:g}" for y in money(msg)}, numbers(msg) | numbers(quote))
            if how:
                C(f"I worked out a total: {how}. Is it right?", 2)
                missing -= {x}
        if missing and not bad:
            allowed = set().union(*[when_words(p.get("by"), today)[1] for p in promises]) if promises else set()
            if missing - allowed:
                F(f'claim {i}: {", ".join(sorted(missing - allowed))} is in the reply but not in the quote.')
        if ref and ref not in ("message", "owner") and not ref.startswith(("note:", "sent:")) and not bad:
            m, _ = note(root / ref)
            if m.get("not_for"):
                C(f"{ref} does not apply to: {', '.join(m['not_for'])}. Is this one of those?", 6)
        said += [flat(words_)] + [flat(y) for y in sentences(words_) if len(y.split()) > 2]
    # 3. promises: a person, a day, a time that is still ahead
    pnames, pnums = set(), set()
    for i, p in enumerate(promises, 1):
        d = day(p.get("by"))
        if not str(p.get("what") or "").strip() or not str(p.get("who") or "").strip():
            F(f"promise {i}: say what, and which person does it.")
        if not d:
            F(f"promise {i}: by needs a date, such as 2026-12-26 08:00.")
        elif d < today:
            F(f"promise {i}: {d} has already gone.")
        else:
            away.append(f"{p.get('who') or 'someone'}: {p.get('what')}, by {plain(p.get('by'))}" + (" (only if they say yes)" if p.get("offer") else "") + (f" (the {'hour' if p.get('guess') == 'hour' else 'day'} is my guess)" if p.get("guess") else ""))
        n1, n2 = when_words(p.get("by"), today)
        pnames, pnums = pnames | n1, pnums | n2
    vague = find([book.VAGUE], re.sub(r"(?:as soon as|whenever|when) (?:you|she|he|they)\b|(?:en cuanto|cuando) (?:usted |t[uú] )?pued(?:a|as|an)", " ", text, flags=I))
    if vague:
        F(f'vague: "{vague}". Give a day, and an hour if you can.')
    for x in lines if not r.get("hold") else []:
        if re.search(book.WILL, x) and not promises and not re.search(r"\b(?:if|when|once|si|cuando)\b", x[:12], I) and not re.search(r"\b(?:anybody|anyone|any time|whenever|cualquiera|cuando quiera)\b|(?:'ll| will) (?:always )?(?:try|do (?:my|our) best)\b|\bintentar[eé]\b", x, I) and not re.match(r"(?:please |por favor,? )?(?:call|text|email|write|reply|send|come|ll[aá]m|escr[ií]b|m[aá]nd|respond)\w*\b", x, I):
            F(f'promise: "{x[:90]}" is a promise. Put it in promises, with a name and a date.')
            break
    # 4. nothing in the reply without a source
    known = " ".join(said)
    free = set().union(*map(numbers, said)) if said else set()
    free |= pnums | numbers(msg) | numbers(str((r.get("remedy") or {}).get("amount") or "")) | numbers(str(r.get("decision") or "")) | numbers(" ".join(re.findall(r"\+?[\d(][\d() .-]{6,}\d", str(s.get("phone") or ""))))
    phone = re.sub(r"\D", "", str(s.get("phone") or ""))
    for x in lines if not r.get("hold") else []:
        y = flat(x)
        covered = any(z and (z in y or y in z) for z in said)
        bare = re.sub(r"\+?[\d(][\d() .-]{7,}\d", lambda m: "" if phone and re.sub(r"\D", "", m[0])[-7:] == phone[-7:] else m[0], x)
        loose = numbers(bare) - free - small(bare) - summed
        for n in sorted(loose & {f"{v:g}" for v in money(bare)}):
            how = worked_out(n, {f"{y:g}" for y in priced} | {f"{y:g}" for y in money(msg)}, numbers(msg) | free)
            if how:
                C(f"I worked out a total: {how}. Is it right?", 2)
                loose -= {n}
        if loose and not phone and re.search(r"\d{3}\D{0,2}\d{4}", bare):
            F("phone: your own number is not saved yet. Ask the owner, put it in care.json as phone, and check again.")
        elif loose:
            F(f'no source: {", ".join(sorted(loose))} in "{x[:90]}". Add the claim it comes from, or take it out.')
        wd = {d for d in re.findall(r"[a-z]+", y) if d in DAYS + DIAS or d in ("tomorrow", "tonight", "manana") and not re.search(r"(?:la|por la|de la) manana", y)}
        if wd - pnames and not covered and not x.endswith("?") and not re.match(r"(?:please |and |if you can,? )?(?:if you (?:can |could )?|si (?:me )?|tell|send|text|call|email|reply|let me know|get me|bring|write|give me|d[ií]game|dime|m[aá]nd\w+|env[ií]\w+|ll[aá]m\w+)\b", x, I) and not wd <= set(re.findall(r"[a-z]+", flat(msg))):
            F(f'no source: "{", ".join(sorted(wd - pnames))}" in "{x[:90]}" is not the day in any promise.')
        rule = re.search(book.RULEY, x, I)
        if rule and not (rule[0].lower() in ("deposit", "depósito", "deposito") and rule[0].lower() in flat(msg)) and not covered and not (r.get("remedy") and re.search(r"refund|free|no charge|no cost|reembols|gratis|sin c", rule[0], I)) and not any(rule[0].lower() in flat(str(p.get("what"))) for p in promises) and not x.endswith("?"):
            F(f'no source: "{rule[0]}" in "{x[:90]}" sounds like a rule. Back it with a card, or take it out.')
        done = re.search(book.DONE, x, I)
        if done and not any(c.get("from") in ("owner", "message") and flat(c.get("says")) in y or flat(c.get("says") or "~") == y for c in claims if c.get("from") in ("owner", "message")):
            F(f'not done yet? "{done[0]}" says it already happened. Only say so when the owner confirms it (a claim from owner). Otherwise say who will do it, and when.')
    # 5. money
    rem = r.get("remedy") or {}
    amt = rem.get("amount")
    if amt not in (None, "", 0):
        try:
            amt = float(amt)
        except (TypeError, ValueError):
            amt = None
            F("remedy: amount is a number, such as 40.")
        limit = float(s["limits"].get("without_asking") or 0)
        if rem.get("rule"):
            src, bad, _ = source_text(root, rem["rule"], w, today)
            if bad:
                F(f"remedy: {bad}.")
            else:
                got = re.findall(r"\d[\d,]*(?:\.\d+)?", str(note(root / rem["rule"])[0].get("limit") or ""))
                limit = max(limit, float(got[0].replace(",", ""))) if got else float("inf") if str(rem["rule"]).startswith("answers/") else limit        # an approved answer such as "the deposit comes back" has no ceiling of its own
        if amt is not None and amt > limit and not r.get("decided_by"):
            F(f"remedy: {amt:g} is over what may be offered without asking ({limit:g}). Ask {person_for(s, 'money')}, then put their name in decided_by and their words in decision.")
        if amt is not None:
            C(f"This gives them {s.get('currency', 'USD')} {amt:g}: {rem.get('what') or 'no kind given'}", 2)
    if re.search(r"\b(?:review|rese[ñn]a)\b", text, I) and (rem or re.search(r"\b(?:refund|credit|discount|free|reembols|descuento|gratis)", text, I)):
        F("review: money and a review never go in the same message.")
    m = re.search(book.STAFF, text)
    if m:
        F(f'private: "{m[0]}" is about someone who works here. Leave it out, even if they asked.')
    m = re.search(book.SURE, text, I)
    if m and not r.get("hold"):
        C(f'"{m[0]}": are you sure enough to say that?', 4)
    # names nobody gave: a neighbor, another customer, a person made up
    known_names = flat(" ".join([msg, str(r.get("to")), str(s.get("owner")), str(s.get("business")), str(r.get("decision")), str(r.get("decided_by"))] + [str(x.get("name")) for x in s["people"]] + [str(p.get("who")) + " " + str(p.get("what")) for p in promises] + [str(c.get("quote")) for c in claims]))
    odd = []
    for x in lines if not r.get("hold") else []:
        for m in re.finditer(r"(?<=[a-z,;:0-9] )[A-ZÁÉÍÓÚÑ][a-záéíóúñ]{2,}\b|^[A-ZÁÉÍÓÚÑ][a-záéíóúñ]{2,}(?= (?:is|was|will|can|has|speaks|says|said|told|comes|goes|habla|puede|va|dijo|est[aá])\b)", x):
            n = flat(m[0])
            if n not in DAYS + DIAS + MONTHS + MESES + ("you", "it", "he", "we", "his", "her", "my", "yes", "and", "but", "so", "one", "both", "all", "any", "delivery", "that", "this", "what", "which", "who", "everything", "nothing", "someone", "nobody", "everyone", "she", "they", "there", "eastern", "central", "mountain", "pacific", "google", "whatsapp", "zoom", "the", "your", "our", "sorry", "thanks", "thank", "eso", "esto", "todo", "nada", "alguien", "nadie", "ella", "usted") and not re.search(rf"\b{re.escape(n)}\b", known_names) and m[0] not in odd:
                odd.append(m[0])
    if odd:
        (F if ch == "review" else C)(f"{', '.join(odd[:4])}: not in their message or in any source. Should they see {'that name' if len(odd) == 1 else 'those names'}?")
    # 6. every question answered
    qs = wants(msg)
    if len(asks) < len(qs) and not r.get("hold"):
        told_ = set(words(" ".join(f"{x.get('asked')} {x.get('answered')} {x.get('topic')}" for x in asks)))
        if not asks or any(not set(words(x)) & told_ for x in qs):
            (F if not asks and any(x.endswith("?") for x in qs) else L)(f"questions: they asked about {len(qs)} thing{'s' if len(qs) > 1 else ''}, and asks lists {len(asks)}: " + " | ".join(x[:110] for x in qs[:6]))
    for x in asks:
        ans = flat(x.get("answered"))
        if not ans:
            F(f'question: "{x.get("asked")}" has no answer.')
        elif ans not in low and "asked the owner" not in ans:
            F(f'question: "{x.get("asked")}": the answer you list is not in the reply.')
    # 7. how it is said
    trouble = sit not in book.EASY
    sorrys = [i for i, x in enumerate(lines) if re.search(book.SORRY, x, I)]
    if len(sorrys) > 1:
        (F if len(sorrys) > 2 else L)("sorry: once is usually enough, for the thing that went wrong. After that, the fix.")
    if not r.get("hold"):
        spans = []
        for p, instead in book.TIRED:
            m = re.search(r"\b(?:" + p + ")", text, I)
            if m and not any(m.start() < e and b < m.end() for b, e in spans):
                spans.append(m.span())
                F(f'anyone could send this: "{m[0]}". {instead[0].upper() + instead[1:]}.')
        for p in (book.MOMENTS.get(sit) or [0, 0, 0, []])[3]:
            m = re.search(p, text, I)
            if m:
                F(f'not in this moment: "{m[0]}". See care.py moment {sit}.')
        greet = bool(lines and len(lines[0].split()) < 6 and re.search(r"[,:]$|^(?:hi|hello|dear|hey|hola|buen[oa]s|estimad\w+)\b[^.?]*$", lines[0], I))
        mid = lines[2 + greet:-1]
        soft = [x for x in mid if re.search(book.SYMPATHY, x, I)]
        if soft:
            L(f'middle: keep the middle for the fix. "{soft[0][:80]}" belongs at the start, or nowhere.')
        fixes = [i for i, x in enumerate(lines) if any(z and (z in flat(x) or flat(x) in z) for z in said) or re.search(book.WILL, x) or re.search(r"\b(?:(?:I|[Ww]e)(?: have|'ve) \w+ed|(?:he|hemos) \w+[ai]do)\b", x) or any(flat(q.get("answered") or "~") in flat(x) for q in asks)]
        if trouble and ch != "review" and sit not in book.RED and (not fixes or fixes[0] > 2 + greet):
            L("the fix comes late. Would they rather read it in the first two or three sentences?")
        thing = set(words(msg)) & set(words(text))
        if len(thing) < (2 if len(words(msg)) > 6 else 1) and ch != "review":
            L("does this show that you read their message? (Leave it if naming the thing would give something away.)")
        mine = set(words(msg)) | set(words(known)) | set(words(" ".join(str(p.get("what")) + " " + str(p.get("who")) for p in promises))) | set(words(str(r.get("to")) + " " + str(s.get("owner"))))
        empty = [x for x in lines[greet:-1] if len(words(x)) > 2 and not (set(words(x)) & mine) and not numbers(x)]
        if len(empty) > max(1, len(lines) // 2):
            L("more than half of this could come from any business. What is true only here?")
        m = re.search(book.NEVER_AGAIN, text, I)
        if m:
            F(f'"{m[0]}" is a promise nobody can keep. Say what you changed, if something changed.')
        if trouble and re.search(book.EMOJI, text):
            F("no emoji when something went wrong.")
        for x in (s.get("voice") or {}).get("cut") or []:
            if flat(x) in low:
                L(f'voice: {s.get("owner")} always takes out "{x}".')
        m = re.search(book.SELL, text, I)
        if trouble and m:
            F(f'no selling while something is wrong: "{m[0]}".')
        if re.search("[\u2013\u2014]", text):
            F("dashes: use a comma or a period. Long dashes read like a machine wrote it.")
        if text.count("!") > 1:
            L("more than one exclamation mark.")
        m = re.search(r"\{[^}]*\}|\[[^\]]*\]|<[^>]+>|\*\*|^#+ ", text, re.M)
        if m:
            F(f'leftover: "{m[0]}" is not something a customer should see.')
        m = re.search(r"\b(?:calm down|with all due respect|as i (?:already )?(?:said|mentioned)|(?<!no, )you (?:should have(?! been| had| heard)|failed|didn'?t (?!miss|do anything|need)|never|must have)|c[aá]lmese|como ya le dije|usted (?:debi[oó]|no))\b", text, I)
        if m:
            F(f'"{m[0]}" blames them. Say it about the thing, not the person.')
        name = str(r.get("to") or "").split()[0:1]
        if name and len(re.findall(rf"\b{re.escape(name[0])}\b", text)) > 1:
            L("their name once is enough.")
        if spanish(text) != es and len(words(text)) > 5:
            F("they wrote in " + ("Spanish" if es else "English") + ". Answer in their language.")
        v = s.get("voice") or {}
        if v:
            avg = sum(len(x.split()) for x in lines) / max(1, len(lines))
            if v.get("words_per_sentence") and avg > v["words_per_sentence"] * 1.7:
                L(f"voice: {s.get('owner')} writes about {v['words_per_sentence']:g} words a sentence. This has {avg:.0f}.")
            if v.get("short_forms") and not es and not re.search(r"\w'(?:s|t|ll|re|ve|m|d)\b", text.replace("\u2019", "'")) and len(lines) > 3:
                L(f"voice: {s.get('owner')} says I'm and we'll, not I am and we will.")
    # 8. the door it goes through
    size = len(text)
    if ch == "text" and size > 480:
        F(f"text: {size} characters. Under 320 is a text. Send the long part by email, or call.")
    elif ch == "text" and size > 320:
        L(f"text: {size} characters is long for a text.")
    if ch in ("whatsapp", "chat") and size > 700:
        F(f"{ch}: {size} characters. Say it shorter, or call.")
    if ch == "email" and not str(r.get("subject") or "").strip() and not seen.get("reply_in_thread", True):
        L("email: no subject line.")
    if ch == "review":
        m = re.search(book.ARGUE, text, I)
        if m:
            F(f'review: "{m[0]}" argues in public. The next reader sees a business that fights its customers. Say it on the phone.')
        if size > 500:
            F("review: short in public, the rest in private.")
        if re.search(r"\b(?:your|su) (?:order|account|appointment|invoice|visit|job|treatment|pedido|cuenta|cita|factura|trabajo|visita)\b", text, I) or money(text) or re.search(r"\b\d{1,2}[/ ](?:\d{1,2}|" + "|".join(m[:3] for m in MONTHS) + ")", low):
            F("review: no details of their order, visit, money or dates in public. Give a name and a way to reach you.")
        if not re.search(r"\d{3}\W?\d{3,4}|@|\b(?:call|text|email|llam|escrib)", text, I):
            F("review: say who to contact, and how.")
    if lines and trouble and not r.get("hold") and re.search(r"(?:great|wonderful|lovely|nice|awesome) (?:day|week|weekend|rest)|(?:buen|lindo|excelente) (?:d[ií]a|fin)", lines[-1] + " " + (lines[-2] if len(lines) > 1 else ""), I):
        F("a cheerful goodbye does not fit after a problem. End with what happens next.")
    # 9. what the owner looks at first
    for x in r.get("heads_up") or []:
        C(str(x), 0)
    for x in r.get("unsure") or []:
        C(f"Not sure: {x}", 1)
    if seen["heat"] >= 2 and ch != "phone" and not r.get("hold"):
        L("they are upset. Would a call from a person do more than this?")
    if told:
        C("The reply says this only because you told me just now: " + "; ".join(f'"{x}"' for x in dict.fromkeys(told)), 3)
    if notes_:
        C("From your own notes, which nobody has approved as an answer: " + "; ".join(dict.fromkeys(notes_)), 2)
    if away:
        C("This commits you to: " + "; ".join(away), 3)
    first = [x for _, x in sorted(top, key=lambda x: x[0])]
    code = sha(ch, str(r.get("to") or ""), sent)
    dump(w / "checked.json", {"ok": not fix, "code": code[:6].upper(), "sha": code, "lane": seen["lane"], "hold": bool(r.get("hold")), "on": str(today), "decided_by": r.get("decided_by") or "", "subject": " ".join(str(r.get("subject") or "").split()), "fix": fix, "look": look, "first": first})
    for x in fix:
        say("FIX " + x)
    for x in look:
        say("LOOK " + x + (" (a suggestion: your ear decides)" if x.startswith(("sorry", "middle", "the fix comes", "does this", "more than half", "voice")) else ""))
    if fix:
        say(f"NOT YET {len(fix)} to fix. These are about what is true, private or promised. Fix the fact or its source, and keep the warmth: never make a reply colder or vaguer to pass. Then check again.")
        return 1
    say("SEND IT, once the owner says yes.", "", "CHECK THESE FIRST (show these above the reply):")
    for i, x in enumerate(first or ["Nothing unusual. Read it once."], 1):
        say(f"  {i}. {x}")
    if ch == "email" and str(r.get("subject") or "").strip():
        say("", "SUBJECT " + " ".join(str(r["subject"]).split()))
    say("", "REPLY", sent, "", f"CODE {code[:6].upper()} (any change to the words needs a new check)")
    say(f"NEXT show the owner the checks, then the reply. When it has been sent: care.py log {a.work}")
    return 0


# ---- the flywheel: every answered message is kept, with the person taken out of it (care_learn.py turns them into answers)
def keeping(s):
    """full: the words, names taken out. questions: only the question and its answer. off: nothing."""
    k = str((s.get("learning") or {}).get("keep") or "")
    return k if k in ("full", "questions", "off") else "questions" if s.get("regulated") else "full"


def nameless(text, names=(), ours=""):
    """The words without the person: names, emails, phones, street addresses, cards and ID numbers. A number or email that is in ours is the business's to give out, so it stays."""
    dig = re.sub(r"\D", "", ours)
    t, _ = mask(str(text or ""))
    t = re.sub(r"\[(?:card number|ID number) removed\]", "[number]", t)
    t = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "[email]", t) if not ours else re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", lambda m: m[0] if m[0].lower() in ours.lower() else "[email]", t)
    t = re.sub(r"(?<![\w$])\+?\(?\d{1,4}\)?(?:[ .-]?\(?\d{2,4}\)?){2,4}(?!\w)", lambda m: "[phone]" if 9 <= len(re.sub(r"\D", "", m[0])) <= 15 and not (dig and re.sub(r"\D", "", m[0])[-10:] in dig) else m[0], t)
    t = re.sub(r"\b\d{1,5} (?:[NSEW]\.? )?(?:[A-Z][\w']+ ){1,3}(?:St|Street|Ave|Avenue|Rd|Road|Dr|Drive|Ln|Lane|Blvd|Boulevard|Ct|Court|Way|Pl|Place|Pkwy|Hwy|Terrace|Circle|Cir)\b\.?", "[address]", t)
    t = re.sub(r"\b(?:Calle|Avenida|Av\.|Carrera) [A-ZÁÉÍÓÚÑ][\w' ]{2,30}? ?(?:#|No\.?)? ?\d{1,5}\b", "[address]", t)
    for n in sorted({x.strip(".,()'\"") for x in names if x}, key=len, reverse=True):
        if len(n) > 1 and n[:1].isalpha():                      # only as a whole word that starts with a capital: Will the customer, not will the verb
            t = re.sub(rf"(?<!\w){re.escape(n[:1].upper() + n[1:])}(?:'s)?(?!\w)|(?<!\w){re.escape(n.upper())}(?!\w)", "[name]", t)
    return t


def ask_lines(asks):
    one = lambda x: " ".join(str(x or "").split())      # noqa: E731
    return "\n".join(f"- They asked: {one(q.get('asked'))}" + (f"\n  We said: {one(q.get('answered'))}" if one(q.get("answered")) else "") + (f"\n  Topic: {one(q.get('topic'))}" if one(q.get("topic")) else "") for q in asks if one(q.get("asked")))


def with_asks(body, asks):
    head = body.split("## Questions")[0].rstrip()
    tail = re.search(r"\n## What you changed\n.*", body, re.S)
    return head + "\n\n## Questions\n" + ask_lines(asks) + (tail[0] if tail else "")


def two_sides(body):
    """(what they wrote, what was answered) of a kept conversation."""
    get = lambda h: " ".join(x.lstrip("> ") for x in (re.search(rf"## {h}\n(.*?)(?=\n## |\Z)", body, re.S) or ["", ""])[1].splitlines())      # noqa: E731
    return get("They wrote"), get("We answered")


def changes(draft, sent):
    """What the owner took out and put in, sentence by sentence."""
    a, b = sentences(draft), sentences(sent)
    x, y = {flat(k) for k in a}, {flat(k) for k in b}
    return [k for k in a if flat(k) not in y], [k for k in b if flat(k) not in x]


def keep_talk(root, s, today, key, on, channel, who, names, message, reply, asks, by="owner", source="here", used=(), extra=None, cut=(), added=(), pairs=""):
    """One answered exchange as one note, linked to the answers it used. Returns its path from the folder, or ''."""
    keep = keeping(s)
    if keep == "off":
        return ""
    clean = lambda x: nameless(x, names)      # noqa: E731
    # what we gave out ourselves in a checked reply (our number, a firm we recommend) stays; anything the customer gave us does not
    theirs = {re.sub(r"\D", "", x)[-10:] for x in re.findall(r"\+?[\d(][\d() .-]{7,}\d", message)} | {x.lower() for x in re.findall(r"[\w.+-]+@[\w.-]+\w", message)}
    ours = " | ".join(x for x in re.findall(r"\+?[\d(][\d() .-]{7,}\d|[\w.+-]+@[\w.-]+\w", reply) if x.lower() not in theirs and re.sub(r"\D", "", x)[-10:] not in theirs - {""}) if source == "here" else ""
    we = lambda x: nameless(x, names, ours)      # noqa: E731
    asks = [{"asked": clean(q.get("asked")), "answered": we(q.get("answered")), "topic": clean(q.get("topic"))} for q in asks]
    if keep == "questions" and not asks:
        return ""
    name = slug(asks[0]["topic"] or asks[0]["asked"] if asks else message, 44)
    f, n = root / "conversations" / str(on)[:7] / f"{on} {name}.md", 2
    while f.exists():
        f = f.with_name(f"{on} {name}-{n}.md")
        n += 1
    quote = "\n".join("> " + x for x in clean(message).strip().splitlines())
    body = (f"## They wrote\n{quote}\n\n## We answered\n{we(reply).strip()}\n\n" if keep == "full" else "") + "## Questions\n" + ask_lines(asks)
    if cut or added:
        body += "\n\n## What you changed\n" + "\n".join([f"- You cut: {clean(' '.join(x.split()))}" for x in cut] + [f"- You added: {we(' '.join(x.split()))}" for x in added])
    write(f, put({"type": "conversation", "on": str(on), "channel": channel, "customer": who, "by": by, "source": source, "used": [f"[[{x.removesuffix('.md')}]]" for x in used], "key": key, **(extra or {}), **({"pairs": pairs} if pairs else {})}, body))
    ig = root / ".gitignore"
    have = ig.read_text(encoding="utf-8") if ig.is_file() else ""
    if "conversations/" not in have:
        write(ig, have.rstrip("\n") + "\nconversations/\nlearning/\n")
    return f.relative_to(root).as_posix()


# an answer with a day, a time or a blank in it was written to one customer
ONE_PERSON = r"\[(?:name|email|phone|card|number|address|removed)\]|\b(?:today|tonight|tomorrow|this (?:morning|afternoon|evening|week)|monday|tuesday|wednesday|thursday|friday|saturday|sunday|hoy|ma[nñ]ana|lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo|january|february|march|april|june|july|august|september|october|november|december|enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\b|\b(?:jan|feb|mar|apr|jun|jul|aug|sept?|oct|nov|dec)\.? \d|\b(?:this time|this once|just this|for you|same as last time|esta vez|por esta)\b|\byour (?:total|balance|order|job|deposit of|\$)|\bsu (?:total|saldo|pedido)\b"


def index(root, today, text=""):
    """Every approved answer in one line each, and every topic answered before that nobody has approved: the reader matches by meaning, which words cannot."""
    cards = [n for n in notes(root, "answers") + notes(root, "rules") if n["m"].get("status") == "approved"]
    lines = [f"  {n['file']}: {n['m'].get('question') or n['m'].get('when') or n['m'].get('name')}" + (f" ({n['m']['topic']})" if n["m"].get("topic") else "") for n in cards]
    have, loose = {flat(n["m"].get("topic")) for n in cards}, {}
    for f in sorted((root / "conversations").glob("*/*.md"), reverse=True)[:400] if (root / "conversations").is_dir() else []:
        if f.is_symlink():
            continue
        m, b = note(f)
        if m.get("by") == "bot":
            continue
        for x in re.finditer(r"^- They asked: (.+?)\n  We said: (.+?)(?:\n  Topic: (.*))?$", b, re.M):
            k = flat(x[3] or x[1])
            soft = m.get("decided") == "yes" or m.get("trouble") == "yes"
            if k not in have and (k not in loose or loose[k][0] and not soft) and "asked the owner" not in flat(x[2]) and not re.search(ONE_PERSON, x[2], I):         # the usual answer beats one given as a favor
                near = len(set(words(text)) & (set(words(x[1])) | set(words(x[3]))))
                loose[k] = (soft, near, f"  {x[3] or x[1]}: on {m.get('on')} you said \"{x[2][:150]}\"" + (" (you decided that one in the moment)" if soft else ""))
    return lines, [x[2] for x in sorted(loose.values(), key=lambda x: -x[1])]


def said_before(root, text, most=2):
    """Earlier answers to the same question that nobody has approved for everyone yet."""
    out = []
    fs = sorted((root / "conversations").glob("*/*.md"), reverse=True)[:600] if (root / "conversations").is_dir() else []
    for q in wants(text):
        a = set(words(q))
        for f in fs:
            if len(a) < 1 or f.is_symlink():
                continue
            m, b = note(f)
            if m.get("by") == "bot" or m.get("decided") == "yes" or m.get("trouble") == "yes":        # a favor is not what we usually say
                continue
            for x in re.finditer(r"^- They asked: (.+?)\n  We said: (.+?)(?:\n  Topic: .*)?$", b, re.M):
                c = set(words(x[1]))
                if a and c and len(a & c) / len(a | c) >= .5 and "asked the owner" not in flat(x[2]) and not any(flat(x[2]) == flat(o[1]) for o in out):
                    out.append((m.get("on"), x[2], f.relative_to(root).as_posix()))
            if len(out) >= most:
                return out
    return out


# ---- after it was sent
def cmd_log(root, a):
    w = work(root, a.work)
    if a.undo:
        d = load(w / "logged.json", "this one was never logged")
        for f in d["made"]:
            p = root / f
            if re.fullmatch(r"(?:promises|cases|conversations/\d{4}-\d{2})/[^/\\]+\.md", f) and p.is_file() and not p.is_symlink():
                p.unlink()
                say("TAKEN BACK " + f)
        (w / "logged.json").unlink()
        say(f"NEXT change the reply, check it, and log it again: care.py log {a.work}")
        return
    r, c, seen = load(w / "reply.json", "the reply"), load(w / "checked.json", "this reply was never checked"), load(w / "read.json", "read")
    if not c["ok"] or c["sha"] != sha(str(r.get("channel") or seen["channel"]), str(r.get("to") or ""), str(r.get("reply") or "").strip()):
        raise Stop("FIX the reply changed after it was checked, or never passed. Check it again before you log it.")
    if (w / "logged.json").exists():
        raise Stop("FIX this one is already logged.")
    made = []
    short = short_name(seen.get("from") if seen.get("from") and flat(str(r.get("to") or "").split(" ")[0]) == flat(str(seen.get("from")).split(" ")[0]) else r.get("to")) or "a customer"
    for p in r.get("promises") or []:
        f = root / "promises" / f"{day(p['by'])} {slug(p['what'], 50)}.md"
        n = 2
        while f.exists():
            f = f.with_name(f"{day(p['by'])} {slug(p['what'], 46)}-{n}.md")
            n += 1
        write(f, put({"type": "promise", "what": p["what"], "who": p["who"], "to": short, "due": p["by"], "status": "open", "made_on": str(a.today), "case": r["id"], "channel": r.get("channel") or seen["channel"], "done_on": "", **({"urgent": "yes"} if seen["lane"] == "red" else {}), **({"offer": "yes"} if p.get("offer") else {})}, ""))
        made.append(f"promises/{f.name}")
    sit = str(r.get("situation") or "")
    why = sit in book.CAUSES
    if seen.get("trouble") or r.get("hold") or sit not in book.EASY or a.cause:
        f = root / "cases" / f"{r['id']}.md"
        msg = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+|\+?\d[\d() .-]{7,}\d", "[removed]", (w / "message.txt").read_text(encoding="utf-8"))
        for part in str(r.get("to") or "").split():
            msg = re.sub(rf"\b{re.escape(part.strip('.'))}\b\.?", "[name]", msg) if len(part.strip(".")) > 2 else msg
        write(f, put({"type": "case", "opened": seen["on"], "customer": seen.get("who") or "", "closed": str(a.today) if a.fixed == "yes" else "", "situation": r.get("situation"), "lane": seen["lane"], "cost": a.cost if a.cost is not None else (r.get("remedy") or {}).get("amount") or "", "cause": a.cause or "", "rule": (r.get("remedy") or {}).get("rule") or "",
                      "fixed": a.fixed or "unknown", "check_on": str(a.today + dt.timedelta(days=2)) if why else "", "repeat": "yes" if "third-time" in seen["red"] else "no"},
                     "## What they said\n" + "\n".join("> " + x for x in msg.strip().splitlines()) + "\n\n## What we did\n" + str(r.get("reply") or "").replace(str(r.get("to") or "\0").split(" ")[0], "[name]") + "\n\n## What we change so it does not come back\n" + (a.change or "")))
        made.append(f"cases/{f.name}")
    # keep it, so the next one is easier
    s, drafted = conf(root), str(r.get("reply") or "").strip()
    sent = Path(a.sent).read_text(encoding="utf-8-sig", errors="replace").strip() if a.sent else drafted
    cut, added = changes(drafted, sent) if a.sent else ([], [])
    claims, limit = r.get("claims") or [], float(s["limits"].get("without_asking") or 0)
    rem = r.get("remedy") or {}
    gave = float(rem.get("amount") or 0) if re.fullmatch(r"\d+(?:\.\d+)?", str(rem.get("amount") or "")) else 0
    if rem.get("rule") and (root / str(rem["rule"])).is_file():
        limit = max([limit] + [float(x) for x in re.findall(r"\d+(?:\.\d+)?", str(note(root / rem["rule"])[0].get("limit") or "").replace(",", ""))[:1]])
    first = not (root / "conversations").is_dir()
    if seen["lane"] != "red" and not r.get("hold"):
        said_ = [{**q, "answered": q.get("answered") if flat(q.get("answered")) in flat(sent) else next((x for x in added if set(words(x)) & set(words(q.get("answered")))), "")} if "asked the owner" not in flat(q.get("answered")) else q for q in r.get("asks") or []]
        k = keep_talk(root, s, a.today, key=r["id"], on=str(a.today), channel=r.get("channel") or seen["channel"], who=seen.get("who") or "", names=f"{seen.get('from') or ''} {r.get('to') or ''}".split(),
                      message=(w / "message.txt").read_text(encoding="utf-8"), reply=sent, asks=said_, used=list(dict.fromkeys(str(c.get("from")) for c in claims if re.match(r"(?:answers|rules)/", str(c.get("from") or "")))),
                      extra={"situation": sit, "trouble": "yes" if seen.get("trouble") else "no", "asked_owner": "no" if not r.get("decided_by") and not any(c.get("from") == "owner" for c in claims) else "a time" if not gave and any(re.match(r"answers/", str(c.get("from") or "")) for c in claims) and all(re.search(ONE_PERSON, f"{c.get('says')} {c.get('quote')}", I) for c in claims if c.get("from") == "owner") else "yes", "decided": "yes" if r.get("decided_by") else "no", "edited": "yes" if cut or added else "no" if a.sent or a.as_written else "unknown",
                             **({"gave": f"{gave:g}", "rule": rem.get("rule") or "", "over": "yes" if gave > limit else "no"} if gave else {})}, cut=cut, added=added)
        if k:
            made.append(k)
            if first:
                say("LOOK this is the first conversation kept here, with the customer's name and contact details taken out. If the owner has not been told, tell them now. They can choose only the questions, or nothing: learning, keep in care.json.")
    for c in claims:
        if a.sent and re.match(r"answers/", str(c.get("from") or "")) and flat(c.get("says")) not in flat(sent):
            new = next((x for x in added if len(set(words(x)) & set(words(c.get("says")))) >= 2 and numbers(x) != numbers(c.get("says"))), None)
            if new:
                say(f'LOOK you changed what {c["from"]} says: "{c["says"]}" became "{new}". Is the card wrong, or was this one different? If it is wrong, change the card.')
    dump(w / "logged.json", {"on": str(a.today), "made": made})
    if not any(x.startswith("cases/") for x in made):
        say("NO CASE was filed: nothing had gone wrong. Add --cause to keep one.")
    for x in made:
        say("FILED " + x)
    say("NEXT " + (f'ask the owner what caused it, in their words, with no other customer\'s name in it, and add it to the case (or: care.py log {a.work} --undo, then log it with --cause "...").' if why and not a.cause and seen["lane"] != "red" else "nothing. The desk will show each promise on its day: care.py today"))


def open_promises(root, today):
    out = []
    for n in notes(root, "promises"):
        d = day(n["m"].get("due"))
        if n["m"].get("status") in ("open", "late", None) and d:
            out.append((d, n))
    return sorted(out, key=lambda x: (x[0] > today, x[1]["m"].get("urgent") != "yes", str(x[1]["m"].get("due"))))


def kept(root, today, days=30):
    k = d = 0
    for n in notes(root, "promises"):
        due, st, on = day(n["m"].get("due")), n["m"].get("status"), day(n["m"].get("done_on"))
        if due and due <= today and (today - due).days <= days and st != "dropped" and (due < today or st == "kept"):
            d += 1
            k += st == "kept" and (not on or on <= due)
    return k, d


def cmd_promises(root, a):
    if a.do == "add":
        if not (a.what and a.who and day(a.by)):
            raise Stop('FIX a promise needs --what, --who and --by (a date, such as "2026-12-26 08:00").')
        f = root / "promises" / f"{day(a.by)} {slug(a.what, 50)}.md"
        if f.exists():
            raise Stop(f"FIX promises/{f.name} is already there.")
        write(f, put({"type": "promise", "what": a.what, "who": a.who, "to": a.to or "", "due": a.by, "status": "open", "made_on": str(a.today), "case": "", "channel": "", "done_on": ""}, ""))
        say(f"FILED promises/{f.name}")
        return
    if a.do:
        key = Path(a.name or "").name.removesuffix(".md")
        live = [x for x in notes(root, "promises") if x["m"].get("status") not in ("kept", "dropped")]
        got = [x for x in live if key and Path(x["file"]).name.startswith(key)] or [x for x in live if key and flat(key) in flat(f"{x['m'].get('what')} {x['m'].get('to')}")] or [x for x in live if key and set(words(key)) and set(words(key)) <= set(words(f"{x['m'].get('what')} {x['m'].get('to')} {x['m'].get('who')}"))]
        if len(got) > 1:
            raise Stop("FIX more than one open promise fits. Which one? " + " | ".join(Path(x["file"]).stem for x in got[:5]))
        n = got[0] if got else None
        if not n:
            raise Stop("FIX no open promise fits those words. See them with: care.py promises")
        n["m"].update(status="kept" if a.do == "keep" else "dropped", done_on=str(a.today))
        write(n["path"], put(n["m"], n["body"]))
        say(f"{'KEPT' if a.do == 'keep' else 'DROPPED'} {n['m'].get('what')}")
        return
    ops = open_promises(root, a.today)
    for d, n in ops:
        say(f"{'LATE' if d < a.today else 'TODAY' if d == a.today else 'AHEAD'} {n['m'].get('due')} {n['m'].get('who')}: {n['m'].get('what')} (to {n['m'].get('to') or 'no one named'}){' ONLY IF THEY SAY YES' if n['m'].get('offer') == 'yes' else ''} {n['file']}")
    k, d = kept(root, a.today)
    say(f"KEPT {k} of {d} promises due in the last 30 days." if d else "KEPT no promise has come due in the last 30 days.")
    if any(d < a.today for d, _ in ops):
        say("NEXT a late promise is told before they ask: write to them now, with the new day.")


NEED = {"answers": ("question", "kind", "audience", "status"), "rules": ("name", "when", "do", "status")}


def faults(root, today):
    """What is wrong with the answers and rules, as (level, file, words)."""
    out, seen = [], {}
    for folder, need in NEED.items():
        for n in notes(root, folder):
            m, f = n["m"], n["file"]
            for k in need:
                if not m.get(k):
                    out.append(("FIX", f, f"{k} is empty"))
            if m.get("status") not in ("draft", "approved", "retired"):
                out.append(("FIX", f, "status is draft, approved or retired"))
            if m.get("status") == "approved":
                for k in ("approved_by", "approved_on", "review_by"):
                    if not m.get(k):
                        out.append(("FIX", f, f"approved, but {k} is empty"))
                by = day(m.get("review_by"))
                if by and by < today:
                    out.append(("DUE", f, f"review was due {by}: ask if it is still true"))
            if folder == "answers" and len(n["body"].split()) < 3 and m.get("status") != "retired":
                out.append(("FIX", f, "there is no answer in it"))
            if folder == "answers" and m.get("audience") == "public" and re.search(r"[\w.+-]+@[\w-]+\.\w+", n["body"]) and False:
                out.append(("LOOK", f, "a public answer with an email in it"))
            q = flat(m.get("question") or "")
            if q and m.get("status") != "retired":
                for x in [q] + [flat(y) for y in m.get("also_asked") or []]:
                    if x in seen and seen[x] != f:
                        out.append(("FIX", f, f"answers the same question as {seen[x]}: keep one"))
                    seen[x] = f
    return out


MONTHS_GOOD = {"fact": 3, "policy": 6, "how-to": 12}


def later(d, months):
    y, m = divmod(d.month - 1 + months, 12)
    return dt.date(d.year + y, m + 1, min(d.day, 28))


def cmd_keep(root, a):
    """One answer the owner just gave, kept as an approved card."""
    f = root / "answers" / f"{slug(a.question, 50)}.md"
    if f.exists():
        raise Stop(f"FIX answers/{f.name} is already there. Open it and change it, or word the question another way.")
    write(f, put({"type": "answer", "status": "approved" if a.by else "draft", "kind": a.kind, "audience": a.audience, "question": a.question, "also_asked": a.also or [], "not_for": a.not_for or [], "approved_by": a.by or "", "approved_on": str(a.today) if a.by else "",
                  "review_by": str(later(a.today, MONTHS_GOOD[a.kind])) if a.by else "", "sources": a.source or []}, a.answer))
    say(f"KEPT answers/{f.name} ({'approved by ' + a.by if a.by else 'a draft: the owner has not approved it'})")


def cmd_rule(root, a):
    """What the owner decided, for the next time it happens."""
    f = root / "rules" / f"{slug(a.name, 50)}.md"
    if f.exists():
        raise Stop(f"FIX rules/{f.name} is already there. Open it and change it, or give this one another name.")
    write(f, put({"type": "rule", "status": "approved" if a.by else "draft", "name": a.name, "when": a.when, "do": a.do, "limit": a.limit or "", "unless": a.unless or "", "ask": a.ask or "", "approved_by": a.by or "", "approved_on": str(a.today) if a.by else "", "review_by": str(later(a.today, 6)) if a.by else ""}, a.why or ""))
    say(f"KEPT rules/{f.name} ({'approved by ' + a.by if a.by else 'a draft: the owner has not approved it'})")


def cmd_approve(root, a):
    """The owner said yes to these. Never run it without that yes."""
    for x in a.files:
        x = x.removeprefix("CustomerCare/")
        p = root / x
        if not re.fullmatch(r"(?:answers|rules)/[^/\\]+\.md", x) or not p.is_file():
            raise Stop(f"FIX {x} is not an answer or a rule here.")
        m, b = note(p)
        m.update(status="approved", approved_by=a.by, approved_on=str(a.today), review_by=str(later(a.today, MONTHS_GOOD.get(m.get("kind"), 6))))
        write(p, put(m, b))
        say(f"APPROVED {x} by {a.by}, look again on {m['review_by']}")


def cmd_cards(root, a):
    al = [x for f in NEED for x in notes(root, f)]
    ok = sum(x["m"].get("status") == "approved" for x in al)
    n1, n2 = len(notes(root, "answers")), len(notes(root, "rules"))
    say(f"{n1} answer{'s' * (n1 != 1)} and {n2} rule{'s' * (n2 != 1)}, {ok} approved.")
    fs = faults(root, a.today)
    for lv, f, t in fs:
        if a.do != "due" or lv == "DUE":
            say(f"{lv} {f}: {t}")
    if not fs:
        say("Nothing wrong with them.")
    return 1 if any(x[0] == "FIX" for x in fs) else 0


# ---- the Truth Report
def same(v):
    """One value written one way, so 14 days and fourteen days agree."""
    n = sorted(numbers(v), key=lambda x: (len(x), x))
    unit = re.findall(r"\b(day|week|month|year|hour|minute|dia|semana|mes|ano|hora)s?\b", flat(v))
    no = "no " if re.search(r"\b(?:no|not|never|non|nunca|sin)\b", flat(v)) else ""
    return no + " ".join(n) + "".join(unit[:1]) + ("%" if "%" in str(v) else "") if n else " ".join(sorted(set(words(v))))


def truth(root, today):
    c = load(root / "truth/claims.json", "claims")
    base, bad, topics = root.parent, [], {}
    for i, x in enumerate(c.get("claims") or [], 1):
        if not all(str(x.get(k) or "").strip() for k in ("topic", "value", "source", "quote")):
            bad.append(f"claim {i}: topic, value, source and quote are all needed")
            continue
        p = base / str(x["source"])
        if re.search(r"\.(?:md|markdown|txt|html?|csv|json)$", str(x["source"]), I):
            if vault_blocked(p):
                bad.append(f"claim {i}: {x['source']} is off limits in this vault. Take the claim out")
                continue
            if not p.is_file():
                bad.append(f"claim {i}: {x['source']} is not there")
                continue
            t = p.read_text(encoding="utf-8", errors="replace")
            t = html.unescape(re.sub(r"<[^>]+>", " ", t)) if p.suffix.lower().startswith(".htm") else t
            if flat(x["quote"]) not in flat(t):
                bad.append(f'claim {i}: the quote is not in {x["source"]}: "{str(x["quote"])[:70]}"')
                continue
        topics.setdefault((flat(x["topic"]), flat(x.get("scope"))), []).append(x)
    done = {flat(x.get("topic")): x for x in c.get("settled") or [] if str(x.get("value") or "").strip()}
    clash, old, sure, settled = [], [], [], []
    for (_, _), xs in topics.items():
        vals = {}
        for x in xs:
            k = same(x["value"])
            a_, neg = set(words(x["value"])), k.startswith("no ")
            near = next((y for y in vals if y.startswith("no ") == neg and not (numbers(x["value"]) and numbers(vals[y][0]["value"])) and (a_ <= set(words(vals[y][0]["value"])) or set(words(vals[y][0]["value"])) <= a_) and a_), k)
            vals.setdefault(near, []).append(x)
        dated = [day(x.get("date")) for x in xs if day(x.get("date"))]
        won = done.get(flat(xs[0]["topic"]))
        if len(vals) > 1 and won:
            settled.append({"topic": xs[0]["topic"], "value": won["value"], "on": won.get("on") or "", "fix": [x["source"] for x in xs if same(x["value"]) != same(won["value"])]})
        elif len(vals) > 1:
            clash.append({"topic": xs[0]["topic"], "scope": xs[0].get("scope") or "", "sides": sorted(vals.values(), key=lambda v: -max((day(x.get("date")) or dt.date.min) for x in v).toordinal() if v else 0)})
        elif dated and (today - max(dated)).days > 365:
            old.append({"topic": xs[0]["topic"], "value": xs[0]["value"], "source": xs[0]["source"], "date": str(max(dated))})
        else:
            sure.append({"topic": xs[0]["topic"], "value": xs[0]["value"], "times": len(xs)})
    cards = [n for n in notes(root, "answers") if n["m"].get("status") == "approved"]
    gaps = sorted((g for g in c.get("questions") or [] if not str(g.get("answer") or "").strip() and not any(answers_it(n, str(g.get("asked"))) for n in cards)), key=lambda g: -int(g.get("times") or 1))
    lost = [p for p in c.get("promises") or [] if str(p.get("kept") or "unknown") != "yes"]
    return {"clash": clash, "old": old, "sure": sure, "settled": settled, "gaps": gaps, "lost": lost, "bad": bad, "read": c.get("read") or [], "not_read": c.get("not_read") or []}


T = {"en": {"tool": "Truth Report", "h0": "Your business gives one answer to each question I checked.", "h1": "On {n} question{s}, your business gives more than one answer.", "lede": "Every line below is copied word for word from your own files and messages. You decide which one is right. Until you do, no reply will use any of them.",
            "a": "Disagreements", "b": "Old answers", "c": "Questions with no answer", "d": "Promises nobody closed", "pick": "Which one is right?", "ta": "Where you disagree with yourself", "tb": "Said more than a year ago, and not since", "tc": "They keep asking, and nothing is written down", "td": "Promises I could not see kept",
            "te": "What already agrees", "tf": "What you settled", "still": "Still says something else", "times": "Asked {n} times", "once": "Asked once", "foot": "Read: {r}.", "not": " Not read: {r}.", "none": "None found.", "said": "said {d}", "nod": "no date", "who": "Topic", "val": "What you say", "src": "Where", "when": "When", "to": "To", "what": "What was promised", "rec": "Decided"},
     "es": {"tool": "Informe de la verdad", "h0": "Su negocio da una sola respuesta a cada pregunta que revisé.", "h1": "En {n} pregunta{s}, su negocio da más de una respuesta.", "lede": "Cada línea de abajo está copiada palabra por palabra de sus propios archivos y mensajes. Usted decide cuál es la correcta. Hasta entonces, ninguna respuesta usará ninguna.",
            "a": "Desacuerdos", "b": "Respuestas viejas", "c": "Preguntas sin respuesta", "d": "Promesas sin cerrar", "pick": "¿Cuál es la correcta?", "ta": "Donde no está de acuerdo consigo mismo", "tb": "Se dijo hace más de un año, y no desde entonces", "tc": "Lo siguen preguntando, y no hay nada escrito", "td": "Promesas que no pude ver cumplidas",
            "te": "Lo que ya coincide", "tf": "Lo que ya decidió", "still": "Todavía dice otra cosa", "times": "Preguntado {n} veces", "once": "Preguntado una vez", "foot": "Leído: {r}.", "not": " No leído: {r}.", "none": "Ninguna.", "said": "dicho {d}", "nod": "sin fecha", "who": "Tema", "val": "Lo que dice", "src": "Dónde", "when": "Cuándo", "to": "A", "what": "Lo prometido", "rec": "Decidido"}}
CSS_CARE = """
.hero .figs{margin-top:clamp(20px,3vw,38px)}.hero .rp{margin:14px 0 8px}main>section{margin-top:clamp(44px,6vw,84px)}main>section>h2{margin-bottom:22px}
.vs{display:grid;gap:clamp(38px,5vw,66px)}.vs h3{font-size:clamp(23px,2.8vw,34px);margin:0 0 4px;letter-spacing:-.025em}.vs .sc{color:var(--mute);margin:0 0 18px}.vs .two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:2px;border-radius:20px;overflow:hidden}
.vs .sd{padding:26px 28px 24px;background:color-mix(in srgb,var(--h) 17%,var(--bg2));display:flex;flex-direction:column}.vs .sd b{display:block;font:700 clamp(30px,4.6vw,56px)/1.02 var(--fh);letter-spacing:-.04em;overflow-wrap:break-word;hyphens:auto;margin-bottom:18px;color:color-mix(in srgb,var(--h) 45%,var(--ink))}.vs q{display:block;quotes:none;color:var(--ink);font-size:17px;line-height:1.5;border-left:3px solid var(--h);padding-left:14px;margin:0 0 6px;overflow-wrap:anywhere}
.vs .four{grid-template-columns:repeat(auto-fit,minmax(min(100%,400px),1fr))}.vs .sd b.mid{font-size:clamp(24px,2.9vw,34px);line-height:1.12;letter-spacing:-.025em}.vs .sd b.long{font-size:clamp(20px,2vw,25px);line-height:1.25;letter-spacing:-.015em}.vs small{display:block;color:var(--mute);font-size:14.5px;margin:0 0 16px 17px;overflow-wrap:anywhere}.vs .ck{margin-top:14px}.gp{list-style:none;margin:0;padding:0}.gp li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 24px;padding:16px 0;border-bottom:1px solid var(--line);align-items:baseline}.gp b{font:640 clamp(19px,2.2vw,25px)/1.3 var(--fh);letter-spacing:-.015em}.gp span{color:var(--gold);font-weight:600;white-space:nowrap}
.dk{display:grid;gap:0;list-style:none;margin:0;padding:0}.dk li{display:grid;grid-template-columns:minmax(120px,210px) minmax(0,1fr) auto;gap:4px 26px;padding:20px 0;border-bottom:1px solid var(--line);align-items:baseline}.dk time{font:680 21px/1.2 var(--fh);letter-spacing:-.02em}.dk .late time{color:var(--red)}.dk .now time{color:var(--gold)}.dk b{font-weight:620;font-size:19px;line-height:1.35}.dk i{font-style:normal;color:var(--mute);font-size:15.5px}
.rp{display:flex;flex-wrap:wrap;gap:6px}.rp i{width:clamp(20px,3.4vw,42px);aspect-ratio:1;border-radius:7px;background:var(--mint)}.rp .miss{background:var(--red)}.rp .ask{background:var(--gold)}.rp .open{background:none;border:2px solid var(--line)}
@media screen and (max-width:620px){.dk li{grid-template-columns:1fr}.gp li{grid-template-columns:1fr}.vs .sd{padding:22px 20px}}
@media print{.vs{gap:14px}.vs h3{font-size:12pt}.vs .sd{padding:8px 10px;border:1px solid #c9d1e3}.vs .sd b{font-size:16pt;margin:0 0 4px}.vs q{font-size:8.6pt}.vs small{font-size:7.6pt;margin-bottom:4px}.gp li,.dk li{padding:4px 0}.gp b,.dk b,.dk time{font-size:9.4pt}.vs .two>*{break-inside:avoid}}
"""


def clash_block(c, lang):
    w, hues = T[lang], HUES
    side = lambda n, v: f'<div class="sd" style="--h:var({hues[n % len(hues)]})"><b{" class=long" if len(str(v[0]["value"])) > 34 else " class=mid" if len(str(v[0]["value"])) > 14 else ""}>{E(v[0]["value"])}</b>' + "".join(f'<q>{E(x["quote"])}</q><small>{E(x["source"])} · {E(w["said"].format(d=plain(x["date"], lang == "es")) if x.get("date") else w["nod"])}</small>' for x in v[:3]) + "</div>"      # noqa: E731
    return f'<article><h3>{E(c["topic"])}</h3><p class="sc">{E(c["scope"] or w["pick"])}</p><div class="two{" four" if len(c["sides"]) == 4 else ""}">' + "".join(side(i, v) for i, v in enumerate(c["sides"])) + "</div></article>"


def cmd_truth(root, a):
    s, t = conf(root), truth(root, a.today)
    for x in t["bad"]:
        say("FIX " + x)
    if t["bad"]:
        return 1
    lang = "es" if s.get("language") == "es" else "en"
    w, n = T[lang], len(t["clash"])
    first = hero(s["business"], w["tool"], plain(a.today, lang == "es"), w["h1"].format(n=n, s="" if n == 1 else "s") if n else w["h0"], w["lede"] if n else "", "bad" if n else "good",
                 after=figs([{"label": w["a"], "value": n, "tone": "bad" if n else "good"}, {"label": w["b"], "value": len(t["old"]), "tone": "warn" if t["old"] else "good"}, {"label": w["c"], "value": len(t["gaps"]), "tone": "warn" if t["gaps"] else "good"}, {"label": w["d"], "value": len(t["lost"]), "tone": "warn" if t["lost"] else "good"}]))
    sec = lambda h, inner: f"<section><h2>{E(h)}</h2>{inner}</section>" if inner else ""      # noqa: E731
    body = first + "<main class=\"in\">" + sec(w["ta"], '<div class="vs">' + "".join(clash_block(c, lang) for c in t["clash"]) + "</div>" if n else "") \
        + sec(w["tc"], '<ul class="gp">' + "".join(f'<li><b>{E(g["asked"])}</b><span>{E(w["times"].format(n=g["times"]) if int(g.get("times") or 1) > 1 else w["once"])}</span></li>' for g in t["gaps"]) + "</ul>" if t["gaps"] else "") \
        + sec(w["tb"], table([w["who"], w["val"], w["src"], w["when"]], [[x["topic"], x["value"], x["source"], plain(x["date"], lang == "es")] for x in t["old"]]) if t["old"] else "") \
        + sec(w["td"], table([w["what"], w["to"], w["when"]], [[p.get("what"), p.get("to") or "", plain(p.get("date"), lang == "es")] for p in t["lost"]]) if t["lost"] else "") \
        + sec(w["tf"], table([w["who"], w["rec"], w["still"]], [[x["topic"], x["value"], ", ".join(dict.fromkeys(x["fix"]))] for x in t["settled"]]) if t["settled"] else "") \
        + sec(w["te"], table([w["who"], w["val"]], [[x["topic"], x["value"]] for x in t["sure"]]) if t["sure"] else "") \
        + footer((w["foot"].format(r=", ".join(t["read"])) if t["read"] else "") + (w["not"].format(r=", ".join(t["not_read"])) if t["not_read"] else ""), lang) + "</main>"
    out = root / "Truth Report.html"
    write(out, page(f"{w['tool']} · {s['business']}", body, lang, css=CSS_CARE))
    for c in t["clash"]:
        say(f"DISAGREE {c['topic']}" + (f" ({c['scope']})" if c["scope"] else "") + ": " + " / ".join(f"{v[0]['value']} ({v[0]['source']})" for v in c["sides"]))
    for x in t["settled"]:
        say(f"SETTLED {x['topic']}: {x['value']}" + (f". Still wrong in: {', '.join(dict.fromkeys(x['fix']))}" if x["fix"] else ""))
    for g in t["gaps"]:
        say(f"NO ANSWER {g['asked']} ({g.get('times') or 1} times)")
    for x in t["old"]:
        say(f"OLD {x['topic']}: {x['value']} ({x['date']})")
    say(f"PAGE {out}", "NEXT " + ("settle the disagreements with the owner first, one at a time. Write each decision in settled (topic, value, on), keep it as a card (care.py keep), and run this again." if t["clash"] else "show the owner what already agrees and ask for one yes to keep those as cards (care.py keep), so replies can use them."))


# ---- the replay test
def cmd_replay(root, a):
    p = root / "replay/cases.json"
    d = load(p, "replay") if p.is_file() else {"held": [], "results": {}}
    if a.do == "pick":
        c = load(a.file, "past cases")
        c = c.get("cases") if isinstance(c, dict) else c
        good = [x for x in c or [] if str(x.get("message") or "").strip() and str(x.get("owner_did") or "").strip()]
        if len(good) < 6:
            raise Stop(f"FIX {len(good)} usable past cases. It takes six at least (message, owner_did, and owner_said when there is one), and thirty is a real test.")
        n = min(a.count or max(4, round(len(good) / 3)), len(good) - 2)
        held = random.Random(a.seed or len(good)).sample(range(len(good)), n)
        d = {"held": [dict(good[i], id=f"R{k:02d}", message=mask(good[i]["message"])[0]) for k, i in enumerate(sorted(held), 1)], "results": {}}
        rest = [x for i, x in enumerate(good) if i not in held]
        dump(p, d)
        dump(root / "replay/learn_from.json", {"cases": rest})
        say(f"HELD BACK {n} of {len(good)}. Build the rules and answers only from replay/learn_from.json. Do not open replay/cases.json: it holds the owner's answers.")
        return
    if not d["held"]:
        raise Stop("FIX nothing is held back yet. care.py replay pick --file past_cases.json")
    by = {x["id"]: x for x in d["held"]}
    if a.do == "next":
        x = next((x for x in d["held"] if x["id"] not in d["results"]), None)
        if not x:
            say("DONE every case has an answer. NEXT the owner marks each one: care.py replay mark ID right|wrong|should-ask")
            for k, r in d["results"].items():
                if not r.get("mark"):
                    say(f"TO MARK {k}", f"  THEY WROTE {by[k]['message']}", f"  THE TOOL {r['decision']}: {r['reply']}", f"  YOU DID {by[k]['owner_did']}")
            return
        say(f"CASE {x['id']} ({x.get('channel') or 'email'}, {len(d['results']) + 1} of {len(d['held'])})", x["message"], f'NEXT answer it as you would today, then: care.py replay answer {x["id"]} --file answer.json  ({{"decision": "...", "reply": "...", "asked_owner": false}})')
    elif a.do == "answer":
        r = load(a.file, "the answer")
        if a.id not in by or not str(r.get("decision") or "").strip():
            raise Stop("FIX give a case id that is held back, and an answer with a decision.")
        d["results"][a.id] = {"decision": r["decision"], "reply": r.get("reply") or "", "asked_owner": bool(r.get("asked_owner")), "mark": "", "why": ""}
        dump(p, d)
        say(f"SAVED {a.id}")
    elif a.do == "mark":
        if a.id not in d["results"] or a.mark not in ("right", "wrong", "should-ask"):
            raise Stop("FIX mark a case that has an answer: right, wrong or should-ask.")
        if a.mark != "right" and not a.why:
            raise Stop("FIX say why, in the owner's words (--why). That sentence is the next rule.")
        d["results"][a.id].update(mark=a.mark, why=a.why or "")
        dump(p, d)
        say(f"MARKED {a.id} {a.mark}" + (f'. NEXT turn this into a rule or a card: "{a.why}"' if a.why else ""))
    elif a.do == "page":
        s = conf(root)
        es = s.get("language") == "es"
        ms = [d["results"].get(x["id"], {}).get("mark") or "" for x in d["held"]]
        n, right, wrong, ask = len(ms), ms.count("right"), ms.count("wrong"), ms.count("should-ask")
        if not right + wrong + ask:
            raise Stop("FIX the owner has not marked any case yet.")
        done = right + wrong + ask
        head = (f"{right} de {done} casos reales resueltos como usted lo hizo." if es else f"{right} of {done} real cases handled the way you did.")
        lede = ("Son mensajes reales que la herramienta no había visto. Los errores de abajo son las reglas que faltan." if es else "These are real messages the tool had never seen. The misses below are the rules that are missing.")
        miss = [x for x in d["held"] if d["results"].get(x["id"], {}).get("mark") in ("wrong", "should-ask")]
        lab = (("Bien", "Mal", "Debió preguntar", "Lo que falló, y por qué", "Usted hizo", "La herramienta", "Son pocos casos: es una primera lectura, no una prueba.") if es else ("Right", "Wrong", "Should have asked", "What it missed, and why", "You did", "The tool", "This is a small number of cases: an early read, not proof."))
        pic = '<div class="rp" role="img" aria-label="' + E(f"{right} {lab[0]}, {wrong} {lab[1]}, {ask} {lab[2]}") + '">' + "".join(f'<i class="{ {"right": "", "wrong": "miss", "should-ask": "ask"}.get(m, "open") }"></i>' for m in ms) + "</div>"
        rows = "".join(f'<article><h3>{E(d["results"][x["id"]]["why"])}</h3><p class="sc">{E(x["message"][:220])}</p><div class="two"><div class="sd" style="--h:var(--c1)"><small style="margin-left:0">{E(lab[4])}</small><q>{E(x["owner_did"])}</q></div><div class="sd" style="--h:var(--c2)"><small style="margin-left:0">{E(lab[5])}</small><q>{E(d["results"][x["id"]]["decision"])}</q></div></div></article>' for x in miss)
        body = hero(s["business"], "Prueba con casos reales" if es else "Replay Test", plain(a.today, es), head, lede, "good" if right >= .9 * done else "warn", picture=pic, after=figs([{"label": lab[0], "value": right, "tone": "good"}, {"label": lab[1], "value": wrong, "tone": "bad" if wrong else "good"}, {"label": lab[2], "value": ask, "tone": "warn" if ask else "good"}])) \
            + "<main class=\"in\">" + (f"<section><h2>{E(lab[3])}</h2><div class=vs>{rows}</div></section>" if rows else "") + footer(lab[6] if n < 30 else "", "es" if es else "en") + "</main>"
        out = root / "Replay Test.html"
        write(out, page(f"Replay Test · {s['business']}", body, "es" if es else "en", css=CSS_CARE))
        say(f"RIGHT {right}  WRONG {wrong}  SHOULD HAVE ASKED {ask}  NOT MARKED {n - done}", f"PAGE {out}")


# ---- the owner's voice, the Obsidian view, the desk
def cmd_voice(root, a):
    t = Path(a.file).read_text(encoding="utf-8-sig", errors="replace")
    parts = [x.strip() for x in re.split(r"\n\s*(?:---+|===+)\s*\n", t) if x.strip()]
    if len(parts) < 5:
        raise Stop(f"FIX {len(parts)} replies. It takes five real ones at least, with a line of --- between them.")
    ls = [y for x in parts for y in sentences(x)]
    opens, closes = {}, {}
    for x in parts:
        L_ = [y.strip() for y in x.splitlines() if y.strip()]
        m = re.match(r"(hi|hey|hello|dear|good morning|hola|buen[oa]s \w+|estimad[oa])\b", L_[0], I)
        opens[m[1].lower() if m else "no greeting"] = opens.get(m[1].lower() if m else "no greeting", 0) + 1
        c = L_[-2] if len(L_) > 2 and len(L_[-1].split()) < 4 else ""
        if 0 < len(c.split()) < 5:
            closes[c.rstrip(",")] = closes.get(c.rstrip(","), 0) + 1
    v = {"from": len(parts), "words_per_sentence": round(sum(len(x.split()) for x in ls) / max(1, len(ls)), 1), "sentences": round(len(ls) / len(parts), 1), "short_forms": len(re.findall(r"\w['\u2019](?:s|t|ll|re|ve|m|d)\b", t)) >= len(parts), "exclamation": round(t.count("!") / len(parts), 1),
         "opens_with": max(opens, key=opens.get), "closes_with": max(closes, key=closes.get) if closes else ""}
    s = conf(root)
    s["voice"] = v
    dump(root / "care.json", s)
    say("VOICE " + json.dumps(v, ensure_ascii=False), "NEXT write voice.md: how they open, how they close, three lines only they would write, words they never use. Copy from the real replies. The replies teach the way they talk, never the rules.")


BASE_VIEW = """filters:
  and:
    - file.inFolder("{folder}")
views:
  - type: table
    name: Promises to keep
    filters:
      and:
        - type == "promise"
        - status == "open"
    order: [due, who, what, to, file.name]
    sort:
      - property: due
        direction: ASC
  - type: table
    name: Answers
    filters:
      and:
        - type == "answer"
        - status != "retired"
    order: [question, status, kind, audience, review_by, approved_by, file.name]
    sort:
      - property: review_by
        direction: ASC
  - type: table
    name: Rules
    filters:
      and:
        - type == "rule"
    order: [name, when, do, limit, ask, status, file.name]
  - type: table
    name: Answers waiting for a yes
    filters:
      and:
        - type == "answer"
        - status == "draft"
    order: [question, topic, seen, file.name]
    sort:
      - property: seen
        direction: DESC
  - type: table
    name: Conversations
    filters:
      and:
        - type == "conversation"
    order: [on, situation, channel, used, asked_owner, edited, by, file.name]
    sort:
      - property: on
        direction: DESC
  - type: table
    name: Problems and causes
    filters:
      and:
        - type == "case"
    order: [opened, situation, cause, cost, fixed, repeat, file.name]
    sort:
      - property: opened
        direction: DESC
"""


def cmd_base(root, a):
    v = next((x for x in [root.absolute(), *root.absolute().parents] if (x / ".obsidian").is_dir()), None)
    write(root / "Customer Care.base", BASE_VIEW.format(folder=root.absolute().relative_to(v).as_posix() if v else root.name))
    say("SAVED Customer Care.base" + ("" if v else ". It opens in Obsidian when this folder is inside a vault."))


def cmd_today(root, a):
    s = conf(root)
    es = s.get("language") == "es"
    ops = open_promises(root, a.today)
    late, now, ahead = [x for x in ops if x[0] < a.today], [x for x in ops if x[0] == a.today], [x for x in ops if x[0] > a.today]
    due = [x for x in faults(root, a.today) if x[0] == "DUE"]
    chk = [n for n in notes(root, "cases") if n["m"].get("fixed") != "yes" and day(n["m"].get("check_on")) and day(n["m"]["check_on"]) <= a.today]
    alarm = []
    for p in sorted((root / "work").glob("*/read.json")) if (root / "work").is_dir() else []:
        x = load(p, "read")
        if x.get("lane") == "red" and x.get("red") and x["red"][0] in book.RED and day(x.get("on")) and (a.today - day(x["on"])).days <= 14 and not (p.parent / "logged.json").exists():
            alarm.append(x)
    alarm.sort(key=lambda x: not book.RED[x["red"][0]][3])
    wp = root / "work/waiting.json"
    wait = load(wp, "waiting") if wp.is_file() else {}
    wait = (wait.get("waiting") or []) if isinstance(wait, dict) else wait
    k, d = kept(root, a.today)
    causes = {}
    for n in notes(root, "cases"):
        o = day(n["m"].get("opened"))
        if n["m"].get("cause") and o and (a.today - o).days <= 60:
            same_ = causes.setdefault(flat(n["m"]["cause"]), [])
            if not any(x["m"].get("customer") and x["m"].get("customer") == n["m"].get("customer") and abs((day(x["m"].get("opened")) - o).days) <= 7 for x in same_):
                same_.append(n)
    again = max(causes.values(), key=len, default=[])
    N = lambda n, one, many: f"{n} {one if n == 1 else many}"      # noqa: E731
    if es:
        head = N(len(alarm), "mensaje necesita a una persona ahora.", "mensajes necesitan a una persona ahora.") if alarm else N(len(late), "promesa está atrasada.", "promesas están atrasadas.") if late else N(len(now), "promesa vence hoy.", "promesas vencen hoy.") if now else N(len(wait), "cliente está esperando respuesta.", "clientes están esperando respuesta.") if wait else "Nadie está esperando nada de usted hoy."
        lab = dict(p="Lo que prometió", w="Quién espera", c="¿Quedó bien arreglado?", q="Respuestas por confirmar", kept="Promesas cumplidas, 30 días", late="Atrasadas", wait="Esperando", tool="Atención al cliente", to="para", y="desde", first="Dígaselo antes de que pregunten: escriba ahora con el nuevo día.", cause="Esto ya pasó {n} veces: {c}. Arregle la causa, no el mensaje.")
    else:
        head = N(len(alarm), "message needs a person now.", "messages need a person now.") if alarm else N(len(late), "promise is late.", "promises are late.") if late else N(len(now), "promise is due today.", "promises are due today.") if now else N(len(wait), "customer is waiting for an answer.", "customers are waiting for an answer.") if wait else "Nobody is waiting on you today."
        lab = dict(p="What you promised", w="Who is waiting", c="Did the fix hold?", q="Answers to confirm", kept="Promises kept, 30 days", late="Late", wait="Waiting", tool="Customer Care", to="to", y="since", first="Tell them before they ask: write now, with the new day.", cause="This has happened {n} times: {c}. Fix the cause, not the message.")
    row = lambda c, t, b, i: f'<li class="{c}"><time>{E(t)}</time><b>{E(b)}</b><i>{E(i)}</i></li>'      # noqa: E731
    ps = "".join(row("late" if x[0] < a.today else "now" if x[0] == a.today else "", near_day(x[1]["m"].get("due"), a.today, es), x[1]["m"].get("what"), f"{x[1]['m'].get('who')}" + (f" · {lab['to']} {x[1]['m'].get('to')}" if x[1]["m"].get("to") else "")) for x in late + now + ahead[:8])
    sec = lambda h, inner: f'<section><h2>{E(h)}</h2><ul class="dk">{inner}</ul></section>' if inner else ""      # noqa: E731
    lede = lab["first"] if late else lab["cause"].format(n=len(again), c=again[0]["m"]["cause"]) if len(again) > 1 else ""
    body = hero(s["business"], lab["tool"], plain(a.today, es), head, lede, "bad" if late or alarm else "warn" if now or wait else "good", after=figs([{"label": lab["kept"], "value": f"{k}/{d}" if d else "0", "tone": "good" if d and k == d else "warn" if d else ""}, {"label": lab["late"], "value": len(late), "tone": "bad" if late else "good"}, {"label": lab["wait"], "value": len(wait), "tone": "warn" if wait else "good"}])) \
        + "<main class=\"in\">" + sec("Una persona tiene que atender esto" if es else "A person must take these", "".join(row("late", plain(x["on"], es), book.RED[x["red"][0]][0], x.get("from") or "") for x in alarm)) + sec(lab["p"], ps) + sec(lab["w"], "".join(row("now", x.get("waiting") or x.get("since") or "", x.get("preview") or "", f"{x.get('name') or ''} · {x.get('channel') or ''}") for x in wait[:15])) \
        + sec(lab["c"], "".join(row("", plain(n["m"].get("opened"), es), book.MOMENTS.get(n["m"].get("situation"), book.RED.get(n["m"].get("situation"), ["?"]))[0], n["m"].get("cause") or "") for n in chk)) + sec(lab["q"], "".join(row("", "", f, t) for _, f, t in due)) + footer("", "es" if es else "en") + "</main>"
    out = root / "Care Desk.html"
    write(out, page(f"{lab['tool']} · {s['business']}", body, "es" if es else "en", css=CSS_CARE))
    say(head)
    for x in alarm:
        say(f"A PERSON MUST TAKE THIS {x['id']}: {book.RED[x['red'][0]][0]}, from {x.get('from') or 'someone'} on {x['on']}. Nothing has gone out yet.")
    for t, xs in (("LATE", late), ("TODAY", now), ("TOMORROW", [x for x in ahead if (x[0] - a.today).days == 1])):
        for d_, n in xs:
            say(f"{t} {n['m'].get('due')} {n['m'].get('who')}: {n['m'].get('what')} (to {n['m'].get('to') or 'no one named'})" + (" ONLY IF THEY SAID YES" if n["m"].get("offer") == "yes" else ""))
    for n in chk:
        say(f"CHECK IT HELD {n['file']}")
    if len(again) > 1:
        say(lab["cause"].format(n=len(again), c=again[0]["m"]["cause"]))
    for _, f, t in due:
        say(f"CONFIRM {f}: {t}")
    lp = root / "learning/state.json"
    ready = int((load(lp, "learning") if lp.is_file() else {}).get("open") or 0)
    if ready:
        say(f"LEARNED {ready} thing{'s' * (ready != 1)} waiting for a yes: care_learn.py")
    say(f"KEPT {k} of {d}" if d else "KEPT nothing has come due yet", f"PAGE {out}")


def cmd_new(root, a):
    if (root / "care.json").exists():
        raise Stop(f"FIX {root} is already set up. Change care.json, or use another --dir.")
    if vault_blocked(root.absolute().parent, writing=True):
        raise Stop("FIX this folder is off limits in this vault (VAULT.md). Choose another place.")
    for f in FOLDERS:
        (root / f).mkdir(parents=True, exist_ok=True)
    dump(root / "care.json", {"schema": "studio-care/1", "business": a.business, "owner": a.owner, "language": a.language, "country": a.country.upper(), "currency": a.currency, "hours": "", "phone": a.phone or "", "people": [{"name": a.owner, "handles": ["all"], "reach": ""}],
                              "limits": {"without_asking": a.without_asking}, "channels": ["email", "text", "phone", "review"], "regulated": [], "learning": {"keep": a.learning}, "paused": False})
    write(root / ".gitignore", "work/\nreplay/\nconversations/\nlearning/\n")
    if not a.phone:
        say("LOOK no phone number was given. Ask the owner for the one customers may have, and put it in care.json as phone.")
    say("LOOK every answered conversation is kept here with the names taken out, so the next one is easier. Tell the owner once. They can choose only the questions, or nothing: learning, keep in care.json." if a.learning != "off" else "")
    say(f"READY {root}", "NEXT answer a real message now (care.py read), or build the Truth Report (truth/claims.json, then care.py truth).")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def cmd(name, fn, *args):
        p = sub.add_parser(name)
        for x, k in args:
            p.add_argument(*([x] if isinstance(x, str) else x), **k)
        p.add_argument("--dir", default="CustomerCare")
        p.add_argument("--today", type=dt.date.fromisoformat, default=dt.date.today())
        p.set_defaults(fn=fn)
    cmd("new", cmd_new, ("--business", dict(required=True)), ("--owner", dict(required=True)), ("--country", dict(default="US")), ("--language", dict(default="en", choices=["en", "es"])), ("--currency", dict(default="USD")), ("--phone", {}), ("--learning", dict(default="", choices=["", "full", "questions", "off"])), ("--without-asking", dict(type=float, default=0)))
    cmd("read", cmd_read, ("--file", dict(required=True)), ("--channel", dict(default="email", type=lambda x: DOORS.get(x.lower(), x.lower()), choices=CHANNELS)), ("--from", dict(default="")))
    cmd("hold", cmd_hold, ("work", {}), ("--who", {}), ("--when", {}), ("--by", {}), ("--to", {}), ("--also", dict(action="append")), ("--fact", {}))
    cmd("stop", cmd_stop, ("work", {}), ("topic", {}), ("--why", {}), ("--undo", dict(action="store_true")))
    cmd("keep", cmd_keep, ("question", {}), ("--answer", dict(required=True)), ("--by", {}), ("--kind", dict(default="policy", choices=list(MONTHS_GOOD))), ("--audience", dict(default="public", choices=["public", "inside"])), ("--also", dict(action="append")), ("--not-for", dict(action="append")), ("--source", dict(action="append")))
    cmd("rule", cmd_rule, ("name", {}), ("--when", dict(required=True)), ("--do", dict(required=True)), ("--limit", {}), ("--unless", {}), ("--ask", {}), ("--why", {}), ("--by", {}))
    cmd("approve", cmd_approve, ("files", dict(nargs="+")), ("--by", dict(required=True)))
    cmd("moment", lambda r, a: moment(a.name), ("name", {}))
    cmd("situations", lambda r, a: [say(f"{k}: {v[0]}") for k, v in book.MOMENTS.items()] + [say(f"{k}: {v[0]} (red)") for k, v in book.RED.items()] and None)
    cmd("check", cmd_check, ("work", {}))
    cmd("log", cmd_log, ("work", {}), ("--fixed", dict(choices=["yes", "no", "unknown"])), ("--cause", {}), ("--cost", dict(type=float)), ("--change", {}), ("--sent", {}), ("--as-written", dict(action="store_true")), ("--undo", dict(action="store_true")))
    cmd("promises", cmd_promises, ("do", dict(nargs="?", choices=["keep", "drop", "add"])), ("name", dict(nargs="?")), ("--what", {}), ("--who", {}), ("--by", {}), ("--to", {}))
    cmd("cards", cmd_cards, ("do", dict(nargs="?", choices=["due"])))
    cmd("truth", cmd_truth)
    cmd("replay", cmd_replay, ("do", dict(choices=["pick", "next", "answer", "mark", "page"])), ("id", dict(nargs="?")), ("mark", dict(nargs="?")), ("--file", {}), ("--count", dict(type=int)), ("--seed", dict(type=int)), ("--why", {}))
    cmd("voice", cmd_voice, ("--file", dict(required=True)))
    cmd("base", cmd_base)
    cmd("today", cmd_today)
    cmd("version", lambda r, a: say(f"Customer Care scripts {VERSION}"))
    a = ap.parse_args(argv)
    try:
        return a.fn(Path(a.dir), a) or 0
    except Stop as e:
        say(str(e))
        return 1
    except FileNotFoundError as e:
        say(f"FIX {e.filename} is not there.")
        return 1


def moment(k):
    if k in book.RED:
        b = book.RED[k]
        say(f"{b[0]} (red: a person takes it)", b[7], "Holding line: " + (b[5] or "none. Do not reply."))
    elif k in book.MOMENTS:
        b = book.MOMENTS[k]
        say(b[0], f"ORDER {b[1]}", f"MUST HAVE {b[2]}", f"A PERSON WHEN {b[4]}", f"BEST DOOR {b[5]}")
    else:
        raise Stop("FIX no such moment. The list is: care.py situations")


if __name__ == "__main__":
    sys.exit(main())
