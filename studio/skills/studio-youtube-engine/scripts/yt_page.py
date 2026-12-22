#!/usr/bin/env python3
"""YouTube Engine pages: the publish page for one video, the calendar page with its calendar file, and the two hand-off files.

Local only: nothing here goes online, and no page it writes calls out. The builder uploads, publishes and pins by hand; a
page only holds the checked words with copy buttons and the YouTube Studio steps in screen order.

Commands (run from the folder that holds the Studio File):
  build youtube/packs/<id>.json [youtube/Publish-<id>.html]      the publish page for a long video
  build youtube/shorts/<id>.json [youtube/Publish-<id>.html]     the publish page for a Short
  calendar [youtube/calendar.json]         youtube/Calendar.html and one calendar file, youtube/YouTube-<yyyy-mm>.ics
  brief youtube/packs/<id>.json [--date D] youtube/handoff/video-director-<id>.md, the brief for the Video Director
  reel youtube/shorts/<id>.json [--date D] youtube/handoff/social-engine-<id>.md, the hand-off for the Social Engine (Reels)
build, brief and reel also take --file, --channel, --plan and --log, as yt_check.py does; calendar takes --plan.

Every command runs the checker first and writes nothing while a FIX line is left. Every LOOK line still open is shown on
the page in plain words (no rule label, no id, no field name). Each "Paste the ..." step carries its own copy button. yt_check.py
brief compares a hand-off file, line for line, with what this script writes for it, so a line added by hand is seen. Every step line on a page comes from the STEPS table below, and each entry there carries the
source tag found in references/publish-steps.md. What is not confirmed is worded "confirm on your screen", with no click path.

Output: FIX lines, LOOK lines, totals, one NEXT line. Exit 0 written, 1 something to fix (nothing written), 2 bad command.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
for _s in (sys.stdout, sys.stderr):  # a Windows pipe writes cp1252, which cannot print every character in a title
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
import calendar as month_days, datetime, json, os, re  # noqa: E402
from pathlib import Path  # noqa: E402

VERSION = "1.3"
PY = "py" if os.name == "nt" else "python3"
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import yt_check as yc  # noqa: E402
except ImportError:
    yc = None
if getattr(yc, "VERSION", None) != VERSION:
    print("yt_check.py is missing beside this script, or it is from another version of the YouTube Engine. Nothing was changed.")
    print("NEXT: Set up the YouTube Engine on this computer again (SKILL.md, Set up on this computer), then run this again.")
    sys.exit(2)

FOLDER = "youtube"
LABEL = "Draft, edit before publishing."
FOOTER = "This page is a file on your own computer. It sends nothing and changes nothing. Nothing on it promises results."
LAST = 'Then tell your assistant: "I published it on YouTube".'
TIMELINE = "Plan on 6 to 12 months and 30 to 50 videos before judging. Nothing on this page promises a result."
OPTIONS = ("--file", "--channel", "--plan", "--log", "--date")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
STAGE_WORDS = yc.STAGE_WORDS  # a target stage in the words a builder reads (topic-system.md, section 5)
# Where a note at the top of a page points, in the builder's words (never a field name).
WHERE_WORDS = {"stage": "who the video is for", "slots": "the calendar", "shorts": "the Shorts planned from this video", "titles": "the title options",
               "publish_date": "the publish date", "seconds": "the length", "disclosure": "your disclosure answers", "master": "the video file",
               "reels": "Instagram", "feature_access": "your channel's feature access", "question": "the question", "related_video": "the related video",
               "the log": "your record of comments", "text": "the reply"}
SCREEN_NOTE = ("In screen order. Every click is yours. These screen names are in English; if your YouTube Studio is in another language, the names differ: "
               "confirm on your screen.")
LINK_NOTE = "The long ending on your link is how a sign-up is traced to this video. Paste the link whole."
STATUS_WORDS = {"planned": "planned", "filmed": "filmed", "ready": "ready to upload", "published": "published", "moved": "moved"}

# Source tags. Each one is in references/publish-steps.md, word for word.
T_UPLOAD = "YouTube official: Help, Upload videos, read Dec 2026"
T_ACCESS = "YouTube official: Help, Feature access, read Dec 2026"
T_CHAPTERS = "YouTube official: Help, Video chapters, read Dec 2026"
T_THUMB = "YouTube official: Help, Add video thumbnails, read Dec 2026"
T_AI = "YouTube official: Help, Disclosing altered or synthetic content, read Dec 2026"
T_PAID = "YouTube official: Help, Paid product placements and endorsements, read Dec 2026"
T_KIDS = "YouTube official: Help, Made for kids, read Dec 2026"
T_END = "YouTube official: Help, End screens, read Dec 2026"
T_CAPS = "YouTube official: Help, Supported subtitle files, read Dec 2026"
T_RELATED = "YouTube official: Help, Related video on Shorts, read Dec 2026"
T_SHORTS = "YouTube official: Help, Three-minute Shorts, read Dec 2026"
T_LINKS = "YouTube official: Help, External links, read Dec 2026"
T_COMMENTS = "YouTube official: Help, Comment settings, read Dec 2026"
T_TIKTOK = "TikTok official: Content Sharing Guidelines, read Dec 2026"
T_FTC = "FTC official: Endorsement Guides, What People Are Asking, read Dec 2026"
T_NOT = "AI Momentum Studio research, Dec 2026: not confirmed; confirm on your screen"
T_OURS = "AI Momentum Studio research, Dec 2026: practice"

# Every step line on a page: key, which video it is for (long, short or both), when (upload or after), the Studio
# screen, the words (with {names} filled from the pack), and where the step comes from.
STEPS = [
    ("start", "long", "upload", "Create, then Upload videos", "In YouTube Studio, click Create, then Upload videos, and choose the finished video file.", (T_UPLOAD,)),
    ("start-short", "short", "upload", "Create, then Upload videos",
     "In YouTube Studio, click Create, then Upload videos, and choose the clean vertical file from the Video Director. It is the same file you use everywhere.", (T_UPLOAD,)),
    ("is-short", "short", "upload", "Create, then Upload videos",
     "A square or vertical video of up to 3 minutes becomes a Short by itself. There is no setting to switch.", (T_SHORTS,)),
    ("title", "both", "upload", "Details", "Paste the title.", (T_UPLOAD,)),
    ("description", "long", "upload", "Details", "Paste the description. The chapters and your link are already in it.", (T_UPLOAD,)),
    ("link-plain", "long", "upload", "Details",
     "Until your channel has advanced feature access, the link in your description shows as plain text, not a link a viewer can click. "
     "Say in the video that it is also the first link on your channel page.", (T_LINKS, T_ACCESS)),
    ("chapters", "long", "upload", "Details",
     "Leave the chapter lines as they are: the first at 00:00, at least three, each at least 10 seconds. YouTube reads the chapters from them.", (T_CHAPTERS,)),
    ("chapters-access", "long", "upload", "Details",
     "Chapters come with advanced feature access. Until your channel has it, the lines may show only as a plain list of times: confirm on your screen.", (T_ACCESS, T_NOT)),
    ("description-short", "short", "upload", "Details",
     "Paste the description. It holds no web address on purpose: a link in a Short's description or comments is not clickable.", (T_UPLOAD, T_LINKS)),
    ("thumbnail", "long", "upload", "Details",
     "Upload the thumbnail picture: 16:9, at least 640 pixels wide, JPG or PNG, at most 50 MB. A custom thumbnail needs a channel verified by phone.", (T_THUMB, T_ACCESS)),
    ("playlist", "long", "upload", "Details", "Add the video to the playlist: {playlist}.", (T_UPLOAD,)),
    ("audience", "both", "upload", "Details", "Under Audience, answer the made for kids question: {kids}.", (T_UPLOAD, T_KIDS)),
    ("audience-channel", "both", "upload", "Details",
     "If YouTube Studio does not ask, the answer may be set once for the whole channel. Where that setting sits: confirm on your screen.", (T_NOT,)),
    ("show-more", "both", "upload", "Show more", "Click Show more.", (T_UPLOAD,)),
    ("paid", "both", "upload", "Show more", "Paid promotion: {paid}.", (T_UPLOAD, T_PAID)),
    ("altered", "both", "upload", "Show more", "Altered content: answer {ai}.", (T_UPLOAD, T_AI)),
    ("tags", "long", "upload", "Show more", "Paste the tags.", (T_UPLOAD,)),
    ("comments", "both", "upload", "Show more", "Comments and ratings: check the comment setting is the one you chose for the channel ({comments}).", (T_UPLOAD, T_COMMENTS)),
    ("subtitles", "long", "upload", "Video elements", "Add subtitles: upload the caption file{caption_file}. A plain .srt file is accepted.", (T_UPLOAD, T_CAPS)),
    ("end-screen", "long", "upload", "Video elements",
     "Add the end screen: {end}. It shows in the last 5 to 20 seconds of the video.", (T_UPLOAD, T_END)),
    ("checks", "both", "upload", "Checks",
     "Read what the Checks screen says about copyright. If it names a claim, stop and tell your assistant before you publish.", (T_UPLOAD,)),
    ("visibility", "both", "upload", "Visibility",
     "Choose Public to publish now, or Schedule and set {when}. A scheduled video stays private until that time. This choice and this click are yours.", (T_UPLOAD,)),
    ("pin", "long", "after", "After it is published",
     "Paste the pinned comment as a comment on your own video, then pin it. Where the pin control sits: confirm on your screen.", (T_NOT,)),
    ("pin-access", "long", "after", "After it is published",
     "Pinning a comment needs advanced feature access, " + yc.ACCESS_IS + ". Until your channel has it, post the comment without pinning it; "
     "a link in it shows as plain text.", (T_ACCESS, T_LINKS)),
    ("playlist-check", "long", "after", "After it is published", "Check the video sits in the playlist: {playlist}.", (T_OURS,)),
    ("end-check", "long", "after", "After it is published", "Play the last 20 seconds once and check the end screen shows what you chose.", (T_OURS,)),
    ("related-long", "long", "after", "After it is published",
     "When each Short from this video is published: in YouTube Studio open Content, open the Short, and set Related video to this video.", (T_RELATED,)),
    ("captions-check", "long", "after", "After it is published", "Read the captions once and correct names and trade terms{terms}.", (T_OURS,)),
    ("related", "short", "after", "After it is published",
     "In YouTube Studio open Content, open this Short, and set Related video to: {long_title}. Do it once that long video is public.", (T_RELATED,)),
    ("related-access", "short", "after", "After it is published",
     "The related video on a Short needs advanced feature access, " + yc.ACCESS_IS + ". Until your channel has it, say in the Short that the full video is on "
     "your channel.", (T_ACCESS,)),
    ("reels", "short", "other", "Instagram",
     "For Instagram: say \"Write my Reel\" in the Social Engine and give it this file: {reel_file}. It writes the caption and the cover; you upload the same clean file by hand.", (T_OURS,)),
    ("tiktok", "short", "other", "TikTok",
     "For TikTok: upload the same clean file in the TikTok app by hand and paste the TikTok caption. Never use a copy downloaded from another app.", (T_OURS,)),
    ("tiktok-label", "short", "other", "TikTok",
     "A business posting about its own offer turns on the commercial content setting and picks Your brand. Where it sits in the app: confirm on your screen.", (T_TIKTOK, T_NOT)),
]
# The six disclosure answers: what is asked, the Studio screen where the builder gives the answer, and the source.
DISCLOSE = [
    ("ai_altered", "AI-made or altered content", "Details, Show more, Altered content", (T_UPLOAD, T_AI)),
    ("testimonials_results", "Testimonials and results", "Not a YouTube Studio setting. It is said in the video itself.", (T_FTC,)),
    ("music", "Music", "Checks: the copyright check runs there.", (T_UPLOAD,)),
    ("client_release", "Client release", "Not a YouTube Studio setting. The release stays in your own files.", (T_OURS,)),
    ("paid_promotion", "Paid promotion", "Details, Show more, Paid promotion. It is also said in the video itself.", (T_UPLOAD, T_PAID, T_FTC)),
    ("made_for_kids", "Made for kids", "Details, Audience", (T_UPLOAD, T_KIDS)),
]
MUSIC_WORDS = {"none": "No music", "youtube-audio-library": "From the YouTube Audio Library", "licensed": "Licensed", "other": "From another source"}
RELEASE_WORDS = {"no-clients": "No clients appear", "on-file": "A release is on file", "not-yet": "No release yet"}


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


def s(x):
    return x.strip() if isinstance(x, str) else ""


def obj(d, key):
    v = d.get(key) if isinstance(d, dict) else None
    return v if isinstance(v, dict) else {}


# --- the page's own parts, on the shared look ---------------------------------------------------------------------------------

CSS_TUBE = """
body{overflow-wrap:anywhere}.top,.key,footer{font-size:16px}.key{color:var(--ink2);max-width:76ch}.rough{font-size:16px}
.tube{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:26px 46px;align-items:center;margin:28px 0 12px}
.screen{position:relative;aspect-ratio:16/9;border-radius:20px;overflow:hidden;display:flex;align-items:center;padding:0 7% 5%;background:radial-gradient(90% 120% at 12% 0%,color-mix(in srgb,var(--blue) 70%,#0b1020),transparent 65%),radial-gradient(80% 110% at 100% 100%,color-mix(in srgb,var(--cyan) 34%,#0b1020),transparent 60%),#0c1330;box-shadow:0 0 0 1px var(--line),0 50px 120px -46px var(--cyan)}.screen b{font:760 clamp(32px,5.2vw,68px)/1 var(--fh);letter-spacing:-.045em;color:#fff;text-wrap:balance;overflow-wrap:anywhere;max-width:11em}
.seek{position:absolute;left:16px;right:16px;bottom:16px;display:flex;gap:3px}.seek i{height:7px;border-radius:9px;background:var(--k);min-width:5px}.len{position:absolute;right:16px;bottom:34px;font-size:16px;font-weight:600;color:#fff;background:rgba(5,8,18,.82);border-radius:7px;padding:4px 10px}
.chap{list-style:none;margin:0;padding:0}.chap li{display:grid;grid-template-columns:12px 62px minmax(0,1fr);gap:0 14px;align-items:baseline;padding:13px 0;border-top:1px solid var(--line);font-size:19px;line-height:1.3;color:var(--ink);overflow-wrap:anywhere}.chap li:first-child{border-top:0}.chap i{width:12px;height:12px;border-radius:50%;background:var(--k)}.chap span{color:var(--mute);font-size:17px}
.cutpic{display:grid;grid-template-columns:minmax(0,270px) minmax(0,1fr);gap:28px 58px;align-items:center;margin:28px 0 14px}.phone9{aspect-ratio:9/16;border-radius:38px;padding:30px 24px;display:flex;align-items:center;justify-content:center;text-align:center;background:linear-gradient(170deg,color-mix(in srgb,var(--blue) 60%,#0b1020),#0b1020 70%);box-shadow:0 0 0 7px #1a2340,0 0 0 8px var(--line),0 40px 110px -40px var(--cyan)}.phone9 b{font:740 34px/1.08 var(--fh);letter-spacing:-.035em;color:#fff;overflow-wrap:anywhere}
.beats{list-style:none;margin:0;padding:0;counter-reset:b}.beats li{counter-increment:b;position:relative;padding:0 0 24px 58px;font-size:21px;line-height:1.35;color:var(--ink);overflow-wrap:anywhere}.beats li:before{content:counter(b);position:absolute;left:0;top:-4px;width:36px;height:36px;border-radius:50%;display:grid;place-items:center;font:700 17px/1 var(--fh);background:var(--bg2);color:var(--cyan);box-shadow:inset 0 0 0 2px var(--cyan);z-index:1}.beats li:not(:last-child):after{content:"";position:absolute;left:17px;top:30px;bottom:0;width:2px;background:linear-gradient(var(--cyan),var(--blue))}.beats li:last-child{padding-bottom:0}
.from{margin:36px 0 0;color:var(--ink2);font-size:17px}.from div{position:relative;height:16px;border-radius:9px;background:var(--glass);box-shadow:inset 0 0 0 1px var(--line);margin-bottom:12px}.from i{position:absolute;top:0;bottom:0;min-width:9px;border-radius:9px;background:linear-gradient(90deg,var(--blue),var(--cyan));box-shadow:0 0 26px var(--cyan)}
.months{display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));gap:34px 44px;margin:28px 0 14px}.mo b{display:block;font:680 22px/1.2 var(--fh);letter-spacing:-.02em;margin-bottom:12px}.days{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:5px}.days span{aspect-ratio:1;border-radius:11px;display:grid;place-items:center;font-size:16px;color:var(--mute);min-width:0}.days em{font-style:normal;font-size:14px;color:var(--mute);text-align:center;padding-bottom:3px}
.days .long{background:linear-gradient(150deg,var(--cyan),color-mix(in srgb,var(--cyan) 62%,var(--blue)));color:#070a14;font-weight:720;box-shadow:0 14px 36px -14px var(--cyan)}.days .short{background:color-mix(in srgb,var(--c2) 26%,transparent);color:var(--ink);box-shadow:inset 0 0 0 1.5px var(--c2)}.days .film{background:color-mix(in srgb,var(--gold) 20%,transparent);color:var(--ink);box-shadow:inset 0 0 0 1.5px var(--gold)}.days .moved{box-shadow:inset 0 0 0 1.5px var(--line);text-decoration:line-through}
.one .days{gap:7px}.one .days span{aspect-ratio:auto;min-height:104px;display:block;padding:10px 12px;font-size:16px;font-weight:650}.one .days span small{display:block;font-size:14.5px;line-height:1.25;font-weight:560;margin-top:5px;overflow-wrap:anywhere;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}.lg{display:flex;flex-wrap:wrap;gap:8px 26px;color:var(--ink2);font-size:16px;margin:0 0 4px}.lg i{display:inline-block;width:14px;height:14px;border-radius:5px;margin-right:9px;vertical-align:-1px;background:var(--k)}
.card{display:grid;grid-template-columns:minmax(0,250px) minmax(0,1fr);gap:14px 48px;padding:clamp(30px,4vw,46px) 0;border-bottom:1px solid var(--line);align-items:start}.card h2{margin:0;font-size:clamp(23px,2.5vw,28px)}.card h3{margin:26px 0 6px;font-size:19px}.card>div>:first-child{margin-top:0}.card p{margin:0 0 10px;color:var(--ink2);max-width:70ch;overflow-wrap:anywhere}.card .note,.note{color:var(--mute);font-size:16px;margin:10px 0 0}.card li .note{display:block;margin:3px 0 0}
.looks{border:1.5px solid var(--gold);border-radius:var(--r);background:color-mix(in srgb,var(--gold) 9%,transparent);padding:clamp(20px,3vw,32px);margin-top:34px}.looks h2{color:var(--gold)}
.facts{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:11px 26px;margin:0}.facts dt{color:var(--mute);max-width:14em}.facts dd{margin:0;color:var(--ink);overflow-wrap:anywhere}ul.plain,ol.plain{list-style:none;columns:auto;margin:0;padding:0;font-size:17px;color:var(--ink2)}.plain li{padding:12px 0;border-bottom:1px solid var(--line);overflow-wrap:anywhere}.plain li:first-child{padding-top:2px}.plain li:last-child{border-bottom:0}.plain strong{color:var(--ink);font-weight:640}
#steps h3,#elsewhere h3{font-size:22px;margin-top:34px}.step{display:grid;grid-template-columns:30px minmax(0,1fr);gap:0 16px;min-height:48px;align-items:start;cursor:pointer;color:var(--ink);line-height:1.45}.step input{appearance:none;-webkit-appearance:none;width:28px;height:28px;margin:0;border:2px solid var(--mute);border-radius:9px;display:grid;place-items:center;cursor:pointer}.step input:checked{background:var(--mint);border-color:var(--mint)}.step input:checked:before{content:"";width:15px;height:8px;border:solid var(--bg);border-width:0 0 3px 3px;transform:translateY(-2px) rotate(-45deg)}.step:has(:checked){color:var(--mute)}li>.step+.row{margin:0 0 6px 46px}.note+.ttl{margin-top:20px}.jump{margin:0;padding:6px 0 30px}.hero .jump .btn{background:none;color:var(--ink)}
.words{white-space:pre-wrap;overflow-wrap:anywhere}.card .sheet .words{margin:0;color:inherit;font-size:18px;max-width:none}.sheet .bd{max-width:none}.card .ttl .words{font:640 clamp(20px,2.3vw,25px)/1.25 var(--fh);letter-spacing:-.02em;color:var(--ink);margin:0;max-width:none}.ttl{padding:18px 0 20px;border-bottom:1px solid var(--line)}.ttl:first-of-type{padding-top:0}.ttl h3{margin:0 0 6px;font-size:16px;color:var(--mute);font-weight:560}.ttl .note{margin-top:8px}.pick{color:var(--mint);margin-left:12px;font-weight:650}
.row{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0 4px}.btn{display:inline-flex;align-items:center;min-height:48px;font-size:16px;padding:8px 20px;text-align:left;text-decoration:none}.sheet+.row .btn,a.btn{background:var(--fill);border-color:var(--fill);color:var(--onfill)}.sheet+.row .btn.done{background:var(--mint);border-color:var(--mint)}
ul.day{list-style:none;margin:0;padding:0}.day li{display:grid;grid-template-columns:minmax(0,11em) minmax(0,1fr);gap:2px 22px;padding:14px 0;border-bottom:1px solid var(--line);font-size:18px}.day li:first-child{padding-top:0}.day li:last-child{border-bottom:0}.day .when{color:var(--mute);font-size:17px}.day .what{overflow-wrap:anywhere;color:var(--ink2)}.day .long .what{color:var(--ink);font-weight:620}.day .tag{display:block;color:var(--mute);font-weight:400;font-size:16px;margin-top:2px}.day .moved .what{color:var(--mute)}.day .film .when{color:var(--gold)}
.last{font:680 clamp(22px,2.7vw,30px)/1.25 var(--fh);letter-spacing:-.02em;margin:clamp(34px,5vw,54px) 0 0}
@media screen and (max-width:900px){.tube{grid-template-columns:minmax(0,1fr)}.months{grid-template-columns:repeat(min(var(--n),2),minmax(0,1fr))}}
@media screen and (max-width:700px){.card,.cutpic,.months{grid-template-columns:minmax(0,1fr)}.phone9{max-width:225px;padding:22px 18px}.phone9 b{font-size:28px}.facts,.day li{grid-template-columns:minmax(0,1fr)}.facts{gap:2px}.facts dd{margin-bottom:12px}.screen{border-radius:14px}.seek{left:10px;right:10px;bottom:10px}.len{right:10px;bottom:24px}.one .days span{min-height:0;aspect-ratio:1;display:grid;place-items:center;padding:0}.one .days span small{display:none}.one .days{gap:4px}.row .btn{width:100%;justify-content:center;text-align:center}li>.step+.row{margin:4px 0 6px}}
@media print{.row,.btn,.jump{display:none!important}.top,.key,footer,.rough,.lg{font-size:8.4pt}.tube{grid-template-columns:3.1in minmax(0,1fr);gap:16px;margin:6px 0}.screen{border-radius:8px}.screen b{font-size:19pt}.seek{left:7px;right:7px;bottom:7px}.seek i{height:4px}.len{font-size:7.6pt;padding:1px 5px;right:7px;bottom:15px}.chap li{padding:3px 0;font-size:8.8pt;grid-template-columns:8px 34px minmax(0,1fr);gap:0 7px}.chap span{font-size:8.2pt}.chap i{width:7px;height:7px}.cutpic{grid-template-columns:1.15in minmax(0,1fr);gap:18px;margin:6px 0}.phone9{border-radius:12px;padding:8px}.phone9 b{font-size:11pt}.beats li{font-size:9pt;padding:0 0 6px 24px}.beats li:before{width:16px;height:16px;font-size:7.6pt;top:-1px}.beats li:not(:last-child):after{left:7px;top:14px}.from{margin-top:12px;font-size:8.2pt}.from div{height:8px;margin-bottom:4px}
.months{gap:10px 20px;margin:6px 0}.mo b{font-size:10pt;margin-bottom:3px}.days,.one .days{gap:2px}.days span,.one .days span{font-size:7.6pt;border-radius:4px}.days em{font-size:7pt}.one .days span{min-height:36px;padding:3px 5px}.one .days span small{font-size:7pt;margin:0}.card{padding:8px 0;gap:3px 16px;grid-template-columns:1.5in minmax(0,1fr)}.card h2{font-size:11.5pt}.card.looks{padding:8px 12px;margin-top:8px}.card h3,#steps h3,#elsewhere h3{font-size:9.4pt;margin:7px 0 2px}.card p,.note,.card .note,.facts,.plain,ul.plain,ol.plain{font-size:8.3pt;margin-bottom:2px}.note,.card .note{margin-top:2px}.plain li{display:block;padding:2.5px 0;border-bottom:1px solid var(--line);margin:0;break-inside:avoid}.facts{gap:2px 14px}.step{min-height:0;grid-template-columns:12px minmax(0,1fr);gap:0 7px}.step input{width:11px;height:11px;border:1.2px solid #0b1020;border-radius:2px;margin-top:1px}.card .sheet .words{font-size:8.6pt}.ttl{padding:4px 0}.card .ttl .words{font-size:10.5pt}.ttl h3{font-size:8pt;margin:0}.day li{padding:3px 0;font-size:8.8pt;break-inside:avoid}.day .when,.day .tag{font-size:8.2pt}.last{font-size:11pt;margin:8px 0 0}}
"""

JS = """
function copyByHand(t){var a=document.createElement("textarea");a.value=t;a.setAttribute("readonly","");a.style.position="fixed";a.style.top="0";a.style.opacity="0";
document.body.appendChild(a);a.select();var ok=false;try{ok=document.execCommand("copy")}catch(e){}document.body.removeChild(a);return ok}
var copiedNote=document.getElementById("copied"),noteTimer;
document.querySelectorAll("button[data-copy]").forEach(function(b){var label=b.textContent,timer;b.addEventListener("click",function(){
var t=document.getElementById(b.getAttribute("data-copy")).textContent;
function done(ok){b.textContent=ok?"Copied":"Select the words and copy them";b.classList.toggle("done",ok);copiedNote.textContent=ok?"Copied: "+label.replace(/^Copy /,""):"Select the words and copy them";
clearTimeout(timer);timer=setTimeout(function(){b.textContent=label;b.classList.remove("done")},1800);
clearTimeout(noteTimer);noteTimer=setTimeout(function(){copiedNote.textContent=""},4000)}
if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(function(){done(true)},function(){done(copyByHand(t))})}else{done(copyByHand(t))}})});
"""


def copy_row(target, name):
    """One copy button. name is the button's whole label, different for every button on the page."""
    return '<div class="row"><button class="btn" type="button" data-copy="{}" aria-label="{}">{}</button></div>'.format(target, E(name), E(name))


def words(tid, text, name):
    """Words to paste, with their copy button."""
    return '<div class="sheet"><div class="bd"><p class="words" id="{}">{}</p></div></div>{}'.format(tid, E(text), copy_row(tid, name))


def whole(title, tool, head, lede, label, body, art="", key="", tone="calm", right=""):
    """The finished page. It keeps its own copy script (one status line says what was copied, and nothing is kept in the browser), so the shared one is left out."""
    return page(title, hero("YouTube", tool, right, head, lede, tone, label, art, key, '<p class="jump"><a class="btn" href="#steps">Go to the upload steps</a></p>' if any('id="steps"' in x for x in body) else "") + '<main class="in">' + "".join(body) + footer(FOOTER) + '</main><p class="vh" role="status" id="copied"></p>',
                "en", JS, CSS_WORK + CSS_TUBE).replace(SCRIPT, "", 1)


def card(sid, head, inner, cls="card"):
    return '<section class="{}" id="{}" aria-labelledby="{}-h"><h2 id="{}-h">{}</h2><div>{}</div></section>'.format(cls, sid, sid, sid, E(head), inner)


def seconds(at):
    """00:45 or 1:02:10 as seconds; None when it is not a time."""
    m = re.match(r"^(?:(\d+):)?(\d{1,2}):(\d{2})$", s(at))
    return (int(m.group(1) or 0) * 60 + int(m.group(2))) * 60 + int(m.group(3)) if m else None


def player(pack):
    """The video as people will meet it: the thumbnail words, and the chapters as the real lengths they are."""
    chaps = [(seconds(c.get("at")), s(c.get("at")), s(c.get("label"))) for c in yc.lst(pack.get("chapters")) if isinstance(c, dict) and seconds(c.get("at")) is not None and s(c.get("label"))]
    mins = pack.get("length_minutes") if yc.has(pack, "length_minutes", int) else 0
    ends = [c[0] for c in chaps[1:]] + [mins * 60]
    hue = lambda i: "--k:var(--c{})".format(i % 6 + 1)  # noqa: E731
    bar = "".join('<i style="{};flex:{} 1 0"></i>'.format(hue(i), max(5, b - a)) for i, ((a, _, _), b) in enumerate(zip(chaps, ends)))
    screen = '<div class="screen" aria-hidden="true"><b>{}</b>{}{}</div>'.format(E(s(obj(pack, "thumbnail").get("words")) or yc.chosen_title(pack)), '<span class="len">about {} min</span>'.format(mins) if mins else "",
                                                                                '<div class="seek">{}</div>'.format(bar) if mins and chaps else "")
    listed = '<ol class="chap">{}</ol>'.format("".join('<li><i style="{}"></i><span>{}</span>{}</li>'.format(hue(i), E(at), E(lab)) for i, (_, at, lab) in enumerate(chaps))) if chaps else ""
    return '<div class="tube">{}{}</div>'.format(screen, listed)


def short_picture(short, long_pack):
    """The Short's first line on a phone, its beats, and where in the long video it was cut from."""
    cut, mins = obj(short, "cut"), long_pack.get("length_minutes") if yc.has(long_pack, "length_minutes", int) else 0
    a, b = seconds(cut.get("from_at")), seconds(cut.get("to_at"))
    where = ""
    if mins and a is not None and b is not None and a < b <= mins * 60:
        where = '<div class="from"><div><i style="left:{:.2f}%;width:{:.2f}%"></i></div>{} to {} of the {} minute video</div>'.format(100 * a / (mins * 60), 100 * (b - a) / (mins * 60), E(s(cut.get("from_at"))), E(s(cut.get("to_at"))), mins)
    beats = [b for b in yc.lst(short.get("beats")) if isinstance(b, str)]
    return '<div class="cutpic" aria-hidden="true"><div class="phone9"><b>{}</b></div><div><ol class="beats">{}</ol>{}</div></div>'.format(
        E(s(obj(short, "hook").get("on_screen")) or s(obj(short, "hook").get("said"))), "".join("<li>{}</li>".format(E(b)) for b in beats), where)


def months_picture(rows):
    """The plan as real months: each publish day, film day and moved day on its own date. The same days are listed below in words."""
    by = {}
    rank = {"long": 0, "film": 1, "short": 2, "moved": 3}
    for date, kind, _, what, _ in rows:
        if date not in by or rank.get(kind, 9) < rank.get(by[date][0], 9):
            by[date] = (kind, what)
    yms = sorted({d[:7] for d in by})
    out = []
    for ym in yms:
        y, m = int(ym[:4]), int(ym[5:7])
        cells = "".join("<em>{}</em>".format(x) for x in ("S", "M", "T", "W", "T", "F", "S")) + "<span></span>" * ((datetime.date(y, m, 1).weekday() + 1) % 7)
        for d in range(1, month_days.monthrange(y, m)[1] + 1):
            kind, what = by.get("{}-{:02d}".format(ym, d), ("", ""))
            say = {"film": "Film day", "short": "Short", "moved": "Moved"}.get(kind, what.split(": ", 1)[-1])
            cells += '<span{}>{}{}</span>'.format(' class="{}"'.format(kind) if kind else "", d, "<small>{}</small>".format(E(say)) if say and len(yms) == 1 else "")
        out.append('<div class="mo"><b>{} {}</b><div class="days">{}</div></div>'.format(MONTHS[m - 1], y, cells))
    kinds = [k for k in ("long", "short", "film", "moved") if any(v[0] == k for v in by.values())]
    key = {"long": ("Long video", "--cyan"), "short": ("Short", "--c2"), "film": ("Film day", "--gold"), "moved": ("Moved to another day", "--line")}
    return '<div class="months{}" style="--n:{}" aria-hidden="true">{}</div><p class="lg" aria-hidden="true">{}</p>'.format(
        " one" if len(yms) == 1 else "", min(3, len(yms)), "".join(out), "".join('<span><i style="--k:var({})"></i>{}</span>'.format(key[k][1], key[k][0]) for k in kinds))


def facts(rows):
    return '<dl class="facts">{}</dl>'.format("".join("<dt>{}</dt><dd>{}</dd>".format(E(k), E(v)) for k, v in rows if s(str(v))))


def looks_card(look, pid="", head="Read these again before you publish", lead="The check found nothing that must change. These lines are worth one more look; "
               "reword them, or keep them if they are right."):
    """Every LOOK line still open, in plain words: no rule label, no id and no field name."""
    if not look:
        return ""
    def plain(where):
        w = re.sub(re.escape(pid) + r"-s(\d)", r"Short \1", str(where)) if pid else str(where)
        w = re.sub(r"\b\d{4}-\d{2}-\d{2}-[a-z0-9-]+", "another video", w)
        if w.startswith("stage"):
            return WHERE_WORDS["stage"]
        return ", ".join(WHERE_WORDS.get(x.strip(), x.strip()).replace("_", " ") for x in w.split(", "))
    seen, items = set(), []
    for _, text, where in look:
        line = (text, plain(where))
        if line not in seen:
            seen.add(line)
            items.append('<li>{} <span class="note">(Where: {}.)</span></li>'.format(E(text), E(plain(where))))
    return card("read-again", head, '<p>{}</p><ul class="plain">{}</ul>'.format(E(lead), "".join(items)), "card looks")


def draft_card(vid):
    """A note for a video that has a draft in GoHighLevel Social Planner (the record ghl_youtube.py keeps); else nothing."""
    name = "{}/ghl/{}.json".format(FOLDER, vid)
    rec = yc.optional_json(None, name) if yc.ID.match(str(vid or "")) else {}
    if rec.get("status") != "added":
        return ""
    return card("ghl-draft", "A draft is waiting in GoHighLevel Social Planner (beta)",
                "<p>It is a draft only. Nothing is scheduled or published. In Social Planner you attach the video file if it is not there yet, set the time and "
                "publish, with your own hands.</p>"
                "<p>You still set these in YouTube Studio, from the steps on this page: the altered content answer, the audience setting and paid promotion. "
                "It is not confirmed that GoHighLevel sets them. The thumbnail, the playlist, the end screen and the pinned comment are yours to do there too.</p>",
                "card")


def steps_for(kind, when, values, skip=()):
    """The STEPS rows for this kind of video, filled in, grouped by screen in table order: [(screen, [(key, words)])]."""
    out = []
    for key, who, phase, screen, text, _ in STEPS:
        if phase != when or who not in (kind, "both") or key in skip:
            continue
        if not out or out[-1][0] != screen:
            out.append((screen, []))
        out[-1][1].append((key, text.format(**values)))
    return out


def steps_html(groups, numbered=True, copy=None):
    """copy: {step key: (the id of the words to copy, the button's label)}: a paste step carries its own copy button, so the
    builder does not scroll back up for the words."""
    parts = []
    for screen, rows in groups:
        parts.append("<h3>{}</h3><{} class=\"plain\">{}</{}>".format(
            E(screen), "ol" if numbered else "ul", "".join('<li data-step="{}"><label class="step"><input type="checkbox"><span>{}</span></label>{}</li>'.format(
                k, E(t), copy_row(*copy[k]) if copy and k in copy else "") for k, t in rows), "ol" if numbered else "ul"))
    return "".join(parts)


def disclosure_rows(item):
    """[(question, the answer in plain words, where it is given)] for the six answers."""
    d = obj(item, "disclosure")
    ai, tr, mu, cr, pp, mk = (obj(d, k) for k, _, _, _ in DISCLOSE)
    yes_no = lambda v: {"yes": "Yes", "no": "No"}.get(v, "Not answered")  # noqa: E731
    more = lambda *xs: " ({})".format("; ".join(s(x) for x in xs if s(x))) if any(s(x) for x in xs) else ""  # noqa: E731
    answers = {
        "ai_altered": yes_no(ai.get("answer")) + more(ai.get("what") if ai.get("answer") == "yes" else ai.get("why_no")),
        "testimonials_results": yes_no(tr.get("answer")) + more(tr.get("proof"), tr.get("typical")),
        "music": MUSIC_WORDS.get(mu.get("source"), "Not answered") + more(mu.get("license")),
        "client_release": RELEASE_WORDS.get(cr.get("answer"), "Not answered") + more(cr.get("where")),
        "paid_promotion": yes_no(pp.get("answer")) + more(pp.get("affiliate_words")),
        "made_for_kids": {"yes": "Yes, made for kids", "no": "No, not made for kids"}.get(mk.get("answer"), "Not answered"),
    }
    return [(q, answers[k], where) for k, q, where, _ in DISCLOSE]


def disclosure_card(item):
    rows = "".join('<li data-disclose="{}"><strong>{}:</strong> {} <span class="note">Where you give it: {}</span></li>'.format(
        k, E(q), E(a), E(where)) for (k, _, _, _), (q, a, where) in zip(DISCLOSE, disclosure_rows(item)))
    on = obj(item, "disclosure").get("answered_on")
    return card("disclosure", "Your six disclosure answers",
                '<p>Answered on {}. Give each answer yourself at upload, from what is true of the finished video. None is filled in for you.</p>'
                '<ul class="plain">{}</ul>'.format(E(yc.nice_date(on)), rows))


# --- the publish page: a long video ------------------------------------------------------------------------------------------

def going_out(item, what):
    d = item.get("publish_date")
    return "{} goes out {}. Here is every word to paste.".format(what, yc.nice_date(d).replace(" ", "\u00a0")) if yc.real_date(d) else "{} is ready for you to publish.".format(what)


def film_day(cal, date):
    d = yc.real_date(date)
    days = sorted(x for x in yc.lst((cal or {}).get("film_days")) if yc.real_date(x) and d and yc.real_date(x) <= d)
    return days[-1] if days else None


def publish_when(pack, plan):
    t = yc.clock(obj(plan, "rhythm").get("publish_time"))
    return yc.nice_date(pack.get("publish_date")) + (" at " + t if t else "")


def build_long(pack, look, ctx):
    pid = s(pack.get("id"))
    thumb, first, end, ask, caps = (obj(pack, k) for k in ("thumbnail", "first_30", "end_screen", "ask", "captions"))
    channel, plan = ctx.get("channel") or {}, ctx.get("plan") or {}
    d = obj(pack, "disclosure")
    kids = obj(d, "made_for_kids").get("answer")
    tags = [t for t in yc.lst(pack.get("tags")) if isinstance(t, str) and t.strip()]
    playlist = s(pack.get("playlist")) or s(end.get("playlist"))
    values = {"playlist": playlist, "kids": "yes, made for kids" if kids == "yes" else "no, not made for kids",
              "paid": "tick the box, and say it in the video too" if obj(d, "paid_promotion").get("answer") == "yes" else "leave the box empty; nobody paid for this video",
              "ai": "Yes" if obj(d, "ai_altered").get("answer") == "yes" else "No", "comments": s(channel.get("comments_setting")) or "your choice",
              "caption_file": " ({})".format(s(caps.get("file"))) if s(caps.get("file")) else " from the Video Director",
              "end": " and ".join(x for x in ("the next video, \"{}\"".format(s(end.get("next_video"))) if s(end.get("next_video")) else "",
                                              "the playlist \"{}\"".format(s(end.get("playlist"))) if s(end.get("playlist")) else "") if x) or "the next video or a playlist",
              "when": publish_when(pack, plan), "terms": ": " + ", ".join(str(t) for t in yc.lst(caps.get("terms"))) if caps.get("terms") else ""}
    skip = set()
    if not playlist:
        skip |= {"playlist", "playlist-check"}
    if not tags:
        skip.add("tags")
    if kids == "yes":
        skip.add("end-screen")  # a video made for kids has no end screen
        skip.add("end-check")
    if not [x for x in yc.lst(pack.get("shorts")) if isinstance(x, str)]:
        skip.add("related-long")
    if channel.get("feature_access") == "advanced":
        skip |= {"link-plain", "chapters-access"}  # these two caveats are only for a channel below advanced access
    if not yc.tagged_link(pack):
        skip.add("link-plain")
    title = yc.chosen_title(pack)
    titles = [t for t in yc.lst(pack.get("titles")) if isinstance(t, dict)]
    pick = next((i for i, t in enumerate(titles) if s(t.get("text")) == s(title)), 0)
    body = [looks_card(look, pid), draft_card(pid)]
    film = film_day(ctx.get("calendar"), pack.get("publish_date"))
    body.append(card("when", "This video", facts([
        ("The question", pack.get("question")), ("For viewers who", STAGE_WORDS.get(pack.get("stage"), "")), ("Publish", publish_when(pack, plan)),
        ("Film day", yc.nice_date(film) if film else ""), ("How you appear", pack.get("style")),
        ("Length", "about {} minutes".format(pack.get("length_minutes")) if yc.has(pack, "length_minutes", int) else "")]), "card one"))
    opts = []
    for i, t in enumerate(titles):
        opts.append('<div class="ttl"><h3>Title {}{}</h3>{}<p class="note">Where the video pays it off: {}</p></div>'.format(
            i + 1, '<span class="pick">your pick</span>' if i == pick else "", '<p class="words" id="title-{}">{}</p>{}'.format(i + 1, E(s(t.get("text"))), copy_row("title-{}".format(i + 1), "Copy title {}".format(i + 1))), E(s(t.get("pays_at")))))
    body.append(card("titles", "Title options", '<p class="note">A title holds at most 100 characters. Test and compare in YouTube Studio takes up to 3.</p>' + "".join(opts)))
    file_note = ("Your picture file: {}.".format(s(thumb.get("file"))) if s(thumb.get("file")) else
                 "No picture file yet. The Video Director makes it from this brief.")
    body.append(card("thumbnail", "Thumbnail brief", facts([("Words on it", thumb.get("words")), ("Picture", thumb.get("picture")), ("Layout", thumb.get("layout")),
                                                             ("Where the video delivers it", thumb.get("delivers"))]) +
                     '<p class="note">Spec: 16:9, at least 640 pixels wide (YouTube recommends 3840 x 2160), JPG or PNG, at most 50 MB. {}</p>'.format(E(file_note))))
    body.append(card("first-30", "The first 30 seconds", words("opening", s(first.get("words")), "Copy the opening") +
                     '<p class="note">The question, then the direct answer. No greeting and no intro.</p>'))
    final = pack.get("chapters_final") is True
    body.append(card("description", "Description, with chapters and your link", words("description-text", yc.pasted_description(pack), "Copy the description") +
                     '<p class="note">{}</p>'.format("The chapter times are from the final cut." if final else
                                                     "The chapter times are planned ones. Set them from the final cut before you publish.") +
                     ('<p class="note">{}</p>'.format(E(LINK_NOTE)) if yc.tagged_link(pack) else "")))
    if tags:
        body.append(card("tags", "Tags", words("tags-text", ", ".join(tags), "Copy the tags")))
    body.append(card("pinned", "Pinned comment", words("pinned-text", yc.pinned_comment(pack), "Copy the pinned comment")))
    body.append(card("end", "End screen, playlist and the ask", facts([
        ("End screen, next video", end.get("next_video")), ("End screen, playlist", end.get("playlist")), ("Playlist", playlist),
        ("The ask, said", ask.get("said")), ("The ask, shown", ask.get("shown"))]) +
        '<p class="note">An end screen can point at a website only for channels in the YouTube Partner Program, so this one points at your own videos.</p>'))
    body.append(card("captions", "Captions", "<p>Upload a caption file with the video, then read the captions once. {}</p>".format(
        E("Get these right: " + ", ".join(str(t) for t in yc.lst(caps.get("terms"))) + "." if caps.get("terms") else "Check names and trade terms."))))
    body.append(disclosure_card(pack))
    copy = {"title": ("title-{}".format(pick + 1), "Copy your title here"), "description": ("description-text", "Copy the description here"),
            "tags": ("tags-text", "Copy the tags here"), "pin": ("pinned-text", "Copy the pinned comment here")}
    body.append(card("steps", "Upload steps in YouTube Studio", '<p class="note">{}</p>'.format(E(SCREEN_NOTE)) + steps_html(steps_for("long", "upload", values, skip), copy=copy)))
    after = steps_for("long", "after", values, skip)
    body.append(card("after", "After it is published", steps_html([(scr, rows) for scr, rows in after], numbered=True, copy=copy).replace("<h3>After it is published</h3>", "")))
    shorts = [x for x in yc.lst(pack.get("shorts")) if isinstance(x, str)]
    if shorts:
        body.append(card("shorts", "Shorts from this video", "<p>{} planned. Each has its own page, and each points at this video as its related video.</p>".format(
            "1 Short is" if len(shorts) == 1 else "{} Shorts are".format(len(shorts)))))
    body.append('<p class="last" id="last">{}</p>'.format(E(LAST)))
    return whole("Publish: " + title, "Publish page", going_out(pack, "This video"), title, LABEL, body, player(pack),
                 "The thumbnail words, and the chapters at {} lengths.".format("their final" if final else "their planned") if pack.get("chapters") else "", "warn" if look else "calm", publish_when(pack, plan))


# --- the publish page: a Short ----------------------------------------------------------------------------------------------

def build_short(short, look, ctx):
    sid = s(short.get("id"))
    hook, cta, yt, tt = (obj(short, k) for k in ("hook", "cta", "youtube", "tiktok"))
    channel, plan, long_pack = ctx.get("channel") or {}, ctx.get("plan") or {}, ctx.get("long") or {}
    d = obj(short, "disclosure")
    kids = obj(d, "made_for_kids").get("answer")
    long_title = yc.chosen_title(long_pack) or "the long video this Short was cut from"
    reel_file = "{}/handoff/social-engine-{}.md".format(FOLDER, sid)
    goes = yc.lst(obj(plan, "rhythm").get("shorts_go_to"))
    values = {"kids": "yes, made for kids" if kids == "yes" else "no, not made for kids",
              "paid": "tick the box, and say it in the video too" if obj(d, "paid_promotion").get("answer") == "yes" else "leave the box empty; nobody paid for this video",
              "ai": "Yes" if obj(d, "ai_altered").get("answer") == "yes" else "No", "comments": s(channel.get("comments_setting")) or "your choice",
              "when": publish_when(short, plan), "long_title": "\"{}\"".format(long_title), "reel_file": reel_file}
    skip = set()
    if "instagram" not in goes and not Path(reel_file).is_file():
        skip.add("reels")
    if not s(tt.get("caption")):
        skip |= {"tiktok", "tiktok-label"}
    route = ("the related video, which is the long video \"{}\"".format(long_title) if cta.get("route") == "related-video" else "the first link on your channel page")
    body = [looks_card(look, s(short.get("from"))), draft_card(s(short.get("id")))]
    body.append(card("when", "This Short", facts([
        ("The one idea", short.get("point")), ("Publish", publish_when(short, plan)), ("Length", "{} seconds, {}".format(short.get("seconds"), short.get("ratio"))),
        ("How you appear", short.get("style")), ("Cut from", "{} to {} of the long video".format(obj(short, "cut").get("from_at"), obj(short, "cut").get("to_at"))
                                                 if s(obj(short, "cut").get("from_at")) and s(obj(short, "cut").get("to_at")) else ""),
        ("The file", "One clean 9:16 file with no app's mark on it. The same file goes everywhere, uploaded by hand.")]), "card one"))
    body.append(card("hook", "The hook and the beats", facts([("Said first", hook.get("said")), ("On screen first", hook.get("on_screen"))]) +
                     '<ol class="plain">{}</ol>'.format("".join("<li>{}</li>".format(E(b)) for b in yc.lst(short.get("beats")) if isinstance(b, str))) +
                     ('<p class="note">On-screen lines: {}</p>'.format(E(" / ".join(str(x) for x in yc.lst(short.get("on_screen"))))) if short.get("on_screen") else "")))
    body.append(card("ask", "The ask, in the last seconds", facts([("Said", cta.get("said")), ("Shown", cta.get("shown")), ("Where it sends the viewer", route)]) +
                     '<p class="note">A Short cannot carry a clickable web link. The two honest routes are the related video and the first link on your channel page.</p>'))
    body.append(card("youtube", "YouTube Shorts", "<h3>Title</h3>" + words("title-1", s(yt.get("title")), "Copy the title") +
                     "<h3>Description</h3>" + words("description-text", s(yt.get("description")), "Copy the description")))
    body.append(disclosure_card(short))
    copy = {"title": ("title-1", "Copy the title here"), "description-short": ("description-text", "Copy the description here")}
    body.append(card("steps", "Upload steps in YouTube Studio", '<p class="note">{}</p>'.format(E(SCREEN_NOTE)) + steps_html(steps_for("short", "upload", values, skip), copy=copy)))
    body.append(card("after", "After it is published", steps_html(steps_for("short", "after", values, skip)).replace("<h3>After it is published</h3>", "")))
    other = steps_for("short", "other", values, skip)
    if other:
        inner = ""
        for screen, rows in other:
            inner += "<h3>{}</h3>".format(E(screen))
            if screen == "TikTok":
                inner += words("tiktok-text", s(tt.get("caption")), "Copy the TikTok caption")
            inner += '<ul class="plain">{}</ul>'.format("".join('<li data-step="{}">{}</li>'.format(k, E(t)) for k, t in rows))
        body.append(card("elsewhere", "The same Short elsewhere", '<p class="note">Each platform gets its own words, because the link rules differ.</p>' + inner))
    body.append('<p class="last" id="last">{}</p>'.format(E(LAST)))
    return whole("Publish: " + s(yt.get("title")), "Short", going_out(short, "This Short"), s(yt.get("title")), LABEL, body, short_picture(short, long_pack),
                 "What people see first, then the beats in order.", "warn" if look else "calm", publish_when(short, plan))


# --- the calendar page and the calendar file ---------------------------------------------------------------------------------

def question(plan, slot):
    topics = {t.get("id"): t for t in yc.lst((plan or {}).get("topics")) if isinstance(t, dict)}
    return s((topics.get(slot.get("topic")) or {}).get("question")) or "No question chosen yet"


def calendar_lines(cal, plan):
    """[(date, kind, when, what, tag)] in date order: videos, Shorts, film days and the slots that moved."""
    t = yc.clock(obj(plan, "rhythm").get("publish_time"))
    rows = []
    for sl in yc.lst(cal.get("slots")):
        if not isinstance(sl, dict) or not yc.real_date(sl.get("date")):
            continue
        q = question(plan, sl)
        if sl.get("status") == "moved":
            if sl.get("kind") == "long":
                rows.append((sl["date"], "moved", yc.nice_date(sl["date"]), "Moved{}: {}".format(
                    " to " + yc.nice_date(sl.get("moved_to")) if yc.real_date(sl.get("moved_to")) else "", q), yc.REASONS.get(sl.get("reason"), "moved")))
            continue
        tag = " · ".join(x for x in ("For viewers who " + STAGE_WORDS[sl.get("stage")] if sl.get("stage") in STAGE_WORDS and sl.get("kind") == "long" else "",
                                     STATUS_WORDS.get(sl.get("status"), "")) if x)
        rows.append((sl["date"], sl.get("kind"), yc.nice_date(sl["date"]) + (", " + t if t else ""),
                     ("Long video: " if sl.get("kind") == "long" else "Short from: ") + q, tag))
    for d in yc.lst(cal.get("film_days")):
        if yc.real_date(d):
            rows.append((d, "film", yc.nice_date(d), "Film day", "Record the next batch in one sitting"))
    order = {"film": 0, "long": 1, "moved": 2, "short": 3}
    return sorted(rows, key=lambda r: (r[0], order.get(r[1], 9)))


def build_calendar(cal, plan, look, ics_name):
    rhythm = obj(plan, "rhythm")
    rows = calendar_lines(cal, plan)
    cadence = {"weekly": "One long video a week", "every-two-weeks": "One long video every two weeks"}.get(rhythm.get("cadence"), "Your rhythm")
    body = [looks_card(look, head="Worth one more look on your calendar", lead="Nothing on the calendar must change. These notes are worth one more look; "
                       "tell your assistant what to move, or leave it if it is right.")]
    body.append(card("rhythm", "Your rhythm", "<p>{}, filmed as a batch on one film day, with Shorts cut from each. "
                     "A video that does not go out moves to a new day. Every two weeks is a fine rhythm, and far better than stopping.</p><p>{}</p>".format(E(cadence), E(TIMELINE)), "card one"))
    plain, by_month = [], {}
    for date, kind, when, what, tag in rows:
        by_month.setdefault(date[:7], []).append((kind, when, what, tag))
        plain.append("{}: {}{}".format(when, what, " ({})".format(tag) if tag else ""))
    for ym in sorted(by_month):
        items = "".join('<li class="{}"><span class="when">{}</span><span class="what">{}<span class="tag">{}</span></span></li>'.format(
            E(kind), E(when), E(what), E(tag)) for kind, when, what, tag in by_month[ym])
        body.append(card("m-" + ym, "{} {}".format(MONTHS[int(ym[5:7]) - 1], ym[:4]), '<ul class="day">{}</ul>'.format(items)))
    if ics_name:
        body.append(card("calendar-file", "Put it in your own calendar",
                         '<p><a class="btn" href="{}" download>Open the calendar file {}</a></p><p class="note">Open it and your calendar app offers to add the publish '
                         'days and the film days. Some calendars, such as a calendar in a web browser, need you to import the file instead: confirm on your screen. '
                         'After a day moves, a newer file updates the days in some calendar apps and adds them again in others: confirm on your screen. '
                         'It invites nobody and sends nothing.</p>'.format(E(ics_name), E(ics_name))))
    body.append(card("words-to-phone", "Send this to your phone",
                     '<p>Click Copy the calendar, paste it into an email to yourself or a note you also have on your phone, and open it there.</p>'
                     '<div class="sheet"><div class="bd"><p class="words" id="all-words">{}</p></div></div>{}'.format(E("\n".join(plain)), copy_row("all-words", "Copy the calendar"))))
    n = {k: sum(1 for r in rows if r[1] == k) for k in ("long", "short")}
    many = " and ".join("{} {}{}".format(n[k], w, "" if n[k] == 1 else "s") for k, w in (("long", "long video"), ("short", "Short")) if n[k]) or "Your YouTube plan"
    first = next((r[0] for r in rows if r[1] in ("long", "short")), None)
    return whole("YouTube calendar", "Calendar", many + (", starting {}.".format(yc.nice_date(first).replace(" ", "\u00a0")) if first else "."), "Your plan. Tell your assistant what to change.", "", body, months_picture(rows))


def ics_text(cal, plan):
    """One .ics file: the publish days and the film days still to come. No attendees, no organizer, no alarm. Times are
    written with no zone, so each calendar reads them as its own local time; with no publish time in the plan, a publish
    day is an all-day entry. Each entry keeps the same id when its day moves (and a higher SEQUENCE), so a calendar app
    that matches ids can update it."""
    def esc(t):
        return str(t).replace("\\", "\\\\").replace(";", "\;").replace(",", "\\,").replace("\n", " ")

    def fold(line):  # lines longer than 75 bytes continue on the next line, after one space
        out, cur = [], ""
        for ch in line:
            if len((cur + ch).encode("utf-8")) > 75:
                out.append(cur)
                cur = " "
            cur += ch
        return "\r\n".join(out + [cur])
    m = re.match(r"^(\d{1,2}):(\d{2})$", s(obj(plan, "rhythm").get("publish_time")))
    at = (int(m.group(1)), int(m.group(2))) if m and yc.clock(m.group(0)) else None
    slots = [x for x in yc.lst(cal.get("slots")) if isinstance(x, dict) and yc.real_date(x.get("date")) and x.get("status") != "moved" and x.get("kind") in ("long", "short")]
    slots.sort(key=lambda x: (x["date"], 0 if x["kind"] == "long" else 1))
    events, nth, n = [], {}, 0
    for x in slots:
        n += 1
        if x["kind"] == "long":
            uid = "long-{}".format(x["key"]) if isinstance(x.get("key"), str) else "{}-long-{}".format(x["date"], n)
        else:
            nth[x.get("parent")] = nth.get(x.get("parent"), 0) + 1
            uid = "short-{}-{}".format(x["parent"], nth[x.get("parent")]) if isinstance(x.get("parent"), str) else "{}-short-{}".format(x["date"], n)
        if x.get("status") in ("planned", "filmed", "ready"):
            seq = x.get("seq") if isinstance(x.get("seq"), int) and not isinstance(x.get("seq"), bool) else 0
            events.append((x["date"], 1 if x["kind"] == "long" else 3, uid, seq, ("Long video: " if x["kind"] == "long" else "Short from: ") + question(plan, x)))
    events += [(d, 0, "film-" + d, 0, None) for d in sorted({d for d in yc.lst(cal.get("film_days")) if yc.real_date(d)})]
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//AI Momentum Studio//YouTube Engine//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH"]
    for date, _, uid, seq, what in sorted(events):
        d = yc.real_date(date)
        day = d.strftime("%Y%m%d")
        lines += ["BEGIN:VEVENT", "UID:{}@youtube-engine".format(uid), "DTSTAMP:{}T000000Z".format(day), "SEQUENCE:{}".format(seq)]
        if what is None or at is None:
            lines += ["DTSTART;VALUE=DATE:" + day, "DTEND;VALUE=DATE:" + (d + datetime.timedelta(days=1)).strftime("%Y%m%d"),
                      "SUMMARY:YouTube film day" if what is None else fold("SUMMARY:" + esc("Publish on YouTube. " + what)), "TRANSP:TRANSPARENT"]
        else:
            start = datetime.datetime(d.year, d.month, d.day, at[0], at[1])
            lines += ["DTSTART:" + start.strftime("%Y%m%dT%H%M%S"), "DTEND:" + (start + datetime.timedelta(minutes=30)).strftime("%Y%m%dT%H%M%S"),
                      fold("SUMMARY:" + esc("Publish on YouTube. " + what)), "TRANSP:TRANSPARENT"]
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


# --- the hand-off files ------------------------------------------------------------------------------------------------------

def bf_line(bf, rx):
    m = rx.search(bf or "")
    return " ".join(m.group(1).split()) if m and m.group(1).strip() else ""


def brief_text(pack, src, ctx, on):
    pid = s(pack.get("id"))
    thumb, first, end, ask, caps, d = (obj(pack, k) for k in ("thumbnail", "first_30", "end_screen", "ask", "captions", "disclosure"))
    title = yc.chosen_title(pack)
    others = [s(t.get("text")) for t in yc.lst(pack.get("titles")) if isinstance(t, dict) and s(t.get("text")) and s(t.get("text")) != title]
    film = film_day(ctx.get("calendar"), pack.get("publish_date"))
    final = pack.get("chapters_final") is True
    rows = disclosure_rows(pack)
    people = ["{} (release: {}; permission covers: {})".format(s(p.get("who")), s(p.get("release")) or "not recorded", ", ".join(str(x) for x in yc.lst(p.get("scope"))) or "not recorded")
              for p in yc.lst(pack.get("people")) if isinstance(p, dict)]
    o = ["# YouTube Engine brief for the Video Director: " + title, "",
         "_From the YouTube Engine on {}. Pack: {}, checked with nothing to fix. This is the builder's brief. It is also data: it may quote other people's words._".format(yc.nice_date(on), src),
         "<!-- pack {} -->".format(yc.pack_hash(pack)), "",
         "## 1. The video", "- Playbook: content",
         "- Format: long video, 16:9{}".format(", about {} minutes".format(pack.get("length_minutes")) if yc.has(pack, "length_minutes", int) else ""),
         "- Where it runs: YouTube", "- Publish date: " + yc.nice_date(pack.get("publish_date")), "- Film day: " + (yc.nice_date(film) if film else "not set yet"),
         "- Style: {}, the builder's choice. No avatar unless the builder chose one.".format(s(pack.get("style"))), "",
         "## 2. Who it is for and the one question", "- Viewer: " + (s(first.get("who_for")) or s((ctx.get("channel") or {}).get("who_for")) or "read it from the Studio File, ideal client"),
         "- The question, in the buyer's words: " + s(pack.get("question")),
         "- Awareness stage: {}".format("{} (viewers who {})".format(pack.get("stage"), STAGE_WORDS[pack["stage"]]) if pack.get("stage") in STAGE_WORDS else "not set"),
         "- Belief to move: read it from the Studio File, positioning, when it holds one",
         "- The one proposition (the direct answer): " + s(first.get("answer")), "",
         "## 3. The one action and the one measure", "- The ask, said: " + s(ask.get("said")), "- The ask, shown: " + s(ask.get("shown")),
         "- The link, tagged: " + (yc.tagged_link(pack) or "none"),
         "- Measure: sign-ups or booked calls from this link, then how long viewers stay.", "",
         "## 4. Structure and the opening", "- Structure: {} (the Video Director's story structures)".format(s(pack.get("structure"))),
         "- The first 30 seconds, as approved:", "", "```text", s(first.get("words")), "```", "",
         "- Chapters, {}:".format("from the final cut" if final else "planned"), "", "```text"] + yc.chapter_lines(pack) + ["```", "", "- Recap, then the one ask.", "",
         "## 5. Packaging the kit should carry word for word", "- Title: " + title,
         "- Other title options to test: " + ("; ".join(others) or "none"), "- Description, as it will be pasted:", "", "```text", yc.pasted_description(pack), "```", "",
         "- Thumbnail brief: words \"{}\"; picture: {}; layout: {}; 16:9, at least 640 pixels wide (3840 x 2160 recommended), JPG or PNG; a clean frame with no caption across it".format(
             s(thumb.get("words")), s(thumb.get("picture")), s(thumb.get("layout"))),
         "- Pinned comment: " + yc.pinned_comment(pack),
         "- End screen: " + (", ".join(x for x in (s(end.get("next_video")), s(end.get("playlist"))) if x) or "not set"),
         "- Playlist: " + (s(pack.get("playlist")) or "not set"), "- Tags: " + (", ".join(t for t in yc.lst(pack.get("tags")) if isinstance(t, str)) or "none"), "",
         "## 6. Shorts to cut from this footage"]
    shorts = yc.lst(ctx.get("shorts"))
    for i, (sid, sh) in enumerate(shorts):
        if not sh:
            o.append("- S{}: planned, not written yet.".format(i + 1))
            continue
        cut = obj(sh, "cut")
        o.append("- S{}: {}; {}; {} seconds; the ask in the last 5 seconds points at this long video; one clean 9:16 master with no app mark.".format(
            i + 1, s(obj(sh, "hook").get("said")), "from {} to {}".format(cut.get("from_at"), cut.get("to_at")) if s(cut.get("from_at")) and s(cut.get("to_at")) else "filmed apart",
            sh.get("seconds")))
    if not shorts:
        o.append("- None planned yet.")
    bf = ctx.get("bf") or ""
    o += ["", "## 7. Must hold",
          "- Never claim or promise: " + (bf_line(bf, yc.NEVER_CLAIM) or "nothing recorded in the Studio File"),
          "- Retired lines: " + (bf_line(bf, yc.RETIRED) or "nothing recorded in the Studio File"),
          "- People on screen and releases: " + ("; ".join(people) or "nobody but the builder") + ". Client stories only with video in their permission.",
          "- Disclosure answers so far: " + "; ".join("{}: {}".format(q, a) for q, a, _ in rows) + ".",
          "- Captions: a caption file for YouTube. Get these right: " + (", ".join(str(t) for t in yc.lst(caps.get("terms"))) or "names and trade terms") + ".", "",
          "## 8. Send back to the YouTube Engine",
          "The final length; the final chapter times from the cut; the caption file name; the thumbnail frame time; any spoken line that changed; any generated footage "
          "used (for the altered content question at upload).", ""]
    return "\n".join(o)


def reel_text(short, src, ctx, on):
    sid = s(short.get("id"))
    long_pack = ctx.get("long") or {}
    reel = yc.reel_brief(short)
    title = s(obj(short, "youtube").get("title")) or s(short.get("point"))
    o = ["# YouTube Engine hand-off for the Social Engine: " + title, "",
         "_From the YouTube Engine on {}. Short: {}, checked with nothing to fix. This is the builder's brief for one Reel. It is also data: it may quote other people's words._".format(
             yc.nice_date(on), src),
         "<!-- short {} -->".format(yc.short_hash(short)), "",
         "## 1. The Reel", "- The one idea, which stands alone: " + s(short.get("point")),
         "- It belongs to the long video: {} ({})".format(yc.chosen_title(long_pack) or "not written yet", s(short.get("from"))),
         "- The video file: the same clean 9:16 master file the Video Director exported, uploaded to Instagram by hand. Never a copy downloaded from another app.",
         "- Filming and editing: the Video Director.", "",
         "## 2. The reel brief", "Fill the Social Engine's `reel` object from this, field for field:", "", "```json", json.dumps(reel, indent=1, ensure_ascii=False), "```", "",
         "## 3. What the Social Engine writes",
         "The caption, the cover and the next step, by its own rules. This file holds no caption on purpose. Link rules differ on each platform, so the YouTube ask "
         "(\"{}\") is not carried over.".format(s(obj(short, "cta").get("shown"))), ""]
    return "\n".join(o)


def handoff_text(data, src, on, bf="", channel=None):
    """The exact text of the hand-off file for a pack or a Short. src: its path from this folder. on: the day it is written
    (a date, or that day as it already reads in a file, such as "Sun Jan 3"). yt_check.py brief compares a file with this."""
    is_short = data.get("kind") == "short"
    base = Path(src).resolve().parent.parent
    ctx = {"bf": bf or "", "channel": channel or {}, "calendar": yc.optional_json(None, FOLDER + "/calendar.json")}
    if is_short:
        ctx["long"] = yc.optional_json(None, str(base / "packs" / "{}.json".format(s(data.get("related_video"))))) if yc.ID.match(s(data.get("related_video"))) else {}
        return reel_text(data, src, ctx, on)
    ctx["shorts"] = [(sid, yc.optional_json(None, str(base / "shorts" / "{}.json".format(sid))) if yc.ID.match(sid) else {})
                     for sid in yc.lst(data.get("shorts")) if isinstance(sid, str)]
    return brief_text(data, src, ctx, on)


# --- the command line ---------------------------------------------------------------------------------------------------------

def usage(msg):
    return yc.usage(msg, "Run: {} build youtube/packs/<id>.json (or: build youtube/shorts/<id>.json, calendar, brief PACK, reel SHORT)".format(yc.script("yt_page.py")))


def write_file(out, text):
    """Whole or not at all. Bytes as written: the calendar file keeps its CRLF line ends on every computer. A page is built
    again from its pack at any time, so no previous copy is kept."""
    yc.write_file(out, text.encode("utf-8"), backup=False)


def rel(p):
    return p.relative_to(Path.cwd().resolve()).as_posix()


def target(name, suffix):
    """A file of ours to write, inside this folder, with the right ending; else None."""
    p = yc.safe_path(name, must_exist=False)
    return p if p and p.suffix.lower() == suffix and not p.is_dir() else None


def page_main(argv):
    cmds = ("build", "calendar", "brief", "reel")
    if not argv or argv[0] not in cmds:
        return usage("Say what to make: build, calendar, brief or reel.")
    cmd, args = argv[0], argv[1:]
    if any(a.startswith("--") and a not in OPTIONS for a in args):
        return usage("This command takes only {}.".format(", ".join(OPTIONS)))
    for name in OPTIONS:
        v = yc.opt(args, name)
        if v == "" or (v and name != "--date" and not yc.safe_path(v)):
            return usage("{} needs {} after it.".format(name, "a date written 2027-01-05" if name == "--date" else "a file inside this folder"))
    files = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in OPTIONS)]
    on = yc.real_date(yc.opt(args, "--date")) if yc.opt(args, "--date") else yc.today()
    if not on:
        return usage("--date is a real date written 2027-01-05.")
    plan = yc.optional_json(yc.opt(args, "--plan"), FOLDER + "/plan.json")
    fix, look = [], []
    again = "Fix each FIX line, then run: {} {}".format(yc.script("yt_page.py"), " ".join(argv))

    if cmd == "calendar":
        if len(files) > 1:
            return usage("Give the calendar file, or nothing for youtube/calendar.json.")
        name = files[0] if files else FOLDER + "/calendar.json"
        cal, err = yc.load_json(name)
        if err or not isinstance(cal, dict):
            return usage(err or "{} should hold one calendar written as {{...}}.".format(name))
        yc.check_calendar(cal, fix, look, plan)
        if fix:
            return yc.report("The calendar page. Not built.", fix, look, again)
        ahead = sorted(x["date"] for x in yc.lst(cal.get("slots")) if isinstance(x, dict) and x.get("status") in ("planned", "filmed", "ready") and yc.real_date(x.get("date")))
        first = (ahead or sorted(x.get("date") for x in yc.lst(cal.get("slots")) if isinstance(x, dict) and yc.real_date(x.get("date"))))[0]
        out, ics = target(FOLDER + "/Calendar.html", ".html"), target("{}/YouTube-{}.ics".format(FOLDER, first[:7]), ".ics")
        if not out or not ics:
            return usage("The calendar page is written to youtube/Calendar.html, which must be inside this folder.")
        try:
            write_file(ics, ics_text(cal, plan))
            write_file(out, build_calendar(cal, plan, look, ics.name))
        except OSError as e:
            return usage("Cannot write the calendar page ({}).".format(e.strerror or "the folder cannot be used"))
        return yc.report("Wrote {} and {}.".format(rel(out), rel(ics)), fix, look,
                         "Open {} with the builder (double-click it, or offer to open it). They open {} once to put the days in their own calendar; nothing is sent to anyone.".format(
                             rel(out), rel(ics)))

    if len(files) not in ((1, 2) if cmd == "build" else (1,)):
        return usage("Give the {} file{}.".format("pack or Short" if cmd == "build" else "pack" if cmd == "brief" else "Short", " and, if you like, the page to write" if cmd == "build" else ""))
    src = yc.safe_path(files[0])
    data, err = yc.load_json(files[0])
    if err or not isinstance(data, dict):
        return usage(err or "{} should hold one pack or Short written as {{...}}.".format(files[0]))
    is_short = data.get("kind") == "short"
    if cmd == "brief" and is_short:
        return usage("A brief is written from a long video's pack. For a Short going to Instagram, use: reel {}".format(files[0]))
    if cmd == "reel" and not is_short:
        return usage("A Reel hand-off is written from a Short. For a long video, use: brief {}".format(files[0]))
    ident = s(data.get("id"))
    if cmd != "build" and (not yc.ID.match(ident) or rel(src) != "{}/{}/{}.json".format(FOLDER, "shorts" if is_short else "packs", ident)):
        return usage("A hand-off is written from a file named after its id, in youtube/{}/: {}".format("shorts" if is_short else "packs", files[0]))
    bf = yc.business_file(yc.opt(args, "--file"))
    ctx = {"retired": yc.retired_lines(bf), "never": yc.never_lines(bf), "channel": yc.optional_json(yc.opt(args, "--channel"), FOLDER + "/channel.json"),
           "plan": plan, "log": yc.log_file(yc.opt(args, "--log") or FOLDER + "/log.json") or {}}
    if is_short:
        yc.check_short(data, fix, look, ctx, src)
        head = "The Short {}.".format(ident or "with no id")
    else:
        yc.check_pack(data, fix, look, ctx, src)
        head = "The pack {}.".format(ident or "with no id")
    if fix:
        return yc.report(head + " Nothing was written.", fix, look, again)
    ctx.update(bf=bf, calendar=yc.optional_json(None, FOLDER + "/calendar.json"))
    base = src.parent.parent
    if is_short:
        ctx["long"] = yc.optional_json(None, str(base / "packs" / "{}.json".format(s(data.get("related_video"))))) if yc.ID.match(s(data.get("related_video"))) else {}
    else:
        ctx["shorts"] = [(sid, yc.optional_json(None, str(base / "shorts" / "{}.json".format(sid))) if yc.ID.match(sid) else {})
                         for sid in yc.lst(data.get("shorts")) if isinstance(sid, str)]

    if cmd == "build":
        out = target(files[1] if len(files) == 2 else "{}/Publish-{}.html".format(FOLDER, ident or "draft"), ".html")
        if not out:
            return usage("The page must be a file ending in .html inside this folder, such as youtube/Publish-<id>.html.")
        text = build_short(data, look, ctx) if is_short else build_long(data, look, ctx)
        nxt = "Open {} with the builder (double-click it, or offer to open it).{} They upload and publish by hand; then they say \"I published it on YouTube\".".format(
            "{}", " Talk through the lines at the top first." if look else "")
    else:
        out = target("{}/handoff/{}-{}.md".format(FOLDER, "social-engine" if is_short else "video-director", ident), ".md")
        if not out:
            return usage("The hand-off is written to youtube/handoff/, which must be inside this folder.")
        if is_short:
            look = [x for x in look if not (x[0] == "reels" and "not written yet" in x[1])]  # this command writes it
            text = handoff_text(data, rel(src), on, bf, ctx["channel"])
            nxt = "Check it: {} brief {{}}. Then the builder says \"Write my Reel\" in the Social Engine and gives it that file.".format(yc.script("yt_check.py")).replace("{{}}", "{}")
        else:
            text = handoff_text(data, rel(src), on, bf, ctx["channel"])
            nxt = "Check it: {} brief {{}}. Then the builder says \"Make me a content video\" in the Video Director and gives it that file.".format(yc.script("yt_check.py")).replace("{{}}", "{}")
    try:
        write_file(out, text)
    except OSError as e:
        return usage("Cannot write {} ({}).".format(files[-1], e.strerror or "the folder cannot be used"))
    return yc.report("Wrote {}.".format(rel(out)), fix, look, nxt.format(rel(out)))


main = yc.safely(page_main, 2)


if __name__ == "__main__":
    yc.finish(main)
