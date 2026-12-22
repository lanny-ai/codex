#!/usr/bin/env python3
"""Ad Studio review pack and launch kit.

  review_pack.py sheet --renders renders/ --manifest copy-manifest.json --out review/
      Contact sheet (HTML, every ad in every ratio, safe-zone overlays beside them) and a
      reviewer checklist pre-filled with the automated results: renderer checks, exact match
      between each spec's words and the approved copy manifest, real PNG dimensions, and an
      OCR read-back when tesseract is installed. The G3/G4 judgment is left to the reviewer.

  review_pack.py kit --project project.json --renders renders/ --manifest copy-manifest.json --out kit/ [--preview] [--force]
      Refuses unless the ledger says every ad passed G3 and G4 and the builder approved it, and
      refuses any ad whose file no longer matches the checksum the ledger recorded for review.
      Builds kit/: launch-kit.html (every ad as it will look, with its words and link to copy), ads/ with structured names, ads.csv (primary text, headline, description,
      CTA, UTM-keyed URL per ad), landing-headlines.md, test-plan.md, disclosure-sheet.md,
      and appends this cycle's rows to ads/learning-library.csv (above the cycle folder that holds project.json).
      The folder is marked as the static ad kit (.kit-type). --force rebuilds only a folder this
      builder made: the video kit lives beside it in kit-video/ and is never replaced from here.

Stdlib only. The manifest format is in references/launch-kit.md.
"""
import argparse, csv, json, re, shutil, struct, subprocess, sys, urllib.parse
from datetime import date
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ledger  # noqa: E402

RATIOS = {"1x1": (1080, 1080), "4x5": (1080, 1350), "9x16": (1080, 1920)}


PAGE_CSS = """
.wall{display:flex;flex-wrap:wrap;gap:clamp(12px,1.8vw,22px);padding:36px 0 44px;align-items:flex-end}.wall a{flex:0 1 calc((100% - (var(--n) - 1)*clamp(12px,1.8vw,22px))/var(--n));display:block;text-decoration:none;color:var(--ink2);font-size:15px;max-width:330px}.wall img{display:block;width:100%;height:auto;border-radius:12px;box-shadow:0 34px 80px -26px color-mix(in srgb,var(--cyan) 65%,transparent),0 0 0 1px var(--line);margin-bottom:11px;background:var(--field)}.wall a.bad img{box-shadow:0 0 0 3px var(--red)}.wall b{color:var(--ink)}
.ad{border-top:1px solid var(--line);padding:34px 0 40px;scroll-margin-top:8px}.ad h2{margin:0 0 3px}.ad .meta{color:var(--mute);margin:0 0 20px}.okay{color:var(--mint);font-weight:600}.fix{color:var(--red);font-weight:600;margin:0 0 20px;overflow-wrap:anywhere}
.sizes{display:flex;flex-wrap:wrap;gap:26px 30px;align-items:flex-start}.sizes figure{margin:0;max-width:100%}.sizes a{display:block}.sizes img{display:block;height:360px;width:auto;max-width:100%;object-fit:contain;object-position:left top;border-radius:10px;box-shadow:0 0 0 1px var(--line);background:var(--field)}.sizes .s img{height:180px;margin-top:14px;opacity:.95}.sizes figcaption{color:var(--ink2);font-size:14.5px;margin-top:9px}
.beside{margin-top:26px;max-width:640px}.beside h3{margin:0 0 6px;font-size:18px}.beside p{margin:0 0 10px;color:var(--ink2);white-space:pre-wrap;overflow-wrap:break-word}.beside p b{color:var(--ink)}
.pc.up{grid-template-columns:minmax(0,1fr) minmax(0,430px);gap:22px 60px;border-top:1px solid var(--line);padding:38px 0 46px;scroll-margin-top:8px}.up h2{margin:0 0 4px}.fields{margin:20px 0 0}.fields>div{display:grid;grid-template-columns:104px minmax(0,1fr) auto;gap:4px 18px;align-items:center;border-top:1px solid var(--line);padding:11px 0}.fields dt{color:var(--mute);font-size:15px}.fields dd{margin:0;overflow-wrap:anywhere;font-weight:560;line-height:1.38}.fields .long dd{font-weight:400;font-size:15px;color:var(--ink2)}.none1{color:var(--mute);font-weight:400}
.up .po{max-width:none}.po img{display:block;width:100%;height:auto}.got{margin:18px 0 0;padding:0;list-style:none;color:var(--ink2);font-size:15.5px}.got li{padding:3px 0;overflow-wrap:break-word}.got a{font-weight:600;display:inline-block;padding:4px 10px 4px 0}.pcs1{margin-top:clamp(20px,3vw,34px)}
.lh{list-style:none;margin:0;padding:0}.lh li{border-top:1px solid var(--line);padding:18px 0;color:var(--mute);font-size:15px}.lh b{display:block;font:650 clamp(21px,2.6vw,29px)/1.2 var(--fh);letter-spacing:-.025em;color:var(--ink);margin-bottom:3px;overflow-wrap:break-word}.stop1{border:1px solid color-mix(in srgb,var(--red) 60%,transparent);background:color-mix(in srgb,var(--red) 9%,var(--bg2));border-radius:var(--r);padding:22px 26px;margin-top:clamp(34px,4vw,48px)}.stop1 h2{margin:0 0 8px}.stop1 ul{margin:0;padding-left:1.2em;color:var(--ink2);overflow-wrap:anywhere}
@media screen and (max-width:700px){.wall a{flex-basis:calc(50% - 8px)}.pc.up{grid-template-columns:minmax(0,1fr)}.fields>div{grid-template-columns:minmax(0,1fr) auto}.fields dt{grid-column:1/-1}}
@media print{.wall{padding:8px 0 10px;gap:9px}.wall a{font-size:7.8pt;max-width:1.4in}.wall img{border-radius:4px;margin-bottom:3px;box-shadow:none}.ad{padding:8px 0;break-inside:avoid}.ad .meta,.fix{margin:0 0 4px}.sizes{gap:9px 14px}.sizes img{height:2.3in}.sizes .s img{height:1.1in;margin-top:4px}.sizes figcaption{font-size:7.6pt;margin-top:2px}.beside{margin-top:5px;max-width:none}.beside h3{font-size:9.4pt;margin:0}.beside p{margin:0 0 2px}.pc.up{grid-template-columns:minmax(0,1fr) 2.3in;gap:4px 20px;padding:8px 0}.fields{margin-top:4px}.fields>div{padding:2px 0;grid-template-columns:.8in minmax(0,1fr)}.fields dt{font-size:7.8pt}.fields .long dd{font-size:7.6pt}.got{font-size:7.8pt;margin-top:4px}.got li,.got a{padding:0}.lh li{padding:4px 0;font-size:7.8pt}.lh b{font-size:11pt}.stop1{padding:7px 11px;margin-top:8px}}
"""
SIZES = {"1x1": "Square", "4x5": "Feed", "9x16": "Story and Reel"}


def main_line(copy):
    """The words an ad is known by: its hook, or whatever its layout uses in place of one."""
    c = copy or {}
    return str(next((c[k] for k in ("hook", "quote", "question", "title", "offer", "number") if c.get(k)), ""))


def wall(items):
    """The picture: every ad, large, in the shape people will meet it in. Each one leads to its own part of the page. items: (id, picture, words, needs work)."""
    n = min(6, max(3, len(items) if len(items) <= 6 else (len(items) + 1) // 2))
    return f'<div class="wall" style="--n:{n}">' + "".join(f'<a href="#{E(i)}" class="{"bad" if bad else ""}"><img src="{E(src)}" alt="{E(words)}"><b>{E(i)}</b>{" · needs a fix" if bad else ""}</a>' for i, src, words, bad in items) + "</div>"


def best_shape(files):
    """The 4:5 picture when there is one: it is the shape most people see in a feed."""
    return next((f for f in files if f["ratio"] == "4x5"), files[0])


def png_size(p):
    with open(p, "rb") as fh:
        head = fh.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", head[16:24])


def norm(s):
    return re.sub(r"[^a-z0-9$%]+", " ", str(s).lower()).strip()


def flat_copy(c):
    out = {}
    for k, v in (c or {}).items():
        if isinstance(v, list):
            for i, item in enumerate(v):
                if isinstance(item, dict):
                    out[f"{k}[{i}]"] = item.get("text", "")
                elif isinstance(item, list):
                    for j, x in enumerate(item):
                        out[f"{k}[{i}][{j}]"] = x
                else:
                    out[f"{k}[{i}]"] = item
        elif v not in (None, ""):
            out[k] = v
    return out


def slug(s, n=24):
    full = re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")
    if len(full) > n:  # cut at a word boundary
        full = full[:n].rsplit("-", 1)[0] if "-" in full[:n] else full[:n]
    return full or "x"


def load_reports(renders):
    reps = {}
    for f in sorted(Path(renders).glob("*.report.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        reps[r["id"]] = r
    return reps


def ocr(path):
    if not shutil.which("tesseract"):
        return None
    try:
        out = subprocess.run(["tesseract", str(path), "-", "--psm", "11"], capture_output=True, text=True, timeout=60)
        return out.stdout
    except (subprocess.SubprocessError, OSError):
        return None


def brand_name(reps):
    for rep in reps.values():
        try:
            return str(json.loads(Path(rep["spec"]).read_text(encoding="utf-8"))["brand"]["name"])
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return ""


def launch_page(manifest, reps, rows, concepts, cycle, errs, notes):
    """launch-kit.html: each approved ad as it will look in a feed, with every field Ads Manager asks for and a button to copy it."""
    who, tiles, parts = brand_name(reps), [], []
    for n, (ad, row) in enumerate(zip(manifest["ads"], rows)):
        files = [dict(f, src="ads/" + name) for f, name in zip(reps[ad["id"]]["files"], row["files"].split(", "))]
        best, line = best_shape(files), main_line(ad.get("copy")) or ad.get("headline") or ad["id"]
        tiles.append((ad["id"], best["src"], line, False))
        button = str(row["cta_button"]).replace("_", " ").capitalize()
        fields = [("Headline", row["headline"], "h", ""), ("Description", row["description"], "d", ""), ("Link", row["url"] if not row["url"].startswith("PROPOSED") else "", "u", " long"), ("Ad name", row["ad_name"], "n", " long")]
        copy = lambda key, what: f'<button type="button" class="btn" data-copy="k{n}{key}" aria-label="Copy the {what.lower()} of {E(ad["id"])}" hidden>Copy</button>'  # noqa: E731
        dl = "".join(f'<div class="{c.strip()}"><dt>{w}</dt>' + (f'<dd id="k{n}{k}">{E(v)}</dd>{copy(k, w)}' if v else f'<dd class="none1">{"Not live yet" if w == "Link" else "None"}</dd>') + "</div>" for w, v, k, c in fields)
        dl += f'<div><dt>Button</dt><dd>{E(button) or "None"}</dd></div>'
        gen = "; ".join(str(g.get("asset")) for g in ad.get("generated", [])) or "none"
        people = "; ".join(f"{p.get('who')} (consent: {p.get('consent')})" for p in ad.get("people", [])) or "none"
        parts.append(f'<article class="pc up" id="{E(ad["id"])}"><div><h2>{E(line)}</h2><p class="wh">{E(ad["id"])} · {E(concepts.get(ad["concept"], {}).get("angle", ""))}</p>'
                     f'<div class="bs"><button type="button" class="btn" data-copy="k{n}t" aria-label="Copy the main text of {E(ad["id"])}" hidden>Copy the main text</button></div><p class="said" role="status"></p><dl class="fields">{dl}</dl>'
                     f'<ul class="got"><li>Pictures: ' + "".join(f'<a href="{E(f["src"])}" target="_blank">{E(SIZES.get(f["ratio"], ""))} {E(f["ratio"])}</a>' for f in files)
                     + f'</li><li>AI-generated pictures: {E(gen)}</li><li>Real people: {E(people)}</li><li>AI label on the picture: {"yes" if ad.get("ai_label") else "no"}</li></ul></div>'
                     f'<div class="sheet po">' + (f'<div class="wm"><i aria-hidden="true">{E(who[:1].upper())}</i><span>{E(who)}<small>Sponsored</small></span></div>' if who else "")
                     + f'<div class="bd"><p class="raw" id="k{n}t">{E(row["primary_text"])}</p></div><img src="{E(best["src"])}" alt="{E(line)}"><div class="adb"><strong>{E(row["headline"])}</strong>' + (f"<u>{E(button)}</u>" if button else "") + "</div></div></article>")
    count = f"{len(rows)} ad{'s' if len(rows) != 1 else ''}"
    b = manifest.get("budget", {})
    o = [hero(who or "Ad Studio", "Launch kit", f"Cycle {cycle}", f"Preview only. {count} not cleared to upload." if errs else f"{count} approved and ready to upload.",
              "Some checks or approvals are still open. Do not upload from this page." if errs else "Each ad is shown about as it will look in a feed. Copy each field into Ads Manager. You upload; nothing here was sent or published.", "bad" if errs else "ok",
              "Preview only" if errs else "", picture=wall(tiles)), '<main class="in">']
    if errs:
        o.append('<section class="stop1"><h2>Still open</h2><ul>' + "".join(f"<li>{E(x)}</li>" for x in errs) + "</ul></section>")
    if notes:
        o.append("<h2>Before upload</h2>" + prose("\n".join(f"- {x}" for x in notes)))
    o.append(f'<div class="pcs1">{"".join(parts)}</div>')
    heads = [(c.get("landing_headline"), f'{cid} · {c.get("angle", "")}') for cid, c in concepts.items()]
    if heads:
        o.append('<h2>The headline each ad should land on</h2><p class="sub">The page headline repeats the ad’s angle, so the person who clicked knows they are in the right place.</p><ul class="lh">'
                 + "".join(f"<li><b>{E(h or 'Not written yet')}</b>{E(w)}</li>" for h, w in heads) + "</ul>")
        o.append("<h2>What this test will teach you</h2>" + table(["Angle", "What a win would teach", "Ads in the test"], [[c.get("angle", ""), c.get("hypothesis", ""), ", ".join(ad["id"] for ad in manifest["ads"] if ad["concept"] == cid)] for cid, c in concepts.items()]))
    o.append("<h2>How to run it</h2>" + moves([
        {"do": "Upload the kit and answer Meta’s questions truthfully.", "why": "That means the AI-content and special-category questions. Never remove an on-image AI label."},
        {"do": f"Test with about {b.get('test_share', '20%')} of the budget.", "why": f"Monthly budget: {b.get('monthly', 'as set in your Studio File')}. The rest stays on what already works."},
        {"do": "Let it run 10 to 14 days.", "why": "Do not judge before day 7, or on fewer than about 1,000 impressions per ad."},
        {"do": "Then say “How did my ads do?”", "why": "Bring the numbers for each ad name. Cost per qualified lead decides, not the platform’s lead count alone."}]))
    o.append('<ul class="lk">' + "".join(f'<li><a href="{f}">{w}</a></li>' for f, w in (("ads.csv", "Every field in one file"), ("test-plan.md", "The full test plan"), ("landing-headlines.md", "Landing headlines"), ("disclosure-sheet.md", "Disclosure sheet"))) + "</ul>")
    o.append(footer("Approval by a platform and results are not promised. The pictures are in the ads folder beside this page: keep them together.") + "</main>")
    return page(f"Launch kit · {cycle}", "".join(o), css=PAGE_CSS)


def cmd_sheet(a):
    renders, out = Path(a.renders), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
    approved = {ad["id"]: ad for ad in manifest.get("ads", [])}
    reps = load_reports(renders)
    if not reps:
        raise SystemExit("no *.report.json in renders/: run render_static.mjs first")
    rows, tiles, needs, md = [], [], 0, [f"# Review checklist · cycle {manifest.get('cycle', '')}\n",
                    "Automated results first; the G3 and G4 judgment is the reviewer's, on the actual files. "
                    "Verdicts: pass / revise / unverified, with file, region, defect and smallest fix.\n"]
    for ad_id, rep in reps.items():
        spec = json.loads(Path(rep["spec"]).read_text(encoding="utf-8"))
        problems = []
        ap = approved.get(ad_id)
        if not ap:
            problems.append("not in the copy manifest: these words were never approved")
        else:
            want, got = flat_copy(ap.get("copy")), flat_copy(spec.get("copy"))
            for k in sorted(set(want) | set(got)):
                if str(want.get(k, "")).strip() != str(got.get(k, "")).strip():
                    problems.append(f"copy differs from approved at `{k}`: spec {got.get(k, '—')!r} vs approved {want.get(k, '—')!r}")
            if bool(spec.get("ai_label")) != bool(ap.get("ai_label")):
                problems.append("AI label setting differs from the manifest")
        cells, lines, shown, faults = [], [], [], 0
        for f in rep["files"]:
            p = Path(f["file"]) if Path(f["file"]).is_absolute() else Path.cwd() / f["file"]
            if not p.exists():
                p = renders / Path(f["file"]).name
            size = png_size(p) if p.exists() else None
            exp = RATIOS.get(f["ratio"])
            dim_ok = size == exp
            text_seen = ocr(p)
            ocr_note = "OCR not available (install tesseract to read the words back)"
            if text_seen is not None and ap:
                seen = norm(text_seen)
                key = norm(ap["copy"].get("hook") or ap["copy"].get("quote") or ap["copy"].get("question")
                           or ap["copy"].get("title") or ap["copy"].get("offer") or ap["copy"].get("number") or "")
                words = [w for w in key.split() if len(w) > 2]
                hit = sum(1 for w in words if w in seen)
                ocr_note = f"OCR read back {hit}/{len(words)} key words of the main line"
            lines.append(f"  - `{p.name}` · {size[0] if size else '?'}×{size[1] if size else '?'} "
                         f"{'ok' if dim_ok else 'WRONG SIZE'} · renderer {'pass' if f['pass'] else 'FAIL'}"
                         f"{' · overflow: ' + ', '.join(f['overflow']) if f['overflow'] else ''}"
                         f"{' · outside safe zone: ' + ', '.join(f['outside_safe']) if f['outside_safe'] else ''}"
                         f" · text contrast {f.get('contrast_text_on_bg')} · CTA contrast {f.get('contrast_cta')}"
                         f"{' · ' + '; '.join(f['warnings']) if f.get('warnings') else ''} · {ocr_note}")
            safe = renders / f"{ad_id}_{f['ratio']}_safe.png"
            at = lambda q: E(Path(q).resolve().as_uri())  # noqa: E731
            good = f["pass"] and dim_ok
            faults += 0 if good else 1
            shape = SIZES.get(f["ratio"], "")
            cells.append(f'<figure><a href="{at(p)}" target="_blank"><img src="{at(p)}" alt="{E(ad_id)}, {E(f["ratio"])}: {E(main_line(spec.get("copy")))}"></a><figcaption>{E(shape)} {E(f["ratio"])} · <span class="{"okay" if good else "fix"}">{"pass" if good else "CHECK"}</span></figcaption>'
                         + (f'<div class="s"><a href="{at(safe)}" target="_blank"><img src="{at(safe)}" alt="{E(ad_id)}, {E(f["ratio"])}, with the safe zone drawn"></a></div><figcaption>{E(f["ratio"])} safe zone</figcaption>' if safe.exists() else "") + "</figure>")
            shown.append(dict(f, uri=Path(p).resolve().as_uri()))
        bad = bool(problems or faults)
        needs += bad
        if shown:
            tiles.append((ad_id, best_shape(shown)["uri"], main_line(spec.get("copy")), bad))
        beside = "".join(f"<p>{'<b>' + E(ap[k]) + '</b>' if k == 'headline' else E(ap[k])}</p>" for k in ("primary_text", "headline") if ap and ap.get(k))
        rows.append(f'<section class="ad" id="{E(ad_id)}"><h2>{E(main_line(spec.get("copy")) or ad_id)}</h2><p class="meta">{E(ad_id)} · {E(rep["layout"])} · concept {E(rep.get("concept"))}</p>'
                    + (f'<p class="fix">{"<br>".join(E(x) for x in problems)}</p>' if problems else "")
                    + f'<div class="sizes">{"".join(cells)}</div>' + (f'<div class="beside"><h3>The words that run beside it</h3>{beside}</div>' if beside else "") + "</section>")
        md.append(f"\n## {ad_id} ({rep['layout']})\n")
        md.append("**Automated**\n")
        md.extend(lines)
        md.append("  - copy manifest: " + ("matches the approved words exactly" if not problems else "; ".join(problems)))
        md.append("\n**G3 craft (reviewer)** — brand asset in first glance · reads on mute at phone size · safe zones clear by eye · "
                  "every word matches the manifest · real face intact, no generated hero · plate: light, contact, scale, no phantom text or logos · "
                  "one message, one proof, one CTA · ratios recomposed, not cropped\n  - verdict: ______ · issues (file · region · defect · fix):\n")
        md.append("**G4 compliance (reviewer)** — proof traced to vault IDs with consent · the picture claims nothing unbacked · "
                  "never-say claims absent · results in context · no sensitive-attribute copy · AI label where required · "
                  "likeness consent on file · no fake interface · destination matches · not political\n  - verdict: ______ · issues:\n")
    n, cycle = len(reps), str(manifest.get("cycle", ""))
    head = "This ad needs a fix first." if needs and n == 1 else f"{needs} of {n} ads needs a fix first." if needs == 1 else f"{needs} of {n} ads need a fix first." if needs else f"{n} ad{'s' if n != 1 else ''}, ready for your eye."
    sheet = page(f"Contact sheet · {cycle}", hero(brand_name(reps) or "Ad Studio", "Contact sheet", f"Cycle {cycle}" if cycle else "", head,
                 "Look at each ad at phone size first (about 360px tall here), then open the file at full size." + ("" if needs else " The automatic checks passed. Whether it is right is still yours to say."),
                 "bad" if needs else "calm", picture=wall(tiles) if tiles else "") + '<main class="in">' + "".join(rows)
                 + footer("The pictures are linked from the renders folder: keep this page where it was made.") + "</main>", css=PAGE_CSS)
    (out / "contact_sheet.html").write_text(sheet, encoding="utf-8")
    (out / "checklist.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"wrote {out/'contact_sheet.html'} and {out/'checklist.md'} for {len(reps)} ads")


def cmd_kit(a):
    proj = ledger.project_path(a.project)
    data = ledger.load(proj)
    errs = ledger.errors_for(data, kit=True)
    if errs and not a.preview:
        raise SystemExit("kit refused: " + "; ".join(errs))
    manifest = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
    cycle = manifest.get("cycle") or data["cycle"]
    yymm = re.sub(r"\D", "", cycle)[2:6] or cycle
    concepts = {c["id"]: c for c in manifest.get("concepts", [])}
    reps = load_reports(a.renders)
    led_ads = {x["id"]: x for x in data["ads"]}
    for ad in manifest.get("ads", []):  # an ad the ledger never saw was never reviewed or approved
        if ad.get("id") not in led_ads:
            errs.append(f"{ad.get('id')}: in the copy manifest but not recorded in the ledger (ledger.py ad), so not reviewed or approved")
    if errs and not a.preview:
        raise SystemExit("kit refused: " + "; ".join(errs))
    final_out = Path(a.out)
    try:  # --force only ever replaces a static ad kit; never the video kit or a folder someone else made
        ledger.kit_folder_check(final_out, "static", a.force)
    except ValueError as exc:
        raise SystemExit(str(exc))
    # the files about to ship must be the files that were reviewed: compare with the checksums in the ledger
    sources, notes = {}, []
    for ad in manifest["ads"]:
        rep = reps.get(ad["id"])
        if not rep:
            raise SystemExit(f"{ad['id']}: no render report")
        sources[ad["id"]] = []
        for f in rep["files"]:
            src = Path(f["file"]) if Path(f["file"]).is_absolute() else Path.cwd() / f["file"]
            if not src.exists():
                src = Path(a.renders) / Path(f["file"]).name
            sources[ad["id"]].append(src)
        if ad["id"] in led_ads:
            e, n = ledger.kit_file_problems(led_ads[ad["id"]], sources[ad["id"]])
            errs += e
            notes += n
    if errs and not a.preview:
        raise SystemExit("kit refused: " + "; ".join(errs))
    out = final_out.with_name(final_out.name + ".building")  # built aside, swapped in only when complete
    if out.exists():
        shutil.rmtree(out)
    (out / "ads").mkdir(parents=True, exist_ok=True)
    rows, disc, lib = [], [], []
    for ad in manifest["ads"]:
        c = concepts.get(ad["concept"], {})
        hook_id = ad["id"].split("-")[-1]
        name = f"{yymm}_{ad['concept']}-{slug(c.get('angle_slug') or c.get('angle', ''))}_{hook_id}-{slug(ad.get('hook_tactic', ''), 18)}_{slug(ad.get('layout') or c.get('layout', ''), 12)}"
        rep = reps[ad["id"]]
        for f, src in zip(rep["files"], sources[ad["id"]]):
            shutil.copy2(src, out / "ads" / f"{name}_{f['ratio']}.png")
        q = {"utm_source": a.utm_source, "utm_medium": "paid_social", "utm_campaign": f"{yymm}_{ad['concept']}", "utm_content": name}
        url = ad.get("url") or manifest.get("destination", "")
        sep = "&" if "?" in url else "?"
        rows.append({"ad_name": name, "files": ", ".join(f"{name}_{f['ratio']}.png" for f in rep["files"]),
                     "primary_text": ad.get("primary_text", ""), "headline": ad.get("headline", ""),
                     "description": ad.get("description", ""), "cta_button": ad.get("cta_button", ""),
                     "url": url + sep + urllib.parse.urlencode(q) if url else "PROPOSED: destination not live yet"})
        la = led_ads.get(ad["id"], {})
        gen = "; ".join(f"{g.get('asset')} ({g.get('provider')}, {g.get('model')})" for g in ad.get("generated", [])) or "none"
        ppl = "; ".join(f"{p.get('who')} (consent: {p.get('consent')})" for p in ad.get("people", [])) or "none"
        claims = "; ".join(f"{x.get('claim')} → {x.get('proof')}" for x in ad.get("claims", [])) or "none"
        disc.append(f"| {name} | {gen} | {ppl} | {'yes' if ad.get('ai_label') else 'no'} | {claims} | refused by default | "
                    f"G3 {la.get('G3', {}).get('verdict', 'unverified')} · G4 {la.get('G4', {}).get('verdict', 'unverified')} |")
        lib.append({"cycle": cycle, "ad_name": name, "concept": ad["concept"], "angle": c.get("angle", ""),
                    "persona": c.get("persona", ""), "awareness": c.get("awareness", ""), "mechanic": c.get("mechanic", ""),
                    "hook_tactic": ad.get("hook_tactic", ""), "layout": ad.get("layout") or c.get("layout", ""),
                    "hypothesis": c.get("hypothesis", ""), "spend": "", "impressions": "", "ctr": "", "leads": "",
                    "qualified_leads": "", "cost_per_qualified": "", "verdict": "", "failed_layer": "", "next_action": ""})
    with open(out / "ads.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    lh = [f"# Landing headlines · cycle {cycle}\n", "The page headline repeats the ad's angle (message match). One page variant per angle; "
          "if the page builder can't vary the headline, keep the angle closest to the page's current headline in the first test.\n"]
    for cid, c in concepts.items():
        lh.append(f"- **{cid} · {c.get('angle', '')}** → \"{c.get('landing_headline', 'WRITE ONE: the angle, as a promise, in the reader’s words')}\"")
    (out / "landing-headlines.md").write_text("\n".join(lh) + "\n", encoding="utf-8")
    b = manifest.get("budget", {})
    tp = [f"# Test plan · cycle {cycle}\n",
          f"**Budget:** {b.get('monthly', 'from §18')} a month. **Test share:** about {b.get('test_share', '20%')} in Meta's creative testing tool "
          "or one small sandbox ad set; the rest stays on what already works (or, on a first cycle, the strongest concept).",
          "**Window:** 10–14 days. Don't judge before day 7 or on fewer than about 1,000 impressions per ad.",
          "**Judge on:** hook rate (3-second views ÷ impressions, video only), click-through rate, cost per lead, and **cost per qualified lead from the CRM** "
          "(counting rule in §18). The platform's lead count alone is not the verdict.",
          "**Against:** the account's own median, not internet benchmarks. First cycle: this cycle sets the baseline.\n",
          "| Concept | Angle | What a win would teach | Hooks in test | Value-first? |", "|---|---|---|---|---|"]
    for cid, c in concepts.items():
        hooks = ", ".join(ad["id"] for ad in manifest["ads"] if ad["concept"] == cid)
        tp.append(f"| {cid} | {c.get('angle', '')} | {c.get('hypothesis', '')} | {hooks} | {'yes' if c.get('value_first') else 'no'} |")
    tp += ["\n**Diagnose by layer:** weak CTR with good engagement → the offer or CTA; good CTR, weak conversion → the landing page (check message match); "
           "leads but few qualified → the angle is attracting the wrong-fit reader. Kill an angle only after two or three differently hooked executions of it fail.",
           "**Fatigue:** watch frequency against audience size; refresh with a new hook or concept on the same brand platform, never a color swap.",
           "**Come back:** after the window, say \"How did my ads do?\" and bring the numbers per ad name."]
    (out / "test-plan.md").write_text("\n".join(tp) + "\n", encoding="utf-8")
    ds = [f"# Disclosure sheet · cycle {cycle}\n",
          "| Ad | Generated imagery (asset, provider, model) | Real people (consent) | AI label on image | Claims → proof IDs | Political/issue | Review |",
          "|---|---|---|---|---|---|---|", *disc,
          "\nWhen uploading to Meta: answer the AI-content and special-category questions truthfully. Do not remove an on-image AI label. "
          "Keep the original generated files; their provenance metadata is part of the record. "
          "This sheet records the checks made; it is not legal advice or a guarantee of platform approval.",
          *(["\n## Before upload\n", *(f"- {n}" for n in notes)] if notes else [])]
    (out / "disclosure-sheet.md").write_text("\n".join(ds) + "\n", encoding="utf-8")
    (out / "launch-kit.html").write_text(launch_page(manifest, reps, rows, concepts, cycle, errs, notes), encoding="utf-8")
    # ads/learning-library.csv: one library across cycles (the ledger sits in ads/YYYY-MM/); else next to the kit
    libdir = proj.parent.parent if proj.parent.parent.name.lower() == "ads" else final_out.resolve().parent
    libf = libdir / "learning-library.csv"
    if errs:
        (out / "NOT-READY.txt").write_text("PREVIEW ONLY. Not upload-ready:\n- " + "\n- ".join(errs) + "\n", encoding="utf-8")
    ledger.kit_folder_mark(out, "static")
    if final_out.exists():
        shutil.rmtree(final_out)
    out.rename(final_out)
    out = final_out
    for n in notes:
        print(f"note: {n}")
    if errs:  # a preview never enters the learning library
        print(f"kit PREVIEW written to {out} · {len(rows)} ads · NOT upload-ready (see NOT-READY.txt)")
        return
    new = not libf.exists()
    have = set()
    if not new:  # a rebuilt kit never adds a second row for the same ad, and never touches results already filled in
        with open(libf, newline="", encoding="utf-8") as fh:
            have = {(r.get("cycle"), r.get("ad_name")) for r in csv.DictReader(fh)}
    fresh = [r for r in lib if (r["cycle"], r["ad_name"]) not in have]
    with open(libf, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(lib[0]))
        if new:
            w.writeheader()
        w.writerows(fresh)
    print(f"kit written to {out} (open launch-kit.html) · {len(rows)} ads · {len(fresh)} learning library row(s) appended to {libf}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sheet"); s.add_argument("--renders", required=True); s.add_argument("--manifest", required=True)
    s.add_argument("--out", required=True)
    k = sub.add_parser("kit"); k.add_argument("--project", required=True); k.add_argument("--renders", required=True)
    k.add_argument("--manifest", required=True); k.add_argument("--out", required=True)
    k.add_argument("--utm-source", default="meta"); k.add_argument("--force", action="store_true")
    k.add_argument("--preview", action="store_true", help="build a labeled preview even if gates are open (never for upload)")
    a = ap.parse_args()
    (cmd_sheet if a.cmd == "sheet" else cmd_kit)(a)


if __name__ == "__main__":
    main()
