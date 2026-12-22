#!/usr/bin/env python3
"""Your business on one page: the page a builder gets at the end of their first session.

  onepage.py check LEDGER.json [--words WORDS.json] [--business-file FILE] [--lang es]
  onepage.py build LEDGER.json OUT.html [--words WORDS.json] [--business-file FILE] [--next "sentence to say next"] [--why "what that session does, in plain words"] [--lang es]

The page shows what the builder said, in their own words, from the ledger's builder and Studio File findings.
Nothing found on a page or in a file, and nothing guessed, is shown as theirs.

WORDS.json is optional: three ways to say what they do, written by the session from the builder's words only.
  {"sentence": "...", "paragraph": "...", "bio": "..."}
They are shown as drafted, never as the builder's words, and are refused if they carry a number the builder
did not give (in digits or in words), a claim about them they did not make (certified, insured, trusted, best),
a guarantee or a promise of an outcome, or a line the builder retired. A bio is refused unless
the builder has given their background or their story.

--lang es writes the page in Spanish, for a builder who speaks Spanish, and makes the check also read Spanish numbers,
claims and promises. The builder's own words are shown as they gave them, in either language.

One self-contained file. It works offline and prints cleanly. Standard library only.
"""
import html, importlib.util, json, re, sys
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
_spec = importlib.util.spec_from_file_location("discover_helper", HERE / "discover.py")
dz = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dz)

FIGURE = re.compile(r"[$€£]\s?\d[\d,.]*|\d[\d,.]*\s?(?:%|percent\b|per cent\b)|\b\d+(?:\.\d+)?x\b|\b\d[\d,]*\b", re.I)
PROMISE = re.compile(r"\b(guarantee[ds]?|money[- ]back|refund(s|ed)?|or (you|they) pay nothing|or it'?s free|or your money|risk[- ]free|pay nothing|(do not|don'?t|won'?t) pay|giv(e|es|ing) (you )?back|(fee|money|payment) (is |will be )?returned|every penny|i promise|we promise|doubl(e|ed|es|ing)(?![- ]?(check|book|click|sided))|tripl(e|ed|es|ing))\b", re.I)
NUMBER_WORD = re.compile(r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|fortnight|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundreds?|thousands?|"
                         r"millions?|dozens?|decades?|several|countless|many years)\b", re.I)
# Words that claim something about the builder. A draft may use one only if the builder used it.
CLAIM_WORD = re.compile(r"\b(certified|licen[cs]ed|insured|bonded|accredited|award[- ]?winning|awards?|trusted|best|leading|top|expert|experts|premier|number one|#1|"
                        r"renowned|proven|world[- ]class|experienced|qualified|specialists?|professional|years of experience|results)\b", re.I)
LIMITS = {"sentence": 220, "paragraph": 700, "bio": 600}
LABELS = {"sentence": ("In one sentence", "For when someone asks what you do."),
          "paragraph": ("In one paragraph", "For a flyer, a card or a note to a new client."),
          "bio": ("A short bio", "For a profile or anywhere someone asks about you.")}
HEAD = ("1.what_i_do", "1.who_i_serve", "1.core_result")
# The same checks for a draft written in Spanish (--lang es). They are added to the English ones, never in place of them.
NUMBER_WORD_ES = re.compile(r"\b(dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|quince|veinte|treinta|cuarenta|cincuenta|sesenta|setenta|ochenta|noventa|"
                            r"cien|cientos|mil|miles|millones?|docenas?|d[eé]cadas?|varios|varias|incontables|muchos a[nñ]os)\b", re.I)
CLAIM_WORD_ES = re.compile(r"\b(certificad[oa]s?|licenciad[oa]s?|asegurad[oa]s?|acreditad[oa]s?|premiad[oa]s?|premios?|confiables?|de confianza|mejor(es)?|l[ií]der(es)?|"
                           r"expert[oa]s?|especialistas?|profesional(es)?|comprobad[oa]s?|de clase mundial|n[uú]mero uno|experimentad[oa]s?|calificad[oa]s?|"
                           r"a[nñ]os de experiencia|resultados)\b", re.I)
PROMISE_ES = re.compile(r"\b(garant[ií]as?|garantizad[oa]s?|garantiz\w*|reembolso\w*|devoluci[oó]n|te devuelvo|le devolvemos|te devolvemos|sin riesgo|no pagas|"
                        r"no paga nada|te lo prometo|prometo|prometemos|duplica\w*|triplica\w*)\b", re.I)
COMMON_ES = set("""para personas persona cuando donde porque sobre todos todas cada desde hasta entre durante mientras tambien siempre nunca nuestro nuestra
nuestros nuestras ellos ellas usted ustedes trabajo trabaja trabajar negocio negocios hacer hacen tiene tienen tengo puedo puede pueden quiero quieren
necesitan necesita alguien mucho mucha muchos muchas otro otra otros otras mismo misma tiempo meses semana semanas ayudo ayuda ayudar ayudamos
cliente clientes llamar llama dueños dueñas gente""".split())
# Everything the page says, in English and in Spanish. The builder's own words are never translated.
PAGE = {
    "en": {"lang": "en", "title": "{name} on one page", "tool": "Your business on one page", "h1": "{name}, in your own words.", "own": "in your own words.",
           "cover": "This page is what you said or confirmed. Anything written for you is marked as a draft.", "unsaid": "You have not said yet.",
           "head": {"1.what_i_do": "What I do", "1.who_i_serve": "Who it is for", "1.core_result": "What they get"},
           "count": {1: "One way", 2: "Two ways", 3: "Three ways"}, "ways": "{count} to say what you do",
           "drafts": "Written only from what you told me. They are drafts: change anything that does not sound like you.",
           "nobio": " A short bio comes later, once you have said something about your background.",
           "tag": "Drafted for you", "copy": "Copy", "copied": "Copied", "mine": " (my wording; you said it looks right)", "none": "None",
           "titles": {"Your offer": "What you sell", "Your client": "Who you sell to", "You and your business": "You and your business"},
           "comes": "What comes next", "told1": "You have told me one thing about your business so far. That is enough to start. ", "told": "You have told me {n} things about your business so far. That is enough to start. ",
           "next_works": "The next build works out {what}.", "later": "Later sessions fill in the rest, one piece at a time.", "and": " and ",
           "you": {"2.profile": "who your best client is", "2.pains": "what they struggle with", "2.dream": "what they want", "2.objections": "why they hesitate"},
           "todo": "What to do next", "step": "One step. Start a new conversation with Claude and say this:", "print": "Print or save as PDF",
           "foot": "This page is a file on your own computer. Nothing on it was published or sent, and nothing on it promises results."},
    "es": {"lang": "es", "title": "{name} en una página", "tool": "Tu negocio en una página", "h1": "{name}, con tus propias palabras.", "own": "con tus propias palabras.",
           "cover": "Esta página es lo que dijiste o confirmaste. Todo lo que se escribió para ti está marcado como borrador.", "unsaid": "Todavía no lo has dicho.",
           "head": {"1.what_i_do": "Lo que hago", "1.who_i_serve": "Para quién es", "1.core_result": "Lo que obtienen"},
           "count": {1: "Una forma", 2: "Dos formas", 3: "Tres formas"}, "ways": "{count} de decir a qué te dedicas",
           "drafts": "Escritas solo a partir de lo que me dijiste. Son borradores: cambia todo lo que no suene a ti.",
           "nobio": " Una biografía corta vendrá después, cuando hayas contado algo de tu experiencia.",
           "tag": "Redactado para ti", "copy": "Copiar", "copied": "Copiado", "mine": " (mis palabras; dijiste que está bien)", "none": "Ninguna",
           "titles": {"Your offer": "Lo que vendes", "Your client": "A quién le vendes", "You and your business": "Tú y tu negocio"},
           "comes": "Lo que sigue", "told1": "Hasta ahora me has contado una cosa sobre tu negocio. Es suficiente para empezar. ", "told": "Hasta ahora me has contado {n} cosas sobre tu negocio. Es suficiente para empezar. ",
           "next_works": "La próxima sesión define {what}.", "later": "Las siguientes sesiones completan el resto, una parte a la vez.", "and": " y ",
           "you": {"2.profile": "quién es tu mejor cliente", "2.pains": "lo que les cuesta", "2.dream": "lo que quieren", "2.objections": "por qué dudan"},
           "todo": "Qué hacer ahora", "step": "Un paso. Empieza una conversación nueva con Claude y di esto:", "print": "Imprimir o guardar como PDF",
           "foot": "Esta página es un archivo en tu propia computadora. Nada de lo que contiene se publicó ni se envió, y nada promete resultados."},
}
LABELS_ES = {"sentence": ("En una frase", "Para cuando alguien te pregunta a qué te dedicas."),
             "paragraph": ("En un párrafo", "Para un folleto, una tarjeta o una nota a un cliente nuevo."),
             "bio": ("Una biografía corta", "Para un perfil o donde alguien pregunte por ti.")}
PLAIN_ES = {"3.deliverables": "Lo que recibe un cliente", "2.pains": "Lo que les cuesta", "2.profile": "Mi mejor cliente", "2.dream": "Lo que quieren",
            "2.trigger": "Lo que los hace actuar", "2.objections": "Por qué dudan", "2.negative": "A quién no atiendo", "3.structure": "Cómo funciona el trabajo",
            "1.price": "Precio", "1.booking": "Cómo se agenda o se compra", "x.credentials": "Mi experiencia", "x.goal": "Lo que quiero primero", "x.story": "Por qué empecé", "1.lead_sources": "Cómo me encuentran",
            "3.promise": "Mi promesa", "4.alternative": "Qué harían sin mí", "3.typical_result": "Un resultado típico", "3.offer_name": "Mi oferta", "1.tools": "Herramientas",
            "3.guarantee": "Garantía"}
# The ledger's labels are written for the session. These are written for the builder.
PLAIN = {"3.deliverables": "What a client receives", "2.pains": "What they struggle with", "2.profile": "My best client", "2.dream": "What they want",
         "2.trigger": "What makes them act", "2.objections": "Why they hesitate", "2.negative": "Who I turn away", "3.structure": "How the work runs",
         "1.price": "Price", "1.booking": "How someone books", "x.credentials": "My background", "x.goal": "What I want first", "x.story": "Why I started", "1.lead_sources": "How people find me",
         "3.promise": "My promise", "4.alternative": "What they would do without me", "3.typical_result": "A typical result", "3.offer_name": "My offer", "1.tools": "Tools"}


def label(key, lang="en"):
    if lang == "es" and key in PLAIN_ES:
        return PLAIN_ES[key]
    return PLAIN.get(key, dz.FIELD[key][2])


SLIPS = {"thats": "that's", "theres": "there's", "dont": "don't", "cant": "can't", "didnt": "didn't", "doesnt": "doesn't", "isnt": "isn't", "im": "I'm", "ive": "I've", "youre": "you're", "theyre": "they're"}


def tidy(text, lang="en"):
    """Their words as they would print them: capitals and missing apostrophes only. No word is added, dropped or changed."""
    s = " ".join(str(text).split())
    if lang != "es":
        s = re.sub(r"(?<![\w.'’/@-])(?:i|" + "|".join(SLIPS) + r")(?![\w'’/@-]|\.\w)", lambda m: SLIPS.get(m[0], "I"), s)
        s = re.sub(r"\b(mon|tues|wednes|thurs|fri|satur|sun)days?\b", lambda m: m[0].capitalize(), s)
    s = re.sub(r"(^|(?<![\s.]\w)[.!?]\s+)([a-záéíóúñü])(?=[a-záéíóúñü'’]*(?:[\s,;:!?-]|\.?$|\.\s))", lambda m: m[1] + m[2].upper(), s)
    return s + "." if re.search(r"[.!?]\s", s) and s[-1].isalnum() else s


def own(d, key):
    return [f for f in dz.by_field(d).get(key, []) if dz.kind(f) in dz.OWN and not f.get("stale")]


def said(d):
    """Everything the builder has said, as one text, for checking that a draft adds no number of its own."""
    return " ".join(str(f.get("value", "")) + " " + str(f.get("quote", "")) for fs in dz.by_field(d).values() for f in fs if dz.kind(f) in dz.OWN and not f.get("stale"))


COMMON = set("""about after again against also always been before being between both could does doing down during each every from have here into just more most much
only other over same should some such than that their them then there these they this those through under until very were what when where which while will with
would your yours mine myself work works working help helps helping make makes made give gives take takes come comes goes going know knows knowing need needs
like want wants people person someone anyone everyone thing things time times month months week weeks year years today each call called business""".split())


def unfamiliar(d, words, lang="en"):
    """Words in a draft that appear in nothing the builder said. Not a refusal: a list for the session to justify, one by one."""
    stem = lambda w: re.sub(r"(ings?|ed|es|s|e|ly)$", "", w) if len(w) > 5 else w  # noqa: E731
    theirs = {stem(w) for w in re.findall(r"[a-z]{5,}", (said(d) + " " + str(d.get("subject", "")) + " " + str(d.get("owner", ""))).lower())}
    out = {}
    for k, v in (words or {}).items():
        common = COMMON | (COMMON_ES if lang == "es" else set())
        new = sorted({w for w in re.findall(r"[a-z]{5,}", str(v).lower()) if w not in common and stem(w) not in theirs})
        if new:
            out[k] = new
    return out


def word_problems(d, words, retired=(), lang="en"):
    out = []
    if not isinstance(words, dict):
        return ['the words file must be an object: {"sentence": ..., "paragraph": ..., "bio": ...}']
    known = {re.sub(r"[\s,]", "", m).lower().rstrip(".") for m in FIGURE.findall(said(d))}
    for k, v in words.items():
        if k not in LIMITS:
            out.append(f"{k}: not one of sentence, paragraph, bio")
            continue
        v = str(v).strip()
        if not v:
            out.append(f"{k}: empty. Leave it out instead")
            continue
        if len(v) > LIMITS[k]:
            out.append(f"{k}: {len(v)} characters; keep it under {LIMITS[k]}")
        new = sorted({m for m in FIGURE.findall(v) if re.sub(r"[\s,]", "", m).lower().rstrip(".") not in known})
        if new:
            out.append(f"{k}: carries a number the builder did not give ({', '.join(new)})")
        theirs = said(d).lower()
        nw = sorted({m.group(0).lower() for m in NUMBER_WORD.finditer(v) if m.group(0).lower() not in theirs})
        if nw:
            out.append(f"{k}: carries a number or amount the builder did not give ({', '.join(nw)})")
        cw = sorted({m.group(0).lower() for m in CLAIM_WORD.finditer(v) if m.group(0).lower() not in theirs})
        if cw:
            out.append(f"{k}: makes a claim the builder did not make ({', '.join(cw)}). Use their words, or leave it out")
        if lang == "es":
            nw = sorted({m.group(0).lower() for m in NUMBER_WORD_ES.finditer(v) if m.group(0).lower() not in theirs})
            if nw:
                out.append(f"{k}: carries a number or amount the builder did not give ({', '.join(nw)})")
            cw = sorted({m.group(0).lower() for m in CLAIM_WORD_ES.finditer(v) if m.group(0).lower() not in theirs})
            if cw:
                out.append(f"{k}: makes a claim the builder did not make ({', '.join(cw)}). Use their words, or leave it out")
        if PROMISE.search(v) or (lang == "es" and PROMISE_ES.search(v)):
            out.append(f"{k}: reads as a guarantee or a promise of an outcome. That is the builder's to write")
        if re.search(r"[\"“][^\"”]{12,}[\"”]", v):
            out.append(f"{k}: no quotation marks. Nobody's words are quoted here")
        if "[" in v or "{{" in v:
            out.append(f"{k}: still carries a blank to fill. Write it without, or leave it out")
        for line in retired:
            if dz.norm(line) and dz.norm(line) in dz.norm(v):
                out.append(f"{k}: carries a retired line (“{line}”)")
    # Something read on their site that they never confirmed is not theirs, however true it looks.
    stem = lambda w: re.sub(r"(ings?|ed|es|s|e|ly)$", "", w) if len(w) > 5 else w  # noqa: E731
    mine = {stem(w) for w in re.findall(r"[a-z]{5,}", (said(d) + " " + str(d.get("subject", "")) + " " + str(d.get("owner", ""))).lower())}
    for f in d["findings"]:
        if not (isinstance(f, dict) and dz.kind(f) in ("web", "file")) or f.get("retired"):
            continue
        marks = {stem(w) for w in re.findall(r"[a-z]{5,}", str(f.get("value", "")).lower()) if w not in COMMON} - mine
        for k, v in words.items():
            hit = sorted(marks & {stem(w) for w in re.findall(r"[a-z]{5,}", str(v).lower())})
            if k in LIMITS and len(hit) >= 2:
                out.append(f"{k}: uses something read on their site or in a file that they did not confirm ({', '.join(hit)}). Ask them, or leave it out")
    if "bio" in words and not (own(d, "x.credentials") or own(d, "x.story")):
        out.append("bio: the builder has not given their background or their story, so there is nothing to write a bio from")
    if words and not all(own(d, k) for k in HEAD):
        out.append("words: what they do, who they serve and the result must all be the builder's own word first")
    return out


PAGE_CSS = """
.beam{position:relative;margin-top:14px}.beam .w svg{height:clamp(190px,21vw,270px)}.beam .n svg{height:104px}.beam svg{overflow:hidden}
.bt{max-width:1120px;margin:0 auto;padding:0 max(4vw,18px) 34px;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,.86fr) minmax(0,1fr);gap:0 40px;align-items:start}
.bt h2{font-size:15px;font-weight:500;letter-spacing:0;color:var(--mute);margin:0 0 6px;font-family:var(--fb)}.bt p{margin:0;font:560 clamp(19px,2vw,23px)/1.34 var(--fh);letter-spacing:-.015em;color:var(--ink);overflow-wrap:break-word;text-wrap:pretty}
.bt .mid{text-align:center}.bt .mid b{display:block;font:var(--wh) clamp(24px,3vw,38px)/1.08 var(--fh);letter-spacing:-.03em;overflow-wrap:break-word;text-wrap:balance}.bt .mid b.lg{font-size:clamp(19px,2vw,24px);line-height:1.2;letter-spacing:-.015em}.bt .to{text-align:right}.bt .no{color:var(--gold);font-weight:500}
.pc.say .sheet{background:none;border:0;box-shadow:none;border-radius:0;color:var(--ink);overflow:visible}.pc.say .bd{padding:0;max-width:none}.pc.say .raw{font:640 clamp(24px,3.1vw,36px)/1.22 var(--fh);letter-spacing:-.025em;text-wrap:pretty}
.pcs+.pcs{margin-top:clamp(34px,4vw,52px)}
.kv{margin:0}.kv>div{display:grid;grid-template-columns:minmax(0,250px) minmax(0,1fr);gap:4px 40px;padding:17px 0;border-top:1px solid var(--line)}.kv dt{color:var(--mute);font-size:16px;padding-top:2px}.kv dd{margin:0;color:var(--ink);font-size:20px;line-height:1.42;overflow-wrap:break-word}.kv p,.kv ul{margin:0;padding:0;list-style:none;max-width:34em}.kv li+li{margin-top:9px}
.ask{display:block;margin-top:clamp(38px,5vw,60px);border-radius:var(--r);padding:clamp(24px,4vw,46px);border:1px solid color-mix(in srgb,var(--cyan) 34%,transparent);background:radial-gradient(90% 160% at 100% 0%,color-mix(in srgb,var(--cyan) 24%,transparent),transparent 62%),radial-gradient(80% 150% at 0% 100%,color-mix(in srgb,var(--blue) 30%,transparent),transparent 65%),var(--bg2)}
.ask h2{margin:0 0 6px}.ask>p{margin:0;color:var(--ink2);max-width:62ch}.ask .box{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:14px 20px;margin:22px 0 18px;padding:16px 16px 16px 26px;border-radius:calc(var(--r) + 8px);background:var(--field);border:1px solid color-mix(in srgb,var(--cyan) 50%,transparent);box-shadow:0 0 70px -14px color-mix(in srgb,var(--cyan) 60%,transparent)}
.ask .box span{font:660 clamp(23px,3.4vw,38px)/1.15 var(--fh);letter-spacing:-.025em;overflow-wrap:anywhere}.ask .btn{background:var(--cyan);color:var(--onfill);border-color:transparent;min-height:52px;padding:0 28px;font-size:17px}.ask .btn.done{background:var(--mint)}
.end{margin-top:26px}
@media screen and (max-width:700px){.beam{margin-top:22px}.bt{display:block;padding-bottom:30px}.bt .mid,.bt .to{text-align:left}.bt .mid b{font-size:27px}.bt .n{margin:10px 0}.kv>div{grid-template-columns:minmax(0,1fr)}.kv dd{font-size:18.5px}.ask .btn{width:100%}}
@media print{.beam{margin-top:3px}.beam .w svg{height:1in}.bt{padding:0 18px 10px;gap:0 20px}.bt p{font-size:11pt}.bt h2{font-size:8pt;margin:0 0 1px}.bt .mid b{font-size:15pt}.bt .mid b.lg{font-size:11pt}.pc.say .raw{font-size:13pt}.pcs+.pcs{margin-top:9px}.pc.say .bd{padding:0}.kv>div{grid-template-columns:1.5in minmax(0,1fr);gap:0 14px;padding:3px 0;break-inside:avoid}.kv dt{font-size:8pt;padding:0}.kv dd{font-size:9.2pt;line-height:1.3}.kv li+li{margin-top:1px}.kv p,.kv ul{max-width:none}
.ask{margin-top:10px;padding:9px 13px;background:#e9f2fd;border-radius:10px;break-inside:avoid}.ask h2{margin:0}.ask .box{margin:5px 0;padding:5px 12px;border-radius:9px;box-shadow:none}.ask .box span{font-size:14pt}}
"""


def beam(who, get, k="w"):
    """The picture: many people on one side, the builder in the middle, one clear result on the other. A side nobody has spoken for is dashed.
    k is "w" for the whole of it, or "a" and "b" for its two halves, which run down the page between the words on a phone."""
    down = k != "w"
    turn = (lambda a, b: f"{b:g} {a:g}") if down else (lambda a, b: f"{a:g} {b:g}")
    box = {"w": "0 0 1200 270", "a": "0 0 270 720", "b": "0 480 270 720"}[k]
    ys = (6, 40, 66, 98, 121, 152, 170, 203, 226, 262)
    line = lambda y, n: f"M{turn(0, y)}C{turn(210 + n * 23 % 90, y + (n % 3 - 1) * 26)} {turn(400, 135 + (y - 135) * .34)} {turn(600, 135)}"      # noqa: E731
    fan = lambda s: f"M{turn(600, 135)}C{turn(760, 135 - 8 * s)} {turn(930, 135 - 70 * s)} {turn(1200, 135 - 128 * s)}L{turn(1200, 135 + 128 * s)}C{turn(930, 135 + 70 * s)} {turn(760, 135 + 8 * s)} {turn(600, 135)}Z"  # noqa: E731
    ax = 'x1="0" y1="0" x2="0" y2="1200"' if down else 'x1="0" y1="0" x2="1200" y2="0"'
    stops = lambda *x: "".join(f'<stop offset="{o}" style="stop-color:var({c})" stop-opacity="{a}"/>' for o, c, a in x)      # noqa: E731
    svg = (f'<svg viewBox="{box}" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="i{k}" gradientUnits="userSpaceOnUse" {ax}>{stops((0, "--c2", .5), (.3, "--c2", 1), (.5, "--cyan", 1))}</linearGradient>'
           f'<linearGradient id="o{k}" gradientUnits="userSpaceOnUse" {ax}>{stops((.5, "--hi", 1), (.56, "--cyan", .95), (.78, "--mint", .62), (1, "--mint", .3))}</linearGradient>'
           f'<radialGradient id="g{k}">{stops((0, "--hi", .95), (.12, "--cyan", .8), (.4, "--cyan", .24), (1, "--cyan", 0))}</radialGradient></defs>')
    svg += "" if k == "b" else "".join(f'<path d="{line(y, n)}" fill="none" stroke="url(#i{k})" stroke-width="{2.6 if n % 3 else 1.5}" stroke-opacity="{".85" if who else ".6"}" vector-effect="non-scaling-stroke"{"" if who else " stroke-dasharray=" + chr(34) + "3 9" + chr(34)}/>' for n, y in enumerate(ys))
    svg += "" if k == "a" else "".join(f'<path d="{fan(s)}" fill="url(#o{k})" fill-opacity="{a}"/>' for s, a in ((1, .34), (.64, .42), (.3, .55), (.07, 1))) if get else f'<path d="{fan(1)}" fill="none" stroke="url(#o{k})" stroke-width="1.6" stroke-dasharray="3 9" vector-effect="non-scaling-stroke"/>'
    c = (135, 600) if down else (600, 135)
    big = 'rx="135" ry="120"' if down else 'rx="180" ry="135"'
    lens = f'<ellipse cx="{c[0]}" cy="{c[1]}" {big} fill="url(#g{k})"/><ellipse cx="{c[0]}" cy="{c[1]}" {"rx=62 ry=5" if down else "rx=5 ry=62"} style="fill:var(--hi)"/>'
    return svg + lens + "</svg>"


def long_date(day, lang):
    """2026-12-22 as December 22, 2026. Anything else is shown as it was given."""
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", str(day or ""))
    if not m or not 1 <= int(m[2]) <= 12:
        return str(day or "")
    names = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre" if lang == "es" else "January February March April May June July August September October November December"
    month = names.split()[int(m[2]) - 1]
    return f"{int(m[3])} de {month} de {m[1]}" if lang == "es" else f"{month} {int(m[3])}, {m[1]}"


def build(d, words=None, next_phrase="", why="", lang="en"):
    t = PAGE["es" if lang == "es" else "en"]
    labels = LABELS_ES if lang == "es" else LABELS
    name = str(d.get("subject") or ("Tu negocio" if lang == "es" else "Your business"))
    said_, (do, who, get) = {k: tidy(dz.best(own(d, k))["value"], lang) for k in HEAD if own(d, k)}, HEAD
    # Their own line for what they do is the headline. With no such line, or one too long to be a headline, their name is.
    lead = do in said_ and len(said_[do]) <= 120
    side = lambda k, c: f'<div class="{c}"><h2>{E(t["head"][k])}</h2>' + (f"<p>{E(said_[k])}</p>" if k in said_ else f'<p class="no">{E(t["unsaid"])}</p>') + "</div>"      # noqa: E731
    mid = f'<b class="{"lg" if len(name) > 40 else ""}">{E(name)}</b>' if lead or do not in said_ else f'<h2>{E(t["head"][do])}</h2><b class="lg">{E(said_[do])}</b>'
    draw = lambda k: beam(who in said_, get in said_, k)  # noqa: E731
    pic = (f'<div class="beam"><div class="w">{draw("w")}</div><div class="bt">{side(who, "from")}<div class="n">{draw("a")}</div><div class="mid">{mid}</div>'
           f'<div class="n">{draw("b")}</div>{side(get, "to")}</div></div>')
    o = [hero(name, t["tool"], long_date(d.get("date"), lang), said_[do] if lead else t["h1"].format(name=name), (f'{name}, {t["own"]} ' if lead else "") + t["cover"], "calm", picture=pic, wide=True), '<main class="in">']
    if words:
        n = sum(1 for k in ("sentence", "paragraph", "bio") if words.get(k))
        count = t["count"].get(n, "Formas" if lang == "es" else "Ways")
        o.append(f'<h2>{E(t["ways"].format(count=count))}</h2><p class="sub">{E(t["drafts"])}' + ("" if words.get("bio") else E(t["nobio"])) + "</p>")
        for k in ("sentence", "paragraph", "bio"):
            if words.get(k):
                x = {"kind": "post" if k == "bio" else "plain", "name": labels[k][0], "when": f'{t["tag"]}. {labels[k][1]}', "body": str(words[k]).strip()}
                o.append(pieces([dict(x, **({"from": str(d.get("owner") or name)} if k == "bio" else {}))], t["lang"], f"w-{k}").replace('class="pc"', 'class="pc say"' if k == "sentence" else 'class="pc"'))
    shown = set(HEAD)
    for title, keys in dz.INTERVIEW:
        rows = []
        for key in keys:
            if key in HEAD or key == "x.goal":
                continue
            fs = own(d, key)
            if not fs:
                continue
            shown.add(key)
            mine = lambda f: t["mine"] if f.get("guess_ok") else ""  # noqa: E731
            vals = list(dict.fromkeys((t["none"] if f.get("absent") else tidy(f["value"], lang)) + mine(f) for f in (fs if dz.FIELD[key][4] else [dz.best(fs)])))
            body = f"<p>{E(vals[0])}</p>" if len(vals) == 1 else "<ul>" + "".join(f"<li>{E(v)}</li>" for v in vals) + "</ul>"
            rows.append(f"<div><dt>{E(label(key, lang))}</dt><dd>{body}</dd></div>")
        if rows:
            o.append(f'<h2>{E(t["titles"].get(title, title))}</h2><dl class="kv">{"".join(rows)}</dl>')
    # Not a list of homework and not a grade: the few things the next build works out, leaving out anything they chose to skip.
    skipped = set(d.get("skipped") or [])
    coming = [t["you"][k] for k in t["you"] if k not in shown and k not in skipped]
    n = sum(1 for k in shown if k not in HEAD or k in said_)
    goal = own(d, "x.goal")
    n += bool(goal)
    want = f'<dl class="kv"><div><dt>{E(label("x.goal", lang))}</dt><dd><p>{E(tidy(dz.best(goal)["value"], lang))}</p></dd></div></dl>' if goal else ""
    o.append(f'<h2>{E(t["comes"])}</h2>' + want + prose((t["told1"] if n == 1 else t["told"].format(n=n))
             + (t["next_works"].format(what=", ".join(coming[:-1]) + t["and"] + coming[-1]) if len(coming) >= 2 else t["later"])))
    if next_phrase:
        o.append(f'<section class="pc ask"><h2>{E(t["todo"])}</h2><p>{E(t["step"])}</p><div class="box"><span id="nx">{E(next_phrase)}</span>'
                 f'<button type="button" class="btn" data-copy="nx" hidden>{E(t["copy"])}</button></div>' + (f"<p>{E(why)}</p>" if why else "") + '<p class="said" role="status"></p></section>')
    o.append(f'<p class="noprint end"><button class="btn" id="print" type="button" hidden>{E(t["print"])}</button></p>' + footer(t["foot"], t["lang"]) + "</main>")
    return page(t["title"].format(name=name), "".join(o), t["lang"], '{const p=document.getElementById("print");p.hidden=false;p.onclick=()=>print()}', PAGE_CSS)


def main():
    a = sys.argv[1:]
    opt = {}
    for flag in ("--words", "--business-file", "--next", "--why", "--lang"):
        if flag in a:
            k = a.index(flag)
            if k + 1 >= len(a):
                sys.exit(__doc__)
            opt[flag] = a[k + 1]
            del a[k:k + 2]
    if len(a) < 2 or a[0] not in ("check", "build") or (a[0] == "build" and len(a) != 3):
        sys.exit(__doc__)
    lang = opt.get("--lang", "en")
    if lang not in ("en", "es"):
        sys.exit("--lang is en or es")
    d = dz.load(a[1])
    retired = dz.retired_lines(opt["--business-file"]) if opt.get("--business-file") else []
    # A line the builder retired in this very session is in the ledger before any Studio File exists.
    retired += [str(f.get("quote") or f.get("value")) for f in d["findings"] if isinstance(f, dict) and f.get("retired") and (f.get("quote") or f.get("value"))]
    probs = [f"ledger: {p}" for p in dz.problems(d, retired)]
    words = None
    if opt.get("--words"):
        try:
            words = json.loads(Path(opt["--words"]).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            sys.exit(f"Cannot read the words file: {e}")
        probs += word_problems(d, words, retired, lang)
    if not any(own(d, k) for k in HEAD):
        probs.append("nothing here is the builder's own word yet. Ask the first questions before building a page")
    if a[0] == "check" or probs:
        for p in probs:
            print("FIX  " + p)
        for k, new in (unfamiliar(d, words, lang).items() if words else ()):
            print(f"LOOK  {k}: these words are in nothing the builder said: {', '.join(new)}. Keep each only if it adds no fact, credential or claim of its own")
        if a[0] == "check":
            print(f"{len(probs)} to fix." + (" A clean check is not proof: it reads for numbers, claims and promises, not for meaning." if not probs else ""))
        sys.exit(1 if probs else 0)
    out = Path(a[2])
    if out.suffix.lower() != ".html":
        sys.exit("The output file must end in .html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(d, words, opt.get("--next", ""), opt.get("--why", ""), lang), encoding="utf-8")
    print(f"Wrote {out}. Tell the builder to open it by double-clicking the file; it opens in their web browser.")


if __name__ == "__main__":
    main()
