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
import datetime, html, json, os, re  # noqa: E402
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


def E(x):
    return html.escape(str(x if x is not None else ""), quote=True)


def s(x):
    return x.strip() if isinstance(x, str) else ""


def obj(d, key):
    v = d.get(key) if isinstance(d, dict) else None
    return v if isinstance(v, dict) else {}


# --- the shell (house style, as the Command Day and Social pages) ------------------------------------------------------------

CSS = """
:root{--ink:#14201b;--ink2:#33413a;--mute:#56625c;--line:#d9ded9;--panel:#f4f2ec;--card:#fff;--accent:#2f5d50;--warn:#8a5a00;--warnbg:#fff6df;--ok:#14633f;--okbg:#e6f4ec;--focus:#1d4ed8;
--sans:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--panel);color:var(--ink);font:18px/1.55 var(--sans);overflow-wrap:anywhere}
.wrap{max-width:820px;margin:0 auto;padding:0 16px}
:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
header.top{background:var(--ink);color:#fff;padding:26px 0 24px}
.eyebrow{font:700 16px/1.3 var(--sans);letter-spacing:.06em;text-transform:uppercase;color:#cfe3d8;margin:0}
h1{font:800 clamp(26px,6vw,40px)/1.15 var(--sans);margin:10px 0 10px}
.draft{margin:10px 0 0;font:800 18px/1.3 var(--sans);color:#cfe3d8}
main{padding:8px 0 24px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px;margin:18px 0}
h2{font:800 22px/1.25 var(--sans);margin:0 0 10px}
h3{font:700 18px/1.3 var(--sans);margin:18px 0 6px}
p{margin:8px 0}
.one{border:3px solid var(--ok);background:var(--okbg)}
.looks{border:3px solid var(--warn);background:var(--warnbg)}
.looks h2{color:var(--warn)}
.facts{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:6px 14px;margin:0}
.facts dt{font-weight:700;color:var(--ink2)}.facts dd{margin:0}
ol.plain,ul.plain{margin:6px 0;padding-left:24px}ol.plain li,ul.plain li{margin:10px 0}
ul.day{list-style:none;padding:0;margin:6px 0}
ul.day li{display:grid;grid-template-columns:minmax(0,10.5em) minmax(0,1fr);gap:2px 12px;padding:10px 0;border-top:1px solid var(--line)}
ul.day li:first-child{border-top:0}
ul.day .when{font-weight:700;color:var(--ink2)}
ul.day .what{min-width:0}
ul.day .tag{display:block;color:var(--mute);font-size:16px}
ul.day li.film .what,ul.day li.long .what{font-weight:700}
ul.day li.moved{color:var(--mute)}
.words{font:18px/1.55 var(--sans);background:#faf8f2;border-left:5px solid var(--accent);border-radius:0 10px 10px 0;padding:12px 16px;margin:10px 0 0;white-space:pre-wrap;overflow-wrap:anywhere}
.note{color:var(--ink2);font-size:16px}
li>.note{display:block}
.pick{display:inline-block;font:700 16px/1.2 var(--sans);color:var(--ok);background:var(--okbg);border-radius:8px;padding:4px 8px;margin-left:6px}
.row{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;margin-top:12px}
.btn{appearance:none;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;min-height:48px;min-width:48px;padding:0 18px;border-radius:10px;font:700 16px/1.2 var(--sans);border:2px solid var(--ink);background:#fff;color:var(--ink);text-align:left;text-decoration:none}
.btn:hover{background:var(--ink);color:#fff}
.sr{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.last{font:800 20px/1.35 var(--sans)}
footer{color:var(--mute);font-size:16px;padding:8px 0 40px}
@media (max-width:560px){ul.day li{grid-template-columns:minmax(0,1fr)}.facts{grid-template-columns:minmax(0,1fr)}.facts dd{margin-bottom:8px}}
@media print{body{background:#fff;font-size:12pt}header.top{background:#fff;color:#000;border-bottom:2px solid #000}.eyebrow,.draft{color:#000}
.row,.btn{display:none}.card{border-color:#999;margin:10px 0;break-inside:avoid}li,.facts{break-inside:avoid}h2,h3{break-after:avoid}}
"""

JS = """
function copyByHand(t){var a=document.createElement("textarea");a.value=t;a.setAttribute("readonly","");a.style.position="fixed";a.style.top="0";a.style.opacity="0";
document.body.appendChild(a);a.select();var ok=false;try{ok=document.execCommand("copy")}catch(e){}document.body.removeChild(a);return ok}
var copiedNote=document.getElementById("copied"),noteTimer;
document.querySelectorAll("button[data-copy]").forEach(function(b){var label=b.textContent,timer;b.addEventListener("click",function(){
var t=document.getElementById(b.getAttribute("data-copy")).textContent;
function done(ok){b.textContent=ok?"Copied":"Select the words and copy them";copiedNote.textContent=ok?"Copied: "+label.replace(/^Copy /,""):"Select the words and copy them";
clearTimeout(timer);timer=setTimeout(function(){b.textContent=label},1800);
clearTimeout(noteTimer);noteTimer=setTimeout(function(){copiedNote.textContent=""},4000)}
if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(function(){done(true)},function(){done(copyByHand(t))})}else{done(copyByHand(t))}})});
"""


def copy_row(target, name):
    """One copy button. name is the button's whole label, different for every button on the page."""
    return '<div class="row"><button class="btn" type="button" data-copy="{}" aria-label="{}">{}</button></div>'.format(target, E(name), E(name))


def words(tid, text, name):
    """Words to paste, with their copy button."""
    return '<p class="words" id="{}">{}</p>{}'.format(tid, E(text), copy_row(tid, name))


def page(title, eyebrow, h1, label, body):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>{}</title><style>{}</style></head><body><header class="top"><div class="wrap"><p class="eyebrow">{}</p><h1>{}</h1>'
            '<p class="draft">{}</p></div></header><main class="wrap">{}</main><footer class="wrap">{}</footer>'
            '<p class="sr" role="status" id="copied"></p><script>{}</script></body></html>\n').format(
                E(title), CSS, E(eyebrow), E(h1), E(label), "".join(body), E(FOOTER), JS)


def card(sid, head, inner, cls="card"):
    return '<section class="{}" id="{}" aria-labelledby="{}-h"><h2 id="{}-h">{}</h2>{}</section>'.format(cls, sid, sid, sid, E(head), inner)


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
            E(screen), "ol" if numbered else "ul", "".join('<li data-step="{}">{}{}</li>'.format(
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
        opts.append('<h3>Title {}{}</h3>{}<p class="note">Where the video pays it off: {}</p>'.format(
            i + 1, '<span class="pick">your pick</span>' if i == pick else "", words("title-{}".format(i + 1), s(t.get("text")), "Copy title {}".format(i + 1)), E(s(t.get("pays_at")))))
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
    return page("Publish: " + title, "YouTube Engine: upload pack", title, LABEL, body)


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
    return page("Publish: " + s(yt.get("title")), "YouTube Engine: Short", s(yt.get("title")) or "A Short", LABEL, body)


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
                     '<p class="words" hidden id="all-words">{}</p>{}'.format(E("\n".join(plain)), copy_row("all-words", "Copy the calendar"))))
    return page("YouTube calendar", "YouTube Engine: calendar", "Your YouTube calendar", "Your plan. Tell your assistant what to change.", body)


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
