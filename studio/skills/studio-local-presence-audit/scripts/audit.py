#!/usr/bin/env python3
"""Local Presence Audit: what a nearby customer finds when they look for one local business, and what to fix first.

  audit.py new   SLUG --name "Rosa's Bakery" --category bakery --town "Mesa, AZ" [--url https://...]
                                    start Audits/SLUG/audit.json with every check from the catalog marked not checked
  audit.py preparer Audits/SLUG/audit.json [--replace]
                                    fill in who prepared it from the builder's own Studio File and brand kit (done by `new`
                                    as well): business name, booking link, colors and logo. Never the audited business
  audit.py site  URL [--into Audits/SLUG/audit.json]
                                    measure the home page (secure, phone layout, speed, tap-to-call, form or booking,
                                    business details marked up for search). Prints the facts; with --into, records them
  audit.py check Audits/SLUG/audit.json
                                    FIX lines for anything unsupported, LOOK lines to read again. Run until no FIX is left
  audit.py dossier Audits/SLUG/audit.json [--style classified|plain] [--view client|builder] [--since OLDER.json]
                                    the page: Audits/_site/<private address>/index.html. Refuses while a FIX remains.
                                    --since adds "what changed" against an earlier audit of the same business
  audit.py plan  Audits/SLUG/audit.json [--replace]
                                    write a twelve-month plan into the audit from the findings, for the builder to edit
  audit.py leave Audits/SLUG/audit.json
                                    a one-page sheet to print and hand over: Audits/SLUG/leave-behind.html
  audit.py batch LIST.csv           start an audit for every business in a list (columns: name, category, town, url)
                                    and measure each website. The other checks are still made one business at a time
  audit.py index                    Audits/index.html: every audit on this computer, with its counts and its page.
                                    It stays on this computer and is never published
  audit.py gaps  Audits/SLUG/audit.json
                                    the problems found that no AI Momentum Studio tool fixes yet, as labels for studio_report
  audit.py catalog                  every check, how it is made, and the tool that fixes it

The rule the whole tool rests on: nothing on the page is estimated. A check is `ok`, `problem` or `not_checked`.
`ok` and `problem` each carry what was seen, where, and on what date. A number without a source is refused.
What could not be checked is shown as not checked, never guessed.

`site` goes online to the one address it is given and nowhere else. The other commands stay on this computer.
Standard library only.
"""
import argparse, base64, csv, html, json, re, secrets, shutil, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import qr  # noqa: E402  (the QR drawing that sits beside this file)
CATALOG = json.loads((HERE.parent / "assets" / "findings.json").read_text(encoding="utf-8"))
FINDINGS = {f["id"]: f for f in CATALOG["findings"]}
STATUSES = ("ok", "problem", "not_checked")
BOOKING = ("calendly.com", "acuityscheduling.com", "squareup.com/appointments", "square.site", "booksy.com", "vagaro.com", "mindbodyonline.com",
           "leadconnectorhq.com", "msgsndr.com", "setmore.com", "simplybook", "opentable.com", "resy.com", "toasttab.com", "housecallpro.com", "jobber")
TRACKERS = (("Google Analytics", ("googletagmanager.com/gtag", "google-analytics.com", "gtag(")), ("Google Tag Manager", ("googletagmanager.com/gtm", "gtm.start")),
            ("Meta Pixel", ("connect.facebook.net", "fbq(")), ("Plausible", ("plausible.io",)), ("Fathom", ("usefathom.com",)), ("Microsoft Clarity", ("clarity.ms",)),
            ("Hotjar", ("hotjar.com",)), ("TikTok Pixel", ("analytics.tiktok.com",)), ("Cloudflare Web Analytics", ("static.cloudflareinsights.com",)))
NEWSLETTER = ("mailchimp.com", "list-manage.com", "klaviyo.com", "convertkit.com", "kit.com", "constantcontact.com", "flodesk.com", "beehiiv.com", "substack.com", "mailerlite.com")
SOCIAL = ("facebook.com", "instagram.com", "tiktok.com", "youtube.com", "linkedin.com", "x.com", "twitter.com", "yelp.com", "nextdoor.com")
LEFTOVER = re.compile(r"\[needs you|\[draft\]|\bTBD\b|lorem ipsum|\bXX+\b|(?-i:\bYOUR[- ][A-Z])", re.I)
PROMISE = re.compile(r"\bguarantee[ds]?\b|\bwill (?:double|triple)\b|\b#1\b|\bnumber one\b", re.I)
DASH = re.compile("[\u2013\u2014]")


# ---------------------------------------------------------------- measuring a website
class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.h1, self.meta, self.links, self.forms, self.iframes, self.imgs, self.noalt = "", [], {}, [], 0, [], 0, 0
        self.ld, self._in, self._buf, self.text = [], None, [], []
        self.scripts, self.inline, self.videos, self.email_inputs, self.inputs = [], [], 0, 0, 0

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower()
            if key:
                self.meta[key] = a.get("content", "")
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])
        elif tag == "form":
            self.forms += 1
        elif tag == "input":
            self.inputs += 1 if a.get("type", "text").lower() not in ("hidden", "submit", "button") else 0
            self.email_inputs += 1 if a.get("type", "").lower() == "email" or "email" in (a.get("name", "") + a.get("placeholder", "")).lower() else 0
        elif tag == "video":
            self.videos += 1
        elif tag == "iframe" and a.get("src"):
            self.iframes.append(a["src"])
        elif tag == "img":
            self.imgs += 1
            self.noalt += 0 if a.get("alt", "").strip() else 1
        elif tag in ("title", "h1"):
            self._in, self._buf = tag, []
        elif tag == "script":
            if a.get("src"):
                self.scripts.append(a["src"])
            self._in, self._buf = ("ld" if "ld+json" in a.get("type", "") else "js"), []
        elif tag == "style":
            self._in, self._buf = "skip", []

    def handle_endtag(self, tag):
        if self._in == "title" and tag == "title":
            self.title = " ".join("".join(self._buf).split())
        elif self._in == "h1" and tag == "h1":
            self.h1.append(" ".join("".join(self._buf).split()))
        elif self._in == "ld" and tag == "script":
            self.ld.append("".join(self._buf))
        elif self._in == "js" and tag == "script":
            self.inline.append("".join(self._buf)[:20000])
        if tag in ("title", "h1", "script", "style"):
            self._in = None

    def handle_data(self, data):
        if self._in:
            self._buf.append(data)
        if self._in in (None, "h1"):
            self.text.append(data)


def ld_types(blocks):
    """Every @type in the page's structured data, and whether hours, an address and a phone are marked up."""
    types, has = set(), {"hours": False, "address": False, "phone": False}

    def walk(o):
        if isinstance(o, dict):
            t = o.get("@type")
            for x in (t if isinstance(t, list) else [t]):
                if isinstance(x, str):
                    types.add(x)
            has["hours"] |= bool(o.get("openingHours") or o.get("openingHoursSpecification"))
            has["address"] |= bool(o.get("address"))
            has["phone"] |= bool(o.get("telephone"))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    for b in blocks:
        try:
            walk(json.loads(b))
        except ValueError:
            pass
    return sorted(types), has


def measure(url, timeout=25):
    if not re.match(r"https?://", url):
        url = "https://" + url
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; AIMomentumStudio-audit/1)", "Accept": "text/html,*/*"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw, final, status = r.read(3_000_000), r.geturl(), r.status
    except urllib.error.HTTPError as e:
        return {"url": url, "reached": False, "why": f"the site answered with an error ({e.code})", "seen": date.today().isoformat()}
    except (urllib.error.URLError, OSError, ValueError) as e:
        return {"url": url, "reached": False, "why": f"the site could not be reached ({getattr(e, 'reason', e)})", "seen": date.today().isoformat()}
    secs = round(time.time() - t0, 2)
    p = Page()
    try:
        p.feed(raw.decode("utf-8", errors="replace"))
    except Exception:
        pass
    text = " ".join(" ".join(p.text).split())
    tel = sorted({l[4:].strip() for l in p.links if l.lower().startswith("tel:")})
    phones = sorted(set(re.findall(r"(?<![\d.])(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)", text)))[:3]
    hosts = lambda items: sorted({h for l in items for h in [urllib.parse.urlsplit(l).netloc.lower().removeprefix("www.")] if h})
    link_hosts, frame_hosts = hosts(p.links), hosts(p.iframes)
    booking = sorted({b for b in BOOKING for l in p.links + p.iframes if b in l.lower()})
    types, has = ld_types(p.ld)
    code = " ".join(p.scripts + p.inline).lower()
    tags = [name for name, marks in TRACKERS for mk in marks if mk in code]
    tags = sorted(set(tags))
    video_hosts = sorted({v for v in ("youtube.com", "youtube-nocookie.com", "youtu.be", "vimeo.com", "wistia", "loom.com") for l in p.iframes if v in l.lower()})
    signup = sorted({n for n in NEWSLETTER for l in p.links + p.iframes + p.scripts if n in l.lower()})
    return {
        "url": url, "final_url": final, "reached": True, "status": status, "seen": date.today().isoformat(),
        "secure": final.lower().startswith("https://"), "seconds_to_answer": secs, "page_kb": round(len(raw) / 1024),
        "phone_layout": "viewport" in p.meta, "title": p.title[:160], "description": p.meta.get("description", "")[:300],
        "headline": (p.h1[0] if p.h1 else "")[:200], "headlines": len(p.h1),
        "tap_to_call": tel, "phone_numbers_in_text": phones,
        "forms": p.forms, "booking_tools": booking,
        "email_fields": p.email_inputs, "form_fields": p.inputs, "newsletter_tools": signup,
        "tracking_tags": tags, "videos_on_page": p.videos + len(video_hosts), "video_from": video_hosts,
        "maps_link": any("google.com/maps" in l or "goo.gl/maps" in l or "maps.app.goo.gl" in l or "g.page" in l for l in p.links + p.iframes),
        "social_profiles": [s for s in SOCIAL if any(s == h or h.endswith("." + s) for h in link_hosts)],
        "structured_data_types": types, "marks_up_hours": has["hours"], "marks_up_address": has["address"], "marks_up_phone": has["phone"],
        "images": p.imgs, "images_without_description": p.noalt, "embedded_from": frame_hosts[:8],
        "note": "Measured once, from one place, at one moment. Speed is how long the server took to send the home page to this computer; "
                "it is not a full speed test. Only the home page was read.",
    }


def site_suggestions(m):
    """What the measurement supports for the catalog's `site` checks. The session still reads the page for the ones that need judgment."""
    if not m.get("reached"):
        return {"site-works-on-phone": ("problem", m["why"])}
    out = {}
    bad = [w for ok, w in ((m["secure"], "no secure connection"), (m["phone_layout"], "no phone layout declared"),
                           (m["seconds_to_answer"] <= 4, f"took {m['seconds_to_answer']} seconds to answer")) if not ok]
    out["site-works-on-phone"] = ("problem", "; ".join(bad)) if bad else ("ok", f"secure, phone layout declared, answered in {m['seconds_to_answer']} seconds")
    if m["tap_to_call"]:
        out["tap-to-call"] = ("ok", "tap-to-call link found: " + m["tap_to_call"][0])
    elif m["phone_numbers_in_text"]:
        out["tap-to-call"] = ("problem", "a phone number is on the page as plain text, not as a tap-to-call link")
    else:
        out["tap-to-call"] = ("problem", "no phone number found on the home page")
    if m["forms"] or m["booking_tools"]:
        out["booking-or-form"] = ("ok", ("booking tool: " + ", ".join(m["booking_tools"])) if m["booking_tools"] else f"{m['forms']} form(s) on the home page")
    else:
        out["booking-or-form"] = ("problem", "no form and no booking tool on the home page")
    out["tracking-installed"] = ("ok", "found on the home page: " + ", ".join(m["tracking_tags"])) if m["tracking_tags"] else ("problem", "no visitor-counting or ad-tracking tag found on the home page")
    if m["videos_on_page"]:
        out["video-present"] = ("ok", "a video is on the home page" + (" (" + ", ".join(m["video_from"]) + ")" if m["video_from"] else ""))
    if m["newsletter_tools"] or (m["email_fields"] and m["form_fields"] <= 2):
        out["email-signup"] = ("ok", ("email sign-up through " + ", ".join(m["newsletter_tools"])) if m["newsletter_tools"] else "a short email sign-up form is on the home page")
    return out


# ---------------------------------------------------------------- the audit file
def load(path):
    try:
        a = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"Cannot read the audit file: {e}")
    if not isinstance(a, dict) or "findings" not in a:
        sys.exit("That is not an audit file. Start one with: audit.py new SLUG --name ... --category ... --town ...")
    return a


def save(path, a):
    Path(path).write_text(json.dumps(a, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def find_up(name, start=None, levels=4):
    d = Path(start or ".").resolve()
    for _ in range(levels):
        if (d / name).exists():
            return d / name
        if d.parent == d:
            break
        d = d.parent
    return None


def preparer_from_files(audit_dir, start=None):
    """Who prepared it, read from the builder's own Studio File and brand kit. Returns (fields, where each came from).
    Only what is written there is used; a blank or a placeholder is left out."""
    got, src = {}, {}
    bf = find_up("STUDIO_FILE.md", start)
    if bf:
        text = bf.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"^\*\*Business:\*\*[ \t]*(.+?)[ \t]*$", text, re.M)
        if m and not re.fullmatch(r"\[.*\]|—|-|", m.group(1).strip()):
            got["name"], src["name"] = m.group(1).strip()[:80], bf.name
        m = re.search(r"^- \*\*How someone books or buys[^*]*\*\*[ \t]*(.*)$", text, re.M)
        link = re.search(r"https://[^\s)>\]]+", m.group(1)) if m else None
        if link:
            got["cta_url"], got["cta_label"] = link.group(0).rstrip(".,;"), "Book a time to talk"
            src["cta_url"] = bf.name + " (how someone books or buys)"
        mail = re.search(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", m.group(1)) if m else None
        if mail:
            got["contact"], src["contact"] = mail.group(0), bf.name
    tk = find_up("Design/System/tokens.json", start)
    if tk:
        try:
            t = json.loads(tk.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            t = {}
        col, br = t.get("color") or {}, t.get("brand") or {}
        for field, key in (("accent", "accent"), ("ink", "ink"), ("paper", "bg")):
            if re.fullmatch(r"#[0-9a-fA-F]{6}", str(col.get(key, ""))):
                got[field], src[field] = col[key], "brand kit"
        if br.get("name") and "name" not in got:
            got["name"], src["name"] = str(br["name"])[:80], "brand kit"
        for field, key in (("logo", "on_light"), ("logo_dark", "on_dark")):
            rel = (br.get("logo") or {}).get(key)
            f = (tk.parent / rel).resolve() if rel else None
            if f and f.is_file() and f.suffix.lower() in IMG and f.stat().st_size <= 2_500_000:
                name = ("preparer-logo" if field == "logo" else "preparer-logo-dark") + f.suffix.lower()
                shutil.copyfile(f, Path(audit_dir) / name)
                got[field], src[field] = name, "brand kit"
    return got, src


def apply_preparer(audit, audit_dir, replace=False, start=None):
    got, src = preparer_from_files(audit_dir, start)
    pb = audit.setdefault("prepared_by", {})
    used = {}
    had_button = bool(str(pb.get("cta_url", "")).strip())
    for k, v in got.items():
        if k == "cta_label" and had_button and not replace:          # the builder's own button keeps its own words
            continue
        if replace or not str(pb.get(k, "")).strip():
            pb[k] = v
            if k in src:
                used[k] = src[k]
    return used


def cmd_preparer(a):
    audit = load(a.file)
    used = apply_preparer(audit, Path(a.file).resolve().parent, a.replace)
    save(a.file, audit)
    pb = audit["prepared_by"]
    missing = [k for k in ("name", "cta_url") if not pb.get(k)]
    print(json.dumps({"filled_from": used, "prepared_by": {k: pb.get(k, "") for k in ("name", "contact", "cta_label", "cta_url", "accent", "logo", "logo_dark")}, "still_empty": missing,
                      "note": "Filled from the builder's own Studio File and brand kit, where they had it. Nothing was made up: ask the builder for anything still empty. "
                              "The button's words are a plain default; change them to the builder's own."}, indent=1))


def cmd_new(a):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,50}", a.slug):
        sys.exit("The slug is lower-case letters, digits and hyphens, for example rosas-bakery.")
    folder = Path("Audits") / a.slug
    f = folder / "audit.json"
    if f.exists():
        sys.exit(f"{f} already exists. Open it, or choose another slug.")
    folder.mkdir(parents=True, exist_ok=True)
    audit = {
        "catalog_version": CATALOG["version"], "compiled": date.today().isoformat(), "address": secrets.token_urlsafe(9).lower().replace("_", "-"),
        "business": {"name": a.name, "category": a.category, "town": a.town, "url": a.url or "", "summary": "", "known_for": "",
                     "rating": None, "reviews": None, "rating_source": "", "rating_on": "", "screenshot": "", "photo": "", "photo_credit": ""},
        "prepared_by": {"name": "", "contact": "", "accent": "", "ink": "", "paper": "", "logo": "", "logo_dark": "", "video": "", "cta_label": "", "cta_url": ""},
        "permission": {"owner_agreed": False, "note": ""},
        "site": None,
        "rivals": [],
        "ai_answers": [],
        "findings": {fid: {"status": "not_checked", "seen": "", "source": "", "on": ""} for fid in FINDINGS},
        "plan": [],
        "offer": {"monthly": "", "annual": "", "note": ""},
        "published_url": "",
    }
    used = apply_preparer(audit, folder)
    save(f, audit)
    if not getattr(a, "quiet", False):
        print(f"Started {f}. Every check is marked not checked. "
              + (f"Prepared by {audit['prepared_by']['name']}, filled in from " + ", ".join(sorted(set(used.values()))) + ". " if used.get("name") else
                 "No Studio File or brand kit was found here, so who prepared it is still empty. ")
              + f"Next: audit.py site {a.url or 'URL'} --into {f}")


def cmd_site(a):
    m = measure(a.url)
    if a.into:
        audit = load(a.into)
        audit["site"] = m
        for fid, (status, seen) in site_suggestions(m).items():
            cur = audit["findings"].get(fid, {})
            if cur.get("status", "not_checked") == "not_checked":          # never overwrite what a person already recorded
                audit["findings"][fid] = {"status": status, "seen": seen, "source": m.get("final_url") or m["url"], "on": m["seen"], "by": "audit.py site"}
        save(a.into, audit)
    print(json.dumps(m, indent=1, ensure_ascii=False))


IMG = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".svg": "image/svg+xml", ".gif": "image/gif"}


def image_file(base, name):
    """(path, None) for a picture that sits in the audit's own folder, or (None, why not)."""
    if not name:
        return None, None
    if not base:
        return None, "pictures are looked for beside the audit file"
    f = (Path(base) / str(name)).resolve()
    if Path(base).resolve() not in f.parents:
        return None, "a picture must sit in the audit's own folder"
    if f.suffix.lower() not in IMG:
        return None, "a picture is a .png, .jpg, .webp, .svg or .gif file"
    if not f.is_file():
        return None, f"the file {name} is not in the audit's folder"
    if f.stat().st_size > 2_500_000:
        return None, f"{name} is over 2.5 MB; save a smaller copy"
    return f, None


def data_uri(base, name):
    f, why = image_file(base, name)
    return ("data:" + IMG[f.suffix.lower()] + ";base64," + base64.b64encode(f.read_bytes()).decode("ascii")) if f else ""


def video_embed(url):
    """An address a page can embed, for the three places a builder is likely to record a message. None if it is not one of them."""
    u = str(url or "").strip()
    m = re.match(r"https://(?:www\.)?youtube\.com/watch\?v=([\w-]{6,20})", u) or re.match(r"https://youtu\.be/([\w-]{6,20})", u)
    if m:
        return "https://www.youtube-nocookie.com/embed/" + m.group(1)
    m = re.match(r"https://(?:www\.)?loom\.com/share/([0-9a-f]{20,40})", u)
    if m:
        return "https://www.loom.com/embed/" + m.group(1)
    m = re.match(r"https://(?:www\.)?vimeo\.com/(\d{6,12})", u)
    if m:
        return "https://player.vimeo.com/video/" + m.group(1)
    return None


def problems(audit, base=None):
    fix, look = [], []
    pb0 = audit.get("prepared_by") or {}
    b0 = audit.get("business") or {}
    if b0.get("photo") and not str(b0.get("photo_credit", "")).strip():
        fix.append("business.photo needs business.photo_credit: who took the picture, or who gave permission to use it. Do not copy a photo from a Google profile, a review or a website without the owner's say-so")
    url = str(audit.get("published_url") or "")
    if url and not (re.match(r"https://[a-z0-9.-]+/\S*$", url) and str(audit.get("address") or "\0") in url):
        fix.append("published_url is the page's full https address and contains this audit's private address")
    for label, name in (("business.screenshot", b0.get("screenshot")), ("business.photo", b0.get("photo")), ("prepared_by.logo", pb0.get("logo")), ("prepared_by.logo_dark", pb0.get("logo_dark"))):
        if name and base:
            _f, why = image_file(base, name)
            if why:
                fix.append(f"{label}: {why}")
    if pb0.get("video") and not video_embed(pb0["video"]):
        fix.append("prepared_by.video is a YouTube, Loom or Vimeo link to one video (https://youtu.be/..., https://www.loom.com/share/..., https://vimeo.com/...)")
    if pb0.get("cta_url") and not re.match(r"(https://|mailto:|tel:)\S+$", str(pb0["cta_url"])):
        fix.append("prepared_by.cta_url starts with https://, mailto: or tel:")
    if bool(pb0.get("cta_url")) != bool(pb0.get("cta_label")):
        fix.append("prepared_by.cta_label and prepared_by.cta_url go together: the words on the button and where it leads")
    b = audit.get("business") or {}
    for k in ("name", "category", "town"):
        if not str(b.get(k, "")).strip():
            fix.append(f"business.{k} is empty")
    fs = audit.get("findings") or {}
    for fid in FINDINGS:
        if fid not in fs:
            fix.append(f"{fid}: missing from the audit (every check in the catalog is listed, even when not checked)")
    for fid, f in fs.items():
        if fid not in FINDINGS:
            fix.append(f"{fid}: not a check in the catalog. A finding outside the catalog goes in business.summary as an observation, not as a scored check")
            continue
        st = f.get("status")
        if st not in STATUSES:
            fix.append(f"{fid}: status must be ok, problem or not_checked")
            continue
        if st == "not_checked":
            continue
        for k, what in (("seen", "what was seen"), ("source", "where it was seen (an address, or 'the owner')"), ("on", "the date")):
            if not str(f.get(k, "")).strip():
                fix.append(f"{fid}: marked {st} without {what}")
        if f.get("on") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(f["on"])):
            fix.append(f"{fid}: the date is written YYYY-MM-DD")
        if FINDINGS[fid]["how"] == "owner" and "owner" not in str(f.get("source", "")).lower():
            fix.append(f"{fid}: only the owner knows this. The source must say the owner told you; otherwise mark it not_checked")
    if any(FINDINGS[fid]["how"] == "owner" and fs.get(fid, {}).get("status") in ("ok", "problem") for fid in FINDINGS) and not (audit.get("permission") or {}).get("owner_agreed"):
        fix.append("permission.owner_agreed is false, but checks only the owner can answer are filled in. Either the owner took part (set it true) or those checks are not_checked")
    for k in ("rating", "reviews"):
        v = b.get(k)
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float))):
            fix.append(f"business.{k} is a number, or left out when it was not seen")
    if (b.get("rating") is not None or b.get("reviews") is not None) and not (str(b.get("rating_source", "")).strip() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(b.get("rating_on", "")))):
        fix.append("business.rating or business.reviews is filled in without business.rating_source and business.rating_on (YYYY-MM-DD)")
    if isinstance(b.get("rating"), (int, float)) and not isinstance(b["rating"], bool) and not 1 <= b["rating"] <= 5:
        fix.append("business.rating is between 1 and 5")
    for i, r in enumerate(audit.get("rivals") or []):
        tag = f"rivals[{i}]"
        if not str(r.get("name", "")).strip():
            fix.append(f"{tag}: no name")
        for k in ("rating", "reviews"):
            v = r.get(k)
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float))):
                fix.append(f"{tag}: {k} is a number, or left out when it was not seen")
        if (r.get("rating") is not None or r.get("reviews") is not None) and not (str(r.get("source", "")).strip() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(r.get("on", "")))):
            fix.append(f"{tag}: a rating or review count needs where it was seen and the date (YYYY-MM-DD)")
        if isinstance(r.get("rating"), (int, float)) and not isinstance(r["rating"], bool) and not 1 <= r["rating"] <= 5:
            fix.append(f"{tag}: a rating is between 1 and 5")
    if len(audit.get("rivals") or []) > 5:
        fix.append("rivals: at most five. The three nearest in the same category is the usual set")
    for i, q in enumerate(audit.get("ai_answers") or []):
        tag = f"ai_answers[{i}]"
        for k in ("tool", "question", "on"):
            if not str(q.get(k, "")).strip():
                fix.append(f"{tag}: needs {k}")
        if not isinstance(q.get("named"), bool):
            fix.append(f"{tag}: named is true or false: was this business named in the answer?")
    ai = fs.get("ai-answers", {})
    if ai.get("status") in ("ok", "problem") and len(audit.get("ai_answers") or []) < 3:
        fix.append("ai-answers: scored with fewer than three recorded answers. Record at least three, or mark it not_checked")
    plan = audit.get("plan") or []
    seen_months = set()
    for i, s in enumerate(plan):
        mo = s.get("month")
        if isinstance(mo, bool) or not isinstance(mo, int) or not 1 <= mo <= 12:
            fix.append(f"plan[{i}]: month is a whole number from 1 to 12")
        elif mo in seen_months:
            fix.append(f"plan[{i}]: month {mo} appears twice")
        else:
            seen_months.add(mo)
        if not str(s.get("title", "")).strip():
            fix.append(f"plan[{i}]: no title")
        if not isinstance(s.get("items"), list) or not s["items"] or not all(isinstance(x, str) and x.strip() for x in s["items"]):
            fix.append(f"plan[{i}]: items is a list of at least one thing that will be done that month")
    offer = audit.get("offer") or {}
    for k in ("monthly", "annual", "note"):
        if offer.get(k) is not None and not isinstance(offer.get(k), str):
            fix.append(f"offer.{k} is text, written as the builder wants it shown (for example \"$750 per month\")")
    blob = json.dumps({k: audit.get(k) for k in ("business", "prepared_by", "rivals", "ai_answers", "findings", "plan", "offer")}, ensure_ascii=False)
    if LEFTOVER.search(blob):
        fix.append("a placeholder is left in the text (for example [needs you], TBD or YOUR NAME)")
    if DASH.search(blob):
        fix.append("an em or en dash is in the text. Use a comma, a period or 'to'")
    if plan and len(seen_months) != 12:
        look.append(f"the plan covers {len(seen_months)} of 12 months. `audit.py plan` writes all twelve from the findings")
    if (offer.get("monthly") or offer.get("annual")) and not plan:
        look.append("a price is set but there is no plan: the page shows a price beside the twelve months it buys")
    if PROMISE.search(json.dumps([audit.get("business"), audit.get("plan"), audit.get("offer")], ensure_ascii=False)):
        look.append("the summary or plan uses a word like 'guarantee' or '#1'. Promise the work, never the result")
    checked = sum(1 for f in fs.values() if f.get("status") in ("ok", "problem"))
    if checked < 8:
        look.append(f"only {checked} of {len(FINDINGS)} checks were made. The page will say so; make more if you can")
    if not str((audit.get("prepared_by") or {}).get("name", "")).strip():
        look.append("prepared_by.name is empty: the page will not say who prepared it")
    if not pb0.get("cta_url"):
        look.append("prepared_by.cta_url is empty: the page ends without a way for the owner to reply. Add the builder's booking link, email or phone")
    if not str(b.get("summary", "")).strip():
        look.append("business.summary is empty: the page opens better with two or three sentences on what this business is and is known for")
    return fix, look


def cmd_check(a):
    fix, look = problems(load(a.file), Path(a.file).resolve().parent)
    for x in fix:
        print("FIX   " + x)
    for x in look:
        print("LOOK  " + x)
    print(f"\n{len(fix)} to fix, {len(look)} to look at." + ("" if fix else " Ready for: audit.py dossier " + str(a.file)))
    sys.exit(1 if fix else 0)


def ranked(audit):
    """The problems found, most valuable first. The order comes from the catalog's weights, never from which tools exist."""
    fs = audit["findings"]
    probs = [FINDINGS[fid] for fid in FINDINGS if fs.get(fid, {}).get("status") == "problem"]
    order = {f["id"]: i for i, f in enumerate(CATALOG["findings"])}
    return sorted(probs, key=lambda f: (-f["weight"], order[f["id"]]))


def scores(audit):
    out = []
    for key, name, question in CATALOG["areas"]:
        ids = [f["id"] for f in CATALOG["findings"] if f["area"] == key]
        st = [audit["findings"].get(i, {}).get("status", "not_checked") for i in ids]
        out.append({"key": key, "name": name, "question": question, "ok": st.count("ok"), "problem": st.count("problem"), "not_checked": st.count("not_checked"), "of": len(ids)})
    return out


def build_plan(audit):
    """Twelve months from the findings: the fixes in order of value, two a month, then keeping them working.
    Nothing here is a promise of a result; every line is work that will be done."""
    probs = ranked(audit)
    fs = audit["findings"]
    open_owner = [f for f in CATALOG["findings"] if f["how"] == "owner" and fs.get(f["id"], {}).get("status", "not_checked") == "not_checked"]
    fix_months = [probs[i:i + 2] for i in range(0, len(probs), 2)][:10]
    touched = [k for k, _n, _q in CATALOG["areas"] if any(f["area"] == k for f in probs)] or [k for k, _n, _q in CATALOG["areas"]]
    months = []
    for mo in range(1, 13):
        items, title = [], ""
        batch = fix_months[mo - 1] if mo - 1 < len(fix_months) else []
        if batch:
            items += [f["fix_title"] for f in batch]
            names = {k: n for k, n, _q in CATALOG["areas"]}
            areas = list(dict.fromkeys(names[f["area"]] for f in batch))
            title = "Fix: " + " and ".join(areas)
        if mo == 1 and open_owner:
            items.append(f"Sit down with the owner to complete the {len(open_owner)} checks only they can answer")
        done_areas = list(dict.fromkeys(f["area"] for m in fix_months[:mo - 1] for f in m))
        keep = [CATALOG["upkeep"][k] for k in (done_areas if batch else touched) if k in CATALOG["upkeep"]]
        if not batch:
            title = "Keep it working"
            keep = keep or [CATALOG["upkeep"]["trusted"]]
            items += list(dict.fromkeys(keep[(mo + i) % len(keep)] for i in range(min(3, len(keep)))))
        elif keep:
            items.append(keep[(mo - 1) % len(keep)])
        if mo in (3, 9):
            items.append("Ask the AI tools the same question again and record who they name")
        if mo in (6, 12):
            items.append("Run this audit again and show what changed since " + ("the start" if mo == 6 else "month 6"))
            title = ("Half-year review" if mo == 6 else "Year-end review") if not batch else title
        months.append({"month": mo, "title": title, "items": items})
    return months


def cmd_plan(a):
    audit = load(a.file)
    if audit.get("plan") and not a.replace:
        sys.exit("This audit already has a plan. Edit it in the file, or run again with --replace to write a new one from the findings.")
    audit["plan"] = build_plan(audit)
    audit.setdefault("offer", {"monthly": "", "annual": "", "note": ""})
    save(a.file, audit)
    print(json.dumps({"months": audit["plan"], "note": "Twelve months written into the audit from the findings, fixes first in order of value, then upkeep, with the audit run again at months 6 and 12. "
                      "Read it with the builder and change any line to fit how they work. Prices go in offer.monthly and offer.annual, in the builder's own words; never suggest a figure."}, indent=1))


def cmd_gaps(a):
    audit = load(a.file)
    gaps = {}
    for f in ranked(audit):
        if f["gap"]:
            gaps["gap-" + f["gap"]] = gaps.get("gap-" + f["gap"], 0) + 1
    print(json.dumps({"kinds": gaps, "names": {k: CATALOG["gaps"][k[4:]] for k in gaps},
                      "note": "Pass \"kinds\" to studio_report with this session's name. It carries labels and counts only: no business name, no town, nothing the owner said."}, indent=1))


def cmd_catalog(a):
    rows = [{"id": f["id"], "area": f["area"], "title": f["title"], "fix_title": f["fix_title"], "check": f["check"], "how": CATALOG["how"][f["how"]], "problem_when": f["problem_when"],
             "fixed_by": f["tool"] or None, "say": f["say"], "no_tool_yet": CATALOG["gaps"][f["gap"]] if f["gap"] else None} for f in CATALOG["findings"]]
    print(json.dumps({"version": CATALOG["version"], "checks": rows}, indent=1))


# ---------------------------------------------------------------- the page
LABEL = {"problem": "Needs work", "ok": "In place", "not_checked": "Not checked"}
SHOP_COLUMNS = {"found": 2, "trusted": 3, "reachable": 2, "follow-up": 3, "run": 2}
PAGE_CSS = """
.shot{height:clamp(170px,27vw,360px);overflow:hidden}.shot img{display:block;width:100%;height:100%;object-fit:cover;-webkit-mask-image:linear-gradient(#000 55%,transparent);mask-image:linear-gradient(#000 55%,transparent)}
.street{--wall:color-mix(in srgb,#10131c 80%,var(--fill));max-width:1120px;margin:34px auto 0;padding:0 max(4vw,18px);position:relative}.row5{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:0 clamp(6px,1.6vw,20px);align-items:end}
.shop{background:var(--wall);border-radius:6px 6px 0 0;box-shadow:inset 0 1px 0 rgba(255,255,255,.2),inset 0 0 0 1px rgba(255,255,255,.07)}.panes{display:flex;flex-wrap:wrap-reverse;justify-content:center;gap:clamp(5px,1.1vw,13px);padding:clamp(9px,1.7vw,20px) clamp(5px,1.3vw,18px) clamp(9px,1.5vw,18px)}
.pane{width:calc((100% - (var(--c) - 1)*clamp(5px,1.1vw,13px))/var(--c));height:clamp(17px,4vw,46px);border-radius:3px;display:block;position:relative;flex:none;border:1.5px solid rgba(255,255,255,.24)}
.pane:before{content:"";position:absolute}.pane.ok{background:linear-gradient(#fff3cf,#ffcf70);border-color:#ffe6ae;box-shadow:0 0 24px rgba(255,200,95,.5)}.pane.ok:before{inset:0 calc(50% - 1px);background:rgba(90,60,0,.32)}
.pane.problem{background:#e2473d;border-color:#ff9d94;box-shadow:0 0 18px rgba(255,90,80,.42)}.pane.problem:before{inset:0;background:linear-gradient(to top right,transparent calc(50% - 1.3px),rgba(255,255,255,.88) calc(50% - 1.2px),rgba(255,255,255,.88) calc(50% + 1.2px),transparent calc(50% + 1.3px))}
.sign{height:clamp(30px,4.6vw,52px);display:grid;place-items:center;background:#0c0f17;color:#fff;font:640 clamp(11.5px,1.75vw,21px)/1 var(--fh);letter-spacing:-.01em;white-space:nowrap;position:relative}.sign:before{content:"";position:absolute;left:-4px;right:-4px;top:-5px;height:9px;border-radius:2px 2px 5px 5px;background:repeating-linear-gradient(90deg,var(--fill) 0 11px,#f4f1ea 11px 22px)}
.walk{height:5px;border-radius:9px;margin:0 -10px;background:linear-gradient(90deg,transparent,var(--cyan) 12%,var(--cyan) 88%,transparent)}
.what{list-style:none;margin:0;padding:18px 0 0}.what li{padding-right:6px;overflow-wrap:break-word;font-size:15px;line-height:1.42;color:var(--ink2);align-self:start}.what b{display:block;font:660 clamp(18px,2vw,22px)/1.2 var(--fh);letter-spacing:-.02em;color:var(--ink);margin-bottom:3px}.what .bad1{color:var(--red)}.what .nm2{display:none}
.lg{display:flex;flex-wrap:wrap;gap:6px 22px;color:var(--mute);font-size:14.5px;padding:18px 0 20px}.lg .pane,.ev .pane{display:inline-block;width:17px;height:17px;box-shadow:none;vertical-align:-3px;margin-right:8px;background-color:var(--wall,#1c212e)}.lg .pane.ok,.ev .pane.ok{background-color:#ffcf70}.lg .pane.problem,.ev .pane.problem{background-color:#e2473d}
.two{display:grid;grid-template-columns:minmax(0,270px) minmax(0,1fr);gap:20px clamp(28px,5vw,64px);align-items:center;margin-top:clamp(38px,5vw,60px)}.two h2{margin-top:0}.phone{border:9px solid #14161d;border-radius:38px;overflow:hidden;background:#14161d;aspect-ratio:390/780;box-shadow:0 40px 90px -40px rgba(0,0,0,.6),0 0 0 1px var(--line)}.phone img{display:block;width:100%;height:100%;object-fit:cover;object-position:top;border-radius:28px}
.good{list-style:none;margin:20px 0 0;padding:0}.good li{padding:11px 0 11px 36px;border-top:1px solid var(--line);position:relative;font-size:18px;font-weight:560;overflow-wrap:break-word}.good li:before{content:"";position:absolute;left:3px;top:18px;width:15px;height:8px;border:solid var(--mint);border-width:0 0 3px 3px;transform:rotate(-45deg)}.lead{color:var(--ink2);font-size:18px;margin:0;max-width:62ch}
ol.do .seen{color:var(--ink);font-size:18.5px;line-height:1.42;margin:0 0 8px}ol.do .why{margin:0;font-size:16px}ol.do .im{display:flex;gap:4px;align-items:center;color:var(--mute);font-size:14.5px;margin:12px 0 0}.im i{width:20px;height:6px;border-radius:9px;background:var(--line)}.im i.on{background:var(--cyan)}.im span{margin-left:7px}
.how{display:flex!important;flex-wrap:wrap;gap:10px 16px;align-items:center;justify-content:space-between;border-top:1px solid var(--line);margin-top:14px;padding-top:12px;color:var(--ink2)}ol.do .how b{display:inline;font-size:inherit;letter-spacing:0;margin:0}.how .said:empty{display:none}
.race{display:grid;gap:16px}.race .r1{display:grid;grid-template-columns:minmax(0,230px) minmax(0,1fr) auto;gap:4px 20px;align-items:center}.race .nm3{font-size:18px;font-weight:560;line-height:1.25;overflow-wrap:break-word}.race small{display:block;color:var(--mute);font-weight:400;font-size:14.5px}.race .tr i{display:block;height:46px;border-radius:0 12px 12px 0;background:color-mix(in srgb,var(--mute) 42%,transparent);min-width:4px}.race .ct{font:680 clamp(26px,3.4vw,40px)/1 var(--fh);letter-spacing:-.03em;min-width:2.4em;text-align:right;color:var(--ink2)}
.race .me1 .tr i{background:linear-gradient(90deg,var(--fill2),var(--fill));box-shadow:0 0 44px -6px color-mix(in srgb,var(--fill) var(--gl),transparent)}.race .me1 .nm3,.race .me1 .ct{color:var(--cyan)}.race .me1 .nm3{font-weight:680}
.edge1{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));gap:22px 34px;margin-top:30px}.edge1 div{border-top:1px solid var(--line);padding-top:13px;color:var(--ink2);overflow-wrap:break-word}.edge1 b{display:block;color:var(--ink);font-size:18px}.edge1 .e{display:block;color:var(--mint);font-weight:600;margin-top:6px}
.asked{width:fit-content;max-width:min(100%,620px);margin:0 0 24px auto;background:var(--fill);color:var(--onfill);border-radius:24px 24px 6px 24px;padding:14px 22px;font-size:19px;line-height:1.4;overflow-wrap:break-word}.ans{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));gap:16px}.ans+.asked{margin-top:34px}
.an{background:var(--glass);border:1px solid var(--line);border-radius:6px 24px 24px 24px;padding:18px 22px 20px;overflow-wrap:break-word}.an h3{margin:0 0 10px;font-size:19px}.an ul{list-style:none;margin:0;padding:0;color:var(--ink2)}.an li{padding:3px 0}.an .us{margin-top:8px;padding:9px 14px;border-radius:12px;font-weight:640;border:1.5px dashed var(--red);color:var(--red)}.an.yes .us{border:0;background:var(--fill);color:var(--onfill)}.an small{display:block;color:var(--mute);font-size:14.5px;margin-top:10px}
.qa summary small{display:block;font:400 15px/1.4 var(--fb);letter-spacing:0;color:var(--mute);margin-top:3px}.qa .ev{display:grid;grid-template-columns:18px minmax(0,1fr);gap:0 14px;padding:13px 0;border-top:1px solid var(--line);max-width:none}.ev .pane{margin:5px 0 0}.ev b{color:var(--ink);font-weight:600}.ev p{margin:2px 0 0!important}.ev small{display:block;color:var(--mute);font-size:14.5px;margin-top:2px}
.year{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:34px 0}.mo{border-top:3px solid color-mix(in srgb,var(--cyan) 60%,transparent);padding:14px 22px 0 0;position:relative;overflow-wrap:break-word}.mo:before{content:"";position:absolute;left:0;top:-9px;width:15px;height:15px;border-radius:50%;background:var(--cyan);box-shadow:0 0 0 5px var(--bg)}.mn{font:var(--wh) 15px/1.3 var(--fh);color:var(--cyan)}.mn strong{font-size:38px;letter-spacing:-.04em;line-height:1;display:block;color:var(--ink)}
.mo>b{display:block;font-size:17.5px;line-height:1.25;margin:4px 0 7px}.mo ul{margin:0;padding-left:17px;font-size:15px;line-height:1.42;color:var(--ink2)}.mo li{margin:0 0 5px}.mo li::marker{color:var(--mute)}
.price{margin-top:34px}.price .best b{color:var(--cyan)}
.video{position:relative;aspect-ratio:16/9;border-radius:var(--r);overflow:hidden;border:1px solid var(--line);background:#000}.video iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
.cta{margin-top:clamp(44px,6vw,72px);border-radius:var(--r);padding:clamp(28px,5vw,58px);border:1px solid color-mix(in srgb,var(--cyan) 34%,transparent);background:radial-gradient(90% 170% at 100% 0%,color-mix(in srgb,var(--cyan) 22%,transparent),transparent 64%),var(--bg2)}.cta h2{margin:0 0 8px;font-size:clamp(27px,4.2vw,46px)}.cta p{margin:0 0 24px;color:var(--ink2);font-size:18px}.go{display:inline-block;background:var(--fill);color:var(--onfill);font-weight:660;font-size:19px;line-height:1.3;text-decoration:none;padding:16px 30px;border-radius:99px;overflow-wrap:anywhere}
.qr-print{display:none}.from{border-top:1px solid var(--line);margin-top:clamp(40px,5vw,60px);padding-top:22px;color:var(--ink2)}.from .logo{display:block;max-height:52px;max-width:220px;margin-bottom:12px}.from+footer{padding-top:10px}
@media screen and (max-width:900px){.year{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media screen and (max-width:700px){.street .what{display:block;padding-top:10px}.what li{padding:12px 0;border-bottom:1px solid var(--line);font-size:15.5px}.what li b{display:flex;justify-content:space-between;gap:12px;font-size:18px}.what .nm2{display:inline;color:var(--ink)}.sign{letter-spacing:-.03em}.two{grid-template-columns:minmax(0,1fr)}.phone{max-width:230px}.race .r1{grid-template-columns:minmax(0,1fr) auto}.race .tr{grid-column:1/-1;order:3}.race .tr i{height:26px}.qa div{padding-right:0}}
@media screen and (max-width:460px){.year{grid-template-columns:minmax(0,1fr);gap:26px}}
@media print{.shot{height:1.1in;border-radius:14px 14px 0 0}.street{margin-top:6px;padding:0 18px}.pane{height:.17in;box-shadow:none!important}.panes{gap:4px 6px;padding:6px 8px}.pane{width:calc((100% - (var(--c) - 1)*6px)/var(--c))}.sign{height:.21in;font-size:9pt}.sign:before{height:5px;top:-3px}.what{padding-top:6px}.what li{font-size:7.8pt;line-height:1.25}.what b{font-size:10pt;margin:0}.lg{font-size:7.8pt;padding:6px 0 8px}.lg .pane,.ev .pane{width:9px;height:9px;margin-right:4px;vertical-align:-1px}
.two{grid-template-columns:1.25in minmax(0,1fr);gap:0 20px;margin-top:10px;break-inside:avoid}.phone{border-width:4px;border-radius:14px}.phone img{border-radius:10px}.good{margin-top:5px}.good li{font-size:9pt;padding:2px 0 2px 18px}.good li:before{width:7px;height:4px;top:6px;border-width:0 0 1.6px 1.6px}.lead{font-size:9pt}ol.do .seen{font-size:9pt;margin:0 0 2px}ol.do .why{font-size:8.2pt}ol.do .im{margin-top:3px;font-size:7.6pt}.im i{height:3px;width:12px}.how{margin-top:4px;padding-top:4px}
.race{gap:4px;break-inside:avoid}.race .r1{grid-template-columns:1.7in minmax(0,1fr) auto}.race .nm3{font-size:9pt}.race small{font-size:7.6pt}.race .tr i{height:15px;border-radius:0 4px 4px 0}.race .ct{font-size:13pt}.edge1{gap:8px 16px;margin-top:9px;grid-template-columns:repeat(3,1fr)}.edge1 div{padding-top:4px;break-inside:avoid}.edge1 b{font-size:9pt}.edge1 .e{margin-top:1px}.asked{font-size:9.4pt;padding:5px 12px;margin-bottom:6px;border-radius:12px 12px 3px 12px}.ans{gap:7px;grid-template-columns:repeat(3,1fr)}.an{padding:6px 10px;border-radius:3px 12px 12px 12px;break-inside:avoid}.an h3{font-size:9.4pt;margin:0 0 2px}.an li{padding:0}.an .us{margin-top:3px;padding:2px 7px;border-radius:5px}.an small{font-size:7.6pt;margin-top:3px}
.qa summary small{font-size:8pt;margin:0}.qa .ev{padding:3px 0;grid-template-columns:10px minmax(0,1fr);gap:0 7px;break-inside:avoid}.ev .pane{margin:2px 0 0}.ev small{font-size:7.6pt;margin:0}.qa{break-inside:auto}.year{gap:10px 0;grid-template-columns:repeat(4,1fr)}.mo{padding:5px 10px 0 0;break-inside:avoid;border-top-width:1.5px}.mo:before{width:7px;height:7px;top:-4.5px;box-shadow:none}.mn{font-size:7.8pt}.mn strong{font-size:14pt;display:inline;margin-left:4px}.mo>b{font-size:8.8pt;margin:1px 0 2px}.mo ul{font-size:7.8pt;line-height:1.25}.mo li{margin:0}.price{margin-top:10px}
.video,.vt{display:none}.cta{margin-top:12px;padding:10px 14px;border-radius:10px;break-inside:avoid}.cta h2{font-size:14pt;margin:0}.cta p{font-size:9pt;margin:0 0 5px}.go{padding:4px 14px;font-size:9.4pt}.qr-print{display:flex;align-items:center;gap:12px;margin-top:10px;font-size:8pt;break-inside:avoid}.qr-print svg{width:.9in;height:.9in}.from{margin-top:10px;padding-top:6px}.from .logo{max-height:26px;margin-bottom:3px}}
"""
SHEET_CSS = """
@page{size:Letter;margin:0}*{box-sizing:border-box;min-width:0}html,body{margin:0;background:#fff}body{font:400 13.4px/1.4 var(--fb);color:var(--ink);font-variant-numeric:tabular-nums;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.sheet{width:8.5in;height:11in;display:flex;flex-direction:column;overflow:hidden;margin:0 auto;background:#fff}h1,h2,.fx b,.end b{font-family:var(--fh)}
.head{padding:.34in .55in .2in;background:radial-gradient(80% 130% at 90% 0%,color-mix(in srgb,var(--fill) 20%,transparent),transparent 70%),var(--bg2)}.tp{display:flex;justify-content:space-between;align-items:center;gap:20px;font-size:12.5px;color:var(--ink2)}.tp .logo{display:block;max-height:.42in;max-width:2in}.tp b{font-size:15px;color:var(--ink)}
h1{font-size:37px;font-weight:var(--wh);line-height:1.04;margin:.17in 0 0;letter-spacing:var(--tight);text-wrap:balance;overflow-wrap:anywhere}h1.long{font-size:28px}
.street{margin:.2in 0 0;padding:0;max-width:none}.pane{height:.2in;box-shadow:none!important}.panes{gap:6px 8px;padding:9px 10px 8px}.pane{width:calc((100% - (var(--c) - 1)*8px)/var(--c))}.row5{gap:0 13px}.sign{height:.27in;font-size:13px}.sign:before{height:7px;top:-4px}.what{padding:7px 0 0}.what li{font-size:11.5px}.what b{font-size:14px;margin:0}.what .q1{display:none}.lg{padding:9px 0 0;font-size:11px}.lg .pane{width:11px;height:11px;margin-right:5px;vertical-align:-1px}
.body{flex:1;display:flex;flex-direction:column;padding:.02in .55in .32in;min-height:0}.body h2{font-size:15.5px;font-weight:680;letter-spacing:-.015em;margin:.17in 0 .06in}.fx{display:grid;grid-template-columns:.36in 1fr;gap:0 .1in;padding:.065in 0;border-top:1px solid var(--line)}.fx i{font:var(--wh) 27px/1 var(--fh);color:var(--cyan);font-style:normal}.fx b{font-size:16.5px;font-weight:660;line-height:1.2;display:block;letter-spacing:-.01em}.fx span{color:var(--ink2)}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:.36in}.rw{display:grid;grid-template-columns:1.25in 1fr auto;gap:.1in;align-items:center;margin:0 0 5px;font-size:12.3px;line-height:1.2}.rw .t i{display:block;height:15px;border-radius:0 5px 5px 0;background:#c4c9d3}.rw .c{font-weight:680;min-width:.36in;text-align:right}.rw.you{font-weight:680;color:var(--cyan)}.rw.you .t i{background:var(--fill)}
.ai{display:flex;gap:6px;flex-wrap:wrap}.ai span{border-radius:7px;padding:4px 10px;font-size:12.3px;font-weight:600;border:1.3px dashed var(--red);color:var(--red)}.ai span.y{border:1.3px solid var(--fill);background:var(--fill);color:var(--onfill)}.ls{margin:0;padding:0;list-style:none}.ls li{margin:0 0 4px}.ls.ok1 li{padding-left:20px;position:relative}.ls.ok1 li:before{content:"";position:absolute;left:2px;top:5px;width:9px;height:4px;border:solid var(--mint);border-width:0 0 2px 2px;transform:rotate(-45deg)}.sm{color:var(--mute);font-size:11.5px;margin:6px 0 0}
.end{margin-top:auto;display:grid;grid-template-columns:1fr auto;gap:.3in;align-items:center;border-top:2px solid var(--cyan);padding-top:.13in}.end b{font-size:19px;line-height:1.2;display:block;margin-bottom:3px;letter-spacing:-.015em}.end svg{display:block}.fine{font-size:10px;color:var(--mute);margin-top:.08in}
@media screen{html,body{background:#dfe2e8}.sheet{margin:.3in auto;box-shadow:0 20px 70px rgba(0,0,0,.2)}}@media screen and (max-width:830px){.sheet{width:auto;height:auto;margin:0}.head,.body{padding-left:18px;padding-right:18px}.cols{grid-template-columns:minmax(0,1fr);gap:0}.end{margin-top:26px}.tp{flex-wrap:wrap}h1{font-size:31px}.rw{grid-template-columns:minmax(0,38%) 1fr auto}.street{overflow:hidden}.what{display:none!important}.sign{font-size:11px}.panes{padding:8px 5px}}
"""
INDEX_CSS = """
.lane{list-style:none;margin:22px 0 0;padding:0}.lane li{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1.6fr) auto;gap:10px 34px;align-items:center;padding:22px 0;border-top:1px solid var(--line)}.ow b{display:block;font:660 23px/1.2 var(--fh);letter-spacing:-.02em;overflow-wrap:break-word}.lane span{color:var(--mute);font-size:15px;overflow-wrap:anywhere}
.strip{display:flex;gap:10px}.grp{display:flex;gap:3px;flex:1 1 0}.strip .pane{flex:1 1 0;width:auto;height:34px;box-shadow:none}.tot{color:var(--ink2);text-align:right;line-height:1.35}.tot b{font:680 34px/1 var(--fh);letter-spacing:-.03em}.tot b.neg{color:var(--red)}.pg1{grid-column:2/-1;font-weight:560;margin-top:-2px}
@media screen and (max-width:700px){.lane li{grid-template-columns:minmax(0,1fr) auto}.strip{grid-column:1/-1;grid-row:2;gap:6px}.grp{gap:2px}.strip .pane{height:26px;border-width:1px}.pg1{grid-column:1/-1}.tot span{display:none}}
@media print{.lane{margin-top:6px}.lane li{padding:6px 0;gap:2px 18px;break-inside:avoid}.ow b{font-size:11pt}.lane span{font-size:8pt}.strip .pane{height:13px}.tot b{font-size:14pt}}
"""
CLASSIC = "#d9a441"          # the dossier's own gold, when the builder has given no color


def hexcolor(v, default):
    return v if isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v) else default


def dress(audit, style, base=None):
    """What the owner's page wears: the builder's own brand, never AI Momentum Studio's. "plain" is their colors on their ground.
    "classified" is the same brand after dark. With their Brand Kit still in the folder, its typefaces come too."""
    pb = audit.get("prepared_by") or {}
    accent = hexcolor(pb.get("accent"), CLASSIC if style == "classified" else "#12379b")
    paper, ink = hexcolor(pb.get("paper"), "#ffffff"), hexcolor(pb.get("ink"), "#0f1424")
    t = brand("plain")
    tk = find_up("Design/System/tokens.json", base) if base else None
    if tk:
        try:
            kit = brand(tk)
            if str(json.loads(tk.read_text(encoding="utf-8"))["color"]["accent"]).lower() == accent.lower():
                t = kit
        except (ValueError, OSError, KeyError, TypeError):
            pass
    white = {"bg": "#ffffff", "surface": "#f5f6f8", "ink": ink if contrast(ink, "#ffffff") > 7 else "#0f1424", "accent": accent}
    if style == "classified":
        dark = wear({"bg": blend("#07080c", accent, .06), "surface": blend("#0e1017", accent, .1), "ink": "#f5f2ea", "accent": accent})
        look = {"screen": dark, "paper": wear(white), "inked": dark, "scheme": "dark"}
    else:
        day = wear({"bg": paper, "ink": ink, "accent": accent})
        look = {"screen": day, "paper": wear(white), "inked": wear(white), "scheme": "dark" if light_of(paper) < .2 else "light"}
    mark = data_uri(base, (pb.get("logo_dark") or pb.get("logo")) if look["scheme"] == "dark" else pb.get("logo"))
    return dict(t, **look, name=pb.get("name") or "", kit=True, logo=f'<img class="logo" src="{mark}" alt="{E(pb.get("name", ""))}">' if mark else "")


def day_words(d):
    """2026-12-02 as December 2, 2026."""
    try:
        x = date.fromisoformat(str(d))
    except ValueError:
        return str(d or "")
    return f"{x:%B} {x.day}, {x.year}"


def some(n, one, more=None):
    return f"{n} {one if n == 1 else more or one + 's'}"


def pane(fs, fid):
    st = fs.get(fid, {}).get("status", "not_checked")
    return f'<i class="pane {st if st in STATUSES else "not_checked"}" title="{E(FINDINGS[fid]["title"])}: {LABEL.get(st, LABEL["not_checked"]).lower()}"></i>'


def street(audit, legend=True):
    """The picture: five shops, one for each question a nearby customer asks, with one window for every check. Lit, broken or dark: it is a count, never a score."""
    fs, sc = audit["findings"], scores(audit)
    ok, bad = sum(x["ok"] for x in sc), sum(x["problem"] for x in sc)
    shops = "".join(f'<div class="shop" style="--c:{SHOP_COLUMNS[x["key"]]}"><div class="panes">' + "".join(pane(fs, f["id"]) for f in CATALOG["findings"] if f["area"] == x["key"]) + f'</div><div class="sign">{E(x["name"])}</div></div>' for x in sc)
    say = lambda x: (f'<span class="bad1">{some(x["problem"], "gap")}</span>' if x["problem"] else "<span>No gap seen</span>" if x["ok"] else "<span>Not checked</span>")      # noqa: E731
    what = "".join(f'<li><b><span class="nm2">{E(x["name"])}</span>{say(x)}</b><span class="q1">{E(x["question"])}</span></li>' for x in sc)
    key = "".join(f'<span><i class="pane {k}"></i>{w}</span>' for k, w in (("ok", "Lit: in place"), ("problem", "Broken: needs work"), ("not_checked", "Dark: not checked"))) if legend else ""
    return (f'<div class="street"><div class="row5" role="img" aria-label="{ok} of {ok + bad} checks in place. {bad} need work. {len(FINDINGS) - ok - bad} were not checked.">{shops}</div><div class="walk"></div>'
            f'<ul class="what row5">{what}</ul>' + (f'<div class="lg">{key}</div>' if key else "") + "</div>")


def changes(old, new):
    """What moved between two audits of the same business. Only checks made both times are compared."""
    of, nf = old.get("findings") or {}, new.get("findings") or {}
    both = [i for i in FINDINGS if of.get(i, {}).get("status") in ("ok", "problem") and nf.get(i, {}).get("status") in ("ok", "problem")]
    closed = [FINDINGS[i] for i in both if of[i]["status"] == "problem" and nf[i]["status"] == "ok"]
    opened = [FINDINGS[i] for i in both if of[i]["status"] == "ok" and nf[i]["status"] == "problem"]
    still = [FINDINGS[i] for i in both if of[i]["status"] == "problem" and nf[i]["status"] == "problem"]
    num = lambda d, k: d.get(k) if isinstance(d.get(k), (int, float)) and not isinstance(d.get(k), bool) else None
    ob, nb = old.get("business") or {}, new.get("business") or {}
    oa, na = old.get("ai_answers") or [], new.get("ai_answers") or []
    return {"from": old.get("compiled", ""), "closed": closed, "opened": opened, "still": still,
            "reviews": (num(ob, "reviews"), num(nb, "reviews")), "rating": (num(ob, "rating"), num(nb, "rating")),
            "ai": ((sum(1 for q in oa if q.get("named")), len(oa)), (sum(1 for q in na if q.get("named")), len(na)))}


def number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def headline(audit, since=None):
    """Their own name, then what was found. People look for their own name first, and for what is right before what is wrong."""
    sc, name = scores(audit), audit["business"]["name"]
    ok, bad = sum(x["ok"] for x in sc), sum(x["problem"] for x in sc)
    closed = len(changes(since, audit)["closed"]) if since else 0
    if closed:
        return f"{name}: {some(closed, 'gap')} closed since {day_words(since.get('compiled', ''))}."
    if not ok + bad:
        return f"{name}: no checks have been made yet."
    return f"{name}: " + (f"{some(ok, 'thing')} working, {bad} worth fixing." if ok and bad else f"{some(bad, 'thing')} worth fixing." if bad else f"all {some(ok, 'thing')} checked {'is' if ok == 1 else 'are'} in place.")


def seen_numbers(audit):
    """The numbers a customer meets first, each one only when it was seen."""
    b, o = audit["business"], []
    riv = [r["reviews"] for r in (audit.get("rivals") or []) if number(r.get("reviews"))]
    if number(b.get("reviews")):
        o.append({"label": "Google reviews", "value": b["reviews"], "note": f"The most reviewed nearby rival has {max(riv)}" if riv else "", "tone": "bad" if riv and max(riv) > b["reviews"] else ""})
    if number(b.get("rating")):
        o.append({"label": "Star rating on Google", "value": b["rating"], "note": "", "tone": "bad" if b["rating"] < 4 else ""})
    ai = audit.get("ai_answers") or []
    if ai:
        n = sum(1 for q in ai if q["named"])
        o.append({"label": "AI answers that name the business", "value": f"{n} of {len(ai)}", "note": "", "tone": "bad" if n * 2 < len(ai) else ""})
    site = audit.get("site") or {}
    if site.get("reached"):
        o.append({"label": "For the website to answer", "value": f'{site["seconds_to_answer"]}s', "note": "Measured once, on " + day_words(site.get("seen", "")), "tone": "bad" if site["seconds_to_answer"] > 4 else ""})
    return o[:4]


def render(audit, style, view, base=None, since=None):
    b, pb, fs = audit["business"], audit.get("prepared_by") or {}, audit["findings"]
    classified, mine = style == "classified", view == "builder"
    title = "Audit worksheet" if mine else "Local Presence Dossier" if classified else "Local Presence Audit"
    theme = None if mine else dress(audit, style, base)          # the worksheet is the builder's own page, so it keeps the AI Momentum Studio look
    sc, probs = scores(audit), ranked(audit)
    top, name = probs[:4], b["name"]
    n_ok, n_bad = sum(x["ok"] for x in sc), sum(x["problem"] for x in sc)
    checked = n_ok + n_bad
    photo = data_uri(base, b.get("photo"))
    P = []
    lede = (f'Start here: {top[0]["fix_title"]}. ' if top else "") + f"{checked} of {len(FINDINGS)} points checked. The rest are marked not checked, not guessed."
    nums = seen_numbers(audit)
    P.append(hero((pb.get("name") or title) if not mine else name, title, f'{b["category"]} · {b["town"]} · {day_words(audit.get("compiled", ""))}', headline(audit, since), lede, "calm" if mine else "",
                  "Eyes only" if classified and not mine else "", picture=street(audit), after=figs(nums) + ('<div style="height:26px"></div>' if nums else ""), theme=theme, wide=True) + '<main class="in">')
    if photo:                                                    # their own front door, above their name
        P[0] = P[0].replace('">', f'"><div class="shot"><img src="{photo}" alt="{E(name)}"></div>', 1)
    # what changed since the last audit
    if since:
        ch = changes(since, audit)
        cells = [{"label": f"gap{'s' if len(ch['closed']) != 1 else ''} closed", "value": len(ch["closed"]), "tone": "good" if ch["closed"] else ""}, {"label": f"new gap{'s' if len(ch['opened']) != 1 else ''}", "value": len(ch["opened"]), "tone": "bad" if ch["opened"] else ""}]
        o, n = ch["reviews"]
        if o is not None and n is not None:
            cells.append({"label": "Google reviews", "value": f"{o} → {n}", "tone": "good" if n > o else ""})
        (on, ot), (nn, nt) = ch["ai"]
        if ot and nt:
            cells.append({"label": "AI answers naming the business", "value": f"{on}/{ot} → {nn}/{nt}", "tone": "good" if nn * ot > on * nt else ""})
        P.append(f'<section class="moved"><h2>What changed since {E(day_words(ch["from"]))}</h2>{figs(cells)}' + ('<ul class="good">' + "".join(f'<li>{E(f["fix_title"])}: done</li>' for f in ch["closed"]) + "</ul>" if ch["closed"] else "")
                 + '<p class="note">Only checks made in both audits are compared.</p></section>')
    # a message from the person who prepared it
    emb = video_embed(pb.get("video"))
    if emb:
        P.append(f'<h2 class="vt">A message for you</h2><div class="video"><iframe src="{E(emb)}" title="A message from {E(pb.get("name") or "the person who prepared this")}" '
                 'loading="lazy" allow="fullscreen; picture-in-picture" allowfullscreen referrerpolicy="no-referrer"></iframe></div>' + (f'<p class="note vt">Recorded for {E(name)} by {E(pb["name"])}.</p>' if pb.get("name") else ""))
    # strengths first: an owner reads faults about their life's work. Beside them, their own website as a phone shows it
    good = [FINDINGS[i] for i in FINDINGS if fs.get(i, {}).get("status") == "ok"]
    shot = data_uri(base, b.get("screenshot"))
    if good or b.get("summary") or b.get("known_for") or shot:
        words = (f'<div class="strong"><h2>{E(b.get("known_for") or "What is already working")}</h2>' + (f'<p class="lead">{E(b["summary"])}</p>' if b.get("summary") else "")
                 + ('<ul class="good">' + "".join(f'<li>{E(f["title"])}</li>' for f in good) + "</ul>" if good else "") + "</div>")
        P.append(f'<div class="two"><div class="phone"><img src="{shot}" alt="The home page of {E(name)} as a phone shows it"></div>{words}</div>' if shot else words)
    # opportunities
    if top:
        P.append(f'<h2>The {some(len(top), "fix", "fixes") if len(top) > 1 else "fix"} worth making first</h2><ol class="do first">')
        for i, f in enumerate(top):
            how = ""
            if mine:
                how = (f'<div class="pc how"><span>Fix it with: say <b>{E(f["say"])}</b> ({E(f["tool"])})</span><span class="vh" id="say{i}">{E(f["say"])}</span><button type="button" class="btn" data-copy="say{i}" aria-label="Copy: {E(f["say"])}" hidden>Copy</button><span class="said" role="status"></span></div>' if f["tool"]
                       else f'<div class="how"><span><b>No AI Momentum Studio tool yet:</b> {E(CATALOG["gaps"][f["gap"]])}. Do this one by hand for now.</span></div>')
            P.append(f'<li class="opp"><b>{E(f["fix_title"])}</b><p class="seen">{E(fs[f["id"]]["seen"])}</p><p class="why">{E(f["why"])}</p>'
                     f'<p class="im">{"<i class=on></i>" * f["weight"]}{"<i></i>" * (5 - f["weight"])}<span>Impact, {f["weight"]} of 5</span></p>{how}</li>')
        P.append("</ol>" + (f'<p class="note">{some(len(probs) - len(top), "more gap is", "more gaps are")} listed under every check, below.</p>' if len(probs) > len(top) else ""))
    elif checked:
        P.append("<h2>No gaps were found in the checks that were made</h2>")
    # head to head
    rivals = audit.get("rivals") or []
    if rivals:
        rows = [{"name": name, "reviews": b.get("reviews"), "rating": b.get("rating"), "you": True}] + [dict(r, you=False) for r in rivals]
        counted = [r for r in rows if number(r.get("reviews"))]
        if number(b.get("reviews")) and len(counted) >= 2:
            most = max(r["reviews"] for r in counted) or 1
            ahead = sum(1 for r in counted if not r["you"] and r["reviews"] > b["reviews"])
            P.append(f'<h2>Google reviews: {E(name)} has {E(b["reviews"])}. ' + (f"{ahead} of {len(counted) - 1} nearby rivals have more." if ahead else "No nearby rival checked has more.") + '</h2><div class="race">')
            for r in sorted(counted, key=lambda r: -r["reviews"]):
                P.append(f'<div class="r1{" me1" if r["you"] else ""}"><div class="nm3">{E(r["name"])}' + (f'<small>{E(r["rating"])} stars</small>' if r.get("rating") is not None else "") + f'</div><div class="tr"><i style="width:{max(1, round(100 * r["reviews"] / most))}%"></i></div><div class="ct">{E(r["reviews"])}</div></div>')
            P.append("</div>")
        else:
            P.append("<h2>Side by side with nearby rivals</h2>")
        notes = [r for r in rivals if r.get("strength") or r.get("edge")]
        if notes:
            P.append('<div class="edge1">' + "".join(f'<div><b>{E(r["name"])}</b>{E(r.get("strength", ""))}' + (f'<span class="e">Your edge: {E(r["edge"])}</span>' if r.get("edge") else "") + "</div>" for r in notes) + "</div>")
        srcs = sorted({f'{r["source"]} on {day_words(r["on"])}' for r in rivals if r.get("source")} | ({f'{b["rating_source"]} on {day_words(b["rating_on"])}'} if b.get("rating_source") else set()))
        P.append(f'<p class="note">Ratings and review counts as seen at {E("; ".join(srcs))}.</p>' if srcs else "")
    # AI answers: the question as it was asked, and who each tool named
    ai = audit.get("ai_answers") or []
    if ai:
        P.append(f'<h2>{E(name)} was named in {sum(1 for q in ai if q["named"])} of {len(ai)} answers from AI tools</h2>')
        for q0 in dict.fromkeys(q["question"] for q in ai):
            P.append(f'<p class="asked">{E(q0)}</p><div class="ans">')
            for q in (q for q in ai if q["question"] == q0):
                P.append(f'<div class="an{" yes" if q["named"] else ""}"><h3>{E(q["tool"])}</h3>' + ("<ul>" + "".join(f"<li>{E(x)}</li>" for x in q["others"]) + "</ul>" if q.get("others") else "")
                         + f'<p class="us" style="margin-bottom:0">{E(name)}: {"named" if q["named"] else "not named"}</p><small>{E(day_words(q["on"]))}</small></div>')
            P.append("</div>")
        P.append('<p class="note">AI answers change from one asking to the next. This is what these tools said on the dates shown.</p>')
    # every check, folded away
    P.append('<h2>Every check, and where it was seen</h2>')
    for x in sc:
        P.append(f'<details class="qa" open><summary>{E(x["name"])}<small>{x["ok"]} in place · {x["problem"]} to fix · {x["not_checked"]} not checked</small></summary><div>')
        for f in (f for f in CATALOG["findings"] if f["area"] == x["key"]):
            got = fs.get(f["id"], {"status": "not_checked"})
            done = got.get("status", "not_checked") != "not_checked"
            P.append(f'<div class="ev">{pane(fs, f["id"])}<div style="padding:0"><b>{E(f["title"])}</b>' + (f'<p>{E(got.get("seen", ""))}</p><small>Seen at {E(got.get("source", ""))} on {E(day_words(got.get("on", "")))}.</small>' if done else "<small>Not checked for this report.</small>") + "</div></div>")
        P.append("</div></details>")
    plan, offer = sorted(audit.get("plan") or [], key=lambda x: x.get("month", 0)), audit.get("offer") or {}
    if plan:
        P.append('<h2>Twelve months, one step at a time</h2><ol class="year">' + "".join(f'<li class="mo"><div class="mn">Month<strong>{int(x["month"])}</strong></div><b>{E(x["title"])}</b><ul>' + "".join(f"<li>{E(it)}</li>" for it in x["items"]) + "</ul></li>" for x in plan) + "</ol>")
        if offer.get("monthly") or offer.get("annual"):
            both = [("Month by month", offer.get("monthly"), ""), ("The full year", offer.get("annual"), " best")]
            P.append(f'<div class="figs price" style="--k:{sum(1 for x in both if x[1])}">' + "".join(f'<div class="fig{c}"><span>{w}</span><b class="words">{E(v)}</b></div>' for w, v, c in both if v) + "</div>" + (f'<p class="note">{E(offer["note"])}</p>' if offer.get("note") else ""))
    if pb.get("cta_url") and pb.get("cta_label") and not mine:
        P.append(f'<section class="cta"><h2>Ready when you are, {E(name)}.</h2><p>' + (f'{E(pb["name"])} prepared this for you and can walk you through it.' if pb.get("name") else "The next step is a short conversation.")
                 + f'</p><a class="go" href="{E(pb["cta_url"])}" rel="noopener">{E(pb["cta_label"])}</a></section>')
    if audit.get("published_url") and not mine:
        P.append(f'<div class="qr-print">{qr.svg(audit["published_url"], 120)}<span>Scan to open this page<br>{E(audit["published_url"])}</span></div>')
    if pb.get("name"):
        P.append(f'<div class="from">{theme["logo"] if theme else ""}Prepared by {E(pb["name"])}' + (f' · {E(pb["contact"])}' if pb.get("contact") else "") + "</div>")
    P.append(footer(f'Compiled from public pages{" and what the owner told us" if (audit.get("permission") or {}).get("owner_agreed") else ""} on the dates shown. '
                    "Nothing here is an estimate: a check that could not be made is marked not checked." + (f' Photo: {b["photo_credit"]}.' if photo and b.get("photo_credit") else ""), theme=dict(theme, name="") if theme else None) + "</main>")
    head = ('<meta name="robots" content="noindex,nofollow,noarchive">' + f'<meta property="og:title" content="{E(name)}: {E(title)}"><meta property="og:description" content="{n_bad} gaps found, {n_ok} things in place. Prepared for {E(name)}.">')
    # the builder works from the worksheet, so its checks start open
    return page(f"{name}: {title}", "".join(P), "en", "document.querySelectorAll('details.qa').forEach(d=>d.open=true)" if mine else "", PAGE_CSS, theme).replace("<title>", head + "<title>", 1)


def clip(text, n):
    t = " ".join(str(text or "").split())
    return t if len(t) <= n else t[:n - 1].rsplit(" ", 1)[0] + "…"


def render_leave(audit, base):
    """One printed page in the builder's brand: the name, the street, the three fixes, the review bars, and a code that leads to the full page."""
    b, pb, fs = audit["business"], audit.get("prepared_by") or {}, audit["findings"]
    theme, probs, ai = dress(dict(audit, prepared_by=dict(pb, paper="")), "plain", base), ranked(audit), audit.get("ai_answers") or []
    checked = sum(x["ok"] + x["problem"] for x in scores(audit))
    head = headline(dict(audit, business=dict(b, name=clip(b["name"], 44))))
    who = theme["logo"] or (f'<b>{E(pb["name"])}</b>' if pb.get("name") else "<b>Local presence audit</b>")
    P = [f'<div class="sheet"><div class="head"><div class="tp">{who}<span>{E(b["category"])} · {E(b["town"])} · {E(day_words(audit.get("compiled", "")))}</span></div><h1{" class=long" if len(head) > 52 else ""}>{E(head)}</h1>{street(audit)}</div><div class="body">']
    if probs:
        P.append(f'<h2>The {"three fixes" if len(probs) > 2 else "two fixes" if len(probs) == 2 else "fix"} worth making first</h2>')
        for i, f in enumerate(probs[:3], 1):
            P.append(f'<div class="fx"><i>{i}</i><div><b>{E(f["fix_title"])}</b><span>{E(clip(fs[f["id"]]["seen"], 150))}</span></div></div>')
    rows = [{"name": b["name"], "reviews": b.get("reviews"), "you": True}] + [dict(x, you=False) for x in (audit.get("rivals") or [])]
    counted = sorted((x for x in rows if number(x.get("reviews"))), key=lambda x: -x["reviews"])[:4]
    if not any(x["you"] for x in counted):
        counted = []
    left = right = ""
    if len(counted) >= 2:
        most = max(x["reviews"] for x in counted) or 1
        left = "<div><h2>Google reviews, side by side</h2>" + "".join(
            f'<div class="rw{" you" if x["you"] else ""}"><div>{E(clip(x["name"], 26))}</div><div class="t"><i style="width:{max(2, round(100 * x["reviews"] / most))}%"></i></div><div class="c">{E(x["reviews"])}</div></div>' for x in counted) + "</div>"
    if ai:
        right = (f'<div><h2>AI tools named you in {sum(1 for q in ai if q["named"])} of {len(ai)} answers</h2><div class="ai">' + "".join(f'<span class="{"y" if q["named"] else ""}">{E(clip(q["tool"], 22))}: {"named" if q["named"] else "not named"}</span>' for q in ai[:5])
                 + f'</div><p class="sm">Asked: "{E(clip(ai[0]["question"], 70))}"</p></div>')
    good = [FINDINGS[i]["title"] for i in FINDINGS if fs.get(i, {}).get("status") == "ok"]
    ticks = lambda n: '<div><h2>Already in place</h2><ul class="ls ok1">' + "".join(f"<li>{E(clip(g, 62))}</li>" for g in good[:n]) + "</ul></div>" if good else ""      # noqa: E731
    if not right:
        right = ticks(4)
    if left or right:
        P.append(f'<div class="cols">{left}{right}</div>')
    plan = sorted(audit.get("plan") or [], key=lambda x: x.get("month", 0))[:3]
    strong = ticks(3) if ai else ""
    first = ('<div><h2>The first three months</h2><ul class="ls">' + "".join(f'<li><strong>Month {int(x["month"])}:</strong> {E(clip("; ".join(x["items"][:2]), 78))}</li>' for x in plan) + "</ul></div>") if plan else ""
    if strong or first:
        P.append(f'<div class="cols">{strong}{first}</div>')
    url = audit.get("published_url") or ""
    P.append(f'<div class="end"><div><b>{"The full report, with every check and a twelve-month plan, is one scan away." if url else "The full report covers every check and a twelve-month plan."}</b>'
             + (E(pb["name"]) + (f' · {E(pb["contact"])}' if pb.get("contact") else "") if pb.get("name") else "") + (f'<div class="sm" style="margin:2px 0 0">{E(url)}</div>' if url else "")
             + '<div class="fine">Compiled from public pages' + (" and what the owner told us" if (audit.get("permission") or {}).get("owner_agreed") else "") + f' on {E(day_words(audit.get("compiled", "")))}. {checked} of {len(FINDINGS)} points checked. Nothing here is an estimate: what could not be checked is not counted.</div></div>'
             + (qr.svg(url, 112) if url else "") + "</div></div></div>")
    street_css = PAGE_CSS[PAGE_CSS.index(".street{"):PAGE_CSS.index(".two{")]
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">'
            f'<title>{E(b["name"])}: local presence audit, one page</title><style>{tokens_css(dict(theme, screen=theme["paper"], inked=theme["paper"]))}{street_css}{SHEET_CSS}</style></head><body>' + "".join(P) + "</body></html>")


def cmd_leave(a):
    audit = load(a.file)
    base = Path(a.file).resolve().parent
    fix, _look = problems(audit, base)
    if fix:
        for x in fix:
            print("FIX   " + x)
        sys.exit(f"{len(fix)} thing(s) to fix before a sheet is made. Run: audit.py check {a.file}")
    out = base / "leave-behind.html"
    out.write_text(render_leave(audit, base), encoding="utf-8")
    print(json.dumps({"page": str(out), "has_code": bool(audit.get("published_url")),
                      "note": "One Letter-size page. Print it from a browser, or make a PDF with: node leave_pdf.mjs " + str(out) + ". "
                              + ("The code leads to the published page." if audit.get("published_url") else "There is no code on it yet: publish the page and set published_url, then run this again.")}, indent=1))


def slugify(name):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", str(name).lower())).strip("-")[:50]


def cmd_batch(a):
    try:
        rows = list(csv.DictReader(Path(a.list).read_text(encoding="utf-8-sig").splitlines()))
    except OSError as e:
        sys.exit(f"Cannot read the list: {e}")
    if not rows or not {"name", "category", "town"} <= {k.strip().lower() for k in rows[0]}:
        sys.exit("The list is a CSV file whose first line is: name,category,town,url (url may be left empty).")
    if len(rows) > 50:
        sys.exit("At most 50 businesses in one list. Each still needs its own checks; a shorter list done well beats a long one done thinly.")
    out = []
    for row in rows:
        r = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
        slug = slugify(r.get("name", ""))
        if not (slug and len(slug) >= 2 and r.get("category") and r.get("town")):
            out.append({"name": r.get("name", ""), "started": False, "why": "a name, a category and a town are all needed"})
            continue
        f = Path("Audits") / slug / "audit.json"
        if f.exists():
            out.append({"name": r["name"], "slug": slug, "started": False, "why": "an audit with this name is already there; it was left as it is"})
            continue
        cmd_new(argparse.Namespace(slug=slug, name=r["name"], category=r["category"], town=r["town"], url=r.get("url", ""), quiet=True))
        site = None
        if r.get("url") and not a.no_site:
            audit = load(f)
            m = measure(r["url"])
            audit["site"] = m
            for fid, (status, seen) in site_suggestions(m).items():
                audit["findings"][fid] = {"status": status, "seen": seen, "source": m.get("final_url") or m["url"], "on": m["seen"], "by": "audit.py site"}
            save(f, audit)
            site = "measured" if m.get("reached") else "not reached"
        out.append({"name": r["name"], "slug": slug, "started": True, "audit": str(f), "website": site or "no address given"})
    print(json.dumps({"businesses": out, "note": "Each audit is started and its website measured where an address was given. Every other check is still made one business at a time: "
                      "do not copy findings from one business to another, and do not mark a check without seeing it for that business. `audit.py index` lists them all."}, indent=1))


def cmd_index(a):
    root = Path("Audits")
    rows = []
    for f in sorted(root.glob("*/audit.json")):
        try:
            au = json.loads(f.read_text(encoding="utf-8"))
            sc = scores(au)
        except (ValueError, KeyError, OSError):
            continue
        n_ok, n_bad = sum(x["ok"] for x in sc), sum(x["problem"] for x in sc)
        made = root / "_site" / str(au.get("address")) / "index.html"
        rows.append((au["business"], n_ok, n_bad, n_ok + n_bad, f.parent.name, made if made.is_file() else None, au.get("published_url") or "", (f.parent / "leave-behind.html").is_file(), au["findings"]))
    if not rows:
        sys.exit("No audits found in the Audits folder here.")
    rows.sort(key=lambda x: -x[2])
    link = lambda href, w: f'<a href="{E(href)}">{w}</a>'  # noqa: E731
    lane = "".join(
        f'<li><div class="ow"><b>{E(b["name"])}</b><span>{E(b.get("category", ""))} · {E(b.get("town", ""))}</span></div><div class="strip" role="img" aria-label="{bad} to fix, {ok} in place, {len(FINDINGS) - done} not checked">'
        + "".join(f'<div class="grp">{"".join(pane(fs, f["id"]) for f in CATALOG["findings"] if f["area"] == k)}</div>' for k, _n, _q in CATALOG["areas"])
        + '</div><div class="tot">' + (f'<b class="{"neg" if bad else ""}">{bad}</b> to fix<br>' if done else "Nothing checked yet<br>") + f'<span>{ok} in place, {done} of {len(FINDINGS)} checked</span></div><div class="pg1">{link(page_.relative_to(root).as_posix(), "Open the page") if page_ else "Page not built yet"}'
        + (" · " + link(f"{slug}/leave-behind.html", "One-page sheet") if leave else "") + (f"<br><span>{E(url)}</span>" if url else "") + "</div></li>" for b, ok, bad, done, slug, page_, url, leave, fs in rows)
    b0, _ok0, bad0 = rows[0][:3]
    head = f'{b0["name"]} has the most to fix: {some(bad0, "gap")}.' if bad0 and len(rows) > 1 else f'{b0["name"]}: {some(bad0, "gap")} to fix.' if bad0 else "No gaps recorded yet."
    body = (hero("Local Presence Audits", some(len(rows), "business", "businesses"), day_words(date.today().isoformat()), head, "Every audit on this computer, most gaps first. This list is for you: it stays on this computer and is never published.", "calm",
                 picture=f'<ol class="lane">{lane}</ol><div class="lg"><span><i class="pane ok"></i>In place</span><span><i class="pane problem"></i>Needs work</span><span><i class="pane"></i>Not checked</span></div>') + '<main class="in">' + footer() + "</main>")
    (root / "index.html").write_text(page("Audits", body, css=PAGE_CSS + INDEX_CSS).replace("<title>", '<meta name="robots" content="noindex,nofollow"><title>', 1), encoding="utf-8")
    print(json.dumps({"index": str(root / "index.html"), "audits": len(rows), "note": "This list stays on this computer. It sits outside the folder that is published, so the private addresses are not gathered in one public place."}, indent=1))


def cmd_dossier(a):
    audit = load(a.file)
    base = Path(a.file).resolve().parent
    fix, _look = problems(audit, base)
    since = None
    if a.since:
        since = load(a.since)
        if (since.get("business") or {}).get("name") != audit["business"]["name"]:
            sys.exit("--since is an earlier audit of the same business. The names in the two files differ.")
    if fix:
        for x in fix:
            print("FIX   " + x)
        sys.exit(f"{len(fix)} thing(s) to fix before a page is made. Run: audit.py check {a.file}")
    root = Path(a.file).resolve().parent.parent / "_site"
    addr = audit.get("address") or secrets.token_urlsafe(9).lower().replace("_", "-")
    if not re.fullmatch(r"[a-z0-9-]{8,40}", addr):
        sys.exit("The audit's address must be 8 to 40 lower-case letters, digits or hyphens. Remove it from the file and one will be made.")
    if a.view == "builder":                                           # the worksheet never goes in the folder that gets published
        out = Path(a.file).resolve().parent / "worksheet.html"
        out.write_text(render(audit, a.style, a.view, base, since), encoding="utf-8")
        return print(json.dumps({"page": str(out), "style": a.style, "view": "builder",
                                 "note": "This is the builder's own worksheet: it names the AI Momentum Studio tool for each fix. It stays on this computer and is never published. Do not send it to the owner."}, indent=1))
    out = root / addr / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(audit, a.style, a.view, base, since), encoding="utf-8")
    (root / "_headers").write_text("/*\n  X-Robots-Tag: noindex, nofollow, noarchive\n  Referrer-Policy: no-referrer\n", encoding="utf-8")
    (root / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    if not (root / "index.html").exists():
        (root / "index.html").write_text('<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><title>Private</title><p>Nothing to see here.</p>', encoding="utf-8")
    print(json.dumps({"page": str(out), "path_when_published": "/" + out.parent.name + "/", "style": a.style, "view": a.view,
                      "site_folder": str(root),
                      "note": "This is the page for the business owner. It sits at a private address and asks search engines not to list it. Anyone who has the link can open it. "
                              "Publish the whole site folder with publish.py, or send the file."}, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new"); p.add_argument("slug"); p.add_argument("--name", required=True); p.add_argument("--category", required=True)
    p.add_argument("--town", required=True); p.add_argument("--url", default=""); p.set_defaults(fn=cmd_new)
    p = sub.add_parser("preparer"); p.add_argument("file"); p.add_argument("--replace", action="store_true"); p.set_defaults(fn=cmd_preparer)
    p = sub.add_parser("site"); p.add_argument("url"); p.add_argument("--into"); p.set_defaults(fn=cmd_site)
    p = sub.add_parser("check"); p.add_argument("file"); p.set_defaults(fn=cmd_check)
    p = sub.add_parser("dossier"); p.add_argument("file"); p.add_argument("--style", choices=("classified", "plain"), default="classified")
    p.add_argument("--view", choices=("client", "builder"), default="client"); p.add_argument("--since"); p.set_defaults(fn=cmd_dossier)
    p = sub.add_parser("gaps"); p.add_argument("file"); p.set_defaults(fn=cmd_gaps)
    p = sub.add_parser("leave"); p.add_argument("file"); p.set_defaults(fn=cmd_leave)
    p = sub.add_parser("batch"); p.add_argument("list"); p.add_argument("--no-site", action="store_true"); p.set_defaults(fn=cmd_batch)
    p = sub.add_parser("index"); p.set_defaults(fn=cmd_index)
    p = sub.add_parser("plan"); p.add_argument("file"); p.add_argument("--replace", action="store_true"); p.set_defaults(fn=cmd_plan)
    p = sub.add_parser("catalog"); p.set_defaults(fn=cmd_catalog)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
