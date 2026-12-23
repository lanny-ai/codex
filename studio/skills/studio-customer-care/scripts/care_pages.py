#!/usr/bin/env python3
"""Customer Care pages: six pages a customer can open from a text message, and one of them is for the owner alone.

  care_pages.py fields KIND [--json]     the fields of one kind, then a filled example (--json: only the example)
  care_pages.py check FILE.json          FIX lines for anything that must change, LOOK lines to read again
  care_pages.py build FILE.json OUT.html one file that stands alone, photos inside it. Refuses while a FIX remains
        [--brand Design/System/tokens.json]   the builder's Brand Kit (found by itself beside the file or above it; "plain" wears none)
        [--photos-as-they-are]                do not make big photos smaller

KIND: status     where is my job: the stage it is at, dates, a real photo per stage, what comes next
      showme     three guided photos, sent when something is broken
      steps      a picture how-to, up to nine steps
      recap      after a visit or a call: found, agreed, who does what by when
      help       a card to print and a sheet of eight stickers, with a QR code and always a phone number
      callsheet  for the owner before a hard call. Private: never sent to the customer

Photos sit beside the JSON file. Hidden data in them (where and when they were taken) is taken out. Standard library only;
nothing goes online and nothing is sent. Python 3.9 or later.
"""
import argparse, os, shutil, struct, subprocess, sys, tempfile
from datetime import date, datetime, timedelta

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

ORDER = ("status", "showme", "steps", "recap", "help", "callsheet")
STALE = 5                                          # days after which a status page says it may be out of date
HEAVY = 6_000_000                                  # bytes: more than this is slow to open on a phone

# ---- words. {a} {b} are filled in; "of" is what the builder calls the thing
SAY = {
    "en": {
        "updated": "Updated {a}", "stage": "Stage {a} of {b}", "finished": "Finished", "notyet": "Not started yet", "all": "All done",
        "d_done": "Finished {a}", "d_now": "Should be finished by {a}", "d_next": "Planned for {a}", "nodone": "Finished", "nonow": "No finish date yet", "nonext": "No date yet", "here": "Now",
        "slip_new": "We said {a}. We missed that date. The new date is {b}.", "slip_none": "We said {a}. We missed that date and do not have a new one yet.", "slip_done": "We said {a}. It was finished {b}.",
        "old": "This page is {n} days old and may be out of date.", "past": "A date on this page has passed and the page has not been updated since.", "old2": "Call or text and ask where things stand.", "old2c": "Call and ask where things stand.", "how": "How it is going",
        "nextis": "What happens next", "you": "What we need from you", "ask": "Questions? Talk to {a}.", "ask0": "Questions? Talk to us.", "call": "Call", "text": "Text", "email": "Email", "calln": "Call {a}", "textn": "Text {a}",
        "t_showme": "Show us the problem", "sub_showme": "Take these {n} and send them to us.", "nshots": "{n} photos", "nshot1": "1 photo", "nvid": " and a short video", "shot": "Photo {n}", "vid": "Video", "it": "it",
        "s_whole": ("Step back", "Stand back until you can see all of {of}."), "s_label": ("The label", "Find the sticker or plate with the model number. Get close enough to read it. No label? Skip this one."),
        "s_label_surface": ("The label on a spare", "If you have a leftover box or can, show us its label. Nothing left over? Skip this one."),
        "s_close": ("Get close", "Move in until the problem fills the screen. Tap the screen so it is sharp."), "s_area": ("Look around it", "Show what is next to it: the floor, the wall, anything wet or loose."),
        "s_video": ("A short video", "About ten seconds. Start wide, move in slowly, then hold still. Tell us what you see."),
        "dont": "Do not", "donts": ["Open it, take it apart or move it.", "Touch anything hot, wired, leaking or gas.", "Climb or lean over anything to get the picture."], "dont2": "Can't get the picture safely? Leave it and call us.",
        "send": "Then send them", "sendtext": "Text the photos", "sendmail": "Email the photos", "sendup": "Upload the photos", "sendhow": "Reply to our text and add the photos.", "mail": "Photos of the problem",
        "d_gas": ("Smell gas? Go outside now.", "Do not flip a switch, light anything or use a phone indoors. Leave the door open behind you, get well away, then call."), "d_fire": ("Smoke or fire? Get out now.", "Take everyone with you. Do not go back in for anything. Call from outside."),
        "d_electric": ("Sparks or a burning smell? Stay away from it.", "Do not touch it, the wires or any water near it. Keep children and pets out of the room, then call."), "d_water": ("Water near anything electric? Stay out of it.", "Do not step in the water or touch a plug, cord or switch near it. Then call."),
        "d_hot": ("Very hot? Keep back.", "Do not touch it, open it or pour water on it. Keep children and pets away, then call."), "emergency": "Emergency", "then": "Then call us", "nophotos": "Do not stop to take photos.", "after": "Only when you are well away from it, and only if it is safe:",
        "watch": "Watch it", "secs": "{n} seconds", "need": "Have ready", "stop": "Stop and call if", "step": "Step {n}", "stuck": "Stuck? Talk to {a}.", "stuck0": "Stuck? Talk to a person.",
        "t_visit": "Your visit on {a}", "t_call": "Our call on {a}", "soon": "What happens first", "t_agreed": "What we agreed", "r_visit": "Visit", "r_call": "Phone call", "withp": "with {a}", "found": "What we found", "agreed": "What we agreed", "we": "What we do", "yours": "What you do", "cost": "What it costs", "total": "Total", "nodate": "No date set", "wrong": "Did we get something wrong? Tell {a}.", "wrong0": "Did we get something wrong? Tell us.", "by": "by {a}",
        "t_help": "Need a hand?", "scan": "Point your phone camera here", "or": "or go to", "orcall": "Or just call", "p1": "Page 1 is the card. Page 2 is eight stickers.", "p2": "Print at 100 percent, not \"fit to page\". Test the code with your own phone before you stick it on anything.", "print": "Print",
        "private": "For you, not for the customer", "t_sheet": "Before you call {a}", "first": "Say this first", "one": "The one question to ask", "time": "What happened", "said": "In their own words", "prom": "Already promised", "kept": "kept", "missed": "missed", "open": "open", "may": "You can offer, without asking anyone", "not": "Do not say", "out": "What we agreed on this call", "o_what": "What we do", "o_who": "Who", "o_when": "By when", "o_back": "When I call back", "none": "Not filled in. Find out before you dial.", "about": "About",
        "months": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"], "days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]},
    "es": {
        "updated": "Actualizado: {a}", "stage": "Etapa {a} de {b}", "finished": "Terminado", "notyet": "Aún no empieza", "all": "Todo listo",
        "d_done": "Terminado el {a}", "d_now": "Debe quedar listo el {a}", "d_next": "Previsto para el {a}", "nodone": "Terminado", "nonow": "Aún no hay fecha de término", "nonext": "Aún no hay fecha", "here": "Ahora",
        "slip_new": "Dijimos que el {a}. No cumplimos esa fecha. La nueva fecha es el {b}.", "slip_none": "Dijimos que el {a}. No cumplimos esa fecha y aún no tenemos una nueva.", "slip_done": "Dijimos que el {a}. Se terminó el {b}.",
        "old": "Esta página tiene {n} días y puede no estar al día.", "past": "Ya pasó una fecha de esta página y no se ha actualizado desde entonces.", "old2": "Llama o manda un mensaje y pregunta cómo va.", "old2c": "Llama y pregunta cómo va.", "how": "Cómo va el trabajo",
        "nextis": "Qué sigue", "you": "Lo que necesitamos de ti", "ask": "¿Preguntas? Habla con {a}.", "ask0": "¿Preguntas? Habla con nosotros.", "call": "Llamar", "text": "Mensaje", "email": "Correo", "calln": "Llamar a {a}", "textn": "Mensaje a {a}",
        "t_showme": "Muéstranos el problema", "sub_showme": "Toma {n} y mándanos todo.", "nshots": "estas {n} fotos", "nshot1": "esta foto", "nvid": " y un video corto", "shot": "Foto {n}", "vid": "Video", "it": "la pieza",
        "s_whole": ("Da unos pasos atrás", "Aléjate hasta que se vea todo: {of}."), "s_label": ("La etiqueta", "Busca la etiqueta o placa con el número de modelo. Acércate hasta que se pueda leer. ¿No tiene? Sáltate esta foto."),
        "s_label_surface": ("La etiqueta de un sobrante", "Si guardaste una caja o lata que sobró, muéstranos la etiqueta. ¿No quedó nada? Sáltate esta foto."),
        "s_close": ("Acércate", "Acércate hasta que el problema llene la pantalla. Toca la pantalla para que se vea nítido."), "s_area": ("Lo que está alrededor", "Muestra lo que está al lado: el piso, la pared, algo mojado o suelto."),
        "s_video": ("Un video corto", "Unos diez segundos. Empieza de lejos, acércate despacio y quédate quieto al final. Cuéntanos lo que ves."),
        "dont": "No hagas esto", "donts": ["No lo abras, no lo desarmes y no lo muevas.", "No toques nada caliente, con cables, con fuga o de gas.", "No te subas ni te estires sobre nada para tomar la foto."], "dont2": "¿No puedes tomar la foto sin riesgo? Déjalo así y llámanos.",
        "send": "Luego mándalas", "sendtext": "Mandar por mensaje", "sendmail": "Mandar por correo", "sendup": "Subir las fotos", "sendhow": "Responde a nuestro mensaje y agrega las fotos.", "mail": "Fotos del problema",
        "d_gas": ("¿Huele a gas? Sal ahora mismo.", "No muevas ningún interruptor, no prendas nada y no uses el teléfono adentro. Deja la puerta abierta al salir, aléjate y luego llama."), "d_fire": ("¿Humo o fuego? Sal ahora mismo.", "Sal con todos. No regreses por nada. Llama desde afuera."),
        "d_electric": ("¿Chispas u olor a quemado? Aléjate.", "No lo toques, ni los cables ni el agua que esté cerca. Que no entren niños ni mascotas. Luego llama."), "d_water": ("¿Hay agua cerca de algo eléctrico? No te acerques.", "No pises el agua ni toques enchufes, cables o interruptores que estén cerca. Luego llama."),
        "d_hot": ("¿Está muy caliente? No te acerques.", "No lo toques, no lo abras y no le eches agua. Aleja a los niños y a las mascotas. Luego llama."), "emergency": "Emergencia", "then": "Luego llámanos", "nophotos": "No te detengas a tomar fotos.", "after": "Solo cuando estés lejos y solo si no hay riesgo:",
        "watch": "Ver el video", "secs": "{n} segundos", "need": "Ten a la mano", "stop": "Detente y llama si", "step": "Paso {n}", "stuck": "¿Te atoraste? Habla con {a}.", "stuck0": "¿Te atoraste? Habla con una persona.",
        "t_visit": "Tu visita del {a}", "t_call": "Nuestra llamada del {a}", "soon": "Lo primero", "t_agreed": "Lo que acordamos", "r_visit": "Visita", "r_call": "Llamada", "withp": "con {a}", "found": "Lo que encontramos", "agreed": "Lo que acordamos", "we": "Lo que hacemos nosotros", "yours": "Lo que haces tú", "cost": "Lo que cuesta", "total": "Total", "nodate": "Sin fecha", "wrong": "¿Algo está mal? Dile a {a}.", "wrong0": "¿Algo está mal? Dinos.", "by": "a más tardar el {a}",
        "t_help": "¿Necesitas ayuda?", "scan": "Apunta aquí la cámara de tu teléfono", "or": "o entra a", "orcall": "O llama", "p1": "La página 1 es la tarjeta. La página 2 trae ocho calcomanías.", "p2": "Imprime al 100 por ciento, sin \"ajustar a la página\". Prueba el código con tu teléfono antes de pegarlo.", "print": "Imprimir",
        "private": "Para ti, no para el cliente", "t_sheet": "Antes de llamar a {a}", "first": "Di esto primero", "one": "La única pregunta que debes hacer", "time": "Qué pasó", "said": "En sus palabras", "prom": "Lo que ya se prometió", "kept": "cumplido", "missed": "no cumplido", "open": "pendiente", "may": "Puedes ofrecer, sin preguntar a nadie", "not": "No digas", "out": "Lo que acordamos en esta llamada", "o_what": "Qué hacemos", "o_who": "Quién", "o_when": "Para cuándo", "o_back": "Cuándo vuelvo a llamar", "none": "Falta. Averígualo antes de marcar.", "about": "Asunto",
        "months": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"], "days": ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]}}

# ---- fields. "s" words, "b" yes or no, "n" a whole number, "l" a list of words, a dict is an object, a list of one dict is a list of objects. "!" in front of the note: needed
CONTACT = {"name": ("s", "the person they reach, first name is enough"), "role": ("s", "what that person does here"), "phone": ("s", "!always needed"), "text": ("b", "true only when this number can receive texts"), "email": ("s", ""), "hours": ("s", "when someone answers")}
EVERY = {"kind": ("s", "!one of: " + ", ".join(ORDER)), "language": ("s", "en or es"), "country": ("s", "US when left out; sets how the phone link is written"), "business": ("s", "!the name customers know"), "contact": (CONTACT, "!who they call or text")}
LINK = ({"label": ("s", "what it opens"), "url": ("s", "https://...")}, "one link, such as a map")
FIELDS = {
    "status": {"job": ("s", "!the work, never the customer: \"Your kitchen floor\""), "updated": ("s", "!2026-12-22 16:30, the moment these facts were true"),
               "stages": ([{"name": ("s", "!what is happening, in plain words"), "state": ("s", "!done, now or next"), "date": ("s", "2026-12-23: finished, expected finish, or planned start"), "was": ("s", "the date you gave before, when it was missed"),
                            "why": ("s", "why it moved, in one plain sentence"), "note": ("s", ""), "photo": ("s", "a file beside this one"), "caption": ("s", "what is in the photo")}], "!three to six, in order; exactly one is now while work is under way"),
               "next": ({"what": ("s", ""), "when": ("s", "a date, or words")}, "what happens next, and when"), "you": ("l", "what the customer has to do, if anything"), "link": LINK, "photo_permission": ("b", "true once the customer said yes to these photos")},
    "showme": {"title": ("s", ""), "subject": ("s", "machine (a thing with a label) or surface (a floor, wall, roof, path): picks the drawings"), "of": ("s", "what broke, with your or the: \"your shower wall\""),
               "shots": ([{"show": ("s", "!whole, label, close, area or video"), "title": ("s", "your words instead of ours"), "say": ("s", "your sentence instead of ours")}], "three; when left out: whole, close and label (machine) or area (surface)"),
               "danger": ("s", "gas, fire, electric, water or hot: puts the call before everything. With gas or fire no photos are asked for"), "emergency": ({"name": ("s", "whose line it is"), "phone": ("s", "!the number the owner confirmed")}, "needed with danger"),
               "send": ({"reply": ("b", "true when they can answer your text with photos"), "email": ("s", ""), "upload": ("s", "https://... a form of yours")}, "needed: at least one way, unless danger is gas or fire")},
    "steps": {"title": ("s", "!what they will have done: \"Seal your grout\""), "intro": ("s", "one sentence, if needed"), "need": ("l", "things to have ready"), "steps": ([{"say": ("s", "!one sentence, starts with a verb"), "photo": ("s", "a file beside this one"), "alt": ("s", "what the photo shows")}], "!up to nine"),
              "stop": ("l", "stop and call if any of these"), "video": ({"url": ("s", "https://..."), "seconds": ("n", "60 or less")}, ""), "photo_permission": ("b", "true once anyone whose home is in the photos said yes")},
    "recap": {"title": ("s", ""), "date": ("s", "!2026-12-22"), "how": ("s", "visit or call"), "with": ("s", "who was there from your side"), "found": ("l", "what you saw, plainly"), "agreed": ("l", "!what was agreed"),
              "we": ([{"what": ("s", "!"), "by": ("s", "a date, or words"), "who": ("s", "")}], "!what you do, and by when"), "yours": ([{"what": ("s", "!"), "by": ("s", "a date, or words")}], "what the customer does"),
              "cost": ({"lines": ([{"what": ("s", "!"), "amount": ("s", "!as you write it: \"$180\"")}], ""), "total": ("s", ""), "note": ("s", "")}, "only when a price was given"), "link": LINK},
    "help": {"title": ("s", "\"Tile trouble?\""), "line": ("s", "one sentence: what they get when they scan"), "sticker": ("s", "a few words for the sticker; the title when left out"), "url": ("s", "!https://... where the code goes. Short is easier to scan"), "web": ("s", "the address in words, when it differs from the url")},
    "callsheet": {"who": ("s", "!first name and initial"), "phone": ("s", "their number"), "about": ("s", "the job, in a few words"), "timeline": ([{"when": ("s", "a date, or words"), "what": ("s", "!")}], "!what happened, in time order"), "said": ("l", "their own words, exactly"),
                  "promised": ([{"what": ("s", "!"), "by": ("s", "a date, or words"), "state": ("s", "kept, missed or open")}], "what they were already told"), "offer": ("l", "what you can give without asking anyone; from the builder's own limits"), "first": ("s", "the first sentence to say"), "avoid": ("l", "what not to say"), "ask": ("s", "the one question")}}

WHO = {"name": "Dana", "role": "runs your job", "phone": "(512) 555-0142", "text": True, "email": "dana@riverbendtile.example", "hours": "Monday to Saturday, 7 AM to 6 PM"}
EXAMPLES = {
    "status": {"kind": "status", "language": "en", "business": "Riverbend Tile & Stone", "job": "Your kitchen floor", "updated": "2026-12-22 16:30", "contact": WHO, "photo_permission": True, "stages": [
        {"name": "Floor measured", "state": "done", "date": "2026-12-09", "photo": "photos/measured.jpg", "caption": "The low corner by the back door is marked in blue."},
        {"name": "Old floor out", "state": "done", "date": "2026-12-18", "was": "2026-12-16", "why": "There was a second layer of vinyl under the first.", "photo": "photos/old-floor-out.jpg", "caption": "Down to clean, dry plywood."},
        {"name": "Laying tile", "state": "now", "date": "2026-12-23", "photo": "photos/laying-tile.jpg", "caption": "Monday afternoon. We start at the window and work back to the door."},
        {"name": "Grout and seal", "state": "next", "date": "2026-12-28", "note": "The tile has to set first, so nobody walks on it over the holiday."}],
        "next": {"what": "We grout, let it dry overnight, then seal it. The stove goes back in the next morning.", "when": "2026-12-28 08:00"}, "you": ["Keep everyone off the new tile until we say so, pets too."]},
    "showme": {"kind": "showme", "language": "en", "business": "Riverbend Tile & Stone", "title": "Show us the cracked tile", "subject": "surface", "of": "the shower wall", "shots": [{"show": "whole"}, {"show": "close", "say": "Move in until the crack fills the screen. Tap the screen so it is sharp."}, {"show": "area"}],
               "send": {"reply": True, "email": "photos@riverbendtile.example"}, "contact": dict(WHO, role="looks at every photo")},
    "steps": {"kind": "steps", "language": "en", "business": "Riverbend Tile & Stone", "title": "Seal your grout", "intro": "Do this once the grout has been dry for two days.", "need": ["The small bottle we left you", "Two old, clean towels", "A soft brush"], "steps": [
        {"say": "Sweep the floor, then wipe it with plain water and let it dry.", "photo": "photos/sweep.jpg", "alt": "A broom on a tiled floor"}, {"say": "Put a drop of water on the grout. If it soaks in, it needs sealer.", "photo": "photos/drop-test.jpg", "alt": "A drop of water on a grout line"},
        {"say": "Brush sealer along each line, one square yard at a time.", "photo": "photos/brush.jpg", "alt": "A brush running along a grout line"}, {"say": "Wait five minutes, then wipe the tile dry with a towel.", "photo": "photos/wipe.jpg", "alt": "A folded towel wiping tile"}, {"say": "Stay off it until tomorrow."}],
        "stop": ["a tile moves when you press on it", "the grout crumbles under the brush"], "video": {"url": "https://riverbendtile.example/seal", "seconds": 52}, "contact": WHO, "photo_permission": True},
    "recap": {"kind": "recap", "language": "en", "business": "Riverbend Tile & Stone", "date": "2026-12-22", "how": "visit", "with": "Dana", "found": ["One tile by the shower drain is cracked right through.", "The tiles around it are solid. The wall behind them is dry."], "agreed": ["We replace the one tile and leave the rest of the floor alone.", "You have four spare tiles in the garage. We use one of those."],
              "we": [{"what": "Take out the cracked tile and set the new one", "by": "2026-12-29", "who": "Luis"}, {"what": "Come back to grout and seal it", "by": "2026-12-30", "who": "Luis"}], "yours": [{"what": "Leave the spare tiles by the bathroom door", "by": "2026-12-29"}, {"what": "Use the other shower", "by": "Until January 1"}],
              "cost": {"lines": [{"what": "Replace one floor tile", "amount": "$180"}, {"what": "Credit for the second trip", "amount": "-$40"}], "total": "$140", "note": "Due when the work is done. Nothing to pay today."}, "contact": WHO},
    "help": {"kind": "help", "language": "en", "business": "Riverbend Tile & Stone", "title": "Something wrong with your tile?", "line": "Send us a photo and we take it from there.", "sticker": "Tile trouble?", "url": "https://riverbendtile.example/help", "contact": WHO},
    "callsheet": {"kind": "callsheet", "language": "en", "business": "Riverbend Tile & Stone", "who": "Marcus R.", "phone": "(512) 555-0188", "about": "Kitchen floor, second missed day", "timeline": [
        {"when": "2026-12-14", "what": "Told him we would start Wednesday at 8."}, {"when": "2026-12-16", "what": "Crew stuck on another job. Nobody called him."}, {"when": "2026-12-17", "what": "He called at noon and left a message."}, {"when": "2026-12-18", "what": "We started, two days late."}, {"when": "2026-12-21", "what": "Text from him at 7 AM: no crew, no word."}],
        "said": ["I took two days off work for this and nobody even called me.", "I just want to know when I get my kitchen back."], "promised": [{"what": "Start on December 16", "by": "2026-12-16", "state": "missed"}, {"what": "Kitchen usable for New Year's Eve", "by": "2026-12-30", "state": "open"}],
        "offer": ["A $150 credit on the final bill", "A Saturday crew, at our cost"], "first": "Marcus, this is Dana. You took two days off for us and we did not show up or call. That was our mistake.", "avoid": ["We were really busy.", "I understand how you feel.", "It should be done soon."], "ask": "What do you need working in that kitchen first?", "contact": {"name": "Dana", "phone": "(512) 555-0142"}}}


# ---- reading what the builder gave
def day_of(v):
    """(date, "HH:MM" or "") when it is a real calendar date, else None."""
    m = re.fullmatch(r"\s*(\d{4})-(\d\d)-(\d\d)(?:[ T](\d\d):(\d\d)(?::\d\d)?)?\s*", str(v or ""))
    if not m:
        return None
    try:
        return date(int(m[1]), int(m[2]), int(m[3])), f"{m[4]}:{m[5]}" if m[4] and int(m[4]) < 24 and int(m[5]) < 60 else ""
    except ValueError:
        return None


def told(v, lang, today, inside_text=False):
    """A date in words. Anything that is not a date is given back as it was written."""
    x, w = day_of(v), SAY[lang]
    if not x:
        s = str(v or "").strip()
        return s[:1].lower() + s[1:] if inside_text and s[:2].istitle() and s.split()[0].lower() in ("tomorrow", "today", "next", "before", "after", "the", "mañana", "hoy", "antes", "la", "el") else s
    d, t = x
    y = d.year != today.year and abs((d - today).days) > 60
    s = f"{w['days'][d.weekday()]}, {w['months'][d.month - 1]}\u00a0{d.day}" + (f", {d.year}" if y else "") if lang == "en" else f"{w['days'][d.weekday()]} {d.day}\u00a0de {w['months'][d.month - 1]}" + (f" de {d.year}" if y else "")
    if t:
        h, m = int(t[:2]), t[3:]
        s += (f", {h % 12 or 12}" + (f":{m}" if m != "00" else "") + ("\u00a0AM" if h < 12 else "\u00a0PM")) if lang == "en" else (f", {h % 12 or 12}:{m}\u00a0" + ("a.m." if h < 12 else "p.m."))
    return s


def dial(number, country="US"):
    """The number as a phone link wants it, or "" when it is not a phone number."""
    raw = re.split(r"(?i)\s*(?:ext|x|#)\.?\s*\d+$", str(number or "").strip())[0]
    n = re.sub(r"\D", "", raw)
    if raw.startswith("+"):
        return "+" + n if 8 <= len(n) <= 15 else ""
    if str(country or "US").upper() in ("US", "CA", "PR"):
        return "+1" + n if len(n) == 10 else "+" + n if len(n) == 11 and n[0] == "1" else n if len(n) == 3 else ""
    return n if 3 <= len(n) <= 15 else ""


def web(u):
    """A web address that is safe to put behind a button, or ""."""
    u = str(u or "").strip()
    return u if re.fullmatch(r"https://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?::\d+)?(?:[/?#][^\s<>\"'\\`]*)?", u) else ""


def mail(a):
    a = str(a or "").strip()
    return a if re.fullmatch(r"[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", a) else ""


def fits(v, want):
    if isinstance(want, dict):
        return isinstance(v, dict)
    if isinstance(want, list):
        return isinstance(v, list) and all(isinstance(x, dict) for x in v)
    return {"s": isinstance(v, (str, int, float)) and not isinstance(v, bool), "b": isinstance(v, bool), "n": isinstance(v, int) and not isinstance(v, bool), "l": isinstance(v, list) and all(isinstance(x, str) for x in v)}[want]


KIND_OF = {"s": "words", "b": "true or false", "n": "a whole number", "l": "a list of short sentences"}


def shape(d, fields, at, fix, look):
    """The right names, the right kinds of value, nothing needed left out. Unknown names are said out loud: a misspelled one would vanish."""
    for k in d:
        if k not in fields and not str(k).startswith("_"):
            look.append(f"field: \"{at}{k}\" is not a field here, so it is not on the page. Check the spelling with: fields KIND")
    for k, (want, note) in fields.items():
        v = d.get(k)
        if v in (None, "", [], {}):
            if note.startswith("!"):
                fix.append(f"missing: {at}{k} is needed ({note[1:]})" if note[1:] else f"missing: {at}{k} is needed")
            continue
        if not fits(v, want):
            fix.append(f"shape: {at}{k} should be " + ("an object" if isinstance(want, dict) else "a list of objects" if isinstance(want, list) else KIND_OF[want]))
        elif isinstance(want, dict):
            shape(v, want, f"{at}{k}.", fix, look)
        elif isinstance(want, list):
            for i, x in enumerate(v, 1):
                shape(x, want[0], f"{at}{k} {i}: ", fix, look)


def words_in(d, at="", skip=()):
    """Every piece of writing on the page and where it is."""
    for k, v in d.items() if isinstance(d, dict) else enumerate(d, 1):
        here = f"{at} {k}".strip()
        if k in skip:
            continue
        if isinstance(v, (dict, list)):
            yield from words_in(v, here, skip)
        elif isinstance(v, str) and v.strip():
            yield here, v


# ---- what a page the customer can forward must never carry
PHONE = re.compile(r"(?<![\w-])(?:\+?\d{1,3}[ .-]?)?(?:\(\d{2,4}\)|\d{3})[ .-]?\d{3}[ .-]?\d{4}(?!\w)")
MONEY = re.compile(r"(?i)[$€£]\s?\d|\b\d[\d,.]*\s?(?:dollars|bucks|usd|mxn|euros?|d[oó]lares|pesos)\b")
STREET = re.compile(r"\b\d{1,6}[A-Za-z]?\s+(?:[NSEW]\.?\s+)?(?:[A-Z0-9][\w'.-]*\s+){1,3}(?i:street|st|avenue|ave|road|rd|drive|dr|lane|ln|court|ct|boulevard|blvd|circle|cir|place|pl|terrace|ter|trail|trl|parkway|pkwy|highway|hwy|way)\b\.?|\b\d{2,6}\s+[a-z]+\s+(?:street|avenue|boulevard|lane|road)\b"
                    r"|\b(?:(?i:calle|avenida)|Av\.|Carrera|Camino|Calzada|Privada|Paseo|Blvd\.?)\s+(?:[A-ZÁÉÍÓÚÑ][\w'.-]*\s+|de(?:l| la)?\s+){0,4}(?:[Nn][uú]m\.?\s*|[Nn]o\.?\s*|#\s*)?\d+|\b(?i:apt|apartment|suite|depto|departamento)\.?\s*#?\s*\d+[A-Za-z]?\b|\b(?i:p\.?\s?o\.?\s+box)\s+\d+"
                    r"|\b(?:A[KLRZ]|C[AOT]|D[CE]|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|O[HKR]|P[AR]|RI|S[CD]|T[NX]|UT|V[AT]|W[AIVY])\s+\d{5}(?:-\d{4})?\b")
TITLED = re.compile(r"\b(?:Mr|Mrs|Ms|Miss|Dr|Sr|Sra|Srta|Don|Doña)\.?\s+[A-ZÁÉÍÓÚÑ][\w'-]+")
FAMILY = re.compile(r"\b(?:[Tt]he|[Ll]a [Ff]amilia|[Ll]os)\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+s?(?:'s?)?\s+(?:house|home|residence|family|kitchen|bathroom|job|project)\b|\b[Ff]amilia\s+[A-ZÁÉÍÓÚÑ]\w+")
PAIR = re.compile(r"\b([A-ZÁÉÍÓÚÑ][a-záéíóúñ]+)\s+((?:[A-Z]\.\s+)?(?:(?:de|del|la|van|von|Mc|Mac|O')\s*)*[A-ZÁÉÍÓÚÑ][a-záéíóúñ'-]{2,})\b")
FIRST = set("""aaron adam adriana aisha alan albert alejandra alejandro alex alexander alice alicia alma amanda amber amy ana andrea andrew angela anita ann anna anne anthony antonio april arthur ashley barbara beatriz ben benjamin beth betty beverly bill bob brandon brenda brian bruce bryan carl carla carlos carmen carol caroline catherine charles cheryl chris christina christine christopher cindy claudia connie craig cristina cynthia daniel daniela david deborah debra dennis diana diane diego don donald donna dorothy doug douglas edgar eduardo edward elena elizabeth ellen emily emma enrique eric erica erik ernesto ethan eugene eva evelyn felipe fernando frances francisco frank gabriel gabriela gary george gerald gloria grace greg gregory guadalupe guillermo hannah harold harry heather hector helen henry ignacio irene isabel ivan jack jacob jacqueline jaime james jane janet janice jason javier jay jean jeff jeffrey jennifer jeremy jerry jesse jessica jesus jill jim joan joe joel john jonathan jorge jose joseph josh joshua joyce juan juana judith judy julia julie julio justin karen karl kate katherine kathleen kathy keith kelly ken kenneth kevin kim kimberly kyle larry laura lauren leo leonard leticia liam linda lisa lorenzo lori louis lucia luis luz lynn manuel marcia marco marcos marcus margaret margarita maria marie marilyn mario marisol mark marta martha martin mary matt matthew megan melissa michael michelle miguel mike mildred monica nancy natalie nathan nicholas nicole nora norma olivia oscar pablo pamela patricia patrick paul paula pedro peggy peter philip phillip phyllis rachel rafael ralph ramon randy raul raymond rebecca ricardo richard rick rita robert roberto rodrigo roger ronald rosa rose roy ruben russell ruth ryan sam samantha samuel sandra sara sarah scott sean sergio sharon shirley silvia sofia sophia stephanie stephen steve steven sue susan sylvia teresa terry theresa thomas tim timothy tina todd tom tony tracy tyler veronica victor victoria vincent virginia walter wanda wayne wendy william yolanda zachary""".split())
PERSONAL = re.compile(r"(?i)(?:(?:customer|client|cliente|homeowner)(?:_?\w+)?|name|nombre|address|direcci[oó]n|street|zip|price|precio|total|balance|deposit|cost|invoice|to|for|who|phone|tel[eé]fono|email)s?")
PLAIN = str.maketrans("áéíóúñü", "aeiounu")
MARKS = re.compile(r"\[[^\[\]\n]{1,240}\]|\{\{?[^{}\n]{1,80}\}?\}|\bTBD\b|(?i:lorem ipsum)|\bXX+\b|\bYOUR[- ][A-Z]")
HOLLOW = re.compile(r"(?i)sorry for (?:any|the) inconvenience|we apologi[sz]e for any|calm down|(?:it's|it is|that's|that is) our policy|disculp\w+ (?:las|cualquier) (?:molestias?|inconvenientes?)|c[aá]lmese|cálmate|es nuestra pol[ií]tica")


def private(where, text, known, fix, look):
    """The customer's name, address, price or phone on a page that can be forwarded. known: names and numbers that are the business's own."""
    own = {re.sub(r"\D", "", k)[-10:] for k in known if re.search(r"\d{7}", re.sub(r"\D", "", k))}
    for m in PHONE.finditer(text):
        if re.sub(r"\D", "", m[0])[-10:] not in own:
            fix.append(f"private: {where} has a phone number, \"{m[0].strip()}\". Only your own number belongs here, in contact")
    for m in re.finditer(r"[\w.+-]+@[\w-]+\.[\w.]+", text):
        if m[0].lower() not in {k.lower() for k in known}:
            fix.append(f"private: {where} has an email address, \"{m[0]}\". Take it out")
    for rx, what in ((MONEY, "a price"), (STREET, "an address"), (TITLED, "a customer's name"), (FAMILY, "a customer's name")):
        m = rx.search(text)
        if m:
            fix.append(f"private: {where} has {what}, \"{m[0].strip()}\". Anyone with the link can read this page. Take it out")
    ours = " ".join(known).lower()
    for m in PAIR.finditer(text):
        if m[0].lower() in ours or (m[1].lower() in ours and m[2].lower() in ours):
            continue
        if m[1].lower().translate(PLAIN) in FIRST:
            fix.append(f"private: {where} has a full name, \"{m[0]}\". Take it out, or put your own people in contact by first name")
        elif not {m[1].lower(), m[2].lower()} & {x.lower() for w in SAY.values() for x in w["months"] + w["days"]}:
            look.append(f"name: {where} says \"{m[0]}\". Fine for a material or a brand. If it is a person, take it out")


# ---- photos: made smaller when this computer can, and always without the hidden place and time
PICTURES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".gif": "image/gif", ".svg": "image/svg+xml"}
FOREIGN = (".heic", ".heif", ".tif", ".tiff", ".bmp", ".avif", ".dng")


def turn_of(exif):
    """The way up, from a photo's hidden data (1 when it says nothing)."""
    try:
        t = exif[6:]
        e = "<" if t[:2] == b"II" else ">"
        at = struct.unpack(e + "I", t[4:8])[0]
        for i in range(struct.unpack(e + "H", t[at:at + 2])[0]):
            tag, _, _, val = struct.unpack(e + "HHIH", t[at + 2 + i * 12:at + 12 + i * 12])
            if tag == 0x0112:
                return val if 1 <= val <= 8 else 1
    except (struct.error, IndexError):
        pass
    return 1


def bare(raw):
    """The same picture without the place, time, phone and notes stored inside it. Which way up is kept."""
    if raw[:3] == b"\xff\xd8\xff":
        out, i, turn = [], 2, 1
        while i + 4 <= len(raw) and raw[i] == 0xFF:
            m = raw[i + 1]
            if m == 0xFF:
                i += 1
                continue
            if m == 0xD9:
                break
            n = struct.unpack(">H", raw[i + 2:i + 4])[0]
            seg = raw[i:i + 2 + n]
            if m == 0xE1 and seg[4:10] == b"Exif\0\0":
                turn = turn_of(seg[4:])
            elif m in (0xE0, 0xEE) or (m == 0xE2 and seg[4:15] == b"ICC_PROFILE") or not (0xE0 <= m <= 0xEF or m == 0xFE):
                out.append(seg)
            i += 2 + n
            if m == 0xDA:                          # the picture itself, up to the next marker that is not part of it; whatever a phone adds after the end is dropped
                j = i
                while j + 1 < len(raw) and not (raw[j] == 0xFF and raw[j + 1] != 0 and not 0xD0 <= raw[j + 1] <= 0xD7):
                    j += 1
                out.append(raw[i:j if j + 1 < len(raw) else len(raw)])
                i = j
        head = b"" if turn == 1 else b"\xff\xe1\x00\x22Exif\0\0MM\0*\0\0\0\x08\0\x01\x01\x12\0\x03\0\0\0\x01\0" + bytes([turn]) + b"\0\0\0\0\0\0"
        lead = 1 if out and out[0][1] == 0xE0 else 0
        return b"\xff\xd8" + b"".join(out[:lead]) + head + b"".join(out[lead:]) + b"\xff\xd9"
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        out, i = [raw[:8]], 8
        while i + 12 <= len(raw):
            n = struct.unpack(">I", raw[i:i + 4])[0]
            if raw[i + 4:i + 8] in (b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS", b"gAMA", b"cHRM", b"sRGB", b"iCCP", b"pHYs", b"acTL", b"fcTL", b"fdAT", b"sBIT"):
                out.append(raw[i:i + 12 + n])
            i += 12 + n
        return b"".join(out)
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        out, i = [], 12
        while i + 8 <= len(raw):
            n = struct.unpack("<I", raw[i + 4:i + 8])[0]
            c = raw[i:i + 8 + n + n % 2]
            if raw[i:i + 4] == b"VP8X":
                c = c[:8] + bytes([c[8] & 0xF3]) + c[9:]
            if raw[i:i + 4] not in (b"EXIF", b"XMP "):
                out.append(c)
            i += 8 + n + n % 2
        body = b"WEBP" + b"".join(out)
        return b"RIFF" + struct.pack("<I", len(body)) + body
    return raw


def size_of(raw):
    """(width, height) as it will be seen, or None."""
    if raw[:8] == b"\x89PNG\r\n\x1a\n" and len(raw) > 24:
        return struct.unpack(">II", raw[16:24])
    if raw[:6] in (b"GIF87a", b"GIF89a"):
        return struct.unpack("<HH", raw[6:10])
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP" and len(raw) >= 30:
        if raw[12:16] == b"VP8X":
            return 1 + int.from_bytes(raw[24:27], "little"), 1 + int.from_bytes(raw[27:30], "little")
        if raw[12:16] == b"VP8 ":
            return tuple(x & 0x3FFF for x in struct.unpack("<HH", raw[26:30]))
        if raw[12:16] == b"VP8L":
            b = int.from_bytes(raw[21:25], "little")
            return (b & 0x3FFF) + 1, (b >> 14 & 0x3FFF) + 1
    i, turn = 2, 1
    while raw[:2] == b"\xff\xd8" and i + 9 < len(raw) and raw[i] == 0xFF:
        m, n = raw[i + 1], struct.unpack(">H", raw[i + 2:i + 4])[0]
        if m == 0xE1 and raw[i + 4:i + 10] == b"Exif\0\0":
            turn = turn_of(raw[i + 4:i + 2 + n])
        if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
            h, w = struct.unpack(">HH", raw[i + 5:i + 9])
            return (h, w) if turn > 4 else (w, h)
        i += 2 + n
    return None


def smaller(path, most=1500):
    """The photo at a size a phone needs, by whatever this computer already has, or None. Nothing is installed."""
    with tempfile.TemporaryDirectory() as t:
        src, out = str(Path(path).resolve()), str(Path(t) / "small.jpg")
        try:
            from PIL import Image, ImageOps        # used when it happens to be here, never needed
            with Image.open(src) as im:
                im = ImageOps.exif_transpose(im)
                im.thumbnail((most, most))
                if im.mode in ("RGBA", "LA", "P"):
                    im = im.convert("RGBA")
                    im = Image.alpha_composite(Image.new("RGBA", im.size, "#fff"), im)
                im.convert("RGB").save(out, "JPEG", quality=82, optimize=True, progressive=True)
            return Path(out).read_bytes()
        except Exception:                          # no Pillow, or a kind of photo it cannot open: the next tool may
            pass
        box = f"{most}x{most}>"
        for tool, args in (("sips", ["-s", "format", "jpeg", "-s", "formatOptions", "82", "-Z", str(most), src, "--out", out]), ("magick", [src + "[0]", "-auto-orient", "-resize", box, "-quality", "82", out]),
                           ("convert" if os.name != "nt" else "", [src + "[0]", "-auto-orient", "-resize", box, "-quality", "82", out]), ("ffmpeg", ["-v", "error", "-y", "-i", src, "-frames:v", "1", "-vf", f"scale='min({most},iw)':'min({most},ih)':force_original_aspect_ratio=decrease", "-q:v", "4", out])):
            if tool and shutil.which(tool):
                try:
                    if subprocess.run([shutil.which(tool), *args], capture_output=True, timeout=90).returncode == 0 and size_of(Path(out).read_bytes()):
                        return Path(out).read_bytes()
                except (OSError, subprocess.SubprocessError):
                    continue
    return None


def find_photo(name, base):
    """(path, "") or (None, what is wrong with it)."""
    s = str(name or "").strip()
    if re.match(r"(?i)(https?:|data:|//)", s):
        return None, "is a web address. Save the photo beside this file and give its file name, so the page never depends on another site"
    p = Path(s).expanduser()
    p = p if p.is_absolute() else Path(base) / p
    if not p.is_file():
        return None, "is not there. Give the file name as it is, with its folder"
    if p.suffix.lower() not in tuple(PICTURES) + FOREIGN:
        return None, "is not a photo a web page can show. Use a JPG or PNG"
    return p, ""


def photo(name, base, shrink=True):
    """One photo ready for the page: {"src", "w", "h"}. Raises ValueError with what to do when it cannot be used."""
    p, bad = find_photo(name, base)
    if bad:
        raise ValueError(f"photo: {name} {bad}")
    raw, ext = p.read_bytes(), p.suffix.lower()
    if ext == ".svg":
        return {"src": "data:image/svg+xml;base64," + base64.b64encode(raw).decode(), "w": 0, "h": 0}
    dim, kind = size_of(raw), PICTURES.get(ext)
    if ext in FOREIGN or (shrink and ext != ".gif" and (len(raw) > 400_000 or (dim and max(dim) > 1700))):
        small = smaller(p)
        if small and (ext in FOREIGN or len(small) < len(raw)):
            raw, kind = small, "image/jpeg"
        elif ext in FOREIGN:
            raise ValueError(f"photo: {name} is a kind most browsers cannot show, and nothing on this computer can change it. On an iPhone, share it by email or save it as a JPG, then use that")
    raw = bare(raw)
    dim = size_of(raw)
    if not dim:
        raise ValueError(f"photo: {name} cannot be read as a photo. Save it again as a JPG")
    kind = "image/png" if raw[:4] == b"\x89PNG" else "image/jpeg" if raw[:2] == b"\xff\xd8" else kind       # what it is, whatever it is called
    return {"src": f"data:{kind};base64," + base64.b64encode(raw).decode(), "w": dim[0], "h": dim[1]}


# ---- the QR code: byte mode, versions 1 to 10, error correction M or better (ISO/IEC 18004)
QR_WORDS = {"M": (10, 16, 26, 18, 24, 16, 18, 22, 22, 26), "Q": (13, 22, 18, 26, 18, 24, 18, 22, 20, 24), "H": (17, 28, 22, 16, 22, 28, 26, 26, 24, 28)}      # error correction codewords per block
QR_BLOCKS = {"M": (1, 1, 1, 2, 2, 4, 4, 4, 5, 5), "Q": (1, 1, 2, 2, 4, 4, 6, 6, 8, 8), "H": (1, 1, 2, 4, 4, 4, 5, 6, 8, 8)}
QR_LEVEL = {"M": 0, "Q": 3, "H": 2}
QR_ALIGN = ((), (6, 18), (6, 22), (6, 26), (6, 30), (6, 34), (6, 22, 38), (6, 24, 42), (6, 26, 46), (6, 28, 50))
QR_MASK = (lambda r, c: (r + c) % 2, lambda r, c: r % 2, lambda r, c: c % 3, lambda r, c: (r + c) % 3, lambda r, c: (r // 2 + c // 3) % 2, lambda r, c: r * c % 2 + r * c % 3, lambda r, c: (r * c % 2 + r * c % 3) % 2, lambda r, c: ((r + c) % 2 + r * c % 3) % 2)


def qr_total(v):
    """All the codewords a version holds."""
    a = v // 7 + 2
    return ((16 * v + 128) * v + 64 - (((25 * a - 10) * a - 55) if v > 1 else 0) - (36 if v > 6 else 0)) // 8


def qr_room(v, level):
    """How many bytes of text fit."""
    return qr_total(v) - QR_WORDS[level][v - 1] * QR_BLOCKS[level][v - 1] - (2 if v < 10 else 3)


def gf(x, y):
    z = 0
    for i in range(7, -1, -1):
        z = z << 1 ^ (z >> 7) * 0x11D
        z ^= (y >> i & 1) * x
    return z


def rs(data, n):
    """The n error correction codewords for one block."""
    g, root = [0] * (n - 1) + [1], 1
    for _ in range(n):
        for j in range(n):
            g[j] = gf(g[j], root) ^ (g[j + 1] if j + 1 < n else 0)
        root = gf(root, 2)
    r = [0] * n
    for b in data:
        f = b ^ r.pop(0)
        r = [x ^ gf(y, f) for x, y in zip(r + [0], g)]
    return r


def qr_code(text, mask=None, version=None, level=None):
    """The code as rows of 0 and 1, with its version, level and mask. Raises ValueError when the text is too long."""
    data = str(text).encode("utf-8")
    v = version or next((v for v in range(1, 11) if len(data) <= qr_room(v, level or "M")), None)
    if not v or len(data) > qr_room(v, level or "M"):
        raise ValueError(f"the address is too long for a code that scans well ({len(data)} letters, {qr_room(10, 'M')} at most). Use a shorter one")
    level = level or next(x for x in ("H", "Q", "M") if len(data) <= qr_room(v, x))          # the same size of code, as sturdy as it can be
    n, ec, blocks, total = 17 + 4 * v, QR_WORDS[level][v - 1], QR_BLOCKS[level][v - 1], qr_total(v)
    room = total - ec * blocks
    bits = "0100" + format(len(data), "08b" if v < 10 else "016b") + "".join(format(b, "08b") for b in data)
    bits += "0" * min(4, room * 8 - len(bits))
    bits += "0" * (-len(bits) % 8)
    words = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    words += [(0xEC, 0x11)[i % 2] for i in range(room - len(words))]
    short, base, parts, at = blocks - room % blocks, room // blocks, [], 0
    for b in range(blocks):
        size = base + (b >= short)
        parts.append(words[at:at + size])
        at += size
    checks = [rs(p, ec) for p in parts]
    stream = [p[i] for i in range(base + 1) for p in parts if i < len(p)] + [c[i] for i in range(ec) for c in checks]
    G, F = [[0] * n for _ in range(n)], [[False] * n for _ in range(n)]                      # the modules, and which of them are fixed

    def put(r, c, dark):
        if 0 <= r < n and 0 <= c < n:
            G[r][c], F[r][c] = int(bool(dark)), True

    for i in range(n):
        put(6, i, i % 2 == 0)
        put(i, 6, i % 2 == 0)
    for r0, c0 in ((3, 3), (3, n - 4), (n - 4, 3)):
        for r in range(-4, 5):
            for c in range(-4, 5):
                put(r0 + r, c0 + c, max(abs(r), abs(c)) not in (2, 4))
    for r0 in QR_ALIGN[v - 1]:
        for c0 in QR_ALIGN[v - 1]:
            if not (r0 == 6 and c0 in (6, n - 7) or c0 == 6 and r0 == n - 7):
                for r in range(-2, 3):
                    for c in range(-2, 3):
                        put(r0 + r, c0 + c, max(abs(r), abs(c)) != 1)

    def bch(value, poly, k):
        x = value
        for _ in range(k):
            x = x << 1 ^ (x >> k - 1) * poly
        return value << k | x

    def formats(m):
        f = bch(QR_LEVEL[level] << 3 | m, 0x537, 10) ^ 0x5412
        bit = lambda i: f >> i & 1
        for i in range(6):
            put(i, 8, bit(i))
        put(7, 8, bit(6)), put(8, 8, bit(7)), put(8, 7, bit(8))
        for i in range(9, 15):
            put(8, 14 - i, bit(i))
        for i in range(8):
            put(8, n - 1 - i, bit(i))
        for i in range(8, 15):
            put(n - 15 + i, 8, bit(i))
        put(n - 8, 8, 1)

    formats(0)
    if v > 6:
        x = bch(v, 0x1F25, 12)
        for i in range(18):
            a, b = n - 11 + i % 3, i // 3
            put(a, b, x >> i & 1), put(b, a, x >> i & 1)
    i, up = 0, True
    for right in [c for c in range(n - 1, 6, -2)] + [5, 3, 1]:
        for r in range(n - 1, -1, -1) if up else range(n):
            for c in (right, right - 1):
                if not F[r][c]:
                    G[r][c] = stream[i >> 3] >> 7 - (i & 7) & 1 if i < len(stream) * 8 else 0
                    i += 1
        up = not up
    flip = lambda m: [G[r].__setitem__(c, G[r][c] ^ 1) for r in range(n) for c in range(n) if not F[r][c] and QR_MASK[m](r, c) == 0]

    def score():
        s = 0
        for rows in (G, list(zip(*G))):
            for row in rows:
                t = "".join(map(str, row))
                s += sum(len(x) - 2 for x in re.findall(r"0{5,}|1{5,}", t))
                s += 40 * (len(re.findall(r"(?=10111010000)", t)) + len(re.findall(r"(?=00001011101)", t)))
        s += 3 * sum(G[r][c] == G[r][c + 1] == G[r + 1][c] == G[r + 1][c + 1] for r in range(n - 1) for c in range(n - 1))
        dark = sum(map(sum, G))
        return s + 10 * (abs(dark * 20 - n * n * 10) // (n * n))

    if mask is None:
        best = None
        for m in range(8):
            flip(m), formats(m)
            s = score()
            flip(m)
            if best is None or s < best[0]:
                best = s, m
        mask = best[1]
    flip(mask), formats(mask)
    return {"rows": G, "version": v, "level": level, "mask": mask}


def qr_svg(text, title=""):
    """The code as a picture that prints sharp at any size: black on white with the quiet edge a camera needs."""
    q = qr_code(text)["rows"]
    n = len(q) + 8
    d = "".join(f"M{4 + m.start()} {4 + r}h{len(m[0])}v1h-{len(m[0])}z" for r, row in enumerate(q) for m in re.finditer("1+", "".join(map(str, row))))
    return f'<svg class="c-qr" viewBox="0 0 {n} {n}" role="img" aria-label="{E(title)}" shape-rendering="crispEdges"><rect width="{n}" height="{n}" fill="#fff"/><path d="{d}" fill="#000"/></svg>'


# ---- checking
def fold(*texts):
    return " ".join(" ".join(str(t) for t in texts).lower().split())


def amount(s):
    """A price as a number, or None when it is not one plain price."""
    m = re.fullmatch(r"\s*([-+]?)\s*(?:US)?[$€£]?\s*([-+]?)(\d[\d,]*(?:\.\d{1,2})?)\s*(?:USD|MXN|EUR)?\s*", str(s or ""))
    return (-1 if "-" in m[1] + m[2] else 1) * float(m[3].replace(",", "")) if m else None


def shots_of(d):
    return d.get("shots") or [{"show": x} for x in ("whole", "close", "area" if d.get("subject") == "surface" else "label")]


def check(d, base=".", now=None):
    """(FIX, LOOK): what must change before this page is made, and what to read again."""
    now = now or datetime.now()
    fix, look = [], []
    if not isinstance(d, dict) or d.get("kind") not in FIELDS:
        return [f"kind: \"kind\" must be one of {', '.join(ORDER)}"], look
    kind, today = d["kind"], now.date()
    if kind == "status":                           # these would never be on the page by accident
        for k in d:
            if PERSONAL.fullmatch(str(k)) and k not in FIELDS[kind]:
                fix.append(f"private: a status page has no \"{k}\". Anyone with the link can read it: no customer name, address, phone or price")
    shape({k: v for k, v in d.items() if not any(f"\"{k}\"" in x for x in fix)}, {**EVERY, **FIELDS[kind]}, "", fix, look)
    if any(x.startswith("shape:") for x in fix):
        return fix, look
    if d.get("language", "en") not in SAY:
        fix.append("language: en or es")
    c, land = d.get("contact") or {}, d.get("country", "US")
    for v, where in ((c.get("phone"), "contact phone"), ((d.get("emergency") or {}).get("phone"), "emergency phone"), (d.get("phone") if kind == "callsheet" else "", "phone")):
        if v and not dial(v, land):
            fix.append(f"phone: {where} \"{v}\" will not dial. Write it with the area code, or with + and the country code")
    for v, where in ((c.get("email"), "contact email"), ((d.get("send") or {}).get("email"), "send email")):
        if v and not mail(v):
            fix.append(f"link: {where} \"{v}\" is not an email address")
    for v, where in (((d.get("link") or {}).get("url"), "link url"), ((d.get("video") or {}).get("url"), "video url"), ((d.get("send") or {}).get("upload"), "send upload"), (d.get("url"), "url")):
        if v and not web(v):
            fix.append(f"link: {where} \"{v}\" must be a full address that starts with https://")
    writing = list(words_in(d, "", ("kind", "language", "country", "url", "upload", "photo", "state", "show", "danger", "subject", "how")))
    for where, t in writing:
        if re.search("[\u2013\u2014\u2015]", t):
            fix.append(f"dash: {where} has a long dash. Use a comma, a period or \"to\"")
        if MARKS.search(t):
            fix.append(f"unfinished: {where} still has \"{MARKS.search(t)[0]}\". Fill it in or take it out")
        if HOLLOW.search(t) and not where.startswith("avoid"):
            look.append(f"hollow: {where} says \"{HOLLOW.search(t)[0]}\". Say what went wrong and what you are doing about it instead")
        if re.fullmatch(r"\s*\d{1,2}[/.-]\d{1,2}(?:[/.-]\d{2,4})?\s*|\s*\d{4}-\d{1,2}-\d{1,2}.*", t) and not day_of(t):
            fix.append(f"date: {where} \"{t}\" is not a real date written as 2026-12-23")
    if kind != "callsheet" and not c.get("name"):
        look.append("contact: no name. \"Call Dana\" gets more calls than \"Call us\", and it is a real person")

    pics = [(f"stage {i}", x) for i, x in enumerate(d.get("stages") or [], 1)] + [(f"step {i}", x) for i, x in enumerate(d.get("steps") or [], 1)]
    for where, x in pics:
        if x.get("photo"):
            bad = find_photo(x["photo"], base)[1]
            if bad:
                fix.append(f"photo: {where}, \"{x['photo']}\" {bad}")
            elif not (x.get("caption") or x.get("alt")):
                look.append(f"photo: {where} has a photo and no words for it. Say what it shows, for people who cannot see it")
    if any(x.get("photo") for _, x in pics) and not d.get("photo_permission"):
        look.append("permission: open every photo. No faces, number plates, house numbers, mail or screens, and the customer said yes. Then set photo_permission to true")

    if kind == "status":
        known = [str(v) for v in (d.get("business"), c.get("name"), c.get("role"), c.get("phone"), c.get("email")) if v]
        for where, t in writing:
            if not where.startswith(("contact", "business")) and not day_of(t):
                private(where, t, known, fix, look)
        if len(str(c.get("name", "")).split()) > 1:
            look.append("contact: a first name is enough on a page anyone with the link can open")
        S, seen, u = d.get("stages") or [], [str(s.get("state", "")) for s in d.get("stages") or []], day_of(d.get("updated"))
        if d.get("updated") and not u:
            fix.append("date: updated must be a day and a time, 2026-12-22 16:30")
        elif u:
            if not u[1]:
                look.append("date: add the time to updated. \"Tuesday, 4:30 PM\" reads as looked after, a bare date does not")
            if u[0] > today:
                fix.append("date: updated is in the future")
            elif (today - u[0]).days > STALE and any(s != "done" for s in seen):
                look.append(f"old: these facts are {(today - u[0]).days} days old, and the page will say so at the top. Find out where the job is now")
        if set(seen) - {"done", "now", "next", ""}:
            fix.append("stages: state must be done, now or next")
        elif S:
            if [("done", "now", "next").index(x) for x in seen if x] != sorted(("done", "now", "next").index(x) for x in seen if x):
                fix.append("stages: out of order. Done stages come first, then the one now, then the next ones")
            if seen.count("now") > 1:
                fix.append("stages: only one stage can be now")
            if not seen.count("now") and "done" in seen and "next" in seen:
                fix.append("stages: some are done and some are next, but none is now. Which one is it at?")
            if not 3 <= len(S) <= 6:
                look.append(f"stages: {len(S)}. Three to six reads best; about four is right for most jobs")
        for i, s in enumerate(S, 1):
            t, was = day_of(s.get("date")), day_of(s.get("was"))
            if s.get("state") in ("done", "now") and not s.get("photo"):
                look.append(f"photo: stage {i} has none. One real photo is what makes people trust the page")
            if s.get("state") in ("now", "next") and t and t[0] < min(u[0] if u else today, today):
                fix.append(f"date: stage {i}, \"{s.get('name')}\", was due {s['date']} and is not done. Put that date in \"was\", the new one in \"date\" and say why")
            if s.get("state") == "done" and t and t[0] > today:
                fix.append(f"date: stage {i} is done but its date is in the future")
            if s.get("was") and not s.get("why"):
                look.append(f"late: stage {i} missed its date and does not say why. One plain sentence is enough")
            if was and t and was[0] >= t[0]:
                fix.append(f"date: stage {i}, \"was\" should be the earlier date, the one you missed")
        n = day_of((d.get("next") or {}).get("when"))
        if n and n[0] < min(u[0] if u else today, today):
            fix.append("date: what happens next has a date that has gone by")
        if not d.get("next") and any(s != "done" for s in seen):
            look.append("next: say what happens next and when. It is the question people call about")

    if kind == "showme":
        S, bad = shots_of(d), d.get("danger")
        if bad and bad not in ("gas", "fire", "electric", "water", "hot"):
            fix.append("danger: gas, fire, electric, water or hot")
        if bad and not dial((d.get("emergency") or {}).get("phone"), land):
            fix.append("danger: give the emergency line the owner confirmed, in emergency: {\"name\", \"phone\"}. Never guess it")
        if d.get("subject") not in (None, "", "machine", "surface"):
            fix.append("subject: machine or surface")
        for i, s in enumerate(S, 1):
            if s.get("show") not in DRAWN:
                fix.append(f"shots: shot {i} must show one of {', '.join(DRAWN)}")
        if len(S) > 4:
            fix.append(f"shots: {len(S)} is too many. Three, and a short video at most")
        elif len(S) != 3 and [s.get("show") for s in S].count("video") + 3 != len(S):
            look.append(f"shots: {len(S)}. Three is what people will do")
        if not d.get("of"):
            look.append("of: say what broke, \"your shower wall\", so the page talks about their problem")
        send = d.get("send") or {}
        if bad in ("gas", "fire"):
            look.append("danger: with gas or fire this page asks for no photos, only the call. If they are in danger now, phone them: do not send a page")
        elif not (send.get("reply") or send.get("email") or send.get("upload")):
            fix.append("send: give at least one way to send the photos: reply, email or upload")
        if send.get("reply") and not c.get("text"):
            fix.append("send: reply is true, so contact needs \"text\": true, and a phone that can receive photos")

    if kind == "steps":
        S = d.get("steps") or []
        if len(S) > 9:
            fix.append(f"steps: {len(S)} is more than nine. Split it into two pages, or offer to do it for them")
        for i, s in enumerate(S, 1):
            t = str(s.get("say", ""))
            if len(re.findall(r"[.!?](?:\s|$)", t)) > 2:
                fix.append(f"steps: step {i} is more than two sentences. One step, one thing to do")
            elif len(t.split()) > 24:
                look.append(f"steps: step {i} has {len(t.split())} words. Under 20 can be read with wet hands")
        if S and not any(s.get("photo") for s in S):
            look.append("photo: no photos at all. A how-to works because people can see it")
        if (d.get("video") or {}).get("seconds", 0) > 60:
            look.append(f"video: {d['video']['seconds']} seconds. Keep it to 60, one job per video")
        if (d.get("video") or {}).get("url") and not d["video"].get("seconds"):
            look.append("video: say how many seconds it is. People press play when they know")

    if kind == "recap":
        cost = d.get("cost") or {}
        n = [amount(x.get("amount")) for x in cost.get("lines") or []]
        if n and None not in n and amount(cost.get("total")) is not None and abs(sum(n) - amount(cost["total"])) > .005:
            fix.append(f"cost: the lines add up to {sum(n):,.2f} and the total says {cost['total']}")
        for i, x in enumerate(d.get("we") or [], 1):
            if not x.get("by"):
                look.append(f"we: line {i} has no date, and the page will say \"No date set\". A promise with a date is what calms people")
        if not cost and any(MONEY.search(t) for w, t in writing):
            look.append("cost: a price is mentioned in the text. Put it in cost so it is easy to find")

    if kind == "callsheet":
        for k, what in (("first", "the first sentence"), ("offer", "what you can give without asking"), ("promised", "what was already promised"), ("said", "their own words"), ("ask", "the one question")):
            if not d.get(k):
                look.append(f"missing: {what}. The sheet says it is not filled in")
        t = [day_of(x.get("when")) for x in d.get("timeline") or []]
        t = [x for x in t if x]
        if t != sorted(t):
            fix.append("timeline: put it in the order it happened")
        if len(str(d.get("first", "")).split()) > 45:
            look.append("first: long for a first sentence. Name what went wrong, once, and stop")
        if re.search(r"(?i)^\s*(?:do|does|did|is|are|was|were|can|could|would|will|have|has)\b", str(d.get("ask", ""))):
            look.append("ask: this can be answered yes or no. A question that starts with what or how gets you further")

    if kind == "help" and web(d.get("url")):
        try:
            q = qr_code(d["url"])
            if q["version"] > 5:
                look.append(f"code: the address is long, so the squares will be small on a sticker. A shorter one scans from further away")
        except ValueError as e:
            fix.append(f"code: {e}")
        if re.search(r"[^\x21-\x7e]", d["url"]):
            fix.append("code: the address has letters some phones cannot read from a code. Use plain letters")
        host = re.sub(r"^www\.", "", re.sub(r"^https://|[/:?#].*$", "", d["url"].lower()))
        if d.get("web") and host not in str(d["web"]).lower().replace(" ", ""):
            look.append(f"web: the words say \"{d['web']}\" and the code goes to {host}. Type both into a phone before you print")
        look.append("code: scan the printed code with your own phone before you hand it out")
    if kind in ("recap", "callsheet") and sum(len(t) for _, t in writing) > (1900 if kind == "recap" else 2300):
        look.append("long: this may run to a second page when printed. Cut what they already know")
    return list(dict.fromkeys(fix)), list(dict.fromkeys(look))


# ---- drawings for "show me": one room, drawn once, seen the way each photo should see it
def room(subject):
    """The whole scene, 1200 by 900. Every color is a token; lines keep one weight however close the view."""
    r = lambda x, y, w, h, f="none", rx=0: f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{f}"/>'
    A, B, C, W = "var(--d1)", "var(--d2)", "var(--d3)", "var(--d0)"
    o = [f'<g stroke="none">{r(-600, -500, 2400, 1240, B)}{r(-600, 740, 2400, 900, C)}</g><path d="M-600 740H1800"/>',
         r(60, 150, 220, 260, W), '<path d="M170 150V410M60 280H280M40 410H300"/>', r(985, 210, 230, 530, W), '<circle cx="1015" cy="490" r="11"/>']
    if subject == "surface":
        o.append(r(380, 130, 480, 610, W))
        o.append(f'<g stroke="none">{r(380, 130, 160, 122, A)}{r(700, 374, 160, 122, A)}{r(380, 618, 160, 122, A)}{r(540, 374, 160, 122, B)}</g>')
        o.append('<path d="' + "".join(f"M{x} 130V740" for x in (540, 700)) + "".join(f"M380 {y}H860" for y in (252, 374, 496, 618)) + '"/>' + r(380, 130, 480, 610))
        o.append('<path class="hot" d="M548 388L588 420L580 446L632 462L650 480L694 490M588 420L624 398L640 380M580 446L560 476"/>')
        o.append(r(880, 640, 170, 100, A) + '<path d="M880 666H1050"/>' + r(905, 678, 118, 48, W) + '<path class="ln" d="M915 691H968M915 702H1000M915 713H985"/>')
    else:
        o.append(r(430, 330, 330, 410, W, 14) + '<path d="M430 420H760"/>' + r(456, 352, 120, 44, B, 6) + '<circle cx="640" cy="375" r="20"/><path d="M640 375L652 363"/><circle cx="706" cy="375" r="9"/>')
        o.append(f'<circle cx="575" cy="570" r="112" fill="{B}"/><circle cx="575" cy="570" r="80" fill="{A}"/><path d="M509 590Q542 566 575 590T641 590"/>')
        o.append('<path d="M760 500H838V250H900V130" stroke-width="13"/>' + r(752, 482, 26, 36, W, 5) + r(824, 492, 28, 22, W, 4))
        o.append('<path class="hot" d="M838 520C826 540 826 552 838 554C850 552 850 540 838 520ZM842 590C832 606 832 616 842 618C852 616 852 606 842 590ZM780 742Q836 716 892 742Q836 770 780 742Z"/>')
        o.append(r(668, 662, 78, 52, W, 4) + '<path class="ln" d="M677 675H712M677 686H736M677 697H728"/>')
    return "".join(o)


VIEW = {"machine": {"whole": (345, 230, 640, 560), "label": (636, 636, 142, 104), "close": (752, 455, 176, 176), "area": (20, 60, 1190, 800), "video": (250, 130, 780, 660)},
        "surface": {"whole": (300, 90, 640, 700), "label": (862, 624, 206, 134), "close": (530, 366, 186, 142), "area": (20, 60, 1190, 800), "video": (250, 70, 780, 720)}}
DRAWN = tuple(VIEW["machine"])


def shot_svg(show, subject, name):
    """One shot as the phone screen should look: the scene, and the corners of a viewfinder around it."""
    x, y, w, h = VIEW[subject][show]
    k = max(w / 400, h / 300)                      # fill a 4 by 3 frame
    W, H = 400 * k, 300 * k
    x, y = x - (W - w) / 2, y - (H - h) / 2
    p, q, s = 26 * k, 26 * k, 44 * k
    a, b, c, d = x + p, y + q, x + W - p, y + H - q
    dim = f'<path class="dim" d="M{x:.1f} {y:.1f}h{W:.1f}v{H:.1f}h{-W:.1f}zM{a:.1f} {b:.1f}V{d:.1f}H{c:.1f}V{b:.1f}z"/>'
    frame = dim + f'<path class="vf" d="M{a:.1f} {b + s:.1f}V{b:.1f}H{a + s:.1f}M{c - s:.1f} {b:.1f}H{c:.1f}V{b + s:.1f}M{c:.1f} {d - s:.1f}V{d:.1f}H{c - s:.1f}M{a + s:.1f} {d:.1f}H{a:.1f}V{d - s:.1f}"/>'
    if show == "video":
        frame += (f'<g class="rec"><circle cx="{c - 26 * k:.1f}" cy="{b + 26 * k:.1f}" r="{11 * k:.1f}"/></g><path class="pan" d="M{x + 110 * k:.1f} {d - 18 * k:.1f}H{x + 280 * k:.1f}M{x + 262 * k:.1f} {d - 32 * k:.1f}L{x + 282 * k:.1f} {d - 18 * k:.1f}L{x + 262 * k:.1f} {d - 4 * k:.1f}"/>')
    return f'<svg class="c-draw" viewBox="{x:.1f} {y:.1f} {W:.1f} {H:.1f}" role="img" aria-label="{E(name)}">{room(subject)}{frame}</svg>'


# ---- the look of each kind when there is no Brand Kit. With one, the builder's colors and type take these places
SANS = '"Avenir Next","Segoe UI Variable Display","Segoe UI",' + SYSTEM
SIGN = '"DIN Alternate","Bahnschrift","Helvetica Neue",' + SYSTEM
PACK = '"Futura","Century Gothic","Avenir Next","Inter Display",' + SYSTEM
BOOK = 'Charter,"Bitstream Charter","Iowan Old Style","Sitka Text",Georgia,"Noto Serif",serif'
DRESS = {"status": (("#ffffff", "#e9f1ec", "#10201a", "#4b5f55", "#0e5a43", "#ffffff"), SIGN, 700), "showme": (("#ffffff", "#f3f2ec", "#15130c", "#57543f", "#ffd21a", "#15130c"), PACK, 800),
         "steps": (("#ffffff", "#e8f3f8", "#0c2430", "#46606c", "#9fd6ee", "#0c2430"), SANS, 700), "recap": (("#ffffff", "#eef3f3", "#12201f", "#4a5c5b", "#0b6368", "#ffffff"), BOOK, 700),
         "help": (("#ffffff", "#f6efed", "#1f1311", "#66524e", "#c93419", "#ffffff"), PACK, 800), "callsheet": (("#ffffff", "#eceeea", "#191b17", "#565a50", "#2f332b", "#ffffff"), SANS, 700)}


def dress(kind):
    (bg, sf, ink, mute, ac, on), head, weight = DRESS[kind]
    c = {"bg": bg, "surface": sf, "ink": ink, "muted": mute, "accent": ac, "accent_ink": on}
    t = wear(c)
    return dict(brand("plain"), screen=t, paper=t, inked=t, body=BOOK if kind == "recap" else SANS, head=head, weight=weight, radius="0px", radius2="0px", tight="-.025em")


def theme_for(kind, file, given=None):
    """The builder's Brand Kit, looked for beside the file and above it, or the kind's own look. Returns (theme, where it came from)."""
    if given == "plain":
        return dress(kind), ""
    here = [Path(file).resolve().parent, Path.cwd()]
    kit = given or next((str(q) for h in here for a in [h, *list(h.parents)[:4]] for q in [a / "Design/System/tokens.json"] if q.is_file()), "")
    if not kit:
        return dress(kind), ""
    t = brand(kit)
    return dict(t, faces=t["faces"] if len(t["faces"]) < 400_000 else "", logo=t["logo"] if len(t["logo"]) < 300_000 else ""), str(kit)


CARE_CSS = """
body{font-size:19px;line-height:1.48}
.c-in{max-width:1240px;margin:0 auto;padding-left:max(20px,4vw);padding-right:max(20px,4vw)}
.c-f{background:var(--fill);color:var(--onfill)}.c-f a{color:inherit}
.c-bar{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:4px 24px;padding-top:18px;padding-bottom:14px;font-size:18px;line-height:1.3}
.c-bar b{font:var(--wh) 21px/1.2 var(--fh);letter-spacing:-.01em}.c-bar .logo{display:block;max-height:54px;max-width:min(230px,56vw);width:auto;height:auto}
.c-big{font:var(--wh) var(--sz,48px)/.94 var(--fh);letter-spacing:var(--tight);margin:0;overflow-wrap:break-word;text-wrap:balance}
.c-h{font:var(--wh) clamp(27px,3.4vw,40px)/1.08 var(--fh);letter-spacing:-.02em;margin:0;text-wrap:balance;overflow-wrap:break-word}
.c-p{margin:0;overflow-wrap:break-word}.c-l{list-style:none;margin:0;padding:0}
.c-btns{display:flex;flex-wrap:wrap;gap:12px}
.c-b{display:inline-flex;align-items:center;justify-content:center;min-height:62px;padding:12px 30px;font:700 21px/1.2 var(--fb);text-decoration:none;text-align:center;background:var(--fill);color:var(--onfill);border:2px solid var(--fill);border-radius:max(var(--r2),4px);cursor:pointer}
.c-b.o{background:transparent;color:var(--ink);border-color:var(--ink)}
.c-f .c-b{background:var(--onfill);color:var(--fill);border-color:var(--onfill)}.c-f .c-b.o{background:transparent;color:var(--onfill)}
.c-b:hover{text-decoration:underline;text-underline-offset:5px;text-decoration-thickness:2px}:focus-visible{outline:4px solid var(--ink);outline-offset:3px}.c-f :focus-visible{outline-color:var(--onfill)}
.c-reach{padding-top:clamp(40px,6vw,84px);padding-bottom:clamp(40px,6vw,76px)}
.c-tel{display:inline-block;font:var(--wh) min(clamp(42px,11.4vw,118px),calc(152vw/var(--n,14)))/1.02 var(--fh);letter-spacing:-.035em;text-decoration:none;white-space:nowrap;padding:12px 0 14px;font-variant-numeric:lining-nums proportional-nums}.c-p,.c-l li{text-wrap:pretty}
.c-reach .c-btns{margin:10px 0 18px}
.c-foot{padding-top:22px;padding-bottom:34px;font-size:18px;color:var(--mute)}
.nb{white-space:nowrap}.c-pl .c-tel{color:var(--ink)}
.c-note{background:var(--ink);color:var(--bg);padding:16px 0;font-weight:600}
@media(max-width:700px){.c-b{flex:1 1 100%}}
@media print{body{font-size:12pt;line-height:1.35;zoom:1}.c-in{max-width:none;padding-left:0;padding-right:0}.c-f>.c-in,.c-f.c-in{padding-left:.22in;padding-right:.22in}.c-bar{padding-top:8px;padding-bottom:6px;font-size:11pt}.c-bar b{font-size:13pt}.c-big{font-size:32pt}.c-h{font-size:16pt}
.c-btns,.c-note.live{display:none!important}.c-bar .logo{max-height:38px;background:var(--lg);padding:4px 8px}.c-tel{font-size:26pt;padding:2px 0}.c-reach{padding-top:14px;padding-bottom:14px;break-inside:avoid}.c-foot{display:none}.c-foot.pv{display:block;font-size:10pt;padding:8px 0 0}figure,li{break-inside:avoid}}
"""


def fill(t, **k):
    for a, b in k.items():
        t = t.replace("{" + a + "}", str(b))
    return t


def big(text, share=.9, most=132, tall=17):
    """The size of a huge line: as large as its longest word lets it be on a phone, and no larger than suits a wide screen."""
    n = max([len(x) for x in str(text).split(" ")] + [4])
    long = len(str(text))
    vw = min(tall if long < 26 else 13 if long < 44 else 11, 90 / (n * .6))
    return f"--sz:clamp(34px,{vw:.1f}vw,{min(most, int(1240 * share / (n * .6)), most if long < 26 else int(most * .8) if long < 44 else int(most * .62))}px)"


def bar(d, theme, right="", lang="en"):
    who = theme["logo"] or f"<b>{E(d['business'])}</b>"
    inner = f'<div class="c-in c-bar">{who}' + (f"<span>{right}</span>" if right else "") + "</div>"
    return inner, bool(theme["logo"])


def top(d, theme, inside_html, right="", css=""):
    """The colored opening. A logo sits on the page's own ground above it, because a logo is drawn for that ground."""
    b, own = bar(d, theme, right)
    return (f'<div class="c-lg">{b}</div>' if own else "") + f'<header class="c-f {css}">{"" if own else b}{inside_html}</header>'


def reach(d, w, ask, ask0, css="c-f", extra=""):
    """Who to call, with the number as the largest thing there. It dials."""
    c, land = d["contact"], d.get("country", "US")
    tel, name = dial(c.get("phone"), land), str(c.get("name") or "").split(" ")[0]
    line = fill(w[ask], a=c["name"]) if c.get("name") else w[ask0]
    more = [x for x in (c.get("role") and f"{c['name']} {c['role']}." if c.get("name") else "", c.get("hours") and str(c["hours"]).rstrip(".") + ".") if x]
    b = [f'<a class="c-b" href="tel:{tel}">{E(fill(w["calln"], a=name) if name else w["call"])}</a>']
    if c.get("text"):
        b.append(f'<a class="c-b o" href="sms:{tel}">{E(fill(w["textn"], a=name) if name else w["text"])}</a>')
    if mail(c.get("email")):
        b.append(f'<a class="c-b o" href="mailto:{E(mail(c["email"]))}">{E(w["email"])}</a>')
    return (f'<section class="{css}"><div class="c-in c-reach"><h2 class="c-h">{E(line)}</h2><a class="c-tel" style="--n:{max(10, len(str(c["phone"])))}" href="tel:{tel}">{E(c["phone"])}</a>'
            f'<div class="c-btns">{"".join(b)}</div>' + (f'<p class="c-p">{E(" ".join(more))}</p>' if more else "") + extra + "</div></section>")


def linked(d, css="c-b o"):
    x = d.get("link") or {}
    return f'<a class="{css}" href="{E(web(x["url"]))}" rel="noopener noreferrer">{E(x.get("label") or x["url"])}</a>' if web(x.get("url")) else ""


def img(x, alt, ratio=None):
    """A photo at its own shape, held between tall and wide so one odd photo does not break the page."""
    r = ratio or (max(.8, min(1.6, x["w"] / x["h"])) if x["w"] and x["h"] else 1.333)
    return f'<img src="{x["src"]}" alt="{E(alt)}" style="aspect-ratio:{r:.3f}">'


def items(xs, css="c-l"):
    return f'<ul class="{css}">' + "".join(f"<li>{E(x)}</li>" for x in xs) + "</ul>"


def upper(s):
    return s[:1].upper() + s[1:]


# ---- where is my job. This page is the line on a station wall: stops behind you, the one you are at, stops ahead
CSS_STATUS = """
.s-top{display:grid;gap:26px}.s-w{padding-top:clamp(20px,5vw,64px)}
.s-job{font:600 clamp(21px,2.2vw,27px)/1.25 var(--fb);margin:0 0 12px}.s-say{font-size:clamp(21px,2.2vw,26px);line-height:1.35;margin:20px 0 0;font-weight:600}
.s-dots{display:flex;gap:8px;margin:26px 0 0;max-width:440px}.s-dots i{height:12px;flex:1;border:2px solid var(--onfill);border-radius:99px}.s-dots i.on{background:var(--onfill)}
.s-pic{margin:0}.s-pic img{display:block;width:100%;height:auto;object-fit:cover}.s-pic figcaption{padding:12px max(20px,4vw) 22px;font-size:18px}
.s-line{list-style:none;margin:0;padding:clamp(44px,6vw,92px) 0 clamp(30px,5vw,70px)}
.s-line li{display:grid;grid-template-columns:22px minmax(0,1fr);gap:0 20px;position:relative;padding-bottom:44px}
.s-line li:before{content:"";position:absolute;left:7px;top:10px;bottom:-10px;width:8px;background:var(--go)}.s-line li.now:before,.s-line li.next:before{background:repeating-linear-gradient(var(--go) 0 8px,transparent 8px 18px)}.s-line li:last-child:before{display:none}
.s-line i{width:22px;height:22px;border-radius:50%;background:var(--go);position:relative;margin-top:5px}.s-line .next i{background:var(--bg);border:5px solid var(--go)}.s-line .now i{box-shadow:0 0 0 6px var(--bg),0 0 0 11px var(--go)}
.s-line h3{font:var(--wh) 27px/1.12 var(--fh);letter-spacing:-.02em;margin:0 0 4px}.s-line p{margin:0 0 6px;max-width:46ch}.s-line .bd{grid-column:2}.s-line .dt{color:var(--ink2);font-weight:600;padding-top:2px}.s-line .slip{border-left:4px solid var(--red);padding-left:14px;margin:10px 0}
.s-line .tag{display:inline-block;background:var(--fill);color:var(--onfill);font:700 18px/1 var(--fb);padding:7px 12px;margin:0 0 10px}
.s-line figure{grid-column:2;margin:14px calc(-1*max(20px,4vw)) 0 0}.s-line img{display:block;width:100%;height:auto;object-fit:cover}.s-line figcaption{font-size:18px;color:var(--ink2);padding:10px 20px 0 0}
.s-next{background:var(--bg2);padding:clamp(40px,6vw,80px) 0}.s-next .g{display:grid;gap:34px}.s-next .c-h{font:600 clamp(21px,2vw,24px)/1.25 var(--fb);letter-spacing:0}.s-next .wh{font:var(--wh) clamp(30px,4vw,50px)/1.06 var(--fh);letter-spacing:-.025em;margin:14px 0 12px;text-wrap:balance}.s-next p{font-size:21px;max-width:44ch;margin:0}
.s-next .c-l li{font-size:21px;padding:12px 0;border-top:2px solid var(--ink)}.s-next .c-l{margin-top:14px}.s-next .c-b{margin-top:22px}
@media(min-width:900px){.s-top{grid-template-columns:minmax(0,1fr) minmax(0,1.08fr);gap:0 40px;padding-left:max(4vw,calc((100% - 1240px)/2 + 4vw))}.s-top .s-w{padding-left:0;padding-bottom:74px}.s-pic{display:flex;flex-direction:column;margin-top:6px}.s-pic img{flex:1;min-height:500px;max-height:660px}.s-pic figcaption{padding:14px 20px 20px 0}
.s-line li{grid-template-columns:230px 22px minmax(0,1fr) minmax(0,310px);gap:0 34px;padding-bottom:42px}.s-line li:before{left:271px}.s-line .dt{grid-column:1;grid-row:1;text-align:right;font-size:20px;padding-top:3px}.s-line i{grid-column:2;grid-row:1}.s-line .bd{grid-column:3;grid-row:1}.s-line h3{font-size:36px}.s-line figure{grid-column:4;grid-row:1;margin:4px 0 0}.s-line h3{margin-top:-2px}.s-next .g{grid-template-columns:minmax(0,7fr) minmax(0,4fr);gap:70px}}
@media print{.s-top{grid-template-columns:minmax(0,1fr) 2.6in;gap:0 .2in}.s-top{padding-left:0}.s-top .s-w{padding:6px .22in 12px}.s-pic{margin:8px 0 0}.s-pic img{min-height:0;max-height:1.9in}.s-pic figcaption{font-size:9.5pt;padding:4px 0 6px}.s-job,.s-say{font-size:12.5pt;margin:4px 0}.s-line{padding:16px 0 6px}.s-line li{grid-template-columns:1.6in 22px minmax(0,1fr) 1.2in;gap:0 .16in;padding-bottom:9px}.s-line li:before{left:calc(1.76in + 7px)}.s-line .dt{grid-column:1;grid-row:1;text-align:right;font-size:10.5pt}.s-line i{grid-column:2;grid-row:1}.s-line .bd{grid-column:3;grid-row:1}.s-line figure{grid-column:4;grid-row:1;margin:0}.s-line figcaption{font-size:9pt;padding:3px 0 0}.s-line h3{font-size:14pt}.s-next{padding:10px .22in}.s-next .g{grid-template-columns:3fr 2fr;gap:.3in}.s-next p,.s-next .c-l li{font-size:11.5pt;padding:3px 0}.s-next .wh{font-size:15pt;margin:4px 0}}
"""
JS_STATUS = """
{const o=document.getElementById('old'),now=Date.now(),u=new Date(o.dataset.u).getTime(),n=Math.floor((now-u)/864e5),past=o.dataset.due.split(' ').some(d=>d&&now>new Date(d+'T23:59:59').getTime());
if(n>+o.dataset.max){o.querySelector('b').textContent=o.dataset.old.replace('{n}',n);o.hidden=false}else if(past){o.querySelector('b').textContent=o.dataset.past;o.hidden=false}}
"""


def make_status(d, w, lang, now, theme, pic):
    S, today = d["stages"], now.date()
    say = lambda v, t=False: told(v, lang, today, t)
    at = next((i for i, s in enumerate(S) if s["state"] == "now"), None)
    over = all(s["state"] == "done" for s in S)
    s = S[at] if at is not None else S[-1] if over else S[0]
    u = day_of(d["updated"])

    def when(x):
        st = x["state"]
        return upper(fill(w["d_" + st], a=say(x["date"], True))) if x.get("date") else w[{"done": "nodone", "now": "nonow", "next": "nonext"}[st]]

    def slip(x):
        if not x.get("was"):
            return ""
        t = fill(w["slip_done" if x["state"] == "done" and x.get("date") else "slip_new" if x.get("date") else "slip_none"], a=say(x["was"], True), b=say(x.get("date"), True))
        return f'<p class="slip">{E(t)}{" " + E(x["why"]) if x.get("why") else ""}</p>'

    due = " ".join(day_of(x["date"])[0].isoformat() for x in S if x["state"] != "done" and day_of(x.get("date")))
    n = (now - datetime.combine(u[0], datetime.strptime(u[1] or "23:59", "%H:%M").time())).days
    note = "" if over else (f'<div class="c-note live" id="old" data-u="{u[0].isoformat()}T{u[1] or "23:59"}:00" data-due="{due}" data-max="{STALE}" data-old="{E(w["old"])}" data-past="{E(w["past"])}"{"" if n > STALE else " hidden"}>'
                            f'<div class="c-in"><b>{E(fill(w["old"], n=max(n, STALE + 1)))}</b> {E(w["old2" if d["contact"].get("text") else "old2c"])}</div></div>')
    head = s["name"] if not over else w["all"]
    where = fill(w["stage"], a=S.index(s) + 1, b=len(S)) + ". " + (when(s) if not over else when(S[-1])) + "." if at is not None or over else f'{w["notyet"]}. {when(s)}.'
    hero_pic = pic(s) if s.get("photo") else None
    o = [note, top(d, theme, f'<div class="{"s-top" if hero_pic else "c-in"}"><div class="{"s-w c-in" if hero_pic else "s-w"}"{"" if hero_pic else " style=padding-bottom:60px"}><p class="s-job">{E(d["job"])}</p><h1 class="c-big" style="{big(head, .52 if hero_pic else .9, 128)}">{E(head)}</h1><p class="s-say">{E(where)}</p>'
                         f'<div class="s-dots" aria-hidden="true">{"".join("<i" + (" class=on" if x["state"] != "next" else "") + "></i>" for x in S)}</div></div>'
                         + (f'<figure class="s-pic">{img(hero_pic, s.get("caption") or s["name"])}{"<figcaption>" + E(s["caption"]) + "</figcaption>" if s.get("caption") else ""}</figure>' if hero_pic else "") + "</div>", E(fill(w["updated"], a=say(d["updated"]))))]
    o.append(f'<main><div class="c-in"><h2 class="vh">{E(w["how"])}</h2><ol class="s-line">')
    for x in S:
        p = pic(x) if x.get("photo") and x is not s else None
        o.append(f'<li class="{x["state"]}"><i></i><p class="dt">{E(when(x))}</p><div class="bd">' + (f'<span class="tag">{E(w["here"])}</span>' if x["state"] == "now" else "") + f'<h3>{E(x["name"])}</h3>{slip(x)}' + (f'<p>{E(x["note"])}</p>' if x.get("note") else "") + "</div>"
                 + (f'<figure>{img(p, x.get("caption") or x["name"])}{"<figcaption>" + E(x["caption"]) + "</figcaption>" if x.get("caption") else ""}</figure>' if p else "") + "</li>")
    o.append("</ol></div>")
    nx, you = d.get("next") or {}, d.get("you") or []
    if nx or you or linked(d):
        o.append('<section class="s-next"><div class="c-in g">' + (f'<div><h2 class="c-h">{E(w["nextis"])}</h2>' + (f'<p class="wh">{E(upper(say(nx["when"])))}</p>' if nx.get("when") else "") + f'<p>{E(nx.get("what"))}</p>' + (linked(d) if not you else "") + "</div>" if nx else "")
                 + (f'<div><h2 class="c-h">{E(w["you"])}</h2>{items(you)}{linked(d)}</div>' if you else "") + ("" if nx or you else f"<div>{linked(d)}</div>") + "</div></section>")
    o.append("</main>" + reach(d, w, "ask", "ask0"))
    return f'{d["job"]}: {head}', "".join(o), CSS_STATUS, "" if over else JS_STATUS


# ---- show me. This page is the back of a disposable camera, and the three shots are frames on its film
CSS_SHOWME = """
.m-h{padding-top:clamp(26px,5vw,70px);padding-bottom:clamp(34px,5vw,70px)}.m-h .c-big{max-width:11ch}.m-h p{font-size:clamp(22px,2.4vw,29px);line-height:1.3;font-weight:600;margin:20px 0 0;max-width:30ch}
.m-alarm{background:#a2231a;color:#fff;padding:clamp(28px,5vw,64px) 0}.m-alarm .c-big{max-width:16ch}.m-alarm p{font-size:clamp(22px,2.4vw,28px);line-height:1.36;margin:20px 0 24px;max-width:36ch;font-weight:600}.m-alarm .c-b{background:#fff;color:#8e1a12;border-color:#fff;min-height:84px;font-size:clamp(23px,2.6vw,32px)}.m-alarm .c-b.o{background:transparent;color:#fff}.m-alarm :focus-visible{outline-color:#fff}
.m-film{background:var(--ink);color:var(--bg);--hole:var(--num);padding:0;position:relative}
.m-film ol{list-style:none;margin:0;padding:0 46px;position:relative}.m-film ol:before,.m-film ol:after{content:"";position:absolute;top:0;bottom:0;width:20px;background:repeating-linear-gradient(transparent 0 11px,var(--hole) 11px 35px,transparent 35px 46px)}.m-film ol:before{left:13px}.m-film ol:after{right:13px}
.m-film li{padding:22px 0 34px}.m-film .no{display:flex;align-items:baseline;gap:14px;font:var(--wh) 28px/1.1 var(--fh);letter-spacing:-.01em;margin:0 0 14px}.m-film .no b{font-size:58px;line-height:.9;letter-spacing:-.04em;color:var(--num)}
.m-film li p{margin:14px 0 0;font-size:21px;line-height:1.42;max-width:32ch}
.c-draw{display:block;width:100%;height:auto;background:var(--d2)}.c-draw *{vector-effect:non-scaling-stroke;stroke-linejoin:round;stroke-linecap:round}.c-draw{stroke:#1a1a17;stroke-width:2.5;fill:none}.c-draw [stroke=none] *{stroke:none}
.c-draw .hot{stroke:#c3200f;stroke-width:5;fill:none}.c-draw .ln{stroke-width:3}.c-draw .vf{stroke:#1a1a17;stroke-width:6;stroke-linecap:square;stroke-linejoin:miter}.c-draw .dim{fill:#1a1a17;fill-opacity:.2;stroke:none}.c-draw .rec circle{fill:#c3200f;stroke:#fff}.c-draw .pan{stroke-width:7;stroke:#c3200f}
.m-two{display:grid;gap:52px;padding-top:clamp(44px,6vw,90px);padding-bottom:clamp(44px,6vw,90px)}.m-dont li{font-size:21px;line-height:1.38;padding:14px 0 14px 46px;border-top:2px solid var(--ink);position:relative}.m-dont li:before,.m-dont li:after{content:"";position:absolute;left:4px;top:27px;width:26px;height:5px;background:var(--red);transform:rotate(45deg)}.m-dont li:after{transform:rotate(-45deg)}.m-dont ul{margin:16px 0 18px}.m-two p{font-size:21px;margin:0;max-width:34ch}
.m-send p{margin:14px 0 20px}.m-after{background:var(--ink);color:var(--bg)}.m-after p{margin:0;padding:22px 0;font-size:22px;font-weight:600}
@media(min-width:900px){.m-film ol{display:grid;grid-template-columns:repeat(var(--k),minmax(0,1fr));gap:0 34px;padding:52px max(4vw,calc((100% - 1240px)/2 + 4vw)) 56px}.m-film ol:before,.m-film ol:after{left:0;right:0;width:auto;height:20px;bottom:auto;top:14px;background:repeating-linear-gradient(90deg,transparent 0 11px,var(--hole) 11px 35px,transparent 35px 46px)}.m-film ol:after{top:auto;bottom:14px}.m-film li{padding:18px 0 6px;display:grid;grid-row:span 3;grid-template-rows:subgrid;grid-template-columns:minmax(0,1fr);align-content:start}.m-film .no{align-self:end}.m-two{grid-template-columns:minmax(0,7fr) minmax(0,5fr);gap:90px}.m-h{display:grid;grid-template-columns:minmax(0,8fr) minmax(0,4fr);align-items:end;gap:40px}}
@media print{.m-film{background:#fff;color:var(--ink);--num:var(--ink)}.m-film ol{display:grid;grid-template-columns:repeat(var(--k),minmax(0,1fr));gap:0 .16in;padding:10px 0}.m-film ol:before,.m-film ol:after{display:none}.m-film .no{font-size:13pt;margin-bottom:5px}.m-film .no b{font-size:24pt}.m-film li{padding:4px 0}.m-film li p,.m-two p,.m-dont li{font-size:11.5pt;margin:6px 0 0}.m-h{padding-top:4px;padding-bottom:14px}.m-h p{font-size:13pt;margin-top:6px}.m-two{grid-template-columns:3fr 2fr;gap:.3in;padding-top:12px;padding-bottom:12px}.m-dont li{padding:5px 0 5px 34px;margin:0}.m-dont li:before,.m-dont li:after{top:13px;width:18px;height:3px}.m-dont ul{margin:6px 0}.m-alarm{padding:14px .22in}.m-alarm p{font-size:13pt;margin:6px 0}.m-alarm .c-btns{display:flex!important}.m-alarm .c-b{min-height:0;font-size:15pt;padding:6px 14px}.m-after{background:#fff;color:var(--ink)}.m-after p{padding:8px 0;font-size:12pt}}
"""


def make_showme(d, w, lang, now, theme, pic):
    c, land, bad, sub = d["contact"], d.get("country", "US"), d.get("danger"), d.get("subject") or "machine"
    tel, S = dial(c["phone"], land), shots_of(d)
    fill_ = theme["screen"]["--fill"]
    ink, bg = theme["screen"]["--ink"], theme["screen"]["--bg"]
    vars_ = f'--num:{readable(fill_, ink)};--d0:#fff;--d1:{blend("#ffffff", fill_, .62)};--d2:{blend("#ffffff", fill_, .13)};--d3:{blend(blend("#ffffff", fill_, .3), "#8a8a80", .22)}'
    o = []
    alarm = ""
    if bad:
        e = d["emergency"]
        a, b = w["d_" + bad]
        alarm = (f'<section class="m-alarm"><div class="c-in"><h1 class="c-big" style="{big(a, .8, 104, 13)}">{E(a)}</h1><p>{E(b)}{" " + E(w["nophotos"]) if bad in ("gas", "fire") else ""}</p><div class="c-btns"><a class="c-b" href="tel:{dial(e["phone"], land)}"><span>{E(e.get("name") or w["emergency"])}: <span class="nb">{E(e["phone"])}</span></span></a>'
                 f'<a class="c-b o" href="tel:{tel}"><span>{E(w["then"])}: <span class="nb">{E(c["phone"])}</span></span></a></div></div></section>')
    if bad in ("gas", "fire"):
        b, own = bar(d, theme)
        return w["d_" + bad][0], f'<div class="c-lg">{b}</div><main>{alarm}</main>' + reach(d, w, "ask", "ask0", "c-pl"), CSS_SHOWME, ""
    photos = [s for s in S if s["show"] != "video"]
    film = len(S) > len(photos)
    count = (fill(w["nshots"], n=len(photos)) if len(photos) != 1 else w["nshot1"]) + (w["nvid"] if film else "")
    title, tag = d.get("title") or w["t_showme"], "h2" if bad else "h1"
    head = f'<div class="c-in m-h"><{tag} class="c-big" style="{big(title, .66, 120, 15)}">{E(title)}</{tag}><p>{E(fill(w["sub_showme"], n=count))}</p></div>'
    if bad:
        b, own = bar(d, theme)
        o += [f'<div class="c-lg">{b}</div>', alarm, f'<div class="m-after"><div class="c-in"><p>{E(w["after"])}</p></div></div><section class="c-f">{head}</section>']
    else:
        o.append(top(d, theme, head))
    o.append(f'<main><section class="m-film"><ol style="--k:{len(S)}">')
    n = 0
    for s in S:
        n += s["show"] != "video"
        t, say = w["s_label_surface"] if s["show"] == "label" and sub == "surface" else w["s_" + s["show"]]
        t, say = s.get("title") or t, s.get("say") or fill(say, of=d.get("of") or w["it"])
        o.append(f'<li><h2 class="no"><b>{n if s["show"] != "video" else "+"}</b>{E(t)}</h2>{shot_svg(s["show"], sub, t)}<p>{E(say)}</p></li>')
    o.append(f'</ol></section><div class="c-in m-two"><section class="m-dont"><h2 class="c-h">{E(w["dont"])}</h2>{items(w["donts"])}<p>{E(w["dont2"])}</p></section>')
    send, b = d.get("send") or {}, []
    if send.get("reply"):
        b.append(f'<a class="c-b" href="sms:{tel}">{E(w["sendtext"])}</a>')
    if web(send.get("upload")):
        b.append(f'<a class="c-b{" o" if b else ""}" href="{E(web(send["upload"]))}" rel="noopener noreferrer">{E(w["sendup"])}</a>')
    if mail(send.get("email")):
        b.append(f'<a class="c-b{" o" if b else ""}" href="mailto:{E(mail(send["email"]))}?subject={E(w["mail"].replace(" ", "%20"))}">{E(w["sendmail"])}</a>')
    o.append(f'<section class="m-send"><h2 class="c-h">{E(w["send"])}</h2>' + (f'<p>{E(w["sendhow"])}</p>' if send.get("reply") else "<p></p>") + f'<div class="c-btns">{"".join(b)}</div>' + "".join(f'<p class="p">{E(x)}</p>' for x in (mail(send.get("email")), web(send.get("upload"))) if x) + "</section></div></main>")
    o.append(reach(d, w, "ask", "ask0"))
    return title, f'<div style="{vars_}">' + "".join(o) + "</div>", CSS_SHOWME, ""


# ---- steps. This page is the card in the seat pocket: numbered panels, a picture and one line each
CSS_STEPS = """
.t-h{padding-top:clamp(22px,4vw,56px);padding-bottom:clamp(30px,4.4vw,60px)}.t-h .g{display:grid;gap:24px}.t-h p{font-size:clamp(21px,2.2vw,26px);line-height:1.35;margin:clamp(20px,3vw,34px) 0 0;max-width:34ch;text-wrap:pretty}
.t-need h2{font:700 20px/1.2 var(--fb);margin:0 0 6px}.t-need li{font-size:20px;padding:9px 0;border-top:2px solid currentColor}
.t-s{list-style:none;margin:0;padding:3px 0;display:grid;gap:3px;background:var(--ink)}.t-s li{position:relative;background:var(--bg)}
.t-s img{display:block;width:100%;height:auto;object-fit:cover}.t-s .no{position:absolute;left:0;top:0;min-width:84px;height:84px;display:grid;place-items:center;font:var(--wh) 54px/1 var(--fh);letter-spacing:-.04em;background:var(--ink);color:var(--bg);z-index:1}
.t-s p{margin:0;padding:18px max(20px,4vw) 30px;font-size:24px;line-height:1.32;font-weight:600;text-wrap:pretty;max-width:34ch}
.t-s li.bare{background:var(--fill);color:var(--onfill);padding-top:84px}.t-s li.bare p{font:var(--wh) clamp(32px,8.4vw,44px)/1.1 var(--fh);letter-spacing:-.02em;padding-top:30px;padding-bottom:40px}
.t-v{display:flex;align-items:center;gap:22px;text-decoration:none;color:var(--ink);padding-top:26px;padding-bottom:26px;min-height:62px}.t-v span{font:var(--wh) clamp(28px,4vw,46px)/1.05 var(--fh);letter-spacing:-.02em}.t-v small{display:block;font:500 19px/1.3 var(--fb);letter-spacing:0;margin-top:4px}.t-v i{flex:none;width:72px;height:72px;border-radius:50%;background:var(--ink);display:grid;place-items:center}.t-v i:before{content:"";border:solid transparent;border-width:14px 0 14px 24px;border-left-color:var(--bg);margin-left:6px}
.t-b{background:var(--bg2)}.t-stop{padding-top:clamp(34px,5vw,64px);padding-bottom:clamp(34px,5vw,64px)}.t-stop li{font-size:22px;padding:12px 0 12px 22px;border-left:8px solid var(--red);margin-top:16px;line-height:1.35}
@media(min-width:760px){.t-b .c-in{display:grid;grid-template-columns:repeat(2,minmax(0,auto));justify-content:space-between;align-items:center;gap:0 60px}.t-v{order:2}.t-s{display:grid;grid-template-columns:repeat(6,minmax(0,1fr))}.t-s li{grid-column:span 2}.t-s.k1 li{grid-column:span 6}.t-s li.half{grid-column:span 3}.t-s p{padding:20px 26px 30px;font-size:23px}.t-s li.bare p{font-size:clamp(30px,3.6vw,52px);max-width:16ch}.t-h .g{grid-template-columns:minmax(0,8fr) minmax(0,4fr);gap:60px;align-items:end}}
@media print{.t-h{padding-top:4px;padding-bottom:12px}.t-h .g{grid-template-columns:3fr 2fr;gap:.25in}.t-h p{font-size:12pt;margin-top:6px}.t-need h2,.t-need li{font-size:11pt;padding:2px 0}.t-s{grid-template-columns:repeat(6,minmax(0,1fr));gap:2px;padding:2px 0}.t-s li{grid-column:span 2}.t-s li.half{grid-column:span 3}.t-s img{height:1.5in}.t-s .no{min-width:34px;height:34px;font-size:18pt}.t-s p{font-size:11.5pt;padding:6px 9px 9px}.t-s li.bare{padding-top:30px}.t-s li.bare p{font-size:15pt;padding:9px}.t-v{display:none}.t-stop{padding:10px 0 4px}.t-stop li{font-size:11.5pt;padding:3px 0 3px 12px;margin-top:5px}}
"""


def make_steps(d, w, lang, now, theme, pic):
    S, v = d["steps"], d.get("video") or {}
    need = f'<div class="t-need"><h2>{E(w["need"])}</h2>{items(d["need"])}</div>' if d.get("need") else ""
    o = [top(d, theme, f'<div class="c-in t-h"><div class="g"><div><h1 class="c-big" style="{big(d["title"], .62, 132, 17)}">{E(d["title"])}</h1>' + (f'<p>{E(d["intro"])}</p>' if d.get("intro") else "") + f"</div>{need}</div></div>"), f'<main><ol class="t-s k{len(S)}">']
    left = len(S) % 3 if len(S) > 1 else 0         # two or four end on a pair; one left over is never alone
    pairs = {2: 2, 1: 4}.get(left, 0)
    first = len(S) - pairs
    for i, s in enumerate(S):
        half = i >= first
        cls = " ".join(x for x in ("half" if half and len(S) > 1 else "", "" if s.get("photo") else "bare") if x)
        o.append(f'<li{" class=" + chr(34) + cls + chr(34) if cls else ""}><span class="no" aria-hidden="true">{i + 1}</span>' + (img(pic(s), s.get("alt") or fill(w["step"], n=i + 1), 1.5 if half else 1.333) if s.get("photo") else "") + f'<p>{E(s["say"])}</p></li>')
    o.append("</ol>")
    o.append('<div class="t-b"><div class="c-in">')
    if web(v.get("url")):
        o.append(f'<a class="t-v" href="{E(web(v["url"]))}" rel="noopener noreferrer"><i></i><span>{E(w["watch"])}' + (f'<small>{E(fill(w["secs"], n=v["seconds"]))}</small>' if v.get("seconds") else "") + "</span></a>")
    if d.get("stop"):
        o.append(f'<section class="t-stop"><h2 class="c-h">{E(w["stop"])}</h2>{items(d["stop"])}</section>')
    o.append("</div></div></main>" + reach(d, w, "stuck", "stuck0"))
    return d["title"], "".join(o), CSS_STEPS, ""


# ---- recap. This page is the job sheet left on the kitchen counter: big type, dates down the side
CSS_RECAP = """
.r-p{border-top:16px solid var(--fill)}.r-top{margin-bottom:clamp(34px,5vw,72px)}.r-l .c-in{margin-left:0}.r-h{padding:clamp(16px,4vw,54px) max(20px,4vw) clamp(26px,4vw,52px)}.r-h .c-big{max-width:12ch}.r-1{padding:26px max(20px,4vw) 32px}.r-1 h2{font:600 21px/1.2 var(--fb);letter-spacing:0;margin:0 0 10px}.r-1 b{display:block;font:var(--wh) clamp(34px,4.2vw,60px)/1.03 var(--fh);letter-spacing:-.025em;text-wrap:balance}.r-1 p{margin:16px 0 0;font-size:clamp(21px,2vw,25px);line-height:1.35;max-width:26ch}.r-h p{margin:16px 0 0;font-size:21px;color:var(--ink2)}
.r-s{border-top:3px solid var(--ink);padding:20px 0 clamp(34px,4vw,54px);display:grid;gap:10px 40px}.r-s .c-h{font-size:clamp(25px,2.6vw,32px)}.r-s li,.r-s p{font-size:21px;line-height:1.42;margin:0}.r-say li{padding:7px 0;max-width:46ch}.r-ag li{font:600 clamp(24px,2.9vw,34px)/1.28 var(--fh);padding:8px 0;letter-spacing:-.01em;max-width:34ch}
.r-do li{display:grid;gap:2px 30px;padding:16px 0;border-top:1px solid var(--mute)}.r-do li:first-child{border-top:0;padding-top:4px}.r-do b{font:var(--wh) 25px/1.16 var(--fh);letter-spacing:-.015em;color:var(--go)}.r-do li.no b{color:var(--red)}.r-do small{display:block;font-size:18px;color:var(--mute)}
.r-tick li{grid-template-columns:34px minmax(0,1fr)}.r-tick li:before{content:"";width:28px;height:28px;border:3px solid var(--ink);margin-top:2px;grid-row:1/3}.r-tick li span,.r-tick li b{grid-column:2}
.r-c{width:100%}table.r-c td{font-size:21px}.r-c td{padding:11px 0;white-space:normal;vertical-align:baseline;border-bottom:1px solid var(--mute)}.r-c td:last-child{white-space:nowrap;padding-left:20px}table.r-c tr.t td{font:var(--wh) 34px/1.1 var(--fh);border-bottom:0;padding-top:16px}.r-s .r-n{margin-top:6px;color:var(--ink2)}
.r-w{margin-top:20px!important;font-weight:600}
@media(min-width:860px){.r-top{display:grid;grid-template-columns:minmax(0,7fr) minmax(0,5fr);padding-left:max(0px,calc((100% - 1240px)/2))}.r-1{display:flex;flex-direction:column;justify-content:flex-end;padding:60px 4vw 52px}.r-top:not(:has(.r-1)){display:block}.r-s{grid-template-columns:270px minmax(0,1fr)}.r-do li{grid-template-columns:minmax(0,300px) minmax(0,1fr)}.r-do.r-tick li{grid-template-columns:50px minmax(0,280px) minmax(0,1fr);gap:2px 0}.r-tick li b{grid-column:2;padding-right:24px}.r-tick li span{grid-column:3;grid-row:1}.r-tick li span:only-child{grid-column:2/4}}
@media print{.r-p{border-top-width:9px}.r-top{display:grid;grid-template-columns:minmax(0,7fr) minmax(0,5fr);margin-bottom:14px;padding:0}.r-h{padding:6px 10px 12px 0}.r-h .c-big{font-size:27pt}.r-h p{font-size:12.5pt;margin-top:5px}.r-1{padding:14px .2in;display:flex;flex-direction:column;justify-content:flex-end}.r-1 h2{font-size:12pt;margin:0 0 3px}.r-1 b{font-size:20pt}.r-1 p{font-size:13pt;margin-top:5px}.r-s{grid-template-columns:1.55in minmax(0,1fr);padding:8px 0 12px;border-top-width:2px;gap:2px .2in;break-inside:avoid}.r-s .c-h{font-size:13pt}.r-s li,.r-s p,table.r-c td{font-size:13.5pt;line-height:1.32}.r-say li{padding:1px 0}.r-ag li{font-size:15pt;padding:2px 0;max-width:none}.r-do li,.r-do li:first-child{grid-template-columns:2.15in minmax(0,1fr);gap:0 .1in;padding:4px 0}.r-do.r-tick li{grid-template-columns:24px 2.02in minmax(0,1fr);gap:0}.r-tick li b{grid-column:2;padding-right:8px}.r-tick li span{grid-column:3;grid-row:1}.r-tick li span:only-child{grid-column:2/4}.r-do b{font-size:13.5pt}.r-do small{font-size:10pt;display:inline}.r-tick li:before{width:14px;height:14px;border-width:2px}.r-c td{padding:2px 0}table.r-c tr.t td{font-size:17pt;padding-top:4px}.r-s .r-n{margin-top:0;font-size:11pt}.r-w{margin-top:4px!important}}
"""


def make_recap(d, w, lang, now, theme, pic):
    today, c, cost = now.date(), d["contact"], d.get("cost") or {}
    say = lambda v, t=False: told(v, lang, today, t)
    title = d.get("title") or (fill(w["t_call" if d.get("how") == "call" else "t_visit"], a=say(d["date"], True)) if day_of(d.get("date")) else w["t_agreed"])
    meta = upper(" ".join(x for x in (w["r_" + d["how"]] if d.get("title") and d.get("how") in ("visit", "call") else "", fill(w["withp"], a=d["with"]) if d.get("with") else "") if x))
    soon = min((x for x in d["we"] if day_of(x.get("by")) and day_of(x["by"])[0] >= day_of(d["date"])[0]), key=lambda x: day_of(x["by"]), default=None) if day_of(d.get("date")) else None
    if d.get("title") and day_of(d.get("date")):
        meta = ", ".join(x for x in (meta, say(d["date"])) if x)
    part = lambda h, inner: f'<section class="r-s"><h2 class="c-h">{E(h)}</h2><div>{inner}</div></section>'

    def do(xs, tick=False):
        o = []
        for x in xs:
            by = upper(say(x["by"])) if x.get("by") else "" if tick else w["nodate"]
            if day_of(x.get("by")):
                by = upper(fill(w["by"], a=say(x["by"], True)))
            o.append(f'<li{"" if x.get("by") or tick else " class=no"}>' + (f"<b>{E(by)}</b>" if by else "") + f'<span>{E(x["what"])}' + (f' <small>{E(x["who"])}</small>' if x.get("who") else "") + "</span></li>")
        return f'<ul class="c-l r-do{" r-tick" if tick else ""}">{"".join(o)}</ul>'

    b, own = bar(d, theme)
    first = f'<div class="r-1 c-f"><h2>{E(w["soon"])}</h2><b>{E(upper(fill(w["by"], a=say(soon["by"], True))))}</b><p>{E(soon["what"])}</p></div>' if soon else ""
    o = [f'<div class="r-p"><header class="r-top"><div class="r-l">{b}<div class="r-h"><h1 class="c-big" style="{big(title, .5 if soon else .8, 92, 14)}">{E(title)}</h1>' + (f"<p>{E(meta)}</p>" if meta else "") + f'</div></div>{first}</header><main class="c-in">']
    if d.get("found"):
        o.append(part(w["found"], items(d["found"], "c-l r-say")))
    o.append(part(w["agreed"], items(d["agreed"], "c-l r-ag")) + part(w["we"], do(d["we"])))
    if d.get("yours"):
        o.append(part(w["yours"], do(d["yours"], True)))
    if cost:
        o.append(part(w["cost"], '<table class="r-c">' + "".join(f'<tr><td>{E(x["what"])}</td><td>{E(x["amount"])}</td></tr>' for x in cost.get("lines") or []) + (f'<tr class="t"><td>{E(w["total"])}</td><td>{E(cost["total"])}</td></tr>' if cost.get("total") else "") + "</table>" + (f'<p class="r-n">{E(cost["note"])}</p>' if cost.get("note") else "")))
    if linked(d):
        o.append(f'<p style="margin:0 0 40px">{linked(d)}</p>')
    o.append("</main></div>" + reach(d, w, "wrong", "wrong0"))
    return title, "".join(o), CSS_RECAP, ""


# ---- help. This page is the sticker on the water heater: one code, one number, nothing else
CSS_HELP = """
.h-n{padding-top:28px;padding-bottom:26px;display:flex;flex-wrap:wrap;gap:14px 30px;align-items:center;justify-content:space-between}.h-n p{margin:0;max-width:60ch}
.h-c{display:grid;max-width:1080px;margin:0 auto 60px;background:var(--fill);color:var(--onfill);container-type:inline-size}.h-c a{color:inherit;text-decoration:none}
.h-t{padding:26px 24px 8px;display:flex;flex-direction:column;gap:14px}.h-t .bz{font:var(--wh) 21px/1.2 var(--fh)}.h-t .bz .logo{background:var(--lg);padding:8px;max-height:60px;width:auto;max-width:220px;display:block}.h-t .c-big{margin:10px 0 6px;font-size:clamp(40px,12cqw,86px);line-height:1}.h-t p{margin:0;font-size:21px;line-height:1.35;font-weight:600;max-width:26ch}
.h-q{padding:14px 24px 20px}.h-q .bx{background:#fff;color:#111;padding:14px 14px 16px;text-align:center}.c-qr{display:block;width:100%;height:auto;max-width:420px;margin:0 auto}.h-q span{display:block;font-size:18px;line-height:1.3;font-weight:600}.h-q strong{display:block;font:var(--wh) clamp(18px,calc(128cqw/var(--w,24)),25px)/1.2 var(--fh);overflow-wrap:anywhere;margin-top:3px}
.h-p{grid-column:1/-1;padding:4px 24px 24px}.h-p span{display:block;font-size:21px;line-height:1.3;font-weight:600;text-wrap:balance}.h-p .c-tel{display:block;font-size:min(14cqw,calc(148cqw/var(--n,14)));padding:4px 0}@media screen and (max-width:719px){.h-k:nth-child(n+3){display:none}}
.h-g{display:grid;gap:14px;max-width:1080px;margin:0 auto 60px;padding:0 20px;grid-template-columns:minmax(0,1fr)}
.h-k{display:grid;grid-template-columns:minmax(0,1fr) 43%;border:1px dashed var(--mute);background:#fff;color:#111;container-type:inline-size;overflow:hidden}.h-k .c-qr{align-self:center;max-width:none}.h-k .x{background:var(--fill);color:var(--onfill);padding:5cqw 4cqw;display:flex;flex-direction:column;justify-content:space-between;gap:2cqw}.h-k b{font:var(--wh) 8.6cqw/1.02 var(--fh);letter-spacing:-.025em;overflow-wrap:break-word}.h-k em{font:600 4.4cqw/1.15 var(--fb);font-style:normal}.h-k strong{display:block;font:var(--wh) calc(82cqw/var(--n,14))/1.1 var(--fh);letter-spacing:-.02em;white-space:nowrap}
@media(min-width:720px){.h-c{grid-template-columns:minmax(0,1fr) 40%}.h-t{padding:44px 20px 0 48px}.h-q{padding:44px 44px 20px 10px}.h-p{padding:4px 48px 36px}.h-g{grid-template-columns:repeat(2,minmax(0,1fr))}.h-t .c-big{font-size:clamp(40px,8.4cqw,92px)}.h-q strong{font-size:clamp(18px,calc(57cqw/var(--w,24)),25px)}.h-p .c-tel{font-size:min(12cqw,calc(150cqw/var(--n,14)))}}
@media print{@page{size:letter;margin:.5in}.h-n,.c-foot{display:none!important}.h-c{width:6.9in;margin:.2in auto 0;grid-template-columns:minmax(0,1fr) 42%;break-after:page;break-inside:avoid}.h-t{padding:.32in .1in 0 .34in}.h-q{padding:.32in .32in .1in .1in}.h-p{padding:0 .34in .24in}.h-t .c-big{font-size:33pt}.h-t p{font-size:13pt}.h-t .bz{font-size:14pt}.h-q span{font-size:10.5pt}.h-p span{font-size:13pt}.h-q strong{font-size:clamp(8pt,calc(4.1in/var(--w,24)),14pt)}.h-p .c-tel{font-size:min(56pt,calc(9.4in/var(--n,14)));padding:0}
.h-g{grid-template-columns:3.7in 3.7in;grid-auto-rows:2.42in;gap:.08in;max-width:none;margin:0;padding:0;justify-content:center}.h-k{break-inside:avoid}}
"""


def make_help(d, w, lang, now, theme, pic):
    c, tel, n = d["contact"], dial(d["contact"]["phone"], d.get("country", "US")), max(10, len(str(d["contact"]["phone"])))
    title, shown = d.get("title") or w["t_help"], d.get("web") or re.sub(r"^https://(www\.)?|/$", "", d["url"])
    code = qr_svg(d["url"], f'{w["scan"]}: {shown}')
    o = [f'<div class="c-in h-n noprint"><p><strong>{E(w["p1"])}</strong> {E(w["p2"])}</p><button class="c-b" type="button" id="pr" hidden>{E(w["print"])}</button></div>',
         f'<main><section class="h-c"><div class="h-t"><div class="bz">{theme["logo"] or E(d["business"])}</div><h1 class="c-big">{E(title)}</h1>' + (f'<p>{E(d["line"])}</p>' if d.get("line") else "") + f'</div><div class="h-q"><div class="bx">{code}<span>{E(w["scan"])}, {E(w["or"])}</span><strong style="--w:{max(14, len(shown))}">{E(shown)}</strong></div></div>'
         f'<div class="h-p"><span>{E(w["orcall"])}{" " + E(("a " if lang == "es" else "") + c["name"]) if c.get("name") else ""}</span><a class="c-tel" style="--n:{n}" href="tel:{tel}">{E(c["phone"])}</a>' + (f'<span>{E(c["hours"])}</span>' if c.get("hours") else "") + "</div></section>",
         '<section class="h-g">' + f'<div class="h-k" style="--n:{n}"><div class="x"><b>{E(d.get("sticker") or title)}</b><div><em>{E(d["business"])}</em><strong>{E(c["phone"])}</strong></div></div>{code}</div>' * 8 + "</section></main>"]
    return title, "".join(o), CSS_HELP, "{const b=document.getElementById('pr');b.hidden=false;b.onclick=()=>print()}"


# ---- call sheet. This page is the pad beside the phone, and it stays there
CSS_CALL = """
.k-x{background:var(--ink);color:var(--bg);font:700 20px/1.2 var(--fb);padding:13px 0}
.k-h{display:grid;gap:4px 40px;padding-top:26px;padding-bottom:22px;align-items:end}.k-h .c-big{max-width:16ch}.k-h p{margin:8px 0 0;font-size:21px;color:var(--ink2)}.k-h .c-tel{font-size:clamp(34px,4.6vw,58px);color:var(--ink)}
.k-1{background:var(--fill);color:var(--onfill);padding:clamp(24px,3.4vw,44px) 0}.k-1 h2,.k-g h2,.k-o h2{font:700 20px/1.25 var(--fb);margin:0 0 10px;letter-spacing:0}.k-1 blockquote{margin:0;font:var(--wh) clamp(28px,3.7vw,48px)/1.16 var(--fh);letter-spacing:-.02em;max-width:27ch;text-wrap:pretty}
.k-g{display:grid;gap:0 70px;padding-top:clamp(30px,4vw,54px)}.k-g section{padding-bottom:34px}.k-g li,.k-g p{font-size:20px;line-height:1.4}.k-g p{margin:0}
.k-t span{text-wrap:pretty}.k-t li{display:grid;grid-template-columns:128px minmax(0,1fr);gap:0 18px;padding:9px 0;border-top:1px solid var(--mute)}.k-t b{font-weight:700}
.k-q li{font:italic 500 25px/1.32 var(--fh);padding:2px 0 12px;text-wrap:pretty}.k-pr li{display:flex;flex-wrap:wrap;gap:2px 14px;justify-content:space-between;padding:9px 0;border-top:1px solid var(--mute)}.k-pr b.missed{color:var(--red)}
.k-as{border-top:6px solid var(--ink);padding-top:14px}.k-as p{font:var(--wh) clamp(26px,2.8vw,36px)/1.18 var(--fh);letter-spacing:-.02em}.k-of li{padding:7px 0;font-weight:600}.k-no li{padding:7px 0;color:var(--ink2);text-decoration:line-through;text-decoration-color:var(--red);text-decoration-thickness:2px}
.k-mi{background:var(--need,#ffe9a8);color:#4a3000;padding:8px 12px;font-weight:600}
.k-o{border-top:3px solid var(--ink);padding-top:16px;margin-bottom:40px}.k-r{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,2fr) minmax(0,2fr);gap:0 26px}.k-r div{border-bottom:2px solid var(--ink);min-height:62px;font-size:18px;color:var(--ink2)}
@media(max-width:700px){.k-r{grid-template-columns:minmax(0,1fr)}.k-r .z{display:none}}@media(min-width:900px){.k-g{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.k-h{grid-template-columns:minmax(0,1fr) auto}}
@media print{.k-x{font-size:11.5pt;padding:4px .22in}.k-h{grid-template-columns:minmax(0,1fr) auto;padding-top:7px;padding-bottom:6px}.k-h .c-big{font-size:23pt;max-width:none}.k-h p{font-size:11pt;margin-top:2px}.k-h .c-tel{font-size:19pt}.c-bar{padding-bottom:0}.k-1{padding:8px .22in}.k-1 h2,.k-g h2,.k-o h2{font-size:10.5pt;margin:0 0 3px}.k-1 blockquote{font-size:15.5pt;max-width:none}.k-g{grid-template-columns:1fr 1fr;gap:0 .32in;padding-top:9px}.k-g section{padding-bottom:9px}.k-g li,.k-g p{font-size:12pt;line-height:1.3}.k-t li{grid-template-columns:1.06in minmax(0,1fr);gap:0 8px;padding:2.5px 0}.k-q li{font-size:13.5pt;padding:1px 0 4px}.k-pr li{padding:2.5px 0}.k-as{border-top-width:4px;padding-top:5px}.k-as p{font-size:16pt}.k-of li,.k-no li{padding:1.5px 0}.k-o{padding-top:5px;margin:0;border-top-width:2px}.k-r{grid-template-columns:5fr 2fr 2fr;gap:0 .18in}.k-r .z{display:block}.k-r div{min-height:.5in;font-size:9.5pt;border-bottom-width:1px}.k-mi{padding:2px 6px}}
"""


def make_callsheet(d, w, lang, now, theme, pic):
    today = now.date()
    short = lambda v: f"{w['days'][day_of(v)[0].weekday()][:3]}{',' if lang == 'en' else ''} " + (f"{w['months'][day_of(v)[0].month - 1][:3]} {day_of(v)[0].day}" if lang == "en" else f"{day_of(v)[0].day} {w['months'][day_of(v)[0].month - 1][:3]}") if day_of(v) else str(v or "")
    none = f'<p class="k-mi">{E(w["none"])}</p>'
    part = lambda h, inner, css="": f'<section class="{css}"><h2>{E(h)}</h2>{inner or none}</section>'
    title, tel = fill(w["t_sheet"], a=d["who"]), dial(d.get("phone"), d.get("country", "US"))
    b, own = bar(d, theme, E(told(today.isoformat(), lang, today)))
    prom = "".join(f'<li><span>{E(x["what"])}</span><b class="{E(x.get("state") or "")}">{E(", ".join(y for y in (short(x.get("by")), w.get(str(x.get("state") or ""), "")) if y))}</b></li>' for x in d.get("promised") or [])
    return title, (f'<div class="k-x"><div class="c-in">{E(w["private"])}</div></div>{b}<main><header class="c-in k-h"><div><h1 class="c-big" style="{big(title, .6, 84, 12)}">{E(title)}</h1>' + (f'<p>{E(d["about"])}</p>' if d.get("about") else "") + "</div>"
                   + (f'<a class="c-tel" href="tel:{tel}">{E(d["phone"])}</a>' if tel else none) + "</header>"
                   f'<section class="k-1"><div class="c-in"><h2>{E(w["first"])}</h2>' + (f'<blockquote>{E(d["first"])}</blockquote>' if d.get("first") else none) + '</div></section><div class="c-in"><div class="k-g"><div>'
                   + part(w["time"], '<ul class="c-l k-t">' + "".join(f'<li><b>{E(short(x.get("when")))}</b><span>{E(x["what"])}</span></li>' for x in d["timeline"]) + "</ul>")
                   + part(w["prom"], prom and f'<ul class="c-l k-pr">{prom}</ul>') + "</div><div>" + part(w["said"], d.get("said") and '<ul class="c-l k-q">' + "".join(f"<li>\u201c{E(x)}\u201d</li>" for x in d["said"]) + "</ul>") + part(w["one"], d.get("ask") and f'<p>{E(d["ask"])}</p>', "k-as")
                   + part(w["may"], d.get("offer") and items(d["offer"], "c-l k-of")) + (part(w["not"], items(d["avoid"], "c-l k-no")) if d.get("avoid") else "") + "</div></div>"
                   f'<section class="k-o"><h2>{E(w["out"])}</h2><div class="k-r"><div>{E(w["o_what"])}</div><div>{E(w["o_who"])}</div><div>{E(w["o_when"])}</div>' + '<div class="z"></div>' * 6 + f'</div><div class="k-r"><div>{E(w["o_back"])}</div></div></section></div></main>'), CSS_CALL, ""


MAKE = {"status": make_status, "showme": make_showme, "steps": make_steps, "recap": make_recap, "help": make_help, "callsheet": make_callsheet}


def build(d, base=".", theme=None, now=None, shrink=True):
    """The finished page as one HTML file. d must have passed check()."""
    kind, lang, now = d["kind"], d.get("language", "en"), now or datetime.now()
    theme = theme or dress(kind)
    w = SAY[lang]
    title, body, css, script = MAKE[kind](d, w, lang, now, theme, lambda x: photo(x["photo"], base, shrink))
    s = theme["screen"]
    go = f":root{{--go:{s['--cyan']};--lg:{s['--bg']}}}@media print{{:root{{--go:{theme['paper']['--cyan']}}}}}"
    foot = "" if kind == "help" else f'<footer class="c-in c-foot{" pv" if kind == "callsheet" else ""}">{E(d["business"] if kind != "callsheet" else w["private"] + ".")}</footer>'
    h = page(f'{title} | {d["business"]}', body + foot, lang, script, go + CARE_CSS + css, theme)
    tint = s["--bg"] if theme["logo"] or kind in ("recap", "help") or d.get("danger") else s["--ink"] if kind == "callsheet" else s["--fill"]
    return h.replace('<meta name="viewport"', f'<meta name="robots" content="noindex,nofollow"><meta name="referrer" content="no-referrer"><meta name="format-detection" content="telephone=no,date=no,address=no"><meta name="theme-color" content="{E(tint)}"><meta name="viewport"', 1)


# ---- commands
def fields_of(f, pad="  "):
    o = []
    for k, (want, note) in f.items():
        need, note = note.startswith("!"), note.lstrip("!")
        kind = "an object" if isinstance(want, dict) else "a list of objects" if isinstance(want, list) else KIND_OF[want]
        o.append(f"{pad}{k}: {'NEEDED, ' if need else ''}{kind}" + (f": {note}" if note else ""))
        if not isinstance(want, str):
            o += fields_of(want if isinstance(want, dict) else want[0], pad + "    ")
    return o


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("fields")
    q.add_argument("kind", choices=ORDER)
    q.add_argument("--json", action="store_true")
    for name in ("check", "build"):
        q = sub.add_parser(name)
        q.add_argument("file")
        if name == "build":
            q.add_argument("out")
            q.add_argument("--brand")
            q.add_argument("--photos-as-they-are", action="store_true")
        q.add_argument("--now", help=argparse.SUPPRESS)      # for tests: the moment to read the dates from
    a = ap.parse_args(argv)
    if a.cmd == "fields":
        if not a.json:
            print("\n".join([f"{a.kind}: leave out what you do not know. Dates are 2026-12-23 or 2026-12-23 16:30. Photo files sit beside the JSON file."] + fields_of({**EVERY, **FIELDS[a.kind]}) + ["", "A filled example:"]))
        print(json.dumps(EXAMPLES[a.kind], ensure_ascii=False, indent=2))
        return 0
    now = datetime.fromisoformat(a.now) if a.now else datetime.now()
    src, out, look, theme, kit = Path(a.file), None, [], None, ""
    try:
        d = json.loads(src.read_text(encoding="utf-8-sig"))
        fix, look = check(d, src.resolve().parent, now)
    except OSError:
        fix = [f"file: {a.file} is not there"]
    except ValueError as e:
        fix = [f"file: {a.file} is not readable JSON ({e})"]
    if not fix and a.cmd == "build":
        try:
            theme, kit = theme_for(d["kind"], a.file, a.brand)
            out = build(d, src.resolve().parent, theme, now, not a.photos_as_they_are)
        except ValueError as e:
            s = str(e)
            fix = [s if re.match(r"[a-z]+: ", s) else f"brand: {s}"]
    if out and len(out) > HEAVY:
        look.append(f"size: the page is {len(out) / 1e6:.0f} MB, slow to open on a phone. Make the photos smaller (about 1500 pixels wide), then build again")
    for x in fix:
        print("FIX   " + x)
    for x in look:
        print("LOOK  " + x)
    if fix:
        print(f"{len(fix)} to fix." + (" No page was made." if a.cmd == "build" else ""))
        return 1
    if a.cmd == "check":
        print("Ready to build.")
        return 0
    to = Path(a.out)
    to.parent.mkdir(parents=True, exist_ok=True)
    tmp = to.with_name(to.name + ".tmp")
    tmp.write_text(out, encoding="utf-8")
    tmp.replace(to)
    print(f"Page made: {to} ({max(1, len(out) // 1000)} KB, " + (f"wearing the Brand Kit at {kit})" if kit else "no Brand Kit found, so it wears its own look)" if a.brand != "plain" else "plain)"))
    if d["kind"] == "callsheet":
        print("This one is for the owner. Do not send it to the customer.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
