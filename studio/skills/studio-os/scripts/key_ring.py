#!/usr/bin/env python3
"""AI Momentum Studio Key Ring: the builder's API keys, saved once on their own computer and never typed into the chat.

  key_ring.py add PROVIDER [--folder .] [--replace]   open a page in the builder's browser where they paste the key, then wait
  key_ring.py wait                                     wait again (the page is still open)
  key_ring.py list [--folder .]                        what is on the key ring: names, dates, last four characters. Never a key
  key_ring.py link PROVIDER... [--folder .]            write keys already on the ring into this folder's .env
  key_ring.py check [PROVIDER...]                      ask each provider again whether its key still works
  key_ring.py remove PROVIDER --yes [--folder .]       take a key off the ring (and out of this folder's .env)
  key_ring.py catalog                                  the providers it knows: what each is for and where the key comes from
  key_ring.py connect gohighlevel [--to claude|codex|both] [--folder .]
                                                       give Claude Code or Codex the provider's own live tools (its MCP server),
                                                       using the key on the ring. `disconnect` takes them away again
  key_ring.py stop                                     close the page

How it works. There is one key ring per computer: a private file in the builder's home folder (~/.aimomentum-studio/keys.json).
`add` opens a page served from this computer to this computer only (127.0.0.1, random port, random token). The builder
pastes the key there. The page's own server checks the key with the provider, saves it on the ring, and writes it into
the .env file of the working folder, which is where the AI Momentum Studio tools look for it. The session only ever hears
"saved" or "not saved": no command here prints a key, and none takes a key as an argument.

Each waiting command prints one line of JSON and exits:
  {"event": "saved", "provider": "gohighlevel", "works": true, ...}     the key is on the ring and in the folder's .env
  {"event": "linked", ...}                                               it was already on the ring: the .env is filled
  {"event": "none"}                                                      nothing yet: run `key_ring.py wait` again
  {"event": "closed"}                                                    the page is gone and nothing was saved

Plainly: the keys are kept as ordinary text in two private files on this computer (the ring and each folder's .env).
That is as safe as the computer's own login. They are not sent to AI Momentum Studio, and the only place a key goes online is
to the provider it belongs to, to check that it works. Standard library only.
"""
import argparse, http.server, json, os, re, secrets, subprocess, sys, tempfile, threading, time, urllib.error, urllib.parse, urllib.request, webbrowser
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

DISCLOSURE = "This is my affiliate link. If you sign up through it, I earn a commission, at no extra cost to you."
PAGE_MINUTES = 30
ENV_HEADER = "# Keys added by the AI Momentum Studio Key Ring. Keep this file private: never share it or paste it anywhere."


def home_dir():
    return Path(os.environ.get("STUDIO_KEYRING_DIR") or (Path.home() / ".aimomentum-studio"))


def ring_file():
    return home_dir() / "keys.json"


def page_file():
    return home_dir() / "key-page.json"


def result_file():
    return home_dir() / "key-page-result.json"


# ---------------------------------------------------------------- checking a key with its provider
def fetch(url, headers):
    """(status, text). Status 0 means the provider could not be reached."""
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "AIMomentumStudio-keyring/1", **headers})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, r.read(4000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read(4000).decode("utf-8", "replace")
    except (urllib.error.URLError, OSError, ValueError) as e:
        return 0, str(getattr(e, "reason", e))


def api_base(env_name, default):
    return (os.environ.get(env_name) or default).rstrip("/")          # the override is for tests: it is read from the process, never from a .env


def unsure(code, who):
    if code == 0:
        return "unknown", f"{who} could not be reached just now, so the key was not checked."
    return "unknown", f"{who} answered in a way this check does not understand (HTTP {code}), so the key was not checked."


def check_gohighlevel(v):
    code, text = fetch(api_base("GHL_API_BASE", "https://services.leadconnectorhq.com") + "/locations/" + urllib.parse.quote(v["GHL_LOCATION_ID"], safe=""),
                       {"Authorization": "Bearer " + v["GHL_TOKEN"], "Version": "2021-07-28"})
    if code == 200:
        return "ok", "GoHighLevel accepted the token for this sub-account."
    low = text.lower()
    if code in (401, 403) and "scope" in low:
        return "ok", "GoHighLevel accepted the token, but the integration is missing the View Locations permission. Add it in the integration's settings; the token stays the same."
    if code == 401:
        return "rejected", "GoHighLevel did not accept this token. Copy it again from the integration (it is shown once, when the integration is made) or make a new one."
    if code in (400, 403, 404, 422):
        return "rejected", "This token does not belong to this Location ID. Take both from the same sub-account."
    return unsure(code, "GoHighLevel")


def simple_check(who, base_env, default, path, auth):
    """For providers whose API shape AI Momentum Studio has not confirmed: a clear yes or a clear no counts, anything else is 'not checked'."""
    def run(v):
        code, _text = fetch(api_base(base_env, default) + path, auth(v))
        if code == 200:
            return "ok", f"{who} accepted the key."
        if code in (401, 403):
            return "rejected", f"{who} did not accept this key. Copy it again from your account, with no spaces before or after."
        return unsure(code, who)
    return run


PROVIDERS = {
    "gohighlevel": {
        "name": "GoHighLevel",
        "used_for": "Push a finished build into your sub-account in one go, and read your funnel numbers (how many leads, calls booked and deals won).",
        "cost": "Making a key is free. It comes with the GoHighLevel sub-account you already have.",
        "steps": [
            "Open your GoHighLevel sub-account and go to Settings, then Private Integrations.",
            "Create a new integration. Name it AI Momentum Studio.",
            "Turn on these permissions: View Locations, View Custom Values, Edit Custom Values, View Contacts, View Forms, View Calendars, View Calendar Events, View Opportunities.",
            "Leave everything under Conversations off. AI Momentum Studio never sends messages for you.",
            "Create it, then copy the token. GoHighLevel shows it once.",
            "Later, if an AI Momentum Studio tool needs one more permission, it will name it. You add it to this same integration and the token stays the same.",
        ],
        "fields": [
            {"env": "GHL_TOKEN", "label": "Private integration token", "secret": True, "hint": "Starts with pit-", "prefix": "pit-",
             "also": ["GHL_API_KEY"]},                              # the Funnel Map and Decision Machine pushes read the same token under this name
            {"env": "GHL_LOCATION_ID", "label": "Location ID", "secret": False,
             "hint": "The code after /location/ in the address bar. You can paste the whole address and it will be picked out.",
             "extract": r"/location/([A-Za-z0-9]{6,40})"},
        ],
        "check": check_gohighlevel,
        # GoHighLevel's own MCP server. The handshake and tool list were checked against a real account; the headers are theirs.
        "mcp": {"name": "gohighlevel", "url": "https://services.leadconnectorhq.com/mcp/",
                "headers": lambda v: {"Authorization": "Bearer " + v["GHL_TOKEN"], "locationId": v["GHL_LOCATION_ID"]},
                "gives": "read contacts, calendars, deals and payments, and draft blog posts, emails and social posts in the builder's account",
                "caution": "What it can do is set by the permissions on the builder's integration. With Conversations left off it cannot send a message to anyone."},
    },
    "cloudflare": {
        "name": "Cloudflare",
        "used_for": "Publish pages (an offer page, an audit dossier) to your own domain without a page builder.",
        "cost": "A Cloudflare account and Cloudflare Pages have a free plan. Check their site for current limits. A domain costs extra if you do not have one.",
        "steps": [
            "Sign in to Cloudflare. Click the profile icon, then My Profile, then API Tokens.",
            "Click Create Token and choose the template named Edit Cloudflare Workers.",
            "Choose your account, and All zones from that account. Continue to summary, then Create Token.",
            "Copy the token. Cloudflare shows it once.",
            "Your Account ID is on your account's overview page, in the right-hand column.",
        ],
        "signup": {"plain": "https://www.cloudflare.com"},
        "fields": [{"env": "CLOUDFLARE_API_TOKEN", "label": "API token", "secret": True, "hint": ""},
                   {"env": "CLOUDFLARE_ACCOUNT_ID", "label": "Account ID", "secret": False, "hint": "32 letters and digits.", "extract": r"\b([0-9a-f]{32})\b"}],
        "check": simple_check("Cloudflare", "CLOUDFLARE_API_BASE", "https://api.cloudflare.com", "/client/v4/user/tokens/verify", lambda v: {"Authorization": "Bearer " + v["CLOUDFLARE_API_TOKEN"]}),
    },
    "calendly": {
        "name": "Calendly",
        "used_for": "Let Command Day read the calls booked on your Calendly for the day. Read only: it never books, moves or cancels anything.",
        "cost": "A personal access token comes with your Calendly account. Check Calendly's site if your plan does not show the option.",
        "steps": [
            "Sign in to Calendly.",
            "Open Integrations, then API and webhooks.",
            "Under Personal access tokens, create a new token. Name it AI Momentum Studio.",
            "Copy the token. Calendly shows it once.",
        ],
        "signup": {"plain": "https://calendly.com"},
        "fields": [{"env": "CALENDLY_TOKEN", "label": "Personal access token", "secret": True, "hint": ""}],
        "check": simple_check("Calendly", "CALENDLY_API_BASE", "https://api.calendly.com", "/users/me", lambda v: {"Authorization": "Bearer " + v["CALENDLY_TOKEN"]}),
    },
    "kie": {
        "name": "Kie.ai",
        "used_for": "Make images and short video clips for your ads, videos and website.",
        "cost": "Pay as you go, with no subscription. Check the current prices on their site before you add credit.",
        "steps": ["Sign in to your Kie.ai account.", "Create an API key in your account settings.", "Copy it and paste it on this page."],
        "signup": {"affiliate": "https://kie.ai?ref=62126a8991d5546179db893d9bc15a7c", "plain": "https://kie.ai"},
        "fields": [{"env": "KIE_API_KEY", "label": "API key", "secret": True, "hint": ""}],
        "check": simple_check("Kie.ai", "KIE_API_BASE", "https://api.kie.ai", "/api/v1/chat/credit", lambda v: {"Authorization": "Bearer " + v["KIE_API_KEY"]}),
    },
    "higgsfield": {
        "name": "Higgsfield",
        "used_for": "Make image plates and video scenes for the Ad Studio and the Video Director.",
        "cost": "Check the current plans and prices on their site before you sign up.",
        "steps": ["Sign in to your Higgsfield account.", "Create an API key in your account settings. It comes as two parts: a key and a secret.", "Copy both and paste them on this page."],
        "signup": {"affiliate": "https://higgsfield.ai?fpr=lanny-756d90", "plain": "https://higgsfield.ai"},
        "fields": [{"env": "HIGGSFIELD_API_KEY", "label": "API key", "secret": True, "hint": ""},
                   {"env": "HIGGSFIELD_API_SECRET", "label": "API secret", "secret": True, "hint": ""}],
        "check": None,
    },
    "heygen": {
        "name": "HeyGen",
        "used_for": "Make extra versions of a video with your own avatar twin, once you have agreed to one.",
        "cost": "Check the current plans and prices on their site before you sign up.",
        "steps": ["Sign in to your HeyGen account.", "Create an API key in your account settings.", "Copy it and paste it on this page."],
        "signup": {"plain": "https://heygen.com"},
        "fields": [{"env": "HEYGEN_API_KEY", "label": "API key", "secret": True, "hint": ""}],
        "check": simple_check("HeyGen", "HEYGEN_API_BASE", "https://api.heygen.com", "/v2/user/remaining_quota", lambda v: {"X-Api-Key": v["HEYGEN_API_KEY"]}),
    },
    "submagic": {
        "name": "SubMagic",
        "used_for": "Add styled, word-accurate captions to a finished video.",
        "cost": "Check the current plans and prices on their site before you sign up.",
        "steps": ["Sign in to your SubMagic account.", "Create an API key in your account settings.", "Copy it and paste it on this page."],
        "signup": {"affiliate": "https://submagic.co/?via=harrison22", "plain": "https://submagic.co"},
        "fields": [{"env": "SUBMAGIC_API_KEY", "label": "API key", "secret": True, "hint": ""}],
        "check": None,
    },
}
ALIASES = {"ghl": "gohighlevel", "highlevel": "gohighlevel", "go-high-level": "gohighlevel", "kie.ai": "kie", "kieai": "kie"}


def provider(slug):
    s = ALIASES.get(str(slug).lower().strip(), str(slug).lower().strip())
    if s not in PROVIDERS:
        sys.exit(f"The Key Ring does not know '{slug}'. It knows: {', '.join(sorted(PROVIDERS))}. For any other key, the builder adds a line to .env themselves.")
    return s


def run_check(slug, values):
    fn = PROVIDERS[slug]["check"]
    if not fn:
        return "unknown", f"AI Momentum Studio has no safe way to check a {PROVIDERS[slug]['name']} key ahead of time. The first real use will show whether it works."
    try:
        state, detail = fn(values)
    except Exception as e:                                           # a check must never lose the builder's key
        state, detail = "unknown", f"The check itself failed ({type(e).__name__}), so the key was not checked."
    for v in values.values():                                        # belt and braces: a provider's own words never carry the key out
        if v and len(v) >= 6:
            detail = detail.replace(v, "***")
    return state, detail


# ---------------------------------------------------------------- the ring and the folder's .env
def private_write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-keyring-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def load_ring():
    try:
        ring = json.loads(ring_file().read_text(encoding="utf-8"))
        if isinstance(ring, dict) and isinstance(ring.get("keys"), dict):
            return ring
    except FileNotFoundError:
        pass
    except (OSError, ValueError):
        sys.exit(f"The key ring file cannot be read ({ring_file()}). It was not changed. The builder can rename it out of the way and add their keys again.")
    return {"version": 1, "keys": {}}


def save_ring(ring):
    d = home_dir()
    d.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(d, 0o700)
    except OSError:
        pass
    private_write(ring_file(), json.dumps(ring, indent=1) + "\n")


def clean_values(slug, raw):
    """({ENV: value}, None) or (None, what is wrong). The message never repeats what was typed."""
    out = {}
    for f in PROVIDERS[slug]["fields"]:
        v = str((raw or {}).get(f["env"]) or "").strip().strip("'\"").strip()
        if f.get("extract"):
            m = re.search(f["extract"], v)
            if m:
                v = m.group(1)
        if not v:
            return None, f"{f['label']} is empty."
        if len(v) > 600 or re.search(r"\s", v) or not v.isprintable():
            return None, f"{f['label']} should be one unbroken piece of text, with no spaces or line breaks. Copy it again."
        if f.get("prefix") and not v.startswith(f["prefix"]):
            return None, f"{f['label']} should start with {f['prefix']}. Check you copied the right thing."
        out[f["env"]] = v
    return out, None


def env_line(name, value):
    return f"{name}={value}" if re.fullmatch(r"[A-Za-z0-9_\-./:+=@~]+", value) else name + '="' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def ignored(folder):
    """Make sure git will not pick the .env up. Returns True if .gitignore was changed. Touches nothing outside a git project."""
    folder = Path(folder)
    gi = folder / ".gitignore"
    in_git = any((p / ".git").exists() for p in [folder, *list(folder.parents)[:6]])
    if not gi.is_file() and not in_git:
        return False
    lines = gi.read_text(encoding="utf-8", errors="replace").splitlines() if gi.is_file() else []
    if any(ln.strip() in (".env", "/.env", "*.env", ".env*", ".env.*", "**/.env") for ln in lines):
        return False
    gi.write_text("\n".join(lines + [".env"]) + "\n", encoding="utf-8")
    return True


def write_env(folder, values, remove=()):
    """Set NAME=value lines in folder/.env, keeping every other line as it is. Returns whether .gitignore was changed."""
    folder = Path(folder)
    if not folder.is_dir():
        raise OSError(f"the folder does not exist: {folder}")
    env = folder / ".env"
    lines = env.read_text(encoding="utf-8", errors="replace").splitlines() if env.is_file() else []
    todo, kept = dict(values), []
    for ln in lines:
        m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=", ln)
        name = m.group(1) if m and not ln.lstrip().startswith("#") else None
        if name in remove:
            continue
        if name in values:
            if name in todo:
                kept.append(env_line(name, todo.pop(name)))
            continue                                                 # a second line for the same name would shadow the new one
        kept.append(ln)
    if todo:
        if ENV_HEADER not in kept:
            if kept and kept[-1].strip():
                kept.append("")
            kept.append(ENV_HEADER)
        kept += [env_line(k, v) for k, v in todo.items()]
    if not kept and not env.is_file():
        return False
    private_write(env, "\n".join(kept) + "\n")
    return ignored(folder) if values else False


def env_names(folder):
    try:
        text = (Path(folder) / ".env").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return set()
    return {m.group(1) for m in re.finditer(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*\S", text, re.M)}


def mask(value, secret):
    if not secret:
        return value
    return "ends in " + value[-4:] if len(value) >= 12 else "saved"


def store(slug, values, state, detail, folder):
    """Put a key on the ring and into the folder's .env. Returns the event the session hears (no key in it)."""
    ring = load_ring()
    today = date.today().isoformat()
    ring["keys"][slug] = {"values": values, "saved": today, "checked": today if state != "unknown" else None,
                          "works": {"ok": True, "rejected": False}.get(state), "detail": detail}
    save_ring(ring)
    ev = {"event": "saved", "provider": slug, "works": ring["keys"][slug]["works"], "detail": detail, "names": sorted(values)}
    return fill(ev, folder, values)


def env_lines(slug, values):
    """The lines a folder's .env gets: each value under its own name and under any second name an older tool reads."""
    out = dict(values)
    for f in PROVIDERS[slug]["fields"]:
        for other in f.get("also", ()):
            if f["env"] in values:
                out[other] = values[f["env"]]
    return out


def fill(ev, folder, values):
    try:
        ev["gitignore_updated"] = write_env(folder, env_lines(ev["provider"], values))
        ev["env_file"] = str(Path(folder) / ".env")
    except OSError as e:
        ev["env_file"] = None
        ev["env_problem"] = f"The key is on the key ring, but the .env file in the working folder could not be written ({e}). Run: key_ring.py link {ev['provider']} --folder FOLDER"
    return ev


# ---------------------------------------------------------------- the page
KEY_CSS = """
.route{display:grid;grid-template-columns:minmax(0,1fr) minmax(40px,.45fr) minmax(0,1.25fr) minmax(40px,.45fr) minmax(0,1fr);align-items:center;margin:42px 0 6px}.nd{border:1.5px solid color-mix(in srgb,var(--h) 70%,transparent);border-radius:20px;padding:20px 22px;background:linear-gradient(150deg,color-mix(in srgb,var(--h) 20%,transparent),transparent 75%),var(--field);font-size:15.5px;line-height:1.4;color:var(--ink2);overflow-wrap:break-word;align-self:stretch}.nd b{display:block;font:680 clamp(19px,2.1vw,24px)/1.18 var(--fh);letter-spacing:-.022em;color:var(--ink);margin-bottom:3px}.nd.home{box-shadow:0 0 80px -12px color-mix(in srgb,var(--cyan) 65%,transparent)}
.wire{height:4px;background:linear-gradient(90deg,var(--c2),var(--cyan));position:relative}.wire.on{background:linear-gradient(90deg,var(--cyan),var(--mint))}.wire:after{content:"";position:absolute;right:-1px;top:50%;width:11px;height:11px;border:solid var(--cyan);border-width:4px 4px 0 0;transform:translateY(-50%) rotate(45deg)}.wire.on:after{border-color:var(--mint)}
.never{display:flex;flex-wrap:wrap;gap:8px 30px;margin:20px 0 0;padding:0 0 26px;color:var(--ink2);font-size:16px}.never span{padding-left:30px;position:relative}.never span:before,.never span:after{content:"";position:absolute;left:2px;top:11px;width:17px;height:3px;border-radius:9px;background:var(--red);transform:rotate(45deg)}.never span:after{transform:rotate(-45deg)}
.kf{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 44px;margin:0;padding:20px 0 34px;border-top:1px solid var(--line)}.kf dt{color:var(--mute);font-size:15px}.kf dd{margin:3px 0 0;font-size:18px;line-height:1.45;color:var(--ink);overflow-wrap:break-word}
.work{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.05fr);gap:0 clamp(28px,5vw,64px);align-items:start}.steps{list-style:none;margin:0 0 18px;padding:0;counter-reset:s}.steps li{counter-increment:s;padding:14px 0 14px 52px;border-top:1px solid var(--line);position:relative;font-size:17.5px;line-height:1.45;overflow-wrap:break-word}.steps li:before{content:counter(s);position:absolute;left:0;top:9px;font:700 30px/1.2 var(--fh);color:var(--cyan)}
.paste{border-radius:var(--r);margin-top:clamp(38px,5vw,60px);padding:clamp(22px,3vw,36px);border:1px solid color-mix(in srgb,var(--cyan) 38%,transparent);background:radial-gradient(90% 120% at 100% 0%,color-mix(in srgb,var(--cyan) 22%,transparent),transparent 62%),var(--bg2)}.paste h2{margin:0 0 4px}.paste label{display:block;font-weight:600;margin:20px 0 7px}.inrow{display:flex;gap:10px}.inrow input{flex:1;min-width:0;font:400 19px/1.3 var(--fb);min-height:56px;padding:0 18px;border:1.5px solid color-mix(in srgb,var(--cyan) 45%,transparent);border-radius:16px;background:var(--field);color:var(--ink)}.inrow .btn{border-radius:16px;min-width:76px}.paste .note{margin:8px 0 0}
#save{width:100%;min-height:58px;margin-top:26px;font-size:19px;background:var(--cyan);color:var(--onfill);border-color:transparent}#save[disabled]{background:color-mix(in srgb,var(--cyan) 40%,var(--bg2));color:var(--ink);cursor:default}#msg{font:600 19px/1.42 var(--fb);margin-top:22px;padding:18px 20px;border-radius:16px;background:var(--field);border:1.5px solid var(--line);overflow-wrap:break-word}#msg.ok{border-color:var(--mint);color:var(--mint)}#msg.bad{border-color:var(--red);color:var(--red)}form[hidden]+#msg{font-size:23px;margin-top:14px}#anyway{margin-top:14px}
@media screen and (max-width:760px){.kf{grid-template-columns:minmax(0,1fr)}.route{grid-template-columns:minmax(0,1fr);justify-items:stretch;margin-top:28px}.wire{width:4px;height:26px;justify-self:center;background:linear-gradient(var(--c2),var(--cyan))}.wire.on{background:linear-gradient(var(--cyan),var(--mint))}.wire:after{right:auto;left:50%;top:auto;bottom:0;transform:translateX(-50%) rotate(135deg)}.work{grid-template-columns:minmax(0,1fr)}.paste{order:2}}
@media print{.paste{display:none}}
"""
KEY_JS = r"""
const P = __DATA__, T = new URLSearchParams(location.search).get("t");
const $ = (t, a = {}, ...kids) => { const e = document.createElement(t); for (const k in a) k === "text" ? e.textContent = a[k] : e.setAttribute(k, a[k]); kids.forEach(k => e.append(k)); return e; };
const app = document.getElementById("app");
if (P.signup) {
  const p = $("p", {class: "note"});
  if (P.signup.affiliate) p.append("No account yet? ", $("a", {href: P.signup.affiliate, target: "_blank", rel: "noopener noreferrer", text: "Sign up for " + P.name}), ". " + P.disclosure + " Or go straight to ", $("a", {href: P.signup.plain, target: "_blank", rel: "noopener noreferrer", text: P.signup.plain.replace("https://", "")}), ".");
  else p.append("No account yet? Sign up at ", $("a", {href: P.signup.plain, target: "_blank", rel: "noopener noreferrer", text: P.signup.plain.replace("https://", "")}), ".");
  app.append(p);
}
const ol = $("ol", {class: "steps"}); P.steps.forEach(s => ol.append($("li", {text: s}))); app.prepend($("h2", {text: "Where the key comes from"}), ol);
const fields = document.getElementById("fields");
P.fields.forEach(f => {
  const inp = $("input", {id: f.env, name: f.env, type: f.secret ? "password" : "text", autocomplete: "off", autocapitalize: "off", spellcheck: "false", required: ""});
  const row = $("div", {class: "inrow"}, inp);
  if (f.secret) { const b = $("button", {type: "button", class: "btn", text: "Show", "aria-label": "Show or hide " + f.label}); b.onclick = () => { inp.type = inp.type === "password" ? "text" : "password"; b.textContent = inp.type === "password" ? "Show" : "Hide"; }; row.append(b); }
  fields.append($("label", {for: f.env, text: f.label}), row);
  if (f.hint) fields.append($("p", {class: "note", text: f.hint}));
});
const msg = document.getElementById("msg"), save = document.getElementById("save"), anyway = document.getElementById("anyway"), form = document.getElementById("f");
function say(text, cls) { msg.hidden = false; msg.className = cls || ""; msg.textContent = text; }
async function send(force) {
  const values = {}; P.fields.forEach(f => values[f.env] = document.getElementById(f.env).value);
  save.disabled = true; anyway.hidden = true; say("Checking the key with " + P.name + "...");
  let r;
  try { r = await (await fetch("/save?t=" + encodeURIComponent(T), {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({values, anyway: !!force})})).json(); }
  catch (e) { save.disabled = false; return say("This page lost its connection to the Key Ring. Go back to your chat and ask to add the key again.", "bad"); }
  if (r.saved) {
    P.fields.forEach(f => document.getElementById(f.env).value = ""); form.hidden = true;
    say((r.works === true ? "Saved and working. " : r.works === false ? "Saved, although the check did not pass. " : "Saved. ") + r.detail + " You can close this tab and go back to your chat.", r.works === false ? "bad" : "ok");
  } else { save.disabled = false; say("Not saved. " + r.reason, "bad"); anyway.hidden = !r.can_force; }
}
form.addEventListener("submit", e => { e.preventDefault(); send(false); });
anyway.addEventListener("click", () => send(true));
"""


def page_html(slug):
    p = PROVIDERS[slug]
    have = load_ring()["keys"].get(slug)
    secret = next((f["env"] for f in p["fields"] if f["secret"]), None)
    data = {"name": p["name"], "steps": p["steps"], "signup": p.get("signup"), "disclosure": DISCLOSURE,
            "fields": [{"env": f["env"], "label": f["label"], "secret": f["secret"], "hint": f["hint"]} for f in p["fields"]]}
    saved = mask(have["values"].get(secret, ""), True) if have and secret else None                # its ending only, never the key
    node = lambda hue, cls, head, text: f'<div class="nd {cls}" style="--h:var({hue})"><b>{E(head)}</b>{E(text)}</div>'  # noqa: E731
    route = ('<div class="route">' + node("--c2", "", "You paste it", "The key is hidden as you type.") + '<div class="wire"></div>'
             + node("--cyan", "home", "This computer keeps it", "A private file here, and the .env file of the folder you are working in.") + '<div class="wire on"></div>'
             + node("--mint", "", p["name"], "Only to check that it works.") + '</div><p class="never"><span>Never in the chat</span><span>Never sent to AI Momentum Studio</span></p>')
    body = (hero("AI Momentum Studio Key Ring", "", "This page is on your own computer", f"Add your {p['name']} key.", "Nothing you type here goes into the chat." + (f" A {p['name']} key is already saved on this computer ({saved}). Saving a new one replaces it." if saved else ""), "calm",
                 picture=route, after=f'<dl class="kf"><div><dt>What it is for</dt><dd>{E(p["used_for"])}</dd></div><div><dt>What it costs</dt><dd>{E(p["cost"])}</dd></div></dl>')
            + '<main class="in"><div class="work"><div id="app"></div><section class="paste"><h2>Paste it here</h2><form id="f" autocomplete="off"><div id="fields"></div><button class="btn" id="save" type="submit">Check and save</button></form>'
            '<div id="msg" role="status" aria-live="polite" hidden></div><button class="btn" id="anyway" type="button" hidden>Save it anyway</button>'
            + f'</section></div><p class="note" style="margin-top:40px">Your key is saved in a private file on this computer and in the .env file of the folder you are working in. It is not sent to AI Momentum Studio. It goes to {E(p["name"])} only, to check that it works.</p>' + footer() + "</main>")
    return page("AI Momentum Studio Key Ring", body, "en", KEY_JS.replace("__DATA__", json.dumps(data).replace("</", "<\\/")), KEY_CSS)


def handler(slug, folder, token, done):
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="application/json"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; form-action 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def _ok(self):
            """Only this computer, only with the token, only when the page itself is asking."""
            host = (self.headers.get("Host") or "").split(":")[0]
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            port = self.server.server_address[1]
            return (host in ("127.0.0.1", "localhost") and secrets.compare_digest((q.get("t") or [""])[0], token)
                    and self.headers.get("Origin") in (None, f"http://127.0.0.1:{port}", f"http://localhost:{port}"))

        def do_GET(self):
            route = urllib.parse.urlsplit(self.path).path
            if not self._ok():
                return self._send(403, b'{"error":"not allowed"}')
            if route == "/":
                return self._send(200, page_html(slug).encode("utf-8"), "text/html; charset=utf-8")
            if route == "/alive":
                return self._send(200, json.dumps({"provider": slug}).encode())
            self._send(404, b'{"error":"not found"}')

        def do_POST(self):
            route = urllib.parse.urlsplit(self.path).path
            try:
                n = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(n) or b"{}") if 0 <= n <= 20_000 else None
            except ValueError:
                body = None
            if not self._ok() or not isinstance(body, dict):
                return self._send(403, b'{"error":"not allowed"}')
            if route == "/stop":
                done.set()
                return self._send(200, b'{"ok":true}')
            if route != "/save":
                return self._send(404, b'{"error":"not found"}')
            values, wrong = clean_values(slug, body.get("values"))
            if wrong:
                return self._send(200, json.dumps({"saved": False, "reason": wrong, "can_force": False}).encode())
            state, detail = run_check(slug, values)
            if state == "rejected" and not body.get("anyway"):
                return self._send(200, json.dumps({"saved": False, "reason": detail, "can_force": True}).encode())
            try:
                ev = store(slug, values, state, detail, folder)
            except (OSError, SystemExit) as e:
                return self._send(200, json.dumps({"saved": False, "reason": f"The key ring file could not be written ({e}).", "can_force": False}).encode())
            private_write(result_file(), json.dumps(ev))
            self._send(200, json.dumps({"saved": True, "works": ev["works"], "detail": detail + (" " + ev["env_problem"] if ev.get("env_problem") else "")}).encode())
            done.set()
    return H


def serve(slug, folder):
    token, done = secrets.token_urlsafe(24), threading.Event()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler(slug, folder, token, done))
    home_dir().mkdir(parents=True, exist_ok=True)
    private_write(page_file(), json.dumps({"port": srv.server_address[1], "token": token, "pid": os.getpid(), "provider": slug}))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    done.wait(PAGE_MINUTES * 60)
    time.sleep(1.5)                                                  # let the page receive its answer
    srv.shutdown()
    try:
        if json.loads(page_file().read_text(encoding="utf-8")).get("token") == token:
            page_file().unlink()
    except (OSError, ValueError):
        pass


# ---------------------------------------------------------------- what the session runs
def running():
    try:
        s = json.loads(page_file().read_text(encoding="utf-8"))
        urllib.request.urlopen(f"http://127.0.0.1:{s['port']}/alive?t={s['token']}", timeout=3).read()
        return s
    except (OSError, ValueError, KeyError, urllib.error.URLError):
        return None


def stop():
    s = running()
    if not s:
        return False
    try:
        urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{s['port']}/stop?t={s['token']}", data=b"{}", headers={"Content-Type": "application/json"}), timeout=5).read()
    except (OSError, urllib.error.URLError):
        pass
    for _ in range(40):
        if not running():
            break
        time.sleep(0.1)
    return True


def start(slug, folder):
    stop()
    try:
        result_file().unlink()
    except OSError:
        pass
    cmd = [sys.executable, str(Path(__file__).resolve()), "serve", slug, "--folder", str(folder)]
    kw = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if os.name == "nt":
        kw["creationflags"] = 0x00000008 | 0x00000200                # detached, in its own group: it outlives this command
    else:
        kw["start_new_session"] = True
    subprocess.Popen(cmd, **kw)
    for _ in range(60):
        time.sleep(0.1)
        s = running()
        if s:
            return s
    sys.exit("The Key Ring page did not start. The builder can add the key by hand instead: one line per key in the .env file of the working folder. Never ask them to paste it in the chat.")


def wait(timeout):
    end = time.time() + max(1, min(110, timeout))
    while True:
        try:
            ev = json.loads(result_file().read_text(encoding="utf-8"))
            result_file().unlink()
            return print(json.dumps(ev))
        except (OSError, ValueError):
            pass
        if not running():
            return print(json.dumps({"event": "closed", "note": "The Key Ring page is not open and nothing was saved. Run `key_ring.py add PROVIDER` to open it again."}))
        if time.time() >= end:
            return print(json.dumps({"event": "none", "note": "Nothing saved yet. The builder may still be getting the key: run `key_ring.py wait` again."}))
        time.sleep(0.4)


# ---------------------------------------------------------------- the provider's own tools, for Claude Code and Codex
def codex_config():
    return Path(os.environ.get("CODEX_HOME") or (Path.home() / ".codex")) / "config.toml"


def codex_block(name):
    return f"# >>> AI Momentum Studio Key Ring: {name} (managed; use key_ring.py disconnect to remove)", f"# <<< AI Momentum Studio Key Ring: {name}"


def codex_strip(text, name):
    start, end = codex_block(name)
    return re.sub(r"\n*" + re.escape(start) + r".*?" + re.escape(end) + r"\n?", "\n", text, flags=re.S)


def connect_codex(m, headers, remove=False):
    """Codex reads MCP servers from its own config file. Ours sits between two marker lines so it can be replaced or removed cleanly."""
    cfg = codex_config()
    text = cfg.read_text(encoding="utf-8", errors="replace") if cfg.is_file() else ""
    had = codex_block(m["name"])[0] in text
    text = codex_strip(text, m["name"])
    if re.search(r"^\s*\[mcp_servers\." + re.escape(m["name"]) + r"\]", text, re.M):
        return {"client": "codex", "ok": False, "detail": f"Codex already has a server named {m['name']} that the Key Ring did not add. It was left alone; remove it from {cfg} first."}
    if remove:
        if had:
            private_write(cfg, text.strip("\n") + "\n")
        return {"client": "codex", "ok": True, "detail": "Removed from Codex." if had else "Codex did not have it."}
    q = lambda x: '"' + x.replace("\\", "\\\\").replace('"', '\\"') + '"'
    start, end = codex_block(m["name"])
    block = [start, f"[mcp_servers.{m['name']}]", "url = " + q(m["url"]),
             "http_headers = { " + ", ".join(f"{q(k)} = {q(v)}" for k, v in headers.items()) + " }", end]
    private_write(cfg, (text.strip("\n") + "\n\n" if text.strip() else "") + "\n".join(block) + "\n")
    return {"client": "codex", "ok": True, "config": str(cfg), "detail": "Added to Codex for this computer. Start a new Codex session to see the tools. "
            "This route has not been confirmed in Codex itself: if the tools do not appear, say so."}


def connect_claude(m, headers, folder, remove=False):
    """Claude Code keeps it for this folder only (its 'local' scope: stored in the builder's own settings, never in the project)."""
    import shutil
    exe = shutil.which("claude")
    if not exe:
        return {"client": "claude", "ok": False, "detail": "The claude command was not found on this computer, so Claude Code was not changed."}
    run = lambda *a: subprocess.run([exe, "mcp", *a], cwd=str(folder), capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    try:
        gone = run("remove", m["name"], "--scope", "local")
        if remove:
            return {"client": "claude", "ok": True, "detail": "Removed from Claude Code for this folder." if gone.returncode == 0 else "Claude Code did not have it for this folder."}
        args = ["add", "--transport", "http", "--scope", "local", m["name"], m["url"]]
        for k, v in headers.items():
            args += ["--header", f"{k}: {v}"]
        r = run(*args)
    except (OSError, subprocess.SubprocessError) as e:
        return {"client": "claude", "ok": False, "detail": f"Claude Code could not be changed ({type(e).__name__})."}
    if r.returncode != 0:
        msg = (r.stderr or r.stdout).strip()[:300]
        for v in headers.values():
            msg = msg.replace(v, "***")
        return {"client": "claude", "ok": False, "detail": "Claude Code refused: " + msg}
    return {"client": "claude", "ok": True, "detail": "Added to Claude Code for this folder. Start a new Claude Code session here to see the tools."}


def connect(slug, to, folder, remove=False):
    m = PROVIDERS[slug].get("mcp")
    if not m:
        sys.exit(f"{PROVIDERS[slug]['name']} has no live tools the Key Ring can connect. Only these do: " + ", ".join(s for s, p in sorted(PROVIDERS.items()) if p.get("mcp")))
    headers = {}
    if not remove:
        k = load_ring()["keys"].get(slug)
        if not k:
            return print(json.dumps({"event": "missing", "provider": slug, "note": f"Not on the key ring yet. Run: key_ring.py add {slug}"}))
        headers = m["headers"](k["values"])
    out = []
    if to in ("claude", "both"):
        out.append(connect_claude(m, headers, folder, remove))
    if to in ("codex", "both"):
        out.append(connect_codex(m, headers, remove))
    print(json.dumps({"event": "disconnected" if remove else "connected", "provider": slug, "server": m["name"], "results": out,
                      **({} if remove else {"gives": m["gives"], "caution": m["caution"],
                                            "note": "The key now also sits in that tool's own settings file on this computer. If the key is changed later, run connect again."})}, indent=1))


def listing(folder):
    ring, here = load_ring(), env_names(folder)
    out = []
    for slug, k in sorted(ring["keys"].items()):
        p = PROVIDERS.get(slug)
        if not p:
            continue
        out.append({"provider": slug, "name": p["name"], "saved": k.get("saved"), "last_checked": k.get("checked"), "works": k.get("works"),
                    "keys": {f["env"]: mask(k["values"].get(f["env"], ""), f["secret"]) for f in p["fields"]},
                    "in_this_folder": all(f["env"] in here for f in p["fields"])})
    return {"key_ring": str(ring_file()), "folder": str(Path(folder).resolve()), "saved": out,
            "not_added_yet": [s for s in sorted(PROVIDERS) if s not in ring["keys"]],
            "note": "Show the builder the names, dates and endings only. `works` null means the key has not been checked."}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("add", "wait", "list", "link", "check", "remove", "catalog", "stop", "serve", "connect", "disconnect"):
        p = sub.add_parser(name)
        if name in ("add", "remove", "serve", "connect", "disconnect"):
            p.add_argument("provider")
        if name in ("connect", "disconnect"):
            p.add_argument("--to", choices=("claude", "codex", "both"), default="both")
        if name in ("link", "check"):
            p.add_argument("providers", nargs="*" if name == "check" else "+")
        if name in ("add", "list", "link", "remove", "serve", "connect", "disconnect"):
            p.add_argument("--folder", default=".")
        if name in ("add", "wait"):
            p.add_argument("--timeout", type=int, default=100)
        if name == "add":
            p.add_argument("--replace", action="store_true", help="open the page even though a key is already saved")
            p.add_argument("--no-browser", action="store_true")
        if name == "remove":
            p.add_argument("--yes", action="store_true")
    a = ap.parse_args()
    folder = Path(getattr(a, "folder", ".")).resolve()

    if a.cmd == "serve":
        return serve(provider(a.provider), folder)
    if a.cmd == "catalog":
        return print(json.dumps({"providers": [{"provider": s, "name": p["name"], "used_for": p["used_for"], "cost": p["cost"], "signup": p.get("signup"),
                                                "env_names": [n for f in p["fields"] for n in (f["env"], *f.get("also", ()))], "checked_on_save": bool(p["check"])} for s, p in sorted(PROVIDERS.items())],
                                 "disclosure": DISCLOSURE,
                                 "note": "When you offer an affiliate sign-up link, put the disclosure sentence right next to it, word for word, and offer the plain route too."}, indent=1))
    if a.cmd in ("connect", "disconnect"):
        return connect(provider(a.provider), a.to, folder, remove=a.cmd == "disconnect")
    if a.cmd == "list":
        return print(json.dumps(listing(folder), indent=1))
    if a.cmd == "stop":
        return print("Stopped." if stop() else "Not running.")
    if a.cmd == "wait":
        return wait(a.timeout)

    if a.cmd == "add":
        slug = provider(a.provider)
        if not folder.is_dir():
            sys.exit(f"The folder does not exist: {folder}")
        have = load_ring()["keys"].get(slug)
        if have and not a.replace:
            ev = fill({"event": "linked", "provider": slug, "works": have.get("works"), "names": sorted(have["values"]),
                       "note": "This key was already on the computer's key ring, so nothing was asked. To change the key, run add with --replace."}, folder, have["values"])
            return print(json.dumps(ev))
        s = start(slug, folder)
        url = f"http://127.0.0.1:{s['port']}/?t={s['token']}"
        opened = False
        if not a.no_browser:
            try:
                opened = bool(webbrowser.open(url))
            except Exception:
                opened = False
        print(json.dumps({"page": url, "opened": opened, "note": "If the browser did not open, give the builder this address to open on this computer. It works only here and only for the next 30 minutes."}), file=sys.stderr)
        return wait(a.timeout)

    ring = load_ring()
    if a.cmd == "link":
        out = []
        for slug in [provider(x) for x in a.providers]:
            k = ring["keys"].get(slug)
            if not k:
                out.append({"event": "missing", "provider": slug, "note": f"Not on the key ring yet. Run: key_ring.py add {slug}"})
            else:
                out.append(fill({"event": "linked", "provider": slug, "works": k.get("works"), "names": sorted(k["values"])}, folder, k["values"]))
        return print(json.dumps(out, indent=1))
    if a.cmd == "check":
        slugs = [provider(x) for x in a.providers] or sorted(s for s in ring["keys"] if s in PROVIDERS)
        out = []
        for slug in slugs:
            k = ring["keys"].get(slug)
            if not k:
                out.append({"provider": slug, "works": None, "detail": "Not on the key ring."})
                continue
            state, detail = run_check(slug, k["values"])
            if state != "unknown":
                k.update({"works": state == "ok", "checked": date.today().isoformat(), "detail": detail})
            out.append({"provider": slug, "works": {"ok": True, "rejected": False}.get(state), "detail": detail})
        save_ring(ring)
        return print(json.dumps(out, indent=1))
    if a.cmd == "remove":
        slug = provider(a.provider)
        if not a.yes:
            sys.exit(f"Removing takes the {PROVIDERS[slug]['name']} key off this computer's key ring and out of this folder's .env. It does not cancel the key at "
                     f"{PROVIDERS[slug]['name']}: the builder does that in their account. Ask the builder first, then run again with --yes.")
        names = [n for f in PROVIDERS[slug]["fields"] for n in (f["env"], *f.get("also", ()))]
        was = ring["keys"].pop(slug, None)
        save_ring(ring)
        try:
            write_env(folder, {}, remove=names)
        except OSError:
            pass
        return print(json.dumps({"event": "removed" if was else "not_there", "provider": slug, "names": names,
                                 "note": f"Other folders' .env files still hold the key until it is removed there. To make the key useless everywhere, the builder deletes it in their {PROVIDERS[slug]['name']} account."}))


if __name__ == "__main__":
    main()
