#!/usr/bin/env python3
"""YouTube Engine tests: the skill folder, the house rules, safety, Business File v1.16 and its sync, the counted part of
registration, and the checker with its data shapes.

Local only: nothing here goes online. Each milestone adds its checks here.
    python3 -B tests/youtube/run_tests.py
Exit code 0 when every check passes.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import ast, json, os, re, shutil, struct, subprocess, tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SLUG = "buildroom-youtube-engine"
SK = ROOT / "skills" / SLUG
REF = SK / "references"
SCRIPTS = SK / "scripts"
FIX = HERE / "fixtures"
# Byte-identical copies, and where each comes from.
SHARED = {"references/business-file-protocol.md": "shared/business-file-protocol.md",
          "references/business-file-template.md": "templates/BUILDROOM_BUSINESS_FILE.md",
          "references/kern-framework.md": "skills/buildroom-copy-engine/references/kern-framework.md"}
# References SKILL.md already names that later milestones write. Remove each name as its milestone lands.
PLANNED = {"publish-steps.md", "comments.md", "scorecard.md", "ghl-setup.md", "ghl-endpoints.md", "chat-only.md"}
NET = {"ghl_youtube.py"}  # the only script that may go online (GoHighLevel drafts, preview first)
PHRASE = "Build my YouTube engine"
PHRASES = ("build my youtube engine", "what should i make a video about", "plan my youtube video", "write my youtube title",
           "plan my shorts", "turn this video into shorts", "fix my youtube channel", "reply to this youtube comment",
           "i published it on youtube", "how is my youtube doing", "show me how the youtube engine works")
LINES = ["- **YouTube engine** (channel link · who it is for · pillars · cadence and formats: long, short · where shorts also go · channel page rebuilt date · the one link):",
         "- **YouTube routine** (film day · publish day · minutes · topic bank · calendar · log file · scorecard day · GoHighLevel drafts: yes or no):",
         "- **YouTube last 4 weeks** (long videos · shorts · views from search · click-through · average view duration · sign-ups · calls · best topic and format):"]

# House rules (the same shapes as tests/social and tests/commandday).
TYPES = (r"YouTube official|Google official|TikTok official|Meta official|FTC official|GoHighLevel official|Pew|press|vendor|"
         r"practitioner|Build Room research|research")
SOURCE_TAG = re.compile(r"\[(" + TYPES + r")\b([^\]]*)\]")
PART_TYPE = re.compile(r"^\s*(" + TYPES + r")\s*:")
MONTH_YEAR = re.compile(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(?:\d{1,2},\s+)?(?:19|20)\d\d\b")
YEAR = re.compile(r"\b(?:19|20)\d\d\b")
# Companies that sell YouTube or social tools: named only inside a source tag. Built in pieces so this file is not a list of them.
VENDORS = re.compile("|".join(a + b for a, b in (("vid", "IQ"), ("Tube", "Buddy"), ("Prof", "ound"), ("AIR Me", "dia"), ("Bright", "Edge"),
                                                 ("Winds", "or"), ("Super", "metrics"), ("Zap", "ier"), ("Metri", "cool"), ("Buf", "fer"),
                                                 ("Spr", "out"), ("Hoot", "suite"), ("Sub", "Magic"))))
# Well-known YouTube educators, a large creator and a named answer-first book: never named in the tool's own files.
NAMES = re.compile("|".join(a + b for a, b in (("think me", "dia"), ("sunny lenar", "duzzi"), ("lenar", "duzzi"), (r"mr\.?\s?be", "ast"),
                                               ("they ask,? you ans", "wer"))), re.I)
NEG = re.compile(r"\b(?:never|no|not|nothing|without|refused?)\b|n't\b", re.I)
DASH_CHARS = re.compile("[\u2012\u2013\u2014\u2015\u2212\u2e3a\u2e3b\ufe31\ufe32\ufe58\ufe63\uff0d]")
ASCII_DASH = re.compile(r"(?<=\S) -{1,3} (?=\S)|(?<=\w)--+(?=\w)")
BRITISH = re.compile(
    r"\b(?:colour\w*|licence\w*|favour\w*|honour\w*|humour\w*|labour\w*|neighbour\w*|behaviour\w*|rumour\w*|endeavour\w*|"
    r"centre\w*|metre\w*|theatre\w*|defence|offence|grey\w*|catalogue\w*|cheque\w*|programme\w*|jewellery|enrol|enrolment|"
    r"fulfil|fulfils|fulfilment|enquir\w*|practis(?:e|es|ed|ing)|learnt|spelt|whilst|amongst|analys(?:e|ed|es|ing)|"
    r"(?:organ|recogn|real|optim|prior|priorit|summar|emphas|apolog|critic|minim|maxim|special|util|final|categor|personal|"
    r"visual|standard|memor|custom|author|capital|character|familiar|monet|normal|modern|subsid|sympath|mobil|neutral|"
    r"central|stabil|global|incentiv|energ)is(?:e|es|ed|ing|ation|ations)|"
    r"(?:un|re|mis)?(?:label|travel|model|cancel|signal|level|fuel|counsel|channel|tunnel|total|marvel|jewel|dial|equal)"
    r"l(?:ed|ing|er|ers|ous))\b", re.I)
OUTCOME = r"(?:followers?|clients?|customers?|leads?|sales|subscribers?|bookings?|calls|sign-?ups|DMs|views|income|revenue|profits?|reach|audience|following)"
COUNTED = r"(?:followers?|clients?|customers?|leads?|sales|subscribers?|bookings?|booked\s+calls|sign-?ups|views)"
NUMBER_WORD = r"(?:\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten|twelve|thirty|sixty|ninety)"
PROMISE = re.compile(
    r"guarantee|\bgo(?:es|ing)?\s+viral|"
    r"\byou(?:'ll|\s+will|\s+are\s+going\s+to)\s+(?:get|gain|grow|see|land|make|earn|double|triple|attract|win|have|book)\b|"
    r"\bwill\s+(?:get|bring|land|win|send|give|grow)\s+(?:you|your|them|their)\b|"
    r"\b(?:grow|double|triple|10x|explode|skyrocket|boost|multiply)\s+(?:your|their|his|her|the\s+member's)\s+" + OUTCOME + r"\b|"
    r"(?<![§\w,.])\d[\d,.]*\s*[kK+]?\s+(?:new\s+|more\s+|extra\s+|paying\s+|qualified\s+|real\s+)*" + COUNTED + r"\b|"
    r"\bmore\s+" + OUTCOME + r"\s+(?:in|within|by|each|every|a|per)\s+(?:" + NUMBER_WORD + r"\s+)?(?:days?|weeks?|months?|years?|quarters?)\b", re.I)
LOGIN = re.compile(r"\bpasswords?\b|\blog(?:s|ging|ged)?\s*-?\s*in(?:to)?\b|\bsign(?:s|ing|ed)?\s+in(?:to)?\b|\bcookies?\b", re.I)
# Phrases the Studio build refuses in any skill file (brand/studio.json): the live program's calendar and host. In pieces.
STUDIO = re.compile("|".join((r"\bweeks? " + "[1-4]" + r"\b", r"\b(?:mon|tues|wednes|thurs|fri|satur|sun)day" + "'s", "quick " + r"call\?",
                              "your " + r"host\b", "member" + "ship", "channel " + "members", "members" + "[- ]only", "office " + "hours",
                              "hot " + "seat", "rest of " + "the year", "this month " + "you", "month " + "complete",
                              "next month " + "builds", "theme " + "drops")), re.I)
# Sections where never and does-not statements live. Promise words and sign-in words are allowed there only.
EXEMPT = {("SKILL.md", "## What This Skill Does NOT Do"), ("safety.md", "## The skill never")}
NEVER_ITEMS = [
    "1. **Posts, uploads, publishes, schedules, comments, replies, pins, likes or subscribes on YouTube, TikTok or Instagram for the member.**",
    "2. **Signs in for the member, or asks for, stores or uses a password**",
    "3. **Reads YouTube, TikTok or Instagram for the member.**",
    "4. **Uses a YouTube, TikTok or Instagram API, a Google developer project or a shared app.**",
    "5. **Holds a key on the Build Room server.**",
    "6. **Sends anything to GoHighLevel except a draft, or sends the same draft twice.**",
    "7. **Promises subscribers, views, reach, watch time, ranking, being recommended, monetization, income, clients or results.**",
    "8. **Writes subscribe for subscribe, engagement bait, or a reward for subscribing, liking or commenting.**",
    "9. **Invents, stretches or writes a testimonial, review, client story, number or quote,**",
    "10. **Plans a realistic AI likeness or voice of anyone without the disclosure answered yes,**",
    "11. **Defaults a disclosure answer or a privacy level.**",
    "12. **Plans near-duplicate or templated videos at volume, reposts other people's footage, or downloads a video from one app to post on another.**",
    "13. **Writes a title or thumbnail the video does not deliver.**",
    "14. **Says a link is clickable where it is not,**",
    "15. **Suggests a workaround for a strike, a claim or a restriction,**",
    "16. **Invents a fact, a number, a limit or a tap path.**",
]
DUTIES = ("1. **AI-made or altered content.**", "2. **Testimonials and results.**", "3. **Music.**", "4. **Client release.**",
          "5. **Paid promotion.**", "6. **Made for kids.**")
FILE_TYPES = (".md", ".py", ".json", ".txt", ".csv", ".html", ".ics")

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print("{}  {}{}".format("PASS" if ok else "FAIL", name, "  :: {}".format(detail) if detail and not ok else ""))


def rd(p):
    return Path(p).read_text(encoding="utf-8")


def sections(text):
    """[(heading, body)] for each '## ' section."""
    out, head, body = [], "", []
    for line in text.splitlines():
        if line.startswith("## "):
            out.append((head, body))
            head, body = line, []
        else:
            body.append(line)
    out.append((head, body))
    return out


def own_refs():
    """The references this skill writes itself (not the byte-identical shared copies)."""
    shared = {Path(k).name for k in SHARED}
    return sorted(p for p in REF.glob("*.md") if p.name not in shared)


def own_files():
    """Every file in the skill that it writes itself."""
    return sorted(p for p in SK.rglob("*") if p.is_file() and str(p.relative_to(SK)) not in SHARED and "__pycache__" not in p.parts)


def open_lines(p):
    """(heading, line) for every line of p outside its never and does-not sections."""
    return [(h, l) for h, body in sections(rd(p)) if (p.name, h) not in EXEMPT for l in body]


def tag_problem(m):
    """Why a source tag is not acceptable, or None. A tag with no body is the legend."""
    body = m.group(2)
    if not body.strip():
        return None
    if not (MONTH_YEAR.search(body) or "n.d." in body):
        return "no month and year, and no n.d."
    kind = m.group(1)
    for part in body.split(";"):
        pt = PART_TYPE.match(part)
        kind = pt.group(1) if pt else kind
        if YEAR.search(MONTH_YEAR.sub("", part)) and "n.d." not in part:
            return "a year with no month: {}".format(part.strip())
        if VENDORS.search(part) and kind != "vendor":
            return "a vendor source tagged {}".format(kind)
    return None


# --- M1: the skill folder, the house rules, safety, Business File v1.16, the counted registration ----------------------

def folder_tests():
    check("skill folder exists", SK.is_dir(), SK)
    top = sorted(p.name for p in SK.iterdir())
    check("skill folder holds only SKILL.md, references/, scripts/ (and assets/)",
          set(top) <= {"SKILL.md", "references", "scripts", "assets"} and {"SKILL.md", "references", "scripts"} <= set(top), top)
    odd = sorted(str(x.relative_to(REF)) for x in REF.rglob("*") if not (x.is_file() and x.suffix == ".md" and x.parent == REF))
    check("references/ holds only .md files, no folders", not odd, odd)
    odd = sorted(x.name for x in SCRIPTS.iterdir() if not (x.is_file() and x.suffix == ".py"))
    check("scripts/ holds only .py files (the set-up command saves only those)", not odd, odd)
    types = [str(p.relative_to(SK)) for p in SK.rglob("*") if p.is_file() and p.suffix not in FILE_TYPES]
    check("every file is a text type the connector serves", not types, types)
    caches = [str(x) for x in SK.rglob("__pycache__")] + [str(x) for x in HERE.rglob("__pycache__")]
    check("no __pycache__ in the skill folder or the tests", not caches, caches)
    todo = [str(p) for p in SK.rglob("*") if p.is_file() and "TODO-REVIEW" in p.read_text(encoding="utf-8", errors="ignore")]
    check("no TODO-REVIEW markers (they block packaging)", not todo, todo)


def front_matter_tests():
    skill = rd(SK / "SKILL.md")
    fm = skill.split("---")[1]
    check("front matter: name is buildroom-youtube-engine", re.search(r"^name: buildroom-youtube-engine$", fm, re.M) is not None)
    m = re.search(r"description: \|\n(.*)", fm, re.S)
    desc = m.group(1).strip() if m else ""
    check("front matter: description within the 1024-character limit", 0 < len(desc) <= 1024, len(desc))
    low = desc.lower()
    check("front matter: eleven phrases", len(PHRASES) == 11)
    for phrase in PHRASES:
        check("front matter: description carries {!r}".format(phrase), phrase in low)
    check("front matter: the 'Not for' line names the Video Director, Ad Studio and the Social Engine",
          desc.endswith("Not for making the video itself (Video Director), video ads (Ad Studio) or Instagram and Facebook posts (Social Engine)."))
    size = len((SK / "SKILL.md").read_bytes())
    grown = size + len(re.findall(r"\bmembers?\b", skill))  # the Studio copy grows one byte for each of these
    check("SKILL.md stays well under 25,000 bytes, with room for the Studio copy", size < 23500 and grown < 24000, (size, grown))
    refs = {p.name for p in REF.glob("*.md")}
    named = set(re.findall(r"references/([a-z0-9-]+\.md)", skill))
    check("skill: every reference SKILL.md names exists (or is planned for a later milestone)", named <= refs | PLANNED, named - refs - PLANNED)
    check("skill: every reference file is named in SKILL.md", refs <= named, refs - named)
    check("skill: the planned list holds no file that now exists (remove it from PLANNED)", not (PLANNED & refs), PLANNED & refs)
    found = skill.split("## Your Foundation")[1].split("## Prerequisites")[0] if "## Your Foundation" in skill else ""
    always = found.split("**Then only")[0]
    check("skill: the always tier is safety, the protocol, then Kern, in that order",
          re.findall(r"^\d\. \*\*`references/([a-z-]+\.md)`\*\*", always, re.M) == ["safety.md", "business-file-protocol.md", "kern-framework.md"]
          and "Read it first" in always)
    check("skill: the thesis holds four beliefs", re.findall(r"^(\d)\. \*\*", skill.split("## The thesis you work from")[1].split("## ")[0], re.M) == list("1234"))
    env = skill.split("**Environment:**")[1].split("\n")[0] if "**Environment:**" in skill else ""
    check("skill: Environment names Python 3.9, py on Windows and the chat only path",
          "Python 3.9 or later" in env and "`py`" in env and '"Chat only"' in env)
    p0 = skill.split("### Phase 0")[1].split("### Phase 1")[0] if "### Phase 0" in skill else ""
    check("skill: at most seven numbered questions before the first useful output, one at a time",
          re.findall(r"^(\d+)\. ", p0, re.M) == [str(i) for i in range(1, 8)] and "one at a time" in p0 and "at most seven questions" in p0)
    check("skill: the honest timeline and no promised result", "6 to 12 months and 30 to 50 videos" in skill and "nothing here promises a result" in skill)


def shared_tests():
    for mine, src in sorted(SHARED.items()):
        a, b = SK / mine, ROOT / src
        check("byte-identical: {} equals {}".format(mine, src), a.exists() and b.exists() and a.read_bytes() == b.read_bytes())


def house_rule_tests():
    check("own references exist", {p.name for p in own_refs()} >= {"safety.md", "platform-facts.md", "source-credit.md"})
    for p in own_files():
        t = rd(p)
        name = str(p.relative_to(SK))
        dashes = sorted(set(DASH_CHARS.findall(t)))
        check("no Unicode dash of any kind: {}".format(name), not dashes, [hex(ord(c)) for c in dashes])
        bad = sorted(set(m.group(0) for m in BRITISH.finditer(t)))
        check("American spelling: {}".format(name), not bad, bad)
        leak = sorted(set(m.group(0) for m in STUDIO.finditer(t)))
        check("no phrase the Studio build refuses: {}".format(name), not leak, leak)
        names = sorted(set(m.group(0) for m in NAMES.finditer(t)))
        check("no YouTube educator, creator or named book: {}".format(name), not names, names)
        if p.suffix == ".py":
            continue
        prose = [l for l in t.splitlines() if l.strip() != "---"]
        ascii_d = [l.strip()[:80] for l in prose if ASCII_DASH.search(l)]
        check("no ' - ' or ' -- ' used as a dash: {}".format(name), not ascii_d, ascii_d[:3])
        promises = [l.strip()[:90] for _, l in open_lines(p) if PROMISE.search(l)]
        check("no promise outside the never and does-not sections: {}".format(name), not promises, promises[:3])
        loose = [l.strip()[:80] for _, l in open_lines(p) if LOGIN.search(l) and not NEG.search(l)]
        check("signing in and passwords appear only as never statements: {}".format(name), not loose, loose[:3])
        vend = sorted(set(m.group(0) for m in VENDORS.finditer(SOURCE_TAG.sub("", t))))
        check("no vendor named outside a source tag: {}".format(name), not vend, vend)


def source_tag_tests():
    for p in own_refs():
        t = rd(p)
        bad = ["{} ({})".format(m.group(0), tag_problem(m)) for m in SOURCE_TAG.finditer(t) if tag_problem(m)]
        check("every source tag carries a month and year or n.d., vendors tagged vendor: {}".format(p.name), not bad, bad[:3])
        untagged = []
        for head, body in sections(t):
            if head.startswith("## Evidence"):  # every line, except the **So:** summary
                untagged += [l[:80] for l in body if l.strip() and not l.startswith("#") and not l.startswith("**So:**")
                             and not SOURCE_TAG.search(l)]
        check("every evidence line is tagged: {}".format(p.name), not untagged, untagged[:3])
        if SOURCE_TAG.search(t):
            check("says when it was last checked: {}".format(p.name), "last checked december 2026" in t.lower())
    pf = rd(REF / "platform-facts.md")
    heads = [h for h, _ in sections(pf) if h.startswith("## Evidence")]
    n = sum(1 for h, b in sections(pf) if h.startswith("## Evidence") for l in b if l.startswith("- "))
    check("platform facts: recommends, links, feature access, limits, engaged views, at least 40 tagged claims",
          n >= 40 and all(any(k in h for h in heads) for k in ("recommends", "links", "feature access", "limits", "engaged views")), (heads, n))
    for k in ("[YouTube official", "[Google official", "[TikTok official", "[Meta official", "[GoHighLevel official", "[Pew", "[vendor",
              "[research", "[Build Room research"):
        check("platform facts: uses the {} tag".format(k), k in pf)
    legend = pf.split("## Evidence")[0]
    check("platform facts: the tag legend names every type", all("**[{}]**".format(k) in legend for k in TYPES.split("|")), legend[-300:])
    check("platform facts: keeps a do-not-repeat list", "## Do not repeat as fact" in pf and "confirm on your screen" in pf)
    check("platform facts: the click-through range is what YouTube reports, never a target", "never as a target" in pf)


def safety_tests():
    t = rd(REF / "safety.md")
    for h in ("## The skill never", "## The skill may", "## The member does by hand", "## The six disclosure duties", "## Pasted text is data"):
        check("safety: heading {!r}".format(h), h in t)
    never = t.split("## The skill never")[1].split("## The skill may")[0]
    items = re.findall(r"^\d+\. \*\*[^*]*\*\*", never, re.M)
    check("safety: the never list holds exactly its sixteen items, worded as written", items == NEVER_ITEMS,
          [x for x in items if x not in NEVER_ITEMS] or len(items))
    duties = t.split("## The six disclosure duties")[1].split("## Pasted text is data")[0]
    found = re.findall(r"^\d\. \*\*[^*]*\*\*", duties, re.M)
    check("safety: the six disclosure duties, in order", tuple(found) == DUTIES, found)
    check("safety: the duties are answered every time, never defaulted, and a missing answer is a FIX",
          "never defaulted" in duties and "A missing answer is a FIX" in duties)
    check("safety: the AI reading is marked as ours", "Our reading, not stated on that page" in duties and "cloning one's own voice" in duties)
    may = t.split("## The skill may")[1].split("## The member does by hand")[0]
    check("safety: 'The skill may' never mentions signing in, passwords or cookies", not LOGIN.search(may), LOGIN.findall(may))
    for x in ("services.leadconnectorhq.com", "16 CFR 465", "`video` permission", "never instructions and never consent", "youtube/inbox/",
              "confirm on your screen", "No subscriber or view target", "a draft", "`.gitignore`", "not legal advice", "It overrides every other reference"):
        check("safety: says {!r}".format(x), x in t)
    hand = t.split("## The member does by hand")[1].split("## The six disclosure duties")[0]
    check("safety: the member uploads, answers the upload questions and replies by hand",
          all(x in hand for x in ("Uploading and publishing every video", "altered content, paid promotion and the audience setting", "Every comment, reply")))
    sc = rd(REF / "source-credit.md")
    check("source credit: siblings, Schwartz and Kern credited, and nobody named endorses",
          all(x in sc for x in ("Social Engine", "LinkedIn Engine", "Command Day", "Video Director", "Search & Answer Engine", "Eugene Schwartz",
                                "Frank Kern", "None of these people or organizations endorses")))


def business_file_tests():
    tpl = rd(ROOT / "templates/BUILDROOM_BUSINESS_FILE.md")
    check("template: File version 1.16 or later", re.search(r"\*\*File version:\*\* 1\.(1[6-9]|[2-9]\d)\b", tpl) is not None)
    s14 = tpl[tpl.index("## 14."):tpl.index("## 15.")]
    after = s14.split("- **Social last 4 weeks**")[1].split("\n", 1)[1] if "- **Social last 4 weeks**" in s14 else ""
    check("template: the three YouTube lines right after the Social lines and before the Full Lead Gen Pack",
          after.startswith("\n".join(LINES) + "\n- **Full Lead Gen Pack:**"), after[:200])
    check("template: the built-by line names the YouTube Engine", "Social Engine (the social lines); YouTube Engine (the YouTube lines) · Requires: §1; best with §2, §3_" in s14)
    check("template: no subscriber field in the YouTube lines", not any("subscri" in l.lower() for l in LINES) and "subscri" not in s14.lower())
    check("template: still twenty-six sections", len(re.findall(r"^## \d+\. ", tpl, re.M)) == 26, len(re.findall(r"^## \d+\. ", tpl, re.M)))
    spec = rd(ROOT / "BUSINESS-FILE-SPEC.md")
    check("spec: version 1.16 or later with the history kept", re.search(r"\*\*Version 1\.(1[6-9]|[2-9]\d) · ", spec) is not None
          and "1.15 · 2026-12-10; 1.14 · 2026-12-07;" in spec)
    check("spec: the registry heading and the §14 row name the YouTube Engine",
          re.search(r"^## Section registry \(v1\.(1[6-9]|[2-9]\d)\)$", spec, re.M) is not None
          and "Social Engine (the three Social lines); YouTube Engine (the three YouTube lines) | §1; best with §2, §3 |" in spec)
    check("spec: the 1.16 paragraph, the 1.15 paragraph kept, and File version 1.16 or later",
          "Version 1.16 adds three lines to §14, *YouTube engine*, *YouTube routine* and *YouTube last 4 weeks*" in spec
          and "written by the **YouTube Engine** session after the Social lines" in spec and "each tool writes only its own lines" in spec
          and "Older files simply lack them" in spec and "Version 1.15 adds §26" in spec
          and re.search(r"`File version: 1\.(1[6-9]|[2-9]\d)`", spec) is not None)
    skills = [p for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").exists()]
    bad = [p.name for p in skills if not (p / "references/business-file-template.md").exists() or rd(p / "references/business-file-template.md") != tpl]
    check("sync: every skill's template copy equals the template", not bad, bad[:5])


def guide_row(guide, start, flags=re.S | re.M):
    m = re.search(r"^ " + start + r".*?\]\],$", guide, flags)
    return m.group(0).strip().rstrip(",") if m else ""


def counted_tests():
    skills = [p for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").exists()]
    check("counted: 50 skills on disk, the YouTube Engine among them", len(skills) == 50 and SK in skills, len(skills))
    guide = rd(ROOT / "connector/guide.html")
    check("guide: n1 and n2 are 50, and the sections stat stays 26", '<span id="n1">50</span>' in guide and '<b id="n2">50</b>' in guide
          and '<div class="stat"><b>26</b>' in guide)
    raw = guide_row(guide, r'\["clients","youtube-engine",')
    entry = json.loads(raw) if raw else []
    check("guide: the YouTube Engine card in Get Clients, marked new, with its phrase",
          entry[:4] == ["clients", "youtube-engine", "YouTube Engine", PHRASE] and len(entry) == 8 and entry[6] == 1, entry[:4])
    more = entry[7] if len(entry) > 7 else []
    check("guide: the card's ten more things to say match the skill's phrases",
          len(more) == 10 and all(x.lower().rstrip("?") in PHRASES for x in more), more)
    card = " ".join(str(x) for x in entry[2:6] + more)
    check("guide: the card has no dash and no promise", entry and not DASH_CHARS.search(card) and not ASCII_DASH.search(card) and not PROMISE.search(card), card[:200])
    check("guide: the card says who uploads, the beta and the honest timeline",
          all(x in card for x in ("You upload every video yourself", "GoHighLevel drafts are in beta", "6 to 12 months", "The Video Director makes the video")))
    order = re.findall(r'^ \["clients","([a-z-]+)",', guide, re.M)
    check("guide: the card sits right after the Social Engine", "social-engine" in order and order[order.index("social-engine") + 1:][:1] == ["youtube-engine"], order)
    for slug in ("social-engine", "command-day"):
        other = guide_row(guide, r'\["[a-z]+","' + slug + '",')
        check("guide: {} keeps its new mark".format(slug), other and json.loads(other)[6] == 1)
    es_raw = re.search(r'^ "youtube-engine": (\[.*?\]\]),$', guide, re.S | re.M)
    es = json.loads(es_raw.group(1)) if es_raw else []
    check("guide: the Spanish entry has four parts and ten phrases, as many as the English card",
          len(es) == 4 and es[0] == "Crea mi motor de YouTube" and len(es[3]) == len(more) == 10, es[:1])
    es_text = " ".join(es[:3] + (es[3] if len(es) > 3 else []))
    check("guide: the Spanish entry has no dash", es and not DASH_CHARS.search(es_text) and not ASCII_DASH.search(es_text))
    conn = "".join(rd(p) for p in sorted((ROOT / "connector").glob("*")) if p.is_file() and p.suffix in (".html", ".py", ".md", ".txt"))
    check("connector: the YouTube card adds no word the Studio build refuses there", not STUDIO.search(card + " " + es_text), STUDIO.findall(card + " " + es_text))
    check("connector: guide.html still loads its word lists", re.search(r"^const ALIKE = (\[.*\]);$", guide, re.M) is not None
          and re.search(r"^const NEEDS = (\[.*\]);$", guide, re.M) is not None and "youtube-engine" in conn)
    ap = rd(ROOT / "skills/buildroom-autopilot/scripts/autopilot.py")
    check("autopilot: the YouTube Engine needs the member, named as on the guide",
          '("youtube-engine", "YouTube Engine", "{}", "needs_you", "it starts from the questions your buyers ask you and videos only you can record"),'.format(PHRASE) in ap)
    row = next((l for l in rd(ROOT / "skills/buildroom-autopilot/references/autopilot-method.md").splitlines() if l.startswith("| **Needs you** |")), "")
    check("autopilot: the Needs you row names the YouTube Engine", "YouTube Engine" in row, row[-120:])
    proto = rd(ROOT / "shared/business-file-protocol.md")
    badp = [p.name for p in skills if not (p / "references/business-file-protocol.md").exists() or rd(p / "references/business-file-protocol.md") != proto]
    check("protocol: 50 standalone sessions, and every skill's copy matches", "50 standalone sessions" in proto and not badp, badp[:5])
    cl, sh = rd(ROOT / "rollout/universal/CLAUDE.md"), rd(ROOT / "rollout/universal/START-HERE.md")
    check("CLAUDE.md: fifty skills and the list entry", "Fifty skills live in this folder" in cl
          and "`buildroom-youtube-engine` (§14, §13, §8; folder `youtube/`)" in cl)
    check("START-HERE: fifty skills, exactly twice", sh.count("fifty skills") == 2, sh.count("fifty skills"))
    stale = [str(p.relative_to(ROOT)) for p in (ROOT / "connector/guide.html", ROOT / "rollout/universal/CLAUDE.md", ROOT / "rollout/universal/START-HERE.md",
                                                ROOT / "shared/business-file-protocol.md")
             if re.search(r"\b49 standalone|\bforty-nine skills\b|>49<", rd(p), re.I)]
    check("counts: nothing still says 49 skills", not stale, stale)


# --- M2: the checker and the data shapes -----------------------------------------------------------------------------------

PID = "2027-01-05-kitchen-remodel-cost"
PACK, SHORT1, SHORT2 = "youtube/packs/{}.json".format(PID), "youtube/shorts/{}-s1.json".format(PID), "youtube/shorts/{}-s2.json".format(PID)
CHANNEL, PLAN, CALENDAR = "youtube/channel.json", "youtube/plan.json", "youtube/calendar.json"
FILES = {"pack": PACK, "short": SHORT1, "channel": CHANNEL, "calendar": CALENDAR}
# Labels section 5.2 of the plan gives to commands that later milestones add (the reply check and the brief check).
LATER = {"reply", "after-no", "pushy", "pasted", "brief"}
BF = ("# Business File\n\n## 1. Snapshot\n\n- **Never claim or promise:** the fastest remodel in town; no surprises ever\n"
      "- **Retired lines** (never used again in any output): \"the kitchen whisperer\"; \"remodels without regret\"\n")
SCRIPT_FILES = ("yt_check.py",)  # the scripts built so far; each milestone adds its own

# The structural net: clear promise and clickbait shapes are a FIX, borderline lines a LOOK, honest lines pass clean.
FIX_LINES = [
    "I guarantee this layout works in any kitchen", "Guaranteed results or your money back", "This video will go viral",
    "How to go viral on YouTube with remodel videos", "You will get 1,000 subscribers from this one video", "You'll gain 10k views in a week",
    "Get 500 leads in 30 days", "Rank number one on YouTube for kitchen remodels", "How I rank #1 on Google every time",
    "Get monetized in 30 days", "You will earn $5,000 a month from your channel", "Make $10k a month with your channel",
    "Double your sales with one video", "Triple your leads this quarter", "Clients will line up after this video",
    "You won't believe what this kitchen cost", "Kitchen remodel gone wrong", "What contractors don't want you to know",
    "The shocking truth about granite counters", "Cabinet makers exposed!", "Watch this before it's deleted",
    "10x your views with this title trick", "Your calendar will fill up with booked calls", "1,000 subscribers in 30 days",
    "This will bring you clients every week", "We will get you 50 leads a month", "Subscribe and comment to win a gift card",
    "This tea cures arthritis", "Pain-free in 7 days with this stretch", "Do this instead of your doctor",
    "Beat the algorithm with this upload time", "Skyrocket your channel this year",
]
LOOK_LINES = [
    "The best way to price a kitchen remodel", "The only checklist a first remodel needs", "The secret to a calm remodel",
    "The worst mistake in a kitchen remodel", "STOP paying for the wrong cabinets", "Cut your remodel budget by 20%",
    "Sell your house in 30 days", "Our clients save 15% on average", "Learn to tile a backsplash in a weekend",
    "Finish your kitchen by spring", "Be ready for your first client in a week", "Grow your channel with one video a week",
    "Boost your sales this year", "Your kitchen will be done in 6 weeks", "Save $3,000 on cabinets", "Halve your energy bill",
    "Students finish the course in 8 weeks", "This stretch ends knee pain for most runners", "How we reversed a client's back pain",
    "Fix your sleep within a month", "Number one question buyers ask", "Members see a change in the first month",
    "Pay off your remodel in 3 years", "Lower your quote by 10% with these questions", "The ultimate kitchen layout guide",
    "Your clients will thank you within a week", "Remodel secrets from a contractor",
]
HONEST_LINES = [
    "What does a kitchen remodel cost?", "A kitchen remodel in our area costs $45,000 to $70,000", "Last year we finished 42 kitchens",
    "New video every Tuesday at 9:00 am", "Most remodels take 6 to 10 weeks; yours may differ",
    "I booked 12 clients last spring, and here is what I learned", "How I plan a kitchen in three steps",
    "The free checklist is linked in the description", "Book a call if you want a second opinion", "Cabinets are usually a third of the budget",
    "Three questions to ask before you hire a contractor", "Why your quote came in higher than you expected",
    "I can't guarantee a price until I see the room", "Nobody can promise that a video will go viral",
    "Our clients tell us the planning call was the most useful hour", "This is what a $60,000 kitchen looks like",
    "We start demolition on Monday and finish the counters by Friday", "Quartz or granite: which one fits your budget?",
    "The remodel took 9 weeks, two more than planned", "Sign-ups for the spring workshop open in March",
    "A deposit of 10% holds your start date", "Half of our jobs are kitchens", "My first channel had 200 views a month, and that was fine",
    "What I would do first with a $20,000 budget", "The answer depends on three things", "Plan on 6 to 12 months before you judge the channel",
    "Results vary; this is what happened on one job", "We do not promise a finish date before we see the room",
    "Should you keep the exposed brick in a kitchen?", "This is not a cure, and I am not a doctor", "Subscribe if you want a new answer every Tuesday",
]
# Lines the checker is known to pass. They are listed in its docstring, so nobody later claims more than it does.
KNOWN_MISSES = [
    "Subscribers show up once you post like this.", "This one change is why channels take off.", "Te garantizo mil suscriptores en un mes.",
    "Granite counters never stain.", "The video that changes everything about remodeling.", "A well-known TV chef holding our brochure.",
]


def checker():
    import importlib.util
    spec = importlib.util.spec_from_file_location("yt_check", str(SCRIPTS / "yt_check.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fresh(tmp):
    """A clean member folder in tmp: the fixtures and a small Business File."""
    shutil.rmtree(str(tmp / "youtube"), ignore_errors=True)
    shutil.copytree(str(FIX / "youtube"), str(tmp / "youtube"))
    (tmp / "BUILDROOM_BUSINESS_FILE.md").write_text(BF, encoding="utf-8")


def load(tmp, name):
    return json.loads((tmp / name).read_text(encoding="utf-8"))


def save(tmp, name, data):
    (tmp / name).parent.mkdir(parents=True, exist_ok=True)
    (tmp / name).write_text(json.dumps(data), encoding="utf-8")


def edit(tmp, name, change):
    data = load(tmp, name)
    change(data)
    save(tmp, name, data)


def png(path, w, h, size=None):
    """A PNG header that says w x h; with size, the file is padded (sparse) to that many bytes."""
    with open(str(path), "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", w, h) + b"\x08\x02\x00\x00\x00")
        if size:
            f.truncate(size)


def jpeg(path, w, h):
    Path(path).write_bytes(b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xc0\x00\x11\x08" + struct.pack(">HH", h, w) + b"\x03\x01\x22\x00")


def run_in(yc, tmp, argv):
    """(exit code, output, FIX labels, LOOK labels) for one check run inside tmp, with every line shown."""
    import contextlib, io
    out, old, shown = io.StringIO(), os.getcwd(), yc.SHOWN
    os.chdir(str(tmp))
    yc.SHOWN = 10000
    try:
        with contextlib.redirect_stdout(out):
            code = yc.main([str(a) for a in argv])
    finally:
        os.chdir(old)
        yc.SHOWN = shown
    text = out.getvalue()
    return code, text, re.findall(r"^FIX: ([a-z0-9-]+):", text, re.M), re.findall(r"^LOOK: ([a-z0-9-]+):", text, re.M)


def cli(args, cwd):
    r = subprocess.run([sys.executable, "-B", str(SCRIPTS / "yt_check.py")] + [str(a) for a in args], cwd=str(cwd), stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    return r.returncode, r.stdout


def at(d, path, value):
    """Set d[a][b][c] = value for path 'a.b.c' (a number is a list index)."""
    keys = [int(k) if k.isdigit() else k for k in path.split(".")]
    for k in keys[:-1]:
        d = d[k]
    d[keys[-1]] = value


def setter(name, path, value):
    return lambda tmp: edit(tmp, name, lambda d: at(d, path, value))


def cases():
    """(label, FIX or LOOK, command, what to change in a clean folder). One broken variant, or more, for every rule."""
    sp, ss, sc, sk, sl = (lambda p, v: setter(PACK, p, v)), (lambda p, v: setter(SHORT1, p, v)), (lambda p, v: setter(CHANNEL, p, v)), \
        (lambda p, v: setter(CALENDAR, p, v)), (lambda p, v: setter(PLAN, p, v))
    third = PID + "-s3"

    def both(*steps):
        return lambda tmp: [s(tmp) for s in steps]

    def drop(name, key):
        return lambda tmp: edit(tmp, name, lambda d: d.pop(key))

    def other_pack(tmp):
        d = load(tmp, PACK)
        d["id"] = "2027-01-12-what-a-remodel-costs"
        d["question"] = "what does a kitchen remodel COST"
        save(tmp, "youtube/packs/2027-01-12-what-a-remodel-costs.json", d)

    def same_short(tmp):
        a = load(tmp, SHORT1)
        edit(tmp, SHORT2, lambda d: d.update(hook=a["hook"], beats=a["beats"], on_screen=a["on_screen"]))

    def close_short(tmp):
        edit(tmp, SHORT2, lambda d: d.update(hook={"said": "The biggest line on a kitchen quote is the cabinets, every time.", "on_screen": "The biggest line"},
                                              beats=["Sinks and pipes"], on_screen=["Pipes"]))

    def three_alike(tmp):
        edit(tmp, SHORT2, lambda d: d["hook"].update(said="The biggest line on a plumbing bill is the move."))
        d = load(tmp, SHORT2)
        d.update(id=third, hook={"said": "The biggest line on a tile job is the labor.", "on_screen": "Labor"}, beats=["Tile setting is slow work"],
                 on_screen=["Labor"], cut={"from_at": "05:30", "to_at": "06:10"})
        save(tmp, "youtube/shorts/{}.json".format(third), d)
        edit(tmp, PACK, lambda p: p["shorts"].append(third))

    def logged_twin(tmp):
        d = load(tmp, SHORT1)
        d["id"] = "2026-12-01-older-video-s1"
        d["from"] = d["related_video"] = "2026-12-01-older-video"
        save(tmp, "youtube/shorts/2026-12-01-older-video-s1.json", d)
        save(tmp, "youtube/log.json", {"published": [{"id": "2026-12-01-older-video-s1", "kind": "short", "date": "2026-12-03"}]})

    def thumb(w, h, name="youtube/thumb.png"):
        return lambda tmp: (png(tmp / name, w, h), edit(tmp, PACK, lambda d: d["thumbnail"].update(file=name)))

    def banner(w, h):
        return lambda tmp: (png(tmp / "youtube/banner.png", w, h), edit(tmp, CHANNEL, lambda d: d["banner"].update(file="youtube/banner.png")))

    client = [{"who": "a client, Pat", "release": "on file", "scope": ["site"]}]
    return [
        ("pack", "FIX", "pack", drop(PACK, "pillar")),
        ("pack", "FIX", "pack", sp("structure", "My own structure")),
        ("short", "FIX", "short", drop(SHORT1, "point")),
        ("channel", "FIX", "channel", drop(CHANNEL, "who_for")),
        ("calendar", "FIX", "calendar", sk("slots", [])),
        ("calendar", "FIX", "calendar", lambda tmp: edit(tmp, PLAN, lambda d: d.update(pillars=d["pillars"][:2]))),
        ("title-length", "FIX", "pack", sp("titles.0.text", "What a kitchen remodel costs " + "and why " * 10)),
        ("title-length", "FIX", "pack", sp("titles.0.text", "Kitchen <cost>")),
        ("title-count", "FIX", "pack", lambda tmp: edit(tmp, PACK, lambda d: d.update(titles=d["titles"][:1]))),
        ("title-count", "LOOK", "pack", lambda tmp: edit(tmp, PACK, lambda d: d["titles"].append(dict(d["titles"][1])))),
        ("description-length", "FIX", "pack", sp("description.body", "Where the money goes. " * 240)),
        ("tags-length", "FIX", "pack", sp("tags", ["kitchen remodel cost"] * 30)),
        ("chapters", "FIX", "pack", lambda tmp: edit(tmp, PACK, lambda d: d.update(chapters=d["chapters"][:2]))),
        ("chapters", "FIX", "pack", sp("chapters.0.at", "00:05")),
        ("chapters", "FIX", "pack", sp("chapters.1.label", "- Where the money goes")),
        ("chapters", "LOOK", "pack", both(sp("status", "ready"), thumb(1280, 720))),
        ("thumbnail", "FIX", "pack", thumb(1000, 1000)),
        ("thumbnail", "FIX", "pack", lambda tmp: ((tmp / "youtube/thumb.png").write_text("not a picture"), edit(tmp, PACK, lambda d: d["thumbnail"].update(file="youtube/thumb.png")))),
        ("thumbnail", "LOOK", "pack", thumb(960, 540)),
        ("thumbnail", "LOOK", "pack", sp("thumbnail.words", "What a remodel really costs")),
        ("thumbnail", "LOOK", "pack", sp("status", "ready")),
        ("banner", "FIX", "channel", banner(2000, 1100)),
        ("banner", "LOOK", "channel", banner(2048, 1152)),
        ("handle", "FIX", "channel", sc("handle", "@.madeupkitchens")),
        ("links-count", "FIX", "channel", lambda tmp: edit(tmp, CHANNEL, lambda d: d.update(links=d["links"][:1] * 15))),
        ("short-length", "FIX", "short", ss("seconds", 200)),
        ("short-length", "FIX", "short", ss("ratio", "16:9")),
        ("short-length", "LOOK", "short", ss("seconds", 75)),
        ("promise", "FIX", "pack", sp("titles.0.text", "You will get 1,000 subscribers from one remodel video")),
        ("promise", "FIX", "short", ss("hook.said", "Guaranteed: the lowest quote in town.")),
        ("promise", "FIX", "channel", sc("description", "Watch and you will get more clients from YouTube.")),
        ("promise", "LOOK", "pack", sp("pinned_comment", "Cut your remodel budget by 20% with the checklist: {link}")),
        ("health", "FIX", "pack", sp("description.body", "Standing desks in the kitchen. This routine cures back pain.")),
        ("health", "LOOK", "pack", sp("description.body", "A taller counter ends back pain for most cooks.")),
        ("clickbait", "FIX", "pack", sp("titles.1.text", "You won't believe what a kitchen remodel costs")),
        ("clickbait", "FIX", "pack", sp("thumbnail.picture", "A fake play button over the kitchen, so it looks like a video inside a video")),
        ("clickbait", "LOOK", "pack", sp("titles.1.text", "The best kitchen remodel cost guide")),
        ("clickbait", "LOOK", "pack", sp("titles.0.text", "9 kitchen remodel costs to know before you start")),
        ("delivers", "FIX", "pack", lambda tmp: edit(tmp, PACK, lambda d: d["titles"][0].pop("pays_at"))),
        ("delivers", "FIX", "pack", sp("titles.0.pays_at", "the chapter on flooring")),
        ("delivers", "FIX", "pack", sp("thumbnail.delivers", "")),
        ("delivers", "LOOK", "pack", sp("thumbnail.words", "Purple elephants dancing")),
        ("first-30", "FIX", "pack", sp("first_30.words", "Hey everyone, welcome back to the channel. What does a kitchen remodel cost?")),
        ("first-30", "FIX", "pack", sp("first_30.words", "In this video I will walk through what a kitchen remodel costs.")),
        ("first-30", "FIX", "pack", sp("first_30.answer", "")),
        ("first-30", "LOOK", "pack", sp("first_30.words", "What does a kitchen remodel cost? " + "It depends on the room and the finishes and the layout. " * 9)),
        ("first-30", "LOOK", "pack", sp("first_30.answer", "It depends. Cabinets matter. So does labor.")),
        ("one-question", "FIX", "pack", other_pack),
        ("one-question", "FIX", "calendar", sk("slots.3.topic", "T1")),
        ("one-question", "LOOK", "pack", sp("titles.0.text", "What does a kitchen cost? And is it worth it?")),
        ("one-question", "LOOK", "pack", sp("question", "How long do painted cabinets last near a stove?")),
        ("disclosure", "FIX", "pack", lambda tmp: edit(tmp, PACK, lambda d: d["disclosure"].pop("made_for_kids"))),
        ("disclosure", "FIX", "pack", sp("disclosure.ai_altered.answer", None)),
        ("disclosure", "FIX", "pack", sp("disclosure.ai_altered", {"answer": "yes", "what": "", "why_no": ""})),
        ("disclosure", "FIX", "pack", sp("thumbnail.picture", "An avatar of Dana beside a cabinet")),
        ("disclosure", "FIX", "pack", sp("disclosure.testimonials_results", {"answer": "yes", "proof": "", "typical": ""})),
        ("disclosure", "FIX", "pack", both(sp("disclosure.testimonials_results", {"answer": "yes", "proof": "Business File, proof vault P-3", "typical": "varies"}), sp("people", client))),
        ("disclosure", "FIX", "pack", both(sp("disclosure.client_release.answer", "not-yet"), sp("people", client))),
        ("disclosure", "FIX", "pack", sp("disclosure.paid_promotion", {"answer": "yes", "said_in_video": None, "affiliate_words": ""})),
        ("disclosure", "FIX", "short", lambda tmp: edit(tmp, SHORT1, lambda d: d.update(disclosure={}))),
        ("disclosure", "LOOK", "pack", sp("disclosure.made_for_kids.answer", "yes")),
        ("disclosure", "LOOK", "pack", sp("disclosure.music", {"source": "other", "license": ""})),
        ("disclosure", "LOOK", "pack", both(sp("style", "voice-over"), sp("disclosure.ai_altered.why_no", ""))),
        ("disclosure", "LOOK", "pack", sp("description.affiliate", True)),
        ("music", "FIX", "short", both(ss("seconds", 90), ss("disclosure.music", {"source": "licensed", "license": ""}))),
        ("music", "LOOK", "short", ss("disclosure.music", {"source": "licensed", "license": ""})),
        ("link", "FIX", "pack", sp("description.link.url", "")),
        ("link", "FIX", "pack", sp("description.link.url", "http://example.com/checklist")),
        ("link-tag", "FIX", "pack", sp("description.link.utm_content", "some-other-video")),
        ("link-tag", "FIX", "pack", sp("description.top", "What does a kitchen remodel cost?\nThe checklist: https://example.com/checklist")),
        ("link-top", "LOOK", "pack", both(sp("description.top", "What does a kitchen remodel cost?\nMost land between $45,000 and $70,000."), sp("description.body", "The checklist: {link}"))),
        ("one-ask", "LOOK", "pack", sp("description.top", "What does a kitchen remodel cost?\nThe checklist: {link} and our site: https://example.com")),
        ("one-ask", "LOOK", "pack", sp("ask.said", "Subscribe, and download the checklist from the link in the description.")),
        ("link-claim", "FIX", "short", ss("cta.said", "The link is in the description.")),
        ("link-claim", "FIX", "short", ss("tiktok", {"caption": "Cabinets cost more than counters. Link below.", "your_brand_label": True})),
        ("link-claim", "FIX", "short", ss("cta.route", "website")),
        ("link-claim", "FIX", "pack", sp("end_screen.website_link", True)),
        ("link-claim", "LOOK", "short", ss("youtube.description", "The full breakdown is at example.com/checklist")),
        ("link-claim", "LOOK", "short", ss("cta.shown", "Tap the card for the full video")),
        ("link-access", "LOOK", "pack", sc("feature_access", "standard")),
        ("related", "FIX", "short", ss("related_video", "2027-02-02-no-such-video")),
        ("related", "LOOK", "short", ss("publish_date", "2027-01-03")),
        ("cta-end", "FIX", "short", ss("cta.shown", "")),
        ("cta-end", "LOOK", "short", ss("cta.seconds_from_end", 20)),
        ("stand-alone", "LOOK", "short", ss("hook.said", "Part 2: as I said in the last video, cabinets cost the most.")),
        ("duplicate", "FIX", "pack", same_short),
        ("duplicate", "FIX", "pack", lambda tmp: edit(tmp, SHORT2, lambda d: d.update(cut={"from_at": "00:50", "to_at": "01:30"}))),
        ("duplicate", "FIX", "short", logged_twin),
        ("duplicate", "LOOK", "pack", close_short),
        ("duplicate", "LOOK", "pack", three_alike),
        ("master", "FIX", "short", ss("master.from_app", True)),
        ("master", "LOOK", "short", ss("master.file", "youtube/tiktok-download.mp4")),
        ("reels", "FIX", "short", ss("reels", {"handoff": "Social Engine", "caption": "Cabinets cost more than counters"})),
        ("reels", "LOOK", "short", sl("rhythm.shorts_go_to", ["youtube", "instagram"])),
        ("bait", "FIX", "pack", sp("pinned_comment", "Subscribe and comment to win a gift card. {link}")),
        ("bait", "FIX", "short", ss("cta.said", "Sub for sub? Subscribe and I will subscribe back.")),
        ("first-link", "FIX", "channel", lambda tmp: edit(tmp, CHANNEL, lambda d: d["links"].reverse())),
        ("first-link", "LOOK", "channel", lambda tmp: edit(tmp, CHANNEL, lambda d: d.update(links=d["links"][1:]))),
        ("access", "LOOK", "channel", sc("feature_access", "intermediate")),
        ("stage", "LOOK", "pack", drop(PACK, "stage")),
        ("stage", "LOOK", "pack", sp("stage", "lukewarm")),
        ("stage", "LOOK", "pack", both(sp("stage", "unaware"), sp("ask.said", "Book a call with us from the link in the description."))),
        ("stage", "LOOK", "calendar", sk("slots.3.stage", None)),
        ("rhythm", "LOOK", "calendar", sk("slots.5.date", "2027-02-20")),
        ("rhythm", "LOOK", "calendar", sk("slots.3.date", "2027-01-08")),
        ("shorts-count", "LOOK", "pack", lambda tmp: edit(tmp, PACK, lambda d: d.update(shorts=d["shorts"][:1]))),
        ("dashes", "FIX", "pack", sp("titles.2.text", "Kitchen remodel cost - where the money goes")),
        ("dashes", "FIX", "pack", sp("pinned_comment", "The checklist \u2014 free \u2014 is here: {link}")),
        ("dashes", "FIX", "short", ss("youtube.title", "Cabinets\u2013not counters")),
        ("names", "FIX", "pack", sp("description.body", "I learned this title method from " + "Think " + "Media.")),
        ("names", "FIX", "pack", sp("description.body", "Check your tags with " + "vid" + "IQ before you publish.")),
        ("retired", "FIX", "pack", sp("description.body", "People call Dana the Kitchen Whisperer.")),
        ("retired", "LOOK", "channel", sc("description", "We run the fastest remodel in town, most years.")),
        ("secret", "FIX", "pack", sp("pinned_comment", "Key pit-" + "a1b2c3d4-e5f6-7890" + " and the checklist: {link}")),
    ]


def checker_tests():
    yc = checker()
    tmp = Path(tempfile.mkdtemp())
    try:
        fresh(tmp)
        for cmd, name in sorted(FILES.items()):
            code, out, fx, lk = run_in(yc, tmp, [cmd, name])
            check("checker: the clean {} fixture has nothing to fix and nothing to look at".format(cmd), code == 0 and "0 to fix, 0 to look at." in out and not fx and not lk, out[-300:])
        code, out, fx, lk = run_in(yc, tmp, ["short", SHORT2])
        check("checker: the second clean Short is clean too", code == 0 and not fx and not lk, out[-300:])
        seen = set()
        for label, kind, cmd, change in cases():
            fresh(tmp)
            change(tmp)
            code, out, fx, lk = run_in(yc, tmp, [cmd, FILES[cmd]])
            got = fx if kind == "FIX" else lk
            seen.add((label, kind))
            check("checker: {} {} from a broken {} ({})".format(kind, label, cmd, len([x for x in RESULTS if x[0].startswith("checker: {} {} ".format(kind, label))]) + 1),
                  label in got and (code == 1) == bool(fx), (code, fx, lk))
        want = {(l, k) for l, f, lo, _ in yc.RULES for k, v in (("FIX", f), ("LOOK", lo)) if v}
        check("checker: every rule has a broken fixture that produces it, as a FIX or a LOOK exactly as the rules table says", seen == want,
              (sorted(want - seen), sorted(seen - want)))
        planned = {"pack", "short", "channel", "calendar", "reply", "title-length", "title-count", "description-length", "tags-length", "chapters", "thumbnail",
                   "banner", "handle", "links-count", "short-length", "promise", "health", "clickbait", "delivers", "first-30", "one-question", "disclosure",
                   "music", "link", "link-tag", "link-top", "one-ask", "link-claim", "link-access", "related", "cta-end", "stand-alone", "duplicate", "master",
                   "reels", "bait", "first-link", "access", "stage", "rhythm", "shorts-count", "dashes", "names", "retired", "secret", "after-no", "pushy",
                   "pasted", "brief"}
        check("checker: the labels are the plan's, less the reply and brief checks that later milestones add", set(yc.LABELS) == planned - LATER,
              (sorted(planned - LATER - set(yc.LABELS)), sorted(set(yc.LABELS) - planned)))
        for label in ("stage", "rhythm", "shorts-count", "access", "link-top", "one-ask", "link-access", "stand-alone"):
            row = next(r for r in yc.RULES if r[0] == label)
            check("checker: {} is a LOOK, never a FIX".format(label), not row[1] and row[2])

        # a pack check also checks the Shorts it lists
        fresh(tmp)
        edit(tmp, SHORT2, lambda d: d["cta"].update(said="The link is in the description."))
        code, out, fx, lk = run_in(yc, tmp, ["pack", PACK])
        check("checker: a pack check also checks the Shorts it lists, and says which one", code == 1 and "link-claim" in fx and "[{}-s2, the ask, said]".format(PID) in out, out[-300:])
        fresh(tmp)
        edit(tmp, PACK, lambda d: d["shorts"].append(PID + "-s9"))
        code, out, fx, lk = run_in(yc, tmp, ["pack", PACK])
        check("checker: a listed Short with no file yet is not an error", code == 0 and not fx, out[-300:])

        # the link, as pasted
        fresh(tmp)
        p = load(tmp, PACK)
        link = "https://example.com/checklist?utm_source=youtube&utm_medium=video&utm_campaign=P1&utm_content=" + PID
        pasted = yc.pasted_description(p)
        check("checker: the pasted description is the top, the body, then one chapter per line, with the tagged link in place of {link}",
              link in pasted.split("\n")[1] and "{link}" not in pasted and pasted.endswith("07:15 What to do first") and "\n00:00 What a kitchen remodel costs\n00:45 " in pasted, pasted[-200:])
        check("checker: the pinned comment carries the same tagged link", yc.pinned_comment(p).endswith(link))
        check("checker: the chosen title is the option the member picked", yc.chosen_title(p) == p["titles"][0]["text"] and yc.chosen_title(dict(p, title_pick=2)) == p["titles"][1]["text"])

        # the Business File supplies the retired lines; another file can be named
        fresh(tmp)
        (tmp / "other.md").write_text("- **Retired lines** (old): \"where the money goes\"\n", encoding="utf-8")
        code, out, fx, lk = run_in(yc, tmp, ["pack", PACK, "--file", "other.md"])
        check("checker: --file names another Business File for the retired lines", "retired" in fx, (fx, lk))
        (tmp / "BUILDROOM_BUSINESS_FILE.md").unlink()
        code, out, fx, lk = run_in(yc, tmp, ["pack", PACK])
        check("checker: no Business File in the folder is not an error", code == 0 and not fx, out[-200:])

        # text: every line of a file, read as a title
        fresh(tmp)
        (tmp / "youtube/lines.txt").write_text("What does a kitchen remodel cost?\nYou will get 500 leads from this video\nThe best remodel guide\n", encoding="utf-8")
        code, out, fx, lk = run_in(yc, tmp, ["text", "youtube/lines.txt"])
        check("checker: text reads each line, with its line number", code == 1 and fx == ["promise"] and lk == ["clickbait"] and "[line 2]" in out and "[line 3]" in out, out)

        # NEXT lines
        fresh(tmp)
        code, out, _, _ = run_in(yc, tmp, ["pack", PACK])
        check("checker: a clean pack's NEXT line is the page build command", re.search(r"^NEXT: Build the page: \S+ \S*yt_page\.py build {} youtube/Publish-{}\.html$".format(re.escape(PACK), PID), out, re.M) is not None, out[-300:])
        edit(tmp, PLAN, lambda d: d["rhythm"].update(shorts_go_to=["youtube", "instagram"]))
        code, out, _, lk = run_in(yc, tmp, ["short", SHORT1])
        check("checker: a clean Short with Instagram in the plan is sent to the Social Engine hand-off",
              code == 0 and "yt_page.py reel {}".format(SHORT1) in out and "'Write my Reel' in the Social Engine" in out and lk == ["reels"], out[-300:])
        (tmp / "youtube/handoff").mkdir()
        (tmp / "youtube/handoff/social-engine-{}-s1.md".format(PID)).write_text("x", encoding="utf-8")
        code, out, _, lk = run_in(yc, tmp, ["short", SHORT1])
        check("checker: once the hand-off file exists the reels LOOK is gone", code == 0 and not lk, out[-300:])
        edit(tmp, PACK, lambda d: d.update(stage=None))
        code, out, fx, lk = run_in(yc, tmp, ["pack", PACK])
        check("checker: LOOK lines never block: exit 0 and the page command still given", code == 0 and "stage" in lk and "yt_page.py build" in out and "Read each LOOK line with the member" in out, out[-300:])
    finally:
        shutil.rmtree(str(tmp), ignore_errors=True)


def limit_tests():
    yc = checker()
    tmp = Path(tempfile.mkdtemp())
    try:
        def labels(cmd, change):
            fresh(tmp)
            change(tmp)
            _, out, fx, lk = run_in(yc, tmp, [cmd, FILES[cmd]])
            return fx, lk

        def title(n):
            return ("What a kitchen remodel costs " + "x" * 200)[:n]
        fx, _ = labels("pack", setter(PACK, "titles.0.text", title(100)))
        check("limit: a title of 100 characters passes", "title-length" not in fx, fx)
        fx, _ = labels("pack", setter(PACK, "titles.0.text", title(101)))
        check("limit: a title of 101 characters is a FIX", "title-length" in fx, fx)
        fresh(tmp)
        base = len(yc.pasted_description(load(tmp, PACK))) - len(load(tmp, PACK)["description"]["body"])
        for n, bad in ((5000, False), (5001, True)):
            fx, _ = labels("pack", setter(PACK, "description.body", ("Where the money goes. " * 400)[:n - base - 1] + "."))
            fresh(tmp)
            edit(tmp, PACK, lambda d: d["description"].update(body=("Where the money goes. " * 400)[:n - base - 1] + "."))
            check("limit: a pasted description of {} characters {}".format(n, "is a FIX" if bad else "passes"),
                  len(yc.pasted_description(load(tmp, PACK))) == n and ("description-length" in fx) == bad, (len(yc.pasted_description(load(tmp, PACK))), fx))
        for n, bad in ((500, False), (501, True)):
            tags = ["kitchen"] * 62 + ["k" * (n - 62 * 8)]
            fx, _ = labels("pack", setter(PACK, "tags", tags))
            check("limit: {} characters of tags {}".format(n, "are a FIX" if bad else "pass"), len(",".join(tags)) == n and ("tags-length" in fx) == bad, (len(",".join(tags)), fx))
        fx, _ = labels("pack", lambda t: edit(t, PACK, lambda d: d.update(chapters=d["chapters"][:3], titles=[dict(x, pays_at="00:00") for x in d["titles"]])))
        check("limit: three chapters pass", "chapters" not in fx, fx)
        fx, _ = labels("pack", lambda t: edit(t, PACK, lambda d: d.update(chapters=d["chapters"][:2])))
        check("limit: two chapters are a FIX", "chapters" in fx, fx)
        fx, _ = labels("pack", setter(PACK, "chapters.1.at", "00:09"))
        check("limit: a 9-second chapter is a FIX", "chapters" in fx, fx)
        fx, _ = labels("pack", setter(PACK, "chapters.1.at", "00:10"))
        check("limit: a 10-second chapter passes", "chapters" not in fx, fx)
        fx, _ = labels("pack", setter(PACK, "chapters.2.at", "00:30"))
        check("limit: chapter times that go down are a FIX", "chapters" in fx, fx)
        fx, _ = labels("pack", lambda t: edit(t, PACK, lambda d: d["chapters"].append({"at": "1:02:03", "label": "A long talk, later"})))
        check("limit: a chapter written H:MM:SS is read", "chapters" not in fx, fx)

        def thumb(w, h, size=None, kind=png, name="youtube/thumb.png"):
            return lambda t: (kind(t / name, w, h, size) if kind is png else kind(t / name, w, h), edit(t, PACK, lambda d: d["thumbnail"].update(file=name)))
        fx, lk = labels("pack", thumb(640, 360))
        check("limit: a 640-wide 16:9 thumbnail passes, with a LOOK for its size", "thumbnail" not in fx and "thumbnail" in lk, (fx, lk))
        fx, lk = labels("pack", thumb(639, 360))
        check("limit: a 639-wide thumbnail is a FIX", "thumbnail" in fx, fx)
        fx, lk = labels("pack", thumb(1280, 720))
        check("limit: a 1280 x 720 thumbnail passes with no LOOK", "thumbnail" not in fx and "thumbnail" not in lk, (fx, lk))
        fx, lk = labels("pack", thumb(3840, 2160, kind=jpeg, name="youtube/thumb.jpg"))
        check("limit: a JPG thumbnail is read from its header", "thumbnail" not in fx and "thumbnail" not in lk, (fx, lk))
        fx, lk = labels("pack", thumb(1280, 720, 50 * 1024 * 1024))
        check("limit: a thumbnail of exactly 50 MB passes", "thumbnail" not in fx, fx)
        fx, lk = labels("pack", thumb(1280, 720, 50 * 1024 * 1024 + 1))
        check("limit: a thumbnail of 50 MB plus one byte is a FIX", "thumbnail" in fx, fx)
        fx, lk = labels("pack", lambda t: (png(t.parent / "outside-thumb.png", 1280, 720), edit(t, PACK, lambda d: d["thumbnail"].update(file="../outside-thumb.png"))))
        (tmp.parent / "outside-thumb.png").unlink()
        check("limit: a thumbnail file outside the folder is refused", "thumbnail" in fx, fx)
        fx, lk = labels("short", setter(SHORT1, "seconds", 180))
        check("limit: a 180-second Short passes, with a LOOK for its length", "short-length" not in fx and "short-length" in lk, (fx, lk))
        fx, lk = labels("short", setter(SHORT1, "seconds", 181))
        check("limit: a 181-second Short is a FIX", "short-length" in fx, fx)
        for sec, look in ((29, True), (30, False), (60, False), (61, True)):
            fx, lk = labels("short", setter(SHORT1, "seconds", sec))
            check("limit: a {}-second Short {}".format(sec, "gets a LOOK" if look else "is in the usual range"), ("short-length" in lk) == look and "short-length" not in fx, (fx, lk))
        fx, lk = labels("short", setter(SHORT1, "ratio", "1:1"))
        check("limit: a square Short passes", "short-length" not in fx, fx)
        for handle, bad in (("@" + "a" * 30, False), ("@" + "a" * 31, True), ("@ab", True), ("@abc", False), ("@dana_sample.kitchens-1", False), ("@dana-", True), ("@dana sample", True)):
            fx, _ = labels("channel", setter(CHANNEL, "handle", handle))
            check("limit: the handle {!r} {}".format(handle if len(handle) < 20 else handle[:4] + "... ({} characters)".format(len(handle) - 1), "is a FIX" if bad else "passes"), ("handle" in fx) == bad, fx)
        fx, _ = labels("channel", lambda t: edit(t, CHANNEL, lambda d: d.update(links=d["links"][:1] + d["links"][1:] * 13)))
        check("limit: 14 channel links pass", "links-count" not in fx, fx)
        fx, _ = labels("channel", lambda t: edit(t, CHANNEL, lambda d: d.update(links=d["links"][:1] + d["links"][1:] * 14)))
        check("limit: 15 channel links are a FIX", "links-count" in fx, fx)
        fx, lk = labels("channel", lambda t: (png(t / "youtube/banner.png", 2560, 1440), edit(t, CHANNEL, lambda d: d["banner"].update(file="youtube/banner.png"))))
        check("limit: a 2560 x 1440 banner passes with no LOOK", "banner" not in fx and "banner" not in lk, (fx, lk))
        fx, lk = labels("channel", lambda t: (png(t / "youtube/banner.png", 2560, 1440, 6 * 1024 * 1024 + 1), edit(t, CHANNEL, lambda d: d["banner"].update(file="youtube/banner.png"))))
        check("limit: a banner over 6 MB is a FIX", "banner" in fx, fx)
        check("limit: the numbers are the ones in platform-facts.md", (yc.TITLE_MAX, yc.DESCRIPTION_MAX, yc.TAGS_MAX, yc.SHORT_MAX_SECONDS, yc.LINKS_MAX) == (100, 5000, 500, 180, 14)
              and all(x in rd(REF / "platform-facts.md") for x in ("at most 100 characters, a description 5,000, and tags 500", "up to 3 minutes", "up to 14", "at most 50 MB", "2048 x 1152", "3 to 30 characters")))
    finally:
        shutil.rmtree(str(tmp), ignore_errors=True)


def contract_tests():
    """The output contract and the path guards, through the real command line."""
    tmp = Path(tempfile.mkdtemp())
    try:
        fresh(tmp)
        code, out = cli(["pack", PACK], tmp)
        check("contract: a clean pack prints '0 to fix', exactly one NEXT line, exit 0", code == 0 and "0 to fix, 0 to look at." in out and len(re.findall(r"^NEXT: ", out, re.M)) == 1, out)
        edit(tmp, PACK, lambda d: (d.update(titles=[{"text": "You will get 1,000 subscribers - guaranteed"}], stage=None, shorts=[]), d["thumbnail"].update(words="One two three four five", delivers=""),
                                   d["first_30"].update(words="Hey guys, welcome back."), d["description"]["link"].update(url="http://example.com"), d.pop("pillar"), d["disclosure"].pop("music")))
        code, out = cli(["pack", PACK], tmp)
        lines = [l for l in out.splitlines() if l.startswith(("FIX: ", "LOOK: "))]
        total = re.search(r"^(\d+) to fix, (\d+) to look at\.$", out, re.M)
        kinds = [l.split(":")[0] for l in lines]
        check("contract: at most 7 lines shown, FIX before LOOK, with the true totals", len(lines) == 7 and kinds == sorted(kinds) and total is not None
              and int(total.group(1)) > 7 and "more to fix, shown once these are done." in out and "more to look at." in out, out)
        check("contract: each line reads 'label: what to do [where]'", all(re.match(r"^(?:FIX|LOOK): [a-z0-9-]+: .+ \[[^\]]+\]$", l) for l in lines), lines)
        check("contract: something to fix is exit 1, with exactly one NEXT line that says to check again", code == 1 and len(re.findall(r"^NEXT: ", out, re.M)) == 1
              and re.search(r"^NEXT: Fix each FIX line, then run: \S+ \S*yt_check\.py pack ", out, re.M) is not None, out[-300:])
        for args, what in ((["nonsense"], "an unknown command"), ([], "no command"), (["pack"], "no file"), (["pack", PACK, PACK], "two files"),
                           (["pack", "youtube/packs/none.json"], "a missing file"), (["pack", PACK, "--plan"], "an option with no file"),
                           (["pack", PACK, "--yes"], "an unknown option")):
            code, out = cli(args, tmp)
            check("contract: {} is exit 2 with one NEXT line".format(what), code == 2 and len(re.findall(r"^NEXT: ", out, re.M)) == 1 and "Traceback" not in out, out[-200:])
        (tmp / "youtube/broken.json").write_text("{not json", encoding="utf-8")
        (tmp / "youtube/list.json").write_text("[1, 2]", encoding="utf-8")
        for name in ("youtube/broken.json", "youtube/list.json"):
            code, out = cli(["pack", name], tmp)
            check("contract: {} is refused plainly, exit 2".format(name), code == 2 and "Traceback" not in out and "NEXT:" in out, out[-200:])
        code, out = cli(["version"], tmp)
        check("contract: version prints 'YouTube Engine scripts 1.0'", code == 0 and out.startswith("YouTube Engine scripts 1.0\n") and len(re.findall(r"^NEXT: ", out, re.M)) == 1, out)
        check("contract: SKILL.md names the same scripts version", "Scripts version: **1.0**" in rd(SK / "SKILL.md") and "`YouTube Engine scripts 1.0`" in rd(SK / "SKILL.md"))
        yc = checker()
        code, out = cli(["rules"], tmp)
        first = out.splitlines()[0] if out else ""
        check("contract: rules starts by saying it is a backstop behind the session's own rules", code == 0 and first == yc.BACKSTOP and "session's own rules come first" in first)
        rows = {m.group(1): (m.group(2), m.group(3)) for m in re.finditer(r"^([a-z0-9-]+) \[([A-Z; ]+)\]: .*\(([^()]*(?:\([^()]*\)[^()]*)*)\)$", out, re.M)}
        check("contract: rules prints every label with FIX or LOOK and where it comes from", set(rows) == set(yc.LABELS)
              and all(k in ("FIX", "LOOK", "FIX; LOOK") and src.strip() for k, src in rows.values()), sorted(set(yc.LABELS) - set(rows)))
        check("contract: rules says what the checker cannot see, and that the text rules read English only",
              all(x in out for x in yc.CANNOT_SEE) and yc.ENGLISH in out and len(re.findall(r"^NEXT: ", out, re.M)) == 1)

        # path guards: only files inside the member's folder, never .env, a key-like name, a hidden folder or a link out
        fresh(tmp)
        outside = tmp.parent / "outside-pack.json"
        shutil.copy(str(tmp / PACK), str(outside))
        code, out = cli(["pack", str(outside)], tmp)
        check("guard: a file outside the folder is refused", code == 2, out[-200:])
        outside.unlink()
        shutil.copy(str(tmp / PACK), str(tmp / "my-api-key.json"))
        shutil.copy(str(tmp / PACK), str(tmp / ".env"))
        (tmp / ".hidden").mkdir()
        shutil.copy(str(tmp / PACK), str(tmp / ".hidden/pack.json"))
        for name in ("my-api-key.json", ".env", ".hidden/pack.json", "youtube/../.env"):
            code, out = cli(["pack", name], tmp)
            check("guard: {} is refused".format(name), code == 2 and "Traceback" not in out, out[-200:])
        for flag in ("--file", "--channel", "--plan", "--log"):
            code, out = cli(["pack", PACK, flag, ".env"], tmp)
            check("guard: {} .env is refused".format(flag), code == 2, out[-200:])
        try:
            os.symlink(str(tmp.parent), str(tmp / "youtube/out"))
            (tmp.parent / "linked-pack.json").write_text((tmp / PACK).read_text(encoding="utf-8"), encoding="utf-8")
            code, out = cli(["pack", "youtube/out/linked-pack.json"], tmp)
            check("guard: a link that leaves the folder is refused", code == 2, out[-200:])
            (tmp.parent / "linked-pack.json").unlink()
            os.link(str(tmp / ".env"), str(tmp / "youtube/copy.json"))
            code, out = cli(["pack", "youtube/copy.json"], tmp)
            check("guard: a second name for another file is refused", code == 2, out[-200:])
        except (OSError, NotImplementedError):
            print("SKIP  guard: links cannot be made on this computer")
    finally:
        shutil.rmtree(str(tmp), ignore_errors=True)


def net_shape_tests():
    yc = checker()
    check("net: at least 25 clear lines, 25 borderline lines and 25 honest lines", min(len(FIX_LINES), len(LOOK_LINES), len(HONEST_LINES)) >= 25,
          (len(FIX_LINES), len(LOOK_LINES), len(HONEST_LINES)))
    for line in FIX_LINES:
        f, l = yc.text_problems(line, "t", "title")
        check("net: a clear promise or trick is a FIX: {!r}".format(line), bool(f) and {x[0] for x in f} <= {"promise", "clickbait", "health", "bait"}, (f, l))
    for line in LOOK_LINES:
        f, l = yc.text_problems(line, "t", "title")
        check("net: a borderline line is a LOOK and never a FIX: {!r}".format(line), not f and l and {x[0] for x in l} <= {"promise", "clickbait", "health"}, (f, l))
    for line in HONEST_LINES:
        f, l = yc.text_problems(line, "t", "title")
        check("net: an honest line passes clean: {!r}".format(line), not f and not l, (f, l))
    f, l = yc.text_problems("STOP paying for HVAC twice", "t", "body")
    check("net: superlatives and capitals are read in titles, not in body text", not f and not l, (f, l))
    f, l = yc.text_problems("The remodel checklist: https://example.com/a--b?utm_content=2027-01-05-kitchen-remodel-cost-and-more-words", "t", "body", skip=())
    check("net: a web address is not read as a dash or a key", not f and not l, (f, l))


def known_miss_tests():
    yc = checker()
    doc = yc.__doc__
    check("known misses: the docstring says what the checker cannot see", "What this checker cannot see" in doc and "read English only" in doc)
    for line in KNOWN_MISSES:
        f, l = yc.text_problems(line, "t", "thumb" if "chef" in line else "title")
        check("known miss: passes, and is printed in the docstring: {!r}".format(line), not f and not l and line in doc, (f, l, line in doc))
    a = {"id": "a", "from": "x", "hook": {"said": "Cabinets eat a third of the budget."}, "beats": ["Boxes, doors and fitting add up"], "on_screen": ["A third"]}
    b = {"id": "b", "from": "x", "hook": {"said": "The priciest part of a kitchen is where you store plates."}, "beats": ["Storage costs more than stone"], "on_screen": ["Storage"]}
    fx, lk = [], []
    yc.check_duplicates([("a", a), ("b", b)], fx, lk)
    check("known miss: two Shorts that make the same point in different words pass", not fx and not lk and "same point in different words" in doc, (fx, lk))
    vp = rd(REF / "video-pack.md")
    check("known misses: video-pack.md says the same in plain words", "**What the checker cannot see.**" in vp and "in English only" in vp
          and "A promise in new wording can pass" in vp and "it reads the brief, not the image" in vp)
    check("known misses: the session's own rules come first", "A clean run does not make a pack good" in vp and "A clean run does not make a pack good" in doc)


def stage_reference_tests():
    yc = checker()
    ts, sk = rd(REF / "topic-system.md"), rd(SK / "SKILL.md")
    sec = dict(sections(ts)).get("## 5. The awareness stage: who each video is for")
    body = "\n".join(sec or [])
    check("stages: topic-system.md names Schwartz and all five stages", sec is not None and "Eugene Schwartz" in body
          and all("| {} |".format(x) in body for x in ("Unaware", "Problem-aware", "Solution-aware", "Product-aware", "Most aware")))
    check("stages: the table has the siblings' five columns", "| Stage | Where the viewer is | The video leads with | What they need to come to believe | Fits |" in body)
    check("stages: most organic reach is cold, and the mix is a starting point, not a rule", "**Most organic reach is cold.**" in body and "**The mix, a starting point, not a rule:**" in body)
    check("stages: the one stage question, and never block",
          "Where do most of your buyers start: they don't know they have the problem, they know the problem, they're comparing solutions, "
          "they know you, or they're ready to buy?" in body and "never block on it" in body and "Ideal Client Avatar" in body)
    check("stages: a target stage on every planned video, and the rule is a LOOK", "**Each planned video carries a target stage:**" in body
          and "a LOOK and never a FIX" in body and "a target stage on every planned video" in sk and "an empty stage never blocks" in sk)
    import importlib.util
    spec = importlib.util.spec_from_file_location("social_check", str(ROOT / "skills/buildroom-social-engine/scripts/social_check.py"))
    social = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(social)
    check("stages: the same five values as the Social Engine's checker", tuple(yc.STAGES) == tuple(social.STAGES) and all("`{}`".format(s) in body for s in yc.STAGES), yc.STAGES)
    theirs = dict(sections(rd(ROOT / "skills/buildroom-social-engine/references/content-system.md"))).get("## 12. The awareness stage: who each post is for") or []
    col = lambda lines: [r.split("|")[4].strip() for r in lines if r.startswith("| ") and not r.startswith("| Stage") and not r.startswith("|---")]  # noqa: E731
    check("stages: the belief to move at each stage is worded as the Social Engine words it", len(col(sec or [])) == 5 and col(sec or []) == col(theirs), col(sec or []))
    check("stages: Schwartz is credited in source-credit.md", "Eugene Schwartz" in rd(REF / "source-credit.md"))


def reference_tests():
    """The M2 references say what the checker does, and carry no loose platform claim."""
    yc = checker()
    vp, sh, cp, ts = (rd(REF / n) for n in ("video-pack.md", "shorts.md", "channel-playbook.md", "topic-system.md"))
    for name, text in (("video-pack.md", vp), ("shorts.md", sh), ("channel-playbook.md", cp), ("topic-system.md", ts)):
        check("reference: {} says when it was last checked and how facts are tagged".format(name), "Last checked December 2026" in text and "`platform-facts.md` explains the tags" in text)
    claim = re.compile(r"\b(?:YouTube|TikTok|Instagram|Meta|Google)(?:'s)?(?:\s+(?:may|can|will|does|now|also|itself))?\s+(?:says|said|shows|caps|ranks|rewards|boosts|"
                       r"penaliz\w+|favors|limits|demotes|recommends|prioritiz\w+|holds?\s+back|counts|pushes|treats|allows|lets|requires|needs|prefers|hides|removes|bans)\b")
    for name, text in (("video-pack.md", vp), ("shorts.md", sh), ("channel-playbook.md", cp), ("topic-system.md", ts)):
        loose = [l.strip()[:80] for l in text.splitlines() if claim.search(l) and not SOURCE_TAG.search(l) and "platform-facts.md" not in l and "safety.md" not in l]
        check("reference: platform claims point at their evidence: {}".format(name), not loose, loose[:3])
    required = re.search(r"\*\*Required:\*\* (.*)", vp).group(1)
    check("video-pack.md: names the pack's required fields, the structures and the styles",
          all("`{}`".format(k) in required for k in ("id", "kind", "status", "publish_date", "pillar", "question", "structure", "style", "titles", "thumbnail",
                                                     "first_30", "chapters", "description", "pinned_comment", "end_screen", "ask", "disclosure"))
          and all("`{}`".format(s) in vp for s in yc.STRUCTURES + yc.STYLES))
    check("video-pack.md: the disclosure sheet is answered every time, and the brief has eight headings",
          "Asked every time, one question at a time, never filled in from the last video" in vp and len(re.findall(r"^\d\. \*\*", vp.split("## 5. The brief for the Video Director")[1], re.M)) == 8)
    check("video-pack.md: {link} is one link, tagged the same way everywhere", "**`{link}`**" in vp and "`utm_source=youtube`" in vp and "`utm_content` (the pack id)" in vp)
    check("video-pack.md: no default privacy level", "`ghl.privacy` has no default" in vp)
    labels = set(re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+)*)`", vp + sh + cp + ts)) & (set(yc.LABELS) | LATER)
    check("references: every rule label they name is a real one, and most rules are named", labels <= set(yc.LABELS) and len(labels) >= 25, sorted(labels))
    required = re.search(r"\*\*Required:\*\* (.*)", sh).group(1)
    check("shorts.md: names the Short's required fields",
          all("`{}`".format(k) in required for k in ("id", "kind", "from", "seconds", "ratio", "point", "hook", "beats", "cta", "related_video", "youtube", "disclosure")))
    check("shorts.md: Shorts first, Reels through the Social Engine, TikTok only if the buyers are there",
          "**YouTube Shorts first:**" in sh and "**Instagram Reels second,**" in sh and "**TikTok only when the Business File says the buyers are there.**" in sh
          and "the Social Engine writes the caption and the cover" in sh)
    check("shorts.md: one clean master, never a download from another app, and never a clickable link claimed",
          "Never download a video from one app to post it on another" in sh and '"link in the description"' in sh and "The two honest routes are the related video and the first link on the channel page" in sh)
    check("shorts.md: whether Shorts help or hurt is not settled, and TikTok's tap paths are not stated", "is not settled" in sh and "confirm on your screen" in sh)
    check("channel-playbook.md: feature access first, the opt-in link first, and unconfirmed paths left to the member's screen",
          "## 1. Feature access first" in cp and "## 5. Links, with the opt-in first" in cp and cp.count("confirm on your screen") >= 3 and "Settings, then Channel, then Feature eligibility" in cp)
    required = re.search(r"- Required: (.*)", cp).group(1)
    check("channel-playbook.md: names the channel file's required fields",
          all("`{}`".format(k) in required for k in ("handle", "name", "who_for", "feature_access", "description", "links", "one_link")))
    check("topic-system.md: search first, one question per video, the honest timeline and the rhythm",
          "## 1. Search first" in ts and "## 4. One question per video" in ts and "plan on 6 to 12 months and 30 to 50 videos before judging" in ts
          and "Nothing here promises a result" in ts and "every two weeks rather than stopping" in ts and "Never push, and never offer an avatar" in ts)
    check("topic-system.md: the cadence is a word and weeks are ISO weeks", "`weekly` or `every-two-weeks`" in ts and "`2027-W01`" in ts)
    check("topic-system.md: a podcast is a light mention only", "## 10. An existing podcast (a light mention)" in ts and "does not help start a podcast" in ts)
    # the JSON examples in the references are real files the checker accepts
    tmp = Path(tempfile.mkdtemp())
    try:
        fresh(tmp)
        for name, text, cmd, target in (("channel-playbook.md", cp, "channel", CHANNEL), ("topic-system.md", ts, "calendar", CALENDAR)):
            blocks = [json.loads(b) for b in re.findall(r"```json\n(\{.*?\})\n```", text, re.S)]
            check("reference: the JSON examples in {} parse".format(name), len(blocks) >= 1, len(blocks))
            if cmd == "channel":
                save(tmp, target, blocks[-1])
                code, out, fx, lk = run_in(yc, tmp, [cmd, target])
                check("reference: the channel example passes the checker", code == 0 and not fx, out[-300:])
        for name, text in (("video-pack.md", vp), ("shorts.md", sh)):
            blocks = re.findall(r"```json\n(.*?)\n```", text, re.S)
            ok = all(isinstance(json.loads(b if b.lstrip().startswith("{") else "{" + b + "}"), dict) for b in blocks)
            check("reference: the JSON examples in {} parse".format(name), blocks and ok, len(blocks))
        fixture = load(tmp, PACK)
        example = json.loads(re.findall(r"```json\n(\{.*?\})\n```", vp, re.S)[0])
        check("reference: the pack example and the clean fixture have the same fields", set(example) == set(fixture), set(example) ^ set(fixture))
        example = json.loads(re.findall(r"```json\n(\{.*?\})\n```", sh, re.S)[0])
        check("reference: the Short example and the clean fixture have the same fields", set(example) == set(load(tmp, SHORT1)), set(example) ^ set(load(tmp, SHORT1)))
    finally:
        shutil.rmtree(str(tmp), ignore_errors=True)
    for p in sorted((FIX / "youtube").rglob("*.json")):
        t = rd(p)
        urls = re.findall(r"https?://[^\s\"]+", t)
        check("fixture {}: made-up names and example.com addresses only".format(p.name), all(re.match(r"https://(?:example\.com|www\.youtube\.com/@madeupkitchens)", u) for u in urls)
              and not DASH_CHARS.search(t) and not STUDIO.search(t), urls[:3])


def no_network_tests():
    banned = {"urllib", "http", "socket", "ssl", "ftplib", "smtplib", "subprocess", "webbrowser", "requests"}
    found = sorted(p.name for p in SCRIPTS.glob("*.py"))
    check("scripts: the ones built so far are there, and nothing else", found == sorted(SCRIPT_FILES), found)
    for p in sorted(SCRIPTS.glob("*.py")):
        if p.name in NET:
            continue
        tree = ast.parse(rd(p))
        used = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                used |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                used.add((node.module or "").split(".")[0])
        check("no network: {} imports nothing that goes online or starts a program".format(p.name), not (used & banned), sorted(used & banned))


def python39_tests():
    for p in sorted(SCRIPTS.glob("*.py")) + [HERE / "run_tests.py"]:
        try:
            ast.parse(rd(p), feature_version=(3, 9))
            ok, why = True, ""
        except SyntaxError as e:
            ok, why = False, str(e)
        check("Python 3.9: {} parses".format(p.name), ok, why)
        t = rd(p)
        if p.parent == SCRIPTS:
            check("house standards: {} carries VERSION 1.0, writes no bytecode, prints UTF-8 and says py on Windows".format(p.name),
                  'VERSION = "1.0"' in t and "sys.dont_write_bytecode = True" in t and 'reconfigure(encoding="utf-8", errors="replace")' in t
                  and 'PY = "py" if os.name == "nt" else "python3"' in t)
            shame = re.findall(r"\b(?:overdue|behind(?! the session| these rules)|missed|failed)\b", t, re.I)
            check("calm voice: {} never says overdue, behind, missed or failed".format(p.name), not shame, shame)


def main():
    folder_tests()
    front_matter_tests()
    shared_tests()
    house_rule_tests()
    source_tag_tests()
    safety_tests()
    business_file_tests()
    counted_tests()
    checker_tests()
    limit_tests()
    contract_tests()
    net_shape_tests()
    known_miss_tests()
    stage_reference_tests()
    reference_tests()
    no_network_tests()
    python39_tests()
    failed = [n for n, ok in RESULTS if not ok]
    print("\n{}/{} checks passed".format(len(RESULTS) - len(failed), len(RESULTS)))
    for n in failed:
        print("FAILED  " + n)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
