#!/usr/bin/env python3
"""Today's post: one page with the post's words ready to copy, its images with their alt text, and the posting checklist.

Commands (run from the folder that holds the Business File):
  python3 social_today.py check social/posts/2026-12-08-ig.json [--log social/log.json]
  python3 social_today.py build social/posts/2026-12-08-ig.json social/Today.html [--log social/log.json]

It runs social_check.py's post rules first and will not build while any FIX stands. It also refuses an image that is
not a file inside the social/ folder, is not there yet, or that render_social.mjs marked FAILED or did not pass (it reads
the renderer's <id>.report.json next to the images; a report it cannot read is refused too). Image paths are relative to
the social/ folder (renders/2026-12-08-ig_01.png), or to the post file's own folder. LOOK lines are not refusals: they go
at the top of the page in plain words, possible promises first, and every one is resolved before the member posts.
Notes meant only for the assistant (such as adding --log) are printed here, not put on the page.

The page is a draft, labeled "Draft, edit before posting" at the top and beside every copy button. One static file:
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
_spec.loader.exec_module(sc)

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
                fix.append(("image", "Give the file name of this picture under image (render it first with render_social.mjs).", place))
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
                    fix.append(("image", "The file {} is not there yet. Render it first, or check the name.".format(img), place))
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
.dl{font-size:16px;color:var(--warn);font-weight:700}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:18px;margin-top:8px}
.grid.tall{grid-template-columns:repeat(auto-fill,minmax(200px,1fr))}
figure{margin:0;border:1px solid var(--line);border-radius:12px;padding:12px;background:#fff;break-inside:avoid}
figure img{display:block;width:100%;height:auto;border-radius:8px;border:1px solid var(--line);background:var(--panel)}
figcaption{margin-top:10px}
.alt{font-size:16px;color:var(--ink2);overflow-wrap:anywhere}
.alt b{color:var(--ink)}
.note{color:var(--ink2);font-size:16px}
.file{font-size:16px;color:var(--mute);margin:4px 0 0}
.phone ol{margin:8px 0 0;padding-left:24px}.phone li{margin:6px 0}
details>summary{cursor:pointer;min-height:44px;display:flex;align-items:center;font:800 22px/1.25 var(--sans)}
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
document.querySelectorAll("button[data-copy]").forEach(function(b){var label=b.textContent,timer;b.addEventListener("click",function(){
var t=document.getElementById(b.getAttribute("data-copy")).textContent;
function done(ok){b.textContent=ok?"Copied":"Select the words and copy them";clearTimeout(timer);timer=setTimeout(function(){b.textContent=label},1800)}
if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(function(){done(true)},function(){done(copyByHand(t))})}else{done(copyByHand(t))}})});
var folds=document.querySelectorAll("details[data-fold]");if(window.matchMedia("(max-width:700px)").matches){folds.forEach(function(d){d.open=false})}
window.addEventListener("beforeprint",function(){folds.forEach(function(d){d.open=true})});
"""


def s(x):
    """A field as plain text ("" for anything that is not a string)."""
    return x.strip() if isinstance(x, str) else ""


def copy_row(target, what):
    return ('<div class="row"><button class="btn" type="button" data-copy="{}" aria-live="polite">Copy {}</button>'
            '<span class="dl">{}</span></div>'.format(target, E(what), DRAFT))


def nice_date(d):
    try:
        x = datetime.date(*map(int, d.split("-")))
        return "{}, {} {}, {}".format(x.strftime("%A"), x.strftime("%B"), x.day, x.year)
    except (TypeError, ValueError, AttributeError):
        return d


KINDS = {"promise": "Possible promise", "keyword": "Comment keyword", "image": "Image", "hooks": "First line of the caption",
         "slides": "Number of slides", "reel-length": "Reel", "rotation": "Offer posts", "link-promise": "Link"}
PROMISE_NOTE = ("This line puts a time frame or a figure on what someone will get. If it reads as a promise of a result, "
                "take out the time frame or the figure.")


def for_member(look):
    """The LOOK lines that belong on the page: notes meant for the assistant (such as adding --log) stay in its output."""
    return [x for x in look if x[2] != "log" and "--log" not in x[1]]


def looks_html(p, look):
    """Every LOOK line for the member, possible promises first, with the words it is about, in plain words."""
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
            + "Tell Claude what you decided, and Claude will update this page.")
    return ('<section class="card looks" aria-labelledby="looks-h"><h2 id="looks-h">{}</h2><p>{}</p><ol>{}</ol></section>'
            .format(E(head), E(lead), "".join(items)))


def figures(p, key, word, found, out_dir, start):
    """One figure per picture: the image, its alt text and a copy button. start numbers the copy targets."""
    out = []
    for n, it in enumerate(sc.as_list(p.get(key)), 1):
        f = found.get((key, n))
        alt = s(it.get("alt")) if isinstance(it, dict) else ""
        rel = os.path.relpath(str(f.resolve()), str(out_dir.resolve())).replace(os.sep, "/")
        tid = "alt{}".format(start + n)
        out.append('<figure><img src="{}" alt="{}"><figcaption><h3>{} {}</h3><p class="file">File: {}</p>'
                   '<p class="alt"><b>Alt text:</b> <span id="{}">{}</span></p>{}</figcaption></figure>'.format(
                       E(urllib.parse.quote(rel, safe="/")), E(alt), E(word.capitalize()), n, E(f.name), tid, E(alt),
                       copy_row(tid, "alt text")))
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


def checklist(p, found):
    ig = p.get("platform") == "instagram"
    fmt = p.get("format")
    n_pics = sum(1 for k in found if k[0] in ("slides", "images"))
    items = []
    if ig:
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
            items.append("Paste the caption.")
        if any(k[0] == "stories" for k in found):
            items.append("Post the story frames in order. Stories have no alt text field, so the key words are on the frame itself.")
        if isinstance(p.get("keyword"), dict):
            items.append("Reply to each keyword comment in public, then send the first DM by hand. "
                         "Send the resource only after the person replies, and tell commenters to check Message Requests.")
        items.append("Once a month, check Settings, then Account Status.")
    else:
        items.append("Post the text{} on your Facebook Page.".format(
            " and the {} images in order, 01 first".format(n_pics) if n_pics > 1 else " and the image" if n_pics else ""))
        if n_pics:
            items.append("If Facebook offers an alt text field when you add or edit a photo, paste that image's alt text from this page.")
        if s(p.get("first_comment")):
            items.append("Then add the first comment with the link, as soon as the post is up.")
        if fmt == "reel":
            items.append("Hand the Reel brief to the Video Director well before posting day.")
    if p.get("ai_image") or any(isinstance(x, dict) and x.get("ai") for _, _, xs in image_lists(p) for x in xs):
        items.append("This post uses an AI-made image: turn on the AI label when you post, and never remove it.")
    items += ["After posting, answer every comment within the hour when you can.",
              "Check Message Requests every day: messages from people who do not follow you land there." if ig else
              "Check the Page inbox and Messenger's message requests every day.",
              "Reply to every DM within 24 hours, one question at a time.",
              "When it is up, tell Claude \"I posted it\" and paste the link."]
    return "".join('<li><label><input type="checkbox"> <span>{}</span></label></li>'.format(E(x)) for x in items)


def phone_box(found, out_dir, ig):
    """Where the images are, and plain steps to get them onto a phone (Build Room practice)."""
    if not found:
        return ""
    folders = sorted({os.path.relpath(str(f.resolve().parent), str(out_dir.resolve())).replace(os.sep, "/") for f in found.values()})
    where = " and ".join("the <b>{}</b> folder next to this page".format(E(x)) if x != "." else "the same folder as this page" for x in folders)
    return ('<section class="card phone" aria-labelledby="phone-h"><h2 id="phone-h">Getting the images onto your phone</h2>'
            '<p>The images are in {}. Each one is named under its picture below.</p><ol>'
            '<li>Send them to your phone: AirDrop (iPhone and Mac), Nearby Share (Android), email them to yourself, or put them in a '
            'cloud folder such as iCloud Drive, Google Drive or Dropbox and open it on your phone.</li>'
            '<li>Save each one to Photos (or Gallery).</li>'
            '<li>In {}, {}.</li></ol></section>'.format(
                where, "Instagram" if ig else "Facebook",
                "pick them in order: 01 first, then 02, and so on" if len(found) > 1 else "pick it from your photos"))


def build(p, look, found, out_dir):
    ig = p.get("platform") == "instagram"
    plat = "Instagram" if ig else "Facebook"
    fmt = str(p.get("format"))
    cap = p.get("caption") if isinstance(p.get("caption"), str) else ""
    o = ['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         '<title>Today\'s {} post, {}</title><style>{}</style></head><body>'.format(plat, E(str(p.get("date"))), CSS)]
    o.append('<header class="top"><div class="wrap"><p class="eyebrow">Build Room OS, {} {}, {}</p><h1>Today\'s {} post</h1>'
             '<p class="topic">{}</p><p class="draft">{}</p>{}</div></header><main class="wrap">'.format(
                 plat, E(FORMAT_NAMES.get(fmt, fmt)), E(nice_date(str(p.get("date")))), plat, E(s(p.get("topic")) or s(p.get("angle"))),
                 DRAFT, "" if for_member(look) else '<p class="clean">The checker found nothing to fix or look at. It is a backstop: read every word as yours before you post.</p>'))
    o.append(looks_html(p, look))
    o.append(phone_box(found, out_dir, ig))

    facts = [("Topic", s(p.get("topic"))), ("Angle", s(p.get("angle"))), ("Pillar", s(p.get("pillar"))),
             ("Built on", s(p.get("based_on"))), ("Kind", "{} post".format(p.get("kind")))]
    o.append('<section class="card"><h2>What this post is</h2><dl class="facts">{}</dl></section>'.format(
        "".join("<dt>{}</dt><dd>{}</dd>".format(k, E(v)) for k, v in facts if v)))

    hooks = sc.as_list(p.get("hooks"))
    if hooks:
        ch = p.get("hook_chosen")
        o.append('<section class="card"><h2>Three hooks</h2><ol class="hooks">{}</ol></section>'.format("".join(
            "<li>{}{}</li>".format(E(s(h)), '<span class="chosen">Chosen</span>' if i == ch else "") for i, h in enumerate(hooks))))

    if cap.strip():
        counts = ("{:,} of 2,200 characters. {} of 5 hashtags.".format(len(cap), len(sc.hashtags(cap))) if ig else
                  "{:,} characters. {} of 3 hashtags (or none) for Facebook.".format(len(cap), len(sc.hashtags(cap))))
        o.append('<section class="card"><h2>{}</h2><p class="counts">{}</p>'
                 '<p class="words" id="caption">{}</p>{}</section>'.format(
                     "Caption" if ig else "Post text (plainer for a Facebook Page)", counts, E(cap.strip()),
                     copy_row("caption", "the caption" if ig else "the post text")))
    fc = s(p.get("first_comment"))
    if fc:
        o.append('<section class="card"><h2>First comment</h2><p class="note">Add it as soon as the post is up.</p>'
                 '<p class="words" id="first-comment">{}</p>{}</section>'.format(E(fc), copy_row("first-comment", "the first comment")))

    k = p.get("keyword")
    if ig and isinstance(k, dict):
        part = ['<section class="card"><h2>The comment keyword: {}</h2><p class="note">For: {}. Send the first DM by hand; '
                'the resource goes out only after the person replies.</p>'.format(E(s(k.get("word"))), E(s(k.get("resource"))))]
        for key, title in (("first_dm", "First DM"), ("resource_dm", "After they reply")):
            if s(k.get(key)):
                part.append('<h3>{}</h3><p class="words" id="kw-{}">{}</p>{}'.format(title, key, E(s(k.get(key))), copy_row("kw-" + key, title.lower())))
        for n, r in enumerate([s(x) for x in sc.as_list(k.get("comment_replies")) if s(x)], 1):
            part.append('<h3>Public comment reply {}</h3><p class="words" id="kw-reply{}">{}</p>{}'.format(n, n, E(r), copy_row("kw-reply{}".format(n), "this reply")))
        o.append("".join(part) + "</section>")

    start = 0
    for key, word, title in (("slides", "slide", "Carousel slides, in order"), ("images", "image", "The image")):
        if any(k2[0] == key for k2 in found):
            o.append('<section class="card pics"><h2>{}</h2><div class="grid">{}</div></section>'.format(
                title, figures(p, key, word, found, out_dir, start)))
            start += 100
    if any(k2[0] == "stories" for k2 in found):
        o.append('<section class="card pics"><h2>Story frames</h2><p class="note">Instagram has no alt text field on Stories, so the '
                 'key words go on the frame itself. The alt text below is for your records and for any repost of the image.</p>'
                 '<div class="grid tall">{}</div></section>'.format(figures(p, "stories", "story frame", found, out_dir, 200)))

    r = p.get("reel")
    if isinstance(r, dict) and r:
        o.append('<section class="card"><details open{}><summary>Reel brief for the Video Director</summary><p class="note">Say '
                 '"make me a content video" and share this brief. The Video Director films and edits; nothing is posted for you.</p>'
                 '<p class="words" id="reel">{}</p>{}</details></section>'.format(
                     "" if fmt == "reel" else " data-fold", E(reel_text(r)), copy_row("reel", "the Reel brief")))

    o.append('<section class="card"><h2>Who would they send this to?</h2><p>{}</p></section>'.format(E(s(p.get("share_check")))))
    o.append('<section class="card"><details open data-fold><summary>Posting checklist</summary><ul class="check">{}</ul></details>'
             '</section>'.format(checklist(p, found)))
    o.append('</main><footer class="wrap">Build Room OS. This page is a file on your own computer: it sends nothing and posts nothing, '
             'and nothing on it promises followers, reach, sales or clients. You post it yourself, after you make it sound like you.</footer>'
             '<script>{}</script></body></html>'.format(JS))
    return "".join(o)


# --- the command ---------------------------------------------------------------------------------------------------

def usage(msg):
    print(msg)
    print("NEXT: Run: python3 social_today.py build social/posts/<date>-ig.json social/Today.html [--log social/log.json]")
    return 2


def main(argv):
    a = list(argv)
    log = None
    if "--log" in a:
        i = a.index("--log")
        if i + 1 >= len(a):
            return usage("--log needs the log file, usually social/log.json.")
        log = a[i + 1]
        del a[i:i + 2]
    if not a or a[0] not in ("check", "build") or (a[0] == "check" and len(a) != 2) or (a[0] == "build" and len(a) != 3):
        return usage("Usage: social_today.py check POST.json [--log FILE] | build POST.json OUT.html [--log FILE]")
    cmd, post = a[0], Path(a[1])
    out = Path(a[2]) if cmd == "build" else None
    if out is not None and out.suffix.lower() != ".html":
        return usage("The page must end in .html, usually social/Today.html.")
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
        found = image_problems(p, root, [root, post.resolve().parent], fix, look)
    again = "python3 social_today.py {} {}{}".format(cmd, " ".join(a[1:]), " --log " + log if log else "")
    head = "Today's page for {}: {}.".format(post.name, sc.summary(p) if p else "unreadable")
    if fix:
        return sc.report(head + " Not built." if cmd == "build" else head, fix, look,
                         "Fix the first line above ({}), then run: {}".format(fix[0][0], again))
    if cmd == "check":
        nxt = ("Resolve each LOOK line with the member (every possible promise first), then build: "
               if look else "Build the page: ") + "python3 social_today.py build {} social/Today.html{}".format(a[1], " --log " + log if log else "")
        return sc.report(head, fix, look, nxt)
    if out.is_dir():
        return usage("{} is a folder. Give the page a file name ending in .html, usually social/Today.html.".format(out))
    tmp = out.with_name("." + out.name + ".part")
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(build(p, look, found, out.parent), encoding="utf-8")
        os.replace(str(tmp), str(out))
    except OSError as e:
        try:
            tmp.unlink()
        except OSError:
            pass
        return usage("Cannot write {} ({}). Choose a folder you can write to, usually social/Today.html.".format(
            out, e.strerror or "the folder cannot be used"))
    nxt = "Open {} (double-click it) with the member. {}It is a draft: they edit, then post by hand.".format(
        out, "Resolve every line at the top first. " if look else "")
    sc.report("Wrote {} for {}: {}.".format(out, post.name, sc.summary(p)), fix, look, nxt)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
