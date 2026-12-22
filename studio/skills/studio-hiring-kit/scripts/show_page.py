#!/usr/bin/env python3
"""Show page: turn what a session found into one finished page.

    show_page.py fields [BLOCK]                        every field a page, or one block, can hold
    show_page.py check FILE.json                       say what to fix, write nothing
    show_page.py build FILE.json OUT.html [--brand Design/System/tokens.json]

The page is one file that fetches nothing. Every picture is drawn from the values in FILE.json: a missing number is shown
as missing, never filled in. "for": "customer" puts the page in the business's own brand, with no AI Momentum Studio styling.
page-guide.md has the format and an example of each picture. Standard library only; Python 3.9 or later.
"""
import argparse, difflib, math, sys, unicodedata
from datetime import date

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

VERSION = "1.0"
MONTHS = {"en": "January February March April May June July August September October November December".split(),
          "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()}
SAY = {"en": dict(gap="Missing", next="Build this next", up="Moves them up", ladder="Steps go up in price order. Their height is the order, not the size of the price.",
                  goon="go on", stop="stop here", least="Fewest go on here", here="Fix this one first", nocount="Not counted yet", less="Under 1%",
                  funnel="The stream narrows as people drop out. Each falling line is about 5 in every 100 who left there. Small steps are drawn wider than life so you can see them.", funnel0="No counts yet, so this shows only the order of the steps.",
                  tryf="What if one step worked better?", tryfp="Pick a step and change how many go on. Every other step keeps its own rate.", step="Step", rate="Go on to the next step", end="Would reach the end", now="Now", more="Difference",
                  open="Open", seat="seat", seats="seats", held="Who sits where", of="of",
                  goal="Goal", none="No number yet", nogoal="No goal set", first="First week: a trend needs two", scores="Each line runs from the oldest week to the latest. The dashed line is the goal. Red is the wrong side of it.", scores0="Red is the wrong side of the goal.",
                  today="Today", late="Not marked done", done="Done", to="to", pathd="Spaced by date.", pathg="In date order. A wider gap is a longer wait.", patho="", pathl="In date order.",
                  for_="For", against="Against", unsure="It depends", still="undecided", call="The call", unless="What would change it", debate="Each light is one voice. The beam leans toward the side with more of them.", level="Each light is one voice. The beam is level: as many for it as against it.", mid="A light over the middle has not picked a side.",
                  was="Started {}. Now {}.", callof="{}'s call", over="Overruled", yours="Your decision. This is the one that stands.", took="You agreed, so this one stands.", nodec="No decision recorded yet.", agree="Where they agree", split="Where they split", guess="A guess, not something anyone said",
                  all="All", showq="Show what people said about", before="Before", after="After", you="You", ring="The dashed ring is the open space around you, out to the nearest alternative.", map="Placed by judgment in this session, not measured.",
                  gets="What gets in the way", removes="What takes care of it", one="Bought one at a time", price="Price", hurts="What hurts now", trig="What makes them act", wants="What they want", nofor="Not a fit", words="In their words",
                  person="Round stop: a person does it.", auto="Square stop: it runs by itself.", ends="Ends here", spread="Each question is scored 1 to 5. More light is a better score.", total="Total", weigh="What matters most to you?", weighp="Count one question double and the order changes.", even="All the same", double="Count double", w1="First", w2="Second",
                  draft="Draft"),
       "es": dict(gap="Falta", next="Crea esto después", up="Los hace subir", ladder="Los escalones suben en orden de precio. La altura es el orden, no el tamaño del precio.",
                  goon="siguen", stop="se quedan aquí", least="Aquí siguen menos", here="Arregla este primero", nocount="Sin contar todavía", less="Menos de 1%",
                  funnel="La corriente se hace angosta cuando la gente se va. Cada línea que cae son unas 5 de cada 100 personas que se fueron ahí. Los pasos pequeños se dibujan más anchos para que se vean.", funnel0="Todavía no hay conteos, así que solo se muestra el orden de los pasos.",
                  tryf="¿Y si un paso funcionara mejor?", tryfp="Elige un paso y cambia cuántos siguen. Los demás pasos quedan igual.", step="Paso", rate="Siguen al próximo paso", end="Llegarían al final", now="Ahora", more="Diferencia",
                  open="Vacante", seat="puesto", seats="puestos", held="Quién ocupa cada puesto", of="de",
                  goal="Meta", none="Sin número todavía", nogoal="Sin meta", first="Primera semana: una tendencia necesita dos", scores="Cada línea va de la semana más antigua a la última. La línea punteada es la meta. Rojo es el lado equivocado.", scores0="Rojo es el lado equivocado de la meta.",
                  today="Hoy", late="Sin marcar como hecho", done="Hecho", to="a", pathd="Espaciado por fecha.", pathg="En orden de fecha. Un espacio más ancho es una espera más larga.", patho="", pathl="En orden de fecha.",
                  for_="A favor", against="En contra", unsure="Depende", still="sin decidir", call="La decisión", unless="Qué la cambiaría", debate="Cada luz es una voz. La barra se inclina hacia el lado que tiene más.", level="Cada luz es una voz. La barra está pareja: tantas a favor como en contra.", mid="Una luz sobre el centro no eligió lado.",
                  was="Empezó {}. Ahora está {}.", callof="La decisión de {}", over="No se siguió", yours="Tu decisión. Esta es la que vale.", took="Estuviste de acuerdo, así que esta es la que vale.", nodec="Todavía no hay una decisión anotada.", agree="En qué coinciden", split="En qué chocan", guess="Una suposición, no algo que alguien dijo",
                  all="Todo", showq="Muestra lo que dijeron sobre", before="Antes", after="Después", you="Tú", ring="El anillo punteado es el espacio libre a tu alrededor, hasta la alternativa más cercana.", map="Ubicados según el criterio de esta sesión, no medidos.",
                  gets="Lo que estorba", removes="Lo que lo resuelve", one="Comprado por separado", price="Precio", hurts="Lo que le duele hoy", trig="Lo que lo hace actuar", wants="Lo que quiere", nofor="No es para", words="En sus palabras",
                  person="Parada redonda: lo hace una persona.", auto="Parada cuadrada: funciona solo.", ends="Termina aquí", spread="Cada pregunta tiene una nota de 1 a 5. Más luz es mejor nota.", total="Total", weigh="¿Qué te importa más?", weighp="Cuenta una pregunta doble y el orden cambia.", even="Todas igual", double="Cuenta doble", w1="Primero", w2="Segundo",
                  draft="Borrador")}


# ------------------------------------------------------------------------------------------------ what a page may hold
def S(n=160): return ("s", n)
def L(lo, hi, of): return ("l", lo, hi, of)
def one(*a): return ("one", a)
NUM, BOOL, DAY, VAL = ("n",), ("b",), ("d",), ("v",)          # VAL: a number, or words such as "Free" or "$3,000 to $8,000"
SIDE, TONE = one("for", "against", "unsure"), one("good", "warn", "bad", "calm")
STEP = {"do!": S(180), "who": S(60), "auto": BOOL, "wait": S(60)}
BLOCKS = {      # a "!" marks what must be there
    "ladder": {"offers!": L(2, 8, {"name!": S(80), "price": VAL, "what": S(260), "leads_up": S(160), "missing": BOOL, "next": BOOL})},
    "funnel": {"stages!": L(2, 8, {"name!": S(80), "count": NUM, "exact": NUM, "note": S(160), "leak": BOOL}), "try": BOOL},
    "seats": {"seats!": L(1, 40, {"name!": S(80), "who": S(80), "does": L(0, 8, S(160)), "under": S(80)}), "one": S(30), "many": S(30)},
    "scores": {"scores!": L(1, 15, {"name!": S(90), "now": NUM, "goal": NUM, "better": one("higher", "lower"), "unit": S(30), "history": L(0, 53, NUM), "owner": S(60), "note": S(200)})},
    "path": {"steps!": L(2, 30, {"name!": S(120), "on": DAY, "to": DAY, "when": S(40), "note": S(240), "done": BOOL, "now": BOOL})},
    "debate": {"question": S(240), "voices!": L(2, 12, {"who!": S(80), "side!": SIDE, "says!": S(1500), "was": SIDE, "moved": S(400)}), "agree": S(500), "disagree": S(500), "verdict": {"by": S(60), "call!": S(700), "because": S(1200), "unless": S(600)}, "decision": {"agrees": BOOL, "call": S(700), "because": S(1200)}},
    "voices": {"quotes!": L(1, 60, {"words!": S(900), "who": S(90), "source": S(120), "mark": S(200), "theme": S(40), "guess": BOOL}), "try": BOOL},
    "shift": {"rows!": L(1, 10, {"about": S(80), "before!": S(260), "after!": S(260)}), "before": S(60), "after": S(60)},
    "map": {"across!": {"low!": S(50), "high!": S(50)}, "up!": {"low!": S(50), "high!": S(50)}, "points!": L(2, 14, {"name!": S(60), "x!": NUM, "y!": NUM, "you": BOOL, "note": S(200)}), "basis": S(260)},
    "stack": {"layers!": L(2, 10, {"obstacle!": S(200), "name!": S(100), "what": S(300), "worth": VAL}), "price": VAL},
    "portrait": {"name!": S(80), "situation!": S(400), "facts": L(0, 6, {"label!": S(50), "value!": S(80)}), "pains!": L(1, 7, S(240)), "triggers!": L(1, 7, S(240)), "wants!": L(1, 7, S(240)), "words": S(500), "source": S(120), "not_for": S(300)},
    "flow": {"steps!": L(2, 24, dict(STEP, **{"branch": L(2, 3, {"if!": S(80), "steps": L(0, 8, STEP), "ends": BOOL})}))},
    "spread": {"questions!": L(1, 7, S(60)), "ideas!": L(2, 24, {"name!": S(100), "note": S(240), "scores!": L(1, 7, NUM), "pick": BOOL}), "most": NUM, "try": BOOL},
    "bars": {"bars!": L(2, 16, {"name!": S(90), "value": NUM, "note": S(160), "tone": TONE}), "unit": S(30)},
    "moves": {"moves!": L(1, 12, {"do!": S(200), "why": S(500), "who": S(60), "by": S(60)})},
    "checklist": {"items": L(1, 60, {"do!": S(240), "note": S(300), "done": BOOL}), "groups": L(1, 12, {"name!": S(100), "items!": L(1, 60, {"do!": S(240), "note": S(300), "done": BOOL})})},
    "copy": {"pieces!": L(1, 40, {"kind!": one("email", "text", "post", "ad", "page", "plain"), "name": S(100), "when": S(120), "from": S(80), "subject": S(200), "preview": S(200), "headline": S(200), "body!": S(12000), "button": S(60), "picture": S(300)})},
    "script": {"lines!": L(1, 200, {"stage": S(120), "you": S(2000), "them": S(2000), "note": S(1000)}), "you": S(60), "them": S(60)},
    "answers": {"answers!": L(1, 40, {"q!": S(300), "say": S(1500), "a": S(4000)})},
    "table": {"columns!": L(1, 9, S(80)), "rows!": L(1, 200, L(1, 9, ("cell",)))},
    "text": {"text!": S(20000), "links": L(0, 20, {"label!": S(120), "url!": S(600)})},
}
PICTURES = ("ladder", "funnel", "seats", "scores", "path", "debate", "voices", "shift", "map", "stack", "portrait", "flow", "spread", "bars")
FRAME = {"block!": ("s", 20), "title": S(140), "intro": S(500), "key": S(400), "note": S(700)}
PAGE = {"tool!": S(60), "business!": S(90), "language": one("en", "es"), "date!": DAY, "status": S(80), "for": one("owner", "customer"), "ground": one("own", "reverse"), "headline!": S(200), "lede": S(600), "tone": TONE,
        "figures": L(0, 4, {"label!": S(80), "value!": VAL, "note": S(160), "tone": one("good", "warn", "bad")}), "foot": S(500)}
HAND_WRITTEN = {"words", "mark"}          # a customer's own words are left as they were said


class Check:
    def __init__(self):
        self.fix, self.look = [], []

    def add(self, where, what):
        self.fix.append(f"{where}: {what}")

    def value(self, v, k, where):
        t = k[0] if isinstance(k, tuple) else "o"
        if t == "o":
            return self.fields(v, k, where)
        if t == "l":
            if not isinstance(v, list):
                return self.add(where, "make this a list: [ ... ]")
            if not k[1] <= len(v) <= k[2]:
                self.add(where, f"it has {len(v)}; it takes {k[1]} to {k[2]}")
            for i, x in enumerate(v):
                if x is None and k[3] == NUM:
                    continue
                self.value(x, k[3], f"{where} {i + 1}")
        elif t == "s":
            if not isinstance(v, str):
                self.add(where, 'make this words in quotes, such as "..."')
            elif not v.strip():
                self.add(where, "it is empty. Fill it in, or leave the field out")
            elif len(v) > k[1]:
                self.add(where, f"it is {len(v)} characters; keep it to {k[1]}")
            elif re.search(r"[\x00-\x08\x0b-\x1f\x7f]", v.replace("\r\n", "\n")):
                self.add(where, "it holds a character that cannot be printed. Type it again")
            elif re.search("[\u2013\u2014]", v) and where.split(" > ")[-1] not in HAND_WRITTEN:
                self.look.append(f"{where}: it has a long dash. A comma or a period reads better")
        elif t == "n":
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or abs(v) > 1e13:
                self.add(where, "make this a plain number, such as 1250 or 12.5, with no $ or commas. If it is not known, leave it out")
        elif t == "b":
            if not isinstance(v, bool):
                self.add(where, "use true or false, without quotes")
        elif t == "d":
            if not to_day(v):
                self.add(where, 'write the date as "2026-12-31"')
        elif t in ("v", "cell"):
            if t == "cell" and v is None:
                return
            if isinstance(v, bool) or not isinstance(v, (int, float, str)) or (isinstance(v, float) and not math.isfinite(v)):
                self.add(where, 'use a number, or words in quotes such as "Free"')
            elif isinstance(v, str):
                self.value(v, S(60 if t == "v" else 900), where) if v.strip() or t == "v" else None
        elif t == "one" and v not in k[1]:
            self.add(where, f"use one of: {', '.join(k[1])}")

    def fields(self, d, spec, where):
        if not isinstance(d, dict):
            return self.add(where, "make this an object: { ... }")
        known = {k.rstrip("!"): v for k, v in spec.items()}
        for k in d:
            if k not in known:
                near = difflib.get_close_matches(str(k), known, 1)
                self.add(f"{where} > {k}" if where else str(k), "there is no such field here." + (f' Did you mean "{near[0]}"?' if near else "") + f" It takes: {', '.join(known)}")
        for k in spec:
            if k.endswith("!") and d.get(k[:-1]) is None:
                self.add(f"{where} > {k[:-1]}" if where else k[:-1], "this is needed")
        for k, v in d.items():
            if k in known and v is not None and not (v == "" and k + "!" not in spec):       # an empty optional field is one that was not given
                self.value(v, known[k], f"{where} > {k}" if where else k)


def to_day(v):
    try:
        return date.fromisoformat(v) if isinstance(v, str) and len(v) == 10 else None
    except ValueError:
        return None


def check(d):
    """(what must be fixed, what to look at). A page is only made when the first list is empty."""
    c = Check()
    if not isinstance(d, dict):
        return ["the file must hold one object: { ... }"], []
    c.fields({k: v for k, v in d.items() if k not in ("picture", "sections")}, PAGE, "")
    secs = d.get("sections", [])
    if not isinstance(secs, list) or len(secs) > 20:
        c.add("sections", "make this a list of 20 at most")
        secs = []
    if d.get("picture") is None:
        c.add("picture", "this is needed: the one large picture at the top. Choose one of: " + ", ".join(PICTURES))
    live = 0
    for where, b in ([("picture", d["picture"])] if d.get("picture") is not None else []) + [(f"sections {i + 1}", b) for i, b in enumerate(secs)]:
        kind = b.get("block") if isinstance(b, dict) else None
        if kind not in BLOCKS or (where == "picture" and kind not in PICTURES):
            near = difflib.get_close_matches(str(kind), PICTURES if where == "picture" else BLOCKS, 1)
            c.add(where + " > block", (f'there is no block "{kind}" here.' if kind else "this is needed.") + (f' Did you mean "{near[0]}"?' if near else "") + " Use one of: " + ", ".join(PICTURES if where == "picture" else BLOCKS))
            continue
        n = len(c.fix)
        c.fields(b, dict(FRAME, **BLOCKS[kind]), where)
        if where != "picture" and not b.get("title"):
            c.add(where + " > title", "this is needed: a few plain words over the section")
        live += b.get("try") is True
        if len(c.fix) == n and kind in MORE:
            MORE[kind](b, where, c)
    if live > 2:
        c.add('"try"', f"{live} controls on one page. Keep the one or two that answer a real question")
    h = d.get("headline")
    if isinstance(h, str):
        if len(h) > 95:
            c.look.append(f"headline: {len(h)} characters. Under 95 reads better this large")
        if isinstance(d.get("tool"), str) and h.strip().lower().rstrip(".") in (d["tool"].lower(), "summary", "report", "overview", "results"):
            c.look.append("headline: this is a label. Write what you found, as one plain sentence")
    if d.get("for") == "customer" and '"price"' in json.dumps(d) and not re.search(r"@\w|https?://|\bwww\.|\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}|\+\d[\d ]{7,}", json.dumps(d)):
        c.look.append("sections: a price, and no way to say yes. Add a text section with the phone, email or link the owner gives you")
    return c.fix, c.look


def more_ladder(b, w, c):
    last = None
    for i, x in enumerate(b["offers"]):
        if x.get("price") is None and not x.get("missing"):
            c.add(f"{w} > offers {i + 1} > price", 'this is needed. Use "Free" for a free step, or "missing": true when the offer does not exist yet')
        p = x.get("price")
        if isinstance(p, (int, float)):
            if last is not None and p < last:
                c.add(f"{w} > offers {i + 1} > price", f"{p:g} comes after {last:g}. List the offers from the lowest price to the highest")
            last = p
    if sum(1 for x in b["offers"] if x.get("next")) > 1:
        c.add(f"{w} > offers", 'mark one offer at most with "next": true')


def more_funnel(b, w, c):
    last = None
    for i, x in enumerate(b["stages"]):
        n = x.get("count")
        if n is None:
            continue
        if n < 0 or n != int(n):
            c.add(f"{w} > stages {i + 1} > count", "use a whole number of people, 0 or more")
        if last is not None and n > last[1]:
            c.add(f"{w} > stages {i + 1} > count", f"{n:g} is more than the {last[1]:g} at stage {last[0]}. Count the same people over the same weeks, or leave this count out")
        last = (i + 1, n)
        if x.get("exact") is not None and abs(x["exact"] - n) > .5:
            c.add(f"{w} > stages {i + 1} > exact", "is the same number before rounding, so it stays within half of count")
    if b.get("try") and any(x.get("count") is None for x in b["stages"]) or b.get("try") and not b["stages"][-1].get("count"):
        c.add(f"{w} > try", "the control needs a count above 0 at every stage. Leave it out until there is one")


def more_seats(b, w, c):
    names = [x["name"].strip().lower() for x in b["seats"]]
    under = {}
    for i, x in enumerate(b["seats"]):
        if names.count(names[i]) > 1:
            c.add(f"{w} > seats {i + 1} > name", f'two seats are called "{x["name"]}". Give each its own name')
        u = x.get("under")
        if u:
            if u.strip().lower() not in names:
                near = difflib.get_close_matches(u, [y["name"] for y in b["seats"]], 1)
                c.add(f"{w} > seats {i + 1} > under", f'there is no seat called "{u}".' + (f' Did you mean "{near[0]}"?' if near else ""))
            under[names[i]] = u.strip().lower()
    for n in under:
        seen, at = set(), n
        while at in under and at not in seen:
            seen.add(at)
            at = under[at]
        if at in seen:
            return c.add(f"{w} > seats", f'the seats go round in a circle at "{at}". One seat must be at the top, with no "under"')


def more_scores(b, w, c):
    for i, x in enumerate(b["scores"]):
        h = x.get("history") or []
        if h and h[-1] is not None and x.get("now") is not None and h[-1] != x["now"]:
            c.add(f"{w} > scores {i + 1} > now", f"it says {x['now']:g}, but the last number in history is {h[-1]:g}. The history ends with this week")
        if x.get("goal") is not None and not x.get("better"):
            c.add(f"{w} > scores {i + 1} > better", 'say which side of the goal is good: "higher" or "lower"')


def more_path(b, w, c):
    dated = [bool(x.get("on")) for x in b["steps"]]
    for i, x in enumerate(b["steps"]):
        if not x.get("on") and not x.get("when"):
            c.add(f"{w} > steps {i + 1}", 'give it a date ("on": "2026-12-31") or words ("when": "Day 3")')
        if x.get("to") and (not x.get("on") or to_day(x["to"]) < to_day(x["on"])):
            c.add(f"{w} > steps {i + 1} > to", 'this is the last day, so it needs an "on" that comes before it')
    if any(dated) and not all(dated):
        c.look.append(f"{w}: some steps have no date, so all of them are spaced evenly and today is not marked")
    if sum(1 for x in b["steps"] if x.get("now")) > 1:
        c.add(f"{w} > steps", 'mark one step at most with "now": true')


def more_debate(b, w, c):
    d = b.get("decision")
    if d and not d.get("agrees") and not d.get("call"):
        c.add(f"{w} > decision", 'say what was decided ("call"), or "agrees": true when the call above stands')
    if d and d.get("agrees") and not b.get("verdict"):
        c.add(f"{w} > decision > agrees", 'there is no "verdict" to agree with')


def more_portrait(b, w, c):
    if b.get("words") and not b.get("source"):
        c.look.append(f"{w} > words: no source. Only words a real client said go here. Say where they were said, or leave them out")


def more_voices(b, w, c):
    for i, x in enumerate(b["quotes"]):
        if x.get("mark") and x["mark"] not in x["words"]:
            c.add(f"{w} > quotes {i + 1} > mark", "these exact words are not in the quote. Copy them from it")
        if not x.get("source") and not x.get("guess"):
            c.look.append(f"{w} > quotes {i + 1}: no source. Say where it was said, or leave the quote out")
    if b.get("try") and len({x.get("theme") for x in b["quotes"] if x.get("theme")}) < 2:
        c.add(f"{w} > try", 'the control needs quotes with at least two different "theme" values')


def more_map(b, w, c):
    for i, x in enumerate(b["points"]):
        for k in "xy":
            if not 0 <= x[k] <= 10:
                c.add(f"{w} > points {i + 1} > {k}", "use 0 to 10: 0 is the low end, 10 is the high end")
    if sum(1 for x in b["points"] if x.get("you")) != 1:
        c.add(f"{w} > points", 'mark exactly one point with "you": true')


def more_flow(b, w, c):
    for i, x in enumerate(b["steps"]):
        if x.get("branch") and i == 0 and len(b["steps"]) == 1:
            c.add(f"{w} > steps", "add at least one more step")


def more_spread(b, w, c):
    top = b.get("most") or 5
    if top not in (3, 4, 5, 10):
        return c.add(f"{w} > most", "the best score is 3, 4, 5 or 10. Leave it out for 5")
    for i, x in enumerate(b["ideas"]):
        if len(x["scores"]) != len(b["questions"]):
            c.add(f"{w} > ideas {i + 1} > scores", f"it has {len(x['scores'])}, and there are {len(b['questions'])} questions. Use null for one that is not scored")
        if any(v is not None and not (1 <= v <= top and v == int(v)) for v in x["scores"]):
            c.add(f"{w} > ideas {i + 1} > scores", f"use whole numbers from 1 to {top:g}")
    if b.get("try") and len(b["questions"]) < 2:
        c.add(f"{w} > try", "the control needs at least two questions")


def more_checklist(b, w, c):
    if bool(b.get("items")) == bool(b.get("groups")):
        c.add(w, 'give it "items", or "groups" that each hold items, and not both')


def more_script(b, w, c):
    for i, x in enumerate(b["lines"]):
        if len([k for k in x if x[k]]) != 1:
            c.add(f"{w} > lines {i + 1}", 'one of these in each line: "stage", "you", "them" or "note"')


def more_answers(b, w, c):
    for i, x in enumerate(b["answers"]):
        if not x.get("a") and not x.get("say"):
            c.add(f"{w} > answers {i + 1}", 'it needs "say" (the words to say) or "a" (the answer)')


def more_table(b, w, c):
    for i, r in enumerate(b["rows"]):
        if len(r) != len(b["columns"]):
            c.add(f"{w} > rows {i + 1}", f"it has {len(r)} cells, and there are {len(b['columns'])} columns")


def more_text(b, w, c):
    for i, x in enumerate(b.get("links") or []):
        if not re.match(r"(?i)(https?://|mailto:|tel:)", x["url"]):
            c.add(f"{w} > links {i + 1} > url", "start it with https://, mailto: or tel:")


MORE = {k[5:]: v for k, v in list(globals().items()) if k.startswith("more_")}


# ------------------------------------------------------------------------------------------------ small helpers
def num(v, unit=""):
    """A number the way people write it: 1250 is 1,250; "$" goes in front, "%" sits against it, other units follow."""
    s = f"{abs(v):,.0f}" if float(v) == int(v) else f"{abs(v):,.2f}".rstrip("0") if abs(v) < 100 and unit != "$" else f"{abs(v):,.2f}" if unit == "$" else f"{abs(v):,.1f}"
    s = s.rstrip(".")
    return ("-" if v < 0 else "") + (unit if unit in ("$", "€", "£") else "") + s + ("" if unit in ("$", "€", "£", "") else unit if unit == "%" else " " + unit)


def price(v):
    return num(v, "$") if isinstance(v, (int, float)) else str(v or "")


def when(d, lang, year=False):
    d = to_day(d) if isinstance(d, str) else d
    m = MONTHS[lang][d.month - 1]
    return f"{d.day} de {m}" + (f" de {d.year}" if year else "") if lang == "es" else f"{m} {d.day}" + (f", {d.year}" if year else "")


def short(d, lang):
    d = to_day(d) if isinstance(d, str) else d
    m = MONTHS[lang][d.month - 1][:3]
    return f"{d.day} {m}" if lang == "es" else f"{m} {d.day}"


def wide_of(s, px=8.4):
    return sum(px * (1.9 if unicodedata.east_asian_width(c) in "WF" else .55 if c in "il.,' " else 1.4 if c in "MWmw" else 1) for c in str(s))


def rows_of(s, width, px=8.4):
    """About how many lines these words take in this width."""
    n, at = 1, 0
    for word in str(s or "").split():
        w = wide_of(word + " ", px)
        if at and at + w > width:
            n, at = n + 1, 0
        n, at = n + int(w // width), at + w % width
    return n if s else 0


def script_json(d):
    return json.dumps(d, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


# ------------------------------------------------------------------------------------------------ the pictures
# Each takes (block, language, today, id) and gives (html, the line under it, script). Text is set in HTML so it wraps; light and lines are drawn.
CSS_OF, DRAW = {}, {}


def draws(name, css):
    def keep(f):
        DRAW[name], CSS_OF[name] = f, css
        return f
    return keep


@draws("ladder", """
.ld{list-style:none;margin:0;padding:22px 0 0;display:grid;grid-template-columns:repeat(var(--k),minmax(0,1fr));align-items:end}.ld li{position:relative;display:flex;flex-direction:column;--c:var(--cyan)}
.ld .tx1{padding:0 14px 14px 16px;overflow-wrap:break-word}.ld .pr1{display:block;font-family:var(--fh);font-size:clamp(23px,calc(17vw / var(--k)),44px);font-weight:680;letter-spacing:-.035em;line-height:1.04;overflow-wrap:anywhere}.ld .pr1.lg{font-size:clamp(19px,calc(11vw / var(--k)),27px);line-height:1.12}.ld .nm{display:block;font-weight:620;font-size:18px;line-height:1.25;margin:7px 0 4px}.ld .wt{color:var(--ink2);font-size:15px;line-height:1.42;margin:0}
.ld .rise{position:relative;min-height:calc(var(--i) * clamp(34px,4.4vw,54px) + 26px);border-top:3px solid var(--c);background:linear-gradient(180deg,color-mix(in srgb,var(--c) calc(22% + var(--i) / var(--k) * 24%),transparent),color-mix(in srgb,var(--blue) 12%,transparent) 62%,transparent);box-shadow:0 -14px 40px -16px color-mix(in srgb,var(--c) var(--gl),transparent);padding:12px 12px 12px 16px;font-size:14.5px;line-height:1.4;color:var(--ink)}
.ld .rise:before{content:"";position:absolute;left:0;top:-3px;width:3px;height:calc(clamp(34px,4.4vw,54px) + 3px);background:var(--c)}.ld li:first-child .rise:before{display:none}.ld .rise b{display:block;color:var(--ink);font-weight:600}
.ld .gap{--c:var(--gold)}.ld .gap .rise{border-top-style:dashed;background:none;box-shadow:none;background:repeating-linear-gradient(135deg,color-mix(in srgb,var(--gold) 13%,transparent) 0 7px,transparent 7px 17px)}.ld .gap .rise:before{background:repeating-linear-gradient(var(--gold) 0 6px,transparent 6px 11px)}.ld .gap .pr1{color:var(--gold)}
.ld .nx{--c:var(--mint)}.ld .tag{display:inline-block;color:var(--mint);font-weight:620;font-size:15px;margin-bottom:6px}
@media screen and (max-width:700px){.ld{display:flex;align-items:stretch;flex-direction:column-reverse;padding-top:8px}.ld li{margin-left:calc((var(--i) - 1) * clamp(8px,3vw,18px));border-left:3px solid var(--c);border-top:3px solid var(--c);background:linear-gradient(100deg,color-mix(in srgb,var(--c) calc(8% + var(--i) / var(--k) * 15%),transparent),transparent 85%);padding:14px 0 16px 16px}.ld .gap{border-style:dashed;border-right:0;border-bottom:0}.ld .tx1{padding:0}.ld .pr1,.ld .pr1.lg{font-size:29px}.ld .pr1.lg{font-size:23px}.ld .rise{min-height:0;border:0;background:none!important;box-shadow:none;padding:6px 0 0}.ld .rise:before{display:none}.ld .rise:empty{display:none}.ld .rise b{display:inline}.ld .wt{font-size:15.5px}}
@media print{.ld{padding-top:4px}.ld .tx1{padding:0 7px 5px 8px}.ld .pr1{font-size:15pt}.ld .pr1.lg{font-size:10.5pt}.ld .nm{font-size:9pt;margin:2px 0 1px}.ld .wt,.ld .rise{font-size:7.8pt;line-height:1.25}.ld .rise{min-height:calc(var(--i) * 17px + 12px);padding:5px 6px 5px 8px}.ld .rise:before{height:20px}.ld .tag{font-size:8pt;margin:0}}
""")
def ladder(b, lang, today, i):
    w, o = SAY[lang], [f'<ol class="ld" style="--k:{len(b["offers"])}">']
    for n, x in enumerate(b["offers"]):
        gap = x.get("missing")
        p = price(x.get("price")) or w["gap"]
        o.append(f'<li class="{"gap" if gap else "nx" if x.get("next") else ""}" style="--i:{n + 1}"><div class="tx1">' + (f'<span class="tag">{w["next"]}</span>' if x.get("next") else "") + f'<b class="pr1{" lg" if len(p) > (8 if len(b["offers"]) < 6 else 6) else ""}">{E(p)}</b><span class="nm">{E(x["name"])}</span>'
                 + (f'<p class="wt">{E(x["what"])}</p>' if x.get("what") else "") + '</div><div class="rise">' + (f'<b>{w["up"]}: </b>{E(x["leads_up"])}' if x.get("leads_up") else "") + "</div></li>")
    return "".join(o) + "</ol>", w["ladder"], ""


@draws("funnel", """
.fn{position:relative;padding-top:20px}.fn ol{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(var(--k),minmax(0,1fr))}.fn .hd li{padding:0 14px 14px 0;display:flex;flex-direction:column;justify-content:flex-end}.fn .ct{display:block;font-family:var(--fh);font-size:min(clamp(26px,calc(20vw / var(--k)),58px),calc((min(92vw,1120px) / var(--k) - 16px) / (var(--n) * .62)));font-weight:690;letter-spacing:-.04em;line-height:1;overflow-wrap:anywhere}.fn .ct.no{font-size:19px;letter-spacing:-.01em;line-height:1.2;color:var(--gold)}.fn .nm{font-size:17px;font-weight:600;line-height:1.25;margin-top:6px;overflow-wrap:break-word}.fn .nt{color:var(--mute);font-size:14.5px;line-height:1.4}
.fn svg{display:block;width:100%;height:clamp(190px,24vw,280px)}.fn .ft{margin-top:-92px;position:relative}.fn .ft li{padding:0 38% 0 0;min-height:74px;color:var(--ink2);font-size:14.5px;line-height:1.35}.fn .ft b{display:block;font-family:var(--fh);font-size:clamp(20px,2.4vw,30px);font-weight:670;letter-spacing:-.03em;color:var(--ink);line-height:1.1}.fn .ft .low,.fn .ft .low b{color:var(--red)}
@media screen and (max-width:700px){.fn{display:grid;grid-template-columns:104px minmax(0,1fr);gap:0 18px;padding-top:12px}.fn svg.n{height:100%;width:104px;grid-column:1;grid-row:1}.fn .hd{display:grid;grid-template-columns:minmax(0,1fr);grid-auto-rows:1fr;grid-column:2;grid-row:1}.fn .hd li{justify-content:flex-start;padding:0 0 22px;min-height:118px}.fn .ct{font-size:36px}.fn .ft{display:none}.fn .mb{display:block!important;font-size:15px;color:var(--ink2);margin-top:5px}.fn .mb b{color:var(--ink)}.fn .mb.low,.fn .mb.low b{color:var(--red)}}
.fn .mb{display:none}
@media print{.fn{padding-top:4px;display:block}.fn svg.w{display:block!important;height:112px}.fn .ct{font-size:19pt}.fn .ct.no{font-size:9pt}.fn .nm{font-size:8.8pt;margin-top:1px}.fn .nt{font-size:7.6pt}.fn .hd li{padding-bottom:5px}.fn .ft{margin-top:-40px}.fn .ft li{font-size:7.4pt;min-height:30px;padding-right:36%}.fn .ft b{font-size:11.5pt}}
""")
def funnel(b, lang, today, i):
    w, st = SAY[lang], b["stages"]
    k, c = len(st), [x.get("count") for x in st]
    known = any(v is not None for v in c)
    top = max([v for v in c if v is not None] or [1]) or 1
    size, last = [], 1.0
    for n, v in enumerate(c):
        last = (1 - .72 * n / max(1, k - 1)) if not known else max(.022, (v / top) ** .5) if v is not None else last
        size.append(last)
    x_ = [x.get("exact", v) if v else v for x, v in zip(st, c)]          # an estimate keeps its decimals for the rates, so they agree with the plan the counts came from
    rate = [x_[n + 1] / x_[n] if c[n] and c[n + 1] is not None else None for n in range(k - 1)]
    worst = min((r for r in rate if r is not None), default=None)
    worst = rate.index(worst) if worst is not None and worst < 1 and sum(r is not None for r in rate) > 1 else None
    leak = next((n for n, x in enumerate(st[:-1]) if x.get("leak") and rate[n] is not None), None)      # the step this page is about, when it is not simply the lowest
    why = w["least"] if leak is None or leak == worst else w["here"]
    worst = worst if leak is None else leak
    go = lambda r: "0%" if r == 0 else w["less"] if r < .01 else f"{r * 100:.0f}%"

    def stream(cls, W, H, deep, down):
        """The people as one stream: level on top, and what is lost falls away at each step."""
        P = (lambda x, y: f"{y:.1f} {x:.1f}") if down else (lambda x, y: f"{x:.1f} {y:.1f}")
        cw, top0, d, falls, dash = W / k, 6, [], [], []
        low = lambda n: top0 + size[n] * deep
        edge = f"M{P(0, low(0))}"
        for n in range(k):
            a, z = n * cw, (n + 1) * cw
            if n == k - 1:
                edge += f"L{P(z, low(n))}"
                break
            s, m = a + cw * .62, a + cw * .86
            edge += f"L{P(s, low(n))}C{P(m, low(n))} {P(m, low(n + 1))} {P(z - cw * .03, low(n + 1))}"
            if rate[n] is not None and rate[n] < 1 and known:
                bad, z2, y0, y1 = n == worst, z - cw * .03, low(n), low(n + 1)
                many = max(1, round(20 * (1 - rate[n])))
                for j in range(many):                 # one falling line for about every 5 in 100 who left
                    want, lo_, hi_ = s + (z2 - s) * (j + .5) / many, 0.0, 1.0
                    for _ in range(24):
                        t = (lo_ + hi_) / 2
                        at_x = s * (1 - t) ** 3 + 3 * m * (1 - t) * t + z2 * t ** 3
                        lo_, hi_ = (t, hi_) if at_x < want else (lo_, t)
                    y = y0 * ((1 - t) ** 3 + 3 * (1 - t) ** 2 * t) + y1 * (3 * (1 - t) * t ** 2 + t ** 3)
                    falls.append(f'<path d="M{P(want, y)}L{P(want + .02, H)}" stroke="url(#{"r" if bad else "f"}{i}{cls})" stroke-width="{3.4 if not down else 2.6}" fill="none" vector-effect="non-scaling-stroke"/>')
        body = f"M{P(0, top0)}" + edge.replace("M", "L", 1) + f"L{P(W, top0)}Z"
        for n in range(k):
            if known and c[n] is None:
                dash.append(f'<path d="M{P(n * cw + 4, low(n))}L{P((n + 1) * cw - 4, low(n))}" stroke="var(--gold)" stroke-width="3" stroke-dasharray="3 7" fill="none" vector-effect="non-scaling-stroke"/>')
        g = 'x1="0" y1="0" x2="1" y2="0"' if not down else 'x1="0" y1="0" x2="0" y2="1"'
        g2 = f'x1="0" y1="{top0}" x2="0" y2="{H}"' if not down else f'x1="{top0}" y1="0" x2="{H}" y2="0"'
        look = f'fill="url(#s{i}{cls})"' if known else 'fill="color-mix(in srgb,var(--cyan) 9%,transparent)"'
        return (f'<svg class="{cls}" viewBox="0 0 {W if not down else H} {H if not down else W}" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="s{i}{cls}" {g}><stop style="stop-color:var(--fill2)"/><stop offset="1" style="stop-color:var(--fill)"/></linearGradient>'
                + "".join(f'<linearGradient id="{q}{i}{cls}" gradientUnits="userSpaceOnUse" {g2}><stop style="stop-color:var({col})" stop-opacity="{op}"/><stop offset="1" style="stop-color:var({col})" stop-opacity="0"/></linearGradient>' for q, col, op in (("f", "--fill2", ".85"), ("r", "--red", "1")))
                + f'</defs>{"".join(falls)}<path d="{body}" {look}/><path d="M{P(0, top0)}L{P(W, top0)}" style="stroke:var(--hi)" stroke-opacity=".75" stroke-width="2" vector-effect="non-scaling-stroke" fill="none"{"" if known else " stroke-dasharray=" + chr(34) + "4 7" + chr(34)}/>'
                + (f'<path d="{edge}" style="stroke:var(--cyan)" stroke-width="1.6" stroke-opacity=".8" fill="none" vector-effect="non-scaling-stroke"{"" if known else " stroke-dasharray=" + chr(34) + "4 7" + chr(34)}/>') + "".join(dash) + "</svg>")
    heads, foot = [], []
    for n, x in enumerate(st):
        r = rate[n] if n < k - 1 else None
        less = f'<b>{go(r)}</b> {w["goon"]}. {num(c[n] - c[n + 1])} {w["stop"]}.' if r is not None else ""
        low = " low" if n == worst else ""
        heads.append(f'<li>' + (f'<b class="ct" style="--n:{len(num(c[n]))}">{num(c[n])}</b>' if c[n] is not None else f'<b class="ct no">{w["nocount"]}</b>' if known else "") + f'<span class="nm">{E(x["name"])}</span>' + (f'<span class="nt">{E(x["note"])}</span>' if x.get("note") else "") + (f'<span class="mb{low}">{less}{" " + why + "." if low else ""}</span>' if less else "") + "</li>")
        foot.append(f'<li class="{low.strip()}">' + (f'<b>{go(r)}</b>{w["goon"]}<br>{num(c[n] - c[n + 1])} {w["stop"]}' + (f'<br>{why}' if low else "") if r is not None else "") + "</li>")
    pic = f'<div class="fn" style="--k:{k}"><ol class="hd">{"".join(heads)}</ol>{stream("w", 1120, 280, 176, False)}{stream("n", 700, 104, 92, True)}' + (f'<ol class="ft" aria-hidden="true">{"".join(foot)}</ol>' if known else "") + "</div>"
    lab = js = ""
    if b.get("try"):
        opts = "".join(f'<option value="{n}"{" selected" if n == (worst if worst is not None else 0) else ""}>{E(st[n]["name"])}</option>' for n in range(k - 1))
        lab = (f'<div class="lab noprint" id="l{i}" hidden><h2>{w["tryf"]}</h2><p>{w["tryfp"]}</p><div class="dials"><label for="s{i}">{w["step"]}<select id="s{i}">{opts}</select></label><label for="r{i}">{w["rate"]} <b id="o{i}"></b><input type="range" id="r{i}" min="0" max="100" step="1"></label></div>'
               f'<div class="res" aria-live="polite"><div><span>{w["end"]}: {E(st[-1]["name"])}</span><b id="e{i}"></b><span>{w["now"]}: {num(c[-1])}</span></div><div><span>{w["more"]}</span><b id="d{i}"></b></div></div></div>')
        js = """{const C=%s,q=x=>document.getElementById(x+'%s'),f=n=>Math.round(n).toLocaleString('en-US'),R=n=>C[n+1]/C[n];
const go=()=>{const n=+q('s').value,r=+q('r').value/100,a=Math.abs(r-R(n))<.005?C.at(-1):C.at(-1)*r/R(n),d=Math.round(a)-Math.round(C.at(-1));q('o').textContent=Math.round(r*100)+'%%';q('e').textContent=f(a);q('d').textContent=(d>0?'+':'')+f(d);q('d').className=d<0?'neg':''};
const pick=()=>{q('r').value=Math.round(R(+q('s').value)*100);go()};q('s').onchange=pick;q('r').oninput=go;q('l').hidden=false;pick()}
""" % (script_json(x_), i)
    return pic, w["funnel"] if known else w["funnel0"], js, lab


@draws("seats", """
.se{padding-top:22px}.se ul{list-style:none;margin:0;padding:0}.seat{--c:var(--c1);position:relative;border-radius:var(--r2);padding:15px 16px 16px;background:linear-gradient(180deg,color-mix(in srgb,var(--c) 26%,transparent),color-mix(in srgb,var(--c) 5%,transparent) 75%);border-top:4px solid var(--c);box-shadow:0 -18px 44px -22px color-mix(in srgb,var(--c) var(--gl),transparent);overflow-wrap:break-word;height:100%}
.seat .fu{display:block;color:var(--ink);font-size:15px;line-height:1.3}.seat .wh{display:block;font-family:var(--fh);font-size:clamp(22px,2.3vw,29px);font-weight:670;letter-spacing:-.025em;line-height:1.1;margin:2px 0 8px;overflow-wrap:anywhere}.seat .du{color:var(--ink2);font-size:14.5px;line-height:1.4}.seat .du li{padding:3px 0 3px 14px;position:relative}.seat .du li:before{content:"";position:absolute;left:0;top:.72em;width:6px;height:2px;background:var(--c)}
.seat.open{--c:var(--gold);border:2px dashed var(--gold);background:radial-gradient(90% 90% at 50% 0,color-mix(in srgb,var(--gold) 24%,transparent),transparent)}.seat.open .wh{color:var(--gold)}
.se .topr{display:flex;flex-wrap:wrap;justify-content:center;gap:14px}.se .topr>li{flex:1 1 300px;max-width:420px}.se .topr .du{columns:2 150px;column-gap:20px}.se .topr .du li{break-inside:avoid}
.se .ln{display:block;width:2px;height:26px;margin:0 auto;background:var(--mute);opacity:.6}.se .cols{display:grid;grid-template-columns:repeat(var(--k),minmax(0,1fr));gap:0 14px;margin-bottom:22px}.se .cols>li{position:relative;padding-top:24px;display:flex;flex-direction:column}.se .cols>li>.seat{height:auto;flex:none}.se .cols>li:before{content:"";position:absolute;top:0;left:-7px;right:-7px;height:2px;background:var(--mute);opacity:.6}.se .cols>li:first-child:before{left:50%}.se .cols>li:last-child:before{right:50%}.se .cols>li:only-child:before{display:none}.se .cols>li:after{content:"";position:absolute;top:0;left:calc(50% - 1px);width:2px;height:24px;background:var(--mute);opacity:.6}
.se .kids{padding-left:16px!important;margin-left:10px!important}.se .kids>li{padding-top:14px;position:relative}.se .kids>li:before{content:"";position:absolute;left:-18px;top:40px;width:18px;height:2px;background:color-mix(in srgb,var(--mute) 60%,transparent)}.se .kids>li:after{content:"";position:absolute;left:-18px;top:0;bottom:0;width:2px;background:color-mix(in srgb,var(--mute) 60%,transparent)}.se .kids>li:last-child:after{bottom:auto;height:42px}.se .kids .wh{font-size:21px}
.held{display:flex;flex-wrap:wrap;gap:12px 34px;margin:4px 0 0!important;padding:18px 0 0!important;border-top:1px solid var(--line)}.held li{font-size:15px;color:var(--ink2);overflow-wrap:anywhere}.held b{color:var(--ink);font-size:18px;margin-right:8px}.held i{display:inline-block;width:13px;height:13px;border-radius:50%;background:var(--c);margin-right:4px;vertical-align:-1px;box-shadow:0 0 14px color-mix(in srgb,var(--c) var(--gl),transparent)}.held .op i{background:none;border:2px dashed var(--gold)}
@media screen and (max-width:700px){.se{padding-top:12px}.se .topr{display:block}.se .topr>li+li{margin-top:14px}.se .topr .du{columns:auto}.se .ln{margin:0 0 0 10px;height:12px}.se .cols{display:block;margin:0 0 20px 10px!important;border-left:2px solid color-mix(in srgb,var(--mute) 60%,transparent);padding-left:16px!important}.se .cols>li{padding-top:14px}.se .cols>li:before,.se .cols>li:first-child:before{left:-16px;right:auto;top:40px;width:16px;opacity:.6}.se .cols>li:only-child:before{display:block}.se .cols>li:after{display:none}.held li{width:100%}}
@media print{.se{padding-top:4px}.seat{padding:5px 8px 6px;border-top-width:2.5px;break-inside:avoid;border-radius:7px}.seat .fu{font-size:7.8pt}.seat .wh{font-size:11.5pt;margin:0 0 2px}.seat .du{font-size:7.4pt;line-height:1.25}.seat .du li{padding:.5px 0 .5px 9px}.se .ln{height:9px}.se .cols{gap:0 7px;margin-bottom:7px}.se .cols>li{padding-top:9px}.se .cols>li:after{height:9px}.se .kids{padding-left:8px!important;margin-left:4px!important}.se .kids>li{padding-top:5px}.se .kids>li:before{left:-9px;width:9px;top:16px}.se .kids>li:after{left:-9px}.se .kids>li:last-child:after{height:17px}.se .kids .wh{font-size:9.6pt}.held{gap:2px 16px;padding-top:6px!important}.held li{font-size:7.8pt}.held b{font-size:8.8pt;margin-right:4px}.held i{width:7px;height:7px;margin-right:2px}}
""")
def seats(b, lang, today, i):
    w, ss = SAY[lang], b["seats"]
    low = lambda s: (s or "").strip().lower()
    count = {}
    for x in ss:
        if low(x.get("who")):
            count.setdefault(low(x["who"]), [x["who"].strip(), 0])[1] += 1
    order = sorted(count, key=lambda n: -count[n][1])
    hue = {n: HUES[j] if j < len(HUES) else "--mute" for j, n in enumerate(order)}
    kids = lambda n: [x for x in ss if low(x.get("under")) == low(n)]

    def seat(x):
        who = low(x.get("who"))
        duties = "".join(f"<li>{E(q)}</li>" for q in x.get("does") or [])
        return f'<div class="seat{"" if who else " open"}"' + (f' style="--c:var({hue[who]})"' if who else "") + f'><span class="fu">{E(x["name"])}</span><b class="wh">{E(x["who"]) if who else w["open"]}</b>' + (f'<ul class="du">{duties}</ul>' if duties else "") + "</div>"

    def tree(xs):
        return '<ul class="kids">' + "".join(f"<li>{seat(x)}{tree(kids(x['name'])) if kids(x['name']) else ''}</li>" for x in xs) + "</ul>"
    tops = [x for x in ss if not x.get("under")]
    o = ['<div class="se">']
    alone = [x for x in tops if not kids(x["name"])] if len(tops) > 3 else []
    groups = [[x] for x in tops if x not in alone] + ([alone] if alone else []) if len(tops) > 1 and any(kids(x["name"]) for x in tops) else [tops] if len(tops) <= 3 else [[], ]
    for g in groups:
        under = [k for x in g for k in kids(x["name"])] if g else tops
        if g:
            o.append('<ul class="topr">' + "".join(f"<li>{seat(x)}</li>" for x in g) + "</ul>")
        k = 5 if len(under) in (5, 9, 10) or len(under) > 12 else 4 if len(under) in (4, 7, 8, 11, 12) else 3
        for r in range(0, len(under), k):
            row = under[r:r + k]
            o.append((f'<i class="ln"></i>' if g else "") + f'<ul class="cols" style="--k:{len(row)}">' + "".join(f"<li>{seat(x)}{tree(kids(x['name'])) if kids(x['name']) else ''}</li>" for x in row) + "</ul>")
    n_open = sum(1 for x in ss if not low(x.get("who")))
    word = E(b.get("many") or w["seats"]) if len(ss) != 1 else E(b.get("one") or w["seat"])
    say = lambda n: f'{n} {w["of"]} {len(ss)} {word}'
    o.append(f'<ul class="held" aria-label="{w["held"]}">' + "".join(f'<li style="--c:var({hue[n]})"><b>{E(count[n][0])}</b><span aria-hidden="true">{"<i></i>" * count[n][1]}</span> {say(count[n][1])}</li>' for n in order)
             + (f'<li class="op"><b>{w["open"]}</b><span aria-hidden="true">{"<i></i>" * n_open}</span> {say(n_open)}</li>' if n_open else "") + "</ul></div>")
    return "".join(o), "", ""


@draws("scores", """
.sc{list-style:none;margin:0;padding:14px 0 0}.sc li{--c:var(--mint);display:grid;grid-template-columns:minmax(0,230px) minmax(0,1fr) minmax(0,150px) minmax(0,112px);gap:4px 26px;align-items:center;padding:12px 0;border-bottom:1px solid var(--line);position:relative}.sc li.off{--c:var(--red)}.sc li.no{--c:var(--gold)}.sc li.fr{--c:var(--cyan)}.sc li.off:before{content:"";position:absolute;inset:0 max(-30px,-4vw);background:linear-gradient(90deg,transparent,color-mix(in srgb,var(--red) 10%,transparent) 70%,transparent);pointer-events:none}
.sc .nm{font-weight:610;font-size:18px;line-height:1.25;overflow-wrap:break-word}.sc .ow{display:block;color:var(--mute);font-weight:400;font-size:14.5px;margin-top:2px}.sc .sp{position:relative;height:78px}.sc .sp svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}.sc .sp i{position:absolute;width:13px;height:13px;margin:-6.5px;border-radius:50%;background:var(--c);box-shadow:0 0 0 5px color-mix(in srgb,var(--c) 25%,transparent),0 0 24px color-mix(in srgb,var(--c) var(--gl),transparent)}.sc .sp em{position:absolute;font-style:normal;color:var(--mute);font-size:14.5px;top:50%;transform:translateY(-50%);left:0;right:0;border-bottom:0}
.sc .nw{font-family:var(--fh);font-size:clamp(30px,3.6vw,44px);font-weight:690;letter-spacing:-.04em;line-height:1.02;text-align:right;color:var(--ink);overflow-wrap:anywhere}.sc .nw.lg{font-size:clamp(21px,2.2vw,27px);letter-spacing:-.03em}.sc .nw small{display:block;font:400 14.5px/1.3 var(--fb);letter-spacing:0;color:var(--mute)}.sc .off .nw{color:var(--red)}.sc .no .nw{color:var(--gold);font-size:19px;letter-spacing:-.01em;line-height:1.2}.sc .gl{color:var(--ink2);font-size:15px;line-height:1.3}.sc .gl b{display:block;color:var(--ink);font-size:19px;font-weight:600}.sc .nt{grid-column:1/-1;color:var(--ink2);font-size:15px;margin:0;max-width:80ch;overflow-wrap:break-word}
@media screen and (max-width:700px){.sc li{grid-template-columns:minmax(0,1fr) minmax(0,auto);gap:2px 16px;padding:16px 0}.sc .sp{grid-column:1/-1;grid-row:3;height:64px;margin:6px 6px 4px 0}.sc .nm{grid-row:1/3}.sc .nw{font-size:36px;max-width:48vw}.sc .nw.lg{font-size:24px}.sc .gl{text-align:right}.sc .gl b{display:inline;font-size:16px}.sc li:not(:has(.sp svg)) .sp{height:28px}}
@media print{.sc{padding-top:2px}.sc li{grid-template-columns:1.75in minmax(0,1fr) 1in .8in;padding:3px 0;gap:0 14px;break-inside:avoid}.sc .nm{font-size:9.2pt}.sc .ow,.sc .gl,.sc .nt,.sc .sp em{font-size:7.6pt;margin:0}.sc .sp{height:30px}.sc .sp i{width:6px;height:6px;margin:-3px;box-shadow:none}.sc .nw{font-size:15pt}.sc .nw.lg{font-size:10.5pt}.sc .nw small{font-size:7.4pt}.sc .no .nw{font-size:8.6pt}.sc .gl b{display:inline;font-size:9pt}}
""")
def scores(b, lang, today, i):
    w, rows = SAY[lang], []
    for x in b["scores"]:
        h = list(x.get("history") or [])
        now = x["now"] if x.get("now") is not None else h[-1] if h else None
        if not h and now is not None:
            h = [now]
        g, up = x.get("goal"), x.get("better") != "lower"
        st = "no" if now is None else "fr" if g is None else "" if (now >= g if up else now <= g) else "off"
        rows.append(({"off": 0, "no": 1, "fr": 2, "": 3}[st], x, h, now, g, up, st))
    rows.sort(key=lambda r: r[0])
    o, trend = ['<ol class="sc">'], False

    def big(v, u):
        if v is None:
            return f'<b class="nw">{w["none"]}</b>'
        near = u in ("$", "€", "£", "%", "")
        t = num(v, u if near else "")
        return f'<b class="nw{" lg" if len(t) > 7 else ""}">{E(t)}' + ("" if near else f"<small>{E(u)}</small>") + "</b>"
    for n, (_, x, h, now, g, up, st) in enumerate(rows):
        u, pts = x.get("unit") or "", [(j, v) for j, v in enumerate(h) if v is not None]
        if len(pts) > 1:
            trend = True
            vs = [v for _, v in pts] + ([g] if g is not None else [])
            lo, hi = min(vs), max(vs)
            lo, hi = lo - (hi - lo or 1) * .08, hi + (hi - lo or 1) * .08
            X, Y = lambda j: 1000 * j / (len(h) - 1), lambda v: 100 * (hi - v) / (hi - lo)
            base = Y(g) if g is not None else 100
            runs, run = [], []
            for j, v in enumerate(h):                 # a week with no number is a gap in the line, not a guess
                run.append((X(j), Y(v))) if v is not None else (runs.append(run), run := [])
            runs.append(run)
            line = "".join("M" + "L".join(f"{a:.1f} {c:.1f}" for a, c in r) for r in runs if len(r) > 1)
            area = "".join(f"M{r[0][0]:.1f} {base:.1f}L" + "L".join(f"{a:.1f} {c:.1f}" for a, c in r) + f"L{r[-1][0]:.1f} {base:.1f}Z" for r in runs if len(r) > 1)
            alone = "".join(f'<path d="M{r[0][0]:.1f} {r[0][1]:.1f}l.01 0" stroke="var(--mute)" stroke-width="9" stroke-linecap="round" vector-effect="non-scaling-stroke"/>' for r in runs if len(r) == 1 and r[0] != (X(pts[-1][0]), Y(pts[-1][1])))
            top, bot = ("var(--mint)", "var(--red)") if up else ("var(--red)", "var(--mint)")
            if g is None:
                top = bot = "var(--cyan)"
            q = f"{i}{n}"
            pic = (f'<svg viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true"><defs><clipPath id="a{q}"><rect x="-9" y="-9" width="1018" height="{base + 9:.1f}"/></clipPath><clipPath id="b{q}"><rect x="-9" y="{base:.1f}" width="1018" height="{118 - base:.1f}"/></clipPath></defs>'
                   + "".join(f'<g clip-path="url(#{c}{q})" style="color:{col}"><path d="{area}" fill="currentColor" fill-opacity=".26"/><path d="{line}" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></g>' for c, col in (("a", top), ("b", bot)))
                   + alone + (f'<path d="M0 {base:.1f}L1000 {base:.1f}" style="stroke:var(--ink2)" stroke-opacity=".75" stroke-width="1.4" stroke-dasharray="3 6" vector-effect="non-scaling-stroke"/>' if g is not None else "")
                   + f'</svg><i style="left:{X(pts[-1][0]) / 10:.2f}%;top:{Y(pts[-1][1]):.1f}%"></i>')
        else:
            pic = f"<em>{w['first'] if now is not None else ''}</em>"
        o.append(f'<li class="{st}"><span class="nm">{E(x["name"])}' + (f'<span class="ow">{E(x["owner"])}</span>' if x.get("owner") else "") + f'</span><div class="sp">{pic}</div>{big(now, u)}<span class="gl">'
                 + (f'{w["goal"]} <b>{E(num(g, u))}</b>' if g is not None else w["nogoal"]) + "</span>" + (f'<p class="nt">{E(x["note"])}</p>' if x.get("note") else "") + "</li>")
    return "".join(o) + "</ol>", w["scores"] if trend else w["scores0"], ""


@draws("path", """
.pa{position:relative}.pa .rd{position:absolute;left:0;right:0;height:6px;margin-top:-3px;border-radius:9px;background:linear-gradient(90deg,color-mix(in srgb,var(--mute) 55%,transparent) var(--p),color-mix(in srgb,var(--mute) 55%,transparent) 90%,transparent)}.pa .rd:before{content:"";position:absolute;inset:0;right:auto;width:var(--p);border-radius:9px;background:linear-gradient(90deg,var(--blue),var(--cyan));box-shadow:0 0 34px 2px color-mix(in srgb,var(--cyan) var(--gl),transparent)}
.pa .sg{position:absolute;height:16px;margin-top:-8px;border-radius:9px;background:color-mix(in srgb,var(--c2) 60%,transparent);border:1px solid var(--c2)}.pa .nowl{position:absolute;top:0;bottom:0;width:2px;margin-left:-1px;background:linear-gradient(180deg,var(--hi) 0 22px,color-mix(in srgb,var(--cyan) 26%,transparent) 48px calc(var(--y) - 44px),var(--hi) calc(var(--y) - 20px) calc(var(--y) + 20px),color-mix(in srgb,var(--cyan) 14%,transparent) calc(var(--y) + 44px),transparent)}.pa .lb{text-shadow:0 0 6px var(--bg2),0 0 6px var(--bg2)}.pa .nowd{position:absolute;width:12px;height:42px;margin:-21px -6px;border-radius:9px;background:var(--hi);box-shadow:0 0 34px 8px color-mix(in srgb,var(--cyan) var(--gl),transparent)}.pa .nowt{position:absolute;top:0;padding:0 10px;font-weight:650;font-size:16px;white-space:nowrap}.pa .nowt.r{transform:translateX(-100%)}
.pa .st1{position:absolute;width:1.5px;margin-left:-.75px;background:linear-gradient(var(--d),var(--c),color-mix(in srgb,var(--c) 30%,transparent))}.pa .dt{position:absolute;width:18px;height:18px;margin:-9px;border-radius:50%;background:var(--bg2);border:3px solid var(--c)}.pa .dt.f{background:var(--c);box-shadow:0 0 22px color-mix(in srgb,var(--c) var(--gl),transparent)}
.pa .lb{position:absolute;padding-left:11px;overflow-wrap:break-word}.pa .lb b,.pav b{display:block;font-family:var(--fh);font-size:19px;font-weight:650;letter-spacing:-.018em;line-height:1.18}.pa .lb span,.pav .dy{display:block;color:var(--c);font-weight:600;font-size:15px;line-height:1.35}.pa .lb p,.pav p{margin:3px 0 0;color:var(--ink2);font-size:15px;line-height:1.4}
.pav{list-style:none;margin:0;padding:14px 0 6px;position:relative}.pav li{position:relative;padding:0 0 26px 34px;overflow-wrap:break-word}.pav li:before{content:"";position:absolute;left:8px;top:6px;bottom:-6px;width:4px;background:color-mix(in srgb,var(--mute) 45%,transparent)}.pav li.lit:before{background:linear-gradient(var(--blue),var(--cyan))}.pav li:last-child:before{bottom:30px}.pav li:after{content:"";position:absolute;left:0;top:3px;width:20px;height:20px;border-radius:50%;background:var(--bg2);border:3px solid var(--c)}.pav li.f:after{background:var(--c)}.pav li.td{padding-bottom:20px;font-weight:650;color:var(--ink)}.pav li.td:after{border:0;background:var(--hi);left:-2px;top:9px;width:24px;height:5px;border-radius:9px;box-shadow:0 0 24px 5px color-mix(in srgb,var(--cyan) var(--gl),transparent)}
@media screen and (min-width:901px){.pav.only2{display:none}.pav.all{columns:2;column-gap:60px}.pav.all li{break-inside:avoid}}@media screen and (max-width:900px){.pa,.key.wd{display:none}}.key.wd{padding-bottom:0}
@media print{.pav.only2{display:none}.pav.all{columns:2}.pav{padding:4px 0 0}.pav li{padding:0 0 7px 18px;break-inside:avoid}.pav li:before{left:4px;width:2px;top:4px}.pav li:after{width:10px;height:10px;border-width:2px;top:2px}.pav li.td:after{width:12px;height:3px;top:5px}.pa .lb b,.pav b{font-size:9pt}.pa .lb span,.pa .lb p,.pav .dy,.pav p,.pa .nowt{font-size:7.6pt;line-height:1.25;margin:0}.pa{zoom:.68}.sec .pa{margin-left:12px}.pa .lb b{font-size:12.6pt}.pa .lb span,.pa .lb p,.pa .nowt{font-size:10.6pt}}
""")
def path(b, lang, today, i):
    w, st = SAY[lang], list(b["steps"])
    dated = all(x.get("on") for x in st)
    if dated:
        st.sort(key=lambda x: x["on"])
    use_done = any(x.get("done") for x in st)
    far = dated and (max(to_day(x.get("to") or x["on"]) for x in st) - to_day(st[0]["on"])).days > 300           # a plan that long needs its years
    say = lambda v: short(v, lang) + (f", {v[:4]}" if far else "")
    label = lambda x: (say(x["on"]) + (f' {w["to"]} {say(x["to"])}' if x.get("to") else "")) if x.get("on") else x["when"]
    now_i = next((n for n, x in enumerate(st) if x.get("now")), None)
    past = [(to_day(x.get("to") or x["on"]) < today if dated else now_i is not None and n < now_i) or bool(x.get("done")) for n, x in enumerate(st)]

    def hue(n, x):
        return "--mint" if x.get("done") else "--gold" if past[n] and use_done else "--cyan"
    state = lambda n, x: f' · {w["done"]}' if x.get("done") else f' · {w["late"]}' if past[n] and use_done else ""
    # as a list: phones, and every width when there are too many to hang from one line
    v, shown = [], not (dated and to_day(st[0]["on"]) <= today <= max(to_day(x.get("to") or x["on"]) for x in st))
    for n, x in enumerate(st):
        if not shown and to_day(x["on"]) > today:
            v.append(f'<li class="td lit">{w["today"]}, {short(today, lang)}</li>')
            shown = True
        now = " td2" if x.get("now") else ""
        v.append(f'<li class="{"f" if past[n] or now else ""}{" lit" if past[n] and (n + 1 < len(st) and past[n + 1] or not shown) else ""}" style="--c:var({hue(n, x)})"><span class="dy">{E(label(x))}{E(state(n, x))}' + (f' · {w["today"]}' if now and not dated else "") + f'</span><b>{E(x["name"])}</b>' + (f'<p>{E(x["note"])}</p>' if x.get("note") else "") + "</li>")
    listed = "".join(v)
    key = w["pathd"] if dated else w["patho"]
    W, span, n_ = 1120, .815, len(st)
    if dated:
        a, z = to_day(st[0]["on"]), max(to_day(x.get("to") or x["on"]) for x in st)
        days = (z - a).days or 1
        real = [(to_day(x["on"]) - a).days / days * span * W for x in st]
    else:
        real = [n / (n_ - 1) * span * W for n in range(n_)]

    def eased(share):
        """Busy weeks eased apart, in order, so each label can be read."""
        gap, v = max(34, span * W / (n_ - 1) * share), list(real)
        for n in range(1, n_):
            v[n] = max(v[n], v[n - 1] + gap)
        v[-1] = min(v[-1], span * W)
        for n in reversed(range(n_ - 1)):
            v[n] = min(v[n], v[n + 1] - gap)
        return v

    def hang(v, wide):
        """Labels above and below the line. One that would run under a later stem goes one lane further out."""
        lanes, placed = {0: [], 1: []}, {}
        for n in reversed(range(n_)):
            deep, s = min(((max([placed[m][1] + 1 for m in lanes[s] if v[m] < v[n] + wide], default=0), s) for s in (0, 1)), key=lambda t: (t[0], t[1] != n % 2))
            placed[n] = (s, deep)
            lanes[s].append(n)
        return lanes, placed, max(d for _, d in placed.values())
    for share, LW, ok in ((0, 196, 1), (.6, 196, 1), (.8, 196, 1), (.8, 172, 1), (.97, 172, 1), (.97, 150, 2)):
        xs = eased(share)
        lanes, placed, most = hang(xs, LW)
        if most <= ok:
            break
    if n_ > 14 or most > 2:
        return f'<ol class="pav all">{listed}</ol>', w["pathl"] if dated else key, ""
    if dated and max(abs(p - q) for p, q in zip(real, xs)) > 12:
        key = w["pathl"] if len({x["on"] for x in st}) < n_ else w["pathg"]          # two steps on one day sit apart so both can be read, so a gap no longer means a wait

    def at(d):
        v = (d - a).days / days * span * W
        knots = [(0, xs[0] - .001), *zip(real, xs), (span * W + .001, max(span * W, xs[-1]))]
        for (r0, x0), (r1, x1) in zip(knots, knots[1:]):
            if r0 <= v <= r1 and r1 > r0:
                return x0 + (x1 - x0) * (v - r0) / (r1 - r0)
        return v
    tall = lambda x: 22 + 23 * rows_of(x["name"], LW - 14, 10) + (4 + 21 * rows_of(x.get("note"), LW - 14, 7.9) if x.get("note") else 0) + 16
    off = {}
    for s in (0, 1):
        y = 30
        for q in range(most + 1):
            off[s, q] = y
            hs = [tall(st[n]) for n in lanes[s] if placed[n][1] == q]
            y += (max(hs) + 10) if hs else 0
        off[s] = y if lanes[s] else 26
    mid = off[0] + 34
    H = mid + off[1]
    X = lambda v: f"{100 * v / W:.2f}%"
    has_now = dated and a <= today <= z
    p = at(today) if has_now else (W if dated and today > z else 0) if dated else xs[now_i] if now_i is not None else 0
    o = [f'<div class="pa" style="height:{H}px">']
    if has_now:
        o.append(f'<i class="nowl" style="left:{X(p)};--y:{mid}px"></i><span class="nowt{" r" if p > .82 * W else ""}" style="left:{X(p)}">{w["today"]}, {short(today, lang)}</span>')
    o.append(f'<i class="rd" style="top:{mid}px;--p:{X(p)}"></i>')
    if has_now:
        o.append(f'<i class="nowd" style="left:{X(p)};top:{mid}px"></i>')
    for n, x in enumerate(st):
        c, (s, q) = f"--c:var({hue(n, x)})", placed[n]
        if x.get("to"):
            o.append(f'<i class="sg" style="top:{mid}px;left:{X(xs[n])};width:{X(max(10, at(to_day(x["to"])) - xs[n]))}"></i>')
        d, h = off[s, q], tall(x)
        o.append((f'<i class="st1" style="left:{X(xs[n])};top:{mid - d - h + 4:.0f}px;height:{d + h - 4:.0f}px;{c};--d:0deg"></i>' if s == 0 else f'<i class="st1" style="left:{X(xs[n])};top:{mid}px;height:{d + h - 16:.0f}px;{c};--d:180deg"></i>')
                 + f'<i class="dt{" f" if past[n] or x.get("now") else ""}" style="left:{X(xs[n])};top:{mid}px;{c}"></i><div class="lb" style="left:{X(xs[n])};width:{100 * LW / W:.2f}%;{c};' + (f"bottom:{H - mid + d}px" if s == 0 else f"top:{mid + d}px")
                 + f'"><span>{E(label(x))}{E(state(n, x))}</span><b>{E(x["name"])}</b>' + (f'<p>{E(x["note"])}</p>' if x.get("note") else "") + "</div>")
    return "".join(o) + f'</div>' + ("" if b.get("key") else f'<p class="key wd">{key}</p>') + f'<ol class="pav only2">{listed}</ol>', "", ""


@draws("debate", """
.db{padding-top:10px}.db .q{font-family:var(--fh);font-size:clamp(20px,2.4vw,28px);font-weight:600;letter-spacing:-.02em;line-height:1.25;margin:10px 0 0;max-width:34ch;color:var(--ink);overflow-wrap:break-word}.db svg text{font:650 17px/1 var(--fb);fill:var(--ink)}.db svg.w text{font-size:21px}.db svg{overflow:visible}.db .sides{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 clamp(28px,5vw,72px)}.db .sd{--c:var(--mint)}.db .sd.no{--c:var(--red)}.db .sd.un{--c:var(--gold);grid-column:1/-1;margin-top:20px}
.db h3{margin:0;padding:12px 0 12px;font-size:clamp(24px,3vw,36px);letter-spacing:-.03em;font-weight:690;color:var(--c);border-top:3px solid var(--c)}.db .sd h3 small{font-size:.55em;font-weight:500;color:var(--ink2);letter-spacing:0;margin-left:8px}.db .v{padding:0 0 22px;overflow-wrap:break-word}.db .v b{display:block;font-size:15.5px;font-weight:600;color:var(--ink2)}.db .v p{margin:2px 0 0;font-size:clamp(18px,1.7vw,20px);line-height:1.42;color:var(--ink);text-wrap:pretty}.db svg{margin-top:26px}.db .solo{grid-template-columns:minmax(0,1fr)}.db .solo .vs{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr));gap:0 clamp(28px,5vw,72px)}.db .un .vs{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr));gap:0 clamp(28px,5vw,72px)}
.db .ver{margin:14px 0 24px;border-radius:var(--r);padding:clamp(20px,3vw,34px);background:linear-gradient(120deg,color-mix(in srgb,var(--cyan) 20%,transparent),color-mix(in srgb,var(--blue) 14%,transparent));overflow-wrap:break-word}.db .ver span{color:var(--ink2);font-size:16px}.db .ver b{display:block;font-family:var(--fh);font-size:clamp(25px,3.6vw,42px);line-height:1.1;letter-spacing:-.03em;font-weight:690;margin:4px 0 10px;text-wrap:balance}.db .ver b.lg{font-size:clamp(20px,2.3vw,26px);line-height:1.28;letter-spacing:-.018em;font-weight:620;text-wrap:pretty}.db .ver p{margin:0;color:var(--ink2);max-width:74ch;font-size:18px}.db .ver p+p{margin-top:12px}.db .ver strong{color:var(--ink)}
.db .ver em{font-style:normal;font-weight:620;color:var(--ink);margin-left:12px;padding-left:12px;border-left:1px solid var(--mute)}.db .ver.was{background:none;border:1px dashed var(--mute);padding-top:18px;padding-bottom:18px}.db .ver.was>b{font-size:clamp(20px,2.4vw,27px);color:var(--ink2)}.db .ver.was p{font-size:16.5px}.db .ver.was em{color:var(--gold)}
.db .v .mv{color:var(--ink2);font-size:16px;margin-top:8px;padding-left:14px;border-left:3px solid var(--cyan)}.db .v .mv strong{color:var(--ink)}
.db .bt{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px clamp(28px,5vw,72px);margin:8px 0 26px}.db .bt p{margin:0;color:var(--ink2);line-height:1.45;overflow-wrap:break-word}.db .bt b{display:block;font-family:var(--fh);font-size:20px;letter-spacing:-.018em;color:var(--ink);margin-bottom:3px}
@media screen and (max-width:700px){.db .sides,.db .bt{grid-template-columns:minmax(0,1fr)}.db .sd.no{margin-top:10px}.db svg text{font-size:16px}}
@media print{.db{padding-top:0}.db .q{font-size:11pt;max-width:none;margin:3px 0 0}.db svg.w{display:block!important;height:86px;margin-top:4px}.db h3{font-size:12pt;padding:3px 0}.db .v{padding-bottom:6px;break-inside:avoid}.db .v b{font-size:7.8pt}.db .v p{font-size:8.8pt;line-height:1.3;margin:0}.db .v .mv{font-size:8pt;margin-top:2px;padding-left:7px}.db .bt{gap:3px 20px;margin:2px 0 6px}.db .bt b{font-size:9pt;margin:0}.db .bt p{font-size:8.6pt}.db .ver{padding:8px 12px!important;margin:4px 0 8px;break-inside:avoid}.db .ver.was>b{font-size:10.5pt}.db .ver.was p{font-size:8.2pt}.db .ver span{font-size:7.8pt}.db .ver b{font-size:13.5pt;margin:0 0 2px}.db .ver p{font-size:8.6pt}.db .ver p+p{margin-top:3px}.db .sd.un{margin-top:4px}}
""")
def debate(b, lang, today, i):
    w, vs = SAY[lang], b["voices"]
    side = {k: [x for x in vs if x["side"] == k] for k in ("for", "against", "unsure")}
    lean = len(side["against"]) - len(side["for"])
    little = {"the", "a", "an", "your", "our", "el", "la", "los", "las", "tu", "un", "una"}
    init = lambda s: (re.match(r"[A-Z]{2,4}\b", s) or [None])[0] or next((q[:2].capitalize() for q in re.findall(r"\w+", s) if q.lower() not in little), "?")      # "CFO, The Scorekeeper" is CFO

    def beam(cls, W, H, R):
        n = max(len(side["for"]), len(side["against"]))
        small, R = W < 600 and n > 3, min(R, (W / 2 - 14) / (n + .5) / 2.12)          # four on one side of a phone still stand apart
        cx, cy, half = W / 2, H * .62, W / 2 - R - 8
        a = math.radians(max(-9, min(9, lean * 5)) * (1 if W > 600 else 1.15))
        P = lambda t: (cx + t * math.cos(a), cy + t * math.sin(a))
        (x0, y0), (x1, y1) = P(-half), P(half)
        glows = "".join(f'<radialGradient id="{q}{i}{cls}"><stop offset=".3" style="stop-color:var({col})" stop-opacity=".55"/><stop offset="1" style="stop-color:var({col})" stop-opacity="0"/></radialGradient>' for q, col in (("hf", "--mint"), ("ha", "--red")))
        o = [f'<svg class="{cls}" viewBox="0 0 {W} {H}" aria-hidden="true"><defs><linearGradient id="m{i}{cls}" gradientUnits="userSpaceOnUse" x1="{x0:.0f}" y1="0" x2="{x1:.0f}" y2="0"><stop style="stop-color:var(--mint)"/><stop offset=".46" style="stop-color:var(--mint)"/><stop offset=".54" style="stop-color:var(--red)"/><stop offset="1" style="stop-color:var(--red)"/></linearGradient>{glows}</defs>'
             f'<path d="M{cx} {cy + 5}L{cx + H * .26:.0f} {H}L{cx - H * .26:.0f} {H}Z" style="fill:var(--ink2)" fill-opacity=".22"/><path d="M{x0:.1f} {y0:.1f}L{x1:.1f} {y1:.1f}" stroke="url(#m{i}{cls})" stroke-width="8" stroke-linecap="round"/><circle cx="{cx}" cy="{cy}" r="10" style="fill:var(--hi)"/>']
        under = len(o)
        spots = {}
        for k, sg, col in (("for", -1, "--mint"), ("against", 1, "--red")):
            n = len(side[k])
            gap = min(R * 2 + 14, (half - R) / max(1, n))
            for j, x in enumerate(side[k]):
                px, py = P(sg * (half - j * gap))
                py -= R + 7
                spots[id(x)] = px, py
                o.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{R * 1.75:.0f}" fill="url(#h{k[0]}{i}{cls})" style="opacity:var(--gl)"/><circle cx="{px:.1f}" cy="{py:.1f}" r="{R}" style="fill:color-mix(in srgb,var({col}) 24%,var(--bg2));stroke:var({col})" stroke-width="3"/><text x="{px:.1f}" y="{py + 6:.1f}" text-anchor="middle">{E(init(x["who"]))}</text>')
        n = len(side["unsure"])                 # nobody is put on a side they did not take: these stand over the middle
        for j, x in enumerate(side["unsure"]):
            px, py = cx + (j - (n - 1) / 2) * min(R * 2 + 12, (W - 40) / n), R + 5
            o.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{R}" style="fill:color-mix(in srgb,var(--gold) 20%,var(--bg2));stroke:var(--gold)" stroke-width="3" stroke-dasharray="5 5"/><text x="{px:.1f}" y="{py + 6:.1f}" text-anchor="middle">{E(init(x["who"]))}</text>')
            spots[id(x)] = px, py
        slot = {"for": len(side["for"]), "against": len(side["against"])}
        for x in vs:                            # a voice that changed its mind: the empty place it left, and the way it went
            if x.get("was") and x["was"] != x["side"]:
                ex, ey = spots[id(x)]
                if x["was"] == "unsure":
                    qx, qy = cx, R + 5
                else:
                    sg = -1 if x["was"] == "for" else 1
                    qx, qy = P(sg * (half - slot[x["was"]] * (R * 2 + 14)))
                    qy, slot[x["was"]] = qy - R - 7, slot[x["was"]] + 1
                top, d = max(4, min(qy, ey) - H * .34), 1 if ex > qx else -1
                a0, a1 = qx + d * R * .75, ex - d * R * .75
                z1 = ey - R * .95
                turn = math.atan2(z1 - top, (a1 - a0) * .25)
                tip = "M" + "L".join(f"{u:.1f} {v:.1f}" for u, v in ((a1 - 13 * math.cos(turn - .5), z1 - 13 * math.sin(turn - .5)), (a1, z1), (a1 - 13 * math.cos(turn + .5), z1 - 13 * math.sin(turn + .5))))
                o.insert(under, f'<g style="stroke:var(--ink2);fill:none" stroke-width="2.5"><circle cx="{qx:.1f}" cy="{qy:.1f}" r="{R}" stroke-dasharray="3 6"/><path d="M{a0:.1f} {qy - R * .8:.1f}C{a0 + (a1 - a0) * .25:.1f} {top:.1f} {a0 + (a1 - a0) * .75:.1f} {top:.1f} {a1:.1f} {ey - R * .95:.1f}" stroke-dasharray="3 6"/><path d="{tip}" stroke-linecap="round" stroke-linejoin="round"/></g>')
        return "".join(o).replace("<text ", '<text style="font-size:13px" ') + "</svg>" if small else "".join(o) + "</svg>"
    stand = {"for": w["for_"].lower(), "against": w["against"].lower(), "unsure": w["still"]}
    voice = lambda x: f'<div class="v"><b>{E(x["who"])}</b><p>{E(x["says"])}</p>' + (f'<p class="mv"><strong>{w["was"].format(stand[x["was"]], stand[x["side"]])}</strong> {E(x.get("moved"))}</p>' if x.get("was") and x["was"] != x["side"] else "") + "</div>"
    o = ['<div class="db">' + (f'<p class="q">{E(b["question"])}</p>' if b.get("question") else "") + beam("w", 1120, 250, 34) + beam("n", 390, 176, 21) + '<div class="sides' + ("" if side["for"] and side["against"] else " solo") + '">']
    for k, cls, t in (("for", "", w["for_"]), ("against", "no", w["against"]), ("unsure", "un", w["unsure"])):
        if side[k] or k != "unsure":
            o.append(f'<section class="sd {cls}"><h3>{t} <small>{len(side[k])}</small></h3><div class="vs">{"".join(voice(x) for x in side[k])}</div></section>')
    o.append("</div>")
    if b.get("agree") or b.get("disagree"):
        o.append('<div class="bt">' + "".join(f"<p><b>{w[t]}</b>{E(b[k])}</p>" for k, t in (("agree", "agree"), ("disagree", "split")) if b.get(k)) + "</div>")
    v, d, long = b.get("verdict"), b.get("decision") or {}, lambda t: ' class="lg"' if len(t) > 110 else ""
    if v:
        who, mine = w["callof"].format(v["by"]) if v.get("by") else w["call"], d.get("call") and not d.get("agrees")
        state = w["over"] if mine else w["took"] if d.get("agrees") else w["nodec"] if v.get("by") else ""
        o.append(f'<div class="ver{" was" if mine else ""}"><span>{E(who)}' + (f'<em>{state}</em>' if state else "") + f'</span><b{long(v["call"])}>{E(v["call"])}</b>' + (f'<p>{E(v["because"])}</p>' if v.get("because") else "") + (f'<p><strong>{w["unless"]}:</strong> {E(v["unless"])}</p>' if v.get("unless") else "") + "</div>")
    if d.get("call") and not (v and d.get("agrees")):
        o.append(f'<div class="ver"><span>{w["yours"]}</span><b{long(d["call"])}>{E(d["call"])}</b>' + (f'<p>{E(d["because"])}</p>' if d.get("because") else "") + "</div>")
    return "".join(o) + "</div>", (w["debate"] if lean else w["level"]) + (" " + w["mid"] if side["unsure"] else ""), ""


@draws("voices", """
.vo{padding-top:12px}.vo figure{margin:0;break-inside:avoid;overflow-wrap:break-word}.vo blockquote{margin:0;font-family:var(--fh);letter-spacing:-.022em;font-weight:560;line-height:1.24;color:var(--ink);text-wrap:pretty}.vo figcaption{color:var(--mute);font-size:15px;margin-top:9px;line-height:1.4}.vo figcaption b{color:var(--ink2);font-weight:600}
.vo .one{padding:8px 0 clamp(26px,4vw,46px)}.vo .one blockquote{font-size:clamp(27px,4.5vw,50px);line-height:1.14;letter-spacing:-.032em;font-weight:620;max-width:24em}.vo .one blockquote.m{font-size:clamp(23px,3.1vw,34px);line-height:1.22}.vo .one blockquote.xl{font-size:clamp(19px,2.1vw,24px);line-height:1.38;letter-spacing:-.015em;font-weight:520;max-width:40em}.vo .rest{columns:3 290px;column-gap:clamp(28px,4vw,54px)}.vo .rest figure{padding:20px 0 22px;border-top:1px solid var(--line)}.vo .s blockquote{font-size:27px}.vo .m blockquote{font-size:22px}.vo .l blockquote{font-size:18.5px;letter-spacing:-.01em;line-height:1.4;font-weight:480}
.vo mark{color:var(--ink);background:linear-gradient(transparent 58%,color-mix(in srgb,var(--tone) 31%,transparent) 58% 92%,transparent 92%);padding:0 .06em;margin:0 -.06em}
.vo .rest .gs{border:1.5px dashed var(--gold);border-radius:var(--r2);padding:14px 18px 16px;margin:0 0 16px}.vo>.gs{border:1.5px dashed var(--gold);border-radius:var(--r2);padding:14px 18px 16px;margin:0 0 16px}.vo .gs blockquote{font-family:var(--fb);font-weight:450;font-size:18.5px!important;letter-spacing:0;line-height:1.4;color:var(--ink2)}.vo .gs figcaption{color:var(--gold)}
.pick{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:6px 0 20px;color:var(--ink2);font-size:16px}.pick .btn[aria-pressed=true]{background:var(--fill);color:var(--onfill);border-color:var(--fill)}.pick small{opacity:.8;font-size:14px;margin-left:5px}
@media screen and (max-width:700px){.vo .s blockquote{font-size:24px}.vo .m blockquote{font-size:20px}.vo .l blockquote{font-size:17.5px}}
@media print{.vo{padding-top:2px}.vo .one{padding:2px 0 9px}.vo .one blockquote,.vo .one blockquote.m{font-size:15pt;max-width:none}.vo .rest{columns:3;column-gap:18px}.vo .rest figure{padding:5px 0 7px}.vo .s blockquote,.vo .m blockquote{font-size:10pt}.vo .l blockquote{font-size:8.6pt;line-height:1.3}.vo figcaption{font-size:7.4pt;margin-top:2px}.vo figure[hidden]{display:block!important}}
""")
def voices(b, lang, today, i):
    w, qs = SAY[lang], b["quotes"]
    lq, rq = ("“", "”") if lang == "en" else ("«", "»")

    def quote(x, first=False):
        t = E(x["words"])
        if x.get("mark"):
            t = t.replace(E(x["mark"]), f'<mark>{E(x["mark"])}</mark>', 1)
        n = len(x["words"])
        if x.get("guess"):
            return f'<figure class="gs {"s" if n < 80 else "m" if n < 190 else "l"}" data-th="{E(x.get("theme") or "")}"><blockquote>{t}</blockquote><figcaption>{w["guess"]}</figcaption></figure>'
        by = ", ".join(q for q in (f'<b>{E(x["who"])}</b>' if x.get("who") else "", E(x.get("source") or "")) if q)
        return f'<figure class="{"one" if first else "s" if n < 80 else "m" if n < 190 else "l"}" data-th="{E(x.get("theme") or "")}"><blockquote class="{"xl" if first and n > 380 else "m" if first and n > 170 else ""}">{lq}{t}{rq}</blockquote>' + (f"<figcaption>{by}</figcaption>" if by else "") + "</figure>"
    chips = js = ""
    if b.get("try"):
        th = {}
        for x in qs:
            if x.get("theme"):
                th[x["theme"]] = th.get(x["theme"], 0) + 1
        chips = f'<div class="pick noprint" id="k{i}" role="group" aria-label="{w["showq"]}" hidden><span>{w["showq"]}</span><button type="button" class="btn" aria-pressed="true" data-th="">{w["all"]}<small>{len(qs)}</small></button>' + "".join(f'<button type="button" class="btn" aria-pressed="false" data-th="{E(t)}">{E(t)}<small>{n}</small></button>' for t, n in sorted(th.items(), key=lambda t: -t[1])) + "</div>"
        js = """{const k=document.getElementById('k%s'),B=[...k.querySelectorAll('button')],F=[...document.querySelectorAll('#v%s figure')];k.hidden=false;B.forEach(b=>b.onclick=()=>{B.forEach(x=>x.setAttribute('aria-pressed',x===b));F.forEach(f=>f.hidden=!!b.dataset.th&&f.dataset.th!==b.dataset.th)})}
""" % (i, i)
    return f'<div class="vo" id="v{i}">{chips}{quote(qs[0], True)}' + (f'<div class="rest">{"".join(quote(x) for x in qs[1:])}</div>' if len(qs) > 1 else "") + "</div>", "", js


@draws("shift", """
.sh{--a:30px;position:relative;margin-top:22px;border-radius:var(--r);overflow:hidden;isolation:isolate;border:1px solid var(--line)}.sh:before{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(90deg,color-mix(in srgb,var(--tone) 44%,transparent) 46%,color-mix(in srgb,var(--tone) 12%,transparent) 88%);clip-path:polygon(calc(47.17% + var(--a)) 0,100% 0,100% 100%,calc(47.17% - var(--a) * .5) 100%)}.sh:after{content:"";position:absolute;inset:0;z-index:-1;background:color-mix(in srgb,var(--tone) 85%,var(--hi));clip-path:polygon(calc(47.17% + var(--a) - 2px) 0,calc(47.17% + var(--a) + 1px) 0,calc(47.17% - var(--a) * .5 + 1px) 100%,calc(47.17% - var(--a) * .5 - 2px) 100%)}
.sh .r1{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.12fr);position:relative;overflow-wrap:break-word}.sh .r1>*{padding:clamp(14px,1.8vw,22px) clamp(18px,2.6vw,34px)}.sh .r1+.r1>*{border-top:1px solid var(--line)}.sh .be{color:var(--mute);font-size:clamp(16px,1.6vw,19px);line-height:1.4;padding-right:clamp(28px,5vw,64px)!important}.sh .af{color:var(--ink);font-family:var(--fh);font-weight:630;font-size:clamp(20px,2.3vw,29px);letter-spacing:-.022em;line-height:1.2;padding-left:clamp(28px,4vw,54px)!important}.sh .ab{display:block;font:500 15px/1.35 var(--fb);letter-spacing:0;color:var(--ink2);margin-bottom:3px}.sh .hd1 .be,.sh .hd1 .af{font-family:var(--fh);font-size:clamp(24px,3.2vw,38px);font-weight:700;letter-spacing:-.03em;padding-bottom:10px;line-height:1.1}.sh .hd1+.r1>*{border-top:0}
@media screen and (max-width:700px){.sh{border:0;border-radius:0;margin-top:8px}.sh:before,.sh:after{display:none}.sh .hd1{display:none}.sh .r1{grid-template-columns:minmax(0,1fr);padding:18px 0;border-top:1px solid var(--line)}.sh .r1>*{padding:0!important;border:0!important}.sh .be{font-size:16.5px}.sh .af{font-size:24px;padding:10px 0 10px 18px!important;margin-top:10px;background:linear-gradient(90deg,color-mix(in srgb,var(--tone) 26%,transparent),transparent);box-shadow:inset 3px 0 0 var(--tone)}.sh .lbl{display:block!important;font:500 14px/1.4 var(--fb);letter-spacing:0;color:var(--ink2)}.sh .af .lbl{color:var(--ink)}.sh .af .ab{display:none}.sh .be .ab{color:var(--ink);font-size:18px;font-weight:620;margin-bottom:8px}}
.sh .lbl{display:none}
@media print{.sh{--a:15px;margin-top:4px;border-radius:9px}.sh .r1{break-inside:avoid}.sh .r1>*{padding:4px 12px}.sh .be{font-size:8.6pt}.sh .af{font-size:10.6pt;padding-left:26px!important}.sh .ab{font-size:7.6pt;margin:0}.sh .hd1 .be,.sh .hd1 .af{font-size:12.5pt;padding-bottom:2px}}
""")
def shift(b, lang, today, i):
    w = SAY[lang]
    bf, af = b.get("before") or w["before"], b.get("after") or w["after"]
    o = [f'<div class="sh"><div class="r1 hd1" aria-hidden="true"><span class="be">{E(bf)}</span><span class="af">{E(af)}</span></div>']
    for x in b["rows"]:
        ab = f'<span class="ab">{E(x["about"])}</span>' if x.get("about") else ""
        o.append(f'<div class="r1"><div class="be">{ab}<span class="lbl">{E(bf)}</span>{E(x["before"])}</div><div class="af">{ab and "<span class=ab aria-hidden=true>&nbsp;</span>"}<span class="lbl">{E(af)}</span>{E(x["after"])}</div></div>')
    return "".join(o) + "</div>", "", ""


@draws("map", """
.mp{--ix:0;--iy:20;position:relative;margin:26px 0 26px;aspect-ratio:1120/620;isolation:isolate}.mp:before{content:"";position:absolute;z-index:-1;inset:calc(var(--iy) * -1%) calc(var(--ix) * -1%);pointer-events:none;background:radial-gradient(calc(54% / (1 + var(--ix) * .02)) calc(75% / (1 + var(--iy) * .02)) at calc((var(--xn) + var(--ix)) * 1% / (1 + var(--ix) * .02)) calc((var(--yn) + var(--iy)) * 1% / (1 + var(--iy) * .02)),color-mix(in srgb,var(--fill) 38%,transparent),color-mix(in srgb,var(--blue) 14%,transparent) 55%,transparent)}.hero .mp{--ix:40;--iy:60}.mp .l1{position:absolute;background:linear-gradient(90deg,transparent,color-mix(in srgb,var(--mute) 75%,transparent) 12% 88%,transparent);left:0;right:0;top:50%;height:1px}.mp .l2{position:absolute;background:linear-gradient(transparent,color-mix(in srgb,var(--mute) 75%,transparent) 12% 88%,transparent);top:0;bottom:0;left:50%;width:1px}
.mp .cl{position:absolute;inset:0;overflow:hidden}.mp .rg{position:absolute;border:1.5px dashed color-mix(in srgb,var(--cyan) 60%,transparent);border-radius:50%}
.mp .ax{position:absolute;color:var(--ink);font-family:var(--fh);font-size:19px;font-weight:600;letter-spacing:-.015em;line-height:1.2;padding:4px 12px;overflow-wrap:break-word}.mp .xl{left:4px;top:50%;max-width:24%}.mp .xh{right:4px;top:50%;max-width:24%;text-align:right}.mp .yh{top:6px;left:50%;max-width:40%}.mp .yl{bottom:6px;left:50%;max-width:40%}
.mp .pt{position:absolute;width:24px;height:24px;margin:-12px;border-radius:50%;font-style:normal;background:radial-gradient(circle at 35% 30%,color-mix(in srgb,var(--mute) 60%,#fff),var(--mute) 45%,color-mix(in srgb,var(--mute) 45%,var(--bg2)));display:grid;place-items:center}.mp .pt b{display:none}.mp .pt.me{width:34px;height:34px;margin:-17px;background:var(--fill);border:4px solid var(--hi);box-shadow:0 0 0 12px color-mix(in srgb,var(--cyan) 22%,transparent),0 0 0 28px color-mix(in srgb,var(--cyan) 10%,transparent),0 0 90px 14px color-mix(in srgb,var(--cyan) var(--gl),transparent)}
.mp .nm1{position:absolute;font-size:17px;font-weight:560;color:var(--ink);line-height:1.2;overflow-wrap:break-word}.mp .nm1.me{font-family:var(--fh);font-size:27px;font-weight:700;letter-spacing:-.025em;color:var(--ink)}
.mpl{list-style:none;margin:0;padding:0 0 8px;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:14px 34px;counter-reset:m}.mpl li{counter-increment:m;color:var(--ink2);font-size:15.5px;line-height:1.42;overflow-wrap:break-word}.mpl b{color:var(--ink);font-weight:620}.mpl .me b{color:var(--cyan)}
@media screen and (max-width:700px){.mp{aspect-ratio:1/1.1;margin:14px 0 18px}.mp .nm1{display:none}.mp .pt{width:30px;height:30px;margin:-15px;background:var(--bg2);border:2px solid var(--mute)}.mp .pt b{display:block;font-size:14.5px;line-height:1}.mp .pt.me{width:42px;height:42px;margin:-21px;box-shadow:0 0 0 9px color-mix(in srgb,var(--cyan) 22%,transparent),0 0 60px 8px color-mix(in srgb,var(--cyan) var(--gl),transparent)}.mp .pt.me b{color:var(--onfill);font-size:17px}.mp .ax{font-size:15px;padding:3px 7px;max-width:44%}.mp .xl,.mp .xh{max-width:31%}.mpl li{padding-left:34px;position:relative}.mpl li:before{content:counter(m);position:absolute;left:0;top:0;font-weight:650;color:var(--mute);width:24px;text-align:center}.mpl li.me:before{color:var(--cyan)}.mpl{gap:12px}}
@media screen and (min-width:701px){.mpl li:not(:has(span)){display:none}.mpl:not(:has(span)){display:none}}
@media print{.mp{aspect-ratio:auto;height:2.9in;margin:7px 0 6px}.mp .ax{font-size:8pt}.mp .nm1{font-size:8.6pt}.mp .nm1.me{font-size:12.5pt}.mp .pt{width:11px;height:11px;margin:-5.5px}.mp .pt.me{width:18px;height:18px;margin:-9px;border-width:2px;box-shadow:0 0 0 6px color-mix(in srgb,var(--cyan) 22%,transparent)}.mpl{grid-template-columns:repeat(3,1fr);gap:3px 14px;padding-bottom:4px}.mpl li{font-size:7.8pt;line-height:1.28}}
""")
def map_(b, lang, today, i):
    w, W, H = SAY[lang], 1120, 620
    pts = sorted(b["points"], key=lambda p: not p.get("you"))
    pad = lambda v: 6 + v * 8.8            # keeps a point at 0 or 10 inside the frame
    xy = [(pad(p["x"]) * W / 100, (100 - pad(p["y"])) * H / 100) for p in pts]
    boxes = [(x - 14, y - 14, x + 14, y + 14) if n else (x - 34, y - 34, x + 34, y + 34) for n, (x, y) in enumerate(xy)]
    ax = [(b["across"]["low"], 4, H / 2, .24), (b["across"]["high"], None, H / 2, .24), (b["up"]["high"], W / 2, 6, .4), (b["up"]["low"], W / 2, H - 34, .4)]
    for t, x, y, m in ax:
        n = rows_of(t, m * W - 24, 10)
        a = min(wide_of(t, 10) + 26, m * W)
        x = W - a - 4 if x is None else x
        y = y if y != H - 34 else H - 14 - 23 * n
        boxes.append((x, y, x + a, y + 8 + 23 * n))
    boxes += [(W / 2 - 3, 0, W / 2 + 3, H), (0, H / 2 - 2, W, H / 2 + 2)]          # the two lines
    out = []
    hit = lambda r: sum(max(0, min(r[2], q[2]) - max(r[0], q[0])) * max(0, min(r[3], q[3]) - max(r[1], q[1])) for q in boxes) + 40 * (max(0, -r[0]) + max(0, r[2] - W) + max(0, -r[1]) + max(0, r[3] - H))
    for n, (p, (x, y)) in enumerate(zip(pts, xy)):
        px, most = (14.4, 300) if not n else (9.4, 230)
        a, h, g = min(wide_of(p["name"], px) + 6, most), (32 if not n else 21) * rows_of(p["name"], most, px), 40 if not n else 17
        spots = [(x + g, y - h / 2), (x - g - a, y - h / 2), (x - a / 2, y + g - 2), (x - a / 2, y - g - h + 2), (x + g * .7, y + g * .7), (x + g * .7, y - g * .7 - h), (x - g * .7 - a, y + g * .7), (x - g * .7 - a, y - g * .7 - h)]
        lx, ly = min(spots, key=lambda s: hit((s[0], s[1], s[0] + a, s[1] + h)))
        boxes.append((lx, ly, lx + a, ly + h))
        me, many = " me" if not n else "", rows_of(p["name"], most, px) > 1
        place = (f"left:{100 * lx / W:.2f}%" if lx + a / 2 >= x - 1 else f"right:{100 - 100 * (lx + a) / W:.2f}%;text-align:right") + (f";width:{100 * a / W:.2f}%" if many else ";white-space:nowrap")
        lx = max(0, min(lx, W - a))
        out.append(f'<i class="pt{me}" style="left:{100 * x / W:.2f}%;top:{100 * y / H:.2f}%"><b>{n + 1}</b></i><span class="nm1{me}" aria-hidden="true" style="{place};top:{100 * ly / H:.2f}%">{E(p["name"])}</span>')
    a, u, me = b["across"], b["up"], pts[0]
    near = min(math.hypot(p["x"] - me["x"], p["y"] - me["y"]) for p in pts[1:])
    ring = f'<span class="cl"><i class="rg" style="left:{pad(me["x"]) - near * 8.8:.2f}%;top:{100 - pad(me["y"]) - near * 8.8:.2f}%;width:{near * 17.6:.2f}%;height:{near * 17.6:.2f}%"></i></span>' if near > .6 else ""
    html_ = (f'<div class="mp" style="--xn:{100 * xy[0][0] / W:.1f};--yn:{100 * xy[0][1] / H:.1f}"><i class="l1"></i><i class="l2"></i>{ring}<span class="ax yh">{E(u["high"])}</span><span class="ax yl">{E(u["low"])}</span><span class="ax xl">{E(a["low"])}</span><span class="ax xh">{E(a["high"])}</span>{"".join(out)}</div>'
             '<ol class="mpl">' + "".join(f'<li class="{"me" if not n else ""}"><b>{E(p["name"])}</b>' + (f' <span>{E(p["note"])}</span>' if p.get("note") else "") + "</li>" for n, p in enumerate(pts)) + "</ol>")
    return html_, (w["ring"] + " " if ring else "") + (b.get("basis") or w["map"]), ""



@draws("stack", """
.sk{padding-top:14px}.sk .hd2,.sk .ly{display:grid;grid-template-columns:minmax(0,3fr) 54px minmax(0,7fr);align-items:center}.sk .hd2{color:var(--mute);font-size:15px;padding-bottom:16px}.sk .hd2 span:last-child{padding-left:18px}.sk .ob{color:var(--ink2);font-size:17px;line-height:1.35;text-align:right;overflow-wrap:break-word;text-wrap:balance}.sk .ar{height:2px;margin:0 0 0 14px;background:linear-gradient(90deg,transparent,var(--red) 60%,var(--cyan));position:relative}
.sk ol{list-style:none;margin:0;padding:0}.sk .sl{position:relative;margin:0 26px 7px 0;padding:15px 22px 16px;background:var(--slab,linear-gradient(100deg,color-mix(in srgb,var(--fill) calc(15% + var(--t) * 19%),var(--bg2)),color-mix(in srgb,var(--blue) 20%,var(--bg2))));color:var(--slabt,var(--ink));display:flex;gap:4px 22px;justify-content:space-between;align-items:center;overflow-wrap:break-word;min-height:82px}
.sk .sl:before{content:"";position:absolute;left:0;right:-1px;bottom:100%;height:16px;background:color-mix(in srgb,var(--fill) calc(38% + var(--t) * 40%),var(--bg2));transform:skewX(-52deg);transform-origin:bottom left;opacity:.95}.sk .sl:after{content:"";position:absolute;left:100%;top:0;bottom:0;width:20.5px;background:color-mix(in srgb,var(--blue) 40%,var(--bg2));transform:skewY(-38deg);transform-origin:top left}
.sk .ly{padding-top:16px;margin-top:-7px}.sk .sl b{display:block;font-family:var(--fh);font-size:clamp(20px,2.1vw,26px);font-weight:660;letter-spacing:-.022em;line-height:1.15}.sk .sl p{margin:3px 0 0;color:var(--slabt,var(--ink));font-size:15.5px;line-height:1.4}.sk .wo1{flex:none;max-width:34%;text-align:right;font-family:var(--fh);font-size:clamp(19px,2vw,25px);font-weight:640;letter-spacing:-.025em}
.sk .base{display:flex;flex-wrap:wrap;gap:8px 56px;justify-content:flex-end;padding:20px 26px 8px 0;align-items:flex-end}.sk .base span{color:var(--ink2);font-size:16px;text-align:right}.sk .base b{display:block;font-family:var(--fh);color:var(--ink2);font-size:clamp(24px,3vw,34px);font-weight:640;letter-spacing:-.03em;line-height:1.1}.sk .base .pz b{font-size:clamp(40px,6vw,68px);color:var(--ink);font-weight:700;letter-spacing:-.045em}
@media screen and (max-width:700px){.sk .hd2{display:none}.sk .ly{grid-template-columns:minmax(0,1fr);margin-top:6px}.sk .ob{text-align:left;font-size:16px;padding:0 0 22px 14px;border-left:3px solid var(--red);margin-left:2px}.sk .ar{display:none}.sk .sl{padding:14px 16px;margin-right:20px;margin-bottom:12px;min-height:0;flex-wrap:wrap}.sk .wo1{max-width:100%;text-align:left}.sk .sl:before{height:13px}.sk .sl:after{width:16.6px}.sk .base{justify-content:flex-start;padding-right:0}.sk .base span{text-align:left}}
@media print{.sk{padding-top:2px}.sk .hd2{font-size:7.6pt;padding-bottom:2px}.sk .ob{font-size:8.4pt}.sk .ly{padding-top:8px;margin-top:-3px;break-inside:avoid}.sk .sl{padding:5px 10px;min-height:32px;margin-bottom:3px;margin-right:14px}.sk .sl b{font-size:10.4pt}.sk .sl p{font-size:7.8pt;margin:0;line-height:1.25}.sk .wo1{font-size:10pt}.sk .sl:before{height:8px}.sk .sl:after{width:10.2px}.sk .base{padding:4px 14px 2px 0;gap:4px 26px}.sk .base span{font-size:7.8pt}.sk .base b{font-size:12pt}.sk .base .pz b{font-size:19pt}}
""")
def stack(b, lang, today, i):
    w, ls = SAY[lang], b["layers"]
    n = len(ls)
    o = [f'<div class="sk"><div class="hd2" aria-hidden="true"><span style="text-align:right">{w["gets"]}</span><span></span><span>{w["removes"]}</span></div><ol>']
    for j, x in enumerate(ls):
        o.append(f'<li class="ly"><span class="ob">{E(x["obstacle"])}</span><i class="ar"></i><div class="sl" style="--t:{1 - j / max(1, n - 1):.2f}"><div><b>{E(x["name"])}</b>' + (f'<p>{E(x["what"])}</p>' if x.get("what") else "") + "</div>" + (f'<span class="wo1">{E(price(x["worth"]))}</span>' if x.get("worth") is not None else "") + "</div></li>")
    o.append("</ol>")
    ws = [x.get("worth") for x in ls]
    whole = sum(ws) if all(isinstance(v, (int, float)) for v in ws) else None          # added up only when every layer has a number
    if whole or b.get("price") is not None:
        o.append('<div class="base">' + (f'<span>{w["one"]}<b>{num(whole, "$")}</b></span>' if whole else "") + (f'<span class="pz">{w["price"]}<b>{E(price(b["price"]))}</b></span>' if b.get("price") is not None else "") + "</div>")
    return "".join(o) + "</div>", "", ""


@draws("portrait", """
.pp{padding-top:16px;overflow-wrap:break-word}.pp .who{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.25fr);gap:10px clamp(28px,5vw,70px);align-items:end}.pp .who b{font-family:var(--fh);font-size:clamp(44px,8.4vw,104px);line-height:.9;letter-spacing:-.055em;font-weight:720;overflow-wrap:anywhere;background:linear-gradient(170deg,var(--hi) 25%,var(--cyan));-webkit-background-clip:text;background-clip:text;color:transparent;padding:.06em .06em .2em 0;margin-bottom:-.08em}.pp .who b.lg{font-size:clamp(34px,5vw,60px);letter-spacing:-.04em;line-height:1}.pp .who p{margin:0 0 10px;font-size:clamp(18px,1.9vw,22px);line-height:1.42;color:var(--ink);text-wrap:pretty}
.pp .fc{display:flex;flex-wrap:wrap;gap:10px 40px;margin:18px 0 0;padding:14px 0 0;border-top:1px solid var(--line)}.pp .fc div{font-size:14.5px;color:var(--mute)}.pp .fc dt{display:inline}.pp .fc dd{margin:0;color:var(--ink);font-size:18px;font-weight:600;line-height:1.3}
.pp svg{display:block;width:100%;height:clamp(120px,17vw,196px)!important;margin-top:6px}.hero .pp svg{width:100vw;margin-left:calc(50% - 50vw)}.pp .tri{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,.9fr) minmax(0,1fr);gap:0 clamp(22px,3.4vw,46px);margin-top:-14px;position:relative}.pp .g{--c:var(--red)}.pp .g.t2{--c:var(--gold)}.pp .g.t3{--c:var(--mint)}.pp h3{margin:0 0 8px;font-size:clamp(21px,2.2vw,27px);letter-spacing:-.025em;color:var(--c);line-height:1.15}.pp .g ul{list-style:none;margin:0;padding:0}.pp .g li{padding:10px 0;border-top:1px solid var(--line);color:var(--ink2);font-size:16.5px;line-height:1.42}.pp .g li:first-child{color:var(--ink);font-size:19px;font-weight:560;line-height:1.35;border-top:2px solid var(--c)}
.pp .sy{margin:30px 0 6px;font-family:var(--fh);font-size:clamp(22px,3vw,34px);line-height:1.24;letter-spacing:-.025em;font-weight:580;max-width:30em;text-wrap:pretty}.pp .sy small{display:block;font:400 15px/1.4 var(--fb);letter-spacing:0;color:var(--mute);margin-top:8px}.pp .nf{color:var(--ink2);margin:16px 0 4px;font-size:16px}.pp .nf b{color:var(--ink)}
@media screen and (max-width:700px){.pp .who{grid-template-columns:minmax(0,1fr)}.pp svg{display:none!important}.pp .tri{grid-template-columns:minmax(0,1fr);margin-top:26px}.pp .g{padding:0 0 26px 22px;position:relative}.pp .g:before{content:"";position:absolute;left:0;top:6px;bottom:0;width:4px;background:linear-gradient(var(--c),var(--e))}.pp .g.t3{padding-bottom:0}}
@media print{.pp{padding-top:2px}.pp .who{gap:4px 22px}.pp .who b{font-size:25pt;background:none;color:var(--ink)}.pp .who b.lg{font-size:17pt}.pp .who p{font-size:9.4pt;margin:0 0 3px}.pp .fc{margin-top:4px;padding-top:4px;gap:2px 20px}.pp .fc div{font-size:7.4pt}.pp .fc dd{font-size:8.8pt}.pp svg,.hero .pp svg{display:block!important;height:52px!important;width:100%;margin-left:0;margin-top:2px}.pp .tri{gap:0 16px;margin-top:-2px}.pp h3{font-size:10.6pt;margin:0 0 2px}.pp .g li{font-size:8.2pt;padding:2.5px 0;line-height:1.28}.pp .g li:first-child{font-size:8.8pt}.pp .sy{font-size:11.5pt;margin:7px 0 2px;max-width:none}.pp .sy small{font-size:7.6pt;margin:1px 0 0}.pp .nf{font-size:8.2pt;margin:4px 0 2px}}
""")
def portrait(b, lang, today, i):
    w = SAY[lang]
    curve = "M0 158C250 172 380 156 520 122C640 92 700 34 1120 22"
    pic = (f'<svg viewBox="0 0 1120 196" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="p{i}"><stop style="stop-color:var(--red)"/><stop offset=".33" style="stop-color:var(--red)"/><stop offset=".5" style="stop-color:var(--gold)"/><stop offset=".68" style="stop-color:var(--mint)"/><stop offset="1" style="stop-color:var(--mint)"/></linearGradient><linearGradient id="q{i}" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#fff" stop-opacity=".5"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><mask id="k{i}"><rect width="1120" height="196" fill="url(#q{i})"/></mask></defs>'
           f'<path d="{curve}L1120 196L0 196Z" fill="url(#p{i})" mask="url(#k{i})"/><path d="{curve}" fill="none" stroke="url(#p{i})" stroke-width="4" stroke-linecap="round" vector-effect="non-scaling-stroke"/></svg>')
    group = lambda c, e, t, xs: f'<section class="g {c}" style="--e:var({e})"><h3>{t}</h3><ul>' + "".join(f"<li>{E(x)}</li>" for x in xs) + "</ul></section>"
    lq, rq = ("“", "”") if lang == "en" else ("«", "»")
    facts = "".join(f'<div><dt>{E(x["label"])}</dt><dd>{E(x["value"])}</dd></div>' for x in b.get("facts") or [])
    return (f'<div class="pp"><div class="who"><b class="{"lg" if len(b["name"]) > 12 else ""}">{E(b["name"])}</b><p>{E(b["situation"])}</p></div>' + (f'<dl class="fc">{facts}</dl>' if facts else "") + pic
            + f'<div class="tri">{group("", "--gold", w["hurts"], b["pains"])}{group("t2", "--mint", w["trig"], b["triggers"])}{group("t3", "--mint", w["wants"], b["wants"])}</div>'
            + (f'<p class="sy">{lq}{E(b["words"])}{rq}' + (f'<small>{E(b["source"])}</small>' if b.get("source") else "") + "</p>" if b.get("words") else "") + (f'<p class="nf"><b>{w["nofor"]}:</b> {E(b["not_for"])}</p>' if b.get("not_for") else "") + "</div>"), "", ""


@draws("flow", """
.fl{position:relative;margin-top:26px}.fl svg{position:absolute;inset:0 auto auto 0;width:100%;height:var(--h)!important}.fl .sp1{position:absolute;overflow-wrap:break-word;padding-right:14px}.fl.fk .sp1{padding-right:52px}.fl .dt1{position:absolute;width:34px;height:34px;margin:-17px;border-radius:50%;background:var(--bg2);border:7px solid var(--c);box-shadow:0 0 26px color-mix(in srgb,var(--c) var(--gl),transparent)}.fl .dt1.au,.flv .au>i{border-radius:7px}.fl .by,.flv .by{display:block;color:var(--c);font-weight:620;font-size:15.5px;line-height:1.3}.flv .by em{font-style:normal;font-weight:400;color:var(--mute)}.fl .dw,.flv .dw{display:block;color:var(--ink);font-size:17.5px;font-weight:520;line-height:1.36}
.fl .ov{position:absolute;font-size:14.5px;line-height:1.25;color:var(--ink2);overflow-wrap:break-word;display:flex;flex-direction:column;justify-content:flex-end;padding:0 14px 9px 0}.fl .ov b,.flv .if{color:var(--ink);font-weight:650;font-size:16px}.fl .en,.flv .en{display:block;color:var(--mute);font-size:14.5px;margin-top:3px}
.flv{list-style:none;margin:0;padding:18px 0 0}.flv ol{list-style:none;margin:0;padding:0}.flv li{position:relative;padding:0 0 24px 40px;overflow-wrap:break-word}.flv li>i{position:absolute;left:0;top:1px;width:24px;height:24px;border-radius:50%;background:var(--bg2);border:5px solid var(--c);z-index:1}.flv li:before{content:"";position:absolute;left:10px;top:12px;bottom:-12px;width:4px;background:linear-gradient(var(--c),var(--e))}.flv li.z:before{display:none}
.flv .br1{margin:16px 0 0 -8px;padding:14px 0 0 24px;border-left:3px dashed color-mix(in srgb,var(--mute) 60%,transparent);position:relative}.flv .br1 li{padding-bottom:18px}.flv .br1 li:last-child{padding-bottom:4px}.flv .if{display:block;margin-bottom:12px}.flv .br1:before{content:"";position:absolute;left:-3px;top:24px;width:18px;height:3px;background:color-mix(in srgb,var(--mute) 60%,transparent)}
@media screen and (min-width:901px){.flv.only2{display:none}.flv.all{max-width:760px}}@media screen and (max-width:900px){.fl{display:none}}
@media print{.flv.only2{display:none}.fl{zoom:.7;margin-top:10px}.fl .by,.fl .ov,.fl .en{font-size:9.8pt}.fl .dw{font-size:10.8pt}.flv.all{columns:2;padding-top:4px}.flv li{padding:0 0 8px 20px;break-inside:avoid}.flv li>i{width:12px;height:12px;border-width:2.5px}.flv li:before{left:5px;width:2px;top:6px;bottom:-6px}.flv .by,.flv .en{font-size:7.6pt;margin:0}.flv .dw,.flv .if{font-size:8.8pt;margin:0}.flv .br1{margin:4px 0 0;padding:4px 0 0 10px}}
""")
def flow(b, lang, today, i):
    w, st = SAY[lang], b["steps"]
    every = [y for x in st for y in [x] + [z for q in x.get("branch") or [] for z in q.get("steps") or []]]
    who = list(dict.fromkeys(x["who"].strip() for x in every if x.get("who")))
    hue = {n: HUES[j] if j < len(HUES) else "--mute" for j, n in enumerate(who)}
    col = lambda x: hue.get((x.get("who") or "").strip(), "--mute")
    key = (w["person"] + " " + w["auto"]) if any(x.get("auto") for x in every) else ""

    # down the page: phones, and any flow too long to run across
    def item(x, nxt, extra="", last=False):
        return (f'<li class="{"au" if x.get("auto") else ""}{" z" if last else ""}" style="--c:var({col(x)});--e:var({col(nxt) if nxt else col(x)})"><i></i>' + (f'<span class="by">{E(x.get("who") or "")}' + (f' <em>{E(x["wait"])}</em>' if x.get("wait") else "") + "</span>" if x.get("who") or x.get("wait") else "") + f'<span class="dw">{E(x["do"])}</span>{extra}</li>')
    v = []
    for n, x in enumerate(st):
        br = ""
        for q in x.get("branch") or []:
            qs = q.get("steps") or []
            br += f'<div class="br1"><span class="if">{E(q["if"])}</span>' + ("<ol>" + "".join(item(y, qs[m + 1] if m + 1 < len(qs) else None, "", m == len(qs) - 1) for m, y in enumerate(qs)) + "</ol>" if qs else "") + (f'<span class="en">{w["ends"]}</span>' if q.get("ends") else "") + "</div>"
        v.append(item(x, st[n + 1] if n + 1 < len(st) else None, br, n == len(st) - 1))
    # across: one line per path, stops in columns
    at, c, tracks, links = [], 0, 1, []
    prev = None                 # the stops the next one is joined from: [(column, track, step)]
    for x in st:
        at.append((c, 0, x, ""))
        for p in prev or []:
            links.append((p, (c, 0, x)))
        here = (c, 0, x)
        prev, c = [here], c + 1
        if x.get("branch"):
            prev, far = [], c
            for t, q in enumerate(x["branch"]):
                f, qs = here, q.get("steps") or []
                for m, y in enumerate(qs):
                    at.append((c + m, t, y, (q["if"] if m == 0 else "") + ("\0" if q.get("ends") and m == len(qs) - 1 else "")))
                    links.append((f, (c + m, t, y)))
                    f = (c + m, t, y)
                if not qs:
                    at.append((c, t, None, q["if"] + ("\0" if q.get("ends") else "")))
                    f = (c, t, x)
                    links.append((here, f))
                far = max(far, c + max(1, len(qs)))
                if not q.get("ends"):
                    prev.append(f)
                tracks = max(tracks, t + 1)
            c = far
    W = 1120
    cw = W / c
    if c > 7 or max(rows_of(x["do"], cw - 58, 9) for x in every) > 7:
        return f'<div><ol class="flv all">{"".join(v)}</ol></div>', key, ""
    fork = tracks > 1
    tw = cw - (58 if fork else 20)
    lines = max(rows_of(x["do"], tw, 9) + rows_of(x.get("who"), tw, 8.4) + (1 if "\0" in t else 0) for _, _, x, t in at if x)
    over = max(rows_of(t.replace("\0", ""), cw - 24, 8.6) + rows_of((x or {}).get("wait"), cw - 24, 7.6) for _, _, x, t in at)
    head, rh = 16 + 20 * over, 58 + 23 * lines + 18 + 20 * over
    H = tracks * rh
    X, Y = lambda k: k * cw + 17, lambda t: t * rh + head + 17
    o = [f'<div class="fl{" fk" if fork else ""}" style="height:{H}px;--h:{H}px"><svg viewBox="0 0 {W} {H}" height="{H}" preserveAspectRatio="none" aria-hidden="true"><defs>']
    draw = []
    for n, ((c0, t0, x0), (c1, t1, x1)) in enumerate(links):
        a, y0, z, y1 = X(c0), Y(t0), X(c1), Y(t1)
        v_, r = z - 41, 20 if y1 > y0 else -20       # it changes track in the clear space before the next stop, away from the words
        d = f"M{a:.0f} {y0:.0f}L{z:.0f} {y1 + .01:.2f}" if t0 == t1 else f"M{a:.0f} {y0:.0f}L{v_ - 20:.0f} {y0:.0f}Q{v_:.0f} {y0:.0f} {v_:.0f} {y0 + r:.0f}L{v_:.0f} {y1 - r:.0f}Q{v_:.0f} {y1:.0f} {v_ + 20:.0f} {y1:.0f}L{z:.0f} {y1:.0f}"
        o.append(f'<linearGradient id="g{i}{n}" gradientUnits="userSpaceOnUse" x1="{a:.0f}" x2="{z:.0f}" y1="0" y2="0"><stop style="stop-color:var({col(x0)})"/><stop offset="1" style="stop-color:var({col(x1)})"/></linearGradient>')
        draw.append(f'<path d="{d}" fill="none" stroke="url(#g{i}{n})" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>')
    o.append("</defs>" + "".join(reversed(draw)) + "</svg>")
    P = lambda k: f"{100 * k / W:.2f}%"
    for k, t, x, tag in at:
        cond, stop = tag.replace("\0", ""), "\0" in tag
        if cond or (x and x.get("wait")):
            o.append(f'<div class="ov" style="left:{P(X(k) - 17)};width:{P(cw - 4)};top:{Y(t) - 18 - head:.0f}px;height:{head}px">' + (f"<b>{E(cond)}</b>" if cond else "") + (f'<span>{E(x["wait"])}</span>' if x and x.get("wait") else "") + "</div>")
        if x:
            o.append(f'<i class="dt1{" au" if x.get("auto") else ""}" style="left:{P(X(k))};top:{Y(t):.0f}px;--c:var({col(x)})"></i>')
        o.append(f'<div class="sp1" style="left:{P(X(k) - 17)};width:{P(cw - 4)};top:{Y(t) + 26:.0f}px;--c:var({col(x or {})})">' + ((f'<span class="by">{E(x["who"])}</span>' if x.get("who") else "") + f'<span class="dw">{E(x["do"])}</span>' if x else "") + (f'<span class="en">{w["ends"]}</span>' if stop else "") + "</div>")
    return f'<div>{"".join(o)}</div><ol class="flv only2">{"".join(v)}</ol></div>', key, ""


@draws("spread", """
.sd1{list-style:none;margin:0;padding:0}.sph,.sd1 li{display:grid;grid-template-columns:minmax(0,2.5fr) repeat(var(--k),minmax(0,1fr)) minmax(0,.95fr);gap:4px 18px}.sph{padding:22px 0 10px;color:var(--ink2);font-size:15px;line-height:1.25;align-items:end;overflow-wrap:break-word}.sph span:last-child{text-align:right}.sd1 li{padding:14px 0;border-top:1px solid var(--line);align-items:center;position:relative}
.sd1 .nm{overflow-wrap:break-word}.sd1 .nm b{display:block;font-family:var(--fh);font-size:19px;font-weight:640;letter-spacing:-.018em;line-height:1.2}.sd1 .nm small{display:block;color:var(--mute);font-size:14.5px;line-height:1.4;margin-top:2px}.sd1 .ce{font-size:20px;font-weight:640;line-height:1.1;letter-spacing:-.02em}.sd1 .ce em{display:none}.sd1 .ce i{display:block;height:13px;margin-top:6px;background:color-mix(in srgb,var(--mute) 26%,transparent);--m:repeating-linear-gradient(90deg,#000 0 calc(100% / var(--n) - 4px),transparent calc(100% / var(--n) - 4px) calc(100% / var(--n)));-webkit-mask:var(--m);mask:var(--m)}.sd1 .ce i:before{content:"";display:block;height:100%;width:max(0px,calc(var(--s) * 100% / var(--n) - 4px));background:linear-gradient(90deg,var(--fill2),var(--fill));background-size:calc(100% * var(--n) / var(--s)) 100%}.sd1 .ce.no{color:var(--mute)}
.sd1 .to{white-space:nowrap;text-align:right;font-family:var(--fh);font-size:clamp(28px,3.3vw,40px);font-weight:690;letter-spacing:-.04em;line-height:1}.sd1 .to small{font-size:14px;font-weight:450;color:var(--mute);letter-spacing:0;font-family:var(--fb)}.sd1.mn .to small{display:block}.sd1 li.pk{border-top-color:transparent}.sd1 li.pk:before{content:"";position:absolute;inset:0 -22px;border-radius:var(--r2);background:linear-gradient(100deg,color-mix(in srgb,var(--fill) 26%,transparent),color-mix(in srgb,var(--blue) 14%,transparent));z-index:-1}.sd1{isolation:isolate}.sd1 .pk .nm b{font-size:clamp(23px,2.6vw,31px);letter-spacing:-.03em}.sd1 .pk .nm small,.sd1 .pk .to small{color:var(--ink)}.sd1 .pk+li{border-top-color:transparent}
@media screen and (max-width:700px){.sph{display:none}.sd1{margin-top:12px}.sd1 li{grid-template-columns:repeat(var(--m2),minmax(0,1fr));gap:12px 12px;padding:18px 0}.sd1 .nm{grid-column:1/-1;padding-right:92px}.sd1 .nm b{font-size:20px}.sd1 .to{position:absolute;right:0;top:18px;font-size:34px}.sd1 .pk .to{right:0}.sd1 li.pk:before{inset:0 -10px}.sd1 .ce{font-size:18px;align-self:end}.sd1 .ce em{display:block;font:400 13px/1.2 var(--fb);letter-spacing:0;color:var(--ink2);margin-bottom:3px;overflow-wrap:break-word;hyphens:auto}.sd1 .ce i{height:9px}}
@media print{.sph{padding:4px 0 3px;font-size:7.8pt}.sd1 li{padding:3.5px 0;break-inside:avoid;gap:2px 11px}.sd1 .nm b,.sd1 .pk .nm b{font-size:9.4pt}.sd1 .nm small{font-size:7.6pt;margin:0}.sd1 .ce{font-size:8.8pt}.sd1 .ce i{height:5px;margin-top:1px}.sd1 .to{font-size:13pt}.sd1 .to small{font-size:7.4pt}.sd1 li.pk:before{inset:0 -8px}}
""")
def spread(b, lang, today, i):
    w, qs, ideas, best_ = SAY[lang], b["questions"], [], int(b.get("most") or 5)
    for x in b["ideas"]:
        got = [v for v in x["scores"] if v is not None]
        ideas.append((x, int(sum(got)), best_ * len(got)))
    ideas.sort(key=lambda t: -(t[1] / t[2] if t[2] else 0))
    if any(x.get("pick") for x in b["ideas"]):
        top = [x for x in b["ideas"] if x.get("pick")]
    else:
        best = ideas[0][1] / ideas[0][2] if ideas[0][2] else 0
        top = [x for x, s, m in ideas if m and s / m == best]
        top = top if len(top) < 3 else []
    k = len(qs)
    o = [f'<div class="sph" style="--k:{k}" aria-hidden="true"><span></span>' + "".join(f"<span>{E(q)}</span>" for q in qs) + f'<span>{w["total"]}</span></div><ol class="sd1{" mn" if k > 5 else ""}" id="i{i}" style="--k:{k};--n:{best_};--m2:{k if k < 4 else 3 if k in (5, 6) else 4}">']
    for x, s, m in ideas:
        cells = "".join(f'<div class="ce"><em>{E(q)}</em><span class="vh">{E(q)}: </span>{int(v)}<i style="--s:{int(v)}"></i></div>' if v is not None else f'<div class="ce no"><em>{E(q)}</em>?<i style="--s:.0001"></i></div>' for q, v in zip(qs, x["scores"]))
        o.append(f'<li class="{"pk" if x in top else ""}" data-s="{E(json.dumps(x["scores"]))}"><div class="nm"><b>{E(x["name"])}</b>' + (f'<small>{E(x["note"])}</small>' if x.get("note") else "") + f'</div>{cells}<div class="to">{s}<small> {w["of"]} {m}</small></div></li>')
    lab = js = ""
    if b.get("try"):
        lab = f'<div class="lab noprint" id="l{i}" hidden><h2>{w["weigh"]}</h2><p>{w["weighp"]}</p><div class="dials"><label for="s{i}">{w["double"]}<select id="s{i}"><option value="-1">{w["even"]}</option>' + "".join(f'<option value="{n}">{E(q)}</option>' for n, q in enumerate(qs)) + f'</select></label></div><div class="res" aria-live="polite"><div><span>{w["w1"]}</span><b id="a{i}"></b></div><div><span>{w["w2"]}</span><b id="b{i}"></b></div></div></div>'
        js = """{const q=x=>document.getElementById(x+'%s'),U=q('i'),R=[...U.children].map((e,n)=>({e,n,s:JSON.parse(e.dataset.s)}));
const go=()=>{const d=+q('s').value;R.forEach(r=>{let a=0,m=0;r.s.forEach((v,n)=>{if(v!=null){const k=n===d?2:1;a+=v*k;m+=%d*k}});r.v=m?a/m:0;const t=r.e.querySelector('.to');t.firstChild.data=a;t.lastChild.textContent=' %s '+m});const O=[...R].sort((a,b)=>b.v-a.v||a.n-b.n);O.forEach(r=>U.append(r.e));
q('a').textContent=O[0].e.querySelector('.nm b').textContent;q('b').textContent=O[1].e.querySelector('.nm b').textContent};q('s').onchange=go;q('l').hidden=false;go()}
""" % (i, best_, w["of"])
    return "".join(o) + "</ol>", w["spread"].replace("5", str(best_)), js, lab


@draws("bars", """
.ba{list-style:none;margin:0;padding:18px 0 0;display:grid;gap:12px}.ba li{display:grid;grid-template-columns:minmax(0,250px) minmax(0,1fr);gap:4px 24px;align-items:center;--c:var(--fill);--d:var(--fill2)}.ba .bad{--c:var(--red);--d:var(--red)}.ba .warn{--c:var(--gold);--d:var(--gold)}.ba .good{--c:var(--mint);--d:var(--mint)}.ba .nm{font-size:17px;font-weight:560;line-height:1.25;overflow-wrap:break-word}.ba .nm small{display:block;color:var(--mute);font-weight:400;font-size:14.5px}
.ba .tr{position:relative;height:62px}.ba .tr i{position:absolute;top:0;bottom:0;border-radius:var(--r2);background:linear-gradient(90deg,var(--d),var(--c));box-shadow:0 0 40px -8px color-mix(in srgb,var(--c) var(--gl),transparent)}.ba .tr{font-family:var(--fh);font-size:clamp(23px,2.7vw,33px);padding-right:min(86%,calc(var(--v) * .7em + 14px))}.ba .tr b small{font-size:.56em;font-weight:560;letter-spacing:-.01em}.ba .tr>div{position:relative;height:100%}.ba .tr b{position:absolute;top:50%;transform:translateY(-50%);font-weight:680;letter-spacing:-.035em;white-space:nowrap}.ba .tr b.no{font-size:17px;letter-spacing:0;color:var(--gold);font-weight:600}.ba .ze{position:absolute;top:-6px;bottom:-6px;width:1px;background:var(--mute)}
.hero .ba.beam{--g:calc(max(4vw,18px) + max(0px,(100vw - 1120px) / 2));gap:20px;padding-top:26px}.hero .beam li{grid-template-columns:minmax(0,1fr);gap:8px}.hero .beam .nm{font-size:18px}.hero .beam .tr{height:52px;margin-left:calc(50% - 50vw);font-size:clamp(25px,3.6vw,44px)}.hero .beam .tr i{border-radius:0 99px 99px 0;background:linear-gradient(90deg,transparent,color-mix(in srgb,var(--d) 55%,transparent) 30%,var(--c));box-shadow:none;filter:drop-shadow(0 0 22px color-mix(in srgb,color-mix(in srgb,var(--c) var(--gl),transparent) 60%,transparent))}.hero .beam .nm small{display:inline;margin-left:10px}.hero .beam .tr b.no{left:var(--g)!important}
@media screen and (max-width:700px){.ba li{grid-template-columns:minmax(0,1fr)}.ba .tr{height:44px;font-size:22px}.hero .beam .tr{height:40px}.hero .beam .nm small{display:block;margin:0}}
@media print{.ba{padding-top:3px;gap:3px}.ba li{grid-template-columns:1.8in minmax(0,1fr);break-inside:avoid}.ba .nm{font-size:8.8pt}.ba .nm small{font-size:7.4pt}.ba .tr{height:23px;font-size:11.5pt}.ba .tr i{border-radius:4px}.hero .ba.beam{--g:0px;gap:4px;padding-top:4px}.hero .beam li{grid-template-columns:1.8in minmax(0,1fr);gap:0 12px}.hero .beam .nm{font-size:8.8pt}.hero .beam .nm small{display:block;margin:0}.hero .beam .tr{height:20px;margin-left:0;font-size:11.5pt}.hero .beam .tr i{background:linear-gradient(90deg,var(--d),var(--c));border-radius:4px;filter:none}.hero .beam .tr b.no{left:0!important}.ba .tr b.no{font-size:8pt}}
""")
def bars(b, lang, today, i):
    w, u = SAY[lang], b.get("unit") or ""
    vs = [x["value"] for x in b["bars"] if x.get("value") is not None] or [0]
    lo, hi = min(0, *vs), max(0, *vs)
    near = u in ("$", "€", "£", "%", "")
    longest = max(wide_of(num(v, u if near else ""), 1) for v in vs) + (0 if near else .3 + .56 * wide_of(u, 1))            # room at the end of the longest bar for its number
    room = 1
    left = .14 if lo < 0 else 0
    X = lambda v: 100 * (left + (v - lo) / ((hi - lo) or 1) * (room - left))
    o = [f'<ol class="ba{"" if lo < 0 else " beam"}" style="--v:{longest:.1f}">']
    for x in b["bars"]:
        v = x.get("value")
        if v is None:
            t = f'<b class="no" style="left:0">{w["none"]}</b>'
        else:
            a, z = X(min(0, v)), X(max(0, v))
            t = f'<i style="left:{a:.2f}%;width:{max(.5, z - a):.2f}%"></i><b style="' + (f"left:max(calc({z:.2f}% + 14px),var(--g,0px))" if v >= 0 else f"left:calc({X(0):.2f}% + 14px)") + f'">{E(num(v, u if near else ""))}{"" if near else f" <small>{E(u)}</small>"}</b>' + (f'<span class="ze" style="left:{X(0):.2f}%"></span>' if lo < 0 else "")
        o.append(f'<li class="{x.get("tone") or ""}"><span class="nm">{E(x["name"])}' + (f'<small>{E(x["note"])}</small>' if x.get("note") else "") + f'</span><div class="tr"><div>{t}</div></div></li>')
    return "".join(o) + "</ol>", "", ""


# ------------------------------------------------------------------------------------------------ pictures made for one kind of tool
# Kept together so they can change without touching the ones above. page-guide.md names them; the skill that uses one says when, with an example.
SPECIAL = ("cut", "screens", "shots", "steps", "ramp", "clock", "board")
PICTURES += SPECIAL
KINDS_OF = ("lobby", "welcome", "teach", "build", "proof", "break", "qa", "pitch", "close", "recap")
BLOCKS.update({
    "cut": {"items!": L(1, 40, {"name!": S(180), "note": S(260), "done": BOOL, "ship": BOOL}), "later": L(0, 60, {"name!": S(180), "note": S(200)})},
    "screens": {"screens!": L(1, 7, {"file!": S(300), "name!": S(90), "note": S(240), "device": one("computer", "phone")})},
    "shots": {"shots!": L(1, 40, {"framing!": one("close", "shoulders", "waist", "wide", "detail", "screen", "scene", "card"), "time": S(40), "do": S(240), "line": S(900), "words": S(120), "over": S(200), "takes": NUM, "file": S(80)}), "shape": one("tall", "wide", "square"), "film": BOOL},
    "steps": {"phases!": L(1, 10, {"name!": S(100), "time": S(40), "steps!": L(1, 30, {"do!": S(300), "tool": S(60), "done": S(260), "who": S(60), "warn": S(300), "record": BOOL})}), "before": L(0, 20, S(200)), "finish": L(0, 12, S(240))},
    "ramp": {"rows!": L(1, 16, {"name!": S(100), "watch": NUM, "help": NUM, "check": NUM, "alone": NUM, "signed": BOOL, "note": S(200)}), "days": NUM, "start": DAY, "who": S(60), "with": S(60)},
    "clock": {"start!": S(5), "date": DAY, "tz": S(60), "parts!": L(1, 80, {"min!": NUM, "name!": S(140), "kind": one(*KINDS_OF), "who": S(80), "note": S(500), "links": L(0, 8, {"label!": S(80), "url!": S(600)})})},
    "board": {"groups!": L(1, 9, {"name!": S(80), "ideas!": L(1, 60, {"name!": S(160), "votes": NUM, "pick": BOOL})})},
})
SAY["en"].update(left="Left to ship", works="Works today", later="Later, on purpose", shipit="This one ships it", none_left="Nothing. It is ready to ship.", cut="The bright part of the line is how much of version one works today. Everything under it waits.",
                 of_done="{a} of {b} work", framed="Each figure is framed the way the shot is.", cutto="Cut to", onscreen="On screen", takes="Take", film="Film one line at a time", back="Back", next_="Next", leave="Close", saveas="Save as", nofilm="Nothing to say in this shot",
                 before_="Before you start", finish_="It is finished when", donewhen="Done when", rec="Record this step", again="Start a new run", stepn="{a} of {b} steps done", allsteps="Finished. All {b} steps are done.",
                 day="Day", ramp="{who} watches first, then does it with {with_}, passes a checkout (the ring), and from then on it is hers or his alone (the solid light).", r_watch="Watch", r_help="Together", r_check="Checkout", r_alone="Alone", noday="No day set yet", passed="Passed", late_="Not signed yet", learner="The new person", owner_="you",
                 clock="Each block is as wide as it is long. Tap a start time when you begin that part and the rest moves with you.", now_="Now", then_="Next", minleft="{a} min left", over_="{a} min over", ontime="On time", lateby="{a} min behind the plan", early="{a} min ahead of the plan", reset="Back to the planned times", endsat="Ends", startsin="Starts in {a}", minutes="min", starthere="Start this part now",
                 board="Bigger means more votes. One dot is one vote. Lit is what you chose.", board0="Lit is what you chose.")
SAY["es"].update(left="Falta para publicar", works="Ya funciona", later="Después, a propósito", shipit="Con esto se publica", none_left="Nada. Está listo para publicar.", cut="La parte brillante de la línea es cuánto de la primera versión ya funciona. Lo que está debajo espera.",
                 of_done="{a} de {b} funcionan", framed="Cada figura está encuadrada como la toma.", cutto="Corte a", onscreen="En pantalla", takes="Toma", film="Graba una línea a la vez", back="Atrás", next_="Siguiente", leave="Cerrar", saveas="Guárdala como", nofilm="No se dice nada en esta toma",
                 before_="Antes de empezar", finish_="Está terminado cuando", donewhen="Listo cuando", rec="Graba este paso", again="Empezar otra vez", stepn="{a} de {b} pasos listos", allsteps="Terminado. Los {b} pasos están listos.",
                 day="Día", ramp="{who} primero mira, luego lo hace con {with_}, pasa una prueba (el anillo) y desde ahí lo hace por su cuenta (la luz sólida).", r_watch="Mirar", r_help="Juntos", r_check="Prueba", r_alone="Por su cuenta", noday="Sin día todavía", passed="Aprobado", late_="Sin firmar", learner="La persona nueva", owner_="contigo",
                 clock="Cada bloque es tan ancho como largo es. Toca una hora cuando empieces esa parte y lo demás se mueve contigo.", now_="Ahora", then_="Sigue", minleft="quedan {a} min", over_="{a} min de más", ontime="A tiempo", lateby="{a} min de atraso", early="{a} min de adelanto", reset="Volver a las horas del plan", endsat="Termina", startsin="Empieza en {a}", minutes="min", starthere="Empezar esta parte ahora",
                 board="Más grande es más votos. Un punto es un voto. Lo iluminado es lo que elegiste.", board0="Lo iluminado es lo que elegiste.")
HERE = Path(".")          # where the page file is: pictures of a finished build are named from there


def shot_file(name):
    """A picture beside the page file, never one reached through a shortcut or outside that folder. "" when it cannot be used."""
    p = HERE / name
    try:
        inside_ = p.resolve().is_relative_to(HERE.resolve())
    except (OSError, ValueError):
        return ""
    return inside(p, 2_500_000) if inside_ and not p.is_symlink() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp") else ""


def more_cut(b, w, c):
    if sum(1 for x in b["items"] if x.get("ship")) > 1:
        c.add(f"{w} > items", 'mark one item at most with "ship": true')


def more_screens(b, w, c):
    for i, x in enumerate(b["screens"]):
        if not shot_file(x["file"]):
            c.add(f"{w} > screens {i + 1} > file", f'"{x["file"]}" cannot be used. Name a .png, .jpg or .webp under 2.5 MB in the same folder as this file, or in a folder inside it')


def more_steps(b, w, c):
    if sum(len(p["steps"]) for p in b["phases"]) > 80:
        c.add(f"{w} > phases", "that is over 80 steps. Split it into two procedures")


def more_ramp(b, w, c):
    most = b.get("days") or 30
    if not 5 <= most <= 120:
        c.add(f"{w} > days", "use 5 to 120")
    for i, x in enumerate(b["rows"]):
        got = [(k, x[k]) for k in ("watch", "help", "check", "alone") if x.get(k) is not None]
        if any(not 1 <= v <= most for _, v in got):
            c.add(f"{w} > rows {i + 1}", f"every day is from 1 to {most:g}")
        elif [v for _, v in got] != sorted(v for _, v in got):
            c.add(f"{w} > rows {i + 1}", "the days go in this order: watch, help, check, alone")


def more_clock(b, w, c):
    if not re.fullmatch(r"([01]?\d|2[0-3]):[0-5]\d", b["start"]):
        c.add(f"{w} > start", 'write the time as "09:00" or "13:30"')
    for i, x in enumerate(b["parts"]):
        if not 0 < x["min"] <= 600:
            c.add(f"{w} > parts {i + 1} > min", "use minutes, from 1 to 600")
        for j, q in enumerate(x.get("links") or []):
            if not re.match(r"(?i)(https?://|mailto:|tel:)", q["url"]):
                c.add(f"{w} > parts {i + 1} > links {j + 1} > url", "start it with https://, mailto: or tel:")


def more_board(b, w, c):
    for i, g in enumerate(b["groups"]):
        for j, x in enumerate(g["ideas"]):
            v = x.get("votes")
            if v is not None and (v < 0 or v != int(v) or v > 99):
                c.add(f"{w} > groups {i + 1} > ideas {j + 1} > votes", "use a whole number of votes, 0 to 99")


MORE.update({k: globals()["more_" + k] for k in SPECIAL if "more_" + k in globals()})


@draws("cut", """
.cu{padding-top:22px;overflow-wrap:break-word}.cu h3{margin:0 0 6px;font-size:17px;font-weight:600;letter-spacing:-.01em;color:var(--c)}.cu h3 small{font-size:1em;font-weight:500;color:var(--mute);margin-left:6px}.cu ul,.cu ol{list-style:none;margin:0;padding:0}
.cu .ab{display:grid;grid-template-columns:minmax(0,1.55fr) minmax(0,1fr);gap:0 clamp(30px,6vw,84px);align-items:end}.cu .lf{--c:var(--gold)}.cu .wk{--c:var(--mint)}
.cu .lf li{position:relative;padding:13px 0 13px 44px;border-top:1px solid var(--line)}.cu .lf li:before{content:"";position:absolute;left:0;top:19px;width:24px;height:24px;border-radius:50%;border:3px solid var(--gold);background:radial-gradient(circle,color-mix(in srgb,var(--gold) 26%,transparent),transparent 70%)}.cu .lf b{display:block;font-family:var(--fh);font-size:clamp(22px,2.7vw,33px);font-weight:660;letter-spacing:-.028em;line-height:1.14}.cu .lf span{display:block;color:var(--ink2);font-size:16px;line-height:1.42;margin-top:4px}.cu .lf em{font-style:normal;color:var(--gold);font-weight:600;font-size:15px;display:block;margin-bottom:1px}.cu .lf .nil{font-family:var(--fh);font-size:clamp(24px,3vw,36px);font-weight:660;letter-spacing:-.03em;color:var(--mint);margin:0}
.cu .wk li{position:relative;padding:6px 0 6px 26px;font-size:16.5px;line-height:1.35;color:var(--ink)}.cu .wk li:before{content:"";position:absolute;left:2px;top:12px;width:11px;height:11px;border-radius:50%;background:var(--mint);box-shadow:0 0 16px 1px color-mix(in srgb,var(--mint) var(--gl),transparent)}.cu .wk li small{display:block;color:var(--mute);font-size:14.5px}
.cu .cl2{position:relative;height:10px;margin:34px 0 0;border-radius:9px;background:linear-gradient(90deg,transparent var(--p),color-mix(in srgb,var(--gold) 38%,transparent) var(--p))}.cu .cl2 i{position:absolute;inset:0 auto 0 0;width:var(--p);border-radius:9px;background:linear-gradient(90deg,color-mix(in srgb,var(--mint) 40%,transparent),var(--mint));box-shadow:0 0 44px 4px color-mix(in srgb,color-mix(in srgb,var(--mint) var(--gl),transparent) 70%,transparent)}.hero .cu .cl2 i{margin-left:calc(50% - 50vw);width:calc(var(--p) + 50vw - 50%)}
.cu .cn{display:block;font-family:var(--fh);font-size:clamp(20px,2.4vw,28px);font-weight:660;letter-spacing:-.025em;margin:12px 0 0;color:var(--ink)}
.cu .un{--c:var(--mute);margin-top:26px;padding-bottom:6px}.cu .un ul{columns:3 260px;column-gap:clamp(24px,4vw,54px)}.cu .un li{break-inside:avoid;padding:5px 0;color:var(--mute);font-size:16px;line-height:1.35}.cu .un li small{display:block;font-size:14.5px}
@media screen and (max-width:700px){.cu .ab{grid-template-columns:minmax(0,1fr);gap:28px}.cu .cl2{margin-top:26px}}
@media print{.cu{padding-top:4px}.cu h3{font-size:9pt;margin:0 0 2px}.cu .ab{gap:0 26px}.cu .lf li{padding:4px 0 4px 20px;break-inside:avoid}.cu .lf li:before{width:9px;height:9px;top:7px;border-width:1.6px}.cu .lf b,.cu .lf .nil{font-size:11.5pt}.cu .lf span,.cu .lf em{font-size:7.8pt;margin:0}.cu .wk li{font-size:8.4pt;padding:1.5px 0 1.5px 13px}.cu .wk li:before{width:5px;height:5px;top:6px}.cu .wk li small,.cu .un li small{font-size:7.4pt}.cu .cl2{height:5px;margin-top:9px}.hero .cu .cl2 i{margin-left:0;width:var(--p)}.cu .cn{font-size:10.5pt;margin-top:3px}.cu .un{margin-top:6px}.cu .un ul{columns:3}.cu .un li{font-size:8pt;padding:1px 0}}
""")
def cut(b, lang, today, i):
    w, it, later = SAY[lang], b["items"], b.get("later") or []
    left, ok = sorted((x for x in it if not x.get("done")), key=lambda x: bool(x.get("ship"))), [x for x in it if x.get("done")]
    head = lambda t, n: f"<h3>{t} <small>{n}</small></h3>"
    o = [f'<div class="cu"><div class="ab"><section class="lf">{head(w["left"], len(left))}']
    o.append("<ol>" + "".join("<li>" + (f'<em>{w["shipit"]}</em>' if x.get("ship") else "") + f'<b>{E(x["name"])}</b>' + (f'<span>{E(x["note"])}</span>' if x.get("note") else "") + "</li>" for x in left) + "</ol></section>" if left else f'<p class="nil">{w["none_left"]}</p></section>')
    small = lambda xs: "<ul>" + "".join(f'<li>{E(x["name"])}' + (f'<small>{E(x["note"])}</small>' if x.get("note") else "") + "</li>" for x in xs) + "</ul>"
    o.append((f'<section class="wk">{head(w["works"], len(ok))}{small(ok)}</section>' if ok else "") + f'</div><div class="cl2" style="--p:{100 * len(ok) / len(it):.1f}%"><i></i></div><b class="cn">{w["of_done"].format(a=len(ok), b=len(it))}</b>')
    return "".join(o) + (f'<section class="un">{head(w["later"], len(later))}{small(later)}</section>' if later else "") + "</div>", w["cut"], ""


@draws("screens", """
.sn{padding-top:26px;container-type:inline-size}.sn figure{margin:0}.sn figcaption{padding:14px 0 0;color:var(--ink2);font-size:15.5px;line-height:1.42;overflow-wrap:break-word}.sn figcaption b{display:block;color:var(--ink);font-family:var(--fh);font-size:19px;font-weight:640;letter-spacing:-.018em;line-height:1.25}
.sn .co{border-radius:14px;overflow:hidden;background:#dfe4ee;border:1px solid color-mix(in srgb,var(--mute) 45%,transparent);box-shadow:0 0 70px -30px color-mix(in srgb,var(--cyan) var(--gl),transparent)}.sn .co:before{content:"";display:block;height:30px;background:radial-gradient(circle at 18px 50%,#a9b2c6 0 5px,transparent 5.6px),radial-gradient(circle at 36px 50%,#a9b2c6 0 5px,transparent 5.6px),radial-gradient(circle at 54px 50%,#a9b2c6 0 5px,transparent 5.6px),#e9edf5}
.sn img{display:block;width:100%;object-fit:cover;object-position:top;background:#fff}.sn .co img{aspect-ratio:16/10}.sn .ph1{border-radius:34px;padding:9px;background:#05070d;border:1.5px solid color-mix(in srgb,var(--mute) 70%,transparent);box-shadow:-14px 0 44px -22px #000}.sn .ph1 img{aspect-ratio:9/18.4;border-radius:26px}
.sn .big{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,270px);gap:0;align-items:start}.sn .big .one1{grid-area:1/1/2/3;width:86%}.sn .big .two1{grid-area:1/2/2/3;position:relative;z-index:1;margin-top:max(24px,calc(53.8cqw + 44px - 525px))}.sn .big.solo .one1{width:100%}.sn .big.only{grid-template-columns:minmax(0,320px) minmax(0,1fr);gap:0 46px}
.sn .gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:34px 30px;margin-top:40px;align-items:start}.sn .gal .ph1{max-width:240px}.sn .gal.k1{grid-template-columns:minmax(0,1fr)}.sn .gal.k1 figure{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:0 clamp(22px,4vw,48px);align-items:center}.sn .gal.k1 figcaption{font-size:17px}.sn .gal.k1 figcaption b{font-size:clamp(23px,2.7vw,32px);letter-spacing:-.028em;margin-bottom:6px}
@media screen and (max-width:700px){.sn .big{display:block}.sn .big .one1{width:100%}.sn .big .two1{width:62%;margin:26px auto 0}.sn .big.only>figure{width:72%;margin:0 auto}.sn .gal .ph1{margin:0 auto}.sn .gal.k1 figure{display:block}}
@media print{.sn{padding-top:5px}.sn .big .one1{width:88%}.sn .big{grid-template-columns:minmax(0,1fr) 1.35in}.sn .co img{aspect-ratio:16/8.4}.sn .co:before{height:12px;background:#e9edf5}.sn .ph1{border-radius:14px;padding:4px}.sn .ph1 img{border-radius:11px}.sn figcaption{font-size:7.6pt;padding-top:3px}.sn figcaption b{font-size:8.8pt}.sn .big .two1{margin-top:.62in}.sn .gal.k1{grid-template-columns:3.2in}.sn .gal.k1 figure{display:block}.sn .gal.k1 figcaption{font-size:7.6pt}.sn .gal.k1 figcaption b{font-size:8.8pt;margin:0}.sn .gal{grid-template-columns:repeat(4,minmax(0,1fr));gap:8px 12px;margin-top:9px}.sn figure{break-inside:avoid}}
""")
def screens(b, lang, today, i):
    xs = b["screens"]

    def shot(x, cls=""):
        phone = x.get("device") == "phone"
        return f'<figure class="{cls}"><div class="{"ph1" if phone else "co"}"><img src="{shot_file(x["file"])}" alt="{E(x["name"])}"></div><figcaption><b>{E(x["name"])}</b>{E(x.get("note"))}</figcaption></figure>'
    a = next((x for x in xs if x.get("device") != "phone"), None)
    p = next((x for x in xs if x.get("device") == "phone"), None)
    top = [x for x in (a, p) if x]
    if a:
        o = f'<div class="big{"" if p else " solo"}">{shot(a, "one1")}{shot(p, "two1") if p else ""}</div>'
    else:
        o = f'<div class="big only">{shot(p)}</div>' if len(xs) == 1 else ""
        top = top if o else []
    rest = [x for x in xs if not any(x is t for t in top)]
    return f'<div class="sn">{o}' + (f'<div class="gal{" k1" if len(rest) == 1 else ""}">{"".join(shot(x) for x in rest)}</div>' if rest else "") + "</div>", "", ""


def framed(kind, W, H, i):
    """One frame of the storyboard: a person the size the camera sees them, or the thing in the shot, lit from a window on the left."""
    cx, base = W / 2, min(W, H * 1.05)
    body = 'style="fill:color-mix(in srgb,var(--fill) 62%,var(--bg2))"'
    face = 'style="fill:color-mix(in srgb,var(--fill) 88%,var(--hi))"'
    o = [f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><rect width="{W}" height="{H}" fill="url(#w{i})"/>']
    r = {"close": .3, "shoulders": .185, "waist": .115}.get(kind)
    if kind == "waist":            # shoulders, a waist and two arms, so it does not read as a closer shot
        r *= base
        cy = H * .3
        y = cy + 1.45 * r
        o.append(f'<path d="M{cx - 1.9 * r:.1f} {y + .5 * r:.1f}Q{cx - .4 * r:.1f} {y:.1f} {cx - .38 * r:.1f} {cy + .6 * r:.1f}H{cx + .38 * r:.1f}Q{cx + .4 * r:.1f} {y:.1f} {cx + 1.9 * r:.1f} {y + .5 * r:.1f}L{cx + 1.35 * r:.1f} {H + 2}H{cx - 1.35 * r:.1f}Z" {body}/>' + "".join(f'<path d="M{cx + a * 1.75 * r:.1f} {y + .95 * r:.1f}L{cx + a * 2.35 * r:.1f} {y + 4 * r:.1f}L{cx + a * 1.1 * r:.1f} {y + 5.6 * r:.1f}" fill="none" style="stroke:color-mix(in srgb,var(--fill) 74%,var(--bg2))" stroke-width="{.78 * r:.1f}" stroke-linecap="round" stroke-linejoin="round"/>' for a in (-1, 1)) + f'<ellipse cx="{cx}" cy="{cy:.1f}" rx="{.8 * r:.1f}" ry="{r:.1f}" {face}/>')
    elif r:
        r *= base
        cy = H * {"close": .47, "shoulders": .42}[kind]
        s, y = 2.5 * r, cy + 1.3 * r
        o.append(f'<path d="M{cx - s:.1f} {H + 2}C{cx - s:.1f} {y + 1.1 * r:.1f} {cx - s * .82:.1f} {y + .5 * r:.1f} {cx - .95 * r:.1f} {y + .1 * r:.1f}Q{cx - .42 * r:.1f} {y - .1 * r:.1f} {cx - .4 * r:.1f} {cy + .6 * r:.1f}H{cx + .4 * r:.1f}Q{cx + .42 * r:.1f} {y - .1 * r:.1f} {cx + .95 * r:.1f} {y + .1 * r:.1f}C{cx + s * .82:.1f} {y + .5 * r:.1f} {cx + s:.1f} {y + 1.1 * r:.1f} {cx + s:.1f} {H + 2}Z" {body}/><ellipse cx="{cx}" cy="{cy:.1f}" rx="{.8 * r:.1f}" ry="{r:.1f}" {face}/>')
    elif kind == "wide":
        r, g = .05 * base, H * .76
        t = g - 7.4 * r
        o.append(f'<path d="M0 {g:.1f}H{W}" stroke="var(--fill)" stroke-opacity=".55" stroke-width="1"/><path d="M{W * .1:.1f} {g:.1f}V{H * .3:.1f}H{W * .36:.1f}V{g:.1f}" fill="none" stroke="var(--fill)" stroke-opacity=".4" stroke-width="1.2"/><ellipse cx="{cx + W * .1:.1f}" cy="{t:.1f}" rx="{.8 * r:.1f}" ry="{r:.1f}" {face}/><path d="M{cx + W * .1 - 1.5 * r:.1f} {t + 1.6 * r:.1f}q{1.5 * r:.1f} {-.8 * r:.1f} {3 * r:.1f} 0l{-.5 * r:.1f} {3 * r:.1f}l{-.1 * r:.1f} {2.8 * r:.1f}h{-.8 * r:.1f}l{-.1 * r:.1f} {-2.4 * r:.1f}l{-.1 * r:.1f} {2.4 * r:.1f}h{-.8 * r:.1f}l{-.1 * r:.1f} {-2.8 * r:.1f}Z" {body}/>')
    elif kind == "detail":
        k, cy, q = base * .34, H / 2, base * .13
        o.append(f'<circle cx="{cx}" cy="{cy}" r="{base * .2:.1f}" {body}/><circle cx="{cx}" cy="{cy}" r="{base * .1:.1f}" {face}/>' + "".join(f'<path d="M{cx + a * k:.1f} {cy + z * (k - q):.1f}V{cy + z * k:.1f}H{cx + a * (k - q):.1f}" fill="none" style="stroke:var(--hi)" stroke-width="2" stroke-linecap="round"/>' for a in (-1, 1) for z in (-1, 1)))
    elif kind == "screen":
        a, z, h = W * .12, H / 2 - base * .26, base * .52
        o.append(f'<rect x="{a:.1f}" y="{z:.1f}" width="{W - 2 * a:.1f}" height="{h:.1f}" rx="4" {body}/><path d="M{a:.1f} {z + 9:.1f}h{W - 2 * a:.1f}" stroke="var(--bg2)" stroke-width="1.5"/>' + "".join(f'<rect x="{a + 7 + k * (W - 2 * a - 12) / 4:.1f}" y="{z + h - 6 - q * h:.1f}" width="{(W - 2 * a) / 7:.1f}" height="{q * h:.1f}" {face}/>' for k, q in enumerate((.2, .34, .3, .56))))
    elif kind == "scene":
        o.append(f'<circle cx="{W * .7:.1f}" cy="{H * .34:.1f}" r="{base * .13:.1f}" {face}/><path d="M0 {H * .66:.1f}Q{W * .3:.1f} {H * .5:.1f} {W * .55:.1f} {H * .62:.1f}T{W} {H * .56:.1f}V{H}H0Z" {body}/>')
    return "".join(o) + "</svg>"


@draws("shots", """
.sb{list-style:none;margin:0;padding:22px 0 6px;display:grid;grid-template-columns:repeat(var(--k),minmax(0,210px));gap:30px clamp(10px,1.4vw,18px)}.sb.wide1{grid-template-columns:repeat(auto-fill,minmax(250px,1fr))}.sb li{overflow-wrap:break-word}.sb .fr{position:relative;aspect-ratio:9/16;border-radius:16px;overflow:hidden;border:1px solid color-mix(in srgb,var(--fill) 42%,transparent);box-shadow:0 26px 60px -34px color-mix(in srgb,var(--cyan) var(--gl),transparent);background:var(--bg2)}.wide1 .fr{aspect-ratio:16/9}.square1 .fr{aspect-ratio:1}.stage .sb .fr svg,.sb .fr svg{width:100%;height:100%;display:block}
.sb .ws{position:absolute;left:8px;right:8px;bottom:12%;text-align:center;font-size:14.5px;font-weight:700;line-height:1.22;color:#fff}.sb .ws span{background:rgba(4,7,16,.86);box-decoration-break:clone;-webkit-box-decoration-break:clone;padding:2px 7px;border-radius:4px}.sb .cardf .ws{bottom:auto;top:50%;transform:translateY(-50%);font-size:19px;font-family:var(--fh);letter-spacing:-.02em}.sb .cardf .ws span{background:none;color:var(--ink)}
.sb .no2{display:flex;align-items:baseline;gap:8px;margin:12px 0 2px}.sb .no2 b{font-family:var(--fh);font-size:27px;font-weight:700;letter-spacing:-.04em;line-height:1}.sb .no2 span{color:var(--cyan);font-size:15px;font-weight:600}.sb .li1{margin:4px 0 0;font-size:17px;line-height:1.38;color:var(--ink);font-weight:520}.sb .dr{margin:5px 0 0;color:var(--ink2);font-size:15px;line-height:1.4}.sb .dr b{color:var(--gold);font-weight:600}
.fi{margin-top:6px}.fi ol{list-style:none;margin:0;padding:0}.fi li{border-top:1px solid var(--line);padding:26px 0 28px;display:grid;grid-template-columns:74px minmax(0,1fr);gap:0 18px;overflow-wrap:break-word}.fi .n3{font-family:var(--fh);font-size:46px;font-weight:700;letter-spacing:-.05em;line-height:1;color:var(--cyan)}.fi .dr{color:var(--gold);font-size:18px;line-height:1.42;margin:0 0 12px}.fi .sy1{margin:0;font-family:var(--fh);font-size:clamp(25px,3.6vw,42px);line-height:1.24;letter-spacing:-.022em;font-weight:600;color:var(--ink);max-width:26em;text-wrap:pretty}.fi .sy1.q0{font-size:19px;color:var(--mute);font-weight:450;letter-spacing:0}.fi .tk1{display:flex;flex-wrap:wrap;gap:10px;margin:20px 0 0}.fi .tk1 label{display:flex;align-items:center;gap:10px;min-height:48px;padding:0 18px 0 12px;border:1px solid var(--line);border-radius:99px;font-weight:600;font-size:16px;color:var(--ink2);cursor:pointer}.fi .tk1 label:has(:checked){border-color:var(--mint);color:var(--mint)}.fi .tk1 input{appearance:none;-webkit-appearance:none;width:24px;height:24px;margin:0;border:2px solid var(--mute);border-radius:50%;cursor:pointer}.fi .tk1 input:checked{background:var(--mint);border-color:var(--mint);box-shadow:inset 0 0 0 4px var(--bg)}.fi .fn1{color:var(--mute);font-size:15px;margin:12px 0 0;overflow-wrap:anywhere}
.fi .open1{margin-bottom:20px}.fi .btn{min-height:52px;font-size:17px;padding:0 24px}.fi dialog{width:100vw;height:100dvh;max-width:none;max-height:none;margin:0;border:0;padding:0;background:var(--bg);color:var(--ink)}.fi dialog[open]{display:grid;grid-template-rows:auto minmax(0,1fr) auto}.fi dialog .bar4{display:flex;justify-content:space-between;align-items:center;padding:14px 18px;color:var(--ink2);font-weight:600}.fi dialog ol{overflow:auto;padding:0 20px}.fi dialog li{border:0;display:none;min-height:100%;align-content:center;grid-template-columns:minmax(0,1fr);max-width:1000px;margin:0 auto;padding:10px 0}.fi dialog li.cur{display:grid}.fi dialog .n3{display:none}.fi dialog .sy1{font-size:clamp(33px,7.4vw,68px);line-height:1.18}.fi dialog .nav1{display:grid;grid-template-columns:1fr 2fr;gap:12px;padding:14px 18px max(18px,env(safe-area-inset-bottom))}.fi dialog .nav1 .btn{min-height:64px;font-size:19px}.fi dialog .nav1 .go1{background:var(--fill);color:var(--onfill);border-color:var(--fill)}
@media screen and (max-width:700px){.sb,.sb.wide1{grid-template-columns:minmax(0,1fr);gap:0}.sb li{display:grid;grid-template-columns:112px minmax(0,1fr);gap:0 18px;padding:18px 0;border-top:1px solid var(--line);align-items:start}.sb li:first-child{border-top:0}.sb.wide1 li{grid-template-columns:minmax(0,1fr)}.sb .no2{margin-top:0}.sb.wide1 .no2{margin-top:12px}.sb .ws{font-size:12.5px;left:5px;right:5px}.fi li{grid-template-columns:minmax(0,1fr);gap:8px}.fi .n3{font-size:34px}}
@media print{.sb{padding:5px 0 2px;grid-template-columns:repeat(var(--k),minmax(0,1.1in));gap:9px 8px}.sb.wide1{grid-template-columns:repeat(4,minmax(0,1fr))}.sb li{break-inside:avoid}.sb .fr{border-radius:6px}.sb .ws{font-size:6.6pt;left:3px;right:3px}.sb .cardf .ws{font-size:8pt}.sb .no2{margin:3px 0 0;gap:4px}.sb .no2 b{font-size:11pt}.sb .no2 span,.sb .dr{font-size:7pt;line-height:1.25;margin:0}.sb .li1{font-size:7.8pt;line-height:1.25;margin:1px 0 0}.fi li{padding:6px 0;grid-template-columns:24px minmax(0,1fr);gap:0 8px;break-inside:avoid}.fi .n3{font-size:14pt}.fi .dr{font-size:8.4pt;margin:0 0 1px}.fi ol{columns:2;column-gap:24px}.fi .sy1{font-size:10.5pt;max-width:none}.fi .sy1.q0{font-size:8.4pt}.fi .tk1{margin:4px 0 0;gap:14px}.fi .tk1 label{min-height:0;border:0;padding:0;font-size:8pt;gap:4px}.fi .tk1 input{width:10px;height:10px;border:1.2px solid #0b1020}.fi .fn1{font-size:7.4pt;margin:2px 0 0}}
""")
def shots(b, lang, today, i):
    w, xs = SAY[lang], b["shots"]
    shape = b.get("shape") or "tall"
    if b.get("film"):
        li = []
        for n, x in enumerate(xs):
            t = int(x.get("takes") or 1)
            name = re.sub(r"\.(mp4|mov)$", "", x.get("file") or "")
            li.append(f'<li><span class="n3">{n + 1}</span><div>' + (f'<p class="dr">{E(x["do"])}</p>' if x.get("do") else "") + (f'<p class="sy1">{E(x["line"])}</p>' if x.get("line") else f'<p class="sy1 q0">{w["nofilm"]}</p>')
                      + '<div class="tk1">' + "".join(f'<label><input type="checkbox" data-k="{n}.{k}">{w["takes"]} {k + 1}</label>' for k in range(max(1, min(t, 9)))) + "</div>" + (f'<p class="fn1">{w["saveas"]} {E(", ".join(f"{name}{k + 1}" for k in range(t)) if t < 4 else f"{name}1 ... {name}{t}")}</p>' if name else "") + "</div></li>")
        js = """{const R=document.getElementById('f%s'),L=R.querySelector('ol'),D=R.querySelector('dialog'),q=s=>R.querySelector(s),I=[...L.children],K='film:'+document.title;let n=0,S={};try{S=JSON.parse(localStorage.getItem(K))||{}}catch(e){}
R.querySelectorAll('input').forEach(b=>{b.checked=!!S[b.dataset.k];b.onchange=()=>{S[b.dataset.k]=b.checked;try{localStorage.setItem(K,JSON.stringify(S))}catch(e){}}});
const show=()=>{I.forEach((e,k)=>e.classList.toggle('cur',k===n));q('.at1').textContent=(n+1)+' / '+I.length;q('.bk1').disabled=!n;L.scrollTop=0;q('.go1').textContent=n===I.length-1?q('.go1').dataset.end:q('.go1').dataset.next};
q('.open1').hidden=false;q('.open1').onclick=()=>{n=Math.max(0,I.findIndex(e=>[...e.querySelectorAll('input')].some(b=>!b.checked)));D.insertBefore(L,q('.nav1'));D.showModal();show()};D.onclose=()=>{I.forEach(e=>e.classList.remove('cur'));R.append(L)};
q('.shut1').onclick=()=>D.close();q('.bk1').onclick=()=>{n--;show()};q('.go1').onclick=()=>{if(n<I.length-1){n++;show()}else D.close()};D.onkeydown=e=>{if(e.key==='ArrowRight'&&n<I.length-1){n++;show()}if(e.key==='ArrowLeft'&&n){n--;show()}}}
""" % i
        return (f'<div class="fi" id="f{i}"><button type="button" class="btn open1" hidden>{w["film"]}</button><dialog aria-label="{w["film"]}"><div class="bar4"><span class="at1" aria-live="polite"></span><button type="button" class="btn shut1">{w["leave"]}</button></div>'
                f'<div class="nav1"><button type="button" class="btn bk1">{w["back"]}</button><button type="button" class="btn go1" data-next="{w["next_"]}" data-end="{w["leave"]}">{w["next_"]}</button></div></dialog><ol>{"".join(li)}</ol></div>'), "", js
    W, H = {"tall": (90, 160), "wide": (160, 90), "square": (100, 100)}[shape]
    o = [f'<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><linearGradient id="w{i}" x1="0" y1="0" x2="1" y2=".7"><stop style="stop-color:var(--fill)" stop-opacity=".42"/><stop offset=".6" style="stop-color:var(--blue)" stop-opacity=".16"/><stop offset="1" style="stop-color:var(--blue)" stop-opacity=".05"/></linearGradient></defs></svg><ol class="sb {shape}1" style="--k:{len(xs) if len(xs) < 9 else min(8, -(-len(xs) // 2))}">']
    for n, x in enumerate(xs):
        words = f'<div class="ws"><span>{E(x["words"])}</span></div>' if x.get("words") else ""
        o.append(f'<li><div class="fr{" cardf" if x["framing"] == "card" else ""}">{framed(x["framing"], W, H, i)}{words}</div><div><div class="no2"><b>{n + 1}</b>' + (f'<span>{E(x["time"])}</span>' if x.get("time") else "") + "</div>"
                 + (f'<p class="li1">{E(x["line"])}</p>' if x.get("line") else "") + (f'<p class="dr">{E(x["do"])}</p>' if x.get("do") else "") + (f'<p class="dr"><b>{w["cutto"]}:</b> {E(x["over"])}</p>' if x.get("over") else "") + "</div></li>")
    return "".join(o) + "</ol>", w["framed"], ""


@draws("steps", """
.hero:has(.sp2){overflow:clip}.sp2{padding-top:14px;overflow-wrap:break-word}.sp2 .run1{display:flex;align-items:center;gap:8px 18px;flex-wrap:wrap;padding:12px 0;margin:0 0 6px}.sp2 .run1 .tr1{flex:1 1 180px;height:10px;border-radius:9px;background:color-mix(in srgb,var(--mute) 26%,transparent);overflow:hidden}.sp2 .run1 i{display:block;height:100%;width:0;border-radius:9px;background:linear-gradient(90deg,var(--fill2),var(--fill));transition:width .25s}.sp2 .run1 b{font-size:16px;font-weight:620}.sp2 .run1.few{display:none}
.sp2 h3{overflow-wrap:anywhere;margin:26px 0 4px;font-size:clamp(23px,2.7vw,32px);letter-spacing:-.028em;font-weight:var(--wh);line-height:1.15;display:flex;justify-content:space-between;gap:16px;align-items:baseline}.sp2 h3 small{flex:0 0 auto;max-width:45%;text-align:right;overflow-wrap:anywhere;font:500 16px/1.3 var(--fb);letter-spacing:0;color:var(--mute)}
.sp2 ul,.sp2 ol{list-style:none;margin:0;padding:0}.sp2 .bf li{padding:8px 0 8px 22px;color:var(--ink2);font-size:16.5px;line-height:1.4;position:relative;border-top:1px solid var(--line)}.sp2 .bf li:before{content:"";position:absolute;left:0;top:17px;width:10px;height:3px;border-radius:3px;background:var(--cyan)}
.sp2 .do2>li{border-top:1px solid var(--line)}.sp2 .do2>li:last-child{border-bottom:1px solid var(--line)}.sp2 .do2 label{display:grid;grid-template-columns:44px minmax(0,1fr) minmax(0,170px);gap:0 18px;padding:18px 0;cursor:pointer;align-items:start}.sp2 .do2 input{appearance:none;-webkit-appearance:none;width:44px;height:44px;margin:0;border:2px solid color-mix(in srgb,var(--cyan) 70%,var(--mute));border-radius:50%;cursor:pointer;display:grid;place-items:center;font:680 18px/1 var(--fh);color:var(--ink);background:none}.sp2 .do2 input:before{content:attr(data-n)}.sp2 .do2 input:checked{background:var(--fill);border-color:var(--fill)}.sp2 .do2 input:checked:before{content:"";width:18px;height:9px;border:solid var(--onfill);border-width:0 0 3.5px 3.5px;transform:translateY(-3px) rotate(-45deg)}
.sp2 .do2 b{display:block;font-family:var(--fh);font-size:clamp(19px,2vw,23px);font-weight:620;letter-spacing:-.018em;line-height:1.28;color:var(--ink)}.sp2 .do2 .dn{display:block;margin-top:5px;color:var(--ink2);font-size:16px;line-height:1.45}.sp2 .do2 .dn em{font-style:normal;color:var(--mute)}.sp2 .do2 .wa{display:block;margin-top:9px;padding:9px 14px;border-radius:var(--r2);background:color-mix(in srgb,var(--gold) 13%,transparent);color:var(--ink);font-size:16px;line-height:1.42}.sp2 .do2 .sd3{color:var(--mute);font-size:15px;line-height:1.4;padding-top:4px;text-align:right}.sp2 .do2 .sd3 strong{display:block;color:var(--ink2);font-weight:600}.sp2 .do2 .sd3 u{text-decoration:none;color:var(--red);font-weight:600}
.sp2 li:has(>label>:checked) b{color:var(--mute);font-weight:520}.sp2 li:has(>label>:checked) .dn,.sp2 li:has(>label>:checked) .wa{display:none}
@media screen and (max-width:700px){.sp2 .run1{position:sticky;top:0;z-index:5;margin:0 -18px 6px;padding:10px 18px;background:color-mix(in srgb,var(--bg2) 94%,transparent)}.sp2 .run1 .tr1{order:3;flex-basis:100%}.sp2 .run1 b{flex:1}.sp2 .do2 label{grid-template-columns:44px minmax(0,1fr);gap:0 14px;padding:16px 0}.sp2 .do2 .sd3{grid-column:2;text-align:left;padding-top:6px}.sp2 .do2 .sd3 strong{display:inline;margin-right:8px}.sp2 .do2 b{font-size:20px}}
@media print{.sp2{padding-top:2px}.sp2 .run1{display:none}.sp2 h3{font-size:10.6pt;margin:7px 0 1px;break-after:avoid}.sp2 h3 small{font-size:8pt}.sp2 .bf li{font-size:8.4pt;padding:1.5px 0 1.5px 11px}.sp2 .bf li:before{top:7px;width:5px;height:1.5px}.sp2 .do2>li{break-inside:avoid}.sp2 .do2 label{grid-template-columns:19px minmax(0,1fr) 1.3in;gap:0 9px;padding:4px 0}.sp2 .do2 input{width:17px;height:17px;border:1.3px solid var(--ink);border-radius:4px;font-size:7.6pt;background:none!important}.sp2 .do2 input:checked:before{width:8px;height:4px;border-width:0 0 1.6px 1.6px;border-color:var(--ink)}.sp2 .do2 b,.sp2 li:has(>label>:checked) b{font-size:9.6pt;color:var(--ink)}.sp2 .do2 .dn,.sp2 .do2 .wa,.sp2 .do2 .sd3{font-size:7.9pt;margin-top:0;line-height:1.3}.sp2 li:has(>label>:checked) .dn,.sp2 li:has(>label>:checked) .wa{display:block}.sp2 .do2 .wa{padding:2px 7px;margin-top:2px;border-radius:4px}.sp2 .do2 .sd3{padding:1px 0 0}}
""")
def steps(b, lang, today, i):
    w, n, total = SAY[lang], 0, sum(len(p["steps"]) for p in b["phases"])
    plain = lambda t, xs: f'<section><h3>{t}</h3><ul class="bf">' + "".join(f"<li>{E(x)}</li>" for x in xs) + "</ul></section>" if xs else ""
    o = [f'<div class="sp2" id="p{i}"><div class="run1 noprint{" few" if total < 5 else ""}" hidden><b aria-live="polite"></b><div class="tr1"><i></i></div><button type="button" class="btn">{w["again"]}</button></div>']
    if b.get("before"):
        o.append(plain(w["before_"], b["before"]))
    for p in b["phases"]:
        o.append(f'<h3>{E(p["name"])}' + (f'<small>{E(p["time"])}</small>' if p.get("time") else "") + '</h3><ol class="do2">')
        for x in p["steps"]:
            n += 1
            side = (f'<strong>{E(x["tool"])}</strong>' if x.get("tool") else "") + (f'<span>{E(x["who"])}</span>' if x.get("who") else "") + (f' <u>{w["rec"]}</u>' if x.get("record") else "")
            o.append(f'<li><label><input type="checkbox" data-n="{n}"><span><b>{E(x["do"])}</b>' + (f'<span class="dn"><em>{w["donewhen"]}:</em> {E(x["done"])}</span>' if x.get("done") else "") + (f'<span class="wa">{E(x["warn"])}</span>' if x.get("warn") else "") + "</span>" + (f'<span class="sd3">{side}</span>' if side else "") + "</label></li>")
        o.append("</ol>")
    o.append(plain(w["finish_"], b.get("finish")))          # last, where the person is when they need it
    js = """{const R=document.getElementById('p%s'),B=[...R.querySelectorAll('input')],t=R.querySelector('.run1'),K='run:'+document.title,T=%s;let S=[];try{S=JSON.parse(localStorage.getItem(K))||[]}catch(e){}
const go=()=>{const n=B.filter(b=>b.checked).length;t.querySelector('b').textContent=(n===B.length?T[1]:T[0]).replace('{a}',n).replace('{b}',B.length);t.querySelector('i').style.width=100*n/B.length+'%%'},keep=()=>{try{localStorage.setItem(K,JSON.stringify(B.map(b=>b.checked)))}catch(e){}go()};
B.forEach((b,n)=>{b.checked=!!S[n];b.onchange=keep});t.querySelector('button').onclick=()=>{B.forEach(b=>b.checked=false);keep();R.scrollIntoView({block:'start'})};t.hidden=false;go()}
""" % (i, script_json([w["stepn"], w["allsteps"]]))
    return "".join(o) + "</div>", "", js


@draws("ramp", """
.rm{padding-top:20px}.rm .ax1{position:relative;height:26px;margin-left:clamp(150px,24%,270px);color:var(--mute);font-size:15px}.rm .ax1 span{position:absolute;white-space:nowrap}.rm ol{list-style:none;margin:0;padding:0;position:relative}.rm li{display:grid;grid-template-columns:clamp(150px,24%,270px) minmax(0,1fr);align-items:center;padding:9px 0;border-top:1px solid var(--line)}.rm .nm2{padding-right:22px;font-weight:600;font-size:17.5px;line-height:1.28;overflow-wrap:break-word}.rm .nm2 small{display:block;color:var(--mute);font-weight:400;font-size:14.5px}
.rm .la{position:relative;height:54px}.rm .la:before{content:"";position:absolute;inset:0;background:repeating-linear-gradient(90deg,var(--line) 0 1px,transparent 1px var(--wk))}.rm .la>i{position:absolute;top:50%}.rm .a1{height:2px;margin-top:-1px;background:repeating-linear-gradient(90deg,var(--mute) 0 4px,transparent 4px 10px)}.rm .a2{height:14px;margin-top:-7px;background:color-mix(in srgb,var(--c2) 50%,transparent);border-radius:9px 0 0 9px}.rm .a3{height:30px;margin-top:-15px;border-radius:0 6px 6px 0;background:linear-gradient(90deg,color-mix(in srgb,var(--fill2) 70%,transparent),var(--fill));box-shadow:0 0 46px -4px color-mix(in srgb,color-mix(in srgb,var(--cyan) var(--gl),transparent) 80%,transparent)}.rm .a3.un1{background:repeating-linear-gradient(135deg,color-mix(in srgb,var(--fill) 58%,transparent) 0 8px,color-mix(in srgb,var(--fill) 24%,transparent) 8px 16px);box-shadow:none}
.rm .w1{width:9px;height:9px;margin:-4.5px 0 0;border-radius:50%;background:var(--mute)}.rm .ck1{width:26px;height:26px;margin:-13px 0 0 -13px;border-radius:50%;background:var(--bg2);border:5px solid var(--hi);z-index:1}.rm .ck1.ok1{background:var(--mint);border-color:var(--mint)}.rm .ck1.lt{border-color:var(--gold)}.rm .no3{color:var(--gold);font-weight:600;line-height:54px}.rm .la>.td1{top:0;bottom:0;width:3px;margin-left:-1.5px;border-radius:9px;background:var(--hi);opacity:.85}
.rm .kn{display:flex;flex-wrap:wrap;gap:8px 28px;margin:18px 0 0;color:var(--ink2);font-size:15.5px}.rm .kn span{display:flex;align-items:center;gap:9px}.rm .kn i{position:static;display:inline-block;margin:0;width:30px}.rm .kn .w2{width:26px}.rm .kn .ck1{width:20px;height:20px;border-width:4px}.rm .kn .a3{height:16px;border-radius:4px;box-shadow:none}.rm .kn .a2{border-radius:6px;height:11px}
@media screen and (max-width:700px){.rm .ax1{margin-left:0}.rm .ax1 span.r{transform:translateX(-100%)}.rm li{grid-template-columns:minmax(0,1fr);padding:13px 0 11px}.rm .nm2{padding:0 0 4px}.rm .la{height:40px}.rm .no3{line-height:40px}}
@media print{.rm{padding-top:3px}.rm .ax1{height:12px;font-size:7.4pt;margin-left:1.8in}.rm li{grid-template-columns:1.8in minmax(0,1fr);padding:2px 0;break-inside:avoid}.rm .nm2{font-size:8.8pt}.rm .nm2 small{font-size:7.2pt}.rm .la{height:20px}.rm .no3{line-height:20px}.rm .a3{height:12px;margin-top:-6px;box-shadow:none}.rm .a2{height:6px;margin-top:-3px}.rm .ck1{width:11px;height:11px;margin:-5.5px 0 0 -5.5px;border-width:2.5px}.rm .kn{font-size:7.8pt;margin-top:4px;gap:2px 16px}.rm .kn i{width:18px}.rm .kn .a3,.rm .kn .a2{height:7px}.rm .kn .ck1{width:9px;height:9px;border-width:2px}}
""")
def ramp(b, lang, today, i):
    w, days = SAY[lang], int(b.get("days") or 30)
    X = lambda d: 100 * (d - 1) / days
    start = to_day(b["start"]) if b.get("start") else None
    at = (today - start).days + 1 if start else None
    say = lambda d: f'{w["day"]} {d}' if not start else short(date.fromordinal(start.toordinal() + d - 1), lang)
    marks = [d for d in range(1, days + 1, 7)]
    o = [f'<div class="rm" style="--wk:{700 / days:.3f}%"><div class="ax1" aria-hidden="true">' + "".join(f'<span class="{"r" if X(d) > 88 else ""}" style="left:{X(d):.2f}%">{E(say(d))}</span>' for d in marks[::1 if len(marks) < 6 else 2 if len(marks) < 11 else 4]) + "</div><ol>"]
    for x in b["rows"]:
        d = {k: x.get(k) for k in ("watch", "help", "check", "alone")}
        bar = []
        if not any(v is not None for v in d.values()):
            bar.append(f'<span class="no3">{w["noday"]}</span>')
        else:
            if d["watch"] is not None:
                bar.append(f'<i class="w1" style="left:{X(d["watch"]):.2f}%"></i>')
                if d["help"]:
                    bar.append(f'<i class="a1" style="left:{X(d["watch"]):.2f}%;width:{X(d["help"]) - X(d["watch"]):.2f}%"></i>')
            end = d["check"] or d["alone"]
            if d["help"] is not None and end:
                bar.append(f'<i class="a2" style="left:{X(d["help"]):.2f}%;width:{X(end) - X(d["help"]):.2f}%"></i>')
            if d["alone"] is not None:
                bar.append(f'<i class="a3{"" if x.get("signed") else " un1"}" style="left:{X(d["alone"]):.2f}%;width:{100 - X(d["alone"]):.2f}%"></i>')
                if d["check"] is not None and d["alone"] > d["check"]:
                    bar.append(f'<i class="a1" style="left:{X(d["check"]):.2f}%;width:{X(d["alone"]) - X(d["check"]):.2f}%"></i>')
            if d["check"] is not None:
                bar.append(f'<i class="ck1{" ok1" if x.get("signed") else " lt" if at and at > d["check"] else ""}" style="left:{X(d["check"]):.2f}%"></i>')
        if at and 1 <= at <= days and any(v is not None for v in d.values()):
            bar.append(f'<i class="td1" style="left:{X(at):.2f}%"></i>')
        told = "; ".join(f'{w["r_" + k]}: {say(int(v))}' for k, v in d.items() if v is not None)
        state = w["passed"] if x.get("signed") else w["late_"] if at and d["check"] is not None and at > d["check"] else ""
        note = " · ".join(q for q in (state, x.get("note") or "") if q)
        o.append(f'<li><div class="nm2">{E(x["name"])}' + (f"<small>{E(note)}</small>" if note else "") + f'<span class="vh">. {E(told)}</span></div><div class="la" aria-hidden="true">{"".join(bar)}</div></li>')
    o.append(f'</ol><div class="kn" aria-hidden="true"><span><i class="a1"></i>{w["r_watch"]}</span><span><i class="a2"></i>{w["r_help"]}</span><span><i class="ck1"></i>{w["r_check"]}</span><span><i class="a3"></i>{w["r_alone"]}</span></div></div>')
    return "".join(o), "", ""


HOUR = lambda m: f"{(m // 60 - 1) % 12 + 1}:{m % 60:02d} {'am' if m // 60 % 24 < 12 else 'pm'}"
KIND_HUE = {"lobby": "--mute", "break": "--mute", "welcome": "--c6", "recap": "--c6", "teach": "--c1", "build": "--c1", "proof": "--c3", "qa": "--c2", "pitch": "--gold", "close": "--gold"}


@draws("clock", """
.cq{padding-top:20px;overflow-wrap:break-word}.cq .str{display:flex;gap:3px;height:clamp(46px,6vw,72px)}.cq .str i{flex:var(--m) 1 0;border-radius:5px;background:linear-gradient(180deg,color-mix(in srgb,var(--c) 85%,transparent),color-mix(in srgb,var(--c) 34%,transparent));min-width:3px}.cq .str i.on{background:var(--hi);box-shadow:0 0 40px 4px color-mix(in srgb,var(--cyan) var(--gl),transparent)}.cq .str i.past{opacity:.3}
.cq .nw1{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 30px;align-items:end;margin:26px 0 8px;padding:0 0 20px;border-bottom:1px solid var(--line)}.cq .nw1 .lab1{color:var(--mint);font-weight:650;font-size:18px}.cq .nw1 .big1{font-family:var(--fh);font-size:clamp(34px,6vw,72px);font-weight:700;letter-spacing:-.04em;line-height:1.03;grid-column:1}.cq .nw1 .cnt{font-family:var(--fh);font-size:clamp(30px,5vw,60px);font-weight:700;letter-spacing:-.04em;line-height:1.03;white-space:nowrap;color:var(--mint)}.cq .nw1 .cnt.ov1{color:var(--red)}.cq .nw1 .nx1{grid-column:1/-1;color:var(--ink2);font-size:19px;margin-top:8px}.cq .nw1 .st2{color:var(--gold);font-weight:600;font-size:17px}.cq .nw1 .bt1{grid-column:1/-1;margin-top:12px;display:flex;flex-wrap:wrap;gap:8px 20px;align-items:center}
.cq ol{list-style:none;margin:14px 0 0;padding:0}.cq li{display:grid;grid-template-columns:132px minmax(0,1fr) minmax(0,150px) 74px;gap:2px 20px;padding:13px 0;border-top:1px solid var(--line);align-items:start;position:relative}.cq li:before{content:"";position:absolute;left:-14px;top:14px;bottom:14px;width:5px;border-radius:9px;background:var(--c)}.cq .tm{font:680 23px/1.25 var(--fh);letter-spacing:-.03em;color:var(--ink);background:none;border:0;padding:0;margin:0;text-align:left;white-space:nowrap}.cq button.tm{cursor:pointer;min-height:44px;margin:-8px 0;text-decoration:underline;text-decoration-color:color-mix(in srgb,var(--cyan) 55%,transparent);text-decoration-thickness:2px;text-underline-offset:5px}.cq .nm3 b{display:block;font-family:var(--fh);font-size:21px;font-weight:640;letter-spacing:-.02em;line-height:1.28}.cq .nm3 p{margin:3px 0 0;color:var(--ink2);font-size:16px;line-height:1.45;white-space:pre-line}.cq .nm3 a{display:inline-block;margin:6px 18px 0 0;padding:6px 0;font-weight:600;overflow-wrap:anywhere}.cq .wh2{color:var(--ink2);font-size:16px;padding-top:3px}.cq .mn{color:var(--mute);font-size:16px;text-align:right;padding-top:3px;white-space:nowrap}
.cq li.past{opacity:.8}.cq li.on{background:linear-gradient(90deg,color-mix(in srgb,var(--mint) 20%,transparent),transparent)}.cq li.on:before{background:var(--mint)}.cq li.end1{border-bottom:1px solid var(--line)}.cq li.end1:before{display:none}
@media screen and (max-width:700px){.cq .nw1{grid-template-columns:minmax(0,1fr)}.cq li{grid-template-columns:minmax(0,1fr) auto;padding:14px 0 15px 14px}.cq li:before{left:0}.cq .nm3{grid-column:1/-1;grid-row:2}.cq .wh2{grid-column:1/-1;grid-row:3}.cq .mn{grid-row:1;grid-column:2}.cq .str{gap:2px}}
@media print{.cq{padding-top:4px}.cq .str{height:20px}.cq .nw1{display:none}.cq ol{margin-top:5px}.cq li{grid-template-columns:.75in minmax(0,1fr) 1.1in .5in;padding:3px 0 3px 8px;break-inside:avoid;gap:0 9px;opacity:1!important;background:none!important}.cq li:before{left:0;top:4px;bottom:4px;width:2.5px}.cq .tm,.cq button.tm{font-size:9.6pt;margin:0;min-height:0;text-decoration:none}.cq .nm3 b{font-size:9.6pt}.cq .nm3 p,.cq .wh2,.cq .mn,.cq .nm3 a{font-size:7.9pt;margin:0;padding:0;line-height:1.3}.cq .nm3 a{margin-right:10px}}
""")
def clock(b, lang, today, i):
    w, m = SAY[lang], int(b["start"].split(":")[0]) * 60 + int(b["start"].split(":")[1])
    o, strip, at = [], [], m
    for x in b["parts"]:
        c = f"--c:var({KIND_HUE.get(x.get('kind'), '--c1')})"
        strip.append(f'<i style="--m:{x["min"]:g};{c}"></i>')
        links = "".join(f'<a href="{E(q["url"])}" rel="noopener">{E(q["label"])}</a>' for q in x.get("links") or [])
        o.append(f'<li style="{c}"><span class="tm">{HOUR(round(at))}</span><div class="nm3"><b>{E(x["name"])}</b>' + (f'<p>{E(x["note"])}</p>' if x.get("note") else "") + links + f'</div><span class="wh2">{E(x.get("who"))}</span><span class="mn">{num(x["min"])} {w["minutes"]}</span></li>')
        at += x["min"]
    o.append(f'<li class="end1"><span class="tm">{HOUR(round(at))}</span><div class="nm3"><b>{w["endsat"]}</b></div></li>')
    js = """{const R=document.getElementById('c%s'),P=%s,T=%s,L=[...R.querySelectorAll('ol li')],Z=[...R.querySelectorAll('.str i')],N=R.querySelector('.nw1'),q=s=>N.querySelector(s),K='clock:'+document.title+P.date;let at=null,sh=0;
const start=P.m.map((_,k)=>P.start+P.m.slice(0,k).reduce((a,b)=>a+b,0));start.push(P.start+P.m.reduce((a,b)=>a+b,0));
const say=m=>{m=((Math.round(m)%%1440)+1440)%%1440;const h=Math.floor(m/60);return ((h+11)%%12+1)+':'+String(m%%60).padStart(2,'0')+(h<12?' am':' pm')};
const now=()=>{let f;const o={year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'};try{f=new Intl.DateTimeFormat('en-US',P.tz?{...o,timeZone:P.tz}:o)}catch(e){f=new Intl.DateTimeFormat('en-US',o)}const v={};f.formatToParts(new Date()).forEach(p=>v[p.type]=p.value);return{d:v.year+'-'+v.month+'-'+v.day,m:+v.hour*60+ +v.minute+v.second/60}};
try{const s=JSON.parse(localStorage.getItem(K));if(s&&s.d===now().d){at=s.at;sh=s.sh}}catch(e){}
const go=()=>{const t=now(),live=at!==null||t.d===P.date;let k=at;if(live&&k===null){k=start.findIndex((s,n)=>n<P.m.length&&t.m>=s&&t.m<start[n+1]);}
L.forEach((e,n)=>{e.querySelector('.tm').textContent=say(start[n]+(at!==null&&n>=at?sh:0));e.classList.toggle('on',live&&n===k);e.classList.toggle('past',live&&k>=0&&n<k)});Z.forEach((e,n)=>{e.classList.toggle('on',live&&n===k);e.classList.toggle('past',live&&k>=0&&n<k)});
const soon=live&&k<0&&t.m<start[0];N.hidden=!live||(k<0&&!soon);if(N.hidden)return;
if(soon){const d=Math.ceil(start[0]-t.m);q('.lab1').textContent=T.then_;q('.big1').textContent=P.n[0];q('.cnt').className='cnt';q('.cnt').textContent=T.startsin.replace('{a}',d>90?Math.floor(d/60)+' h '+d%%60+' min':d+' min');q('.nx1').textContent='';q('.st2').textContent='';q('.btn').hidden=true;return}
const left=Math.ceil(start[k+1]+sh-t.m),c=q('.cnt');q('.lab1').textContent=T.now_;q('.big1').textContent=P.n[k];c.textContent=(left>=0?T.minleft:T.over_).replace('{a}',Math.abs(left));c.className='cnt'+(left<0?' ov1':'');q('.nx1').textContent=k+1<P.n.length?T.then_+': '+P.n[k+1]+', '+say(start[k+1]+sh):T.endsat+': '+say(start[k+1]+sh);
const s=Math.round(sh);q('.st2').textContent=at===null?'':t.d!==P.date&&P.date?'':!s?T.ontime:(s>0?T.lateby:T.early).replace('{a}',Math.abs(s));q('.btn').hidden=at===null};
const keep=()=>{try{localStorage.setItem(K,JSON.stringify({d:now().d,at,sh}))}catch(e){}go()};
L.slice(0,-1).forEach((e,n)=>{const s=e.querySelector('.tm'),b=document.createElement('button');b.type='button';b.className='tm';b.title=T.starthere;b.setAttribute('aria-describedby','h%s');b.textContent=s.textContent;s.replaceWith(b);b.onclick=()=>{at=n;sh=now().m-start[n];keep();N.scrollIntoView({block:'nearest'})}});
q('.btn').onclick=()=>{at=null;sh=0;keep()};go();setInterval(go,5000);if(!N.hidden&&innerWidth<701)R.scrollIntoView()}
""" % (i, script_json({"m": [x["min"] for x in b["parts"]], "n": [x["name"] for x in b["parts"]], "start": m, "date": b.get("date") or "", "tz": b.get("tz") or ""}), script_json({k: w[k] for k in ("now_", "then_", "minleft", "over_", "ontime", "lateby", "early", "endsat", "startsin", "starthere")}), i)
    return (f'<div class="cq" id="c{i}"><span class="vh" id="h{i}">{w["starthere"]}</span><div class="str" aria-hidden="true">{"".join(strip)}</div><div class="nw1" hidden><span class="lab1"></span><b class="big1"></b><b class="cnt"></b><span class="nx1"></span><div class="bt1"><span class="st2"></span><button type="button" class="btn">{w["reset"]}</button></div></div><ol>{"".join(o)}</ol></div>'), w["clock"], js


@draws("board", """
.bo{padding-top:24px;columns:3 290px;column-gap:clamp(26px,4vw,56px);overflow-wrap:break-word}.bo section{break-inside:avoid;margin:0 0 30px}.bo h3{margin:0 0 6px;font-size:16px;font-weight:600;letter-spacing:-.005em;color:var(--ink2);padding-bottom:7px;border-bottom:1px solid var(--line)}.bo ul{list-style:none;margin:0;padding:0}.bo li{padding:6px 0;color:var(--ink2);font-size:16px;line-height:1.3}.bo li b{display:block;font-family:var(--fh);font-weight:620;letter-spacing:-.022em;line-height:1.14;color:var(--ink);font-size:calc(17px + var(--v) * 17px)}
.bo i{display:inline-block;width:10px;height:10px;border-radius:50%;margin:7px 5px 0 0;background:var(--mute)}.bo li.pk1{position:relative;isolation:isolate;padding:14px 0 15px}.bo li.pk1:before{content:"";position:absolute;inset:0 -14px;border-radius:var(--r2);z-index:-1;background:linear-gradient(110deg,color-mix(in srgb,var(--fill) 34%,transparent),color-mix(in srgb,var(--blue) 18%,transparent));box-shadow:0 0 70px -18px color-mix(in srgb,var(--cyan) var(--gl),transparent)}.bo li.pk1 b{font-size:calc(22px + var(--v) * 16px);font-weight:690;letter-spacing:-.032em}.bo li.pk1 i{background:var(--fill);box-shadow:0 0 14px color-mix(in srgb,var(--cyan) var(--gl),transparent)}
@media screen and (max-width:700px){.bo{columns:1}.bo li.pk1:before{inset:0 -10px}}
@media print{.bo{padding-top:5px;columns:3;column-gap:20px}.bo section{margin-bottom:9px}.bo h3{font-size:8pt;margin:0 0 1px;padding-bottom:1px}.bo li{font-size:8.2pt;padding:1.5px 0}.bo li b{font-size:calc(8.6pt + var(--v) * 4pt)}.bo li.pk1{padding:3px 0}.bo li.pk1 b{font-size:calc(9.6pt + var(--v) * 5pt)}.bo li.pk1:before{inset:0 -6px;border-radius:5px;box-shadow:none}.bo i{width:5px;height:5px;margin:2px 3px 0 0}}
""")
def board(b, lang, today, i):
    w, every = SAY[lang], [x for g in b["groups"] for x in g["ideas"]]
    most = max([x.get("votes") or 0 for x in every] or [0])
    heat = lambda g: (max(bool(x.get("pick")) for x in g["ideas"]), max(x.get("votes") or 0 for x in g["ideas"]))
    o = ['<div class="bo">']
    for g in sorted(b["groups"], key=heat, reverse=True):
        o.append(f'<section><h3>{E(g["name"])}</h3><ul>')
        for x in sorted(g["ideas"], key=lambda x: (not x.get("pick"), -(x.get("votes") or 0))):
            v = int(x.get("votes") or 0)
            dots = f'<span aria-hidden="true">{"<i></i>" * v}</span><span class="vh">{v}</span>' if v else ""
            o.append(f'<li class="{"pk1" if x.get("pick") else ""}" style="--v:{v / most if most else 0:.2f}">' + (f'<b>{E(x["name"])}</b>' if v or x.get("pick") else E(x["name"])) + dots + "</li>")
        o.append("</ul></section>")
    return "".join(o) + "</div>", w["board"] if most else w["board0"], ""
# ------------------------------------------------------------------------------------------------ what customers will read, and six pictures for the selling tools
# Self-contained: its fields, its words, its checks and its drawings are all here.
PLACES = ("site", "emails", "social", "ads", "video", "events")
LINE = {"you": S(2000), "them": S(2000), "note": S(1000)}
SCREEN = {"kind!": one("page", "email", "text", "post", "ad", "letter"), "name": S(80), "when": S(120), "state": S(60), "live": S(300), "from": S(80), "subject": S(200), "preview": S(200), "headline": S(240), "lede": S(600), "body": S(16000), "button": S(60), "small": S(240), "form": L(0, 8, S(60)), "picture": S(300),
          "parts": L(0, 16, {"title": S(200), "text": S(8000), "list": L(0, 14, S(400)), "not": L(0, 10, S(400)), "items": L(0, 12, {"name!": S(120), "what": S(500)}), "questions": L(0, 14, {"q!": S(300), "a!": S(1500)}), "quote": S(1200), "who": S(120), "price": VAL, "picture": S(300), "button": S(60), "small": S(240)})}
BLOCKS.update({
    "preview": {"screens!": L(1, 5, SCREEN), "try": BOOL},
    "campaigns": {"start": S(80), "goal": S(80), "campaigns!": L(1, 12, {"name!": S(80), "point!": S(160), "belief": S(300), "status!": one("mapped", "written", "built", "verified", "live"), "in": S(60), "out": S(60), "no": S(120), "messages": L(0, 24, {"day": NUM, "kind!": one("email", "text", "call", "task"), "name!": S(120), "note": S(200)})})},
    "call": {"stages!": L(2, 9, {"name!": S(60), "goal": S(300), "tone": S(200), "lines!": L(1, 40, LINE)}), "objections": L(0, 12, {"q!": S(300), "say!": S(1500), "a": S(1500)}), "you": S(60), "them": S(60)},
    "proof": {"stories!": L(1, 40, {"id": S(30), "who!": S(120), "permission!": one("named", "anonymous", "pending", "no answer", "declined", "withdrawn"), "places": L(0, 6, one(*PLACES)), "words": S(1200), "result": S(300), "typical": S(300), "disclose": S(160), "placed": S(200), "source": S(160)})},
    "compass": {"toward!": S(200), "statement!": S(900), "values!": L(1, 6, S(60)), "spark!": L(1, 7, S(160)), "drain!": L(1, 7, S(160)), "genius": S(400), "blind": L(0, 5, S(300))},
    "circle": {"rings!": L(2, 5, {"name!": S(60), "say": S(200), "people": L(0, 40, {"name!": S(80), "note": S(120), "done": BOOL})})},
})
PICTURES += ("preview", "campaigns", "call", "proof", "compass", "circle")
SAY["en"].update(st_page="Draft. Not published", st_email="Draft. Not sent", st_text="Draft. Not sent", st_post="Draft. Not posted", st_ad="Draft. Not running", st_letter="Draft", gap1="One thing is still to fill in. It is marked in the text.", gapn="{} things are still to fill in. They are marked in the text.", nokit="Shown plain, because there is no Brand Kit yet.",
    whole="Copy it all", orpart="or one part:", headl="Headline", inbox="What they see before they open it", opened="What they read", onphone="On a phone", oncomp="On a computer", fold="A phone shows about this much first", mail="Name and email", soon="Not written yet",
    yesl="Yes", nol="No", mapped="Planned. No messages yet", written="Written. Not built", built="Built. Not tested", verified="Tested. Not sending yet", live="Sending now", bel="What they come to believe", dayn="Day {}", email="Email", text="Text", calls="Call", task="To do", ends2="Still a no", camp="Down the middle is a yes. Each branch is what happens after a no. A dashed branch is not running yet.", tagin="Starts on", tagout="Stops on", from0="They come in",
    startc="Start the call", endc="End the call", nextc="Next", backc="Back", ifsay="If they say", stagen="Stage {} of {}", goalc="What this part is for", keysc="On a keyboard, the arrow keys move between stages.",
    named="Use with their name", anonymous="Use without their name", pending="Asked. No answer yet", noanswer="No reply. Do not use", declined="They said no. Never use", withdrawn="They took it back. Never use", site="Website", emails="Emails", social="Social", ads="Ads", video="Video", events="Events", okuse="yes", nouse="no", typical="Say beside it", typ0="The number stays out until you know what most clients get", disc="Say so when you use it", placed="Used in", proofk="A light means the client said yes to that place. No light means it is not allowed there.", norep="Not used anywhere yet",
    drain="What drains you", spark="What lights you up", values="What you will not trade", genius="What you do best", blind="What to watch for", compassk="The light points where you said you are going.", none1="Nobody here yet", sent="Done", circlek="The people who know you best are nearest the light. Start there.")
SAY["es"].update(st_page="Borrador. Sin publicar", st_email="Borrador. Sin enviar", st_text="Borrador. Sin enviar", st_post="Borrador. Sin publicar", st_ad="Borrador. Sin activar", st_letter="Borrador", gap1="Falta completar una cosa. Está marcada en el texto.", gapn="Faltan {} cosas por completar. Están marcadas en el texto.", nokit="Se muestra sin estilo porque todavía no hay un Brand Kit.",
    whole="Copiar todo", orpart="o una parte:", headl="Título", inbox="Lo que ven antes de abrirlo", opened="Lo que leen", onphone="En un teléfono", oncomp="En una computadora", fold="Un teléfono muestra más o menos hasta aquí", mail="Nombre y correo", soon="Sin escribir todavía",
    yesl="Sí", nol="No", mapped="Planeada. Sin mensajes todavía", written="Escrita. Sin armar", built="Armada. Sin probar", verified="Probada. Sin enviar todavía", live="Enviando ahora", bel="Lo que llegan a creer", dayn="Día {}", email="Correo", text="Mensaje", calls="Llamada", task="Tarea", ends2="Si sigue el no", camp="Por el centro va el sí. Cada rama es lo que pasa después de un no. Una rama punteada todavía no está activa.", tagin="Empieza con", tagout="Termina con", from0="Por aquí entran",
    startc="Empezar la llamada", endc="Terminar la llamada", nextc="Siguiente", backc="Atrás", ifsay="Si te dicen", stagen="Etapa {} de {}", goalc="Para qué sirve esta parte", keysc="En un teclado, las flechas cambian de etapa.",
    named="Úsalo con su nombre", anonymous="Úsalo sin su nombre", pending="Pedido. Sin respuesta", noanswer="No respondió. No lo uses", declined="Dijo que no. Nunca lo uses", withdrawn="Lo retiró. Nunca lo uses", site="Sitio web", emails="Correos", social="Redes", ads="Anuncios", video="Video", events="Eventos", okuse="sí", nouse="no", typical="Dilo al lado", typ0="El número se queda fuera hasta saber qué logra la mayoría", disc="Dilo cuando lo uses", placed="Usado en", proofk="Una luz significa que el cliente dijo que sí a ese lugar. Sin luz, ahí no se permite.", norep="Todavía no se usa en ningún lugar",
    drain="Lo que te agota", spark="Lo que te enciende", values="Lo que no negocias", genius="Lo que mejor haces", blind="Con qué tener cuidado", compassk="La luz apunta hacia donde dijiste que vas.", none1="Nadie aquí todavía", sent="Hecho", circlek="Quienes mejor te conocen están más cerca de la luz. Empieza por ahí.")


def more_preview(b, w, c):
    for i, x in enumerate(b["screens"]):
        at = f"{w} > screens {i + 1}"
        if x["kind"] == "page" and not x.get("headline"):
            c.add(f"{at} > headline", "a page needs its headline")
        if x["kind"] != "page" and not x.get("body"):
            c.add(f"{at} > body", "this is needed: the words themselves")
        if x["kind"] == "email" and not x.get("subject"):
            c.add(f"{at} > subject", "an email needs its subject line")
        if x["kind"] != "page" and (x.get("parts") or x.get("form")):
            c.add(f"{at}", '"parts" and "form" belong to a page')
        if x.get("live") and not re.match(r"(?i)https?://", x["live"]):
            c.add(f"{at} > live", "the address people can open now, starting with https://. Leave it out until the page is public")
        for n, p in enumerate(x.get("parts") or []):
            if not any(p.get(k) for k in ("title", "text", "list", "not", "items", "questions", "quote", "price")):
                c.add(f"{at} > parts {n + 1}", "it is empty")
            if p.get("quote") and not p.get("who") and not GAP.search(p["quote"]):
                c.look.append(f"{at} > parts {n + 1} > quote: nobody is named. Only a real client's words, with their permission, go here")
    if b.get("try") and (len(b["screens"]) > 1 or b["screens"][0]["kind"] != "page"):
        c.add(f"{w} > try", "the phone and computer switch is for one page on its own")


def more_campaigns(b, w, c):
    for i, x in enumerate(b["campaigns"]):
        ds = [m["day"] for m in x.get("messages") or [] if m.get("day") is not None]
        if ds != sorted(ds):
            c.add(f"{w} > campaigns {i + 1} > messages", "list them in the order they go out")
        if x["status"] != "mapped" and not x.get("messages"):
            c.add(f"{w} > campaigns {i + 1} > status", f'it says {x["status"]}, and it has no messages. Use "mapped" until they are written')


def more_call(b, w, c):
    for i, x in enumerate(b["stages"]):
        for n, q in enumerate(x["lines"]):
            if len([k for k in q if q[k]]) != 1:
                c.add(f"{w} > stages {i + 1} > lines {n + 1}", 'one of these in each line: "you", "them" or "note"')


def more_proof(b, w, c):
    for i, x in enumerate(b["stories"]):
        at = f"{w} > stories {i + 1}"
        if x["permission"] in ("named", "anonymous") and not x.get("places"):
            c.add(f"{at} > places", "say where the client allowed it: " + ", ".join(PLACES))
        if x["permission"] not in ("named", "anonymous") and x.get("placed"):
            c.look.append(f"{at}: it is in use ({x['placed']}) and there is no permission for it. Take it down or get the yes")


MORE.update({k: globals()["more_" + k] for k in ("preview", "campaigns", "call", "proof")})


@draws("preview", """
.pc.pvc{display:block}.pvw{padding-top:22px}.pc.pvc.side{display:grid;grid-template-columns:minmax(0,1fr) 210px;gap:0 36px;align-items:start}.pvc.side>*{grid-column:1}.pvc.side .act{grid-column:2;grid-row:1/9;position:sticky;top:24px;padding-top:50px}.pvc.side .act .bs{display:grid;gap:12px}.pvc.side .act .btn{min-height:50px}.pvw .bs{margin:0 0 6px}.pvw .bs .btn{font-size:14.5px;padding:0 15px}.sw2{display:inline-flex;border:1px solid var(--line);border-radius:99px;padding:4px;margin:0 0 16px;gap:4px}.sw2 .btn{border-color:transparent;background:none}.sw2 .btn[aria-pressed=true]{background:var(--fill);color:var(--onfill)}.pvw .bs span{color:var(--ink2);font-size:15px;align-self:center;margin-left:6px}.pvw .cap{color:var(--ink2);font-size:15px;margin:22px 0 8px}.pvw .said{margin:4px 0 10px}
.pvw.many{display:grid;grid-template-columns:repeat(var(--k),minmax(0,1fr));gap:34px clamp(20px,3vw,44px)}.pvw.many .pvc{position:relative}.pvw.many h3{margin:0;font-size:22px;letter-spacing:-.022em;line-height:1.15}.pvw .wh{color:var(--ink2);margin:3px 0 0;font-size:15.5px}.pvw.many .top2{min-height:78px;padding-bottom:12px}.pvw.many .pvc+.pvc:before{content:"";position:absolute;left:calc(clamp(20px,3vw,44px) * -1 + 3px);top:300px;width:calc(clamp(20px,3vw,44px) - 6px);height:3px;background:linear-gradient(90deg,var(--blue),var(--cyan))}
.pvf{border-radius:18px;overflow:hidden;background:#fff;box-shadow:0 0 0 1px rgba(160,180,230,.3);transition:max-width .3s}.many .pvf{border-radius:34px;border:9px solid #05070d;box-shadow:0 0 0 1.5px rgba(170,190,235,.5)}
.pvb{display:flex;gap:8px;align-items:center;background:#e9edf5;padding:11px 16px;color:#3b455c;font:500 14.5px/1.3 """ + SYSTEM + """}.pvb i{width:12px;height:12px;border-radius:50%;background:#b9c2d4;flex:none}.pvb span{flex:1;background:#fff;border-radius:99px;padding:6px 16px;margin-left:10px;text-align:center;overflow-wrap:anywhere}.many .pvb i{display:none}.many .pvb span{margin:0;font-size:13.5px}.pvb .dr{color:#7a4a00;font-weight:650}.pvb .up{color:#08663f;font-weight:650}
.wp{container-type:inline-size;background:var(--bg);color:var(--ink);font-family:var(--fb);font-size:17px;line-height:1.55;position:relative;overflow-wrap:break-word}.wp h1,.wp h2,.wp .pz,.wp .qt{font-family:var(--fh);letter-spacing:var(--tight);text-wrap:balance;margin:0;font-weight:var(--wh);line-height:1.1;overflow-wrap:break-word}.wp p{margin:0}.wp .sx{padding:clamp(34px,6cqw,68px) clamp(20px,7cqw,88px)}.wp .sx:nth-child(even of .sx){background:var(--bg2)}.wp .nm{padding:20px clamp(20px,7cqw,88px) 0;font:var(--wh) 19px/1.2 var(--fh)}.wp .nm .logo{max-height:46px;max-width:220px;display:block}
.wp h1{font-size:clamp(33px,6.4cqw,68px);max-width:15em}.wp .ld1{font-size:clamp(18px,2.2cqw,23px);line-height:1.45;color:var(--ink2);margin-top:18px;max-width:34em}.wp h2{font-size:clamp(26px,3.9cqw,42px);max-width:20em;margin-bottom:16px}.wp .tt{white-space:pre-wrap;max-width:36em;color:var(--ink2);font-size:18px}.wp .bt{display:inline-block;background:var(--fill);color:var(--onfill);font-weight:650;font-size:18px;line-height:1.25;padding:16px 28px;border-radius:var(--r2);margin-top:26px;max-width:100%}.wp .sm{color:var(--mute);font-size:15px;margin-top:12px;max-width:34em}
.wp .fm{display:grid;gap:10px;max-width:420px;margin-top:24px}.wp .fm span{border:1.5px solid var(--line);background:var(--field);border-radius:var(--r2);padding:14px 16px;color:var(--mute);font-size:16px}.wp .fm+.bt{margin-top:12px}.wp ul{list-style:none;margin:18px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,330px),1fr));gap:12px 40px}.wp li{padding-left:30px;position:relative;color:var(--ink)}.wp li:before{content:"";position:absolute;left:2px;top:.42em;width:14px;height:7px;border:solid var(--cyan);border-width:0 0 3px 3px;transform:rotate(-45deg)}
.wp .nt2 li{color:var(--ink2)}.wp .nt2 li:before{width:15px;height:0;border-width:0 0 3px;border-color:var(--mute);transform:none;top:.72em}.wp dl{margin:22px 0 0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:28px 44px}.wp dl.q{grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr))}.wp dl>div{border-top:2px solid var(--cyan);padding-top:14px}.wp dt{font-family:var(--fh);font-weight:var(--wh);font-size:20px;line-height:1.25;margin-bottom:6px}.wp dd{margin:0;color:var(--ink2)}.wp .pz{font-size:clamp(44px,8cqw,86px);letter-spacing:-.04em;margin:14px 0 4px}.wp .pz.lg{font-size:clamp(25px,4cqw,40px);letter-spacing:-.02em}.wp .qt{font-size:clamp(22px,3.1cqw,34px);line-height:1.28;max-width:24em;font-weight:550}.wp .by1{color:var(--mute);margin-top:12px}.wp .ph1{background:repeating-linear-gradient(135deg,var(--bg2) 0 14px,var(--glass) 14px 28px);border:1px solid var(--line);color:var(--ink2);border-radius:var(--r2);padding:46px 22px;text-align:center;margin-top:28px;font-size:15.5px}
.fold{display:none}.pvf.ph{max-width:408px;margin:0 auto;border-radius:36px;border:9px solid #05070d}.pvf.ph .fold{display:block;position:absolute;left:0;right:0;top:640px;border-top:2px dashed #b03a2e;z-index:2;text-align:right}.pvf.ph .fold span{display:inline-block;background:#b03a2e;color:#fff;font:600 13px/1.3 """ + SYSTEM + """;padding:4px 10px;border-radius:8px 0 0 0;transform:translateY(-100%)}
.inb{display:grid;grid-template-columns:52px minmax(0,1fr);gap:0 16px;align-items:center;background:#fff;color:#0f1420;border-radius:16px;padding:14px 20px;font:400 16px/1.4 """ + SYSTEM + """;box-shadow:0 0 0 1px rgba(160,180,230,.3)}.av{width:52px;height:52px;border-radius:50%;display:grid;place-items:center;background:var(--fill);color:var(--onfill);font:650 21px/1 """ + SYSTEM + """;font-style:normal}.inb b,.inb span{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.inb b+b{font-weight:600}.inb span{color:#525c73}.many .inb{display:none}
.lt{background:#fff;color:#1b1f2a;font:400 18px/1.62 """ + SYSTEM + """;padding:clamp(26px,5cqw,56px) clamp(22px,6cqw,72px) clamp(34px,5cqw,64px);overflow-wrap:break-word;container-type:inline-size}.many .lt{padding:22px 18px 28px;font-size:16px}.lt .sj{font-size:clamp(23px,3.4cqw,34px);line-height:1.2;letter-spacing:-.022em;font-weight:680;color:#0f1420;margin:0 0 16px;text-wrap:balance;display:block}.many .lt .sj{font-size:20px;margin-bottom:12px}.lt .fr{display:flex;gap:14px;align-items:center;color:#525c73;font-size:15.5px;padding:0 0 20px;margin-bottom:22px;border-bottom:1px solid #e3e7f0}.lt .fr .av{width:42px;height:42px;font-size:17px;flex:none}.lt .fr b{color:#0f1420;font-weight:620;display:block}.lt .raw{white-space:pre-wrap;margin:0;max-width:38em}.lt.pp1{font-family:var(--fb)}.lt.pp1 .sj{font-family:var(--fh);font-weight:var(--wh);font-size:clamp(28px,5cqw,48px);text-align:center;margin:6px auto 30px;max-width:18em;line-height:1.12}.lt.pp1 .raw{margin:0 auto;font-size:19px}.lt .bt{display:inline-block;background:var(--fill);color:var(--onfill);border-radius:10px;padding:13px 22px;font-weight:620;margin-top:20px}
.tx2{background:#fff;padding:26px 18px 60px;min-height:320px;font:400 17px/1.42 """ + SYSTEM + """}.tx2 .wh2{text-align:center;color:#525c73;font-size:13.5px;margin-bottom:18px}.tx2 .raw{background:#e8eaf0;color:#12151c;border-radius:22px 22px 22px 6px;padding:13px 18px;display:inline-block;max-width:88%;margin:0;white-space:pre-wrap;overflow-wrap:anywhere}.one1 .tx2,.one1 .po2{max-width:560px;margin:0 auto}.po2{background:#fff;color:#1b1f2a;font:400 17px/1.5 """ + SYSTEM + """;overflow-wrap:anywhere}.po2 .fr{display:flex;gap:13px;align-items:center;padding:20px 22px 0;font-weight:640;color:#0f1420}.po2 .fr small{display:block;color:#525c73;font-weight:400;font-size:14.5px}.po2 .av{width:46px;height:46px}.po2 .raw{white-space:pre-wrap;margin:0;padding:14px 22px 20px}.po2 .pic{border-radius:0}.po2 .adb strong{font-size:18px}
@media screen and (max-width:900px){.pc.pvc.side{grid-template-columns:minmax(0,1fr)}.pvc.side .act{grid-column:1;grid-row:auto;position:static;padding:16px 0 0}.pvc.side .act .bs{display:flex}}@media screen and (max-width:700px){.pvw.one1 .pvc:not(.side) .bs{flex-wrap:nowrap;overflow-x:auto;margin:0 calc(max(4vw,18px) * -1) 6px;padding:4px max(4vw,18px) 10px}.pvw.one1 .pvc:not(.side) .bs>*{flex:none}.pvw.many{grid-template-columns:minmax(0,1fr);gap:44px}.pvw.many .top2{min-height:0}.pvw.many .pvc+.pvc:before{left:50%;top:-34px;width:3px;height:24px;background:linear-gradient(var(--blue),var(--cyan))}.pvf{border-radius:14px}.wp .dv{display:none}}
@media print{.pc.pvc{break-inside:auto}.pc.pvc.side{display:block}.pvw{padding-top:4px}.pvw .cap{font-size:8pt;margin:5px 0 2px}.pvw.many{grid-template-columns:repeat(var(--k),minmax(0,1fr));gap:8px 14px}.pvw.many .top2{min-height:0;padding-bottom:4px}.pvw.many h3{font-size:10pt}.pvw .wh{font-size:8pt}.pvf,.many .pvf{box-shadow:none;border:1px solid #9aa6bf;border-radius:8px}.pvb{padding:3px 9px;font-size:7.8pt}.pvb i{width:6px;height:6px}.wp{font-size:9pt;line-height:1.35}.wp .sx{padding:11px 18px;break-inside:avoid}.wp .nm{padding:9px 18px 0;font-size:10.5pt}.wp h1{font-size:19pt}.wp h2{font-size:13pt;margin-bottom:5px}.wp .ld1{font-size:10.4pt;margin-top:6px}.wp .tt{font-size:9.2pt}.wp .bt,.lt .bt{font-size:9.4pt;padding:5px 12px;margin-top:9px}.wp .sm,.wp .by1{font-size:8pt;margin-top:4px}.wp ul,.wp dl{margin-top:7px;gap:5px 18px}.wp dl>div{padding-top:5px;border-top-width:1.2px}.wp dt{font-size:9.6pt;margin-bottom:1px}.wp .pz{font-size:21pt;margin:4px 0 0}.wp .qt{font-size:11.5pt}.wp .ph1{padding:12px;margin-top:8px;font-size:8pt}.wp .fm{margin-top:8px;gap:4px}.wp .fm span{padding:5px 9px;font-size:8.4pt}.wp li:before{width:7px;height:3px;border-width:0 0 1.6px 1.6px}.wp li{padding-left:15px}
.inb{padding:5px 10px;font-size:8.6pt;grid-template-columns:26px minmax(0,1fr);border-radius:7px}.av,.lt .fr .av,.po2 .av{width:26px;height:26px;font-size:10pt}.lt,.many .lt{padding:12px 16px;font-size:9.4pt;line-height:1.42}.lt .sj,.many .lt .sj{font-size:12.5pt;margin-bottom:5px}.lt .fr{padding-bottom:6px;margin-bottom:7px;font-size:8.2pt}.lt.pp1 .sj{font-size:17pt;margin:2px auto 9px}.lt.pp1 .raw{font-size:9.8pt}.tx2{min-height:0;padding:9px 10px 14px;font-size:9pt}.tx2 .raw{padding:5px 10px;border-radius:10px 10px 10px 3px}.tx2 .wh2{font-size:7.6pt;margin-bottom:5px}.po2{font-size:9pt}.po2 .fr{padding:7px 11px 0}.po2 .raw{padding:5px 11px 7px}}
""")
def preview(b, lang, today, i):
    w, W2, kit, n = SAY[lang], WORDS[lang], b.get("_kit") or brand("plain"), len(b["screens"])
    plain = not b.get("_kit") or not b["_kit"].get("found", True)
    wear_ = "".join(f"{k}:{v};" for k, v in {**kit["screen"], "--fb": kit["body"], "--fh": kit["head"], "--wh": kit["weight"], "--tight": kit["tight"], "--r2": kit["radius2"], "--r": kit["radius"], "--gl": "0%"}.items())
    many, out = n > 1, [f'<style>{kit["faces"]}</style>' if kit["faces"] else "", f'<div class="pvw {"many" if n > 1 else "one1"}" style="--k:{n if n < 4 else 2 if n == 4 else 3}">']
    left = sum(len(GAP.findall(t)) for t in all_words(b["screens"]))
    pic = lambda t, c: f'<div class="{c}">{E(W2["picture"])}: {gaps(t)}</div>' if t else ""

    def part_text(p):
        o = [p.get("title"), p.get("text"), "\n".join("- " + x for x in (p.get("list") or []) + (p.get("not") or [])), "\n\n".join(x["name"] + ("\n" + x["what"] if x.get("what") else "") for x in p.get("items") or []), "\n\n".join(x["q"] + "\n" + x["a"] for x in p.get("questions") or []),
             "\n".join(x for x in (p.get("quote"), p.get("who")) if x), price(p.get("price")), p.get("button"), p.get("small")]
        return "\n\n".join(x for x in o if x)
    for s, x in enumerate(b["screens"]):
        k, q, who, cop, first = x["kind"], f"{i}{s}", x.get("from") or b.get("_name") or "", [], ""
        state = x.get("live") or x.get("state") or w["st_" + k]
        bar = f'<div class="pvb"><i></i><i></i><i></i><span class="{"up" if x.get("live") else "dr"}">{E(state)}</span></div>'
        raw = lambda key, t: f'id="{q}{key}" data-raw="{E(t)}"'
        face = f'<i class="av" aria-hidden="true">{E(who[:1].upper())}</i>' if who else ""
        if k == "page":
            head = "\n\n".join(v for v in (x["headline"], x.get("lede"), x.get("button"), x.get("small")) if v)
            cop.append(("h", w["headl"]))
            h = (f'<div class="nm">{kit["logo"] or E(who)}</div>' if kit["logo"] or who else "") + f'<div class="sx" {raw("h", head)}><h1>{gaps(x["headline"])}</h1>' + (f'<p class="ld1">{gaps(x["lede"])}</p>' if x.get("lede") else "")
            h += ('<div class="fm">' + "".join(f"<span>{gaps(f)}</span>" for f in x["form"]) + "</div>" if x.get("form") else "") + (f'<span class="bt">{gaps(x["button"])}</span>' if x.get("button") else "") + (f'<p class="sm">{gaps(x["small"])}</p>' if x.get("small") else "") + pic(x.get("picture"), "ph1") + (f'<p class="tt" style="margin-top:22px">{gaps(x["body"])}</p>' if x.get("body") else "") + "</div>"
            for m, p in enumerate(x.get("parts") or []):
                if p.get("title"):
                    cop.append((f"p{m}", p["title"]))
                pz = price(p.get("price"))
                h += (f'<div class="sx" {raw(f"p{m}", part_text(p))}>' + (f'<h2>{gaps(p["title"])}</h2>' if p.get("title") else "") + (f'<p class="qt">{gaps(p["quote"])}</p>' + (f'<p class="by1">{gaps(p["who"])}</p>' if p.get("who") else "") if p.get("quote") else "") + (f'<p class="tt">{gaps(p["text"])}</p>' if p.get("text") else "")
                      + ("<ul>" + "".join(f"<li>{gaps(v)}</li>" for v in p["list"]) + "</ul>" if p.get("list") else "") + ('<ul class="nt2">' + "".join(f"<li>{gaps(v)}</li>" for v in p["not"]) + "</ul>" if p.get("not") else "") + ("<dl>" + "".join(f'<div><dt>{gaps(v["name"])}</dt>' + (f'<dd>{gaps(v["what"])}</dd>' if v.get("what") else "") + "</div>" for v in p["items"]) + "</dl>" if p.get("items") else "")
                      + ('<dl class="q">' + "".join(f'<div><dt>{gaps(v["q"])}</dt><dd>{gaps(v["a"])}</dd></div>' for v in p["questions"]) + "</dl>" if p.get("questions") else "") + (f'<p class="pz{" lg" if len(pz) > 14 else ""}">{gaps(pz)}</p>' if pz else "") + pic(p.get("picture"), "ph1")
                      + (f'<span class="bt">{gaps(p["button"])}</span>' if p.get("button") else "") + (f'<p class="sm">{gaps(p["small"])}</p>' if p.get("small") else "") + "</div>")
            full = "\n\n\n".join([head + ("\n\n" + x["body"] if x.get("body") else "")] + [part_text(p) for p in x.get("parts") or []])
            cop = [("a", w["whole"])] + ([("", w["orpart"])] + cop if len(cop) > 1 and not many else [])
            body = f'{bar}<div class="wp" {raw("a", full)}>{h}<div class="fold" aria-hidden="true"><span>{w["fold"]}</span></div></div>'
        elif k in ("email", "letter"):
            subj = x.get("subject") or x.get("headline") or ""
            cop = ([("s", W2["subject"] if k == "email" else W2["head"])] if subj else []) + ([("v", W2["copy"] + " " + W2["preview"].lower())] if x.get("preview") and k == "email" else []) + [("b", W2["message"] if subj else W2["copy"])]
            if k == "email" and not many:
                first = f'<p class="cap">{w["inbox"]}</p><div class="inb" style="{E(wear_)}">{face or "<i></i>"}<div><b>{E(who)}</b><b>{E(subj)}</b><span {raw("v", x.get("preview") or "")}>{E(x.get("preview") or "")}</span></div></div>'
            body = bar + f'<div class="lt{" pp1" if k == "letter" else ""}">' + (f'<strong class="sj" {raw("s", subj)}>{gaps(subj)}</strong>' if subj else "") + (f'<div class="fr">{face}<div><b>{E(who)}</b>' + (f'<span {raw("v", x["preview"])}>{gaps(x["preview"])}</span>' if x.get("preview") and many else "") + "</div></div>" if who and k == "email" else "") + f'<p class="raw" {raw("b", x["body"])}>{gaps(x["body"])}</p>' + (f'<span class="bt">{gaps(x["button"])}</span>' if x.get("button") else "") + "</div>"
        elif k == "text":
            cop = [("b", W2["copy"])]
            body = bar + f'<div class="tx2">' + (f'<div class="wh2">{E(who)}</div>' if who else "") + f'<p class="raw" {raw("b", x["body"])}>{gaps(x["body"])}</p></div>'
        else:
            cop = [("b", W2["message"] if x.get("headline") else W2["copy"])] + ([("h", W2["head"])] if x.get("headline") else [])
            foot = '<div class="adb">' + (f'<strong {raw("h", x["headline"])}>{gaps(x["headline"])}</strong>' if x.get("headline") else "<span></span>") + (f'<u>{gaps(x["button"])}</u>' if x.get("button") else "") + "</div>" if x.get("headline") or x.get("button") else ""
            body = bar + '<div class="po2">' + (f'<div class="fr">{face}<div>{E(who)}' + (f'<small>{E(W2["sponsored"])}</small>' if k == "ad" else "") + "</div></div>" if who else "") + f'<p class="raw" {raw("b", x["body"])}>{gaps(x["body"])}</p>{pic(x.get("picture"), "pic")}{foot}</div>'
        nm = x.get("name") or ""
        btn = "".join(f"<span>{lab}</span>" if not key else f'<button type="button" class="btn" data-copy="{q}{key}" aria-label="{E(W2["copy"])}: {E((nm + ", " if nm else "") + lab)}" hidden>{E(lab if len(lab) < 34 else lab[:32].rsplit(" ", 1)[0] + "...")}</button>' for key, lab in cop)
        sw = f'<div class="sw2 noprint" id="z{i}" role="group" hidden><button type="button" class="btn" aria-pressed="true" data-w="">{w["oncomp"]}</button><button type="button" class="btn" aria-pressed="false" data-w="ph">{w["onphone"]}</button></div>' if b.get("try") else ""
        lead = f'<div class="top2">' + (f"<h3>{E(nm)}</h3>" if nm else "") + (f'<p class="wh">{E(x["when"])}</p>' if x.get("when") else "") + "</div>" if many else f'<p class="cap">{E(nm or (w["opened"] if k == "email" else ""))}{" &middot; " + E(x["when"]) if x.get("when") else ""}</p>' if nm or x.get("when") or k == "email" else ""
        tools = f'<div class="bs noprint">{btn}</div><p class="said" role="status"></p>'
        if not many and k != "page":                 # one piece: the piece, and beside it what you do with it
            out.append(f'<article class="pc pvc side">{first}{lead}<div class="pvf" id="f{q}" style="{E(wear_)}">{body}</div><div class="act">{tools}</div></article>')
            continue
        out.append(f'<article class="pc pvc">{lead}{sw}{tools if not many else ""}<div class="pvf" id="f{q}" style="{E(wear_)}">{body}</div>' + (f'<div style="margin-top:14px">{tools}</div>' if many else "") + "</article>")
    js = """{const g=document.getElementById('z%s'),f=document.getElementById('f%s0'),B=[...g.children];g.hidden=innerWidth<701;B.forEach(b=>b.onclick=()=>{B.forEach(x=>x.setAttribute('aria-pressed',x===b));f.classList.toggle('ph',!!b.dataset.w)})}
""" % (i, i) if b.get("try") else ""
    key = " ".join(x for x in ((w["gap1"] if left == 1 else w["gapn"].format(left)) if left else "", w["nokit"] if plain and any(x["kind"] in ("page", "letter") for x in b["screens"]) else "") if x)
    return "".join(out) + "</div>", key, js


def all_words(v):
    """Every word a screen shows, wherever it sits."""
    if isinstance(v, str):
        yield v
    elif isinstance(v, (list, tuple)):
        for x in v:
            yield from all_words(x)
    elif isinstance(v, dict):
        for k, x in v.items():
            if k not in ("kind", "state", "live", "name", "when", "from"):
                yield from all_words(x)
            elif k == "name" and "what" in v:
                yield from all_words(x)


@draws("campaigns", """
.cg{--x:34%;overflow-wrap:anywhere;list-style:none;margin:0;padding:22px 0 0;position:relative}.cg .in0,.cg .go{position:relative;padding:0 0 26px calc(var(--x) + 30px);min-height:44px;font-family:var(--fh);font-size:20px;font-weight:650;letter-spacing:-.018em}.cg .in0:after,.cg .go:after{content:"";box-sizing:border-box;position:absolute;left:calc(var(--x) - 11px);top:0;width:24px;height:24px;border-radius:50%;background:var(--bg2);border:5px solid var(--mint)}.cg .go{padding-bottom:4px;font-size:clamp(24px,3vw,34px)}.cg .go:after{background:var(--mint);width:32px;height:32px;left:calc(var(--x) - 15px);box-shadow:0 0 44px color-mix(in srgb,var(--mint) var(--gl),transparent)}
.cg .in0:before,.cg .cp:before{content:"";position:absolute;left:calc(var(--x) - 1.5px);top:4px;bottom:-4px;width:5px;background:var(--mint)}.cg .cp{--c:var(--gold);position:relative;display:grid;grid-template-columns:var(--x) minmax(0,1fr);padding-bottom:40px}.cg .live{--c:var(--cyan)}.cg .verified,.cg .built{--c:var(--c2)}
.cg .sw1{padding-right:44px;overflow-wrap:break-word}.cg .sw1 b{display:block;font-family:var(--fh);font-size:clamp(21px,2.1vw,26px);font-weight:670;letter-spacing:-.025em;line-height:1.15}.cg .sw1 span{display:block;color:var(--ink2);font-size:15.5px;margin-top:6px}.cg .sw1 em{display:block;font-style:normal;font-weight:620;color:var(--c);font-size:15px;margin-top:8px}.cg .dm{position:absolute;left:calc(var(--x) - 11px);top:4px;width:24px;height:24px;background:var(--bg2);border:5px solid var(--mint);transform:rotate(45deg);z-index:1}
.cg .bn{position:relative;padding-left:62px}.cg .bn:before{content:"";position:absolute;left:4px;top:15px;width:50px;height:62px;border:4px dashed var(--c);border-width:4px 0 0 0;border-top-right-radius:0}.cg .live .bn:before,.cg .verified .bn:before,.cg .built .bn:before{border-style:solid}.cg .nn{position:absolute;left:20px;top:-10px;color:var(--c);font-weight:650;font-size:15px}.cg .yy{position:absolute;left:calc(var(--x) + 14px);bottom:10px;color:var(--mint);font-weight:650;font-size:15px}
.cg .bl{margin:0 0 12px;color:var(--ink);font-size:18px;line-height:1.4;max-width:44em;overflow-wrap:break-word}.cg .bl small{display:block;color:var(--mute);font-size:14.5px}.cg .ms{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(106px,1fr));gap:14px 0}.cg .ms li{position:relative;padding:30px 14px 0 0;font-size:15px;line-height:1.32;color:var(--ink);overflow-wrap:break-word}.cg .ms li:before{content:"";position:absolute;left:0;right:0;top:9px;border-top:4px dashed var(--c)}.cg .live .ms li:before,.cg .verified .ms li:before,.cg .built .ms li:before{border-top-style:solid}.cg .ms li:last-child:before{right:auto;width:0}
.cg .ms i{position:absolute;left:0;top:0;width:22px;height:22px;border-radius:50%;background:var(--bg2);border:5px solid var(--c)}.cg .live .ms i{background:var(--c);box-shadow:0 0 22px color-mix(in srgb,var(--c) var(--gl),transparent)}.cg .ms .text i{border-radius:6px}.cg .ms .call i,.cg .ms .task i{border-radius:50% 50% 50% 4px}.cg .ms span{display:block;color:var(--ink2);font-size:14px}.cg .ms small{display:block;color:var(--mute);font-size:14px}.cg .ms .zz{color:var(--ink2)}.cg .ms .zz i{border-color:var(--mute);background:var(--bg2);box-shadow:none;border-radius:4px}.cg .tg{color:var(--mute);font-size:14.5px;margin:12px 0 0;overflow-wrap:anywhere}.cg code{font:500 14px/1.4 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;color:var(--ink2)}
@media screen and (max-width:700px){.cg{--x:14px}.cg .cp{display:block;padding:0 0 34px 38px}.cg .in0,.cg .go{padding-left:38px}.cg .in0:before,.cg .cp:before{left:11px}.cg .dm,.cg .in0:after{left:2px;width:22px;height:22px}.cg .go:after{left:0;width:26px;height:26px}.cg .sw1{padding:0 0 14px}.cg .bn{padding:0 0 0 0}.cg .bn:before{display:none}.cg .nn{position:static;display:block;margin-bottom:4px}.cg .yy{left:38px;bottom:6px}.cg .ms{grid-template-columns:minmax(0,1fr);gap:0}.cg .ms li{padding:0 0 16px 36px;font-size:16px}.cg .ms li:before{left:9px;right:auto;top:4px;bottom:-4px;border-top:0;border-left:4px dashed var(--c)}.cg .live .ms li:before,.cg .verified .ms li:before,.cg .built .ms li:before{border-left-style:solid}.cg .ms li:last-child:before{display:none}.cg .cp{padding-bottom:44px}}
@media print{.cg{padding-top:5px}.cg .in0,.cg .go{font-size:9.6pt;padding-bottom:8px;min-height:18px}.cg .in0:after,.cg .go:after,.cg .dm{width:11px;height:11px;border-width:2.5px;left:calc(var(--x) - 5px);top:2px}.cg .in0:before,.cg .cp:before{width:2px;left:calc(var(--x) - .5px)}.cg .cp{padding-bottom:12px;break-inside:avoid}.cg .sw1{padding-right:18px}.cg .sw1 b{font-size:10.6pt}.cg .sw1 span,.cg .sw1 em{font-size:8pt;margin-top:1px}.cg .bn{padding-left:30px}.cg .bn:before{top:6px;width:24px;border-width:2px 0 0}.cg .nn{left:8px;top:-7px;font-size:7.6pt}.cg .yy{font-size:7.6pt;bottom:1px;left:calc(var(--x) + 6px)}.cg .bl{font-size:8.8pt;margin-bottom:4px}.cg .bl small,.cg .tg,.cg code{font-size:7.4pt;margin-top:2px}.cg .ms{grid-template-columns:repeat(auto-fill,minmax(76px,1fr));gap:4px 0}.cg .ms li{padding:13px 6px 0 0;font-size:7.8pt}.cg .ms li:before{top:4px;border-top-width:2px}.cg .ms i{width:10px;height:10px;border-width:2.4px}.cg .ms span,.cg .ms small{font-size:7.2pt}}
""")
def campaigns(b, lang, today, i):
    w, o = SAY[lang], [f'<ol class="cg"><li class="in0">{E(b.get("start") or SAY[lang]["from0"])}</li>']
    for x in b["campaigns"]:
        ms = x.get("messages") or []
        li = "".join(f'<li class="{m["kind"]}"><i></i><span>{w["dayn"].format(num(m["day"])) + ", " if m.get("day") is not None else ""}{(w["calls"] if m["kind"] == "call" else w[m["kind"]]).lower() if m.get("day") is not None else w["calls"] if m["kind"] == "call" else w[m["kind"]]}</span>{E(m["name"])}' + (f'<small>{E(m["note"])}</small>' if m.get("note") else "") + "</li>" for m in ms)
        li += f'<li class="zz"><i></i><span>{w["ends2"]}</span>{E(x["no"])}</li>' if x.get("no") else ""
        tg = " &middot; ".join(f"{w[k]} <code>{E(x[v])}</code>" for k, v in (("tagin", "in"), ("tagout", "out")) if x.get(v))
        o.append(f'<li class="cp {x["status"]}"><i class="dm"></i><div class="sw1"><b>{E(x["point"])}</b><span>{E(x["name"])}</span><em>{w[x["status"]]}</em></div><div class="bn"><span class="nn">{w["nol"]}</span>' + (f'<p class="bl"><small>{w["bel"]}</small>{E(x["belief"])}</p>' if x.get("belief") else "") + (f'<ol class="ms">{li}</ol>' if li else "") + (f'<p class="tg">{tg}</p>' if tg else "") + f'</div><span class="yy">{w["yesl"]}</span></li>')
    return "".join(o) + (f'<li class="go">{E(b["goal"])}</li>' if b.get("goal") else "") + "</ol>", w["camp"], ""


@draws("call", """
.hero:has(.ca){overflow:clip}.ca{padding-top:20px;overflow-wrap:anywhere}.ca .rail{display:flex;gap:6px;padding:10px 0 12px}.oncall .ca .rail{position:sticky;top:0;z-index:3;background:var(--bg2)}.ca .rail button{flex:1 1 0;min-width:0;min-height:58px;font:600 15px/1.2 var(--fb);color:var(--ink2);background:none;border:0;border-top:5px solid color-mix(in srgb,var(--mute) 40%,transparent);text-align:left;padding:9px 6px 6px 0;cursor:pointer;overflow-wrap:anywhere;overflow:hidden;hyphens:auto}.ca .rail button.was{border-color:color-mix(in srgb,var(--cyan) 55%,transparent)}.ca .rail button[aria-current]{color:var(--ink);border-color:var(--cyan);box-shadow:0 -16px 30px -16px color-mix(in srgb,var(--cyan) var(--gl),transparent)}
.ca .two{display:grid;grid-template-columns:minmax(0,1.75fr) minmax(0,1fr);gap:0 clamp(28px,4.5vw,64px);align-items:start;margin-top:10px}.ca .stg{padding:0 0 34px}.ca .stg h3{font-size:clamp(28px,3.6vw,42px);letter-spacing:-.033em;font-weight:690;margin:0 0 4px;line-height:1.1}.ca .gl1{color:var(--ink2);margin:0 0 22px;max-width:52ch}.ca .gl1 em{font-style:normal;color:var(--gold);font-weight:600}
.ca .ln1{margin:0 0 18px;overflow-wrap:break-word}.ca .y{font-size:clamp(22px,2.5vw,30px);line-height:1.34;letter-spacing:-.018em;color:var(--ink);font-weight:540;text-wrap:pretty}.ca .t1{color:var(--ink2);border-left:3px solid var(--line);padding-left:18px;font-size:18px}.ca .t1 b{display:block;font-size:14.5px;color:var(--mute);font-weight:500}.ca .n1{color:var(--gold);font-size:16.5px;padding-left:21px;position:relative}.ca .n1:before{content:"";position:absolute;left:0;top:.5em;width:9px;height:9px;border-radius:50%;background:var(--gold)}
.ca .nav{display:flex;gap:12px;padding:4px 0 26px}.ca .nav .btn{min-height:54px;padding:0 28px;font-size:17px}.ca .nav .fwd{background:var(--fill);color:var(--onfill);border-color:var(--fill)}.ca aside{position:sticky;top:98px;max-height:calc(100vh - 110px);overflow:auto;padding-bottom:20px}.ca aside h3{font-size:24px;letter-spacing:-.025em;margin:6px 0 10px;color:var(--gold)}.ca aside .qa summary{padding:15px 40px 15px 0;font-size:18px}.ca aside .qa div{padding:0 8px 18px 0}.ca aside .qa div .say{font-size:20px;line-height:1.4}.ca .go1{margin:4px 0 14px}.ca .go1 .btn{min-height:54px;font-size:17px;padding:0 28px;background:var(--fill);color:var(--onfill);border-color:var(--fill)}
.oncall .top,.oncall .rough,.oncall .answer,.oncall main,.oncall .key,.oncall .hero .figs{display:none}.oncall .hero{min-height:100vh;background:var(--bg2)}
@media screen and (max-width:900px){.ca .two{grid-template-columns:minmax(0,1fr)}.ca aside{position:static;max-height:none;border-top:1px solid var(--line);padding-top:12px}.ca .rail{overflow-x:auto;gap:5px}.ca .rail button{flex:1 0 38px;font-size:0;min-height:46px;padding:9px 0;text-align:center}.ca .rail button:before{content:attr(data-n);font-size:17px}.ca .rail button[aria-current]{font-size:0}}
@media print{.ca{padding-top:4px}.ca .rail,.ca .nav,.ca .go1{display:none!important}.ca .two{grid-template-columns:minmax(0,1.9fr) minmax(0,1fr);gap:0 20px;margin:0}.ca .stg,.ca .stg[hidden]{display:block!important;padding-bottom:7px}.ca .stg h3{font-size:11.5pt}.ca .gl1{font-size:8pt;margin-bottom:4px}.ca .ln1{margin-bottom:4px;break-inside:avoid}.ca .y{font-size:10.2pt;line-height:1.3}.ca .t1{font-size:8.4pt;padding-left:8px}.ca .t1 b{font-size:7.4pt}.ca .n1{font-size:8pt;padding-left:11px}.ca .n1:before{width:4px;height:4px}.ca aside{position:static;max-height:none;overflow:visible}.ca aside h3{font-size:11pt;margin:0 0 2px}.ca aside .qa summary{font-size:8.8pt;padding:3px 0 1px}.ca aside .qa div .say{font-size:8.6pt}}
@media print{.hero:has(.ca){""" + ";".join(f"{k}:{v}" for k, v in PAPER.items()) + """}}
""")
def call(b, lang, today, i):
    w, st, them = SAY[lang], b["stages"], b.get("them") or WORDS[lang]["them"]
    n = len(st)
    o = [f'<div class="ca" id="c{i}"><div class="go1 noprint" hidden><button type="button" class="btn">{w["startc"]}</button></div><nav class="rail noprint" hidden>' + "".join(f'<button type="button" data-n="{k + 1}" aria-label="{E(w["stagen"].format(k + 1, n))}: {E(x["name"])}">{E(x["name"])}</button>' for k, x in enumerate(st)) + '</nav><div class="two"><div>']
    for x in st:
        o.append(f'<section class="stg" tabindex="-1"><h3>{E(x["name"])}</h3>' + (f'<p class="gl1">{E(x.get("goal"))}' + (f' <em>{E(x["tone"])}</em>' if x.get("tone") else "") + "</p>" if x.get("goal") or x.get("tone") else ""))
        o += [f'<p class="ln1 y">{gaps(q["you"])}</p>' if q.get("you") else f'<p class="ln1 t1"><b>{E(them)}</b>{gaps(q["them"])}</p>' if q.get("them") else f'<p class="ln1 n1">{gaps(q["note"])}</p>' for q in x["lines"]]
        o.append("</section>")
    o.append(f'<div class="nav noprint" hidden><button type="button" class="btn bak">{w["backc"]}</button><button type="button" class="btn fwd">{w["nextc"]}</button></div></div>')
    if b.get("objections"):
        o.append(f'<aside><h3>{w["ifsay"]}</h3>{answers(b["objections"])}</aside>')
    js = """{const c=document.getElementById('c%s'),S=[...c.querySelectorAll('.stg')],R=[...c.querySelectorAll('.rail button')],q=s=>c.querySelector(s);let at=0;
const go=(n,move)=>{at=Math.max(0,Math.min(S.length-1,n));S.forEach((s,k)=>s.hidden=k!==at);R.forEach((r,k)=>{k===at?r.setAttribute('aria-current','step'):r.removeAttribute('aria-current');r.className=k<at?'was':''});q('.bak').disabled=at<1;q('.fwd').hidden=at===S.length-1;if(move){S[at].focus({preventScroll:true});const y=c.getBoundingClientRect().top+scrollY;if(scrollY>y)scrollTo(0,y)}};
['.rail','.nav','.go1'].forEach(s=>q(s).hidden=false);R.forEach((r,k)=>r.onclick=()=>go(k,1));q('.bak').onclick=()=>go(at-1,1);q('.fwd').onclick=()=>go(at+1,1);
const b=q('.go1 button');b.onclick=()=>{const on=document.body.classList.toggle('oncall');b.textContent=on?%s:%s;scrollTo(0,0)};
addEventListener('keydown',e=>{if(/^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)||e.metaKey||e.ctrlKey||e.altKey)return;if(e.key==='ArrowRight'){e.preventDefault();go(at+1,1)}if(e.key==='ArrowLeft'){e.preventDefault();go(at-1,1)}});go(0)}
""" % (i, script_json(w["endc"]), script_json(w["startc"]))
    return "".join(o) + "</div></div>", w["keysc"], js


@draws("proof", """
.pf{list-style:none;margin:0;padding:0}.pfh,.pf li{display:grid;grid-template-columns:minmax(0,1fr) repeat(6,76px);gap:4px 6px}.pfh{padding:26px 0 10px;color:var(--ink2);font-size:15px;text-align:center}.pf li{--c:var(--mint);padding:22px 0 24px;border-top:1px solid var(--line);align-items:center;position:relative}.pf .anonymous{--c:var(--cyan)}.pf .pending,.pf .noanswer{--c:var(--gold)}.pf .declined,.pf .withdrawn{--c:var(--red)}
.pf .st2{padding-right:28px;overflow-wrap:break-word}.pf .pm{display:inline-block;color:var(--c);font-weight:650;font-size:16px;border-left:5px solid var(--c);padding-left:11px;line-height:1.25}.pf .st2 b{display:block;font-family:var(--fh);font-size:clamp(21px,2.3vw,28px);font-weight:670;letter-spacing:-.026em;line-height:1.15;margin:7px 0 4px}.pf .st2 p{margin:4px 0 0;color:var(--ink2);line-height:1.42}.pf .st2 .wd{color:var(--ink);font-size:18.5px}.pf .st2 .ft1{font-size:15px;color:var(--mute)}.pf .st2 .ft1 strong{color:var(--ink2);font-weight:600}.pf .st2 .ms1{color:var(--gold);font-size:15px;font-weight:600}
.pf .lg1{justify-self:center;text-align:center;font-size:0}.pf .lg1 i{display:block;width:44px;height:44px;border-radius:50%;margin:0 auto;border:2px solid color-mix(in srgb,var(--mute) 45%,transparent)}.pf .on i{border:0;background:radial-gradient(circle at 50% 42%,#fff,color-mix(in srgb,var(--c) 75%,#fff) 26%,var(--c) 62%);box-shadow:0 0 34px 2px color-mix(in srgb,var(--c) var(--gl),transparent)}.pf .ask i{border:2.5px dashed var(--gold)}.pf .stop{grid-column:2/-1;height:4px;border-radius:9px;background:repeating-linear-gradient(90deg,var(--c) 0 14px,transparent 14px 24px);opacity:.75}
@media screen and (max-width:900px){.pfh{display:none}.pf li{grid-template-columns:repeat(6,minmax(0,1fr));gap:16px 4px}.pf .st2,.pf .stop{grid-column:1/-1}.pf .st2{padding:0}.pf .lg1{font-size:13px;color:var(--ink2);line-height:1.3}.pf .lg1 i{width:36px;height:36px;margin-bottom:5px}.pf .stop{order:-1}}
@media print{.pfh{display:grid;padding:4px 0 2px;font-size:7.8pt;grid-template-columns:minmax(0,1fr) repeat(6,.52in)}.pf li{grid-template-columns:minmax(0,1fr) repeat(6,.52in);padding:6px 0;break-inside:avoid;gap:2px 0}.pf .st2,.pf .stop{grid-column:auto}.pf .stop{grid-column:2/-1;order:0;height:2px}.pf .lg1{font-size:0}.pf .lg1 i{width:16px;height:16px;margin:0 auto;border-width:1px}.pf .pm{font-size:8pt;border-left-width:2.5px;padding-left:6px}.pf .st2 b{font-size:11pt;margin:1px 0 0}.pf .st2 p,.pf .st2 .wd{font-size:8.4pt;margin:0}.pf .st2 .ft1,.pf .st2 .ms1{font-size:7.6pt}}
""")
def proof(b, lang, today, i):
    w = SAY[lang]
    lq, rq = ("“", "”") if lang == "en" else ("«", "»")
    order = {k: n for n, k in enumerate(("named", "anonymous", "pending", "no answer", "declined", "withdrawn"))}
    o = ['<div class="pfh" aria-hidden="true"><span></span>' + "".join(f"<span>{w[p]}</span>" for p in PLACES) + '</div><ol class="pf">']
    for x in sorted(b["stories"], key=lambda x: order[x["permission"]]):
        k, ok, never = x["permission"], x["permission"] in ("named", "anonymous"), x["permission"] in ("declined", "withdrawn")
        cls = k.replace(" ", "")
        t = f'<div class="st2"><span class="pm">{w[cls]}</span><b>{E(x["who"])}</b>'
        if x.get("words") and not never:                 # words nobody may use are not put where they can be copied
            t += f'<p class="wd">{lq}{E(x["words"])}{rq}</p>'
        if x.get("result") and not never:
            t += f'<p>{E(x["result"])}</p>' + (f'<p class="ft1"><strong>{w["typical"]}:</strong> {E(x["typical"])}</p>' if x.get("typical") else f'<p class="ms1">{w["typ0"]}</p>' if ok and re.search(r"\d", x["result"]) else "")
        if x.get("disclose") and not never:
            t += f'<p class="ft1"><strong>{w["disc"]}:</strong> {E(x["disclose"])}</p>'
        foot = [f'<strong>{w["placed"]}:</strong> {E(x["placed"])}' if x.get("placed") else w["norep"] if ok else "", E(x.get("source") or ""), E(x.get("id") or "")]
        t += f'<p class="ft1">{" &middot; ".join(f for f in foot if f)}</p></div>' if any(foot) else "</div>"
        got = x.get("places") or []
        cells = '<i class="stop"></i>' if never else "".join(f'<span class="lg1{" on" if ok and p in got else " ask" if not ok and p in got else ""}"><i></i>{w[p]}<span class="vh">: {w["okuse"] if ok and p in got else w["nouse"]}</span></span>' for p in PLACES)
        o.append(f'<li class="{cls}">{t}{cells}</li>')
    return "".join(o) + "</ol>", w["proofk"], ""


@draws("compass", """
.cs{padding:6px 0 0;overflow-wrap:break-word}.cs .to1{text-align:center;font-family:var(--fh);font-size:clamp(24px,3.4vw,42px);line-height:1.14;letter-spacing:-.03em;font-weight:680;max-width:20em;margin:20px auto 0;text-wrap:balance}.cs .mid{display:grid;grid-template-columns:minmax(0,1fr) minmax(280px,440px) minmax(0,1fr);gap:0 clamp(16px,2.6vw,38px);align-items:end}.cs svg{display:block;width:100%;height:auto;overflow:visible}
.cs h3{font-size:clamp(22px,2.4vw,29px);letter-spacing:-.028em;margin:0 0 6px}.cs .dn{text-align:right}.cs .dn h3{color:var(--red)}.cs .lt1 h3{color:var(--mint)}.cs ul{list-style:none;margin:0;padding:0}.cs .mid{padding-bottom:10px}.cs .mid li{padding:9px 0;border-top:1px solid var(--line);font-size:17px;line-height:1.35;color:var(--ink)}.cs .dn li{color:var(--ink2)}
.cs .sm1{font-family:var(--fh);font-size:clamp(20px,2.3vw,28px);line-height:1.38;letter-spacing:-.02em;font-weight:520;max-width:36em;margin:34px 0 26px;text-wrap:pretty}.cs .vl{display:flex;flex-wrap:wrap;gap:4px 34px;border-top:1px solid var(--line);padding:18px 0 20px;align-items:baseline}.cs .vl span{color:var(--mute);font-size:15px;flex-basis:100%}.cs .vl b{font-family:var(--fh);font-size:clamp(21px,2.4vw,30px);letter-spacing:-.028em;font-weight:660}
@media screen and (max-width:700px){.cs .mid{grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0 22px;align-items:start}.cs .mid svg{grid-column:1/-1;grid-row:1;max-width:330px;margin:0 auto}.cs .dn{text-align:left}.cs .mid li{font-size:16px}}
@media print{.cs .to1{font-size:14pt;margin-top:5px}.cs .mid{grid-template-columns:minmax(0,1fr) 2.1in minmax(0,1fr);gap:0 14px}.cs h3{font-size:11pt;margin:0}.cs .mid li{font-size:8.6pt;padding:2.5px 0}.cs .sm1{font-size:11pt;margin:7px 0 6px;max-width:none}.cs .vl{padding:5px 0;gap:0 16px}.cs .vl span{font-size:7.6pt}.cs .vl b{font-size:10.6pt}}
""")
def compass(b, lang, today, i):
    w = SAY[lang]
    P = lambda r, a: (220 + r * math.sin(math.radians(a)), 220 - r * math.cos(math.radians(a)))
    arc = lambda r, a, z: "M{:.1f} {:.1f}A{r} {r} 0 {big} 1 {:.1f} {:.1f}".format(*P(r, a), *P(r, z), r=r, big=int(z - a > 180))
    wedge = lambda r, a, z: f"M220 220L{P(r, a)[0]:.1f} {P(r, a)[1]:.1f}A{r} {r} 0 0 1 {P(r, z)[0]:.1f} {P(r, z)[1]:.1f}Z"
    tick = "".join(f'<path d="M{P(196, a)[0]:.1f} {P(196, a)[1]:.1f}L{P(178 if a % 45 else 164, a)[0]:.1f} {P(178 if a % 45 else 164, a)[1]:.1f}" style="stroke:var(--{"ink" if a % 90 == 0 else "mute"})" stroke-width="{3 if a % 45 == 0 else 1.4}"/>' for a in range(0, 360, 9 if True else 15) if a % 9 == 0) + "".join(f'<path d="M{P(196, a)[0]:.1f} {P(196, a)[1]:.1f}L{P(164, a)[0]:.1f} {P(164, a)[1]:.1f}" style="stroke:var(--ink2)" stroke-width="3"/>' for a in (45, 135, 225, 315))
    dial = (f'<svg viewBox="0 0 440 440" aria-hidden="true"><defs><linearGradient id="b{i}" gradientUnits="userSpaceOnUse" x1="0" y1="220" x2="0" y2="-20"><stop style="stop-color:var(--fill)" stop-opacity=".95"/><stop offset="1" style="stop-color:var(--fill)" stop-opacity="0"/></linearGradient>'
            f'<radialGradient id="d{i}" gradientUnits="userSpaceOnUse" cx="220" cy="220" r="196"><stop style="stop-color:var(--red)" stop-opacity="0"/><stop offset="1" style="stop-color:var(--red)" stop-opacity=".5"/></radialGradient><radialGradient id="e{i}" gradientUnits="userSpaceOnUse" cx="220" cy="220" r="196"><stop style="stop-color:var(--mint)" stop-opacity="0"/><stop offset="1" style="stop-color:var(--mint)" stop-opacity=".5"/></radialGradient></defs>'
            f'<circle cx="220" cy="220" r="196" style="fill:color-mix(in srgb,var(--glass) 60%,transparent);stroke:color-mix(in srgb,var(--mute) 60%,transparent)" stroke-width="2"/><path d="{wedge(196, 205, 295)}" fill="url(#d{i})"/><path d="{wedge(196, 65, 155)}" fill="url(#e{i})"/>{tick}'
            f'<path d="{arc(204, 206, 294)}" style="stroke:var(--red);fill:none" stroke-width="7" stroke-linecap="round"/><path d="{arc(204, 66, 154)}" style="stroke:var(--mint);fill:none" stroke-width="7" stroke-linecap="round"/>'
            f'<path d="M220 220L128 -20H312Z" fill="url(#b{i})"/><path d="M220 38L246 220H194Z" style="fill:var(--hi)"/><path d="M220 38L220 220H194Z" style="fill:var(--fill)"/><path d="M220 402L246 220H194Z" style="fill:color-mix(in srgb,var(--mute) 70%,var(--bg2))"/><circle cx="220" cy="220" r="15" style="fill:var(--bg2);stroke:var(--hi)" stroke-width="5"/></svg>')
    ul = lambda xs: "<ul>" + "".join(f"<li>{E(x)}</li>" for x in xs) + "</ul>"
    return (f'<div class="cs"><p class="to1">{E(b["toward"])}</p><div class="mid"><div class="dn"><h3>{w["drain"]}</h3>{ul(b["drain"])}</div>{dial}<div class="lt1"><h3>{w["spark"]}</h3>{ul(b["spark"])}</div></div><p class="sm1">{E(b["statement"])}</p><div class="vl"><span>{w["values"]}</span>{"".join(f"<b>{E(x)}</b>" for x in b["values"])}</div>'
            + (f'<h3>{w["genius"]}</h3><p class="sm1" style="margin:0 0 22px">{E(b["genius"])}</p>' if b.get("genius") else "") + (f'<h3>{w["blind"]}</h3>{ul(b["blind"])}' if b.get("blind") else "") + "</div>"), w["compassk"], ""


@draws("circle", """
.cc{position:relative;display:grid;grid-template-columns:repeat(var(--k),minmax(0,1fr));gap:0;padding:44px 0 34px;isolation:isolate}.cc>svg{position:absolute;z-index:-1;left:calc(50% - 50vw);top:0;width:100vw;height:100%;-webkit-mask:linear-gradient(transparent,#000 14% 86%,transparent);mask:linear-gradient(transparent,#000 14% 86%,transparent)}.cc .rn{padding:0 18px 0 30px;overflow-wrap:break-word;position:relative}.cc .rn:first-of-type{padding-left:0}.cc h3{margin:0;font-size:clamp(20px,2.1vw,26px);letter-spacing:-.026em;line-height:1.15}.cc .ct1{font-family:var(--fh);font-size:clamp(40px,5vw,66px);font-weight:690;letter-spacing:-.05em;line-height:1;margin:0 0 6px;display:block}.cc .sy1{color:var(--ink2);margin:6px 0 0;font-size:15.5px;line-height:1.4}
.cc ul{list-style:none;margin:16px 0 0;padding:0}.cc li{padding:8px 0 8px 22px;position:relative;line-height:1.3;color:var(--ink);font-weight:560}.cc li small{display:block;font-weight:400;color:var(--ink2);font-size:14.5px}.cc li:before{content:"";position:absolute;left:0;top:.86em;width:11px;height:11px;border-radius:50%;background:var(--fill);opacity:calc(1 - var(--t) * .55);box-shadow:0 0 18px 1px color-mix(in srgb,var(--fill) var(--gl),transparent)}.cc li.dn1{color:var(--ink2);font-weight:450}.cc li.dn1:before{background:none;border:2.5px solid var(--mint);box-shadow:none;opacity:1}.cc .no1{color:var(--mute);font-size:15px;margin:14px 0 0}
@media screen and (max-width:700px){.cc{grid-template-columns:minmax(0,1fr);padding-top:14px}.cc>svg{display:none!important}.cc .rn,.cc .rn:first-of-type{padding:16px 0 18px 18px;border-left:5px solid color-mix(in srgb,var(--fill) calc(100% - var(--t) * 75%),var(--bg2));background:linear-gradient(90deg,color-mix(in srgb,var(--fill) calc(20% - var(--t) * 16%),transparent),transparent 75%)}.cc .ct1{font-size:36px;float:right;margin-left:12px}}
@media print{.cc{padding:7px 0 4px}.cc>svg{left:0;width:100%}.cc .rn{padding:0 8px 0 12px}.cc h3{font-size:10pt}.cc .ct1{font-size:17pt;margin:0}.cc .sy1{font-size:7.8pt;margin:1px 0 0}.cc ul{margin-top:4px}.cc li{font-size:8.4pt;padding:2px 0 2px 10px}.cc li small{font-size:7.4pt}.cc li:before{width:5px;height:5px;box-shadow:none}}
""")
def circle(b, lang, today, i):
    w, rs = SAY[lang], b["rings"]
    k = len(rs)
    gut = 100 * (1 - 1024 / 1200) / 2           # where the words start, as a share of the whole width
    edge = [gut + (100 - 2 * gut) * (n + 1) / k for n in range(k)]
    arcs = "".join(f'<path d="M{12 * x - 60:.0f} -40Q{12 * x + 44:.0f} 300 {12 * x - 60:.0f} 640L-40 640L-40 -40Z" style="fill:var(--fill)" fill-opacity="{.085 if n else .15}"/><path d="M{12 * x - 60:.0f} -40Q{12 * x + 44:.0f} 300 {12 * x - 60:.0f} 640" style="stroke:var(--fill)" stroke-opacity="{.75 - .6 * n / k:.2f}" stroke-width="2" fill="none" vector-effect="non-scaling-stroke"/>' for n, x in enumerate(edge[:-1]))
    o = [f'<div class="cc" style="--k:{k}"><svg viewBox="0 0 1200 600" preserveAspectRatio="none" aria-hidden="true">{arcs}</svg>']
    for n, x in enumerate(rs):
        ps = x.get("people") or []
        o.append(f'<section class="rn" style="--t:{n / max(1, k - 1):.2f}"><span class="ct1">{len(ps)}</span><h3>{E(x["name"])}</h3>' + (f'<p class="sy1">{E(x["say"])}</p>' if x.get("say") else "") + ("<ul>" + "".join(f'<li class="{"dn1" if p.get("done") else ""}">{E(p["name"])}{"<span class=vh>: " + w["sent"] + "</span>" if p.get("done") else ""}' + (f'<small>{E(p["note"])}</small>' if p.get("note") else "") + "</li>" for p in ps) + "</ul>" if ps else f'<p class="no1">{w["none1"]}</p>') + "</section>")
    return "".join(o) + "</div>", w["circlek"], ""


# ------------------------------------------------------------------------------------------------ the page
def work(b, lang, i):
    """The working blocks: what the owner does something with."""
    k = b["block"]
    if k == "moves":
        return moves(b["moves"])
    if k == "checklist":
        return checklist(b.get("groups") or [{"items": b["items"]}], i)
    if k == "copy":
        return pieces(b["pieces"], lang, i)
    if k == "script":
        return talk(b["lines"], lang, b.get("you") or "", b.get("them") or "")
    if k == "answers":
        return answers(b["answers"])
    if k == "table":
        return table(b["columns"], [[num(c) if isinstance(c, (int, float)) else c for c in r] for r in b["rows"]])
    return prose(b["text"], b.get("links") or ())


def picture(block, lang="en", today=None, i="p0"):
    """One picture for a script that makes its own page: {"html", "key" (the line under it), "css", "script", "control"}. Raises ValueError with the FIX lines."""
    fix = check({"tool": "x", "business": "x", "date": "2026-01-01", "headline": "x", "picture": block})[0]
    if fix:
        raise ValueError("; ".join(fix))
    out = DRAW[block["block"]](block, lang, today or date.today(), i)
    return {"html": out[0], "key": block.get("key") or out[1], "css": CSS_OF[block["block"]], "script": out[2], "control": out[3] if len(out) > 3 else ""}


def build(d, theme=None, kit=None):
    """The finished page, from a file that passed check(). kit: the builder's brand, for what customers will read inside a page for the owner."""
    lang, today = d.get("language") or "en", to_day(d["date"])
    used, js, body = [], [], []

    def draw(b, i):
        used.append(b["block"])
        if b["block"] == "preview":
            b = dict(b, _kit=theme or kit, _name=(theme or kit or {}).get("name") or d["business"])
        out = DRAW[b["block"]](b, lang, today, i)
        js.append(out[2])
        return out[0], b.get("key") or out[1], out[3] if len(out) > 3 else ""
    p = d["picture"]
    pic, key, lab = draw(p, "p0")
    if p.get("title"):
        pic = f'<h2 class="ph">{E(p["title"])}</h2>' + pic
    status = d.get("status")
    after = figs([dict(x, value=num(x["value"]) if isinstance(x["value"], (int, float)) else x["value"]) for x in d.get("figures") or []])
    tone = {"good": "ok", "warn": "warn", "bad": "bad", "calm": "calm"}[d.get("tone") or "calm"]
    top = hero(d["business"], d["tool"], when(today, lang, True), d["headline"], d.get("lede") or "", tone, status or "", pic, key, after, theme)
    if p.get("note"):
        lab += f'<p class="note">{E(p["note"])}</p>'
    for n, b in enumerate(d.get("sections") or []):
        if b["block"] in DRAW:
            h, k, more = draw(b, f"s{n + 1}")
            h += f'<p class="note">{E(k)}</p>' if k else ""
            h += more
        else:
            h = work(b, lang, f"s{n + 1}")
        body.append(f'<section class="sec {tone if b["block"] in DRAW else ""}"><h2>{E(b["title"])}</h2>' + (f'<p class="sub">{E(b["intro"])}</p>' if b.get("intro") else "") + h + (f'<p class="note">{E(b["note"])}</p>' if b.get("note") else "") + "</section>")
    css = "".join(CSS_OF[k] for k in dict.fromkeys(used)) + ".ph{margin:20px 0 0}.hero .figs{margin-top:14px}@media print{body{zoom:1.08}.ph{margin:4px 0 0}.hero .figs{margin-top:3px}}"
    title = f'{d["business"]}' if theme else f'{d["tool"]}: {d["business"]}'
    return page(title, f'{top}<main class="in">{lab}{"".join(body)}{footer(d.get("foot") or "", lang, theme)}</main>', lang, "".join(js), css, theme)


def read(path_):
    try:
        return json.loads(Path(path_).read_text(encoding="utf-8-sig")), []
    except OSError:
        return None, [f"there is no file at {path_}"]
    except UnicodeDecodeError:
        return None, [f"{path_} is not saved as UTF-8 text. Save it again as UTF-8"]
    except ValueError as e:
        line = getattr(e, "lineno", 0)
        return None, [f"{path_} is not valid JSON near line {line}: {getattr(e, 'msg', e)}. Look for a missing comma, quote or bracket just before it"]


def theme_for(d, path_, given):
    """Pages for customers wear the business's own kit, or a plain neutral look. Pages for the owner keep the AI Momentum Studio look."""
    shown = d.get("for") == "customer"
    if not shown and not any(isinstance(b, dict) and b.get("block") == "preview" for b in [d.get("picture"), *(d.get("sections") or [])]):
        return None, []
    here = [Path(path_).resolve().parent, Path.cwd()]
    found = given or next((q for h in here for a in [h, *list(h.parents)[:3]] for q in [a / "Design/System/tokens.json"] if q.is_file()), None)
    t = dict(brand(found or "plain", d.get("ground") or "own", d["business"]), found=bool(found))
    return t, [f"brand: {found}" if found else "brand: no Brand Kit found, so what customers will see is plain. For the business's own look, the session to run is Brand Kit"]


def fields_of(spec, pad="  "):
    """The format in plain words, from the same table that checks it."""
    say = lambda k: {"s": "words", "n": "a number", "b": "true or false", "d": 'a date, "2026-12-31"', "v": "a number, or words", "cell": "a number, words or null"}.get(k[0]) or ("one of: " + ", ".join(k[1]) if k[0] == "one" else "")
    o = []
    for k, v in spec.items():
        need, name = "needed" if k.endswith("!") else "optional", k.rstrip("!")
        if isinstance(v, tuple) and v[0] == "l":
            sub_ = v[3]
            o.append(f"{pad}{name}: {need}, a list of {v[1]} to {v[2]}" + (", each:" if isinstance(sub_, dict) else f" of {say(sub_) if sub_[0] != 'l' else 'rows'}"))
            o += fields_of(sub_, pad + "    ") if isinstance(sub_, dict) else []
        elif isinstance(v, dict):
            o += [f"{pad}{name}: {need}, holds:"] + fields_of(v, pad + "    ")
        else:
            o.append(f"{pad}{name}: {need}, {say(v)}")
    return o


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("fields")
    q.add_argument("block", nargs="?", choices=sorted(BLOCKS))
    q = sub.add_parser("check")
    q.add_argument("file")
    q = sub.add_parser("build")
    q.add_argument("file")
    q.add_argument("out")
    q.add_argument("--brand", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "fields":
        print("\n".join([a.block] + fields_of(dict(FRAME, **BLOCKS[a.block])) if a.block else ["page"] + fields_of(PAGE) + ["  picture: needed, one of: " + ", ".join(PICTURES), "  sections: optional, a list of up to 20 blocks, each with a title: " + ", ".join(BLOCKS)]))
        return 0
    global HERE
    HERE = Path(a.file).resolve().parent
    d, fix = read(a.file)
    look, theme, kit = [], None, None
    if not fix:
        fix, look = check(d)
    said = []
    if not fix and a.cmd == "build":
        try:
            theme, said = theme_for(d, a.file, a.brand)
            kit, theme = theme, theme if d.get("for") == "customer" else None          # an owner page keeps the AI Momentum Studio look; only the preview in it wears the kit
        except ValueError as e:
            fix = [str(e)]
    for x in fix:
        print("FIX   " + x)
    for x in look:
        print("LOOK  " + x)
    if fix:
        print(f"{len(fix)} to fix. No page was made." if a.cmd == "build" else f"{len(fix)} to fix.")
        return 1
    if a.cmd == "check":
        print("Ready to build.")
        return 0
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(build(d, theme, kit), encoding="utf-8")
    tmp.replace(out)
    for x in said:
        print("NOTE  " + x)
    print(f"Page made: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
