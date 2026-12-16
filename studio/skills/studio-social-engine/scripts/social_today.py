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
import datetime, html, importlib.util, json, os, re, urllib.parse  # noqa: E402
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

E = html.escape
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

CSS = """
:root{--ink:#14201b;--ink2:#33413a;--mute:#56625c;--line:#d9ded9;--panel:#f4f2ec;--card:#fff;--accent:#9a3412;--warn:#8a5a00;--warnbg:#fff6df;--ok:#14633f;--okbg:#e6f4ec;--focus:#1d4ed8;
--sans:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;--serif:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--panel);color:var(--ink);font:18px/1.55 var(--sans);overflow-wrap:anywhere}
.wrap{max-width:980px;margin:0 auto;padding:0 16px}
:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
header.top{background:var(--ink);color:#fff;padding:28px 0 26px}
.eyebrow{font:700 16px/1.3 var(--sans);letter-spacing:.06em;text-transform:uppercase;color:#f3d9a4;margin:0}
h1{font:800 clamp(30px,6vw,46px)/1.1 var(--sans);margin:10px 0 12px}
.topic{margin:0;color:#e8ece9;max-width:720px}
.draft{margin:14px 0 0;font:800 18px/1.3 var(--sans);color:#f3d9a4}
.clean{margin:12px 0 0;color:#e8ece9;font-size:16px}
main{padding:8px 0 24px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 18px;margin:18px 0}
h2{font:800 22px/1.25 var(--sans);margin:0 0 10px}
h3{font:700 18px/1.3 var(--sans);margin:16px 0 6px}
p{margin:8px 0}
.todo{border:3px solid var(--ok);background:var(--okbg)}
.todo ol{margin:8px 0 0;padding-left:26px}.todo li{margin:8px 0}
.todo a{color:var(--ink);font-weight:700;display:inline-block;min-height:44px;padding:10px 0 0}
.looks{border:3px solid var(--warn);background:var(--warnbg)}
.looks h2{color:var(--warn)}
.looks ol{margin:8px 0 0;padding-left:24px}.looks li{margin:12px 0}
.looks .kind{display:inline-block;font-weight:800;color:var(--warn)}
.looks q{display:block;margin:6px 0;padding:8px 12px;background:#fff;border-left:4px solid var(--warn);quotes:none;font-family:var(--serif)}
.facts{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:6px 14px;margin:0}
.facts dt{font-weight:700;color:var(--ink2)}.facts dd{margin:0}
ol.hooks{padding-left:24px;margin:6px 0}ol.hooks li{margin:8px 0}
.chosen{display:inline-block;margin-left:8px;padding:2px 10px;border-radius:999px;background:var(--okbg);color:var(--ok);font:700 16px/1.5 var(--sans)}
.words{font:19px/1.55 var(--serif);background:#faf8f2;border-left:5px solid var(--accent);border-radius:0 10px 10px 0;padding:12px 16px;margin:10px 0 0;white-space:pre-wrap;overflow-wrap:anywhere}
.counts{color:var(--mute);font-size:16px;margin:6px 0 0}
.row{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;margin-top:12px}
.btn{appearance:none;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;min-height:44px;min-width:44px;padding:0 16px;border-radius:10px;font:700 16px/1.2 var(--sans);border:2px solid var(--ink);background:#fff;color:var(--ink)}
.btn:hover{background:var(--ink);color:#fff}
.sr{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:18px;margin-top:8px}
.grid.tall{grid-template-columns:repeat(auto-fill,minmax(200px,1fr))}
figure{margin:0;border:1px solid var(--line);border-radius:12px;padding:12px;background:#fff;break-inside:avoid}
figure img{display:block;width:100%;height:auto;border-radius:8px;border:1px solid var(--line);background:var(--panel)}
figcaption{margin-top:10px}
.alt{font-size:16px;color:var(--ink2);overflow-wrap:anywhere}
.alt b{color:var(--ink)}
.note{color:var(--ink2);font-size:16px}
.sticker{border-left:4px solid var(--warn);background:var(--warnbg);padding:8px 12px;border-radius:0 8px 8px 0;margin:10px 0 0}
.file{font-size:16px;color:var(--mute);margin:4px 0 0}
.phone ol{margin:8px 0 0;padding-left:24px}.phone li{margin:6px 0}
details>summary{cursor:pointer;min-height:44px;display:flex;align-items:center;gap:10px;font:800 22px/1.25 var(--sans);list-style:none}
details>summary::-webkit-details-marker{display:none}
details>summary::before{content:"\\25B6";font-size:16px;flex:none;width:28px;height:28px;display:inline-flex;align-items:center;justify-content:center;border:2px solid var(--ink);border-radius:8px}
details[open]>summary::before{content:"\\25BC"}
details>summary .hint{font:400 16px/1.3 var(--sans);color:var(--mute)}
details[open]>summary{margin-bottom:10px}
ul.check{list-style:none;padding:0;margin:6px 0}
ul.check li{margin:4px 0}
ul.check label{display:flex;gap:12px;align-items:flex-start;min-height:44px;padding:8px 0;cursor:pointer}
ul.check input{flex:none;width:24px;height:24px;margin:2px 0 0}
footer{color:var(--mute);font-size:16px;padding:8px 0 40px}
@media (max-width:560px){figure{display:grid;grid-template-columns:112px minmax(0,1fr);gap:0 12px;align-items:start}figcaption{margin-top:0}
figcaption h3{margin-top:0}.grid,.grid.tall{grid-template-columns:minmax(0,1fr)}}
@media print{body{background:#fff;font-size:12pt}header.top{background:#fff;color:#000;border-bottom:2px solid #000}.eyebrow,.topic,.clean{color:#000}
.draft{color:#000}.row,.btn{display:none}.card{border-color:#999;margin:10px 0}li,.facts{break-inside:avoid}
.grid,.grid.tall{grid-template-columns:repeat(4,1fr);gap:10px}figure{padding:6px}figure{break-inside:avoid}h2,h3{break-after:avoid}h2+*{break-before:avoid}}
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
var folds=document.querySelectorAll("details[data-fold]");if(window.matchMedia("(max-width:700px)").matches){folds.forEach(function(d){d.open=false})}
window.addEventListener("beforeprint",function(){document.querySelectorAll("details").forEach(function(d){d.open=true})});
"""


def s(x):
    """A field as plain text ("" for anything that is not a string)."""
    return x.strip() if isinstance(x, str) else ""


def copy_row(target, name):
    """One copy button. name is the button's whole label, different for every button on the page."""
    return '<div class="row"><button class="btn" type="button" data-copy="{}">{}</button></div>'.format(target, E(name))


def nice_date(d):
    try:
        x = datetime.date(*map(int, d.split("-")))
        return "{}, {} {}, {}".format(x.strftime("%A"), x.strftime("%B"), x.day, x.year)
    except (TypeError, ValueError, AttributeError):
        return d


KINDS = {"promise": "Possible promise", "keyword": "Comment keyword", "image": "Image", "hooks": "First line of the caption",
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
            E(KINDS.get(label, label.capitalize())), E(where), "<q>{}</q>".format(E(quote)) if quote else "<br>",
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
            said = [s(it.get(k)) for k in ("headline", "text", "body") if isinstance(it, dict) and s(it.get(k))]
            wid = "words-{}-{}".format(key, n)
            pic = ('<p class="file">No picture yet: make this {} in Canva or your phone\'s Instagram editor with these words.</p>'
                   '<p class="words" id="{}">{}</p>{}'.format(E(word), wid, E("\n".join(said) or alt),
                                                            copy_row(wid, "Copy the words for {}".format(name))))
            file_line = ""
        else:
            rel = os.path.relpath(str(f.resolve()), str(out_dir.resolve())).replace(os.sep, "/")
            pic = '<img src="{}" alt="">'.format(E(urllib.parse.quote(rel, safe="/")))  # its alt text is read once, just below
            file_line = '<p class="file">File: {}</p>'.format(E(f.name))
        out.append('<figure>{}<figcaption><h3>{} {}</h3>{}'
                   '<p class="alt"><b>Alt text:</b> <span id="{}">{}</span></p>{}{}</figcaption></figure>'.format(
                       pic, E(word.capitalize()), n, file_line, tid, E(alt),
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


def checklist(p, found, cx):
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
    return "".join('<li><label><input type="checkbox"> <span>{}</span></label></li>'.format(E(x)) for x in items)


def phone_words(p, cx, found=None):
    """[(label, text)]: every text the builder copies on the phone, in the order they need it. With no pictures (--no-images),
    the words to put on each slide and story frame come first, so the builder can make them on the phone."""
    ig = p.get("platform") == "instagram"
    out = []
    for key, word in (("slides", "slide"), ("images", "image"), ("stories", "story frame")):
        items = sc.as_list(p.get(key))
        for n, it in enumerate(items, 1):
            if found is not None and (key, n) in found and found[(key, n)] is None and isinstance(it, dict):
                said = "\n".join(s(it.get(k)) for k in ("headline", "text", "body") if s(it.get(k)))
                if said:
                    out.append(("Words for {} {}".format(word, n), said))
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
    return ('<section class="card phone" id="words-to-phone" aria-labelledby="words-h"><h2 id="words-h">Send these words to your phone</h2>'
            '<p>The copy buttons on this page copy to this computer. To have the words on your phone:</p><ol>'
            '<li>Click Copy all the words.</li>'
            '<li>Paste them into an email to yourself, or into a note in a notes app you also have on your phone (Apple Notes, '
            'Google Keep, OneNote).</li>'
            '<li>On your phone, open that email or note, and copy each part from there when you need it.</li></ol>'
            '<p class="note">It is plain text, so nothing is lost on the way. Everything is in the order you need it.</p>'
            '<p class="words" id="all-words">{}</p>{}</section>'.format(E(block), copy_row("all-words", "Copy all the words")))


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
    return ('<section class="card phone" id="images-to-phone" aria-labelledby="phone-h"><h2 id="phone-h">Getting the images onto your phone</h2>'
            '<p>{}The images are in {}. Each one is named under its picture below.</p><ol>'
            '<li>Send them to your phone: AirDrop (iPhone and Mac), Nearby Share (Android), email them to yourself, or put them in a '
            'cloud folder such as iCloud Drive, Google Drive or Dropbox and open it on your phone.</li>'
            '<li>Save each one to Photos (or Gallery).</li>'
            '<li>In {}, {}.</li>'
            '<li>For the words, open the email or note you sent yourself (above) and copy each part from there.</li></ol></section>'.format(
                "Only the story frames go to your phone: the slides and images are already in Social Planner. " if cx["planner"] else "",
                where, "Instagram" if ig else "Facebook",
                "pick them in order: 01 first, then 02, and so on" if len(pics) > 1 else "pick it from your photos"))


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
    return ('<section class="card todo" aria-labelledby="todo-h"><h2 id="todo-h">What to do today</h2><ol>{}</ol></section>'
            .format("".join("<li>{}</li>".format(x) for x in steps)))


def build(p, look, found, out_dir, cx):
    ig = p.get("platform") == "instagram"
    plat = "Instagram" if ig else "Facebook"
    fmt = str(p.get("format"))
    cap = p.get("caption") if isinstance(p.get("caption"), str) else ""
    o = ['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         '<title>Today\'s {} post, {}</title><style>{}</style></head><body{}>'.format(
             plat, E(str(p.get("date"))), CSS, ' data-no-images="1"' if found and all(f is None for f in found.values()) else "")]
    o.append('<header class="top"><div class="wrap"><p class="eyebrow">AI Momentum Studio, {} {}, {}</p><h1>Today\'s {} post</h1>'
             '<p class="topic">{}</p><p class="draft">{}</p>{}</div></header><main class="wrap">'.format(
                 plat, E(FORMAT_NAMES.get(fmt, fmt)), E(nice_date(str(p.get("date")))), plat, E(s(p.get("topic")) or s(p.get("angle"))),
                 DRAFT, "" if for_member(look) else '<p class="clean">The checker found nothing to fix or look at. It is a backstop: read every word as yours before you post.</p>'))
    o.append(looks_html(p, look))
    o.append(todo_box(p, found, cx))
    o.append(words_box(p, cx, found))
    o.append(phone_box(found, out_dir, ig, cx))

    o.append('<div id="post-words"></div>')
    if cap.strip():
        counts = ("{:,} of 2,200 characters. {} of 5 hashtags.".format(len(cap), len(sc.hashtags(cap))) if ig else
                  "{:,} characters. {} of 3 hashtags (or none) for Facebook.".format(len(cap), len(sc.hashtags(cap))))
        o.append('<section class="card"><h2>{}</h2><p class="counts">{}</p>'
                 '<p class="words" id="caption">{}</p>{}</section>'.format(
                     "Caption" if ig else "Post text (plainer for a Facebook Page)", counts, E(cap.strip()),
                     copy_row("caption", "Copy the caption" if ig else "Copy the post text")))
    fc = s(p.get("first_comment"))
    if fc and cx["planner"]:
        o.append('<section class="card"><h2>First comment</h2><p class="note">Social Planner posts this comment under the post when it '
                 'is published. Do not add it again by hand. It is here so you can check it.</p><p class="words">{}</p></section>'.format(E(fc)))
    elif fc:
        o.append('<section class="card"><h2>First comment</h2><p class="note">Add it as soon as the post is up.</p>'
                 '<p class="words" id="first-comment">{}</p>{}</section>'.format(E(fc), copy_row("first-comment", "Copy the first comment")))

    k = p.get("keyword")
    if ig and isinstance(k, dict):
        if cx["workflow"]:
            note = ("For: {}. Your GoHighLevel workflow sends the first DM, and the resource after the person replies. Do not send "
                    "either by hand: they would get two private messages.".format(s(k.get("resource"))))
        else:
            note = "For: {}. Send the first DM by hand; the resource goes out only after the person replies.".format(s(k.get("resource")))
        part = ['<section class="card"><h2>The comment keyword: {}</h2><p class="note">{}</p>'.format(E(s(k.get("word"))), E(note))]
        if cx["workflow"]:
            for key, title in (("first_dm", "First DM (your workflow sends this)"), ("resource_dm", "After they reply (your workflow sends this)")):
                if s(k.get(key)):
                    text = sc.auto_first_dm(k.get(key)) if key == "first_dm" else s(k.get(key))
                    part.append('<h3>{}</h3><p class="words">{}</p>'.format(title, E(text)))
            part.append('<p class="note">Your workflow also posts the public replies below; they are here so you can check them.</p>')
            for n, r in enumerate([s(x) for x in sc.as_list(k.get("comment_replies")) if s(x)], 1):
                part.append('<h3>Public comment reply {}</h3><p class="words">{}</p>'.format(n, E(r)))
        else:
            for key, title, name in (("first_dm", "First DM", "Copy the first DM"), ("resource_dm", "After they reply", "Copy the message after they reply")):
                if s(k.get(key)):
                    part.append('<h3>{}</h3><p class="words" id="kw-{}">{}</p>{}'.format(title, key, E(s(k.get(key))), copy_row("kw-" + key, name)))
            for n, r in enumerate([s(x) for x in sc.as_list(k.get("comment_replies")) if s(x)], 1):
                part.append('<h3>Public comment reply {}</h3><p class="words" id="kw-reply{}">{}</p>{}'.format(
                    n, n, E(r), copy_row("kw-reply{}".format(n), "Copy public reply {}".format(n))))
        o.append("".join(part) + "</section>")

    for key, word, title in (("slides", "slide", "Carousel slides, in order"), ("images", "image", "The image")):
        if any(k2[0] == key for k2 in found):
            o.append('<section class="card pics" id="{}"><h2>{}</h2>{}<div class="grid">{}</div></section>'.format(
                key, title, '<p class="note">These are in Social Planner already. They are here so you can check them.</p>' if cx["planner"] else "",
                figures(p, key, word, found, out_dir)))
    if any(k2[0] == "stories" for k2 in found):
        o.append('<section class="card pics" id="stories"><h2>Story frames</h2><p class="note">{}Instagram has no alt text field on '
                 'Stories, so the key words go on the frame itself. The alt text below is for your records and for any repost of the image.</p>'
                 '<div class="grid tall">{}</div></section>'.format(
                     "These are in Social Planner as one story. " if cx["story"] else "",
                     figures(p, "stories", "story frame", found, out_dir, None if cx["story"] else cx)))

    r = p.get("reel")
    if isinstance(r, dict) and r:
        o.append('<section class="card"><details open{}><summary><h2 style="margin:0;font:inherit">Reel brief for the Video Director</h2></summary><p class="note">Say '
                 '"make me a content video" and share this brief. The Video Director films and edits; nothing is posted for you.</p>'
                 '<p class="words" id="reel">{}</p>{}</details></section>'.format(
                     "" if fmt == "reel" else " data-fold", E(reel_text(r)), copy_row("reel", "Copy the Reel brief")))

    o.append('<section class="card"><h2>Who would they send this to?</h2><p>{}</p></section>'.format(E(s(p.get("share_check")))))
    o.append('<section class="card" id="checklist"><details open><summary>Posting checklist <span class="hint">(tap to open or close)</span>'
             '</summary><ul class="check">{}</ul></details></section>'.format(checklist(p, found, cx)))

    kind = {"value": "A helpful post (not an offer)", "offer": "An offer post"}.get(p.get("kind"), s(p.get("kind")))
    facts = [("What it is about", s(p.get("topic"))), ("The point it makes", s(p.get("angle"))), ("Theme", s(p.get("pillar"))),
             ("Taken from", s(p.get("based_on"))), ("Kind of post", kind)]
    about = '<h2>About this post</h2><dl class="facts">{}</dl>'.format(
        "".join("<dt>{}</dt><dd>{}</dd>".format(k3, E(v)) for k3, v in facts if v))
    hooks = sc.as_list(p.get("hooks"))
    if hooks:
        ch = p.get("hook_chosen")
        about += '<h3>Three first lines to choose from</h3><ol class="hooks">{}</ol>'.format("".join(
            "<li>{}{}</li>".format(E(s(h)), '<span class="chosen">Chosen</span>' if i == ch else "") for i, h in enumerate(hooks)))
    o.append('<section class="card">{}</section>'.format(about))
    o.append('</main><footer class="wrap">AI Momentum Studio. This page is a file on your own computer: it sends nothing and posts nothing, '
             'and nothing on it promises followers, reach, sales or clients. You post it yourself, after you make it sound like you.</footer>'
             '<p class="sr" role="status" id="copied"></p><script>{}</script></body></html>'.format(JS))
    return "".join(o)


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
