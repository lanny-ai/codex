#!/usr/bin/env python3
"""Social Engine checker: reads one Instagram or Facebook post (or a week of them) for the hard rules.

This is a backstop behind the session's own rules. It reads for patterns; it does not judge whether a post is true or yours.
The rules are written by shape (who is promised what, how surely or by when; what a comment ask is for), not as lists of exact phrases,
so many reworded lines are still caught, but not every one. The text rules read English only. A clean run does not make
a post good: the session's post gate still applies.

Commands (run from the folder that holds the Studio File):
  python3 social_check.py post social/posts/2026-12-08-ig.json [--log social/log.json]
  python3 social_check.py week social/posts/2026-12-08-ig.json social/posts/2026-12-10-ig.json ... [--log social/log.json]
  python3 social_check.py group social/groups/2026-12-08.json
  python3 social_check.py reply social/replies/2026-12-08-D3.json [--log social/log.json]
  python3 social_check.py rules

Output: FIX lines (change before posting), then LOOK lines (read again), at most 7 lines in all, then the true totals,
then exactly one NEXT line. Each line reads "label: what to do [where]". Exit 0 when nothing is left to fix (LOOK lines
may remain), 1 when something must be fixed, 2 when the command itself is wrong.

A group file is one answer the builder will post in a Facebook group: {"group": "...", "question": "...", "answer": "..."}
(references/facebook-and-groups.md). A reply file is one DM or comment reply the builder will send by hand:
{"situation": "price|how|info|not-now|praise|no|ready|hostile", "their_words": "...", "text": "...", "exchanges": 0, "dm": "D3"}
(references/conversation-playbook.md); exchanges counts the back-and-forths so far. With --log, "dm" (or "who") names the
person, and a person the log holds a final no for gets only a closing line, once, unless they wrote first again. The post file is described in references/todays-post.md. The log (written by social_log.py) is read only for the
one-in-four keyword rule and the offer rotation: {"posts": [{"id", "date", "platform", "kind", "keyword": true|false}]}.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import datetime, hashlib, json, math, re, unicodedata  # noqa: E402
from pathlib import Path  # noqa: E402

SHOWN = 7  # lines printed at once: enough to work on, never a wall
BACKSTOP = ("This is a backstop behind the session's own rules. It reads for patterns; "
            "it does not judge whether a post is true or yours. It catches common shapes; new wording can get past it, "
            "and the session's own rules come first.")
NET_LOOK = ("This line puts a time frame or a figure on what the reader or your clients will get. Check it is not a promise of "
            "a result; if it is, take out the time frame or the figure. Before the post is approved, reword it or say in one sentence "
            "why it is not a promise.")
ENGLISH = "The text rules (promise, bait, keyword, link-promise, testimonial) read English only."

# label, FIX or LOOK, the rule in plain words, where the rule comes from (research/, December 6, 2026)
RULES = [
    ("post", "FIX", "The post file names the platform (instagram or facebook), the kind (value or offer), the format "
     "(carousel, card, reel, story or text), the date, and a caption. Instagram needs an image or a Reel.",
     "AI Momentum Studio post file"),
    ("hashtags", "FIX", "At most 5 hashtags in an Instagram caption. On Facebook, at most 3, or none: Facebook has no cap but gives "
     "hashtags no stated reach benefit, so a few specific ones are enough.",
     "press: Social Media Today, Dec 18, 2025 and Business Today, Dec 19, 2025 (Instagram's cap of 5 per post and Reel); "
     "AI Momentum Studio practice for Facebook (research, Dec 2026: no Facebook cap or stated benefit found)"),
    ("caption-length", "FIX", "A caption of at most 2,200 characters.",
     "vendor: Metricool, n.d., a 2026 page (widely reported; no Meta page confirmed it)"),
    ("bait", "FIX", "No asks made only to game reach: tag a friend, like or share if, comment a one word answer, "
     "vote with an emoji, raise your hand in the comments, follow for more or so you don't miss, share or repost so it reaches "
     "more people, comment to win.",
     "Meta official: Instagram Recommendations Guidelines, n.d.; Meta Content Distribution Guidelines, engagement bait, n.d."),
    ("keyword", "FIX", "A comment-keyword ask only on Instagram, at most one in any four Instagram posts in a row (planned or logged), "
     "for a named real resource, "
     "with a first DM that asks a question or offers a button and the resource sent only after the person replies.",
     "Meta official: Instagram Platform, Private Replies, n.d. (one private reply per comment within 7 days; more only after a reply); "
     "AI Momentum Studio owner decision, December 2026 (Instagram only, one in four)"),
    ("link-promise", "FIX", "No 'link below' or 'click the link' in an Instagram caption, and no web address there. "
     "On Facebook the link goes in the first comment, and the caption may say 'link in the first comment' only when it is there; "
     "any other 'link below' wording is a FIX on both platforms.",
     "press: PetaPixel, Mar 16, 2026 (clickable caption links only in a test); GoHighLevel official, Dec 9, 2025 (Social Planner captions are not clickable)"),
    ("promise", "FIX", "No promise of a result (money, health, career or business: income, pounds, sleep, offers, clients, "
     "followers) to the reader, your clients or builders, or everyone, when it is said with a number, a time frame or deadline, "
     "or certainty, and no guarantee, said or implied (\"or I'll coach you for free\", \"or the course is free\", \"money back if\"). "
     "A claim of what your clients typically earn, or a result figure about your members, clients or students (\"save an average "
     "of $847\", \"a 5x ROI\", \"100% of my couples\"), is a FIX too. A past income figure of your own is a LOOK: say what is typical. "
     "Any other line that tells the reader to do something, or says something about the reader or your clients, with a time frame "
     "(in 30 days, by spring, this year, the first week) or a percentage or multiple is a LOOK. Resolve every promise LOOK before "
     "the post is approved: reword it, or say in one sentence why it is not a promise.",
     "FTC official: Endorsement Guides, Jul 26, 2023 (unusual results need typical results); AI Momentum Studio house rule"),
    ("health", "FIX", "No health, cure or pain promise. A FIX for a cure, a guarantee, or pain-free by a time next to a body, "
     "health or pain word (\"cures runner's knee\", \"No more headaches, guaranteed\", \"Pain-free in one session\"). "
     "Heal, fix, reverse, \"for good\", \"never ... again\", say goodbye to, end your, eliminate, relieves or no more next to one "
     "is a LOOK: read it as a promise and decide. The session reads every line for this first; this check is a backstop.",
     "AI Momentum Studio house rule (no health, cure or outcome promises), December 2026"),
    ("retired", "FIX", "No line the builder retired in the Studio File (§1 Retired lines), read from STUDIO_FILE.md "
     "in the folder the check runs from or a folder above it; the check says when it finds none.", "Studio File protocol"),
    ("testimonial", "FIX", "A client story, client words, or any result a client, builder, student or a person you describe "
     "achieved, only with a Proof Engine story that has social scope; never a made-up or placeholder testimonial.",
     "FTC official: Consumer Reviews and Testimonials Rule, 16 CFR 465, effective Oct 21, 2024"),
    ("alt-text", "FIX", "Alt text of at least 15 characters for every slide, story frame and image. Alt text that starts with a "
     "label (\"Slide 2:\") or names colors, typefaces or layout is a LOOK: start with the words on the image.",
     "Meta official: Instagram blog, Nov 28, 2018 and Instagram Help, n.d. (each carousel image needs its own)"),
    ("reel-length", "FIX", "A Reel of at most 3 minutes, with a first 3 second hook, on-screen text, and the Video Director "
     "handoff. Outside 30 to 90 seconds, or an avatar, is a LOOK.",
     "Meta official: Instagram creators blog, Jan 2025 (Reels up to 3 minutes can be recommended)"),
    ("dashes", "FIX", "No em or en dashes in anything the builder posts or sends.", "AI Momentum Studio house rule"),
    ("ai-label", "FIX", "A realistic AI-made image carries the AI label reminder.",
     "press: TechCrunch, Dec 2, 2026 (Instagram requires disclosure of realistic AI images and video)"),
    ("original", "FIX", "Built from the builder's own story, photo, opinion or permitted client win; never a repost, "
     "a credited copy or a quote card from someone else.",
     "press: TechCrunch, Apr 30, 2026 (Instagram); Meta official: Facebook newsroom, Mar 13, 2026 (Facebook)"),
    ("hooks", "FIX", "Three different hooks and a chosen one. A caption whose first line does not echo the chosen hook is a LOOK.",
     "AI Momentum Studio practice; Meta official: Instagram creators blog, Aug 2022 (keywords in the caption)"),
    ("share", "FIX", "A filled-in shareability line: who would they send this to, and why.", "AI Momentum Studio practice"),
    ("slides", "FIX", "A carousel of 3 to 20 slides. Outside 6 to 10 is a LOOK; schedulers that publish through Meta's API "
     "are reported to stop at 10.",
     "press: MacRumors, Aug 8, 2024 (20 in the app); vendor reports (10 through Meta's API)"),
    ("rotation", "LOOK", "About one offer post in ten, unless the builder chooses more.", "AI Momentum Studio practice"),
    ("stage", "LOOK", "The optional stage field is one of unaware, problem-aware, solution-aware, product-aware or most-aware. "
     "A post for unaware readers names their situation or problem first, so it is not an offer post and asks for no comment keyword.",
     "AI Momentum Studio practice, after Eugene Schwartz's awareness stages (references/content-system.md §12)"),
]
LABELS = [r[0] for r in RULES]
TAG_CAP = {"instagram": 5, "facebook": 3}  # hashtags per caption (references/facebook-and-groups.md §1)
# Facebook groups mode (the group command). The promise and dashes rules above apply to the answer too.
GROUP_RULES = [
    ("group", "FIX", "The group file names the group, the question being answered, and the answer.", "AI Momentum Studio group file"),
    ("group-link", "FIX", "A group answer helps in the group itself. A FIX for a web address or bare domain (word.word), an ask to "
     "message, call, follow or work with the builder (DM me, inbox me, hop on a call), a comment, tag or type ask, or the "
     "builder's own named offer (my or our plus a name and package, program, course or offer, in any spelling), the builder's "
     "own price (\"I do reviews for $99\") or promo code, or the business name from the Studio File. A visit, a booking, a discount or a price (book in, stop by, swing by, come see me, half off, % off, "
     "a free 15-minute check, look me up) or a plain \"my program\" is a LOOK: is this an invitation to your business? "
     "Someone else's price (\"Canva costs about $15 a month\") is fine.",
     "AI Momentum Studio owner decision, December 2026 (groups mode: help, no link drops); Meta official: Content Distribution "
     "Guidelines, engagement bait, n.d. (the comment, tag and type asks)"),
    ("group-community", "FIX", "Never suggest moving clients, builders or a client community into a Facebook group, "
     "or inviting people into the builder's own group.",
     "AI Momentum Studio owner decision, December 2026 (own your audience: no client communities on Facebook)"),
]

# Conversation mode (the reply command). The promise, testimonial and dashes rules above apply to the reply too.
REPLY_RULES = [
    ("reply", "FIX", "The reply file names the situation (price, how, info, not-now, praise, no, ready, hostile), what they said, the reply, "
     "and how many exchanges came before (a whole number).", "AI Momentum Studio reply file"),
    ("reply-questions", "FIX", "One question at a time: at most one question in a reply, and a price, how-it-works or send-me-info "
     "reply ends on one question.", "AI Momentum Studio practice (references/conversation-playbook.md)"),
    ("reply-pitch", "FIX", "Read by structure, as in groups: no link or web address (\"link in my bio\" too), no price or discount, "
     "no invitation to call, book or message, no mention of the builder's own offer, and no \"I'll message you later\" before two "
     "real exchanges, unless the person is ready or asked for it (a price question may get the price; \"how does it work?\" may "
     "get an honest description, calls included). After 'not right now', none at all.", "AI Momentum Studio practice"),
    ("reply-final-no", "FIX", "After a final no, the only reply is one of three fixed closing lines (social_log.py dm close-lines), "
     "with their first name if the builder likes; no other words. Their words are read too: \"please stop\" is a no whatever the "
     "situation says. With --log, a person who said a final no (on any platform, in any spelling) gets nothing more once the "
     "closing line is logged, unless they write first.", "AI Momentum Studio owner decision, December 2026"),
    ("reply-pressure", "FIX", "No pressure: no 'only today' or 'today only', 'last chance', 'spots left', 'filling fast', 'act soon', "
     "or a deadline to hurry them ('enrollment closes Friday').", "AI Momentum Studio house rule"),
    ("reply-ack", "LOOK", "The first sentence answers what they said before anything else.", "AI Momentum Studio practice"),
    ("reply-hostile", "LOOK", "A hostile message needs no reply. If the builder answers, one calm sentence, nothing to sell, no "
     "argument; they can also hide, restrict, block or report it in the app.", "AI Momentum Studio practice (references/conversation-playbook.md)"),
]
SITUATIONS = ("price", "how", "info", "not-now", "praise", "no", "ready", "hostile")

PLATFORMS = ("instagram", "facebook")
KINDS = ("value", "offer")
STAGES = ("unaware", "problem-aware", "solution-aware", "product-aware", "most-aware")  # Schwartz, content-system.md §12
FORMATS = ("carousel", "card", "reel", "story", "text")
NOT_TEXT = {"image", "id", "date", "platform", "kind", "stage", "format", "from", "story", "scope", "handoff", "ratio", "file", "path"}

# Letters that look alike, curly quotes and spacing, so a reworded or disguised line reads the same.
SAME = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', " ": " ",
                      "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x", "у": "y", "і": "i", "ј": "j", "ѕ": "s", "һ": "h",
                      "ԁ": "d", "ԛ": "q", "ԝ": "w", "ο": "o", "ν": "v",
                      "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O", "Р": "P", "С": "C", "Т": "T",
                      "Х": "X", "У": "Y", "І": "I", "Ј": "J", "Ѕ": "S", "Ԛ": "Q", "Ԝ": "W",
                      "Α": "A", "Β": "B", "Ε": "E", "Ζ": "Z", "Η": "H", "Ι": "I", "Κ": "K", "Μ": "M", "Ν": "N", "Ο": "O",
                      "Ρ": "P", "Τ": "T", "Υ": "Y", "Χ": "X"})
# Characters that do not show: zero-width spaces and joiners, direction marks and overrides, the soft hyphen,
# emoji variation selectors.
HIDDEN = re.compile("[­͏؜ᅟᅠ឴឵᠎​-‏‪-‮⁠-⁤⁦-⁩︎️﻿]")
EMOJI = "[\U0001F300-\U0001FAFF☀-➿⭐⬆⬇⤴⤵]"
# Long dashes and look-alikes: figure, en, em, horizontal bar, minus sign, two- and three-em, small and vertical em dashes.
DASH = re.compile("[‒-―−⸺⸻︱︲﹘]|(?<=\\w) ?-- ?(?=\\w)")
CAP = 5000   # characters of one field read by the text rules (a caption may hold 2,200)
ITEMS = 50   # list items read by the text rules (a carousel may hold 20 slides)

# --- shapes ---------------------------------------------------------------------------------------------------
NEG = re.compile(r"\b(?:no|not|never|nobody|nothing|zero|without|cannot)\b|n't\b", re.I)
READER = re.compile(r"\b(?:you|you'll|you're|you've|your|yours|ya|u|ur)\b", re.I)
ME = re.compile(r"\b(?:i|i've|i'm|i'd|we|we've|we're|me|us)\b", re.I)
PAST = re.compile(r"\b(?:\w{2,}ed|got|made|had|did|took|went|grew|won|hit|saw|sold|built|brought|kept|ran|began|became|"
                  r"spent|paid|found|felt|knew|told|wrote|left|lost|sent|came|was|were)\b", re.I)
SURE = re.compile(r"\b(?:will|going to|gonna|guaranteed|always|every time|definitely|for sure|promise[sd]?)\b|'ll\b|100\s?%", re.I)
HEDGE = re.compile(r"\b(?:most|many|some|several|often|usually|typically|average|median|varies|vary)\b", re.I)
NUM = re.compile(r"\d|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|twenty|hundred|thousand|double|triple)\b", re.I)
# An age is not a count of results: "after 50", "at 62", "over 55", "50+", "in your 50s".
AGE = re.compile(r"\b(?:after|at|over|past|aged?|turning|turned|under|than|between|and)\s+(?:age\s+)?[2-9]\d\b(?![,.]\d)"
                 r"(?!\s*(?:%|k\b|days?|weeks?|months?|years?|hours?|minutes?|seconds?|posts?|applications?|clients?|leads?|"
                 r"followers?|interviews?|offers?|calls?|people|sales|dollars|times))"
                 r"|\b[2-9]\d\s*(?:\+|-?plus\b|s\b|-?\s?years?[- ]old\b|-something\b)", re.I)
TIME = (r"\b(?:in|within|by|under|inside)\s+(?:just\s+|only\s+|the\s+next\s+|your\s+first\s+|less\s+than\s+)?(?:\d+\s*(?:to|-)\s*)?"
        r"(?:\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten|twelve|thirty|sixty|ninety)\s*(?:days?|weeks?|months?|quarters?|years?|hours?)\b"
        r"|\b(?:in|within|by)\s+(?:your|the)\s+(?:first|next)\s+(?:days?|weeks?|months?|quarters?|years?)\b"
        r"|\b(?:by|before)\s+(?:spring|summer|fall|autumn|winter|christmas|tomorrow|tonight|the\s+weekend|the\s+new\s+year|"
        r"the\s+end\s+of\s+(?:the\s+)?(?:week|month|quarter|year)|"
        r"next\s+(?:week|month|quarter|year)|january|february|march|april|may|june|july|august|september|october|november|december)\b"
        r"|\b(?:by\s+|before\s+|next\s+|by\s+next\s+)(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b"
        r"|\b(?:this|next)\s+(?:week|month|quarter|year)\b|\b(?:immediately|overnight|right\s+away|in\s+no\s+time|fast|faster|quickly)\b")
RATE = r"\b(?:a|per|each|every)\s+(?:day|week|month|morning|night|year)\b|\b(?:daily|weekly|monthly)\b"
MONEY = r"(?:\$\s?\d[\d,.]*\s?[km]?\b|\d[\d,.]*\s?(?:k\b|dollars|bucks)|(?:six|seven|eight|[5-9])[- ]figures?)"
# What a promise promises. A plain "call" is not here: "book a call" is an invitation, "6 coaching calls" a deliverable.
OUTCOME = (r"(?:(?:new|more|paying|extra|dream|ideal|high[- ]ticket|qualified|warm|hot|perfect)\s+)?(?:clients?|customers?|buyers?|"
           r"followers?|following|fans|leads?|sales|income|salary|revenue|profits?|money|cash|bookings?|"
           r"(?:discovery|sales|strategy|consult(?:ation)?|booked)\s+calls?|subscribers?|patients?|students?|sign-?ups?|"
           r"views|likes|reach|results?|audience|engagement|hired|promoted|job\s+offers?|offers|an\s+offer|interviews?|"
           r"interview\s+(?:invites?|invitations?|requests?)|callbacks?|recruiters?|employers|hiring\s+managers|raises?|promotions?|"
           r"(?:dream|new|better|ideal|first)\s+(?:job|role|position)|" + MONEY + ")")
GAIN = (r"(?:get|gets|getting|make|makes|making|earn|earns|earning|gain|gains|add|adds|land|lands|landing|book|books|booking|sign|signs|"
        r"win|close|double|triple|quadruple|\d+x|grow|grows|hit|reach|attract|attracts|generate|generates|bring\s+in|brings\s+in|"
        r"bringing\s+in|pull\s+in|rake\s+in|have|see|boost|increase|multiply|skyrocket|explode|fill|expect)")
PRICE = re.compile(r"\b(?:pay(?!\s+off)|pays(?!\s+off)|paid(?!\s+off)|price[sd]?|pricing|costs?|fees?|investment|invest|deposit|tuition|per|save|(?<!\bpay )(?<!\bpays )(?<!\bpaid )off|"
                   r"discount|refund|spend|charge[sd]?|enroll|enrollment|seat|spot)\b", re.I)
GUARANTEE = re.compile(r"\bguarantee[sd]?\b|\bor\s+(?:your\s+)?money\s+back\b|\bmoney[- ]back\b|\b100\s?%\s+(?:results|success)\b|"
                       r"\bfool-?proof\b|\bsure-?fire\b|\bpromise[sd]?\s+(?:\w+\s+){0,3}?" + OUTCOME, re.I)
VIRAL = re.compile(r"\bgo(?:es|ing)?\s+viral\b|\bblow\s+up\s+(?:your|the|my)\s+(?:account|page|reach|feed|profile)\b|"
                   r"\b(?:beat|hack|crack|game)\s+the\s+algorithm\b|\bmillions?\s+of\s+(?:views|followers)\b", re.I)
GROW_YOUR = re.compile(r"\b(?:double|triple|quadruple|\d+x|multiply|skyrocket|explode|boost|grow|increase|maximi[sz]e)\s+(?:your|ur)\s+"
                       r"(?:\w+\s+)?" + OUTCOME, re.I)
GAIN_OUT = re.compile(r"\b" + GAIN + r"\b(?:\W+\w+){0,4}?\W+" + OUTCOME, re.I)
# Outcomes that arrive on their own: "clients will start flooding in", "recruiters will call", "more clients are coming your way".
# Coming up, or coming to or in for an event, is a date, not a result: "Your interview is coming up?", "Clients are coming to the open house".
EVENT = r"(?!\s+(?:up\b|(?:to|in\s+for|for|in\s+to)\s+(?:the|a|an|my|our|their|this|that|\w+'s)\b|in\s+for\b))"
OUT_FUT = re.compile(OUTCOME + r"\W+(?:\w+\W+){0,2}?(?:will|'ll|are\s+going\s+to|is\s+going\s+to|start(?:s)?\s+to|are\s+about\s+to|"
                     r"won't\s+stop)\s+(?:\w+\s+)?(?:double|triple|grow|explode|skyrocket|soar|take\s+off|multiply|"
                     r"com(?:e|ing)\b" + EVENT + r"|call(?:ing)?|lin(?:e|ing)\s+up|fight(?:ing)?|flock(?:ing)?|chas(?:e|ing)|beg(?:ging)?|knock(?:ing)?|"
                     r"reach(?:ing)?\s+out|find\s+you|start|pour(?:ing)?|flood(?:ing)?|roll(?:ing)?|pil(?:e|ing)|stream(?:ing)?|"
                     r"message|dm|book|follow)\b"
                     r"|" + OUTCOME + r"\W+(?:\w+\W+){0,3}?(?:pour|pouring|flood|flooding|roll|rolling|pile|piling|stream|streaming)\s+in\b"
                     r"|" + OUTCOME + r"\s+(?:are|is|will\s+be|'re)\s+(?:coming\b" + EVENT + r"|heading\b|on\s+(?:their|its)\s+way\b)", re.I)
FULL = re.compile(r"\b(?:fully|completely|totally)\s+booked\b|\bbooked\s+(?:out|solid|up)\b|"
                  r"\b(?:full|packed|overflowing)\s+(?:calendar|diary|schedule|inbox|pipeline|practice|roster|books)\b|"
                  r"\b(?:calendar|diary|schedule|inbox|dms|pipeline|phone|books)\s+(?:will\s+|is\s+going\s+to\s+|'ll\s+)?(?:be\s+)?"
                  r"(?:fill(?:s|ing)?\s+up|full\s+of|filled\s+with|flooded|packed|overflowing|blow(?:s|ing)?\s+up|explod\w+|"
                  r"won't\s+stop\s+\w+ing)\b|\b(?:growth|clients|leads|sales|income|money|followers|bookings)\s+on\s+autopilot\b|"
                  r"\bautopilot\s+(?:income|growth|clients|leads|sales)\b|"
                  r"\breplace\s+(?:your|ur)\s+(?:\w+\s+)?(?:salary|income|paycheck|day\s+job)\b", re.I)
NUM_OUT_TIME = re.compile(r"(?:\d(?:[\d,.]*\d)?\s*\+?\s*|\b(?:ten|twenty|fifty|hundred|thousand)\s+)" + OUTCOME +
                          r"(?:[^.!?\n]{0,30}?(?:" + TIME + "|" + RATE + r")|\s*[,:/]\s*\d+\s*(?:days?|weeks?|months?)\b)", re.I)
TURN_FAST = re.compile(r"\bturn\s+(?:\w+\s+){1,3}into\s+(?:\w+\s+)?" + OUTCOME + r"[^.!?\n]{0,30}?(?:" + TIME + ")", re.I)
NEVER_SHORT = re.compile(r"\bnever\s+(?:again\s+)?(?:have\s+to\s+|need\s+to\s+)?(?:(?:go|be|spend|have)\s+(?:\w+\s+){0,3}?without|"
                         r"run\s+out\s+of|be\s+short\s+of|worry\s+about|"
                         r"wonder|stress\s+about|chase|struggle\s+(?:for|to\s+find)|beg\s+for|hunt\s+for|look\s+for)\s+"
                         r"(?:\w+\s+){0,4}?" + OUTCOME + r"|\b(?:client|lead|sales|money|cash)[- ](?:machine|generator|printer)\b", re.I)
FIGURES = re.compile(r"\b(?:six|seven|eight|[5-9])[- ]figures?\b|\$\s?\d[\d,.]*\s?k?\s+(?:months?|weeks?|days?|launch(?:es)?)\b", re.I)
EARN_MONEY = re.compile(r"\b(?:make|makes|making|earn|earns|earning|bring\s+in|brings\s+in|generate|net|clear|rake\s+in|pull\s+in)\s+"
                        r"(?:\w+\s+){0,3}?(?:" + MONEY + r"|more\s+money|real\s+money|a\s+full[- ]time\s+income|passive\s+income|money\s+(?:while|in\s+your\s+sleep|on\s+autopilot))", re.I)
# A past income figure of the builder's own: "I made $120,000 last year", "My business brought in $84k".
OWN_INCOME = re.compile(r"\b(?:i|we|my\s+(?:business|company|practice|coaching|studio|shop)|our\s+(?:business|company|practice))\s+"
                        r"(?:\w+\s+){0,2}?(?:made|earned|grossed|netted|cleared|billed|brought\s+in|pulled\s+in|generated|did|hit|crossed|passed)\s+"
                        r"(?:\w+\s+){0,2}?" + MONEY, re.I)

# The structure of a promise (M2-fix round 2): WHO gets it (the reader, the builder's clients or builders, everyone, or an
# order to the reader), WHAT they get (an outcome from the lexicon below, by domain), and HOW SURE it is said (a number on
# the outcome, a time frame or deadline, a word of certainty, an implied guarantee). An outcome with a who or a how sure is a FIX.
# Words that name a deliverable, not a result, after an outcome noun: "interview tips", "sales page", "weight training".
NOT_RESULT = (r"(?![-\s]+(?:tips?|questions?|prep|skills?|guides?|checklists?|scripts?|answers?|templates?|plans?|workbooks?|lists?|"
              r"class(?:es)?|courses?|trainings?|pages?|points?|avatars?|sessions?|routines?|habits?|trackers?|worksheets?|sheets?|"
              r"stor(?:y|ies)|journey|work|calendar|questions?|process|season|tax|taxes)\b)")
OUT_MONEY = (r"(?:income|revenue|sales|salary|salaries|profits?|money|cash|paychecks?|earnings|net\s+worth|debt|credit\s+cards?|"
             r"mortgage|loans?|raises?|bonus(?:es)?|" + MONEY + ")")
OUT_HEALTH = (r"(?:pounds|lbs|kilos?|kgs|(?:dress|pant|jean)\s+sizes?|sizes|inches|belly\s+fat|weight|blood\s+(?:pressure|sugar)|"
              r"cholesterol|a1c|energy|pain|aches?|sleep|years\s+(?:to|on)\s+your\s+life|years\s+younger)")
OUT_CAREER = (r"(?:hired|promoted|promotions?|job\s+offers?|offers?|interviews?|callbacks?|recruiters|hiring\s+managers|employers|"
              r"(?:dream|new|better|remote|ideal|first|next|six[- ]figure|high[- ]paying|well[- ]paid)\s+(?:job|role|position|career))")
OUT_BUSINESS = (r"(?:(?:paying|new|more|dream|ideal|high[- ]ticket|first)\s+)?(?:clients?|customers?|buyers?|leads?|bookings|"
                r"(?:sales|discovery|strategy|booked)\s+calls?|followers?|subscribers?|sign-?ups?|views|reach|audience|engagement|"
                r"waiting\s+list|wait-?list)")
OUT = r"(?:" + OUT_MONEY + "|" + OUT_HEALTH + "|" + OUT_CAREER + "|" + OUT_BUSINESS + r")\b" + NOT_RESULT
# A verb that gets the outcome, before it: "lose 20 pounds", "land a remote job", "add $5,000 to your revenue".
GET = (r"(?:get|gets|getting|land|lands|landing|lose|loses|losing|drop|drops|shed|sheds|gain|gains|add|adds|double|doubles|triple|"
       r"grow|grows|earn|earns|make|makes|hit|hits|reach|reaches|win|wins|book|books|close|closes|sign|signs|attract|attracts|"
       r"cut|cuts|boost|boosts|increase|increases|lower|lowers|reverse|reverses|heal|cure|beat|pay\s+off|pays\s+off|clear|"
       r"have\s+(?:more|less|no|zero|extra|endless|double)|see|find|bring\s+in|brings\s+in|fill|fills|turn\s+(?:\w+\s+)?away)")
VERB_OUT = re.compile(r"\b" + GET + r"\b(?:\W+\w+){0,4}?\W+" + OUT +
                      r"|\b(?:land|lands|landing)\s+(?:a\s+|the\s+)?jobs?\b(?!\s+(?:title|description|search|ad)s?\b)",
                      re.I)
# The outcome noun, then a verb of change or arrival: "your income double", "your sales to climb", "the clients come to you".
OUT_VERB = re.compile(r"\b" + OUT + r"(?:\W+\w+){0,2}?\W+(?:will\s+|'ll\s+|to\s+|start\s+to\s+|is\s+going\s+to\s+|are\s+going\s+to\s+)?"
                      r"(?:double|doubles|triple|triples|grow|grows|climb|climbs|rise|rises|soar|soars|jump|jumps|drop|drops|fall|falls|"
                      r"skyrocket|skyrockets|explode|explodes|multiply|multiplies|increase|increases|take\s+off|go\s+through\s+the\s+roof|"
                      r"go\s+(?:up|down)(?!\s+and\s+(?:up|down))|improve|improves|disappear|disappears|vanish|vanishes|melt\s+away|normali[sz]e|"
                      r"be\s+(?:up|down|back|gone|normal|lower|higher)|come\s+to\s+you|find\s+you|line\s+up|show\s+up|come\s+in|"
                      r"pour\s+in|roll\s+in|flood\s+in|come\s+knocking)\b", re.I)
# A good thing falling is a warning, not a promise: "Your income will drop at first if you go part-time."
FALLING = re.compile(r"\b(?:drops?|falls?|go\s+down|disappears?|vanish(?:es)?|melt\s+away|be\s+(?:down|lower|gone))\b", re.I)
GOOD = re.compile(r"\b(?:income|revenue|sales|salary|salaries|profits?|money|cash|paychecks?|earnings|net\s+worth|raises?|bonus(?:es)?|"
                  r"energy|sleep|clients?|customers?|buyers?|leads?|bookings|followers?|subscribers?|views|reach|audience|engagement)\b", re.I)
# A state the reader reaches: "be debt free", "feel 10 years younger", "be hired by March", "retire 5 years early", "sleep through the night".
STATE = re.compile(r"\b(?:be|become|becomes|feel|feels|look|looks|get|gets|getting|stay|stays|are|is|wake\s+up|end\s+up)\s+(?:\w+\s+){0,3}?"
                   r"(?:debt[- ]free|out\s+of\s+debt|pain[- ]free|younger|hired|promoted|rich|wealthy|financially\s+free|"
                   r"a\s+millionaire|six[- ]figure\s+\w+|slimmer|thinner|leaner|fitter|healthier)\b"
                   r"|\bretire\s+(?:\w+\s+){0,2}?(?:early|rich|sooner|comfortably|with\s+" + MONEY + r")"
                   r"|\b(?:sleep\s+(?:through\s+the\s+night|better|soundly|deeply|like\s+a\s+baby)|fall\s+asleep|stay\s+asleep)\b", re.I)
# A count of an outcome with no verb: "10 new clients", "3 offers", "500 followers". A bare "$440" is a price, not this.
# The number ends on a digit, so "number 1, Hiring managers read ..." is a list item, not a count (M5).
COUNT_OUT = re.compile(r"(?:\b\d(?:[\d,.]*\d)?\s*\+?\s*|\b(?:ten|twenty|fifty|hundred|thousand)\s+)(?:(?!of\b|my\b|our\b|the\b)\w+\s+){0,2}?"
                       r"(?:income|revenue|sales|salary|profits?|" + OUT_CAREER + "|" + OUT_BUSINESS + r"|pounds|lbs|kilos?|dress\s+sizes?|inches|years\s+younger)\b"
                       + NOT_RESULT, re.I)
# How sure: a deadline or a distance ("one post away"), certainty words, an implied guarantee.
TIME2 = (TIME + r"|\bin\s+(?:minutes|seconds|hours|days|weeks|a\s+few\s+(?:days|weeks)|no\s+time)\b"
         r"|\b(?:in|within|by)\s+(?:your|the|their|his|her)\s+(?:very\s+)?(?:first|next)\s+(?:\w+\s+)?(?:days?|weeks?|months?|quarters?|years?)\b"
         r"|\bfrom\s+(?:the|your)\s+(?:very\s+)?first\s+(?:day|week|month)\b|\bafter\s+(?:just\s+)?(?:one|a\s+single|\d+)\s+(?:sessions?|calls?|class(?:es)?|weeks?|days?)\b"
         r"|\b(?:this|next|by)\s+(?:spring|summer|fall|autumn|winter|christmas)\b|\b(?:by|before)\s+(?:the\s+)?holidays\b")
AWAY = re.compile(r"\b(?:\d+|one|a|two|three|four|five|few|\w+)\s+(?:\w+\s+)?(?:days?|weeks?|months?|posts?|steps?|calls?|emails?|"
                  r"conversations?|decisions?|moves?|clicks?)\s+away\b", re.I)
SURE2 = re.compile(SURE.pattern + r"|\b(?:every(?:one|body)|any(?:one|body)|no\s+matter|forever|never\s+again|again\s+and\s+again|"
                   r"each\s+and\s+every|without\s+fail|every\s+single)\b", re.I)
IMPLIED = re.compile(r"\bor\s+(?:i|we)(?:'ll|\s+will)\b[^.!?\n]{0,50}?\b(?:free|refund\w*|back|for\s+nothing|on\s+me|pay\s+you)\b|"
                     r"\bor\s+(?:your|you\s+get\s+your)\s+(?:money|fee)\s+back\b|\bor\s+(?:you\s+)?(?:don't|do\s+not)\s+pay\b|"
                     r"\bor\s+it's\s+free\b|\bor\s+(?:the\s+|your\s+|my\s+|our\s+)?(?:\w+\s+){0,2}?(?:is|it's)\s+(?:free|on\s+(?:me|us))\b|"
                     r"\bor\s+(?:i|we)\s+(?:\w+\s+){0,2}?(?:for\s+free|for\s+nothing)\b|\bmoney\s+back\s+if\b|"
                     r"\b(?:works?|worked)\b[^.!?\n]{0,30}?\b(?:every\s*time|for\s+every(?:one|body)|for\s+any(?:one|body)|no\s+matter|"
                     r"without\s+fail|100\s?%)|\balways\s+works\b|\bnever\s+fails\b", re.I)
# A result figure about the builder's own people (M2-final): "Our builders save an average of $847", "Our clients see a 5x ROI",
# "100% of my couples stay together". It needs proof and the typical result, so it is a FIX; a price or a discount is not this.
OURS = re.compile(r"\b(?:our|my)\s+(?:\w+\s+)?(?:builders|clients|customers|students|couples|patients|graduates|mentees|families)\b", re.I)
OURS_FIGURE = re.compile(r"\$\s?\d|\b\d[\d,.]*\s?%|\b\d+(?:\.\d+)?x\b", re.I)
OURS_PRICE = re.compile(r"\b(?:pay|pays|price[sd]?|pricing|fees?|tuition|deposit|discount|rates?)\b|%\s+off\b|\boff\s+(?:the|your|any)\b", re.I)

# The structural net (M2-final), a LOOK and never a FIX: an order to the reader or a claim about the reader, or about
# clients, builders, students, couples or "our"/"my" customers, said with a time frame or a percentage or multiple.
NET_TIME = re.compile(r"\b(?:in|within|inside|under)\s+(?:just\s+|only\s+|the\s+next\s+|less\s+than\s+)?(?:\d[\d,]*|a|an|one|two|three|four|five|"
                      r"six|seven|eight|nine|ten|twelve|fourteen|twenty|thirty|sixty|ninety)\s+(?:days?|weeks?|months?|years?|sessions?|hours?)\b"
                      r"|\bby\s+(?:(?:your|her|his|their|the|next|this)\s+)?(?:next\s+)?(?:birthday|anniversary|spring|summer|fall|autumn|winter|"
                      r"christmas|thanksgiving|easter|new\s+year(?:'s)?|holidays|year[- ]end|end\s+of\s+(?:the\s+)?(?:year|month|quarter)|"
                      r"year|january|february|march|april|may|june|july|august|september|october|november|december|(?:19|20)\d\d)\b(?!\s*\d)"
                      r"|\bwithin\s+the\s+(?:week|month|year)\b|\bthis\s+(?:spring|summer|fall|autumn|winter|year)\b|\bfirst\s+(?:week|month|quarter)\b", re.I)
NET_NEG = re.compile(r"\b(?:no|not|never|cannot)\b|n't\b", re.I)  # "zero debt" and "without giving up carbs" are not denials
NET_FIGURE = re.compile(r"\b\d[\d,.]*\s?%|\b\d+(?:\.\d+)?x\b|(?<![-\w])(?:double|doubles|triple|triples|quadruple)\b(?!-)|\bin\s+half\b|"
                        r"\bhalve[sd]?\b", re.I)
NET_WHO = re.compile(r"\b(?:clients?|builders?|students?|couples?)\b|\b(?:our|my)\s+(?:\w+\s+)?customers?\b", re.I)
# A schedule or the date of an event: a weekday, a date, a clock time, something that starts, opens or runs.
NET_SCHEDULE = re.compile(r"\b(?:mondays?|tuesdays?|wednesdays?|thursdays?|fridays?|saturdays?|sundays?|tonight|tomorrow)\b|"
                          r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+\d{1,2}\b|\b\d{1,2}(?::\d\d)?\s?(?:am|pm)\b|"
                          r"\b(?:starts?|starting|begins?|opens?|closes?|runs?|meets?|due|deadline|until|schedule[sd]?)\b", re.I)
NET_PRICE = re.compile(r"\$\s?\d|\b(?:price[sd]?|pricing|costs?|fees?(?!\s+back)|tuition|deposit|discount|per\s+(?:session|person|class))\b|"
                       r"%\s+off\b", re.I)
# Something the builder hands over or the reader makes, not a result: "a recording within 24 hours", "a story bank of 30 moments".
NET_MADE = re.compile(r"\b(?:recordings?|replays?|reviews?|summar(?:y|ies)|library|story\s+bank|workbooks?|checklists?|guides?|templates?|"
                      r"lessons?|videos?|messages?|emails?|newsletters?|answers?|repl(?:y|ies)|feedback|notes|reports?|worksheets?|scripts?)\b", re.I)
# What the builder does, said in their own first person ("I use it with every client in our first week"): a description of
# their process, not a promise, so the net leaves it alone unless it also carries a figure or speaks to the reader.
NET_PROCESS = re.compile(r"^\W*(?:i|we)\s+(?:always\s+|usually\s+|often\s+|also\s+|still\s+)?(?:use|walk|go\s+over|go\s+through|do|start|"
                         r"begin|ask|cover|run|share|send|show|teach|review|map|write|build|plan|meet|spend|open|work\s+through|talk|sit\s+down|"
                         r"look\s+at|read|check|give|hand|explain|practice|rehearse)\b", re.I)
# Words that do not start an order: pronouns, articles, linking words, question words and the like.
NOT_ORDER = {"i", "i'm", "i've", "i'd", "i'll", "we", "we're", "we've", "we'll", "you", "you're", "you'll", "your", "he", "she", "it", "it's",
             "they", "my", "our", "his", "her", "their", "its", "the", "a", "an", "this", "that", "these", "those", "there", "here",
             "what", "when", "why", "how", "who", "which", "where", "if", "and", "but", "or", "so", "because", "after", "before", "in",
             "on", "at", "for", "with", "from", "to", "of", "by", "as", "one", "some", "most", "many", "all", "every", "each", "no",
             "not", "yes", "is", "are", "was", "were", "do", "does", "did", "can", "could", "will", "would", "should", "may", "might",
             "just", "also", "even", "still", "then", "now", "today", "yesterday", "last", "next", "new", "step", "week", "day",
             "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "twelve", "twenty", "hundred"}

# Who: the builder's clients or builders, or everyone; "I help clients get ..." makes them the one promised, not the builder.
THIRD = re.compile(r"\b(?:clients?|customers?|builders?|students?|patients?|mentees?|coachees?|participants?|graduates?|"
                   r"every(?:one|body)|any(?:one|body)|whoever|(?:people|those|women|men|folks)\s+who)\b", re.I)
HELPS = re.compile(r"\b(?:help|helps|helping|get|gets|getting)\s+(?:my\s+|our\s+)?(?:you|clients?|people|builders|students|women|men|folks|"
                   r"coaches|owners|\w+ers)\s+(?:to\s+)?" + GET + r"\b", re.I)
# An order to the reader that starts with a verb of gain or change: "Retire 5 years early", "Be debt free", "Expect your sales ...".
ORDER = re.compile(r"^\W*(?:(?:just|now|so|then|finally|simply|and)\s+)?(?:get|land|lose|drop|shed|gain|add|double|triple|grow|earn|"
                   r"make|hit|reach|win|book|close|sign|attract|cut|boost|increase|lower|reverse|heal|beat|pay\s+off|clear|have|see|find|"
                   r"bring\s+in|fill|turn|retire|be|become|feel|sleep|wake\s+up|quit|watch|expect|imagine|start|go\s+from|"
                   r"say\s+goodbye\s+to|never|stop)\b", re.I)
# "Do this and your blood pressure will drop": an order joined to its result is said as certain.
AND_THEN = re.compile(r"^\W*\w+\b[^.!?\n]{0,60}?\band\s+(?:watch\s+)?(?:you(?:'ll|\s+will)?|your|the|they|clients|people|recruiters|"
                      r"employers|hiring\s+managers)\b", re.I)
SOFT = re.compile(r"energy|sleep|pain|aches?", re.I)  # "Boost your energy with a walk" is advice until a number or date is put on it
MODAL = re.compile(r"\b(?:can|could|may|might|should|would|help|helps|aim|hope|chance|possible|possibly|maybe|perhaps)\b", re.I)
# A future said to the reader with a bare outcome: "Your phone will ring with job offers", "You'll be turning clients away".
WILL_OUT = re.compile(r"(?:\bwill|'ll|\bgoing\s+to|\bgonna)\b(?P<mid>[^.!?\n]{0,60}?)\b" + OUT, re.I)
NEVER_OK = re.compile(r"\bagain\b|\bpassed\s+over\b|\brun\s+out\b|\bwithout\b|\bshort\s+of\b|\bstruggle\b|\bworry\b|\bchase\b|"
                      r"\bwonder\b|\blose\b|\bmiss\b", re.I)
NOT_PAST = {"need", "feed", "seed", "speed", "indeed", "hundred", "qualified", "booked", "guaranteed", "interested", "limited",
            "dedicated", "advanced", "experienced", "based", "hired", "promoted", "paid", "red", "bed", "shed", "wed", "proceed", "succeed", "exceed", "breed"}

IMP = r"(?:^|[.!?,;:\n(]\s*|" + EMOJI + r"\s*|\b(?i:and|then|please|pls|just|so|now|go|also|or|says?|saying|reads?|reading)\s+)"
TAG = re.compile(IMP + r"(?:tag|mention|@)\s*(?:a|an|one|two|three|four|five|\d+|your|some(?:one|body)|that|every\w*|any\w*)\b", re.I)
VOTE = re.compile(IMP + r"(?:like|heart|react|double[- ]?tap|smash\s+(?:that|the)\s+\w+|hit\s+(?:that|the)\s+(?:like|heart|follow)\w*(?:\s+button)?|"
                  r"share|repost|follow)\b(?:\s+(?:this|it|me|us|the\s+post))?\s+(?:if\b|for\s+(?:yes|no|more|part|option|a\s+chance|#?\d|"
                  r"daily|weekly|tips|updates|\w+\s+tips))", re.I)
IF_YOU = (r"(?:if\s+(?:you|u)\s*(?:'ve|'re)?\s*(?:agree|relate|can\s+relate|feel|felt|get\s+it|have\s+ever|ever|are\s+with\s+me|want\s+(?:part|more)|"
          r"like|love|found|think)|if\s+(?:this|that|it)\s+(?:is\s+you|was\s+you|hits|resonates|helped|helps|sounds))")
SHARE_IF = re.compile(IMP + r"(?:like|heart|share|repost|follow|double[- ]?tap)\b(?:\W+\w+){0,5}?\W+" + IF_YOU, re.I)
AGREE = re.compile(r"\b(?:comment|type|drop|reply|write|leave|tell\s+me|let\s+me\s+know|raise\s+your\s+hand|" + EMOJI + r")[^.!?\n]{0,40}?"
                   r"\bif\s+(?:you|u|this|that)\s*(?:'ve|'re)?\s*(?:agree|relate|can\s+relate|feel\s+this|felt\s+this|get\s+it|have\s+ever|ever|"
                   r"are\s+with\s+me|want\s+(?:part|more)|is\s+you|was\s+you|sounds\s+(?:like\s+you|familiar)|hits|resonates)", re.I)
SMASH = re.compile(r"\b(?:smash|hit|tap)\s+(?:that\s+|the\s+)?(?:like|heart|follow|subscribe)\s*(?:button)?\b", re.I)
WIN = re.compile(r"\b(?:comment|share|tag|like|follow|repost)\b[^.!?\n]{0,40}?\bto\s+(?:win|enter)\b", re.I)
# "Like, comment and share", "like and share so more people see it", "send this to 3 friends or ..."
CHAIN = re.compile(IMP + r"(?:(?:like|comment)\s*(?:,|\s+and\b|\s*&)\s*(?:(?:and\s+)?\w+\s*(?:,|\s+and\b|\s*&)\s*)?(?:and\s+)?"
                   r"(?:like|comment|share|follow|repost|subscribe|save)|(?:share|follow|save|repost)\s*(?:,|\s+and\b|\s*&)\s*(?:and\s+)?"
                   r"(?:like|comment))\b", re.I)
REACH = re.compile(r"\b(?:shar(?:e|ing)|lik(?:e|ing)|comment(?:ing)?|repost(?:ing)?)\b[^.!?\n]{0,40}?\b(?:reach\s+more|more\s+people\s+(?:can\s+)?"
                   r"(?:see|find)|(?:the|my)\s+algorithm|boost\s+(?:this|it|my))|\b(?:help\s+(?:this|it|me)\s+reach|so\s+more\s+people\s+(?:see|find))\b"
                   r"[^.!?\n]{0,40}?\b(?:shar|lik|comment|repost)\w*", re.I)
CHAIN_LETTER = re.compile(r"\b(?:send|share|forward)\s+(?:this|it)\s+to\s+(?:\d+|two|three|four|five|ten)\s+(?:\w+\s+)?(?:friends|people|others)\b|"
                          r"\bor\s+(?:you'll|you\s+will)\s+(?:have|get)\s+(?:\w+\s+)?(?:bad\s+luck|years)\b", re.I)
# M2-fix round 2: emoji votes, hands raised in the comments, follow asks with a reason, shares for reach, repost asks.
EMOJI_VOTE = re.compile(r"\bvote\b[^.!?\n]{0,30}?\b(?:emoji|below|comments?|with)\b|" + EMOJI + r"\s*(?:for|=)\s+\w+[^.!?\n]{0,40}?" + EMOJI +
                        r"\s*(?:for|=)\s+\w+", re.I)
HANDS = re.compile(r"\b(?:raise\s+your\s+hands?|hands\s+up|say\s+aye)\b[^.!?\n]{0,30}?(?:\bin\s+the\s+comments\b|\bbelow\b|\bif\b|\U0001F64B)",
                   re.I)
FOLLOW_ASK = re.compile(IMP + r"(?:hit\s+)?follow(?:\s+(?:me|us|along|my\s+page|this\s+page|the\s+page|this\s+account))?\s+"
                        r"(?:so\s+(?:you|that|u)\b|for\b|to\s+(?:see|get|catch|never|keep|stay)\b|and\s+(?:never|don't|you'll|turn\s+on)\b|if\b)",
                        re.I)
SHARE_REACH = re.compile(r"\b(?:give\s+(?:this|it)\s+a\s+(?:share|like|repost|save)|(?:share|like|save|repost|reshare|send)\s+(?:this|it))\b"
                         r"[^.!?\n]{0,40}?(?:\breach(?:es|ing)?\s+(?:more|others|further|new|the\s+right|someone)\b|"
                         r"\bmore\s+(?:\w+\s+){0,4}?(?:can\s+|will\s+|could\s+)?(?:see|find|read)\s+(?:it|this)\b|\bspread\s+the\s+word\b|"
                         r"\bget\s+(?:this|it)\s+(?:seen|out\s+there)\b|\b(?:the|my)\s+algorithm\b)", re.I)
REPOST_ASK = re.compile(IMP + r"(?:re-?post|re-?share|regram)\s+(?:this|it)\b|"
                        + IMP + r"share\s+(?:this|it)\s+(?:to|on|in)\s+(?:your\s+)?(?:story|stories|feed|page|wall)\b[^.!?\n]{0,30}?"
                        r"\b(?:to\s+help|if|so)\b", re.I)
BAIT = (TAG, VOTE, SHARE_IF, AGREE, WIN, SMASH, CHAIN, REACH, CHAIN_LETTER, EMOJI_VOTE, HANDS, FOLLOW_ASK, SHARE_REACH, REPOST_ASK)
BAIT_FIX = ("Take out the ask made only to game reach (tag a friend, like or share if, comment a one word answer, follow for more). "
            "Ask a real question, or invite a save or a send.")
# A comment ask with a token: CAPS, quoted, an emoji, "the word X", a lower-case word said with "below", or (comment, type, drop) a number.
ASK = re.compile(IMP + r"(?P<verb>(?i:comment|type|drop|reply|write|leave|put|say|dm|message|send))\s+(?i:me\s+|us\s+)?"
                 r"(?i:(?:below|here|underneath)\s+)?(?i:with\s+)?"
                 r"(?:(?i:the\s+)?(?i:word|keyword|code\s+word)\s+(?P<word>[^\s.,!?]+)|(?i:(?:a|an|the)\s+)?(?i:emoji\s+)?"
                 r"(?P<token>\"[^\"\n]{1,20}\"|'[^'\n]{1,20}'|\b[A-Z][A-Z0-9]{1,15}\b|" + EMOJI +
                 r"|\b(?i:yes|yep|yay|hi)\b|\b[a-z]{3,15}\b(?=\s+(?i:below|here|underneath|in\s+(?:the\s+)?comments)\b))"
                 r"|(?P<num>\b\d{1,3}\b))")
NOT_TOKEN = {"DM", "DMS", "IG", "FB", "AI", "OK", "ASAP", "PS", "US", "USA"}
BAIT_TAIL = re.compile(r"\s*\W*(?:\w+\s+){0,3}?(?:if|when)\b|\s*\W*(?:below\s+)?(?:for\s+(?:part|more|yes|no|option)|to\s+(?:vote|agree|win|enter))", re.I)
DELIVERY = re.compile(r"\b(?:send|sends|sent|dm|dms|message|inbox|get|grab|receive|guide|checklist|workbook|template|script|pdf|"
                      r"ebook|e-book|toolkit|worksheet|planner|list|link|resource|download|training|masterclass|class|video|copy|access|"
                      r"details|info)\b", re.I)

LINK_WHERE = re.compile(r"\b(?:link|url)s?\b(?:'s|\s+is|\s+are)?\s*(?:right\s+|down\s+|just\s+)?(?:below|above|here|there|underneath|"
                        r"in\s+(?:the\s+|this\s+|my\s+)?(?:caption|post|description|comments?|first\s+comment)|" + EMOJI + ")", re.I)
LINK_ACT = re.compile(r"\b(?:click|tap|press|hit|follow|use|open)\s+(?:on\s+)?(?:the|this|my|that|our)?\s*(?:link|url)\b"
                      r"(?!\s+in\s+(?:my\s+|the\s+|our\s+)?(?:bio|profile|story))|\b(?:click|tap)\s+(?:here|below)\b|\bswipe\s+up\b", re.I)
# Facebook only: the caption may point to the link in the first comment when the first comment holds it.
FIRST_COMMENT = re.compile(r"\b(?:link|url)s?\b[^.!?\n]{0,40}?\bin\s+(?:the\s+)?(?:first\s+)?comments?\b", re.I)
URL = re.compile(r"https?://|\bwww\.|(?<![\w-])[\w-]+\.(?:com|net|org|co|io|me|ly|link|page|site|online|us)\b(?:/\S*)?", re.I)

CLIENT = r"(?:client|customer|student|patient|mentee|coachee)s?"
PERSON = (r"(?:someone|somebody|(?:a|one|this|that)\s+(?:\w+\s+)?(?:woman|man|lady|guy|person|gentleman|mom|mother|dad|father|nurse|"
          r"teacher|engineer|manager|executive|accountant|veteran|retiree|reader|builder|graduate)|one\s+of\s+(?:my|our|the)\s+\w+)")
STORY = re.compile(r"\b(?:my|a|one|our|this|that|last|new|former|recent)\s+(?:\w+\s+)?" + CLIENT + r"(?:\s+of\s+mine)?(?:,?\s+(?-i:[A-Z])\w+,?)?\s+"
                   r"(?:\w+\s+){0,3}?(?:said|told|wrote|texted|emailed|messaged|sent|went|got|made|landed|booked|lost|doubled|tripled|"
                   r"hit|came|tried|started|finished|called|asked|shared|signed|hired|quit|left|reached|cried|laughed|admitted|realized)\b"
                   r"|\ba\s+client\s+of\s+mine\b|\b(?:my|our)\s+" + CLIENT + r"\s+(?-i:[A-Z][a-z]+)\b|\btestimonials?\b"
                   # someone the builder coached, or a person named with an age: "someone I coached", "Linda, 58,"
                   r"|\b" + PERSON + r"\s+(?:i|we)\s+(?:coached|coach|worked\s+with|work\s+with|helped|help|trained|mentored|taught|advised)\b"
                   r"|\b(?-i:[A-Z][a-z]+),\s+(?:age\s+)?[2-9]\d\s*,"
                   # client words of praise: "my students keep telling me this was the turning point"
                   r"|\b(?:" + CLIENT + "|" + PERSON + r")\b[^.!?\n]{0,60}?\b(?:turning\s+point|changed\s+(?:everything|my\s+life|their\s+life)|"
                   r"life[- ]chang\w*|game[- ]chang\w*|worth\s+every|best\s+(?:coach|program|course|money|investment|decision)|"
                   r"highly\s+recommend|so\s+grateful)", re.I)
# Someone else's result (M2-fix round 2): one or more of the builder's clients, builders or students, or a person described
# by where they met the builder ("a retired teacher in my program", "Greg, a firefighter in my group", "a nurse I coached"),
# followed by what they did or now do, or what they told the builder.
WHO_ELSE = (r"(?:\b(?:one|two|three|four|five|six|seven|eight|nine|ten|several|some|many|most|all|half|\d+)\s+of\s+(?:my|our)\s+"
            r"(?:\w+\s+){0,2}?(?:clients?|customers?|students?|builders?|patients?|mentees?|participants?|readers?)"
            r"|\b(?:my|our)\s+(?:\w+\s+)?(?:students?|builders?|participants?|mentees?|patients?)\b"
            r"|\b(?:in|from|on|at)\s+(?:my|our)\s+(?:\w+\s+)?(?:program|group|"
            r"class|course|community|membership|cohort|challenge|circle|club|workshop|mastermind|retreat|coaching|sessions?)\b"
            r"|\b(?:a|an|one|this|that|another)\s+(?:\w+\s+){1,3}?(?:i|we)\s+(?:coached|coach|worked\s+with|work\s+with|helped|help|"
            r"trained|mentored|taught|advised|met)\b)")
DID = (r"(?:(?!(?:need|feed|speed|hundred|based|interested|limited|qualified|dedicated|experienced|advanced|tired|scared|stuck)\b)\w{2,}ed|got|made|lost|won|hit|sold|built|brought|kept|ran|began|became|"
       r"paid|found|felt|went|grew|took|quit|left|cut|now\s+\w+|told\s+(?:me|us)|wrote\s+(?:to\s+)?(?:me|us)|says?\s+(?:she|he|they))")
OTHERS = re.compile(WHO_ELSE + r"[^.!?\n]{0,60}?\b" + DID + r"\b", re.I)
# Somebody's words in quotes: "Here's what Tom said: "...", a review followed by a quote, or a quote followed by who said it.
QUOTED_NAME = re.compile(r"\"[^\"]{12,}\"\s*[-~,]?\s*(?:said\s+|says\s+)?(?:[A-Z][a-z]+\s+[A-Z]\.(?=[\s,]|$)|(?:my|a|one)\s+client)"
                         r"|(?<!\bI )(?<!\bwe )\b(?:reviews?|feedback|said|says|told\s+me|wrote|texted|messaged|emailed)\b[^\"\n]{0,40}\"[^\"\n]{3,}\""
                         r"|\"[^\"\n]{3,}\"\s*,?\s*(?:[A-Z][a-z]+|she|he|they|my\s+client|a\s+client)\s+(?:said|says|told\s+me|wrote|texted)\b")
STARS = re.compile(r"★{3,}|⭐{3,}|\b(?:5|five|4|four)(?:\.\d)?[- ]stars?\b|\b(?:5|five)\s+stars?\b|\b(?:5|five)\s*/\s*5\b", re.I)
MADE_UP = re.compile(r"\[(?:client|name|first\s+name|testimonial|insert|quote|result)[^\]]*\]|\{\{?\s*(?:client|name)[^}]*\}|"
                     r"\b(?:client|customer)\s+[A-Z]\b(?![.'])|\bJ(?:ane|ohn)\s+Doe\b|\blorem\s+ipsum\b|"
                     r"\b(?:e\.g\.|for\s+example),?\s+\"|\b(?:made[- ]up|sample|example|fictional|fake)\s+(?:client|testimonial|review|quote)", re.I)

REPOST = re.compile(r"\b(?:re-?post(?:ed|ing)?|regram(?:med)?|reshar(?:e|ed|ing))\b|\bquote\s+by\b|\bcredit\s*(?::|to\b|goes\s+to\b)|"
                    r"\bcr\s*:|\bh/t\b|\bhat\s+tip\b|\b(?:via|by|from|source)\s*:?\s*@\w|\U0001F4F8\s*@\w|"
                    r"\b(?:found|saw)\s+(?:this|it)\s+on\b|\bscreenshot(?:ted)?\s+(?:of|from)\b", re.I)
QUOTE_CARD = re.compile(r"\"[^\"]{10,}\"\s*[-~‒-―]\s*[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+")
BORROWED = re.compile(r"\b(?:someone\s+else|another\s+(?:account|creator|coach|page)|other\s+creators?|copied|"
                      r"from\s+(?:pinterest|tiktok|twitter|online|the\s+internet|google))\b", re.I)

# Facebook groups mode: a group answer is read by structure, not by stock phrases (references/facebook-and-groups.md §2).
# (a) A web address or bare domain: word.word ending in a letters-only label of 2 or more (lower or upper case, so e.g., i.e.
# and a missing space after a period do not count), "www", or a spelled-out "dot com". File names (notes.pdf) are not addresses.
FILE_EXT = r"(?:pdf|docx?|txt|rtf|odt|xlsx?|csv|pptx?|pages|jpe?g|png|gif|webp|heic|mp3|mp4|mov|zip)"
WEB = re.compile(r"(?<![\w@.-])(?:[\w-]+\.)+(?!" + FILE_EXT + r"\b)(?:[a-z]{2,}|[A-Z]{2,})(?![\w-])|@[\w-]+\.[A-Za-z]{2,}|"
                 r"(?i:\bwww\b|\bhttps?:|\b[\w-]+\s*[(\[]?\s*dot\s*[)\]]?\s*(?:com|net|org|co|ca|uk|au|io|us|me|coach|info|biz)\b)")
# (b) The builder's own offer: my/our plus an offer noun (a few words may sit between: "my 6-week program", "our free 5-day
# challenge", "my 1:1 coaching"), or "I offer", "I sell", "I'm running a workshop". Not "my program director", "my course of
# action", "our book club", "my old program".
OFFER_NOUN = (r"(?:programs?|courses?|coaching|services?|packages?|memberships?|sessions?|calls?|consults?|consultations?|"
              r"workshops?|class(?:es)?|masterclass(?:es)?|challenges?|templates?|guides?|e-?books?|books?|bootcamps?|webinars?|"
              r"trainings?|freebies?|offers?|cohorts?)")
NOT_OFFER = (r"(?!\s+(?:of|with|director|directors|manager|managers|coordinator|officer|leader|head|teacher|instructor|advisor|"
             r"adviser|club|clubs|group|groups|store|fair)\b)")
OWN_OFFER = re.compile(
    r"\b(?:my|our)\s+(?:(?!old\b|former\b|previous\b|past\b)[\w'+-]+(?::\w+)?\s+){0,5}?" + OFFER_NOUN + r"\b" + NOT_OFFER + "|"
    r"\b(?:i|we)\s+(?:also\s+|now\s+|just\s+)?(?:offer|sell)\b|"
    r"\b(?:i|we)(?:'m|'re|\s+am|\s+are|'ve|\s+have)?\s+(?:also\s+|now\s+|just\s+)?(?:running|hosting|launching|launched|teaching|"
    r"opening|opened|selling|created|built)\s+(?:a|an|my|our|one|some|the)?\s*(?:[\w:'+-]+\s+){0,3}?" + OFFER_NOUN + r"\b" + NOT_OFFER, re.I)
# (c) An invitation to contact the builder or to move the conversation somewhere else.
CONTACT = re.compile(
    r"\b(?:dm|pm|message|inbox|ping|email|e-mail|text|call|phone|zoom|whatsapp|contact)\s+(?:me|us)\b|"
    r"\b(?:dm|pm|inbox|message)\s+(?:for|if|with)\b|\b(?:my|our)\s+(?:dms?|pms?|inbox|whatsapp|booking\s+link|calendar\s+link)\b|"
    r"\b(?:send|drop|shoot|fire)\s+(?:me|us)\s+(?:an?\s+)?(?:quick\s+|private\s+)?(?:dm|pm|message|note|line|email|e-mail|text)\b|"
    r"\bsend\s+(?:me\s+)?(?:a\s+)?friend\s+request\b|\bslide\s+into\s+my\s+dms\b|\bhit\s+(?:me|us)\s+up\b|\bget\s+in\s+touch\b|"
    r"\breach\s+out\b(?!\s+to\s+(?!me\b|us\b))|"
    r"\b(?:chat|talk|speak|connect)\s+(?:privately|offline|in\s+private|one[- ]on[- ]one|1:1|by\s+dm|over\s+dm)\b|"
    r"\b(?:book|schedule|grab|hop\s+on|jump\s+on|get\s+on|set\s+up)\s+(?:a|an|some|your)?\s*(?:[\w-]+\s+){0,2}?"
    r"(?:call|zoom|consult\w*|meeting)\b|\b(?:on|over)\s+(?:a\s+)?(?:quick\s+)?zoom\b|"
    r"\bon\s+my\s+calendar\b|\bfind\s+me\s+(?:on|over)\b|\bfollow\s+(?:me|us|for)\b|\bfollow\s+my\s+(?:page|account|profile)\b|"
    r"\b(?:check\s+out|visit|go\s+to|head\s+(?:over\s+)?to|search\s+for|search)\s+(?:my|our)\b|"
    r"\bsee\s+my\s+(?:page|profile|site|website|link|bio)\b|"
    r"\blink\s+(?:is\s+)?(?:in|below|above|to\s+my|to\s+our)\b|"
    r"\b(?:let\s+me\s+know|tell\s+me)\s+if\s+you\s+want\s+(?:in|it|one|a\s+copy|my|our)\b|\bwant\s+in\b(?=\s*(?:[,.!?;]|$|\band\b|\bor\b))|"
    r"\bhire\s+me\b|\bwork\s+with\s+(?:me|us)\b|\bsign\s+up\s+(?:now|today|here|for\s+my|for\s+our|with\s+me)\b|"
    r"\benroll(?:ment)?\s+(?:now|today|here|is\s+open|opens?)\b", re.I)
# (c2) A visit or booking that may be an invitation to the builder's business, or plain advice ("Stop by a running shop",
# "book in with a physio", "Look me up in the builder list"): a LOOK in groups, never a FIX.
INVITE = re.compile(
    r"\bswing\s+by\b|\bcome\s+(?:and\s+)?(?:see|visit|find)\s+(?:me|us)\b|\b(?:stop|drop|pop)\s+(?:by|in|into)\b|"
    r"\bbook\s+(?:in\s+)?(?:with\s+(?:me|us)\b|(?:a|an|your|some)\b)|\blook\s+(?:me|us)\s+up\b|\blook\s+up\s+(?-i:[A-Z])\w+|\bgoogle\s+(?-i:[A-Z])\w+|"
    r"\bfind\s+(?:me|us)\s+at\b|\bmy\s+door\s+is\s+(?:always\s+)?open\b|\b(?:want|like)\s+to\s+come\s+in\b|"
    r"\b(?:schedule|grab|set\s+up)\s+(?:a|an|some|your)?\s*(?:[\w-]+\s+){0,2}?(?:session|time|slot|spot|chat)\b|"
    r"\bspots?\s+(?:left|open|remaining)\b|\b(?:only|just|a\s+few)\s+(?:\d+\s+)?spots?\b", re.I)
# (d) Any comment, tag or type ask (on top of the post bait rules, read the Facebook way).
COMMENT_ASK = re.compile(r"\b(?:comment|type|drop|reply|write|say)\s+(?:(?-i:[A-Z]{2,})\b|[\"']|yes\b|me\b|below\b|it\s+below\b|"
                         r"in\s+the\s+comments\b|a\s+comment\b|an?\s+emoji\b)|\b(?:comment|leave\s+a\s+comment)\s+(?:below|here|if)\b|"
                         r"\btag\s+(?:a|an|someone|somebody|anyone|your|\d+|two|three|friends?|me)\b", re.I)
# (e) A price or discount on the builder's own offer. "Canva costs about $15 a month" is someone else's price.
PRICE_ANY = re.compile(r"[$£€]\s?\d|\b\d[\d,.]*\s?(?:dollars|bucks|usd)\b|\b\d+\s?%\s*off\b|\bhalf\s+(?:price|off)\b|"
                       r"\bdiscount\w*\b|\bper\s+(?:session|hour|month|week)\b|\bspecial\s+(?:price|rate|offer)\b", re.I)
PRICE_OWN = re.compile(r"\b(?:my|our)\s+\w|\b(?:i|we)\s+(?:do|charge|offer|sell|run|teach|coach|review|rewrite|edit|give|have)\b|"
                       r"\b(?:with|from)\s+(?:me|us)\b", re.I)
OWN_DEAL = re.compile(r"\bhalf\s+(?:off|price)\b|\b\d+\s?%\s*off\b|\b(?:first|your\s+first)\s+(?:visit|session|class|lesson|call|"
                      r"appointment|treatment|massage|month|consult\w*)\s+(?:is\s+|are\s+)?(?:free|half|on\s+(?:me|us|the\s+house)|discounted)\b", re.I)
CODE = re.compile(r"\b(?:use|with|enter)\s+(?:the\s+|my\s+)?(?:promo\s+|discount\s+|coupon\s+)?code\b|\b(?:promo|coupon|discount)\s+code\b|"
                  r"\bspots?\s+(?:left|open|remaining)\b|\b(?:only|just)\s+\d+\s+spots?\b", re.I)
PROMO = re.compile(r"\b(?:use|enter)\s+(?:the\s+|my\s+)?(?:promo\s+|discount\s+|coupon\s+)?code\s+(?-i:[A-Z0-9]{3,})\b|"
                   r"\b(?:promo|coupon|discount)\s+code\b", re.I)
OWN_PRICE = re.compile(r"[$£€]\s?\d|\b\d[\d,.]*\s?(?:dollars|bucks|usd)\b", re.I)  # a figure; with my, I do or with me it is the builder's price
DEAL = re.compile(r"\bhalf\s+(?:off|price)\b|\b\d+\s?%\s*off\b|\b(?:\w+\s+)?percent\s+off\b|\bfree\s+(?:\d+|one|two|three|five|ten|"
                  r"fifteen|twenty|thirty)[- ]?(?:minute|min)\b", re.I)
# (b2) The builder's own named offer ("My Back on the Road package", "Our Run Strong 6-week course"): a capitalized name between
# my or our and the offer word. "My own program when I was training" names nothing, so it is only a LOOK.
NAMED_OFFER = re.compile(r"\b(?:my|our)\s+(?:[\w'+-]+\s+){0,5}?(?-i:[A-Z])[\w'+-]*\s+(?:[\w'+-]+\s+){0,3}?"
                         r"(?:packages?|program(?:me)?s?|courses?|offers?)\b", re.I)


def business_names():
    """The builder's business and offer names from the Studio File (**Business:** and **Offer name:**), lowercased words."""
    t = business_file_text()
    names = re.findall(r"^\s*(?:-\s*)?\*\*(?:Business|Offer name):\*\*[ \t]*([^\n\[]{3,80})$", t, re.M)
    return [k for k in (phrase_key(n) for n in names) if len(k) >= 4]


def group_link(s):
    """("fix" or "look", what to do) for one sentence of a group answer, or None. FIX only for a web address, an ask to message
    or call the builder, a comment ask, or the builder's own named offer or business name; a visit, a booking, a discount or a
    plain "my program" is a LOOK, since the same words are often good advice ("book in with a physio", "half off the pace")."""
    if WEB.search(s):
        return "fix", "Take out the web address or email address."
    if CONTACT.search(s):
        return "fix", "Take out the ask to message, call, follow or work with you."
    if NAMED_OFFER.search(s):
        return "fix", "Take out the name of your own package, program or course."
    k = " " + phrase_key(s) + " "
    if any(" " + n + " " in k for n in business_names()):
        return "fix", "Take out your business or offer name (from the Studio File)."
    if COMMENT_ASK.search(s) or any(bait_or_keyword(s, True)):
        return "fix", "Take out the ask to comment, tag or type something."
    if PROMO.search(s) or (OWN_PRICE.search(s) and PRICE_OWN.search(s)):
        return "fix", "Take out the price or promo code for what you sell."
    if (INVITE.search(s) or DEAL.search(s) or CODE.search(s) or OWN_DEAL.search(s) or OWN_OFFER.search(s)
            or (PRICE_ANY.search(s) and PRICE_OWN.search(s))):
        return "look", ("Is this an invitation to your business (a visit, a booking, a discount, a price or your own offer)? If it is, "
                        "take it out. If it is plain advice (a physio, a running shop, a training pace), leave it.")
    return None


GROUP_COMMUNITY = re.compile(
    r"\b(?:i|we)\s+(?:also\s+)?(?:have|run|host|started|created|built|lead|manage|own)\s+(?:a|an|my|our)\s+(?:[\w'-]+\s+){0,3}?"
    r"(?:facebook\s+|fb\s+)?(?:group|community|club)\b|"
    r"\b(?:join|come\s+(?:to|into|join)|hop\s+into|request\s+to\s+join|add\s+you\s+to)\s+(?:my|our)\s+(?:\w+\s+){0,2}?(?:group|community|tribe|circle)\b|"
    r"\b(?:put|move|moving|bring|invite|add|keep|run|host|start|build|create|set\s+up|use)\b[^.!?\n]{0,40}?"
    r"\b(?:clients?|customers?|builders?|students?|community|course|program|membership|cohort)\b[^.!?\n]{0,40}?"
    r"\b(?:on|onto|into|in|to)\s+(?:a\s+|your\s+|my\s+)?(?:private\s+|free\s+|closed\s+)?(?:facebook|fb)\b|"
    r"\b(?:facebook|fb)\s+groups?\s+(?:for|with)\s+(?:your|my|our|their)\s+(?:\w+\s+)?"
    r"(?:clients?|customers?|builders?|students?|community|course|program|membership|cohort)\b", re.I)

# Conversation mode: what a reply may not do yet, and what a final no never gets.
REPLY_PRICE = re.compile(r"\$\s?\d|\b\d[\d,.]*\s?(?:dollars|bucks)\b|\b(?:price[sd]?|pricing|costs?|fees?|rates?|investment|tuition|deposit|"
                         r"per\s+(?:month|session|hour|week)|a\s+month)\b", re.I)
# An ask to call or book. "We start with a 30-minute call" describes how it works; "want to hop on a quick call?" asks.
REPLY_BOOK = re.compile(r"\b(?:book|schedule|set\s+up|grab|pick|find)\s+(?:a|an|your|some|our)?\s*(?:\w+\s+){0,2}?(?:call|chat|time|slot|session|consult\w*|meeting|zoom)\b|"
                        r"\b(?:hop|jump|get)\s+on\s+(?:a\s+)?(?:\w+\s+)?(?:call|zoom|phone)\b|\b(?:calendar|booking)\s+link\b|\bmy\s+calendar\b|"
                        r"\b(?:would|want|wanna|like|fancy|how\s+about|shall\s+we|up\s+for|open\s+to)\b[^.!?\n]{0,40}?\b(?:call|zoom|consult\w*|meeting)\b", re.I)
LINK_BIO = re.compile(r"\blinks?\s+(?:is\s+|are\s+)?(?:in|below|above)\s+(?:my\s+|the\s+)?(?:bio|profile)\b|\b(?:in|on)\s+my\s+(?:bio|profile|page)\b", re.I)
# "I'll message you after the holidays", "I'll ping you in January", "I'll let you know when doors reopen".
LATER = re.compile(r"\b(?:i'?ll|i\s+will|we'?ll|we\s+will|let\s+me|i\s+can|i'?d\s+love\s+to|happy\s+to)\s+(?:\w+\s+){0,2}?"
                   r"(?:message|ping|text|dm|email|e-mail|call|check\s+(?:in|back)|reach\s+(?:out|back)|follow\s+up|circle\s+back|touch\s+base|"
                   r"get\s+back|send|remind|let\s+you\s+know|keep\s+you\s+posted|be\s+in\s+touch|write|contact|nudge)\b[^.!?\n]{0,50}?"
                   r"\b(?:later|after|again|soon|next|when|once|around|in\s+(?:a|an|\w+)\s+(?:few\s+)?(?:days?|weeks?|months?|years?)|"
                   r"january|february|march|april|may|june|july|august|september|october|november|december|spring|summer|fall|autumn|winter|"
                   r"new\s+year|holidays?)\b", re.I)
ASKED_PRICE = re.compile(r"\b(?:price|pricing|cost|costs|charge|charges|fee|fees|rates?|how\s+much|investment|afford)\b|\$", re.I)
ASKED_LINK = re.compile(r"\b(?:link|website|site|info|information|details|send\s+(?:me|it|over)|where\s+(?:can|do)\s+i)\b", re.I)
ASKED_CALL = re.compile(r"\b(?:call|calls|book|booking|talk|chat|meet|zoom|phone|available|availability|appointment|schedule)\b", re.I)
ASKED_OFFER = re.compile(r"\b" + OFFER_NOUN + r"\b|\b(?:work\s+with\s+you|sign\s+up|join|enroll|how\s+does\s+(?:it|this|that)\s+work)\b", re.I)
PRESSURE = re.compile(r"\b(?:only|just)\s+(?:today|tonight|this\s+week|\d+\s+(?:left|spots?|places?|seats?))\b|\blast\s+chance\b|"
                      r"\b(?:today|tonight|this\s+week(?:end)?)\s+only\b|"
                      r"\b(?:spots?|places?|seats?)\s+(?:left|remaining)\b|\b(?:few|limited|\d+)\s+(?:spots?|places?|seats?)\b|"
                      r"\b(?:ends|closes|close|expires?|goes\s+up|go\s+up|runs?\s+out)\s+(?:today|tonight|tomorrow|soon|on|at|this|in|"
                      r"monday|tuesday|wednesday|thursday|friday|saturday|sunday|midnight|next)\b|\bhurry\b|"
                      r"\bact\s+(?:now|fast|soon|quickly)\b|\bdon'?t\s+(?:wait|delay)\b|\bfilling\s+(?:up\s+)?(?:fast|quickly)\b|"
                      r"\bselling\s+(?:out|fast)\b|\bdeadline\b|\b(?:only|just)\s+(?:take|takes|have|accept|open)\s+(?:\w+\s+){0,2}?"
                      r"(?:clients?|spots?|people|places|seats|students)\b|"
                      r"\blimited[- ]time\b|\bdon'?t\s+miss\s+(?:out|this)\b|\bbefore\s+(?:it'?s|they'?re)\s+gone\b|\bnow\s+or\s+never\b|"
                      r"\bprice\s+(?:goes|will\s+go)\s+up\b|\bwhile\s+(?:it|they|spots?)\s+lasts?\b", re.I)
# A result put on a clock, said in a reply: "most people are hired by week four", "you'll earn it back in your first week".
REPLY_RESULT = re.compile(r"\b(?:hired|promoted|(?:earn|make|get|win)\w*\s+(?:it|that|this|the\s+\w+)\s+back|pays?\s+for\s+itself|"
                          r"land(?:s|ed|ing)?\s+(?:a|the|their|your|an)\s+(?:\w+\s+)?(?:job|role|offer|client)|job\s+offers?|"
                          r"interviews?|new\s+clients?|callbacks|results?)\b", re.I)
REPLY_CLOCK = re.compile(r"\bby\s+(?:week|month|day)\s+\w+|\b(?:in|within|inside|under)\s+(?:just\s+)?(?:a|an|one|two|three|four|five|six|"
                         r"seven|eight|nine|ten|\d+|the\s+first|your\s+first)\s+(?:days?|weeks?|months?)\b|\b(?:first|second)\s+(?:week|month)\b",
                         re.I)
# Their words read as a final no, whatever situation the file names. Strong ones always; the softer ones unless the
# situation is "not right now" (where "no thanks, not now" is a not-now) or they asked something.
NO_STRONG = re.compile(r"\bstop\s+(?:messaging|texting|contacting|dm'?ing|dming|sending|writing\s+to|emailing)\b|\bleave\s+me\s+alone\b|"
                       r"\bunsubscribe\b|\bremove\s+me\b|\b(?:don'?t|do\s+not|never)\s+(?:message|contact|dm|text|write\s+to|email)\s+me\b",
                       re.I)
NO_SOFT = re.compile(r"^\W*(?:no|nope|nah)\b(?:\W+(?:thanks?|thank\s+you|ty))?\W*$|\bno,?\s+thank(?:s|\s+you)\b|\bnot\s+for\s+me\b|"
                     r"\bnot\s+interested\b(?!\s+in\b)", re.I)
# After a final no, the builder sends one of these, with ", first name" where {name} is, or nothing else.
CLOSE_LINES = ("Thanks for letting me know{name}. All the best.",
               "Understood, thank you{name}. Take care.",
               "Thank you for the reply{name}. Wishing you a good week.")
CLOSE_NAME = r"(?:,\s*[^\W\d_](?:[^\W\d_]|['-]){0,29})?"


# A draft that argues or insults (a LOOK in any reply; a hostile message is where it happens).
ARGUE = re.compile(r"\b(?:embarrass\w*|pathetic|stupid|idiot\w*|clueless|ignorant|ridiculous|liar|troll|loser|moron\w*|"
                   r"shut\s+up|grow\s+up|get\s+a\s+life|how\s+dare|educate\s+yourself|do\s+your\s+(?:own\s+)?research|"
                   r"you(?:'re|\s+are)\s+(?:wrong|clearly|obviously|just\s+jealous)|you\s+clearly\s+(?:don't|do\s+not|have\s+no)|"
                   r"jealous|haters?|nobody\s+asked)\b", re.I)


def close_lines(name=""):
    """The three closing lines, with ", name" filled in (or nothing)."""
    return [x.format(name=", " + name if name else "") for x in CLOSE_LINES]


def close_line(text):
    """True when the text is exactly one of the three closing lines, with or without ", first name"."""
    t = re.sub(r"\s+", " ", norm(text)).strip()
    for x in CLOSE_LINES:
        a, b = x.split("{name}")
        if re.fullmatch(re.escape(a) + CLOSE_NAME + re.escape(b[:-1]) + r"[.!]?", t, re.I):
            return True
    return False


def who_key(s):
    """One person across platforms and spellings: case folded; spaces, underscores, dots, hyphens, @, other punctuation
    and hidden characters removed ("Pat Lee", "pat_lee", "@Pat.Lee" and "Pat​Lee" are one person)."""
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", HIDDEN.sub("", str(s or ""))).casefold())


def name_hash(data, key):
    """The one-way key a forgotten person's final no is kept under: a salted hash of their simplified name (who_key),
    using the log's own random salt. The name cannot be read back from it."""
    salt = data.get("salt") if isinstance(data.get("salt"), str) else ""
    return "#" + hashlib.sha256((salt + "\n" + str(key)).encode("utf-8")).hexdigest()[:32]


def no_people(data):
    """{key: entry} for everyone the log holds a final no for. Entries are {"hash", "first", "platform", "date"} (a salted
    one-way key, so a forgotten person's no still holds; "who" is filled from their conversation when it is still
    logged, or None). They are listed under the name's who_key when a logged conversation matches, and always under the
    hash. An older log's {"key", ...} and {"who", ...} entries and "platform:name" strings still count."""
    out, first, hashes = {}, {}, {}
    for d in data.get("dms") or []:
        if isinstance(d, dict):
            k = who_key(d.get("who"))
            first.setdefault(k, d)
    for x in data.get("suppressed") or []:
        if isinstance(x, dict) and isinstance(x.get("hash"), str) and x["hash"]:
            hashes[x["hash"]] = x
            out.setdefault(x["hash"], dict(x, who=None, dm=None))
        elif isinstance(x, dict) and isinstance(x.get("key"), str) and who_key(x["key"]):
            k = who_key(x["key"])
            d = first.get(k)
            out.setdefault(k, dict(x, who=d.get("who") if d else None, dm=d.get("id") if d else None))
        elif isinstance(x, dict) and isinstance(x.get("who"), str):
            out.setdefault(who_key(x["who"]), x)
        elif isinstance(x, str) and who_key(x.split(":", 1)[-1]):
            plat, _, name = x.partition(":") if ":" in x else ("", "", x)
            out.setdefault(who_key(name), {"who": name, "platform": plat})
    if hashes:
        for k, d in first.items():
            x = hashes.get(name_hash(data, k)) if k else None
            if x is not None:
                out.setdefault(k, dict(x, who=d.get("who"), dm=d.get("id")))
    for d in data.get("dms") or []:
        if isinstance(d, dict) and any(isinstance(s, dict) and s.get("stage") == "no" for s in d.get("stages") or []):
            out.setdefault(who_key(d.get("who")), {"who": d.get("who"), "platform": d.get("platform"), "dm": d.get("id")})
    out.pop("", None)
    return out


def no_for(data, who, nos=None):
    """The final-no entry that holds for this name (by its who_key, or by the one-way key of a forgotten person), or None."""
    k = who_key(who)
    if not k:
        return None
    nos = no_people(data) if nos is None else nos
    return nos.get(k) or nos.get(name_hash(data, k))


def after_no(data, d, nos=None):
    """For a conversation whose person said a final no: "open" (they wrote first again; answer what they asked),
    "close" (one closing line may go) or "closed" (nothing more). None when the person never said no. Pass nos (from
    no_people) when asking about many conversations, so the list is built once."""
    if no_for(data, d.get("who"), nos) is None:
        return None
    if d.get("reopened"):
        return "open"
    msgs = [m for m in d.get("messages") or [] if isinstance(m, dict)]
    closed = d.get("closed") if "closed" in d else bool(msgs) and msgs[-1].get("from") == "builder"
    return "closed" if closed or not any(s.get("stage") == "no" for s in d.get("stages") or [] if isinstance(s, dict)) else "close"


ACK = re.compile(r"\b(?:thanks?|thank\s+you|glad|great\s+question|good\s+question|fair|totally|i\s+hear\s+you|makes\s+sense|"
                 r"love\s+that|appreciate\w*|of\s+course|sure|happy\s+to|sorry|understood|so\s+kind|means\s+a\s+lot|absolutely|"
                 r"yes|no\s+(?:problem|worries)|congrat\w*|welcome|that's\s+(?:kind|lovely|great|fair|wonderful))\b", re.I)

STOP = {"this", "that", "with", "your", "what", "from", "have", "they", "them", "when", "will", "just", "more", "about",
        "into", "than", "then", "were", "been", "here", "there", "their", "which", "would", "could", "should", "after", "before"}


def norm(s):
    """The text the rules read: at most CAP characters, hidden characters removed, look-alike letters mapped."""
    if not isinstance(s, str):
        return ""
    return unicodedata.normalize("NFKC", HIDDEN.sub("", s[:CAP * 2])[:CAP]).translate(SAME)


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


def negated(s, at):
    return NEG.search(s[max(0, at - 30):at]) is not None


# --- reading the post ---------------------------------------------------------------------------------------------

def texts(p, roles):
    """[(place, text)] of builder-facing words, by role: caption, hooks, slides, stories, reel, comment, dms, alt."""
    out = []
    if "caption" in roles and isinstance(p.get("caption"), str):
        out += [("caption line {}".format(n), line) for n, line in enumerate(norm(p["caption"]).splitlines(), 1) if line.strip()]
    if "hooks" in roles:
        out += [("hook {}".format(n), norm(h)) for n, h in enumerate(as_list(p.get("hooks")), 1) if isinstance(h, str)]
    for role, key, word in (("slides", "slides", "slide"), ("stories", "stories", "story frame"), ("slides", "images", "image")):
        if role in roles or "alt" in roles:
            for n, item in enumerate(as_list(p.get(key)), 1):
                if isinstance(item, dict):
                    if role in roles:
                        out += [("{} {}".format(word, n), norm(item[k])) for k in ("headline", "text", "body") if isinstance(item.get(k), str)]
                    if "alt" in roles and isinstance(item.get("alt"), str):
                        out.append(("{} {} alt text".format(word, n), norm(item["alt"])))
    if "reel" in roles and isinstance(p.get("reel"), dict):
        r = p["reel"]
        for k, name in (("hook_3s", "Reel hook"), ("cover", "Reel cover")):
            if isinstance(r.get(k), str):
                out.append((name, norm(r[k])))
        for k, name in (("on_screen", "Reel on-screen text"), ("beats", "Reel beat")):
            out += [("{} {}".format(name, n), norm(x)) for n, x in enumerate(as_list(r.get(k)), 1) if isinstance(x, str)]
    if "comment" in roles and isinstance(p.get("first_comment"), str) and p["first_comment"].strip():
        out.append(("first comment", norm(p["first_comment"])))
    if "dms" in roles and isinstance(p.get("keyword"), dict):
        k = p["keyword"]
        for key, name in (("first_dm", "keyword first DM"), ("resource_dm", "keyword resource DM")):
            if isinstance(k.get(key), str):
                out.append((name, norm(k[key])))
        out += [("keyword comment reply {}".format(n), norm(x)) for n, x in enumerate(as_list(k.get("comment_replies")), 1) if isinstance(x, str)]
    return out


def as_list(x):
    """A list field, or nothing; the text rules read the first ITEMS entries."""
    return x[:ITEMS] if isinstance(x, list) else []


def all_strings(x, path=""):
    """Every string in the post with a plain path, skipping file names and fixed codes."""
    if isinstance(x, str):
        yield path, x
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in NOT_TEXT:
                yield from all_strings(v, (path + " " + str(k)).strip())
    elif isinstance(x, list):
        for n, v in enumerate(x[:ITEMS], 1):
            yield from all_strings(v, "{} {}".format(path, n).strip())


def depth(x):
    """How deeply lists and objects nest, counted without recursion."""
    deepest, todo = 0, [(x, 1)]
    while todo:
        v, d = todo.pop()
        if isinstance(v, (dict, list)):
            deepest = max(deepest, d)
            if d > 20:
                return d
            todo += [(w, d + 1) for w in (v.values() if isinstance(v, dict) else v)]
    return deepest


# --- the rules ---------------------------------------------------------------------------------------------------

def promise_in(s):
    """'fix', 'look' (an income figure), 'typical' (a client result said with care) or None for one sentence."""
    s = AGE.sub("age", s)  # an age is not a count: "how do you get hired after 50?"
    reader = READER.search(s) is not None
    helps = HELPS.search(s) is not None  # "I help clients get 3 offers": the clients are promised, not the builder
    mine = ME.search(s) is not None and not reader and not helps
    own_past = mine and past(s)
    if not reader and OWN_INCOME.search(s):
        return "look"  # "I made $120,000 last year": true, but say what is typical
    if NEVER_SHORT.search(s):
        return "fix"  # a promise said with "never": never run out of leads
    if OURS.search(s) and OURS_FIGURE.search(s) and not OURS_PRICE.search(s) and not s.rstrip().endswith("?") \
            and not NEG.search(s[:OURS_FIGURE.search(s).start()]):
        return "fix"  # "our builders save an average of $847": a result figure about the builder's own people
    for m in IMPLIED.finditer(s):  # "or I'll coach you for free", "I promise", "works for everyone, every time"
        if not negated(s, m.start()):
            return "fix"
    for rx in (GUARANTEE, VIRAL, GROW_YOUR):
        for m in rx.finditer(s):
            if not negated(s, m.start()):
                return "fix"
    for rx in (OUT_FUT, FULL, TURN_FAST):  # outcomes that arrive on their own, a full calendar: a promise whoever says it
        for m in rx.finditer(s):
            if not own_past and not negated(s, m.start()):
                return "fix"
    if own_past:  # a count of what happened to the builder: honest, but an income figure wants the typical result
        return "look" if (FIGURES.search(s) or EARN_MONEY.search(s)) else None
    for m in FIGURES.finditer(s):
        if not negated(s, m.start()):
            return "look" if mine else "fix"
    for m in EARN_MONEY.finditer(s):
        if not negated(s, m.start()):
            return "look" if mine else "fix"
    if PRICE.search(s) and not EARN_MONEY.search(s):
        return None  # an honest price, a fee or a discount
    timed = re.search(TIME, s, re.I) is not None
    hedged = HEDGE.search(s) is not None
    question = s.rstrip().endswith("?")
    got = structure(s, reader, mine, helps, hedged, question)
    if got:
        return got
    for m in GAIN_OUT.finditer(s):
        if negated(s, m.start()):
            continue
        counted = NUM.search(m.group(0)) is not None or timed  # a number on the outcome itself, or a time frame
        if question and not (NUM.search(m.group(0)) and timed):
            continue
        if reader and (SURE.search(s) or counted):
            return "fix"
        if not reader and not mine and ((NUM.search(s) and timed) or SURE.search(s)):
            return "typical" if hedged else "fix"  # "my clients get hired within 60 days"; "most of my clients ..." is a LOOK
    for m in NUM_OUT_TIME.finditer(s):
        if not negated(s, m.start()) and not mine:
            return "typical" if hedged and not reader else "fix"
    return None


BODY = (r"(?:pain|painful|aches?|aching|sore(?:ness)?|stiff(?:ness)?|tight(?:ness)?|injur(?:y|ies|ed)|knees?|lower\s+back|"
        r"back\s+(?:pain|aches?|problems?|issues?)|bad\s+backs?|(?:your|my|their)\s+backs?|necks?|shoulders?|hips?|calf|calves|"
        r"hamstrings?|ankles?|feet|foot|heels?|elbows?|wrists?|joints?|muscles?|tendons?|tendinitis|plantar|fasciitis|sciatica|"
        r"arthritis|migraines?|headaches?|posture|spine|body|bod(?:y|ies)|anxiety|depression|insomnia|sleep|sleepless|diabetes|"
        r"blood\s+(?:pressure|sugar)|cancer|disease|illness|symptoms?|inflammation|bloating|ibs|guts?|fatigue|burnout|asthma|"
        r"allerg(?:y|ies)|eczema|acne|cramps?|spasms?|lock(?:s|ed)?\s+up|health|relief|mobility)")
HEALTH_WORD = re.compile(r"\b" + BODY + r"\b", re.I)
# FIX: the high-confidence promise forms, each next to a body, health or pain word in the same sentence.
CURE = re.compile(r"\b(?:cure[sd]?|curing)\b", re.I)
HEALTH_GUARANTEE = re.compile(r"\bguarantee[sd]?\b", re.I)
PAIN_FREE_BY = re.compile(r"\bpain[- ]?free\s+(?:in|within|by|after|inside)\s+(?:just\s+|only\s+|a\s+single\s+|your\s+first\s+|the\s+first\s+)?"
                          r"(?:\d|a\b|an\b|one|two|three|four|five|six|seven|eight|nine|ten|a\s+few|days?|weeks?|session|visit|"
                          r"monday|tuesday|wednesday|thursday|friday|saturday|sunday|tomorrow|tonight|the\s+end)", re.I)
# LOOK: words that are often a promise and often not ("Reverse lunges", "Heal Studio", "I fixed my posture for good").
# A capitalized Heal before a capitalized word is a name; reverse before an exercise is the exercise.
MAYBE = re.compile(r"\b(?:(?!(?-i:Heal\s+[A-Z]))heals?|healed|reverse[sd]?(?!\s+(?:lunges?|planks?|crunch\w*|fly|flies|curls?|grip|"
                   r"nordics?|hypers?|sit[- ]?ups?|push[- ]?ups?|bridges?|table\s*tops?|snow\s*angels?|lat\w*))|"
                   r"fix|fixes|fixing|solved|solves?|resolv\w*|eliminat\w*|reliev\w*|banish\w*|erase[sd]?|"
                   r"say\s+goodbye|goodbye|gets?\s+rid\s+of|end\s+(?:your|the|their)|ends\s+(?:your|the|their)|no\s+more|"
                   r"stop\s+suffering|disappear\w*|vanish\w*|be\s+gone|(?:is|are|will\s+be)\s+gone|restor\w*|brand\s+new|like\s+new|"
                   r"pain[- ]?free|never\b[^.!?\n]{0,60}?\bagain|for\s+good|forever|permanently)\b", re.I)
OWN_PAST = re.compile(r"\b(?:thought|swore|said|i'd)\b", re.I)
HNEG = re.compile(r"\bno\s+(?:more|longer)\b", re.I)


def health_promise(s):
    """"fix" when one sentence makes a high-confidence health promise next to a body, health or pain word: a cure ("cures
    runner's knee"), a guarantee ("No more headaches, guaranteed"), or pain-free by a time ("Pain-free in one session");
    "look" when it has a word that is often a promise (heal, fix, reverse, for good, never ... again, say goodbye to, end your,
    eliminate, relieves, no more) next to one; else None. Questions, denials and the builder's own past story are not read."""
    if s.rstrip().endswith("?") or not HEALTH_WORD.search(s):
        return None

    def denied(at):
        return negated(HNEG.sub(lambda m: "x" * len(m.group(0)), s), at) or MODAL.search(s[max(0, at - 25):at]) is not None

    for rx in (CURE, HEALTH_GUARANTEE, PAIN_FREE_BY):
        if any(not denied(m.start()) for m in rx.finditer(s)):
            return "fix"
    # the builder's own past story: "I fixed my posture for good", "I never thought I'd run again"; "We eliminate headaches" is not
    own_story = ME.search(s) is not None and READER.search(s) is None and (PAST.search(s) or OWN_PAST.search(s)) is not None
    if own_story:
        return None
    return "look" if any(not denied(m.start()) for m in MAYBE.finditer(s)) else None


RETIRED = re.compile(r"^\s*-\s*\*\*Retired lines\*\*[^:\n]*:(.*)$", re.M)
_BF = {}


def phrase_key(s):
    return " ".join(re.findall(r"[a-z0-9]+", norm(s).lower().replace("'", "")))


def business_file_text():
    """The Studio File, from the folder the check runs from or the nearest folder above it ("" when there is none)."""
    here = Path.cwd()
    if str(here) not in _BF:
        _BF[str(here)] = None
        for d in [here] + list(here.parents)[:3]:
            try:
                _BF[str(here)] = (d / "STUDIO_FILE.md").read_text(encoding="utf-8-sig")[:500000]
                break
            except (OSError, UnicodeDecodeError):
                continue
    return _BF[str(here)] or ""


def retired_lines():
    """The builder's retired lines (Studio File §1)."""
    m = RETIRED.search(business_file_text())
    quoted = re.findall(r"[\"\u201c]([^\"\u201d\n]{3,300})[\"\u201d]", m.group(1)) if m else []
    return [k for k in (phrase_key(q) for q in quoted) if len(k) >= 4]


def retired_in(text):
    k = " " + phrase_key(text) + " "
    return any(" " + r + " " in k for r in retired_lines())


HEALTH_FIX = ("Take out the health promise (a cure, a guarantee, or pain-free by a time). Say what you do and what people "
              "often notice, never that it cures or ends a problem.")
HEALTH_LOOK = ("Read this as a promise: is it one? If it says a treatment fixes, heals, reverses or ends a health problem, or that "
               "it is gone for good, reword it to what you do and what people often notice. An exercise name, a business name, "
               "advice or your own story is fine.")
RETIRED_FIX = "This is one of the builder's retired lines (Studio File §1). Leave it out, in any wording."


def net(s):
    """True when a sentence the other promise rules let pass puts a time frame or a figure on what the reader, or the
    builder's clients, builders, students or couples, will get (the structural net: a LOOK, never a FIX)."""
    s = AGE.sub("age", s)
    if s.rstrip().endswith("?"):
        return False  # a question
    if NET_PRICE.search(s) or NET_SCHEDULE.search(s) or NET_MADE.search(s):
        return False  # a price, a schedule, the date of an event, or a deliverable
    reader = READER.search(s) is not None
    if NET_PROCESS.match(s) and not reader and not NET_FIGURE.search(s):
        return False  # the builder's own process, in their first person
    first = re.match(r"\W*([a-z']+)", s.lower())
    order = first is not None and first.group(1) not in NOT_ORDER and not first.group(1).endswith(("s", "ed", "ing", "ly"))
    if not (reader or order or NET_WHO.search(s)):
        return False
    if (past(s) or re.search(r"\bpaid\s+off\b", s, re.I)) and not reader:
        return False  # the builder's own past, or what already happened to a client: the testimonial rule reads that
    cond = re.match(r"\W*if\b[^,]*,", s, re.I)  # "If you are job hunting this winter, ...": the reader's situation, not a result
    return any(not NET_NEG.search(s[max(0, m.start() - 30):m.start()]) and not (cond and m.start() < cond.end())
               for rx in (NET_TIME, NET_FIGURE) for m in rx.finditer(s))


def past(s):
    """True when the sentence tells what already happened ("lost", "landed", "paid"), not adjectives like "booked"."""
    return any(m.group(0).lower() not in NOT_PAST for m in PAST.finditer(s))


def structure(s, reader, mine, helps, hedged, question):
    """The promise by structure: an outcome, plus who gets it or how sure it is. 'fix', 'typical' or None."""
    if mine:
        return None  # the builder's own plans and counts; own income figures are handled before
    third = helps or THIRD.search(s) is not None
    order = ORDER.search(s) is not None
    if past(s) and not reader and not order:
        return None  # what already happened to someone else is a client story: the testimonial rule reads it
    timed = re.search(TIME2, s, re.I) is not None
    sure = any(not negated(s, m.start()) for m in SURE2.finditer(s)) or AND_THEN.search(s) is not None
    away = AWAY.search(s) is not None
    found = [m for rx in (VERB_OUT, OUT_VERB, STATE, COUNT_OUT) for m in rx.finditer(s) if not negated(s, m.start())
             and not (rx is OUT_VERB and FALLING.search(m.group(0)) and GOOD.search(m.group(0)))]
    if away:
        found += list(re.finditer(OUT, s, re.I))  # "your dream client is one post away"
    if reader or third:
        found += [m for m in WILL_OUT.finditer(s) if not negated(s, m.start())
                  and (not NEG.search(m.group("mid")) or NEVER_OK.search(s[m.start():]))]
    for m in found:
        counted = NUM.search(m.group(0)) is not None or away
        if question:
            if counted and timed:
                return "fix"  # "Want 3 new clients by next Friday?"
            continue
        said = counted or timed or sure
        if third and not reader and not order and hedged and not any(not negated(s, x.start()) for x in SURE2.finditer(s)):
            if re.search(OUT_MONEY, m.group(0), re.I) or re.search(MONEY, s, re.I):
                return "fix"  # "builders typically add $3,000": a typical income claim needs proof too
            return "typical" if said else None
        if said:
            return "fix"
        if (reader or order or third) and not MODAL.search(s) and not SOFT.fullmatch(m.group(0).split()[-1]):
            return "fix"  # "the clients come to you", "Lose weight", "Clients who do this get hired"
    return None


def bait_or_keyword(s, facebook=False, near=None, word=None):
    """(bait found, keyword ask found) in one sentence; near is the sentence with its neighbors, read for a deliverable;
    word is the keyword the post sets up, if any."""
    bait = any(rx.search(s) for rx in BAIT)
    keyword = False
    for m in ASK.finditer(s):
        verb = m.group("verb").lower()
        if m.group("num") and verb not in ("comment", "type", "drop"):
            continue  # "write 3 hooks", "send 2 emails": an instruction, not a comment ask
        token = (m.group("token") or m.group("word") or m.group("num")).strip("\"'")
        if token.upper() in NOT_TOKEN:
            continue
        tail = s[m.end():m.end() + 60]
        around = (near or s).replace(m.group(0), " ")
        delivers = DELIVERY.search(around) is not None
        if verb in ("dm", "message", "send"):
            keyword = keyword or delivers  # a word sent by DM for a resource; a plain "DM me" is fine
        elif BAIT_TAIL.match(tail) and (DELIVERY.search(tail) or (word and token.lower() == word.lower())):
            keyword = True  # "Comment GUIDE if you'd like it, and I'll message you": a keyword ask, not a vote
        elif BAIT_TAIL.match(tail):
            bait = True
        elif delivers or facebook:
            keyword = True  # on Facebook any comment-token ask is a keyword ask, and never allowed there
        else:
            bait = True
    return bait, keyword


def check_post(p, name, fix, look):
    """Add (label, text, place) to fix and look. Returns True when the post asks for a comment keyword."""
    seen = set()

    def F(label, text, place):
        if ("FIX", label, place) not in seen:
            seen.add(("FIX", label, place))
            fix.append((label, text, place))

    def L(label, text, place):
        if ("LOOK", label, place) not in seen:
            seen.add(("LOOK", label, place))
            look.append((label, text, place))

    plat, fmt = p.get("platform"), p.get("format")
    ig = plat == "instagram"
    if plat not in PLATFORMS:
        F("post", "Say which platform this post is for: instagram or facebook.", "platform")
    if p.get("kind") not in KINDS:
        F("post", "Say what kind of post this is: value or offer.", "kind")
    if fmt not in FORMATS:
        F("post", "Say the format: carousel, card, reel, story or text.", "format")
    if not real_date(p.get("date")):
        F("post", "Give a real posting date as year-month-day, like 2026-12-08.", "date")
    cap = p.get("caption")
    if not isinstance(cap, str) or (not cap.strip() and fmt != "story"):
        F("post", "Write the caption. Its first line restates the chosen hook.", "caption")
        cap = cap if isinstance(cap, str) else ""
    if ig and fmt == "text":
        F("post", "Instagram needs an image, slides or a Reel. Make this a card or a carousel, or post it on Facebook.", "format")

    # hashtags and length
    tags = hashtags(cap)
    if len(tags) > TAG_CAP.get(plat, 5):
        F("hashtags", "Keep at most {} specific hashtags at the end of the caption{}; this one has {}.".format(
            TAG_CAP.get(plat, 5), " (on Facebook, 3 or none)" if plat == "facebook" else "", len(tags)), "caption")
    if len(cap) > 2200:
        F("caption-length", "Cut the caption to 2,200 characters or fewer; it is {:,}.".format(len(cap)), "caption")

    # bait and comment-keyword asks
    asked = None
    k = p.get("keyword")
    word = str(k.get("word") or "") if isinstance(k, dict) else ""
    for place, t in texts(p, ("caption", "hooks", "slides", "stories", "reel", "comment")):
        sents = sentences(t)
        for i, s in enumerate(sents):
            bait, keyword = bait_or_keyword(s, plat == "facebook", " ".join(sents[max(0, i - 1):i + 2]), word)
            if bait:
                F("bait", BAIT_FIX, place)
            if keyword and asked is None:
                asked = place
    for place, t in texts(p, ("dms", "alt")):  # private messages and alt text: bait wording only
        if any(rx.search(s) for s in sentences(t) for rx in BAIT):
            F("bait", BAIT_FIX, place)
    if asked and not ig:
        F("keyword", "Take out the comment-keyword ask: it is never used on Facebook. Offer the resource with a link in the first comment, "
          "or invite a message.", asked)
    elif k and not ig:
        F("keyword", "Remove the keyword setup: comment-keyword offers are for Instagram only.", "keyword")
    elif asked and not isinstance(k, dict):
        F("keyword", "Fill in the keyword part of the post (the word, the real resource, the first DM, the resource DM), "
          "or take the comment ask out.", asked)
    if ig and isinstance(k, dict):
        check_keyword(k, cap, asked, F, L)

    # links: on Facebook the caption may say "link in the first comment" when the first comment holds it; nothing else
    link_there = URL.search(norm(p.get("first_comment"))) is not None
    for place, t in texts(p, ("caption", "hooks", "slides", "reel")):
        for s in sentences(t):
            said = LINK_WHERE.search(s) or LINK_ACT.search(s)
            if said and ig:
                F("link-promise", "Instagram captions and images are not clickable. Say \"link in bio\" or offer to send it by DM.", place)
            elif not ig and FIRST_COMMENT.search(s):
                if not link_there:
                    F("link-promise", "Put the web address in the first comment (first_comment), or take out \"link in the comments\".", place)
            elif said:
                F("link-promise", "Say \"link in the first comment\" instead of \"link below\" or \"click the link\", "
                  "with the web address in the first comment (first_comment).", place)
        if URL.search(t) and place.startswith("caption"):
            if ig:
                F("link-promise", "Take the web address out of the caption; it is not clickable on Instagram. Say \"link in bio\".", place)
            else:
                L("link-promise", "Facebook posts with the link in the first comment read as less salesy; consider moving it there.", place)

    # promises
    for place, t in texts(p, ("caption", "hooks", "slides", "stories", "reel", "comment", "dms", "alt")):
        for s in sentences(t):
            got = promise_in(s)
            if got == "fix":
                F("promise", "Take out the promise of followers, clients, interviews, income or results, and any time frame for them. "
                  "Say what you do, or what really happened to you.", place)
            elif got == "look":
                L("promise", "An income figure, even a true one, needs the typical result beside it, or leave it out.", place)
            elif got == "typical":
                L("promise", "A client result with a time frame: say what is typical and that results vary, or leave it out.", place)
            elif net(s):
                L("promise", NET_LOOK, place)
            hp = health_promise(s)
            if hp == "fix":
                F("health", HEALTH_FIX, place)
            elif hp:
                L("health", HEALTH_LOOK, place)
        if retired_in(t):
            F("retired", RETIRED_FIX, place)

    # testimonials
    allowed = any(isinstance(x, dict) and "social" in scopes(x) and x.get("story") for x in as_list(p.get("proof")))
    for x in as_list(p.get("proof")):
        if isinstance(x, dict) and "social" not in scopes(x):
            F("testimonial", "This Proof Engine story ({}) has no social permission. Ask the client, or use another story.".format(
                x.get("story") or "no id"), "proof")
    for place, t in texts(p, ("caption", "hooks", "slides", "stories", "reel", "comment", "dms", "alt")):
        if MADE_UP.search(t):
            F("testimonial", "This reads as a made-up or placeholder testimonial. Use only a real client's own words, with permission, "
              "or take it out.", place)
        elif (STORY.search(t) or OTHERS.search(t) or QUOTED_NAME.search(t) or STARS.search(t)) and not allowed:
            F("testimonial", "This is a client story, a review or someone's words. Use it only with a Proof Engine story that has social "
              "permission (list its id under proof with scope social), or take it out.", place)

    # alt text
    for key, word in (("slides", "slide"), ("stories", "story frame"), ("images", "image")):
        for n, item in enumerate(as_list(p.get(key)), 1):
            alt = item.get("alt") if isinstance(item, dict) else None
            if not isinstance(alt, str) or len(alt.strip()) < 15:
                F("alt-text", "Write alt text of at least 15 characters that says what the image shows and repeats its words.",
                  "{} {}".format(word, n))
            elif ALT_LABEL.match(alt.strip()) or ALT_DESIGN.search(alt):
                L("alt-text", "Start the alt text with the words on the image (for a photo, with what it shows). Leave out labels like "
                  "\"Slide 2:\" (Instagram says which slide it is); for a made card, leave out colors, typefaces or layout, which can be wrong.", "{} {}".format(word, n))

    check_reel(p, F, L)

    # dashes, anywhere builder-facing
    for place, t in all_strings(p):
        if DASH.search(norm(t)):
            F("dashes", "Replace the long dash with a comma, a period or the word \"to\".", place)

    # AI images
    ai_any = bool(p.get("ai_image")) or any(isinstance(i, dict) and i.get("ai") for key in ("slides", "stories", "images")
                                             for i in as_list(p.get(key)))
    if ai_any and p.get("ai_label") is not True:
        F("ai-label", "This post uses a realistic AI-made image. Turn on Instagram's AI label when posting, and set ai_label to true.", "ai_label")

    # originality
    based = p.get("based_on")
    if not isinstance(based, str) or len(based.strip()) < 5:
        F("original", "Say what the post is built from: your own story, photo, opinion or a permitted client win.", "based_on")
    elif REPOST.search(norm(based)) or BORROWED.search(norm(based)):
        F("original", "Build this from your own story, photo or opinion, not someone else's post.", "based_on")
    for place, t in texts(p, ("caption", "hooks", "slides", "stories", "reel")):
        if REPOST.search(REPOST_ASK.sub(" ", t)) or QUOTE_CARD.search(t):
            F("original", "This reads as a repost, a credit to someone else, or a quote card. Make it from your own words and photos.", place)

    # hooks and the shareability line
    hooks = as_list(p.get("hooks"))
    good = [h.strip() for h in hooks if isinstance(h, str) and h.strip()]
    if fmt != "story":
        if len(good) != 3 or len({h.lower() for h in good}) != 3:
            F("hooks", "Write three different hooks (a question, a plain bold claim, a story start) and choose one.", "hooks")
        ch = p.get("hook_chosen")
        if not isinstance(ch, int) or isinstance(ch, bool) or not 0 <= ch < len(hooks):
            F("hooks", "Mark which hook was chosen: hook_chosen is 0, 1 or 2.", "hook_chosen")
        elif good and isinstance(hooks[ch], str) and cap.strip():
            first = cap.strip().splitlines()[0]
            if not words(first) & words(hooks[ch]):
                L("hooks", "The caption's first line does not echo the chosen hook. Restate it there with the topic's key words.", "caption line 1")
    share = norm(p.get("share_check")).strip()
    if len(share) < 10 or re.sub(r"\W+", " ", share.lower()).strip() == "who would they send this to and why":
        F("share", "Fill in the shareability line: who would they send this to, and why.", "share_check")

    if fmt == "carousel":
        n = len(p["slides"]) if isinstance(p.get("slides"), list) else 0
        if n < 3 or n > 20:
            F("slides", "A carousel needs 3 to 20 slides; this one has {}. Aim for 6 to 10.".format(n), "slides")
        elif n < 6:
            L("slides", "{} slides. Six to ten usually reads best, and slide 2 must stand on its own.".format(n), "slides")
        elif n > 10:
            L("slides", "{} slides. Schedulers that publish through Meta's API are reported to stop at 10.".format(n), "slides")
    elif fmt in ("card",) and not as_list(p.get("images")):
        F("post", "A card needs its image, with alt text, under images.", "images")
    elif fmt == "story" and not as_list(p.get("stories")):
        F("post", "A story post needs its frames, with alt text, under stories.", "stories")

    # the awareness stage (optional): a post for unaware readers does not lead with a hard offer
    stage = p.get("stage")
    if stage is not None and stage not in STAGES:
        L("stage", "Set stage to unaware, problem-aware, solution-aware, product-aware or most-aware, or leave it out.", "stage")
    elif stage == "unaware" and (p.get("kind") == "offer" or asked or isinstance(k, dict)):
        L("stage", "This post is for readers who do not see the problem yet, but it {}. Lead with their situation and a soft "
          "next step (save, send), or aim it at a warmer stage.".format("is an offer post" if p.get("kind") == "offer"
                                                                         else "asks for a comment keyword"), "stage")
    return bool(asked) or isinstance(k, dict)


def hashtags(cap):
    """The caption's hashtags: "#a#b" counts as two, a fullwidth sign as a hash sign, "#1" as none."""
    return [t for run in re.findall(r"(?<![\w&/#])#[\w#]+", norm(cap)) for t in run.split("#") if re.search(r"[^\W\d_]", t)]


# Alt text that starts with a label, or describes the design instead of the words (UX-14, UX-13).
ALT_LABEL = re.compile(r"(?:slide|story\s+frame|frame|image|card|picture|reel\s+cover|cover)\s*\d*\s*:", re.I)
ALT_DESIGN = re.compile(r"\b(?:serif|sans|typeface|font|bold\s+type|background|layout|cream|teal|beige|navy|ivory)\b", re.I)
# A public comment reply that says the resource is already sent, while the first DM asks a question first (UX-16).
SENT_ALREADY = re.compile(r"\bon\s+(?:its|it's)\s+way\b|\bsent\s+(?:it|you\s+(?:it|the\s+\w+))\b|\bhere\s+it\s+is\b|"
                          r"\b(?:it's|it\s+is)\s+in\s+your\s+(?:inbox|dms?)\b|\bin\s+your\s+inbox\s+now\b|\bsending\s+it\s+(?:over|now|your\s+way)\b|"
                          r"\bcoming\s+your\s+way\b|\blink\s+is\s+in\s+your\s+(?:inbox|dms?)\b|\bcheck\s+your\s+inbox\b[^.!?]{0,20}\bthere\b", re.I)
STICKERS = (("link", re.compile(r"\blink\s+sticker\b|\b(?:tap|click|press|hit|use)\s+(?:on\s+)?(?:the|this|my)\s+link\b|"
                                r"\bswipe\s+up\b", re.I)),
            ("question", re.compile(r"\bquestions?\s+sticker\b|\b(?:ask\s+me|send\s+me)\s+(?:a|your|any)\s+questions?\b|"
                                    r"\bask\s+me\s+anything\b|\btype\s+your\s+(?:question|answer)\b", re.I)),
            ("poll", re.compile(r"\bpoll\s+sticker\b|\b(?:tap|pick|choose)\s+(?:an?|your|one)\s+(?:answer|option)\b|\bvote\s+below\b",
                                re.I)))
AUTO_DM = "Quick automatic message: "


def stickers(item):
    """The stickers a story frame asks for ("link", "question", "poll"), read from its words and alt text."""
    words = " ".join(str(item.get(k)) for k in ("alt", "headline", "title", "body", "kicker", "text") if isinstance(item, dict)
                     and isinstance(item.get(k), str))
    return [name for name, rx in STICKERS if rx.search(words)]


def auto_first_dm(text):
    """The first DM as GoHighLevel's workflow sends it: it says it is an automated message (Meta's recommendation)."""
    t = str(text or "").strip()
    return t if re.search(r"\bautomat(?:ic|ed)\b", t, re.I) else AUTO_DM + t


def check_keyword(k, cap, asked, F, L):
    resource = norm(str(k.get("resource") or ""))
    named = [w for w in re.findall(r"[a-z0-9]+", resource.lower())
             if w not in {"my", "the", "a", "an", "free", "more", "info", "information", "details", "link", "stuff", "something",
                          "resource", "freebie", "it", "this", "that", "our", "your", "gift", "bonus", "thing", "here", "to", "of"}]
    if len(named) < 2:
        F("keyword", "Name the real resource the keyword sends, in words a person would recognize, like \"my 5-day career change guide\".",
          "keyword resource")
    if k.get("from") not in ("lead-capture", "builder"):
        F("keyword", "Say where the resource comes from: lead-capture (your opt-in) or builder (one you already have).", "keyword from")
    word = str(k.get("word") or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9]{2,20}", word):
        F("keyword", "Choose one short keyword, letters only, like GUIDE.", "keyword word")
    elif word.lower() not in cap.lower():
        L("keyword", "The keyword {} is not in the caption. Matching is literal, so use the exact word.".format(word), "keyword word")
    if not asked:
        L("keyword", "The keyword is set up but the caption never asks for it.", "caption")
    first = norm(str(k.get("first_dm") or ""))
    button = re.search(r"\b(?:tap|press|click|choose|pick|reply|hit)\b[^.!?]{0,30}?(?:\"[^\"]+\"|'[^']+'|\b[A-Z]{2,}\b|\byes\b)", first, re.I)
    if "?" not in first and not button and not as_list(k.get("buttons")):
        F("keyword", "Make the first DM a question or a button (\"Want the guide? Tap Yes\"). The resource goes out after they reply.",
          "keyword first DM")
    if URL.search(first):
        F("keyword", "Take the link out of the first DM. Send the resource only after the person replies.", "keyword first DM")
    if not str(k.get("resource_dm") or "").strip():
        F("keyword", "Write the message that sends the resource once the person replies.", "keyword resource DM")
    if k.get("send_after_reply") is False:
        F("keyword", "Send the resource only after the person replies; one private reply per comment, then wait.", "keyword send_after_reply")
    for n, x in enumerate(as_list(k.get("comment_replies")), 1):
        if isinstance(x, str) and SENT_ALREADY.search(norm(x)):
            F("keyword", "This public reply says the resource is already on its way, but the first DM asks a question first. "
              "Say something like \"Sent you a quick question by DM. Check Message Requests if you do not follow me.\"",
              "keyword comment reply {}".format(n))
    replies = {norm(x).strip().lower() for x in as_list(k.get("comment_replies")) if isinstance(x, str) and x.strip()}
    if len(replies) < 2:
        L("keyword", "Write a few different public comment replies so the answers do not all read the same.", "keyword comment replies")


def check_reel(p, F, L):
    r = p.get("reel")
    if p.get("format") != "reel" and not r:
        return
    if not isinstance(r, dict):
        F("reel-length", "Write the Reel brief: length in seconds, the first 3 second hook, beats, on-screen text, cover, handoff.", "reel")
        return
    sec = r.get("seconds")
    if not isinstance(sec, (int, float)) or isinstance(sec, bool) or (isinstance(sec, float) and not math.isfinite(sec)) or sec <= 0:
        F("reel-length", "Give the Reel's planned length in seconds as a plain number (aim for 30 to 90).", "reel seconds")
    elif sec > 180:
        F("reel-length", "Cut the Reel to 3 minutes or less; it is {} seconds. Aim for 30 to 90.".format(int(min(sec, 99999))), "reel seconds")
    elif not 30 <= sec <= 90:
        L("reel-length", "{} seconds. Thirty to ninety usually holds people best.".format(int(sec)), "reel seconds")
    if not str(r.get("hook_3s") or "").strip():
        F("reel-length", "Write the on-screen hook for the first 3 seconds.", "reel hook_3s")
    if not [x for x in as_list(r.get("on_screen")) if isinstance(x, str) and x.strip()]:
        F("reel-length", "Write the on-screen text, so the Reel works with the sound off.", "reel on_screen")
    if r.get("handoff") != "Video Director":
        F("reel-length", "Hand filming and editing to Video Director (handoff: Video Director).", "reel handoff")
    if r.get("avatar"):
        L("reel-length", "Real people by default. Use an avatar only if the builder chose it.", "reel avatar")


def check_group(g, fix, look):
    """A Facebook group answer: helpful in the group itself, no link drop, no pitch, no client community on Facebook."""
    for key, what in (("group", "the group's name"), ("question", "the question you are answering"), ("answer", "your answer")):
        if not isinstance(g.get(key), str) or not g[key].strip():
            fix.append(("group", "Write {} under \"{}\".".format(what, key), key))
    answer = norm(g.get("answer"))
    for n, s in enumerate(sentences(answer), 1):
        place = "answer sentence {}".format(n)
        got = group_link(s)
        if got and got[0] == "fix":
            fix.append(("group-link", got[1] + " Help in the group itself; anyone who wants more can find you from your profile.", place))
        elif got:
            look.append(("group-link", got[1], place))
        for m in GROUP_COMMUNITY.finditer(s):
            if not negated(s, m.start()):
                fix.append(("group-community", "Never suggest moving clients or a client community into a Facebook group, "
                            "or inviting people into yours. Keep the answer about their question.", place))
                break
        got = promise_in(s)
        if got == "fix":
            fix.append(("promise", "Take out the promise of a result or its time frame. Say what you would do, or what happened to you.", place))
        elif got or net(s):
            look.append(("promise", NET_LOOK, place))
        hp = health_promise(s)
        if hp == "fix":
            fix.append(("health", HEALTH_FIX, place))
        elif hp:
            look.append(("health", HEALTH_LOOK, place))
    if retired_in(answer):
        fix.append(("retired", RETIRED_FIX, "answer"))
    if DASH.search(answer):  # only the builder's answer: the group's name and the question are someone else's words
        fix.append(("dashes", "Replace the long dash with a comma, a period or the word \"to\".", "answer"))
    if len(answer.strip()) < 40 and isinstance(g.get("answer"), str) and g["answer"].strip():
        look.append(("group", "A short answer. A useful one usually says what you would do and why, in a few sentences.", "answer"))


def reply_pitch(t, sit, theirs, ex, reopened=False):
    """What in the reply comes too early: read by structure, sentence by sentence, with the group check's detectors.
    Each part is allowed when the situation or their own words asked for it, or after two real exchanges (never after
    'not right now')."""
    if reopened:  # they said no before and wrote first again: only what their own words asked for
        sit = "reopened"
    if ex >= 2 and sit not in ("not-now", "hostile", "reopened"):
        return []
    allowed = {"the link": sit in ("ready", "info") or ASKED_LINK.search(theirs) or (sit == "reopened" and ASKED_CALL.search(theirs)),
               "the price": sit in ("price", "ready") or ASKED_PRICE.search(theirs),
               "the invitation to call, book or message you": sit == "ready" or ASKED_CALL.search(theirs),
               "the mention of your own offer": sit in ("price", "how", "info", "ready") or ASKED_OFFER.search(theirs)
               or (sit == "reopened" and ASKED_PRICE.search(theirs)),
               "the promise to message them later": sit in ("ready", "info")}
    found = []
    for s in sentences(t):
        bio = LINK_BIO.search(s)
        # "We meet on Zoom" describes how it works; the invitation is "hop on a Zoom with me".
        rest = re.sub(r"\b(?:on|over|by|via)\s+(?:a\s+)?(?:quick\s+|short\s+)?(?:zoom|phone|video)\b", " ", LINK_BIO.sub(" ", s), flags=re.I)
        hits = {"the link": bool(URL.search(s) or WEB.search(s) or bio),
                "the price": bool(REPLY_PRICE.search(s) or PRICE_ANY.search(s) or re.search(r"\b(?:promo|coupon|discount)\s+code\b", s, re.I)),
                "the invitation to call, book or message you": bool(REPLY_BOOK.search(rest) or CONTACT.search(rest) or INVITE.search(rest)
                                                                   or COMMENT_ASK.search(rest)
                                                                   or any(bait_or_keyword(rest, True))),
                "the mention of your own offer": bool(OWN_OFFER.search(s)),
                "the promise to message them later": bool(LATER.search(s))}
        found += [k for k, v in hits.items() if v and (sit in ("not-now", "hostile") or not allowed[k]) and k not in found]
    return found


def check_reply(r, fix, look, final_no=False, reopened=False):
    """One DM or comment reply: one question at a time, no pitch before it is earned, a final no respected, no pressure,
    no promise, no client story without permission, no long dashes. final_no: the log holds a final no for this person,
    so only a closing line may go, whatever the situation says."""
    sit, said, text, ex = r.get("situation"), r.get("their_words"), r.get("text"), r.get("exchanges", 0)
    if sit not in SITUATIONS:
        fix.append(("reply", "Say which situation this is: " + ", ".join(SITUATIONS) + ".", "situation"))
    if not isinstance(said, str) or not said.strip():
        fix.append(("reply", "Paste what they said under \"their_words\".", "their_words"))
    if not isinstance(text, str) or not text.strip():
        fix.append(("reply", "Write the reply under \"text\".", "text"))
        return
    if not isinstance(ex, int) or isinstance(ex, bool) or ex < 0:
        fix.append(("reply", "Give exchanges as a whole number: how many back-and-forths came before this reply (0 for a first reply).", "exchanges"))
        ex = 0
    t, theirs = norm(text), norm(said)
    sents = sentences(t)
    asks = len(re.findall(r"[?？]+", t))
    said_no = sit in SITUATIONS and sit != "no" and "?" not in theirs and (
        NO_STRONG.search(theirs) or (sit != "not-now" and NO_SOFT.search(theirs)))
    if sit == "no" or final_no or said_no:
        if not close_line(t):
            why = ("Their words read as a final no (\"{}\"), so treat it as one. ".format(theirs.strip()[:60]) if said_no and sit != "no"
                   else "They said a final no. ")
            fix.append(("reply-final-no", why + "Send only one of the three closing lines, with their first name if you like: " +
                        " / ".join("\"{}\"".format(x) for x in close_lines()) + " (social_log.py dm close-lines). Nothing else goes to them.",
                        "text"))
    else:
        if asks > 1:
            fix.append(("reply-questions", "Ask one question at a time; this reply asks {}. Keep the one that moves the "
                        "conversation and save the rest.".format(asks), "text"))
        elif sit in ("price", "how", "info") and not asks:
            fix.append(("reply-questions", "End on one question about them, so the conversation keeps going.", "text"))
        elif sit in ("price", "how", "info") and sents and not sents[-1].rstrip().endswith(("?", "？")):
            look.append(("reply-questions", "End on the question, so it is the last thing they read.", "text"))
        early = reply_pitch(t, sit, theirs, ex, reopened)
        if sit == "hostile":
            look.append(("reply-hostile", "A hostile message needs no reply. If the builder answers, one calm sentence, nothing to sell "
                         "and no argument; they can also hide, restrict, block or report it in the app.", "text"))
        if ARGUE.search(t):
            look.append(("reply-hostile", "This reads as an argument or an insult. Send nothing, or one calm sentence that does not "
                         "answer back; an angry reply in public is read by everyone.", "text"))
        if early and sit in ("not-now", "hostile"):
            fix.append(("reply-pitch", "{} Take out {}: thank them and leave it there.".format(
                "They said not right now." if sit == "not-now" else "This is a hostile message.", " and ".join(early)), "text"))
        elif early and reopened:
            fix.append(("reply-pitch", "They said no before and wrote first again: answer only what they asked. Take out {}.".format(
                " and ".join(early)), "text"))
        elif early:
            fix.append(("reply-pitch", "Take out {}: it comes after two real exchanges, or when they ask for it. "
                        "Ask one question about them first.".format(" and ".join(early)), "text"))
    if PRESSURE.search(t):
        fix.append(("reply-pressure", "Take out the pressure (only today, last chance, spots left). Give them room to decide.", "text"))
    for n, s in enumerate(sents, 1):
        got = promise_in(s)
        if got == "fix":
            fix.append(("promise", "Take out the promise of a result or its time frame. Say what you do, or what really happened to you.",
                        "sentence {}".format(n)))
        elif REPLY_RESULT.search(s) and REPLY_CLOCK.search(s) and not NET_NEG.search(s):
            fix.append(("promise", "Take out the result on a time frame (\"hired by week four\", \"earn it back in your first week\"). "
                        "Say what you do, not what they will get by when.", "sentence {}".format(n)))
        elif got or net(s):
            look.append(("promise", NET_LOOK, "sentence {}".format(n)))
        hp = health_promise(s)
        if hp == "fix":
            fix.append(("health", HEALTH_FIX, "sentence {}".format(n)))
        elif hp:
            look.append(("health", HEALTH_LOOK, "sentence {}".format(n)))
    if retired_in(t):
        fix.append(("retired", RETIRED_FIX, "text"))
    allowed = any(isinstance(x, dict) and "social" in scopes(x) and x.get("story") for x in as_list(r.get("proof")))
    if MADE_UP.search(t):
        fix.append(("testimonial", "This reads as a made-up or placeholder testimonial. Use only a real client's own words, with permission.", "text"))
    elif (STORY.search(t) or OTHERS.search(t) or QUOTED_NAME.search(t) or STARS.search(t)) and not allowed:
        fix.append(("testimonial", "This is a client story or someone's words. Use it only with a Proof Engine story that has social "
                    "permission (list its id under proof with scope social), or take it out.", "text"))
    for place, x in all_strings(r):
        if DASH.search(norm(x)) and place != "their_words":
            fix.append(("dashes", "Replace the long dash with a comma, a period or the word \"to\".", place))
    head = sents[0] + (" " + sents[1] if len(sents) > 1 and len(sents[0].split()) <= 5 else "") if sents else ""  # "Hi Sam!" then the answer
    if sit in SITUATIONS and sents and not ACK.search(head) and not (words(head) & words(theirs)):
        look.append(("reply-ack", "Start by answering what they said, in their words, before anything else.", "sentence 1"))


def real_date(d):
    """True for a real calendar date written year-month-day ("2026-13-45" is not one)."""
    try:
        return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)) and datetime.date(*map(int, d.split("-"))) is not None
    except (TypeError, ValueError):
        return False


def scopes(proof):
    """A proof story's scope as a list; a single string such as "social" counts as one scope."""
    x = proof.get("scope")
    return [x] if isinstance(x, str) else as_list(x)


def words(s):
    return {w for w in re.findall(r"[a-z]{4,}", norm(s).lower()) if w not in STOP}


# --- the log, the week -------------------------------------------------------------------------------------------

def read_log(path):
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    posts = data.get("posts") if isinstance(data, dict) else data
    return [dict(x, id=str(x.get("id", ""))) for x in (posts if isinstance(posts, list) else []) if isinstance(x, dict)]


def across(entries, fix, look):
    """The one-in-four keyword rule and the offer rotation over posts in date order. entries: dicts with
    id, date, platform, kind, keyword, and place (set only for posts being checked now).
    One in four is a rolling window: in any four Instagram posts in a row, planned or logged, at most one keyword ask.
    Two keyword posts share such a window when they are fewer than four places apart, before or after."""
    entries = sorted(entries, key=lambda e: (str(e.get("date", "")), str(e.get("id", ""))))
    ig = [e for e in entries if e.get("platform") == "instagram"]
    for i, e in enumerate(ig):
        if e.get("place") and e.get("keyword"):
            near = [w for w in ig[max(0, i - 3):i + 4] if w is not e and w.get("keyword")]
            if near:
                fix.append(("keyword", "Only one in any four Instagram posts in a row may ask for a comment keyword; {} is within "
                            "three posts of this one. Make this one a plain value post.".format(near[0].get("id") or "another"), e["place"]))
    for i, e in enumerate(entries):
        if e.get("place") and e.get("kind") == "offer":
            window = entries[max(0, i - 9):i + 1]
            n = sum(1 for w in window if w.get("kind") == "offer")
            if n > 1:
                look.append(("rotation", "{} of the last {} posts are offers; about one in ten keeps people listening. "
                             "Fine if the builder chose more.".format(n, len(window)), e["place"]))


# --- output ------------------------------------------------------------------------------------------------------

def line(item):
    label, text, place = item
    return "{}: {} [{}]".format(label, text, place)


def report(head, fix, look, nxt):
    print(head)
    for item in fix[:SHOWN]:
        print("FIX: " + line(item))
    if len(fix) > SHOWN:
        print("      and {} more to fix, shown once these are done.".format(len(fix) - SHOWN))
    room = max(0, SHOWN - len(fix))
    for item in look[:room]:
        print("LOOK: " + line(item))
    if len(look) > room:
        print("      and {} more to look at.".format(len(look) - room))
    if not business_file_text():
        print("Note: no STUDIO_FILE.md in this folder or the folders above it, so the builder's retired lines "
              "were not checked. Run the check from the AI Momentum Studio folder.")
    print("\n{} to fix, {} to look at.".format(len(fix), len(look)))
    print("NEXT: " + nxt)
    return 1 if fix else 0


def fingerprint(post, social):
    """A short fingerprint of everything the builder approved in a post: its words (the whole post file) and the bytes of
    every image it names (slides, images, story frames), read from the social folder. A change to any of them changes it."""
    import hashlib
    h = hashlib.sha256(json.dumps(post, sort_keys=True, ensure_ascii=False).encode("utf-8"))
    for key in ("slides", "images", "stories"):
        for it in post.get(key) or [] if isinstance(post.get(key), list) else []:
            img = it.get("image") if isinstance(it, dict) else None
            if isinstance(img, str):
                try:
                    h.update(b"\0" + (Path(social) / img).read_bytes())
                except OSError:
                    h.update(b"\0missing " + img.encode("utf-8"))
    return h.hexdigest()[:16]


def load(path):
    """(post, None) or (None, the problem)."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return None, "missing"
    except (ValueError, UnicodeDecodeError) as e:
        return None, "post: the file is not readable JSON ({}). Fix it and run the check again.".format(str(e).split(":")[0])
    except RecursionError:
        return None, "post: the file nests too deeply to be a post. Write it as one {...} with the post's fields."
    except OSError:
        return None, "unreadable"
    if not isinstance(data, dict):
        return None, "post: the file should hold one post, written as {...}."
    if depth(data) > 20:
        return None, "post: the file nests too deeply to be a post. Write it as one {...} with the post's fields."
    return data, None


REPLY_NEXT = "Run: python3 social_check.py reply social/replies/<date>-<id>.json --log social/log.json"


def no_pictures(p):
    """True when a post lists slides, images or story frames and none of them names a picture file (they are made by hand)."""
    items = [x for key in ("slides", "images", "stories") for x in as_list(p.get(key)) if isinstance(x, dict)] if isinstance(p, dict) else []
    return bool(items) and not any(isinstance(x.get("image"), str) and x["image"].strip() for x in items)


def usage(msg, nxt="Run: python3 social_check.py post social/posts/<date>-ig.json (or: week FILE..., or: rules)"):
    print(msg)
    print("NEXT: " + nxt)
    return 2


def summary(p):
    return "{} {} {}, {}".format(str(p.get("platform", "?")).capitalize(), p.get("kind", "?"), p.get("format", "?"), p.get("date", "no date"))


def reply_log(path, r, fix):
    """With --log: find the person the reply is for ("dm": "D3", or "who"), and return what the log allows:
    None (no final no), "close", "closed" or "open"; plus the conversation, if found."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return "missing", None
    except (ValueError, UnicodeDecodeError, RecursionError, OSError):
        return "unreadable", None
    if not isinstance(data, dict) or not isinstance(data.get("dms", []), list):
        return "unreadable", None
    dms = [d for d in data.get("dms", []) if isinstance(d, dict) and isinstance(d.get("who"), str)]
    did, who = r.get("dm"), r.get("who")
    d = next((x for x in dms if isinstance(did, str) and str(x.get("id", "")).lower() == did.strip().lower()), None)
    if d is None and isinstance(who, str) and who_key(who):
        mine = [x for x in dms if who_key(x["who"]) == who_key(who)]
        d = next((x for x in reversed(mine) if x.get("reopened")), mine[-1] if mine else None)
        if d is None:
            return ("closed" if no_for(data, who) else None), None
    if d is None:
        fix.append(("reply", "With --log, name who the reply is for: \"dm\": \"D3\" (the id social_log.py printed) or \"who\": "
                    "their first name or handle.", "dm"))
        return None, None
    return after_no(data, d), d


def replies_since_reopen(d):
    """How many replies the builder has logged since the person wrote first again (the exchanges that count after a reopen)."""
    at = d.get("reopened_at") if isinstance(d.get("reopened_at"), int) and not isinstance(d.get("reopened_at"), bool) else 0
    msgs = d.get("messages") if isinstance(d.get("messages"), list) else []
    return sum(1 for m in msgs[at:] if isinstance(m, dict) and m.get("from") == "builder")


def main_reply(args):
    log = None
    if "--log" in args:
        i = args.index("--log")
        if i + 1 >= len(args):
            return usage("--log needs the log file, usually social/log.json.", REPLY_NEXT)
        log, args = args[i + 1], args[:i] + args[i + 2:]
    if len(args) != 1:
        return usage("Give one reply file to check.", REPLY_NEXT)
    r, problem = load(args[0])
    if problem == "missing":
        return usage("No such file: {}".format(args[0]), REPLY_NEXT)
    if problem == "unreadable":
        return usage("Cannot read {}: it is a folder or cannot be opened. Give the reply's .json file.".format(args[0]), REPLY_NEXT)
    fix, look = [], []
    state = d = None
    if problem:
        fix.append(("reply", "The file is not a readable reply. Write it as one {\"situation\": ..., \"their_words\": ..., "
                    "\"text\": ..., \"exchanges\": 0}.", Path(args[0]).name))
    else:
        if log:
            state, d = reply_log(log, r, fix)
            if state in ("missing", "unreadable"):
                return usage("The log {} {}. Check the path (usually social/log.json), or leave out --log.".format(
                    log, "was not found" if state == "missing" else "cannot be read as a Social Engine log"), REPLY_NEXT)
        who = (d or {}).get("who") or r.get("who") or "This person"
        if state == "closed":
            fix.append(("reply-final-no", "{} said a final no and the closing line is logged. Nothing more goes to them, on any "
                        "platform, unless they write first; then record their words: social_log.py dm said {} --said-file FILE "
                        "--situation S.".format(who, (d or {}).get("id", "ID")), "log"))
        elif state == "open":
            since = replies_since_reopen(d)
            r = dict(r, exchanges=min(r.get("exchanges", 0), since) if isinstance(r.get("exchanges", 0), int) else r.get("exchanges"))
            check_reply(r, fix, look, reopened=True)
        else:
            check_reply(r, fix, look, final_no=state == "close")
    final = not problem and (r.get("situation") == "no" or state in ("close", "closed"))
    send = ("Show the builder the reply, labeled draft, edit before sending. They send it by hand within 24 hours of the message"
            + (", then log it: social_log.py dm reply ID --text-file FILE (and dm stage ID no if it is not logged yet). Nothing more goes to them."
               if final else ", then log it: social_log.py dm reply ID --text-file FILE"))
    if fix:
        nxt = "Fix the first line above ({}), then run: python3 social_check.py reply {}{}".format(fix[0][0], args[0], " --log " + log if log else "")
    elif look:
        nxt = "Read each LOOK line with the builder and change what they agree with. Then: " + send[0].lower() + send[1:]
    else:
        nxt = send
    return report("Checked the reply {}.".format(Path(args[0]).name), fix, look, nxt)


def main(argv):
    if not argv or argv[0] not in ("post", "week", "group", "reply", "rules"):
        return usage("Usage: social_check.py post FILE [--log FILE] | week FILE... [--log FILE] | group FILE | reply FILE [--log FILE] | rules")
    cmd, args = argv[0], argv[1:]
    if cmd == "rules":
        print(BACKSTOP + "\n" + ENGLISH + "\n")
        for label, kind, text, src in RULES:
            print("{} ({}): {}\n    Source: {}".format(label, kind, text, src))
        print("\nFacebook groups (the group command):")
        for label, kind, text, src in GROUP_RULES:
            print("{} ({}): {}\n    Source: {}".format(label, kind, text, src))
        print("\nDM and comment replies (the reply command):")
        for label, kind, text, src in REPLY_RULES:
            print("{} ({}): {}\n    Source: {}".format(label, kind, text, src))
        print("\nNEXT: Check a post: python3 social_check.py post social/posts/<date>-ig.json")
        return 0
    if cmd == "reply":
        return main_reply(args)
    if cmd == "group":
        if len(args) != 1:
            return usage("Give one group answer file to check.")
        g, problem = load(args[0])
        if problem == "missing":
            return usage("No such file: {}".format(args[0]))
        if problem == "unreadable":
            return usage("Cannot read {}: it is a folder or cannot be opened. Give the answer's .json file.".format(args[0]))
        fix, look = [], []
        if problem:
            fix.append(("group", "The file is not a readable group answer. Write it as one {\"group\": ..., \"question\": ..., "
                        "\"answer\": ...}.", Path(args[0]).name))
        else:
            check_group(g, fix, look)
        script = "python3 social_check.py group " + args[0]
        if fix:
            nxt = "Fix the first line above ({}), then run: {}".format(fix[0][0], script)
        elif look:
            nxt = "Read each LOOK line with the builder and change what they agree with. Then the builder posts the answer by hand."
        else:
            nxt = "Show the builder the answer, labeled draft, edit before posting. The builder posts it in the group by hand."
        return report("Checked the group answer {}.".format(Path(args[0]).name), fix, look, nxt)
    log = None
    if "--log" in args:
        i = args.index("--log")
        if i + 1 >= len(args):
            return usage("--log needs the log file, usually social/log.json.")
        log, args = args[i + 1], args[:i] + args[i + 2:]
    if not args or (cmd == "post" and len(args) != 1):
        return usage("Give one post file to check (or several with week).")
    history, log_missing = [], False
    if log:
        try:
            history = read_log(log)
        except FileNotFoundError:
            history, log_missing = [], True  # no posts logged yet, or a mistyped path
        except (ValueError, UnicodeDecodeError, AttributeError, RecursionError, OSError):
            return usage("The log {} cannot be read as JSON. Check it, or leave out --log.".format(log))
    fix, look, entries, names = [], [], [], []
    for path in args:
        p, problem = load(path)
        name = Path(path).name
        if problem == "missing":
            return usage("No such file: {}".format(path))
        if problem == "unreadable":
            return usage("Cannot read {}: it is a folder or cannot be opened. Give the post's .json file.".format(path))
        if problem:
            fix.append(("post", problem.split(": ", 1)[1], name))
            continue
        f, lk = [], []
        kw = check_post(p, name, f, lk)
        tag = (lambda it: (it[0], it[1], "{}, {}".format(name, it[2]))) if cmd == "week" else (lambda it: it)
        fix += [tag(x) for x in f]
        look += [tag(x) for x in lk]
        entries.append({"id": str(p.get("id") or name), "date": p.get("date"), "platform": p.get("platform"), "kind": p.get("kind"),
                        "keyword": kw, "place": name if cmd == "week" else "keyword"})
        names.append(name)
    ids = {e["id"] for e in entries}
    past = [dict(e, place=None) for e in history if e["id"] not in ids]
    if log_missing:
        look.append(("keyword", "The log {} was not found, so the one-in-four rule could not be checked. Check the path "
                     "(usually social/log.json); if nothing is logged yet, this is expected.".format(log), "log"))
    if log or cmd == "week":
        f, lk = [], []
        across(past + entries, f, lk)
        fix += f
        look += [(a, b, "rotation" if (cmd == "post" and a == "rotation") else c) for a, b, c in lk]
    elif entries and entries[0]["keyword"] and entries[0]["platform"] == "instagram":
        look.append(("keyword", "No log was given, so the one-in-four rule was not checked. Add --log social/log.json.", "keyword"))
    if cmd == "post":
        head = "Checked {}: {}.".format(names[0] if names else args[0], summary(p) if names else "unreadable")
        script = "python3 social_check.py post " + args[0] + (" --log " + log if log else "")
        pid = str(p.get("id") or Path(args[0]).stem) if names else Path(args[0]).stem
        done = ("Hand this Reel brief to the Video Director (\"make me a content video\"). The today page comes from the post "
                "file: social_today.py build social/posts/{0}.json social/Today-{0}.html --log social/log.json".format(pid)
                if Path(args[0]).resolve().parent.name == "reels" else
                "Build today's page: python3 social_today.py build {} social/Today-{}.html --log social/log.json{}".format(
                    args[0], pid, " --no-images" if no_pictures(p) else ""))
    else:
        head = "Checked {} posts for the week.".format(len(args))
        script = "python3 social_check.py week " + " ".join(args) + (" --log " + log if log else "")
        done = "Show the builder the week's drafts and ask for the weekly go-ahead."
    if fix:
        nxt = "Fix the first line above ({}), then run: {}".format(fix[0][0], script)
    elif look:
        nxt = "Read each LOOK line with the builder and change what they agree with. Then: " + done
    else:
        nxt = done
    return report(head, fix, look, nxt)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
