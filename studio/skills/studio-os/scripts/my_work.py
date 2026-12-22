#!/usr/bin/env python3
"""Where a builder left off, and what got used. Kept in their own folder, in .aimomentum-studio/. Nothing goes online.

Run from the folder that holds the Studio File:
  my_work.py show [--lang es]     one answer to "where was I?", from every place that keeps one. Writes nothing.
  my_work.py save --file F --stage draft|ready|blocked|parked|finished --next "..." [--decided "..."]
        --words FILE in place of --next, --decided and --result: {"next": "...", "decided": "...", "result": "..."}. Use it
        whenever the words hold a quote, an apostrophe or a dollar sign, which a terminal would change.
  my_work.py used --file F [--on YYYY-MM-DD] [--result "..."] [--next "..."]
        only when the builder says they used it. Approving a draft is not using it.
  my_work.py moved --file OLD --to NEW
  my_work.py week [--lang es]     the last seven days: worked on, used, waiting, blocked. Writes nothing.
  my_work.py page [--lang es]     My_Work.html, the same on one page

Who keeps what, so no two places hold the same bookmark:
  .aimomentum-studio/work.json              a piece of work, its next step, and whether it was used (this script)
  <project>/continuity/STATE.md     the next step of a long project (the Continuity System)
  autopilot/run.json                how far an Autopilot run got (Autopilot)
  command-day/                      the plan for a day and what got done in it (Command Day)
  Studio File, Build Log        what each session made, and its "Next:" (every session)
show reads them all and gives the newest one that is unfinished. It names the others in a line each. Standard library only.
"""
import argparse, json, os, re, sys, tempfile
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import quote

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

BF, HOME, PAGE = "STUDIO_FILE.md", ".aimomentum-studio", "My_Work.html"
WORK, BEFORE = HOME + "/work.json", HOME + "/work-before.json"
STAGES = ("draft", "ready", "used", "blocked", "parked", "finished")
OPEN = ("draft", "ready", "used", "blocked")
OLD_DAYS = 45
STATES = ("continuity/STATE.md", "claude/STATE.md", "codex/STATE.md")  # one tool, or two tools on one project
PRIVATE = re.compile(r"(^|/)\.|(^|[/_. -])(passwords?|credentials?|api[_ -]?keys?)([/_. -]|$)|\.(key|pem|env)$", re.I)

SAY = {
    "en": {"draft": "Do you want to finish that next step now, or has the plan changed?",
           "ready": "This was ready to use. Did you use it?",
           "used": "You used this. What happened?",
           "used_next": "You used this. Shall we do the next step now?",
           "blocked": "This was stuck. Is it still in the way?",
           "project": "Do you want to carry on with this project now?",
           "autopilot": "Autopilot stopped part-way. Do you want it to carry on?",
           "gap": "{n} of your drafts are waiting for this same thing from you. Do you have it?",
           "log": "Do you want to do that next step now?",
           "old": "That was a while ago. Does it still matter to you?",
           "missing": "I cannot find that file where it was. Did you move it, rename it or delete it?",
           "nothing": "Nothing is marked unfinished. What would you like to finish?",
           "unknown": "I have nothing written down for these seven days. That means I do not know, not that nothing happened. What did you finish or use?",
           "week_used": "Which of these did you actually use this week, if any?",
           "week_done": "What got in the way of the rest?",
           "week_clear": "What is the one thing you want to put to use next week?"},
    "es": {"draft": "¿Quieres terminar ese siguiente paso ahora, o cambió el plan?",
           "ready": "Esto quedó listo para usarse. ¿Ya lo usaste?",
           "used": "Ya usaste esto. ¿Qué pasó?",
           "used_next": "Ya usaste esto. ¿Hacemos ahora el siguiente paso?",
           "blocked": "Esto estaba atorado. ¿Todavía lo está?",
           "project": "¿Quieres seguir con este proyecto ahora?",
           "autopilot": "Autopilot se quedó a medias. ¿Quieres que continúe?",
           "gap": "{n} de tus borradores esperan esto mismo de ti. ¿Lo tienes?",
           "log": "¿Quieres dar ese siguiente paso ahora?",
           "old": "Eso fue hace tiempo. ¿Todavía te importa?",
           "missing": "No encuentro ese archivo donde estaba. ¿Lo moviste, le cambiaste el nombre o lo borraste?",
           "nothing": "No hay nada marcado como pendiente. ¿Qué te gustaría terminar?",
           "unknown": "No tengo nada anotado de estos siete días. Eso quiere decir que no lo sé, no que no pasó nada. ¿Qué terminaste o usaste?",
           "week_used": "¿Cuáles de estos usaste de verdad esta semana, si usaste alguno?",
           "week_done": "¿Qué se interpuso con lo demás?",
           "week_clear": "¿Qué es lo que quieres poner en uso la próxima semana?"}}


def day(text):
    try:
        return date.fromisoformat(str(text)[:10])
    except ValueError:
        return None


def rel(root, name):
    """A path as it is kept: forward slashes, inside this folder, whatever computer wrote it."""
    raw = str(name).strip().replace("\\", "/")
    if os.path.isabs(raw) or re.match(r"^[A-Za-z]:", raw):
        try:
            raw = Path(os.path.realpath(raw)).relative_to(root).as_posix()
        except ValueError:
            raise ValueError("Choose a file inside this folder.")
    parts = [p for p in raw.split("/") if p not in ("", ".")]
    if not parts or ".." in parts:
        raise ValueError("Choose a file inside this folder.")
    return "/".join(parts)


def place(root, name):
    """Where that is on disk. Never through a shortcut, and never anywhere VAULT.md puts off limits."""
    here = root
    for part in name.split("/"):
        here = here / part
        if here.is_symlink():
            raise ValueError(f"{name} is a shortcut. Use the file it leads to.")
    if vault_blocked(here, work=True):
        raise ValueError(f"{name} is off limits in VAULT.md.")
    return here


def text_of(root, name):
    """A file's words, or None. A file that is missing, closed or unreadable is never an error here: it is just not known."""
    try:
        p = place(root, name)
        return p.read_text(encoding="utf-8-sig") if p.is_file() and p.stat().st_size < 4_000_000 else None
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------- the saved place
def sound(state):
    return (isinstance(state, dict) and state.get("version") == 1 and isinstance(state.get("items"), dict)
            and all(isinstance(e, dict) and e.get("stage") in STAGES and day(e.get("date")) for e in state["items"].values())
            and all(isinstance(state.get(k), list) for k in ("history", "uses"))
            and all(isinstance(e, dict) and isinstance(e.get("file"), str) and day(e.get("date")) for e in state["history"] + state["uses"]))


def load(root):
    """(state, note). A damaged file is never overwritten or guessed at: the copy from the save before it is used."""
    empty = {"version": 1, "items": {}, "history": [], "uses": []}
    note = ""
    for name in (WORK, BEFORE):
        if vault_blocked(root / HOME, work=True):
            return empty, "the saved place is off limits in VAULT.md"
        raw = text_of(root, name)
        if raw is None:
            if not (root / WORK).exists() and not (root / BEFORE).exists():
                return empty, ""
        else:
            try:
                state = json.loads(raw)
                if sound(state):
                    return state, note
                if isinstance(state, dict) and isinstance(state.get("version"), int) and state["version"] > 1:
                    raise ValueError("The saved place was written by a newer version. Get the current my_work.py before saving.")
            except json.JSONDecodeError:
                pass
        note = ("the saved place is damaged" if (root / WORK).exists() else "the saved place is missing") + (". This is from the save before it, so the newest change may be missing")
    return empty, "the saved place is damaged, and so is the copy before it. Neither file was touched. Ask the builder where they were"


def write(path, data):
    path.parent.mkdir(exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def store(root, state, note):
    if vault_blocked(root / HOME, work=True) or (root / HOME).is_symlink():
        raise ValueError("The saved place cannot be used here.")
    path = root / WORK
    if note and path.exists():  # keep the damaged file for the builder; never write over it
        path.rename(path.with_name("work-damaged-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".json"))
    elif path.exists():
        write(root / BEFORE, path.read_bytes())
    state["history"] = state["history"][-1000:]
    write(path, (json.dumps(state, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def known(root, state, name):
    """The name this file is already kept under. A Mac or Windows computer does not tell Drafts/ from drafts/."""
    if name in state["items"]:
        return name
    here = root / name
    for k in state["items"]:
        if k.casefold() == name.casefold() and here.exists() and (root / k).exists() and os.path.samefile(here, root / k):
            return k
    return name


def project_of(root, name):
    """The continuity bookmark of the project this file belongs to, or None."""
    parts = name.split("/")[:-1]
    for n in range(len(parts), -1, -1):
        base = "/".join(parts[:n])
        for f in STATES if (root / base / "continuity").is_dir() else ():
            if (root / base / f).is_file():
                return (base + "/" if base else "") + f
    return None


# ---------------------------------------------------------------- every place that holds a "where was I"
def from_work(state):
    items = sorted(((k, e) for k, e in state["items"].items() if e["stage"] in OPEN and not (e["stage"] == "used" and e.get("result") and not e.get("next"))),
                   key=lambda x: (x[1]["date"], x[1].get("n", 0)), reverse=True)
    return [{"kind": "work", "name": k, "stage": e["stage"], "date": e["date"], "decided": e.get("decided", ""), "next": e.get("next", ""),
             "result": e.get("result", "")} for k, e in items]


def folders(root, name):
    try:
        base = place(root, name)
        return sorted(p.name for p in base.iterdir() if p.is_dir() and not p.is_symlink() and not p.name.startswith(".")) if base.is_dir() else []
    except (OSError, ValueError):
        return []


def from_projects(root):
    out = []
    homes = [h for h in [""] + [f"projects/{p}/" for p in folders(root, "projects")[:40]] if (root / h / "continuity").is_dir()]
    for name in [h + s for h in homes for s in STATES]:
        text = text_of(root, name)
        if not text:
            continue
        when = re.search(r"Last updated:\**\s*(\d{4}-\d\d-\d\d)", text)
        step = re.search(r"^#+\s*NEXT ACTION\b[^\n]*\n+(.+?)(?=\n\s*\n|\n#|\Z)", text, re.M | re.S | re.I)
        step = " ".join(step[1].split()) if step else ""
        if step and not step.startswith("<") and not re.match(r"(none|nothing|done)\b", step, re.I):
            out.append({"kind": "project", "name": name, "date": when[1] if when else "", "next": step[:300]})
    return out


def from_autopilot(root):
    try:
        run = json.loads(text_of(root, "autopilot/run.json") or "null")
        steps = [s for s in run["steps"] if isinstance(s, dict)]
    except (ValueError, TypeError, KeyError):
        return []
    when = max([str(s.get("finished") or "") for s in steps] + [str(run.get("started") or "")])[:10]
    if any(s.get("status") == "pending" for s in steps):
        return [{"kind": "autopilot", "name": "autopilot/run.json", "date": when, "next": "Run autopilot"}]
    waits = {}
    for s in steps:
        for g in {re.sub(r"[^\w ]", "", str(g)).strip().casefold(): str(g) for g in s.get("gaps") or []}.items():
            waits.setdefault(g[0], [g[1], 0])[1] += len(s.get("outputs") or [1])
    top = max(waits.values(), key=lambda x: x[1], default=None)
    if top and top[1] > 1:
        return [{"kind": "gap", "name": "autopilot/drafts", "date": when, "next": top[0], "n": top[1]}]
    return []


def log_rows(root):
    text = text_of(root, BF) or ""
    part = re.split(r"^## 8\. Build Log[^\n]*$", text, maxsplit=1, flags=re.M)
    rows = []
    for line in (re.split(r"^## ", part[1], flags=re.M)[0] if len(part) > 1 else "").splitlines():
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        if len(cells) >= 4 and day(cells[0]):
            rows.append(cells + [""] * (6 - len(cells)))
    return sorted(rows, key=lambda r: r[0][:10])  # a stable sort: two on one day keep the order they were added


def from_log(root):
    rows = log_rows(root)
    if not rows:
        return []
    r = rows[-1]
    step = re.search(r"\b(?:Next|Siguiente|Sigue):\s*(.+)$", r[5] or r[-1], re.I)
    return [{"kind": "log", "name": r[1], "date": r[0][:10], "made": r[2], "next": step[1].strip() if step else ""}]


def find_moved(root, name):
    """Where a file of the same name is now. Names only: nothing is opened, and a folder that is off limits is not entered."""
    if vault_blocked(root):
        return []
    want, seen, out = name.split("/")[-1].casefold(), 0, []
    for here, dirs, files in os.walk(root):
        depth = len(Path(here).relative_to(root).parts)
        dirs[:] = [d for d in sorted(dirs) if depth < 5 and not d.startswith(".") and d not in ("node_modules", "backups", "answer-backups")
                   and not (Path(here) / d).is_symlink() and not vault_blocked(Path(here) / d)]
        seen += len(files)
        out += [(Path(here) / f).relative_to(root).as_posix() for f in files if f.casefold() == want]
        if seen > 20000 or len(out) >= 3:
            break
    return out[:3]


# ---------------------------------------------------------------- what the builder is told
def cmd_show(root, a):
    say = SAY[a.lang]
    state, note = load(root)
    if note:
        print("LOOK  " + note)
    log = from_log(root)
    all_ = from_work(state) + from_autopilot(root) + from_projects(root) + [x for x in log if x["next"]]
    # Newest first. On the same day the builder's own saved place comes first, then the order above.
    all_ = [x for _, x in sorted(enumerate(all_), key=lambda p: (-(day(p[1]["date"]) or date.min).toordinal(), p[0]))]
    if not all_:
        if log:
            print(f"LAST  {log[0]['name']}, {log[0]['date']}" + (f": {log[0]['made']}" if log[0]["made"] else ""))
        print("ASK  " + say["nothing"])
        print("THEN  Give the one next build as the navigator does." if text_of(root, BF) else "THEN  There is no Studio File in this folder. Ask once where they keep it, or take them as new.")
        return
    x = all_[0]
    kind = {"work": x.get("stage", ""), "project": "project", "autopilot": "Autopilot run", "gap": f"{x.get('n')} drafts wait for the same thing", "log": "session"}[x["kind"]]
    when = next((u["date"] for u in reversed(state["uses"]) if u["file"] == x["name"]), x["date"]) if x.get("stage") == "used" else x["date"]
    print(f"LAST  {x['name']} ({kind}), {when or 'no date'}")
    if x.get("decided"):
        print("DECIDED  " + x["decided"])
    if x.get("result"):
        print("RESULT  " + x["result"])
    if x["next"]:
        print("NEXT  " + x["next"])
    ask = {"work": {"used": "used_next" if x.get("result") else "used"}.get(x.get("stage"), x.get("stage")), "log": "log"}.get(x["kind"], x["kind"])
    if x["kind"] == "work" and x["stage"] != "used" and not (root / x["name"]).is_file():
        ask = "missing"
        for f in find_moved(root, x["name"]):
            print(f'FOUND  {f} has the same name. If the builder says that is it: my_work.py moved --file "{x["name"]}" --to "{f}"')
    elif (day(x["date"]) or date.today()) < date.today() - timedelta(days=OLD_DAYS):
        ask = "old"
    print("ASK  " + say[ask].format(n=x.get("n")))
    for y in all_[1:5]:
        print(f"ALSO  {y['name']}, {y['date'] or 'no date'}: {(y['next'] or y.get('stage', ''))[:120]}")


def put(root, state, name, stage, when, **more):
    old = state["items"].get(name, {})
    entry = {"stage": stage, "date": date.today().isoformat(), "n": 1 + max([e.get("n", 0) for e in state["items"].values()] or [0])}
    for k in ("next", "decided", "result"):
        entry[k] = more[k].strip() if more.get(k) is not None else old.get(k, "")
    state["items"][name] = entry
    state["history"].append({"date": when, "file": name, "stage": stage})
    return entry


def deliverable(root, state, name, gone_ok=False):
    name = rel(root, name)
    if PRIVATE.search("/" + name) or name == BF:
        raise ValueError("Choose a piece of work, not a settings file, a key or the Studio File.")
    p = place(root, name)
    name = known(root, state, name)
    if not p.is_file() and not (gone_ok and name in state["items"]):
        raise ValueError(f"{name} is not in this folder. Save the work as a file first, then keep the place.")
    return name


def cmd_save(root, a):
    state, note = load(root)
    name = deliverable(root, state, a.file, gone_ok=a.stage in ("parked", "finished"))
    if a.stage == "used":
        raise ValueError("Only the builder can say a piece was used. When they do: my_work.py used --file ...")
    owner = project_of(root, name)
    if owner and a.stage in OPEN:
        raise ValueError(f"This file belongs to a project that already keeps its place in {owner}. Put the next step there, so there is only one.")
    if a.stage in OPEN and not (a.next or "").strip():
        raise ValueError("Give the one next step (--next).")
    put(root, state, name, a.stage, date.today().isoformat(), next=a.next if a.stage in OPEN else "", decided=a.decided)
    store(root, state, note)
    print(f"SAVED  {name} is {a.stage}. Kept in {HOME}/ in this folder, and nowhere else")
    for y in from_work(state):
        if y["name"] != name:
            print(f"ALSO  {y['name']} is still open ({y['stage']}). If the builder has dropped it, save it as parked")


def cmd_used(root, a):
    state, note = load(root)
    name = deliverable(root, state, a.file, gone_ok=True)
    when = day(a.on) if a.on else date.today()
    if not when or when > date.today():
        raise ValueError("Give the day it was used as YYYY-MM-DD, today or earlier.")
    same = next((u for u in state["uses"] if u["file"] == name and u["date"] == when.isoformat()), None)
    if same is None:
        state["uses"].append({"file": name, "date": when.isoformat(), "result": (a.result or "").strip()})
    elif a.result:
        same["result"] = a.result.strip()
    old = state["items"].get(name, {})
    owner = project_of(root, name)
    put(root, state, name, "finished" if old.get("stage") == "finished" else "used", when.isoformat(), result=a.result, next="" if owner else a.next or "")
    store(root, state, note)
    print(f"SAVED  {name} was used on {when.isoformat()}")


def cmd_moved(root, a):
    state, note = load(root)
    old = known(root, state, rel(root, a.file))
    if old not in state["items"]:
        raise ValueError(f"{old} is not a saved piece of work.")
    new = deliverable(root, state, a.to)
    if new != old and new in state["items"]:
        raise ValueError(f"{new} is already saved as its own piece of work. Park the one that is not needed.")
    state["items"][new] = state["items"].pop(old)
    for e in state["history"] + state["uses"]:
        if e["file"] == old:
            e["file"] = new
    store(root, state, note)
    print(f"SAVED  {old} is now {new}. Its history came with it")


def week_of(root, state):
    end = date.today()
    start = end - timedelta(days=6)
    inside = lambda e: start <= day(e["date"]) <= end  # noqa: E731
    uses = {}
    for u in filter(inside, state["uses"]):
        uses.setdefault(u["file"], []).append(u)
    done = []
    for i in range(7):
        try:
            plan = json.loads(text_of(root, f"command-day/days/{(start + timedelta(days=i)).isoformat()}.json") or "{}")
            tasks = [plan.get("top")] + list(plan.get("next") or []) + list(plan.get("later") or [])
            done += [" ".join(str(t["title"]).split())[:120] for t in tasks if isinstance(t, dict) and t.get("done") and t.get("title")]
        except (ValueError, TypeError, AttributeError):
            pass
    now = state["items"]
    return {"from": start, "to": end, "worked": list(dict.fromkeys(e["file"] for e in filter(inside, state["history"]))), "uses": uses,
            "ready": [k for k, e in now.items() if e["stage"] == "ready"], "blocked": [k for k, e in now.items() if e["stage"] == "blocked"],
            "done": list(dict.fromkeys(done)), "sessions": [r for r in log_rows(root) if start <= day(r[0]) <= end]}


def cmd_week(root, a):
    say = SAY[a.lang]
    state, note = load(root)
    if note:
        print("LOOK  " + note)
    w = week_of(root, state)
    print(f"WEEK  {w['from']} to {w['to']}")
    for r in w["sessions"]:
        print(f"SESSION  {r[1]}, {r[0][:10]}" + (f": {r[2]}" if r[2] else ""))
    for label, names in (("WORKED ON", w["worked"]), ("READY, NOT USED YET", w["ready"]), ("BLOCKED", w["blocked"]), ("DONE, FROM THE DAY PLANS", w["done"])):
        for n in names:
            print(f"{label}  {n}" + (f": {state['items'][n]['next']}" if label == "BLOCKED" and state["items"][n].get("next") else ""))
    for n, us in w["uses"].items():
        print(f"USED  {n}, {', '.join(u['date'] for u in us)}" + "".join(f": {u['result']}" for u in us if u.get("result")))
    if not (w["worked"] or w["uses"] or w["done"] or w["sessions"]):
        print("USED COUNT  unknown")
        print("ASK  " + say["unknown"])
        return
    print("USED COUNT  " + (str(len(w["uses"])) + ", as the builder confirmed" if w["uses"] else "unknown until the builder says"))
    print("ASK  " + say["week_used" if not w["uses"] else "week_done" if w["ready"] or w["blocked"] else "week_clear"])


PAGE_CSS = """
.road{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));margin:46px 0 0;position:relative}.road:before{content:"";position:absolute;left:0;right:0;top:12px;height:4px;border-radius:9px;background:linear-gradient(90deg,var(--c2),var(--cyan) 38%,var(--mint) 70%,color-mix(in srgb,var(--mint) 25%,transparent))}.stop{padding:44px 22px 0 0;position:relative;overflow-wrap:break-word}.stop:before{content:"";position:absolute;left:0;top:0;width:28px;height:28px;border-radius:50%;background:var(--bg2);border:5px solid var(--h);box-shadow:0 0 0 6px var(--bg2)}.stop.on:before{background:var(--h);box-shadow:0 0 0 6px var(--bg2),0 0 60px 12px color-mix(in srgb,var(--h) 65%,transparent)}
.stop b{display:block;font:700 clamp(36px,5vw,60px)/1 var(--fh);letter-spacing:-.045em}.stop.nil b{color:var(--mute)}.stop h2{font:600 17px/1.3 var(--fb);letter-spacing:0;color:var(--ink2);margin:3px 0 10px}.stop p{margin:0;padding:5px 0;font-size:15.5px;line-height:1.35;color:var(--ink2);overflow-wrap:anywhere}.stop p.now{color:var(--ink);font-weight:650}
.resume{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:18px 44px;align-items:center;margin:40px 0 40px;padding:26px 32px;border-radius:var(--r);border:1px solid color-mix(in srgb,var(--cyan) 40%,transparent);background:linear-gradient(110deg,color-mix(in srgb,var(--cyan) 17%,transparent),transparent 70%),var(--field)}.resume p{margin:0;color:var(--ink2);overflow-wrap:anywhere}.resume a{font-weight:640;font-size:19px;display:inline-block;padding:5px 0}.resume .say b{display:block;font:680 clamp(23px,3vw,34px)/1.15 var(--fh);letter-spacing:-.028em;color:var(--ink);margin-top:4px}.resume.one{grid-template-columns:minmax(0,1fr)}
.lst{list-style:none;margin:0;padding:0}.lst li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 26px;align-items:baseline;padding:15px 0;border-top:1px solid var(--line);font-size:18px;overflow-wrap:anywhere}.lst a{display:inline-block;padding:4px 0;font-weight:600}.lst span{color:var(--mute);font-size:15.5px}.lst p{grid-column:1/-1;margin:0;color:var(--ink)}.none{color:var(--ink2);margin:0}
@media screen and (max-width:700px){.road{grid-template-columns:minmax(0,1fr);margin-top:30px}.road:before{left:12px;right:auto;top:0;bottom:0;width:4px;height:auto;background:linear-gradient(var(--c2),var(--cyan) 38%,var(--mint) 80%)}.stop{padding:0 0 26px 50px}.stop b{display:inline;font-size:30px;margin-right:9px}.stop h2{display:inline}.stop p:first-of-type{margin-top:6px}.resume{grid-template-columns:minmax(0,1fr);padding:22px}.lst li{grid-template-columns:minmax(0,1fr)}}
@media print{.road{margin-top:9px}.road:before{top:5px;height:2px}.stop{padding:16px 9px 0 0}.stop:before{width:12px;height:12px;border-width:2px;box-shadow:none!important}.stop b{font-size:16pt}.stop h2{font-size:8.4pt;margin:0 0 2px}.stop p{font-size:7.8pt;padding:1px 0}.resume{margin:9px 0;padding:6px 11px;border-radius:8px;gap:3px 16px}.resume a{font-size:9.4pt;padding:0}.resume .say b{font-size:12pt;margin:0}.lst li{font-size:9pt;padding:3px 0;break-inside:avoid}.lst a{padding:0}.lst span{font-size:8pt}}
"""


def cmd_page(root, a):
    es = a.lang == "es"
    t = lambda en, sp: sp if es else en  # noqa: E731
    state, note = load(root)
    w, open_ = week_of(root, state), from_work(state)
    months = "ene feb mar abr may jun jul ago sep oct nov dic".split() if es else "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    nice = lambda d: f"{day(d).day} {months[day(d).month - 1]} {day(d).year}" if es else f"{months[day(d).month - 1]} {day(d).day}, {day(d).year}"  # noqa: E731
    stage = dict(zip(STAGES, ("borrador", "listo, sin usar", "usado", "atorado", "en pausa", "terminado") if es else ("draft", "ready, not used yet", "used", "stuck", "parked", "finished")))
    def link(n):
        shown = E(n.split("/")[-1])
        return f'<a href="{E(quote(n))}">{shown}</a>' if (root / n).is_file() else f'{shown} {t("(moved or deleted)", "(movido o borrado)")}'
    first = open_[0] if open_ else None
    items = sorted(state["items"].items(), key=lambda x: (x[1]["date"], x[1].get("n", 0)), reverse=True)
    rows = "".join(f'<li><div>{link(k)}</div><span>{stage[e["stage"]]} · {nice(e["date"])}</span></li>' for k, e in items)
    used = "".join(f'<li><div>{link(n)}</div><span>{", ".join(nice(u["date"]) for u in us)}</span>' + "".join(f"<p>{E(u['result'])}</p>" for u in us if u.get("result")) + "</li>" for n, us in w["uses"].items())
    # The picture: how far each saved piece has come, from a draft to something they used. Counted from the saved place, nothing else.
    stops = ((("draft", "blocked"), "--c2", t("being made", "en proceso")), (("ready",), "--cyan", t("ready, not used yet", ("listos, sin usar", "listo, sin usar"))), (("used",), "--mint", t("used", ("usados", "usado"))), (("finished", "parked"), "--mute", t("finished or parked", ("terminados o en pausa", "terminado o en pausa"))))
    road = ""
    for stages, hue, word in stops:
        here = [(k, e) for k, e in items if e["stage"] in stages]
        word = word[len(here) == 1] if isinstance(word, tuple) else word
        names = "".join(f'<p{" class=now" if first and k == first["name"] else ""}>{E(k.split("/")[-1])}{" · " + stage["blocked"] if e["stage"] == "blocked" else ""}</p>' for k, e in here[:4])
        more = f'<p>{t("and", "y")} {len(here) - 4} {t("more, below", "más, abajo")}</p>' if len(here) > 4 else ""
        road += f'<div class="stop{" on" if first and first["stage"] in stages else ""}{"" if here else " nil"}" style="--h:var({hue})"><b>{len(here)}</b><h2>{word}</h2>{names}{more}</div>'
    step = (first["next"] or stage[first["stage"]].capitalize()) if first else ""
    short = len(step) <= 130
    head = (step if short else t("Pick up where you stopped.", "Retoma donde te detuviste.")) if first else t("Nothing is waiting.", "No hay nada pendiente.")
    lede = (("" if short else step + " ") + (t("Where I left off, ", "Dónde me quedé, ") + nice(first["date"]) + ".")) if first else t("Every piece you saved is used, finished or parked.", "Todo lo que guardaste está usado, terminado o en pausa.") if items else ""
    left = f'<div>{link(first["name"])}<p>{E(first["decided"])}</p></div>' if first else ""
    pick = f'<div class="resume{"" if left else " one"}">{left}<p class="say">{t("To pick this up, say:", "Para retomarlo, di:")}<b>{t("“Continue my work”", "“Continúa mi trabajo”")}</b></p></div>'
    top = hero(t("My work", "Mi trabajo"), t("kept on this computer only", "se guarda solo en esta computadora"), nice(date.today().isoformat()), head, lede, "calm", picture=f'<div class="road">{road}</div>' if items else "", after=pick)
    body = (top + f'<main class="in"><h2>{t("Used in the last seven days", "Usado en los últimos siete días")}</h2>'
            + (f'<ul class="lst">{used}</ul>' if used else f'<p class="none">{t("Nothing written down. That means not known, not zero.", "Nada anotado. Eso quiere decir que no se sabe, no que sea cero.")}</p>')
            + (f'<h2>{t("Everything saved", "Todo lo guardado")}</h2><ul class="lst">{rows}</ul>' if rows else "") + footer(lang=a.lang) + "</main>")
    csp = "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'\">"      # the page runs no script and loads nothing
    body = page(t("My work", "Mi trabajo"), body, a.lang, css=PAGE_CSS).replace("<title>", csp + "<title>", 1)
    if vault_blocked(root / PAGE, work=True) or (root / PAGE).is_symlink():
        raise ValueError("The page cannot be written here.")
    write(root / PAGE, body.encode("utf-8"))
    print(f"SAVED  {PAGE} in this folder. The builder opens it by double-clicking it")


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=("show", "save", "used", "moved", "week", "page"))
    ap.add_argument("--root", type=Path, default=Path.cwd(), help="the folder that holds the Studio File")
    ap.add_argument("--lang", choices=("en", "es"), default="en")
    ap.add_argument("--stage", choices=STAGES)
    ap.add_argument("--words", type=Path)
    for o in ("file", "to", "next", "decided", "result", "on"):
        ap.add_argument("--" + o)
    a = ap.parse_args()
    if a.action in ("save", "used", "moved") and not a.file or a.action == "save" and not a.stage or a.action == "moved" and not a.to:
        ap.error({"save": "save needs --file and --stage", "used": "used needs --file", "moved": "moved needs --file and --to"}[a.action])
    if a.words:
        said = json.loads(a.words.read_text(encoding="utf-8-sig"))
        if not isinstance(said, dict) or not all(k in ("next", "decided", "result") and isinstance(v, str) for k, v in said.items()):
            raise ValueError('The words file holds only "next", "decided" and "result", each as text.')
        for k, v in said.items():
            setattr(a, k, v)
    for k in ("next", "decided", "result"):
        if len(getattr(a, k) or "") > 600:
            raise ValueError(f"Keep --{k} to a line or two. The work itself stays in its own file.")
    {"show": cmd_show, "save": cmd_save, "used": cmd_used, "moved": cmd_moved, "week": cmd_week, "page": cmd_page}[a.action](a.root.resolve(strict=True), a)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as why:
        sys.exit(f"STOPPED  {why}")
