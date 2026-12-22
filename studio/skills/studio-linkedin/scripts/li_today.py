#!/usr/bin/env python3
"""Today on LinkedIn: one page of the few things to do by hand today, each with the words ready to copy.

  li_today.py check TODAY.json [--pipeline linkedin/pipeline.json] [--premium]
  li_today.py build TODAY.json OUT.html [--pipeline linkedin/pipeline.json] [--premium]

TODAY.json is written by the session from the pipeline's daily list and the prospect file:
  {"date": "2026-11-24", "items": [
     {"name": "Dana Ruiz", "url": "https://www.linkedin.com/in/danaruiz", "role": "Owner", "company": "Ruiz Dental",
      "do": "comment" | "request" | "note" | "message" | "reply" | "follow-up" | "invite",   (or "post", below)
      "why": "Posted on Nov 18 about hiring a second hygienist",        what the builder noticed, or what they last said
      "stage": "open",                                                   for message, reply and invite
      "exchanges": 2, "they_asked": false,                               for reply and invite
      "text": "the words to send"}]}                                     not for a blank request

Today's post, at most one, goes first in the list:
     {"do": "post", "name": "Today's post", "url": "https://www.linkedin.com/feed/", "text": "the post",
      "image": "renders/post-1124.png", "alt": "what the image shows", "ai_image": false,
      "based_on": "the builder's own story or view this post is built on",
      "source": {"title": "where the timely fact came from", "url": "https://..."},   required when the post carries a figure that is not the builder's own
      "own_numbers": false,                                               true when every figure in the post is the builder's own
      "first_comment": "optional: the link or a follow-up thought to add as the first comment"}

The page will not build while any line would be refused by li_prospect.py: a pitch, a link, flattery or an invented
detail in an opener; more than one question; an early invitation. It also refuses more than 20 requests or 15 messages
in a day, and anyone who asked not to be contacted (when given the pipeline file).

It sends nothing and opens nothing. The builder presses a button to open a profile, copies the words, and sends them.
One self-contained file. Standard library only.
"""
import datetime, importlib.util, json, os, re, sys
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


def _load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


lp = _load("li_prospect")
BAIT = re.compile(r"\b(comment (yes|below|\"?\w+\"? (and|to))|like if you|agree\?|thoughts\?\s*$|tag (someone|a friend)|repost if|share if you|drop a|type (yes|\w+) (below|in the comments)|follow me for)\b", re.I | re.M)
AI_TELLS = re.compile(r"\b(in today'?s (fast[- ]paced|digital|ever[- ]changing)|game[- ]changer|unlock (your|the)|delve|let'?s dive in|here'?s the thing|buckle up|harness the power|in the world of|it'?s not just)\b", re.I)
POST_MIN, POST_MAX = 400, 3000


def post_problems(it, base):
    out = []
    text = str(it.get("text", "")).strip()
    if not text:
        return ["today's post: no post text"]
    if not POST_MIN <= len(text) <= POST_MAX:
        out.append(f"today's post: {len(text)} characters. A post that carries a whole idea is {POST_MIN} to {POST_MAX} (LinkedIn's limit); most do best between 1,300 and 2,500")
    if not str(it.get("based_on", "")).strip():
        out.append("today's post: say what it is built on (\"based_on\"): the builder's own story, fact or opinion. Research supplies the hook, never the substance")
    if BAIT.search(text):
        out.append(f"today's post: engagement bait ({BAIT.search(text).group(0).strip()}). LinkedIn limits it, and it reads as begging")
    if AI_TELLS.search(text):
        out.append(f"today's post: reads as machine-written ({AI_TELLS.search(text).group(0)}). Say it the way the builder would")
    if lp.PROMISE.search(text) or lp.PRESSURE.search(text):
        m = lp.PROMISE.search(text) or lp.PRESSURE.search(text)
        out.append(f"today's post: promises a result or pushes ({m.group(0)}). Take it out")
    if len(re.findall(r"https?://|www\.", text)) > 1:
        out.append("today's post: more than one link. At most one, usually none; a link can go in the first comment")
    if len(re.findall(r"(?<!\w)#\w+", text)) > 3:
        out.append("today's post: hashtags no longer add reach. Three at most, usually none")
    src = it.get("source") if isinstance(it.get("source"), dict) else None
    if src and not (str(src.get("title", "")).strip() and re.match(r"https://\S+\.\S+", str(src.get("url", "")))):
        out.append("today's post: the source needs its title and its full https link, so the builder can check it before posting")
    if re.search(r"\d\s?%|[$€£]\s?\d|\b\d+(\.\d+)?x\b|\b\d[\d,]{3,}\b", text) and not src and not it.get("own_numbers"):
        out.append("today's post: carries a figure with no source. Give the source, or mark \"own_numbers\": true if every figure is the builder's own")
    img = str(it.get("image", "")).strip()
    if img:
        if not (base / img).is_file():
            out.append(f"today's post: the image file is not there ({img}). Render it first")
        elif Path(img).suffix.lower() not in (".png", ".jpg", ".jpeg", ".pdf"):
            out.append("today's post: the image is a png or jpg, or a pdf for a carousel")
        if not str(it.get("alt", "")).strip():
            out.append("today's post: the image needs alt text (what it shows, in a sentence)")
    return out


DO = {"post": ("Publish today's post", "Open LinkedIn, press Start a post, paste, add the image and its alt text, post. Then stay 30 minutes and answer every comment."),
      "comment": ("Comment on their post", "Open the post, paste, edit, post. Send the request in a day or two."),
      "request": ("Send a blank connection request", "Open the profile, press Connect, send without a note."),
      "note": ("Send a connection request with this note", "Open the profile, press Connect, Add a note, paste, edit, send."),
      "message": ("Send this first message", "Open the profile, press Message, paste, edit, send."),
      "reply": ("Reply to them", "Open the conversation, paste, edit, send."),
      "follow-up": ("Send this follow-up", "Open the conversation, paste, edit, send. After the second follow-up, stop."),
      "invite": ("Invite them to a call", "Open the conversation, paste, edit, send. The booking link goes in your next message, after they say yes.")}
MAX_REQUESTS, MAX_MESSAGES = 20, 15


def problems(d, pipeline=None, premium=False, base=Path(".")):
    out = []
    items = d.get("items") if isinstance(d, dict) else None
    if not isinstance(items, list) or not items:
        return ['the file must be {"date": ..., "items": [...]} with at least one thing to do']
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(d.get("date", ""))):
        out.append("date: YYYY-MM-DD")
    barred = set()
    if pipeline:
        try:
            pm = _load("li_pipeline")
            barred = {s["hash"] for s in json.loads(Path(pipeline).read_text(encoding="utf-8")).get("suppressed", [])}
        except (OSError, ValueError, KeyError) as e:
            out.append(f"cannot read the pipeline file ({e})")
            pm = None
    for i, it in enumerate(items, 1):
        if not isinstance(it, dict):
            out.append(f"item {i}: not an object")
            continue
        tag = str(it.get("name") or f"item {i}")
        do = it.get("do")
        if do not in DO:
            out.append(f"{tag}: do is one of {', '.join(DO)}")
            continue
        if do == "post":
            out += post_problems(it, base)
            continue
        url = str(it.get("url", "")).strip()
        if not re.match(r"https://([a-z]+\.)?linkedin\.com/(in|posts|feed)/\S+", url, re.I):
            out.append(f"{tag}: needs the link to open (their profile, or the post for a comment)")
        elif pipeline and barred and pm and (pm.url_hashes(url) & barred):
            out.append(f"{tag}: asked not to be contacted. Take them off the list")
        if not str(it.get("name", "")).strip():
            out.append(f"item {i}: name is missing")
        text, why = str(it.get("text", "")).strip(), str(it.get("why", "")).strip()
        if do == "request":
            if text:
                out.append(f"{tag}: a blank request has no text")
            continue
        if not text:
            out.append(f"{tag}: no words to send")
            continue
        if do == "comment":
            out += [f"{tag}: {x}" for x in lp.comment_problems(why, text)]
        elif do in ("note", "message") and it.get("stage", "open") == "open":
            out += [f"{tag}: {x}" for x in lp.opener_problems("C2" if do == "note" else "DM", text, why, premium)]
        elif do == "follow-up":
            if len(text) > lp.DM_MAX:
                out.append(f"{tag}: {len(text)} characters; keep it under {lp.DM_MAX}")
            if lp.PITCH.search(text) or lp.PRESSURE.search(text) or lp.LINK.search(text):
                out.append(f"{tag}: a follow-up adds one useful thought or lets them off the hook. No pitch, no link, no pressure")
            if re.search(r"\b(just (bumping|following up|checking in)|circling back|any thoughts)\b", text, re.I):
                out.append(f"{tag}: \"just following up\" adds nothing. Give one new thought, or let them off the hook")
        else:
            stage = "invite" if do == "invite" else it.get("stage")
            if stage not in lp.STAGES:
                out.append(f"{tag}: stage is one of {', '.join(lp.STAGES)}")
            else:
                out += [f"{tag}: {x}" for x in lp.say_problems(stage, text, int(it.get("exchanges") or 0), bool(it.get("they_asked")))]
    if sum(1 for it in items if isinstance(it, dict) and it.get("do") == "post") > 1:
        out.append("more than one post in a day. One, and make it count")
    n_req = sum(1 for it in items if isinstance(it, dict) and it.get("do") in ("request", "note"))
    n_msg = sum(1 for it in items if isinstance(it, dict) and it.get("do") in ("message", "reply", "follow-up", "invite"))
    if n_req > MAX_REQUESTS:
        out.append(f"{n_req} connection requests in one day. Keep it to {MAX_REQUESTS}; LinkedIn stops invitations for a week when you hit its limit")
    if n_msg > MAX_MESSAGES:
        out.append(f"{n_msg} messages in one sitting. Keep it to {MAX_MESSAGES}, written properly")
    if sum(1 for it in items if isinstance(it, dict) and it.get("do") == "note") > 3 and not premium:
        out.append("more than three connection notes. A free account gets only a few a month: keep notes for the best three and send the rest blank")
    return out


# Minutes each kind of thing takes (this tool's own estimate), its short name, and its color on the page.
MINUTES = {"request": 0.5, "comment": 2, "post": 4}
SHORT = {"post": ("Post", "--c1"), "comment": ("Comment", "--c5"), "request": ("Connect", "--c2"), "note": ("Connect, with a note", "--c2"),
         "message": ("Message", "--c3"), "reply": ("Reply", "--c4"), "follow-up": ("Follow up", "--c6"), "invite": ("Invite", "--c4")}
TELL = {"comment": "Commented on", "request": "Sent a request to", "note": "Sent a request to"}
COUNT = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")

CSS_DAY = """
body{overflow-wrap:anywhere}.run{display:flex;flex-wrap:wrap;gap:6px;margin:26px 0 8px;padding:0;list-style:none}.run li{flex:var(--m) 1 0;min-width:148px}
.run a{--k:var(--cyan);display:flex;flex-direction:column;justify-content:space-between;gap:26px;height:100%;min-height:142px;padding:14px 16px;border-radius:18px;text-decoration:none;color:var(--ink);background:linear-gradient(165deg,color-mix(in srgb,var(--k) 34%,transparent),color-mix(in srgb,var(--k) 8%,transparent) 70%),var(--glass);box-shadow:inset 0 3px 0 var(--k);transition:background .2s,opacity .2s}
.run a>span{display:flex;justify-content:space-between;gap:8px;font-size:15px;color:var(--ink2)}.run b{display:block;font:680 20px/1.15 var(--fh);letter-spacing:-.02em;overflow-wrap:anywhere}.run .i{display:none}
.run.many li{min-width:58px;flex-grow:1}.run.many a{min-height:64px;padding:10px 6px;gap:4px;align-items:center;justify-content:center}.run.many a>span,.run.many b{display:none}.run.many .i{display:block;font:680 18px/1 var(--fh)}
.run .now a{box-shadow:inset 0 3px 0 var(--k),0 0 0 2px var(--k),0 18px 50px -22px var(--k)}.run .did a{background:var(--glass);box-shadow:inset 0 3px 0 var(--mint);color:var(--mute)}.run .did a>span:after,.run.many .did .i:after{content:"\\2713";color:var(--mint);font-weight:700}
.bar{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}
.bar .in{display:flex;align-items:center;gap:8px 20px;min-height:58px}.bar b{white-space:nowrap;font-weight:650}.bar .left{color:var(--ink2);white-space:nowrap;font-size:15.5px}.bar .meter{flex:1;height:7px;border-radius:99px;background:var(--line);overflow:hidden}.bar i{display:block;height:100%;width:0;border-radius:99px;background:linear-gradient(90deg,var(--blue),var(--cyan));transition:width .25s}.bar a{white-space:nowrap;font-weight:600;padding:12px 0}
.job{--k:var(--cyan);padding:clamp(26px,3.4vw,42px) 0;border-bottom:1px solid var(--line);scroll-margin-top:62px;gap:16px 44px}.job.post{display:block}.job:last-of-type{border-bottom:0}
.who{display:flex;gap:14px;align-items:flex-start}.av{flex:none;width:52px;height:52px;border-radius:50%;display:grid;place-items:center;font:700 18px/1 var(--fh);color:var(--ink);background:color-mix(in srgb,var(--k) 30%,var(--bg));box-shadow:inset 0 0 0 2px var(--k)}
.job h2{margin:0;font-size:24px;line-height:1.15}.job.post h2{font-size:clamp(27px,3.4vw,38px)}.who span{display:block;color:var(--mute);font-size:15.5px;margin-top:3px}
.tick{display:inline-flex;align-items:center;gap:12px;min-height:46px;margin-top:10px;font-weight:600;cursor:pointer;color:var(--ink)}.tick input{appearance:none;-webkit-appearance:none;flex:none;width:30px;height:30px;margin:0;border:2px solid var(--mute);border-radius:10px;display:grid;place-items:center;cursor:pointer}.tick input:checked{background:var(--mint);border-color:var(--mint)}.tick input:checked:before{content:"";width:16px;height:8px;border:solid var(--bg);border-width:0 0 3px 3px;transform:translateY(-2px) rotate(-45deg)}
.act{font:680 21px/1.25 var(--fh);letter-spacing:-.015em;margin:0 0 6px}.why{color:var(--ink2);margin:0 0 14px;max-width:66ch;overflow-wrap:anywhere}.how,.then{color:var(--mute);font-size:15.5px;margin:12px 0 0;max-width:66ch;overflow-wrap:anywhere}.how b,.then b{color:var(--ink2)}.then+.then{margin-top:4px}
.job .bs{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px;align-items:center}.job .btn{display:inline-flex;align-items:center;text-decoration:none;min-height:48px;padding:0 22px;font-size:16px}.btn.go{background:var(--fill);border-color:var(--fill);color:var(--onfill)}.btn.go:hover{background:var(--hi)}.btn.go.done{background:var(--mint);border-color:var(--mint);color:var(--onfill)}
.job .tx .raw{max-width:min(100%,560px);font-size:18.5px;line-height:1.45}.job .said:empty{display:none}
.two{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:26px 44px;margin-top:20px;align-items:start}.two.solo{grid-template-columns:minmax(0,680px)}.two .po{max-width:none}.two .po .bd{font-size:17.5px;padding-bottom:26px}.two img{display:block;width:100%;height:auto;border-radius:var(--r2);border:1px solid var(--line);background:var(--glass)}
.side>div+div{margin-top:26px;padding-top:22px;border-top:1px solid var(--line)}.side h3{margin:0 0 6px}.side p{margin:0;color:var(--ink2);overflow-wrap:anywhere}.side .how{color:var(--mute);margin-top:10px}
.job.did{padding:14px 0;opacity:1}.job.did .rest,.job.did .who span,.job.did .av{display:none}.job.did .head{display:flex;gap:4px 20px;align-items:center;justify-content:space-between;flex-wrap:wrap}.job.did h2{font-size:19px;color:var(--mute);text-decoration:line-through;text-decoration-thickness:1px}.job.did .tick{margin:0;color:var(--mint)}.job.did{grid-template-columns:minmax(0,1fr)}
@media(min-width:701px){.job.post .head{display:flex;justify-content:space-between;align-items:center;gap:20px}.job.post .tick{margin:0}}
@media screen and (max-width:700px){.run{gap:5px}.run li,.run.many li{min-width:46px;flex:1 1 46px}.run a,.run.many a{min-height:56px;padding:8px 4px;align-items:center;justify-content:center;border-radius:13px}.run a>span,.run b{display:none}.run .i{display:block;font:680 17px/1 var(--fh)}.run .did .i:after{content:" \\2713";color:var(--mint)}.two{grid-template-columns:minmax(0,1fr)}.bar .in{gap:12px}.bar .left{display:none}.job .bs .btn{flex:1 1 auto;justify-content:center;padding:0 12px}.job{gap:16px}}
@media(prefers-reduced-motion:reduce){.run a,.bar i{transition:none}}
@media print{.bar,.job .bs,.job .said{display:none}.run{margin:6px 0 9px;gap:3px;flex-wrap:nowrap}.run li{min-width:.95in}.run.many li{min-width:.4in}.run.many{flex-wrap:wrap}.run a{min-height:0;padding:5px 7px;gap:3px;border-radius:7px}.run a>span{font-size:7.4pt}.run b{font-size:9pt}.job,.job.did{padding:9px 0;display:grid;grid-template-columns:1.8in minmax(0,1fr);gap:4px 14px}.job.post{display:block;break-inside:auto}.job .rest,.job.did .rest{display:block}.job h2,.job.post h2,.job.did h2{font-size:11pt;text-decoration:none;color:var(--ink)}.job.did .av,.av{display:none}.who span{font-size:8pt;margin:0}.act{font-size:9.6pt;margin:0}.why,.how,.then,.side p{font-size:8.2pt;margin:2px 0 4px;max-width:none}.tick{min-height:0;margin:2px 0;font-size:8.4pt;gap:6px}.tick input{width:11px;height:11px;border:1.2px solid #0b1020;border-radius:2px}.job .tx .raw{font-size:9pt;max-width:none}.two{margin-top:6px;gap:12px}.two .po .bd{font-size:8.6pt;padding-bottom:8px}.side img{max-height:2.4in;width:auto;max-width:100%}.side>div+div{margin-top:6px;padding-top:5px}}
"""
JS = """
{const KEY="li-today-"+document.documentElement.dataset.date,$=q=>document.querySelector(q),jobs=[...document.querySelectorAll(".job")];let did={};try{did=JSON.parse(localStorage.getItem(KEY)||"{}")||{}}catch(e){}
const paint=()=>{let n=0,left=0,next=null;for(const c of jobs){const on=!!did[c.id],r=$('[data-for="'+c.id+'"]');c.classList.toggle("did",on);c.querySelector(".tick input").checked=on;r.classList.toggle("did",on);r.classList.remove("now");if(on)n++;else{left+=+c.dataset.min;next=next||c}}
$("#count").textContent=n+" of "+jobs.length+" done";$("#left").textContent=next?"about "+Math.max(1,Math.round(left))+" min left":"that is all for today";$("#fill").style.width=100*n/jobs.length+"%";const g=$("#next");g.hidden=!next;if(next){g.href="#"+next.id;$('[data-for="'+next.id+'"]').classList.add("now")}};
for(const c of jobs)c.querySelector(".tick input").onchange=e=>{did[c.id]=e.target.checked;try{localStorage.setItem(KEY,JSON.stringify(did))}catch(x){}paint()};
$(".bar").hidden=false;paint()}
"""


def initials(name):
    return "".join(w[0] for w in re.sub(r"[^\w ]", " ", str(name)).split()[:2]).upper() or "?"


def copy_button(target, label, who="", go=False):
    return f'<button type="button" class="btn{" go" if go else ""}" data-copy="{target}"' + (f' aria-label="{E(label)}: {E(who)}"' if who else "") + f' hidden>{E(label)}</button>'


def post_card(it, i, base, out_dir):
    title, how = DO["post"]
    text, img, src = str(it["text"]).strip(), str(it.get("image", "")).strip(), it.get("source") if isinstance(it.get("source"), dict) else None
    fc, side = str(it.get("first_comment", "")).strip(), []
    if img:
        rel, deck = E(os.path.relpath((base / img).resolve(), out_dir.resolve()).replace(os.sep, "/")), img.lower().endswith(".pdf")
        side.append("<div>" + ("" if deck else f'<img src="{rel}" alt="{E(it.get("alt"))}">')
                    + f'<div class="bs"><a class="btn" href="{rel}" download>Save the {"carousel" if deck else "image"}</a>{copy_button(f"alt{i}", "Copy the alt text")}</div>'
                    + f'<p class="how"><b>Alt text</b> (paste it when LinkedIn asks): <span id="alt{i}">{E(it.get("alt"))}</span></p>'
                    + ('<p class="how">This image was made with AI. LinkedIn will label it, and that is fine: do not remove the label.</p>' if it.get("ai_image") else "") + "</div>")
    if fc:
        side.append(f'<div><h3>First comment</h3><p id="fc{i}">{E(fc)}</p><div class="bs">{copy_button(f"fc{i}", "Copy the first comment")}</div><p class="how">Add it straight after posting.</p></div>')
    side.append(f'<div><h3>Before you post</h3><p>Built on: {E(it.get("based_on"))}</p>'
                + (f'<p class="how">Timely because: {E(src.get("title"))}. <a href="{E(src.get("url"))}" target="_blank" rel="noopener noreferrer">Check the source</a> before you post.</p>' if src else "")
                + '<p class="how">This is a draft: change anything that does not sound like you.</p></div>')
    return (f'<article class="pc job post" id="c{i}" data-do="post" data-min="{MINUTES["post"]}" style="--k:var({SHORT["post"][1]})"><div class="head"><h2>Today\'s post</h2>'
            '<label class="tick"><input type="checkbox" aria-label="Done: today\'s post"> Done</label></div>'
            f'<div class="rest"><div class="two"><div><p class="act">{E(title)}</p><div class="sheet po"><div class="bd"><p class="raw" id="w{i}">{E(text)}</p></div></div>'
            f'<div class="bs">{copy_button(f"w{i}", "Copy the post", go=True)}<a class="btn" href="https://www.linkedin.com/feed/" target="_blank" rel="noopener noreferrer">Open LinkedIn</a></div><p class="said" role="status"></p>'
            f'<p class="how">{E(how)}</p><p class="then">{len(text)} characters. When it is up, tell Claude: <b>"Posted,"</b> and paste the link.</p></div><div class="side">{"".join(side)}</div></div></div></article>')


def person_card(it, i):
    title, how = DO[it["do"]]
    name, text = str(it["name"]), str(it.get("text", "")).strip()
    sub = " · ".join(x for x in (str(it.get("role", "")).strip(), str(it.get("company", "")).strip()) if x)
    said = f'<div class="sheet{"" if it["do"] == "comment" else " tx"}">' + (f'<div class="bd"><p class="raw" id="w{i}">{E(text)}</p></div>' if it["do"] == "comment" else f'<p class="raw" id="w{i}">{E(text)}</p>') + "</div>" if text else ""
    return (f'<article class="pc job" id="c{i}" data-do="{E(it["do"])}" data-min="{MINUTES.get(it["do"], 1.5)}" style="--k:var({SHORT[it["do"]][1]})"><div class="head"><div class="who"><i class="av" aria-hidden="true" style="font-style:normal">{E(initials(name))}</i>'
            f'<div><h2>{E(name)}</h2>' + (f"<span>{E(sub)}</span>" if sub else "") + f'</div></div><label class="tick"><input type="checkbox" aria-label="Done: {E(name)}"> Done</label></div>'
            f'<div class="rest"><p class="act">{E(title)}</p>' + (f'<p class="why">{E(it["why"])}</p>' if it.get("why") else "") + said
            + '<div class="bs">' + (copy_button(f"w{i}", "Copy the words", name, True) if text else "")
            + f'<a class="btn{"" if text else " go"}" href="{E(it["url"])}" target="_blank" rel="noopener noreferrer" aria-label="Open on LinkedIn: {E(name)}">Open on LinkedIn</a></div><p class="said" role="status"></p>'
            f'<p class="how">{E(how)}</p><p class="then">When it is done, tell Claude: <b>"{E(TELL.get(it["do"], "Sent to"))} {E(name)}."</b></p></div></article>')


def build(d, base=Path("."), out_dir=Path(".")):
    items = d["items"]
    cost = [MINUTES.get(it["do"], 1.5) for it in items]
    people = sum(1 for it in items if it["do"] != "post")
    who = f'{COUNT[people] if people < 10 else people} {"person" if people == 1 else "people"}' if people else ""
    head = " and ".join(x for x in ("one post" if people != len(items) else "", who) if x)
    run = "".join(f'<li data-for="c{i}" style="--m:{m:g}"><a href="#c{i}" style="--k:var({SHORT[it["do"]][1]})" aria-label="{E(SHORT[it["do"]][0])}: {E(it.get("name") or "")}"><span>{E(SHORT[it["do"]][0])}</span>'
                  f'<b>{"Your post" if it["do"] == "post" else E(it["name"])}</b><i class="i" style="font-style:normal" aria-hidden="true">{"Post" if it["do"] == "post" else E(initials(it["name"]))}</i></a></li>' for i, (it, m) in enumerate(zip(items, cost), 1))
    top = hero("LinkedIn", "Today", nice_day(d["date"]), f"{head[0].upper()}{head[1:]} today.", f"About {max(5, round(sum(cost)))} minutes. Open, copy, make it sound like you, send. You do every step yourself, which is what keeps your account safe.",
               "calm", picture=f'<ol class="run{" many" if len(items) > 7 else ""}">{run}</ol>', key="In the order to do them. Press one to go to it.")
    body = [top, '<div class="bar" hidden><div class="in"><b id="count" role="status"></b><span class="meter"><i id="fill"></i></span><span class="left" id="left"></span><a id="next" href="#c1">Go to the next one</a></div></div><main class="in">']
    body += [post_card(it, i, base, out_dir) if it["do"] == "post" else person_card(it, i) for i, it in enumerate(items, 1)]
    body.append('<section><h2>When someone replies</h2><p class="sub">Paste what they wrote to Claude and ask what to say next. If anyone says no or asks you to stop, that is final: tell Claude and they come off the list for good.</p></section>'
                + footer("This page is a file on your own computer. It sends nothing and opens nothing by itself, and nothing on it promises replies, calls or clients.") + "</main>")
    return page(f'Today on LinkedIn · {d["date"]}', "".join(body), "en", JS, CSS_DAY).replace('<html lang="en"', f'<html lang="en" data-date="{E(d["date"])}"', 1)


def nice_day(iso):
    try:
        x = datetime.date.fromisoformat(str(iso))
        return f"{x:%A}, {x:%B} {x.day}, {x.year}"
    except ValueError:
        return str(iso)


def main():
    a = sys.argv[1:]
    premium = "--premium" in a
    a = [x for x in a if x != "--premium"]
    pipeline = None
    if "--pipeline" in a:
        k = a.index("--pipeline")
        if k + 1 >= len(a):
            sys.exit(__doc__)
        pipeline = a[k + 1]
        del a[k:k + 2]
    if len(a) < 2 or a[0] not in ("check", "build") or (a[0] == "build" and len(a) != 3):
        sys.exit(__doc__)
    try:
        d = json.loads(Path(a[1]).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"Cannot read {a[1]}: {e}")
    probs = problems(d, pipeline, premium, Path(a[1]).resolve().parent)
    if a[0] == "check" or probs:
        for p in probs:
            print("FIX  " + p)
        if a[0] == "check":
            print(f"{len(d.get('items') or []) if isinstance(d, dict) else 0} things to do. {len(probs)} to fix.")
        sys.exit(1 if probs else 0)
    out = Path(a[2])
    if out.suffix.lower() != ".html":
        sys.exit("The output file must end in .html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(d, Path(a[1]).resolve().parent, out.parent), encoding="utf-8")
    print(f"Wrote {out}. Tell the builder to open it by double-clicking the file.")


if __name__ == "__main__":
    main()
