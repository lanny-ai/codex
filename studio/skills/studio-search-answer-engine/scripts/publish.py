#!/usr/bin/env python3
"""Publish a gated answer page and get it indexed, for the Search & Answer Engine.

Takes a page that passed `answer_check.py check`, renders it to clean HTML, and publishes it through
the builder's builder where the builder has an API (WordPress, Webflow, Shopify, Wix blog). For every
other builder (Squarespace, Kajabi, GoHighLevel, Google Sites, Carrd) it writes the HTML and a paste
checklist. Then it tells Bing and Copilot through IndexNow, checks the live page, and records the URL.

Keys live in `.env` in the folder that holds the Studio File (`KEY=value` lines). They are read,
never printed, never written anywhere else. `keys` says which are set, by name only.

  python3 publish.py keys                                        # which keys .env holds (names only) and which builders that unlocks
  python3 publish.py render search/answers/<slug>.md [--site https://…] [--schema search/answers/<slug>.jsonld] [--brand Design/System/tokens.json]
                                                                 # the finished page in the builder's brand, its plain body to paste, and the paste checklist; no network
  python3 publish.py publish search/answers/<slug>.md --builder wordpress|webflow|shopify|wix|manual --site https://… [--path answers/<slug>] [--draft] [--dry-run]
  python3 publish.py indexnow-key [--site https://…]             # write the key file the builder uploads to the site root
  python3 publish.py indexnow https://…/answers/<slug> [--site https://…] [--dry-run]
  python3 publish.py verify https://…/answers/<slug> [--expect "<a phrase from the page>"]   # live? indexable? in the sitemap? crawlers allowed?
  python3 publish.py record search/answers/<slug>.md --url https://…/answers/<slug> [--questions search/questions.json]
                                                                 # --questions defaults to the questions.json beside the answers folder

Keys by builder (`.env`): WordPress `WP_USER`, `WP_APP_PASSWORD` (an application password, not the login password);
Webflow `WEBFLOW_API_TOKEN`, `WEBFLOW_COLLECTION_ID`; Shopify `SHOPIFY_STORE` (the myshopify.com host), `SHOPIFY_ACCESS_TOKEN`;
Wix `WIX_API_KEY`, `WIX_SITE_ID`; IndexNow `INDEXNOW_KEY` (any 32-character key; `indexnow-key` makes one).
Google has no legitimate API for requesting indexing of ordinary pages: the sitemap, the home-page link and the
builder's click on "request indexing" in Search Console are the route, and `verify` checks the first two.

Exit code 0 on success, 1 when a check fails or a request is refused, 2 on a usage error.
"""
import argparse
import base64
import html
import json
import os
import re
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True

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

BUILDERS = ("wordpress", "webflow", "shopify", "wix", "manual")
NEEDS = {"wordpress": ("WP_USER", "WP_APP_PASSWORD"), "webflow": ("WEBFLOW_API_TOKEN", "WEBFLOW_COLLECTION_ID"),
         "shopify": ("SHOPIFY_STORE", "SHOPIFY_ACCESS_TOKEN"), "wix": ("WIX_API_KEY", "WIX_SITE_ID"), "manual": ()}
ALL_KEYS = sorted({k for v in NEEDS.values() for k in v} | {"INDEXNOW_KEY"})
NO_API = ("Squarespace", "Kajabi", "GoHighLevel", "Google Sites", "Carrd")
SEARCH_CRAWLERS = ("Googlebot", "Bingbot", "OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "Perplexity-User",
                   "Claude-SearchBot", "Claude-User", "Applebot", "Amzn-SearchBot", "Meta-WebIndexer")
TIMEOUT = 20
UA = "AIMomentumStudio-publish/1.0"
MARKER = re.compile(r"\[(S\d+|own|method)\]")
FENCE = re.compile(r"```(\w*)\n(.*?)```", re.S)


def die(msg, code=2):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(code)


# ---------------------------------------------------------------- .env

def load_env(folder="."):
    """KEY=value lines from .env next to the Studio File; the process environment wins. Values are never printed."""
    env = {}
    p = Path(folder) / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8-sig", errors="ignore").splitlines():   # utf-8-sig: Notepad may add a BOM
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip().lstrip("export ").strip()
            v = v.strip().strip("'\"")
            if k:
                env[k] = v
    for k in ALL_KEYS:
        if os.environ.get(k):
            env[k] = os.environ[k]
    return env


def mask(text, env):
    """Replace any secret value with ••• so a dry run or an error can be shown safely."""
    for v in env.values():
        if v and len(v) >= 6:
            text = text.replace(v, "•••")
    return text


def with_scheme(site):
    """`example.com` → `https://example.com`: a bare domain would make a relative canonical link and a refused request."""
    site = (site or "").strip()
    return site if not site or re.match(r"https?://", site, re.I) else "https://" + site.lstrip("/")


def cmd_keys(a):
    env = load_env(a.env_dir)
    present = [k for k in ALL_KEYS if env.get(k)]
    unlocked = [b for b, needs in NEEDS.items() if b != "manual" and all(env.get(k) for k in needs)]
    print(json.dumps({"ok": True, "keys_set": present, "keys_missing": [k for k in ALL_KEYS if k not in present],
                      "builders_unlocked": unlocked, "indexnow": bool(env.get("INDEXNOW_KEY")),
                      "note": "Values are never shown. Squarespace, Kajabi, GoHighLevel, Google Sites and Carrd have no page API: use `render` and paste."}, indent=2))


# ---------------------------------------------------------------- markdown → html

def parse_front_matter(text):
    m = re.match(r"^﻿?---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        return None, text
    fm, body, key = {}, m.group(2), None
    for line in m.group(1).splitlines():
        if not line.strip():
            continue
        line = re.sub(r"\s+#\s.*$", "", line)
        lm = re.match(r"^\s+-\s*(.*)$", line)
        if lm and key:
            fm.setdefault(key, [])
            if not isinstance(fm[key], list):
                fm[key] = [fm[key]] if fm[key] else []
            fm[key].append(lm.group(1).strip())
            continue
        km = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if km:
            key = km.group(1).strip()
            fm[key] = km.group(2).strip()
    return fm, body


def inline(md):
    """Bold, italic, links, source markers as footnote links; [own]/[method] removed."""
    t = html.escape(md, quote=False)
    t = re.sub(r"\[(S(\d+))\]", lambda m: f'<sup><a href="#source-{m.group(2)}">{m.group(2)}</a></sup>', t)
    t = re.sub(r"\s*\[(?:own|method)\]", "", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{html.escape(m.group(2), quote=True)}">{m.group(1)}</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*([^*\n]+?)\*(?!\w)", r"<em>\1</em>", t)
    return t


def md_to_html(body):
    """A small, predictable converter for the answer-page shape: H1 (dropped, the builder sets the title), H2/H3,
    paragraphs, bullet and numbered lists, pipe tables, code fences dropped (schema goes in the head)."""
    body = FENCE.sub("", body)
    out, para, lst, table = [], [], None, []
    h1 = ""

    def flush_para():
        nonlocal para
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para = []

    def flush_list():
        nonlocal lst
        if lst:
            tag, items = lst
            out.append(f"<{tag}>" + "".join(items) + f"</{tag}>")
            lst = None

    def flush_table():
        nonlocal table
        if table:
            rows = [r for r in table if not re.match(r"^\s*\|?\s*-{2,}", r)]
            cells = [[inline(c.strip()) for c in r.strip().strip("|").split("|")] for r in rows]
            if cells:
                head = "".join(f"<th>{c}</th>" for c in cells[0])
                rest = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in cells[1:])
                out.append(f"<table><thead><tr>{head}</tr></thead><tbody>{rest}</tbody></table>")
            table = []

    for raw in body.splitlines():
        line = raw.rstrip()
        if line.startswith("# ") and not h1:
            h1 = line[2:].strip()
            continue
        if not line.strip():
            flush_para(); flush_list(); flush_table()
            continue
        if line.startswith("|"):
            flush_para(); flush_list()
            table.append(line)
            continue
        flush_table()
        hm = re.match(r"^(#{2,3})\s+(.*)$", line)
        if hm:
            flush_para(); flush_list()
            level = len(hm.group(1))
            text = hm.group(2).strip()
            hid = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
            out.append(f'<h{level} id="{hid}">{inline(text)}</h{level}>')
            continue
        lm = re.match(r"^\s*[-*]\s+(.*)$", line)
        nm = re.match(r"^\s*\d+\.\s+(.*)$", line)
        if lm or nm:
            flush_para()
            tag = "ul" if lm else "ol"
            item = (lm or nm).group(1)
            sm = re.match(r"^\[S(\d+)\]\s*(.*)$", item)
            li = f'<li id="source-{sm.group(1)}">{inline(sm.group(2))}</li>' if sm else f"<li>{inline(item)}</li>"
            if lst and lst[0] == tag:
                lst[1].append(li)
            else:
                flush_list()
                lst = (tag, [li])
            continue
        flush_list()
        para.append(line.strip())
    flush_para(); flush_list(); flush_table()
    return h1, "\n".join(out)


def render_page(path, site="", schema_path=""):
    p = Path(path)
    if not p.exists():
        die(f"{p} not found")
    fm, body = parse_front_matter(p.read_text(encoding="utf-8"))
    if fm is None:
        die("no front matter; run answer_check.py check first")
    if fm.get("status") not in ("ready", "published", "needs-update"):
        die(f"the page's status is '{fm.get('status')}'; set it to ready once answer_check.py check says READY")
    h1, inner = md_to_html(body)
    title = fm.get("title") or h1
    desc = ""
    m = re.search(r"<p><strong>Short answer:</strong>\s*(.*?)</p>", inner, re.S)
    if m:
        desc = re.sub(r"<[^>]+>", "", m.group(1)).strip()[:300]
    schema = ""
    if schema_path and Path(schema_path).exists():
        schema = Path(schema_path).read_text(encoding="utf-8").strip()
    return fm, {"title": title, "h1": h1, "description": desc, "slug": fm.get("slug", p.stem), "inner_html": inner, "schema": schema,
                "author": fm.get("author", ""), "published": fm.get("published", ""), "updated": fm.get("updated", "")}


# The page on the builder's own site: their brand, one small style sheet, no script, nothing fetched, and plain headings,
# paragraphs, lists and tables that a search engine or an answer engine reads in order.
CSS_ANSWER = """
*{box-sizing:border-box;min-width:0}html{-webkit-text-size-adjust:100%;color-scheme:var(--scheme)}body{margin:0;background:var(--bg);color:var(--ink);font:400 19px/1.62 var(--fb);-webkit-font-smoothing:antialiased;overflow-wrap:break-word}
.in{max-width:1120px;margin:0 auto;padding:0 max(4vw,18px)}h1,h2,h3{font-family:var(--fh);text-wrap:balance;overflow-wrap:anywhere}a{color:var(--cyan);text-underline-offset:.16em}:focus-visible{outline:3px solid var(--cyan);outline-offset:3px;border-radius:4px}
article>header{background:linear-gradient(180deg,var(--wash),transparent 70%),var(--bg2)}.name{padding:24px 0 0;font:var(--wh) 22px/1.2 var(--fh)}.name a{color:var(--ink);text-decoration:none;display:inline-block;padding:4px 0}.name img{display:block;height:50px;max-width:min(280px,64vw);width:auto;object-fit:contain;object-position:left}
h1{font-size:clamp(34px,5.6vw,62px);font-weight:var(--wh);line-height:1.06;letter-spacing:var(--tight);margin:0;padding:clamp(34px,6vw,72px) 0 26px;max-width:19em}
h1+p{font:400 clamp(22px,2.7vw,30px)/1.42 var(--fb);letter-spacing:-.012em;margin:0;padding:4px 0 4px 28px;border-left:5px solid var(--fill);max-width:36em}h1+p>strong:first-child{display:block;font:640 17px/1.4 var(--fb);letter-spacing:0;color:var(--cyan);margin-bottom:6px}
article>header p{color:var(--ink)}article>header p~p{font-size:16.5px;line-height:1.5;color:var(--ink2);margin:18px 0 0;max-width:62ch}article>header .in{padding-bottom:clamp(34px,5vw,58px)}
section{display:grid;grid-template-columns:minmax(0,300px) minmax(0,1fr);gap:0 64px;padding:clamp(34px,4.6vw,58px) 0;border-bottom:1px solid var(--line)}section:last-of-type{border-bottom:0}section>*{grid-column:2;max-width:40em}section>h2{grid-column:1;grid-row:1/span 40;margin:0;font-size:clamp(25px,2.8vw,33px);font-weight:var(--wh);line-height:1.16;letter-spacing:-.018em}section>h2+*{margin-top:0}
p{margin:0 0 18px}h3{font-size:22px;line-height:1.25;margin:26px 0 8px}ul,ol{margin:0 0 18px;padding-left:1.25em}li{margin:0 0 9px;padding-left:5px}li::marker{color:var(--cyan);font-weight:600}sup{font-size:.68em;line-height:0}sup a{text-decoration:none;padding:0 2px}li:target{background:var(--glass)}
table{width:100%;max-width:none;border-collapse:collapse;margin:0 0 20px;font-size:18px;line-height:1.45}th,td{text-align:left;vertical-align:top;padding:14px 18px 14px 0;border-bottom:1px solid var(--line)}th{color:var(--mute);font-weight:500;font-size:16px;padding-top:0}td:first-child{color:var(--ink);font-weight:600}td:last-child,th:last-child{padding-right:0}
#sources~*{font-size:16.5px;line-height:1.5;color:var(--ink2)}#sources~* li{overflow-wrap:anywhere}
.next{background:var(--fill);color:var(--onfill)}.next p{display:flex;flex-wrap:wrap;align-items:center;gap:10px 28px;margin:0;padding:clamp(34px,5vw,58px) 0;font:var(--wh) clamp(24px,3.4vw,40px)/1.15 var(--fh);letter-spacing:-.02em}.next em{font:500 17px/1.4 var(--fb);letter-spacing:0;flex-basis:100%}.next a{color:var(--onfill);text-decoration-thickness:2px;text-underline-offset:.2em;padding:6px 0}.next :focus-visible{outline-color:var(--onfill)}
@media(max-width:820px){body{font-size:18px}section{display:block}section>h2{margin-bottom:14px}h1+p{padding-left:18px;border-left-width:4px}}
@page{size:letter;margin:.7in}@media print{body{background:#fff;font-size:10.5pt}article>header{background:none}.in{max-width:none;padding:0}h1{font-size:24pt;padding:10px 0}h1+p{font-size:13pt;padding-left:12px}section{padding:12px 0;grid-template-columns:1.7in minmax(0,1fr);gap:0 20px;break-inside:avoid}section>h2{font-size:13pt}.next{background:none;color:#000}.next p{font-size:14pt;padding:12px 0}.next a{color:#000}table{font-size:10pt}th,td{padding:5px 10px 5px 0}}
"""


def site_theme(found, near):
    """The builder's Brand Kit (Design/System/tokens.json, looked for beside the page and above it), or a plain look. Returns (theme, the kit's path or "")."""
    here = [Path(near).resolve().parent, Path.cwd()]
    kit = found or next((q for h in here for a in [h, *list(h.parents)[:3]] for q in [a / "Design/System/tokens.json"] if q.is_file()), "")
    try:
        t = brand(kit or "plain")
    except ValueError as e:
        die(str(e))
    # A public page has to arrive fast: a typeface or logo too heavy to carry inside it is left out, and the name is set in type.
    return dict(t, faces=t["faces"] if len(t["faces"]) < 300_000 else "", logo=t["logo"] if len(t["logo"]) < 200_000 else ""), str(kit)


def full_html(page, site="", path="", theme=None):
    url = f"{site.rstrip('/')}/{path.strip('/')}" if site and path else ""
    head = [f"<title>{html.escape(page['title'])}</title>", '<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">']
    if page["description"]:
        head.append(f'<meta name="description" content="{html.escape(page["description"], quote=True)}">')
    if url:
        head.append(f'<link rel="canonical" href="{html.escape(url, quote=True)}">')
    if page["schema"]:
        head.append('<script type="application/ld+json">\n' + page["schema"] + "\n</script>")
    t = theme or brand("plain")
    head.append(f"<style>{tokens_css(t)}{CSS_ANSWER}</style>")
    name = t["logo"] or html.escape(t["name"])
    top = f'<div class="name"><a href="{html.escape(site.rstrip("/") + "/" if site else "/", quote=True)}">{name}</a></div>\n' if name else ""
    inner = page["inner_html"]
    step = re.search(r"\n?<p><em>[^<]{1,40}</em>\s*<a [^>]*>.*?</a></p>\s*$", inner, re.S)          # the next step, last on the page, gets a band of its own
    if step:
        inner = inner[:step.start()]
    first, *rest = re.split(r"(?=<h2 )", inner)
    return ("<!doctype html>\n<html lang=\"en\">\n<head>\n" + "\n".join(head) + "\n</head>\n<body>\n<article>\n"
            + f'<header><div class="in">\n{top}<h1>{html.escape(page["h1"])}</h1>\n{first.strip()}\n</div></header>\n'
            + (f'<div class="in">\n' + "\n".join(f"<section>\n{x.strip()}\n</section>" for x in rest) + "\n</div>\n" if rest else "")
            + (f'<div class="next"><div class="in">{step.group(0).strip()}</div></div>\n' if step else "") + "</article>\n</body>\n</html>\n")


def body_html(page):
    """The words with no styling at all, for a builder that takes a paste: colors and sizes copied from a finished page would follow the words in."""
    return ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="robots" content="noindex">\n'
            f'<title>To paste: {html.escape(page["title"])}</title>\n</head>\n<body>\n{page["inner_html"]}\n</body>\n</html>\n')


def write_pages(page, a, path):
    """The finished page, the plain body for pasting, and the checklist. Returns their paths and the kit used."""
    folder, slug = Path(a.file).parent, page["slug"]
    theme, kit = site_theme(a.brand, a.file)
    files = {"html": (f"{slug}.html", full_html(page, a.site, path, theme)), "body_to_paste": (f"{slug}-body.html", body_html(page)), "checklist": (f"{slug}-paste.md", paste_checklist(page, a.site, path))}
    for name, text in files.values():
        (folder / name).write_text(text, encoding="utf-8")
    return dict({k: str(folder / v[0]) for k, v in files.items()}, brand=kit or "none found, so the page is plain; the Brand Kit session makes one")


def paste_checklist(page, site, path):
    url = f"{site.rstrip('/')}/{path.strip('/')}" if site else f"/{path.strip('/')}"
    return "\n".join([
        f"# Paste checklist · {page['title']}", "",
        "Your builder has no page API, so this is a ten-minute paste. Tick each line.", "",
        f"1. New page. Address (slug): `{path.strip('/')}` so the page lives at {url}.",
        f"2. Page title: {page['title']}",
        f"3. Heading at the top (H1): {page['h1']}",
        f"4. Open {page['slug']}-body.html in your browser, select everything, copy it and paste it into the page (or type it): the short answer first, then each heading as a Heading 2, the lists as lists, the table as a table.",
        f"5. Page description (the search snippet): {page['description'] or '(the short answer, first sentence)'}",
        "6. The author line and the Updated date are in the body; leave them.",
        "7. Alt text on any image.",
        "8. If the builder has a header-code field for this page, paste the schema file; if not, skip it.",
        "9. Publish. Open the page on your phone: does it load, is the answer at the top, does the next-step link work?",
        "10. Link to this page from its service page and from one older answer; make sure the home page links to every service page.",
        "11. Google Search Console → URL inspection → paste the address → Request indexing.",
        f"12. Then: `publish.py indexnow {url}` (Bing and Copilot) and `publish.py verify {url}`.",
        f"13. Then: `publish.py record <page.md> --url {url}`.", "",
    ])


def cmd_render(a):
    a.site = with_scheme(a.site)
    fm, page = render_page(a.file, a.site, a.schema)
    path = a.path or f"answers/{page['slug']}"
    print(json.dumps({"ok": True, **write_pages(page, a, path), "title": page["title"], "description_chars": len(page["description"])}, indent=2))


# ---------------------------------------------------------------- http

def reroute(url):
    """Tests point every outside call at a local server with STUDIO_TEST_ENDPOINT; never set in normal use."""
    base = os.environ.get("STUDIO_TEST_ENDPOINT")
    if not base:
        return url
    u = urllib.parse.urlparse(url)
    return base.rstrip("/") + u.path + (("?" + u.query) if u.query else "")


def request(method, url, env, headers=None, data=None, dry_run=False, expect=(200, 201)):
    url = reroute(url)
    hdrs = {"User-Agent": UA, "Accept": "application/json"}
    hdrs.update(headers or {})
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    if dry_run:
        shown = {k: ("•••" if k.lower() in ("authorization", "x-shopify-access-token") else v) for k, v in hdrs.items()}
        return {"dry_run": True, "method": method, "url": url, "headers": shown, "body": json.loads(mask(json.dumps(data), env)) if data is not None else None}
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            raw = r.read().decode("utf-8", errors="replace")
            try:
                return {"status": r.status, "json": json.loads(raw) if raw.strip() else {}}
            except json.JSONDecodeError:
                return {"status": r.status, "text": raw[:500]}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")[:500]
        return {"status": e.code, "error": mask(raw, env)}
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return {"status": 0, "error": mask(str(e), env)}


def fetch(url, env=None, headers=None):
    url = reroute(url)
    hdrs = {"User-Agent": UA}
    hdrs.update(headers or {})
    req = urllib.request.Request(url, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.read().decode("utf-8", errors="replace"), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace"), dict(e.headers)
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return 0, str(e), {}


def need(env, builder):
    missing = [k for k in NEEDS[builder] if not env.get(k)]
    if missing:
        die(f"{builder} needs {', '.join(missing)} in .env (never paste a key into the chat; put it in the file)")


# ---------------------------------------------------------------- builders

def publish_wordpress(page, env, site, path, draft, dry_run):
    need(env, "wordpress")
    api = f"{site.rstrip('/')}/wp-json/wp/v2/pages"
    token = base64.b64encode(f"{env['WP_USER']}:{env['WP_APP_PASSWORD']}".encode()).decode()
    hdrs = {"Authorization": f"Basic {token}"}
    slug = path.strip("/").split("/")[-1]
    data = {"title": page["title"], "slug": slug, "status": "draft" if draft else "publish", "content": page["inner_html"],
            "excerpt": page["description"]}
    existing = request("GET", f"{api}?slug={urllib.parse.quote(slug)}&status=any", env, hdrs, dry_run=dry_run) if not dry_run else {"json": []}
    items = existing.get("json") if isinstance(existing.get("json"), list) else []
    if items:
        r = request("POST", f"{api}/{items[0]['id']}", env, hdrs, data, dry_run)
    else:
        r = request("POST", api, env, hdrs, data, dry_run)
    url = (r.get("json") or {}).get("link", "") if not dry_run else ""
    return r, url, "WordPress page (application password; the page's header code is the theme's job, paste the schema into an SEO plugin's field if you use one)"


def publish_webflow(page, env, site, path, draft, dry_run):
    need(env, "webflow")
    coll = env["WEBFLOW_COLLECTION_ID"]
    hdrs = {"Authorization": f"Bearer {env['WEBFLOW_API_TOKEN']}"}
    slug = path.strip("/").split("/")[-1]
    data = {"isDraft": bool(draft), "isArchived": False,
            "fieldData": {"name": page["title"], "slug": slug, "post-body": page["inner_html"], "post-summary": page["description"]}}
    endpoint = f"https://api.webflow.com/v2/collections/{coll}/items" + ("" if draft else "/live")
    r = request("POST", endpoint, env, hdrs, data, dry_run)
    url = f"{site.rstrip('/')}/{path.strip('/')}" if site and not dry_run and r.get("status") in (200, 201, 202) else ""
    return r, url, "Webflow CMS item (fields name, slug, post-body, post-summary; rename them to match your collection if they differ)"


def publish_shopify(page, env, site, path, draft, dry_run):
    need(env, "shopify")
    store = env["SHOPIFY_STORE"].replace("https://", "").strip("/")
    hdrs = {"X-Shopify-Access-Token": env["SHOPIFY_ACCESS_TOKEN"]}
    slug = path.strip("/").split("/")[-1]
    data = {"page": {"title": page["title"], "handle": slug, "body_html": page["inner_html"], "published": not draft}}
    r = request("POST", f"https://{store}/admin/api/2025-01/pages.json", env, hdrs, data, dry_run)
    url = f"https://{store.replace('.myshopify.com', '')}/pages/{slug}" if site == "" else f"{site.rstrip('/')}/pages/{slug}"
    return r, (url if not dry_run and r.get("status") in (200, 201) else ""), "Shopify page (Admin API; pages live at /pages/<handle>)"


def ricos_text(md):
    """Ricos rich-content text nodes from one line of markdown: bold and links as decorations."""
    nodes, pos = [], 0
    for m in re.finditer(r"\*\*(.+?)\*\*|\[([^\]]+)\]\(([^)\s]+)\)", md):
        if m.start() > pos:
            nodes.append({"type": "TEXT", "textData": {"text": md[pos:m.start()], "decorations": []}})
        if m.group(1):
            nodes.append({"type": "TEXT", "textData": {"text": m.group(1), "decorations": [{"type": "BOLD", "fontWeightValue": 700}]}})
        else:
            nodes.append({"type": "TEXT", "textData": {"text": m.group(2), "decorations": [{"type": "LINK", "linkData": {"link": {"url": m.group(3)}}}]}})
        pos = m.end()
    if pos < len(md):
        nodes.append({"type": "TEXT", "textData": {"text": md[pos:], "decorations": []}})
    return [n for n in nodes if n["textData"]["text"]]


def md_to_ricos(body):
    body = FENCE.sub("", body)
    nodes, para, items = [], [], []

    def clean(t):
        return re.sub(r"\s*\[(?:own|method)\]", "", re.sub(r"\[S(\d+)\]", r"[\1]", t))

    def flush_para():
        nonlocal para
        if para:
            nodes.append({"type": "PARAGRAPH", "nodes": ricos_text(clean(" ".join(para)))})
            para = []

    def flush_list():
        nonlocal items
        if items:
            nodes.append({"type": "BULLETED_LIST", "nodes": [{"type": "LIST_ITEM", "nodes": [{"type": "PARAGRAPH", "nodes": ricos_text(clean(i))}]} for i in items]})
            items = []

    for raw in body.splitlines():
        line = raw.rstrip()
        if line.startswith("# "):
            continue
        if not line.strip():
            flush_para(); flush_list()
            continue
        hm = re.match(r"^(#{2,3})\s+(.*)$", line)
        if hm:
            flush_para(); flush_list()
            nodes.append({"type": "HEADING", "headingData": {"level": len(hm.group(1))}, "nodes": ricos_text(clean(hm.group(2)))})
            continue
        lm = re.match(r"^\s*(?:[-*]|\d+\.)\s+(.*)$", line)
        if lm:
            flush_para()
            items.append(lm.group(1))
            continue
        if line.startswith("|"):
            if re.match(r"^\s*\|?\s*-{2,}", line):
                continue
            flush_list()
            para.append(" · ".join(c.strip() for c in line.strip().strip("|").split("|")))
            flush_para()
            continue
        flush_list()
        para.append(line.strip())
    flush_para(); flush_list()
    return {"nodes": nodes}


def publish_wix(page, env, site, path, draft, dry_run, body_md=""):
    need(env, "wix")
    hdrs = {"Authorization": env["WIX_API_KEY"], "wix-site-id": env["WIX_SITE_ID"]}
    slug = path.strip("/").split("/")[-1]
    data = {"draftPost": {"title": page["title"], "slug": slug, "excerpt": page["description"], "richContent": md_to_ricos(body_md)},
            "publish": not draft}
    r = request("POST", "https://www.wixapis.com/blog/v3/draft-posts", env, hdrs, data, dry_run)
    url = ""
    if not dry_run and r.get("status") in (200, 201):
        post = (r.get("json") or {}).get("draftPost", {})
        url = post.get("url", {}).get("url", "") if isinstance(post.get("url"), dict) else f"{site.rstrip('/')}/post/{slug}"
    return r, url, "Wix blog post (Blog API; tables become one line per row; the page lives under /post/<slug> unless your blog uses another path)"


def cmd_publish(a):
    env = load_env(a.env_dir)
    if a.builder not in BUILDERS:
        die(f"--builder must be one of {', '.join(BUILDERS)}")
    a.site = with_scheme(a.site)
    fm, page = render_page(a.file, a.site, a.schema)
    path = a.path or f"answers/{page['slug']}"
    if a.builder == "manual":
        print(json.dumps({"ok": True, "builder": "manual", **write_pages(page, a, path),
                          "note": f"No page API for {', '.join(NO_API)}: paste from the checklist, then `indexnow`, `verify` and `record`."}, indent=2))
        return
    body_md = parse_front_matter(Path(a.file).read_text(encoding="utf-8"))[1]
    fn = {"wordpress": publish_wordpress, "webflow": publish_webflow, "shopify": publish_shopify}.get(a.builder)
    if a.builder == "wix":
        r, url, how = publish_wix(page, env, a.site, path, a.draft, a.dry_run, body_md)
    else:
        r, url, how = fn(page, env, a.site, path, a.draft, a.dry_run)
    if a.dry_run:
        print(json.dumps({"ok": True, "dry_run": True, "builder": a.builder, "how": how, "request": r}, indent=2, ensure_ascii=False))
        return
    ok = r.get("status") in (200, 201, 202)
    out = {"ok": ok, "builder": a.builder, "how": how, "status": r.get("status"), "url": url, "draft": a.draft}
    if not ok:
        out["error"] = r.get("error") or r.get("text") or "the builder refused the request"
        out["next"] = "check the key in .env, the site address and the builder's permissions; nothing was recorded"
    else:
        out["next"] = (f"open {url or 'the page'} on a phone; then `publish.py indexnow {url}`, `publish.py verify {url}`, "
                       f"`publish.py record {a.file} --url {url}`; then Search Console → URL inspection → Request indexing")
    print(json.dumps(out, indent=2, ensure_ascii=False))
    sys.exit(0 if ok else 1)


# ---------------------------------------------------------------- indexnow

def cmd_indexnow_key(a):
    env = load_env(a.env_dir)
    key = env.get("INDEXNOW_KEY") or secrets.token_hex(16)
    folder = Path(a.env_dir)
    (folder / "search").mkdir(parents=True, exist_ok=True)
    keyfile = folder / "search" / f"{key}.txt"
    keyfile.write_text(key, encoding="utf-8")
    if not env.get("INDEXNOW_KEY"):
        with open(folder / ".env", "a", encoding="utf-8") as f:
            f.write(f"\nINDEXNOW_KEY={key}\n")
    site = with_scheme(a.site).rstrip("/") if a.site else "https://YOUR-DOMAIN"
    print(json.dumps({"ok": True, "key_file": str(keyfile), "upload_to": f"{site}/{key}.txt",
                      "note": "Upload the key file to the site root (Wix and WordPress with Rank Math can host it for you; Squarespace cannot, so skip IndexNow there). "
                              "The key is in .env; it is not a secret in the usual sense but keep it there."}, indent=2))


def cmd_indexnow(a):
    env = load_env(a.env_dir)
    key = env.get("INDEXNOW_KEY")
    if not key:
        die("INDEXNOW_KEY is not in .env; run `indexnow-key` first")
    urls = a.urls
    host = urllib.parse.urlparse(urls[0]).netloc
    if not host:
        die("give full page addresses, https://…")
    key_url = f"https://{host}/{key}.txt"
    if not a.dry_run and not a.skip_key_check:
        status, text, _ = fetch(key_url, env)
        if status != 200 or text.strip() != key:
            print(json.dumps({"ok": False, "key_file": key_url, "status": status,
                              "note": "the key file is not live at the site root, so IndexNow will ignore the ping; upload it first (`indexnow-key` wrote it)"}, indent=2))
            sys.exit(1)
    data = {"host": host, "key": key, "keyLocation": key_url, "urlList": urls}
    r = request("POST", "https://api.indexnow.org/indexnow", env, {}, data, a.dry_run, expect=(200, 202))
    if a.dry_run:
        print(json.dumps({"ok": True, "dry_run": True, "request": r}, indent=2))
        return
    ok = r.get("status") in (200, 202)
    print(json.dumps({"ok": ok, "status": r.get("status"), "urls": urls,
                      "note": "Accepted: Bing and Copilot (and the other IndexNow engines) will fetch it; this does not reach Google." if ok
                      else f"refused ({r.get('error') or r.get('text') or 'no detail'}); 403 usually means the key file is wrong, 422 a bad URL"}, indent=2))
    sys.exit(0 if ok else 1)


# ---------------------------------------------------------------- verify

def robots_blocks(text, agents):
    groups, current, open_run = {}, [], False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, val = [x.strip() for x in line.split(":", 1)]
        k = key.lower()
        if k == "user-agent":
            if not open_run:
                current, open_run = [], True
            current.append(val.lower())
            groups.setdefault(val.lower(), [])
        elif k in ("allow", "disallow"):
            open_run = False
            for ua in current or ["*"]:
                groups.setdefault(ua, []).append((k, val))
        else:
            open_run = False
    blocked = []
    for agent in agents:
        rules = groups.get(agent.lower(), groups.get("*", []))
        best = None
        for rule, path in rules:
            if rule == "disallow" and path == "":
                continue
            if path and "/".startswith(path):
                if best is None or len(path) > len(best[1]):
                    best = (rule, path)
        if best and best[0] == "disallow":
            blocked.append(agent)
    return blocked


def sitemap_has(site_root, url, env, depth=0):
    """True if the URL appears in /sitemap.xml (following a sitemap index one level)."""
    status, text, _ = fetch(f"{site_root}/sitemap.xml", env)
    if status != 200:
        return None
    locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", text)
    if url in locs or url.rstrip("/") in [l.rstrip("/") for l in locs]:
        return True
    if "<sitemapindex" in text and depth == 0:
        for child in locs[:20]:
            s, t, _ = fetch(child, env)
            if s == 200 and (url in t or url.rstrip("/") + "<" in t):
                return True
    return False


def cmd_verify(a):
    env = load_env(a.env_dir)
    url = a.url
    parsed = urllib.parse.urlparse(url)
    if not parsed.netloc:
        die("give the full page address, https://…")
    root = f"{parsed.scheme}://{parsed.netloc}"
    checks = {}
    status, text, headers = fetch(url, env)
    checks["live_200"] = status == 200
    low = text.lower()
    checks["has_h1"] = "<h1" in low
    checks["no_noindex"] = not re.search(r'<meta[^>]+name=["\']robots["\'][^>]+noindex', text, re.I) and "noindex" not in (headers.get("X-Robots-Tag") or "").lower()
    canon = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)', text, re.I)
    checks["canonical_matches"] = (canon is None) or canon.group(1).rstrip("/") == url.rstrip("/")
    checks["has_title"] = bool(re.search(r"<title>[^<]{5,}</title>", text, re.I))
    if a.expect:
        checks["expected_text_present"] = a.expect.lower() in re.sub(r"<[^>]+>", " ", low)
    rs, rtext, _ = fetch(f"{root}/robots.txt", env)
    blocked = robots_blocks(rtext, SEARCH_CRAWLERS) if rs == 200 else []
    checks["answer_crawlers_allowed"] = not blocked
    in_map = sitemap_has(root, url, env)
    checks["in_sitemap"] = bool(in_map)
    ok = all(checks.values())
    notes = []
    if not checks["live_200"]:
        notes.append(f"the page returned {status or 'no response'}; it is not live yet, or the address differs")
    if not checks["no_noindex"]:
        notes.append("the page carries noindex; turn it off in the builder's page settings")
    if not checks["canonical_matches"]:
        notes.append(f"the canonical points elsewhere ({canon.group(1)}); fix the page setting or use that address")
    if blocked:
        notes.append("robots.txt blocks " + ", ".join(blocked) + ": turn off the builder's 'block AI bots' switch")
    if in_map is None:
        notes.append("no sitemap at /sitemap.xml; find the builder's sitemap address and submit it in Search Console and Bing")
    elif not in_map:
        notes.append("the page is not in the sitemap yet; most builders add it within a day, then Search Console → request indexing")
    if a.expect and not checks.get("expected_text_present", True):
        notes.append("the expected phrase is not on the live page; the paste may be incomplete")
    print(json.dumps({"ok": ok, "url": url, "checks": checks, "notes": notes,
                      "google": "Google: Search Console → URL inspection → Request indexing (a click the builder makes; there is no legitimate API for ordinary pages). "
                                "Bing and Copilot: `publish.py indexnow`. ChatGPT and Perplexity crawl on their own once the page is linked and allowed."}, indent=2))
    sys.exit(0 if ok else 1)


# ---------------------------------------------------------------- record

def cmd_record(a):
    p = Path(a.file)
    if not p.exists():
        die(f"{p} not found")
    text = p.read_text(encoding="utf-8")
    fm, _ = parse_front_matter(text)
    if fm is None:
        die("no front matter")
    if fm.get("status") not in ("ready", "published", "needs-update"):   # a draft is never marked published
        die(f"the page's status is '{fm.get('status')}', so nothing was recorded; a page is recorded after answer_check.py check says READY, "
            "its status is set to ready and it is live")
    today = date.today().isoformat()
    text = re.sub(r"^status:.*$", "status: published", text, count=1, flags=re.M)
    if re.search(r"^url:.*$", text, flags=re.M):
        text = re.sub(r"^url:.*$", f"url: {a.url}", text, count=1, flags=re.M)
    else:
        text = re.sub(r"^(updated:.*)$", rf"\1\nurl: {a.url}", text, count=1, flags=re.M)
    if not fm.get("published"):
        text = re.sub(r"^published:.*$", f"published: {today}", text, count=1, flags=re.M)
    p.write_text(text, encoding="utf-8")
    out = {"ok": True, "file": str(p), "url": a.url, "status": "published"}
    # without --questions, the map beside the answers folder (search/questions.json for search/answers/<slug>.md)
    qp = Path(a.questions) if a.questions else p.resolve().parent.parent / "questions.json"
    if a.questions and not qp.exists():
        out["note"] = f"{qp} not found: the question map was not updated"
    if qp.exists() and fm.get("id"):
        try:
            data = json.loads(qp.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            die(f"the page is recorded, but {qp} is not valid JSON ({e}); the question map was not updated")
        q = next((x for x in data.get("questions", []) if x.get("id") == fm["id"]), None)
        if q:
            q["status"] = "published"
            q["published_url"] = a.url
            q["published_on"] = q.get("published_on") or today
            q["updated_on"] = today
            data["updated"] = today
            qp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            out["question"] = fm["id"]
        else:
            out["note"] = f"{fm['id']} is not in the question map; add it so the map stays the one list"
    print(json.dumps(out, indent=2))



def utf8_output():
    """Print as UTF-8 whatever the console's code page, so a name or a question with a character outside cp1252
    (or the → in a next-step line) does not crash the script on Windows after the file has been written."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def main(argv=None):
    utf8_output()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--env-dir", default=".", help="the folder holding .env (default: the current folder, where the Studio File lives)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("keys"); s.set_defaults(f=cmd_keys)
    s = sub.add_parser("render"); s.add_argument("file"); s.add_argument("--site", default=""); s.add_argument("--path", default=""); s.add_argument("--schema", default=""); s.add_argument("--brand", default="", help="the Brand Kit's tokens.json; found by itself when it is in Design/System"); s.set_defaults(f=cmd_render)
    s = sub.add_parser("publish"); s.add_argument("file"); s.add_argument("--builder", required=True); s.add_argument("--site", default="")
    s.add_argument("--path", default=""); s.add_argument("--schema", default=""); s.add_argument("--draft", action="store_true"); s.add_argument("--dry-run", action="store_true"); s.add_argument("--brand", default=""); s.set_defaults(f=cmd_publish)
    s = sub.add_parser("indexnow-key"); s.add_argument("--site", default=""); s.set_defaults(f=cmd_indexnow_key)
    s = sub.add_parser("indexnow"); s.add_argument("urls", nargs="+"); s.add_argument("--site", default=""); s.add_argument("--dry-run", action="store_true")
    s.add_argument("--skip-key-check", action="store_true"); s.set_defaults(f=cmd_indexnow)
    s = sub.add_parser("verify"); s.add_argument("url"); s.add_argument("--expect", default=""); s.set_defaults(f=cmd_verify)
    s = sub.add_parser("record"); s.add_argument("file"); s.add_argument("--url", required=True); s.add_argument("--questions", default=""); s.set_defaults(f=cmd_record)
    a = ap.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
