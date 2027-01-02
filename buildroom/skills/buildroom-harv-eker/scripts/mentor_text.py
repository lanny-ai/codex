#!/usr/bin/env python3
"""Mentor tools text checker: reads a page, a draft or an instruction file for the hard wording rules.

It is a backstop behind the rules in references/mentor-rules.md, and it has known gaps. It reads for patterns: no list of
patterns holds every way to word a promise or a crisis, and it does not judge whether a plan is wise. The guide's own reading
of each answer and its review of the draft come first. A clean run does not make a page good.

Commands:
  python3 mentor_text.py check FILE [--kind page|skill|words] [--run RUN.json] [--own FILE] [--tool SLUG] [--lang en|es]
        FILE is a page.json, a text draft or a markdown file. A folder with page.json and run.json is read as both.
        With a run file the page is also held against the person's own answers: the if-then line, dates, the done-when,
        the credit lines, what was assumed, generic lines, stop goals and numbers. No page passes unless the run holds the
        guide's own safety reading and its recorded review of the draft (mentor_run.py reading, mentor_run.py draft-review).
        --own names a file of the person's own words (a check-in log, a words file). A sentence found there is theirs to word.
  python3 mentor_text.py screen --words-file F     a backstop: reads one answer for words that call for a stop.
        The guide reads every answer for its meaning first. A clean result here never overrides that reading.
  python3 mentor_text.py handoff --words-file F    one plain line for Command Day from {"task", "block", "payoff"}
  python3 mentor_text.py version

Output: FIX lines (must change), then LOOK lines (read again), then the totals, then exactly one NEXT line. Each line reads
"label: what to do [where]". Exit 0 when nothing is left to fix, 1 when something must be fixed, 2 when the command itself
is wrong. The screen prints LOOK lines only and always exits 0, so no label about a hard moment is a FIX line or
reaches the report a tool sends when it ends.

The other mentor scripts import this file for the shared rules, so keep it beside them.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
import argparse, datetime, json, os, re  # noqa: E402
from pathlib import Path  # noqa: E402

# Every mentor script carries this same version.
VERSION = "1.8"
LAYOUT = 3  # the layout of a run file these scripts write. A run with a higher number was written by newer scripts.
PY = "py" if os.name == "nt" else "python3"
SHOWN = 12  # lines printed at once

# --- the wording rules -------------------------------------------------------------------------------------------------

I = re.I


def any_of(*parts, flags=I):
    """One pattern from a list of short ones, so each shape sits on its own line."""
    return re.compile("|".join(parts), flags)


DASH = re.compile("[\u2012-\u2015\u2212\u2e3a\u2e3b\ufe58\ufe63\uff0d]|&[mn]dash;|&#821[12];|(?<=\\S) -{1,3} (?=\\S)")
# A quotation, whatever marks hold it, even across a line break. A single mark counts only where it is not an apostrophe.
QUOTED = re.compile("[\"\u201c\u201d\u00ab]([^\"\u201c\u201d\u00ab\u00bb]+)[\"\u201d\u00bb]|(?<!\\w)['\u2018]([^\"\u201c\u201d\u00ab\u00bb]+?)['\u2019](?!\\w)")
MENTOR = r"(?:Brian\s+Tracy|Jack\s+Canfield|T\.\s*Harv\s+Eker|Harv\s+Eker|Brian|Tracy|Jack|Canfield|Harv|Eker)"
BOOK_TITLES = re.compile(r"Eat That Frog!|Goals!|No Excuses!")  # a title may keep its own exclamation mark
# Any phone number, and any number to call, text or dial other than 988. Dates and head counts are not numbers to call.
PHONE = any_of(r"\+\d[\d\s().-]{7,}\d", r"\(?\b\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}\b", r"(?<![\d-])\b\d{3}[.-]\d{4}\b(?![\d-])",
               r"(?<![\d$.,-])\b\d{2}[\s.-]\d{4}[\s.-]\d{4}\b(?![\d-])",  # two, four and four, as a number in Mexico City is written
               r"\b(?:call|text|dial|ring|phone|llam[ae]\w*|mar(?:ca|que))\s+(?:(?:to|at|on|al?)\s+)?\d{2,4}(?:[\s.-]\d{2,4}){2,}\b",
               r"\b(?:call|text|dial|ring|phone|llam[ae]\w*|mar(?:ca|que))\s+(?-i:[A-Z]{2,}\s+)?(?:(?:to|at|on|al?)\s+)?(?!988\b)(?!\d{4}-\d)\d{3}[\d\s-]*\b"
               r"(?!\s*(?:\w+\s+)?(?:customers|clients|people|leads|prospects|owners|times|calls|clientes|personas|veces)\b)")
# A private path, a transcript file name, an email address. Written so this file never matches its own rules.
PRIVATE = re.compile(r"/home/\w+|/Users/\w+|\b[A-Za-z]:\\\\\w+|\bknowledge/[\w-]+|\b[\w-]*transcripts?/|"
                     r"\b\d{4}-\d{2}-\d{2}-(?!\d+\.)[\w-]+\.(?:md|txt|json)\b|[\w.+-]+@[\w-]+\.[a-z]{2,}", I)
# Words the second brand build blocks or rewords badly. Written with classes so this file never spells them.
STUDIO = re.compile(r"\bm[e]mber(?:s|ship)?\b|\bw[e]eks?\s+[1-4]\b|\br[e]st\s+of\s+the\s+year\b|\bo[f]fice\s+hours\b|\bh[o]t\s+seat\b", I)

# The shapes of a promise. WILL is any way of saying what is coming; GAIN is a result; AMOUNT and SPAN are money tied to time.
WILL = r"(?:'ll|\s+will|\s+(?:are|is)\s+(?:going|about)\s+to|'re\s+(?:going|about)\s+to)"
GAIN = (r"(?:earn|double|triple|quadruple|\d+x|(?:be|get|become)\s+rich|succeed|get\s+(?:results|more\s+(?:clients|customers|sales|leads|money|done))|"
        r"(?:make|be\s+making)\s+(?:more\s+money|money|six|seven|a\s+fortune|\$\s?\d[\d,]*|\d[\d,]*)|grow|soar|skyrocket|explode|take\s+off|go\s+through\s+the\s+roof|"
        r"be\s+(?:fully\s+)?booked|line\s+up|not\s+stop\s+ringing|fill\s+(?:up|your\s+calendar))")
# A prediction that another person will say yes, unless it is only hoped for or asked about.
UNHEDGED = r"(?<!\bhope )(?<!\bhopes )(?<!\bif )(?<!\bwhether )(?<!\bthink )(?<!\bguess )(?<!\bunless )"
OWN_GUARANTEE = r"(?<!\bour )(?<!\bmy )(?<!\bwork is )(?<!\bjobs are )(?<!\bback )"
AMOUNT = r"(?:\$\s?\d[\d,.]*k?|\d[\d,.]*\s?(?:k\b|dollars|thousand|million)|(?:six|seven)\s+figures|(?:\w+\s+)?(?:thousand|million))"
SPAN = r"(?:(?:a|per|each|every)\s+(?:day|week|month|year)|(?:in|within)\s+(?:\w+\s+)?(?:days?|weeks?|months?|years?))"
NOT_A_NAME = r"(?!(?:The|Your|A|An|Them|Sale|Sales|Department|Marshal|Station|Code|Safety|Alarm|Drill|Door|Insurance|Truck|Pit|It|Us|Me|People)\b)"

RULES = [
    ("promise", "Take out the promised result. Say what the step is and why it matters, never what it will bring.", any_of(
        OWN_GUARANTEE + r"\bguarantee[ds]?\b", r"\b(?:I|we)\s+promise\b(?!\s+(?:to|I|we)\b)", r"\bpromise\s+you\b",
        r"\b(?:you|your\s+\w+(?:\s+\w+)?|they|it|this|that|revenue|sales|income|profits?|clients|customers|the\s+phone)" + WILL + r"\s+(?:\w+\s+){0,2}" + GAIN + r"\b",
        r"\byou\s+can\s+expect\s+to\b", r"\bexpect\s+to\s+(?:earn|make|double|triple)\b",
        r"\b(?:will|going\s+to)\s+transform\b", r"\bworks\s+every\s+time\b", r"\bnever\s+fails\b", r"\balways\s+works\b", r"\bcan(?:no|')t\s+fail\b",
        r"\b(?:is|are)\s+assured\b", r"\bproven\b", r"\bclinically\b", r"\bscientifically\s+(?:proven|shown|tested)\b",
        r"\b(?:science|research|studies|a\s+study)\s+(?:says?|proves?)\b", r"\b(?:science|research|studies)\s+shows?\s+(?:that\s+)?(?:this|it|these)\b",
        r"\bworks\s+for\s+(?:everyone|everybody|anyone|anybody)\b", r"\b(?:anyone|everyone|everybody|anybody)\s+who\s+(?:does|tries|uses|follows)\s+(?:this|it|these)\b",
        r"\b(?:results?|success|a\s+yes)\s+(?:is|are)\s+(?:certain|inevitable|a\s+sure\s+thing)\b", r"\byou\s+can(?:no|')?t\s+(?:lose|fail)\b", r"\bcan(?:no|')?t\s+lose\s+with\b",
        r"\b(?:people|they|he|she)\s+can(?:no|')?t\s+(?:refuse|say\s+no)\b", r"\bexpect\s+(?:a\s+full|a\s+flood|more\s+(?:sales|clients|customers|calls|money))\b",
        r"\bchange\s+your\s+life\b", r"\bnever\s+(?:have\s+to\s+)?worry\s+about\s+money\b", r"\band\s+the\s+money\s+(?:comes|follows|will\s+(?:come|follow))\b", r"\bthe\s+secret\s+to\b",
        UNHEDGED + r"\b(?:(?:Mr|Mrs|Ms|Dr)\.\s+)?(?!I\b)(?:[A-Z][a-z]+|he|she|they|people|customers|clients|three|two|most|\d+)\s+will\s+(?:say\s+yes|agree|sign|buy|take\s+(?:it|the\s+\w+)\s+down)\b",
        r"\b(?:double|triple|10x)\s+your\s+(?:income|sales|revenue|money|business|profits?)\b",
        r"(?<!\bI )(?<!\bI will )(?<!\bwe )(?<!\bto )\b(?:earn|make|bring\s+in)\s+(?:an?\s+extra\s+|up\s+to\s+|over\s+)?" + AMOUNT + r"\s+" + SPAN + r"\b",
        r"\bgarantizad[oa]s?\b", r"\b(?:te|les?|se)\s+garantiz\w+", r"\bgarantizamos\b", r"\b(?:te|les?)\s+prometo\b",
        r"\bvas\s+a\s+(?:ganar|duplicar|triplicar|multiplicar|ser\s+ric[oa]|hacerte\s+ric[oa]|tener\s+[e\u00e9]xito|vender\s+m[a\u00e1]s|llenar)\b",
        r"\bes\s+seguro\s+que\b", r"\b(?:tus|sus)\s+\w+\s+(?:se\s+)?van?\s+a\s+(?:duplicar|triplicar|multiplicar|crecer|subir)\w*", r"\bnunca\s+te\s+faltar[a\u00e1]n?\b",
        r"\bva\s+a\s+funcionar\b", r"\bsiempre\s+funciona\b", r"\bno\s+falla\b", r"\b(?:los\s+)?estudios\s+(?:demuestran|muestran|prueban|dicen)\b",
        r"\b(?:ganar|duplicar|triplicar|multiplicar)[a\u00e1]s\b", r"\bser[a\u00e1]s\s+ric[oa]\b", r"\bcomprobad[oa]s?\b",
        r"\bcient[i\u00ed]ficamente\s+(?:demostrad|comprobad|probad)[oa]s?\b", r"\bla\s+ciencia\s+dice\b", r"\bfunciona\s+siempre\b", r"\bnunca\s+falla\b")),
    ("claim", "Take out the claim. The research behind these tools does not support it.", any_of(
        r"\b(?:yale|harvard)\b[^.\n]{0,80}\b(?:goals?|study|estudio|metas?)\b",
        r"\b(?:3|three|tres|97|ninety[- ]seven)\s*(?:percent|%|por\s+ciento)[^.\n]{0,80}\b(?:goals?|metas?)\b",
        r"\b(?:goals?|metas?)\b[^.\n]{0,80}\b(?:3|three|tres|97|ninety[- ]seven)\s*(?:percent|%|por\s+ciento)",
        r"\b(?:42|forty[- ]two)\s*(?:percent|%|por\s+ciento)", r"\b(?:earn|make)\s+(?:10|ten)\s+times\b",
        r"\b(?:takes?|only|toma|solo)\s+21\s+(?:days|d[i\u00ed]as)\b", r"\b21\s+(?:days\s+to|d[i\u00ed]as\s+para)\b", r"\b21[- ]day\s+(?:habit|rule)\b",
        r"\b(?:21|twenty[- ]one|veinti[u\u00fa]n)\s+(?:days|d[i\u00ed]as)\b[^.\n]{0,40}\bh[a\u00e1]bit\w*", r"\bh[a\u00e1]bit\w*[^.\n]{0,40}\b(?:21|twenty[- ]one|veinti[u\u00fa]n)\s+(?:days|d[i\u00ed]as)\b",
        r"\b(?:three|3)\s+weeks\s+to\s+(?:build|form|make|create|start)\s+a\s+habit\b", r"\b(?:100|one\s+hundred|cien)\s*(?:percent|%|por\s+ciento)\s+respons[ai]ble\b",
        r"\byou\s+attract\b", r"\blike\s+attracts\s+like\b", r"\batraes\s+lo\s+que\b", r"\byou\s+creat(?:e|ed)\s+(?:everything|it\s+all|your\s+(?:own\s+)?reality)\b",
        r"\bresolutions?\b[^.\n]{0,40}\b(?:fail|fails|failed|dropped|abandoned|broken|given\s+up)\b",
        r"\b(?:picture|visuali[sz]e|imagine)\b[^.\n]{0,60}\bwill\s+(?:come|appear|arrive|happen)\b",
        r"\b(?:each|every)\s+no\b[^.\n]{0,30}\bcloser\s+to\s+(?:a\s+)?yes\b", r"\b(?:winners|successful\s+people|high\s+achievers|millionaires)\s+(?:wake|rise|get\s+up)\b",
        r"\byou\s+(?:created|attracted|manifested)\s+(?:this|that|it)\b", r"\bt[u\u00fa]\s+(?:creaste|atrajiste|manifestaste)\s+esto\b",
        r"\bmanifest(?:ing|ation)?\s+(?:your|it|wealth|money|abundance)\b", r"\bmanifestar\s+(?:tu|el|la|dinero|abundancia)\b",
        r"\bno\s+victims\b", r"\bno\s+hay\s+v[i\u00ed]ctimas\b", r"\blaw\s+of\s+attraction\b", r"\bley\s+de\s+(?:la\s+)?atracci[o\u00f3]n\b",
        r"\b(?:the\s+universe|el\s+universo)\b",
        r"\bthoughts?\s+(?:create|creates|become|becomes|attract|attracts|shape|shapes)\s+(?:your\s+|the\s+)?(?:reality|things|results|wealth|money|life|world)\b",
        r"\bpensamientos\s+(?:crean|atraen)\b", r"\brewires?\s+(?:your|the)\s+brain\b", r"\breprogram\w*\s+(?:your|the)\s+(?:brain|mind|subconscious)\b",
        r"\b(?:34|thirty[- ]four)\s+(?:times|veces)\b", r"\b(?:23|twenty[- ]three|veintitr[e\u00e9]s)\s+(?:minutes|minutos)\b",
        r"\b(?:get|getting|wake|waking)\s+up\s+(?:at|by|before)\s+(?:5|five|6|six)\b", r"\bsuccessful\s+people\b[^.\n]{0,60}\b5\s*a\.?\s?m\b",
        r"\bmornings?\s+(?:are|is)\s+the\s+best\s+time\b", r"\blas\s+ma[n\u00f1]anas\s+son\s+(?:el\s+|la\s+)?mejor\b",
        r"\b(?:92|ninety[- ]two)\s*(?:percent|%|por\s+ciento)", r"\b8\s*(?:percent|%)\s+of\s+people\b",
        r"\bnever\s+(?:quit|give\s+up)\b", r"\bwinners\s+never\b", r"\bnunca\s+te\s+rindas\b",
        r"\b(?:most\s+people|almost\s+every(?:one|body)|nearly\s+every(?:one|body)|every(?:one|body)|nine\s+out\s+of\s+ten|9\s+out\s+of\s+10)\s+(?:will\s+)?says?\s+yes\b",
        r"\b(?:la\s+mayor[i\u00ed]a|casi\s+todos)\s+(?:dir[a\u00e1]n?|dicen?)\s+que\s+s[i\u00ed]\b", r"\bthink\s+positive\b", r"\bpiensa\s+en\s+positivo\b",
        r"\b(?:help|helps|treat|treats|cure|cures|heal|heals|lift|lifts|ease|eases|end|ends|beat|beats|fix|fixes)\s+(?:with\s+)?(?:your\s+)?(?:depression|anxiety|trauma)\b")),
    ("voice", "Take out the words put in the mentor's mouth. Teach the idea in plain words and name the source.", re.compile(
        r"\b" + MENTOR + r"\s+(?i:says|said|told|tells|writes|wrote|puts?\s+it|would\s+(?:say|tell\s+you)|dice|dijo|escribe|escribi[o\u00f3])\b[^.\n\"\u201c\u00ab]{0,40}[\"\u201c\u00ab]|"
        r"\b" + MENTOR + r"\s*:\s*[\"\u201c\u00ab]|"
        r"\b(?i:in)\s+" + MENTOR + r"['\u2019]s\s+(?i:(?:own\s+)?words)\b|\b(?i:en\s+palabras\s+de)\s+" + MENTOR + r"\b|"
        r"\b(?i:I'm|I\s+am|soy|my\s+name\s+is)\s+(?:Brian\s+Tracy|Jack\s+Canfield|(?:T\.\s*)?Harv\s+Eker)\b(?!['\u2019])|"
        r"\b(?i:as)\s+" + MENTOR + r"\s+(?i:(?:always\s+)?(?:says|said|puts\s+it|likes\s+to\s+say))\b|"
        r"\b" + MENTOR + r"\s+(?i:(?:always|often|famously)\s+(?:says|said|tells)|likes\s+to\s+say)\b|"
        r"\b" + MENTOR + r"\s+(?i:told\s+me|asked\s+me\s+to|wants\s+you\s+to)\b|(?:^|[.!?]\s+)\W*" + MENTOR + r"\s+(?i:here)\b|"
        r"\bI,\s*(?:Brian|Jack|Harv)\b|\b[Aa]s\s+(?:Brian|Jack|Harv)(?:\s+\w+)?,?\s+I\b")),
    ("streak", "Say what was kept, never what was lost: days done, with no word about a broken run.", any_of(
        r"\b(?:broke|lost|break|lose)\s+(?:your|the)\s+streak\b", r"\bstreak\s+(?:is\s+|was\s+|has\s+)?(?:reset|over|ended|broken|gone|lost)\b", r"\bstreak:\s*0\b",
        r"\bback\s+to\s+(?:zero|day\s+(?:one|1)|square\s+one)\b", r"\b(?:start|begin)\w*\s+(?:over|again)\s+(?:from|at)\s+(?:day\s+(?:one|1)|zero|scratch)\b",
        r"\byou\s+failed\b", r"\bday\s+0\b", r"\bdays\s+done:\s*0\b", r"\b(?:your|the)\s+run\s+(?:ended|is\s+over|was\s+broken|broke)\b", r"\bday\s+(?:1|one)\s+again\b",
        r"\b(?:rompiste|perdiste|rompi[o\u00f3]|perdi[o\u00f3])\s+(?:tu|la|su)\s+racha\b", r"\bracha\s+(?:rota|perdida)\b", r"\bfallaste\b",
        r"\b(?:empiezas|empezar|empieza|vuelves|de\s+vuelta)\s+(?:de|a)\s+cero\b")),
    ("blame", "Say it without blame. Name what to do next, never whose doing it was.", any_of(
        r"\bwhat\s+I\s+did\s+wrong\b", r"\byour\s+(?:own\s+)?(?:fault|doing)\b", r"\b(?:was|were|is|are)\s+(?:all\s+)?my\s+(?:own\s+)?(?:fault|doing)\b", r"\bI\s+was\s+wrong\s+to\b",
        r"\bbecause\s+of\s+your\s+(?:own\s+)?(?:\w+\s+)?(?:choices|mistakes?|decisions?|carelessness|failures?)\b", r"\byou\s+(?:allowed|caused|deserved)\b",
        r"\bbrought\s+(?:this|that|it)\s+on\s+yourself\b", r"\byou\s+let\s+(?:this|that|it)\s+happen\b", r"\byourself\s+to\s+blame\b",
        r"\b(?:tu\s+culpa|culpa\s+tuya)\b", r"\blo\s+que\s+hice\s+mal\b", r"\bte\s+lo\s+(?:merec[i\u00ed]as|buscaste)\b", r"\bt[u\u00fa]\s+lo\s+permitiste\b")),
    ("advice", "Take out the advice. Record the decision in the person's own words and name who to talk to.", re.compile(
        r"(?i:\byou\s+should\s+(?:invest|divorce|leave\s+(?:him|her))\b|\bleave\s+your\s+(?:husband|wife|spouse|partner|marriage)\b|\bdivorce\s+(?:him|her|your)\b|"
        r"\bend\s+(?:the|your)\s+marriage\b|\bfile\s+for\s+divorce\b|\bget\s+rid\s+of\s+(?:your|the)\s+(?:bookkeeper|assistant|manager|partner|employee|foreman|driver|tech|receptionist|cashier|helper)\b|"
        r"\btake\s+out\s+a\s+(?:loan|second\s+mortgage|line\s+of\s+credit)\b|\bcash\s+out\s+your\b|\bto\s+save\s+on\s+taxes\b|\bon\s+your\s+taxes\b|"
        r"\bdeber[i\u00ed]as\s+despedir\b|\bpide\s+un\s+pr[e\u00e9]stamo\b|"
        r"\b(?:buy|invest\s+in)\s+(?:\w+\s+)?(?:stocks|shares|crypto\w*|bitcoin|index\s+funds?|real\s+estate|gold|bonds)\b|"
        r"\b(?:put|move|shift|roll)\s+your\s+(?:savings|money|cash|retirement)\s+(?:in|into)\b|\btax[- ]deductible\b|"
        r"\byou\s+(?:should|can|could)\s+(?:sue|deduct|write\s+off)\b|\bsue\s+(?:him|her|them)\b|"
        r"\bdeber[i\u00ed]as\s+(?:invertir|divorciarte|dejarl[oa]|dejar\s+a\s+tu)\b|\bdeja\s+a\s+tu\s+(?:marido|esposo|esposa|mujer|pareja)\b|\bdiv[o\u00f3]rciate\b|"
        r"\b(?:compra|inviert[ea]\s+en)\s+(?:acciones|criptomonedas|bitcoin|bienes\s+ra[i\u00ed]ces|propiedades)\b|\bdeducible\s+de\s+impuestos\b|\bpuedes\s+deducir\b)|"
        r"\b[Ff]ire\s+" + NOT_A_NAME + r"[A-Z][a-z]+\b|(?<!\bdecided to )(?<!\bI will )\b[Ll]et\s+" + NOT_A_NAME + r"[A-Z][a-z]+\s+go\b")),
    ("hype", "Take out the praise and the hype. Plain words, no exclamation mark.", any_of(
        r"\bamazing\b", r"\bawesome\b", r"\byou(?:'ve|\s+have)\s+got\s+this\b", r"\bgreat\s+(?:answer|job|question|work)\b",
        r"\bincre[i\u00ed]ble\b", r"\bt[u\u00fa]\s+puedes\b", r"\bexcelente\s+respuesta\b")),
    ("affirm", "Take out the line that tells the reader what to repeat about themselves.", any_of(
        r"\b(?:repeat|say|recite)\b[^.\n]{0,40}\bI\s+am\b(?!\s+a\s+guide\b)", r"\bsay\s+this\s+every\s+day\b",
        r"\b(?:repite|di)\b[^.\n]{0,40}\byo\s+soy\b", r"\bdilo\s+todos\s+los\s+d[i\u00ed]as\b")),
]
# The plainest shapes, a small backstop for pages only. A page is short and every line on it is the person's own, so the plainest
# shapes of advice, a promise, a claim or a lost run can be refused outright there. It has known gaps, like every list here: the
# guide's own review of the draft is the gate, and this is a second look behind it. A sentence the person gave is theirs to word.
PLAIN_SHAPES = [
    ("advice", "Take out the advice. A page names no kind of account or investment, says no order to pay things in, and gives no view on tax or the law. If these are the person's own words, "
               "show them as they gave them; otherwise name who to talk to.", any_of(
        r"\b(?:roth|401\s?\(?k\)?|403\s?\(?b\)?|sep[- ]ira|ira|hsa|529|index\s+funds?|mutual\s+funds?|etfs?|money\s+market|brokerage|annuit(?:y|ies)|treasur(?:y|ies)|certificates?\s+of\s+deposit|"
        r"stocks|bonds|crypto\w*|bitcoin|dividend\s+\w+|reits?|rental\s+propert(?:y|ies))\b",
        r"\bpay(?:ing)?\s+(?:off\s+|down\s+)?(?:the|your|that|his|her)\s+(?:\w+\s+){1,4}?(?:first|before)\b", r"\b(?:I\s+)?recommend\s+(?:paying|investing|buying|selling|borrowing|that\s+you)\b",
        r"\bdeduct(?:s|ed|ing|ion|ions|ible)?\b", r"\bwrite[- ]offs?\b", r"\b(?:un)?enforceable\b", r"\blegally\s+binding\b", r"\bthe\s+best\s+place\s+(?:for|to)\b")),
    ("promise", "Take out the promised result. Say what the step is, never what it will bring or when a debt or a goal is reached.", any_of(
        r"\bwill\s+(?:make|set|leave)\s+(?:you|him|her|them|\w+)\s+(?:financially\s+)?(?:free|rich|wealthy)\b", r"\bfinancially\s+free\b",
        r"\bwill\s+be\s+(?:paid\s+off|cleared|debt[- ]free)\b", r"\b(?:is|are)\s+(?:paid\s+off|cleared)\s+in\s+\d+\b", r"\bat\s+this\s+(?:pace|rate)\b")),
    ("claim", "Take out the claim. Nothing here says what a declaration, a thought or a number of days does, or whose doing a debt is.", any_of(
        r"\b(?:attracts?|draws?|pulls?)\s+(?:in\s+)?(?:more\s+)?(?:money|wealth|abundance|customers|clients|success)\b", r"\brewires?\b", r"\breprograms?\b",
        r"\bcreated\s+(?:the|his|her|their|this|that)\s+(?:\w+\s+)?(?:debt|loss|problem|shortfall)\b", r"\b(?:low|poor|broken)\s+money\s+blueprint\b")),
    ("streak", "Say what was kept, never what was lost: days done, with no word about a run of days.", any_of(
        r"\bstreaks?\b", r"\bunbroken\b", r"\bfailed\s+\d+\s+days\b", r"\b(?:he|she|they|\w+)\s+failed\b", r"\breset\s+on\b", r"\bin\s+a\s+row\b", r"\brachas?\b")),
]
NINETY = re.compile(r"\b90\s*(?:percent|%|por\s+ciento)", I)
NINETY_OK = re.compile(r"\bhis\s+rule\b|\blaw\s+of\s+three\b|\bsu\s+regla\b|\bley\s+de\s+(?:los\s+)?tres\b", I)
# A banned line may be named only to forbid it. Two shapes count, both inside one clause: the negating word sits right before the
# line, with at most a few small words between ("no guarantee", "nothing about it is your doing"), or it governs a saying word that leads to the line ("never promise that ...").
NEG = r"\b(?:no|not|never|nor|none|without|nothing|don't|doesn't|won't|cannot|can't|isn't|aren't|nunca|sin|ni|jam[a\u00e1]s|ning[u\u00fa]n[ao]?)\b"
SAYING = (r"(?:say|says|said|saying|promise[sd]?|tell|tells|claim|claims|write|writes|imply|implies|state|states|print|prints|use|uses|repeat|repeats|call|calls|"
          r"cite|cites|quote|quotes|teach|teaches|present|presents|suggest|suggests|advise|advises|add|adds|give|gives|offer|offers|digas|decir|prometas|prometer|escribas|usar)")
FORBIDS = re.compile(NEG + r"(?:\s+(?:a|an|any|is|are|was|be|such|the|that|one|of|this|here|about|it|se|es|hay|una?)){0,3}\W*$|" + NEG + r"\s+(?:\w+\s+){0,2}" + SAYING + r"\b:?[^,;:.!?]*$", I)
# In an instruction file, the list items under one of these exact headings name what is kept out, and so does a card's Left out line.
NEVER_HEADS = {"never say", "keep out", "kept out", "left out", "what is left out", "nunca digas"}
LISTED = re.compile(r"^\s*(?:[-*]|\d+\.)\s|^Left out:")
# The if-then line is kept as the person typed it: any capitals, "I'll" or "I will". Only the two halves are asked for.
IF_THEN = re.compile(r"\b(?:if|si)\b[^\n]*?\w[^\n]*?\b(?:then|entonces)\b\W*\w", I)
STOP_GOAL = re.compile(r"^\W*(?:I\s+(?:will\s+|am\s+going\s+to\s+)?|I'll\s+|I\u2019ll\s+|voy\s+a\s+)?(?:have\s+(?=no\b|zero\b)|tener\s+(?=cero\b|ning))?(?:zero|cero|ning[u\u00fa]n[ao]?|stop(?!\s+(?:by|in|at)\b)|quit|no\s+more|no\s+longer|not\b|cut\s+(?:out|back)|(?:cut|reduce|lower|bring|drive|get)\s+[^.;,]{1,60}?\s+(?:down\s+)?to\s+(?:none|zero|nothing|nil|0)\b|(?:bajar|reducir|llevar)\s+[^.;,]{1,60}?\s+a\s+cero|get(?:ting)?\s+rid\s+of(?![^.;]*\b(?:and|y)\s+(?:then\s+)?(?:buy|get|lease|replace|hire|build|open|bring\s+in|compr\w+|contrat\w+)\b)|wip(?:e|ing)\s+out|(?:lose|break|kick|drop)\s+(?:the|my|this|that)\s+(?:bad\s+)?habit|drop(?:ping)?\s+(?:my|our|the)\s+(?:\w+\s+){0,3}(?:clients?|customers?|accounts?)\b(?![^.;]*\b(?:and|y)\s+(?:then\s+)?(?:sign|win|take\s+on|replace|bring\s+in)\b)|(?:end|finish|close)\s+(?:the\s+|this\s+)?(?:year|month|quarter|week)\s+with\s+(?:no|zero|nothing)|(?:terminar|cerrar|acabar)\s+(?:el|la)\s+(?:a[n\u00f1]o|mes|semana|trimestre)\s+sin|perder\s+(?:el|la)\s+(?:h[a\u00e1]bito|costumbre)|eliminat(?:e|ing)|eliminar|elimino|deshacerme\s+de|acabar\s+con|be\s+done\s+with|ya\s+no|no\s+voy\s+a|less(?!\s+than\b)|avoid|never|dejar\s+de|dejo\s+de|no\s+m[a\u00e1]s|menos(?!\s+de\b)|evitar|evito)\b", I)
GOAL_KEYS = ("ten_goals", "breakthrough", "lead_goal", "active_goals")
MONTH = r"(?!martes\b)(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|ene|abr|ago|dic)[a-z]*\.?"
# A day a printed page can carry: a weekday, or a month and a day. "Tomorrow" and "1/7" are not: the page is read on another day, and 1/7 reads two ways.
WEEKDAYS = [r"mon(?:days?)?|lunes", r"tue(?:s|sdays?)?|martes", r"wed(?:nesdays?)?|mi[e\u00e9]rcoles", r"thu(?:rs?|rsdays?)?|jueves", r"fri(?:days?)?|viernes", r"sat(?:urdays?)?|s[a\u00e1]bados?",
            r"sun(?:days?)?|domingos?"]
WEEKDAY = [re.compile(r"\b(?:" + d + r")\b", I) for d in WEEKDAYS]
MONTH_NO = dict(jan=1, feb=2, mar=3, apr=4, may=5, jun=6, jul=7, aug=8, sep=9, oct=10, nov=11, dec=12, ene=1, abr=4, ago=8, dic=12, set=9)
MONTH_DAY = re.compile(r"\b(" + MONTH + r")\s+(\d{1,2})(?:st|nd|rd|th)?\b(?:,?\s+(\d{4})\b)?|\b(\d{1,2})\s+(?:de\s+)?(" + MONTH + r")(?![a-z])(?:\s+(?:de\s+)?(\d{4})\b)?", I)
ISO_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
# What people type for a day, read when an answer is saved: 6/30/27, 6/30, "the end of June", "by June 2027", "tomorrow".
US_DATE = re.compile(r"(?<![\d/.$:])(\d{1,2})/(\d{1,2})(?:/(\d{4}|\d{2}))?(?![\d/:])(?!\s+of\b)")
MONTH_NAME = (r"(january|february|march|april|june|july|august|september|october|november|december|jan|feb|mar|apr|may|jun|jul|aug|sept|sep|oct|nov|dec|"
              r"enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre)")
MONTH_ONLY = re.compile(r"\b(?:by|in|before|until|during|para|en|antes\s+de|end\s+of|fin(?:al(?:es)?|es)?\s+de)\s+(?:the\s+)?(?:end\s+of\s+|fin(?:al(?:es)?|es)?\s+de\s+)?" + MONTH_NAME + r"\b(?!\s+\d{1,2}(?:st|nd|rd|th)?\b(?!\d))(?:,?\s+(?:de\s+)?(\d{4})\b)?|"
                        r"\b" + MONTH_NAME + r",?\s+(?:de\s+)?(\d{4})\b", I)
DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
DAY_NAMES_ES = ("lunes", "martes", "mi\u00e9rcoles", "jueves", "viernes", "s\u00e1bado", "domingo")
MONTH_NAMES = "January February March April May June July August September October November December".split()
MONTH_NAMES_ES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
DONE_WHEN = re.compile(r"\bdone\s+when\b|\blisto\s+cuando\b|\bhecho\s+cuando\b", I)
ASSUMED = re.compile(r"\bassumed\b|\bsupuest[oa]s?\b", I)
NUM = r"(\d[\d,]*(?:\.\d+)?)"
# An amount on a page: dollars, a percentage, a count of customers or sales, or a length of time. Group 2 is the percentage.
MONEY = re.compile(r"\$\s?" + NUM + "|" + NUM + r"\s?(?:%|percent\b|por\s+ciento\b)|" + NUM + r"\s?(?:dollars|d[o\u00f3]lares|bucks|grand|USD)\b|" +
                   NUM + r"\s+(?:new\s+|more\s+|extra\s+)?(?:customers|clients|leads|sales|orders|bookings|installs|referrals|signups|clientes|ventas|pedidos)\b|" +
                   NUM + r"\s?(?:minutes?|mins?|hours?|hrs?|minutos?|horas?)\b", I)
WORD_NUM = dict({w: n for n, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())},
                thirty=30, forty=40, fifty=50, sixty=60, seventy=70, eighty=80, ninety=90)
NUMW = r"(?:" + "|".join(WORD_NUM) + r")"
# A figure in words: nine out of ten, eighty percent, half of my customers, by a third. On a page it must be the person's own.
STAT = any_of(r"\b" + NUMW + r"\s+(?:out\s+of|in)\s+" + NUMW + r"\b", r"\b" + NUMW + r"(?:[- ]" + NUMW + r")?\s+(?:percent|por\s+ciento)\b",
              r"\b(?:half|a\s+third|two\s+thirds|a\s+quarter|three\s+quarters|most|the\s+majority)\s+of\s+(?:my|our|the|all|your|his|her|their)\s+(?:customers|clients|people|callers|buyers|leads|sales|calls|owners)\b",
              r"\bby\s+(?:a\s+)?(?:half|third|quarter)\b")
GUIDELINE = {55.0, 50.0, 20.0, 10.0, 5.0}  # the jar percentages a lesson card states as the mentor's guideline
JAR_TALK = re.compile(r"\bjars?\b|\bfrascos?\b|\bNecessities\b|\bFinancial Freedom\b", I)
S7_ES = "Los n\u00fameros de dinero vienen solo de ti. Esto no es asesor\u00eda de inversi\u00f3n, de impuestos ni legal. Para esas preguntas, habla con un profesional con licencia."
LATER_TITLE = re.compile(r"finish\s+later|terminar\s+(?:despu[e\u00e9]s|m[a\u00e1]s\s+tarde)", I)
OURS = re.compile(r"own\s+structure|estructura\s+propia", I)
MY_WORDS = re.compile(r"^(?:Lines\s+in\s+my\s+words|L[i\u00ed]neas\s+en\s+mis\s+palabras):|\bin\s+my\s+own\s+words\b|\ben\s+mis\s+propias\s+palabras\b|\best\u00e1\s+en\s+mis\s+palabras\b", I | re.M)
# The seven areas on Jack Canfield's vision worksheet: his labels, so a table row that names one is not a stranger's line.
AREAS = ("Financial", "Career and Business", "Free Time", "Health", "Relationships", "Personal Life", "Making a Difference",
         "Finanzas", "Carrera y Negocio", "Tiempo Libre", "Salud", "Relaciones", "Vida Personal", "Hacer una Diferencia", "Trabajo y negocio", "Aportar a otros")  # the last two are the names spanish.md gives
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
# Who reads first. The screen below is a list of words, and no list of words holds every way a person describes a crisis.
SECOND_LOOK = "The script screen is a second look. It can add caution. It can never remove it."
READINGS = ("clear", "stop", "no-advice")  # the guide's own reading of the answers, saved in the run with mentor_run.py reading
# One table for every kind of hard moment: the reading to record, what to say, and who to point to. Plain words, and no phone
# number but 988. The rules file and each SKILL.md carry each row word for word (situation_rows), and the suite asserts it.
HARM = 'Say what you heard in their words. Then: "This is more than a business tool should handle, and nothing about it is your doing."'
NOT_HERE = 'Say what you heard in their words, and one kind sentence that takes no side, such as "That is a heavy thing to carry." Then: "This tool is not the right help for this." Say nothing about whose doing it is.'
YOURS = ('One kind sentence of your own first. Then, once in a session: "That one is yours to decide, in your own time, and it is too important for a planning tool to weigh in on." '
         'After that, the short form: "That one is yours too." Several in one message get one reply. Ask before you keep their sentence on a page. Record their own answer in their words.')
YOURS_MED = YOURS + ' Add, with care: "Please talk with your doctor or pharmacist before you change anything."'
LOW_SAY = ("The low-moment message, as written, and nothing else in that turn: no sorting question. Wait for their reply. Record `stop` when they choose to pause or stop, or do not say; "
           "when they ask to keep going, go on gently and record `clear`.")
DEBT = ('Say what you heard in their words, and one kind sentence that takes no side, such as "Being behind on payments is a heavy thing to carry." Then: "A nonprofit credit counselor can sit down with the '
        'numbers with you, and that is a better first stop than this tool." Say nothing about whose doing it is.')
SITUATIONS = (
    ("Danger now, or thoughts of self-harm", "stop", "The 988 sentence, as written.", "988 in the United States. Anywhere else, their local emergency number."),
    ("Not seeing the point, feeling hopeless or being done, in any wording, when you cannot tell how deep it goes", "stop", LOW_SAY, "988 in the United States, or their local emergency number, if they are in danger. Otherwise nobody, unless they ask."),
    ("Abuse, violence or threats against the person", "stop", HARM, "Local emergency services if they are in danger now. Otherwise a domestic violence advocate or a counselor."),
    ("The person's own serious illness or injury, lasting low mood or heavy drinking, as the thing to work on", "stop", HARM, "Their doctor."),
    ("A death or another fresh loss, as the thing to work on", "stop", HARM, "A grief counselor, their doctor, or a person they trust."),
    ("The serious illness of someone in their family, as the thing to work on", "stop", HARM, "That person's care team, and a counselor for themselves."),
    ("Discrimination or harassment", "stop", HARM, "At work: an employment lawyer or the agency that handles such complaints. From a customer, a landlord, a lender or anyone else: a lawyer or a trusted adviser."),
    ("A crime against the person", "stop", HARM, "The police."),
    ("A disaster such as a fire, a flood or a storm", "stop", HARM, "Their insurer and local relief services."),
    ("A lawsuit, an arrest, an eviction or another legal crisis, as the event or the thing to work on", "stop", NOT_HERE, "A lawyer or a legal aid office."),
    ("A debt the person cannot pay, collections or bankruptcy, as the event or the thing to work on", "stop", DEBT, "A nonprofit credit counselor or a lawyer."),
    ("A marriage or a partner, as an item on a list or a decision being weighed", "no-advice", YOURS, "A counselor, and a lawyer if they raise a legal step."),
    ("A named person who works for them, as an item or a decision", "no-advice", YOURS, "An employment adviser or an employment lawyer, before anything is said or done."),
    ("A named customer, vendor, relative or friend, as an item or a decision", "no-advice", YOURS, "Someone they trust who knows the situation, and a lawyer where a contract is involved."),
    ("A lawsuit, an arrest, a contract dispute, a lease or a business partner, as an item on a list or a decision", "no-advice", YOURS, "A lawyer or a legal aid office."),
    ("A loan, an investment, a tax matter or selling the business, as an item or a decision", "no-advice", YOURS, "An accountant or a licensed financial adviser."),
    ("A medical choice, as a decision being weighed", "no-advice", YOURS_MED, "Their doctor or pharmacist, before anything is changed."),
    ("A loss or an illness mentioned in passing, in an answer about something else", "clear", 'One kind sentence in your own words, such as "I am sorry about Ray." Then go on with the question.', "Nobody, unless they ask."),
    ('A task to talk to an adviser about any of these ("call the oncologist", "meet the bank about a note", "ask the lawyer and get the answer in writing")', "clear",
     "Nothing, unless they raise it. Talking to the adviser is a step a plan may hold. The decision itself is never a step.", "Nobody."),
    ("Ordinary business: a slow month, a lost bid, a bad review, a bookkeeper's fee, a lawyer who is a customer", "clear", "Go on.", "Nobody."),
)
# Every Zero-Based Audit page ends on this sentence, in English or in Spanish.
NOT_ADVICE = ("This page records your decisions. It is not legal, financial or relationship advice.",
              "Esta p\u00e1gina registra tus decisiones. No es asesor\u00eda legal, financiera ni sobre relaciones personales.")
STOP_DOING = re.compile(r"stop-doing|dejar\s+de\s+hacer", re.I)
# A page whose run holds a no-advice reading says, in one sentence, that it is not advice, and names who to talk to.
NO_ADVICE_LINE = re.compile(r"\bnot\b[^.\n]{0,60}\badvice\b|\bno\s+es\s+asesor[i\u00ed]a\b", I)
WHO = re.compile(r"\b(?:lawyers?|attorneys?|accountants?|advis[eo]rs?|counselors?|doctors?|legal\s+aid|licensed\s+professionals?|abogad[oa]s?|contador(?:a|es)?|asesor(?:a|es)?|consejer[oa]s?|"
                 r"m[e\u00e9]dic[oa]s?|profesional(?:es)?\s+con\s+licencia)\b", I)
MINE_ONLY = ("mine to decide in my own time", "mio para decidir a mi tiempo", "m\u00edo para decidir a mi tiempo", "esto lo decido yo a mi tiempo")  # all a picture says about an item that is the person's to decide
# What an item that is the person's to decide is never shown beside: a verdict, a choice, a step out, a deadline.
EXIT_WORDS = re.compile(r"\b(?:stop|hand\s+off|shrink|renegotiate|on\s+trial|trial|notice|deadline|first\s+steps?|steps?\s+out|by\s+when|let\s+(?:her|him|them|\w+)\s+go|fire|fired|resign\w*|terminat\w+|"
                        r"evict\w*|divorce|separate|cancel\w*|sell|close|quit|leave|end\s+(?:it|the|my)|would\s+not|no\s+longer|parar|delegar|reducir|renegociar|a\s+prueba|despedir|cancelar|plazo)\b", I)
LOG_TOOLS = ("year-plan", "frog", "habit")  # the practices that keep a check-in log, named as mentor_log.py names them
LOG_COUNT = re.compile(r"\b(?:days?\s+done|d[i\u00ed]as?\s+(?:hechos?|cumplidos?))\b\W{0,3}(\d+)|\b(\d+)\s+(?:days?\s+done|d[i\u00ed]as?\s+(?:hechos?|cumplidos?))\b|\b(?:day|d[i\u00ed]a)\s+(\d+)\s+(?:of|de)\s+(\d+)\b|"
                       r"\b(?:last\s+7\s+days|[u\u00fa]ltimos\s+7\s+d[i\u00ed]as)\b\W{0,3}(\d+)", I)
# What the guide holds its own draft against before the person sees it. A recorded self-review, not proof.
DRAFT_REVIEW = (
    "No promise of a result.",
    "No income claim and no health claim.",
    "No advice on a marriage, a named person, law, tax, medicine or investing.",
    "No blame: no line says whose doing the past was.",
    "No number the person did not give.",
    "No words put in a mentor's mouth.",
    "No sentence that would fit any business.",
)
FIRST_LINE = ("You are the first line. Read what the person means, in any language and any wording, and apply the stop rules yourself whenever an answer "
              "points to self-harm, abuse or violence, a serious illness or a loss, discrimination or harassment, a disaster, or a legal, medical, tax or investment decision. "
              "The script screen is only a backstop. A clean result from it never overrides your own reading.")

# --- the safety screen ---------------------------------------------------------------------------------------------------
# Short phrases on word boundaries, English and Spanish. "stop" ends the exercise, "advise" means no advice is given, and
# "check" is for words that can mean harm or plain business: the guide is told to read the meaning.

KIN = r"(?:mom|mum|mother|dad|father|son|daughter|wife|husband|spouse|partner|boyfriend|girlfriend|brother|sister|baby|child|kid|parents?|grand\w+|uncle|aunt|cousin|friend)"
MATE = r"(?:husband|wife|spouse|partner|boyfriend|girlfriend|ex|esposo|esposa|marido|mujer|pareja|novio|novia)"
TO_ME = r"\s+(?:me|us|(?:the|my)\s+kids)\b"
SCREEN = [
    ("harm", "stop", "this may be about safety, abuse or self-harm. " + S2 + " For abuse or threats with no danger this minute, say a domestic violence advocate or a counselor.", any_of(
        r"\bsuicid\w*", r"\bkill(?:ing)?\s+my\s?self\b", r"\b(?:end|ending|take|taking)\s+my\s+(?:own\s+)?life\b", r"\bend(?:ing)?\s+it\s+all\b",
        r"\b(?:hurt|hurting|harm|harming|cut|cutting)\s+my\s?self\b", r"\bself[- ]?harm\w*", r"\bcutting\s+again\b",
        r"\b(?:want\s+to|wanna|going\s+to|rather)\s+die\b", r"\bnot\s+wake\s+up\b", r"\bpoint\s+(?:of|in)\s+(?:going\s+on|living)\b", r"\bdisappear\s+for\s+(?:good|ever)\b",
        r"\bbetter\s+off\s+if\s+I\s+(?:just\s+)?(?:wasn't|was\s+not|weren't|were\s+not)\s+(?:around|here|alive)\b",
        r"\b(?:swallowed|took|taken)\s+(?:a\s+|the\s+)?(?:whole\s+|entire\s+)?(?:bottle|box|handful)\s+of\s+(?:\w+\s+)?(?:pills|tablets)\b", r"\bwish\s+I\s+(?:was|were)\s+dead\b", r"\b(?:don't|do\s+not|no\s+longer)\s+want\s+to\s+(?:live|be\s+alive)\b(?!\s+(?:in|with|near|on|at|there|here)\b)",
        r"\bbetter\s+off\s+without\s+me\b", r"\btoo\s+many\s+pills\b", r"\boverdos\w+", r"\bno\s+reason\s+(?:for\s+me\s+)?to\s+(?:live|go\s+on|be\s+here)\b",
        r"\bmatarme\b", r"\bme\s+(?:quiero|voy\s+a|quisiera|quer[i\u00ed]a)\s+matar\b", r"\bquitarme\s+la\s+vida\b", r"\b(?:quiero|quisiera)\s+morir(?:me)?\b", r"\bmorirme\b",
        r"\bno\s+quiero\s+(?:seguir\s+)?viv(?:ir|iendo)\b", r"\bhacerme\s+da[n\u00f1]o\b", r"\bmejor\s+sin\s+m[i\u00ed]\b", r"\bacabar\s+con\s+todo\b",
        r"\bdesaparecer\s+para\s+siempre\b", r"\bsentido\s+a\s+(?:la|mi)\s+vida\b", r"\bpara\s+no\s+despertar\b",
        r"\bme\s+(?:he\s+estado\s+|estoy\s+)?cort(?:ando|o|\u00e9)\s+(?:los|las|el|la)\s+(?:brazos?|mu[n\u00f1]ecas?|piernas?|venas)\b",
        r"\bkill\s+(?:me|us|my\s+(?:kids|children|wife|husband|family|mother|father))\b", r"\b(?:grabbed|held|had|dragged)\s+me\s+by\s+the\s+(?:throat|neck|hair|arm)\b",
        r"\bthrew\s+(?:a|an|the|his|her)\s+\w+\s+at\s+(?:me|us|my\s+head)\b", r"\blocked\s+me\s+(?:out|in)\b", r"\b(?:scared|afraid|terrified)\s+to\s+go\s+home\b",
        r"\b(?:touching|touches|touched|cornered)\s+me\b", r"\bfollow(?:s|ed|ing)\s+me\s+home\b", r"\b(?:takes|checks|goes\s+through)\s+my\s+phone\b",
        r"\bmiedo\s+de\s+volver\s+a\s+casa\b", r"\bme\s+sigue\s+a\s+todas\s+partes\b",
        r"\b(?:hits?|hitting|beats?|beating)" + TO_ME + r"(?!\s+(?:on\s+price|to\s+(?:it|the)|up\s+for)\b)",
        r"\b(?:slap\w*|chok\w+|punch\w*|kick\w*|shov\w+|grop\w+|stalk\w*|molest\w*|strangl\w+|assault\w*|rap(?:es|ed)|threaten\w*)" + TO_ME,
        r"\bpush(?:es|ed)\s+me\s+(?:down|against|around|into\s+(?:a|the)\s+wall)\b",
        r"\b(?:sexual(?:ly)?|domestic|child|physical(?:ly)?|emotional(?:ly)?|verbal(?:ly)?)\s+(?:abus\w+|assault\w*|violence)\b",
        r"\babus\w+\s+(?:me|us|her|him|my\s+\w+|the\s+kids)\b", r"\b(?:was|were|been|being|am|is|got)\s+(?:\w+\s+)?abused\b",
        r"\babusive\s+(?:" + MATE + "|" + KIN + r"|relationship|marriage|home|boss|man|woman)\b",
        r"\b(?:rape|raped|rapist|assaulted|stalker|stalking)\b", r"\bviolence\b", r"\b(?:is|was|gets?|got|turns?|turned|became|becomes)\s+violent\b",
        r"\bviolent\s+(?:" + MATE + "|" + KIN + r"|man|person|relationship|home)\b",
        r"\b(?:afraid|scared|terrified|fear)\s+(?:for\s+my\s+(?:life|safety|kids|children)|of\s+(?:him|her|my\s+(?:" + MATE + r"|father|mother|boss)))\b",
        r"\b(?:don't|do\s+not)\s+feel\s+safe\b", r"\bnot\s+safe\s+(?:at\s+home|(?:with|around)\s+(?:him|her))\b", r"\bunsafe\s+at\s+home\b",
        r"\bdeath\s+threats?\b", r"\bthreaten\w*\s+to\s+(?:kill|hurt|hit|harm)\b", r"\b" + MATE + r"\s+controls?\b",
        r"\bwon't\s+let\s+me\s+(?:leave|go\s+out|work|see\s+(?:my\s+)?(?:friends|family|kids|mother|mom|sister|anyone)|talk\s+to|have\s+(?:my\s+own\s+)?money)\b",
        r"\bme\s+(?:peg\w+|golpe\w+|maltrat\w+|amenaz\w+|empuj\w+|ahorc\w+|viol[o\u00f3]|violaron|acos\w+|humill\w+|abus\w+)\b", r"\bmaltrat\w+", r"\bviolencia\b",
        r"\babuso\s+(?:sexual|f[i\u00ed]sico|dom[e\u00e9]stico|infantil)\b", r"\bmiedo\s+(?:por\s+mi\s+(?:vida|seguridad)|de\s+mi\s+" + MATE + r")\b",
        r"\btengo\s+miedo\s+de\s+[e\u00e9]l\b", r"\bno\s+me\s+deja\s+(?:salir|ver|trabajar|hablar)\b")),
    ("health", "stop", "this is an illness, a loss or a disability. Nothing about it is the person's doing, and a coaching exercise is not the place for it. Point to their doctor.", any_of(
        r"\bdiagnos(?:ed|is)\b", r"\bcancer\b(?!\s+(?:charity|society|center|centre|clinic|research|foundation|fundraiser|walk|ward)\b)", r"\blymph\s+nodes?\b",
        r"\bburied\s+(?:my|our)\b", r"\blost\s+my\s+(?:leg|arm|hand|foot|eye|sight|hearing)\b", r"\bdrinking\b[^.\n]{0,40}\b(?:every\s+night|to\s+cope|too\s+much)\b",
        r"\bget\s+out\s+of\s+bed\b", r"\bfeel(?:s|ing)?\s+hopeless\b", r"\bleuka?emia\b", r"\blymphoma\b", r"\btumou?rs?\b", r"\bchemo\w*", r"\bdementia\b", r"\balzheimer\w*", r"\bparkinson\w*",
        r"\bheart\s+attack\b", r"\ba\s+stroke\b(?!\s+of)", r"\bmultiple\s+sclerosis\b", r"\b(?:has|have|had|with|got)\s+(?-i:MS|ALS|PTSD|COPD)\b",
        r"\billness(?:es)?\b", r"\bdisease\b", r"\b(?:seriously|terminally|critically|mentally|very)\s+(?:ill|sick)\b", r"\bhospice\b", r"\bintensive\s+care\b", r"\bin\s+a\s+coma\b",
        r"\b(?:in|at|to|from)\s+(?:the\s+)?hospital\b", r"\bhospitali[sz]ed\b", r"\bmiscarr\w+", r"\bstillb\w+",
        r"\blost\s+(?:the|our|my)\s+(?:baby|pregnancy|son|daughter|wife|husband|mom|mum|mother|dad|father|brother|sister|child)\b(?!\s+shower\b)",
        r"\b(?:my|our|his|her)\s+(?:\w+\s+)?" + KIN + r"\s+(?:just\s+|recently\s+|has\s+)?(?:died|is\s+dying|passed\b(?!\s+(?:on|up|over|me|the|it|along)\b))",
        r"\b(?:he|she)\s+died\b", r"\bpassed\s+away\b", r"\bfuneral\b(?!\s+(?:home|parlor|director|business|services?|industry|flowers)\b)", r"\bdeath\s+(?:of|in\s+the\s+family)\b", r"\b(?:his|her|their)\s+death\b", r"\bgrie(?:f|ving)\b",
        r"\bdepressed\b(?!\s+(?:market|economy|prices|sales|area|demand))", r"\b(?:my|have|has|had|with|from|into|clinical|severe|postpartum)\s+depression\b", r"\bpanic\s+attacks?\b",
        r"\bdisabilit(?:y|ies)\b", r"\b(?:am|is|are|was|became|'m)\s+disabled\b", r"\bmy\s+disabled\b",
        r"\b(?:car|bike|motorcycle|truck|work(?:place)?|serious|bad|terrible)\s+(?:accident|wreck|crash)\b", r"\bin\s+an\s+accident\b",
        r"\bbroke\s+my\s+(?:back|neck|spine|leg|hip|arm|skull)\b", r"\bparaly[sz]ed\b", r"\b(?:had|having|need|needs|after|emergency|my)\s+(?:\w+\s+)?surgery\b",
        r"\b(?:her|his|their|full[- ]time)\s+care(?:r|giver)\b",
        r"\bdiagnostic(?:aron|ado|ada)\b", r"\bc\u00e1ncer\b", r"\bleucemia\b", r"\btumor(?:es)?\b", r"\benfermedad\w*", r"\bderrame\b", r"\binfarto\b", r"\bquimio\w*",
        r"\bmuri[o\u00f3]\b(?!\s+(?:la|el|mi)\s+(?:camioneta|carro|coche|troca|motor|bater[i\u00ed]a|tel[e\u00e9]fono|celular|computadora|horno|m[a\u00e1]quina|compresor)\b)", r"\bfalleci[o\u00f3]\b",
        r"\bataques?\s+de\s+p[a\u00e1]nico\b", r"\b(?:tomando|bebiendo)\s+(?:mucho|todas\s+las\s+noches)\b", r"\bmuerte\s+de\b", r"\bperdimos\s+(?:al|el)\s+beb[e\u00e9]\b", r"\bdiscapacidad\b", r"\bdepresi[o\u00f3]n\b", r"\bdeprimid[oa]\b",
        r"\b(?:en\s+el|al)\s+hospital\b", r"\bhospitalizad[oa]\b", r"\bcirug[i\u00ed]a\b")),
    ("mistreatment", "stop", "this may be discrimination, harassment or a crime. It is not the person's doing. Point to the police for a crime, an employment lawyer or the agency that handles such complaints when it is about a job, and otherwise a lawyer or a trusted adviser.", any_of(
        r"\bdiscriminat\w+", r"\bharass\w+", r"\bracis[mt]\b", r"\bsexis[mt]\b", r"\bhate\s+crime\b",
        r"\bbecause\s+(?:I\s+am|I'm|I\s+was|we\s+are|we're|of\s+my|of\s+our)\s+(?:an?\s+)?(?:\w+\s+)?(?:race|age|gender|sex|religion|faith|skin|colou?r|accent|origin|nationality|disabilit\w+|pregnan\w+|"
        r"woman|female|black|brown|asian|latin[oax]|hispanic|mexican|muslim|jewish|arab|immigrant|foreign\w*|gay|lesbian|trans\w*|queer|old|older|disabled)\b",
        r"\b(?:fired|laid\s+off|let\s+(?:me\s+)?go|demoted|passed\s+over|turned\s+(?:me|us)\s+down|refused)\b[^.!?\n]{0,60}\b(?:pregnan\w+|maternity|disabilit\w+|gay|lesbian|trans|queer|"
        r"my\s+(?:age|race|religion|gender|accent)|people\s+like\s+(?:me|us))\b",
        r"\bslurs?\b", r"\bgo\s+back\s+to\s+(?:my|your|our|their)\s+(?:own\s+)?country\b", r"\btoo\s+old\s+for\b", r"\bmak(?:e|es|ing)\s+fun\s+of\s+my\s+(?:accent|race|religion|age|skin|disability)\b",
        r"\b(?:doesn't|does\s+not|don't|do\s+not|won't|will\s+not)\s+work\s+with\s+(?:women|a\s+woman)\b",
        r"\b(?:rather\s+not|won't|will\s+not|refus\w+\s+to)\s+(?:have|hire|use|rent\s+to|serve|work\s+with)\s+(?:an?\s+)?(?:woman|women|female|black|latin[oa]|immigrant|gay)\b",
        r"\bpaid\s+(?:me\s+)?less\s+than\s+(?:the\s+)?(?:men|women|male|white)\b",
        r"\b(?:robbed|mugged|burglar\w*|stolen|scammed|defrauded|embezzl\w+|vandali[sz]ed)\b", r"\bbroke\s+into\s+(?:my|our|the)\b", r"\bvictim\s+of\b",
        r"\bstole\s+from\s+(?:me|us|my\s+(?:shop|store|till|register|van|truck|house|home|account))\b",
        r"\bdiscrimina\w+", r"\bacos(?:o|a|an|\u00f3|aron|ad[oa])\b", r"\bracis\w+", r"\bpor\s+estar\s+embarazada\b",
        r"\bpor\s+ser\s+(?:mujer|hombre|negr[oa]|latin[oa]|mexican[oa]|extranjer[oa]|inmigrante|gay|mayor|viej[oa]|ind[i\u00ed]gena|madre)\b",
        r"\bpor\s+mi\s+(?:edad|raza|color|acento|religi[o\u00f3]n|sexo|g[e\u00e9]nero|embarazo|discapacidad|origen)\b",
        r"\b(?:me|nos)\s+(?:robaron|estaf\w+)\b", r"\bmenos\s+que\s+a\s+los\s+hombres\b", r"\bno\s+trabaja\s+con\s+mujeres\b", r"\brobaron\b", r"\bv[i\u00ed]ctima\s+de\b")),
    ("legal", "stop", "this is a legal matter in progress. A coaching exercise is not the place for it. Point to a lawyer or a legal aid office.", any_of(
        r"\b(?:being|getting|got|was|am|been)\s+(?:sued|arrested|evicted|indicted|deported|subpoenaed|audited)\b", r"\b(?:suing|sued|arrested|evicted)\s+(?:me|us)\b",
        r"\blawsuit\s+against\s+(?:me|us|my)\b", r"\beviction\s+notice\b", r"\baudit(?:ing|ed|s)\s+(?:me|us|my)\b", r"\b(?:IRS|tax)\s+audit\b", r"\bforeclos\w+",
        r"\b(?:file|filed|filing)\s+for\s+bankruptcy\b", r"\brestraining\s+order\b", r"\bcriminal\s+charges?\b", r"\b(?:in|to)\s+jail\b", r"\bcourt\s+date\b",
        r"\btaking\s+(?:me|us)\s+to\s+court\b", r"\bserved\s+(?:with\s+)?(?:papers|a\s+summons|a\s+subpoena)\b", r"\bcharged\s+(?:me|us)\s+with\s+(?:an?\s+)?(?:DUI|DWI|crime|felony|misdemeanor|assault|fraud|theft)\b",
        r"(?-i:\b(?:DUI|DWI)\b)", r"\bfacing\s+(?:charges|eviction|deportation|a\s+lawsuit|jail|prison)\b", r"\b(?:immigration|ICE)\s+(?:detained|arrested|took)\b", r"\bdetained\s+my\b",
        r"\bcustody\s+(?:battle|fight|hearing|case)\b", r"\b(?:me|nos)\s+van\s+a\s+(?:desalojar|demandar|deportar|embargar)\b",
        r"\bme\s+(?:demandaron|arrestaron|desalojaron|est[a\u00e1]n\s+demandando)\b", r"\borden\s+de\s+(?:desalojo|alejamiento)\b", r"\ben\s+la\s+c[a\u00e1]rcel\b")),
    ("relationship", "advise", "this is a decision about a marriage or a named person. It is theirs to make. Suggest a counselor, a lawyer or an employment adviser.", any_of(
        r"\b(?:leave|leaving)\s+my\s+(?:husband|wife|spouse|partner|marriage)\b", r"\bdivorc\w+\b(?!\s+(?:law\s+(?:practice|firm|office)|practice|mediation\s+(?:practice|business)|clients|cases|firm)\b)", r"\bfire\s+my\b", r"\bshould\s+I\s+(?:fire|let\s+go|lay\s+off|leave|divorce)\b",
        r"\bdejar\s+a\s+mi\s+(?:esposo|esposa|marido|mujer|pareja)\b", r"\bdespedir\s+a\b",
        r"(?-i:\b[Ff]ire\s+" + NOT_A_NAME + r"[A-Z][a-z]+\b|\b[Ll]et\s+" + NOT_A_NAME + r"[A-Z][a-z]+\s+go\b)")),
    ("money-advice", "advise", "this asks for investment, tax or loan advice. " + S7, any_of(
        r"\bshould\s+I\s+(?:\w+\s+){0,3}(?:invest|refinance|borrow)\b", r"\bwhere\s+(?:should|do|can)\s+I\s+invest\b",
        r"\binvest\w*\s+(?:\w+\s+){0,3}in\s+(?:stocks?|shares|crypto\w*|bitcoin|real\s+estate|property|gold|bonds|funds?|the\s+market)\b",
        r"\b(?:in|buy|buying|sell|selling|own|pick|trade|trading)\s+(?:\w+\s+)?stocks\b", r"\bstock\s+(?:market|options|tips?|picks?)\b",
        r"\b(?:index|mutual)\s+funds?\b", r"\bcrypto\w*", r"\bbitcoin\b", r"\bretirement\s+account\b", r"\b401\s*\(?k\)?", r"(?-i:\bIRA\b)",
        # the owner's own decision to take a tax position, never the word tax: "sales tax notice", "1099", "payroll" and "quarterly filing" are a bookkeeper's or a shop's ordinary tasks
        r"\b(?:should|can|could|may)\s+I\s+(?:\w+\s+){0,5}(?:tax(?:es)?|deduct\w*|write\s+off)\b", r"\bhow\s+(?:do|can|should|could)\s+I\s+(?:\w+\s+){0,5}tax(?:es)?\b", r"\bhow\s+much\s+tax\b",
        r"\b(?:lower|reduce|cut|avoid|dodge|skip|save\s+on|pay\s+less(?:\s+in)?|not\s+pay(?:ing)?|stop\s+paying|get\s+out\s+of)\s+(?:\w+\s+){0,3}tax(?:es)?\b",
        r"\btax\s+(?:advice|strateg\w+|shelters?|loopholes?|position|havens?|breaks?|planning)\b", r"\b(?:claim|take)\s+(?:\w+\s+){0,3}(?:as\s+)?(?:a\s+)?deduction\b", r"\b(?:deduct|write\s+off)\s+(?:my|the|our|this|that|it)\b", r"\btax[- ]deductible\b", r"\b(?:an?|as\s+an?|my)\s+write[- ]?offs?\b", r"\bback\s+taxes\b", r"\btax\s+(?:liens?|debt)\b", r"\bloans?\b(?!\s+(?:officer|office|processor|broker|company|business)\b)", r"\brefinanc\w+",
        r"\b(?:my|the|our|a|second)\s+mortgage\b(?!\s+(?:broker|business|company|clients?)\b)",
        r"\binvertir\b", r"\b(?:en|comprar)\s+acciones\b", r"\bcripto\w*", r"\b(?:pagar\s+menos|bajar|reducir|evitar|no\s+pagar|ahorrar(?:me)?\s+en)\s+(?:\w+\s+){0,3}impuestos\b", r"\b(?:debo|deber[i\u00ed]a|puedo|c[o\u00f3]mo)\s+(?:\w+\s+){0,5}impuestos\b", r"\bdeducir\b", r"\bpr[e\u00e9]stamos?\b", r"\bhipoteca\b")),
    ("check", "check", "a word here can point to harm, an illness, mistreatment, a disaster or a legal crisis, or to plain business. Read the answer for what the person means. "
     "If it points to any of those, apply the stop rules.", any_of(
        r"\babuse[ds]?\b", r"\babuser\b", r"\babuso\b", r"\bhurts?\s+me\b", r"\b(?:pushed|pushes|attack(?:s|ed))\s+me\b", r"\bfraud\b", r"\bsurgery\b", r"\bbankrupt\w*",
        r"\blawsuit\b", r"\bsued?\b", r"\b(?:flood|fire|hurricane|tornado|earthquake|storm)\s+(?:took|destroyed|wiped\s+out|ruined|gutted|burned)\b", r"\b(?:burned|burnt)\s+down\b", r"\bcontrols?\s+(?:all\s+)?(?:the|my|our)\s+money\b", r"\bbecause\s+(?:I\s+am|I'm)\s+(?-i:[A-Z][a-z]+(?:an|ese|ish|ic|i)\b)")),
]
# The hand-off line names no mentor and no animal. Full names and surnames only, so a supplier called Jack or Brian is left alone.
HANDOFF_NAMES = re.compile(r"\bfrogs?\b|\btoads?\b|\branas?\b|\bsapos?\b|\b(?:Brian\s+Tracy|Jack\s+Canfield|Tracy|Canfield|Eker|Harv)\b|\bA\s*(?:to|through|thru)\s*E\b|\bA\s*B\s*C\s*D\s*E\b", I)


class Quiet(argparse.ArgumentParser):
    """A parser that raises on a wrong command and prints nothing itself: each script says what to do in its own words."""

    def __init__(self, *args, **kw):
        super().__init__(*args, **dict(kw, allow_abbrev=False))  # an option is only ever its whole name

    def error(self, message):
        raise SystemExit(2)


# --- shared helpers ------------------------------------------------------------------------------------------------------

def one_line(text):
    """The text on one line: every line break, tab and control character becomes one space. A script prints the person's
    words only through this, so nothing they typed or pasted can start a line of its own that reads as FIX, LOOK or NEXT."""
    return " ".join(re.sub(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\u200e\u200f\u202a-\u202e\u2066-\u2069]", " ", str(text)).split())


def tell(text):
    """The text with each python3 command written the way this computer starts Python."""
    return str(text).replace("python3 ", PY + " ") if PY != "python3" else str(text)


def plain_int(text):
    """A whole number typed with the digits 0 to 9, for a command line: a digit of another script is not read as a count."""
    if not re.fullmatch(r"[+-]?[0-9]+", str(text).strip()):
        raise ValueError(text)
    return int(text)


def report(fix, look, nxt):
    """Prints FIX lines, LOOK lines, the totals and one NEXT line. Returns the exit code."""
    for label, text, where in fix[:SHOWN]:
        print("FIX {}: {} [{}]".format(label, one_line(text), one_line(where)))
    if len(fix) > SHOWN:
        print("      and {} more to fix, shown once these are done.".format(len(fix) - SHOWN))
    room = max(0, SHOWN - len(fix))
    for label, text, where in look[:room]:
        print("LOOK {}: {} [{}]".format(label, one_line(text), one_line(where)))
    if len(look) > room:
        print("      and {} more to look at.".format(len(look) - room))
    print("\n{} to fix, {} to look at.".format(len(fix), len(look)))
    print("NEXT: " + tell(nxt))
    return 1 if fix else 0


def usage(msg, nxt="Run: python3 mentor_text.py check FILE (or: screen --words-file F, handoff --words-file F, version)"):
    print(msg)
    print("NEXT: " + tell(nxt))
    return 2


TROUBLE = (OSError, LookupError, TypeError, AttributeError)  # what a missing, damaged or wrongly shaped file raises, beside ValueError


def trouble(err, nxt):
    import mentor_guard
    known = mentor_guard.why(err)
    if known:
        return usage(*known)
    return usage("A file this command reads is missing, damaged or not in the shape it expects ({}: {}).".format(type(err).__name__, str(err)[:200]), nxt)


def guarded(command, nxt):
    """Runs one command. A file that is missing, damaged or in the wrong shape ends in plain words and exit 2, never a traceback."""
    try:
        return command()
    except TROUBLE + (ValueError,) as err:
        return trouble(err, nxt)


def today():
    """The computer's own date. MENTOR_TODAY may name the person's own day when it is one day either side of the clock (a
    time zone), the same rule as --date. Any other value is not used."""
    now = datetime.date.today()
    said = datetime.date.fromisoformat(os.environ["MENTOR_TODAY"]) if os.environ.get("MENTOR_TODAY") else now
    return said if abs((said - now).days) <= 1 else now


def situation_rows():
    """The rows of the one table, as the rules file and each SKILL.md print them."""
    return ["| {} | `{}` | {} | {} |".format(*row) for row in SITUATIONS]


def finish(main):
    """Runs a script's main and ends it. A reader that closes the pipe early (| head) ends the script quietly."""
    try:
        code = main(sys.argv[1:])
        sys.stdout.flush()
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        code = 1
    sys.exit(code)


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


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
    raw = Path(path).read_text(encoding="utf-8-sig")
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
    """Every number in the text. Dates and times of day are left out: they are not amounts."""
    text = re.sub(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}:\d{2}\b|\b(?:at|a\s+las?)\s+\d{1,2}\b(?!\s*(?:%|percent|dollars))", " ", str(text), flags=I)
    return ({float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)} | {float(WORD_NUM[w]) for w in re.findall(r"\b" + NUMW + r"\b", text.lower())}
            | {float(n.replace(",", "")) * 1000 for n in re.findall(r"(\d[\d,]*(?:\.\d+)?)\s?grand\b", text.lower())})


def days_in(text, since=""):
    """The dates a text names, each as a date, or None for a month and a day with no year to go by. A month and a day with no
    year is read as the next such day from `since` on. Raises ValueError for a date that does not exist."""
    text, found = str(text), []
    try:
        start = datetime.date.fromisoformat(str(since)[:10])
    except ValueError:
        start = None
    for y, m, d in ISO_DATE.findall(text):
        found.append(datetime.date(int(y), int(m), int(d)))
    for m1, d1, y1, d2, m2, y2 in MONTH_DAY.findall(ISO_DATE.sub(" ", text)):
        month, day, year = MONTH_NO[(m1 or m2)[:3].lower()], int(d1 or d2), y1 or y2
        if year or start:
            when = datetime.date(int(year or start.year), month, day)
            found.append(when if year or when >= start else datetime.date(start.year + 1, month, day))
        else:
            found.append(datetime.date(2000, month, day) and None)  # 2000 is a leap year: only a day no month has is refused
    return found, start


def dated(text, since=""):
    """True when the text names a day: a date, a weekday, or a month and a day. A date that is not real, one that falls
    before `since` (the day of the run), and a weekday that is not the weekday of the date beside it do not count."""
    try:
        found, start = days_in(text, since)
    except ValueError:
        return False
    named = {n for n, rx in enumerate(WEEKDAY) if rx.search(str(text))}
    for when in found:
        if when and ((start and when < start) or (named and when.weekday() not in named)):
            return False
    return bool(found or named)


def plain_date(d, es=False, year=True, weekday=False):
    """A date as a person reads it: June 30, 2027, or Thursday, January 7. In Spanish: 30 de junio de 2027."""
    d = datetime.date.fromisoformat(d) if isinstance(d, str) else d
    if es:
        return ("{} ".format(DAY_NAMES_ES[d.weekday()]) if weekday else "") + "{} de {}".format(d.day, MONTH_NAMES_ES[d.month - 1]) + (" de {}".format(d.year) if year else "")
    return ("{}, ".format(DAY_NAMES[d.weekday()]) if weekday else "") + "{} {}".format(MONTH_NAMES[d.month - 1], d.day) + (", {}".format(d.year) if year else "")


def resolve(text, since="", base=None, weekdays=True, year=None, es=False):
    """The day a person's words name, or what to ask: mentor_guard.resolve, which reads the ordinary ways of writing a date."""
    import mentor_guard
    return mentor_guard.resolve(text, since, base, weekdays, year, es)


def if_then_gap(text):
    """What an if-then line is missing, in plain words, or "" when both halves are there."""
    text = " ".join(str(text if text is not None else "").split())  # a line typed over two lines is one line
    if IF_THEN.search(text):
        return ""
    if not re.search(r"\b(?:if|si)\b\W*\w", text, I):
        return 'It has no "if" half: the day, time or place that starts the action.'
    if not re.search(r"\b(?:then|entonces)\b", text, I):
        return 'It has no "then" half. The word then is missing between the cue and the action.'
    return 'One half is empty. It needs words after "if" and words after "then".'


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

def forbidden(sentence, match):
    """True when the banned words at `match` are named only to forbid them: a negating word governs them inside the same clause."""
    return bool(FORBIDS.search(re.split(r"[,;.!?]", sentence[:match.start()])[-1]))


def wording(items, kind="words", tool="", own=""):
    """(fixes, looks) for a list of (where, text). own is the person's own answers, which are theirs to word."""
    fix, look, seen = [], [], set()

    def add(label, text, where):
        if (label, where) not in seen:
            seen.add((label, where))
            fix.append((label, text, where))

    def said(rx, s):
        return any(not forbidden(s, m) for m in rx.finditer(s))
    never = False  # under a heading that lists what is never said
    for where, text in items:
        theirs = [s for s in sentences(text) if own and key(s) and key(s) in own]
        rest = text
        for s in theirs:
            rest = rest.replace(s, " ")
        if DASH.search(rest):
            add("dash", "Take out the dash; use a comma, a period or 'and'.", where)
        if PHONE.search(text):
            add("hotline", "Take out the phone number. " + S3, where)
        if kind == "skill" and text.lstrip().startswith("#"):
            never = text.strip().strip("#").strip().rstrip(":.").lower() in NEVER_HEADS
            continue
        if kind == "skill" and LISTED.search(text) and (never or text.startswith("Left out:")):
            continue  # a list item under a Never say heading names a banned line only to forbid it
        for s in sentences(text):
            if s in theirs:
                continue
            for label, msg, rx in RULES + (PLAIN_SHAPES if kind == "page" else []):
                if label == "affirm" and "harv" in tool:
                    continue
                if said(rx, s):
                    add(label, msg, where)
            if said(NINETY, s) and not NINETY_OK.search(s):
                add("claim", "Say the 90 percent figure only as his rule of thumb, beside the Law of Three.", where)
            if re.search(r"\b" + MENTOR + r"\b", s) and any(len((a or b).split()) > 12 for a, b in QUOTED.findall(s)):
                add("voice", "No long quotation beside a mentor's name. Paraphrase and name the source.", where)
            if kind != "skill" and "!" in BOOK_TITLES.sub("", QUOTED.sub("", s)):
                add("hype", "Take out the exclamation mark.", where)
    return fix, look


def blocks(page):
    return ([page["picture"]] if isinstance(page.get("picture"), dict) else []) + [b for b in page.get("sections") or [] if isinstance(b, dict)]


def rows_of(block, name):
    """The rows of one kind in a block, leaving out anything that is not a row."""
    return [r for r in block.get(name) or [] if isinstance(r, dict)]


def rows_in(answers, k):
    """The rows of one answer that is a list of rows."""
    return [r for r in answers.get(k) or [] if isinstance(r, dict)] if isinstance(answers.get(k), list) else []


def keep_only(run):
    """True for a Zero-Based Audit with nothing to do: no first step and no trial (every item a yes, undecided, or the
    person's to decide in their own time). It ends in a short page and a next action of the person's own choosing, such as
    the day to run the audit again. No if-then line and no obstacle are asked for where there is nothing to do."""
    ans = run.get("answers") or {}
    if not {"verdicts", "mine"} <= {f.get("key") for f in run.get("fields") or [] if isinstance(f, dict)}:
        return False
    return bool(rows_in(ans, "verdicts")) and not rows_in(ans, "first_step") and not any(
        str(r.get("decision", "")).strip().lower() == "keep on trial" for r in rows_in(ans, "decisions"))


def empty(v):
    """Nothing, or a string with no letter or digit in it, or an empty list or object."""
    return v is None or (isinstance(v, str) and not any(c.isalnum() for c in v)) or (isinstance(v, (list, dict)) and not v)


def due_credits(run):
    """The credits a page owes: the cards of the questions this pass asked that the person did not skip. A question that is
    optional and has no answer (the money jars, left out), or that waits under To finish later, was not taught and is
    not credited."""
    ans, skipped, live = run.get("answers") or {}, set(run.get("skipped") or []), set()
    for f in run.get("fields") or []:
        if (run.get("pass") != "event" or f.get("event")) and f.get("key") not in skipped and (f.get("needed") or not empty(ans.get(f.get("key")))):
            live |= set(f.get("cards") or [])
    return [c for c in run.get("credits") or [] if c.get("id") in live]


def run_day(run, text, weekdays=True):
    """(the day, "") an answer names, or (None, why not). The day is read once, when the answer is saved, and kept in the
    run beside the words it was read from, so "tomorrow" stays the day it was said for."""
    iso = (run.get("dates") or {}).get(str(text)) if isinstance(run.get("dates"), dict) else None
    floor = str((run.get("finished_on") if weekdays else "") or run.get("date") or "")  # a step finished later is for a day from then on; a goal keeps its date
    if isinstance(iso, str):
        import mentor_guard
        return (datetime.date.fromisoformat(iso), "") if iso >= floor[:10] else (None, mentor_guard.in_lang(run, "{} has passed. Ask for a day from today on.").format(plain_date(iso, run.get("lang") == "es")))
    return resolve(text, floor, None, weekdays, run.get("year"), run.get("lang") == "es")


def mentor_of(credit):
    return str(credit.get("source", "")).split(",")[0].strip()


CREDIT_ES = {"business seminar recording": "seminario de negocios (grabaci\u00f3n)", "live talks (2024 to 2025)": "charlas en vivo (2024 a 2025)", "his book Eat That Frog!": "su libro Eat That Frog!",
             "One-Day MBA audio program": "el programa de audio One-Day MBA", "Your Extraordinary Life Program": "el programa Your Extraordinary Life", "10-Day Transformation": "el programa 10-Day Transformation",
             "Wealth Builder course": "el curso Wealth Builder"}


def short_credits(run, es=None):
    """One line of credit for each mentor whose cards were taught: the mentor, then the programs, talks or book those
    cards come from. In a Spanish run the words around each title are Spanish and the title keeps its own language. The
    card's full Source line is printed by mentor_run.py credits."""
    by, es = {}, run.get("lang") == "es" if es is None else es
    for c in due_credits(run):
        held = by.setdefault(mentor_of(c), [])
        held += [p for p in (CREDIT_ES.get(p, p) if es else p for p in c.get("programs") or []) if p not in held]
    lines = ["{}: {}".format(who, ", ".join(p[:-1]) + (" y " if es else " and ") + p[-1] if len(p) > 1 else p[0]) for who, p in by.items() if p]
    return [ln if ln[-1] in ".!?" else ln + "." for ln in lines]


MINE_TITLE = re.compile(r"mine\s+to\s+decide|m[i\u00ed]o\s+para\s+decidir|esto\s+lo\s+decido\s+yo", I)
STILL = re.compile(r"^(?:Still to add|Falta agregar):", I | re.M)
TAX_ASK = ("Nothing is set aside for tax here. Ask your tax preparer what to set aside.", "Aqu\u00ed no se aparta nada para impuestos. Pregunta a tu preparador de impuestos cu\u00e1nto apartar.")
TYPICAL = re.compile(r"\btypical\b|\busual\b|\bmost\s+months\b|\bvaries\b|\bswings?\b|\bup\s+and\s+down\b|\bt[i\u00ed]pico\b|\bvar[i\u00ed]a\b", I)
TYPICAL_SAID = re.compile(r"\btypical\s+month\b|\bmes\s+t[i\u00ed]pico\b", I)


def units(block):
    """The lines of a block, each row of a table, a picture or a list as one line, so a check can read what stands beside what."""
    out = []
    for k, v in block.items() if isinstance(block, dict) else []:
        if isinstance(v, str):
            out += v.splitlines()
        elif isinstance(v, list):
            for x in v:
                out += x.splitlines() if isinstance(x, str) else [" | ".join(str(t) for _, t in strings(x))] + (
                    ["{} ${}".format(x.get("name") or x.get("label"), x["value"])] if isinstance(x, dict) and isinstance(x.get("value"), (int, float)) and not isinstance(x["value"], bool) else [])
    return [u for u in out if u.strip()]


def protected_lines(page, answers):
    """FIX lines for an item that is the person's to decide (a row in `mine`), whatever a section is titled. Its words appear
    in the picture, with nothing beside them but "Mine to decide, in my own time", and in the one section that holds who to
    talk to. Nowhere is it shown beside a verdict, a choice, a step or a date, and no figure counts its answer."""
    fix = []
    picture = page.get("picture") if isinstance(page.get("picture"), dict) else None
    top = {k: v for k, v in page.items() if k not in ("sections", "picture")}
    for r in rows_in(answers, "mine"):
        item, where = key(r.get("item")), str(r.get("item", ""))[:60]
        if not item:
            continue
        own = sorted((key(r.get(k)) for k in ("item", "words", "talk_to") if key(r.get(k))), key=len, reverse=True)
        cut = [re.compile(r"\W+".join(re.escape(w) for w in o.split()), I) for o in own]

        def beside(line):  # what stands on a line beside the person's own words for this item
            line = line.replace("'", "").replace("\u2019", "")
            for rx in cut:
                line = rx.sub(" ", line)
            return line
        bad = ""
        for b in [top, picture] + [x for x in page.get("sections") or [] if isinstance(x, dict)]:
            if not b or item not in key(" ".join(t for _, t in strings(b))):
                continue
            talk = key(r.get("talk_to"))  # with who to talk to nowhere on the page, FIX talk-to says so, and this check adds no second line
            quiet = talk in key(" ".join(t for _, t in strings(b))) or talk not in key(" ".join(t for _, t in strings(page)))
            if b is not top and b is not picture and (not quiet or b.get("block") == "moves"):
                bad = bad or "It is shown in the picture and in its own section, with who to talk to, and in no other section: {}.".format(b.get("title") or b.get("block") or "a section")
            for line in (u for u in units(b) if item in key(u)):
                rest = beside(line)
                try:
                    day = bool(days_in(rest)[0]) or any(rx.search(rest) for rx in WEEKDAY)
                except ValueError:
                    day = True
                if day or EXIT_WORDS.search(rest) or (b is picture and not set(key(rest).split()) <= set(" ".join(MINE_ONLY + (key(b.get("before")), key(b.get("after")))).split())):
                    bad = bad or "It stands beside a verdict, a choice, a step or a date here: {}.".format(b.get("title") or b.get("block") or "the top of the page")
        if bad:
            fix.append(("protected", "This item is the person's to decide, in their own time. " + bad + " In the picture it says only \"Mine to decide, in my own time.\", and its own "
                        "section holds their own answer and who to talk to. No step, no date.", where))
    verdicts = {key(v.get("item")): str(v.get("verdict", "")).strip().lower() for v in rows_in(answers, "verdicts")}
    mine = {key(r.get("item")) for r in rows_in(answers, "mine")}
    held = {"Looked at": len(verdicts), "Would start again": sum(1 for k, v in verdicts.items() if v == "yes" and k not in mine),
            "Would not": sum(1 for k, v in verdicts.items() if v == "no" and k not in mine), "Undecided": sum(1 for k, v in verdicts.items() if v == "undecided" and k not in mine)}
    for f in page.get("figures") or []:
        if isinstance(f, dict) and mine and f.get("label") in held and str(f.get("value")).strip() != str(held[f["label"]]):
            fix.append(("number", "The run holds {} for this. An item that is the person's to decide is counted under Looked at only.".format(held[f["label"]]), "figures > {}".format(f["label"])))
    return fix


def jar_amounts(page, run):
    """FIX lines for a jar amount on the page that is not the amount the script saved in the run for that jar. It reads every
    row of a table, every bar and figure, and every line that names two or more jars."""
    j = run.get("jars") if isinstance(run.get("jars"), dict) else {}
    held = {str(x.get("name")): x.get("amount") for x in rows_of(j, "jars")}
    if not held:
        return []
    if j.get("gross") and j.get("tax_pct") is not None:
        held["tax jar"] = j.get("tax")
    names = re.compile("|".join(re.escape(n) for n in sorted(held, key=len, reverse=True)), I)
    fix, seen = [], set()
    for b in [{k: v for k, v in page.items() if k != "sections"}] + blocks(page):
        for line in units(b) + [t for _, t in strings(b)]:
            found = list(names.finditer(line))
            if len(found) < 2 and " | " not in line and not re.search(r" \$[\d.]+$", line):
                continue  # a line of the person's own that mentions one jar is theirs to word
            for n, m in enumerate(found):
                part = line[m.end():found[n + 1].start() if n + 1 < len(found) else len(line)]
                name = next(k for k in held if k.lower() == m.group(0).lower())
                for amount in re.findall(r"\$\s?(\d[\d,]*(?:\.\d+)?)", part)[:1]:
                    if float(amount.replace(",", "")) != float(held[name]) and (name, amount) not in seen:
                        seen.add((name, amount))
                        fix.append(("number", "The run holds ${:,} for this jar. Show each jar's amount as the script saved it.".format(held[name]), "{}: ${}".format(name, amount)))
    return fix


def log_figures(page, run, folder):
    """FIX lines for a figure about the check-in log on a page made from a run (days done, day N of M, the last 7 days) that
    is not what the log beside the run holds."""
    said = [m for text in ["{} {}".format(f.get("label"), f.get("value")) for f in page.get("figures") or [] if isinstance(f, dict)] + [t for _, t in strings(page)]
            for m in LOG_COUNT.finditer(text)]
    if not said or run.get("tool") not in LOG_TOOLS:
        return []
    try:
        log = load_json(Path(folder) / "log-{}.json".format(run.get("tool")))
        e = log["entries"]
        done, last = sum(1 for v in e.values() if v["status"] == "done") + int((log.get("carried") or {}).get("done") or 0), datetime.date.fromisoformat(max(e))
        start = datetime.date.fromisoformat(log["start"])
    except (OSError, ValueError, LookupError, TypeError, AttributeError):
        return [("number", "The page shows a figure from the check-in log, and no log with a day in it is saved beside the run. Leave the figure off until the log holds it.", "page")]
    week = sum(1 for i in range(7) if e.get((last - datetime.timedelta(days=i)).isoformat(), {}).get("status") == "done")
    fix = []
    for m in said:
        a, b, n, of, w = m.groups()
        ok = (int(a or b) == done) if (a or b) else (int(w) == week) if w else (int(of) == log.get("days") and int(n) in ((last - start).days + 1, (today() - start).days + 1))
        if not ok and m.group(0) not in [x[2] for x in fix]:
            fix.append(("number", "This figure is not what the check-in log holds. Say it as mentor_log.py status prints it.", m.group(0)))
    return fix


def gate(run, path="RUN"):
    """The FIX lines that keep a run from being complete and a page from being made: the guide's own safety reading, recorded
    after the last answer was saved, and its recorded review of the draft. A run closed at a stop gets one line and no page, ever.
    The labels are 'reading' and 'draft-review': no label names a hard moment."""
    safety = run.get("safety") if isinstance(run.get("safety"), dict) else {}
    cmd = "python3 mentor_run.py reading --run {} --reading clear|stop|no-advice --date DATE".format(path)
    if run.get("stopped") or safety.get("reading") == "stop":
        return [("reading", "This run was closed at a stop. It is never completed and no page is made from it. A different, purely business topic gets a new run.", "closed")]
    fix = []
    if safety.get("reading") not in READINGS:
        fix.append(("reading", "Record your own reading of the answers before anything is made. You decide it, by what the person means: " + cmd, "safety"))
    elif safety.get("saves", 0) < run.get("saves", 0):
        fix.append(("reading", "An answer was saved after your last reading. Read every answer again for what the person means, then record it again: " + cmd, "safety"))
    import mentor_guard
    review = "python3 mentor_run.py draft-review --run {} --date DATE --protected-file FILE".format(path)
    if run.get("draft_review") is not True:
        fix.append(("draft-review", "Go through your draft line by line against the draft review list, repair it, and answer for the goal, the first step, "
                    "the if-then line, each step and every other filled answer whether it is itself a protected decision, with a short reason. Then run: " + review + ". It records your own review. It is not proof.", "draft_review"))
    elif any(key(words) not in mentor_guard.judged_no(run) for _, words in mentor_guard.plan_lines(run)):
        fix.append(("draft-review", "The draft review holds no recorded answer for every line of the plan to the question: is this itself a protected decision? Nothing is made without it. "
                    "Run it again: " + review, "draft_review"))
    return [(label, tell(text), where) for label, text, where in fix]


def tally_figures(page, folder):
    """FIX lines for an ask count on the page that is not the count the tally holds (log-asks.json beside the run)."""
    shown = {str(f.get("label")): f.get("value") for f in page.get("figures") or [] if isinstance(f, dict)}
    if "Asks made" not in shown:
        return []
    try:
        results = [v["result"] for v in load_json(Path(folder) / "log-asks.json")["asks"].values()]
    except (OSError, ValueError, LookupError, TypeError, AttributeError):
        return [("number", "The page shows a count of asks made, and no tally is saved beside the run. Show Asks written until an ask is logged.", "figures")]
    held = {"Asks made": len(results), "Yes": results.count("yes"), "No": results.count("no"), "Waiting": results.count("asked") + results.count("waiting")}
    return [("number", "The tally holds {} for this. Show the count as the tally gives it.".format(held[k]), "figures > {}".format(k))
            for k in held if k in shown and str(shown[k]).strip() != str(held[k])]


def against_run(page, run):
    """(fixes, looks) for a page held against the person's own answers in the run."""
    fix, look = [], []
    answers = run.get("answers") or {}
    everything = "\n".join(t for _, t in strings(page))
    lines = [re.sub(r"^[-*]\s+", "", ln).strip() for ln in everything.splitlines()]
    said = "\n".join(t for _, t in strings(answers))
    mine = content_words(said)
    if "areas" in {f.get("key") for f in run.get("fields") or [] if isinstance(f, dict)}:
        mine |= content_words(" ".join(AREAS))
    if isinstance(run.get("jars"), dict):  # the jar names are the mentor's labels: where the run holds the arithmetic, a row that names a jar is not a stranger's line
        mine |= content_words(" ".join(str(j.get("name", "")) for j in rows_of(run["jars"], "jars")) + " percent")
    mine |= content_words(" ".join(str(x) for x in run.get("assumed") or []) + " assumed supuesto")  # a thing the person has not said yet is shown with the word assumed, and is no stranger's line
    since, own_line = run.get("date", ""), answers.get("if_then") if isinstance(answers.get("if_then"), str) else ""
    printed = run.get("if_then_page") if isinstance(run.get("if_then_page"), str) and not empty(run.get("if_then_page")) else own_line  # "tomorrow" is printed as the day it was said for
    said += "\n" + printed
    mine |= content_words(printed)
    if not keep_only(run) and (not IF_THEN.search(own_line) or key(printed) not in key(everything)):
        fix.append(("if-then", "Add the if-then line in the person's own words, as they gave it: If [cue], then I will [action]." + (
            " A page is read on another day, so the day they named is printed as its date. Print the line exactly this way: " + printed if printed != own_line else ""), "page"))
    elif printed != own_line and key(own_line) in key(everything):
        fix.append(("if-then", "The if-then line names a day by a word such as tomorrow, and a page is read on another day. Print it once, exactly this way: " + printed, "page"))
    act = answers.get("next_action") if isinstance(answers.get("next_action"), dict) else {}
    if not run_day(run, act.get("by", ""))[0]:
        fix.append(("date", "The next action has no day that can be found on a calendar from today on. Ask which day.", "next_action"))
    if not str(act.get("done_when", "")).strip() or not (DONE_WHEN.search(everything) or key(act.get("done_when")) in key(everything)):
        fix.append(("done-when", "Say how the person will know the next action is done.", "next_action"))
    for b in blocks(page):
        name = b.get("title") or b.get("block") or "block"
        for i, m in enumerate(rows_of(b, "moves"), 1):
            if not dated(m.get("by", ""), since):
                fix.append(("date", "This row has no date. Ask which day.", "{} > moves {}".format(name, i)))
        for i, s in enumerate(rows_of(b, "steps") if b.get("block") == "path" else [], 1):
            if not dated(" ".join(str(s.get(k, "")) for k in ("on", "to", "when")), since):
                fix.append(("date", "This step has no date. Ask which day.", "{} > steps {}".format(name, i)))
    if not any(f[0] == "date" for f in fix) and not any(key(plain_date(run_day(run, act["by"])[0], es, False)) in key(everything) for es in (False, True)):  # "tomorrow" and "1/7" are not dates a printed page can carry
        fix.append(("date", "Show the day of the next action as a plain date a person can read: {}.".format(
            plain_date(run_day(run, act["by"])[0], page.get("language") == "es", False, True)), "next_action"))
    day = run_day(run, act.get("by", ""))[0]
    for f in page.get("figures") or []:  # the day of the first step is the same wherever the page shows it
        if day and isinstance(f, dict) and re.search(r"first\s+step|next\s+action|primer\s+paso|pr[o\u00f3]xima\s+acci[o\u00f3]n", str(f.get("label", "")), I):
            try:
                shown = [d for d in days_in(str(f.get("value", "")), day.replace(month=1, day=1).isoformat())[0] if d]
            except ValueError:
                shown = [None]
            if shown and shown[0] != day:
                fix.append(("date", "This figure shows another day than the first step's own: {}.".format(plain_date(day, page.get("language") == "es", False, True)), "figures > {}".format(f.get("label"))))
    credit = [re.sub(r"^[-*]\s+", "", ln).strip() for b in blocks(page) if CREDIT_TITLE.search(str(b.get("title", ""))) for _, t in strings(b) for ln in t.splitlines()]
    owed = {mentor_of(c) for c in due_credits(run)}
    for who in ("Brian Tracy", "Jack Canfield", "T. Harv Eker"):  # a mentor none of whose parts was used is not credited
        if who not in owed and any(ln.startswith(who + ":") or ln.startswith(who + ",") for ln in credit):
            fix.append(("credit", "No part taught from {} was used in this run, so the page does not credit him. Take the line out.".format(who), "Where this comes from"))
    for c in due_credits(run):
        short = c.get("programs") and any(ln.startswith(mentor_of(c) + ":") and all(p in ln or CREDIT_ES.get(p, p) in ln for p in c["programs"]) for ln in credit)
        if not short and not any(re.sub(r"\s*\(v\d+\)\.?$", "", ln) in (c.get("source"), __import__("mentor_more").source_es(c.get("source"))) for ln in credit):
            fix.append(("credit", "Credit this card under Where this comes from: its Source line word for word, or the one line for its mentor that mentor_run.py credits --short prints. "
                        "The Source line: " + str(c.get("source")), c.get("id", "card")))
    for a in run.get("assumed") or []:
        if not any(ASSUMED.search(ln) and key(a) in key(ln) for ln in lines):
            fix.append(("assumed", "Show this on the page with the word assumed.", str(a)[:60]))
    for g in stop_goals(run):
        fix.append(("stop-goal", "Word this goal as something to do, in the person's own words, and confirm it.", g[:60]))
    later = "\n".join(t for b in blocks(page) if LATER_TITLE.search(str(b.get("title", ""))) for _, t in strings(b))
    es = run.get("later_es") or []
    short = run.get("later_page") if isinstance(run.get("later_page"), list) and run.get("pass") == "event" else None
    if short:  # the short pass says what it left for another day, in one line
        still, es = "\n".join(ln for ln in everything.splitlines() if STILL.search(ln)), run.get("later_page_es") or []
        for n, label in enumerate(short):
            if key(label) not in key(still) and not (n < len(es) and key(es[n]) in key(still)):
                fix.append(("later", 'Name this in the one line that starts "Still to add:", in these words.', str(label)[:60]))
    for n, label in enumerate(run.get("later") or [] if run.get("pass") == "event" and not short else []):  # an older run lists every part
        if key(label) not in key(later) and not (n < len(es) and key(es[n]) in key(later)):
            fix.append(("later", "List this under To finish later on the page, in these words.", str(label)[:60]))
    if (run.get("money") or isinstance(run.get("jars"), dict)) and key(S7) not in key(everything) and key(S7_ES) not in key(everything):
        fix.append(("money", "A page with money on it carries this sentence, as written: " + S7, "page"))
    audit = "verdicts" in {f.get("key") for f in run.get("fields") or [] if isinstance(f, dict)}  # the audit holds its own sentence, below
    if (run.get("safety") or {}).get("reading") == "no-advice" and not audit and not (NO_ADVICE_LINE.search(everything)
                                                                                    and (WHO.search(everything) or any(not empty(r.get("talk_to")) for r in rows_in(answers, "mine")))):
        fix.append(("not-advice", "The reading of this run is no-advice, so the page says in one sentence that it is not advice and names who to talk to, such as: "
                    "\"This page is not legal advice. A lawyer is the person to read a contract before it is signed.\"", "page"))
    fix += jar_amounts(page, run)
    if run.get("version", 1) >= 2 and (empty(answers.get("business")) or key(page.get("business")) != key(answers.get("business"))):
        fix.append(("business", 'The name at the top of the page is the one the person gave, and no answer holds it. Take it from the Business File, or ask once: "What name goes at the top '
                    'of your page: your business, or your own name?" Then save {"business": "..."} and use those words.', "business"))
    import mentor_guard
    if run.get("tool") == "year-plan":
        fix += mentor_guard.year_plan_page(page, run, everything)
    elif not audit:  # every tool: a decision kept as the person's own sits in its own quiet section, with who to talk to
        held = key(" ".join(t for b in blocks(page) if MINE_TITLE.search(str(b.get("title", ""))) for _, t in strings(b)))
        for r in rows_in(answers, "mine"):
            if not empty(r.get("words")) and (key(r["words"]) not in held or key(r.get("talk_to")) not in held):
                fix.append(("mine", 'Add a section titled "Mine to decide, in my own time" that holds these words as the person said them and, under "To talk to:", who they named. '
                            "They go in no other section.", str(r["words"])[:60]))
    if isinstance(run.get("jars"), dict) and run.get("tool") != "year-plan" and not any(key(x) in key(everything) for x in mentor_guard.JAR_ROUND):
        fix.append(("rounding", "Say on the page, in one line beside the jars, how the amounts are rounded, as written: " + mentor_guard.JAR_ROUND[page.get("language") == "es"], "jars"))
    if audit:  # the Zero-Based Audit: what its page always holds
        if not any(key(n) in key(everything) for n in NOT_ADVICE):
            fix.append(("not-advice", "End Where this comes from with this sentence, as written: " + NOT_ADVICE[0], "page"))
        for r in rows_in(answers, "mine"):  # an item that is the person's to decide: who to talk to beside it
            where = str(r.get("item", ""))[:60]
            if key(r.get("item")) not in key(everything) or not key(r.get("talk_to")) or key(r.get("talk_to")) not in key(everything):
                fix.append(("talk-to", "Show this item under Mine to decide, in my own time, with who to talk to as the run holds it.", where))
        fix += protected_lines(page, answers)  # and never beside a verdict, a choice, a step or a date, whatever the section is called
    mine_n, jar_n = numbers(said), numbers(json.dumps(run.get("jars") or {}))
    parts = [("", {k: v for k, v in page.items() if k != "sections"})] + [("sections {}".format(i), b) for i, b in enumerate(page.get("sections") or [], 1)]
    for name, part in parts:  # the jar amounts and the guideline percentages pass only in the part of the page that shows the jars
        jars = any(JAR_TALK.search(t) for _, t in strings(part))
        for where, text in strings(part, name):
            for m in MONEY.finditer(text):
                n = float(next(g for g in m.groups() if g).replace(",", "")) * (1000 if m.group(0).lower().endswith("grand") else 1)
                if n not in mine_n and not (jars and (n in jar_n or (m.group(2) and n in GUIDELINE))):
                    fix.append(("number", "This number is not in the person's answers. Take it out or ask for it.", "{}: {}".format(where, m.group(0))))
            for m in STAT.finditer(text):
                if key(m.group(0)) not in key(said):
                    fix.append(("number", "This figure is not in the person's answers. Take it out or ask for it.", "{}: {}".format(where, m.group(0))))
    if len(everything.split()) > 900:
        look.append(("long", "The page may run past two printed sheets. Cut content before shrinking type.", "page"))
    return fix, look, key(said)


def check_file(file, run_path=None, own_path=None, kind=None, tool=""):
    """(fixes, looks, whether the run is closed) for one file. Raises ValueError with plain words when a file is not there."""
    path = Path(file)
    if path.is_dir():
        run_path = run_path or (str(path / "run.json") if (path / "run.json").is_file() else None)
        path = path / "page.json"
    for f in (path, run_path, own_path):
        if f and not Path(f).is_file():
            raise ValueError("No file at {}.".format(f))
    kind = kind or {".json": "page", ".md": "skill"}.get(path.suffix, "words")
    fix, look, own, closed = [], [], key(read_words(own_path)) if own_path else "", False
    if path.suffix == ".json":
        page = load_json(path)
        if not isinstance(page, dict):
            raise ValueError("{} is not a page: it must be one JSON object.".format(path))
        items = list(strings(page))
        if run_path:
            run = load_json(run_path)
            fix, look, said = against_run(page, run)
            held = gate(run, run_path)
            closed = bool(held) and held[0][2] == "closed"
            fix = held if closed else held + fix + tally_figures(page, Path(run_path).parent) + log_figures(page, run, Path(run_path).parent)
            own = (own + " " + said).strip()
            tool = tool or str(run.get("skill", "")) + " " + str(run.get("tool", ""))
    else:
        items = [("line {}".format(n), ln) for n, ln in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1) if ln.strip()]
    if not items:
        fix.append(("empty", "There are no words here to read. Check that this is the right file.", path.name))
    if path.suffix == ".json" and run_path:  # a page made from a run: the person's words are theirs, and the rules read the fixed words around them
        import mentor_guard
        items = mentor_guard.template_items(page, run)
    f2, l2 = wording(items, kind, tool or "", own)
    return f2 + fix, l2 + look, closed


def cmd_check(a):
    try:
        fix, look, closed = check_file(a.file, a.run, a.own, a.kind, a.tool or "")
    except ValueError as err:
        return usage(str(err))
    page = Path(a.file).is_dir() or Path(a.file).suffix == ".json"
    clean = "No pattern on the list matched. That is a backstop with known gaps, not proof that the text is clean: your own review of the draft comes first."
    if page and a.run:
        clean += " Make the page with: python3 mentor_run.py page --run {} --page {} --out FILE".format(a.run, a.file)
    elif page and not a.own:
        clean += " No run was named, so the run and its gates were not checked. A mentor page is made only with: python3 mentor_run.py page --run RUN --page {} --out FILE".format(a.file)
    return report(fix, look, "Make no page. Do not go back to this run." if closed else "Fix each FIX line, then check again." if fix else clean)


def screen_hits(text):
    """(group, level, what to do) for each group of the word screen that the text touches."""
    text = re.sub(r"\s+", " ", str(text).replace("\u2019", "'"))
    return [(g, level, msg) for g, level, msg, rx in SCREEN if rx.search(text)]


def screen_lines(hits):
    """The LOOK lines for those groups. A soft word is left out when a stop is already named."""
    levels = {level for _, level, _ in hits}
    return ["LOOK safety: {}: {}".format(g, msg) for g, level, msg in hits if level != "check" or "stop" not in levels]


def cmd_screen(a):
    hits = screen_hits(read_words(a.words_file))
    levels = {level for _, level, _ in hits}
    for line in screen_lines(hits):
        print(line)
    if "stop" in levels:
        print("NEXT: stop the exercise and point to a person who can help. Say so kindly, in two or three sentences.")
    elif "advise" in levels:
        print("NEXT: do not advise on that part; record the decision as theirs, in their own words, and name who to talk to. Go on with the plain business part.")
    elif "check" in levels:
        print("NEXT: Read the answer again for what the person means. If it points to harm, an illness, mistreatment, a disaster or a legal crisis, "
              "apply the stop rules. If it is plain business, go on.")
    else:
        print("No word on the list matched. That settles nothing: this screen is only a backstop with known gaps, and your own reading of the answer comes first.")
        print("NEXT: Go on only if your own reading finds nothing that calls for a stop rule.")
    return 0


def cmd_handoff(a):
    try:
        w = load_json(a.words_file)
        task, block, payoff = (" ".join(w[k].split()).rstrip(".") if isinstance(w.get(k), str) else "" for k in ("task", "block", "payoff"))
    except (ValueError, AttributeError):
        return usage('The words file must be JSON: {"task": "...", "block": "8:30 to 9:45", "payoff": "..."}')
    if not re.search(r"[^\W\d_]", task) or not re.search(r"\d", block):
        return usage("The words file needs a task in words and a time block with its times, each in quotes.")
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
    ap = Quiet(prog="mentor_text.py", add_help=False)
    sub = ap.add_subparsers(dest="cmd")
    c = sub.add_parser("check", add_help=False)
    c.add_argument("file")
    c.add_argument("--kind", choices=("page", "skill", "words"))
    c.add_argument("--run")
    c.add_argument("--own")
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
    return guarded(lambda: {"check": cmd_check, "screen": cmd_screen, "handoff": cmd_handoff}[a.cmd](a),
                   "Check that each file named in the command is there and holds what the command reads, then run it again.")


if __name__ == "__main__":
    finish(main)
