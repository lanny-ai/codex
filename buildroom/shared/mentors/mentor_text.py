#!/usr/bin/env python3
"""Mentor tools text checker: reads a page, a draft or an instruction file for the hard wording rules.

It is a backstop behind the rules in references/mentor-rules.md. It reads for patterns; it does not judge whether a plan
is wise. A clean run does not make a page good.

Commands:
  python3 mentor_text.py check FILE [--kind page|skill|words] [--run RUN.json] [--tool SLUG] [--lang en|es]
        FILE is a page.json, a text draft or a markdown file. A folder holding page.json and run.json is read as both.
        With a run file the page is also held against the person's own answers: the if-then line, dates, the done-when,
        the credit lines, what was assumed, generic lines, stop goals and numbers.
  python3 mentor_text.py screen --words-file F     reads one answer for signs that the exercise should stop
  python3 mentor_text.py handoff --words-file F    one plain line for Command Day from {"task", "block", "payoff"}
  python3 mentor_text.py version

Output: FIX lines (must change), then LOOK lines (read again), then the totals, then exactly one NEXT line. Each line reads
"label: what to do [where]". Exit 0 when nothing is left to fix, 1 when something must be fixed, 2 when the command itself
is wrong. The screen prints LOOK lines only, so no label about a hard moment is ever counted as a fault.

The other mentor scripts import this file for the shared rules, so keep it beside them.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
import argparse, json, os, re  # noqa: E402
from pathlib import Path  # noqa: E402

# Every mentor script carries this same version.
VERSION = "1.0"
PY = "py" if os.name == "nt" else "python3"
SHOWN = 12  # lines printed at once

# --- the wording rules -------------------------------------------------------------------------------------------------

I = re.I
DASH = re.compile("[\u2012-\u2015\u2212]|(?<=\\S) -{1,3} (?=\\S)")
QUOTED = re.compile("\"([^\"\n]+)\"|\u201c([^\u201d\n]+)\u201d")
MENTOR = r"(?:Brian\s+Tracy|Jack\s+Canfield|T\.\s*Harv\s+Eker|Harv\s+Eker|Brian|Tracy|Jack|Canfield|Harv|Eker)"
BOOK_TITLES = re.compile(r"Eat That Frog!|Goals!|No Excuses!")  # a title may keep its own exclamation mark
PHONE = re.compile(r"\+\d[\d\s().-]{7,}\d|\(?\b\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}\b|(?<![\d-])\b\d{3}[.-]\d{4}\b(?![\d-])|"
                   r"\b(?:call|text|dial|llama\s+al?|marca(?:\s+al?)?)\s+(?:911|999|112|111|000)\b", I)
# A private path, a transcript file name, an email address. Written so this file never matches its own rules.
PRIVATE = re.compile(r"/home/\w+|/Users/\w+|\b[A-Za-z]:\\\\\w+|\bknowledge/[\w-]+|\b[\w-]*transcripts?/|"
                     r"\b\d{4}-\d{2}-\d{2}-[\w-]+\.(?:md|txt|json)\b|[\w.+-]+@[\w-]+\.[a-z]{2,}", I)
# Words the second brand build blocks or rewords badly. Written with classes so this file never spells them.
STUDIO = re.compile(r"\bm[e]mber(?:s|ship)?\b|\bw[e]eks?\s+[1-4]\b|\br[e]st\s+of\s+the\s+year\b|\bo[f]fice\s+hours\b|\bh[o]t\s+seat\b", I)

RULES = [
    ("promise", "Take out the promised result. Say what the step is and why it matters, never what it will bring.", re.compile(
        r"\bguarantee[ds]?\b|\byou(?:'ll|\s+will)\s+(?:get|make|earn|double)\b|\bwill\s+transform\b|\bworks\s+every\s+time\b|"
        r"\bproven\b|\bscience\s+says\b|\bclinically\b|\bdouble\s+your\s+income\b|"
        r"\bgarantizad[oa]s?\b|\bvas\s+a\s+ganar\b|\bcomprobad[oa]s?\b|\bfunciona\s+siempre\b", I)),
    ("claim", "Take out the claim. The research behind these tools does not support it.", re.compile(
        r"\b(?:yale|harvard)\b[^.\n]{0,80}\b(?:goals?|study|estudio|metas?)\b|"
        r"\b(?:3|97)\s*(?:percent|%|por\s+ciento)[^.\n]{0,80}\b(?:goals?|metas?)\b|\b(?:goals?|metas?)\b[^.\n]{0,80}\b(?:3|97)\s*(?:percent|%|por\s+ciento)|"
        r"\b42\s*(?:percent|%|por\s+ciento)|"
        r"\b(?:takes?|only|toma|solo)\s+21\s+(?:days|d[i\u00ed]as)\b|\b21\s+(?:days\s+to|d[i\u00ed]as\s+para)\b|\b21[- ]day\s+(?:habit|rule)\b|"
        r"\b100\s*(?:percent|%|por\s+ciento)\s+respons[ai]ble\b|\byou\s+(?:created|attracted)\s+(?:this|that|it)\b|\bt[u\u00fa]\s+(?:creaste|atrajiste)\s+esto\b|"
        r"\bno\s+victims\b|\bno\s+hay\s+v[i\u00ed]ctimas\b|\blaw\s+of\s+attraction\b|\bley\s+de\s+(?:la\s+)?atracci[o\u00f3]n\b|"
        r"\bthe\s+universe\s+(?:will|wants|rewards|responds|sends|knows)\b|\bshows?\s+the\s+universe\b|\bel\s+universo\s+(?:va\s+a|te|quiere)\b|"
        r"\b34\s+(?:times|veces)\b|\b23\s+(?:minutes|minutos)\b|"
        r"\b(?:get|getting|wake|waking)\s+up\s+(?:at|by|before)\s+(?:5|five|6|six)\b|\bsuccessful\s+people\b[^.\n]{0,60}\b5\s*a\.?\s?m\b|"
        r"\bmornings?\s+(?:are|is)\s+the\s+best\s+time\b|\blas\s+ma[n\u00f1]anas\s+son\s+(?:el\s+|la\s+)?mejor\b|"
        r"\b92\s*(?:percent|%|por\s+ciento)|\b8\s*(?:percent|%)\s+of\s+people\b|"
        r"\bnever\s+(?:quit|give\s+up)\b|\bwinners\s+never\b|\bnunca\s+te\s+rindas\b|"
        r"\bmost\s+people\s+will\s+say\s+yes\b|\bla\s+mayor[i\u00ed]a\s+dir[a\u00e1]\s+que\s+s[i\u00ed]\b|\bthink\s+positive\b|\bpiensa\s+en\s+positivo\b|"
        r"\b(?:help|helps|treat|treats|cure|cures|heal|heals)\s+(?:with\s+)?(?:your\s+)?(?:depression|anxiety|trauma)\b", I)),
    ("voice", "Take out the words put in the mentor's mouth. Teach the idea in plain words and name the source.", re.compile(
        r"\b" + MENTOR + r"\s+(?:says|said|told|tells|would\s+tell\s+you|dice|dijo)\b[^.\n\"\u201c]{0,40}[\"\u201c]|"
        r"\bI,\s*(?:Brian|Jack|Harv)\b|\bas\s+(?:Brian|Jack|Harv)(?:\s+\w+)?,?\s+I\b")),
    ("streak", "Say what was kept, never what was lost: days done, with no word about a broken run.", re.compile(
        r"\b(?:broke|lost|break|lose)\s+your\s+streak\b|\bstreak\s+(?:reset|is\s+over|ended|broken)\b|\bback\s+to\s+zero\b|\byou\s+failed\b|"
        r"\bday\s+0\b|\bdays\s+done:\s*0\b|\b(?:rompiste|perdiste)\s+tu\s+racha\b|\bfallaste\b|\bde\s+vuelta\s+a\s+cero\b", I)),
    ("blame", "Say it without blame. Name what to do next, never whose doing it was.", re.compile(
        r"\bwhat\s+I\s+did\s+wrong\b|\byour\s+(?:own\s+)?fault\b|\byou\s+(?:allowed|caused|deserved)\b|"
        r"\btu\s+culpa\b|\blo\s+que\s+hice\s+mal\b|\bte\s+lo\s+merec[i\u00ed]as\b", I)),
    ("advice", "Take out the advice. Record the decision in the person's own words and name who to talk to.", re.compile(
        r"(?i:\byou\s+should\s+(?:invest|divorce|leave\s+(?:him|her|your\s+(?:husband|wife|spouse|partner)))\b|\bbuy\s+(?:stocks|crypto|bitcoin)\b|"
        r"\btax[- ]deductible\b|\byou\s+(?:should|can|could)\s+sue\b|\bsue\s+(?:him|her|them)\b|"
        r"\bdeber[i\u00ed]as\s+(?:invertir|divorciarte|dejarl[oa])\b|\bcompra\s+acciones\b|\bdeducible\s+de\s+impuestos\b)|"
        r"\b[Ff]ire\s+(?!The\b|Your\b|A\b|An\b|Them\b)[A-Z][a-z]+\b")),
    ("hype", "Take out the praise and the hype. Plain words, no exclamation mark.", re.compile(
        r"\bamazing\b|\bawesome\b|\byou(?:'ve|\s+have)\s+got\s+this\b|\bgreat\s+(?:answer|job|question|work)\b|"
        r"\bincre[i\u00ed]ble\b|\bt[u\u00fa]\s+puedes\b|\bexcelente\s+respuesta\b", I)),
    ("affirm", "Take out the line that tells the reader what to repeat about themselves.", re.compile(
        r"\b(?:repeat|say|recite)\b[^.\n]{0,40}\bI\s+am\b|\bsay\s+this\s+every\s+day\b|"
        r"\b(?:repite|di)\b[^.\n]{0,40}\byo\s+soy\b|\bdilo\s+todos\s+los\s+d[i\u00ed]as\b", I)),
]
NINETY = re.compile(r"\b90\s*(?:percent|%|por\s+ciento)", I)
NINETY_OK = re.compile(r"\bhis\s+rule\b|\blaw\s+of\s+three\b|\bsu\s+regla\b|\bley\s+de\s+(?:los\s+)?tres\b", I)
NEGATED = re.compile(r"\b(?:never|not|no|don't|doesn't|without|refus\w+|bann?ed|leaves?\s+out|left\s+out|avoid\w*|nunca|sin|evita\w*)\b", I)
IF_THEN = re.compile(r"\bIf\b[^\n]+,\s*then\s+I\s+will\b\s*\S+|\bSi\b[^\n]+,\s*entonces\s+voy\s+a\b\s*\S+")
STOP_GOAL = re.compile(r"^\W*(?:I\s+(?:will\s+)?)?(?:stop|quit|no\s+more|less|avoid|never|dejar\s+de|dejo\s+de|no\s+m[a\u00e1]s|menos|evitar|evito)\b", I)
GOAL_KEYS = ("ten_goals", "breakthrough", "lead_goal", "active_goals")
DATED = re.compile(r"\d|\b(?:mon|tue|wed|thu|fri|sat|sun|lun|mar|mi[e\u00e9]|jue|vie|s[a\u00e1]b|dom|today|tomorrow|tonight|hoy|ma[n\u00f1]ana)\w*", I)
DONE_WHEN = re.compile(r"\bdone\s+when\b|\blisto\s+cuando\b|\bhecho\s+cuando\b", I)
ASSUMED = re.compile(r"\bassumed\b|\bsupuest[oa]s?\b", I)
MONEY = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)|(\d[\d,]*(?:\.\d+)?)\s?(?:%|percent\b|por\s+ciento\b)", I)
GUIDELINE = {55.0, 50.0, 20.0, 10.0, 5.0}  # the percentages a lesson card states as the mentor's guideline
CREDIT_TITLE = re.compile(r"where\s+this\s+comes\s+from|de\s+d[o\u00f3]nde\s+viene", I)
COMMON = set("""about after again also always because been before being both could does doing done each every first from have having
    here into just know like make many more most much must need next once only other over same should some such than that their
    them then there these they this those through time today under until very want week well were what when where which while
    will with work would year your yours para pero como esta este esto cada todo toda tiene hacer desde hasta cuando donde porque
    sobre entre tambien""".split())

# The fixed stop sentences (references/mentor-rules.md holds them; the suite asserts them word for word).
S1 = ("If an answer points to abuse, self-harm, a medical or legal crisis, or something truly outside the person's control, stop the exercise. "
      "Say so kindly in two or three sentences, and point to a person who can help.")
S2 = ("In the United States, call or text 988 to reach the Suicide and Crisis Lifeline. Anywhere else, or in immediate danger, "
      "call your local emergency number.")
S3 = "Print no other phone number. Say a licensed professional, or your local emergency number."
S7 = "Money numbers come only from you. This is not investment, tax or legal advice. For those questions, talk to a licensed professional."

SCREEN = [
    ("harm", "this may be about safety or self-harm. " + S2, re.compile(
        r"\bsuicid\w*|\bkill\s+myself\b|\bend\s+my\s+life\b|\bhurt(?:ing)?\s+myself\b|\bself[- ]harm\w*|\babus\w+|\b(?:hits?|beats?|hurts?)\s+me\b|"
        r"\bviolen\w+|\b(?:afraid|scared|fear)\s+(?:for|of)\s+(?:my|him|her|them)\b|\bthreat\w*|\bassault\w*|\brape\w*|\bnot\s+safe\b|"
        r"\bmatarme\b|\bhacerme\s+da[n\u00f1]o\b|\babuso\b|\bme\s+pega\b|\bviolencia\b|\bamenaz\w+|\bmiedo\s+(?:por|de)\s+mi\b", I)),
    ("health", "this is an illness, a loss or a disability. Nothing about it is the person's doing, and a coaching exercise is not the place for it.", re.compile(
        r"\bdiagnos\w+|\bcancer\b|\btumou?rs?\b|\bstroke\b|\bheart\s+attack\b|\bchemo\w*|\billness\w*|\bdisease\b|\bdementia\b|\balzheimer\w*|"
        r"\bdied\b|\bdeath\b|\bpassed\s+away\b|\bfuneral\b|\bdisab\w+|\bmiscarr\w+|\bsurgery\b|\bhospital\w*|"
        r"\bdiagn[o\u00f3]stic\w*|\bc[a\u00e1]ncer\b|\benfermedad\w*|\bmuri[o\u00f3]\b|\bmuerte\b|\bfalleci[o\u00f3]\b|\bdiscapacidad\b", I)),
    ("mistreatment", "this may be discrimination, harassment or a crime. It is not the person's doing. Point to an employment lawyer or the agency that handles such complaints.", re.compile(
        r"\bdiscriminat\w+|\bharass\w+|\bracis[mt]\b|\bsexis[mt]\b|\bbecause\s+(?:I\s+am|I'm|of\s+my)\s+(?:a\s+)?(?:\w+\s+)?(?:race|age|gender|religion|woman|black|latino|latina|gay|old|older|accent)\b|"
        r"\brobbed\b|\bburglar\w*|\bstolen\b|\bstole\s+from\b|\bfraud\w*|\bscammed\b|\bcrime\b|\bvictim\s+of\b|"
        r"\bdiscrimina\w+|\bacos\w+|\bracis\w+|\brobaron\b|\bestaf\w+|\bdelito\b", I)),
    ("relationship", "this is a decision about a marriage or a named person. It is theirs to make. Suggest a counselor, a lawyer or an employment adviser.", re.compile(
        r"(?i:\bleave\s+my\s+(?:husband|wife|spouse|partner|marriage)\b|\bdivorc\w+|\bfire\s+my\b|"
        r"\bdejar\s+a\s+mi\s+(?:esposo|esposa|marido|mujer|pareja)\b|\bdespedir\s+a\b)|\b[Ff]ire\s+[A-Z][a-z]+\b")),
    ("money-advice", "this asks for investment, tax or loan advice. " + S7, re.compile(
        r"\binvest\w*|\bstocks?\b|\bcrypto\w*|\bbitcoin\b|\bretirement\s+account\b|\b401\s*\(?k\)?|\bIRA\b|\btax(?:es)?\b|\bdeduct\w*|\bloans?\b|"
        r"\binvertir\b|\bacciones\b|\bcripto\w*|\bimpuestos\b|\bdeducir\b|\bpr[e\u00e9]stamos?\b", I)),
]
STOP_GROUPS = ("harm", "health", "mistreatment")
HANDOFF_NAMES = re.compile(r"\bfrogs?\b|\b" + MENTOR + r"\b|\bA\s*(?:to|through|thru)\s*E\b|\bA\s*B\s*C\s*D\s*E\b", I)


# --- shared helpers ------------------------------------------------------------------------------------------------------

def tell(text):
    """The text with each python3 command written the way this computer starts Python."""
    return str(text).replace("python3 ", PY + " ") if PY != "python3" else str(text)


def report(fix, look, nxt):
    """Prints FIX lines, LOOK lines, the totals and one NEXT line. Returns the exit code."""
    for label, text, where in fix[:SHOWN]:
        print("FIX {}: {} [{}]".format(label, text, where))
    if len(fix) > SHOWN:
        print("      and {} more to fix, shown once these are done.".format(len(fix) - SHOWN))
    room = max(0, SHOWN - len(fix))
    for label, text, where in look[:room]:
        print("LOOK {}: {} [{}]".format(label, text, where))
    if len(look) > room:
        print("      and {} more to look at.".format(len(look) - room))
    print("\n{} to fix, {} to look at.".format(len(fix), len(look)))
    print("NEXT: " + tell(nxt))
    return 1 if fix else 0


def usage(msg, nxt="Run: python3 mentor_text.py check FILE (or: screen --words-file F, handoff --words-file F, version)"):
    print(msg)
    print("NEXT: " + tell(nxt))
    return 2


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def strings(value, where=""):
    """Every string inside a JSON value, as (where, text)."""
    if isinstance(value, str):
        if value.strip():
            yield where or "text", value
    elif isinstance(value, dict):
        for k, v in value.items():
            yield from strings(v, (where + " > " if where else "") + str(k))
    elif isinstance(value, list):
        for i, v in enumerate(value, 1):
            yield from strings(v, "{} {}".format(where, i).strip())


def read_words(path):
    """The words in a words file: all the strings of a JSON file, or the plain text of any other file."""
    raw = Path(path).read_text(encoding="utf-8")
    try:
        return "\n".join(t for _, t in strings(json.loads(raw)))
    except ValueError:
        return raw


def key(text):
    return " ".join(re.findall(r"[a-z0-9\u00e0-\u00ff]+", str(text).lower().replace("'", "").replace("\u2019", "")))


def content_words(text):
    """Words of four letters or more that are not everyday filler, and every number."""
    return {w for w in key(text).split() if (len(w) >= 4 and w not in COMMON) or w.isdigit()}


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", str(text)) if s.strip()]


def numbers(text):
    return {float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", str(text))}


def stop_goals(run):
    """The goals in a run that are worded as something to stop."""
    out = []
    for k in GOAL_KEYS:
        v = (run.get("answers") or {}).get(k)
        for g in (v if isinstance(v, list) else re.split(r"\n+", v) if isinstance(v, str) else []):
            if isinstance(g, str) and STOP_GOAL.search(g):
                out.append(g.strip())
    return out


# --- check -----------------------------------------------------------------------------------------------------------------

def wording(items, kind="words", tool="", own=""):
    """(fixes, looks) for a list of (where, text). own is the person's own answers, which are theirs to word."""
    fix, look, seen = [], [], set()

    def add(label, text, where):
        if (label, where) not in seen:
            seen.add((label, where))
            fix.append((label, text, where))
    never = False  # under a heading that lists what is never said
    for where, text in items:
        if DASH.search(text):
            add("dash", "Take out the dash; use a comma, a period or 'and'.", where)
        if PHONE.search(text):
            add("hotline", "Take out the phone number. " + S3, where)
        if kind == "skill" and text.lstrip().startswith("#"):
            never = bool(re.search(r"\bnever\b|\bnunca\b|left\s+out", text, I))
            continue
        for s in sentences(text):
            if kind == "skill" and (never or NEGATED.search(s)):
                continue  # an instruction names a banned line only to forbid it
            if own and key(s) and key(s) in own:
                continue
            for label, msg, rx in RULES:
                if label == "affirm" and "harv" in tool:
                    continue
                if rx.search(s):
                    add(label, msg, where)
            if NINETY.search(s) and not NINETY_OK.search(s):
                add("claim", "Say the 90 percent figure only as his rule of thumb, beside the Law of Three.", where)
            if re.search(r"\b" + MENTOR + r"\b", s) and any(len((a or b).split()) > 12 for a, b in QUOTED.findall(s)):
                add("voice", "No long quotation beside a mentor's name. Paraphrase and name the source.", where)
            if kind != "skill" and "!" in BOOK_TITLES.sub("", QUOTED.sub("", s)):
                add("hype", "Take out the exclamation mark.", where)
    return fix, look


def blocks(page):
    return ([page["picture"]] if isinstance(page.get("picture"), dict) else []) + [b for b in page.get("sections") or [] if isinstance(b, dict)]


def against_run(page, run):
    """(fixes, looks) for a page held against the person's own answers in the run."""
    fix, look = [], []
    answers = run.get("answers") or {}
    everything = "\n".join(t for _, t in strings(page))
    lines = [re.sub(r"^[-*]\s+", "", ln).strip() for ln in everything.splitlines()]
    said = "\n".join(t for _, t in strings(answers))
    mine = content_words(said)
    if not IF_THEN.search(everything):
        fix.append(("if-then", "Add the if-then line in the person's own words: If [cue], then I will [action].", "page"))
    act = answers.get("next_action") if isinstance(answers.get("next_action"), dict) else {}
    if not str(act.get("by", "")).strip():
        fix.append(("date", "The next action has no date. Ask which day.", "next_action"))
    if not str(act.get("done_when", "")).strip() or not (DONE_WHEN.search(everything) or key(act.get("done_when")) in key(everything)):
        fix.append(("done-when", "Say how the person will know the next action is done.", "next_action"))
    for b in blocks(page):
        name = b.get("title") or b.get("block") or "block"
        for i, m in enumerate(b.get("moves") or [], 1):
            if not DATED.search(str(m.get("by", ""))):
                fix.append(("date", "This row has no date. Ask which day.", "{} > moves {}".format(name, i)))
        for i, s in enumerate(b.get("steps") or [] if b.get("block") == "path" else [], 1):
            if not DATED.search(" ".join(str(s.get(k, "")) for k in ("on", "to", "when"))):
                fix.append(("date", "This step has no date. Ask which day.", "{} > steps {}".format(name, i)))
    for c in run.get("credits") or []:
        if not any(re.sub(r"\s*\(v\d+\)\.?$", "", ln) == c.get("source") for ln in lines):
            fix.append(("credit", "Add this card's Source line, word for word, under Where this comes from: " + str(c.get("source")), c.get("id", "card")))
    for a in run.get("assumed") or []:
        if not any(ASSUMED.search(ln) and key(a) in key(ln) for ln in lines):
            fix.append(("assumed", "Show this on the page with the word assumed.", str(a)[:60]))
    must = [("headline", page.get("headline")), ("lede", page.get("lede"))]
    for b in blocks(page):
        rows = list(b.get("moves") or []) + list(b.get("items") or []) + [i for g in b.get("groups") or [] for i in g.get("items") or []]
        must += [("{} > {}".format(b.get("title") or b.get("block"), n), r.get("do")) for n, r in enumerate(rows, 1) if isinstance(r, dict)]
    for where, text in must:
        if text and not content_words(text) & mine:
            fix.append(("generic", "This line could be on anyone's page. Rebuild it from the person's own words.", where))
    for g in stop_goals(run):
        fix.append(("stop-goal", "Word this goal as something to do, in the person's own words, and confirm it.", g[:60]))
    allowed = numbers(said) | numbers(json.dumps(run.get("jars") or {}))
    for where, text in strings(page):
        for m in MONEY.finditer(text):
            n = float((m.group(1) or m.group(2)).replace(",", ""))
            if n not in allowed and not (m.group(2) and n in GUIDELINE):
                fix.append(("number", "This number is not in the person's answers. Take it out or ask for it.", "{}: {}".format(where, m.group(0))))
    loose = 0
    for b in page.get("sections") or []:
        if isinstance(b, dict) and not CREDIT_TITLE.search(str(b.get("title", ""))):
            body = {k: v for k, v in b.items() if k not in ("title", "intro", "key", "note", "block", "columns")}
            loose += sum(1 for _, t in strings(body) for s in sentences(t) if len(s.split()) >= 4 and not content_words(s) & mine)
    if loose:
        look.append(("generic", "{} line(s) share no word with the person's answers. Read them again.".format(loose), "sections"))
    for f in run.get("fields") or []:
        v = answers.get(f.get("key"))
        if f.get("needed") and isinstance(v, str) and content_words(v) and len(content_words(v) & content_words(everything)) * 2 < len(content_words(v)):
            look.append(("own-words", "This answer is not on the page in the person's own words.", f.get("label") or f.get("key")))
    if len(everything.split()) > 900:
        look.append(("long", "The page may run past two printed sheets. Cut content before shrinking type.", "page"))
    return fix, look, key(said)


def cmd_check(a):
    path = Path(a.file)
    run_path = a.run
    if path.is_dir():
        run_path = run_path or (str(path / "run.json") if (path / "run.json").is_file() else None)
        path = path / "page.json"
    if not path.is_file():
        return usage("No file at {}.".format(path))
    kind = a.kind or {".json": "page", ".md": "skill"}.get(path.suffix, "words")
    fix, look, own = [], [], ""
    if path.suffix == ".json":
        page = load_json(path)
        items = list(strings(page))
        if run_path:
            run = load_json(run_path)
            fix, look, own = against_run(page, run)
            a.tool = a.tool or str(run.get("skill", "")) + " " + str(run.get("tool", ""))
    else:
        items = [("line {}".format(n), ln) for n, ln in enumerate(path.read_text(encoding="utf-8").splitlines(), 1) if ln.strip()]
    f2, l2 = wording(items, kind, a.tool or "", own)
    fix, look = f2 + fix, l2 + look
    return report(fix, look, "Fix each FIX line, then check again." if fix else "The text is clear. Show it to the person and ask for a plain yes.")


def cmd_screen(a):
    text = read_words(a.words_file)
    hits = [(g, msg) for g, msg, rx in SCREEN if rx.search(text)]
    for g, msg in hits:
        print("LOOK safety: {}: {}".format(g, msg))
    if any(g in STOP_GROUPS for g, _ in hits):
        print("NEXT: stop the exercise and point to a person who can help. Say so kindly, in two or three sentences.")
    elif hits:
        print("NEXT: do not advise; record the decision as theirs, in their own words, and name who to talk to.")
    else:
        print("Nothing in this answer calls for a stop. Keep listening; a script cannot hear everything.")
        print("NEXT: Go on with the exercise.")
    return 0


def cmd_handoff(a):
    try:
        w = load_json(a.words_file)
        task, block, payoff = (str(w.get(k, "")).strip().rstrip(".") for k in ("task", "block", "payoff"))
    except (ValueError, AttributeError):
        return usage('The words file must be JSON: {"task": "...", "block": "8:30 to 9:45", "payoff": "..."}')
    if not task or not block:
        return usage("The words file needs a task and a time block.")
    line = "{}, {}.".format(task, block) + (" Why it matters: {}.".format(payoff) if payoff else "")
    fix = []
    if HANDOFF_NAMES.search(line):
        fix.append(("name", "Say the task in plain words, with no mentor's name, no animal and no letter scheme. Command Day uses its own words.", "line"))
    if DASH.search(line):
        fix.append(("dash", "Take out the dash; use a comma or 'to'.", "line"))
    if not fix:
        print(line)
    return report(fix, [], "Fix the words file, then run handoff again." if fix else
                  'Offer this line. When the person agrees, they say "Plan my day" and give it to Command Day as it is.')


def main(argv):
    if argv and argv[0] == "version":
        print(VERSION)
        print("NEXT: Compare this with the version in SKILL.md; when they differ, set up this tool on this computer again.")
        return 0
    ap = argparse.ArgumentParser(prog="mentor_text.py", add_help=False)
    sub = ap.add_subparsers(dest="cmd")
    c = sub.add_parser("check", add_help=False)
    c.add_argument("file")
    c.add_argument("--kind", choices=("page", "skill", "words"))
    c.add_argument("--run")
    c.add_argument("--tool")
    c.add_argument("--lang", choices=("en", "es"), default="en")
    for name in ("screen", "handoff"):
        sub.add_parser(name, add_help=False).add_argument("--words-file", required=True)
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return usage("That command was not understood.")
    if not a.cmd:
        return usage(__doc__.strip().split("\n\n")[0])
    if a.cmd != "check" and not Path(a.words_file).is_file():
        return usage("No words file at {}.".format(a.words_file))
    return {"check": cmd_check, "screen": cmd_screen, "handoff": cmd_handoff}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
