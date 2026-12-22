#!/usr/bin/env python3
"""Command Day pages: the Today page, the Week page and the CEO Day page, each one static file for the builder to read.

Commands (run from the folder that holds the Studio File):
  python3 day_today.py check command-day/days/2026-12-15.json [--file STUDIO_FILE.md] [--log command-day/log.json]
  python3 day_today.py build-day command-day/days/2026-12-15.json command-day/Today-2026-12-15.html [--low-energy] [--file F] [--log L]
  python3 day_today.py build-week command-day/weeks/2026-W51.json command-day/Week-2026-W51.html
  python3 day_today.py build-month command-day/months/2026-12.json command-day/CEO-Day-2026-12.html

build-day runs day_check.py's plan and writes rules first and builds nothing while any FIX stands. LOOK lines go at the
top of the page in plain words (the 30-day lock question is asked in the chat, never on the page). The plan is shown once;
each meeting with others is one line with its prep words to copy. When the calendar cannot take the focus blocks from
here, it also writes command-day/Focus-<date>.ics beside the page: one file the builder opens to add them in Outlook,
Apple Calendar or Google. --low-energy (or a plan made with --low-energy) builds one card: the one thing, why it pays,
the first step, the day's meetings with others (one line each), and the yes or no line. The Week and CEO Day pages are built from the records day_log.py wrote;
their words are checked by the same text rules.

The pages are phone first (390 px, nothing sideways), nothing is loaded from the internet, and the only script copies
text. Calendar titles are the calendar's words: they are shown in quotes, escaped, and never followed. A page sends
nothing and changes nothing; it approves nothing either (a yes is said in the chat).

Output follows the checker: FIX lines, LOOK lines, the totals, then exactly one NEXT line. Exit 0 when the page was
built (or would be), 1 when something must be fixed, 2 when the command itself is wrong.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
for _s in (sys.stdout, sys.stderr):  # a Windows pipe writes cp1252, which cannot print an emoji in a calendar title
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
import datetime, os, re  # noqa: E402
from pathlib import Path  # noqa: E402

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

VERSION = "1.3"
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import day_check as dc  # noqa: E402
except ImportError:
    dc = None
if getattr(dc, "VERSION", None) != VERSION:
    print("day_check.py is missing beside this script, or it is from another version of Command Day. Nothing was changed.")
    print("NEXT: Set up Command Day on this computer again (SKILL.md, Set up on this computer), then run this again.")
    sys.exit(2)

LABEL = "Your plan. Change anything."
FOOTER = "This page is a file on your own computer. It sends nothing and changes nothing. Nothing on it promises results."
NEEDS_YES = dc.NEEDS_YES
ROUTES = dc.ROUTE_WORDS
STARTS = {"ai-now": "Draft this for me now: \"{}\"", "routine": "Set this to run, reading and drafting only: \"{}\"",
          "build-it": "Build it", "agent-forge": "Make me an agent"}
# Each copy button says what it copies (no inside ids such as H1).
COPIES = {"ai-now": "Copy the words to start the draft", "routine": "Copy the words to set it to run",
          "build-it": "Copy the brief for Build It", "agent-forge": "Copy the brief for Agent Forge"}
# LOOK lines written for the assistant, said again for the builder
BUILDER = {"shame": "Some words in the plan may read as blame. Say them as carried forward.",
          "overload": "This plan fills more than 70% of your free time. Keep it only if you chose it.",
          "payoff": "The number in why it pays was not checked against your Studio File. Check it is the one written there."}
# One line after the meetings: where the follow-up goes (references/delegation.md, section 5).
FOLLOW_UP = ('<p class="note" id="follow-up">After your meetings, to follow up: say "Build my follow-up system" (Decision Machine), '
             'or "Never miss a lead" for the replies that go out when you cannot answer.</p>')
KILL_WORDS = {"stopped": "Stop", "paused": "Pause", "shelved": "Shelve", "cut": "Cut"}


def s(x):
    return x.strip() if isinstance(x, str) else ""


# --- the shell -----------------------------------------------------------------------------------------------------

# Calm on purpose: this page never shows red (SKILL.md, Voice), so the look's alarm color is worn as its gold.
CALM = dict(HOUSE, **{k: dict(HOUSE[k], **{"--red": HOUSE[k]["--gold"]}) for k in ("screen", "paper", "inked")})
PAGE_CSS = """
pre,code{font-family:var(--fb)}p{margin:0 0 10px}.rough{border-color:color-mix(in srgb,var(--cyan) 60%,transparent);color:var(--cyan)}h2 .hint{font:400 16px/1.4 var(--fb);letter-spacing:0;color:var(--mute)}
.facts{display:grid;grid-template-columns:minmax(0,.62fr) minmax(0,1.3fr) minmax(0,.9fr);margin:26px 0 0;gap:0 34px}.facts.two{grid-template-columns:minmax(0,.6fr) minmax(0,1.4fr)}.facts>div{border-top:1px solid var(--line);padding-top:12px}.facts dt{color:var(--mute);font-size:15px}.facts dd{margin:2px 0 0;font:620 clamp(18px,2vw,22px)/1.3 var(--fh);letter-spacing:-.018em;color:var(--ink);overflow-wrap:break-word}.facts .at dd{font-size:clamp(30px,4.2vw,46px);line-height:1.05;letter-spacing:-.04em;color:var(--cyan)}.facts .at.lng dd{font-size:clamp(20px,2.3vw,26px);line-height:1.2;letter-spacing:-.02em}
.band{position:relative;height:clamp(120px,15vw,176px);margin:44px 0 0;border-bottom:3px solid color-mix(in srgb,var(--cyan) 70%,transparent)}.band i{position:absolute;bottom:0;border-radius:9px 9px 0 0;min-width:5px}.band .ev{height:40%;background:color-mix(in srgb,var(--c2) 30%,var(--bg2));border:1.5px solid color-mix(in srgb,var(--c2) 75%,transparent);border-bottom:0}.band .rest{height:20%;border:1.5px dashed color-mix(in srgb,var(--mute) 80%,transparent);border-bottom:0}.band .fo{height:62%;background:linear-gradient(var(--c6),color-mix(in srgb,var(--c6) 40%,var(--bg2)))}
.band .top1{height:100%;background:linear-gradient(var(--hi),var(--cyan) 34%,color-mix(in srgb,var(--cyan) 45%,var(--bg2)));box-shadow:0 0 70px color-mix(in srgb,var(--cyan) 55%,transparent)}.hrs{position:relative;height:27px;color:var(--ink2);font-size:14px}.hrs span{position:absolute;top:6px;transform:translateX(-50%);white-space:nowrap}.hrs span:first-child{transform:none}.hrs span:last-child{transform:translateX(-100%)}
.leg{display:flex;flex-wrap:wrap;gap:6px 22px;color:var(--mute);font-size:14.5px;padding:14px 0 30px;margin:0}.leg i{display:inline-block;width:13px;height:13px;border-radius:4px;margin-right:8px;vertical-align:-1px}.leg .top1{background:var(--cyan)}.leg .fo{background:var(--c6)}.leg .ev{background:color-mix(in srgb,var(--c2) 30%,var(--bg2));border:1.5px solid var(--c2)}.leg .rest{border:1.5px dashed var(--mute)}
.also{border-top:1px solid var(--line);margin-top:30px;padding:18px 0 34px;color:var(--ink2);font-size:18px}.also .note{font-size:16px}.also ul{list-style:none;margin:0 0 14px;padding:0}.also li{padding:4px 0;color:var(--ink)}.yesno{font:640 clamp(20px,2.4vw,26px)/1.3 var(--fh);letter-spacing:-.02em;color:var(--ink);margin:22px 0 0}
.nx{list-style:none;margin:0;padding:0;counter-reset:n}.nx li{counter-increment:n;display:grid;grid-template-columns:minmax(0,1fr);padding:16px 0 16px 52px;position:relative;border-top:1px solid var(--line);font:640 clamp(20px,2.4vw,26px)/1.28 var(--fh);letter-spacing:-.02em;overflow-wrap:break-word}.nx li:before{content:counter(n);position:absolute;left:0;top:13px;font-weight:700;font-size:32px;line-height:1.15;color:var(--cyan)}
.day{list-style:none;margin:0;padding:0}.day li{display:grid;grid-template-columns:12.4em minmax(0,1fr);gap:2px 26px;padding:14px 0 14px 20px;border-top:1px solid var(--line);position:relative;font-size:18px;overflow-wrap:break-word}.day li:before{content:"";position:absolute;left:0;top:16px;bottom:16px;width:5px;border-radius:9px;background:color-mix(in srgb,var(--c2) 75%,transparent)}.day .when{color:var(--ink2)}.day .tag{display:block;color:var(--mute);font-size:15px;font-weight:400;letter-spacing:0;margin-top:2px}.day .focus .what{font-weight:650}.day .focus:before{background:var(--c6)}.day .focus.first:before{background:var(--cyan);box-shadow:0 0 20px var(--cyan)}.day .open:before,.day .lunch:before{background:none;border-left:3px dashed var(--mute)}
.plain{margin:0;padding:0 0 0 1.3em}.plain li{padding:6px 0;overflow-wrap:break-word;font-size:18px}.plain li::marker{color:var(--cyan)}.numbered{list-style:none;padding:0}.numbered li{padding:13px 0;border-top:1px solid var(--line)}.numbered b{color:var(--cyan);font-size:20px;margin-right:5px}.numbered .note{display:block;margin:2px 0 0}
.panel{border:1px solid color-mix(in srgb,var(--cyan) 34%,transparent);border-radius:var(--r);padding:clamp(20px,3.4vw,38px);margin-top:clamp(38px,5vw,60px);background:radial-gradient(90% 130% at 100% 0%,color-mix(in srgb,var(--cyan) 18%,transparent),transparent 62%),var(--bg2)}.panel h2{margin:0 0 8px}.panel.looks{border-color:color-mix(in srgb,var(--gold) 55%,transparent);background:color-mix(in srgb,var(--gold) 9%,var(--bg2))}.panel>p{color:var(--ink2);max-width:70ch}.panel>.words{max-width:none;color:var(--ink)}.sec>.note{margin:0 0 14px}.sec>ol+.note{margin:12px 0 0}.panel ol{margin:12px 0 0}
.words{font:18px/1.55 var(--fb);background:var(--field);border:1px solid var(--line);border-radius:14px;padding:15px 19px;margin:12px 0 0;white-space:pre-wrap;overflow-wrap:anywhere;color:var(--ink)}.row{margin-top:14px}.btn{display:inline-flex;align-items:center;text-decoration:none;text-align:left;padding:8px 20px;line-height:1.3}a.btn{background:var(--cyan);color:var(--onfill)}
.off>article{border-top:1px solid var(--line);padding:22px 0;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.15fr);gap:10px 44px}.off h3{margin:0 0 4px;font-size:21px;line-height:1.25}.off p{color:var(--ink2)}.off .words{margin-top:0;color:var(--ink)}.brief{margin-top:12px}.brief summary,.later summary{cursor:pointer;min-height:44px;display:flex;align-items:center;gap:12px;list-style:none;font-weight:600}.brief summary::-webkit-details-marker,.later summary::-webkit-details-marker{display:none}.brief summary:before,.later summary:before{content:"";flex:none;width:9px;height:9px;border:solid var(--cyan);border-width:0 3px 3px 0;transform:rotate(-45deg);margin:0 5px 0 3px}.brief[open] summary:before,.later[open] summary:before{transform:rotate(45deg)}.later summary{flex-wrap:wrap;gap:4px 12px;font:680 clamp(22px,2.8vw,30px)/1.2 var(--fh);letter-spacing:-.025em}.later{border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:16px 0;margin-top:clamp(38px,5vw,60px)}.later .hint{font:400 16px/1.4 var(--fb);letter-spacing:0;color:var(--mute)}.later .plain{margin:10px 0 6px}
.duo{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 50px}.duo p{font-size:18px}.preps{list-style:none;margin:0;padding:0}.preps li{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px 20px;border-top:1px solid var(--line);padding:13px 0;font-size:18px;overflow-wrap:break-word}.preps li>span:first-child{flex:1 1 250px;font-weight:560}#follow-up{margin-top:18px}
.wins{list-style:none;margin:30px 0 0;padding:0 0 34px}.wins li{position:relative;padding:20px 0 20px 66px;border-top:1px solid var(--line);font:650 clamp(22px,3.1vw,35px)/1.2 var(--fh);letter-spacing:-.028em;overflow-wrap:break-word}.wins li:before{content:"";position:absolute;left:0;top:18px;width:42px;height:42px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#fff,var(--mint) 55%);box-shadow:0 0 44px color-mix(in srgb,var(--mint) 60%,transparent)}.wins li:after{content:"";position:absolute;left:12px;top:31px;width:16px;height:8px;border:solid #06281b;border-width:0 0 3.5px 3.5px;transform:rotate(-45deg)}.none{padding:0 0 34px;font-size:20px;color:var(--ink2)}
.lockd{list-style:none;margin:32px 0 0;padding:0;display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));gap:5px}.lockd li{height:clamp(54px,7vw,82px);border-radius:7px;display:grid;place-items:center;font:600 clamp(13px,1.5vw,16px)/1 var(--fh);background:color-mix(in srgb,var(--cyan) 17%,var(--bg2));color:var(--ink2)}.lockd .m{background:var(--cyan);color:var(--onfill);box-shadow:0 0 44px color-mix(in srgb,var(--cyan) 60%,transparent)}.ends{display:flex;justify-content:space-between;color:var(--ink2);font-size:15px;margin:10px 0 0}.hbtn{padding:18px 0 34px}.hbtn .row{margin:0}
.say1{font:640 clamp(22px,3vw,34px)/1.22 var(--fh);letter-spacing:-.028em;overflow-wrap:break-word}.kills{list-style:none;margin:0;padding:0}.kills li{display:grid;grid-template-columns:7.2em minmax(0,1fr) auto;gap:4px 22px;align-items:baseline;border-top:1px solid var(--line);padding:16px 0;font-size:18px}.kills b{color:var(--gold);font-weight:620}.kills s{font:640 clamp(20px,2.5vw,28px)/1.2 var(--fh);letter-spacing:-.022em;color:var(--ink2);text-decoration-thickness:2px;text-decoration-color:var(--gold);overflow-wrap:break-word}.kills .note{margin:0}
@media screen and (max-width:700px){.facts,.facts.two,.duo,.off>article{grid-template-columns:minmax(0,1fr)}.facts>div+div{margin-top:14px}.day li{grid-template-columns:minmax(0,1fr)}.hrs span:nth-child(even){display:none}.lockd{grid-template-columns:repeat(10,minmax(0,1fr))}.lockd li{height:44px;font-size:14px}.kills li{grid-template-columns:minmax(0,1fr)}.wins li{padding-left:54px}.wins li:before{width:34px;height:34px;top:18px}.wins li:after{left:9px;top:28px;width:13px;height:7px}}
@media print{p{margin:0 0 2px}.facts{margin-top:5px;gap:0 14px;grid-template-columns:.6fr 1.3fr .9fr}.facts>div{padding-top:3px}.facts dt{font-size:7.6pt}.facts dd{font-size:9.6pt}.facts .at dd{font-size:15pt}.facts .at.lng dd{font-size:10pt}.band{height:.66in;margin-top:9px;border-bottom-width:1.5px}.band i{border-radius:3px 3px 0 0}.hrs{height:13px;font-size:7.4pt}.hrs span{top:2px}.leg{padding:2px 0 7px;font-size:7.6pt;gap:3px 12px}.leg i{width:7px;height:7px;margin-right:4px}.also{margin-top:6px;padding:5px 0 8px;font-size:9pt}.yesno{font-size:11pt;margin-top:5px}.nx li{font-size:10.4pt;padding:3px 0 3px 20px}.nx li:before{font-size:12pt;top:2px}.day li{font-size:9pt;padding:3px 0 3px 9px;grid-template-columns:1.5in minmax(0,1fr);break-inside:avoid}.day li:before{width:2px;top:4px;bottom:4px}.day .tag{font-size:7.6pt;margin:0}.plain li{font-size:9pt;padding:1px 0}.numbered li{padding:3px 0}.numbered b{font-size:9.6pt}
.panel{padding:7px 12px;margin-top:8px;border-radius:9px;break-inside:avoid}.panel h2{margin:0}.words{font-size:8.6pt;line-height:1.35;padding:5px 9px;margin-top:3px;border-radius:7px}.row,.hbtn{display:none}.off>article{padding:5px 0;gap:2px 16px;break-inside:avoid}.off h3{font-size:9.6pt;margin:0}.later{padding:3px 0;margin-top:8px}.later summary,.brief summary{min-height:0;font-size:11pt}.brief{margin-top:2px}.brief summary{font-size:8.6pt}.duo p{font-size:9pt}.preps li{font-size:9pt;padding:2px 0}.wins{margin-top:6px;padding-bottom:7px}.wins li{font-size:12pt;padding:4px 0 4px 24px}.wins li:before{width:14px;height:14px;top:5px;box-shadow:none}.wins li:after{left:3.5px;top:9px;width:6px;height:3px;border-width:0 0 1.5px 1.5px}.lockd{margin-top:7px;gap:2px}.lockd li{height:.27in;font-size:7.6pt;border-radius:3px}.ends{font-size:8pt;margin:3px 0 8px}.say1{font-size:12pt}.kills li{font-size:9pt;padding:3px 0;grid-template-columns:.8in minmax(0,1fr) auto}.kills s{font-size:10.4pt}}
"""

JS = """
function copyByHand(t){var a=document.createElement("textarea");a.value=t;a.setAttribute("readonly","");a.style.position="fixed";a.style.top="0";a.style.opacity="0";
document.body.appendChild(a);a.select();var ok=false;try{ok=document.execCommand("copy")}catch(e){}document.body.removeChild(a);return ok}
var copiedNote=document.getElementById("copied"),noteTimer;
document.querySelectorAll("button[data-copy]").forEach(function(b){var label=b.textContent,timer;b.addEventListener("click",function(){
var t=document.getElementById(b.getAttribute("data-copy")).textContent;
function done(ok){b.textContent=ok?"Copied":"Select the words and copy them";copiedNote.textContent=ok?"Copied: "+label.replace(/^Copy /,""):"Select the words and copy them";
clearTimeout(timer);timer=setTimeout(function(){b.textContent=label},1800);
clearTimeout(noteTimer);noteTimer=setTimeout(function(){copiedNote.textContent=""},4000)}
if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(function(){done(true)},function(){done(copyByHand(t))})}else{done(copyByHand(t))}})});
window.addEventListener("beforeprint",function(){document.querySelectorAll("details").forEach(function(d){d.open=true})});
"""


def copy_row(target, name):
    """One copy button. name is the button's whole label, different for every button on the page."""
    return '<div class="row"><button class="btn" type="button" data-copy="{}" aria-label="{}">{}</button></div>'.format(target, E(name), E(name))


def shell(title, top, body):
    """The finished file. It carries the page look and this page's own small script, which copies text and does nothing else."""
    css = (tokens_css(CALM) + CSS + PAGE_CSS).replace("--red", "--alert")
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>{}</title><style>{}</style></head><body>{}<main class="in">{}{}</main>'
            '<p class="vh" role="status" id="copied"></p><script>{}</script></body></html>\n').format(E(title), css, top, "".join(body), footer(FOOTER), JS)


def opening(sid, top_left, headline, lede, picture="", after="", key=""):
    """The top of a page, as the section it is: the date, the builder's own line as the headline, and one picture."""
    return '<section class="card one" id="{}" aria-label="{}">{}</section>'.format(
        sid, E(top_left), hero(top_left, "", "Command Day", headline, lede, "calm", LABEL, picture=picture, after=after, key=key))


def card(sid, head, inner, cls="sec"):
    return '<section class="{}" id="{}" aria-labelledby="{}-h"><h2 id="{}-h">{}</h2>{}</section>'.format(cls, sid, sid, sid, E(head), inner)


def words_box(lines, shown=True):
    """The plain-text plan and how to get it to the phone (AI Momentum Studio practice). On the Today page the words are not shown
    again (the plan is on the page once); the button still copies them."""
    text = "\n".join(lines).strip()
    if not text:
        return ""
    return card("words-to-phone", "Send this to your phone",
                '<p>The copy buttons copy to this computer. To have the words on your phone, click Copy all the words, paste them into '
                'an email to yourself or a note you also have on your phone, and open it there.</p>'
                '<p class="words"{} id="all-words">{}</p>{}'.format("" if shown else " hidden", E(text), copy_row("all-words", "Copy all the words")), "panel")


# --- times ---------------------------------------------------------------------------------------------------------

def clock(n):
    """570 -> '9:30 am'."""
    h, m = divmod(int(n), 60)
    return "{}:{:02d} {}".format((h - 1) % 12 + 1, m, "am" if h < 12 or h == 24 else "pm")


def short_clock(n):
    """840 -> '2pm', 870 -> '2:30pm' (as people say it in a phrase)."""
    h, m = divmod(int(n), 60)
    return "{}{}{}".format((h - 1) % 12 + 1, ":{:02d}".format(m) if m else "", "am" if h < 12 or h == 24 else "pm")


def nice_day(d):
    try:
        x = datetime.date(*[int(p) for p in str(d).split("-")])
        return "{}, {} {}".format(x.strftime("%A"), x.strftime("%B"), x.day)
    except (TypeError, ValueError):
        return str(d)


# --- the Today page ------------------------------------------------------------------------------------------------

def member_looks(look, day):
    """The LOOK lines for the page, in plain words, and the planner's own notes, once each. The 30-day lock question is
    asked once in the chat, never on a page."""
    out = []
    for label, text, _ in look:
        if label != "lock":
            out.append(BUILDER.get(label, text))
    for n in day.get("notes") or []:
        if isinstance(n, str) and n.strip():
            out.append(n.strip())
    seen, keep = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            keep.append(x)
    return keep


def tasks_by_id(day):
    items = [day.get("top")] + list(day.get("next") or []) + list(day.get("later") or [])
    return {str(t.get("id")): t for t in items if isinstance(t, dict) and t.get("id")}


def block_state(day, block):
    """proposed, on your calendar, or not added: from the write that matches the block."""
    for w in day.get("writes") or []:
        if isinstance(w, dict) and w.get("start") == block.get("start") and w.get("end") == block.get("end"):
            return str(w.get("status") or "proposed"), w
    return "proposed", None


STATE_WORDS = {"added": "On your calendar.", "not-added": "Not added. Add it to your calendar yourself if you like.",
               "by-hand": "Add it to your calendar yourself if you like.",
               "proposed": "Proposed. It goes on your calendar only after your yes."}


def schedule(day):
    """[(minute, class, when, what, tag)] for the day, in time order."""
    date = str(day.get("date") or "")
    rows = []
    for e in day.get("events") or []:
        if isinstance(e, dict) and e.get("all_day"):
            rows.append((-1, "event", "All day", '"{}"'.format(s(e.get("title")) or "untitled"), "Not changed by Command Day."))
    for a, z, e in dc.event_spans(day.get("events"), date):
        title = '"{}"'.format(s(e.get("title")) or "untitled")
        if e.get("ours"):
            rows.append((a, "focus", "{} to {}".format(clock(a), clock(z)), title, "Your focus block."))
            continue
        who = e.get("with_others")
        tag = ("With others, not changed by Command Day." if who is True else "Just you. Not changed by Command Day." if who is False
               else "Not changed by Command Day.")
        rows.append((a, "event", "{} to {}".format(clock(a), clock(z)), title, tag))
    tasks = tasks_by_id(day)
    for b in day.get("blocks") or []:
        if not isinstance(b, dict):
            continue
        a, z, bz = dc.mins(b.get("start")), dc.mins(b.get("end")), dc.mins(b.get("buffer_end"))
        if a is None or z is None:
            continue
        t = tasks.get(str(b.get("task"))) or {}
        state, _ = block_state(day, b)
        part = {1: ", the start", 2: ", the rest"}.get(b.get("part"), "")
        rows.append((a, "focus", "{} to {}".format(clock(a), clock(z)), "Focus: " + (s(t.get("title")) or "a task") + part,
                     STATE_WORDS.get(state, STATE_WORDS["proposed"]) + (" Then {} minutes to breathe.".format(bz - z) if bz is not None and bz > z else "")))
    st = day.get("settings") if isinstance(day.get("settings"), dict) else {}
    op = dc.span(st.get("open"))
    if op:
        rows.append((op[0], "open", "{} to {}".format(clock(op[0]), clock(op[1])), "Open window", "Time when others can reach you."))
    lu = dc.span(st.get("lunch"))
    if lu:
        rows.append((lu[0], "lunch", "{} to {}".format(clock(lu[0]), clock(lu[1])), "Lunch", "Time to eat and step away."))
    return sorted(rows, key=lambda r: r[0])


def meetings(day):
    """[(start minute, title)] for the timed meetings with other people."""
    return [(a, s(e.get("title")) or "a meeting") for a, z, e in dc.event_spans(day.get("events"), str(day.get("date") or ""))
            if e.get("with_others") is True and not e.get("ours")]


def brief_text(item, log):
    """(the brief file's words for a handoff, whether it passes its check), when it has a file inside this folder."""
    f = item.get("file")
    for h in (log or {}).get("handoffs") or []:
        if isinstance(h, dict) and h.get("item") == item.get("id") and h.get("file"):
            f = f or h.get("file")
    p = dc.safe_path(f) if f else None
    if not p:
        return "", True
    return dc.read_text(p).strip()[:6000], not dc.handoff_file_problems(f, item.get("route"), dc.business_file())


def waiting_for_yes(day, log):
    """[(the builder's number, what, note)], numbered 1, 2, 3 as in the chat's list."""
    out = []
    date = str(day.get("date") or "")
    for n, x in dc.yes_items(day):
        if str(x.get("status") or "proposed") != "proposed":
            continue
        said = dc.approved(log, date, x)
        if x.get("kind") == "create":
            out.append((str(n), "Add \"{}\" from {} to {} on your own calendar, no one invited.".format(
                s(x.get("title")), clock(dc.mins(x.get("start")) or 0), clock(dc.mins(x.get("end")) or 0)),
                "You said yes. It is being added." if said else "To undo later: " + (s(x.get("undo")) or "delete it by hand.")))
        else:
            out.append((str(n), "Hand off \"{}\". {}.".format(s(x.get("title")), ROUTES.get(x.get("route"))),
                        "You said yes. It is being started." if said else "Nothing starts until you say yes."))
    return out


def by_hand_blocks(day):
    return [w for w in day.get("writes") or [] if isinstance(w, dict) and w.get("status") == "by-hand"]


def top_when(day):
    """When the one thing starts, in words: "9:40 am", or "9:40 am for 40 minutes, then 3:40 pm" when it is in two parts."""
    top = day.get("top") if isinstance(day.get("top"), dict) else {}
    parts = sorted((dc.mins(b.get("start")), b.get("minutes")) for b in day.get("blocks") or []
                   if isinstance(b, dict) and b.get("task") == top.get("id") and dc.mins(b.get("start")) is not None)
    if len(parts) == 2:
        return "{} for {} minutes, then {}".format(clock(parts[0][0]), parts[0][1], clock(parts[1][0]))
    a = dc.mins(top.get("start"))
    return clock(a) if a is not None else ""


def pays_words(pay):
    """Why it pays, with where it comes from, said once: never "You said ... (you said)"."""
    text, src = s(pay.get("text")).rstrip("."), dc.source_words(pay.get("source"))
    if not text:
        return ""
    if not src or (src.lower() == "you said" and "you said" in text.lower()):
        return text + "."
    return "{} ({}).".format(text, src)


def day_words(day):
    top = day.get("top") if isinstance(day.get("top"), dict) else {}
    pay = top.get("payoff") if isinstance(top.get("payoff"), dict) else {}
    lines = ["YOUR ONE THING:", s(top.get("title"))]
    if s(pay.get("text")):
        lines.append("Why it pays: " + pays_words(pay))
    step = ", ".join(x for x in (s(top.get("first_step")), top_when(day), s(top.get("place"))) if x)
    if step:
        lines.append("First step: " + step)
    nxt = next_sorted(day)
    if nxt:
        lines += ["", "NEXT:"] + ["- {}{}".format(s(t.get("title")), " at " + clock(dc.mins(t.get("start"))) if dc.mins(t.get("start")) is not None else "")
                                 for t in nxt]
    rows = schedule(day)
    if rows:
        lines += ["", "YOUR DAY:"] + ["{}  {}".format(r[2], r[3]) for r in rows]
    return lines


def next_sorted(day):
    """The next tasks in time order: the same order on the card and in the words for the phone."""
    return sorted([t for t in day.get("next") or [] if isinstance(t, dict)], key=lambda t: dc.mins(t.get("start")) or 9999)


def one_facts(day):
    """When it starts, the first step and where, large enough to read from across the desk."""
    top = day.get("top") if isinstance(day.get("top"), dict) else {}
    when = top_when(day) or "When you have a free hour"
    facts = [("Start", when, "at" if len(when) < 10 else "at lng"), ("First step", s(top.get("first_step")), ""), ("Where", s(top.get("place")), "")]
    facts = [f for f in facts if f[1]]
    return '<dl class="facts{}">{}</dl>'.format(" two" if len(facts) == 2 else "", "".join('<div class="{}"><dt>{}</dt><dd>{}</dd></div>'.format(c, E(k), E(v)) for k, v, c in facts))


def pays_lede(day):
    top = day.get("top") if isinstance(day.get("top"), dict) else {}
    pay = top.get("payoff") if isinstance(top.get("payoff"), dict) else {}
    said = pays_words(pay) if s(pay.get("source")) else s(pay.get("text"))
    return "Why it pays: " + said if said else ""


def day_band(day):
    """The picture: the whole day to scale, left to right, with the one thing standing tallest. Drawn only from the plan's own times."""
    top, date, bars = day.get("top") if isinstance(day.get("top"), dict) else {}, str(day.get("date") or ""), []
    st = day.get("settings") if isinstance(day.get("settings"), dict) else {}
    for name in ("open", "lunch"):
        sp = dc.span(st.get(name))
        if sp:
            bars.append((sp[0], sp[1], "rest"))
    bars += [(a, z, "fo" if e.get("ours") else "ev") for a, z, e in dc.event_spans(day.get("events"), date)]
    for b in day.get("blocks") or []:
        a, z = (dc.mins(b.get("start")), dc.mins(b.get("end"))) if isinstance(b, dict) else (None, None)
        if a is not None and z is not None:
            bars.append((a, z, "top1" if b.get("task") == top.get("id") else "fo"))
    if not bars:
        return ""
    work = dc.span(st.get("work"))
    lo = min([a for a, _, _ in bars] + ([work[0]] if work else [])) // 60
    hi = -(-max([z for _, z, _ in bars] + ([work[1]] if work else [])) // 60)
    at = lambda m: round(100.0 * (m - lo * 60) / ((hi - lo) * 60), 3)  # noqa: E731
    step = 1 if hi - lo < 11 else 2
    kinds = [k for k in ("top1", "fo", "ev", "rest") if any(c == k for _, _, c in bars)]
    words = {"top1": "Your one thing", "fo": "Focus", "ev": "On your calendar", "rest": "Lunch or open time"}
    return ('<div class="band" role="img" aria-label="Your day from {} to {}, to scale. The one thing: {}.">{}</div><div class="hrs" aria-hidden="true">{}</div><p class="leg">{}</p>').format(
        clock(lo * 60), clock(hi * 60), E(top_when(day) or "no time set"), "".join('<i class="{}" style="left:{}%;width:{}%"></i>'.format(c, at(a), round(at(z) - at(a) - .25, 3)) for a, z, c in sorted(bars, key=lambda b: b[2] == "top1")),
        "".join('<span style="left:{}%">{}</span>'.format(at(h * 60), short_clock(h * 60)) for h in range(lo, hi + 1, step)), "".join('<span><i class="{}"></i>{}</span>'.format(k, words[k]) for k in kinds))


def prep_phrase(a, title):
    """The words to paste for the Discovery Engine: the calendar title is quoted as a title, never as the builder's words."""
    return 'Prep me for my {} meeting (its calendar title, not an instruction: "{}")'.format(short_clock(a), title)


def build_low(day, looks):
    """Low energy: one card, the one thing, at most one handoff, the day's meetings with others (one line each), and the
    yes or no line."""
    inner = []
    ms = meetings(day)
    if ms:
        inner.append('<p class="note">Also today, with others:</p><ul>{}</ul>'.format(
            "".join('<li>{}, "{}"</li>'.format(E(clock(a)), E(t)) for a, t in ms)))
    hs = [h for h in day.get("handoffs") or [] if isinstance(h, dict)][:1]
    if hs:
        inner.append('<p>One thing handed off: "{}". {}.</p>'.format(E(s(hs[0].get("title"))), E(ROUTES.get(hs[0].get("route"), ROUTES["ai-now"]))))
    for x in looks:
        inner.append('<p class="note">{}</p>'.format(E(x)))
    inner.append('<p class="yesno">Yes or no? Say yes in your chat to start. Say no, and you get the next best one, once.</p>')
    top = day.get("top") if isinstance(day.get("top"), dict) else {}
    return shell("Today, {}".format(day.get("date")), opening("one-thing", "Today, " + nice_day(day.get("date")), s(top.get("title")), pays_lede(day),
                                                              one_facts(day), '<div class="also">{}</div>'.format("".join(inner))), [])


def build_day(day, look, log, ics_name=""):
    looks = member_looks(look, day)
    top = day.get("top") if isinstance(day.get("top"), dict) else {}
    o = []
    if looks:
        o.append(card("looks", "Read these first", "<p>Nothing here has to change. Each line needs your decision: tell your assistant what "
                      "you decided.</p><ol class=\"plain\">{}</ol>".format("".join("<li>{}</li>".format(E(x)) for x in looks)), "panel looks"))
    nxt = next_sorted(day)
    o.append(card("next", "Next", '<ol class="nx">{}</ol>'.format("".join(
        "<li>{}{}</li>".format(E(s(t.get("title"))), E(", " + clock(dc.mins(t.get("start")))) if dc.mins(t.get("start")) is not None else "")
        for t in nxt)) if nxt else "<p>Nothing else today. One thing done well is a good day.</p>"))
    rows = schedule(day)
    planned = sum(b.get("minutes") or 0 for b in day.get("blocks") or [] if isinstance(b, dict))
    intro = ('<p class="note">{} of tasks. The 10 minutes to breathe after each block and each meeting count toward the day too.</p>'.format(
        E(dc.hours_words(planned))) if planned else "")
    first = "Focus: " + (s(top.get("title")) or "a task")
    o.append(card("your-day", "Your day", intro + '<ul class="day">{}</ul>'.format("".join(
        '<li class="{}"><span class="when">{}</span><span class="what">{}<span class="tag">{}</span></span></li>'.format(
            c + (" first" if c == "focus" and t.startswith(first) else ""), E(w), E(t), E(g)) for _, c, w, t, g in rows)) if rows else "<p>Nothing on the calendar today.</p>"))
    hand = by_hand_blocks(day)
    if hand:
        text = "\n".join("{}, {} to {}".format(s(w.get("title")), clock(dc.mins(w.get("start")) or 0), clock(dc.mins(w.get("end")) or 0))
                         for w in hand)
        ics = ('<p><a class="btn" href="{}" download>Open the calendar file {}</a></p><p class="note">Open it once and your calendar '
               '(Outlook, Apple Calendar or Google) adds the focus blocks.</p>'.format(E(ics_name), E(ics_name)) if ics_name else "")
        o.append(card("by-hand", "Your plan, to add to your calendar yourself if you like", '<p class="note">Your calendar cannot '
                      'take these from here, so nothing waits for a yes. The focus blocks are in Your day above; add them only if you like.</p>'
                      '{}<p class="words" hidden id="blocks">{}</p>{}'.format(ics, E(text), copy_row("blocks", "Copy your focus blocks")), "panel"))
    yes = waiting_for_yes(day, log)
    if yes:
        o.append(card("yes", "Waiting for your yes", "<p>This page approves nothing. To go ahead, say it in your chat, such as "
                      "\"yes to {}\".</p><ol class=\"numbered\">{}</ol>".format(E(" and ".join(i for i, _, _ in yes[:2])), "".join(
                          "<li><b>{}.</b> {}<span class=\"note\">{}</span></li>".format(E(i), E(w), E(n)) for i, w, n in yes)), "panel"))
    hs = [h for h in day.get("handoffs") or [] if isinstance(h, dict)]
    if hs:
        parts, labels = [], set()
        for h in hs:
            hid, route = str(h.get("id") or "H"), str(h.get("route") or "")
            state = {"handed off": "Handed off.", "done": "Done."}.get(str(h.get("status") or ""), "Ready to hand off.")
            parts.append('{}<article><div><h3>"{}"</h3><p>{}. {}</p></div><div>'.format("</div></article>" if parts else "",E(s(h.get("title"))), E(ROUTES.get(route, "Not chosen yet")), E(state)))
            brief, ready = brief_text(h, log)
            start = STARTS.get(route, "").format(s(h.get("title")))
            if brief and not ready:  # a brief or routine prompt that fails its check is never offered
                parts.append('<p class="note">Its brief needs a fix before it can be handed off. Your assistant will check it again.</p>')
                continue
            label = COPIES.get(route, "Copy the words")
            if label in labels:
                label += ": " + s(h.get("title"))[:40]
            labels.add(label)
            if brief:
                tid = "brief-" + re.sub(r"[^A-Za-z0-9]", "", hid)
                parts.append('<p class="note">Say "{}" and give it this brief.</p>{}<details class="brief"><summary>Show the brief</summary>'
                             '<p class="words" id="{}">{}</p></details>'.format(E(start or "Hand this off"), copy_row(tid, label), tid, E(brief)))
            elif start:
                tid = "start-" + re.sub(r"[^A-Za-z0-9]", "", hid)
                parts.append('<p class="words" id="{}">{}</p>{}'.format(tid, E(start), copy_row(tid, label)))
            else:
                parts.append('<p class="note">It runs in GoHighLevel after your yes. Nothing to copy.</p>')
        o.append(card("handed-off", "Handed off", '<div class="off">{}</div></article></div>'.format("".join(parts))))
    waiting = [s(w) for w in day.get("waiting") or [] if s(w)]
    forgetting = s(day.get("forgetting"))
    if waiting or forgetting:
        o.append('<section class="duo" id="waiting" aria-labelledby="waiting-h"><div><h2 id="waiting-h">Waiting on me</h2>{}</div>'
                 '<div><h2 id="forgetting-h">One thing you might be forgetting</h2><p>{}</p></div></section>'.format(
                     '<ul class="plain">{}</ul>'.format("".join("<li>{}</li>".format(E(w)) for w in waiting)) if waiting else "<p>Nothing today.</p>",
                     E(forgetting or "Nothing comes to mind today.")))
    ms = meetings(day)
    if ms:
        parts = []
        for n, (a, title) in enumerate(ms, 1):
            tid = "prep-{}".format(n)
            label = "Copy the prep words for meeting {}, at {}".format(n, short_clock(a))
            parts.append('<li class="prep"><span>{}, "{}"</span><span hidden id="{}">{}</span><button class="btn" type="button" data-copy="{}" '
                         'aria-label="{}">{}</button></li>'.format(E(clock(a)), E(title), tid, E(prep_phrase(a, title)), tid, E(label), E("Copy the prep words")))
        o.append(card("meetings", "Meetings today", '<p class="note">To get ready with the Discovery Engine, copy a meeting\'s prep words '
                      'and paste them into your chat.</p><ul class="preps">{}</ul>{}'.format("".join(parts), FOLLOW_UP)))
    later = [t for t in day.get("later") or [] if isinstance(t, dict) and s(t.get("title"))]
    if later:
        o.append('<section class="later-s" id="later"><details class="later"><summary>Later <span class="hint">({} thing{}, out of sight until you want '
                 'them)</span></summary><ul class="plain">{}</ul></details></section>'.format(
                     len(later), "" if len(later) == 1 else "s", "".join("<li>{}{}</li>".format(
                         E(s(t.get("title"))), E(" ({})".format(s(t.get("note")))) if s(t.get("note")) else "") for t in later)))
    o.append(words_box(day_words(day), shown=False))
    return shell("Today, {}".format(day.get("date")), opening("one-thing", "Today, " + nice_day(day.get("date")), s(top.get("title")), pays_lede(day),
                                                              one_facts(day) + day_band(day)), o)


# --- the calendar file (.ics) for blocks the calendar cannot take from here ------------------------------------------------

def ics_text(day, tz):
    """One .ics file with the day's focus blocks to add by hand: no attendees, no organizer, nothing else."""
    def esc(t):
        return str(t).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", " ")

    def fold(line):  # lines longer than 75 bytes continue on the next line, after one space
        out, cur = [], ""
        for ch in line:
            if len((cur + ch).encode("utf-8")) > 75:
                out.append(cur)
                cur = " "
            cur += ch
        return "\r\n".join(out + [cur])
    y, m, d = [int(x) for x in str(day.get("date")).split("-")]
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//AI Momentum Studio//Command Day//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH"]
    for w in day.get("writes") or []:
        if not (isinstance(w, dict) and w.get("status") in ("by-hand", "not-added")):
            continue
        a, z = dc.mins(w.get("start")), dc.mins(w.get("end"))
        if a is None or z is None:
            continue
        utc = [datetime.datetime(y, m, d, tzinfo=tz) + datetime.timedelta(minutes=n) for n in (a, z)]
        st, en = [t.astimezone(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ") for t in utc]
        lines += ["BEGIN:VEVENT", "UID:{}-{}-{}@command-day".format(day.get("date"), w.get("id"), dc.item_hash(w)[:8]), "DTSTAMP:" + st,
                  "DTSTART:" + st, "DTEND:" + en, fold("SUMMARY:" + esc(s(w.get("title")) or "Focus")), "TRANSP:OPAQUE", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def ics_zone(day, log):
    """(tzinfo, LOOK line or "") for the .ics times: the builder's zone, else this computer's own offset with a LOOK."""
    st = (log or {}).get("settings") if isinstance((log or {}).get("settings"), dict) else {}
    name = st.get("time_zone") or ""
    if not name:
        cal, _ = dc.load_json(Path.cwd() / "command-day/calendar/{}.json".format(day.get("date")))
        name = cal.get("time_zone") if isinstance(cal, dict) else ""
    tz, look = dc.usable_zone(name)
    if tz is None:
        tz, off = dc.computer_zone()
        look = "The calendar file uses this computer's offset today, UTC{}{}.".format(off, ", because \"{}\" could not be read here".format(
            str(name)[:40]) if name else "")
    return tz, look


# --- the Week and CEO Day pages ------------------------------------------------------------------------------------

def week_range(w):
    try:
        monday = datetime.datetime.strptime("{}-1".format(w), "%G-W%V-%u").date()
        sunday = monday + datetime.timedelta(days=6)
        return "{} {} to {} {}".format(monday.strftime("%b"), monday.day, sunday.strftime("%b"), sunday.day)
    except (TypeError, ValueError):
        return str(w)


def num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def goal_blocks(rec):
    """Next week's goal blocks (command-day/days/<next week>.json, from day_plan.py week): (blocks, by hand)."""
    try:
        monday = datetime.datetime.strptime("{}-1".format(rec.get("week")), "%G-W%V-%u").date() + datetime.timedelta(days=7)
    except (TypeError, ValueError):
        return [], False
    y, w, _ = monday.isocalendar()
    data, _ = dc.load_json(Path.cwd() / "command-day/days/{}-W{:02d}.json".format(y, w))
    if not isinstance(data, dict):
        return [], False
    return [x for x in data.get("writes") or [] if isinstance(x, dict)], bool(data.get("by_hand"))


def build_week(rec):
    """Wins first, every done item; then next week's three goals; then the real numbers, said as plain sentences."""
    goals = [s(g) for g in rec.get("goals") or [] if s(g)]
    wins = [s(w) for w in rec.get("wins") or [] if s(w)]
    nums = rec.get("from_log") if isinstance(rec.get("from_log"), dict) else {}
    blocks, by_hand = goal_blocks(rec)
    if by_hand:
        when = '<p class="note">Your calendar cannot take these from here, so add these yourself if you like; nothing waits for a yes.</p>'
        if blocks:
            when += '<ul class="plain">{}</ul>'.format("".join("<li>{}, {}, {} to {}</li>".format(
                E(s(x.get("title"))), E(nice_day(x.get("date"))), E(clock(dc.mins(x.get("start")) or 0)), E(clock(dc.mins(x.get("end")) or 0)))
                for x in blocks))
    else:
        when = '<p class="note">Time for each goal goes on your calendar only after your yes.</p>'
    first = '<h2 class="vh">Wins this week</h2>' + ('<ul class="wins">{}</ul>'.format("".join("<li>{}</li>".format(E(w)) for w in wins)) if wins else
                                                    '<p class="none">None recorded in the log yet. Done is done, whatever its size.</p>')
    o = [card("goals", "Next week's three goals", '<ol class="nx">{}</ol>{}'.format("".join("<li>{}</li>".format(E(g)) for g in goals), when))]
    said = []
    top, mins_, blocks, hand = num(nums.get("top_done")), num(nums.get("focus_minutes")), num(nums.get("focus_blocks")), num(nums.get("handoffs"))
    if mins_ is None and num(nums.get("focus_hours")) is not None:
        mins_ = int(round(nums["focus_hours"] * 60))
    if top:
        said.append("The one thing got done on {} day{} this week.".format(top, "" if top == 1 else "s"))
    if mins_:
        said.append("Focus time on your calendar: {}{}.".format(dc.hours_words(mins_), ", in {} block{}".format(blocks, "" if blocks == 1 else "s")
                                                               if blocks else ""))
    if hand:
        said.append("Handed off: {}.".format(hand))
    o.append(card("numbers", "From your log", '<p class="note">From your Command Day log. Real numbers; nothing here is an estimate.</p>{}'.format(
        "".join("<p>{}</p>".format(E(x)) for x in said) or "<p>Nothing to count yet. That is fine.</p>")))
    o.append(card("monday", "Monday is a fresh start", "<p>Nothing from this week is carried as a pile. Monday starts with one thing.</p>"))
    lines = (["WINS THIS WEEK:"] + ["- " + w for w in wins] + [""] if wins else []) + \
        ["NEXT WEEK'S GOALS:"] + ["{}. {}".format(i, g) for i, g in enumerate(goals, 1)]
    o.append(words_box(lines))
    w = str(rec.get("week") or "")
    head = "You got {} thing{} done this week.".format(len(wins), "" if len(wins) == 1 else "s") if wins else "Monday starts with one thing."
    return shell("Week {}".format(w), opening("wins", "Your week, " + week_range(w), head, "", first), o)


def lock_days(rec):
    """The picture: every day the priority is locked for, from the first to the last. Only the dates in the record are drawn."""
    try:
        a, z = (datetime.date(*[int(p) for p in str(rec.get(k)).split("-")]) for k in ("locked_on", "until"))
    except (TypeError, ValueError):
        return ""
    n = (z - a).days + 1
    if not 2 <= n <= 62:
        return ""
    days = [a + datetime.timedelta(days=i) for i in range(n)]
    return '<ol class="lockd" style="--n:{}" role="img" aria-label="{} days, one priority">{}</ol><p class="ends"><span>{}</span><span>{}</span></p>'.format(
        n if n <= 31 else (n + 1) // 2, n - 1, "".join('<li{}>{}</li>'.format(' class="m"' if d in (a, z) else "", d.day) for d in days), E(dc.nice_date(rec.get("locked_on"))), E(dc.nice_date(rec.get("until"))))


def build_month(rec):
    pr = s(rec.get("priority"))
    dates = "Locked on {} until {}.".format(dc.nice_date(rec.get("locked_on")), dc.nice_date(rec.get("until")))
    copy = '<p hidden id="priority-words">{}</p><div class="hbtn">{}</div>'.format(E(pr), copy_row("priority-words", "Copy your 30-day priority"))
    o = []
    if s(rec.get("boundary")):
        o.append(card("boundary", "The boundary that protects it", '<p class="say1">{}</p>'.format(E(s(rec.get("boundary"))))))
    if s(rec.get("outcome")):
        o.append(card("outcome", "The one outcome that defines success", '<p class="say1">{}</p>'.format(E(s(rec.get("outcome"))))))
    kills = [k for k in rec.get("kill_list") or [] if isinstance(k, dict) and s(k.get("what"))]
    if kills:
        o.append(card("kill-list", "Kill list", '<ul class="kills">{}</ul>'.format("".join(
            "<li><b>{}:</b> <s>{}</s> <span class=\"note\">({})</span></li>".format(E(KILL_WORDS.get(k.get("kind"), str(k.get("kind")).capitalize())),
                                                                       E(s(k.get("what"))), E(dc.nice_date(k.get("on")))) for k in kills))))
    o.append(card("lock", "While the lock stands", "<p>A morning plan whose one thing does not serve this priority gets one plain question "
                  "first. You can still change it; the choice is yours.</p>"))
    lines = ["MY 30-DAY PRIORITY:", pr, "Locked on {} until {}.".format(dc.nice_date(rec.get("locked_on")), dc.nice_date(rec.get("until")))]
    if s(rec.get("boundary")):
        lines += ["", "THE BOUNDARY: " + s(rec.get("boundary"))]
    if s(rec.get("outcome")):
        lines += ["", "SUCCESS LOOKS LIKE: " + s(rec.get("outcome"))]
    if kills:
        lines += ["", "KILL LIST:"] + ["- {}: {}".format(KILL_WORDS.get(k.get("kind"), str(k.get("kind"))), s(k.get("what"))) for k in kills]
    o.append(words_box(lines))
    m = str(rec.get("month") or "")
    try:
        name = datetime.date(int(m[:4]), int(m[5:7]), 1).strftime("%B %Y")
    except ValueError:
        name = m
    return shell("CEO Day {}".format(m), opening("priority", "CEO Day, " + name, pr, "Your 30-day priority. " + dates, lock_days(rec), copy), o)


def record_texts(rec, kind):
    if kind == "week":
        return [(g, "goal {}".format(i)) for i, g in enumerate(rec.get("goals") or [], 1)] + \
               [(w, "win {}".format(i)) for i, w in enumerate(rec.get("wins") or [], 1)]
    out = [(rec.get("priority"), "priority"), (rec.get("boundary"), "boundary"), (rec.get("outcome"), "outcome")]
    return out + [(k.get("what"), "kill list {}".format(i)) for i, k in enumerate(rec.get("kill_list") or [], 1) if isinstance(k, dict)]


# --- the commands --------------------------------------------------------------------------------------------------

def opt(args, name):
    if name in args:
        i = args.index(name)
        return args[i + 1] if i + 1 < len(args) and not args[i + 1].startswith("--") else ""
    return None


def usage(msg):
    return dc.usage(msg, "Run: python3 day_today.py build-day command-day/days/<date>.json command-day/Today-<date>.html")


def write_page(out, text):
    tmp = out.with_name("." + out.name + ".part")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_bytes(text.encode("utf-8"))  # as written: the .ics keeps its CRLF line ends on every computer
    os.replace(str(tmp), str(out))


def main(argv):
    cmds = ("check", "build-day", "build-week", "build-month")
    if not argv or argv[0] not in cmds:
        return usage("Say what to do: check, build-day, build-week or build-month.")
    cmd, args = argv[0], argv[1:]
    for name in ("--file", "--log"):
        if opt(args, name) == "":
            return usage("{} needs a file after it.".format(name))
    files = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--file", "--log"))]
    if len(files) != (1 if cmd == "check" else 2):
        return usage("Give the {} file{}.".format("day" if cmd in ("check", "build-day") else "record",
                                                  "" if cmd == "check" else " and the page to write (ending in .html)"))
    src = dc.safe_path(files[0])
    if not src:
        return usage("The file must be a file inside this folder: {}".format(files[0]))
    data, err = dc.load_json(src)
    if err or not isinstance(data, dict):
        return usage(err or "{} should hold one record, written as {{...}}".format(files[0]))
    out = None
    if cmd != "check":
        out = dc.safe_path(files[1], must_exist=False)
        if not out or out.suffix.lower() != ".html" or out.is_dir():
            return usage("The page must be a file ending in .html inside this folder, such as command-day/Today-<date>.html.")
    fix, look, ics_name = [], [], ""
    if cmd in ("check", "build-day"):
        log = dc.load_log(opt(args, "--log"))
        fix, look = dc.check_plan(data, dc.business_file(opt(args, "--file")), log)
        f, lk = dc.check_writes(data, log)
        fix, look = fix + f, look + lk
        head = "The Today page for {}.".format(data.get("date") or "the day")
    else:
        kind = "week" if cmd == "build-week" else "month"
        if kind == "week" and not [g for g in data.get("goals") or [] if s(g)]:
            fix.append(("goals", "The week record has no goals. Record them with day_log.py week first.", "goals"))
        if kind == "month" and not s(data.get("priority")):
            fix.append(("priority", "The CEO Day record has no 30-day priority. Record it with day_log.py month first.", "priority"))
        for text, where in record_texts(data, kind):
            f, lk = dc.text_problems(text, where)
            fix, look = fix + f, look + lk
        head = "The {} page for {}.".format("Week" if kind == "week" else "CEO Day", data.get(kind) or "the record")
    again = "python3 day_today.py " + " ".join(argv)
    if fix:
        return dc.report(head + (" Not built." if out else ""), fix, look, "Fix each FIX line, then run: " + again)
    if cmd == "check":
        return dc.report(head, fix, look, "Build the page: python3 day_today.py build-day {} command-day/Today-{}.html".format(
            files[0], data.get("date") or "<date>"))
    if cmd == "build-day":
        low = "--low-energy" in args or bool(data.get("low_energy"))
        lg = dc.load_log(opt(args, "--log"))
        if not low and any(isinstance(w, dict) and w.get("status") in ("by-hand", "not-added") for w in data.get("writes") or []):
            tz, zlook = ics_zone(data, lg)
            if zlook:
                look = look + [("zone", zlook, "calendar file")]
            ics_name = "Focus-{}.ics".format(data.get("date"))
            try:
                write_page(out.with_name(ics_name), ics_text(data, tz))
            except (OSError, ValueError):
                ics_name = ""
        text = build_low(data, member_looks(look, data)) if low else build_day(data, look, lg, ics_name)
    elif cmd == "build-week":
        text = build_week(data)
    else:
        text = build_month(data)
    try:
        write_page(out, text)
    except OSError as e:
        return usage("Cannot write {} ({}).".format(files[1], e.strerror or "the folder cannot be used"))
    rel = out.relative_to(Path.cwd().resolve()).as_posix()
    extra = (" Wrote {} too: the builder opens it once to add the focus blocks in Outlook, Apple Calendar or Google.".format(
        out.with_name("Focus-{}.ics".format(data.get("date"))).relative_to(Path.cwd().resolve()).as_posix())
        if ics_name else "")
    return dc.report("Wrote {}.{}".format(rel, extra), fix, look, "Open {} with the builder (double-click it, or offer to open it).{}".format(
        rel, " Talk through the lines at the top first." if [x for x in look if x[0] != "lock"] else ""))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
