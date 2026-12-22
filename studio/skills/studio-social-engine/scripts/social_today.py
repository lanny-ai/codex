#!/usr/bin/env python3
"""Today's post: one page with the post's words ready to copy, its images with their alt text, and the posting checklist.

Commands (run from the folder that holds the Studio File):
  python3 social_today.py check social/posts/2026-12-08-ig.json [--log social/log.json] [--no-images]
  python3 social_today.py build social/posts/2026-12-08-ig.json social/Today-2026-12-08-ig.html [--log social/log.json] [--no-images]

--no-images builds the page with no pictures, for a builder whose computer cannot render them (no Node, or no image
maker): each slide and story frame shows its words and alt text, and the builder makes the pictures in Canva or the
phone's Instagram editor from those words. One LOOK line at the top says so.

It runs social_check.py's post rules first and will not build while any FIX stands. It also refuses an image that is
not a file inside the social/ folder, is not there yet, or that render_social.mjs marked FAILED or did not pass (it reads
the renderer's <id>.report.json next to the images; a report it cannot read is refused too). Image paths are relative to
the social/ folder (renders/2026-12-08-ig_01.png), or to the post file's own folder. LOOK lines are not refusals: they go
at the top of the page in plain words, possible promises first, and every one is resolved before the builder posts.
Notes meant only for the assistant (such as adding --log) are printed here, not put on the page.

The page is a draft, labeled "Draft, edit before posting" once, at the top. With --log it reads the GoHighLevel setting
and social/ghl/ (the schedule record and the keyword record): a post already in Social Planner is checked there, not
posted again by hand, and a keyword post whose workflow sends the first DM never asks for one by hand. One static file:
images by relative path, nothing loaded from the internet, and the only script copies text. It sends nothing and
posts nothing. Output follows the checker: FIX lines, LOOK lines, the totals, then exactly one NEXT line.
Exit 0 when the page was built (or would be), 1 when something must be fixed, 2 when the command itself is wrong.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import datetime, importlib.util, json, os, re, urllib.parse  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
if not (HERE / "social_check.py").is_file():
    print("REFUSED: {} needs social_check.py, and it is not in the same folder ({}).".format(Path(__file__).name, HERE))
    print("NEXT: Save social_check.py from the Social Engine's scripts beside {}, then run the command again.".format(Path(__file__).name))
    sys.exit(2)
_spec = importlib.util.spec_from_file_location("social_check", str(HERE / "social_check.py"))
sc = importlib.util.module_from_spec(_spec)
try:
    _spec.loader.exec_module(sc)
    for _name in ("NET_LOOK", "across", "as_list", "auto_first_dm", "check_post", "hashtags", "load", "read_log", "report",
                  "stickers", "summary", "texts"):
        getattr(sc, _name)
except (ImportError, AttributeError, SyntaxError):
    print("REFUSED: {} needs the current social_check.py in the same folder ({}); it is missing or out of date.".format(Path(__file__).name, HERE))
    print("NEXT: Save social_check.py from the Social Engine's scripts beside {} (replace any older copy), then run the command again.".format(Path(__file__).name))
    sys.exit(2)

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

DRAFT = "Draft, edit before posting"
PICTURES = (".png", ".jpg", ".jpeg", ".webp", ".gif")
FORMAT_NAMES = {"carousel": "carousel", "card": "image post", "reel": "Reel", "story": "story", "text": "post"}
ROLES = ("caption", "hooks", "slides", "stories", "reel", "comment", "dms", "alt")


# --- what stops the page -------------------------------------------------------------------------------------------

def checker(p, name, log):
    """The checker's (fix, look) for one post, with the log read the way social_check.py post --log reads it.
    Raises ValueError when the log cannot be read."""
    fix, look = [], []
    kw = sc.check_post(p, name, fix, look)
    if log:
        try:
            history, missing = sc.read_log(log), False
        except FileNotFoundError:
            history, missing = [], True
        except (UnicodeDecodeError, AttributeError, RecursionError, OSError, ValueError):
            raise ValueError("The log {} cannot be read as JSON. Check it, or leave out --log.".format(log))
        if missing:
            look.append(("keyword", "The log {} was not found, so the one-in-four rule could not be checked. Check the path "
                         "(usually social/log.json); if nothing is logged yet, this is expected.".format(log), "log"))
        entry = {"id": str(p.get("id") or name), "date": p.get("date"), "platform": p.get("platform"), "kind": p.get("kind"),
                 "keyword": kw, "place": "keyword"}
        f, lk = [], []
        sc.across([dict(e, place=None) for e in history if e["id"] != entry["id"]] + [entry], f, lk)
        fix += f
        look += [(a, b, "rotation" if a == "rotation" else c) for a, b, c in lk]
    elif kw and p.get("platform") == "instagram":
        look.append(("keyword", "No log was given, so the one-in-four rule was not checked. Add --log social/log.json.", "log"))
    return fix, look


def image_lists(p):
    """[(key, word, items)] for the post's slides, images and story frames."""
    return [(key, word, [x for x in sc.as_list(p.get(key))]) for key, word in
            (("slides", "slide"), ("images", "image"), ("stories", "story frame"))]


def social_root(post):
    """The social/ folder: the folder above social/posts/, or the post's own folder."""
    here = post.resolve().parent
    return here.parent if here.name == "posts" else here


def find(img, bases):
    """The image file, looked for in the social/ folder, then beside the post."""
    for b in bases:
        f = (b / img)
        if f.is_file():
            return f
    return None


def reports(folder, cache):
    """({image file name: renderer report}, [names of reports that cannot be read]) for the folder's <id>.report.json files."""
    if folder not in cache:
        files, broken = {}, []
        for r in sorted(folder.glob("*.report.json")):
            try:
                rep = json.loads(r.read_text(encoding="utf-8"))
            except (OSError, ValueError, UnicodeDecodeError, RecursionError):
                rep = None
            if not (isinstance(rep, dict) and isinstance(rep.get("files"), list)):
                broken.append(r.name)
                continue
            for f in rep["files"]:
                if isinstance(f, str):
                    files[f] = dict(rep, report_name=r.name)
        cache[folder] = (files, broken)
    return cache[folder]


def image_problems(p, root, bases, fix, look):
    """FIX an image that is not a file inside the social/ folder, is missing, or failed the renderer's checks (or its report
    cannot be read); LOOK at the renderer's notes. Returns {(key, n): Path} for every image found."""
    found, cache, noted = {}, {}, set()
    inside = root.resolve()
    for key, word, items in image_lists(p):
        for n, it in enumerate(items, 1):
            place = "{} {}".format(word, n)
            img = it.get("image") if isinstance(it, dict) else None
            if not isinstance(img, str) or not img.strip():
                fix.append(("image", "Give the file name of this picture under image (render it first with render_social.mjs), or build "
                            "the page with --no-images when this computer cannot make pictures.", place))
                continue
            img = img.strip()
            if re.search(r"[\x00-\x1f\x7f]", img):
                fix.append(("image", "The file name has a hidden character in it. Rename the picture with plain letters and numbers.", place))
                continue
            if "\\" in img:
                fix.append(("image", "Write the file name with forward slashes, like renders/2026-12-08-ig_01.png.", place))
                continue
            if re.match(r"^[a-z][a-z0-9+.-]*:", img, re.I) or img.startswith("//"):
                fix.append(("image", "Use a picture file on this computer, written like renders/2026-12-08-ig_01.png, "
                            "not a web address.", place))
                continue
            if Path(img).suffix.lower() not in PICTURES:
                fix.append(("image", "The picture must be a .png, .jpg, .webp or .gif file.", place))
                continue
            if Path(img).is_absolute() or ".." in Path(img).parts:
                fix.append(("image", "Keep the picture inside the social folder (usually social/renders/) and write its name "
                            "from there, like renders/2026-12-08-ig_01.png.", place))
                continue
            f = find(img, bases)
            if f is not None and inside not in f.resolve().parents:
                fix.append(("image", "Keep the picture inside the social folder (usually social/renders/) and write its name "
                            "from there, like renders/2026-12-08-ig_01.png.", place))
                continue
            if f is None:
                failed = [b / re.sub(r"\.(png|jpe?g)$", r".FAILED.\1", img, flags=re.I) for b in bases]
                if any(x.is_file() for x in failed):
                    fix.append(("image", "The renderer marked this image FAILED. Read its report.json, fix the spec and render again.", place))
                else:
                    fix.append(("image", "The file {} is not there yet. Render it first, or check the name; or build the page with --no-images "
                                "when this computer cannot make pictures.".format(img), place))
                continue
            found[(key, n)] = f
            files, broken = reports(f.parent, cache)
            rep = files.get(f.name)
            bad = [b for b in broken if f.name.startswith(b[:-len(".report.json")])]
            if rep is None and bad:
                fix.append(("image", "The renderer's report {} cannot be read, so it is not known whether this image passed. "
                            "Render it again with render_social.mjs.".format(bad[0]), place))
            elif rep and rep.get("result") != "PASS":
                fix.append(("image", "The renderer did not pass this image ({}). Fix the spec and render again.".format(rep["report_name"]), place))
            elif rep and rep["report_name"] not in noted:
                noted.add(rep["report_name"])
                for w in sc.as_list(rep.get("warnings"))[:5]:
                    if isinstance(w, str) and w.strip():
                        look.append(("image", "The image check noted: {}".format(w.strip()), rep["report_name"]))
    return found


# --- what the page knows about GoHighLevel and links -------------------------------------------------------------

def read_json(path):
    try:
        x = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        return x if isinstance(x, dict) else {}
    except (OSError, ValueError, UnicodeDecodeError, RecursionError):
        return {}


def first_url(text):
    m = re.search(r"https?://[^\s<>\"')]+", str(text or ""))
    return m.group(0).rstrip(".,;:!?") if m else ""


def business_link(root):
    """The opt-in page's address from the Studio File's section 7 (or the booking link in section 1), or ""."""
    try:
        text = (root.parent / "STUDIO_FILE.md").read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return ""
    parts = re.split(r"(?m)^## ", text)
    for num in ("7.", "1."):
        for part in parts:
            if part.startswith(num):
                url = first_url(part)
                if url:
                    return url
    return ""


def context(p, root, log):
    """What the page needs beyond the post: the log's GoHighLevel setting, whether the post (and its story) is already in
    Social Planner (social/ghl/schedule-<week>.json), whether this keyword's workflow texts are in GoHighLevel
    (social/ghl/keyword-<keyword>.json, written by ghl_social.py keyword --yes), and the address for a link sticker."""
    st = read_json(log).get("settings") if log else None
    ghl = isinstance(st, dict) and st.get("ghl") == "yes"
    pid = s(p.get("id"))
    planner, story = None, None
    if ghl and pid:
        for f in sorted((root / "ghl").glob("schedule-*.json")):
            made = read_json(f).get("posts")
            if isinstance(made, dict):
                planner = planner or (made.get(pid) if isinstance(made.get(pid), dict) else None)
                story = story or (made.get(pid + "-story") if isinstance(made.get(pid + "-story"), dict) else None)
    workflow = False
    k = p.get("keyword")
    if ghl and isinstance(k, dict) and p.get("platform") == "instagram":
        slug = re.sub(r"[^a-z0-9]+", "_", s(k.get("word")).lower()).strip("_")[:30]
        workflow = bool(slug) and read_json(root / "ghl" / "keyword-{}.json".format(slug)).get("post") == pid
    link = ""
    for t in [p.get("first_comment"), k.get("resource_dm") if isinstance(k, dict) else "", p.get("caption")]:
        link = link or first_url(t)
    return {"ghl": ghl, "planner": planner, "story": story, "workflow": workflow, "link": link or business_link(root)}


def context_notes(p, root, log, cx):
    """LOOK lines about what the page could not know: a link sticker with no address anywhere, a GoHighLevel record that
    cannot be read, and GoHighLevel records when the page is built without --log."""
    look = []
    if not cx["story"]:
        for n, it in enumerate(sc.as_list(p.get("stories")), 1):
            if isinstance(it, dict) and "link" in sc.stickers(it) and not (s(it.get("link")) or cx["link"]):
                look.append(("link-sticker", "Story frame {} asks people to tap a link sticker, but no web address was found in the post "
                             "or in the Studio File (section 7). Add the address as the frame's \"link\", or take the sticker out of the "
                             "frame.".format(n), "story frame {}".format(n)))
    records = sorted((root / "ghl").glob("schedule-*.json")) + sorted((root / "ghl").glob("keyword-*.json")) if (root / "ghl").is_dir() else []
    for f in records:
        if not read_json(f):
            look.append(("ghl", "The GoHighLevel record {} cannot be read, so this page may say to post by hand what is already in "
                         "Social Planner, or to send a DM your workflow sends. Check Social Planner and the workflow before posting.".format(f.name), f.name))
    if records and not log:
        look.append(("log", "social/ghl/ holds GoHighLevel records, but the page was built without --log, so it says to post by hand. "
                     "Build it again with --log social/log.json.", "log"))
    return look


# --- the page ------------------------------------------------------------------------------------------------------

CSS_POST = """
body{overflow-wrap:anywhere}.top,.rough,.key,footer,.sheet .hd,.fig span{font-size:16px}.key{color:var(--ink2);max-width:76ch}.rough{border:0;padding:0;border-radius:0;font-size:18px}
.feed{display:grid;grid-template-columns:minmax(0,350px) minmax(0,1fr);gap:0 26px;align-items:start;margin:30px 0 14px}.feed.alone{grid-template-columns:minmax(0,620px)}.feed.pair{grid-template-columns:minmax(0,1000px)}.pair .card1{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);align-items:center}.pair .card1 .cap{font-size:19px;line-height:1.5;padding:26px 34px}
.card1{background:#fff;color:#1b1f2a;border-radius:24px;overflow:hidden;box-shadow:0 40px 110px -40px color-mix(in srgb,var(--cyan) 90%,#000);position:relative;z-index:2}.card1 .cap{padding:15px 20px 20px;font-size:17px;line-height:1.42;overflow-wrap:anywhere;white-space:pre-line}.alone .card1 .cap{font-size:20px;line-height:1.5;padding:26px 28px 30px}.card1 .dots{display:flex;justify-content:center;gap:7px;padding:13px 0 0}.card1 .dots i{width:8px;height:8px;border-radius:50%;background:#cbd2e0}.card1 .dots i:first-child{background:#1769c4}
.shot{aspect-ratio:var(--ar,4/5);background:#e9edf6 center/cover no-repeat;color:#1b1f2a;display:flex;align-items:center;overflow:hidden}.shot span{padding:9%;font:680 24px/1.22 var(--fh);letter-spacing:-.02em;white-space:pre-line;overflow-wrap:anywhere;max-height:100%;overflow:hidden}.shot i{display:block;font:700 44px/1 var(--fh);color:#1769c4;margin-bottom:12px}
.rest{display:flex;min-width:0;margin:0}.rest .shot{flex:0 0 auto;width:350px;margin-left:calc((100% - 350px)/var(--gaps) - 350px);border-radius:16px;box-shadow:-18px 0 40px -14px rgba(0,0,0,.75),0 0 0 1px var(--line)}.rest .shot:first-child{margin-left:0}.rest .shot span{font-size:23px;padding:26px 20px;align-self:flex-start}.rest.few .shot{margin-left:16px}.rest.few .shot:first-child{margin-left:0}
.reel{display:grid;grid-template-columns:minmax(0,290px) minmax(0,1fr);gap:26px 54px;align-items:center;margin:30px 0 14px}.phone9{aspect-ratio:9/16;border-radius:38px;padding:30px 24px;display:flex;align-items:center;justify-content:center;text-align:center;background:linear-gradient(170deg,color-mix(in srgb,var(--blue) 60%,#0b1020),#0b1020 70%);box-shadow:0 0 0 7px #1a2340,0 0 0 8px var(--line),0 40px 110px -40px var(--cyan)}.phone9 b{font:700 31px/1.14 var(--fh);letter-spacing:-.03em;color:#fff;overflow-wrap:anywhere}
.beats{list-style:none;margin:0;padding:0;counter-reset:b}.beats li{counter-increment:b;position:relative;padding:0 0 24px 58px;font-size:19px;line-height:1.4;color:var(--ink);overflow-wrap:anywhere}.beats li:before{content:counter(b);position:absolute;left:0;top:-3px;width:36px;height:36px;border-radius:50%;display:grid;place-items:center;font:700 17px/1 var(--fh);background:var(--bg2);color:var(--cyan);box-shadow:inset 0 0 0 2px var(--cyan);z-index:1}.beats li:not(:last-child):after{content:"";position:absolute;left:17px;top:30px;bottom:0;width:2px;background:linear-gradient(var(--cyan),var(--blue))}.beats li:last-child{padding-bottom:0}
.card{display:grid;grid-template-columns:minmax(0,270px) minmax(0,1fr);gap:16px 48px;padding:clamp(30px,4vw,48px) 0;border-bottom:1px solid var(--line);align-items:start;scroll-margin-top:10px}.card.all{display:block}.card h2{margin:0 0 8px;font-size:clamp(24px,2.6vw,30px)}.card h3{margin:22px 0 8px;font-size:19px}.card p{overflow-wrap:anywhere}.card>div>:first-child{margin-top:0}.card>div>p{color:var(--ink2);margin:0 0 12px;max-width:68ch}
.card.looks{display:block;border:1.5px solid var(--gold);border-radius:var(--r);background:color-mix(in srgb,var(--gold) 9%,transparent);padding:clamp(20px,3vw,32px);margin-top:34px}.looks>p{color:var(--ink2);max-width:74ch;margin:0}.looks ol{list-style:none;margin:20px 0 0;padding:0}.looks li{padding:16px 0 0;margin-top:16px;border-top:1px solid var(--line);color:var(--ink2);max-width:80ch}.looks .kind{color:var(--gold);font-weight:680}.looks q{display:block;quotes:none;color:var(--ink);font-size:20px;line-height:1.42;margin:8px 0}
.todo ol.do li{font-size:17px}.todo ol.do b{font-size:19px;line-height:1.36;font-weight:600}.todo a,.jump{display:inline-flex;align-items:center;min-height:44px;font-weight:600}.todo h2{margin-bottom:18px}
.words{white-space:pre-wrap;overflow-wrap:anywhere;margin:0}.sheet .words{font-size:18px}.sheet .bd{max-width:none}.scroll{max-height:330px;overflow:auto}.say{margin:0 0 6px}.say .words{display:inline-block;background:#0b63ce;color:#fff;border-radius:22px 22px 22px 6px;padding:13px 19px;max-width:min(100%,560px);font-size:18px;line-height:1.44;text-align:left}.say.us .words{background:var(--glass);color:var(--ink);box-shadow:inset 0 0 0 1px var(--line);border-radius:22px}
.counts,.note,.file{font-size:16px;color:var(--mute)}.card .note,.card .counts{color:var(--mute)}.row{margin:16px 0 6px}.btn{min-height:48px;font-size:16px;padding:8px 20px;text-align:left}.btn.go{background:var(--fill);border-color:var(--fill);color:var(--onfill)}
.kw{font:700 clamp(40px,5vw,62px)/1 var(--fh);letter-spacing:-.04em;color:var(--cyan)!important;margin:0 0 12px!important}
.card ol.how{margin:0 0 18px;padding-left:1.4em;color:var(--ink2);max-width:70ch}.card ol.how li{margin:0 0 9px;padding-left:4px}.how li::marker{color:var(--cyan);font-weight:650}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:34px 26px;margin-top:22px}.grid.tall{grid-template-columns:repeat(4,minmax(0,1fr))}figure.fr{margin:0;break-inside:avoid}.fr img{display:block;width:100%;height:auto;border-radius:16px;background:var(--glass);box-shadow:0 0 0 1px var(--line)}.fr h3{margin:14px 0 2px}.fr>h3{margin:0 0 10px}.fr .file{margin:0 0 8px;overflow-wrap:anywhere}.fr .alt{margin:0;font-size:16px;line-height:1.45;color:var(--ink2);overflow-wrap:anywhere}.fr .alt b{color:var(--ink)}.fr .sheet{border-radius:16px}.fr .sheet .bd{padding:20px}
.sticker{border-top:2px solid var(--gold);padding-top:12px;margin:16px 0 0;color:var(--ink2);font-size:16px}.sticker b{color:var(--gold)}.sticker .words{display:block;color:var(--ink);font-weight:600;font-size:16px;margin-top:6px}
.big{font:640 clamp(22px,2.7vw,30px)/1.3 var(--fh);letter-spacing:-.02em;color:var(--ink)!important;max-width:34em!important;margin:0!important}
.facts{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:11px 26px;margin:0}.facts dt{color:var(--mute)}.facts dd{margin:0;color:var(--ink)}ol.hooks{list-style:none;padding:0;margin:0}ol.hooks li{padding:13px 0;border-top:1px solid var(--line);color:var(--ink2);font-size:19px}ol.hooks li.on{color:var(--ink);font-weight:620}.chosen{display:inline-block;margin-left:12px;color:var(--mint);font-size:16px;font-weight:650}
summary{cursor:pointer;min-height:48px;display:flex;flex-wrap:wrap;align-items:center;gap:4px 14px;font:680 clamp(24px,2.6vw,30px)/1.15 var(--fh);letter-spacing:-.025em;list-style:none}summary::-webkit-details-marker{display:none}summary::before{content:"";flex:none;width:11px;height:11px;border:solid var(--cyan);border-width:0 3px 3px 0;transform:rotate(-45deg);margin:0 6px 0 2px;transition:transform .2s}details[open]>summary::before{transform:rotate(45deg) translate(-3px,-3px)}summary .hint{font:400 16px/1.3 var(--fb);letter-spacing:0;color:var(--mute)}.ck small{font-size:16px}.ck label{min-height:60px}.ck b{font-weight:520;line-height:1.45}
@media screen and (max-width:1000px){.grid.tall{grid-template-columns:repeat(3,minmax(0,1fr))}.rest .shot{width:260px;margin-left:calc((100% - 260px)/var(--gaps) - 260px)}}
@media screen and (max-width:700px){.fig span,th,td{font-size:16px}.card,.feed,.feed.pair,.reel,.pair .card1{grid-template-columns:minmax(0,1fr)}.pair .card1 .cap{font-size:17px;padding:16px 20px 20px}.feed{gap:16px}.rest .shot{width:112px;border-radius:10px;margin-left:calc((100% - 112px)/var(--gaps) - 112px)}.rest .shot span{font-size:16px;padding:10px}.shot i{font-size:26px;margin-bottom:6px}.rest.few .shot{margin-left:10px}.phone9{max-width:230px;padding:24px 18px}.phone9 b{font-size:26px}.grid,.grid.tall{grid-template-columns:minmax(0,1fr);gap:30px}.fr{display:grid;grid-template-columns:122px minmax(0,1fr);gap:0 16px;align-items:start}.fr:not(:has(img)){display:block}.fr h3{margin-top:0}.facts{grid-template-columns:minmax(0,1fr);gap:2px}.facts dd{margin-bottom:12px}.btn{width:100%;text-align:center;justify-content:center}.row{margin:12px 0}}
@media print{.row,.btn,.jump,a[href^='#']{display:none!important}.shot i{font-size:11pt;margin:0 0 3px}.top,.key,footer,.rough{font-size:8.4pt}.feed{grid-template-columns:1.5in minmax(0,1fr);gap:0 12px;margin:7px 0 4px}.feed.alone,.feed.pair{grid-template-columns:4in}.pair .card1{grid-template-columns:1.3in minmax(0,1fr)}.pair .card1 .cap{font-size:7.6pt;padding:6px 10px}.card1 .cap,.alone .card1 .cap{font-size:7.6pt;padding:6px 9px 8px}.card1{border-radius:9px}.card1 .dots{padding:5px 0 0}.card1 .dots i{width:4px;height:4px}.rest .shot{width:1.2in;border-radius:6px;margin-left:calc((100% - 1.2in)/var(--gaps) - 1.2in)}.shot span,.rest .shot span{font-size:7.6pt;padding:8px}.reel{grid-template-columns:1.2in minmax(0,1fr);gap:16px;margin:6px 0}.phone9{border-radius:12px;padding:8px}.phone9 b{font-size:10pt}.beats li{font-size:8.6pt;padding:0 0 6px 24px}.beats li:before{width:16px;height:16px;font-size:7.6pt;top:-1px}.beats li:not(:last-child):after{left:7px;top:14px}
.card{padding:8px 0;gap:3px 16px;grid-template-columns:1.6in minmax(0,1fr)}.card.looks{padding:8px 12px;margin-top:8px}.card h2,summary{font-size:11.5pt;margin:0 0 3px;min-height:0}.card h3{font-size:9.4pt;margin:6px 0 2px}.card>div>p,.note,.counts,.file,.fr .alt,.sticker,.facts,.looks li{font-size:8.2pt;margin-bottom:3px}.looks li{padding-top:4px;margin-top:4px}.looks q{font-size:9.4pt;margin:2px 0}.todo ol.do b{font-size:8.8pt}.todo ol.do li{font-size:8.2pt}.sheet .words,.say .words{font-size:8.6pt}.say .words{padding:5px 10px;border-radius:9px}.scroll{max-height:none}.kw{font-size:20pt}.card ol.how{font-size:8.2pt;margin:0 0 5px}.card ol.how li{margin:0 0 2px}.grid,.grid.tall{grid-template-columns:repeat(6,minmax(0,1fr));gap:8px 9px;margin-top:5px}.fr img{border-radius:5px}.fr h3{margin:4px 0 0}.big{font-size:10.5pt}.facts{gap:2px 14px}ol.hooks li{font-size:9pt;padding:3px 0}.ck label{min-height:0}summary::before,.hint{display:none}}
"""

JS = """
function copyByHand(t){var a=document.createElement("textarea");a.value=t;a.setAttribute("readonly","");a.style.position="fixed";a.style.top="0";a.style.opacity="0";
document.body.appendChild(a);a.select();var ok=false;try{ok=document.execCommand("copy")}catch(e){}document.body.removeChild(a);return ok}
var copiedNote=document.getElementById("copied"),noteTimer;
document.querySelectorAll("button[data-copy]").forEach(function(b){b.hidden=false;var label=b.textContent,timer;b.addEventListener("click",function(){
var t=document.getElementById(b.getAttribute("data-copy")).textContent;
function done(ok){b.textContent=ok?"Copied":"Select the words and copy them";b.classList.toggle("done",ok);copiedNote.textContent=ok?"Copied: "+label.replace(/^Copy /,""):"Select the words and copy them";
clearTimeout(timer);timer=setTimeout(function(){b.textContent=label;b.classList.remove("done")},1800);
clearTimeout(noteTimer);noteTimer=setTimeout(function(){copiedNote.textContent=""},4000)}
if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(function(){done(true)},function(){done(copyByHand(t))})}else{done(copyByHand(t))}})});
var folds=document.querySelectorAll("details[data-fold]");if(window.matchMedia("(max-width:700px)").matches){folds.forEach(function(d){d.open=false})}
window.addEventListener("beforeprint",function(){document.querySelectorAll("details").forEach(function(d){d.open=true})});
"""


def s(x):
    """A field as plain text ("" for anything that is not a string)."""
    return x.strip() if isinstance(x, str) else ""


def on_it(it):
    """The words that go on a picture, without the stars that mark an accented word for the image maker."""
    return re.sub(r"\*([^*\n]+)\*", r"\1", "\n".join(s(it.get(k)) for k in ("headline", "text", "body") if s(it.get(k)))) if isinstance(it, dict) else ""


def copy_row(target, name, go=False):
    """One copy button. name is the button's whole label, different for every button on the page."""
    return '<div class="row"><button class="btn{}" type="button" hidden data-copy="{}">{}</button></div>'.format(" go" if go else "", target, E(name))


def nice_date(d):
    try:
        x = datetime.date(*map(int, d.split("-")))
        return "{}, {} {}, {}".format(x.strftime("%A"), x.strftime("%B"), x.day, x.year)
    except (TypeError, ValueError, AttributeError):
        return d


LOOK_NAMES = {"promise": "Possible promise", "keyword": "Comment keyword", "image": "Image", "hooks": "First line of the caption",
         "slides": "Number of slides", "reel-length": "Reel", "rotation": "Offer posts", "link-promise": "Link", "alt-text": "Alt text",
         "link-sticker": "Link sticker", "ghl": "GoHighLevel"}
PROMISE_NOTE = ("This line puts a time frame or a figure on what someone will get. If it reads as a promise of a result, "
                "take out the time frame or the figure.")
STICKER_STEPS = {
    "question": "add a Questions sticker: tap the sticker icon at the top of the screen, then Questions, and type your question on it.",
    "poll": "add a Poll sticker: tap the sticker icon at the top of the screen, then Poll, and type the question and the two answers.",
    "link": "add a Link sticker: tap the sticker icon at the top of the screen, then Link, and paste this address:",
}


def for_member(look):
    """The LOOK lines that belong on the page: notes meant for the assistant (such as adding --log, or the renderer's notes
    about the brand kit and the images) stay in its output."""
    return [x for x in look if x[2] != "log" and "--log" not in x[1] and not x[1].startswith("The image check noted")]


def looks_html(p, look):
    """Every LOOK line for the builder, possible promises first, with the words it is about, in plain words."""
    look = for_member(look)
    if not look:
        return ""
    said = dict(sc.texts(p, ROLES))
    ordered = [x for x in look if x[0] == "promise"] + [x for x in look if x[0] != "promise"]
    n_prom = sum(1 for x in look if x[0] == "promise")
    items = []
    for label, text, place in ordered:
        quote = said.get(place, "")
        where = ", {}".format(place) if quote else ""
        items.append("<li><span class=\"kind\">{}</span>{}{}{}</li>".format(
            E(LOOK_NAMES.get(label, label.capitalize())), E(where), "<q>{}</q>".format(E(quote)) if quote else "<br>",
            E(PROMISE_NOTE if text == sc.NET_LOOK else text)))
    head = "Resolve {} before posting".format("these {} lines".format(len(look)) if len(look) > 1 else "this line")
    lead = ("Nothing here has to change, but each line needs your decision. "
            + ("For each possible promise, reword the line or say in one sentence why it is not a promise. " if n_prom else "")
            + "Tell your assistant what you decided, and it will update this page.")
    return ('<section class="card looks" aria-labelledby="looks-h"><h2 id="looks-h">{}</h2><p>{}</p><ol>{}</ol></section>'
            .format(E(head), E(lead), "".join(items)))


def story_by_hand(found, cx):
    return any(k[0] == "stories" for k in found) and not cx["story"]


def sticker_html(it, n, cx):
    """The steps for a story frame that asks for a sticker (only for frames posted by hand from the app)."""
    out = []
    for kind in sc.stickers(it):
        if kind == "link":
            url = s(it.get("link")) or cx["link"]
            if url:
                tid = "link{}".format(n)
                out.append('<p class="sticker"><b>Before you share frame {}:</b> {} <span class="words" id="{}">{}</span></p>{}'.format(
                    n, E(STICKER_STEPS["link"]), tid, E(url), copy_row(tid, "Copy the link for story frame {}".format(n))))
            else:
                out.append('<p class="sticker"><b>Before you share frame {}:</b> {} the web address of the page you want people to '
                           'visit. No address was found for it yet: ask your assistant to add it to this page.</p>'.format(
                               n, E(STICKER_STEPS["link"][:-1] + ",")))
        else:
            out.append('<p class="sticker"><b>Before you share frame {}:</b> {}</p>'.format(n, E(STICKER_STEPS[kind])))
    return "".join(out)


def figures(p, key, word, found, out_dir, cx=None):
    """One figure per picture: the image, its alt text and a copy button with its own name. With no picture (--no-images),
    the words to put on it instead."""
    out = []
    items = sc.as_list(p.get(key))
    for n, it in enumerate(items, 1):
        f = found.get((key, n))
        alt = s(it.get("alt")) if isinstance(it, dict) else ""
        tid = "alt-{}-{}".format(key, n)
        name = "{} {}".format(word, n) if len(items) > 1 or key != "images" else "the image"
        extra = sticker_html(it, n, cx) if key == "stories" and cx is not None and isinstance(it, dict) else ""
        if f is None:
            wid = "words-{}-{}".format(key, n)
            pic = ('<div class="sheet"><div class="bd"><p class="words" id="{1}">{2}</p></div></div>'
                   '<p class="file" style="margin-top:12px">No picture yet: make this {0} in Canva or your phone\'s Instagram editor with these words.</p>{3}'.format(E(word), wid, E(on_it(it) or alt),
                                                            copy_row(wid, "Copy the words for {}".format(name))))
            file_line = ""
        else:
            rel = os.path.relpath(str(f.resolve()), str(out_dir.resolve())).replace(os.sep, "/")
            pic = '<img src="{}" alt="">'.format(E(urllib.parse.quote(rel, safe="/")))  # its alt text is read once, just below
            file_line = '<p class="file">File: {}</p>'.format(E(f.name))
        name_line = "<h3>{} {}</h3>".format(E(word.capitalize()), n)
        out.append('<figure class="fr">{}<figcaption>{}'
                   '<p class="alt"><b>Alt text:</b> <span id="{}">{}</span></p>{}{}</figcaption></figure>'.format(
                       name_line + pic if f is None else pic, "" if f is None else name_line + file_line, tid, E(alt),
                       copy_row(tid, "Copy alt text for {}".format(name)), extra))
    return "".join(out)


def reel_text(r):
    lines = []
    sec = r.get("seconds")
    if isinstance(sec, (int, float)) and not isinstance(sec, bool):
        lines.append("Length: about {} seconds (30 to 90 holds people best; never over 3 minutes).".format(int(sec)))
    if s(r.get("style")):
        lines.append("Style: " + s(r.get("style")))
    lines.append("First 3 seconds, on screen: " + s(r.get("hook_3s")))
    beats = [s(x) for x in sc.as_list(r.get("beats")) if s(x)]
    if beats:
        lines.append("Beats:")
        lines += ["{}. {}".format(i, b) for i, b in enumerate(beats, 1)]
    on = [s(x) for x in sc.as_list(r.get("on_screen")) if s(x)]
    lines.append("On-screen text (so it works with the sound off):")
    lines += ["{}. {}".format(i, b) for i, b in enumerate(on, 1)]
    if s(r.get("cover")):
        lines.append("Cover text: " + s(r.get("cover")))
    style = s(r.get("style")).lower()
    if r.get("avatar"):
        who = "An avatar, because you chose one. If it is AI-made, turn on the AI label when you post."
    elif style in ("", "on camera"):
        who = "On camera: you, in your own voice. No avatar."
    else:
        who = "Off camera ({}): your own voice, hands or work. No avatar.".format(s(r.get("style")))
    lines.append("Filming and editing: the Video Director. " + who)
    return "\n".join(lines)


def planner_line(cx):
    st = cx["planner"].get("status")
    return ("It is in GoHighLevel Social Planner, scheduled: open it there (Marketing, then Social Planner), check the images, the alt "
            "text on each image, the caption and the time. It goes out by itself at that time." if st == "scheduled" else
            "It is in GoHighLevel Social Planner as a draft: open it there (Marketing, then Social Planner), check the images, the alt "
            "text on each image, the caption and the time, then publish it.")


def keyword_lines(k, cx):
    word = s(k.get("word"))
    if cx["workflow"]:
        return ["Your GoHighLevel workflow answers each {} comment in public and sends the first DM. Do not send a DM by hand as "
                "well: the person would get two private messages, and Meta allows one per comment.".format(word),
                "Build and publish the workflow right after the post is up, and choose this post in it. Answer comments that came "
                "in before it was on by hand: one public reply, and one DM within 7 days of the comment."]
    return ["Reply to each keyword comment in public, then send the first DM by hand. Send the resource only after the person "
            "replies, and tell commenters to check Message Requests."]


def post_checklist(p, found, cx):
    ig = p.get("platform") == "instagram"
    fmt = p.get("format")
    n_pics = sum(1 for k in found if k[0] in ("slides", "images"))
    stories = [it for it in sc.as_list(p.get("stories")) if isinstance(it, dict)]
    items = []
    if found and all(f is None for f in found.values()):
        items.append("Make the pictures first, in Canva or your phone's Instagram editor: one for each slide and story frame "
                     "below, with the words shown under it. Save them to your phone's photos.")
    if cx["planner"]:
        items.append(planner_line(cx) + " Do not post it again from the app.")
        if any(k[0] == "stories" for k in found):
            items.append("The story frames are in Social Planner as one story: check them there." if cx["story"] else
                         "Post the story frames in order from the Instagram app (they are not in Social Planner).")
    elif ig:
        if fmt == "reel":
            items.append("Hand the Reel brief to the Video Director well before posting day, and post the finished Reel with the caption.")
        elif n_pics > 1:
            items.append("Add the {} slides in order, 01 first.".format(n_pics))
            items.append("Add each slide's alt text: Advanced settings, then Write alt text. Each slide has its own. "
                         "(You can also add it later with Edit.)")
        elif n_pics:
            items.append("Add the image.")
            items.append("Add its alt text: Advanced settings, then Write alt text. (You can also add it later with Edit.)")
        if s(p.get("caption")):
            items.append("Paste the caption from your email or note.")
        if any(k[0] == "stories" for k in found):
            items.append("Post the story frames in order. Stories have no alt text field, so the key words are on the frame itself.")
    else:
        items.append("Post the text{} on your Facebook Page.".format(
            " and the {} images in order, 01 first".format(n_pics) if n_pics > 1 else " and the image" if n_pics else ""))
        if n_pics:
            items.append("If Facebook offers an alt text field when you add or edit a photo, paste that image's alt text from this page.")
    if story_by_hand(found, cx):
        for n, it in enumerate(stories, 1):
            for kind in sc.stickers(it):
                step = STICKER_STEPS[kind]
                items.append("Story frame {}: {}".format(n, step + " " + (s(it.get("link")) or cx["link"] or
                                                                          "the address of the page you want people to visit (none on this page yet)")
                                                          if kind == "link" else step))
    if not ig and s(p.get("first_comment")):
        items.append("Social Planner adds the first comment under the post when it is published: check it is there, and do not add it "
                     "again by hand." if cx["planner"] else "Then add the first comment with the link, as soon as the post is up.")
    if not ig and fmt == "reel":
        items.append("Hand the Reel brief to the Video Director well before posting day.")
    if ig and isinstance(p.get("keyword"), dict):
        items += keyword_lines(p["keyword"], cx)
    if p.get("ai_image") or any(isinstance(x, dict) and x.get("ai") for _, _, xs in image_lists(p) for x in xs):
        items.append("This post uses an AI-made image: turn on the AI label when you post, and never remove it.")
    items += ["After posting, answer every other comment within the hour when you can (the workflow already answers the keyword "
              "comments)." if ig and isinstance(p.get("keyword"), dict) and cx["workflow"] else
              "After posting, answer every comment within the hour when you can.",
              "Check Message Requests every day: messages from people who do not follow you land there." if ig else
              "Check the Page inbox and Messenger's message requests every day.",
              "Reply to every DM within 24 hours, one question at a time.",
              "When it is up, tell your assistant \"I posted it\" and paste the link."]
    return "".join('<li><label><input type="checkbox"> <span><b>{}</b></span></label></li>'.format(E(x)) for x in items)


def phone_words(p, cx, found=None):
    """[(label, text)]: every text the builder copies on the phone, in the order they need it. With no pictures (--no-images),
    the words to put on each slide and story frame come first, so the builder can make them on the phone."""
    ig = p.get("platform") == "instagram"
    out = []
    for key, word in (("slides", "slide"), ("images", "image"), ("stories", "story frame")):
        items = sc.as_list(p.get(key))
        for n, it in enumerate(items, 1):
            if found is not None and (key, n) in found and found[(key, n)] is None and isinstance(it, dict):
                if on_it(it):
                    out.append(("Words for {} {}".format(word, n), on_it(it)))
    if not cx["planner"]:
        if s(p.get("caption")):
            out.append(("Caption" if ig else "Post text", s(p.get("caption"))))
        if s(p.get("first_comment")):
            out.append(("First comment", s(p.get("first_comment"))))
        for key, word in (("slides", "slide"), ("images", "image")):
            items = sc.as_list(p.get(key))
            for n, it in enumerate(items, 1):
                if isinstance(it, dict) and s(it.get("alt")):
                    out.append(("Alt text for {}".format("{} {}".format(word, n) if len(items) > 1 or key != "images" else "the image"),
                                s(it.get("alt"))))
    k = p.get("keyword")
    if ig and isinstance(k, dict) and not cx["workflow"]:
        for n, r in enumerate([s(x) for x in sc.as_list(k.get("comment_replies")) if s(x)], 1):
            out.append(("Public reply {}".format(n), r))
        if s(k.get("first_dm")):
            out.append(("First DM", s(k.get("first_dm"))))
        if s(k.get("resource_dm")):
            out.append(("After they reply", s(k.get("resource_dm"))))
    if not cx["story"]:
        for n, it in enumerate(sc.as_list(p.get("stories")), 1):
            if isinstance(it, dict) and "link" in sc.stickers(it) and (s(it.get("link")) or cx["link"]):
                out.append(("Link for story frame {}".format(n), s(it.get("link")) or cx["link"]))
    return out


def words_box(p, cx, found=None):
    words = phone_words(p, cx, found)
    if not words:
        return ""
    block = "\n\n".join("{}:\n{}".format(label.upper(), text) for label, text in words)
    return section("Send these words to your phone",
                   '<p>The copy buttons on this page copy to this computer. To have the words on your phone:</p><ol class="how">'
                   '<li>Click Copy all the words.</li>'
                   '<li>Paste them into an email to yourself, or into a note in a notes app you also have on your phone (Apple Notes, '
                   'Google Keep, OneNote).</li>'
                   '<li>On your phone, open that email or note, and copy each part from there when you need it.</li></ol>'
                   '<div class="sheet"><div class="bd scroll" tabindex="0" role="region" aria-label="All the words"><p class="words" id="all-words">{}</p></div></div>'.format(E(block)),
                   copy_row("all-words", "Copy all the words", True) + '<p class="note">It is plain text, so nothing is lost on the way. Everything is in the order you need it.</p>',
                   "words-to-phone")


def by_hand_pictures(found, cx):
    """The images the builder moves to the phone: all of them, less those already in Social Planner."""
    return {k: f for k, f in found.items()
            if not ((k[0] in ("slides", "images") and cx["planner"]) or (k[0] == "stories" and cx["story"]))}


def phone_box(found, out_dir, ig, cx):
    """Where the images are, and plain steps to get them (and the words) onto a phone (AI Momentum Studio practice)."""
    pics = {k: f for k, f in by_hand_pictures(found, cx).items() if f is not None}
    if not pics:
        return ""
    folders = sorted({os.path.relpath(str(f.resolve().parent), str(out_dir.resolve())).replace(os.sep, "/") for f in pics.values()})
    where = " and ".join("the <b>{}</b> folder next to this page".format(E(x)) if x != "." else "the same folder as this page" for x in folders)
    return section("Getting the images onto your phone",
            '<p>{}The images are in {}. Each one is named under its picture below.</p><ol class="how">'
            '<li>Send them to your phone: AirDrop (iPhone and Mac), Nearby Share (Android), email them to yourself, or put them in a '
            'cloud folder such as iCloud Drive, Google Drive or Dropbox and open it on your phone.</li>'
            '<li>Save each one to Photos (or Gallery).</li>'
            '<li>In {}, {}.</li>'
            '<li>For the words, open the email or note you sent yourself (above) and copy each part from there.</li></ol>'.format(
                "Only the story frames go to your phone: the slides and images are already in Social Planner. " if cx["planner"] else "",
                where, "Instagram" if ig else "Facebook",
                "pick them in order: 01 first, then 02, and so on" if len(pics) > 1 else "pick it from your photos"), sid="images-to-phone")


def todo_box(p, found, cx):
    """The short "What to do today" box at the top, with jump links."""
    ig = p.get("platform") == "instagram"
    plat = "Instagram" if ig else "Facebook"
    steps = ['Read the words below and make them sound like you. <a href="#post-words">Go to the words</a>']
    if cx["planner"]:
        steps.append(E(planner_line(cx)) + " To change a word, change it in Social Planner itself: this page is for checking.")
        if story_by_hand(found, cx):
            steps.append('Send the story frames{} to your phone, then post the story from the {} app. '
                         '<a href="#{}">Go to the phone steps</a>'.format(
                             " and the words" if phone_words(p, cx) else "", plat,
                             "words-to-phone" if phone_words(p, cx) else "images-to-phone"))
    elif p.get("format") == "reel" and ig:
        steps.append("Hand the Reel brief to the Video Director, then post the finished Reel with the caption.")
        steps.append('Send the caption to your phone. <a href="#words-to-phone">Go to the phone steps</a>')
    elif found and all(f is None for f in found.values()):
        steps.append('Send the words to your phone. <a href="#words-to-phone">Go to the phone steps</a>')
        steps.append("Make each picture in Canva or the {} editor from its words, then post from the {} app, one step at a time.".format(
            "Instagram" if ig else "Facebook", plat))
    else:
        steps.append('Send the words and the images to your phone. <a href="#words-to-phone">Go to the phone steps</a>')
        steps.append("Post from the {} app, one step at a time.".format(plat))
    if ig and isinstance(p.get("keyword"), dict):
        if cx["workflow"]:
            steps.append(E("Not built the GoHighLevel workflow for this keyword yet? Build and publish it right after the post is up "
                           "(the steps are in the checklist). Until it is on, answer each comment by hand: one public reply, and one DM "
                           "within 7 days of the comment."))
        steps.append(E(keyword_lines(p["keyword"], cx)[0]))
    steps.append('Tick off the posting checklist as you go. <a href="#checklist">Go to the checklist</a>')
    return ('<section class="card all todo" aria-labelledby="todo-h"><h2 id="todo-h">What to do today</h2><ol class="do{}">{}</ol></section>'
            .format(" first" if len(steps) != 2 else "", "".join("<li>{}</li>".format(re.sub(r"^(.*?)(?= <a |$)", r"<b>\1</b>", x, count=1, flags=re.S)) for x in steps)))


def section(title, right, left="", sid="", cls=""):
    """One part of the page: its name and its button on the left, what it holds on the right."""
    return '<section class="card{}"{}><div><h2>{}</h2>{}</div><div>{}</div></section>'.format(
        " " + cls if cls else "", ' id="{}"'.format(sid) if sid else "", E(title), left, right)


def said(text, tid="", us=False):
    """A message the way it arrives: tid makes it one that a button can copy."""
    return '<div class="say{}"><p class="words"{}>{}</p></div>'.format(" us" if us else "", ' id="{}"'.format(tid) if tid else "", E(text))


def picture(p, found, out_dir):
    """The post as people will meet it: the first picture and the first lines of the words, then the rest of the pictures. Built
    from the post's own pictures and words. The pictures are described, one by one, further down, so this is hidden from a screen reader."""
    r, tiles = p.get("reel"), []
    if p.get("format") == "reel" and isinstance(r, dict):
        beats = [s(x) for x in sc.as_list(r.get("beats")) if s(x)]
        return '<div class="reel" aria-hidden="true"><div class="phone9"><b>{}</b></div>{}</div>'.format(
            E(s(r.get("hook_3s"))), '<ol class="beats">{}</ol>'.format("".join("<li>{}</li>".format(E(x)) for x in beats)) if beats else ""), "The first three seconds, on screen, then the beats in order."
    for key in ("slides", "images"):
        for n, it in enumerate(sc.as_list(p.get(key)), 1):
            if (key, n) not in found or not isinstance(it, dict):
                continue
            f, words = found[(key, n)], on_it(it) or s(it.get("alt"))
            if f is None:
                tiles.append('<div class="shot"><span>{}{}</span></div>'.format("<i>{}</i>".format(n) if n > 1 else "", E(words[:150] + ("..." if len(words) > 150 else ""))))
            else:
                rel = urllib.parse.quote(os.path.relpath(str(f.resolve()), str(out_dir.resolve())).replace(os.sep, "/"), safe="/")
                tiles.append('<div class="shot" data-say="{}" style="background-image:url({})"></div>'.format(E(words), E(rel)))
    cap = s(p.get("caption"))
    if not tiles and not cap:
        return "", ""
    most = 130 if len(tiles) > 1 else 420                     # what fits beside or under the picture; the whole text is further down
    short = cap if len(cap) <= most else cap[:most].rsplit(" ", 1)[0].rstrip() + " ..."
    dots = '<div class="dots">{}</div>'.format("<i></i>" * len(tiles)) if len(tiles) > 1 else ""
    text = '<div class="cap">{}</div>'.format(E(short)) if short else ""
    fb = p.get("platform") != "instagram"
    card = '<div class="card1">{}</div>'.format((text if fb else "") + (tiles[0] if tiles else "") + dots + ("" if fb else text))
    rest = tiles[1:]
    return ('<div class="feed{}" aria-hidden="true">{}{}</div>'.format(
        "" if rest else " pair" if tiles else " alone", card,
        '<div class="rest{}" style="--gaps:{}">{}</div>'.format(" few" if len(rest) < 3 else "", max(1, len(rest) - 1), "".join(rest)) if rest else ""),
        "Slide 1 with the start of the caption, then the other slides in order." if rest else "")


def headline(p, notes, found, cx):
    """What the builder has in front of them, as a sentence: a decision to make, a post to check, a brief to hand over, or a post to make theirs."""
    thing = "{} {}".format("Instagram" if p.get("platform") == "instagram" else "Facebook", FORMAT_NAMES.get(str(p.get("format")), "post"))
    if [x for x in notes if x[0] != "image"]:
        return ("One line needs" if len(notes) == 1 else "{} lines need".format(len(notes))) + " your decision before you post.", "warn"
    if cx["planner"]:
        return "Your {} is {} Social Planner. Check it there{}.".format(thing, "scheduled in" if cx["planner"].get("status") == "scheduled" else "waiting in",
                                                                       "" if cx["planner"].get("status") == "scheduled" else ", then publish it"), "calm"
    if p.get("format") == "reel":
        return "Your {} brief is ready for the Video Director.".format("Reel" if p.get("platform") == "instagram" else "Facebook Reel"), "calm"
    if found and all(f is None for f in found.values()):
        return "The words are ready. The pictures are yours to make.", "calm"
    return "Your {} is ready. Make it sound like you.".format(thing), "ok"


def build(p, look, found, out_dir, cx):
    ig = p.get("platform") == "instagram"
    plat = "Instagram" if ig else "Facebook"
    fmt = str(p.get("format"))
    cap = p.get("caption") if isinstance(p.get("caption"), str) else ""
    notes = for_member(look)
    art, key = picture(p, found, out_dir)
    clean = "" if notes else "The checker found nothing to fix or look at. It is a backstop: read every word as yours before you post."
    top, tone = headline(p, notes, found, cx)
    o = [hero("{} {}".format(plat, FORMAT_NAMES.get(fmt, fmt)), "", nice_date(str(p.get("date"))), top, s(p.get("topic")) or s(p.get("angle")), tone, DRAFT, art,
              " ".join(x for x in (key, clean) if x)), '<main class="in">']
    o.append(looks_html(p, look))
    o.append(todo_box(p, found, cx))
    o.append(words_box(p, cx, found))
    o.append(phone_box(found, out_dir, ig, cx))

    o.append('<div id="post-words"></div>')
    if cap.strip():
        counts = ("{:,} of 2,200 characters. {} of 5 hashtags.".format(len(cap), len(sc.hashtags(cap))) if ig else
                  "{:,} characters. {} of 3 hashtags (or none) for Facebook.".format(len(cap), len(sc.hashtags(cap))))
        o.append(section("Caption" if ig else "Post text", '<div class="sheet"><div class="bd"><p class="words" id="caption">{}</p></div></div>'.format(E(cap.strip())),
                         ("" if ig else '<p class="note">Plainer, for a Facebook Page.</p>') + '<p class="counts">{}</p>'.format(counts)
                         + copy_row("caption", "Copy the caption" if ig else "Copy the post text", True)))
    fc = s(p.get("first_comment"))
    if fc and cx["planner"]:
        o.append(section("First comment", said(fc, us=True), '<p class="note">Social Planner posts this comment under the post when it is published. '
                         'Do not add it again by hand. It is here so you can check it.</p>'))
    elif fc:
        o.append(section("First comment", said(fc, "first-comment", True), '<p class="note">Add it as soon as the post is up.</p>' + copy_row("first-comment", "Copy the first comment")))

    k = p.get("keyword")
    if ig and isinstance(k, dict):
        replies = [s(x) for x in sc.as_list(k.get("comment_replies")) if s(x)]
        part = []
        if cx["workflow"]:
            note = ("For: {}. Your GoHighLevel workflow sends the first DM, and the resource after the person replies. Do not send "
                    "either by hand: they would get two private messages.".format(s(k.get("resource"))))
            for key, title in (("first_dm", "First DM (your workflow sends this)"), ("resource_dm", "After they reply (your workflow sends this)")):
                if s(k.get(key)):
                    part.append("<h3>{}</h3>{}".format(title, said(sc.auto_first_dm(k.get(key)) if key == "first_dm" else s(k.get(key)))))
            part.append('<p class="note" style="margin-top:26px">Your workflow also posts the public replies below; they are here so you can check them.</p>')
            part += ["<h3>Public comment reply {}</h3>{}".format(n, said(r, us=True)) for n, r in enumerate(replies, 1)]
        else:
            note = "For: {}. Send the first DM by hand; the resource goes out only after the person replies.".format(s(k.get("resource")))
            for key, title, name in (("first_dm", "First DM", "Copy the first DM"), ("resource_dm", "After they reply", "Copy the message after they reply")):
                if s(k.get(key)):
                    part.append("<h3>{}</h3>{}{}".format(title, said(s(k.get(key)), "kw-" + key), copy_row("kw-" + key, name)))
            part += ["<h3>Public comment reply {}</h3>{}{}".format(n, said(r, "kw-reply{}".format(n), True), copy_row("kw-reply{}".format(n), "Copy public reply {}".format(n)))
                     for n, r in enumerate(replies, 1)]
        o.append(section("The comment keyword", "".join(part), '<p class="kw">{}</p><p class="note">{}</p>'.format(E(s(k.get("word"))), E(note))))

    for key, word, title in (("slides", "slide", "Carousel slides, in order"), ("images", "image", "The image")):
        if any(k2[0] == key for k2 in found):
            o.append('<section class="card all pics" id="{}"><h2>{}</h2>{}<div class="grid">{}</div></section>'.format(
                key, title, '<p class="note">These are in Social Planner already. They are here so you can check them.</p>' if cx["planner"] else "",
                figures(p, key, word, found, out_dir)))
    if any(k2[0] == "stories" for k2 in found):
        o.append('<section class="card all pics" id="stories"><h2>Story frames</h2><p class="note" style="max-width:76ch">{}Instagram has no alt text field on '
                 'Stories, so the key words go on the frame itself. The alt text below is for your records and for any repost of the image.</p>'
                 '<div class="grid tall">{}</div></section>'.format(
                     "These are in Social Planner as one story. " if cx["story"] else "",
                     figures(p, "stories", "story frame", found, out_dir, None if cx["story"] else cx)))

    r = p.get("reel")
    if isinstance(r, dict) and r:
        o.append('<section class="card all"><details open{}><summary>Reel brief for the Video Director</summary><p class="note">Say '
                 '"make me a content video" and share this brief. The Video Director films and edits; nothing is posted for you.</p>'
                 '<div class="sheet"><div class="bd"><p class="words" id="reel">{}</p></div></div>{}</details></section>'.format(
                     "" if fmt == "reel" else " data-fold", E(reel_text(r)), copy_row("reel", "Copy the Reel brief")))

    if s(p.get("share_check")):
        o.append(section("Who would they send this to?", '<p class="big">{}</p>'.format(E(s(p.get("share_check"))))))
    o.append('<section class="card all" id="checklist"><details open><summary>Posting checklist <span class="hint">(tap to open or close)</span>'
             '</summary><ul class="ck">{}</ul></details></section>'.format(post_checklist(p, found, cx)))

    kind = {"value": "A helpful post (not an offer)", "offer": "An offer post"}.get(p.get("kind"), s(p.get("kind")))
    facts = [("What it is about", s(p.get("topic"))), ("The point it makes", s(p.get("angle"))), ("Theme", s(p.get("pillar"))),
             ("Taken from", s(p.get("based_on"))), ("Kind of post", kind)]
    about = '<dl class="facts">{}</dl>'.format("".join("<dt>{}</dt><dd>{}</dd>".format(k3, E(v)) for k3, v in facts if v))
    hooks = sc.as_list(p.get("hooks"))
    if hooks:
        ch = p.get("hook_chosen")
        about += '<h3>Three first lines to choose from</h3><ol class="hooks">{}</ol>'.format("".join(
            '<li{}>{}{}</li>'.format(' class="on"' if i == ch else "", E(s(h)), '<span class="chosen">Chosen</span>' if i == ch else "") for i, h in enumerate(hooks)))
    o.append(section("About this post", about))
    o.append(footer("This page is a file on your own computer: it sends nothing and posts nothing, "
                    "and nothing on it promises followers, reach, sales or clients. You post it yourself, after you make it sound like you.")
             + '</main><p class="vh" role="status" id="copied"></p>')
    # This page brings its own copy script: one status line says what was copied, and nothing is kept in the browser.
    done = page("Today's {} post, {}".format(plat, p.get("date")), "".join(x for x in o if x), "en", JS, CSS_POST).replace(SCRIPT, "", 1)
    return done.replace("<body>", '<body data-no-images="1">', 1) if found and all(f is None for f in found.values()) else done


# --- the command ---------------------------------------------------------------------------------------------------

def usage(msg):
    print(msg)
    print("NEXT: Run: python3 social_today.py build social/posts/<id>.json social/Today-<id>.html --log social/log.json "
          "(add --no-images when this computer cannot make pictures)")
    return 2


def main(argv):
    a = list(argv)
    log = None
    no_images = "--no-images" in a
    a = [x for x in a if x != "--no-images"]
    if "--log" in a:
        i = a.index("--log")
        if i + 1 >= len(a):
            return usage("--log needs the log file, usually social/log.json.")
        log = a[i + 1]
        del a[i:i + 2]
    if not a or a[0] not in ("check", "build") or (a[0] == "check" and len(a) != 2) or (a[0] == "build" and len(a) != 3):
        return usage("Usage: social_today.py check POST.json [--log FILE] [--no-images] | build POST.json OUT.html [--log FILE] [--no-images]")
    cmd, post = a[0], Path(a[1])
    out = Path(a[2]) if cmd == "build" else None
    if out is not None and out.suffix.lower() != ".html":
        return usage("The page must end in .html, usually social/Today-<id>.html (the post's id, like 2026-12-08-ig).")
    p, problem = sc.load(str(post))
    if problem == "missing":
        return usage("No such file: {}".format(post))
    if problem == "unreadable":
        return usage("Cannot read {}: it is a folder or cannot be opened. Give the post's .json file.".format(post))
    fix, look = [], []
    if problem:
        fix.append(("post", problem.split(": ", 1)[1], post.name))
    else:
        try:
            fix, look = checker(p, post.name, log)
        except ValueError as e:
            return usage(str(e))
    found = {}
    if not problem:
        root = social_root(post)
        if no_images:
            found = {(key, n): None for key, _, items in image_lists(p) for n, _ in enumerate(items, 1)}
            if found:
                look.append(("image", "No pictures on this page: make each slide and story frame in Canva or your "
                             "phone's Instagram editor with the words shown under it, then add its alt text when you post.", "images"))
        else:
            found = image_problems(p, root, [root, post.resolve().parent], fix, look)
    cx = None if problem else context(p, social_root(post), log)
    if cx is not None:
        look += context_notes(p, social_root(post), log, cx)
    again = "python3 social_today.py {} {}{}{}".format(cmd, " ".join(a[1:]), " --log " + log if log else "", " --no-images" if no_images else "")
    head = "Today's page for {}: {}.".format(post.name, sc.summary(p) if p else "unreadable")
    if fix:
        return sc.report(head + " Not built." if cmd == "build" else head, fix, look,
                         "Fix the first line above ({}), then run: {}".format(fix[0][0], again))
    if cmd == "check":
        nxt = ("Resolve each LOOK line with the builder (every possible promise first), then build: "
               if look else "Build the page: ") + "python3 social_today.py build {} social/Today-{}.html{}{}".format(
            a[1], s(p.get("id")) or post.stem, " --log " + log if log else "", " --no-images" if no_images else "")
        return sc.report(head, fix, look, nxt)
    if out.is_dir():
        return usage("{} is a folder. Give the page a file name ending in .html, usually social/Today-<id>.html.".format(out))
    tmp = out.with_name("." + out.name + ".part")
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(build(p, look, found, out.parent, cx), encoding="utf-8")
        os.replace(str(tmp), str(out))
    except OSError as e:
        try:
            tmp.unlink()
        except OSError:
            pass
        return usage("Cannot write {} ({}). Choose a folder you can write to, usually social/Today-<id>.html.".format(
            out, e.strerror or "the folder cannot be used"))
    nxt = "Open {} with the builder (double-click it, or offer to open it for them). {}It is a draft: they edit, then post.".format(
        out.resolve(), "Resolve every line at the top first. " if look else "")
    sc.report("Wrote {} for {}: {}.".format(out, post.name, sc.summary(p)), fix, look, nxt)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
