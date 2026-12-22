#!/usr/bin/env python3
"""The Foundation Reveal: the builder's ideal client, positioning and offer on one page they can review.

  reveal.py check FOUNDATION.json [--business-file FILE] [--ledger LEDGER.json]   every line says where it came from; nothing guessed is shown as fact
  reveal.py build FOUNDATION.json OUT.html [--business-file FILE]   the review page (one file, works offline, prints cleanly)
  reveal.py text FOUNDATION.json             the same content as plain markdown, for a chat with no files

Every value in the JSON is {"v": "...", "basis": "confirmed" | "files" | "drafted" | "reviewed", "source": "..."}.
  confirmed  the builder said so, in their own words
  files      found in the builder's own current files or public pages (source required)
  drafted    written by the session for the builder to check
  reviewed   drafted, then approved by the builder as it stands. Still not their own words.

With --business-file, any line that carries one of the builder's retired lines is refused. Lines the builder
retired at the start of the run (run.json, beside the foundation file) are refused the same way.
With --ledger, or when discovery/ledger.json sits beside the autopilot folder, a "files" line whose source
the research set aside as out of date is refused.

Standard library only. It reads those files and writes one HTML file. Nothing else.
"""
import html, json, re, sys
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

BASIS = {"confirmed": "Confirmed by you", "files": "From your files", "drafted": "Drafted for you", "reviewed": "Drafted, approved by you"}

# (key, label, kind)  kind: text | list | quotes
AVATAR = [("name", "Name we gave them", "text"), ("profile", "Who they are", "text"),
          ("job_functional", "What they are trying to get done", "text"), ("job_emotional", "How they want to feel", "text"),
          ("job_identity", "Who they want to be", "text"),
          ("language", "In their own words", "quotes"),
          ("pain_surface", "What they complain about", "text"), ("pain_emotional", "How it feels", "text"),
          ("pain_identity", "What they tell themselves", "text"),
          ("dream_90", "What they want first", "text"), ("dream_year", "What they want in the long run", "text"),
          ("force_push", "What pushes them to change", "text"), ("force_pull", "What pulls them toward you", "text"),
          ("force_anxiety", "What worries them about switching", "text"), ("force_habit", "What keeps them where they are", "text"),
          ("trigger", "What makes them act now", "text"),
          ("objections_spoken", "What they say when they hesitate", "list"), ("objections_unspoken", "What they do not say", "list"),
          ("negative", "Who this is not for", "text")]
OFFER = [("name", "Offer name", "text"), ("promise", "The promise", "text"), ("structure", "How it runs", "text"),
         ("phases", "The journey", "list"), ("deliverables", "What they receive", "list"),
         ("value", "Value of everything included", "text"), ("investment", "Investment", "text"),
         ("guarantee", "Guarantee", "text"), ("pitch", "The 60-second pitch", "text"), ("belief", "The one belief", "text"),
         ("urgency", "Why now", "text")]
POSITIONING = [("statement", "Positioning statement", "text"), ("value_prop", "Value in one sentence", "text"), ("tagline", "Tagline", "text"),
               ("alternative", "What they would do without you", "text"), ("category", "What they would call it", "text"),
               ("differentiator", "What makes you different", "text"), ("villain", "What is wrong with how your space works", "text"),
               ("for_you", "For you if", "list"), ("not_for_you", "Not for you if", "list"), ("advantage", "Your unfair advantage", "text")]
PARTS = [("avatar", "Your ideal client", AVATAR), ("positioning", "Where you stand", POSITIONING), ("offer", "Your offer", OFFER)]
# Without these the page is not worth showing.
REQUIRED = [("avatar", "profile"), ("offer", "promise")]
# Positioning needs at least one of these. A differentiator nobody can state honestly stays open.
POSITION_ANY = ("statement", "differentiator", "alternative", "value_prop")
# A drafted line never carries money, a percentage, a multiple or guarantee language of its own.
MONEY = re.compile(r"[$€£]\s?\d[\d,.]*|\d[\d,.]*\s?%|\b\d+(?:\.\d+)?x\b", re.I)
PROMISE_WORDS = re.compile(r"\b(guarantee[ds]?|money[- ]back|refund(s|ed)?|doubl(e|ed|es|ing)(?![- ]?(check|book|click|sided))|tripl(e|ed|es|ing))\b", re.I)
# A client quote names where it came from: a file, a page, a date or a kind of record.
WHERE = re.compile(r"[/.\d]|review|email|e-mail|call|transcript|message|\bdm\b|post|page|interview|survey|letter|comment", re.I)
# Facts, not judgment. These are confirmed or found, or they are left out. Never drafted.
FACTS = {("offer", "investment"), ("offer", "value"), ("offer", "guarantee"), ("offer", "urgency")}


def load(path):
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"Cannot read the foundation file: {e}")
    if not isinstance(d, dict):
        sys.exit("The foundation file must be a JSON object.")
    return d


def items(d, part, key, kind):
    """A field as a list of {v, basis, source} items. Empty when the field is missing or blank."""
    raw = (d.get(part) or {}).get(key) if isinstance(d.get(part), dict) else None
    if raw is None:
        return []
    seq = raw if isinstance(raw, list) else [raw]
    return [x for x in seq if not (isinstance(x, dict) and not str(x.get("v", "")).strip())]


def retired_lines(business_file):
    try:
        text = Path(business_file).read_text(encoding="utf-8")
    except OSError as e:
        sys.exit(f"Cannot read the Studio File: {e}")
    m = re.search(r"^- \*\*Retired lines(?::\*\*|\*\*(?:\s*\([^)]*\))?:?)(.*)$", text, re.M)
    return parse_retired(m.group(1)) if m else []


def parse_retired(line):
    """Entries are separated by semicolons. A note in brackets is not part of the line. Within an entry the
    quoted words are the retired line; an entry with no quotation marks is retired as a whole."""
    out = []
    for entry in re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", str(line)).split(";"):
        quoted = re.findall(r"[\"“]([^\"”]{4,})[\"”]", entry)
        if not quoted:
            bare = re.sub(r"^(the )?(name|phrase|line|words?|claim|offer|tagline)\s+", "", entry.strip(" .—-"), flags=re.I).strip()
            quoted = [bare] if len(bare) >= 4 and not re.match(r"(none|n/?a|nothing)\b", bare, re.I) else []
        else:
            # "“A line”, and the name Something": what is named outside the quotation marks is retired too.
            rest = re.sub(r"[\"“][^\"”]*[\"”]", " ", entry)
            quoted += [m.strip(" .") for m in re.findall(r"\bthe (?:name|phrase|line|words?|claim|offer|tagline)\s+([^,;]{4,60}?)(?=$|,|\.|\band\b)", rest, flags=re.I) if m.strip(" .")]
        out += [x.strip() for x in quoted if not x.strip().lower().startswith("e.g")]
    return out


def run_retired(foundation_path):
    """Lines the builder retired at the start of this run. They are not in the Studio File yet, and they count."""
    try:
        run = json.loads(Path(foundation_path).with_name("run.json").read_text(encoding="utf-8"))
        return [l for x in run.get("decisions", []) if x.get("key") == "retired" for l in parse_retired(x.get("value", ""))]
    except (OSError, ValueError, AttributeError):
        return []


def old_sources(ledger):
    """File and page references the research ledger holds only as out of date or retired."""
    try:
        fs = json.loads(Path(ledger).read_text(encoding="utf-8")).get("findings", [])
    except (OSError, ValueError, AttributeError) as e:
        sys.exit(f"Cannot read the ledger: {e}")
    def ref(f):
        r = str((f.get("source") or {}).get("ref", "")).strip().lower()
        m = re.match(r"(.+?\.[a-z0-9]{1,5})(?=$|[\s,:;#(§])", r)
        return m.group(1) if m else r
    fs = [f for f in fs if isinstance(f, dict) and isinstance(f.get("source"), dict) and f["source"].get("kind") in ("file", "web")]
    old = {ref(f) for f in fs if f.get("stale") or f.get("retired")}
    return sorted(r for r in old - {ref(f) for f in fs if not (f.get("stale") or f.get("retired"))} if len(r) >= 4)


def squash(v):
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", str(v).lower())).strip()


def core_result(business_file):
    """The builder's own core result, from §1. A promise that restates it may carry its numbers."""
    try:
        m = re.search(r"^- \*\*Core result I deliver:\*\*[ \t]*(.+)$", Path(business_file).read_text(encoding="utf-8"), re.M)
    except OSError:
        return ""
    return squash(m.group(1)) if m else ""


def problems(d, retired=(), old=(), core=""):
    out = []
    # money and percentages the builder has confirmed or that are in their files may be repeated in a drafted line
    figures = set()
    for part, _t, fields in PARTS:
        for key, _l, kind in fields:
            for x in items(d, part, key, kind):
                if isinstance(x, dict) and x.get("basis") in ("confirmed", "files"):
                    figures |= {re.sub(r"[\s,]", "", m).rstrip(".") for m in MONEY.findall(str(x.get("v", "")))}
    if not str(d.get("business", "")).strip():
        out.append("business: the business name is missing")
    for part, _title, fields in PARTS:
        if not isinstance(d.get(part), dict):
            out.append(f"{part}: missing")
            continue
        known = {k for k, _l, _k in fields}
        for k in d[part]:
            if k not in known:
                out.append(f"{part}.{k}: not a field this page knows")
        for key, _label, kind in fields:
            raw = d[part].get(key)
            if kind == "text" and isinstance(raw, list):
                out.append(f"{part}.{key}: takes one value, not a list")
            for i, x in enumerate(items(d, part, key, kind)):
                where = f"{part}.{key}" + (f"[{i + 1}]" if kind != "text" else "")
                if not isinstance(x, dict):
                    out.append(f'{where}: must be {{"v": ..., "basis": ...}}, so the page can say where it came from')
                    continue
                if x.get("basis") not in BASIS:
                    out.append(f"{where}: basis must be confirmed, files or drafted")
                elif x["basis"] == "files" and not str(x.get("source", "")).strip():
                    out.append(f"{where}: 'files' needs the source it came from")
                if (part, key) in FACTS and x.get("basis") == "drafted":
                    out.append(f"{where}: a price, a value, a guarantee or a deadline is a fact. Confirm it or leave it out; never draft it")
                if kind == "quotes" and x.get("basis") == "drafted":
                    out.append(f"{where}: a drafted line is not a client's words. Move it out of 'language', or give its real source")
                if kind == "quotes" and x.get("basis") in ("confirmed", "files") and not WHERE.search(str(x.get("source", ""))):
                    out.append(f"{where}: a client quote needs where it was found (a file, a page, a date, or the kind of record), not just who")
                if x.get("basis") == "files":
                    for r in old:
                        if r in str(x.get("source", "")).lower():
                            out.append(f"{where}: its source ({r}) is one the research set aside as out of date. It is not 'from your files' until the builder says it still holds")
                # An approved draft is still a draft: the builder said the wording is fine, not that a new fact is true.
                if x.get("basis") in ("drafted", "reviewed"):
                    v = str(x.get("v", ""))
                    new = [m for m in MONEY.findall(v) if re.sub(r"[\s,]", "", m).rstrip(".") not in figures]
                    if new:
                        out.append(f"{where}: a drafted line carries a figure nobody confirmed ({', '.join(new)}). Take it out, or confirm it")
                    if PROMISE_WORDS.search(v):
                        out.append(f"{where}: a drafted line reads as a guarantee or a promise of an outcome. That is the builder's to write")
                    if (part, key) == ("offer", "promise") and re.search(r"\d", v) and not (core and (squash(v) in core or core in squash(v))):
                        out.append(f"{where}: a drafted promise may only restate the builder's confirmed core result. No numbers and no timeframe")
                for line in retired:
                    if squash(line) and squash(line) in squash(x.get("v", "")):
                        out.append(f"{where}: carries a retired line (“{line}”). It is never used")
    for part, key in REQUIRED:
        if isinstance(d.get(part), dict) and not items(d, part, key, "text"):
            out.append(f"{part}.{key}: needed before the page is worth showing")
    if isinstance(d.get("positioning"), dict) and not any(items(d, "positioning", k, "text") for k in POSITION_ANY):
        out.append("positioning: needs at least one of " + ", ".join(POSITION_ANY) + " before the page is worth showing")
    return out


def counts(d):
    c = {b: 0 for b in BASIS}
    for part, _t, fields in PARTS:
        for key, _l, kind in fields:
            for x in items(d, part, key, kind):
                if isinstance(x, dict) and x.get("basis") in c:
                    c[x["basis"]] += 1
    return c


def open_fields(d):
    return [(title, label) for part, title, fields in PARTS for key, label, kind in fields if not items(d, part, key, kind)]


def badge(x, show_source=True):
    """The tag, and in plain sight where the line came from. Nothing is hidden behind a hover."""
    b = x["basis"]
    src = f' <span class="src">{E(str(x["source"]))}</span>' if show_source and x.get("source") else ""
    return f'<span class="b {b}">{E(BASIS[b])}</span>{src}'


def val(d, part, key):
    xs = items(d, part, key, "text")
    return xs[0] if xs else None


def block(d, part, key, label, cls="fld"):
    x = val(d, part, key)
    if not x:
        return ""
    return f'<div class="{cls}"><h4>{E(label)}</h4><p>{E(str(x["v"]))}</p><div class="from">{badge(x)}</div></div>'


def lines(xs):
    return "<ul>" + "".join(f'<li>{E(str(x["v"]))}<span class="from">{badge(x)}</span></li>' for x in xs) + "</ul>"


def lst(d, part, key, label):
    xs = items(d, part, key, "list")
    return f'<div class="fld"><h4>{E(label)}</h4>{lines(xs)}</div>' if xs else ""


PAGE_CSS = """
.base{display:grid;justify-items:center;padding:52px 0 8px;gap:26px}.slab{width:100%;position:relative;padding:22px 30px 24px;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,345px);gap:6px 40px;align-items:center;background:linear-gradient(100deg,color-mix(in srgb,var(--h) 34%,var(--bg2)),color-mix(in srgb,var(--h) 13%,var(--bg2)));border-radius:0 0 10px 10px;border-top:2px solid color-mix(in srgb,var(--h) 80%,#fff)}
.slab:before{content:"";position:absolute;left:0;right:0;bottom:100%;height:25px;margin-bottom:2px;clip-path:polygon(30px 0,calc(100% - 30px) 0,100% 100%,0 100%);background:linear-gradient(to top,color-mix(in srgb,var(--h) 58%,var(--bg2)),color-mix(in srgb,var(--h) 20%,var(--bg2)))}
.slab.s3{--h:var(--cyan);width:calc(100% - 120px)}.slab.s2{--h:var(--blue);width:calc(100% - 60px)}.slab.s1{--h:var(--c2)}.slab a{color:var(--ink);text-decoration:none;font:660 clamp(19px,2vw,23px)/1.2 var(--fh);letter-spacing:-.02em}.slab a:hover{text-decoration:underline}.slab p{margin:4px 0 0;color:var(--ink2);font-size:17px;line-height:1.45;overflow-wrap:break-word}
.cells{display:flex;flex-wrap:wrap;gap:5px;justify-content:flex-end}.cell{width:15px;height:24px;border-radius:4px;display:inline-block;border:1.5px dashed color-mix(in srgb,var(--mute) 85%,transparent)}.cell.confirmed,.b.confirmed:before{background:var(--mint);border-color:var(--mint)}.cell.files,.b.files:before{background:var(--c6);border-color:var(--c6)}.cell.drafted,.b.drafted:before{background:var(--gold);border-color:var(--gold)}.cell.reviewed,.b.reviewed:before{background:var(--c2);border-color:var(--c2)}.fig .cell{width:12px;height:12px;border-radius:3px;margin-right:7px;vertical-align:0}
.b{font-weight:600;color:var(--ink2);white-space:nowrap}.b:before{content:"";display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:7px;vertical-align:1px}.src{color:var(--mute);overflow-wrap:anywhere}.from{display:block;font:400 14.5px/1.45 var(--fb);letter-spacing:0;color:var(--mute);margin-top:6px}.from .src:before{content:"\\00b7  "}
.howto{color:var(--ink2);font-size:16px;line-height:1.75;margin:0;padding:18px 0 28px;max-width:84ch}.howto b{color:var(--ink)}
.part{scroll-margin-top:10px}.part>h2{font-size:clamp(34px,5.4vw,58px);letter-spacing:-.035em;margin:clamp(62px,8vw,104px) 0 26px;padding-top:26px;border-top:3px solid var(--h,var(--cyan))}h3{font-size:clamp(22px,2.5vw,28px);letter-spacing:-.022em;margin:52px 0 14px}h4{font:500 15px/1.35 var(--fb);color:var(--mute);margin:0 0 3px}
#avatar{--h:var(--c2)}#positioning{--h:var(--blue)}#offer{--h:var(--cyan)}
.who1{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.1fr);gap:14px clamp(28px,5vw,64px);align-items:start}.who1.one{grid-template-columns:minmax(0,1fr)}.who1 .nm{font:var(--wh) clamp(38px,5.6vw,68px)/1 var(--fh);letter-spacing:-.045em;color:transparent;background:linear-gradient(175deg,var(--hi) 30%,var(--c2));-webkit-background-clip:text;background-clip:text;overflow-wrap:break-word;padding-bottom:.08em}.who1 .pf{font-size:clamp(20px,2.2vw,25px);line-height:1.42;margin:0}
.quotes{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:34px clamp(28px,5vw,64px)}blockquote{margin:0;overflow-wrap:break-word}blockquote .t{display:block;font:600 clamp(20px,2.3vw,26px)/1.32 var(--fh);letter-spacing:-.02em;text-indent:-.42em}blockquote:first-child{grid-column:1/-1}blockquote:first-child .t{font-size:clamp(28px,4.3vw,50px);line-height:1.12;letter-spacing:-.035em;max-width:22em}blockquote .t:before{content:"\\201C"}blockquote .t:after{content:"\\201D"}blockquote cite{display:block;font:400 14.5px/1.45 var(--fb);color:var(--mute);margin-top:9px}blockquote cite .b{margin-left:4px}
.deep{border-left:4px solid;border-image:linear-gradient(var(--gold),var(--red)) 1;padding-left:26px}.deep>div+div{margin-top:24px}.deep p{font-size:20px}.deep>div:nth-child(2) p{font-size:23px}.deep>div:nth-child(3) p{font-size:27px;line-height:1.3}.fld p,.deep p,.fld li{margin:0;color:var(--ink);line-height:1.42;overflow-wrap:break-word}.fld{padding:16px 0;border-top:1px solid var(--line)}.fld p,.fld li{font-size:18.5px}
.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 clamp(28px,5vw,64px)}.pair>div:only-child{grid-column:1/-1}.pair h3{margin-top:52px}.move h3{color:var(--mint)}.stall h3{color:var(--gold)}
ul{list-style:none;margin:0;padding:0}.fld li+li,.fit li+li{margin-top:14px}.fit li{padding:0 0 0 32px;position:relative;font-size:18.5px;line-height:1.42;overflow-wrap:break-word}.fit li:before{content:"";position:absolute;left:2px;top:7px;width:14px;height:7px;border:solid var(--mint);border-width:0 0 3px 3px;transform:rotate(-45deg)}.fit.no li:before{left:1px;top:12px;width:17px;height:3px;border:0;background:var(--gold);transform:none}
.big{font:660 clamp(25px,3.7vw,42px)/1.17 var(--fh);letter-spacing:-.03em;margin:0;overflow-wrap:break-word;text-wrap:pretty}.tagl{font:600 clamp(20px,2.4vw,27px)/1.25 var(--fh);letter-spacing:-.02em;color:var(--cyan);margin:30px 0 0}
.trk{list-style:none;margin:8px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,215px),1fr));gap:26px 0;counter-reset:s}.trk li{counter-increment:s;position:relative;border-top:3px solid color-mix(in srgb,var(--cyan) 65%,transparent);padding:22px 26px 0 0;font-size:18.5px;line-height:1.4;overflow-wrap:break-word}.trk li:before{content:counter(s);position:absolute;left:0;top:-17px;width:30px;height:30px;border-radius:50%;background:var(--fill);color:var(--onfill);font:700 16px/30px var(--fh);text-align:center;box-shadow:0 0 0 6px var(--bg)}
.cash{margin-top:44px}.cash .fig b.words{font-size:clamp(22px,2.7vw,31px)}.pitch p{font:500 clamp(21px,2.5vw,28px)/1.42 var(--fh);letter-spacing:-.018em}.pitch,.oath{border-top:0;padding-top:0;margin-top:52px}.oath p{font:640 clamp(23px,3.2vw,36px)/1.2 var(--fh);letter-spacing:-.028em}.pitch h4,.oath h4{font:650 clamp(22px,2.5vw,28px)/1.2 var(--fh);letter-spacing:-.022em;color:var(--ink);margin-bottom:12px}
.rev{margin-top:clamp(62px,8vw,100px);border-radius:var(--r);border:1px solid color-mix(in srgb,var(--cyan) 34%,transparent);padding:clamp(24px,4vw,46px);background:radial-gradient(90% 90% at 100% 0%,color-mix(in srgb,var(--cyan) 20%,transparent),transparent 62%),radial-gradient(80% 80% at 0% 100%,color-mix(in srgb,var(--blue) 26%,transparent),transparent 65%),var(--bg2)}.rev h2{margin:0 0 8px;font-size:clamp(30px,4.4vw,46px)}.rev>p{margin:0;color:var(--ink2);max-width:66ch}
.rev fieldset{border:0;border-top:1px solid var(--line);margin:26px 0 0;padding:20px 0 0}.rev legend{float:left;width:100%;padding:0;margin-bottom:12px;font:660 22px/1.2 var(--fh);letter-spacing:-.02em}.rev legend+*{clear:both}.rev label{display:inline-flex;align-items:center;gap:11px;min-height:48px;padding:8px 20px 8px 14px;margin:0 8px 8px 0;border:1px solid var(--line);border-radius:99px;background:var(--field);cursor:pointer;font-weight:560;line-height:1.3}.rev label:has(:checked){border-color:var(--cyan);background:color-mix(in srgb,var(--cyan) 18%,var(--field))}.rev label:has(:focus-visible){outline:3px solid var(--cyan);outline-offset:3px}.rev input{width:21px;height:21px;margin:0;accent-color:var(--cyan);flex:none;outline:0}
.rev textarea{display:block;width:100%;margin-top:6px;font:400 17px/1.5 var(--fb);padding:13px 16px;border:1px solid color-mix(in srgb,var(--mute) 60%,transparent);border-radius:14px;min-height:84px;color:var(--ink);background:var(--field)}.rev textarea::placeholder{color:var(--mute);opacity:1}.rev small{display:block;color:var(--mute);font-size:15px;margin-top:4px}.rev .btn{min-height:54px;padding:0 28px;font-size:17px;margin:22px 10px 0 0}#copy{background:var(--cyan);color:var(--onfill);border-color:transparent}#out{white-space:pre-wrap;overflow-wrap:anywhere;font:15px/1.5 ui-monospace,Menlo,Consolas,monospace;background:var(--field);border:1px solid var(--line);border-radius:12px;padding:16px;margin-top:18px}
@media screen and (max-width:700px){.slab,.slab.s2,.slab.s3{grid-template-columns:minmax(0,1fr);padding:16px 18px 18px;width:100%}.slab.s2{width:calc(100% - 14px)}.slab.s3{width:calc(100% - 28px)}.slab:before{clip-path:polygon(12px 0,calc(100% - 12px) 0,100% 100%,0 100%)}.cells{justify-content:flex-start;margin-top:8px;gap:4px}.cell{width:11px;height:18px;border-radius:3px}.who1,.quotes,.pair{grid-template-columns:minmax(0,1fr)}.trk{grid-template-columns:minmax(0,1fr);gap:0}.trk li{border-top:0;border-left:3px solid color-mix(in srgb,var(--cyan) 65%,transparent);margin-left:15px;padding:2px 0 26px 30px}.trk li:before{left:-17px;top:0}.fld p,.fld li,.fit li{font-size:17.5px}.rev .btn{width:100%}h3{margin-top:42px}}
@media print{.base{padding:22px 0 2px;gap:11px}.slab,.slab.s2,.slab.s3{padding:6px 12px 7px;grid-template-columns:minmax(0,1fr) 1.7in;gap:3px 14px;border-radius:0 0 5px 5px}.slab:before{height:10px;clip-path:polygon(12px 0,calc(100% - 12px) 0,100% 100%,0 100%)}.slab a{font-size:10.5pt}.slab p{font-size:8.4pt;line-height:1.25;margin:0}.cells{gap:2px}.cell{width:6px;height:10px;border-radius:1.5px;border-width:.8px}.fig .cell{width:7px;height:7px;margin-right:4px}.howto{font-size:8pt;line-height:1.4;padding:5px 0 8px;max-width:none}.b:before{width:5px;height:5px;margin-right:3px}.from{font-size:7.4pt;margin-top:1px;line-height:1.25}
.part>h2{font-size:17pt;margin:14px 0 6px;padding-top:7px;border-top-width:2px}h3,.pair h3{font-size:11pt;margin:9px 0 3px}h4{font-size:7.6pt;margin:0}.who1{gap:3px 20px}.who1 .nm{font-size:19pt;color:var(--ink);background:none}.who1 .pf{font-size:10.5pt}.quotes{gap:7px 20px}blockquote{break-inside:avoid}blockquote .t{font-size:10pt;text-indent:0}.plain li:not(:last-child):after{content:";"}blockquote:first-child .t{font-size:14pt}blockquote cite{font-size:7.4pt;margin-top:1px}.deep{padding-left:9px;border-left-width:2px;break-inside:avoid}.deep>div+div{margin-top:4px}.deep p,.deep>div:nth-child(2) p,.deep>div:nth-child(3) p,.fld p,.fld li,.fit li{font-size:9pt;line-height:1.3}.fld{padding:4px 0;break-inside:avoid}.fld li+li,.fit li+li{margin-top:3px}.fit li{padding-left:14px;break-inside:avoid}.fit li:before{width:6px;height:3px;top:4px;border-width:0 0 1.5px 1.5px}.fit.no li:before{width:7px;height:1.5px;top:6px}
.big{font-size:13pt}.tagl{font-size:11pt;margin-top:6px}.trk{gap:6px 0;grid-template-columns:repeat(3,1fr);margin-top:9px}.trk li{border-top-width:1.5px;padding:8px 12px 0 0;font-size:9pt;line-height:1.3;break-inside:avoid}.trk li:before{width:13px;height:13px;font-size:7pt;line-height:13px;top:-7.5px;box-shadow:0 0 0 2px #fff}.cash{margin-top:10px}.cash .fig b.words{font-size:12pt}.pitch,.oath{margin-top:9px}.pitch p{font-size:10.5pt}.oath p{font-size:12pt}.pitch h4,.oath h4{font-size:11pt;margin-bottom:2px}.rev{display:none}}
"""

SCRIPT_REVIEW = """
const $=s=>document.querySelector(s);
function gather(){let t='My review of the foundation\\n';
 document.querySelectorAll('.rev fieldset[data-part]').forEach(f=>{const c=f.querySelector('input:checked'),n=f.querySelector('textarea').value.trim();
  t+='\\n'+f.dataset.part+': '+(c?c.value:'not reviewed yet')+(n?'\\n  '+n.replace(/\\n/g,'\\n  '):'');});
 return t+'\\nGo ahead: '+($('#go').checked?'yes':'not yet, show me the page again first')+'\\n';}
$('#copy').addEventListener('click',async()=>{const t=gather(),o=$('#out');o.textContent=t;o.hidden=false;
 try{await navigator.clipboard.writeText(t);$('#copy').textContent='Copied. Paste it into the chat.';}catch(e){const r=document.createRange();r.selectNodeContents(o);getSelection().removeAllRanges();getSelection().addRange(r);$('#copy').textContent='Select the text below and copy it';}});
$('#print').addEventListener('click',()=>window.print());
"""


def long_date(day):
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", str(day or ""))
    names = "January February March April May June July August September October November December".split()
    return f"{names[int(m[2]) - 1]} {int(m[3])}, {m[1]}" if m and 1 <= int(m[2]) <= 12 else str(day or "")


def leading(d):
    """The positioning line that opens its part: a differentiator nobody can state honestly stays open, and the next best line leads."""
    return next((k for k in POSITION_ANY if val(d, "positioning", k)), "")


def slabs(d):
    """The picture: three slabs, each standing on the one below, with one mark for every line on them, colored by where that line came from. Blanks are hollow."""
    say = {"avatar": val(d, "avatar", "profile"), "positioning": val(d, "positioning", leading(d) or "statement"), "offer": val(d, "offer", "promise")}
    o = []
    for n, (part, title, fields) in reversed(list(enumerate(PARTS, 1))):
        marks = [x["basis"] for key, _l, kind in fields for x in (items(d, part, key, kind) or [{"basis": "open"}])]
        told = ", ".join(f"{marks.count(b)} {w}" for b, w in (("confirmed", "confirmed by you"), ("files", "from your files"), ("reviewed", "drafted and approved by you"), ("drafted", "drafted for you"), ("open", "left blank")) if b in marks)
        line = str(say[part]["v"]) if say[part] else ""
        o.append(f'<div class="slab s{n}"><div><a href="#{part}">{E(title)}</a><p>{E(line if len(line) < 190 else line[:187].rsplit(" ", 1)[0] + "…")}</p></div><div class="cells" role="img" aria-label="{E(told)}">' + "".join(f'<i class="cell {b}"></i>' for b in marks) + "</div></div>")
    return f'<div class="base">{"".join(o)}</div>'


def build(d):
    c, op = counts(d), open_fields(d)
    name, profile, promise = val(d, "avatar", "name"), val(d, "avatar", "profile"), val(d, "offer", "promise")
    biz = str(d["business"])
    three = f"{biz}: who you serve, where you stand, what you sell."
    lead_promise = len(str(promise["v"])) <= 120                 # their offer in one sentence is the largest thing on the page
    swatch = lambda cl: "".join(f'<i class="cell {x}"></i>' for x in cl.split(" "))  # noqa: E731
    count = lambda cl, n, w: f'<div class="fig"><b>{n}</b><span>{swatch(cl)}{E(w)}</span></div>'      # noqa: E731
    n_draft = c["drafted"] + c["reviewed"]
    figures = ('<div class="figs" style="--k:4">' + count("confirmed", c["confirmed"], "lines confirmed by you") + count("files", c["files"], "lines from your own files and pages")
               + count(" ".join(x for x in ("drafted", "reviewed") if c[x]) or "drafted", n_draft, "lines drafted for you" + (f', {c["reviewed"]} of them approved by you' if c["reviewed"] else " to check")) + count("", len(op), "things left blank instead of guessed") + "</div>")
    howto = ('<p class="howto"><b>How to read this.</b> Every line carries a tag. <span class="b confirmed">Confirmed by you</span> is your own word. <span class="b files">From your files</span> was found in your documents or public pages, and says where. '
             '<span class="b drafted">Drafted for you</span> was written for you and is the part to check hardest. <span class="b reviewed">Drafted, approved by you</span> is a draft you have already said is right.</p>')
    o = [hero(biz, "Foundation review", long_date(d.get("date")), str(promise["v"]) if lead_promise else three,
              (three + " " if lead_promise else "") + "Everything later is built on these three. Read them, change anything that is not you, then say go.", "calm",
              f'Your promise. {BASIS[promise["basis"]]}' if lead_promise else "", picture=slabs(d), after=figures + howto), '<main class="in">']
    group = lambda cl, title, body: f'<div class="{cl}"><h3>{title}</h3>{body}</div>' if body else ""      # noqa: E731
    pair = lambda *xs: f'<div class="pair">{"".join(xs)}</div>' if any(xs) else ""  # noqa: E731
    several = lambda part, *kl: "".join(block(d, part, k, l) for k, l in kl)  # noqa: E731

    # ---- 1. the ideal client, their own words first
    o.append('<section class="part" id="avatar"><h2>Your ideal client</h2>')
    if name or profile:
        o.append(f'<div class="who1{"" if name and profile else " one"}">' + (f'<div><div class="nm">{E(str(name["v"]))}</div><div class="from">{badge(name)}</div></div>' if name else "")
                 + (f'<div><p class="pf">{E(str(profile["v"]))}</p><div class="from">{badge(profile)}</div></div>' if profile else "") + "</div>")
    qs = items(d, "avatar", "language", "quotes")
    if qs:
        o.append('<h3>In their own words</h3><div class="quotes">' + "".join(
            f'<blockquote><span class="t">{E(str(q["v"]))}</span><cite>{E(str(q.get("source", "")))} {badge(q, False)}</cite></blockquote>' for q in qs) + "</div>")
    pains = "".join(block(d, "avatar", k, l, "") for k, l in (("pain_surface", "What they complain about"), ("pain_emotional", "How it feels"), ("pain_identity", "What they tell themselves")))
    if pains:
        o.append(f'<h3>What keeps them stuck</h3><div class="deep">{pains}</div>')
    o.append(pair(group("", "What they are really hiring you for", several("avatar", ("job_functional", "What they are trying to get done"), ("job_emotional", "How they want to feel"), ("job_identity", "Who they want to be"))),
                  group("", "What they want", several("avatar", ("dream_90", "What they want first"), ("dream_year", "What they want in the long run")))))
    o.append(pair(group("move", "Why they move", several("avatar", ("force_push", "What pushes them to change"), ("force_pull", "What pulls them toward you"), ("trigger", "What makes them act now"))),
                  group("stall", "Why they stall", several("avatar", ("force_anxiety", "What worries them about switching"), ("force_habit", "What keeps them where they are"))
                        + lst(d, "avatar", "objections_spoken", "What they say when they hesitate") + lst(d, "avatar", "objections_unspoken", "What they do not say"))))
    o.append(block(d, "avatar", "negative", "Who this is not for", "fld oath") + "</section>")

    # ---- 2. positioning, before the offer: the offer is read against it
    labels = {"statement": "Positioning statement", "differentiator": "What makes you different", "alternative": "What they would do without you", "value_prop": "Value in one sentence"}
    lead_key = leading(d)
    lead, tg = val(d, "positioning", lead_key), val(d, "positioning", "tagline")
    o.append(f'<section class="part" id="positioning"><h2>Where you stand</h2><h4>{labels[lead_key]}</h4><p class="big">{E(str(lead["v"]))}</p><div class="from">{badge(lead)}</div>'
             + (f'<p class="tagl">{E(str(tg["v"]))}</p><div class="from">{badge(tg)}</div>' if tg else ""))
    rest = lambda *ks: several("positioning", *((k, l) for k, l in ks if k != lead_key))  # noqa: E731
    o.append(pair(group("", "Why you", rest(("value_prop", labels["value_prop"]), ("differentiator", labels["differentiator"]), ("advantage", "Your unfair advantage"))),
                  group("", "What they compare you to", rest(("alternative", labels["alternative"]), ("category", "What they would call it"), ("villain", "What is wrong with how your space works")))))
    fy, nfy = items(d, "positioning", "for_you", "list"), items(d, "positioning", "not_for_you", "list")
    o.append(pair(group("fit", "For you if", lines(fy) if fy else ""), group("fit no", "Not for you if", lines(nfy) if nfy else "")) + "</section>")

    # ---- 3. the offer
    oname = val(d, "offer", "name")
    o.append('<section class="part" id="offer"><h2>Your offer</h2>' + (f'<div class="who1 one"><div><div class="nm">{E(str(oname["v"]))}</div><div class="from">{badge(oname)}</div></div></div>' if oname else "")
             + f'<div style="height:28px"></div><h4>The promise</h4><p class="big">{E(str(promise["v"]))}</p><div class="from">{badge(promise)}</div><div style="height:26px"></div>' + block(d, "offer", "structure", "How it runs"))
    ph, got = items(d, "offer", "phases", "list"), items(d, "offer", "deliverables", "list")
    if ph:
        o.append('<h3>The journey</h3><div style="height:14px"></div><ol class="trk">' + "".join(f'<li>{E(str(x["v"]))}<span class="from">{badge(x)}</span></li>' for x in ph) + "</ol>")
    if got:
        o.append(f'<div class="fit"><h3>What they receive</h3>{lines(got)}</div>')
    money = [(l, x) for l, x in (("Value of everything included", val(d, "offer", "value")), ("Investment", val(d, "offer", "investment"))) if x]
    if money:
        o.append(f'<div class="figs cash" style="--k:{len(money)}">' + "".join(f'<div class="fig"><span>{E(l)}</span><b class="words">{E(str(x["v"]))}</b><span>{badge(x)}</span></div>' for l, x in money) + "</div>")
    o.append(block(d, "offer", "guarantee", "Guarantee", "fld oath") + block(d, "offer", "pitch", "The 60-second pitch", "fld pitch"))
    tail = several("offer", ("belief", "The one belief"), ("urgency", "Why now"))
    o.append((f'<div style="height:34px"></div>{tail}' if tail else "") + "</section>")

    if op:
        o.append('<section><h2>Still open</h2><p class="sub">Nothing reliable was found for these, so they were left blank instead of guessed. Add any you can in your review.</p><ul class="plain">'
                 + "".join(f"<li>{E(t)}: {E(l)}</li>" for t, l in op) + "</ul></section>")
    o.append('<section class="rev"><h2>Your review</h2><p>Mark each part, add what to change, then copy your review and paste it into the chat. Nothing goes further until you say so.</p>')
    for part, title, _f in PARTS:
        o.append(f'<fieldset data-part="{E(title)}"><legend>{E(title)}</legend><label><input type="radio" name="{part}" value="Looks right"> Looks right</label><label><input type="radio" name="{part}" value="Change this"> Change this</label>'
                 f'<textarea aria-label="What to change in {E(title)}" placeholder="What should change? Your own words are best."></textarea></fieldset>')
    o.append('<fieldset data-go="1"><legend>Go ahead?</legend><label><input type="checkbox" id="go"> Yes. Apply my changes and save this to my Studio File.</label><small>Leave this unticked if you want to see the page again after your changes.</small></fieldset>'
             '<button class="btn" id="copy" type="button">Copy my review</button><button class="btn noprint" id="print" type="button">Print or save as PDF</button><div id="out" aria-live="polite" hidden></div></section>')
    o.append(footer("This page is a draft for your review and lives on your computer. It describes your business as it was found and drafted. It does not promise results.") + "</main>")
    return page(f"Your foundation · {biz}", "".join(o), "en", SCRIPT_REVIEW, PAGE_CSS)


def text(d):
    c = counts(d)
    out = [f"# Your foundation: {d['business']}", "",
           f"{c['confirmed']} lines confirmed by you, {c['files']} from your files and pages, {c['drafted'] + c['reviewed']} drafted for you"
           + (f" ({c['reviewed']} of them approved by you)" if c["reviewed"] else "") + f", {len(open_fields(d))} left blank instead of guessed.",
           "Tags: [you] your own word · [files] found in your documents or pages · [draft] written for you, check it hardest · [draft, approved] a draft you said is right.", ""]
    tag = {"confirmed": "[you]", "files": "[files]", "drafted": "[draft]", "reviewed": "[draft, approved]"}

    def t(x):
        return tag[x["basis"]] + (f" ({x['source']})" if x.get("source") else "")
    for part, title, fields in PARTS:
        out += [f"## {title}", ""]
        for key, label, kind in fields:
            xs = items(d, part, key, kind)
            if not xs:
                continue
            if kind == "text":
                out.append(f"- **{label}:** {xs[0]['v']} {t(xs[0])}")
            else:
                out.append(f"- **{label}:**")
                for x in xs:
                    q = f"“{x['v']}”" if kind == "quotes" else str(x["v"])
                    out.append(f"  - {q} {t(x)}")
        out.append("")
    op = open_fields(d)
    if op:
        out += ["## Still open", "", "Left blank instead of guessed: " + "; ".join(f"{t}: {l}" for t, l in op) + ".", ""]
    out += ["## Your review", "", "For each of the three parts, tell me: looks right, or what to change. Then tell me whether to go ahead. Nothing goes further until you say so."]
    return "\n".join(out)


def main():
    a = sys.argv[1:]
    opt = {}
    for flag in ("--business-file", "--ledger"):
        if flag in a:
            k = a.index(flag)
            if k + 1 >= len(a):
                sys.exit(__doc__)
            opt[flag] = a[k + 1]
            del a[k:k + 2]
    bf = opt.get("--business-file")
    if len(a) < 2 or a[0] not in ("check", "build", "text") or (a[0] == "build" and len(a) != 3):
        sys.exit(__doc__)
    d = load(a[1])
    led = opt.get("--ledger")
    if not led and len(a) > 1 and (Path(a[1]).resolve().parent.parent / "discovery" / "ledger.json").is_file():
        led = str(Path(a[1]).resolve().parent.parent / "discovery" / "ledger.json")
    retired = list(dict.fromkeys(list(retired_lines(bf) if bf else ()) + run_retired(a[1])))
    probs = problems(d, retired, old_sources(led) if led else (), core_result(bf) if bf else "")
    if a[0] == "check" or probs:
        for p in probs:
            print("FIX  " + p)
        if a[0] == "check":
            c = counts(d)
            print(f"{c['confirmed']} confirmed, {c['files']} from files, {c['drafted']} drafted, {c['reviewed']} approved drafts, {len(open_fields(d))} still open. {len(probs)} to fix.")
        sys.exit(1 if probs else 0)
    if a[0] == "text":
        print(text(d))
        return
    out = Path(a[2])
    if out.suffix.lower() != ".html":
        sys.exit("The output file must end in .html")
    out.write_text(build(d), encoding="utf-8")
    print(f"Wrote {out}. Open it in a browser.")


if __name__ == "__main__":
    main()
