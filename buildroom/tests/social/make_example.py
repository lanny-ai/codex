#!/usr/bin/env python3
"""The Social Engine worked example: a made-up coach's first week, made by running the real tools end to end.

Rowan Hale and Second Act Coaching are made up, and so is everyone else named here. Every web address is on example.com,
and GoHighLevel is the local fake (fake_ghl.py, 127.0.0.1) with its test key: no real account, key or host is used.

  python3 make_example.py --out FOLDER [--demo SKILL/assets/demo]

FOLDER is emptied first (only when it is empty or was made by this script) and filled with the member's folder as the
assistant would leave it after following SKILL.md: the Business File, the brand kit, Build mode's questions and answers,
the profile and the 90-day pillars, a week of posts with their images and today pages, a Reel brief, a groups answer,
DM replies, the week's go-ahead, GoHighLevel preview and --yes runs against the fake, and a scorecard from typed numbers.
transcript.md holds every command in order with its output; README.md lists them. proof/ holds each today page at 390
and 1280 px wide and printed to PDF, with what the browser measured.

--demo copies the parts a member looks at in Demo mode into the skill's assets/demo/ (text only: the today pages with each
picture described in words, so the connector can serve all of it; never the Business File, the log or anything from
GoHighLevel).

Needs Node with Playwright (for the images and the page proofs). Standard library only. Exit 0 when every step ran as
expected, 1 when one did not (the step and its output are printed).
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import argparse, json, os, re, shutil, subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
SK = HERE.parents[1] / "skills/buildroom-social-engine"
SCRIPTS = SK / "scripts"
TEMPLATE = SK / "references/business-file-template.md"
MARK = ".social-example"
WEEK = "2026-W50"
GO_AHEAD = "I read all four. Go ahead and put them in as drafts, I will check the times myself."

# --- the made-up member's Business File (filled from the template) ------------------------------------------------

NOTE = "_Made up for the Social Engine worked example: Rowan Hale, Second Act Coaching and everyone named here are not real._"
HEAD = {"**Owner:**": "Rowan Hale (made up)", "**Business:**": "Second Act Coaching (made up)",
        "**Last updated:**": "2026-11-28 by Brand Kit"}
FILE = {
    1: ("2026-11-02", "Business Snapshot", {
        "What I do": "Career-change coaching for people 50 and over, online, based in Vermont, USA",
        "Who I serve (niche + segment)": "Professionals 50 to 65 who left, or want to leave, a long career and want work that fits the next chapter",
        "Core result I deliver": "A clear next direction, named skills, and a written plan for the first conversations in a new field",
        "Current price / price range": "$1,800 for the 12-week Second Act Plan, paid once or in three payments of $600",
        "Lead sources today (how people find me)": "Referrals from past clients and a monthly talk at the town library",
        "Tools": "email platform: GoHighLevel · CRM: GoHighLevel · website/page builder: GoHighLevel · automation: GoHighLevel",
        "How someone books or buys (link if there is one)": "A free 30-minute call: https://example.com/book",
        "Background and credentials": "28 years in retail banking, left at 54; career coach since 2021",
        "A typical client result (the honest middle case, or \"none yet\")": "A written plan and three or four real conversations in the new field by week 12",
        "Never claim or promise": "A new job by a date; any salary figure; that age does not matter to employers",
        "Retired lines": "\"It's never too late\"; \"Find your passion\""}),
    2: ("2026-11-05", "Ideal Client Avatar", {
        "ICA name (fictional)": "Diane",
        "One-line profile (who + situation)": "57, twenty-plus years in one field, restless or recently let go, unsure what she is qualified for",
        "Awareness stage (Schwartz)": "Problem aware",
        "Buying trigger (what makes them act now)": "A restructuring, a birthday ending in zero, or a Sunday night dread that will not lift"}),
    3: ("2026-11-09", "Signature Offer", {
        "Offer name": "The Second Act Plan",
        "Core transformation promise (one sentence)": "From \"what am I even qualified for\" to a named direction and a plan you believe in",
        "Engagement structure (length, format)": "12 weekly video sessions, one to one, plus the Skills Map worksheet",
        "Named deliverables": "The Skills Map; a one-page direction statement; a first-conversations list",
        "Guarantee (full wording)": "None offered"}),
    4: ("2026-11-12", "Positioning & Messaging", {
        "Competitive alternative (what my best-fit client would do if I didn't exist)": "Send more applications for the same job they had",
        "Core differentiator (most ownable)": "Rowan changed careers at 54 and starts every client from what they already do well",
        "Value proposition (one sentence)": "Your experience is the starting point, not the thing to hide"}),
    5: ("2026-11-14", "Offer Page Copy", {
        "Chosen headline": "Your next chapter starts with what you already know",
        "Page status": "live · URL: https://example.com/second-act-plan"}),
    6: ("2026-11-18", "Funnel Map", {
        "Traffic strategy": "referrals · library talks · Instagram and Facebook (to start) · status: planned",
        "Funnel type + single conversion event": "Free worksheet, then a booked 30-minute call"}),
    7: ("2026-11-21", "Lead Capture", {
        "Lead magnet (format + title)": "Worksheet: The Second Act Skills Map (4 pages)",
        "Landing page": "status: live · URL: https://example.com/skills-map",
        "Thank-you page + delivery automation": "status: live, the worksheet goes out by email"}),
    22: ("2026-11-28", "Brand Kit", {
        "Brand kit": "made here · no logo yet · Design/System/design-system.md · locked",
        "Locked system": "cream, deep teal, rust · Caladea Bold for headlines, Inter for text",
        "Files": "Design/System/tokens.json"}),
}

TOKENS = {"schema": "buildroom-design/1", "name": "Second Act Coaching", "version": 1, "radius_px": 2,
          "color": {"bg": "#f7f3ea", "surface": "#efe8da", "ink": "#1f3a44", "muted": "#4f5f64", "accent": "#a9461f",
                    "accent_ink": "#ffffff", "line": "#d8cfbd"},
          "font": {"head": {"family": "Caladea", "weight": 700}, "body": {"family": "Inter"}},
          "brand": {"name": "Second Act Coaching", "source": "created", "palette": [], "font_files": {"head": [], "body": []},
                    "reverse": {"bg": "#1f3a44", "surface": "#29464f", "ink": "#f7f3ea", "muted": "#c4cfd1", "accent": "#f2a77d",
                                "accent_ink": "#1f3a44", "line": "#3e5a62"}}}

# --- Build mode: what the file held, what was asked, what was answered ---------------------------------------------

QUESTIONS = [
    ("1. Instagram, Facebook or both?",
     "Both. Instagram is where people my age are starting to find me; my Facebook Page has been quiet for a year."),
    ("2. Paste your current Instagram bio or Facebook Page intro.",
     "Rowan Hale. Career coach. Helping you find your passion. DM me!"),
    ("4. How many posts a week can you honestly keep up: 3, 5 or 7?", "Three. Plus the one Reel, if you write it for me."),
    ("5. Anything you will not do: talk on camera, post about family, name clients?",
     "Camera is fine. Nothing about my family, and I never name clients."),
    ("6. Two or three stories or opinions you find yourself telling clients again and again.",
     "Leaving the bank at 54 and writing down what I actually did all day, not my title. My first 20 applications going "
     "nowhere because I described my old job instead of the next one. And that knowing who to ask is a skill, not luck."),
]
SKIPPED = [
    ("3. What is the one thing you want people to do?", "§7 holds the Skills Map opt-in and §1 the booking link, so the bio link "
     "goes to the Skills Map and the booking link sits second."),
    ("7. Do you use GoHighLevel?", "§1 Tools names GoHighLevel for email, CRM, pages and automation. Phase 5 checks that Instagram "
     "and Facebook are connected in its Social Planner."),
]
PILLARS = ["Is it too late to change careers?", "Skills you already have", "My own second act"]

PROFILE = """# Profile (draft, edit before pasting)

Made-up example: Rowan Hale and Second Act Coaching are not real. Written {date} from the Business File (§1 to §7) and Build
mode's answers. Rowan pastes each piece into Instagram and Facebook by hand.

## Bio (two versions, 150 characters or fewer)

A. Career change after 50. I left banking at 54. Now I help you start from what you already do well. Free Skills Map below.

B. Changing careers after 50? Start with the skills you already have. Former banker, career coach. Free worksheet below.

Retired lines kept out: "It's never too late", "Find your passion".

## Name field (one search phrase)

Rowan Hale | Career Change After 50

## Bio links, in order (up to five)

1. The Second Act Skills Map (free worksheet, §7): https://example.com/skills-map
2. Book a free 30-minute call (§1): https://example.com/book
3. The Second Act Plan (§5): https://example.com/second-act-plan

## Highlights (named for the buyer's questions)

Start here · Too late? · Skills Map · How coaching works · My second act

## Profile photo check

Face filling most of the circle, plain background, the same photo on Instagram and the Facebook Page.

## Facebook Page basics

- Name: Rowan Hale, Career Change Coach
- Intro: Career change after 50, starting from the skills you already have. Former banker, career coach since 2021.
- Action button: Book now, to https://example.com/book
- Website field: https://example.com/skills-map
"""

PILLARS_MD = """# Pillars (held for 90 days, until {until})

Made-up example. Three pillars in the words of Diane, Rowan's made-up ideal client (§2), each pointing at the Second Act
Plan (§3).

1. **{p0}** The question under every first message. Answered honestly, with what changes after 50 and what does not.
   Points at the offer because the Plan starts by naming a direction that fits this stage of life.
2. **{p1}.** Carousels that name skills a long career builds. Points at the offer because the Plan's first month is the
   Skills Map, and the free worksheet is the bio link.
3. **{p2}.** Rowan's own story from the bank to coaching, told in small honest pieces. Points at the offer because it is
   the proof behind "start from what you already know" while there is no client story with social permission yet.

Rhythm: three posts a week (Tuesday, Wednesday, Thursday) plus one Reel on Friday, on camera, filmed and edited with the
Video Director. Mostly value; an offer post at most about one in ten. Comment-keyword offers on Instagram only, at most one
post in four, for the Skills Map.
"""

STORIES = """# Story bank

Made-up example. From Build mode, question 6, in Rowan's words.

1. Leaving the bank at 54 and writing down what I actually did all day, not my title. (Pillars 2 and 3)
2. My first 20 applications going nowhere because I described my old job instead of the next one. (Pillars 1 and 3)
3. Knowing who to ask is a skill, not luck. (Pillar 2)
"""

# --- the week's posts --------------------------------------------------------------------------------------------

AUTHOR = "Rowan Hale, Second Act Coaching"
BRAND = "../../Design/System/tokens.json"
CAROUSEL = [
    {"kind": "hook", "title": "Your old job taught you *more* than your résumé says.", "sub": "Four skills that carry over after 50",
     "alt": "Your old job taught you more than your résumé says. Below it: four skills that carry over after 50."},
    {"kind": "point", "title": "Calm on the bad day", "body": "You have handled the worst day before. A new team notices that early.",
     "alt": "1. Calm on the bad day. You have handled the worst day before. A new team notices that early."},
    {"kind": "point", "title": "Explaining hard things simply", "body": "Years of training new people is teaching. Call it that.",
     "alt": "2. Explaining hard things simply. Years of training new people is teaching. Call it that."},
    {"kind": "point", "title": "Knowing who to ask", "body": "A network built over decades is a skill, not luck.",
     "alt": "3. Knowing who to ask. A network built over decades is a skill, not luck."},
    {"kind": "point", "title": "Finishing what you start", "body": "Long years in one place show you stay through the hard middle.",
     "alt": "4. Finishing what you start. Long years in one place show you stay through the hard middle."},
    {"kind": "cta", "title": "Which one is yours?", "sub": "Save this for the next time you feel you are starting from zero.",
     "alt": "Which one is yours? Save this for the next time you feel you are starting from zero."},
]
STORY_FRAMES = [
    {"kicker": "New post", "title": "Four skills your old job gave you", "body": "Swipe through it on my feed today.",
     "alt": "New post. Four skills your old job gave you. Swipe through it on my feed today."},
    {"kicker": "Quick question", "title": "Which skill did your last job teach you?", "body": "Answer in the question sticker.",
     "alt": "Quick question. Which skill did your last job teach you? Answer in the question sticker."},
    {"kicker": "Free worksheet", "title": "Map your own skills", "body": "The Second Act Skills Map. Tap the link sticker.",
     "alt": "Free worksheet. Map your own skills. The Second Act Skills Map. Tap the link sticker."},
]
CARD = {"kicker": "Free worksheet", "headline": "Map your skills *before* you apply anywhere", "sub": "The Second Act Skills Map, 4 pages"}
CARD_ALT = ("Map your skills before you apply anywhere. Above it: free worksheet. "
            "Below: The Second Act Skills Map, 4 pages.")
FB_COPY = {"kicker": "Career change after 50", "headline": "Your old job taught you *more* than your résumé says",
           "sub": "Four skills that carry over"}
FB_ALT = ("Your old job taught you more than your résumé says. Above it: career change "
          "after 50. Below: four skills that carry over.")
COVER = [{"kicker": "", "title": "What 28 years in a bank taught me", "body": "Four skills that came with me",
          "alt": "What 28 years in a bank taught me. Four skills that came with me."}]

TAGS_IG = "#careerchange #over50 #secondact #newcareer"
TUE_CAPTION = ("Your old job taught you more than your résumé says.\n\n"
               "When I left the bank at 54, I wrote down what I actually did all day. Not my title. The work. Four skills kept "
               "showing up, and every one of them mattered in coaching.\n\n"
               "Swipe through and count how many you already have. Save this for the next time you feel you are starting from zero.\n\n"
               + TAGS_IG)
WED_CAPTION = ("Do not send one application until you have mapped your skills.\n\n"
               "My first 20 applications after the bank went nowhere. I was describing my old job instead of the work I wanted "
               "next. So I made a 4-page worksheet that turns a long career into the skills a new field looks for. I use it with "
               "every client in our first week.\n\n"
               "Want a copy? Comment MAP and I will send it to you by DM. If you do not follow me, check your Message Requests.\n\n"
               "#careerchange #over50 #jobsearch")
THU_CAPTION = ("Your old job taught you more than your résumé says.\n\n"
               "When I left the bank at 54, I wrote down what I actually did all day. Four skills kept showing up: staying calm "
               "on the bad day, explaining hard things simply, knowing who to ask, and finishing what you start.\n\n"
               "If you are thinking about a change after 50, start by naming yours. I made a free worksheet for it, the Second "
               "Act Skills Map. The link is in the first comment.")
FRI_CAPTION = ("What 28 years in a bank taught me.\n\n"
               "Four skills came with me into coaching, and none of them were on my résumé. Watch to the end for the one I "
               "almost left off.\n\n"
               "Send this to a friend who thinks they are starting from zero.\n\n" + TAGS_IG)
HOOKS_TUE = ["What did 30 years in one job actually teach you?", "Your old job taught you more than your résumé says.",
             "At 54 I thought I had nothing to offer a new field."]
SHARE_TUE = "A friend who just left a long career and feels they are starting over, because it names four skills they can claim today."
BASED_TUE = "Story bank 1: my own notes from leaving the bank at 54, listing what I actually did each day"


def post(pid, plat, fmt, pillar, topic, angle, based, hooks, chosen, caption, share, **kv):
    p = {"id": pid, "date": pid[:10], "platform": plat, "kind": "value", "format": fmt, "pillar": pillar, "topic": topic,
         "angle": angle, "based_on": based, "hooks": hooks, "hook_chosen": chosen, "caption": caption, "first_comment": "",
         "share_check": share, "slides": [], "stories": [], "images": [], "keyword": None, "proof": [], "ai_image": False,
         "ai_label": False, "reel": None}
    p.update(kv)
    return p


def specs():
    return {
        "2026-12-08-ig": {"id": "2026-12-08-ig", "layout": "ig-carousel", "ratio": "4:5", "format": "jpg", "brand": BRAND, "copy": {"author": AUTHOR},
                          "slides": CAROUSEL},
        "2026-12-08-story": {"id": "2026-12-08-story", "layout": "story", "format": "jpg", "brand": BRAND, "copy": {"author": AUTHOR},
                             "frames": STORY_FRAMES},
        "2026-12-09-ig": {"id": "2026-12-09-ig", "layout": "ig-card", "ratio": "4:5", "format": "jpg", "brand": BRAND, "alt": CARD_ALT,
                          "copy": dict(CARD, author=AUTHOR)},
        "2026-12-10-fb": {"id": "2026-12-10-fb", "layout": "fb-post", "ratio": "4:5", "format": "jpg", "brand": BRAND, "ground": "reverse", "alt": FB_ALT,
                          "copy": dict(FB_COPY, author=AUTHOR)},
        "2026-12-11-cover": {"id": "2026-12-11-cover", "layout": "story", "format": "jpg", "brand": BRAND, "ground": "reverse", "copy": {"author": AUTHOR},
                             "frames": COVER},
    }


def posts():
    slides = [{"image": "renders/2026-12-08-ig_{:02d}.jpg".format(i), "headline": s.get("title") or s.get("quote"), "alt": s["alt"]}
              for i, s in enumerate(CAROUSEL, 1)]
    stories = [{"image": "renders/2026-12-08-story_{:02d}.jpg".format(i), "alt": f["alt"]} for i, f in enumerate(STORY_FRAMES, 1)]
    tue = post("2026-12-08-ig", "instagram", "carousel", PILLARS[1], "Four skills a long career gives you",
               "Name the work, not the title", BASED_TUE, HOOKS_TUE, 1, TUE_CAPTION, SHARE_TUE, slides=slides, stories=stories)
    wed = post("2026-12-09-ig", "instagram", "card", PILLARS[0], "Map your skills before you apply",
               "The applications go nowhere until the skills have names",
               "Story bank 2: my first 20 applications after the bank going nowhere",
               ["Do you know which of your skills a new field will pay for?",
                "Do not send one application until you have mapped your skills.",
                "My first 20 applications after the bank went nowhere."], 1, WED_CAPTION,
               "A friend who is about to start applying for new work, because the worksheet is the step before any application.",
               images=[{"image": "renders/2026-12-09-ig.jpg", "alt": CARD_ALT, "ai": False}],
               keyword={"word": "MAP", "resource": "The Second Act Skills Map, my free 4-page worksheet", "from": "lead-capture",
                        "first_dm": "Thanks for commenting! Would you like me to send the Skills Map here?",
                        "resource_dm": "Here it is: https://example.com/skills-map. Start with page 2, it takes about 20 minutes.",
                        "send_after_reply": True,
                        "comment_replies": ["Sent you a DM. If you do not see it, check your Message Requests.",
                                            "Just messaged you, have a look in your DMs.",
                                            "Sent you a quick question by DM. Check Message Requests if you do not follow me."]})
    thu = post("2026-12-10-fb", "facebook", "card", PILLARS[1], "Four skills a long career gives you",
               "The Tuesday carousel, adapted for the Page", BASED_TUE, HOOKS_TUE, 1, THU_CAPTION, SHARE_TUE,
               first_comment="The Second Act Skills Map, free, 4 pages: https://example.com/skills-map",
               images=[{"image": "renders/2026-12-10-fb.jpg", "alt": FB_ALT, "ai": False}])
    fri = post("2026-12-11-ig", "instagram", "reel", PILLARS[2], "What 28 years in a bank taught me",
               "Four skills that came along, told on camera", "Story bank 1 and 3: leaving the bank at 54; knowing who to ask",
               ["What did 28 years in a bank teach me?", "What 28 years in a bank taught me.",
                "On my last day at the bank I made a list."], 1, FRI_CAPTION,
               "A friend who thinks they are starting from zero, because it shows four skills coming along to a new field.",
               images=[{"image": "renders/2026-12-11-cover_01.jpg", "alt": COVER[0]["alt"], "ai": False}],
               reel={"seconds": 45, "style": "on camera", "hook_3s": "What 28 years in a bank taught me",
                     "beats": ["Me at my desk with the list I wrote on my last day at the bank",
                               "Calm on the bad day: the branch flood in 2009",
                               "Explaining hard things simply: training every new teller",
                               "Knowing who to ask, and finishing what you start",
                               "Which one is yours? Send this to a friend"],
                     "on_screen": ["What 28 years in a bank taught me", "1. Calm on the bad day", "2. Explaining hard things simply",
                                   "3. Knowing who to ask", "4. Finishing what you start", "Which one is yours?"],
                     "cover": "What 28 years in a bank taught me", "handoff": "Video Director", "avatar": False})
    return [tue, wed, thu, fri]


GROUP = {"group": "Career Changers Over 50 (a made-up Facebook group)",
         "question": "Is 58 too old to switch from teaching to something new? Where would I even start?",
         "answer": ("Not too old to start, and you are starting with more than you think. Before you look at job listings, write "
                    "down what you actually did in a normal week of teaching, not your title. Planning a term, calming a room, "
                    "explaining one idea five ways, talking with worried parents. Then look for roles that need those things: "
                    "training, customer education, program coordination. When I left banking at 54 that list was the most useful "
                    "page I wrote.")}

DMS = [  # (id, platform, who, situation, their words, reply, exchanges, at)
    ("D1", "ig", "Maya", "price", "Hi Rowan, saw your carousel. How much is your coaching?",
     "Thanks for asking straight out, Maya. The Second Act Plan is 12 weekly sessions for $1,800, paid once or in three "
     "payments of $600. What has you thinking about a change right now?", 0, "2026-12-08T19:05", "2026-12-09T08:40"),
    ("D2", "fb", "Lou", "how", "How does your coaching actually work? I've never done anything like it.",
     "Good question, Lou, and a lot of people ask it. We meet once a week on video for 12 weeks, and the first month is about "
     "naming your skills and the kind of work you want next. What kind of work are you in now?", 0, "2026-12-10T12:20",
     "2026-12-10T17:15"),
]
LOU_NO = "Thanks, but I've decided to stay where I am for now. Please don't follow up."

TYPED = {"posts": 3, "reels": 1, "reach": 1240, "saves": 31, "shares": 12, "profile_visits": 58, "link_clicks": 9, "dms_started": 5,
         "signups": 4, "calls_booked": 1}

DEMO_README = """# Social Engine demo week (made up)

Rowan Hale and Second Act Coaching are made up, and so is everyone named here, and so are the numbers. This is the week
Demo mode shows a member before they start ("Show me how the social engine works"). It was made by running the Social
Engine's own scripts end to end (tests/social/make_example.py); nothing here is a real account, post, client or number.

Rowan uses GoHighLevel, so some pages say a post is in Social Planner. GoHighLevel is optional: most members post by hand
from the Instagram or Facebook app, and the page then gives those steps instead. A post day takes about 20 minutes once
the routine is familiar, and up to 40 in the first two weeks.

Open in this order:
1. `build-mode.md`: what the Business File already held, the five questions asked, and the answers.
2. `profile.md` and `pillars.md`: the first useful output.
3. `Today-2026-12-08-ig.html`: Tuesday's Instagram carousel with its story frames.
4. `Today-2026-12-09-ig.html`: Wednesday's Instagram card, the week's one comment-keyword post.
5. `Today-2026-12-10-fb.html`: Thursday's Facebook Page post, adapted from Tuesday's.
6. `Today-2026-12-11-ig.html`: Friday's Reel brief for the Video Director.
7. `replies/`: a reply to "how much?", and a final no answered with one closing line, then nothing more.
8. `groups/`: an answer for a Facebook group, with no link and no pitch.
9. `weeks/2026-W50.json`: the member's go-ahead for the week, in their words.
10. `scorecards/2026-W50.md`: the scorecard from typed numbers, each number labeled with where it came from.

The demo is text only, so it works the same through the Build Room connector. Where a member's own page shows a finished
picture, the demo page says so and gives its alt text, which carries the words on it. A member's own slides are branded
cards in their brand kit's colors and fonts: 1080x1350 (4:5) for a member who schedules through GoHighLevel, 1080x1440
(3:4) by default for posting in the Instagram app, and 1080x1920 for story frames and the Reel cover.
"""

# Demo mode ships text only (the connector serves only text files): each picture is described in words.
DEMO_IMAGES = []
LEFT_OUT = ('<p class="file">Demo, text only: no picture here. On a member\'s own page the finished image is here, a card in their brand colors.</p>')
DEMO_BANNER = ('<div class="rough" style="border-radius:16px">Example only. Rowan Hale, Second Act Coaching, every person and every number here are made up. '
               'Do not post this.</div>')


def demo_page(html):
    """A today page as Demo mode ships it: a made-up banner at the top, and every image replaced by its words."""
    html = re.sub(r'<div class="shot" data-say="([^"]*)" style="[^"]*"></div>', r'<div class="shot"><span>\1</span></div>', html)
    html = re.sub(r'<img src="renders/[^"]+" alt="[^"]*">', LEFT_OUT, html)
    return re.sub(r'(<header class="hero[^"]*"><div class="in">)', lambda m: m.group(1) + DEMO_BANNER, html, count=1)

PROOF_JS_PDF = "const pdf = await p.pdf({ format: 'Letter', path: outDir + '/today.pdf' });"


# --- running the tools --------------------------------------------------------------------------------------------

class Run:
    def __init__(self, out, base=None):
        self.out, self.base, self.steps = out, base, []

    def clean(self, text):
        text = text.replace(str(self.out) + os.sep, "").replace(str(self.out), ".").replace(str(SK), "<skill>")
        if self.base:
            text = text.replace(self.base, "<fake GoHighLevel>")
        return text

    def __call__(self, note, cmd, expect=0, env=None):
        tool = cmd[0]
        if tool.endswith(".py"):
            argv = [sys.executable, "-B", str(SCRIPTS / tool)] + cmd[1:]
            shown = "python3 <skill>/scripts/" + tool
        else:
            argv = ["node", str(SCRIPTS / tool)] + cmd[1:]
            shown = "node <skill>/scripts/" + tool
        e = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        e = {k: v for k, v in e.items() if not k.startswith("GHL_")}
        e.update(env or {})
        r = subprocess.run(argv, cwd=str(self.out), capture_output=True, text=True, env=e, timeout=600)
        out = self.clean((r.stdout + r.stderr).rstrip())
        line = " ".join([shown] + [quote(a) for a in cmd[1:]])
        self.steps.append((note, line, out, r.returncode))
        if r.returncode != expect:
            raise SystemExit("Step failed (exit {}, expected {}): {}\n$ {}\n{}".format(r.returncode, expect, note, line, out))
        return out


def quote(a):
    a = str(a)
    return a if re.fullmatch(r"[\w./:=@%+,-]+", a) else "'" + a.replace("'", "'\\''") + "'"


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json(path, data):
    write(path, json.dumps(data, indent=1, ensure_ascii=False) + "\n")


def business_file():
    lines = TEMPLATE.read_text(encoding="utf-8").splitlines()
    out, sec = [], None
    for i, line in enumerate(lines):
        m = re.match(r"## (\d+)\. ", line)
        if m:
            sec = int(m.group(1))
        for k, v in HEAD.items():
            if line.startswith(k):
                line = "{} {}".format(k, v)
        if line.startswith("# Build Room Business File"):
            out += [line, "", NOTE]
            continue
        if sec in FILE:
            date, by, fields = FILE[sec]
            if line.startswith("**Status:** not started"):
                line = "**Status:** complete · **Updated:** {} · **By:** {}".format(date, by)
            for label, value in fields.items():
                if line.startswith("- **" + label):
                    line = line.rstrip()
                    if line.endswith((":", ":**")):
                        line += " " + value
                    else:  # a field the template fills with blank markers: the value replaces them
                        line = line[:line.index(":**") + 3] + " " + value
        out.append(line)
    text = "\n".join(out) + "\n"
    missing = [(s, l) for s, (_, _, f) in FILE.items() for l, v in f.items() if (" " + v) not in text]
    if missing:
        raise SystemExit("Business File labels not found in the template: {}".format(missing))
    return text


def build_mode_md(log):
    rows = ["# Build mode (made-up example)", "",
            "Rowan Hale and Second Act Coaching are made up. Phase 0 read §1 to §7, §13 to §19 and §22 of the Business File "
            "first, then asked only what it did not hold, one question at a time. Five questions were asked (the limit is "
            "seven) before the first useful output: `profile.md` and `pillars.md`.", "", "## Asked", ""]
    for q, a in QUESTIONS:
        rows += ["**Q{}**".format(q), "", "> " + a, ""]
    rows += ["## Not asked (the Business File already held it)", ""]
    for q, why in SKIPPED:
        rows += ["- **Q{}** {}".format(q, why)]
    rows += ["", "## First useful output", "",
             "- `profile.md`: two bio drafts, the name field with a search phrase, bio links led by the §7 Skills Map, highlights, "
             "Facebook Page basics.",
             "- `pillars.md`: three pillars held for 90 days, until {}.".format(log["settings"]["pillars_until"]),
             "- `log.json` started with the platforms, three posts a week, the pillars, an on-camera Reel, GoHighLevel on.", ""]
    return "\n".join(rows)


PAGES = ["2026-12-08-ig", "2026-12-09-ig", "2026-12-10-fb", "2026-12-11-ig"]


def proofs(out):
    sys.path.insert(0, str(HERE))
    from run_tests import PAGE_JS
    js = PAGE_JS.replace("const pdf = await p.pdf({ format: 'Letter' });", PROOF_JS_PDF)
    if PROOF_JS_PDF not in js:
        raise SystemExit("The page check script changed; update PROOF_JS_PDF in make_example.py.")
    tool = out / "proof" / "page_check.js"
    write(tool, js)
    for pid in PAGES:
        d = out / "proof" / pid
        d.mkdir(parents=True, exist_ok=True)
        page = out / "social" / "Today-{}.html".format(pid)
        r = subprocess.run(["node", str(tool), str(page), str(d)], capture_output=True, text=True, timeout=300)
        try:
            res = json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            raise SystemExit("The page check for {} did not run: {}".format(pid, (r.stdout + r.stderr)[-600:]))
        write_json(d / "measure.json", res)
    tool.unlink()


def make(out, demo=None):
    sys.path.insert(0, str(HERE))
    import fake_ghl
    if out.exists() and any(out.iterdir()) and not (out / MARK).exists():
        raise SystemExit("{} is not empty and was not made by this script; give an empty or new folder.".format(out))
    shutil.rmtree(str(out), ignore_errors=True)
    out.mkdir(parents=True)
    write(out / MARK, "Made by tests/social/make_example.py. Rebuilt from scratch on every run.\n")
    soc = out / "social"

    # Earlier sessions left these: the Business File (§1 to §7, §22) and the Brand Kit's tokens.
    write(out / "BUILDROOM_BUSINESS_FILE.md", business_file())
    write_json(out / "Design/System/tokens.json", TOKENS)

    fake = fake_ghl.Fake()
    base = fake.start()
    run = Run(out, base)
    ghl = {"GHL_TOKEN": fake_ghl.TOKEN, "GHL_LOCATION_ID": fake_ghl.LOC, "GHL_API_BASE": base, "BUILDROOM_TEST_FAKE_GHL": "1"}
    try:
        # Build mode, Phases 1 and 2: the log, the pillars, the profile.
        run("Phase 1: start the log with the platforms, the rhythm, the three pillars and the settings from Build mode.",
            ["social_log.py", "init", "--platforms", "instagram,facebook", "--posts-per-week", "3", "--pillars"] + PILLARS +
            ["--reel-style", "on-camera", "--daily-minutes", "20", "--scorecard-day", "Sunday", "--ghl", "yes",
             "--bio-link", "https://example.com/skills-map", "--profile-date", "2026-12-06", "--date", "2026-12-06"])
        log = json.loads((soc / "log.json").read_text(encoding="utf-8"))
        write(soc / "build-mode.md", build_mode_md(log))
        write(soc / "profile.md", PROFILE.format(date="2026-12-06"))
        write(soc / "pillars.md", PILLARS_MD.format(until=log["settings"]["pillars_until"], p0=PILLARS[0], p1=PILLARS[1], p2=PILLARS[2]))
        write(soc / "story-bank.md", STORIES)

        # The week's drafts: rotation and keyword checks, images, post files, the checker, the pages.
        run("Before drafting: value or offer next?", ["social_log.py", "next-kind"])
        run("Before the Wednesday keyword post: may it ask for a comment keyword?", ["social_log.py", "keyword-ok"])
        names = []
        for sid, sp in specs().items():
            write_json(soc / "specs" / (sid + ".json"), sp)
            names.append("social/specs/{}.json".format(sid))
        run("Render every image of the week from the brand kit (4:5 for Instagram, since this week goes through GoHighLevel).",
            ["render_social.mjs"] + names + ["--out", "social/renders"])
        files = []
        for p in posts():
            write_json(soc / "posts" / (p["id"] + ".json"), p)
            files.append("social/posts/{}.json".format(p["id"]))
            run("Check {} ({} {}).".format(p["id"], p["platform"], p["format"]),
                ["social_check.py", "post", files[-1], "--log", "social/log.json"])
        reel = posts()[3]
        write_json(soc / "reels" / "2026-12-11.json", reel)
        run("The Reel brief's copy for the Video Director passes the checker too.", ["social_check.py", "post", "social/reels/2026-12-11.json"])
        run("The whole week together: one keyword post in any four Instagram posts, the offer rotation.",
            ["social_check.py", "week"] + files + ["--log", "social/log.json"])
        write_json(soc / "groups" / "2026-12-08.json", GROUP)
        run("Groups mode: Rowan's answer in a Facebook group, checked for links and pitches.",
            ["social_check.py", "group", "social/groups/2026-12-08.json"])

        # Words someone wrote go to a file (written with the file-writing tool, never through the shell), then the file is passed.
        def inbox(name, text):
            write(soc / "inbox" / name, text + "\n")
            return "social/inbox/" + name

        # The weekly go-ahead, then GoHighLevel: previews first, --yes only after the go-ahead, all against the fake.
        run("Rowan read all four posts and said go ahead, in these words (saved to a file exactly as typed).",
            ["social_log.py", "approve-week", "--week", WEEK, "--posts"] + PAGES + ["--words-file", inbox("go-ahead.txt", GO_AHEAD), "--date", "2026-12-06"])
        wf = "social/weeks/{}.json".format(WEEK)
        run("GoHighLevel setup, the preview (reads only).", ["ghl_social.py", "setup"], env=ghl)
        run("GoHighLevel setup after Rowan's go-ahead.", ["ghl_social.py", "setup", "--yes"], env=ghl)
        run("Run again: nothing is made twice.", ["ghl_social.py", "setup", "--yes"], env=ghl)
        run("Schedule the approved week, the preview (reads only).", ["ghl_social.py", "schedule", wf], env=ghl)
        run("Schedule after Rowan's go-ahead: drafts in Social Planner (the 4:5 images uploaded first). Tuesday's story frames stay by "
            "hand, since two of them need a sticker Social Planner cannot add.",
            ["ghl_social.py", "schedule", wf, "--yes"], env=ghl)
        run("Run again: posts already in Social Planner are left as they are.", ["ghl_social.py", "schedule", wf, "--yes"], env=ghl)
        run("The comment-to-DM texts for Wednesday's MAP post, the preview.", ["ghl_social.py", "keyword", "social/posts/2026-12-09-ig.json"], env=ghl)
        run("The comment-to-DM texts after Rowan's go-ahead.", ["ghl_social.py", "keyword", "social/posts/2026-12-09-ig.json", "--yes"], env=ghl)
        if fake.problems or fake.pipeline_writes or any(p.get("status") not in ("draft", "scheduled") for p in fake.posts):
            raise SystemExit("The fake GoHighLevel saw a problem: {} {}".format(fake.problems, fake.pipeline_writes))
        for p, f in zip(posts(), files):
            run("Build the today page for {}: it reads the log's GoHighLevel setting and social/ghl/ (what is in Social Planner, "
                "and whether the keyword workflow sends the first DM).".format(p["id"]),
                ["social_today.py", "build", f, "social/Today-{}.html".format(p["id"]), "--log", "social/log.json"])

        # The week happens: Rowan posts (Social Planner drafts and the app), logs each post, answers DMs by hand.
        for p in posts():
            run("Rowan posted {} and said \"I posted it\".".format(p["id"]),
                ["social_log.py", "post", "--id", p["id"], "--platform", p["platform"], "--kind", p["kind"], "--format", p["format"],
                 "--pillar", p["pillar"], "--date", p["date"]] + (["--keyword"] if p["keyword"] else []))
        for did, plat, who, sit, said, text, ex, at, at2 in DMS:
            run("{} wrote to Rowan ({}); their name and words saved to files first.".format(who, sit),
                ["social_log.py", "dm", "add", "--platform", plat, "--who-file", inbox(did + "-who.txt", who),
                 "--situation", sit, "--said-file", inbox(did + "-said.txt", said), "--at", at])
            rf = "social/replies/{}-{}.json".format(at[:10], did)
            write_json(out / rf, {"situation": sit, "their_words": said, "text": text, "exchanges": ex, "dm": did})
            run("Check the reply to {} before Rowan sends it by hand.".format(who), ["social_check.py", "reply", rf, "--log", "social/log.json"])
            run("Rowan sent it by hand.", ["social_log.py", "dm", "reply", did, "--text-file", inbox(did + "-reply.txt", text), "--at", at2])
        run("Maya booked a call from the bio link.", ["social_log.py", "dm", "stage", "D1", "call-booked", "--date", "2026-12-10"])
        run("Lou wrote back: a final no.", ["social_log.py", "dm", "said", "D2", "--said-file", inbox("D2-said-2.txt", LOU_NO), "--situation", "no", "--at", "2026-12-11T09:02"])
        run("Mark it final: Lou gets nothing more after one closing line.", ["social_log.py", "dm", "stage", "D2", "no", "--date", "2026-12-11"])
        close = run("The only replies allowed after a final no.", ["social_log.py", "dm", "close-lines"])
        line = next(l.strip().strip('"') for l in close.splitlines() if l.strip().startswith(("1.", "\"")) or "Thank you for the reply" in l)
        line = re.sub(r"^\d+\.\s*", "", line).strip().strip('"')
        rf = "social/replies/2026-12-11-D2-no.json"
        write_json(out / rf, {"situation": "no", "their_words": LOU_NO, "text": line, "exchanges": 1, "dm": "D2"})
        run("Check the closing line to Lou.", ["social_check.py", "reply", rf, "--log", "social/log.json"])
        run("Rowan sent the closing line by hand.", ["social_log.py", "dm", "reply", "D2", "--text-file", inbox("D2-reply-2.txt", line), "--at", "2026-12-11T10:30"])
        run("Anything else to Lou is refused.", ["social_log.py", "dm", "reply", "D2", "--text-file", inbox("D2-reply-3.txt", "Just checking in again!"), "--at", "2026-12-12T10:00"], expect=2)
        run("Messages waiting for a reply (within 24 hours).", ["social_log.py", "due", "--now", "2026-12-13T20:00"])

        # Scorecard day: typed numbers, the scorecard, a winner, the Business File lines.
        write_json(soc / "manual" / (WEEK + ".json"), TYPED)
        run("Scorecard day: the numbers Rowan typed from Instagram and Facebook.",
            ["social_scorecard.py", "week", "--week", WEEK, "--manual", "social/manual/{}.json".format(WEEK), "--log", "social/log.json",
             "--out", "social/scorecards", "--date", "2026-12-13"])
        run("Tuesday's carousel goes to the winners folder.",
            ["social_log.py", "winner", "--id", "2026-12-08-ig", "--why-file", inbox("why-2026-12-08-ig.txt", "Most saves of the week, and Maya's DM started from it")])
        run("The Business File lines to paste (the script never edits the file).",
            ["social_log.py", "file-lines", "--file", "BUILDROOM_BUSINESS_FILE.md", "--status", "complete", "--date", "2026-12-13"])
    finally:
        fake.stop()
    # The rules: delete the social/inbox/ files once they are logged (they hold other people's words).
    for f in sorted((out / "social/inbox").glob("*")):
        f.unlink()
    if fake_ghl.TOKEN in "".join(s[2] for s in run.steps):
        raise SystemExit("The test key showed up in an output.")

    proofs(out)
    write(out / "transcript.md", transcript(run.steps))
    write(out / "README.md", readme(run.steps))
    if demo:
        copy_demo(out, demo)
    return run.steps


def transcript(steps):
    rows = ["# Transcript (made-up example)", "",
            "Every command the assistant ran for Rowan Hale's first week, in order, run from the folder that holds the Business "
            "File, with its output. `<skill>` is the skill folder. GoHighLevel is the local fake with its test key.", ""]
    for i, (note, line, out, code) in enumerate(steps, 1):
        rows += ["## {}. {}".format(i, note), "", "```", "$ " + line, out, "```", ""]
    return "\n".join(rows)


def readme(steps):
    rows = ["# Worked example: a made-up coach's first week", "",
            "Rowan Hale and Second Act Coaching are made up, and so is everyone named here (Diane, Maya, Lou). Web addresses are "
            "on example.com. GoHighLevel is the local fake from the tests (127.0.0.1, test key); no real account, key or host "
            "was used.", "",
            "Rebuild it (Node with Playwright needed for the images and the page proofs):", "",
            "```", "python3 <buildroom>/tests/social/make_example.py --out <this folder> --demo <buildroom>/skills/buildroom-social-engine/assets/demo",
            "```", "",
            "## What is here", "",
            "- `BUILDROOM_BUSINESS_FILE.md` (from the repo template, §1 to §7 and §22 filled) and `Design/System/tokens.json` (the brand kit).",
            "- `social/build-mode.md`: the questions Build mode asked (five of at most seven) and the answers; `profile.md`, "
            "`pillars.md`, `story-bank.md`.",
            "- `social/posts/`: Tuesday Instagram carousel (6 slides) with 3 story frames, Wednesday Instagram card (the one "
            "comment-keyword post), Thursday Facebook Page post adapted from Tuesday's, Friday Reel brief (copy in `social/reels/`).",
            "- `social/specs/` and `social/renders/`: render specs and images, as JPEG (`\"format\": \"jpg\"`). Instagram and "
            "Facebook images are 1080x1350 (4:5) because the week is scheduled through GoHighLevel, which refuses 3:4; posting in "
            "the app would use 1080x1440 (3:4), the default. Story frames and the Reel cover are 1080x1920. The story frames are posted "
            "by hand from the app, because two of them need a sticker (a question and a link) that Social Planner cannot add.",
            "- `social/Today-*.html`: the four today pages; `proof/`: each at 390 and 1280 px wide, printed to PDF, and what "
            "the browser measured.",
            "- `social/groups/`, `social/replies/`: a groups answer, a reply to \"how much?\", a reply to \"how does it work?\", "
            "and the closing line after Lou's final no.",
            "- `social/weeks/2026-W50.json`: the go-ahead in Rowan's words. `social/ghl/`: the record of what was made in the fake "
            "Social Planner.",
            "- `social/manual/`, `social/scorecards/`: the typed numbers and the scorecard. `social/winners/`: Tuesday's carousel.",
            "- `transcript.md`: every command with its output.", "",
            "## The commands, in order", "",
            "Run from this folder. `<skill>` is `skills/buildroom-social-engine`. The GoHighLevel commands ran with GHL_TOKEN, "
            "GHL_LOCATION_ID and GHL_API_BASE pointing at the fake, with BUILDROOM_TEST_FAKE_GHL=1 (the only way the script "
            "accepts an address other than GoHighLevel's). Words people wrote go to files in social/inbox/ first.", "", "```"]
    rows += [s[1] for s in steps] + ["```", ""]
    return "\n".join(rows)


DEMO_PARTS = ["build-mode.md", "profile.md", "pillars.md", "story-bank.md", "posts", "reels", "replies", "groups", "weeks", "scorecards"]


def demo_files(soc):
    """Paths, relative to social/, that Demo mode shows: the text parts, the today pages and the images the posts use."""
    names = []
    for part in DEMO_PARTS:
        p = soc / part
        names += [str(f.relative_to(soc)) for f in sorted(p.rglob("*") if p.is_dir() else [p]) if f.is_file()]
    names += sorted(f.name for f in soc.glob("Today-*.html"))
    return sorted(set(names + DEMO_IMAGES))


def copy_demo(out, demo):
    demo = Path(demo)
    shutil.rmtree(str(demo), ignore_errors=True)
    soc = out / "social"
    for name in demo_files(soc):
        (demo / name).parent.mkdir(parents=True, exist_ok=True)
        if name.endswith(".html"):
            write(demo / name, demo_page((soc / name).read_text(encoding="utf-8")))
        else:
            shutil.copyfile(str(soc / name), str(demo / name))
    write(demo / "README.md", DEMO_README)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--demo")
    a = ap.parse_args(argv)
    steps = make(Path(a.out).resolve(), Path(a.demo).resolve() if a.demo else None)
    print("Made {} steps in {}.".format(len(steps), a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
